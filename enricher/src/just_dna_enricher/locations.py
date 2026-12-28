"""
Ensembl reference cache resolution — mirrors just-dna-lite's on-disk layout so a marketplace or
standalone compile can **reuse an existing just-dna-lite deployment's cache** (disk economy, no
re-download), pointed via `.env`.

Layout (identical to `just-dna-pipelines`)::

    <base>/ensembl_variations/data/*.parquet
    <base>/ensembl_variations/ensembl_variations.duckdb    # optional prebuilt view

where ``<base>`` is ``$JUST_DNA_PIPELINES_CACHE_DIR`` (the same var just-dna-lite uses), or the
platformdirs user cache for ``"just-dna-pipelines"``. ``$JUST_DNA_ENSEMBL_CACHE`` (a ``.duckdb``
file or a directory) overrides everything for explicit pointing.

This module **never downloads**: if no cache is present, resolution returns ``None`` and the
resolver skips with a warning. Provisioning the reference is the deployment's job.
"""

import json
import logging
import os
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import TypeGuard

import polars as pl
from dotenv import find_dotenv, load_dotenv
from dotenv.main import DotEnv
from just_dna_format.integrity import sha256_file
from just_dna_format.snapshot import ACMG_SNAPSHOT_FILENAME as ACMG_SNAPSHOT_FILENAME
from just_dna_format.snapshot import ALPHAGENOME_KNOTS_FILENAME as ALPHAGENOME_KNOTS_FILENAME
from just_dna_format.snapshot import CITATIONS_DIRNAME as CITATIONS_DIRNAME
from just_dna_format.snapshot import RELEASE_FILENAME as RELEASE_FILENAME
from just_dna_format.snapshot import SNAPSHOT_DATA_DIRNAME as SNAPSHOT_DATA_DIRNAME
from just_dna_format.snapshot import SNAPSHOT_LICENSE_FILENAME as SNAPSHOT_LICENSE_FILENAME
from just_dna_format.snapshot import SNAPSHOT_MANIFEST_FILENAME as SNAPSHOT_MANIFEST_FILENAME
from just_dna_format.snapshot import SNAPSHOT_ROOT_FILENAMES as SNAPSHOT_ROOT_FILENAMES
from just_dna_format.snapshot import SNAPSHOT_SIDECAR_DIRNAMES as SNAPSHOT_SIDECAR_DIRNAMES
from just_dna_format.snapshot import STRCHIVE_CATALOGUE_FILENAME as STRCHIVE_CATALOGUE_FILENAME
from just_dna_format.snapshot import holds_snapshot_payload as holds_snapshot_payload
from just_dna_format.snapshot import read_release as read_release
from just_dna_format.snapshot import release_label as snapshot_release_label
from platformdirs import user_cache_dir
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator
from pydantic.config import JsonDict

from just_dna_enricher.ipd_imgt_hla_snapshot import IPD_ALLELE_FILES as IPD_ALLELE_FILES
from just_dna_enricher.ipd_imgt_hla_snapshot import IpdHlaSnapshotError, read_payload
from just_dna_enricher.lane_io import (
    LaneInspectionError,
    LaneResolver,
    entries,
    file_mode,
    inspecting,
    is_directory,
    parquet_directory,
    parquet_files,
    readable_file,
)

logger = logging.getLogger(__name__)

APPNAME: str = "just-dna-pipelines"

# ── the snapshot layout ─────────────────────────────────────────────────────────────────────────
#
# A reference snapshot is `data/*.parquet` + optional parquet **sidecars** beside it + `LICENSE.txt` +
# `release.json`. Six parties have to agree on those names — the builder writes them, the publisher
# uploads them, the provisioner fetches them, the resolver judges the directory, the reporter prints
# the label, a pass reads the release — and every disagreement so far has been silent: `release.json`
# was uploaded and never fetched, `citations/` was built and never published. The names, the model of
# `release.json` and its reader are the format tier's contract since 0.8 (RM303,
# `just_dna_format.snapshot`); this module imports them, so `from just_dna_enricher.locations import
# RELEASE_FILENAME` keeps working for every caller, and adds only what is deployment: where a snapshot
# lives on this machine, and the pull record of one machine's copy.

#: Where a build writes when the operator names nowhere. **Never the repository root**, which is the
#: rule this constant exists to make impossible to forget: nine `--out` defaults were bare relative
#: names (`civic`, `clinvar`, `mitomap`, …), so running any of them from a checkout dropped a snapshot
#: directory beside `pyproject.toml` — the exact defect `civic reproduce` was corrected for once
#: already, and it came back nine times because the rule lived in prose and every new builder wrote its
#: own literal. `/data/` is git-ignored and build-ignored whole, so a default under it needs no
#: `.gitignore` line and can never be committed by a blind `git add`.
REPRO_DIRNAME = "data/repro"

#: Where `cache rebuild` writes the lanes it cuts. A different concept from a repro build — a cache
#: base rather than one snapshot — and named here for the same reason: so no command spells it inline.
CACHES_DIRNAME = "data/caches"


def repro_out(name: str) -> Path:
    """The default `--out` for a builder, under `data/repro/<name>/`.

    Derived rather than restated, because a rule spelled out once per command is a rule that holds
    until somebody adds the tenth command. An AST guard over the CLI asserts every `--out` default
    resolves under `data/`, so a new builder that writes its own literal fails the suite rather than
    the operator's working tree.
    """
    return Path(REPRO_DIRNAME) / name


#: The provisioner's record of what a pull of this snapshot consists of (RM339): every file under
#: `data/` and the sidecar directories the remote listing named, written **before** the first
#: download rather than after the last. That order is the fix. Each file is staged through `.part` and
#: renamed only once whole, so an interrupted pull leaves nothing but whole files, and a cache holding
#: 3 of 25 chromosomes read as complete to every resolver. A record written at the end would leave the
#: same interrupted pull looking exactly like a cache provisioned before the record existed. Written
#: first, it names the 22 files that never arrived, and `snapshot_record_missing` reports them.
#:
#: **Not in `SNAPSHOT_ROOT_FILENAMES`, on purpose.** That registry is what a publish uploads and a
#: pull fetches. This file describes one machine's copy, never the published snapshot.
PULL_RECORD_FILENAME = "pull-record.json"

ENSEMBL_SUBDIR: str = "ensembl_variations"
DUCKDB_NAME: str = "ensembl_variations.duckdb"
# ClinVar reference snapshot — a second, complementary reference beside Ensembl (clinically-curated
# GRCh38 records, ~200 MB gz), stored under `<base>/clinvar/data/*.parquet` in the same layout so one
# DuckDB view shape serves both.
CLINVAR_SUBDIR: str = "clinvar"
# gnomAD gene-constraint snapshot — the third reference, and by far the smallest (one row per gene,
# single-digit MB as parquet, versus ClinVar's ~200 MB and an Ensembl slice). Small enough to ship
# offline is exactly why gene constraint gets a snapshot while allele frequency cannot.
CONSTRAINT_SUBDIR: str = "gnomad_constraint"

# ── the licence-gated caches (RM38) ─────────────────────────────────────────────────────────────
#
# The three PGx sources are the only `licensing.TERMS` entries with `commercial_use=False`, and they
# were the only ones with no cache at all — which is the *same* set, and not a coincidence worth
# leaving as one: Ensembl, ClinVar and gnomAD constraint are each snapshot-first already, so a hosted
# `enrich()` never reaches them live per request, while a hosted PGx check had exactly two options,
# fetch on the operator's own credentials or skip. Two independent reasons make that wrong for a
# service (the operator's acceptance and *personal* PharmVar key stand in for every caller's, and every
# published rate figure is per-IP so a server multiplies its callers onto one allowance), and either
# alone is enough.
#
# `clinpgx` had a builder and nothing else — no resolver, no `ensure_*` — so its snapshot was orphaned
# from the plumbing and `enrich_clinpgx` skipped silently unless handed `--snapshot` by hand.
#: The dbSNP build of the split Ensembl core served by this release.
DBSNP_HISTORY_BUILD = 157
#: Local directory for the archived rsID lookup tables.
DBSNP_HISTORY_SUBDIR = "dbsnp_history"
#: Override for the local dbSNP history snapshot.
DBSNP_HISTORY_CACHE_VAR = "JUST_DNA_DBSNP_HISTORY_CACHE"
#: Numeric old rsID to terminal merge target, under the snapshot data directory.
HISTORY_MERGED = "merged.parquet"
#: Last supported alleles by numeric rsID, under the same data directory.
HISTORY_UNSUPPORTED = "unsupported.parquet"

CLINPGX_SUBDIR: str = "clinpgx"
CPIC_SUBDIR: str = "cpic"
#: PharmVar's cache is **operator-built and inject-only**: it is fetched under a key PharmVar's terms §2
#: make personal and non-transferable, and no axis `SourceTerms` records covers passing that on, so the
#: permission is unestablished — and an unestablished permission is never a permission (`None` ≠ `False`,
#: the same rule as `share_alike`/`commercial_use`). Hence a `resolve_` and a builder here, and
#: deliberately no `download.ensure_pharmvar_snapshot` and no publish command.
PHARMVAR_SUBDIR: str = "pharmvar"

#: PubMind's cache is inject-only for a different reason and the difference is worth reading. PharmVar's
#: bytes arrive under a key whose terms bar passing it on; PubMind's arrive under **CC BY-NC-ND 4.0**
#: (answered 2026-09-28, RM320), which allows sharing the table as published but not the snapshot,
#: since decomposing and normalizing it makes adapted material. Same consequence either way: a builder and a `resolve_`, deliberately no
#: `download.ensure_pubmind_snapshot` and no HF repo, and a `pubmind publish` that exists in order to
#: refuse rather than being absent for somebody to helpfully add.
PUBMIND_SUBDIR: str = "pubmind"

#: CIViC's cache is operator-built like the two above, and for neither of their reasons — its content
#: is CC0, so nothing bars publishing it. What it lacks is a *published* snapshot to download, because
#: this workspace has not built one; the builder and the resolver pair up exactly as the others do,
#: and adding an `ensure_civic_snapshot` later needs no permission, only a repo.
CIVIC_SUBDIR: str = "civic"

#: The three caches that had a builder and nothing else (RM176). Each was reachable only by handing
#: its check an explicit path, so on a deployment that provisions caches centrally the check simply
#: never ran — the same defect `CLINPGX_SUBDIR` records one paragraph up, three more times. The
#: shapes differ from every cache above them and that is why they were skipped: two of these snapshots
#: hold no parquet at all.
#:
#: ACMG's is a **CSV**: `acmg_sf.csv` + `release.json`, no `data/`. The list is 81 gene-condition rows
#: and a parquet for it would be ceremony. Operator-built: ACMG publishes the SF v3.3 list as
#: Elsevier supplementary material, so the workbook is supplied by whoever holds a copy and the
#: permission to republish these bytes is unestablished — not refused like PharmVar's, not granted
#: like STRchive's.
ACMG_SUBDIR: str = "acmg_sf"

#: Per-score materializations, populated only by enrich.
PGS_SUBDIR: str = "pgs"

#: The GWAS Catalog lane (RM607): one dated EBI release's curated associations, with each study's
#: ancestry folded in, and the Ensembl genomic contexts reduced to whether a variant lies inside a
#: gene. Both payload files keep the names the release folder gives them (PROPOSAL_0_14_PT2 § 1), so
#: a reader and the folder they came from say the same thing.
GWAS_CATALOG_ASSOCIATIONS_FILE: str = "associations.parquet"
GWAS_CATALOG_CONTEXTS_FILE: str = "genomic-contexts.parquet"
GWAS_CATALOG_SUBDIR: str = "gwas_catalog"
GWAS_CATALOG_CACHE_VAR: str = "JUST_DNA_GWAS_CATALOG_CACHE"

#: Directory for the host's IPD-IMGT/HLA allele-name snapshot under the cache base.
IPD_IMGT_HLA_SUBDIR: str = "ipd_imgt_hla"
#: Environment variable that selects the host's IPD-IMGT/HLA snapshot directory.
IPD_IMGT_HLA_CACHE_VAR: str = "JUST_DNA_IPD_IMGT_HLA_CACHE"

#: STRchive's is a **JSON catalogue**: `STRchive-loci.json` + `release.json`, also no `data/`. It is
#: the upstream file verbatim beside the provenance of the fetch, because a repeat catalogue is read
#: whole rather than queried. MIT-licensed, so unlike the two beside it this one may be published.
STRCHIVE_SUBDIR: str = "strchive"

#: The regulator drug labels are a **second** ClinPGx archive with its own release cadence, so they
#: get their own cache rather than a table inside `clinpgx/`: `drugLabels.zip` and
#: `summaryAnnotations.zip` do not refresh in lockstep, and one directory holding both would date the
#: pair from whichever was built last. Same CC BY-SA terms as the annotation lane, so publishable on
#: the same grounds, and `LICENSE.txt` travels with it for the same reason.
DRUG_LABELS_SUBDIR: str = "drug_labels"

#: MANE's cache is a reference table rather than an annotation source: one agreed transcript per
#: protein-coding gene, plus the list of the ones MANE deliberately has no answer for and the list of
#: the ones whose Select accession has moved. Operator-built like the three above it, and for a fourth
#: reason again — NCBI states a *policy* rather than a licence, so whether a snapshot of these bytes
#: may be published is unestablished, and an unestablished permission is not a permission. Build one
#: with `mane build --download`.
MANE_SUBDIR: str = "mane"

#: Open Targets' cache (0.8, RM333) is a **trimmed** cut of one Platform release (26.09): the GWAS
#: credible sets and their members, the locus-to-gene scores, the GWAS-left × molecular-QTL-right
#: colocalisations, and every variant's per-transcript consequences, flattened to parquet so the
#: runtime pass reads it with duckdb. The release is marked CC0, so publishing it is not barred, and
#: since RM408 it has a repository: `cache rebuild --only opentargets --publish` publishes it and
#: `cache pull --only opentargets` pulls it (~5.5 GB, against ~22 GB downloaded to build one with
#: `opentargets build`).
OPENTARGETS_SUBDIR: str = "opentargets"

#: MITOMAP's cache is a **parquet** snapshot cut from the source's own `pg_dump` (RM171): the two
#: curated variant tables, their citation links and the reference records, out of a 6.76 M-line file
#: whose other hundred tables this tier has no use for. CC BY 3.0 with commercial use stated free, so
#: unlike the four caches above it this one may be published — the licence grants redistribution
#: outright, and what was missing was plumbing rather than permission.
MITOMAP_SUBDIR: str = "mitomap"

#: The first **derived** cache, a lane that is not a download (RM171; `ensembl_rsid_index` is the second). Its acquire
#: stage is *both parents on disk*: it is the join of the MITOMAP snapshot against the ClinVar chrMT
#: parquet, and it exists as a snapshot rather than as a computation inside `draft` so the increment
#: has an identity a currency check can talk about. Its `release.json` pins both parents, which is
#: what makes a ClinVar rebuild without a child rebuild a detectable stale child rather than a silent
#: one. Not published: a pulled child would carry pins for parents the puller does not have.
MITOMAP_MISS_SUBDIR: str = "mitomap_miss"

#: AlphaGenome's AVI scores, re-encoded (RM191). The **only lane the tier cannot acquire for itself**:
#: the artifact is 88.5 GB behind a sign-in whose eligibility clause bars whole classes of holder
#: (ALPHAGENOME_ATLAS.md § 2.1), so `alphagenome build --input` reads a file the operator downloaded
#: and there is no `rebuild` adapter to run without one. Its licence class is also the one thing about
#: it that is *unknown* rather than permissive — RM195 — so `commercial_use` is `None` and nothing
#: publishes it.
ALPHAGENOME_AVI_SUBDIR: str = "alphagenome_avi"

#: ClinGen's ClinVar-GKM, cut to the indels (RM305): the alleles whose placement is in doubt, each with
#: its VRS id, its SPDI and its gnomAD-style VCF spelling, joined to the ClinVar variation and rsID that
#: name it. A **witness**, not a source of calls: clinical significance still comes from the `clinvar`
#: lane, and this one is read only to ask where an indel sits. CC0 over ClinGen's transformation of
#: public-domain ClinVar, so it may be published.
CLINVAR_GKM_SUBDIR: str = "clinvar_gkm"

#: The second **derived** cache (0.9, RM431 ask 4): the Ensembl split core's rsIDs, each with the
#: `(chrom, start)` it sits at, sorted by rsID so a lookup by rsID reads a row group or two instead of
#: the core's whole `id` column (about 6.1 GB, which no row group prunes). Built from the core on disk by
#: `cache rebuild --only ensembl_rsid_index`, never pulled and never published: its `release.json` pins
#: the core it indexes, and `resolver.lookup_loci` reads it only beside that core.
ENSEMBL_RSID_INDEX_SUBDIR: str = "ensembl_rsid_index"


# ── The override variables, one per lane, plus the shared base ──────────────────────────────────
# Named here rather than as a literal inside each resolver (S89, RM184), so `caches.CACHE_LANES`
# can carry the variable that steers a lane as a field — `env_var` — and a consumer generating a
# `.env.template`, clearing its test environment, or auditing which caches were provisioned by
# variable reads the registry. The base moves every lane's default directory. The answer store
# also lives under that base, but its own override points to a private SQLite file outside the lanes.
CACHE_BASE_VAR: str = "JUST_DNA_PIPELINES_CACHE_DIR"
#: Environment variable that selects the live answer store path. An empty value disables it.
ANSWER_STORE_VAR = "JUST_DNA_ANSWER_STORE"
#: SQLite filename used for the live answer store under the cache base.
ANSWER_STORE_FILENAME = "live-answers.sqlite3"
ENSEMBL_CACHE_VAR: str = "JUST_DNA_ENSEMBL_CACHE"
CLINVAR_CACHE_VAR: str = "JUST_DNA_CLINVAR_CACHE"
CONSTRAINT_CACHE_VAR: str = "JUST_DNA_GNOMAD_CONSTRAINT_CACHE"
CLINPGX_CACHE_VAR: str = "JUST_DNA_CLINPGX_CACHE"
CPIC_CACHE_VAR: str = "JUST_DNA_CPIC_CACHE"
PHARMVAR_CACHE_VAR: str = "JUST_DNA_PHARMVAR_CACHE"
PUBMIND_CACHE_VAR: str = "JUST_DNA_PUBMIND_CACHE"
CIVIC_CACHE_VAR: str = "JUST_DNA_CIVIC_CACHE"
ACMG_CACHE_VAR: str = "JUST_DNA_ACMG_CACHE"
PGS_CACHE_VAR: str = "JUST_DNA_PGS_CACHE"
STRCHIVE_CACHE_VAR: str = "JUST_DNA_STRCHIVE_CACHE"
DRUG_LABELS_CACHE_VAR: str = "JUST_DNA_DRUG_LABELS_CACHE"
MANE_CACHE_VAR: str = "JUST_DNA_MANE_CACHE"
MITOMAP_CACHE_VAR: str = "JUST_DNA_MITOMAP_CACHE"
MITOMAP_MISS_CACHE_VAR: str = "JUST_DNA_MITOMAP_MISS_CACHE"
ALPHAGENOME_AVI_CACHE_VAR: str = "JUST_DNA_ALPHAGENOME_AVI_CACHE"
CLINVAR_GKM_CACHE_VAR: str = "JUST_DNA_CLINVAR_GKM_CACHE"
OPENTARGETS_CACHE_VAR: str = "JUST_DNA_OPENTARGETS_CACHE"
ENSEMBL_RSID_INDEX_CACHE_VAR: str = "JUST_DNA_ENSEMBL_RSID_INDEX_CACHE"


_PARQUET_MAGIC = b"PAR1"


def parquet_footer_ok(path: Path) -> bool:
    """A complete parquet begins and ends with the `PAR1` magic. A truncated/interrupted download —
    the common cache-corruption mode — is missing its footer, which is what makes DuckDB blow up with
    "No magic bytes found at end of file". Reads only 4 bytes from each end.

    Here rather than in `download` because a resolver judges a recorded file by it too (RM339), and
    this module never imports the network tier."""
    with inspecting(path):
        if not stat.S_ISREG(file_mode(path)) or path.stat().st_size < 8:
            return False
        with path.open("rb") as fh:
            if fh.read(4) != _PARQUET_MAGIC:
                return False
            fh.seek(-4, 2)
            return fh.read(4) == _PARQUET_MAGIC


def _file_list(value: object) -> TypeGuard[list[str]]:
    return isinstance(value, list) and all(isinstance(f, str) for f in value)


def snapshot_record_missing(cache_dir: Path) -> list[str] | None:
    """The files `cache_dir`'s pull record names that are absent or truncated, or `None` with no record.

    Three answers, and a caller branches on all three (RM339). `[]`: the pull that wrote the record
    finished, so the cache is complete. A non-empty list: a pull was planned and did not finish, so the
    cache is **not** a snapshot yet, and these are what it lacks. `None`: no record, so nothing here can
    say. That is a cache built locally, or one pulled before the record existed; the resolvers treat
    it as they always did, and the provisioner compares it with the remote listing once.

    A malformed record is `None` with a warning. A filesystem error withholds the judgement. The provisioner rewrites it on
    its next pull, and refusing a whole cache over its bookkeeping would cost a reader its snapshot.
    """
    path = Path(cache_dir) / PULL_RECORD_FILENAME
    if not stat.S_ISREG(file_mode(path)):
        return None
    try:
        with inspecting(path):
            payload: JsonDict = json.loads(path.read_text(encoding="utf-8"))
        files = payload["files"]
    except (UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError) as exc:
        logger.warning("Could not read %s (%s); treating the cache as unrecorded.", path, exc)
        return None
    if not _file_list(files):
        logger.warning("%s names no file list; treating the cache as unrecorded.", path)
        return None
    return [name for name in files if not parquet_footer_ok(Path(cache_dir) / name)]


#: Every pulled lane's HuggingFace dataset repository, by lane name: the **one** place a repo id is
#: spelled (RM384). Each lane's fsspec prefix (`download.SNAPSHOT_REPO_PREFIXES`), each publisher default
#: (`upload.DEFAULT_*_REPO_ID`) and each lane's `CacheLane.publish_repo` is derived from it. Before
#: RM384 every repo was written twice, as a repo id in `upload.py` and inside a prefix in `download.py`, with
#: nothing tying the pair, and the Ensembl lane had only the private prefix, so a consumer pinning
#: `manifest.compilation.ensembl_reference` (`org/repo@<rev>`) took the `org/repo` half by stripping
#: `datasets/` and `/data` off it (S130). The keys equal the lanes in `caches.CACHE_LANES` with an
#: `ensure` and no per-host acquisition, asserted by test. An AST walk refuses a snapshot repo id
#: written as a literal anywhere else. An on-demand fallback belongs on the lane as `mirror_repo`.
#: Here rather than in `download` because both the provisioner and the publisher read it, and this is
#: the leaf they both import: the publisher must not load the resolver stack to name a repo.
#:
#: Ensembl's is the split release since RM372: prepare-annotations publishes dbSNP 157 / VEP 116 as a
#: **separate** repo, one row per ALT, left-aligned indels, with a `manifest.json` (release id,
#: per-file sha256) and no `release.json`. The old repo, `just-dna-seq/ensembl_variations`, is no
#: longer written and keeps the same file names, which is why a warm cache compares its pull record's
#: repo with this one. This tier pulls it and never publishes it.
SNAPSHOT_REPO_IDS: dict[str, str] = {
    "ensembl": "just-dna-seq/ensembl_variations_split",
    "clinvar": "just-dna-seq/clinvar",
    "constraint": "just-dna-seq/gnomad_constraint",
    "dbsnp_history": "just-dna-seq/dbsnp_history",
    "clinpgx": "just-dna-seq/clinpgx",
    "cpic": "just-dna-seq/cpic",
    "drug_labels": "just-dna-seq/clinpgx_drug_labels",
    "gwas_catalog": "just-dna-seq/gwas_catalog",
    "civic": "just-dna-seq/civic",
    "strchive": "just-dna-seq/strchive",
    "mitomap": "just-dna-seq/mitomap",
    "alphagenome_avi": "just-dna-seq/alphagenome_avi",
    "clinvar_gkm": "just-dna-seq/clinvar_gkm",
    "gtex_eqtl": "just-dna-seq/gtex_eqtl",
    "opentargets": "just-dna-seq/opentargets",
}


#: The pull-record key a repo switch writes beside `repo` while it is under way (RM372): the repo the
#: cache's bytes came from until the switch finishes. The provisioner drops it once every file is the
#: new repo's, so a switch interrupted half-way still reads as a cache of the old repo.
PULL_RECORD_REPLACING_KEY = "replacing"


def pull_record_repo(cache_dir: Path) -> str | None:
    """The repo `cache_dir`'s bytes were pulled from, by its pull record, or `None` when it says none.

    During an unfinished repo switch that is the repo being replaced (`PULL_RECORD_REPLACING_KEY`),
    not the one the record names: some files are still the old repo's, and nothing but the record can
    say so when no `manifest.json` attests them. `None` covers no record, an unreadable one, and one
    written before the repo was recorded: none of them states another repo, so none is taken for one.
    Since the Ensembl lane moved to a new repo **under the same file names**, this is what tells a cache
    of the old release from one of the new where no manifest is present.
    """
    path = Path(cache_dir) / PULL_RECORD_FILENAME
    if not stat.S_ISREG(file_mode(path)):
        return None
    try:
        with inspecting(path):
            payload = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None
    if not isinstance(payload, dict):
        return None
    for key in (PULL_RECORD_REPLACING_KEY, "repo"):
        repo = payload.get(key)
        if isinstance(repo, str) and repo.strip():
            return repo
    return None


def pulled_from(cache_dir: Path, repo: str) -> str | None:
    """The repo `cache_dir` was pulled from when its pull record names one other than `repo`, else `None`.

    The one answer to "is this cache another repo's snapshot", for the provisioner and for `cache pull`.
    A cache that names no repo is not another repo's: only a record naming one is evidence.
    """
    recorded = pull_record_repo(cache_dir)
    return recorded if recorded is not None and recorded != repo else None


# ── a snapshot's per-file manifest (RM372) ──────────────────────────────────────────────────────


#: The manifest-group warnings already said in this process: a manifest is read many times per lookup
#: (`core_pin`, `manifest_coverage`, `ensembl_group_dir`), and one unread field is one finding, said once.
_SAID: set[str] = set()


def _warn_once(template: str, *args: object) -> None:
    """`logger.warning(template, *args)`, the first time this process would say that message."""
    message = template % args
    if message not in _SAID:
        _SAID.add(message)
        logger.warning(template, *args)


class SnapshotManifestFile(BaseModel):
    """One file `manifest.json` attests: its path under the snapshot root, its size and its sha256.

    Unstated is `None`, and a `None` size or digest attests nothing. Keys this reader does not type are
    dropped rather than carried (`extra="ignore"`), so nothing downstream can read one untyped.
    """

    model_config = ConfigDict(extra="ignore", populate_by_name=True)

    path: str
    group: str | None = None
    chrom: str | None = None
    rows: int | None = None
    size: int | None = Field(default=None, alias="bytes")
    sha256: str | None = None


class SnapshotManifestGroup(BaseModel):
    """One optional column group a split Ensembl release publishes under `groups/<name>/` (RM437).

    Typed for what the provisioner acts on: the group's `licence`, the sentence the declared-use gate
    reads its licensor from (`licensing.snapshot_group_terms`). `description`, `default` and
    `per_transcript` are carried for a reader that names a group to its operator; the column list is
    the builder's own and is dropped (`extra="ignore"`).
    """

    model_config = ConfigDict(extra="ignore")

    name: str | None = None
    description: str | None = None
    licence: str | None = None
    default: bool | None = None
    per_transcript: bool | None = None


class SnapshotManifest(BaseModel):
    """prepare-annotations' `manifest.json`, the record its Ensembl release carries instead of `release.json`.

    Typed for the five things a reader here acts on: which release (`release_id`), when it was cut,
    the layout version, the files it attests, and since RM437 the optional column `groups` it publishes
    beside the core (name → its record, licence included). The core is not a group: it is the `data/`
    payload every pull takes, and the manifest's own `files` tag it `core`. The rest of the file (the
    VEP header, the core columns, per-chromosome counts) is the builder's own and is not read here.
    """

    model_config = ConfigDict(extra="ignore")

    release_id: str | None = None
    layout_version: int | None = None
    built_at: str | None = None
    groups: dict[str, SnapshotManifestGroup] | None = None
    files: list[SnapshotManifestFile] | None = None

    @field_validator("groups", mode="before")
    @classmethod
    def _groups_member_by_member(cls, value: object) -> object:
        """`groups` read group by group and field by field, so no group costs the core (review round 1, item 3).

        Read whole, one group field of a kind this reader does not type (`default: "auto"`, a structured
        `licence`) failed the whole manifest, and the core's release, coverage and pin went with it. Now
        that field alone reads as unstated, with a warning naming it; a group record that is not an object
        keeps its name with nothing stated, so it is never "no such group", and a licence not read is no
        licence, which never admits (`licensing.snapshot_group_terms`). `groups` that are not a map are
        unstated, with a warning.
        """
        if value is None:
            return None
        if not isinstance(value, dict):
            _warn_once("The snapshot manifest's groups are not a map of name to record; read as unstated.")
            return None
        read: dict[object, dict[str, object]] = {}
        for name, record in value.items():
            if not isinstance(record, dict):
                _warn_once(
                    "The snapshot manifest's %s group is not an object; read with nothing stated.", name
                )
                read[name] = {}
                continue
            bad = []
            for key, field_value in record.items():
                try:
                    SnapshotManifestGroup.model_validate({key: field_value})
                except ValidationError:
                    bad.append(str(key))
            if bad:
                _warn_once(
                    "The snapshot manifest's %s group: %s do not fit; read as unstated.",
                    name,
                    ", ".join(sorted(bad)),
                )
            read[name] = {key: field_value for key, field_value in record.items() if str(key) not in bad}
        return read

    def entry(self, relative: str) -> SnapshotManifestFile | None:
        """The attestation for `relative` (`data/<name>`), or `None` when the manifest names no such file."""
        return next((f for f in self.files or () if f.path == relative), None)

    def group_files(self, group: str) -> list[SnapshotManifestFile]:
        """Every file the manifest attests for `group`, in the manifest's order (RM437)."""
        return [f for f in self.files or () if f.group == group]


def read_snapshot_manifest(path: Path) -> SnapshotManifest | None:
    """The manifest at `path` (a file), or `None` when it is absent or cannot be read whole.

    A malformed manifest attests nothing. A filesystem failure raises LaneInspectionError with the path.
    """
    path = Path(path)
    if not stat.S_ISREG(file_mode(path)):
        return None
    try:
        with inspecting(path):
            return SnapshotManifest.model_validate_json(path.read_text(encoding="utf-8"))
    except (ValueError, ValidationError) as exc:
        logger.warning("Could not read %s (%s); it attests no file.", path, type(exc).__name__)
        return None


def manifest_attests(manifest: SnapshotManifest, relative: str, local: Path) -> bool:
    """Whether `local` is the file `manifest` states for `relative`, by size and then by sha256.

    The full check, for the provisioner, which already pays for the bytes. The size comparison comes
    first so a file of another release costs a `stat`, not a hash.
    """
    entry = manifest.entry(relative)
    if entry is None or entry.size is None or not entry.sha256 or not stat.S_ISREG(file_mode(local)):
        return False
    with inspecting(local):
        if local.stat().st_size != entry.size:
            return False
        return sha256_file(local).removeprefix("sha256:") == entry.sha256.removeprefix("sha256:").lower()


#: Why a cache its manifest disagrees with is withheld, one sentence per direction (RM372). Pairwise
#: distinct on purpose: a file of another release is removed or re-fetched, a missing one is fetched,
#: and an operator told the wrong one does the wrong thing (`@answered-is-not-absent`).
MANIFEST_MIXED_REASON = "it mixes releases or holds a file of another one"
MANIFEST_INCOMPLETE_REASON = "the snapshot is incomplete"


@dataclass(frozen=True)
class ManifestCoverage:
    """How a cache's `data/` meets its own `manifest.json`, in both directions (RM372).

    `unattested`: payload files present that the manifest does not name, or names at another size,
    so another release's. `absent`: files the manifest attests under `data/` that are not there, so
    the snapshot is incomplete. Either one withholds the whole cache; neither is a guess about the
    other. Files outside `data/` (prepare-annotations' `groups/*`) are pulled only when selected and
    checked by `ensembl_group_dir` (RM437), so they are not counted as absent here.
    """

    unattested: tuple[str, ...]
    absent: tuple[str, ...]

    @property
    def whole(self) -> bool:
        """Every payload file is attested and every attested `data/` file is present."""
        return not self.unattested and not self.absent


def manifest_coverage(cache_dir: Path) -> ManifestCoverage | None:
    """How `cache_dir`'s `data/*.parquet` meets its `manifest.json`, or `None` with no manifest.

    Three answers (RM372). `None`: no manifest, so nothing here can say which release each file is
    (the old repo published none) and a reader treats the cache as it always did. `whole`: every
    payload file is one the manifest names at the size it states, and every file it attests under
    `data/` is present. Otherwise the cache is **withheld whole**, never merged and never read in
    part: old chrMT beside new chr21 answered rsIDs and nothing complained, and 12 of 25 attested
    files with no pull record were served as the release. A manifest present and unreadable attests
    nothing, so every payload file is unattested and none is counted absent.

    **Read time compares the manifest's `bytes`, never its sha256.** Hashing 14.5 GB on every enrich
    is not a read; a size is a `stat`, and every core file of the two releases differs in size. The
    sha256 is compared where the bytes are already being paid for, by the provisioner
    (`manifest_attests`), which never keeps a file the manifest does not attest by digest.
    """
    cache_dir = Path(cache_dir)
    path = cache_dir / SNAPSHOT_MANIFEST_FILENAME
    if not stat.S_ISREG(file_mode(path)):
        return None
    manifest = read_snapshot_manifest(path)
    data_dir = cache_dir / SNAPSHOT_DATA_DIRNAME
    payload = sorted(parquet_files(data_dir))
    unattested = []
    for local in payload:
        relative = f"{SNAPSHOT_DATA_DIRNAME}/{local.name}"
        entry = manifest.entry(relative) if manifest is not None else None
        if entry is None or entry.size is None or local.stat().st_size != entry.size:
            unattested.append(relative)
    attested = (
        sorted(f.path for f in (manifest.files or ()) if f.path.startswith(f"{SNAPSHOT_DATA_DIRNAME}/"))
        if manifest is not None
        else []
    )
    absent = [relative for relative in attested if not stat.S_ISREG(file_mode(cache_dir / relative))]
    return ManifestCoverage(tuple(unattested), tuple(absent))


def _named(files: tuple[str, ...]) -> str:
    return ", ".join(files[:5]) + (", …" if len(files) > 5 else "")


def _withheld_by_manifest(cache_dir: Path) -> bool:
    """Whether `cache_dir`'s own manifest withholds it; logs each direction with its own reason and fix."""
    coverage = manifest_coverage(cache_dir)
    if coverage is None or coverage.whole:
        return False
    if coverage.unattested:
        logger.warning(
            "The snapshot at %s holds %d file(s) its %s does not attest (%s): %s. Withheld whole "
            "rather than read: run `just-dna-enricher cache pull` to re-fetch what the manifest names.",
            cache_dir,
            len(coverage.unattested),
            SNAPSHOT_MANIFEST_FILENAME,
            _named(coverage.unattested),
            MANIFEST_MIXED_REASON,
        )
    if coverage.absent:
        logger.warning(
            "The snapshot at %s lacks %d file(s) its %s attests (%s): %s. Withheld whole rather than "
            "read in part, which would answer the missing files' rsIDs as absent: run `just-dna-enricher "
            "cache pull` to fetch them.",
            cache_dir,
            len(coverage.absent),
            SNAPSHOT_MANIFEST_FILENAME,
            _named(coverage.absent),
            MANIFEST_INCOMPLETE_REASON,
        )
    return True


def ensembl_release_label(reference: Path) -> str | None:
    """The release an Ensembl snapshot states: `release.json`'s `dataset`, else `manifest.json`'s `release_id`.

    The lane's own label (`CacheLane.release_label`, `@the-reporter-cannot-compose-a-lanes-label`),
    because the split repo states its release only in its manifest. `None` when the snapshot states
    neither, which the old repo's never did: an unknown, withheld rather than guessed. A `.duckdb`
    pointed at directly states nothing either.
    """
    reference = Path(reference)
    if not stat.S_ISDIR(file_mode(reference)):
        return None
    readable_file(reference / RELEASE_FILENAME)
    stated = snapshot_release_label(reference)
    if stated is not None:
        return stated
    manifest = read_snapshot_manifest(reference / SNAPSHOT_MANIFEST_FILENAME)
    label = (manifest.release_id or "").strip() if manifest is not None else ""
    return label or None


# ── the split release's optional groups (RM437) ─────────────────────────────────────────────────

#: The directory a split Ensembl snapshot's optional column groups sit in, one subdirectory per group,
#: a sibling of `data/` (RM437). The enricher's name and not the format tier's: only this lane has
#: groups, and only the provisioner and `ensembl_group_dir` spell it.
ENSEMBL_GROUPS_DIRNAME = "groups"

#: What a split manifest's `files` call the `data/` payload. Never a group name: the core is pulled
#: always, and naming it as a group is refused with `CORE_IS_NOT_A_GROUP`.
ENSEMBL_CORE_GROUP = "core"

#: The refusal for `core` named as a group, pinned by a test (`@warning-text-is-api`).
CORE_IS_NOT_A_GROUP = (
    "`core` is not a group name: the core (data/) is always pulled, and a group selection names only the "
    "optional groups beside it."
)

#: The pull-record key naming the groups a pull took (RM437): group name → `{"release_id", "files",
#: "declared_use"}`. `release_id` is the manifest release the group's files were attested against, and
#: is `null` while that group's pull is under way, so an interrupted one is never taken for current.
#: `declared_use` is the declaration the group was admitted under, which a later pull of the lane reads
#: when its own is `unstated` (`licensing.effective_declared_use`'s rule, applied to a cache). Every
#: writer of the record carries this key over, because the selection is sticky: a later `ensure` of the
#: lane re-pulls these groups when the core's release moves.
PULL_RECORD_GROUPS_KEY = "groups"


class EnsemblGroupReleaseError(FileNotFoundError):
    """A split Ensembl snapshot's group is not attested to be the core's release, so it may not be read (RM437).

    A group joins the core on `(chrom, row_idx)`, which holds within one `release_id` only, so a group
    of another release (or of an unknown one) joins to the wrong variants silently. Raised by
    `ensembl_group_dir`, which every reader of a group takes its path from. A `FileNotFoundError`, as
    the lane's other could-not-use errors are: the usable group is not on disk.
    """


def pulled_groups(ensembl_cache: Path) -> dict[str, JsonDict]:
    """The groups `ensembl_cache`'s pull record names, by name (`PULL_RECORD_GROUPS_KEY`); `{}` with none.

    An absent record, and one naming no groups, answer `{}`. **A record that is there and cannot be read
    raises `EnsemblGroupReleaseError`** (review round 1, item 3): one that is not UTF-8 or not JSON, not an
    object, whose `groups` is not an object, or with a group entry that is not one. Read as no groups, it
    ended a sticky selection silently, since the next pull rewrote it without them, and the guard blamed a
    group "not taken by a pull"; nothing can say which groups it held, so nothing reads past it.
    """
    if not is_directory(Path(ensembl_cache), EnsemblGroupReleaseError):
        return {}  # a `.duckdb` handed as the cache, or nothing there: no pull record, and no groups
    path = Path(ensembl_cache) / PULL_RECORD_FILENAME
    try:
        payload = json.loads(path.read_bytes().decode("utf-8"))
    except FileNotFoundError:
        return {}
    except OSError as exc:
        raise EnsemblGroupReleaseError(str(LaneInspectionError(path, exc))) from exc
    except ValueError as exc:  # UnicodeDecodeError and JSONDecodeError are both ValueErrors
        raise _unreadable_pull_record(path, f"{type(exc).__name__}: {exc}") from exc
    if not isinstance(payload, dict):
        raise _unreadable_pull_record(path, "it is not a JSON object")
    groups = payload.get(PULL_RECORD_GROUPS_KEY)
    if groups is None:
        return {}
    if not isinstance(groups, dict) or not all(isinstance(entry, dict) for entry in groups.values()):
        raise _unreadable_pull_record(path, f"its {PULL_RECORD_GROUPS_KEY!r} is not a map of group to record")
    return {str(name): entry for name, entry in groups.items()}


def _unreadable_pull_record(path: Path, why: str) -> EnsemblGroupReleaseError:
    """The refusal for a pull record that is there and cannot be read: what is wrong, and the remedy."""
    return EnsemblGroupReleaseError(
        f"The pull record at {path} is there and could not be read ({why}), so nothing says which groups a pull "
        f"took or which release each is. Move it aside and re-pull the lane with the groups you want "
        f"(`just-dna-enricher cache pull --only ensembl --groups NAME[,NAME]`)."
    )


def _unnamed_group_files(cache: Path, group: str, manifest: SnapshotManifest | None) -> list[str]:
    """The parquet files under `groups/<group>/` that `manifest` does not attest for the group, by path."""
    directory = Path(cache) / ENSEMBL_GROUPS_DIRNAME / group
    attested = {f.path for f in manifest.group_files(group)} if manifest is not None else set()
    present = (
        f"{ENSEMBL_GROUPS_DIRNAME}/{group}/{p.name}"
        for p in parquet_files(directory, EnsemblGroupReleaseError)
    )
    return sorted(relative for relative in present if relative not in attested)


def ensembl_group_dir(ensembl_cache: Path, group: str) -> Path:
    """The directory of a split Ensembl snapshot's `group`, once its release is attested to be the core's (RM437).

    **The path and the check are one call**, so no reader spells the layout and none reads a group
    without the check. The core's release is its `manifest.json`'s `release_id`, the record that
    attests the core's files; the group's is the one its pull recorded. Eight refusals, each its own
    sentence (`@answered-is-not-absent`), all `EnsemblGroupReleaseError`: the pull record is there and
    cannot be read (`pulled_groups`), it names no such group (absent, or placed by hand), the group's pull
    did not finish, the core states no release, the two releases differ, the manifest states no size for
    a file it attests for the group (the publisher's to fix: no pull can fetch such a file, review round 2,
    H), an attested file is missing or of another size, and a parquet there is not one the manifest names
    for the group (the last two compared by size, as the core is read). `core` itself raises `ValueError`
    (`CORE_IS_NOT_A_GROUP`).
    """
    if group == ENSEMBL_CORE_GROUP:
        raise ValueError(CORE_IS_NOT_A_GROUP)
    cache = Path(ensembl_cache)
    directory = cache / ENSEMBL_GROUPS_DIRNAME / group
    entry = pulled_groups(cache).get(group)
    if entry is None:
        raise EnsemblGroupReleaseError(
            f"The {group} group at {directory} was not taken by a pull of this cache (its "
            f"{PULL_RECORD_FILENAME} names no such group), so nothing says which release it is. Pull it "
            f"with `just-dna-enricher cache pull --only ensembl --groups {group}`."
        )
    recorded = entry.get("release_id")
    if not isinstance(recorded, str) or not recorded:
        raise EnsemblGroupReleaseError(
            f"The {group} group at {directory} is a pull that did not finish, so its files may be of two "
            f"releases. Re-run `just-dna-enricher cache pull --only ensembl` to finish it."
        )
    with inspecting(cache, EnsemblGroupReleaseError):
        manifest = read_snapshot_manifest(cache / SNAPSHOT_MANIFEST_FILENAME)
    core = (manifest.release_id or "").strip() if manifest is not None else ""
    if not core:
        raise EnsemblGroupReleaseError(
            f"The Ensembl cache at {cache} states no release in its {SNAPSHOT_MANIFEST_FILENAME}, so the "
            f"{group} group (release {recorded}) cannot be matched to its core. Re-run "
            f"`just-dna-enricher cache pull --only ensembl`."
        )
    if recorded != core:
        raise EnsemblGroupReleaseError(
            f"The {group} group at {directory} is release {recorded} and the core beside it is {core}: a "
            f"group joins the core on (chrom, row_idx), which holds within one release only. Re-run "
            f"`just-dna-enricher cache pull --only ensembl` to re-pull it."
        )
    # The directory as the manifest attests it, both directions and by size (a `stat`, as
    # `manifest_coverage` reads the core). Three refusals with three remedies: a file the manifest states
    # no size for is the publisher's (no pull can fetch it: `manifest_attests` attests nothing without a
    # size); an attested file missing or of another size is re-pulled; a parquet the manifest does not
    # name is no pull's to remove, so it is moved aside (the core's foreign-file warning says the same).
    # Each withholds the group whole.
    attested = {f.path: f.size for f in manifest.group_files(group)} if manifest is not None else {}
    unsized = sorted(relative for relative, size in attested.items() if size is None)
    if unsized:
        raise EnsemblGroupReleaseError(
            f"The {group} group at {directory} is recorded as release {core}, but its "
            f"{SNAPSHOT_MANIFEST_FILENAME} states no size for {len(unsized)} file(s) it attests "
            f"({_named(tuple(unsized))}), so no reader can check them and no pull can fetch them: a re-pull "
            f"cannot clear this. The snapshot's publisher must state each file's size (`bytes`) in its "
            f"{SNAPSHOT_MANIFEST_FILENAME}."
        )
    with inspecting(directory, EnsemblGroupReleaseError):
        differing = [
            relative
            for relative, size in sorted(attested.items())
            if not readable_file(cache / relative) or (cache / relative).stat().st_size != size
        ]
    if differing:
        raise EnsemblGroupReleaseError(
            f"The {group} group at {directory} is recorded as release {core}, but {len(differing)} file(s) its "
            f"{SNAPSHOT_MANIFEST_FILENAME} attests are missing there or of another size "
            f"({_named(tuple(differing))}). Re-run `just-dna-enricher cache pull --only ensembl` to re-pull it."
        )
    unnamed = _unnamed_group_files(cache, group, manifest)
    if unnamed:
        raise EnsemblGroupReleaseError(
            f"The {group} group at {directory} holds {len(unnamed)} parquet file(s) its "
            f"{SNAPSHOT_MANIFEST_FILENAME} does not name for the group ({_named(tuple(unnamed))}), so it is "
            f"not one release. No pull removes a file it did not put there: move them aside."
        )
    return directory


def load_env(override: bool = False) -> str | None:
    """Load the nearest `.env` (walking up from CWD) into `os.environ`, so cache paths can be set there.
    Returns the loaded path, or None.

    **Every variable in the file is exported.** Only call this if the host wants that effect.
    Credentials (RM301, S124) and cache locations (RM710) use `env_value`, which exports nothing.
    """
    env_path = find_dotenv(usecwd=True)
    if env_path:
        load_dotenv(env_path, override=override)
        return env_path
    return None


def env_value(var: str) -> str | None:
    """One variable, from the process environment or else the nearest `.env`, **without exporting the file**.

    This is how a credential is read where it is used (`@credential-where-read`). The precedence is
    `load_env`'s: `override=False` keeps a variable that is present, so an exported value wins over the
    file, and an exported empty string stays empty. The difference is that nothing is written into
    `os.environ`. RM301 (S124): every client used to call `load_env()`, which copied the *whole* `.env`
    into the host's environment. A host that reports which layer each of its own settings came from
    then saw every file value as an exported shell variable.

    The file is found per call, walking up from the CWD, like `load_env`. `None` means neither source
    names the variable. An empty string means one of them sets it empty.
    """
    if var in os.environ:
        return os.environ[var]
    path = find_dotenv(usecwd=True)
    if not path:
        return None
    # dotenv_values forces override=True, so an earlier line would beat an export inside
    # ${VAR}. Use load_env's precedence for interpolation too, stopping before the export.
    return DotEnv(path, encoding="utf-8", override=False).dict().get(var)


def answer_store_path(explicit: Path | None = None) -> Path | None:
    """An explicit file or existing directory, then the setting (empty disables), then the cache base."""
    if explicit is not None:
        return explicit
    value = _cache_value(ANSWER_STORE_VAR, load_dotenv_file=True)
    if value == "":
        return None
    if value is not None:
        return Path(value)
    base = _cache_value(CACHE_BASE_VAR, load_dotenv_file=True) or user_cache_dir(appname=APPNAME)
    return Path(base) / ANSWER_STORE_FILENAME


def missing_credential_reason(var: str) -> str:
    """Why `$var` is unusable — **absent** and **exported empty** are two states, not one.

    `load_env` uses ``override=False``, so a variable that is *present* is kept whatever the `.env`
    says — and an empty string is present. That makes `export FOO=` strictly stronger than deleting
    the variable, which is the opposite of what anyone expects and is the same edge the tier's own
    tests exploit deliberately (a test neutralizes a credential with `""` precisely because `delenv`
    would let the developer's `.env` refill it).

    It bites for real: a shell that ran a snippet whose placeholder was edited out — `export
    PHARMVAR_API_KEY=` — reports *no key* for the rest of the session on a machine whose `.env` holds
    a working one, and nothing in the message says why. So the two readings are named separately and
    the empty one carries its own remedy, because `unset` and "go and get a key" are different
    actions (`@rsid-absent-two-readings` is the same rule about a different absence).
    """
    value = os.getenv(var)
    if value is None and env_value(var) == "":
        return (
            f"${var} is set EMPTY in the `.env` beside the working directory. Give it a value there, "
            f"or export it"
        )
    if value is None:
        return (
            f"no ${var} is set. A `.env` beside the working directory is read automatically, so "
            f"either add it there or export it"
        )
    return (
        f"${var} is set but EMPTY, and an empty exported variable outranks a `.env`: the loader uses "
        f"override=False, so it keeps a variable that is present. Run `unset {var}` — deleting it is "
        f"what lets the file supply the real one"
    )


def _cache_value(var: str, *, load_dotenv_file: bool) -> str | None:
    """Read one cache setting, respecting both the caller's switch and python-dotenv's opt-out.

    Every variable read here names a path, so a leading `~` is expanded here, once, for every reader
    (RM749). `cache status` used to expand a lane's variable itself while the resolvers read it
    literally, so one value named two directories. An empty string stays empty, and a `~` with no home
    to expand to stays as written.
    """
    # load_dotenv honours PYTHON_DOTENV_DISABLED but reading DotEnv.dict() directly bypasses it.
    disabled = os.getenv("PYTHON_DOTENV_DISABLED", "").casefold()
    if not load_dotenv_file or disabled in {"1", "true", "t", "yes", "y"}:
        value = os.getenv(var)
    else:
        value = env_value(var)
    return os.path.expanduser(value) if value is not None else None


def default_ensembl_cache_dir(*, load_dotenv_file: bool = True) -> Path:
    """The `<base>/ensembl_variations` directory, matching just-dna-lite's convention."""
    return _cache_dir(ENSEMBL_SUBDIR, load_dotenv_file=load_dotenv_file)


@LaneResolver
def resolve_ensembl_reference(
    ensembl_cache: str | Path | None = None, *, load_dotenv_file: bool = True
) -> Path | None:
    """Locate a usable Ensembl reference without downloading.

    Precedence: explicit `ensembl_cache` → ``$JUST_DNA_ENSEMBL_CACHE`` → the just-dna-lite layout
    under ``$JUST_DNA_PIPELINES_CACHE_DIR`` / platformdirs. Prefers a prebuilt
    ``ensembl_variations.duckdb``; otherwise the directory of parquet files. Returns the resolved
    path (a ``.duckdb`` file or a directory), or ``None`` if nothing is present.
    """
    candidate = ensembl_cache or _cache_value(ENSEMBL_CACHE_VAR, load_dotenv_file=load_dotenv_file)
    search_dir = (
        Path(candidate) if candidate else default_ensembl_cache_dir(load_dotenv_file=load_dotenv_file)
    )

    with inspecting(search_dir):
        if search_dir.suffix == ".duckdb" and readable_file(search_dir):
            return search_dir
        if not stat.S_ISDIR(file_mode(search_dir)):
            return None
        if _withheld_by_manifest(search_dir):
            return None
        if readable_file(search_dir / DUCKDB_NAME) or (
            parquet_directory(search_dir) is not None and not snapshot_record_missing(search_dir)
        ):
            return search_dir
    return None


def _cache_dir(subdir: str, *, load_dotenv_file: bool = True) -> Path:
    """`<base>/<subdir>`, where `<base>` is `$JUST_DNA_PIPELINES_CACHE_DIR` or the platformdirs cache.

    Every snapshot shares one base so a single just-dna-lite deployment's cache serves all of them.
    Read at call time so the nearest `.env` can change the answer without changing the host's
    environment (RM710).

    **Reading the base here fixes a whole family of "the cache is right there" reports.**
    `_resolve_parquet_cache` used to call `load_env()` inside itself, but each `resolve_*_reference`
    passes `default_*_cache_dir()` as an *argument* — evaluated before the call, therefore before the
    environment is loaded. So with the base set only in `.env`, the **first** resolve in a process
    computed its default from platformdirs and returned `None`, while every later one was correct
    (the environment was loaded by then). That asymmetry is nearly invisible and produced three
    separate bug reports: `cache pull` writing into `~/.cache` while `cache status` looked in the
    configured directory and reported *absent* right after a successful pull, `draft-panel --offline`
    refusing with "no ClinVar snapshot found" for a snapshot `cache status` called present, and a test
    module whose first skip-guard silently skipped. Reading here fixes those six resolvers and both CLI
    paths at once, because this is the one function all of them go through. As with `override=False`, a
    real environment variable — and a test's deliberately empty one — still wins.

    **`load_dotenv_file=False` has to reach here or it means nothing, and until 0.6.3 it did not
    (S39).** The load here was unconditional, and each resolver's default directory goes through it —
    as an *argument*, so it ran before the resolver had even looked at its own flag. A caller asking
    for no `.env` therefore got one loaded anyway, in all six resolvers, and `load_dotenv` mutates the
    whole process environment: a consumer's test that had deleted a credential from `os.environ` had it
    refilled from a developer's `.env`, because `override=False` skips a variable that is *present* and
    deleting it is exactly what lets the file win. Keep threading the flag even with a non-exporting
    read: the first lookup still needs the file's base by default, and False must still bypass it.
    """
    base = _cache_value(CACHE_BASE_VAR, load_dotenv_file=load_dotenv_file)
    root = Path(base) if base else Path(user_cache_dir(appname=APPNAME))
    return root / subdir


def _parquet_cache_place(
    explicit: str | Path | None, env_var: str, default_dir: Path, *, load_dotenv_file: bool = True
) -> Path:
    """Where the ladder looks, whatever it holds: explicit → `$env_var` → the default dir."""
    candidate = explicit or _cache_value(env_var, load_dotenv_file=load_dotenv_file)
    return Path(candidate) if candidate else default_dir


def _resolve_parquet_cache(
    explicit: str | Path | None,
    env_var: str,
    default_dir: Path,
    *,
    load_dotenv_file: bool = True,
    accept_bare_file: bool = False,
) -> Path | None:
    """The precedence ladder every parquet snapshot shares: explicit → `$env_var` → the default dir.

    Returns the cache **directory** when it holds `data/*.parquet` (or bare `*.parquet`) and is not an
    unfinished pull (`snapshot_record_missing`, RM339), else `None`.
    Never downloads — provisioning is `download.ensure_*` or the deployment's job. `accept_bare_file`
    additionally lets a caller point straight at one `.parquet`, which only the constraint snapshot
    (a single file) has ever wanted.

    Six snapshots now share this body; it was copied per snapshot, and the copies had already drifted
    in exactly the way a copy does — the ClinVar one silently lacked the file case its sibling had.
    """
    search_dir = _parquet_cache_place(explicit, env_var, default_dir, load_dotenv_file=load_dotenv_file)

    with inspecting(search_dir):
        if accept_bare_file and search_dir.suffix == ".parquet" and readable_file(search_dir):
            return search_dir
        if (
            parquet_directory(search_dir) is not None
            and not snapshot_record_missing(search_dir)
            and not _withheld_by_manifest(search_dir)
        ):
            return search_dir
    return None


def default_pgs_cache_dir(*, load_dotenv_file: bool = True) -> Path:
    """Default directory for individual bound scores."""
    return _cache_dir(PGS_SUBDIR, load_dotenv_file=load_dotenv_file)


def pgs_directory(explicit: str | Path | None = None, *, load_dotenv_file: bool = True) -> Path:
    """Where the PGS lane belongs, including when it has not yet been populated."""
    return _parquet_cache_place(
        explicit,
        PGS_CACHE_VAR,
        default_pgs_cache_dir(load_dotenv_file=load_dotenv_file),
        load_dotenv_file=load_dotenv_file,
    )


@LaneResolver
def resolve_pgs_reference(
    pgs_cache: str | Path | None = None, *, load_dotenv_file: bool = True, score_file: str | None = None
) -> Path | None:
    """Inspect one requested file in isolation, or every score footer for a lane-wide status."""
    root = pgs_directory(pgs_cache, load_dotenv_file=load_dotenv_file)
    data = root / SNAPSHOT_DATA_DIRNAME
    if score_file is not None:
        return root if readable_file(data / score_file) else None
    found = False
    with inspecting(root):
        for path in sorted(parquet_files(data)):
            if not path.match("PGS*_hmPOS_*.parquet"):
                continue
            try:
                metadata = pl.read_parquet_metadata(path)
            except pl.exceptions.PolarsError as exc:
                raise OSError(f"could not read {path}: {exc}") from exc
            if not metadata.get("origin") or not metadata.get("scoring_digest"):
                raise OSError(f"invalid cached score or digest at {path}")
            found = True
    return root if found else None


def default_clinvar_cache_dir(*, load_dotenv_file: bool = True) -> Path:
    """The `<base>/clinvar` directory (same base as the Ensembl cache)."""
    return _cache_dir(CLINVAR_SUBDIR, load_dotenv_file=load_dotenv_file)


def default_constraint_cache_dir(*, load_dotenv_file: bool = True) -> Path:
    """The `<base>/gnomad_constraint` directory (same base as the other two caches)."""
    return _cache_dir(CONSTRAINT_SUBDIR, load_dotenv_file=load_dotenv_file)


def default_dbsnp_history_cache_dir(*, load_dotenv_file: bool = True) -> Path:
    """Default installation directory for dbSNP history."""
    return _cache_dir(DBSNP_HISTORY_SUBDIR, load_dotenv_file=load_dotenv_file)


@LaneResolver
def resolve_dbsnp_history_reference(
    dbsnp_history_cache: str | Path | None = None, *, load_dotenv_file: bool = True
) -> Path | None:
    """Locate a dbSNP history snapshot with both tables and a completed release record.

    A member that is missing is an absent snapshot (a build killed between its two parquets, or before
    `release.json`), so `cache status` says the place is occupied and `prepare` pulls over it; only a
    real filesystem error is an inspection failure, raised by `readable_file`.
    """
    root = _resolve_parquet_cache(
        dbsnp_history_cache,
        DBSNP_HISTORY_CACHE_VAR,
        default_dbsnp_history_cache_dir(load_dotenv_file=load_dotenv_file),
        load_dotenv_file=load_dotenv_file,
    )
    if root is None:
        return None
    data = root / SNAPSHOT_DATA_DIRNAME
    members = (data / HISTORY_MERGED, data / HISTORY_UNSUPPORTED, root / RELEASE_FILENAME)
    if not all(readable_file(member) for member in members):
        return None
    return root


def dbsnp_history_place(dbsnp_history_cache: Path | None = None, *, load_dotenv_file: bool = True) -> Path:
    """Where `resolve_dbsnp_history_reference` looks, whether or not a whole snapshot is there."""
    return _parquet_cache_place(
        dbsnp_history_cache,
        DBSNP_HISTORY_CACHE_VAR,
        default_dbsnp_history_cache_dir(load_dotenv_file=load_dotenv_file),
        load_dotenv_file=load_dotenv_file,
    )


def default_clinpgx_cache_dir(*, load_dotenv_file: bool = True) -> Path:
    """The `<base>/clinpgx` directory — the ClinPGx clinical-annotation snapshot."""
    return _cache_dir(CLINPGX_SUBDIR, load_dotenv_file=load_dotenv_file)


def default_cpic_cache_dir(*, load_dotenv_file: bool = True) -> Path:
    """The `<base>/cpic` directory — the CPIC allele/diplotype/recommendation snapshot."""
    return _cache_dir(CPIC_SUBDIR, load_dotenv_file=load_dotenv_file)


def default_pharmvar_cache_dir(*, load_dotenv_file: bool = True) -> Path:
    """The `<base>/pharmvar` directory — operator-built only (see `PHARMVAR_SUBDIR`)."""
    return _cache_dir(PHARMVAR_SUBDIR, load_dotenv_file=load_dotenv_file)


def default_pubmind_cache_dir(*, load_dotenv_file: bool = True) -> Path:
    """The `<base>/pubmind` directory — operator-built only (see `PUBMIND_SUBDIR`)."""
    return _cache_dir(PUBMIND_SUBDIR, load_dotenv_file=load_dotenv_file)


@LaneResolver
def resolve_constraint_reference(
    constraint_cache: str | Path | None = None, *, load_dotenv_file: bool = True
) -> Path | None:
    """Locate a usable gnomAD constraint snapshot without downloading.

    Explicit argument → ``$JUST_DNA_GNOMAD_CONSTRAINT_CACHE`` → ``$JUST_DNA_PIPELINES_CACHE_DIR``
    /platformdirs ``gnomad_constraint/``. Parquet only (like ClinVar, there is no prebuilt
    ``.duckdb``), and a bare ``.parquet`` may be pointed at directly since the snapshot is one file.
    """
    return _resolve_parquet_cache(
        constraint_cache,
        CONSTRAINT_CACHE_VAR,
        default_constraint_cache_dir(load_dotenv_file=load_dotenv_file),
        load_dotenv_file=load_dotenv_file,
        accept_bare_file=True,
    )


@LaneResolver
def resolve_clinvar_reference(
    clinvar_cache: str | Path | None = None, *, load_dotenv_file: bool = True
) -> Path | None:
    """Locate a usable ClinVar reference without downloading.

    Mirrors `resolve_ensembl_reference`'s precedence: explicit `clinvar_cache` →
    ``$JUST_DNA_CLINVAR_CACHE`` → ``$JUST_DNA_PIPELINES_CACHE_DIR``/platformdirs `clinvar/`. The
    ClinVar snapshot ships as parquet only (no prebuilt ``.duckdb``); a directory is returned when it
    holds ``data/*.parquet`` (or bare ``*.parquet``), else ``None``. Never downloads — provisioning is
    the enricher's `download.ensure_clinvar_snapshot` or the deployment's job.
    """
    return _resolve_parquet_cache(
        clinvar_cache,
        CLINVAR_CACHE_VAR,
        default_clinvar_cache_dir(load_dotenv_file=load_dotenv_file),
        load_dotenv_file=load_dotenv_file,
    )


@LaneResolver
def resolve_clinpgx_reference(
    clinpgx_cache: str | Path | None = None, *, load_dotenv_file: bool = True
) -> Path | None:
    """Locate a built ClinPGx snapshot without downloading (`$JUST_DNA_CLINPGX_CACHE`).

    The builder shipped a release before this existed, so the snapshot was reachable only by handing
    `enrich_clinpgx` an explicit `--snapshot`; with no path the pass skipped itself and said so, which
    on a hosted deployment is the check simply not running. Provisioning is
    `download.ensure_clinpgx_snapshot`.
    """
    return _resolve_parquet_cache(
        clinpgx_cache,
        CLINPGX_CACHE_VAR,
        default_clinpgx_cache_dir(load_dotenv_file=load_dotenv_file),
        load_dotenv_file=load_dotenv_file,
    )


@LaneResolver
def resolve_cpic_reference(
    cpic_cache: str | Path | None = None, *, load_dotenv_file: bool = True
) -> Path | None:
    """Locate a built CPIC snapshot without downloading (`$JUST_DNA_CPIC_CACHE`)."""
    return _resolve_parquet_cache(
        cpic_cache,
        CPIC_CACHE_VAR,
        default_cpic_cache_dir(load_dotenv_file=load_dotenv_file),
        load_dotenv_file=load_dotenv_file,
    )


@LaneResolver
def resolve_pharmvar_reference(
    pharmvar_cache: str | Path | None = None, *, load_dotenv_file: bool = True
) -> Path | None:
    """Locate an **operator-built** PharmVar snapshot (`$JUST_DNA_PHARMVAR_CACHE`).

    There is deliberately no `download.ensure_pharmvar_snapshot` to pair with this — see
    `PHARMVAR_SUBDIR`. A deployment builds its own with its own key, or this returns `None` and the
    PharmVar leg degrades exactly as it does when no key is configured.
    """
    return _resolve_parquet_cache(
        pharmvar_cache,
        PHARMVAR_CACHE_VAR,
        default_pharmvar_cache_dir(load_dotenv_file=load_dotenv_file),
        load_dotenv_file=load_dotenv_file,
    )


def default_gwas_catalog_cache_dir(*, load_dotenv_file: bool = True) -> Path:
    """Default directory for the curated GWAS Catalog."""
    return _cache_dir(GWAS_CATALOG_SUBDIR, load_dotenv_file=load_dotenv_file)


@LaneResolver
def resolve_gwas_catalog_reference(
    gwas_catalog_cache: str | Path | None = None, *, load_dotenv_file: bool = True
) -> Path | None:
    """Resolve the GWAS Catalog parquet without fetching."""
    return _resolve_parquet_cache(
        gwas_catalog_cache,
        GWAS_CATALOG_CACHE_VAR,
        default_gwas_catalog_cache_dir(load_dotenv_file=load_dotenv_file),
        load_dotenv_file=load_dotenv_file,
    )


def default_civic_cache_dir(*, load_dotenv_file: bool = True) -> Path:
    """The `<base>/civic` directory — operator-built for now (see `CIVIC_SUBDIR`)."""
    return _cache_dir(CIVIC_SUBDIR, load_dotenv_file=load_dotenv_file)


@LaneResolver
def resolve_civic_reference(
    civic_cache: str | Path | None = None, *, load_dotenv_file: bool = True
) -> Path | None:
    """Locate an operator-built CIViC snapshot (`$JUST_DNA_CIVIC_CACHE`).

    `None` when there is none, and the drafter reads that as nobody-asked rather than as an empty
    source (`@unreachable-not-absent`). Build one with `civic build --release <date>`.
    """
    return _resolve_parquet_cache(
        civic_cache,
        CIVIC_CACHE_VAR,
        default_civic_cache_dir(load_dotenv_file=load_dotenv_file),
        load_dotenv_file=load_dotenv_file,
    )


@LaneResolver
def resolve_pubmind_reference(
    pubmind_cache: str | Path | None = None, *, load_dotenv_file: bool = True
) -> Path | None:
    """Locate an **operator-built** PubMind snapshot (`$JUST_DNA_PUBMIND_CACHE`).

    There is deliberately no `download.ensure_pubmind_snapshot` to pair with this — see
    `PUBMIND_SUBDIR`. A deployment builds its own with `pubmind build`, or this returns `None` and the
    PubMind leg reads `unchecked` rather than absent: nobody asked is a third state beside
    asked-and-failed and asked-and-absent (`@unreachable-not-absent`).
    """
    return _resolve_parquet_cache(
        pubmind_cache,
        PUBMIND_CACHE_VAR,
        default_pubmind_cache_dir(load_dotenv_file=load_dotenv_file),
        load_dotenv_file=load_dotenv_file,
    )


def default_mane_cache_dir(*, load_dotenv_file: bool = True) -> Path:
    """The `<base>/mane` directory — operator-built only (see `MANE_SUBDIR`)."""
    return _cache_dir(MANE_SUBDIR, load_dotenv_file=load_dotenv_file)


#: Directory of the GTEx v8 single-tissue cis-eQTL snapshot.
GTEX_EQTL_SUBDIR = "gtex_eqtl"
#: Explicit path override for the GTEx snapshot.
GTEX_EQTL_CACHE_VAR = "JUST_DNA_GTEX_EQTL_CACHE"
#: Both member families of the pinned v8 tar must cover this roster (RM555 tar header probe).
GTEX_EQTL_TISSUES: frozenset[str] = frozenset(
    {
        "Adipose_Subcutaneous",
        "Adipose_Visceral_Omentum",
        "Adrenal_Gland",
        "Artery_Aorta",
        "Artery_Coronary",
        "Artery_Tibial",
        "Brain_Amygdala",
        "Brain_Anterior_cingulate_cortex_BA24",
        "Brain_Caudate_basal_ganglia",
        "Brain_Cerebellar_Hemisphere",
        "Brain_Cerebellum",
        "Brain_Cortex",
        "Brain_Frontal_Cortex_BA9",
        "Brain_Hippocampus",
        "Brain_Hypothalamus",
        "Brain_Nucleus_accumbens_basal_ganglia",
        "Brain_Putamen_basal_ganglia",
        "Brain_Spinal_cord_cervical_c-1",
        "Brain_Substantia_nigra",
        "Breast_Mammary_Tissue",
        "Cells_Cultured_fibroblasts",
        "Cells_EBV-transformed_lymphocytes",
        "Colon_Sigmoid",
        "Colon_Transverse",
        "Esophagus_Gastroesophageal_Junction",
        "Esophagus_Mucosa",
        "Esophagus_Muscularis",
        "Heart_Atrial_Appendage",
        "Heart_Left_Ventricle",
        "Kidney_Cortex",
        "Liver",
        "Lung",
        "Minor_Salivary_Gland",
        "Muscle_Skeletal",
        "Nerve_Tibial",
        "Ovary",
        "Pancreas",
        "Pituitary",
        "Prostate",
        "Skin_Not_Sun_Exposed_Suprapubic",
        "Skin_Sun_Exposed_Lower_leg",
        "Small_Intestine_Terminal_Ileum",
        "Spleen",
        "Stomach",
        "Testis",
        "Thyroid",
        "Uterus",
        "Vagina",
        "Whole_Blood",
    }
)
#: Every significant variant–gene pair of the 49 tissues: `chrom, start, ref, alt, gene_id, gene_symbol, tissue,
#: slope, slope_se, pval_nominal`, the slope on GTEx's ALT (PROPOSAL_0_14_PT2 § 4).
GTEX_EQTL_SIGNIFICANT = "significant.parquet"
#: Every gene each tissue tested: `gene_id, tissue, chrom, tss`.
GTEX_EQTL_TESTED_GENES = "tested_genes.parquet"
#: The MAF ≥ 0.01 variant list GTEx v8 tested from: `chrom, start, ref, alt`.
GTEX_EQTL_TESTED_VARIANTS = "tested_variants.parquet"
#: The lane's three files under `data/`, in installation order.
GTEX_EQTL_FILES = (GTEX_EQTL_SIGNIFICANT, GTEX_EQTL_TESTED_GENES, GTEX_EQTL_TESTED_VARIANTS)
#: GTEx v8's cis window: a listed variant within this many bases of a tested gene's TSS, inclusive, was tested.
GTEX_EQTL_WINDOW = 1_000_000


def default_gtex_eqtl_cache_dir(*, load_dotenv_file: bool = True) -> Path:
    """The GTEx lane under the shared cache base."""
    return _cache_dir(GTEX_EQTL_SUBDIR, load_dotenv_file=load_dotenv_file)


@LaneResolver
def resolve_gtex_eqtl_reference(
    gtex_eqtl_cache: str | Path | None = None, *, load_dotenv_file: bool = True
) -> Path | None:
    """Require both tested-set inputs, the positives, the notice and a completed build."""
    root = _resolve_parquet_cache(
        gtex_eqtl_cache,
        GTEX_EQTL_CACHE_VAR,
        default_gtex_eqtl_cache_dir(load_dotenv_file=load_dotenv_file),
        load_dotenv_file=load_dotenv_file,
    )
    if root is None:
        return None
    payload = [root / SNAPSHOT_DATA_DIRNAME / name for name in GTEX_EQTL_FILES]
    if all(
        readable_file(path) for path in [*payload, root / SNAPSHOT_LICENSE_FILENAME, root / RELEASE_FILENAME]
    ):
        return root
    return None


def default_opentargets_cache_dir(*, load_dotenv_file: bool = True) -> Path:
    """The `<base>/opentargets` directory — see `OPENTARGETS_SUBDIR`."""
    return _cache_dir(OPENTARGETS_SUBDIR, load_dotenv_file=load_dotenv_file)


@LaneResolver
def resolve_opentargets_reference(
    opentargets_cache: str | Path | None = None, *, load_dotenv_file: bool = True
) -> Path | None:
    """Locate a built Open Targets snapshot (`$JUST_DNA_OPENTARGETS_CACHE`), without downloading.

    `None` is nobody-asked, never "Open Targets holds nothing for this variant": the pass that reads it
    says it skipped rather than writing an empty table (`@unreachable-not-absent`). A bare `.parquet`
    is not accepted: the snapshot is several tables read by name.
    """
    return _resolve_parquet_cache(
        opentargets_cache,
        OPENTARGETS_CACHE_VAR,
        default_opentargets_cache_dir(load_dotenv_file=load_dotenv_file),
        load_dotenv_file=load_dotenv_file,
    )


@LaneResolver
def resolve_mane_reference(
    mane_cache: str | Path | None = None, *, load_dotenv_file: bool = True
) -> Path | None:
    """Locate an **operator-built** MANE snapshot (`$JUST_DNA_MANE_CACHE`).

    There is deliberately no `download.ensure_mane_snapshot` to pair with this: nothing publishes a
    MANE snapshot, and NCBI's policy neither grants nor withholds permission to (see `MANE_SUBDIR`).
    `None` when there is none, and a reader must treat that as nobody-asked rather than as a gene
    MANE has no transcript for — the snapshot's own negative roster is what answers the second
    question, and it can only answer it once the snapshot exists (`@unreachable-not-absent`).

    A bare `.parquet` is **not** accepted here, unlike the constraint snapshot: this cache is three
    tables read by filename, so a single file pointed at directly would be a snapshot missing the
    currency check and the negative roster.
    """
    return _resolve_parquet_cache(
        mane_cache,
        MANE_CACHE_VAR,
        default_mane_cache_dir(load_dotenv_file=load_dotenv_file),
        load_dotenv_file=load_dotenv_file,
    )


def _resolve_named_cache(
    explicit: str | Path | None,
    env_var: str,
    default_dir: Path,
    payload: str,
    *,
    load_dotenv_file: bool = True,
) -> Path | None:
    """`_resolve_parquet_cache`'s shape for a snapshot whose payload is one **named** file.

    Two caches hold no parquet at all — ACMG's list is `acmg_sf.csv` and STRchive's catalogue is
    `STRchive-loci.json`, both at the snapshot root beside `release.json`. The precedence ladder and
    the `.env` load are the parquet resolver's, verbatim and for its reasons; only the presence test
    differs, so this is the second predicate rather than a second ladder.

    A caller may point straight at the payload file, because both of these caches were reachable that
    way before they had a resolver at all (`check-repeat-bands --catalogue STRchive-loci.json`) and
    withdrawing that would be a break dressed up as a fix. The **directory** is returned when a
    directory was found, so `release.json` stays readable; a bare file is returned as itself, and its
    holder gets no release label — which is the honest answer, since a loose file carries none.
    """
    search = _parquet_cache_place(explicit, env_var, default_dir, load_dotenv_file=load_dotenv_file)

    with inspecting(search):
        if search.name == payload and readable_file(search):
            return search
        if readable_file(search / payload):
            return search
    return None


def default_ipd_imgt_hla_cache_dir(*, load_dotenv_file: bool = True) -> Path:
    """The IPD-IMGT/HLA lane directory under the host's configured cache base."""
    return _cache_dir(IPD_IMGT_HLA_SUBDIR, load_dotenv_file=load_dotenv_file)


def ipd_imgt_hla_reference_with_reason(
    ipd_imgt_hla_cache: str | Path | None = None,
    *,
    load_dotenv_file: bool = True,
) -> tuple[Path | None, str | None]:
    """Resolve the installed snapshot and distinguish a corrupt copy from an unprovisioned host."""
    try:
        return inspect_ipd_imgt_hla_reference(ipd_imgt_hla_cache, load_dotenv_file)
    except LaneInspectionError as exc:
        return None, str(exc)


def inspect_ipd_imgt_hla_reference(
    explicit: str | Path | None = None, load_dotenv_file: bool = True
) -> tuple[Path | None, str | None]:
    """The IPD-IMGT/HLA snapshot and why it is unusable, raising `LaneInspectionError` when it cannot be listed."""
    default = default_ipd_imgt_hla_cache_dir(load_dotenv_file=load_dotenv_file)
    directory = _parquet_cache_place(
        explicit, IPD_IMGT_HLA_CACHE_VAR, default, load_dotenv_file=load_dotenv_file
    )
    with inspecting(directory):
        mode = file_mode(directory)
        if not mode or (stat.S_ISDIR(mode) and not entries(directory)):
            return None, None
        try:
            read_payload(directory)
        except IpdHlaSnapshotError as exc:
            return None, str(exc)
        return directory, None


@LaneResolver
def resolve_ipd_imgt_hla_reference(
    ipd_imgt_hla_cache: str | Path | None = None, *, load_dotenv_file: bool = True
) -> Path | None:
    """Return the selected directory only when the release attests both lists and the licence."""
    path, _ = inspect_ipd_imgt_hla_reference(ipd_imgt_hla_cache, load_dotenv_file)
    return path


def default_acmg_cache_dir(*, load_dotenv_file: bool = True) -> Path:
    """The `<base>/acmg_sf` directory — operator-built only (see `ACMG_SUBDIR`)."""
    return _cache_dir(ACMG_SUBDIR, load_dotenv_file=load_dotenv_file)


@LaneResolver
def resolve_acmg_reference(
    acmg_cache: str | Path | None = None, *, load_dotenv_file: bool = True
) -> Path | None:
    """Locate a built ACMG SF snapshot (`$JUST_DNA_ACMG_CACHE`), without downloading.

    `None` means nobody provisioned one, and `check-acmg` reads that as leave to fall back to
    scraping NCBI's page — which serves **v3.2** while ACMG published v3.3 in June 2025, so a
    correctly authored v3.3 row is reported as wrong by the fallback. That is the whole reason this
    resolver exists: the snapshot was buildable and unreachable unless a caller passed `--sf-list` by
    hand, so the accurate list was the one path a deployment never took.
    """
    return _resolve_named_cache(
        acmg_cache,
        ACMG_CACHE_VAR,
        default_acmg_cache_dir(load_dotenv_file=load_dotenv_file),
        ACMG_SNAPSHOT_FILENAME,
        load_dotenv_file=load_dotenv_file,
    )


def default_strchive_cache_dir(*, load_dotenv_file: bool = True) -> Path:
    """The `<base>/strchive` directory — see `STRCHIVE_SUBDIR`."""
    return _cache_dir(STRCHIVE_SUBDIR, load_dotenv_file=load_dotenv_file)


@LaneResolver
def resolve_strchive_reference(
    strchive_cache: str | Path | None = None, *, load_dotenv_file: bool = True
) -> Path | None:
    """Locate a built STRchive catalogue (`$JUST_DNA_STRCHIVE_CACHE`), without downloading.

    `None` is nobody-asked rather than "STRchive lists no such locus", and `check-repeat-bands` says
    so in those words (`@unreachable-not-absent`). A directory is preferred over a bare
    `STRchive-loci.json` because only the directory carries `release.json`, and without it the check
    cannot name the release it compared against.
    """
    return _resolve_named_cache(
        strchive_cache,
        STRCHIVE_CACHE_VAR,
        default_strchive_cache_dir(load_dotenv_file=load_dotenv_file),
        STRCHIVE_CATALOGUE_FILENAME,
        load_dotenv_file=load_dotenv_file,
    )


def default_mitomap_cache_dir(*, load_dotenv_file: bool = True) -> Path:
    """The `<base>/mitomap` directory — see `MITOMAP_SUBDIR`."""
    return _cache_dir(MITOMAP_SUBDIR, load_dotenv_file=load_dotenv_file)


@LaneResolver
def resolve_mitomap_reference(
    mitomap_cache: str | Path | None = None, *, load_dotenv_file: bool = True
) -> Path | None:
    """Locate a built MITOMAP snapshot (`$JUST_DNA_MITOMAP_CACHE`), without downloading.

    `None` is nobody-asked, not "MITOMAP publishes no such variant". It is also the parent absence the
    derived miss lane reports as *could not run* rather than as an empty increment: a miss set derived
    with one parent missing would be a claim about a comparison that never happened.
    """
    return _resolve_parquet_cache(
        mitomap_cache,
        MITOMAP_CACHE_VAR,
        default_mitomap_cache_dir(load_dotenv_file=load_dotenv_file),
        load_dotenv_file=load_dotenv_file,
    )


def default_alphagenome_avi_cache_dir(*, load_dotenv_file: bool = True) -> Path:
    """The `<base>/alphagenome_avi` directory — see `ALPHAGENOME_AVI_SUBDIR`."""
    return _cache_dir(ALPHAGENOME_AVI_SUBDIR, load_dotenv_file=load_dotenv_file)


@LaneResolver
def resolve_alphagenome_avi_reference(
    alphagenome_avi_cache: str | Path | None = None, *, load_dotenv_file: bool = True
) -> Path | None:
    """Locate a built AVI snapshot (`$JUST_DNA_ALPHAGENOME_AVI_CACHE`), without downloading.

    `None` here is *nobody-asked* in its strongest form: this lane has no acquire stage at all, so an
    absent snapshot means the operator has not run `alphagenome build` against a file they hold — not
    that a fetch failed, and not that AlphaGenome scores nothing at that position
    (`@unreachable-not-absent`).
    """
    return _resolve_parquet_cache(
        alphagenome_avi_cache,
        ALPHAGENOME_AVI_CACHE_VAR,
        default_alphagenome_avi_cache_dir(load_dotenv_file=load_dotenv_file),
        load_dotenv_file=load_dotenv_file,
    )


def default_mitomap_miss_cache_dir(*, load_dotenv_file: bool = True) -> Path:
    """The `<base>/mitomap_miss` directory — see `MITOMAP_MISS_SUBDIR`."""
    return _cache_dir(MITOMAP_MISS_SUBDIR, load_dotenv_file=load_dotenv_file)


@LaneResolver
def resolve_mitomap_miss_reference(
    mitomap_miss_cache: str | Path | None = None, *, load_dotenv_file: bool = True
) -> Path | None:
    """Locate a built MITOMAP-miss snapshot (`$JUST_DNA_MITOMAP_MISS_CACHE`), without downloading.

    A resolver for a derived snapshot answers a narrower question than the others: it says the join
    was run and its result is on disk, never that the result is still *current*. Currency is
    `mitomap_miss_build.stale_parents`, which re-reads both parents' `release.json` and names the one
    that moved — a snapshot present and stale is a different answer from absent, and the drafter says
    which (`@currency-asks-the-source-not-the-cache`).
    """
    return _resolve_parquet_cache(
        mitomap_miss_cache,
        MITOMAP_MISS_CACHE_VAR,
        default_mitomap_miss_cache_dir(load_dotenv_file=load_dotenv_file),
        load_dotenv_file=load_dotenv_file,
    )


def default_clinvar_gkm_cache_dir(*, load_dotenv_file: bool = True) -> Path:
    """The `<base>/clinvar_gkm` directory — see `CLINVAR_GKM_SUBDIR`."""
    return _cache_dir(CLINVAR_GKM_SUBDIR, load_dotenv_file=load_dotenv_file)


@LaneResolver
def resolve_clinvar_gkm_reference(
    clinvar_gkm_cache: str | Path | None = None, *, load_dotenv_file: bool = True
) -> Path | None:
    """Locate a built ClinVar-GKM indel snapshot (`$JUST_DNA_CLINVAR_GKM_CACHE`), without downloading.

    Present says the slice is on disk, never that it is current: the source overwrites its one Parquet
    set every week, so currency is `clinvar_gkm_build.lane_currency`, which asks the source.
    """
    return _resolve_parquet_cache(
        clinvar_gkm_cache,
        CLINVAR_GKM_CACHE_VAR,
        default_clinvar_gkm_cache_dir(load_dotenv_file=load_dotenv_file),
        load_dotenv_file=load_dotenv_file,
    )


def default_ensembl_rsid_index_cache_dir(*, load_dotenv_file: bool = True) -> Path:
    """The `<base>/ensembl_rsid_index` directory — see `ENSEMBL_RSID_INDEX_SUBDIR`."""
    return _cache_dir(ENSEMBL_RSID_INDEX_SUBDIR, load_dotenv_file=load_dotenv_file)


@LaneResolver
def resolve_ensembl_rsid_index_reference(
    ensembl_rsid_index_cache: str | Path | None = None, *, load_dotenv_file: bool = True
) -> Path | None:
    """Locate a built Ensembl rsID index (`$JUST_DNA_ENSEMBL_RSID_INDEX_CACHE`), without building one.

    Present says the index is on disk, never that it indexes a given core: `resolver.lookup_loci` reads
    it only when its `release.json` pins the core it was handed (`ensembl_rsid_index_build.core_pin`),
    and scans otherwise.
    """
    return _resolve_parquet_cache(
        ensembl_rsid_index_cache,
        ENSEMBL_RSID_INDEX_CACHE_VAR,
        default_ensembl_rsid_index_cache_dir(load_dotenv_file=load_dotenv_file),
        load_dotenv_file=load_dotenv_file,
    )


def default_drug_labels_cache_dir(*, load_dotenv_file: bool = True) -> Path:
    """The `<base>/drug_labels` directory — see `DRUG_LABELS_SUBDIR`."""
    return _cache_dir(DRUG_LABELS_SUBDIR, load_dotenv_file=load_dotenv_file)


@LaneResolver
def resolve_drug_labels_reference(
    drug_labels_cache: str | Path | None = None, *, load_dotenv_file: bool = True
) -> Path | None:
    """Locate a built regulator drug-label snapshot (`$JUST_DNA_DRUG_LABELS_CACHE`).

    A parquet snapshot like ClinPGx's, and a **separate** cache from it on purpose: the two archives
    are dated from their own `CREATED_*.txt` and do not refresh together (`DRUG_LABELS_SUBDIR`).
    Provisioning is `download.ensure_drug_labels_snapshot`.
    """
    return _resolve_parquet_cache(
        drug_labels_cache,
        DRUG_LABELS_CACHE_VAR,
        default_drug_labels_cache_dir(load_dotenv_file=load_dotenv_file),
        load_dotenv_file=load_dotenv_file,
    )
