"""Data-source terms, and the declared-use gate (0.5).

The enricher is the only tier that fetches, so it is the only tier that knows where a fact came from
and on what terms. This module owns both halves of that: the terms for each service it can reach, and
the refusal that happens at the moment of acquisition.

**Why the refusal lives here and not in the compiler.** Under a data-usage policy, the terms are
accepted when the data is *taken*. Refusing here means nothing is fetched; refusing at compile would
only mean nothing is written, after the copy already exists on disk. The compiler still has a gate,
but it is a different one — it enforces that whatever a module *carries* is accompanied by a
declaration, computed purely from the injected `sources.csv`.

**Why the constants sit beside the client that uses them, not in a shared registry.** The pair
(endpoint, terms) is one fact about one service; separating them is how they drift. `TERMS` here is
the small residue that cannot be read from the payload: a service that ships no licence file with its
data has to be described somewhere. Where a source *does* ship its terms — ClinPGx bundles a
`LICENSE.txt` inside every archive — the pass reads them out of the same bytes it took the data from
and overrides the constant, which makes the recorded licence provably contemporaneous with the
recorded data rather than a lookup that was true once.

That distinction is not theoretical. Both halves of the static table went stale inside a single
release: `api.pharmgkb.org` was retired on 2026-07-20, and CPIC's licence page moved to the ClinPGx
policy when the two merged. A recorded `license_sha256` turns the next such change into a finding.
"""

import csv
import hashlib
import logging
import re
from collections.abc import Callable, Collection, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from just_dna_compiler.compiler import load_csv_rows, load_overlay
from just_dna_format.keys import RowKey, merge_key
from just_dna_format.layout import (
    SOURCES_CSV,
    SidecarCollision,
    atomic_writer,
    nothing_to_write,
    sidecar_write_path,
)
from just_dna_format.normalize import now_utc_iso
from just_dna_format.overrides import VALID_OVERRIDE_TABLES, apply_overrides, overlay_key
from just_dna_format.sources import SourceRow
from just_dna_format.vocab import VALID_DECLARED_USE, check_vocab
from pydantic import BaseModel


class _HasSource(Protocol):
    source: str | None


logger = logging.getLogger(__name__)


class LicenseRefusal(RuntimeError):
    """Raised when a declared use is incompatible with a source's terms.

    Fatal in **both** modes, unlike most enricher findings. The mode ladder grades how confident we
    are in a *finding*; this is not a finding about the data, it is a statement that the fetch is not
    permitted. `best_effort` means "resolve what you can", never "take what you may not".
    """


@dataclass(frozen=True)
class SourceTerms:
    """The terms a service publishes, as far as they can be established without the payload."""

    source: str
    license: str | None = None
    license_url: str | None = None
    attribution: str | None = None
    notice: str | None = None
    share_alike: bool | None = None
    commercial_use: bool | None = None
    redistribution: bool | None = None

    def row(
        self,
        layer: str,
        *,
        declared_use: str,
        dataset: str | None = None,
        license_text: str | None = None,
    ) -> SourceRow:
        """A `SourceRow` for this source at `layer`.

        `license_text`, when the pass could read the terms out of the payload, is hashed into
        `license_sha256` — pinning the terms to the same moment as the data.

        **Blank is absent, and the normalization lives here rather than at the four call sites.** A
        licence file that exists and says nothing is not terms, and hashing it produces
        `sha256:e3b0c442…b855` — a definite answer to a question nobody answered, indistinguishable
        from a real pin once it is in `sources.csv`. Whitespace-only counts as blank: the readers
        upstream guard on `is_file()`, so an empty file reached this far, and the tri-state rule says
        an unknown withholds rather than takes a default that is itself an answer. One normalizer
        because there are four sinks (two archive readers, the ClinPGx drafter, and a registry's
        status field) and a rule restated per caller is a rule three callers will drift from.
        """
        pinned = license_text if (license_text or "").strip() else None
        return SourceRow(
            source=self.source,
            layer=layer,
            license=self.license,
            license_url=self.license_url,
            license_sha256=(
                "sha256:" + hashlib.sha256(pinned.encode("utf-8")).hexdigest() if pinned is not None else None
            ),
            attribution=self.attribution,
            notice=self.notice,
            share_alike=self.share_alike,
            commercial_use=self.commercial_use,
            redistribution=self.redistribution,
            declared_use=declared_use,
            dataset=dataset,
            fetched_at=now_utc_iso(),
        )

    def license_file_text(self, *, attribution: str | None = None) -> str:
        """A snapshot's `LICENSE.txt` for a source that ships no licence file: notice, attribution, URL.

        One line each, in that order, with a trailing newline; `attribution` replaces the constant's when a
        build has to fill it in (GTEx dates its acknowledgement). A blank field is left out, and terms with
        nothing to say refuse: a present-and-blank licence file is not terms, and its hash would read as a
        pin (`@a-failed-fetch-is-not-a-no-op`).
        """
        stated = self.attribution if attribution is None else attribution
        lines = [
            line for line in (self.notice, stated, self.license_url) if line is not None and line.strip()
        ]
        if not lines:
            raise ValueError(f"{self.source}: the terms state no notice, attribution or URL to write")
        return "\n".join(lines) + "\n"


# ── The terms, as read on 2026-08-02 ────────────────────────────────────────────────────────────
#
# ClinPGx and PharmVar are CC BY-SA 4.0 **plus** a separate contractual bar on sale, so
# `commercial_use=False` for each. Do not read a bare "CC BY-SA 4.0" line as permission to sell — the
# CC grant covers the content while the surrounding terms restrict the use, and PharmVar in particular
# states the licence and the restriction in adjacent sentences.
#
# **These sources permit redistribution**, so `redistribution=True` throughout — CC BY-SA and CC0 both grant
# it explicitly, and Apache-2.0 does too. It is recorded rather than left null because null means "the
# terms could not be established", which is a different and weaker statement than "they allow it". The
# axis exists for the sources this workspace does NOT yet reach: OMIM and dbNSFP are academic-use-only,
# which bars passing the data on at all — something `commercial_use=False` alone understates, since
# CC BY-NC forbids sale while expressly allowing sharing.
#: Licence and attribution recorded when a module uses the IPD-IMGT/HLA snapshot.
IPD_IMGT_HLA_TERMS = SourceTerms(
    source="ipd_imgt_hla",
    license="CC BY-ND",
    license_url="https://github.com/ANHIG/IMGTHLA/blob/Latest/LICENCE.md",
    attribution="IPD-IMGT/HLA Database, IPD Team",
    notice="Cite the papers in the release licence. The curators oppose mirroring and require permission for modifications.",
    commercial_use=True,
    redistribution=True,
    share_alike=False,
)


CLINPGX_TERMS = SourceTerms(
    source="clinpgx",
    license="CC-BY-SA-4.0",
    license_url="https://www.clinpgx.org/page/dataUsagePolicy",
    attribution="ClinPGx (https://www.clinpgx.org/page/citingClinpgx)",
    notice="ShareAlike; ClinPGx data may not be sold for private or commercial use.",
    share_alike=True,
    commercial_use=False,
    redistribution=True,
)

# The redirect from cpicpgx.org/license/ goes to the ClinPGx policy after their merger, but
# "CPIC License" there gives the database and API their own terms. As for ClinGen, attribution
# is requested. Record it without turning the request into a condition (RM721).
CPIC_TERMS = SourceTerms(
    source="cpic",
    license="CC0-1.0",
    license_url="https://www.clinpgx.org/page/dataUsagePolicy",
    attribution="CPIC (https://cpicpgx.org), part of ClinPGx",
    notice=(
        "CPIC requests attribution to CPIC whenever possible and appropriate. CPIC's terms of use and "
        "disclaimer on the policy page apply."
    ),
    share_alike=False,
    commercial_use=True,
    redistribution=True,
)

# CPIC updates allele definitions from PharmVar. No row identifies which came from it, so keep
# the stricter terms for the entire table pending clarification. Both rows must be annotation:
# another layer would hide the restriction from the compile gate.
CPIC_DEFINITION_TERMS = SourceTerms(
    source="cpic_definitions",
    license="CC-BY-SA-4.0",
    license_url="https://www.pharmvar.org/terms-and-conditions",
    attribution="CPIC (https://cpicpgx.org), allele definitions updated from PharmVar (https://www.pharmvar.org)",
    notice=(
        "CPIC allele definitions include updates from PharmVar. Retain PharmVar's research-only, "
        "ShareAlike and no-sale restrictions until CPIC's CC0 coverage is clarified."
    ),
    share_alike=True,
    commercial_use=False,
    redistribution=True,
)

# PharmVar terms-and-conditions §3: the database content is CC BY-SA 4.0, and in the preceding
# sentence, "you agree to only use the data for research purposes and not with any intent to offer
# all or any part of the data for sale as a commercial item". §3 also carries the diagnostic-use
# disclaimer, which rides along in `notice` because that is where a consumer will actually see it.
PHARMVAR_TERMS = SourceTerms(
    source="pharmvar",
    license="CC-BY-SA-4.0",
    license_url="https://www.pharmvar.org/terms-and-conditions",
    attribution="PharmVar (https://www.pharmvar.org)",
    notice=(
        "ShareAlike; research use only, not for sale as a commercial item; not intended for direct "
        "diagnostic use or medical decision-making."
    ),
    share_alike=True,
    commercial_use=False,
    redistribution=True,
)

# ClinGen's terms-of-use page states that all curated content is "available free of restriction under
# the CC0 1.0 Universal (CC0 1.0) Public Domain Dedication", and then *requests* — does not require —
# attribution with the date accessed. So attribution is recorded (it is the right thing to do and the
# column exists to carry it) while `share_alike` stays False: a request is not a licence condition,
# and recording it as one would overstate the obligation the module is under.
#
# ClinGen and CPIC curation both permit commercial use at the annotation layer. A module
# including a restricted PGx source as well still carries that restriction.
CLINGEN_TERMS = SourceTerms(
    source="clingen",
    license="CC0-1.0",
    license_url="https://clinicalgenome.org/docs/terms-of-use/",
    attribution="ClinGen (https://clinicalgenome.org), accessed via the gene-curation list",
    notice="CC0 public-domain dedication; attribution requested but not required.",
    share_alike=False,
    commercial_use=True,
    redistribution=True,
)

# GenCC, read off `search.thegencc.org` on 2026-08-13: "The GenCC data are available free of
# restriction under a CC0 1.0 Universal (CC0 1.0) Public Domain Dedication. The GenCC requests that you
# give attribution to GenCC and the contributing sources whenever possible and appropriate."
#
# ClinGen's shape exactly, and the second half of that sentence is why `attribution` names the
# contributing sources as well as GenCC: the file is an *aggregate* of nineteen submitters, so crediting
# only the aggregator credits nobody who did the work. `share_alike` stays False because a request is
# not a licence condition, and recording it as one would overstate the obligation.
#
# The diagnostic-use line from the same page rides in `notice` — the table exists to carry a use
# restriction a consumer needs and no flag expresses, not only the prohibitions a gate reads.
GENCC_TERMS = SourceTerms(
    source="gencc",
    license="CC0-1.0",
    license_url="https://search.thegencc.org/",
    attribution="The GenCC (https://thegencc.org) and its contributing submitters",
    notice=(
        "CC0 public-domain dedication; attribution to GenCC and the contributing sources requested "
        "but not required. Not intended for direct diagnostic use or medical decision-making."
    ),
    share_alike=False,
    commercial_use=True,
    redistribution=True,
)

# ClinVar is NCBI public-domain: US-government work, no copyright asserted over the aggregate. It is
# already consulted as a resolver link and for the `clin_sig` cross-check; a drafting provider *copies*
# rows out of it, which is the point at which a module must be able to say where they came from. The
# NCBI disclaimer asks for citation and warns the data is not for clinical diagnosis unaided — recorded
# in `notice` because the table exists to carry exactly that, not only to carry prohibitions.
CLINVAR_TERMS = SourceTerms(
    source="clinvar",
    license="public-domain",
    license_url="https://www.ncbi.nlm.nih.gov/clinvar/docs/maintenance_use/",
    attribution="ClinVar, NCBI (https://www.ncbi.nlm.nih.gov/clinvar/)",
    notice=(
        "US-government work, no copyright asserted. NCBI asks that ClinVar be cited and states the "
        "records are submitter assertions, not a clinical diagnosis."
    ),
    share_alike=False,
    commercial_use=True,
    redistribution=True,
)

# ClinGen's ClinVar-GKM (RM305), read off its Parquet `manifest.json` on 2026-11-04 (quoted verbatim in
# docs/probes/LANES_0_8.md §3.3). Its own source name, not `clinvar`: the transformation is ClinGen's,
# and a module that names this witness has to be able to credit the party that built it. All three
# permission axes are **documented**: CC0 covers ClinGen's contribution, ClinVar underneath is NCBI
# public domain (`CLINVAR_TERMS`), and CC0 neither bars sale nor imposes share-alike. The attribution
# and the disclaimer are the manifest's own words; CC0 cannot grant rights ClinVar's submitters hold,
# which is what the scope sentence in `notice` says.
CLINVAR_GKM_TERMS = SourceTerms(
    source="clinvar_gkm",
    license="CC0-1.0",
    license_url="https://dataexchange.clinicalgenome.org/clinvar-gkm/data-use/",
    attribution=(
        "Derived from NCBI's ClinVar. If you use or redistribute these data, attribute ClinVar as the "
        "data source and cite it; cite ClinVar-GKM (doi:10.5281/zenodo.18343663) if you used these files."
    ),
    notice=(
        "CC0 covers ClinGen's contribution (the code and this published transformation) only. It adds "
        "no restriction, and it cannot grant rights that NCBI or ClinVar's submitters hold. ClinVar's "
        "disclaimer applies: the information is not intended for direct diagnostic use or medical "
        "decision-making without review by a genetics professional. ClinVar-GKM is not an NCBI, NLM or "
        "NIH product and is not endorsed by them."
    ),
    share_alike=False,
    commercial_use=True,
    redistribution=True,
)

# dbSNP, the placement witness since RM398, read off the `esummary db=snp` record the merge check fetches.
# An NCBI database, so the same footing as `CLINVAR_TERMS`: a US-government work with no copyright
# asserted, citation requested (NCBI's policy page, linked below).
_DBSNP_TERMS = SourceTerms(
    source="dbsnp",
    license="public-domain",
    license_url="https://www.ncbi.nlm.nih.gov/home/about/policies/",
    attribution="dbSNP, NCBI (https://www.ncbi.nlm.nih.gov/snp/)",
    notice="US-government work, no copyright asserted. NCBI asks that dbSNP be cited.",
    share_alike=False,
    commercial_use=True,
    redistribution=True,
)

# Already in the chain and unrestricted — recorded so a module's licence picture is complete rather
# than only listing the sources that constrain it.
ENSEMBL_TERMS = SourceTerms(
    source="ensembl",
    license="Apache-2.0",
    license_url="https://www.ensembl.org/info/about/legal/disclaimer.html",
    attribution="Ensembl (https://www.ensembl.org)",
    share_alike=False,
    commercial_use=True,
    redistribution=True,
)

# CADD, which reaches this tier only as one of the split Ensembl snapshot's optional `groups/` (RM437):
# prepare-annotations copies `CADD_PHRED`/`CADD_RAW` out of the VEP output into the `cadd` group, and
# its manifest states that group's licence as "CADD: free for non-commercial use only". Read live from
# cadd.gs.washington.edu on 2026-11-17: "CADD scores are freely available for all non-commercial
# applications", a commercial application needs a licence from UW CoMotion, and the page is "All rights
# reserved". No named licence exists, so `license` says whose terms they are rather than borrowing the
# nearest CC code. `commercial_use=False` is the stated bar. Neither share-alike nor redistribution is
# granted or refused in words, so both stay `None`.
CADD_TERMS = SourceTerms(
    source="cadd",
    license="CADD terms of use (University of Washington)",
    license_url="https://cadd.gs.washington.edu/",
    attribution="CADD, University of Washington (https://cadd.gs.washington.edu)",
    notice=(
        "CADD scores are freely available for all non-commercial applications; a commercial application "
        "needs a licence (UW CoMotion). All rights reserved; no grant of redistribution is stated."
    ),
    share_alike=None,
    commercial_use=False,
    redistribution=None,
)


# gnomAD, read from `browser/about/policies/terms.md` in broadinstitute/gnomad-browser on 2026-08-03:
# "The primary data from the gnomAD exomes and genomes are available free of restrictions under the
# Creative Commons Zero Public Domain Dedication. This means that you can use it for any purpose
# without legally having to give attribution. However, we request that you actively acknowledge and
# give attribution to the gnomAD project". So the shape is ClinGen's: CC0, `share_alike=False`,
# attribution recorded because it is asked for and the column exists to carry it, not because it binds.
#
# Two things from the same page ride in `notice` rather than being dropped, because a consumer needs
# them and no flag expresses them: the no-reidentification undertaking every user of the data accepts,
# and the fact that **layered annotations carry their own terms** — SpliceAI in the browser is CC BY-NC
# 4.0. That second one is exactly RM23's territory, and it is the reason "gnomAD is CC0" must not be
# read as covering everything gnomAD serves.
GNOMAD_TERMS = SourceTerms(
    source="gnomad",
    license="CC0-1.0",
    license_url="https://gnomad.broadinstitute.org/policies",
    attribution="gnomAD, Broad Institute (https://gnomad.broadinstitute.org)",
    notice=(
        "CC0 public-domain dedication for the primary exome/genome data; attribution requested but "
        "not required. Users agree not to attempt to reidentify participants. Some layered "
        "annotations carry their own terms (SpliceAI is CC BY-NC 4.0, academic/non-commercial)."
    ),
    share_alike=False,
    commercial_use=True,
    redistribution=True,
)

#: Which **licensed source** each resolution **link** speaks for.
#:
#: `resolution.csv`'s `source` names the link that answered (`ensembl-rest`, `cache`, …) while
#: `sources.csv`'s names a licensed source (`ensembl`, `clinvar`, …). Two vocabularies under one name,
#: which is why `ResolutionRow.authority` exists and why this map lives **here**: the enricher is the
#: only tier permitted to hold a source convention (P2, tightened in 0.5), and `licensing.py` already
#: says in as many words that the same map in the compiler would be an un-injected reference.
#:
#: A link with **no entry** has no external authority to declare, and that is a real answer rather than
#: a gap: `authored` is the module's own bytes, `reversed` is the compiler rebuilding the table from
#: parquet, and `manual` is a human. Recording a licensed source for any of those would invent one.
RESOLUTION_AUTHORITY_BY_LINK: dict[str, str] = {
    "cache": "ensembl",  # the Ensembl snapshot — same data, offline
    "ensembl": "ensembl",
    "ensembl-rest": "ensembl",
    # No longer written (the beta GraphQL leg was retired on 2026-11-04); a row written before 0.8 may
    # still carry it, and its authority does not change because the link stopped being asked.
    "ensembl-graphql": "ensembl",
    "clinvar": "clinvar",
    "gnomad": "gnomad",
    # A live dbSNP placement that supersedes the history lane's withdrawal (0.12 review round 1, O1):
    # the row is written `source="dbsnp"`, and dbSNP is the source it speaks for.
    "dbsnp": "dbsnp",
}


@dataclass(frozen=True)
class ArticleTerms:
    """The three rights a cited **article** carries, read off its own licence (RM46).

    A separate shape from `SourceTerms` because it answers a different question about a different
    thing. `SourceTerms` describes a *service* and produces a `SourceRow`; this describes one paper
    and lands on the `LiteratureRow` for it. There is deliberately **no `pubmed` entry in
    `TERMS_BY_SOURCE`** and there will not be one: a literature source's terms are per article, not
    per source — PubMed's metadata is one thing and the publisher's article is another, and Europe
    PMC's open subset spans CC-BY, CC-BY-NC and bronze. One `pubmed` row would be right for a module
    citing only ids and a false all-clear for one carrying a `provenance_quote` lifted from a
    CC-BY-NC article, since that quote is publisher text in the module's own annotation layer.
    """

    share_alike: bool | None = None
    commercial_use: bool | None = None
    redistribution: bool | None = None


#: Rights by the licence string Europe PMC actually publishes, probed 2026-08-13 over its core search
#: result: the values are lowercase Creative Commons spellings (`cc by`, `cc by-nc`, `cc by-nc-nd`),
#: and they are recorded **verbatim** on the row — this map is applied at read time so a correction
#: here reaches rows already written, the same rule `cpic_build` follows.
#:
#: Total over what the CC family means and nothing else. `-nc` forbids sale; `-sa` is viral; every CC
#: licence and CC0 permit redistribution, which is the axis `commercial_use` alone understates. An
#: unrecognised or absent value maps to all-`None` — unknown, withheld, never `False`: "we could not
#: establish the terms" is not a finding that they forbid anything (the house tri-state).
ARTICLE_TERMS_BY_LICENSE: dict[str, ArticleTerms] = {
    "cc0": ArticleTerms(share_alike=False, commercial_use=True, redistribution=True),
    "cc by": ArticleTerms(share_alike=False, commercial_use=True, redistribution=True),
    "cc by-sa": ArticleTerms(share_alike=True, commercial_use=True, redistribution=True),
    "cc by-nd": ArticleTerms(share_alike=False, commercial_use=True, redistribution=True),
    "cc by-nc": ArticleTerms(share_alike=False, commercial_use=False, redistribution=True),
    "cc by-nc-sa": ArticleTerms(share_alike=True, commercial_use=False, redistribution=True),
    "cc by-nc-nd": ArticleTerms(share_alike=False, commercial_use=False, redistribution=True),
}


def article_terms(license_name: str | None) -> ArticleTerms:
    """The rights a licence string grants, or all-unknown when it names nothing this tier knows.

    Case- and whitespace-insensitive, and tolerant of the `CC-BY-NC` spelling as well as Europe PMC's
    own `cc by-nc`, because the same value reaches this function from a hand-edited sidecar. Nothing
    is inferred from a substring: a licence this tier has not read is unknown, and an unknown right is
    withheld rather than guessed in either direction.
    """
    if not license_name or not license_name.strip():
        return ArticleTerms()
    key = " ".join(license_name.strip().lower().replace("_", "-").split())
    return ARTICLE_TERMS_BY_LICENSE.get(key) or ARTICLE_TERMS_BY_LICENSE.get(
        key.replace("cc-", "cc ", 1), ArticleTerms()
    )


#: Every source whose terms this tier can state, by the identifier that joins `sources.csv.source`.
# The NHGRI-EBI GWAS Catalog, read from https://www.ebi.ac.uk/about/terms-of-use on 2026-08-17. It is
# the first source here with **no named licence at all** — EBI states terms in prose rather than by
# pointing at CC0 or Apache — so `license` stays null, which is the honest answer and not a gap to
# fill with a guess.
#
# The operative sentence: *"EMBL-EBI itself places no additional restrictions on the use or
# redistribution of the data available via its Data Resources and Tools other than those provided by
# the original data owners."* That names redistribution explicitly, so `redistribution=True`.
#
# **`commercial_use` stays `None`, deliberately, and the trailing clause is why.** The sentence
# permits "use" generally, which reads as covering commercial use — but it is conditioned on terms the
# original data owners may impose, and for an aggregator of thousands of published studies those are
# not established here. Unknown is not permission and it is not refusal: `taints_commercial_use`
# requires `commercial_use is False`, so a null warns rather than gating, which is exactly right for
# terms this page does not settle. Do not "tidy" it to `True`.
#
# `share_alike` is null for the same reason — no named licence means no established answer — rather
# than `False` by analogy with the CC0 sources, which have one.
GWAS_CATALOG_TERMS = SourceTerms(
    source="gwas_catalog",
    license_url="https://www.ebi.ac.uk/about/terms-of-use",
    attribution="NHGRI-EBI GWAS Catalog (https://www.ebi.ac.uk/gwas/)",
    notice=(
        "EMBL-EBI states no named licence and expects attribution in accordance with good scientific "
        "practice. It places no additional restrictions on use or redistribution beyond those of the "
        "original data owners — so the Catalog's curation travels freely, while the terms of the "
        "thousands of underlying publications it summarizes are not established here. Data is "
        "provided 'AS IS' without warranties of any kind."
    ),
    redistribution=True,
)


#: GTEx Portal terms (RM555, D19), read whole from the portal's bundle (`/license`, `app.c5f9f113.js`) on 2026-12-15
#: by the probe (`probes/RM555_EQTL_LANES.md` §b.1) and again on 2026-12-24, unchanged. The page calls itself a licence
#: but names none, so `license` is `None`. Commercial use is neither granted nor forbidden in words: unknown, so it
#: warns and never gates (`@no-named-licence`). Redistribution is documented, on one condition, that a redistributor
#: keeping a release other than the most current says so conspicuously; `notice` carries that sentence. The
#: acknowledgement is GTEx's fixed sentence, using its "the GTEx Portal on MM/DD/YY" limb (the dbGaP limb is "and/or");
#: a download fills the date. No share-alike clause exists, so that axis stays unstated.
GTEX_EQTL_TERMS = SourceTerms(
    source="gtex_eqtl",
    license_url="https://gtexportal.org/home/license",
    attribution="The data used for the analyses described in this manuscript were obtained from: "
    "the GTEx Portal on MM/DD/YY.",
    notice="GTEx v8 does not reflect the most current/accurate data available from the GTEx Portal. "
    "Display this notice and the dated acknowledgement conspicuously. Do not imply GTEx Portal "
    "endorsement. Commercial use is unknown.",
    redistribution=True,
)


# Open Targets Platform (RM333), decided by the maintainer 2026-11-04: build under Open Targets' own
# terms plus its notice. The release is **marked** CC0 1.0 (the licence page and the croissant's only
# `license` key, both read 2026-11-04), so the three permission axes are each a documented `True`. The
# `notice` carries Data Services items 2 and 4 of the Platform's terms of use verbatim, because the
# mark is the host's and the terms defer to the original data owners: a row cannot yet name its owner,
# which is RM345's `SourceRow` axis gap for 0.9 (`@a-hosts-terms-are-not-its-contents-terms`). The
# questions RM333 leaves for a lawyer are listed in its ROADMAP_HISTORY entry, not settled here.
OPENTARGETS_TERMS = SourceTerms(
    source="opentargets",
    license="CC0-1.0",
    license_url="https://platform-docs.opentargets.org/licence",
    attribution=(
        "Open Targets Platform (https://platform.opentargets.org); Buniello et al., Nucleic Acids Res "
        "2025, PMID 39657122"
    ),
    notice=(
        "Open Targets Platform terms of use (updated June 2021, "
        "https://platform-docs.opentargets.org/licence/terms-of-use), Data Services: "
        '"2. Open Targets itself places no additional restrictions on the use or redistribution of the '
        'data available via its online services other than those provided by the original data owners." '
        '"4. The original data may be subject to rights claimed by third parties, including but not '
        "limited to, patent, copyright, other intellectual property rights, biodiversity-related access "
        "and benefit-sharing rights. It is the responsibility of users of the Open Targets Platform to "
        "ensure that their exploitation of the data does not infringe any of the rights of such third "
        'parties."'
    ),
    share_alike=False,
    commercial_use=True,
    redistribution=True,
)


# PubMind, read on 2026-08-28 and **answered in writing on 2026-09-28** (WGLab/PubMind#5, RM320).
# Two things are licensed here, and until the answer only one of them clearly. `LICENSE.md` covers the
# *software* and the **full** PubMind-DB (references, reasoning, evidence): academic, non-commercial,
# tech-transfer for anything else. The **lightweight** release — the aggregated pathogenicity and
# confidence table ANNOVAR and Zenodo distribute as `hg38_pubmind_db`, the only per-variant channel
# and the file `pubmind build` reads — is **CC BY-NC-ND 4.0**, said by a WGLab collaborator on the
# repository. The CC BY 4.0 label the Zenodo archive carried was theirs to correct, and they did.
#
# The axes follow this file's own reading of the licence (`ARTICLE_TERMS_BY_LICENSE["cc by-nc-nd"]`): sale is
# barred, sharing is allowed, nothing is share-alike. **NoDerivatives is the clause no axis carries**:
# adapted material may not be shared, and `SourceRow` has no column that can say so, so it goes in
# `notice`. It is also why `pubmind publish` still refuses — the snapshot is the table decomposed and
# normalized, which is adapted material — and the refusal now says that instead of "unknown".
#
# Before the answer every axis was `None` (`@no-named-licence`), and a module carrying PubMind values
# compiled under any declaration with `pubmind` in `manifest.sources.unknown_terms_sources`. With
# `commercial_use=False` it now taints like ClinPGx: a `commercial` declaration refuses at compile.
PUBMIND_TERMS = SourceTerms(
    source="pubmind",
    license="CC-BY-NC-ND-4.0",
    license_url="https://github.com/WGLab/PubMind/issues/5",
    attribution=(
        "PubMind, The Children's Hospital of Philadelphia (https://pubmind.wglab.org); "
        "Wang & Wang, Nat Commun 2026, doi:10.1038/s41467-026-76834-4"
    ),
    notice=(
        "NonCommercial and NoDerivatives: the ANNOVAR/Zenodo PubMind table is CC BY-NC-ND 4.0 "
        "(stated in writing by WGLab, 2026-09-28), so it may not be sold and adapted material built "
        "from it may not be shared. The software and the full PubMind-DB are under CHOP's separate "
        "licence (https://github.com/WGLab/PubMind/blob/main/LICENSE.md). Every value is an LLM's "
        "reading of the published literature, not a curated assertion, and it is not intended for "
        "direct diagnostic use or medical decision-making."
    ),
    share_alike=False,
    commercial_use=False,
    redistribution=True,
)

# CIViC is CC0 1.0 for the content — a public-domain dedication, so all three axes are permissive and
# none of them is inferred. What is distinctive is not that it may be redistributed (ClinVar, Ensembl,
# gnomAD, ClinGen and GenCC may too) but that it asks **nothing** in return: no share-alike, no bar on
# sale, and attribution requested rather than required. Among the sources with a snapshot builder it
# is the opposite pole from PubMind, which is CC BY-NC-ND and whose publish refuses.
#
# **The MIT licence in CIViC's own sentence is not this.** Their FAQ names two licences in one breath
# — CC0 for the content, MIT for the application source — and reading the MIT half as the data terms
# would attach a licence to bytes it does not cover. The content is the half a snapshot redistributes.
# The ClinGen **Allele Registry** is a different surface from the gene-curation list above, and its
# terms could not be established — so every axis it does not state is `None`, on the rule PubMind was held
# under until WGLab answered: unknown is not permissive (`@no-named-licence`).
#
# **Probed 2026-08-31, and the probe is why this is not simply CC0.** The registry runs on Baylor's
# Genboree infrastructure; `reg.clinicalgenome.org/site/terms` answers **HTTP 200** with a generic
# Genboree "broken link" page rather than a licence — a soft-404, the same shape as HPO's licence URL
# one module over. ClinGen's own terms-of-use page is real and grants CC0, but it is written about the
# gene-curation surface, and a grant about one surface is not evidence about another
# (`@probe-names-the-table`). So `license` is recorded as unknown rather than inherited.
#
# **Nothing here is redistributed, which is why the unknown does not block the pass.** The registry is
# read to place a row — a lookup whose answer becomes an rs-number the author writes and the ordinary
# resolution chain then verifies against Ensembl. `redistribution=None` therefore records a real
# unknown that nothing currently depends on, and it would become load-bearing the moment somebody
# proposed caching these responses into a published snapshot.
CLINGEN_ALLELE_REGISTRY_TERMS = SourceTerms(
    source="clingen_allele_registry",
    license=None,
    license_url="https://reg.clinicalgenome.org/",
    attribution="ClinGen Allele Registry (reg.clinicalgenome.org), Baylor College of Medicine",
    notice=(
        "Terms not established: the registry states none at its own /site/terms, which answers 200 "
        "with a generic error page. ClinGen's CC0 grant covers the gene-curation surface, not this "
        "one. Read-only lookups; no bytes from this source are redistributed."
    ),
    share_alike=None,
    commercial_use=None,
    redistribution=None,
)


CIVIC_TERMS = SourceTerms(
    source="civic",
    license="CC0-1.0",
    license_url="https://civicdb.org/faq",
    attribution=(
        "CIViC (Clinical Interpretation of Variants in Cancer), civicdb.org — "
        "CC0 1.0 Universal. Attribution is requested by the project, not required by the licence."
    ),
    notice=(
        "CC0 1.0 Universal public-domain dedication; no restriction on sale or redistribution. "
        "Attribution is a courtesy the project asks for and this workspace records anyway."
    ),
    share_alike=False,
    commercial_use=True,
    redistribution=True,
)


# MANE, read on 2026-09-01. NCBI publishes a **policy**, not a licence, and the two operative
# sentences sit in the same paragraph of `/home/about/policies/`: *"NCBI itself places no restrictions
# on the use or distribution of the data contained therein"*, and — because submitters retain whatever
# rights they hold and NCBI has none to pass on — *"NCBI cannot provide comment or unrestricted
# permission concerning the use, copying, or distribution of the information contained in the
# molecular databases."*
#
# **A statement that no restriction is imposed is not a grant**, which is why every axis here is `None`
# rather than `True`. That is the same reading `GWAS_CATALOG_TERMS` gets from EMBL-EBI's much more
# permissive-sounding sentence, and for the same structural reason: an aggregator can only speak for
# its own additions. Unknown is neither permission nor refusal — `taints_commercial_use` requires an
# explicit `False`, so a null warns and never gates (`@no-named-licence`). Do not "tidy" any of the
# three to `True`.
#
# **MANE is a joint NCBI/EMBL-EBI product and only NCBI's side was read.** EMBL-EBI's terms for the
# same tables were not opened, so nothing here asserts anything about them — a finding about a source
# is only as wide as what was probed (`@probe-names-the-table`).
MANE_TERMS = SourceTerms(
    source="mane",
    license=None,
    license_url="https://www.ncbi.nlm.nih.gov/home/about/policies/",
    attribution=(
        "MANE (Matched Annotation from NCBI and EMBL-EBI), https://www.ncbi.nlm.nih.gov/refseq/MANE/"
    ),
    notice=(
        "NCBI states a policy rather than a licence: it 'places no restrictions on the use or "
        "distribution of the data contained therein' and, in the same paragraph, 'cannot provide "
        "comment or unrestricted permission concerning the use, copying, or distribution of the "
        "information contained in the molecular databases'. No restriction imposed is not permission "
        "granted, so every axis is unknown. MANE is a joint NCBI/EMBL-EBI product and only NCBI's "
        "side was read; nothing is asserted about EMBL-EBI's terms for the same tables."
    ),
    share_alike=None,
    commercial_use=None,
    redistribution=None,
)


# The PGS Catalog, read on 2026-09-01. **This constant is a FLOOR, not the terms — `license` is a
# field on each score record, and the three values measured over the first 250 of 6,982 scores are not
# variations on one licence.** Most carry the generic sentence below, a handful are academic-research-
# use-only (the class this file's own comments name as barring redistribution outright), and a couple
# are CC0. So the Catalog is a **host** for scores licensed by their authors, the same shape as
# `@per-article-terms` and as the SpliceAI note inside `GNOMAD_TERMS`, and a single constant covering
# the source would be a false claim for a measured minority *in the permissive direction*, which is the
# direction that matters. `pgs_score_terms` below writes the per-score row; this one records what is
# true of the service itself.
#
# Every axis is `None` and that is the finding rather than a gap. The Catalog's own generic sentence
# defers to "any licensing restrictions set by the authors", who are not named there, so nothing about
# sale, sharing or copyleft is established by reading it. Unknown is not permissive
# (`@no-named-licence`): a module carrying PGS values compiles, records `pgs_catalog` in
# `manifest.sources.unknown_terms_sources`, and drives the module-wide verdict to undetermined.
#
# `license` stays null for `GWAS_CATALOG_TERMS`' reason — EBI states terms in prose rather than by
# naming a licence — and the URL is the same EBI page, which `/rest/info` itself points at under
# `terms_of_use` rather than this workspace assuming it.
PGS_TERMS = SourceTerms(
    source="pgs_catalog",
    license=None,
    license_url="https://www.ebi.ac.uk/about/terms-of-use",
    attribution=(
        "PGS Catalog (https://www.pgscatalog.org), EMBL-EBI and the University of Cambridge; "
        "Lambert et al, Nat Genet 2021, doi:10.1038/s41588-021-00783-5"
    ),
    notice=(
        "The Catalog hosts scores licensed by their authors and states no terms of its own beyond "
        "EBI's: each score record carries its own `license` string, and this row is the floor those "
        "override. Scores in one module may be under different terms; read the per-score rows."
    ),
    share_alike=None,
    commercial_use=None,
    redistribution=None,
)


@dataclass(frozen=True)
class ScoreRights:
    """The three rights one PGS Catalog score's own `license` string grants.

    A separate shape from `SourceTerms` for `ArticleTerms`' reason: this describes one licensed work
    inside a hosting service rather than the service. `pgs_score_terms` folds it back into a
    `SourceTerms` so the row is written by the one constructor every other pass uses.
    """

    share_alike: bool | None = None
    commercial_use: bool | None = None
    redistribution: bool | None = None


#: Licence class → `(pattern, the name `SourceRow.license` records, the rights)`, matched on a phrase
#: the Catalog's own strings carry rather than on the whole string. Ordered, first match wins, and the
#: phrases are the distinguishing clause of each class rather than a prefix, so a reworded preamble
#: does not silently reclassify a score.
#:
#: **The name is short and the published prose is not in it.** `SourceRow.license` is a licence
#: *identifier or name*, and the compiler compares it by equality against `module_spec.yaml`'s
#: declared licence — so a 250-character sentence there would put a paragraph into
#: `manifest.sources.licenses` and into a warning the author cannot act on, since the row is
#: machine-written and never clobbered. The published string travels in `notice`, and it is what
#: `license_sha256` hashes, which is what actually pins the terms to the moment they were read.
#:
#: An unrecognised string maps to nothing at all — all three axes `None`, the honest answer — and is
#: **logged**, because the distinction between "this is the generic sentence" and "the Catalog has
#: started publishing a class we have not read" is exactly the one a silent default would hide
#: (`@lookup-with-a-default-hides-a-new-member`).
PGS_LICENSE_CLASSES: tuple[tuple[str, re.Pattern[str], str | None, ScoreRights], ...] = (
    (
        # The Catalog's generic sentence. It grants nothing itself — it points at restrictions the
        # authors may have set, which are not stated anywhere this tier can read — so every axis is
        # unknown and the name stays null, which is this file's spelling for terms that could not be
        # established. Recorded as a class rather than left unrecognised so the log stays quiet about
        # the overwhelming majority and speaks up about a genuinely new one.
        "catalog_generic",
        re.compile(r"licensing restrictions set by the authors", re.IGNORECASE),
        None,
        ScoreRights(),
    ),
    (
        # Academic-use-only. `redistribution=False` follows this file's own classification of the
        # class: an academic-use-only source permits neither sale nor passing the data on, which is
        # strictly more than `commercial_use=False` says. `share_alike` stays unknown — the sentence
        # imposes no copyleft obligation and states none either, and inventing a `False` here would
        # claim to have read something that is not written. The name is a name rather than an SPDX id
        # because no SPDX id covers this, and the column is open for exactly that case.
        "academic_research_only",
        re.compile(r"academic community for research use", re.IGNORECASE),
        "Academic research use only",
        ScoreRights(share_alike=None, commercial_use=False, redistribution=False),
    ),
    (
        # CC0 1.0, spelled by name. Not matched on a bare "CC0" substring: the whole point of the
        # phrase list is that a licence this tier has not read stays unknown. This one does have an
        # SPDX id and uses it, so a consumer filtering on `CC0-1.0` finds it beside gnomAD's and
        # CIViC's rather than as a fourth spelling of one licence.
        "cc0",
        re.compile(r"CC0 1\.0 Universal", re.IGNORECASE),
        "CC0-1.0",
        ScoreRights(share_alike=False, commercial_use=True, redistribution=True),
    ),
)


def pgs_license_class(license_text: str | None) -> tuple[str | None, str | None, ScoreRights]:
    """`(class name, the licence name to record, the rights)` for one score's `license` string.

    All three are empty for a string this tier has not read — unknown on every axis, withheld rather
    than guessed in either direction, and logged so a new class becomes visible instead of being
    absorbed into the permissive-looking default.
    """
    text = (license_text or "").strip()
    if not text:
        return None, None, ScoreRights()
    for name, pattern, licence, rights in PGS_LICENSE_CLASSES:
        if pattern.search(text):
            return name, licence, rights
    logger.warning(
        "A PGS Catalog score states a licence this tier has not read (%r); its terms are recorded "
        "verbatim with every right left unknown. Unknown is not permission.",
        text,
    )
    return None, None, ScoreRights()


def pgs_score_terms(pgs_id: str, license_text: str | None) -> SourceTerms:
    """The terms for ONE score: `PGS_TERMS` as the floor, the score's own `license` on top.

    The row's `source` namespaces the accession under the service (`pgs_catalog:PGS000013`) because
    `SourceRow` is keyed `(source, layer)` and the terms genuinely differ per score — one row per
    service would have to pick one of them, and picking the majority is picking the permissive answer
    for the minority. Catalog term rows join this value. A declaration-only `PgsRow` carries no
    `source` column, and the `annotation` layer is structurally exempt from the compiler's orphan check
    (`@orphan-check-exempt`), so the namespaced name costs nothing and says which score it is about.

    **The published string goes in `notice`; a short name goes in `license`.** `license_sha256` is
    computed over the verbatim text by the caller, and that is what pins the terms to the moment they
    were read — putting the sentence itself into `license` would push a paragraph into
    `manifest.sources.licenses` and into the compiler's declared-licence comparison, which is an
    equality test the author would then have no way to satisfy.
    """
    name, licence, rights = pgs_license_class(license_text)
    text = " ".join((license_text or "").split()) or None
    return SourceTerms(
        source=f"{PGS_TERMS.source}:{pgs_id}",
        license=licence,
        license_url=PGS_TERMS.license_url,
        attribution=PGS_TERMS.attribution,
        notice=(
            f"Terms for PGS Catalog score {pgs_id}, read from the score record's own `license` field "
            f"and classified as {name or 'unrecognised'}. The Catalog hosts scores licensed by their "
            f"authors, so these terms are the score's and not the service's. As published: "
            f"{text or '(the record states no licence)'}"
        ),
        share_alike=rights.share_alike,
        commercial_use=rights.commercial_use,
        redistribution=rights.redistribution,
    )


# STRchive, the tandem-repeat locus catalogue (RM165, read 2026-09-01). **The only permissive source
# in the 2026-09-01 adoption round**: an SPDX identifier on a repository rather than a policy page
# that declines to grant anything, so every axis below is a fact rather than a `None`.
#
# MIT grants sale and redistribution outright and imposes no share-alike, on the single condition that
# the copyright notice travels with the material — which is what `attribution` carries. So a module
# drafted from this stays sellable, and `check_declared_use` answers `None` on every declaration.
STRCHIVE_TERMS = SourceTerms(
    source="strchive",
    license="MIT",
    license_url="https://github.com/dashnowlab/STRchive/blob/main/LICENSE",
    attribution="STRchive (dashnowlab/STRchive) — MIT License, Copyright (c) 2023 Harriet Dashnow",
    notice=(
        "MIT License. Use, copying, modification, publication, distribution, sublicensing and sale "
        "are granted, on the condition that the copyright notice and the permission notice travel "
        "with the material — which is why the attribution above is recorded rather than optional."
    ),
    share_alike=False,
    commercial_use=True,
    redistribution=True,
)


# MITOMAP, the curated mtDNA variant and polymorphism database (RM171). **Read from a browser on
# 2026-09-03**, which is the whole reason this row can state as much as it does: `mitomap.org`'s web
# surface answers `curl` and the fetch tool with a Cloudflare 403 while its *data* surface serves the
# dump over plain `curl`, so an earlier read had only the 2019 Wayback capture to go on. The live
# topic is `MITOWIKI/HelpTerms` r5, 30 Jun 2026 — revised two months after that capture, same day as
# the `CitingMitomap` page it now links for the attribution duty.
#
# **Written as a floor, and that is not a formality.** The page says "unless otherwise noted", which
# is the floor-plus-per-record-override shape: a per-record note outranks the site default, so this
# row states what the *host* grants and never that every cell in the dump is CC BY 3.0
# (`@a-hosts-terms-are-not-its-contents-terms`).
#
# **`commercial_use=True` is stated rather than inferred.** r4 left it to be read off the CC BY 3.0
# grant; r5 says it in words — individuals, clinical labs and commercial services, no permission and
# no fee. That distinction is why the axis is a `True` here and not the `None` an unestablished
# permission gets. The one trap a search reproduces: MITOMAP's *NAR article* is CC BY-NC, and that is
# the paper's licence, not the database's.
MITOMAP_TERMS = SourceTerms(
    source="mitomap",
    license="CC-BY-3.0",
    license_url="http://creativecommons.org/licenses/by/3.0/",
    attribution=(
        "MITOMAP (mitomap.org), or Lott et al. 2013, Current Protocols in Bioinformatics, "
        "PMID 25489354 — the two forms CitingMitomap asks for"
    ),
    notice=(
        "Creative Commons Attribution 3.0, as a FLOOR: the terms page grants it for all content on "
        "Mitomap.org (MITOWEB, MITOMAP, MITOMASTER) 'unless otherwise noted', so a per-record note "
        "outranks it. Authors retain copyright to their contributions. Commercial and clinical use "
        "are stated free — individuals, clinical labs and commercial services, no permission and no "
        "fee. Attribution is the one condition. Read live from MITOWIKI/HelpTerms r5, 2026-06-30."
    ),
    share_alike=False,
    commercial_use=True,
    redistribution=True,
)


# AlphaGenome's AVI scores (RM191, RM195). **`commercial_use=True`, and it took a pinned web page
# to earn it.**
#
# The Additional Terms define a "Permissive Use Downloadable Artifact" class and grant it commercial
# use, then delegate *membership* of that class to the download section of the Atlas website (§ 2.5).
# None of the four terms documents in `docs/vendor/` said which artifacts were in it, and the page is
# a sign-in-gated single-page app that serves navigation chrome to `curl` — so the single most
# consequential claim about this source rested on a reading the repository could not check, and this
# field shipped as `None` for a day. Unknown is a value, `None` is never `False`, and
# `@no-named-licence` says unknown commercial terms warn rather than gate.
#
# The page was saved from a signed-in browser on 2026-09-10 and is pinned as
# `docs/vendor/alphagenome_download_page.html.gz` with a greppable extraction beside it. It carries
# its content as embedded JSON rather than markup, and says, verbatim:
#
#     "Permissive Use Downloadable artifacts for commercial and non-commercial use"
#         AVI SNV scores — avi_scores_snvs_tabix.zip — 88.5 GB
#     "Downloadable artifacts for non-commercial use only"
#         AlphaGenome SNV merged splicing scores — 20.6 GB
#         AVI SNV feature importance scores — 283.9 GB
#
# So AVI is Permissive and the other two are not, which confirms the probe's reading rather than
# overturning it — and it is also why `alphagenome_avi_build` refuses those two artifacts by name.
#
# **`redistribution` is `True`, and it is the one value on this row that is a reading rather than a
# document.** The heading here read *"stays `None`"* for a day after the value moved, contradicting
# its own next sentence — which is the shape a half-applied correction leaves behind, and the reason
# this one names the value it is about. The classification above is about USE. Prohibition 1
# separately bars sharing with a commercial organization "aside from indirectly via a scientific publication, open source release or to support
# journalism", and whether a HuggingFace-published snapshot is an "open source release" is a reading
# of Google's terms that nothing in `docs/vendor/` settles — so the `True` below is a **reading**,
# taken by the maintainer on 2026-09-10, and the only value on this row that is not documented.
#
# The source name is `alphagenome_avi`, not `alphagenome`. `@write-the-sourcerow` keys a row on
# `(source, layer)` and **one name cannot carry two licence classes**: the page above is the proof
# that they really are two. The second name, `alphagenome_atlas`, is declared below: RM194/RM200
# built the lane that needed it, and a lane that exists gets its terms entry.
ALPHAGENOME_AVI_TERMS = SourceTerms(
    source="alphagenome_avi",
    # No SPDX identifier exists: these are bespoke terms, and the open-string decision on
    # `SourceRow.license` is what lets that be said rather than approximated by the nearest CC code.
    license="AlphaGenome Services Additional Terms of Service (2026-09-08)",
    license_url="https://deepmind.google.com/science/alphagenome/terms",
    # The paper, not a URL. `attribution` is "the credit line the licence requires — one lookup, not
    # a reconstruction", and for a model the credit line is its citation. Taken from the maintainer's
    # copy of the AlphaGenome references page on 2026-09-10, because the repository's own
    # `references.md` on GitHub is stale.
    attribution=(
        "Avsec et al., Advancing regulatory variant effect prediction with AlphaGenome, "
        "Nature 649(8099):1206-1218, 2026. doi:10.1038/s41586-025-10014-0 "
        "(AlphaGenome, Google DeepMind — https://deepmind.google.com/science/alphagenome)"
    ),
    notice=(
        "Output Terms of Use restriction 3a, verbatim: 'By using this information, you agree to "
        "AlphaGenome Output Terms of Use found at "
        "http://deepmind.google.com/science/alphagenome/output-terms'. Restriction 3b additionally "
        "requires the 'Use restrictions' section to travel INSIDE a derivative as an enforceable "
        "provision when the distributor attaches terms of their own, which a module's sources.csv "
        "is — the snapshot's LICENSE.txt carries those bytes and license_sha256 pins them. Two "
        "further bars have no axis on this row and are stated here because they bind anyway: no "
        "training of machine learning models for predicting the effects of genetic variants "
        "similar to AlphaGenome (Output Terms restriction 2, June 2025 text, the version in force "
        "when the artifact was generated; the Additional Terms' prohibition 4 exempts Permissive "
        "artifacts, but a holder who has not agreed to the Additional Terms is bound by the Output "
        "Terms, which carry no such carve-out), and Google may demand deletion of "
        "Output and Derivatives already in your possession on breach, not only on termination. "
        "The applicable version of the terms is the one effective on the date the Output was "
        "generated, which is why release.json records the artifact's own timestamp."
    ),
    share_alike=False,
    # RM195, resolved 2026-09-10: the download page classifies AVI as Permissive Use, "for
    # commercial and non-commercial use", and it is pinned in docs/vendor/.
    commercial_use=True,
    # **`True` on the maintainer's reading, recorded as a reading rather than as a fact a document
    # states** (2026-09-10). Prohibition 1 bars sharing Output with a commercial organization
    # "aside from indirectly via a scientific publication, open source release or to support
    # journalism"; a snapshot published openly, under attribution, with the Use restrictions
    # travelling inside it, is an open source release within that carve-out. Nothing in
    # `docs/vendor/` says so in as many words — the download page settles *use*, not *sharing* — so
    # this is the one value on this row that rests on judgement, and the ROADMAP_HISTORY entry for
    # RM195 names whose. Restriction 3b is what makes the reading defensible in practice: a
    # published snapshot carries the "Use restrictions" section as `LICENSE.txt`, so a downstream
    # holder receives the terms with the bytes rather than a link to them.
    redistribution=True,
)

# **The Atlas API's Output, which is a different licence class from the AVI artifact next door**
# (RM194/RM200). One `(source, layer)` key cannot carry two classes, which is the whole reason this is
# a second name rather than a second layer on `alphagenome_avi`.
#
# **`commercial_use=False` is DOCUMENTED, and it is worth saying which way.** AVI's `True` took a
# maintainer's browser session to establish, because the Additional Terms define the Permissive class
# and delegate membership to a sign-in-gated page. This row needs no such page: the Output Terms of Use
# say in their own opening sentence that Output is made available "for non-commercial use only"
# (`docs/vendor/alphagenome_output_terms.txt`), and the Additional Terms' prohibition 1a says only
# individuals and non-commercial organizations may use the Assets and only for non-commercial
# purposes, "except for the AVI Score" (the 2026-11-06 text spells the exception "except for the
# Permissive Use Downloadable Artifacts for Commercial and Non-Commercial Use", the class AVI is in;
# RM442). So this is a **stated prohibition** rather than an absent
# grant — the sturdiest of the three kinds of ground a permission axis can rest on here, and the
# opposite kind from the one holding up the row above.
#
# **`redistribution=True` is the same reading of the same clause the maintainer took for
# `alphagenome_avi` on 2026-09-10, applied rather than re-taken.** Prohibition 1b bars sharing Output
# with a commercial organization "in each case aside from indirectly via a scientific publication,
# open source release or to support journalism", and the carve-out is in the general prohibition
# rather than in the Permissive exception — so it reaches this source with exactly the words it
# reached that one. Recording `False` here would contradict a reading already taken on identical
# text; recording `None` would claim the terms could not be established, which is not true, since the
# clause is pinned in `docs/vendor/` and says what it says. What is uncertain is a reading, not a
# fact, and this row records readings the way the one above does: as the value, with the ground named.
# `@redistribution-ungated`: RM27 shipped the axis record-only, so nothing in this tier gates on it.
ALPHAGENOME_ATLAS_TERMS = SourceTerms(
    source="alphagenome_atlas",
    # Two documents bind, not one, and they are not the same document that binds AVI. The Additional
    # Terms govern *access* to the Services; the Output Terms govern what comes back out of them.
    # RM442: the Output Terms' own effective dates. 2026-09-08 is the Additional Terms' date, which this
    # string once carried; the version that binds is the one in force when the Output was generated.
    license=(
        "AlphaGenome Output Terms of Use (2025-06-25; 2026-10-09 for Output generated from that date), "
        "under the AlphaGenome Services Additional Terms"
    ),
    license_url="https://deepmind.google.com/science/alphagenome/output-terms",
    # The paper, as on the row above: for a model the credit line the licence requires is its citation.
    attribution=(
        "Avsec et al., Advancing regulatory variant effect prediction with AlphaGenome, "
        "Nature 649(8099):1206-1218, 2026. doi:10.1038/s41586-025-10014-0 "
        "(AlphaGenome, Google DeepMind — https://deepmind.google.com/science/alphagenome)"
    ),
    notice=(
        "Output Terms of Use restriction 3, verbatim: 'By using this information, you agree to "
        "AlphaGenome Output Terms of Use found at "
        "http://deepmind.google.com/science/alphagenome/output-terms'. Output is available for "
        "NON-COMMERCIAL USE ONLY (Output Terms, opening sentence; Additional Terms prohibition 1a), "
        "and unlike the AVI Score there is no Permissive-class carve-out for this scorer. Three "
        "further bars have no axis on this row and are stated here because they bind anyway: a "
        "training bar (Output Terms restriction 2) that depends on when the Output was generated, "
        "under the June 2025 text no training of models for predicting the effects of genetic "
        "variants similar to AlphaGenome, and for Output generated from 2026-10-09 no training of "
        "any machine learning model or related technology, except a model similar to AlphaGenome "
        "whose weights are governed by the AlphaGenome Model Parameters Terms of Use; no use for "
        "HIPAA-regulated health "
        "information (Additional Terms prohibition 2), and an ELIGIBILITY bar on the holder rather "
        "than on the use — the AlphaGenome Assets 'aren't available for any other types of "
        "organization, even if conducting non-commercial work' (prohibition 1a), which no column "
        "here can express. The applicable version of the terms is the one effective on the date the "
        "Output was generated, which is why `dataset` carries that date."
    ),
    share_alike=False,
    commercial_use=False,
    redistribution=True,
)

TERMS_BY_SOURCE: dict[str, SourceTerms] = {
    terms.source: terms
    for terms in (
        IPD_IMGT_HLA_TERMS,
        CLINPGX_TERMS,
        CPIC_TERMS,
        CPIC_DEFINITION_TERMS,
        PHARMVAR_TERMS,
        CLINGEN_TERMS,
        GENCC_TERMS,
        CLINVAR_TERMS,
        CLINVAR_GKM_TERMS,
        _DBSNP_TERMS,
        ENSEMBL_TERMS,
        CADD_TERMS,
        GNOMAD_TERMS,
        GWAS_CATALOG_TERMS,
        PUBMIND_TERMS,
        CIVIC_TERMS,
        CLINGEN_ALLELE_REGISTRY_TERMS,
        MANE_TERMS,
        PGS_TERMS,
        STRCHIVE_TERMS,
        MITOMAP_TERMS,
        ALPHAGENOME_AVI_TERMS,
        ALPHAGENOME_ATLAS_TERMS,
        GTEX_EQTL_TERMS,
        OPENTARGETS_TERMS,
    )
}


#: The terms of each **licensor** a split Ensembl snapshot's group names, keyed by the text before the
#: colon in that group's `licence` (RM437). prepare-annotations writes one sentence per group,
#: "<licensor>: <what it allows> (<url>)", so the licensor is the part a constant can be keyed on and the
#: rest is prose. One constant per licensor, never per group: seven groups share Ensembl's.
SNAPSHOT_GROUP_TERMS_BY_LICENSOR: dict[str, SourceTerms] = {
    "Ensembl data": ENSEMBL_TERMS,
    "CADD": CADD_TERMS,
}


def snapshot_group_terms(group: str, licence: str | None) -> SourceTerms:
    """The terms a split Ensembl snapshot's `group` is taken under, read off the manifest's `licence` (RM437).

    The licensor is the text before the first colon; a licensor in `SNAPSHOT_GROUP_TERMS_BY_LICENSOR`
    answers with its constant. Any other licensor, and a group stating no licence, is **unknown terms**
    (`@no-named-licence`): every axis `None`, so `check_declared_use` skips the group whatever the
    declaration, with a reason that quotes the licence the manifest states.
    """
    licensor = (licence or "").partition(":")[0].strip()
    known = SNAPSHOT_GROUP_TERMS_BY_LICENSOR.get(licensor)
    if known is not None:
        return known
    stated = (
        f"the snapshot's manifest states the licence {licence.strip()!r} for the {group} group, and this "
        f"tier holds no terms for its licensor {licensor!r}."
        if licence and licence.strip()
        else f"the snapshot's manifest states no licence for the {group} group."
    )
    return SourceTerms(source=f"ensembl group {group}", notice=stated)


def resolution_authority(link: str | None) -> str | None:
    """The licensed source a resolution link speaks for, or `None` when there is no external one."""
    return RESOLUTION_AUTHORITY_BY_LINK.get(link or "")


def record_source_terms(
    source_names: Iterable[str],
    layer: str,
    spec_dir: Path,
    *,
    error: type[Exception],
    declared_use: str = "unstated",
    datasets: Mapping[str, str] | None = None,
    license_texts: Mapping[str, str] | None = None,
    source_terms: Mapping[str, SourceTerms] | None = None,
) -> list[SourceRow]:
    """Record the terms of every licensed source a pass consulted, at `layer`.

    **A pass that consults a source must write its `SourceRow`** — the rule `clingen.py` and then
    `pgx_draft.py` each shipped without. The compile gate and `manifest.sources` read `sources.csv` and
    nothing else, so a source that is only *used* is a source the module cannot account for. The three
    machine-fact passes (resolution, frequency, gene metrics) all skipped it, which is why
    `VALID_SOURCE_LAYERS` has reserved members nothing ever wrote.

    **The fact layers cannot taint a module** — `taints_commercial_use` requires the `annotation`
    layer, because a coordinate or an AC/AN is a fact the source *reports* rather than expression it
    *owns*. For those passes what this records is **attribution** — which gnomAD, Ensembl and ClinVar
    all request and none of them enforces — and that is precisely the case the table exists to carry,
    not only prohibitions. `declared_use` defaults to `unstated` for the same reason: no fact-layer
    source here forbids sale, so those passes never have to ask the author for a declaration.

    **But `annotation` callers exist and this said they did not** (RM222). `civic_draft` records at
    `annotation` with an explicit `declared_use`, so the paragraph above — which read *"None of these
    layers can taint"* about all of them — sent a reader to the wrong conclusion about whether a
    drafting pass can taint. It can: that layer is exactly the one the gate reads.

    `datasets` maps a source name to the release its rows came from, for a caller that knows one. A
    drafting pass does; a fact pass usually does not, and an absent entry leaves `dataset` unset rather
    than guessing. It matters because `SourceRow.dataset` is what `--verify-datasets` compares and what
    `withdraw_stale_dataset` withdraws — a row without one puts the module outside the currency check
    altogether, which is where every CIViC-drafted module was.

    `license_texts` is the same shape one axis over, added for the same reason (RM228): a pass that
    read the terms out of the payload can pin `license_sha256` to the same moment as the data, and
    `SourceTerms.row` has always accepted one — this function simply had no way to pass it, so the two
    PGx drafters that *do* extract a licence file had to build their rows by hand and were therefore
    outside every other guarantee this function gives.

    A name with no terms constant is skipped rather than guessed at: `TERMS_BY_SOURCE` is what this tier
    can state, and inventing a row for the rest would be worse than the compiler's honest warning that
    the terms are unrecorded. Existing rows are never clobbered (`merge_sources_file`), so a human's
    hand-written terms survive a re-run. A caller with article-specific terms can supply its own
    name-to-terms mapping for this operation.
    """
    # A local article has its own terms even when its author chose a registered service's name.
    registry = TERMS_BY_SOURCE if source_terms is None else source_terms
    terms = [registry[name] for name in sorted(set(source_names)) if name in registry]
    if not terms:
        return []
    labels = datasets or {}
    texts = license_texts or {}
    return merge_sources_file(
        [
            t.row(
                layer,
                declared_use=declared_use,
                dataset=labels.get(t.source, ""),
                license_text=texts.get(t.source),
            )
            for t in terms
        ],
        spec_dir,
        error=error,
    )


#: The layers a drafting provider writes, and so the only ones a re-draft moves (RM373). Every other layer
#: is a derived table's, labelled by `record_table_sources` from its own rows: its release moving is the
#: source working, which warns and never makes `strict` refuse (`@a-source-recuring-is-not-a-strict-matter`).
DRAFTED_LAYERS: frozenset[str] = frozenset({"annotation"})


def table_release(labels: Iterable[str | None]) -> str | None:
    """The one release every row of a table states, or `None` when that is not one release (RM373).

    `None` for rows naming two releases, for any row naming none, and for no rows at all: one cell
    cannot name two releases, and a row whose release was never recorded may be any release, so the
    table's label is unknown and unknown is withheld (`withdraw_stale_dataset`'s rule, one table over).
    """
    stated = {(label or "").strip() for label in labels}
    if len(stated) != 1:
        return None
    (only,) = stated
    return only or None


def table_datasets[R: _HasSource](
    rows: Iterable[R], *, release: Callable[[R], str | None]
) -> dict[str, list[str | None]]:
    """`source -> the release each row naming it states`, for a derived table whose rows carry `source`.

    What `record_table_sources` reads, from a fact table that records each row's release in a column of
    its own (`dataset` on `frequencies.csv`, `gene_metrics.csv`, `gene_validity.csv` and
    `clinical_assertions.csv`). A row with no `source` names no licensed source and contributes nothing.
    """
    releases: dict[str, list[str | None]] = {}
    for row in rows:
        if row.source:
            releases.setdefault(row.source, []).append(release(row))
    return releases


def _on_commit(merge: Callable[[], list[SourceRow]]) -> Callable[[], None]:
    """Adapt a licence merge to atomic_writer's hook, which consumes no rows."""

    def commit() -> None:
        merge()

    return commit


def record_table_sources(
    releases: Mapping[str, Iterable[str | None]],
    layer: str,
    spec_dir: Path,
    *,
    error: type[Exception],
    answered_every_row: bool = False,
    retained_sources: Collection[str] = (),
    owned_source: str | None = None,
    declared_use: str = "unstated",
    score_licenses: Mapping[str, str | None] | None = None,
    source_terms: Mapping[str, SourceTerms] | None = None,
) -> list[SourceRow]:
    """Record the terms of every source a derived table's rows came from, `dataset` labelled by the table.

    **The one route a derived pass writes its licence rows through (RM373).** `releases` maps each
    source to the release every committed row it answered states (`None` for a row that states none),
    so the label describes the table being committed, never only this run's answers: under
    merge-not-clobber a table answered by two releases is the normal case, and labelling it with the
    run's snapshot would be the false label the 0.8 Ensembl migration probe measured.

    `dataset` is then **stamped** on the `(source, layer)` row, re-labelled or withheld, rather than
    left to `merge_sources_file`, which never clobbers and so never fills a row an earlier run wrote
    blank. That is `stamp_draft_digest`'s precedent and not `withdraw_stale_dataset`'s: a drafted table
    holds rows from releases nobody recorded, so its label can only be kept or withdrawn, while a derived
    table's rows each name their release, so recomputing the label from them is always the honest answer.
    The row is the pass's own (a derived layer is machine-written), so no curator's cell is overwritten.

    A producer sharing a layer supplies only its own releases and names its `owned_source`
    to limit retirement to the same source.
    `retained_sources` names sources cited by rows kept outside the run's answers (RM597).
    Those citations prevent retirement without creating a licence row or changing its label.

    `source_terms` is for a table whose rows each name a work with its own terms (RM609:
    `gwas_catalog:<accession>`, one study each, read off the study record). It reaches
    `record_source_terms` as its registry; such a source is never a key of `TERMS_BY_SOURCE`, so no row
    of it is relabelled or retired here.

    **`answered_every_row` is the caller's declaration that this commit is the pass's whole answer**
    (RM383): an `enrich --rederive`, or a table rewritten whole on every run. Then a row of the pass's own
    — this layer, a source with a terms constant — that no committed row names is a false *this module
    uses this source* (`@write-the-sourcerow`), and it is retired here, inside the table's commit, and
    named in the log. Never as a side effect: a routine merging run passes `False` and retires nothing,
    because merge-not-clobber is its contract and a deletion needs a declaration
    (`@a-publish-may-not-orphan-the-bytes-it-stops-describing`). The default is `False`, so a host's
    existing call keeps its behaviour; every call in this package states it by keyword, which
    `test_a_rederive_retires_an_unused_licence_row.py` walks. Returns the licence table as written, or
    `[]` when nothing was written.
    """
    if score_licenses is not None:
        # check-identifiers owns the release on the shared annotation row. A scoring file
        # supplies per-score terms, never a release label for that other surface.
        if not releases:
            return []
        prior = require_sources_file(spec_dir, error=error)
        by_key = {merge_key(r): r for r in prior}
        floor = PGS_TERMS.row(layer, declared_use=declared_use)
        by_key.setdefault(merge_key(floor), floor)
        for source, text in sorted(score_licenses.items()):
            score = source.removeprefix(PGS_TERMS.source + ":")
            row = pgs_score_terms(score, text).row(layer, declared_use=declared_use, license_text=text)
            key = merge_key(row)
            if old := by_key.get(key):
                # The score record and the file can share an annotation row. Keep a curator's
                # declaration and unrelated metadata, including the release the other pass read.
                changes = row.model_dump(
                    exclude_unset=True, exclude={"source", "layer", "dataset", "fetched_at"}
                )
                if declared_use == "unstated":
                    changes.pop("declared_use")
                if all(getattr(old, name) == value for name, value in changes.items()):
                    continue
                row = old.model_copy(update={**changes, "fetched_at": row.fetched_at})
            by_key[key] = row
        return merge_sources_csv(list(by_key.values()), sources_path(spec_dir, error=error), [])

    labels = {source: table_release(rows) for source, rows in releases.items()}
    recorded = record_source_terms(
        labels,
        layer,
        spec_dir,
        error=error,
        declared_use=declared_use,
        datasets={source: label for source, label in labels.items() if label},
        source_terms=source_terms,
    )

    def owned(row: SourceRow) -> bool:
        # Only the rows this call writes: a source with no terms constant (`manual`) gets no row from
        # it, so a curator's hand-written row for one is never touched, relabelled or retired.
        return (
            row.layer == layer
            and row.source in TERMS_BY_SOURCE
            and (owned_source is None or row.source == owned_source)
        )

    stale = [
        r for r in recorded if owned(r) and r.source in labels and (r.dataset or None) != labels[r.source]
    ]
    # A source the committed table no longer names at all (RM383), under the caller's declaration only.
    # Read from the file when this call recorded nothing: a table naming no licensed source writes no
    # row, and its stale ones are exactly what is left to retire.
    pool = recorded or (require_sources_file(spec_dir, error=error) if answered_every_row else [])
    in_use = labels.keys() | retained_sources
    kept: list[SourceRow] = []
    retired: list[SourceRow] = []
    for row in pool:
        (retired if answered_every_row and owned(row) and row.source not in in_use else kept).append(row)
    if not stale and not retired:
        return recorded
    for row in stale:
        row.dataset = labels[row.source]
    if retired:
        logger.info(
            "Retired %d licence row(s) at the %r layer for a source no committed row names, since this "
            "run answered every row (RM383): %s.",
            len(retired),
            layer,
            ", ".join(f"{r.source},{r.layer}" for r in retired),
        )
    write_sources_csv(kept, sources_path(spec_dir, error=error))
    return kept


def check_declared_use(terms: SourceTerms, declared_use: str) -> str | None:
    """Decide whether a fetch may proceed. Returns a skip reason, or raises, or returns None to go.

    Three outcomes rather than two, and the middle one is the point:

    * **raise** — the source forbids sale and the caller declared `commercial`. A direct
      contradiction; refuse in both modes rather than take the data.
    * **skip (a reason string)** — either the caller declared nothing (`unstated`) and the source
      forbids sale, or the source's terms are *unknown*. Conservative by default: the tool must not
      assert a purpose on the user's behalf, and "we could not establish the terms" is not permission.
      Mirrors `--offline` making a pass a no-op with a warning rather than a failure.
    * **None** — proceed.
    """
    # Through the shared checker, so a `-`/`_` slip is canonicalized here exactly as it is in the cell
    # this gate later reads: a caller passing `non-commercial` must not get a different verdict from
    # the same string written into the file.
    declared_use = check_vocab(declared_use, VALID_DECLARED_USE, "declared_use") or declared_use
    if terms.commercial_use is None:
        # RM289, from S99: the sentence used to stop at "could not be established", which read as a
        # constant nobody had filled in yet. Every source held at `None` here is a probed absence
        # whose reading is recorded in `notice`, so the skip quotes that reading and its URL rather
        # than leaving the reader to hunt for missing configuration. The leading phrase is pinned.
        established = terms.notice or "this tier records no reading of the source's terms."
        where = f" ({terms.license_url})" if terms.license_url else ""
        return (
            f"{terms.source}: terms could not be established, so the data is not used, and no declared "
            f"use changes that: there are no stated terms to judge a declaration against. What is "
            f"established: {established}{where} Unknown is not a finding that it is forbidden — it is "
            f"the absence of a finding either way."
        )
    if terms.commercial_use is True:
        return None
    if declared_use == "commercial":
        raise LicenseRefusal(
            f"{terms.source} is {terms.license} and its terms forbid offering the data for sale "
            f"({terms.license_url}). A commercial declaration cannot be reconciled with that, so "
            f"nothing was fetched. Use --use non-commercial if that describes your use."
        )
    if declared_use == "non_commercial":
        return None
    return (
        f"{terms.source} forbids sale and no use was declared, so it was skipped. Re-run with "
        f"--use non-commercial to record a declaration ({terms.license_url})."
    )


def effective_declared_use(
    spec_dir: Path,
    terms: SourceTerms,
    declared_use: str,
    layer: str = "annotation",
    *,
    preferred_layer: str | None = None,
) -> tuple[str, str | None]:
    """The declaration a gate should judge, and where it came from (S105, RM252).

    The caller's flag when it states one. Otherwise the module's **own recorded declaration** for this
    source at this layer — the row an earlier run wrote into the licence table, which is the same
    author, the same module, and the very file the compile gate keys on. `pgx` on a module drafted
    with `--use non-commercial` was saying *"no use was declared"* about CPIC while the declaration sat
    in the file it had just read, and asking the author to assert the same position a second time —
    which is the fabrication risk the draft's own message warns about, arriving at check time.

    With `preferred_layer`, look there first and fall back to `layer` only if no use was stated
    there. Both Atlas passes prefer the row expression writes over a hand-written annotation.

    Three things this is not. It is not a default: with nothing recorded the answer is still
    `unstated`, and the tool asserts no purpose (`@declared-use-third-axis`). It is not per module: a
    declaration for CPIC says nothing about PharmVar, so a leg with no row still asks. And it is not a
    reading of the *flag's* meaning, which is unchanged — an explicit `--use` outranks the file, in
    both directions, and `commercial` against a forbidding source still refuses.

    Returns `(declaration, origin)`: `origin` is `None` when the flag decided, else the licence file's
    name, for the sentence that tells the author where the declaration was read from.
    """
    stated = check_vocab(declared_use, VALID_DECLARED_USE, "declared_use") or declared_use
    if stated != "unstated":
        return stated, None
    rows = read_sources_file(spec_dir)
    layers = (layer,) if preferred_layer is None else (preferred_layer, layer)
    for candidate in layers:
        for row in rows:
            recorded = row.declared_use or "unstated"
            if row.source != terms.source or row.layer != candidate or recorded == "unstated":
                continue
            try:
                origin = sidecar_write_path(spec_dir, SOURCES_CSV).name
            except SidecarCollision:  # pragma: no cover - read_sources_file already returned [] here
                origin = SOURCES_CSV
            return recorded, origin
    return "unstated", None


#: The `sources.csv` column order, **derived from the model** rather than hand-kept.
#:
#: It was a literal list, and it silently omitted `redistribution` — so every `sources.csv` this
#: workspace has ever written recorded that axis as *unknown* while the terms constants right above
#: state it as `True`, and `merge_sources_file` dropped the column again on every merge. RM27 is a gate
#: designed to read a column that never reached a single file. `SourceRow` has no compiler-stamped
#: fields (it is not an `AuthoredModel`), so every declared field is a column an author or a pass may
#: fill, and declaration order is the order this list already used — deriving it makes a future column
#: unloseable instead of merely present in the model.
SOURCES_FIELDNAMES = list(SourceRow.model_fields)


def _cell(value: object) -> str:
    """Render one `SourceRow` value to a CSV cell, tri-state intact.

    `None` → empty and `False` → `"false"` must stay distinguishable: the whole permission model
    turns on unknown not collapsing into forbidden, and an empty cell reloads as `None`.
    """
    if value is None:
        return ""
    if value is True:
        return "true"
    if value is False:
        return "false"
    return str(value)


def write_sources_csv(rows: list[SourceRow], path: Path) -> None:
    """Write `sources.csv` in a fixed column order (normalized, like every reverse writer).

    A merge that adds no row to a module with no licence table writes none (RM370): the same predicate
    as every data table's, so a pass that recorded nothing leaves no header-only `sources.csv` either.
    """
    if nothing_to_write(path, rows):
        return
    with atomic_writer(Path(path), newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=SOURCES_FIELDNAMES)
        writer.writeheader()
        for row in rows:
            dumped = row.model_dump()
            writer.writerow({name: _cell(dumped.get(name)) for name in SOURCES_FIELDNAMES})


def merge_sources_csv(rows: list[SourceRow], path: Path, existing: list[SourceRow]) -> list[SourceRow]:
    """Merge emitted rows into whatever is already recorded, never clobbering (as `enrich()` does).

    Sorted by (source, layer) so the emitted order is deterministic (Principle 7).
    """
    # Keyed through the keying layer (RM543): a hand-written `gnomAD` row and the pass's `gnomad` are one source.
    merged: dict[RowKey, SourceRow] = {merge_key(r): r for r in existing}
    for row in rows:
        merged.setdefault(merge_key(row), row)
    out = sorted(merged.values(), key=lambda r: (r.source, r.layer))
    write_sources_csv(out, path)
    return out


def sidecar_path(spec_dir: Path, name: str, *, error: type[Exception]) -> Path:
    """Where a machine-written sidecar lives for this module — the copy it has, else a fresh one.

    The enricher's single entry point into `just_dna_format.layout`, so a pass never joins a filename
    onto a spec directory itself. That matters twice over: the licence table has two accepted
    spellings (RM51), and any of them may sit under `derived/` (RM49). A pass keeping its own literal
    would read the split copy and write the flat one, leaving the module with two — which is the
    collision, arrived at by following the documented workflow rather than by misuse.

    `SidecarCollision` is re-raised as the caller's own error, so a pass still fails as itself rather
    than as a schema-tier `ValueError` nobody up the stack is catching.
    """
    try:
        return sidecar_write_path(spec_dir, name)
    except SidecarCollision as exc:
        raise error(str(exc)) from exc


def sources_path(spec_dir: Path, *, error: type[Exception]) -> Path:
    """Where this module's licence table lives — the file it already has, else the current spelling.

    Nine passes used to write `spec_dir / "sources.csv"` by hand; they all come through here now.
    """
    return sidecar_path(spec_dir, SOURCES_CSV, error=error)


def require_sources_file(spec_dir: Path, *, error: type[Exception]) -> list[SourceRow]:
    """The module's licence table as it stands, `[]` when it has none — refusing one that does not load.

    The read half of `merge_sources_file`, published on its own so a pass can run it **before** the
    fetch it is about to pay for (S98, RM231): a scaffold's placeholder row used to be found only at
    the merge, after a 47-minute query and after the data table was already on disk. Same refusal,
    same error type, moved to where it costs a second. The gentle counterpart for a *reader* is
    `read_sources_file` below, which withholds instead of refusing.
    """
    path = sources_path(spec_dir, error=error)
    if not path.exists():
        return []
    parsed, errors, _ = load_csv_rows(path, SourceRow, path.name)
    if errors:
        raise error(f"existing {path.name} is invalid: {errors[0]}")
    return parsed


def merge_sources_file(rows: list[SourceRow], spec_dir: Path, *, error: type[Exception]) -> list[SourceRow]:
    """Read the module's licence table if it is there, merge `rows` in, and write it back.

    The read-merge-write every terms-emitting pass performs, in one place: a pass that consulted a
    source has to record it, and each of them was otherwise growing its own copy of these nine lines.
    An unparseable existing file raises rather than being overwritten — merging into a table that did
    not load would silently drop the rows already recorded. `error` is the caller's own exception
    type, so a failure still surfaces as that pass's error rather than as a licensing one.

    Takes the **spec directory**, not a path: resolving the filename here is what stops a caller
    naming a spelling the module does not use.
    """
    return merge_sources_csv(
        rows, sources_path(spec_dir, error=error), require_sources_file(spec_dir, error=error)
    )


def withdraw_stale_dataset(
    spec_dir: Path, source: str, layer: str, dataset: str | None, *, error: type[Exception]
) -> str | None:
    """Blank a recorded `dataset` that this run's rows did not come from. Returns what it withdrew.

    The one place anything overwrites a cell `merge_sources_file` would have kept, and it is narrow on
    purpose: `merge_sources_csv` is never-clobber so a curator's hand-written **terms** survive a
    re-run, which is right, and `dataset` inherited that protection at the moment RM4 made it
    load-bearing. A module drafted from one release and then widened from a newer one kept the older
    label — a licence row asserting a release half its rows did not come from, in the column a
    published `manifest.sources` carries and the clinical cross-check keys on.

    It only ever **withdraws**, never re-labels, because the honest value for a module carrying rows
    from two releases is not the newer label either — one column cannot name two releases, so the
    answer is unknown and unknown is withheld (the house rule). That is also the safe direction for
    everything downstream: an empty `dataset` skips nothing, so the cross-check simply runs.

    `None` when there was nothing to withdraw — no row, or a row already naming this run's release.
    The caller decides whether its rows even changed the module's provenance; a re-draft that added
    nothing must not reach this at all.
    """
    path = sources_path(spec_dir, error=error)
    if not path.exists():
        return None
    rows, errors, _ = load_csv_rows(path, SourceRow, path.name)
    if errors:
        raise error(f"existing {path.name} is invalid: {errors[0]}")
    recorded = next((r for r in rows if r.source == source and r.layer == layer), None)
    if recorded is None or (recorded.dataset or None) == (dataset or None):
        return None
    withdrawn = recorded.dataset
    recorded.dataset = None
    write_sources_csv(rows, path)
    return withdrawn


def read_sources_file(spec_dir: Path) -> list[SourceRow]:
    """The module's licence rows as recorded, or `[]` when there are none that can be read.

    The gentle counterpart to the strict load inside `merge_sources_file`, for a *reader* whose only
    power is to let a check be skipped — `clinical.tautology_reason`, which asks whether the licence
    row says these annotation rows were drafted from the snapshot the check is about to read (RM4).

    Gentle deliberately, and in the same direction the rest of this codebase withholds: a table that
    could not be read has established nothing, so `[]` leaves every check running. A pass that
    *writes* must still fail loudly on an unreadable table — merging into one that did not load would
    drop rows already recorded — and `merge_sources_file` does.
    """
    rows = load_sources_file(spec_dir)
    if rows is None:
        logger.warning("This module's licence table could not be read; treating it as unrecorded.")
        return []
    return rows


def load_sources_file(spec_dir: Path) -> list[SourceRow] | None:
    """The module's licence rows, **three-valued**: `[]` when it has none, `None` when unreadable.

    The core `read_sources_file` folds to `[]`, published for the reader for whom the fold is the false
    half: RM292's witness resolution, where `[]` means *nothing was drafted from any source* and an
    unreadable table has established no such thing. Logs why it could not read, and nothing else.
    """
    try:
        path = sidecar_write_path(spec_dir, SOURCES_CSV)
    except SidecarCollision as exc:
        logger.warning("Cannot read this module's licence table: %s", exc)
        return None
    if not path.exists():
        return []
    rows, errors, _ = load_csv_rows(path, SourceRow, path.name)
    if errors:
        logger.warning("%s is invalid: %s", path.name, errors[0])
        return None
    return rows


def overlaid_input_rows[T: BaseModel](
    spec_dir: Path, table: str, rows: list[T], *, error: type[Exception]
) -> list[T]:
    """A derived table as the module **asserts** it, for a pass reading it as an INPUT (RM136).

    The compiler applies `overrides.csv` before any check reads a row, which is the whole point: a
    check must report on what the module asserts. The enricher did not — its passes re-read the raw
    derived file — so an author who corrected a `resolution.csv` cell through the overlay went on being
    told the same finding by the tier that writes it, on every run, forever, with nothing saying their
    correction had been recorded and honoured one tier over.

    **This is not a second implementation of the overlay, and the distinction is the entry's own.**
    RM136 refuses "teaching every enricher pass to apply the overlay" on the grounds that a second
    `apply_overrides` would drift on the normalization seam. This calls *the* `apply_overrides`, the
    one the compiler calls, through the one loader — so there is nothing to drift from.

    **INPUT reads only, and merge baselines must never come through here.** A pass that reads its own
    output file to merge against it writes that file back; feeding it post-overlay rows would bake the
    correction into the derived table, and the enricher would be writing *through* the overlay — the
    author's answer restated as the tier's, which is RM83's standing refusal. The rule is the one the
    sidecar rules already state from the other side: read the file you write, and write what you read.

    Errors from the overlay are raised as the caller's own exception rather than swallowed: an overlay
    that does not apply is a broken module, and a pass that quietly used the raw rows instead would be
    the silent-success shape this workspace keeps closing.
    """
    overrides, overlay_errors, _ = load_overlay(Path(spec_dir))
    if overlay_errors:
        raise error(f"overrides.csv is invalid: {overlay_errors[0]}")
    if not overrides or table not in VALID_OVERRIDE_TABLES:
        return rows
    applied, apply_errors, _ = apply_overrides(table, rows, overrides)
    if apply_errors:
        raise error(f"overrides.csv could not be applied to {table}: {apply_errors[0]}")
    model = type(rows[0]) if rows else None
    if model is None:
        if applied:
            raise TypeError(f"{table} gained rows without an input model")
        return rows
    checked: list[T] = []
    for row in applied:
        if not isinstance(row, model):
            raise TypeError(f"{table} expected {model.__name__}, found {type(row).__name__}")
        checked.append(row)
    return checked


def overlay_answers(spec_dir: Path, table: str) -> set[tuple[str, str]]:
    """The `(subject, field)` pairs this module's overlay has already answered for `table` (RM136).

    **Per field, and that is the decision.** A finding is answered when the overlay `update`s the very
    cell the finding is about — so correcting a coordinate silences the coordinate check and leaves an
    unrelated `clin_sig` finding standing. Per *row* was the cheaper rule and was refused: an author
    correcting one cell would silence findings they never looked at, which is the silent-suppress hole
    the overlay's own design calls its worst case.

    Only `update` counts. An `insert` supplies a row the source had no answer for, so there was no
    finding to answer; a `suppress` removes the row, and RM131 already reports that removal in its own
    right. Returns an empty set when the module has no overlay, which is every module today — a check
    that consults this must therefore behave exactly as before on one.

    Read-only. Nothing here writes, and a malformed overlay is the caller's problem to raise on
    through `overlaid_input_rows`; this answers `set()` rather than guessing.
    """
    overrides, overlay_errors, _ = load_overlay(Path(spec_dir))
    if overlay_errors:
        return set()
    # The subject in its key form (RM543): an overlay's `RS123` answers the row stored `rs123`.
    return {
        (overlay_key(table, "subject", row.subject), row.field or "")
        for row in overrides
        if row.table == table and row.operation == "update" and row.field
    }


def overlay_answered_subjects(spec_dir: Path, table: str) -> list[tuple[str, str]]:
    """The `(subject, member)` pairs this module's overlay answers for `table` (RM151).

    **Every operation and every field, and that is the rule rather than an omission.** What this
    feeds is the staleness question — has the value a recorded judgement was written *about* moved
    since? — and the judgement is the `reason`, which the model makes mandatory on every overlay row
    whatever it does. An author who suppresses a contested subject has reasoned about the same
    values as one who updates its call, so a per-field rule would have to name a field the reason
    does not live in.

    **It is deliberately not `overlay_answers`, whose per-field rule is the right one for the
    opposite direction.** That one decides whether a finding may be *silenced*, so it insists the
    overlay touched the very cell the finding is about — anything looser would silence findings the
    author never looked at, the overlay design's own worst case. This one *raises* a finding, and a
    finding raised too widely costs a reader one line rather than hiding one.

    An empty `member` is group-scoped and is returned as `""`; the caller decides what a group means
    for its table, because only it knows the members. Ordered by first appearance in the overlay,
    deduplicated, so a caller's message is deterministic.

    Read-only, and empty for a module whose overlay does not parse — a malformed overlay is raised on
    by `overlaid_input_rows`, and answering `[]` here rather than guessing keeps one loader owning
    that diagnosis.
    """
    overrides, overlay_errors, _ = load_overlay(Path(spec_dir))
    if overlay_errors:
        return []
    seen: list[tuple[str, str]] = []
    for row in overrides:
        if row.table != table:
            continue
        # In the target's key form (RM543), so a caller compares like with like.
        pair = (overlay_key(table, "subject", row.subject), overlay_key(table, "member", row.member))
        if pair not in seen:
            seen.append(pair)
    return seen
