"""The cache lanes as a registry, and the one endpoint that rebuilds them — RM176.

Every snapshot this tier knows about, all but one of them built here. Each is supposed to have three
stages: **acquire** (a download, a file the operator supplies, or — since RM171 — its parent lanes
being on disk), **build** (the conversion into the snapshot a check reads), and **publish** (the
upload a deployment then pulls with `cache pull`). Before this module the three stages existed as
eleven independent CLI commands and one hand-kept four-tuple list inside `cli.py`, and the gaps that
arrangement hid were all of the same kind: something true of a lane that no code anywhere asserted.

**The count is deliberately not stated here.** It was "twelve snapshots, eleven of them built here",
which is the counted-prose failure this workspace keeps re-learning: a sentence no test reads, true
on the day it was written and quietly wrong the first time the registry grew correctly
(`@counted-prose-needs-a-fixed-field`). `test_cache_lanes.py` asserts the equality that sentence was
gesturing at, over the walked set.

* Three lanes were missing from the roster entirely, so `cache status` reported nine caches on a
  machine that has twelve and `cache pull` could not be asked about them.
* Three had a licence permitting publication and no publish command.
* One had no way to be found at all without a flag on every invocation.

**So the registry is the point, not the rebuild command.** A list is only as complete as whoever last
edited it; a registry can be walked, and `test_cache_lanes.py` walks it against the `*_build` modules
on disk. That is the shape this repository keeps re-learning (`@registry-completeness`): assert an
equality over a walked set, never a floor and never a count in prose.

**Every absence carries its reason as a field, not as a comment.** A lane with no `ensure` states why
in `unpublished`, and the three reasons are genuinely different — PharmVar's and PubMind's are
refusals (a personal key; NoDerivatives), ACMG's and MANE's are unestablished permissions,
and Ensembl's is that it is built elsewhere. A comment saying so speaks to whoever opens this file;
a field says it in `cache status`, in `cache pull` and in `cache rebuild`, which is where somebody
actually asks the question.

**The rebuild outcome is three-valued** (`@tri-state`). Built, failed, and *could not run
unattended* — ACMG needs a workbook that is Elsevier supplementary material, PharmVar needs a
personal key, CIViC needs a release date to pin. Folding the third into "failed" would have a nightly
rebuild report errors for lanes behaving exactly as designed; folding it into "built" would be a
lie. It is printed, never silently skipped.
"""

import dataclasses
import inspect
import logging
import pathlib
import re
import shlex
import shutil
import stat
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal, Protocol, TypedDict, TypeGuard

import duckdb
from just_dna_format.snapshot import RELEASE_FILENAME, read_release, release_is_unreadable
from just_dna_format.snapshot import release_label as snapshot_release_label

from just_dna_enricher import (
    acmg_build,
    civic_build,
    clinpgx_build,
    clinvar_build,
    clinvar_gkm_build,
    constraint_build,
    cpic_build,
    dbsnp_history_build,
    drug_labels_build,
    ensembl_rsid_index_build,
    gtex_eqtl_build,
    gwas_catalog_build,
    ipd_imgt_hla_build,
    mane_build,
    mitomap,
    mitomap_build,
    mitomap_miss_build,
    opentargets_build,
    pharmvar,
    pharmvar_build,
    pubmind_build,
    strchive_build,
)
from just_dna_enricher.clinvar_gkm import ClinVarGkmClient, ClinVarGkmError
from just_dna_enricher.download import (
    SNAPSHOT_REPO_PREFIXES,
    CacheFileVerification,
    HubComparison,
    SnapshotNotPublished,
    _FollowHub,
    ensure_alphagenome_avi_snapshot,
    ensure_civic_snapshot,
    ensure_clinpgx_snapshot,
    ensure_clinvar_gkm_snapshot,
    ensure_clinvar_snapshot,
    ensure_constraint_snapshot,
    ensure_cpic_snapshot,
    ensure_dbsnp_history_snapshot,
    ensure_drug_labels_snapshot,
    ensure_gtex_eqtl_snapshot,
    ensure_gwas_catalog_snapshot,
    ensure_ipd_imgt_hla_snapshot,
    ensure_mitomap_snapshot,
    ensure_opentargets_snapshot,
    ensure_snapshot,
    ensure_strchive_snapshot,
    pulled_from_elsewhere,
    verify_lane,
)
from just_dna_enricher.ipd_imgt_hla_snapshot import payload_problem
from just_dna_enricher.lane_io import (
    LaneInspectionError,
    entries,
    file_mode,
    inspecting,
    occupied,
    parquet_files,
    readable_file,
)
from just_dna_enricher.licensing import (
    _DBSNP_TERMS,
    ALPHAGENOME_AVI_TERMS,
    CIVIC_TERMS,
    CLINPGX_TERMS,
    CLINVAR_GKM_TERMS,
    CLINVAR_TERMS,
    CPIC_DEFINITION_TERMS,
    CPIC_TERMS,
    ENSEMBL_TERMS,
    GNOMAD_TERMS,
    GTEX_EQTL_TERMS,
    GWAS_CATALOG_TERMS,
    IPD_IMGT_HLA_TERMS,
    MANE_TERMS,
    MITOMAP_TERMS,
    OPENTARGETS_TERMS,
    PGS_TERMS,
    PHARMVAR_TERMS,
    PUBMIND_TERMS,
    STRCHIVE_TERMS,
    LicenseRefusal,
    SourceTerms,
    check_declared_use,
)
from just_dna_enricher.locations import (
    ACMG_CACHE_VAR,
    ACMG_SNAPSHOT_FILENAME,
    ACMG_SUBDIR,
    ALPHAGENOME_AVI_CACHE_VAR,
    ALPHAGENOME_AVI_SUBDIR,
    CIVIC_CACHE_VAR,
    CIVIC_SUBDIR,
    CLINPGX_CACHE_VAR,
    CLINPGX_SUBDIR,
    CLINVAR_CACHE_VAR,
    CLINVAR_GKM_CACHE_VAR,
    CLINVAR_GKM_SUBDIR,
    CLINVAR_SUBDIR,
    CONSTRAINT_CACHE_VAR,
    CONSTRAINT_SUBDIR,
    CPIC_CACHE_VAR,
    CPIC_SUBDIR,
    DBSNP_HISTORY_CACHE_VAR,
    DBSNP_HISTORY_SUBDIR,
    DRUG_LABELS_CACHE_VAR,
    DRUG_LABELS_SUBDIR,
    ENSEMBL_CACHE_VAR,
    ENSEMBL_RSID_INDEX_CACHE_VAR,
    ENSEMBL_RSID_INDEX_SUBDIR,
    ENSEMBL_SUBDIR,
    GTEX_EQTL_CACHE_VAR,
    GTEX_EQTL_SUBDIR,
    GWAS_CATALOG_CACHE_VAR,
    GWAS_CATALOG_SUBDIR,
    IPD_IMGT_HLA_CACHE_VAR,
    IPD_IMGT_HLA_SUBDIR,
    MANE_CACHE_VAR,
    MANE_SUBDIR,
    MITOMAP_CACHE_VAR,
    MITOMAP_MISS_CACHE_VAR,
    MITOMAP_MISS_SUBDIR,
    MITOMAP_SUBDIR,
    OPENTARGETS_CACHE_VAR,
    OPENTARGETS_SUBDIR,
    PGS_CACHE_VAR,
    PGS_SUBDIR,
    PHARMVAR_CACHE_VAR,
    PHARMVAR_SUBDIR,
    PUBMIND_CACHE_VAR,
    PUBMIND_SUBDIR,
    SNAPSHOT_DATA_DIRNAME,
    SNAPSHOT_REPO_IDS,
    STRCHIVE_CACHE_VAR,
    STRCHIVE_CATALOGUE_FILENAME,
    STRCHIVE_SUBDIR,
    _cache_value,
    default_acmg_cache_dir,
    default_alphagenome_avi_cache_dir,
    default_civic_cache_dir,
    default_clinpgx_cache_dir,
    default_clinvar_cache_dir,
    default_clinvar_gkm_cache_dir,
    default_constraint_cache_dir,
    default_cpic_cache_dir,
    default_dbsnp_history_cache_dir,
    default_drug_labels_cache_dir,
    default_ensembl_cache_dir,
    default_ensembl_rsid_index_cache_dir,
    default_gtex_eqtl_cache_dir,
    default_gwas_catalog_cache_dir,
    default_ipd_imgt_hla_cache_dir,
    default_mane_cache_dir,
    default_mitomap_cache_dir,
    default_mitomap_miss_cache_dir,
    default_opentargets_cache_dir,
    default_pgs_cache_dir,
    default_pharmvar_cache_dir,
    default_pubmind_cache_dir,
    default_strchive_cache_dir,
    ensembl_release_label,
    env_value,
    missing_credential_reason,
    resolve_acmg_reference,
    resolve_alphagenome_avi_reference,
    resolve_civic_reference,
    resolve_clinpgx_reference,
    resolve_clinvar_gkm_reference,
    resolve_clinvar_reference,
    resolve_constraint_reference,
    resolve_cpic_reference,
    resolve_dbsnp_history_reference,
    resolve_drug_labels_reference,
    resolve_ensembl_reference,
    resolve_ensembl_rsid_index_reference,
    resolve_gtex_eqtl_reference,
    resolve_gwas_catalog_reference,
    resolve_ipd_imgt_hla_reference,
    resolve_mane_reference,
    resolve_mitomap_miss_reference,
    resolve_mitomap_reference,
    resolve_opentargets_reference,
    resolve_pgs_reference,
    resolve_pharmvar_reference,
    resolve_pubmind_reference,
    resolve_strchive_reference,
)
from just_dna_enricher.parquet_reads import _required_text
from just_dna_enricher.upload import (
    DEFAULT_ALPHAGENOME_AVI_REPO_ID,
    DEFAULT_CIVIC_REPO_ID,
    DEFAULT_CLINPGX_REPO_ID,
    DEFAULT_CLINVAR_GKM_REPO_ID,
    DEFAULT_CLINVAR_REPO_ID,
    DEFAULT_CONSTRAINT_REPO_ID,
    DEFAULT_CPIC_REPO_ID,
    DEFAULT_DBSNP_HISTORY_REPO_ID,
    DEFAULT_DRUG_LABELS_REPO_ID,
    DEFAULT_GTEX_EQTL_REPO_ID,
    DEFAULT_GWAS_CATALOG_REPO_ID,
    DEFAULT_MITOMAP_REPO_ID,
    DEFAULT_STRCHIVE_REPO_ID,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RebuildRequest:
    """What one lane's rebuild is given. The same fields for every lane, so the loop has no branches.

    `pin` is the release to build — a MANE version, a CIViC release date, a STRchive tag. A lane that
    has no notion of one ignores it; a lane that *needs* one and did not get it reports
    could-not-run rather than quietly building the moving default, because a snapshot whose reference
    was "whatever was upstream that afternoon" cannot be compared against twice.

    `source` is the acquire stage's input when the operator already holds it — ACMG's workbook, a
    ClinVar VCF, a ClinPGx archive, a STRchive catalogue. For ACMG it is the *only* way, because the
    workbook is Elsevier supplementary material and nothing may fetch it on the author's behalf; for
    the rest it is the off-switch that lets a rebuild run with no network, which is the shape
    `@off-switch-needs-a-probe` asks for. **MANE and CIViC take three input files each and accept no
    `source`**: two of three is not a build for either of them, and a flag that can only ever supply
    one would be a flag that cannot do its job.

    `parents` is where each parent lane's snapshot is, for the derived lanes (RM171, RM431). Filled
    by the caller rather than resolved inside the adapter, because a rebuild run has an answer the
    registry cannot give: `cache rebuild` writes every lane into `out/<lane>/`, so the ClinVar the
    miss lane should join against is the one *this run* just cut, not whatever is in the live cache.
    A parent the caller does not name falls back to that lane's own resolver, which is what
    `cache prepare` and a bare `--only mitomap_miss` want.

    `named` says whether the caller named this lane rather than selecting every lane (0.9, RM431): a
    lane built only when named (`CacheLane.named_only`) is *not run* on a request with `named=False`,
    saying why. `True` by default, since a caller of `rebuild_lane` has named its lane; the loops over
    every lane (`rebuild_caches(lanes=None)`, a bare `cache rebuild`) pass `False`.
    """

    out_dir: Path
    declared_use: str = "unstated"
    pin: str | None = None
    source: Path | None = None
    parents: dict[str, Path] = field(default_factory=dict)
    named: bool = True


@dataclass(frozen=True)
class RebuildOutcome:
    """Built / failed / could-not-run, and the reason in every case.

    `built` is the tri-state: `True` the snapshot is on disk, `False` something went wrong, `None`
    this lane cannot be rebuilt unattended and that is by design. The third is not a failure and must
    not be counted as one — a nightly rebuild reporting an error for PharmVar would be reporting the
    licence working as intended.
    """

    lane: str
    built: bool | None
    detail: str
    out_dir: Path | None = None

    @property
    def label(self) -> str:
        return {True: "built", False: "FAILED", None: "not run"}[self.built]


#: A lane's rebuild adapter: request in, outcome out. Every adapter catches its own builder's errors
#: and returns `built=False` rather than raising, because one lane failing must not sink the rest —
#: the rule `cache pull` already follows for provisioning.
RebuildAdapter = Callable[[RebuildRequest], RebuildOutcome]


class CacheResolver(Protocol):
    """Find a present snapshot using the lane's optional directory override."""

    def __call__(
        self, directory: Path | str | None = None, /, *, load_dotenv_file: bool = True
    ) -> Path | None: ...


class CacheDirectory(Protocol):
    """Compute a lane's default directory even if the cache is absent."""

    def __call__(self, *, load_dotenv_file: bool = True) -> Path: ...


class HubProvisioner(Protocol):
    """Acquire a mirrored release."""

    def __call__(self, *, _follow_hub: HubComparison | None = None) -> Path: ...


class _GroupProvisioner(Protocol):
    """Acquire a mirrored release with optional column groups."""

    def __call__(
        self,
        *,
        _follow_hub: HubComparison | None = None,
        groups: Sequence[str] = (),
        declared_use: str = "unstated",
    ) -> Path: ...


class HostProvisioner(Protocol):
    """Acquire a host's direct release."""

    def __call__(
        self, *, declared_use: str = "unstated", pin: str | None = None, source: Path | None = None
    ) -> Path: ...


@dataclass(frozen=True)
class CacheLane:
    """One snapshot, all three of its stages, and the reason for each stage it does not have."""

    name: str
    subdir: str
    serves: str
    #: The lane's own CLI command, as an operator types it. **Not derivable from `name`** — the drug
    #: labels are `clinpgx build-labels` and the constraint snapshot is `gnomad constraint build` —
    #: which is exactly why it is a field: `cache status` used to compose `f"`{name} build`"` and so
    #: printed two commands that do not exist. A string a message interpolates has to come from where
    #: the command is declared, not from a naming convention two lanes do not follow.
    build_command: str | None
    resolve: CacheResolver
    #: Where this lane's snapshot lives when nobody points anywhere — the directory `resolve`
    #: looks in last. `prepare` needs it because it *writes* there, which `resolve` cannot say:
    #: a resolver returns `None` for an absent cache and an absent cache is exactly the case
    #: provisioning is for.
    default_dir: CacheDirectory
    #: The environment variable that overrides where this lane's snapshot is looked for (S89) — the
    #: same constant `resolve` reads, so the field cannot name a variable the resolver ignores. Every
    #: lane has one; the shared `locations.CACHE_BASE_VAR` moves all of their defaults at once and is
    #: deliberately not a lane attribute. This is the one attribute of a lane that was still a string
    #: literal inside its resolver, so a consumer generating a `.env.template`, clearing its test
    #: environment, or auditing which caches were provisioned by variable was hand-keeping a list of
    #: fourteen names — the exact thing this registry exists to make unnecessary.
    env_var: str
    rebuild: RebuildAdapter | None
    ensure: HubProvisioner | HostProvisioner | None
    #: The repo **this tier** publishes to. Ensembl's snapshot is on HuggingFace and this field is
    #: still `None` for it, which is not the omission it looks like: prepare-annotations cuts and
    #: uploads that slice, so a publish command here would be this repository claiming another's
    #: artifact. A per-host lane can also acquire directly from its curators without a publisher.
    publish_repo: str | None
    #: The declared-use gate. `None` makes no statement about terms. For the lane's licence,
    #: look up each key in `licence_sources` in `licensing.TERMS_BY_SOURCE`.
    terms: SourceTerms | None
    #: Why there is no `ensure`/`publish_repo`. Stated iff there is none — the guard asserts the
    #: biconditional, because a lane that gained a publish command and kept its excuse would go on
    #: telling operators to build their own.
    unpublished: str | None = None
    #: Why there is no `rebuild` adapter. **Two members, for two different reasons**, and the pair is
    #: worth naming because they look alike and are not: `ensembl`'s snapshot is built by
    #: prepare-annotations rather than here, so a rebuild command would be this repository claiming
    #: another's artifact; `alphagenome_avi` cannot be rebuilt by *anyone* without a file the tier is
    #: not allowed to fetch, so the adapter has no bytes to start from. The first is a division of
    #: labour, the second is an acquisition gate (`@acquisition-gate-is-not-a-read-gate`).
    unbuilt: str | None = None
    #: Why this lane is built **only when named** (`cache rebuild --only <lane>`), or `None` for every
    #: lane a bare `cache rebuild` and `cache prepare` build (0.9, RM431). Stated as a field for the
    #: reason `unbuilt` is one: the operator reads it where the lane was passed over. `cache prepare`
    #: never builds such a lane (it leaves a present one alone and reports an absent one *unavailable*,
    #: with this reason), and a bare `cache rebuild` reports it *not run*. `ensembl_rsid_index` alone:
    #: its build takes about 42 minutes and 6 GB from the Ensembl core, which no host should pay unasked.
    named_only: str | None = None
    #: Whether this lane's `ensure` takes the run's declared use (`declared_use=`), which the provisioners
    #: then pass it. Ensembl's groups and IPD's per-host fetch use the run's declaration. A field
    #: rather than a name compare in the provisioner,
    #: and a test holds it equal, lane by lane, to whether `ensure` has that parameter.
    ensure_takes_declared_use: bool = False
    #: For a derived lane, why the snapshot at a path no longer matches its parents (each parent's path as
    #: this machine resolves it, `None` when absent), or `None` when it does or cannot be compared (0.9,
    #: review round 1, item 11). `lane_status` then says `stale` and `prepare_lane` leaves it unready,
    #: never `present`: a moved parent is reported (`@a-derived-lane-has-parents-…`). Every lane with
    #: `parents` states it (a walk holds that): `ensembl_rsid_index` with the verdict its reader refuses the
    #: index by, `mitomap_miss` with `stale_parents`.
    stale_reason: Callable[[Path, Mapping[str, Path | None]], str | None] | None = None
    #: How this lane's snapshot names the release it holds (RM180). The default is the format
    #: tier's `snapshot.release_label`, `release.json`'s `dataset`, and since RM303 every lane uses it:
    #: ClinVar's builder used to write `clinvar_file_date` and no `dataset`, so `cache status` printed
    #: a blank label for the one lane that moves weekly, and this field carried a ClinVar override.
    #: The builder now writes `dataset`, and the snapshot model reads an older ClinVar release's
    #: `clinvar_file_date` through the same formula, so the override is gone. The field stays for a
    #: lane whose snapshot cannot state its label in `release.json` at all: since RM372 that is
    #: `ensembl`, whose split release carries a `manifest.json` and no `release.json`.
    #:
    #: Named `release_label` and not `label` because `RebuildOutcome.label` next door is the
    #: built/failed/not-run word, and one file with two `label`s that mean different things is how a
    #: reader learns the wrong one first.
    release_label: Callable[[Path], str | None] = snapshot_release_label
    #: This lane's own publish command, for a lane that **cannot be reached by
    #: `cache rebuild --publish`** (RM202). That loop walks lanes with a `rebuild` adapter, which is
    #: every publishable lane but one: `alphagenome_avi` has a `publish_repo` and no adapter, because
    #: its source is behind an eligibility gate and there is nothing for an unattended rebuild to
    #: fetch. RM198 gave it the repo and left it unreachable — a field nothing could act on.
    #:
    #: Stated as a field rather than composed, for the reason `build_command` is one: a string an
    #: operator is handed has to come from where the command is declared. The guard asserts the
    #: biconditional — a lane that can publish is reachable by exactly one of the two routes.
    publish_command: str | None = None
    #: The lanes this one is **derived from** (RM171). Empty for every lane that acquires its own
    #: bytes, which is all of them but `mitomap_miss` and `ensembl_rsid_index` (RM431).
    #:
    #: A field rather than knowledge inside the adapter, because three things follow from it and only
    #: one is the adapter's: the rebuild guard below (a child whose parents are not on disk reports
    #: *could not run*, never an empty result and never a failure attributed to the parent), the
    #: registry ordering (`prepare` walks this list top to bottom, so a parent has to precede its
    #: child or the first provisioning run builds the child from caches that arrive a moment later),
    #: and `cache status`, where an operator asking why an increment is empty needs to be told what it
    #: is derived from.
    parents: tuple[str, ...] = ()
    #: How big a provisioned snapshot is, as an **order of magnitude in whole megabytes** — never a
    #: byte count (S97, RM229). A first-run offer has to decide *does this fit, and is it worth
    #: asking*, and until this field existed the only way to price a lane was to `du` a box that
    #: already had it, which is the hand-kept list RM176 retired for names, kept for a number that
    #: drifts faster. Measured on a provisioned box on 2026-09-11 and rounded up; `1` means *at most
    #: a megabyte*. `None` means nobody has measured, which a caller reports as *size unknown* rather
    #: than guessing — a state the pinned test keeps distinct from a stale number by re-measuring
    #: every lane present on the machine it runs on. The measured size of a lane you already hold is
    #: `LaneStatus.size_bytes`; this is for the one you are deciding whether to fetch.
    #:
    #: **A derived lane's price is its parents'.** `mitomap_miss` is under a megabyte built and its
    #: parents are `mitomap` and `clinvar`, so on a blank box the honest cost of the increment is a
    #: ClinVar download. `provisioning_closure` walks `parents` transitively for exactly that sum.
    approx_mb: int | None = None
    #: The one file a lane's snapshot holds at its root in place of parquet under `data/`, or `None`
    #: for the parquet lanes (RM455): `strchive`'s catalogue and `acmg`'s list, the two its resolver
    #: finds by name (`locations._resolve_named_cache`), as a test asserts lane by lane. The publisher
    #: and its rehearsal read it from here; until RM455 `cache rebuild --publish` chose it by comparing
    #: `lane.name` with `"strchive"`, a rule a new root-file lane would have missed.
    payload_filename: str | None = None
    #: A per-host acquire stage reads the curators' release directly and never follows a Hub mirror.
    per_host: bool = False
    #: Explain a failed resolution at an occupied path when the lane can identify the bad file.
    occupied_reason: Callable[[Path], str | None] | None = None

    #: Keys in `TERMS_BY_SOURCE` for the lane, including notices without a named licence.
    #: Ensembl groups refine the core's terms through `snapshot_group_terms`.
    licence_sources: tuple[str, ...] = ()
    #: Whether `cache rebuild --source` hands this lane's builder a folder rather than one file (RM705): a
    #: builder reading several inputs at their published paths (a GWAS Catalog release folder, GTEx's
    #: archive beside its MAF table) takes the folder that holds them. The CLI checks the path against this
    #: before the run, so a folder offered to a one-file lane is refused before anything downloads.
    source_is_folder: bool = False
    #: Tables a keyed read may gate on narrower terms than the lane's own (RM721): `cpic`'s curation tables are
    #: CC0 while its `allele_definitions` keep PharmVar's no-sale bar, which `terms` carries for the whole lane.
    #: Declared on the lane, as data, so the gate names no lane; a table absent here gates on `terms`.
    table_terms: tuple[tuple[str, SourceTerms], ...] = ()
    #: Why the lane has no registered licence sources. Stated iff `licence_sources` is empty.
    no_licence_sources_reason: str | None = None
    no_builder_reason: str | None = None
    on_demand: bool = False
    mirror_repo: str | None = None

    def terms_for_table(self, *, table: str) -> SourceTerms | None:
        """The terms a keyed read of one table is gated on: its `table_terms` entry, else the lane's `terms`.

        Whole-snapshot acquisition (rebuild, ensure) always gates on `terms`, the strictest the lane holds.
        """
        return dict(self.table_terms).get(table, self.terms)

    def dataset_card(self, files: list[str]) -> str | None:
        """The Hub README for a publish of `files`, naming each parquet's terms, or `None` (RM724).

        Only a lane whose terms differ by table (`table_terms`, CPIC's today) writes its card: there one
        licence line on the card misstates every table it does not fit, so the card is derived from the
        same per-table gate the keyed reads use and moves with it. A lane with one set of terms leaves
        the card on the Hub as it is, so a hand-written card is never replaced by a narrower one.
        """
        if not self.table_terms:
            return None
        lines = [
            "---",
            "tags: [pharmacogenomics, just-dna]",
            f"pretty_name: {self.name.upper()} snapshot (just-dna)",
            "---",
            "",
            f"# {self.name.upper()} snapshot",
            "",
            f"This snapshot stores {self.name.upper()} data in Parquet files. "
            "[`just-dna-enricher`](https://pypi.org/project/just-dna-enricher/) maps each source's wording "
            "to its vocabularies when it reads the tables. Each source's attribution follows the table.",
            "",
            "## Licence and use by table",
            "",
            "| File | Source | Licence | Commercial use |",
            "| --- | --- | --- | --- |",
        ]
        # Walk the files actually being sent. The gate supplies the lane's terms for any
        # table outside its exceptions, including a new parquet with no keyed reader yet.
        sources: dict[str, SourceTerms] = {}
        for name in sorted(files):
            path = Path(name)
            if path.parent != Path(SNAPSHOT_DATA_DIRNAME) or path.suffix != ".parquet":
                continue
            terms = self.terms_for_table(table=path.stem)
            if terms is None:
                lines.append(f"| `{name}` | — | Unknown | Unknown |")
                continue
            sources[terms.source] = terms
            licence = terms.license or "Unknown"
            if terms.license_url:
                licence = f"[{licence}]({terms.license_url})"
            use = {True: "Permitted", False: "No sale", None: "Unknown"}[terms.commercial_use]
            lines.append(f"| `{name}` | `{terms.source}` | {licence} | {use} |")
        for source, terms in sorted(sources.items()):
            lines.extend(["", f"### `{source}`"])
            if terms.attribution:
                lines.extend(["", terms.attribution])
            if terms.notice:
                lines.extend(["", terms.notice])
        if self.terms is not None and self.terms.commercial_use is False:
            lines.extend(
                [
                    "",
                    "## Download the full snapshot",
                    "",
                    "The full download includes restricted data. To fetch it for non-commercial use, run",
                    "",
                    "```bash",
                    f"just-dna-enricher cache pull --only {self.name} --use non-commercial",
                    "```",
                ]
            )
        return "\n".join(lines) + "\n"

    def __post_init__(self) -> None:
        reason = self.no_licence_sources_reason
        if (reason is None) != bool(self.licence_sources) or (reason is not None and not reason.strip()):
            raise ValueError(f"{self.name}: state licence sources or a reason for their absence")

    @property
    def inspect(self) -> CacheResolver:
        """Resolve for a cache judgement that must report a filesystem error to its caller."""
        return self.resolve


# ── the adapters ────────────────────────────────────────────────────────────────────────────────
#
# Each calls the same `download_*` and `build_*` the lane's own CLI command calls, so there is one
# conversion algorithm with two callers rather than two implementations that have to agree. What is
# duplicated is flag plumbing, which is the half that legitimately differs: `clinvar build` offers
# `--vcf` for a file you already have, and a rebuild pass by definition does not have one.


# The lane flags select the keyword set of the registered adapter. Only the
# mirrored resolver with groups and a direct fetch take a declaration.
class _DirectLane(Protocol):
    name: str
    per_host: Literal[True]
    ensure_takes_declared_use: Literal[True]
    ensure: HostProvisioner


class _PlainLane(Protocol):
    name: str
    per_host: Literal[False]
    ensure_takes_declared_use: Literal[False]
    ensure: HubProvisioner


class _GroupedLane(Protocol):
    name: str
    per_host: Literal[False]
    ensure_takes_declared_use: Literal[True]
    ensure: _GroupProvisioner


def _provisionable(lane: CacheLane) -> TypeGuard[_DirectLane | _PlainLane | _GroupedLane]:
    if lane.ensure is None:
        return False
    # Check the full keyword set and the defaults. An extra required argument
    # would make even a provisioner with all the right keyword names unusable.
    try:
        signature = inspect.signature(lane.ensure)
        signature.bind()
        if lane.per_host is True and lane.ensure_takes_declared_use is True:
            signature.bind(declared_use="unstated", pin=None, source=None)
        elif lane.per_host is False and lane.ensure_takes_declared_use is True:
            signature.bind(_follow_hub=None, groups=(), declared_use="unstated")
        elif lane.per_host is False and lane.ensure_takes_declared_use is False:
            signature.bind(_follow_hub=None)
        else:
            return False
    except (TypeError, ValueError):
        return False
    return True


class _Declaration(TypedDict, total=False):
    """Fields read from a single Declaration record."""

    declared_use: str


def _ensure_declaration(lane: CacheLane, declared_use: str) -> _Declaration:
    """The declaration a lane's `ensure` takes beyond the hub intent, for a lane whose field says it takes one.

    Ensembl's recorded groups and the direct IPD-IMGT/HLA fetch take it.
    """
    return {"declared_use": declared_use} if lane.ensure_takes_declared_use else {}


def _gate(terms: SourceTerms | None, declared_use: str, lane: str) -> RebuildOutcome | None:
    """The declared-use gate, run before any bytes are taken. `None` means proceed.

    A refusal and a skip are different outcomes and stay different: `commercial` against a no-sale
    source is a `False` (the operator asked for something the terms forbid), while `unstated` is a
    `None` (nobody has said, so nothing was taken and nothing failed).
    """
    if terms is None:
        return None
    try:
        reason = check_declared_use(terms, declared_use)
    except LicenseRefusal as exc:
        return RebuildOutcome(lane, False, f"refused: {exc}")
    if reason is not None:
        return RebuildOutcome(lane, None, f"skipped: {reason}")
    return None


def _rebuild_clinvar(request: RebuildRequest) -> RebuildOutcome:
    """The VCF half **and** the citations half, because the published artifact carries both (RM179).

    This adapter built the VCF only, and `release.json` is written by that half — so every
    `cache rebuild clinvar --publish` uploaded a file describing one release over a repo whose
    `citations/citations.parquet` was still the previous one, and the block `build_citations` merges
    in to say so went with it. That is not hypothetical: on 2026-09-03 the published ClinVar snapshot
    held records from 2026-08-29 beside citations from 2026-06-27 and said nothing, because the
    2026-09-02 rebuild published a citations-free `release.json` over the one that had described the
    pair. The publisher adds and never deletes, so the sidecar survived its own description.

    Both halves or neither, and a failure in the second is a failed lane rather than a quieter
    success: what would otherwise be on disk is exactly the mixed-vintage artifact this exists to stop
    anyone publishing. `--source` stays the VCF's off-switch; the citations file and the VCV XML (RM495,
    the third half) are separate ClinVar downloads and are fetched even then, which is what this costs a
    fully offline rebuild: the XML alone is a 6.1 GB download and about an hour and a half to parse.
    A failure of any half fails the lane, naming the half it stopped at.
    """
    request.out_dir.mkdir(parents=True, exist_ok=True)
    try:
        vcf = request.source or clinvar_build.download_clinvar_vcf(request.out_dir / "clinvar.vcf.gz")
        result = clinvar_build.build_snapshot(vcf, request.out_dir)
    except (clinvar_build.ClinVarBuildError, FileNotFoundError, ImportError, OSError) as exc:
        return RebuildOutcome("clinvar", False, str(exc))
    step = "the citations half did not download"
    notice = ""
    try:
        citations_txt, citations_sha = clinvar_build.download_var_citations(
            request.out_dir / "var_citations.txt"
        )
        step = "citations downloaded, but the VCV XML did not download"
        xml_url, fallback = clinvar_build._rebuild_vcv_source()
        if fallback:
            notice = f" ({fallback})"
        xml, xml_sha = clinvar_build.download_vcv_xml(
            request.out_dir / clinvar_build.VCV_XML_FILENAME, url=xml_url
        )
        step = "citations and VCV XML downloaded, but the citations table did not build"
        citations = clinvar_build.build_citations(
            citations_txt,
            request.out_dir,
            source_url=clinvar_build.DEFAULT_CITATIONS_URL,
            source_sha256=citations_sha,
            vcv_xml=xml,
            vcv_xml_url=xml_url,
            vcv_xml_sha256=xml_sha,
        )
    except (clinvar_build.ClinVarBuildError, FileNotFoundError, ImportError, OSError) as exc:
        return RebuildOutcome(
            "clinvar",
            False,
            f"the records built ({result.record_count} over {len(result.chromosomes)} chromosomes); "
            f"{step}{notice}: {exc}. The snapshot in {request.out_dir} carries no citations table, so "
            f"publishing it would describe one release over a repo whose citations are another — build "
            f"the lane again, or add the sidecar with "
            f"`clinvar citations --download --download-vcv-xml --vcv-xml-url URL "
            f"--out {shlex.quote(str(request.out_dir))}`. Replace URL with the address of a ClinVar VCV "
            f"XML whose release date is at least as recent as the published one.",
            None,
        )
    return RebuildOutcome(
        "clinvar",
        True,
        f"{result.record_count} records over {len(result.chromosomes)} chromosomes, "
        f"clinvar_file_date {result.clinvar_file_date}, "
        f"{citations.row_count} citation links{notice}",
        result.out_dir,
    )


def _rebuild_constraint(request: RebuildRequest) -> RebuildOutcome:
    """The pinned gnomAD release, or the lane's default; `--source` is the file you hold for it (RM410).

    The pin picks the URL and the label. A `--source` file whose name states another release is
    refused rather than labelled with the pin, the one way a label could be wrong by construction.
    """
    release = request.pin or constraint_build._DEFAULT_RELEASE
    if request.source is not None:
        named = constraint_build._release_of(request.source.name)
        if named is not None and named != release:
            return RebuildOutcome(
                "constraint",
                False,
                f"--source {request.source.name} is gnomAD {named}, the build is for {release}: "
                f"pass --pin constraint={named}, or the {release} file",
            )
    request.out_dir.mkdir(parents=True, exist_ok=True)
    url = constraint_build._constraint_url(release)
    try:
        tsv = request.source or constraint_build.download_constraint_tsv(
            request.out_dir / constraint_build._constraint_filename(release), url
        )
        result = constraint_build.build_snapshot(tsv, request.out_dir, source_url=url)
    except (
        constraint_build.ConstraintBuildError,
        FileNotFoundError,
        ImportError,
        OSError,
    ) as exc:
        return RebuildOutcome("constraint", False, str(exc))
    return RebuildOutcome(
        "constraint",
        True,
        f"{result.gene_count} genes from {result.source_rows} transcript rows",
        result.out_dir,
    )


def _rebuild_dbsnp_history(request: RebuildRequest) -> RebuildOutcome:
    try:
        label = dbsnp_history_build.build_snapshot(request.out_dir, source=request.source)
    except (ValueError, OSError, EOFError, duckdb.Error) as exc:
        return RebuildOutcome("dbsnp_history", False, str(exc))
    return RebuildOutcome("dbsnp_history", True, label, request.out_dir)


def _rebuild_clinpgx(request: RebuildRequest) -> RebuildOutcome:
    refused = _gate(CLINPGX_TERMS, request.declared_use, "clinpgx")
    if refused is not None:
        return refused
    request.out_dir.mkdir(parents=True, exist_ok=True)
    try:
        sha: str | None = None
        dates: clinpgx_build.ArchiveDates | None = None
        archive = request.source
        if archive is None:
            archive, sha = clinpgx_build.download_clinpgx_zip(
                request.out_dir / clinpgx_build.CURRENT_ARCHIVE.archive
            )
            # RM283: on the same fetch, how the archive's age compares with its siblings'. A build
            # from a local archive asked nobody, so it records nothing.
            dates = clinpgx_build.probe_archive_dates()
        result = clinpgx_build.build_snapshot(
            archive,
            request.out_dir,
            source_url=clinpgx_build.DEFAULT_CLINPGX_URL,
            source_sha256=sha,
            archive_dates=dates,
        )
    except (clinpgx_build.ClinPgxArchiveError, ImportError, OSError) as exc:
        return RebuildOutcome("clinpgx", False, str(exc))
    return RebuildOutcome(
        "clinpgx",
        True,
        f"{result.annotation_count} annotations over {len(result.genes)} genes, "
        f"release {result.created_date}" + (f"; {result.staleness}" if result.staleness else ""),
        result.parquet_path.parent.parent,
    )


def _rebuild_cpic(request: RebuildRequest) -> RebuildOutcome:
    refused = _gate(CPIC_DEFINITION_TERMS, request.declared_use, "cpic")
    if refused is not None:
        return refused
    try:
        result = cpic_build.build_snapshot(request.out_dir)
    # The builder owns its error family (RM288); RM310 was this list, spelled here, missing one member.
    except cpic_build.ERRORS as exc:
        return RebuildOutcome("cpic", False, str(exc))
    return RebuildOutcome(
        "cpic",
        True,
        f"{result.total_rows} rows over {result.gene_count} genes",
        result.out_dir,
    )


def _rebuild_pharmvar(request: RebuildRequest) -> RebuildOutcome:
    refused = _gate(PHARMVAR_TERMS, request.declared_use, "pharmvar")
    if refused is not None:
        return refused
    # **The no-key case is decided before the request, not from the failure.** PharmVar has one flat
    # `PharmVarError` and its 401 is identical for an absent, a malformed and an unrecognised key, so
    # the exception cannot tell them apart and a caller reading the message would be parsing prose.
    # The distinction still matters: no key at all is the designed third state — the key is personal
    # and non-transferable, so a machine without one is a machine PharmVar never meant to serve —
    # while a configured key that then fails is asked-and-failed, and folding that into *not run*
    # would have a nightly rebuild stay quiet about a lane that broke (`@answered-is-not-absent`).
    # The `.env` is read at the point the credential is read (`@credential-where-read`), through the
    # same `env_value` `PharmVarClient.__init__` uses. Before RM176 the client read it and this guard did not, so a key that lives only
    # in a `.env` — which is where this workspace's does — is visible to the *builder* and was
    # invisible to this guard. The lane then reported "no key" and never built, on the one machine
    # most likely to have one. A pre-check that answers differently from the code it is guarding is
    # worse than no pre-check.
    if not env_value(pharmvar.API_KEY_ENV):
        return RebuildOutcome(
            "pharmvar",
            None,
            f"{missing_credential_reason(pharmvar.API_KEY_ENV)}. PharmVar's terms §2 make the key "
            f"personal and non-transferable, so there is nothing to fall back to",
        )
    try:
        result = pharmvar_build.build_snapshot(request.out_dir)
    except pharmvar_build.ERRORS as exc:
        return RebuildOutcome("pharmvar", False, str(exc))
    return RebuildOutcome(
        "pharmvar",
        True,
        f"{result.allele_count} alleles over {result.gene_count} genes on {result.genome_build}",
        result.out_dir,
    )


def _rebuild_civic(request: RebuildRequest) -> RebuildOutcome:
    if request.pin is None:
        return RebuildOutcome(
            "civic",
            None,
            "needs a release date to pin (--pin civic=<YYYY-MM-DD>): CIViC publishes dated bulk "
            "files and a build from an unnamed one cannot be re-run",
        )
    if request.source is not None:
        return RebuildOutcome(
            "civic",
            None,
            "takes three input files (evidence, variants, profiles) and --source can name one, so "
            "a local build goes through `civic build` — two of the three is not a build",
        )
    request.out_dir.mkdir(parents=True, exist_ok=True)
    # **The three TSVs and no VCF, which is `civic build`'s own default.** RM169 made `--submitted`
    # opt-in because the release VCF *widens the status basis* — it admits submitted-but-not-accepted
    # evidence — so a rebuild that fetched it unconditionally would produce a different snapshot from
    # the same release than the per-lane command does. Two callers, one release, two artifacts is
    # exactly the fork this endpoint exists to prevent, and the wider basis is a curation decision
    # rather than a build option.
    names = (
        civic_build.CIVIC_EVIDENCE_FILE,
        civic_build.CIVIC_VARIANT_FILE,
        civic_build.CIVIC_PROFILE_FILE,
    )
    try:
        got = {
            name: civic_build.download_civic_file(
                request.out_dir / name, civic_build.civic_release_url(request.pin, name)
            )
            for name in names
        }
        result = civic_build.build_snapshot(
            got[names[0]].path,
            got[names[1]].path,
            got[names[2]].path,
            request.out_dir,
            release=request.pin,
            evidence_sha256=got[names[0]].sha256,
            variant_sha256=got[names[1]].sha256,
            profile_sha256=got[names[2]].sha256,
        )
    except (civic_build.CivicBuildError, ImportError, OSError) as exc:
        return RebuildOutcome("civic", False, str(exc))
    return RebuildOutcome(
        "civic",
        True,
        f"{result.record_count} rows over {result.variants} variants, dataset {result.dataset}, "
        f"status basis {result.status_basis}",
        result.parquet_file.parent.parent,
    )


def _rebuild_pubmind(request: RebuildRequest) -> RebuildOutcome:
    refused = _gate(PUBMIND_TERMS, request.declared_use, "pubmind")
    if refused is not None:
        return refused
    request.out_dir.mkdir(parents=True, exist_ok=True)
    try:
        if request.source is not None:
            result = pubmind_build.build_snapshot(request.source, request.out_dir)
        else:
            fetched = pubmind_build.download_pubmind_table(request.out_dir / "hg38_pubmind_db.txt.gz")
            result = pubmind_build.build_snapshot(
                fetched.path,
                request.out_dir,
                source_url=fetched.url,
                source_sha256=fetched.sha256,
                source_etag=fetched.etag,
                source_last_modified=fetched.last_modified,
            )
    except (pubmind_build.PubMindBuildError, ImportError, OSError) as exc:
        return RebuildOutcome("pubmind", False, str(exc))
    return RebuildOutcome(
        "pubmind",
        True,
        f"{result.record_count} of {result.input_rows} rows kept, dataset {result.dataset}",
        result.parquet_file.parent.parent,
    )


def _rebuild_gtex_eqtl(request: RebuildRequest) -> RebuildOutcome:
    try:
        label = gtex_eqtl_build.build_snapshot(request.out_dir, source=request.source)
    except (gtex_eqtl_build.GtexEqtlError, OSError) as exc:
        return RebuildOutcome("gtex_eqtl", False, str(exc))
    return RebuildOutcome("gtex_eqtl", True, label, request.out_dir)


def _rebuild_opentargets(request: RebuildRequest) -> RebuildOutcome:
    """Mirror the pinned release (or read `--source`, a directory of `<dataset>/part-*.parquet`) and flatten it.

    The pin is the Platform release directory; with none the lane's own pinned release is built, never
    `latest/`, so two unattended rebuilds name the same bytes.
    """
    request.out_dir.mkdir(parents=True, exist_ok=True)
    release = request.pin or opentargets_build.OPENTARGETS_RELEASE
    try:
        mirror = request.source
        if mirror is None:
            # Per release, so a new pin never reads the old one's parts; dropped after a good build,
            # because the ~22 GB mirror would otherwise sit inside a lane of a few GB.
            mirror = request.out_dir / "source" / release
            opentargets_build.download_release(mirror, release=release)
        result = opentargets_build.build_snapshot(mirror, request.out_dir, release=release)
        if request.source is None:
            shutil.rmtree(request.out_dir / "source")
    except (opentargets_build.OpenTargetsBuildError, FileNotFoundError, ImportError, OSError) as exc:
        return RebuildOutcome("opentargets", False, str(exc))
    return RebuildOutcome(
        "opentargets",
        True,
        f"dataset {opentargets_build.release_label(release)}, "
        + ", ".join(f"{n} {c}" for n, c in result.row_counts.items()),
        result.out_dir,
    )


def _rebuild_mane(request: RebuildRequest) -> RebuildOutcome:
    if request.source is not None:
        return RebuildOutcome(
            "mane",
            None,
            "takes three input files (summary, changed accessions, negative roster) and --source "
            "can name one, so a local build goes through `mane build` — two of the three is not a "
            "snapshot",
        )
    request.out_dir.mkdir(parents=True, exist_ok=True)
    try:
        # No pin is fine here and is not the CIViC case: MANE publishes the version list itself, so
        # an unpinned build discovers the current release and then pins to its versioned directory.
        # The snapshot ends up naming a release either way, which is the property CIViC's cannot.
        pinned = request.pin or mane_build.discover_current_release()
        versions = mane_build.download_mane_file(
            request.out_dir / mane_build.MANE_VERSIONS_FILENAME, mane_build.mane_versions_url(pinned)
        )
        downloads = {
            table.name: mane_build.download_mane_file(
                request.out_dir / f"MANE.GRCh38.v{pinned}.{table.source_suffix}",
                mane_build.mane_release_url(pinned, table.source_suffix),
            )
            for table in mane_build.MANE_TABLES
        }
        result = mane_build.build_snapshot(
            {name: got.path for name, got in downloads.items()},
            request.out_dir,
            versions_file=versions.path,
            release=pinned,
            downloads=downloads,
        )
    except (mane_build.ManeBuildError, FileNotFoundError, ImportError, OSError) as exc:
        return RebuildOutcome("mane", False, str(exc))
    return RebuildOutcome(
        "mane",
        True,
        f"dataset {result.dataset}, " + ", ".join(f"{n} {c}" for n, c in result.rows.items()),
        result.out_dir,
    )


def _rebuild_gwas_catalog(request: RebuildRequest) -> RebuildOutcome:
    name = GWAS_CATALOG_TERMS.source
    try:
        label = gwas_catalog_build.build_snapshot(request.out_dir, source=request.source, pin=request.pin)
    except (gwas_catalog_build.GwasCatalogBuildError, OSError) as exc:
        return RebuildOutcome(name, False, str(exc))
    return RebuildOutcome(name, True, label, request.out_dir)


def _rebuild_ipd_imgt_hla(request: RebuildRequest) -> RebuildOutcome:
    name = IPD_IMGT_HLA_TERMS.source
    try:
        label = ipd_imgt_hla_build.build_snapshot(
            request.out_dir,
            pin=request.pin or ipd_imgt_hla_build.DEFAULT_PIN,
            source=request.source,
            declared_use=request.declared_use,
        )
    except (ipd_imgt_hla_build.IpdHlaUnavailable, LicenseRefusal, OSError) as exc:
        return RebuildOutcome(name, False, str(exc))
    return RebuildOutcome(name, True, label, request.out_dir)


def _rebuild_strchive(request: RebuildRequest) -> RebuildOutcome:
    try:
        result = strchive_build.build_strchive_snapshot(
            request.out_dir,
            catalogue=request.source,
            release=request.pin,
        )
    except (strchive_build.StrchiveError, OSError) as exc:
        return RebuildOutcome("strchive", False, str(exc))
    if result.dataset is None:
        # Built, and honestly unlabelled. Not a failure: the catalogue is usable, and the thing it
        # cannot do — name the release a comparison ran against — is stated rather than papered over.
        return RebuildOutcome(
            "strchive",
            True,
            f"{result.locus_count} loci from the default branch, unlabelled (pass --pin "
            f"strchive=<tag> for a snapshot that can name its release)",
            result.catalogue_file.parent,
        )
    return RebuildOutcome(
        "strchive",
        True,
        f"{result.locus_count} loci, dataset {result.dataset}",
        result.catalogue_file.parent,
    )


def _rebuild_drug_labels(request: RebuildRequest) -> RebuildOutcome:
    refused = _gate(CLINPGX_TERMS, request.declared_use, "drug_labels")
    if refused is not None:
        return refused
    request.out_dir.mkdir(parents=True, exist_ok=True)
    try:
        sha: str | None = None
        archive = request.source
        if archive is None:
            archive, sha = drug_labels_build.download_drug_labels_zip(
                request.out_dir / "drugLabels.zip", drug_labels_build.DEFAULT_DRUG_LABELS_URL
            )
        result = drug_labels_build.build_drug_label_snapshot(
            archive,
            request.out_dir,
            source_url=drug_labels_build.DEFAULT_DRUG_LABELS_URL,
            source_sha256=sha,
        )
    except (drug_labels_build.DrugLabelError, ImportError, OSError) as exc:
        return RebuildOutcome("drug_labels", False, str(exc))
    return RebuildOutcome(
        "drug_labels",
        True,
        f"{result.label_count} labels from {', '.join(result.regulators)}, "
        f"release {result.created_date or 'undated'}",
        result.out_dir,
    )


#: Where a checkout keeps the ACMG SF workbook, and the pattern rather than a pinned filename: the
#: list is versioned (v3.2 → v3.3 in June 2025) and a constant naming one version would stop finding
#: the asset the day the next one lands, silently, in the direction that scrapes NCBI's stale page.
ACMG_WORKBOOK_GLOB = "acmg_sf_v*.xlsx"


def _checkout_assets() -> list[pathlib.Path]:
    """Every `assets/` directory this process can plausibly be running out of, nearest first.

    Two, because `cache rebuild` is run both ways: from the checkout root (walk up from the working
    directory, which is what an operator's shell is in) and through an editable workspace install
    from somewhere else (relative to this module). A non-editable install resolves the second to a
    path inside site-packages that does not exist, and falls through — which is correct rather than
    unlucky: **`assets/` is deliberately not in the wheel.** The workbook is ACMG/Elsevier
    supplementary material, and shipping it in a published package is the redistribution question the
    registry records as unestablished for this lane. A checkout may use its own copy; a `pip install`
    supplies its own.
    """
    here = pathlib.Path(__file__).resolve()
    candidates = [parent / "assets" for parent in pathlib.Path.cwd().resolve().parents]
    candidates.insert(0, pathlib.Path.cwd().resolve() / "assets")
    candidates.extend(parent / "assets" for parent in here.parents)
    seen: set[pathlib.Path] = set()
    out: list[pathlib.Path] = []
    for path in candidates:
        if path not in seen and path.is_dir():
            seen.add(path)
            out.append(path)
    return out


def _acmg_workbook_in_the_checkout() -> tuple[pathlib.Path | None, str | None]:
    """The checkout's workbook, or `None` and the reason there is not exactly one.

    **Never picks between two.** A directory holding `acmg_sf_v3.3.xlsx` and `acmg_sf_v3.4.xlsx` has
    two answers and no stated ordering between them — "the highest version" is an ordering somebody
    would have to define, and filename sort is not it. So several is reported like none, naming them,
    and the operator says which with `--source` (`@multiplicity-is-a-finding`).
    """
    for assets in _checkout_assets():
        found = sorted(assets.glob(ACMG_WORKBOOK_GLOB))
        if len(found) == 1:
            return found[0], None
        if found:
            return None, (
                f"{assets} holds {len(found)} ACMG workbooks ({', '.join(p.name for p in found)}) "
                f"and nothing orders them — name one with --source acmg=<file.xlsx>"
            )
    return None, None


def _rebuild_acmg(request: RebuildRequest) -> RebuildOutcome:
    source, ambiguous = (request.source, None)
    if source is None:
        source, ambiguous = _acmg_workbook_in_the_checkout()
    if source is None:
        return RebuildOutcome(
            "acmg",
            None,
            ambiguous
            or (
                "needs the ACMG SF workbook (--source acmg=<file.xlsx>): it is Elsevier "
                "supplementary material, so nothing fetches it. A checkout's own "
                f"assets/{ACMG_WORKBOOK_GLOB} is used when there is one and this is not a checkout"
            ),
        )
    request = RebuildRequest(
        out_dir=request.out_dir,
        declared_use=request.declared_use,
        pin=request.pin,
        source=source,
    )
    try:
        # `.resolve()` first: `Path("./x.xlsx").as_uri()` raises on a relative path, and a
        # relative path is what an operator types — `--source acmg=./acmg_sf_v3.3.xlsx` is the
        # documented invocation, so the documented one was the one that produced a traceback.
        workbook = source.resolve()
        sf_list = acmg_build.build_acmg_snapshot(workbook, request.out_dir, source_url=workbook.as_uri())
    except (acmg_build.AcmgSfError, ImportError, OSError) as exc:
        return RebuildOutcome("acmg", False, str(exc))
    return RebuildOutcome(
        "acmg",
        True,
        f"SF v{sf_list.version}: {len(sf_list.genes)} genes over {len(sf_list.findings)} rows, "
        f"from {workbook.name}",
        request.out_dir,
    )


def _rebuild_mitomap(request: RebuildRequest) -> RebuildOutcome:
    request.out_dir.mkdir(parents=True, exist_ok=True)
    try:
        if request.source is not None:
            # The off-switch: a dump the operator already holds, and the only route with no network.
            # It carries no `Last-Modified`, so the snapshot is honestly unlabelled rather than
            # labelled from an mtime — a file's modification time is a fact about this disk.
            result = mitomap_build.build_snapshot(request.source, request.out_dir)
        else:
            fetched = mitomap_build.download_mitomap_dump(request.out_dir / "mitomap.dump.sql.gz")
            result = mitomap_build.build_snapshot(
                fetched.path,
                request.out_dir,
                source_url=fetched.url,
                source_sha256=fetched.sha256,
                source_last_modified=fetched.last_modified,
            )
    except (mitomap.MitomapError, ImportError, OSError) as exc:
        return RebuildOutcome("mitomap", False, str(exc))
    return RebuildOutcome(
        "mitomap",
        True,
        f"{', '.join(f'{name} {count}' for name, count in result.rows.items())}, "
        f"{result.citation_links} citation links, dataset {result.dataset or 'unlabelled'}",
        result.out_dir,
    )


def _rebuild_mitomap_miss(request: RebuildRequest) -> RebuildOutcome:
    """The derived lane. `rebuild_lane`'s parent guard has already run, so both are on disk here.

    That split is deliberate: the adapter never answers "the parents are missing", because that
    answer is the same for every derived lane and belongs where `lane.parents` is read. What is left
    here is the join itself.
    """
    request.out_dir.mkdir(parents=True, exist_ok=True)
    try:
        result = mitomap_miss_build.build_miss_snapshot(
            request.parents["mitomap"],
            request.parents["clinvar"],
            request.out_dir,
        )
    except (mitomap.MitomapError, ImportError, OSError) as exc:
        return RebuildOutcome("mitomap_miss", False, str(exc))
    return RebuildOutcome(
        "mitomap_miss",
        True,
        ", ".join(f"{name} {count}" for name, count in result.buckets.items())
        + f" against {result.clinvar_keys} ClinVar chrMT alleles",
        result.out_dir,
    )


def _mitomap_miss_label(path: Path) -> str | None:
    """The increment's release label: a stated `dataset`, else both parents or none (RM561).

    The builder writes `parents` and no `dataset`, so the default reader left `cache status` blank; the pair
    is `mitomap_miss_build.miss_dataset_label`'s, the label the drafter already writes on the licence row.
    """
    return snapshot_release_label(path) or mitomap_miss_build.miss_dataset_label(
        mitomap_miss_build.read_miss_release(path)
    )


def _mitomap_miss_stale(miss: Path, parents: Mapping[str, Path | None]) -> str | None:
    """`CacheLane.stale_reason` for the MITOMAP increment: `stale_parents`, the verdict `draft` warns by.

    A parent that is absent here is left out, as `stale_parents` leaves out one that is gone: a parent that
    cannot be compared did not move (`@a-derived-lane-has-parents-…`).
    """
    located = {name: path for name, path in parents.items() if path is not None}
    moved = mitomap_miss_build.stale_parents(miss, parents=located)
    if not moved:
        return None

    def label(pin: Mapping[str, object]) -> str:
        return _required_text(pin.get("dataset") or pin.get("clinvar_file_date") or "unlabelled")

    said = "; ".join(
        f"the {name} parent has moved since this increment was built (pinned {label(pinned)}, now {label(current)})"
        for name, (pinned, current) in sorted(moved.items())
    )
    return f"{said}; rebuild it with `just-dna-enricher mitomap miss`"


def _rsid_index_stale(index: Path, parents: Mapping[str, Path | None]) -> str | None:
    """`CacheLane.stale_reason` for the rsID index: the reader's own verdict against the core beside it."""
    core = parents.get("ensembl")
    return ensembl_rsid_index_build._moved_parent(index, core) if core is not None else None


def _rebuild_ensembl_rsid_index(request: RebuildRequest) -> RebuildOutcome:
    """The rsID index of the Ensembl core on disk (RM431). `rebuild_lane`'s parent guard has run.

    Only this route builds it, and only when the lane is named (`CacheLane.named_only`): no `ensure`
    does, and neither `cache prepare` nor a bare `cache rebuild` reaches it, so a pull,
    `enrich(download=True)` and a provisioning run pay nothing for it.
    """
    request.out_dir.mkdir(parents=True, exist_ok=True)
    try:
        result = ensembl_rsid_index_build.build_rsid_index(request.parents["ensembl"], request.out_dir)
    except (ensembl_rsid_index_build.RsidIndexError, OSError) as exc:
        return RebuildOutcome("ensembl_rsid_index", False, str(exc))
    return RebuildOutcome(
        "ensembl_rsid_index",
        True,
        f"{result.rows:,} rsID loci of {result.parent['release_id']}, {result.size_bytes / 1e6:,.0f} MB in "
        f"{result.seconds:,.0f} s",
        result.out_dir,
    )


def _rebuild_clinvar_gkm(request: RebuildRequest) -> RebuildOutcome:
    """Download ClinVar-GKM's two Parquet inputs whole, verify them, cut the indel witness (RM305).

    **A pin cannot select a release here**: the source publishes one Parquet set and overwrites it
    every week, so the only release on offer is the current one. A pin is therefore checked rather
    than obeyed, and a pin the source no longer serves is could-not-run, never a build of something
    else under the pinned name. `--source` names one file and this lane takes three (two Parquet files
    and the manifest that verifies them), so a local build goes through `clinvar-gkm build`.
    """
    if request.source is not None:
        return RebuildOutcome(
            "clinvar_gkm",
            None,
            "takes three input files (allele.parquet, variation.parquet and the manifest.json that "
            "verifies them) and --source can name one, so a local build goes through `clinvar-gkm "
            "build --allele … --variation … --manifest …`",
        )
    request.out_dir.mkdir(parents=True, exist_ok=True)
    try:
        client = ClinVarGkmClient()
        pinned = None
        if request.pin is not None:
            pinned = client.parquet_manifest()
            if pinned.source_release != request.pin:
                return RebuildOutcome(
                    "clinvar_gkm",
                    None,
                    f"pinned to {request.pin}, and ClinVar-GKM serves only its current Parquet set "
                    f"({pinned.source_release}); no earlier set can be downloaded",
                )
        # The manifest the pin was checked against is the one verified and built, never a re-read.
        result = clinvar_gkm_build.download_and_build(request.out_dir, client=client, manifest=pinned)
    except (ClinVarGkmError, ImportError, OSError) as exc:
        return RebuildOutcome("clinvar_gkm", False, str(exc))
    lag = (
        f"; the source's newest weekly release is {result.latest_release}, which has no Parquet yet"
        if result.source_lags
        else ""
    )
    return RebuildOutcome(
        "clinvar_gkm",
        True,
        f"{result.row_count} indel rows from {result.counts.alleles} alleles "
        f"({result.with_rsid} with an rsID), dataset {result.dataset}{lag}",
        result.out_dir,
    )


# ── the registry ────────────────────────────────────────────────────────────────────────────────
#
# A list rather than a dict, because the order is what `cache status` prints and a deployment reads
# it top to bottom: the four snapshots an ordinary enrich reaches first, then the licence-gated PGx
# block, then the operator-built references. `@deterministic-ordering` applies to a printed roster
# for the same reason it applies to parquet rows.

CACHE_LANES: list[CacheLane] = [
    CacheLane(
        name="ensembl",
        no_builder_reason="prepare-annotations builds the Ensembl snapshot outside this tier",
        approx_mb=15000,
        build_command=None,
        subdir=ENSEMBL_SUBDIR,
        env_var=ENSEMBL_CACHE_VAR,
        serves="rsID → coordinate (enrich)",
        resolve=resolve_ensembl_reference,
        default_dir=default_ensembl_cache_dir,
        rebuild=None,
        ensure=ensure_snapshot,
        publish_repo=None,
        terms=None,
        licence_sources=(ENSEMBL_TERMS.source,),
        unbuilt=(
            "built by prepare-annotations, not here: the snapshot is cut from Ensembl's variation VCF "
            "by that repository's pipeline, and this tier only consumes it"
        ),
        # The split release states its release only in `manifest.json` (RM372).
        release_label=ensembl_release_label,
        # Its recorded groups are re-pulled under the run's use (RM437).
        ensure_takes_declared_use=True,
    ),
    CacheLane(
        name="ensembl_rsid_index",
        approx_mb=6100,
        build_command="cache rebuild --only ensembl_rsid_index",
        subdir=ENSEMBL_RSID_INDEX_SUBDIR,
        env_var=ENSEMBL_RSID_INDEX_CACHE_VAR,
        serves="rsID → (chrom, start) over the Ensembl core, so lookup_loci by rsID prunes (RM431)",
        resolve=resolve_ensembl_rsid_index_reference,
        default_dir=default_ensembl_rsid_index_cache_dir,
        rebuild=_rebuild_ensembl_rsid_index,
        ensure=None,
        publish_repo=None,
        terms=None,
        licence_sources=(ENSEMBL_TERMS.source,),
        # Local only by the registry's answer (the pm, 2026-11-16): both proxy boxes hold the Ensembl lane
        # and build their own, and a pulled index would pin a core its holder may not have.
        unpublished=(
            "derived, and local only: the index of the Ensembl core on this machine, pinned to that core's "
            "release and files, so a pulled copy would index somebody else's. Build it from the core with "
            "`cache rebuild --only ensembl_rsid_index`"
        ),
        # About 42 minutes and 6 GB from the 2026-07-13 core (RM431's measurement): built only when named
        # (the pm, 2026-11-18), so a provisioning run and a nightly rebuild never pay it unasked.
        named_only=(
            "built only when named, `cache rebuild --only ensembl_rsid_index` (about 42 minutes and 6 GB "
            "from the Ensembl core), so neither `cache prepare` nor a bare `cache rebuild` builds it"
        ),
        parents=("ensembl",),
        stale_reason=_rsid_index_stale,
    ),
    CacheLane(
        name="clinvar",
        approx_mb=300,
        build_command="clinvar build",
        subdir=CLINVAR_SUBDIR,
        env_var=CLINVAR_CACHE_VAR,
        serves="clinical records (enrich, draft-panel)",
        resolve=resolve_clinvar_reference,
        default_dir=default_clinvar_cache_dir,
        rebuild=_rebuild_clinvar,
        ensure=ensure_clinvar_snapshot,
        publish_repo=DEFAULT_CLINVAR_REPO_ID,
        terms=None,
        licence_sources=(CLINVAR_TERMS.source,),
    ),
    CacheLane(
        name="constraint",
        approx_mb=1,
        build_command="gnomad constraint build",
        subdir=CONSTRAINT_SUBDIR,
        env_var=CONSTRAINT_CACHE_VAR,
        serves="gnomAD v4.1 gene constraint (gene-metrics)",
        resolve=resolve_constraint_reference,
        default_dir=default_constraint_cache_dir,
        rebuild=_rebuild_constraint,
        ensure=ensure_constraint_snapshot,
        publish_repo=DEFAULT_CONSTRAINT_REPO_ID,
        terms=None,
        licence_sources=(GNOMAD_TERMS.source,),
    ),
    CacheLane(
        name="dbsnp_history",
        approx_mb=157,  # 110 MB + 47 MB in the build-157 trial, before the chromosome filter
        build_command="dbsnp-history build",
        subdir=DBSNP_HISTORY_SUBDIR,
        env_var=DBSNP_HISTORY_CACHE_VAR,
        serves="offline placements for merged and unsupported rsIDs",
        resolve=resolve_dbsnp_history_reference,
        default_dir=default_dbsnp_history_cache_dir,
        rebuild=_rebuild_dbsnp_history,
        ensure=ensure_dbsnp_history_snapshot,
        publish_repo=DEFAULT_DBSNP_HISTORY_REPO_ID,
        terms=_DBSNP_TERMS,
        licence_sources=(_DBSNP_TERMS.source,),
    ),
    CacheLane(
        name="clinpgx",
        approx_mb=1,
        build_command="clinpgx build",
        subdir=CLINPGX_SUBDIR,
        env_var=CLINPGX_CACHE_VAR,
        serves="clinical annotations (clinpgx check)",
        resolve=resolve_clinpgx_reference,
        default_dir=default_clinpgx_cache_dir,
        rebuild=_rebuild_clinpgx,
        ensure=ensure_clinpgx_snapshot,
        publish_repo=DEFAULT_CLINPGX_REPO_ID,
        terms=CLINPGX_TERMS,
        licence_sources=(CLINPGX_TERMS.source,),
    ),
    CacheLane(
        name="cpic",
        approx_mb=1,
        build_command="cpic build",
        subdir=CPIC_SUBDIR,
        env_var=CPIC_CACHE_VAR,
        serves="alleles/diplotypes/recommendations (pgx, draft)",
        resolve=resolve_cpic_reference,
        default_dir=default_cpic_cache_dir,
        rebuild=_rebuild_cpic,
        ensure=ensure_cpic_snapshot,
        publish_repo=DEFAULT_CPIC_REPO_ID,
        terms=CPIC_DEFINITION_TERMS,
        licence_sources=(CPIC_TERMS.source, CPIC_DEFINITION_TERMS.source),
        # Named, never derived by exclusion (RM739): a table added to the lane is gated on `terms`, the
        # stricter, until somebody classifies it as CPIC's own curation here.
        table_terms=tuple(
            (Path(name).stem, CPIC_TERMS)
            for name in (
                cpic_build.ALLELES_PARQUET,
                cpic_build.DIPLOTYPES_PARQUET,
                cpic_build.GENES_PARQUET,
                cpic_build.RECOMMENDATIONS_PARQUET,
            )
        ),
    ),
    CacheLane(
        name="drug_labels",
        approx_mb=1,
        build_command="clinpgx build-labels",
        subdir=DRUG_LABELS_SUBDIR,
        env_var=DRUG_LABELS_CACHE_VAR,
        serves="regulator drug labels (clinpgx check-labels)",
        resolve=resolve_drug_labels_reference,
        default_dir=default_drug_labels_cache_dir,
        rebuild=_rebuild_drug_labels,
        ensure=ensure_drug_labels_snapshot,
        publish_repo=DEFAULT_DRUG_LABELS_REPO_ID,
        terms=CLINPGX_TERMS,
        licence_sources=(CLINPGX_TERMS.source,),
    ),
    CacheLane(
        name="pharmvar",
        approx_mb=1,
        build_command="pharmvar build",
        subdir=PHARMVAR_SUBDIR,
        env_var=PHARMVAR_CACHE_VAR,
        serves="star alleles (pgx)",
        resolve=resolve_pharmvar_reference,
        default_dir=default_pharmvar_cache_dir,
        rebuild=_rebuild_pharmvar,
        ensure=None,
        publish_repo=None,
        terms=PHARMVAR_TERMS,
        licence_sources=(PHARMVAR_TERMS.source,),
        unpublished=(
            "refused: the bulk data is pulled under a key PharmVar's terms §2 make personal and "
            "non-transferable, and no axis SourceTerms records covers passing that on. Build your "
            "own with `pharmvar build --out <dir>`"
        ),
    ),
    CacheLane(
        name="pubmind",
        approx_mb=11,
        build_command="pubmind build",
        subdir=PUBMIND_SUBDIR,
        env_var=PUBMIND_CACHE_VAR,
        serves="literature-derived verdicts (pubmind checks)",
        resolve=resolve_pubmind_reference,
        default_dir=default_pubmind_cache_dir,
        rebuild=_rebuild_pubmind,
        ensure=None,
        publish_repo=None,
        terms=PUBMIND_TERMS,
        licence_sources=(PUBMIND_TERMS.source,),
        unpublished=(
            "refused: the ANNOVAR-distributed table is CC BY-NC-ND 4.0, and the snapshot is "
            "adapted material NoDerivatives forbids sharing. Build your own with `pubmind build`"
        ),
    ),
    CacheLane(
        name=GWAS_CATALOG_TERMS.source,
        # NOT yet measured: the pm's 20 MB of reduced contexts plus the projected associations, from
        # the 2026-11-19 sources (52 MB and 98 MB). The real build re-measures it (RM229's test).
        approx_mb=50,
        build_command="gwas-catalog-build",
        subdir=GWAS_CATALOG_SUBDIR,
        env_var=GWAS_CATALOG_CACHE_VAR,
        serves="one dated release's curated associations, study ancestry and Ensembl gene contexts (gwas --offline)",
        resolve=resolve_gwas_catalog_reference,
        default_dir=default_gwas_catalog_cache_dir,
        rebuild=_rebuild_gwas_catalog,
        source_is_folder=True,
        ensure=ensure_gwas_catalog_snapshot,
        publish_repo=DEFAULT_GWAS_CATALOG_REPO_ID,
        terms=None,
        licence_sources=(GWAS_CATALOG_TERMS.source,),
    ),
    CacheLane(
        name="civic",
        approx_mb=1,
        build_command="civic build",
        subdir=CIVIC_SUBDIR,
        env_var=CIVIC_CACHE_VAR,
        serves="curated cancer interpretations (draft-panel --source civic)",
        resolve=resolve_civic_reference,
        default_dir=default_civic_cache_dir,
        rebuild=_rebuild_civic,
        ensure=ensure_civic_snapshot,
        publish_repo=DEFAULT_CIVIC_REPO_ID,
        terms=None,
        licence_sources=(CIVIC_TERMS.source,),
    ),
    CacheLane(
        name="strchive",
        approx_mb=1,
        build_command="strchive build",
        subdir=STRCHIVE_SUBDIR,
        env_var=STRCHIVE_CACHE_VAR,
        serves="repeat-locus bands, identities and association grades (check-repeat-bands, draft-repeats, strchive-validity)",
        resolve=resolve_strchive_reference,
        default_dir=default_strchive_cache_dir,
        rebuild=_rebuild_strchive,
        ensure=ensure_strchive_snapshot,
        publish_repo=DEFAULT_STRCHIVE_REPO_ID,
        terms=None,
        licence_sources=(STRCHIVE_TERMS.source,),
        payload_filename=STRCHIVE_CATALOGUE_FILENAME,
    ),
    CacheLane(
        name="mitomap",
        approx_mb=1,
        build_command="mitomap build",
        subdir=MITOMAP_SUBDIR,
        env_var=MITOMAP_CACHE_VAR,
        serves="curated mtDNA variants, the miss lane's parent (draft-panel --source mitomap-miss)",
        resolve=resolve_mitomap_reference,
        default_dir=default_mitomap_cache_dir,
        rebuild=_rebuild_mitomap,
        ensure=ensure_mitomap_snapshot,
        publish_repo=DEFAULT_MITOMAP_REPO_ID,
        # `terms=None` even though `MITOMAP_TERMS` exists, and the field is what decides it: this
        # column is the declared-use **gate**, not the licence. CC BY 3.0 states commercial and
        # clinical use free, so `check_declared_use` would answer `None` on every declaration and a
        # gate that cannot refuse is a gate nobody should have to read. ClinVar and STRchive have
        # terms constants and a `None` here for the same reason.
        terms=None,
        licence_sources=(MITOMAP_TERMS.source,),
    ),
    CacheLane(
        name="mitomap_miss",
        approx_mb=1,
        # The increment's builder writes `parents` and no `dataset`, so the default label read blank
        # (RM561): its label is the pair it was derived from, as its licence row already states.
        release_label=_mitomap_miss_label,
        build_command="mitomap miss",
        subdir=MITOMAP_MISS_SUBDIR,
        env_var=MITOMAP_MISS_CACHE_VAR,
        serves="the MITOMAP-minus-ClinVar increment (draft-panel --source mitomap-miss)",
        resolve=resolve_mitomap_miss_reference,
        default_dir=default_mitomap_miss_cache_dir,
        rebuild=_rebuild_mitomap_miss,
        ensure=None,
        publish_repo=None,
        terms=None,
        licence_sources=(MITOMAP_TERMS.source, CLINVAR_TERMS.source),
        # **A fourth reason, and it is neither a refusal nor an unestablished permission.** Both
        # parents are redistributable — ClinVar is public domain, MITOMAP is CC BY 3.0 — so nothing
        # in the licensing bars publishing this. What bars it is what the artifact *is*: its
        # `release.json` pins two parent digests, and a puller who holds neither parent cannot run
        # the currency check that pin exists for, so they would be handed an increment they cannot
        # tell from a stale one. Rebuilding it locally is seconds of work against caches the machine
        # already has, and it cannot be stale by construction.
        unpublished=(
            "derived, not downloaded: this snapshot is the join of the mitomap and clinvar caches "
            "and pins both their digests, so a pulled copy would carry a currency check its holder "
            "cannot run. Rebuild it from the parents with `mitomap miss` — the licences permit "
            "publishing it, the pin is what makes it pointless"
        ),
        parents=("mitomap", "clinvar"),
        stale_reason=_mitomap_miss_stale,
    ),
    CacheLane(
        name="mane",
        approx_mb=2,
        build_command="mane build",
        subdir=MANE_SUBDIR,
        env_var=MANE_CACHE_VAR,
        serves="MANE transcripts, the numbering frame",
        resolve=resolve_mane_reference,
        default_dir=default_mane_cache_dir,
        rebuild=_rebuild_mane,
        ensure=None,
        publish_repo=None,
        terms=None,
        licence_sources=(MANE_TERMS.source,),
        unpublished=(
            "unestablished: NCBI states a policy rather than a licence, so whether a snapshot of "
            "these bytes may be redistributed has never been answered — which is neither CIViC's "
            "grant nor PharmVar's refusal. Build your own with `mane build --download`"
        ),
    ),
    CacheLane(
        name="acmg",
        approx_mb=1,
        build_command="acmg build",
        subdir=ACMG_SUBDIR,
        env_var=ACMG_CACHE_VAR,
        serves="ACMG secondary findings (check-acmg)",
        resolve=resolve_acmg_reference,
        default_dir=default_acmg_cache_dir,
        rebuild=_rebuild_acmg,
        ensure=None,
        publish_repo=None,
        terms=None,
        no_licence_sources_reason=(
            "The ACMG/Elsevier SF v3.3 supplementary workbook states no licence or redistribution grant."
        ),
        payload_filename=ACMG_SNAPSHOT_FILENAME,
        unpublished=(
            "unestablished: the SF v3.3 list is ACMG/Elsevier supplementary material and nothing "
            "grants redistribution of it. Build your own with `acmg build <workbook.xlsx>`"
        ),
    ),
    CacheLane(
        name="gtex_eqtl",
        # Inferred, not yet measured on a whole build (RM555, 2026-12-24): Kidney_Cortex's significant pairs as the
        # lane's parquet are 0.72 of their gzip, times the 1,429 MB of all 49 gzips, plus the 32 MB measured for
        # `tested_variants` and a few MB of `tested_genes`. The lead's first real build replaces it.
        approx_mb=1070,
        build_command="gtex-eqtl build",
        subdir=GTEX_EQTL_SUBDIR,
        env_var=GTEX_EQTL_CACHE_VAR,
        serves="GTEx v8 per-tissue cis-eQTLs with the tested set: significant, tested_null or untested (GRCh38)",
        resolve=resolve_gtex_eqtl_reference,
        default_dir=default_gtex_eqtl_cache_dir,
        rebuild=_rebuild_gtex_eqtl,
        source_is_folder=True,
        ensure=ensure_gtex_eqtl_snapshot,
        publish_repo=DEFAULT_GTEX_EQTL_REPO_ID,
        terms=None,
        licence_sources=(GTEX_EQTL_TERMS.source,),
    ),
    CacheLane(
        name="opentargets",
        approx_mb=5500,
        build_command="opentargets build",
        subdir=OPENTARGETS_SUBDIR,
        env_var=OPENTARGETS_CACHE_VAR,
        serves="Open Targets Platform: L2G, coloc, consequences, fine-mapping posteriors (opentargets enrich)",
        resolve=resolve_opentargets_reference,
        default_dir=default_opentargets_cache_dir,
        rebuild=_rebuild_opentargets,
        # RM408: published since 0.8.1's patch line, through `cache rebuild --publish` (the one route
        # `test_every_publishable_lane_can_actually_be_published` allows a lane with an adapter). Since
        # 0.9 `opentargets publish` sends a snapshot already built (RM412); `publish_command` stays
        # unset, because that field names the route for a lane the rebuild loop cannot reach.
        ensure=ensure_opentargets_snapshot,
        publish_repo=SNAPSHOT_REPO_IDS["opentargets"],
        # None, as for CIViC's CC0 lane: a CC0 mark gates no declared use, so there is nothing for
        # `cache rebuild` to check. The terms a module records are written by the pass, per table.
        terms=None,
        licence_sources=(OPENTARGETS_TERMS.source,),
    ),
    CacheLane(
        name="alphagenome_avi",
        approx_mb=30000,
        build_command="alphagenome build",
        subdir=ALPHAGENOME_AVI_SUBDIR,
        env_var=ALPHAGENOME_AVI_CACHE_VAR,
        serves="AlphaGenome AVI variant-impact scores (alphagenome build, RM193 checks)",
        resolve=resolve_alphagenome_avi_reference,
        default_dir=default_alphagenome_avi_cache_dir,
        rebuild=None,
        ensure=ensure_alphagenome_avi_snapshot,
        publish_repo=DEFAULT_ALPHAGENOME_AVI_REPO_ID,
        publish_command="alphagenome publish",
        terms=ALPHAGENOME_AVI_TERMS,
        licence_sources=(ALPHAGENOME_AVI_TERMS.source,),
        # **The lane that cannot acquire its own bytes.** Every other buildable lane's adapter starts
        # with a download; this one's input is 88.5 GB behind a sign-in whose eligibility clause is a
        # bar on *who may hold the data at all* — "the AlphaGenome Services aren't available for any
        # commercial entity, even if conducting non-commercial work" — which is not a use restriction
        # and has no axis on `SourceRow`. So acquisition is the operator's act under their own
        # acceptance, and `alphagenome build --input <the file you downloaded>` is the whole build.
        unbuilt=(
            "no rebuild adapter because there is nothing to fetch: the AVI artifact is 88.5 GB "
            "behind a sign-in whose eligibility clause bars classes of holder outright "
            "(ALPHAGENOME_ATLAS.md § 2.1), so the operator downloads it under their own acceptance "
            "and `alphagenome build --input` re-encodes the file they hold"
        ),
        # **One blocker now, and it is legal rather than missing.** RM195 closed on 2026-09-10: the
        # download page is pinned in `docs/vendor/` and classifies AVI as Permissive Use, so
        # `commercial_use` is `True` and the lane's *use* is settled. What is not settled is
        # *sharing*: prohibition 1 bars passing Output to a commercial organization "aside from
        # indirectly via a scientific publication, open source release or to support journalism",
        # and whether an HF-published snapshot is an "open source release" is a reading of Google's
        # terms rather than an engineering question. The maintainer took that reading on 2026-09-10,
        # so `redistribution` is `True` and this lane publishes — with the reading recorded as a
        # reading in RM195's history entry, because `sources.csv` shows only a boolean.
    ),
    CacheLane(
        name="clinvar_gkm",
        approx_mb=18,
        build_command="clinvar-gkm build",
        subdir=CLINVAR_GKM_SUBDIR,
        env_var=CLINVAR_GKM_CACHE_VAR,
        serves="ClinVar-GKM indels, the placement witness (RM292's checks, RM267)",
        resolve=resolve_clinvar_gkm_reference,
        default_dir=default_clinvar_gkm_cache_dir,
        rebuild=_rebuild_clinvar_gkm,
        ensure=ensure_clinvar_gkm_snapshot,
        publish_repo=DEFAULT_CLINVAR_GKM_REPO_ID,
        # `clinvar-gkm publish` (0.9, RM412) sends a snapshot already built; `publish_command` stays
        # unset for Open Targets' reason above.
        # `terms=None` although `CLINVAR_GKM_TERMS` exists, for MITOMAP's reason: this field is the
        # declared-use gate, and CC0 over public-domain ClinVar refuses no declaration.
        terms=None,
        licence_sources=(CLINVAR_GKM_TERMS.source,),
    ),
    CacheLane(
        name=IPD_IMGT_HLA_TERMS.source,
        subdir=IPD_IMGT_HLA_SUBDIR,
        serves="HLA allele name assignments and deletions",
        build_command="ipd-imgt-hla build",
        resolve=resolve_ipd_imgt_hla_reference,
        occupied_reason=payload_problem,
        default_dir=default_ipd_imgt_hla_cache_dir,
        env_var=IPD_IMGT_HLA_CACHE_VAR,
        rebuild=_rebuild_ipd_imgt_hla,
        ensure=ensure_ipd_imgt_hla_snapshot,
        ensure_takes_declared_use=True,
        publish_repo=None,
        terms=IPD_IMGT_HLA_TERMS,
        licence_sources=(IPD_IMGT_HLA_TERMS.source,),
        per_host=True,
        unpublished="refused: the curators ask hosts not to mirror the lists and apply CC BY-ND.",
        approx_mb=1,
    ),
    CacheLane(
        name="pgs",
        on_demand=True,
        # The fallback dataset holds individual scores, never a pullable lane snapshot.
        mirror_repo="just-dna-seq/pgs-catalog",
        no_builder_reason="enrich fills this lane per score on demand, with no bulk snapshot",
        build_command="enrich",
        subdir=PGS_SUBDIR,
        env_var=PGS_CACHE_VAR,
        serves="bound Catalog score terms, per build",
        resolve=resolve_pgs_reference,
        default_dir=default_pgs_cache_dir,
        rebuild=None,
        ensure=None,
        publish_repo=None,
        terms=None,
        licence_sources=(PGS_TERMS.source,),
        unbuilt="enrich caches individual bound scores on demand, with no bulk build",
        unpublished="unestablished: redistribution terms are per score and just-prs already provides a mirror",
    ),
]

#: Keyed access for the CLI's `--only`/`--pin`/`--source` flags, derived rather than restated.
LANES_BY_NAME: dict[str, CacheLane] = {lane.name: lane for lane in CACHE_LANES}


def lane_name(spelling: str) -> str | None:
    """A lane name as the registry declares it, or `None` when nothing answers to that spelling.

    Accepts a hyphen where the declared member has an underscore and **returns the declared member**,
    never the caller's spelling — the rule every closed vocabulary in this workspace follows, and the
    reason it is a function is that a caller who merely *calls* a normalizer and keeps its own string
    has done nothing (`@vocab-separator-slip`). `drug_labels` and `mitomap_miss` are the two members
    it matters for: both are commonly written with a hyphen, and `mitomap-miss` is the spelling the
    design note and `draft-panel --source` use.
    """
    folded = spelling.strip().lower().replace("-", "_")
    return folded if folded in LANES_BY_NAME else None


def _select_lanes(names: Iterable[str]) -> tuple[set[str], list[CacheLane]]:
    """Resolve `--only` against the registry, refusing a name nothing answers to.

    A hyphen is accepted where the declared member has an underscore and the **declared** member is
    what comes back — `drug-labels` and `mitomap-miss` are both spellings an operator writes, and the
    second is the one this repository's own design note uses.
    """
    wanted: set[str] = set()
    unknown: list[str] = []
    for raw in (names,) if isinstance(names, str) else names:
        if not raw.strip():
            continue
        resolved = lane_name(raw)
        if resolved is None:
            unknown.append(raw.strip())
            continue
        wanted.add(resolved)
    if unknown:
        raise ValueError(f"unknown cache(s) {sorted(unknown)}. Known: {list(LANES_BY_NAME)}")
    return wanted, [lane for lane in CACHE_LANES if not wanted or lane.name in wanted]


def parent_snapshots(lane: CacheLane, request: RebuildRequest) -> tuple[dict[str, Path], list[str]]:
    """Where each parent's snapshot is, and the parents that are not anywhere.

    The caller's `request.parents` wins, then the parent lane's own resolver. Both halves are needed
    and they answer different questions: a `cache rebuild` run has just cut a fresh ClinVar into
    `out/clinvar` and the child must join *that* one, while a lone `--only mitomap_miss` has no such
    run behind it and means the caches on this machine.
    """
    found: dict[str, Path] = {}
    missing: list[str] = []
    for name in lane.parents:
        parent = LANES_BY_NAME.get(name)
        supplied = request.parents.get(name)
        if supplied is not None:
            # **A directory is not a snapshot.** Every adapter `mkdir`s its `out_dir` before it
            # downloads anything, so a parent whose fetch was cut mid-body — the NCBI incident RM187
            # was written for — leaves an empty `out/<parent>/` that `is_dir()` accepted as present.
            # The child then ran, its join found no parquet, and it was reported FAILED: the absence
            # of another lane filed as this one failing, the very arm the guard below exists to
            # refuse. Ask the parent lane's own resolver whether the *payload* is there, the same
            # predicate the registry route two lines down uses. A supplied path with no payload is
            # missing and says so; it does not fall back to whatever the machine's cache holds,
            # because a child pinned to an old parent while sitting beside a failed new one is the
            # fork `parents_from_rebuild_dir` exists to prevent.
            payload = _snapshot_at(parent, Path(supplied))
            if payload is not None:
                found[name] = payload
            else:
                missing.append(f"{name} (supplied path {supplied} holds no snapshot)")
            continue
        resolved = parent.inspect() if parent is not None else None
        if resolved is None:
            missing.append(name)
            continue
        found[name] = resolved
    return found, missing


def _snapshot_at(lane: CacheLane | None, directory: Path) -> Path | None:
    """`directory` if it holds `lane`'s payload, else `None` — through the lane's own resolver,
    which every `locations.resolve_*` accepts an explicit path for. A lane the registry does not
    know (a test's stand-in) is judged on the directory holding anything at all."""
    if lane is not None:
        return lane.inspect(directory)
    with inspecting(directory):
        return directory if entries(directory) else None


def parents_from_rebuild_dir(lane: CacheLane, out: Path) -> dict[str, Path]:
    """A derived lane's parents as **this rebuild run** just cut them, under `out/<parent>/`.

    Two callers — `rebuild_caches` and the `cache rebuild` command — and one derivation, because the
    two producing different answers is precisely the fork that would give a child pinned to one
    ClinVar and sitting beside another. A parent this run did not build is left out and falls back to
    the registry's resolver inside `rebuild_lane`, which is the `--only <child>` case.

    **Built means the payload is there, not that the directory is.** A parent whose download was
    cut leaves an empty `out/<parent>/` behind (every adapter `mkdir`s first), and `is_dir()` handed
    that to the child as a parent — so the child's join failed on a parquet that did not exist and
    the child was the lane reported FAILED. Judged by the parent lane's resolver now.
    """
    parents = {}
    for name in lane.parents:
        directory = out / name
        try:
            held = _snapshot_at(LANES_BY_NAME.get(name), directory)
        except LaneInspectionError:
            # Keep this candidate: the rebuild guard must report it, never substitute the live parent.
            held = directory
        if held is not None:
            parents[name] = directory
    return parents


def rebuild_lane(lane: CacheLane, request: RebuildRequest) -> RebuildOutcome:
    """Run one lane's three stages, or say why it did not run.

    A lane with no adapter is a `None` outcome carrying `unbuilt` — Ensembl is the only one, and its
    snapshot is provisioned rather than rebuilt, so the honest answer to "rebuild everything" is that
    this one is somebody else's build.

    **A derived lane whose parents are not on disk is the third state too, and naming the parent is
    the whole point** (RM171). The two wrong answers are both available and both silent: an empty miss
    set reads as "MITOMAP publishes nothing ClinVar lacks", which is a claim about the world derived
    from a comparison that never ran, and a `False` would file the absence as this lane failing when
    what is absent belongs to another one. The guard is here rather than in the adapter because it is
    registry-driven — it is `lane.parents` that decides, so a second derived lane inherits it.
    """
    adapter, request = _rebuild_blocked(lane, request)
    if isinstance(adapter, RebuildOutcome):
        return adapter
    logger.info("Rebuilding the %s snapshot into %s ...", lane.name, request.out_dir)
    return adapter(request)


#: The lanes whose rebuild adapter reads `RebuildRequest.pin` (RM416). Nine adapters ignored it, so
#: `--pin constraint=4.1.2` built 4.1 and said nothing, and the dry run reported the pin as the build.
#: Held equal to the adapters that read `request.pin` by an AST walk
#: (`test_a_pin_is_taken_or_refused.py`); a pin for any other lane is refused, before anything runs.
#: `clinvar_gkm` reads it as a check: ClinVar-GKM serves only its current set, and a pin naming another
#: refuses the build.
_PINNABLE: frozenset[str] = frozenset(
    {
        "acmg",
        "civic",
        "clinvar_gkm",
        "constraint",
        "gwas_catalog",
        "ipd_imgt_hla",
        "mane",
        "opentargets",
        "strchive",
    }
)


def _unpinnable(lane: str) -> str:
    """Why `--pin` is refused for `lane`: its adapter builds the source's current release only."""
    return (
        f"{lane} takes no --pin: its rebuild fetches the source's current release only. "
        f"Lanes that take one: {', '.join(sorted(_PINNABLE))}"
    )


def _rebuild_blocked(
    lane: CacheLane, request: RebuildRequest
) -> tuple[RebuildOutcome | RebuildAdapter, RebuildRequest]:
    """Why `lane` cannot be rebuilt from `request`, decided on disk alone, or its adapter and resolved request.

    The half of `rebuild_lane` that reads and never fetches, so `cache rebuild --dry-run` (RM411) says
    *not run* for exactly the lanes a real run would, in the same words: no adapter, or a derived lane
    whose parents are not on disk. The returned request carries the parents it resolved. A lane built
    only when named (`CacheLane.named_only`) on a request that did not name it is *not run* too, first.
    """
    if lane.named_only is not None and not request.named:
        return RebuildOutcome(lane.name, None, lane.named_only), request
    if lane.rebuild is None:
        return RebuildOutcome(lane.name, None, lane.unbuilt or "no builder in this tier"), request
    if request.pin is not None and lane.name not in _PINNABLE:
        return RebuildOutcome(lane.name, False, _unpinnable(lane.name)), request
    resolved: dict[str, Path] = {}
    if lane.parents:
        try:
            resolved, missing = parent_snapshots(lane, request)
        except LaneInspectionError as exc:
            return RebuildOutcome(lane.name, None, str(exc)), request
        if missing:
            how = "; ".join(
                f"{entry} (`{LANES_BY_NAME[name].build_command}`, or `cache pull --only {name}`)"
                if LANES_BY_NAME.get(name) is not None and LANES_BY_NAME[name].build_command
                else entry
                for entry in missing
                for name in (entry.split(" ", 1)[0],)
            )
            return RebuildOutcome(
                lane.name,
                None,
                f"derived from {' and '.join(lane.parents)}; not on disk: {how}. A miss set computed "
                f"without a parent would be an increment measured against a comparison that never "
                f"ran, not an empty one",
            ), request
        request = RebuildRequest(
            out_dir=request.out_dir,
            declared_use=request.declared_use,
            pin=request.pin,
            source=request.source,
            parents=resolved,
        )
    return lane.rebuild, request


#: The states a lane can be in on this machine. `occupied` is the one `absent` used to hide; `stale`
#: (0.9) is a derived lane present over parents that moved, which `present` used to hide.
LANE_STATES: frozenset[str] = frozenset({"present", "absent", "occupied", "stale", "unreadable"})


@dataclass(frozen=True)
class LaneStatus:
    """One lane as it stands on this machine — the projection `cache status` renders (S91, RM204).

    `unreadable` withholds the judgement when inspection fails, with the path and OS error in
    `unreadable_reason`. `present`: `resolve()` found a snapshot at `path`. `stale` (0.9): it found one,
    and the lane's `stale_reason` says its parents moved under it, in `stale`; its readers refuse it, so it
    is not called present (an `ensembl_rsid_index` of another core). `absent`: nothing at
    the place the lane looks. `occupied`: the place the lane looks **exists and is non-empty and holds
    no snapshot** — a build that failed after its downloads, a payload deleted beside its
    `release.json`, a stray `.part`, a foreign parquet. It used to render as `absent`, which tells an
    operator to run a pull that `prepare` is going to refuse: provisioning never deletes, so it stops
    in front of a non-empty target rather than building over it. The two states want different hands
    — `absent` wants `cache pull` or the lane's build command, `occupied` wants the directory moved
    aside or `cache prune`.

    `looked_in` is the directory the verdict is about: the path a caller handed `lane_status` in
    `locations`, else the lane's `env_var` if set, else its default directory. `prepare`'s own refusal
    is about the **default** directory specifically, so an override pointing at a junk directory reads
    `occupied` here while `prepare` would build into an empty default that the override then hides —
    say which directory, and the operator can see it.

    `release` is what the snapshot names, `None` when it does not say; `release_unreadable` is the
    present-and-unreadable case, a `release.json` that exists and does not parse, which is a
    provenance failure and not a data failure — the snapshot is still usable and the line says so
    rather than hiding it. Both are `None`/`False` unless `present`.
    """

    lane: CacheLane
    state: str
    looked_in: Path
    path: Path | None = None
    release: str | None = None
    release_unreadable: bool = False
    #: The provisioned snapshot's size on disk, measured when `present` (S97): every regular file
    #: under `path`, or the file itself for a single-file lane. `None` unless present. The lane's
    #: declared order of magnitude for an absent one is `lane.approx_mb`.
    size_bytes: int | None = None
    #: Why a `stale` snapshot no longer matches its parents (`CacheLane.stale_reason`); `None` otherwise.
    stale: str | None = None
    #: The file-specific payload failure at an occupied location, if the resolver reports one.
    occupied_reason: str | None = None
    unreadable_reason: str | None = None
    #: As written in release.json, only for a present lane with readable provenance (RM561).
    built_at: str | None = None
    builder_version: str | None = None


def snapshot_bytes(path: Path) -> int:
    """Bytes on disk under a provisioned snapshot — every regular file, or the one file itself."""
    with inspecting(path):
        if stat.S_ISREG(file_mode(path)):
            return path.stat().st_size
        total = 0
        pending = [path]
        while pending:
            for entry in entries(pending.pop()):
                mode = file_mode(entry)
                if stat.S_ISREG(mode):
                    total += entry.stat().st_size
                elif stat.S_ISDIR(mode) and not entry.is_symlink():
                    pending.append(entry)
        return total


def provisioning_closure(lane: CacheLane) -> list[CacheLane]:
    """The lanes a blank box has to hold for `lane` to build: its transitive parents, then itself.

    In registry order, each lane once, parents before children — the order `prepare` already walks.
    A derived lane's `approx_mb` prices the increment it stores; the closure prices what provisioning
    it actually costs (S97): `mitomap_miss` is under a megabyte and its closure is a ClinVar download.
    """
    wanted: set[str] = set()
    frontier = [lane.name]
    while frontier:
        name = frontier.pop()
        if name in wanted:
            continue
        wanted.add(name)
        frontier.extend(LANES_BY_NAME[name].parents)
    return [member for member in CACHE_LANES if member.name in wanted]


#: A URL's scheme, whole (`hf://`) or as a `Path` collapses it (`hf:/`): `lane_status` refuses both (RM461).
_URL_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]+:/")


def lane_status(
    lanes: list[CacheLane] | None = None, locations: Mapping[str, str | Path | None] | None = None
) -> list[LaneStatus]:
    """Where every lane stands, read-only — nothing is downloaded and nothing is written.

    The registry's status half, beside its provisioning half (`prepare_caches`). It existed only as
    the loop inside `cache status` until a consumer serving the same answer over HTTP wrote the loop a
    second time (S91), which is two projections of one registry — the shape RM176 exists to end. In
    the order of `lanes` (registry order by default), one entry per lane, so a renderer that iterates
    it renders the whole registry.

    `locations` is for a host that configures lane paths in its own settings and hands each to the
    lane's resolver rather than exporting it (S154, RM443). A lane named there is resolved with that
    path and `load_dotenv_file=False`, and `looked_in` is the path as given; `None` for a named lane
    is its default ladder (its variable if the process exports one, else the default directory) read
    without reading `.env`. An unnamed lane also consults the nearest `.env`, as it does without
    `locations`. Neither lookup writes to `os.environ` (RM710). A named lane still sees values the
    host exported before the call, including by explicitly loading a file. A key that
    names no lane in `lanes` or the registry raises `ValueError` before anything is read.
    A URL in `locations` also raises `ValueError`. Ask the `RemoteSnapshots` holder about a remote lane.
    """
    walked = CACHE_LANES if lanes is None else lanes
    given = {} if locations is None else dict(locations)
    known = {lane.name for lane in walked} | set(LANES_BY_NAME)
    unknown = sorted(set(given) - known)
    if unknown:
        listed = ", ".join(dict.fromkeys([*(lane.name for lane in walked), *LANES_BY_NAME]))
        raise ValueError(f"lane_status: `locations` names no known lane: {unknown}. Known: {listed}")
    for name, value in given.items():
        # A URL, or one a `Path` already collapsed (`hf://a` reads `hf:/a`); a two-letter-plus scheme, so a
        # Windows drive (`C:/`) is not one.
        if value is not None and _URL_SCHEME.match(str(value)):
            raise ValueError(
                f"lane_status requires a local path for {name}. Use the RemoteSnapshots holder for remote status."
            )
    # Named lanes first: this originally kept an unnamed lookup from exporting settings into a
    # named one. Even without exports, a named child's stale check must not reuse a parent path
    # resolved through an unnamed lane's .env (RM443).
    order = [i for i, lane in enumerate(walked) if lane.name in given]
    order += [i for i, lane in enumerate(walked) if lane.name not in given]
    out: dict[int, LaneStatus] = {}
    for index in order:
        lane = walked[index]
        named = lane.name in given
        value = given.get(lane.name)
        try:
            if not named:
                inspection, looked_in = _inspect_unnamed_lane(lane)
            else:
                inspection = lane.inspect(value, load_dotenv_file=False)
                looked_in = Path(value) if value else _ladder_dir(lane, named=True)
            if isinstance(inspection, OSError):
                out[index] = _unreadable_status(lane, looked_in, inspection)
            else:
                out[index] = _lane_verdict(lane, inspection, looked_in)
        except OSError as exc:
            looked_in = Path(value) if value else _ladder_dir(lane, named=named)
            out[index] = _unreadable_status(lane, looked_in, exc)
        if lane.name in given:
            # Judged now, before any unnamed lane reads `.env`, so a named lane's parents are read as it was.
            out[index] = _staleness(out[index], out, given)
    for index in order:
        if walked[index].name not in given:
            out[index] = _staleness(out[index], out, given)
    return [out[index] for index in range(len(walked))]


def _unreadable_status(lane: CacheLane, looked_in: Path, exc: OSError) -> LaneStatus:
    reason = str(exc if isinstance(exc, LaneInspectionError) else LaneInspectionError(looked_in, exc))
    return LaneStatus(lane, "unreadable", looked_in, unreadable_reason=reason)


def _staleness(
    status: LaneStatus, so_far: Mapping[int, LaneStatus], given: Mapping[str, str | Path | None]
) -> LaneStatus:
    """`status` called `stale` when its lane's `stale_reason` says its parents moved under it; else as it is."""
    if status.state != "present" or status.path is None or status.lane.stale_reason is None:
        return status
    for done in so_far.values():
        if done.lane.name in status.lane.parents and done.unreadable_reason is not None:
            return LaneStatus(
                status.lane, "unreadable", status.looked_in, unreadable_reason=done.unreadable_reason
            )
    resolved = {done.lane.name: done.path for done in so_far.values()}
    named = status.lane.name in given
    try:
        parents = {name: _parent_path(name, resolved, given, named=named) for name in status.lane.parents}
        reason = status.lane.stale_reason(status.path, parents)
    except OSError as exc:
        return _unreadable_status(status.lane, status.looked_in, exc)
    if reason is None:
        return status
    return dataclasses.replace(status, state="stale", stale=reason, built_at=None, builder_version=None)


def _parent_path(
    name: str, resolved: Mapping[str, Path | None], given: Mapping[str, str | Path | None], *, named: bool
) -> Path | None:
    """A parent's snapshot path for a stale check: the one this call resolved for it, else read as it would be.

    A parent the caller named is resolved with its path and without `.env`; one unnamed is read without
    `.env` too when the child was named, before an unnamed lane can supply a path from the file.
    This keeps the child and its parents on the same settings (RM443). Unnamed children consult
    `.env` for unnamed parents. Neither case exports settings (RM710)."""
    if name in resolved:
        return resolved[name]
    lane = LANES_BY_NAME[name]
    if name in given:
        return lane.inspect(given[name], load_dotenv_file=False)
    return lane.inspect(load_dotenv_file=False) if named else lane.inspect()


def _named_only_detail(lane: CacheLane, looked_in: Path) -> str:
    """Why a lane built only when named was not built, and the command that builds it where it is read.

    `looked_in` is the directory the lane's resolver reads (its variable, else its default). `cache
    rebuild` writes `<out>/<lane>`, so a place named for the lane gets `--out` its parent; any other place
    gets `--out <dir>` and the variable to point at `<dir>/<lane>`. `cache prepare` and `cache status` say
    this of an absent lane (RM431). Raises `ValueError` for a lane not built only when named.
    """
    if lane.named_only is None:
        raise ValueError(f"{lane.name} is not built only when named")
    command = f"just-dna-enricher {lane.build_command}"
    where = (
        f"`{command} --out {looked_in.parent}`"
        if looked_in.name == lane.name
        else f"`{command} --out <dir>` and point ${lane.env_var} at <dir>/{lane.name}"
    )
    return f"{lane.named_only}; build it where it is read with {where}"


def _rebuild_detail(lane: CacheLane, looked_in: Path | None = None) -> str:
    """How a stale derived lane is rebuilt where it is read: its named-only build, else its build command."""
    if lane.named_only is not None:
        return _named_only_detail(
            lane, looked_in if looked_in is not None else _ladder_dir(lane, named=False)
        )
    return f"rebuild it with `just-dna-enricher {lane.build_command}`"


@dataclass(frozen=True)
class LaneVerification:
    """One selected lane, the directory checked and its cache-relative file verdicts.

    An absent lane retains its directory and has no files. A failed lookup keeps the directory too
    (`_inspect_unnamed_lane` names the ladder's directory whatever `inspect()` raised), with a
    `cannot_say` row explaining the failure. `looked_in` is `None` only when even the ladder's
    directory could not be named (S277).
    """

    lane: CacheLane
    looked_in: Path | None
    files: tuple[CacheFileVerification, ...]


def verify_lanes(names: Iterable[str], *, repair: bool = False) -> list[LaneVerification]:
    """Check the lanes selected as for `cache verify`, once each in registry order.

    A single name selects one lane. No nonblank names selects every lane. An unknown name
    raises ValueError before any lookup or repair. Each lookup reads .env as lane_status does.
    With repair, move differing files aside and keep their original verdicts.
    """
    _, lanes = _select_lanes(names)
    results: list[LaneVerification] = []
    for lane in lanes:
        cache: Path | None = None
        try:
            # The same lookup location as status, including an incomplete lane its reader withholds.
            # A full status would also read release.json into memory before verify streams it.
            _, cache = _inspect_unnamed_lane(lane)
            rows = verify_lane(lane, cache, repair=repair)
        except Exception as exc:  # a failed lane inspection must leave the other lanes their own answers
            rows = (CacheFileVerification(Path("."), "cannot_say", str(exc), None),)
        results.append(LaneVerification(lane=lane, looked_in=cache, files=rows))
    return results


def _inspect_unnamed_lane(lane: CacheLane) -> tuple[Path | None | OSError, Path]:
    """Return the inspection result and where we looked, even when the payload was unreadable.

    Status reports the inspection error. Verify still needs the directory to check each file
    independently and report the reason for each one it cannot read.
    """
    inspection: Path | None | OSError
    try:
        inspection = lane.inspect()
    except OSError as exc:
        inspection = exc
    # The resolver used to export the override here. Read it independently even for a miss,
    # so status and verify report the directory the resolver actually inspected (RM710).
    return inspection, _ladder_dir(lane, named=False)


def _ladder_dir(lane: CacheLane, *, named: bool) -> Path:
    """The directory a lane's ladder names: its variable from the process or permitted file, else its default.

    An unnamed lane's `default_dir` is called bare, as before RM443, so a caller's own lane whose
    callables take no flag still reads; a named one is passed `load_dotenv_file=False`.
    """
    override = _cache_value(lane.env_var, load_dotenv_file=not named)
    if override:
        return Path(override)
    return lane.default_dir(load_dotenv_file=False) if named else lane.default_dir()


def _lane_verdict(lane: CacheLane, path: Path | None, looked_in: Path) -> LaneStatus:
    """One lane's `LaneStatus` from what its resolver returned and the directory it looked in."""
    if path is not None:
        readable_file(path / RELEASE_FILENAME)
        release = lane.release_label(path)
        unreadable = release is None and release_is_unreadable(path)
        # A record that cannot be read whole states nothing (RM561 repair 3). Otherwise the build
        # fields come from the public reader, which keeps every key it can read.
        build = None if unreadable else read_release(path)
        return LaneStatus(
            lane,
            "present",
            looked_in,
            path=path,
            release=release,
            release_unreadable=unreadable,
            size_bytes=snapshot_bytes(path),
            built_at=(build.built_at or None) if build is not None else None,
            builder_version=(build.builder_version or None) if build is not None else None,
        )
    if occupied(looked_in):
        reason = lane.occupied_reason(looked_in) if lane.occupied_reason is not None else None
        return LaneStatus(lane, "occupied", looked_in, occupied_reason=reason)
    return LaneStatus(lane, "absent", looked_in)


@dataclass(frozen=True)
class PrepareOutcome:
    """One lane's provisioning result, and **which route answered** — not merely whether it worked.

    `ready` is the tri-state: `True` the snapshot is on disk and usable, `False` the attempt failed,
    `None` this lane offers no route on this machine and that is by design rather than an error.

    `route` is the half a caller cannot reconstruct from `ready`, and it is the whole point of the
    command: `present` (already there, nothing touched), `pulled` (downloaded from HuggingFace),
    `built` (built locally because nothing publishes it), `none`. A deployment auditing its own
    caches has to be able to tell a snapshot it *fetched* from one it *made* — they are different
    artifacts with different provenance, and `release.json` says which release but not which route.
    """

    lane: str
    ready: bool | None
    route: str
    detail: str
    path: Path | None = None

    @property
    def label(self) -> str:
        return {True: self.route, False: "FAILED", None: "unavailable"}[self.ready]


def _payload_names(directory: Path) -> set[str]:
    """The parquet files a snapshot directory holds under `data/`, by name."""
    data_dir = directory / SNAPSHOT_DATA_DIRNAME
    with inspecting(directory):
        return {p.name for p in parquet_files(data_dir)}


def _present_or_completed(lane: CacheLane, existing: Path, request: RebuildRequest) -> PrepareOutcome:
    """A lane that resolves: asked against the hub through its own `ensure`, and left alone unless that moves it.

    **A pulled cache follows the release the hub publishes** (RM420). Before, a cache with a complete
    pull record was called present without reading the hub, so once a machine had pulled a lane no
    later release reached it through `cache prepare`. The lane's `ensure` is now called with
    `_follow_hub`, which compares the local release label with the published one: a cache that came
    from a pull of the lane's repo and holds another release is re-pulled, and one that did not (built
    here, and maybe not uploaded yet) is left alone with both labels in the detail. An unreadable hub
    leaves it present as it is.

    **An unrecorded cache is compared with the published listing once** (RM339): it was pulled before
    the record existed, or built here, and an interrupted pull of 3 of 25 chromosomes resolved and was
    called present. **A cache whose pull record names another repo is re-pulled** (RM372): the Ensembl
    lane moved to a new repo under the same file names. Both happen inside the same `ensure` call.

    `ensure` is reached only where it writes (the default directory, not an override pointing
    elsewhere) and only when the terms would let the lane be pulled at all: a gated lane under
    `--use unstated` stays present rather than turning into skipped.
    """
    present = PrepareOutcome(lane.name, True, "present", f"already provisioned at {existing}", existing)
    details = lane
    if not _provisionable(lane) or lane.per_host or existing.resolve() != details.default_dir().resolve():
        return present
    if details.terms is not None:
        try:
            if check_declared_use(details.terms, request.declared_use) is not None:
                return present
        except LicenseRefusal:
            return present
    elsewhere = pulled_from_elsewhere(lane.name, existing)
    before = _payload_names(existing)
    follow = _FollowHub(details.release_label)
    try:
        declaration = _ensure_declaration(details, request.declared_use)
        path = (
            lane.ensure(_follow_hub=follow, **declaration)
            if lane.ensure_takes_declared_use
            else lane.ensure(_follow_hub=follow)
        )
    except LaneInspectionError:
        raise
    except Exception as exc:
        if follow.outcome == "refreshed":
            # The re-pull had begun: its `release.json` is withdrawn and some files may be the new
            # release's, so the cache is not "already provisioned". `cache pull` exits 1 here; so does
            # this, and the next run finishes the re-pull.
            return PrepareOutcome(
                lane.name,
                False,
                "pulled",
                f"re-pulling {existing} from {follow.local or 'no release label'} to {follow.published} "
                f"failed: {exc}",
            )
        tried = (
            f"re-pulling it from {SNAPSHOT_REPO_PREFIXES[lane.name]} (it was pulled from {elsewhere}) failed"
            if elsewhere is not None
            else "checking it against the published release failed"
        )
        return PrepareOutcome(
            lane.name, True, "present", f"already provisioned at {existing}; {tried}: {exc}", existing
        )
    if elsewhere is not None:
        return PrepareOutcome(
            lane.name,
            True,
            "pulled",
            f"re-pulled at {path}: the cache was pulled from {elsewhere}, and the lane now publishes at "
            f"{SNAPSHOT_REPO_PREFIXES[lane.name]}",
            path,
        )
    note = follow.note()
    if follow.outcome == "refreshed":
        return PrepareOutcome(lane.name, True, "pulled", f"{note} → {path}", path)
    fetched = sorted(_payload_names(path) - before)
    if fetched:
        return PrepareOutcome(
            lane.name,
            True,
            "pulled",
            f"completed at {path}: it carried no pull record and lacked {len(fetched)} published file(s)",
            path,
        )
    if note is not None:
        return PrepareOutcome(
            lane.name, True, "present", f"already provisioned at {existing}; {note}", existing
        )
    return present


def prepare_lane(lane: CacheLane, request: RebuildRequest) -> PrepareOutcome:
    """Provision one lane by whichever route it has: pull it, or build it, or say why neither.

    **The route is a property of the lane, never a flag.** A lane with an `ensure` is published, so
    pulling is right and building would spend an operator's bandwidth re-deriving bytes somebody
    already made. A lane without one is unpublished *for a recorded reason* — PharmVar's personal
    key, PubMind's NoDerivatives, NCBI's policy, ACMG's supplementary material — and building locally
    is the only route there will ever be. Asking the caller to choose would be asking them to restate
    the licensing story as a flag.

    **A present cache is left alone** unless it came from a pull and its repo now publishes another
    release, exactly as `cache pull` treats one (RM420): provisioning is idempotent and cheap to re-run, and re-deriving a snapshot somebody is reading is how a resolver
    comes to see a half-written table. Re-cutting one is `cache rebuild`, which writes somewhere else
    on purpose.
    """
    try:
        return _prepare_lane(lane, request)
    except LaneInspectionError as exc:
        return PrepareOutcome(lane.name, False, "none", str(exc))


def _prepare_lane(lane: CacheLane, request: RebuildRequest) -> PrepareOutcome:
    existing = lane.inspect()
    if existing is not None and lane.stale_reason is not None:
        reason = lane.stale_reason(existing, {name: LANES_BY_NAME[name].inspect() for name in lane.parents})
        if reason is not None:
            # Left as it is (prepare never rebuilds a derived lane over moved parents in place), and not
            # called present: its readers refuse it (review round 1, item 11).
            return PrepareOutcome(
                lane.name, None, "none", f"stale: {reason}; {_rebuild_detail(lane)}", existing
            )
    if existing is not None:
        return _present_or_completed(lane, existing, request)
    looked_in = _ladder_dir(lane, named=False)
    with inspecting(looked_in):
        entries(looked_in)
    if lane.named_only is not None:
        # Never built here, named or not (RM431): the reason, and the command that builds it where this
        # machine's readers look, since `cache rebuild` writes into the `--out` it is given.
        return PrepareOutcome(
            lane.name, None, "none", _named_only_detail(lane, _ladder_dir(lane, named=False))
        )

    details = lane
    if _provisionable(lane):
        if details.terms is not None:
            # The terms are accepted when the data is TAKEN, and a download is taking it.
            try:
                reason = check_declared_use(details.terms, request.declared_use)
            except LicenseRefusal as exc:
                return PrepareOutcome(lane.name, False, "pulled", f"refused: {exc}")
            if reason is not None:
                return PrepareOutcome(lane.name, None, "none", f"skipped: {reason}")
        try:
            # The provisioning command's intent (RM420); an absent cache is pulled whole either way.
            declaration = _ensure_declaration(details, request.declared_use)
            label = details.release_label
            path = (
                lane.ensure(pin=request.pin, source=request.source, **declaration)
                if lane.per_host
                else lane.ensure(_follow_hub=_FollowHub(label), **declaration)
                if lane.ensure_takes_declared_use
                else lane.ensure(_follow_hub=_FollowHub(label))
            )
        except Exception as exc:
            # Not an error here either, and for a sharper reason than in `cache pull`: this command's
            # job is to leave the machine with a usable cache, and a repo nobody has created yet is a
            # fact about the world that no amount of retrying changes. Caught by TYPE — the name is
            # not the contract, and a string compare here would survive a rename that broke it
            # (`@client-exception-contract`).
            if isinstance(exc, SnapshotNotPublished):
                return PrepareOutcome(lane.name, None, "none", f"nothing published yet: {exc}")
            return PrepareOutcome(lane.name, False, "pulled", str(exc))
        return PrepareOutcome(lane.name, True, "pulled", f"downloaded to {path}", path)

    if lane.rebuild is None:
        return PrepareOutcome(lane.name, None, "none", lane.unbuilt or "no route in this tier")

    # Built locally, because nothing publishes it. Into a staging directory beside the target and
    # moved across only once the build has finished: the resolvers read the target by globbing, so a
    # build writing straight into it would be visible half-done, and a short parquet still has a
    # footer. `resolve()` answered `None` above, which means the target holds no PAYLOAD — not that
    # it is absent. A directory that exists with no snapshot in it (a build that failed after its
    # downloads, a payload deleted by hand beside its `release.json`, a stray `.part`) made
    # `staging.replace(target)` raise `Directory not empty` out of the whole command, and every lane
    # after it was never attempted. Provisioning never deletes (deletion is by declaration or by
    # `cache prune`, never a side effect), so it is refused here, before a build is spent on it.
    target = lane.default_dir()
    with inspecting(target):
        taken = occupied(target)
    if taken:
        return PrepareOutcome(
            lane.name,
            False,
            "built",
            f"{target} exists and holds no {lane.name} snapshot; prepare never deletes, so move it "
            f"aside (or `cache prune --only {lane.name}` if it is a retired file) and re-run",
        )
    staging = target.parent / f"{target.name}.incoming"
    if file_mode(staging):
        shutil.rmtree(staging)
    outcome = rebuild_lane(
        lane,
        RebuildRequest(
            out_dir=staging,
            declared_use=request.declared_use,
            pin=request.pin,
            source=request.source,
            parents=request.parents,
        ),
    )
    if outcome.built is not True:
        shutil.rmtree(staging, ignore_errors=True)
        return PrepareOutcome(
            lane.name,
            outcome.built,
            "built" if outcome.built is False else "none",
            outcome.detail,
        )
    if not stat.S_ISDIR(file_mode(staging)):
        # A builder that reports success and writes nothing. Not reachable through today's adapters,
        # and guarded anyway because the alternative is a raw `FileNotFoundError` out of `replace()`
        # naming a staging path the operator has never heard of — a generic rejection where a
        # specific one is a fix (`@specific-rejection`). It also keeps the contract on the visible
        # side: `built is True` means a snapshot exists, and this is where that is established.
        return PrepareOutcome(
            lane.name,
            False,
            "built",
            f"the {lane.name} builder reported success but wrote nothing to {staging}",
        )
    target.parent.mkdir(parents=True, exist_ok=True)
    staging.replace(target)
    return PrepareOutcome(lane.name, True, "built", f"{outcome.detail} → {target}", target)


def prepare_caches(
    lanes: list[CacheLane] | None = None,
    *,
    declared_use: str = "unstated",
    pins: dict[str, str] | None = None,
    sources: dict[str, Path] | None = None,
) -> list[PrepareOutcome]:
    """Provision every cache by its own route — the Python half of `cache prepare`.

    The counterpart to `rebuild_caches`, and a real API rather than a loop the CLI happens to own: a
    deployment's own provisioning step is Python far more often than it is a shell script, and the
    alternative is every caller re-deriving *which lane pulls and which builds* from the licensing
    story. That derivation is the command.

    A lane built only when named (`CacheLane.named_only`, RM431) is never built here, even when `lanes`
    names it: an absent one is *unavailable*, its outcome naming the `cache rebuild` that builds it.
    """
    pins = pins or {}
    sources = sources or {}
    outcomes = []
    for lane in lanes if lanes is not None else CACHE_LANES:
        request = RebuildRequest(
            out_dir=lane.default_dir(),
            declared_use=declared_use,
            pin=pins.get(lane.name),
            source=sources.get(lane.name),
        )
        try:
            outcomes.append(prepare_lane(lane, request))
        except Exception as exc:  # one lane's crash may not sink the others' report
            # The per-lane isolation `cache pull` has had all along. `prepare_lane` reports every
            # failure it can foresee as an outcome; this is for the one it cannot, and the
            # alternative is a traceback that hides which lanes DID provision.
            logger.exception("preparing the %s cache raised", lane.name)
            outcomes.append(
                PrepareOutcome(
                    lane.name,
                    False,
                    "pulled" if lane.ensure is not None else "built",
                    str(exc),
                )
            )
    return outcomes


def rebuild_caches(
    lanes: list[CacheLane] | None = None,
    *,
    out: Path,
    declared_use: str = "unstated",
    pins: dict[str, str] | None = None,
    sources: dict[str, Path] | None = None,
) -> list[RebuildOutcome]:
    """Rebuild every lane into `out/<lane>/` — the Python half of `cache rebuild`.

    Separate from `prepare_caches` because the two answer different questions and a flag joining them
    would hide that. **Rebuild re-derives**, into a directory nothing is reading, so a deployment can
    cut a new set and adopt it deliberately. **Prepare provisions**, into the live cache locations,
    and leaves a lane that already has a snapshot alone. A caller wanting "make sure every cache
    exists" wants prepare; one wanting "cut a fresh set from today's sources" wants rebuild.

    A lane built only when named (`CacheLane.named_only`, RM431) is built only when `lanes` names it;
    with `lanes=None` it is *not run*, with its reason.
    """
    pins = pins or {}
    sources = sources or {}
    # **A derived lane joins the snapshots THIS run cut, where this run cut them** (RM171). Every lane
    # is written into `out/<lane>/`, so by the time the child's turn comes its parents are siblings on
    # disk — and joining the live cache instead would produce a child whose `release.json` pins two
    # parents that are not the ones beside it.
    # `lanes=None` names no lane, so a lane built only when named is *not run* there (RM431); a lane
    # in an explicit `lanes` is named.
    return [
        rebuild_lane(
            lane,
            RebuildRequest(
                out_dir=out / lane.name,
                declared_use=declared_use,
                pin=pins.get(lane.name),
                source=sources.get(lane.name),
                parents=parents_from_rebuild_dir(lane, out),
                named=lanes is not None,
            ),
        )
        for lane in (lanes if lanes is not None else CACHE_LANES)
    ]
