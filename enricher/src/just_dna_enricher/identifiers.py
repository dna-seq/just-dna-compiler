"""Identifier currency — are the labels a module keys on still the ones its registries serve?

Four registries, one shape: ask whether an authored identifier is current, and report what the
registry says instead. **Nothing here repairs anything**, and for rsIDs that is not a stylistic
preference but a hard requirement — see `check_rsids`.

The fourth is the PGS Catalog (RM163), and it arrived last for a reason worth keeping: `pgs_id` is the
column `PgsRow` is *keyed* on, so it was the one authored identifier in the format that no pass ever
put to its registry. Its client and its source-shape knowledge live in `pgs.py`; the statuses, the
comparison and the two attestations are here, beside the other three.

This is the generalization of COMPILER.md's *"is the source stale?"* blind spot from datasets to
identifiers. The compiler cannot see the world move; a dbSNP merge, an EFO term retirement and an HGNC
symbol rename all leave a module perfectly well-formed and quietly out of date.

**dbSNP: three states, and one of them means two opposite things.** Probed rather than assumed:

| State | `esummary db=snp` |
|---|---|
| live | `snp_id` == requested, `merged_sort='0'` |
| merged | `snp_id` != requested, `merged_sort='1'` |
| absent | `{'uid': …, 'error': 'cannot get document summary'}` |

The `absent` response for `rs11273140` — an rsID *withdrawn* after a clustering error — is
**byte-identical** to the one for `rs2000000000`, which was never assigned. For an author these mean
opposite things (fix the typo, versus the variant itself was retracted and the annotation resting on
it may be worthless), and no live endpoint separates them: `esearch` has no withdrawn filter, and
`latest_release/misc/rs_unsupported_b157.txt` looks like a withdrawn registry but is a one-off
build-157 ClinVar-parsing incident list that does not contain `rs11273140`. So the message names both
readings and asserts neither. Guessing "typo" would send an author to fix the wrong thing.

**NCBI is the oracle, not Ensembl.** Ensembl REST resolves *some* merges (`rs77121243` → `rs334`) and
returns HTTP 400 on others (`rs3216883`, which dbSNP correctly reports as merged into `rs3051860`), so
Ensembl alone would misclassify a merged rsID as unresolvable.
"""

import logging
import re
from collections import defaultdict
from collections.abc import Callable, Collection, Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path

import httpx
from just_dna_compiler.compiler import load_csv_rows, load_spec_variants
from just_dna_compiler.draft import DRAFTABLE
from just_dna_compiler.resolution import retracted_but_placed
from just_dna_format.base import DEFAULT_GENOME_BUILD, AuthoredModel
from just_dna_format.findings import CodedWarning
from just_dna_format.layout import SidecarCollision, resolve_sidecar
from just_dna_format.manifest import VerificationRecord
from just_dna_format.normalize import now_utc_iso
from just_dna_format.pgs import PGS_ID_PATTERN
from just_dna_format.resolution import ResolutionRow
from just_dna_format.sources import SourceRow
from just_dna_format.spec import VariantRow
from just_dna_format.spelling import gene_key
from just_dna_format.vocab import MULTI_SEP
from just_dna_format.vrs import normalize_chrom, refget_accession
from pydantic import BaseModel
from pydantic.config import JsonDict, JsonValue
from tenacity import (
    retry,
    retry_if_exception_type,
)

from just_dna_enricher._source_loci import _source_loci
from just_dna_enricher.dbsnp_history import (
    _MERGED_UNSUPPORTED_REASON,
    UNSUPPORTED_REASON,
    HistoryAnswers,
    HistoryRecords,
    _lane_verdict,
    _place,
    currency_history,
    place_unsupported,
)
from just_dna_enricher.eutils import EutilsClient, EutilsError, SummaryAnswers, _read_summary, is_missing
from just_dna_enricher.licensing import (
    PGS_TERMS,
    merge_sources_file,
    overlaid_input_rows,
    pgs_score_terms,
    withdraw_stale_dataset,
)
from just_dna_enricher.net import (
    UNREACHABLE,
    EndpointRetired,
    PacingGate,
    UnexpectedJsonShape,
    _jittered_backoff,
    _json_array,
    _json_bool,
    _json_number,
    _json_object,
    _json_text,
    _log_give_up,
    _log_retry,
    attempt_floor,
    could_not_ask_reason,
    dedupe,
    raise_if_retired,
)
from just_dna_enricher.pass_species import require_species
from just_dna_enricher.pgs import (
    PGS_SOURCE,
    CatalogRelease,
    PgsCatalogClient,
    PgsCatalogUnavailable,
    ancestry_agrees,
    cohort_agrees,
    dataset_label,
    score_ancestries,
    score_cohort_names,
)
from just_dna_enricher.placement import _dbsnp_placements
from just_dna_enricher.sequences import ResolvedLocus
from just_dna_enricher.verdict import Verdict
from just_dna_enricher.verification import examples, ran, skipped

logger = logging.getLogger(__name__)

DEFAULT_OLS4_BASE = "https://www.ebi.ac.uk/ols4/api"
DEFAULT_HGNC_BASE = "https://rest.genenames.org"

# CURIE prefix → (OLS4 ontology id, the FULL IRI prefix its terms sit under, local id appended).
#
# The IRI prefix is stored whole rather than assembled from the CURIE prefix, because those two are
# not the same string in general — Orphanet is the counter-example that forced this: `ORPHA:558` is a
# term at `…/ORDO/Orphanet_558`, so composing `stem + PREFIX + "_" + local` would have queried
# `…/ORDO/ORPHA_558`. That yields HTTP 200 with zero terms, which is indistinguishable from "this id
# does not exist" — the failure would have looked like a finding about the module rather than a bug
# here. EFO mints its own namespace, the OBO ontologies share a PURL, Orphanet has its own.
_ONTOLOGY_IRI: dict[str, tuple[str, str]] = {
    "EFO": ("efo", "http://www.ebi.ac.uk/efo/EFO_"),
    "MONDO": ("mondo", "http://purl.obolibrary.org/obo/MONDO_"),
    "HP": ("hp", "http://purl.obolibrary.org/obo/HP_"),
    "OBA": ("oba", "http://purl.obolibrary.org/obo/OBA_"),
    # Both spellings are in real use for Orphanet; neither matches the IRI's own `Orphanet_`.
    "ORPHA": ("ordo", "http://www.orpha.net/ORDO/Orphanet_"),
    "ORPHANET": ("ordo", "http://www.orpha.net/ORDO/Orphanet_"),
}
_CURIE = re.compile(r"^([A-Za-z]+)[:_](\w+)$")


class IdentifierCheckError(RuntimeError):
    """A currency lookup failed outright (transport or an unusable response)."""


class IdentifierUnavailable(IdentifierCheckError):
    """A source this pass asks was not reachable, so the question could not be put (RM101).

    A subclass rather than a second exception, for `AcmgListUnavailable`'s reason: every existing
    `except IdentifierCheckError` still catches it, and the two histories this module can fail with
    stop being one type. Only this one means a source was *asked*; an invalid local `variants.csv` is
    the plain parent, and a caller separating them had to read `__cause__` to do it.

    It carries no `skip` member, unlike `AcmgListUnavailable`, and the reason is not that nothing
    attests — `check-identifiers` does, and getting this wrong once is how the first draft of this
    class shipped a false docstring. The difference is *where the member is decided*. `acmg` raises
    from several places that mean different skips, so the raiser is the only thing that knows which;
    here every raise means the same one, and `unreachable_records()` already owns it for all three
    checks at once. Putting it on the exception would be a second place to keep the same fact.
    """


class IdentifierRetired(IdentifierUnavailable, EndpointRetired):
    """OLS4 or HGNC answered HTTP 410: it retired the endpoint asked (RM354).

    A fact about the source, not an outage, and not retried; an `IdentifierUnavailable` so every
    existing handler still catches it. A 404 keeps its meaning here — the source answering *absent*.
    """


# ── findings ────────────────────────────────────────────────────────────────────────────────────


@dataclass
class RsidStatus:
    """What dbSNP currently says about one authored rsID."""

    rsid: str
    state: str  # live | merged | absent | withdrawn
    current: str | None = None  # the surviving rsID, when merged

    source_release: str | None = None
    warning: CodedWarning | None = None
    history_targets: tuple[str, ...] = ()
    #: True for a returned record, False for an outage or withheld UID, None without a live batch. True
    #: includes an answer the answer store replayed under the build eutils reported this run. The run's
    #: usage counts stored and live answers per source and release. See replayed for this id (RM633).
    live_asked: bool | None = None
    #: True if the answer store supplied this id, False if esummary.fcgi did, None without a
    #: completed live batch or when the client cannot say. Reusing the placement witness's
    #: record keeps its original source, including an unknown one.
    replayed: bool | None = None

    @property
    def is_current(self) -> bool:
        return self.state == "live"

    @property
    def is_fatal(self) -> bool:
        """Whether this refuses in **both** modes rather than only under `strict`.

        Only `withdrawn` without a placement does. A merged rsID still resolves to the right locus (the module is dated,
        not wrong) and an absent one may be a typo, a very new id, or API lag — all leave the
        annotation itself intact. A withdrawn one is dbSNP repudiating the variant, so the annotation
        may be describing nothing.

        The live check reports an unserved id as absent. A curator can establish a retraction,
        and the history lane establishes unsupported membership even when live esummary serves the id.
        Both offline placement and the online check can record that withdrawal for the compile gate.
        """
        return self.state == "withdrawn" and self.warning is None

    def __str__(self) -> str:
        if self.state == "withdrawn" and self.warning is not None:
            return self.warning
        if self.source_release is not None and self.state == "withdrawn":
            reason = _MERGED_UNSUPPORTED_REASON if self.current else UNSUPPORTED_REASON
            return f"{self.rsid}: {reason} ({self.source_release})"
        if self.source_release is not None and self.state == "merged":
            return (
                f"{self.rsid} is merged in dbSNP history ({self.source_release}), "
                f"with {len(self.history_targets)} final target(s): {examples(list(self.history_targets))}"
            )
        if self.state == "merged":
            return (
                f"{self.rsid} has been merged into {self.current} — the locus is unchanged, so the "
                f"module is dated rather than wrong. Reported, never rewritten: `weights.parquet` "
                f"carries the rsID as identity, so updating it here would migrate the module's "
                f"`variant_key` by network lookup and break the round-trip fixed point. Fix it with "
                f"an authored edit, or author the coordinate instead (a VRS allele id cannot drift)."
            )
        if self.state == "absent":
            return (
                f"dbSNP has no record of {self.rsid} — it was either never assigned (a typo in the "
                f"identifier) or has been withdrawn (the variant itself was retracted, and the "
                f"annotation resting on it may be worthless). These are indistinguishable through the "
                f"API, so this message asserts neither; check the identifier against the source you "
                f"took it from."
            )
        if self.state == "withdrawn":
            return (
                f"{self.rsid} has been WITHDRAWN from dbSNP — the variant itself was retracted, so the "
                f"annotation resting on it may be describing nothing. Unlike a merged or absent rsid "
                f"this refuses in both modes: re-key the row onto a coordinate, or remove it."
            )
        return f"{self.rsid} is current in dbSNP"


@dataclass
class TraitStatus:
    """What the ontology currently says about one authored trait id."""

    curie: str
    state: str  # current | obsolete | absent | unchecked
    label: str | None = None
    replaced_by: str | None = None
    #: The obsolete record's OBO `consider` terms as CURIEs, in the record's order (RM558): candidates
    #: to review, several allowed, never a successor, so never folded into `replaced_by`. Empty when the
    #: record names none, or the term is not obsolete. `__str__` names them, so a record that points the
    #: way out stops reading like one that names nothing.
    consider: list[str] = field(default_factory=list)

    def __str__(self) -> str:
        if self.state == "obsolete":
            if self.replaced_by:
                replacement = f", replaced by {self.replaced_by}"
            elif self.consider:
                replacement = (
                    f" with no replacement recorded; the record suggests considering "
                    f"{', '.join(self.consider)} (a candidate to review, not a successor)"
                )
            else:
                replacement = " with no replacement recorded"
            return f"{self.curie} ({self.label!r}) is obsolete{replacement}"
        if self.state == "absent":
            return (
                f"{self.curie} is not a term in its ontology — check the prefix and the numeric id "
                f"(a wrong prefix and a wrong id look identical from here)"
            )
        if self.state == "unchecked":
            return f"{self.curie} uses a prefix this check does not know how to resolve"
        return f"{self.curie} is current"


@dataclass
class GeneStatus:
    """What HGNC currently says about one authored gene symbol."""

    symbol: str
    state: str  # approved | retired | unknown
    current: str | None = None
    hgnc_id: str | None = None
    #: HGNC's cytogenetic band, e.g. `16q12.2`, `Xp22.33`, `mitochondria`. Kept verbatim; the
    #: chromosome is derived from it rather than stored, so there is one place the parse can be wrong.
    location: str | None = None

    @property
    def chromosome(self) -> str | None:
        """The contig the band names, or `None` when HGNC gave none or it cannot be read.

        Band syntax is `<chrom><arm><band>`, so the contig is everything before the first `p`/`q` —
        except `mitochondria`, which HGNC spells out and this codebase calls `MT`. Alternate-reference
        loci (`19q13.42 alternate reference locus`) keep their leading band, so the split still works.
        `None` for anything unparsed, because a guess here becomes a false accusation about a row."""
        if not self.location:
            return None
        raw = self.location.strip()
        if raw.lower().startswith("mitochondri"):
            return "MT"
        head = re.split(r"[pq]", raw, maxsplit=1)[0].strip()
        return head if re.fullmatch(r"(?:[1-9]|1[0-9]|2[0-2]|X|Y)", head) else None

    def __str__(self) -> str:
        if self.state == "retired":
            return (
                f"{self.symbol} is a previous symbol; HGNC's approved symbol is {self.current} "
                f"({self.hgnc_id}). Sources keyed on the current symbol — gnomAD constraint among "
                f"them — will not match the authored one."
            )
        if self.state == "unknown":
            return (
                f"{self.symbol} is neither an approved nor a previous HGNC symbol — a typo, or a "
                f"locus/cluster name that HGNC does not carry"
            )
        return f"{self.symbol} is the approved HGNC symbol"


@dataclass
class GeneLocusConflict:
    """An authored `gene` whose HGNC chromosome is not the chromosome the row's variant sits on.

    The relationship is false while both halves are individually true — the rsID resolves, the symbol
    is approved — which is why nothing caught it before (S24). It is the signature of a generated
    citation: a real gene name beside an invented rs number, which resolves anyway because dbSNP is
    dense enough that almost any seven-digit number hits something. Four of one reporter's seven rows
    were this, each pairing a real symbol with a variant on another chromosome.

    **The check cannot see which half is false, so the message names both** (RM426, S141). The other
    half is as real: a summary naming `MTHFR A66G (rs1801394)` paired a real rsID, in *MTRR*, with the
    neighbouring pathway's gene. A message guessing "invented rsID" sends a reader looking for an rsID
    that does not exist, so it names both readings and the lookup that tells them apart.
    """

    gene: str
    gene_chrom: str
    variant_key: str
    variant_chrom: str

    def __str__(self) -> str:
        return (
            f"{self.variant_key} is on chromosome {self.variant_chrom}, but HGNC puts {self.gene} on "
            f"chromosome {self.gene_chrom} — the row pairs a gene with a variant that is not in it. "
            f"Either half may be the wrong one: a real symbol beside an invented variant, or a real "
            f"variant paired with the wrong gene, and a machine-written summary produces both. Look up "
            f"which gene {self.variant_key} sits in, then check the row against the source you took "
            f"it from."
        )


@dataclass
class PgsStatus:
    """What the PGS Catalog currently says about one authored `pgs_id` (RM163).

    Three states, and the first of them is settled **before** any request goes out. The REST surface
    answers HTTP 200 with an empty body for a never-assigned accession and for a malformed one alike,
    so the service itself cannot separate them — but the format's own grammar can, and asking the
    Catalog about a string that is not an accession would spend a request to learn nothing.
    """

    pgs_id: str
    state: str  # known | unrecognised | malformed
    #: What the Catalog holds, when it holds something. Carried because `@existence-not-identity`: a
    #: lookup answering "does this exist" has to say *what* it found, and a PGS accession is exactly
    #: the shape of identifier where a wrong-but-real id resolves to somebody else's score.
    name: str | None = None
    date_release: str | None = None
    trait_efo_ids: tuple[str, ...] = ()
    variants_number: int | None = None
    #: The score's own `license` string as the record states it. The terms are per score and not
    #: per Catalog, and this is what `pgs_score_terms` classifies and `license_sha256` hashes.
    license: str | None = None

    @property
    def is_current(self) -> bool:
        return self.state == "known"

    def __str__(self) -> str:
        if self.state == "malformed":
            return (
                f"{self.pgs_id} is not a well-formed PGS Catalog accession (PGS followed by digits), "
                f"so the Catalog was not asked about it. Fix the spelling: the REST surface answers "
                f"200 with an empty body for a malformed id exactly as it does for a never-assigned "
                f"one, so asking would have established nothing about it either way."
            )
        if self.state == "unrecognised":
            return (
                f"The PGS Catalog holds no score under {self.pgs_id}. The accession range is only "
                f"sparsely assigned — most well-formed ids inside it were never issued — so the "
                f"likely reading is a mistyped or invented accession; check it against the "
                f"publication you took it from. A withdrawal is the rarer reading and the Catalog "
                f"publishes no supersession field, so nothing here can tell the two apart. The "
                f"verdict is read off the empty body: this service answers 200 whatever it holds."
            )
        traits = ", ".join(self.trait_efo_ids) or "no trait recorded"
        variants = "an unstated number of" if self.variants_number is None else self.variants_number
        return (
            f"{self.pgs_id} is a current PGS Catalog score: {self.name or 'unnamed'}, released "
            f"{self.date_release or 'on an unstated date'}, {variants} variants, {traits}"
        )


@dataclass
class PgsDrift:
    """An authored cell beside a `pgs_id` that the score's own Catalog record contradicts (RM163).

    Reported, never repaired (`@enrichment-is-validation`): which of the two is right is not something
    this tier can know, and both `training_ancestry` and `training_cohort` are authored judgements a
    curator may have made deliberately against the Catalog's own summary.
    """

    pgs_id: str
    field_name: str  # training_ancestry | training_cohort
    authored: str
    published: str

    def __str__(self) -> str:
        return (
            f"{self.pgs_id}: authored {self.field_name}={self.authored!r}, but the Catalog's record "
            f"for that score says {self.published}. Reported, never rewritten — edit the cell if the "
            f"Catalog is right, and leave it if your curation is deliberate."
        )


@dataclass
class PgsComparison:
    """What the two-field drift check compared, what it withheld, and why — the denominator (RM163).

    `withheld` is the point of the type, and it is the `@dont-discard-computed` rule: a cell this
    check looked at and could not settle is neither a finding nor a clean comparison, and folding it
    into either would publish a coverage figure larger or smaller than the question that was put.
    """

    drift: list[PgsDrift] = field(default_factory=list)
    #: `(pgs_id, field, the authored value)` for every cell actually compared — the denominator
    #: `drift` is out of. **The value is in the key**, because `PgsRow` is keyed
    #: `(pgs_id, trait_efo_id)` and one accession may legitimately appear on two rows: identical
    #: cells are one claim and collapse, while *differing* ones are two claims and must both be put.
    #: Keying on the pair alone silently dropped the second, and which of the two survived depended on
    #: row order in the file.
    compared: list[tuple[str, str, str]] = field(default_factory=list)
    #: The same key → why, for a cell that was authored beside a recognised score and still could not
    #: be settled. Grouped by reason when it reaches a message, never listed per row.
    withheld: dict[tuple[str, str, str], str] = field(default_factory=dict)
    #: Every authored cell in scope, compared or not.
    authored: list[tuple[str, str, str]] = field(default_factory=list)


@dataclass
class IdentifierReport:
    rsids: list[RsidStatus] = field(default_factory=list)
    traits: list[TraitStatus] = field(default_factory=list)
    genes: list[GeneStatus] = field(default_factory=list)
    #: Rows whose `gene` and resolved chromosome disagree. Reported, never repaired — which of the two
    #: is wrong is not something this tier can know.
    gene_loci: list[GeneLocusConflict] = field(default_factory=list)
    #: Why the comparison above did not run, or `None` when it did. An empty conflict list otherwise
    #: says two opposite things — "compared everything, nothing disagreed" and "never compared" — the
    #: same reason `EnrichmentResult.clin_sig_not_checked` exists.
    gene_loci_not_checked: str | None = None
    #: How many rows the comparison above actually judged — the denominator `gene_loci` is out of.
    #: It comes from the check rather than from a caller recounting `variants` (RM72): a row whose gene
    #: HGNC does not place, or whose variant has no known chromosome, was never compared, and counting
    #: it would publish a coverage figure larger than the question that was put. A PAR-exempt row
    #: **is** counted: it was compared and found not to contradict itself.
    gene_loci_compared: int = 0
    #: Which authored tables the trait roster was actually built from, and which were not, with the
    #: reason (S86). Empty lists are honest: `traits == []` with `trait_tables_read == []` is a
    #: different statement from `traits == []` after reading nine tables, and only the second is a
    #: clean bill. Same rule as `gene_loci_not_checked` above and `unconsulted_rsids` one tier down —
    #: a question never put is not an answer, and `0` must never have to mean both.
    trait_tables_read: list[str] = field(default_factory=list)
    trait_tables_not_read: dict[str, str] = field(default_factory=dict)
    #: The same pair for gene symbols. The gene half of the roster was narrow for the same reason and
    #: was filed with it: a `gene` on a binning or PGx row was never checked either.
    gene_tables_read: list[str] = field(default_factory=list)
    gene_tables_not_read: dict[str, str] = field(default_factory=dict)
    #: The fourth registry (RM163). One `PgsStatus` per authored accession, in first-occurrence order.
    pgs: list[PgsStatus] = field(default_factory=list)
    #: The two-field drift comparison beside those accessions, with its own denominator.
    pgs_metadata: PgsComparison = field(default_factory=PgsComparison)
    #: The same read/not-read pair as the two rosters above, for the `pgs_id`-bearing tables.
    pgs_tables_read: list[str] = field(default_factory=list)
    pgs_tables_not_read: dict[str, str] = field(default_factory=dict)
    #: Which Catalog release answered, spelled the way `SourceRow.dataset` records it. `None` when the
    #: Catalog stated none — read rather than assumed, so a release record that moves is visible.
    pgs_release: str | None = None
    #: `(a VALID_VERIFICATION_SKIPS member, the sentence)` when the PGS leg could not be put, `None`
    #: when it was. **It does not raise, and that is the decision**: this leg asks a different registry
    #: from the ontology legs, so an outage at the Catalog must not mark OLS4 and HGNC unreachable —
    #: they answered. `gene_loci_not_checked` carries the same shape one check over, and for the same
    #: reason: an empty result otherwise says both "nothing disagreed" and "never asked".
    pgs_not_checked: tuple[str, str] | None = None
    #: The licence table's **PGS rows as they now stand** — the floor plus one per score whose licence
    #: was read. After a write it is the merged file filtered back to this source, not the rows this
    #: run happened to build: existing rows win the merge, so a hand-edited one is what a caller must
    #: see. Empty when nothing was asked, which is `@write-the-sourcerow`'s other half.
    pgs_sources: list[SourceRow] = field(default_factory=list)

    @property
    def unreadable_tables(self) -> dict[str, str]:
        """Tables that exist and would not parse, across both columns — never merely absent ones.

        The actionable half: an absent optional table is the normal shape of every module, while one
        that is present and unreadable means ids the module carries went unchecked.
        """
        return {
            name: why
            for source in (self.trait_tables_not_read, self.gene_tables_not_read, self.pgs_tables_not_read)
            for name, why in source.items()
            if why not in BENIGN_NOT_READ
        }

    @property
    def stale_rsids(self) -> list[RsidStatus]:
        return [r for r in self.rsids if r.state != "live"]

    @property
    def stale_traits(self) -> list[TraitStatus]:
        return [t for t in self.traits if t.state in {"obsolete", "absent"}]

    @property
    def stale_genes(self) -> list[GeneStatus]:
        return [g for g in self.genes if g.state != "approved"]

    @property
    def stale_pgs(self) -> list[PgsStatus]:
        return [p for p in self.pgs if p.state != "known"]

    @property
    def clean(self) -> Verdict:
        """Whether every identifier this pass put to a registry is one the registry still serves.

        **`pgs_metadata.drift` is deliberately NOT in here**, and `stale_pgs` deliberately is. The CLI
        gates `--strict`'s exit code on this property, and the two findings are different kinds: an
        accession the Catalog does not hold is a broken identifier, exactly like a retired HGNC symbol;
        a `training_ancestry` the Catalog's own summary disagrees with is two authorities differing
        about a curated judgement, and `PgsDrift.__str__` tells the author in as many words to leave it
        if their curation is deliberate. Failing a build on that would make the format arbitrate
        between its own sources with no way for the author to clear it — the reason
        `@clinsig-never-escalates` and `@a-source-recuring-is-not-a-strict-matter` keep the same shape
        out of the strict gate. It is reported in both modes; see `metadata_disagrees`.

        **A `Verdict` rather than a `bool` since 2026-09-13** (RM235), for the reason `verdict.py`
        states: `--strict` gates an exit code on this, so a run that could not certify has to be a
        `no`, and the reason for the `no` rides beside the verdict instead of inside it.

        **`tables_unreadable` is the new arm and the one behaviour change.** A table that carries
        identifiers and will not parse leaves those ids unchecked, and the five lists above are empty
        for exactly the same reason they are empty when everything agreed — so `clean` answered `True`
        over ids nobody looked at. The command has printed the unreadable table since S86 and then
        exited 0 under `--strict` with *all identifiers current* above it: the diagnosis was there and
        the verdict disagreed with it. A library caller reading this property sees only the verdict,
        which is how the sibling defect on `AcmgReport` arrived (S100 — these are wrapped as MCP tools,
        so the dataclass is what is read and never the terminal).

        **What is deliberately not an arm.** A check the caller switched off, and a module carrying no
        id-bearing table at all, are honest non-answers rather than errors: they keep the verdict true
        and are reported through the read/not-read rosters that already exist, so `--strict --no-traits`
        does not start failing builds for doing as it was told. `unreachable` is not an arm either, and
        could not be — a registry outage raises `IdentifierUnavailable` before this report exists, and
        the CLI already exits 1 there with an `unreachable` attestation for all five checks. The item
        that proposed widening this property for outages had measured hand-built models rather than the
        real path (`@a-disagreement-with-a-document-may-be-in-the-instrument`).
        """
        return Verdict.of(
            stale_identifiers=bool(
                self.stale_rsids or self.stale_traits or self.stale_genes or self.gene_loci or self.stale_pgs
            ),
            tables_unreadable=bool(self.unreadable_tables),
        )

    @property
    def metadata_disagrees(self) -> bool:
        """Whether a source disagreed with an authored cell — reported, never gated.

        Separate from `clean` so a caller can say *checked, and something differs* without the exit
        code claiming the module is broken. The CLI uses it to withhold the green line.
        """
        return bool(self.pgs_metadata.drift)


# ── dbSNP ───────────────────────────────────────────────────────────────────────────────────────


def _served_without_placement(rsid: str, record: dict[str, JsonValue]) -> bool:
    return (
        not is_missing(record)
        and str(record.get("snp_id")) == rsid.removeprefix("rs")
        and str(record.get("merged_sort")) == "0"
        and record.get("chrpos") == ""
        and record.get("spdi") == ""
    )


def history_status(rsid: str, history: HistoryRecords | None) -> RsidStatus | None:
    """The rsID's state on the `dbsnp_history` lane alone: `withdrawn` or merged with its release, else `None`.

    `None` when no lane answered (`history` is `None`) or the lane lists the id nowhere: the lane's own
    answer only, which its callers set beside eutils' (RM515).
    """
    return _status_from_lane(rsid, history, None, placed=False)


def _status_from_lane(
    rsid: str, history: HistoryRecords | None, live: dict[str, JsonValue] | Exception | None, *, placed: bool
) -> RsidStatus | None:
    verdict = _lane_verdict(rsid, history, live)
    if history is None:
        return None
    if verdict == "resupported":
        warning = CodedWarning(
            "rsid_currency_disagrees",
            "eutils reports a live rsID with a placement. dbsnp_history reports: "
            f"{UNSUPPORTED_REASON} ({history.release}). The live answer takes precedence. "
            "An offline run that has no recorded live answer has only the historical one.",
        )
        return RsidStatus(rsid, "live", warning=warning)
    if verdict == "withdrawn":
        placement_warning = (
            retracted_but_placed(rsid, now_utc_iso(), history.release, "ensembl") if placed else None
        )
        return RsidStatus(rsid, "withdrawn", source_release=history.release, warning=placement_warning)
    if verdict == "merged":
        targets = tuple(history.merged[rsid])
        current = targets[0] if len(targets) == 1 else None
        return RsidStatus(rsid, "merged", current, source_release=history.release, history_targets=targets)
    return None


def classify_rsid(
    rsid: str, record: dict[str, JsonValue], *, dbsnp_history_cache: Path | None = None, placed: bool = False
) -> RsidStatus:
    """Classify an esummary record against history. Pass `placed` when Ensembl supplies a coordinate."""
    return _classify_rsid(rsid, record, currency_history([rsid], dbsnp_history_cache), placed=placed)


def _classify_rsid(
    rsid: str, record: dict[str, JsonValue], history: HistoryRecords | None, *, placed: bool = False
) -> RsidStatus:
    """One esummary record and its history evidence → `live` / `merged` / `absent` / `withdrawn`.

    Split out from the batch so the state machine is testable against the recorded payload directly.
    `snp_id` comes back as an int and the uid as a string, so both sides are normalized before
    comparison — comparing them raw would classify every live rsID as merged.
    """
    historical = _status_from_lane(rsid, history, record, placed=placed)
    if historical is not None and historical.state in {"withdrawn", "live"}:
        return historical
    if is_missing(record):
        return RsidStatus(rsid=rsid, state="absent")
    requested = rsid.removeprefix("rs")
    served = record.get("snp_id")
    merged = str(record.get("merged_sort") or "0") == "1"
    if served is not None and str(served) != requested:
        return RsidStatus(rsid=rsid, state="merged", current=f"rs{served}")
    if _served_without_placement(rsid, record):
        if history is None:
            text = (
                "dbSNP serves the rsID without a placement. It may be current but placed on no GRCh38 contig "
                "or unsupported. There is no readable dbsnp_history lane. "
                "Install it with `cache pull --only dbsnp_history`."
            )
        else:
            text = (
                f"dbSNP serves the rsID without a placement. dbsnp_history ({history.release}) "
                "does not list this rsID as unsupported. It may be current but placed on no GRCh38 contig "
                "or unsupported after that release."
            )
        warning = CodedWarning("rsid_served_without_placement", text)
        return RsidStatus(rsid, "live", warning=warning)
    if merged:
        # dbSNP flagged a merge but served the requested id back — record it rather than silently
        # calling it live, since the two signals disagree.
        logger.info("%s: merged_sort=1 but snp_id is the requested id; treated as live", rsid)
    return RsidStatus(rsid=rsid, state="live")


def check_rsids(
    rsids: list[str],
    *,
    client: EutilsClient | None = None,
    dbsnp_history_cache: Path | None = None,
) -> list[RsidStatus]:
    """Currency for each authored rsID, batched through `esummary db=snp` and the local history lane.

    A failed live batch returns history answers with `live_asked=False` if they cover every id.
    Otherwise it raises `IdentifierUnavailable`. A partial reply uses that same history fallback
    per unreadable UID, omitting only those history cannot settle. A completed batch sets
    `live_asked=True` for the records it returned, even
    when history supplies the verdict, and even when the answer store replayed the answer under the
    build `einfo` reported this run, so no `esummary` request went out for that id. `replayed` is
    True for that id, False for a fetched one and None if the batch failed or the client
    supplied only records. `AnswerRun`'s usage (`stored`/`live`) gives the totals per source and release.

    **Report, never repair — and here that is load-bearing rather than tidy.** `weights.parquet`
    carries both `variant_key` and `rsid`, and for an rsid-authored row they are the same label.
    Writing the merged-into id back would not be a one-time digest move but an *identity migration
    performed by a network lookup*: reverse would emit the new rsID into `variants.csv`, the next
    compile would key on it, and `variant_key` itself would change with no authored edit anywhere.
    The module's identity would drift and the round-trip would stop being a fixed point (Principle 7).
    """
    batch = _check_rsids_with_history(rsids, client=client, dbsnp_history_cache=dbsnp_history_cache)
    if batch.failure is not None and batch.statuses.keys() != {rs for rs in rsids if rs}:
        raise batch.failure
    return list(batch.statuses.values())


def _resupported_loci(
    record: Mapping[str, object], read_base: Callable[[str, int], str | None]
) -> list[ResolvedLocus] | None:
    """The current record's GRCh38 alleles, or its bare chromosome position when SPDI is empty."""
    if record.get("spdi"):
        return _dbsnp_placements(record, read_base)
    chrom, _, start = str(record.get("chrpos") or "").partition(":")
    if refget_accession(chrom) and start.isdecimal() and int(start) > 0:
        return [{"chrom": normalize_chrom(chrom), "start": int(start), "ref": None, "alts": None}]
    return []


@dataclass(frozen=True)
class _CurrencyPlacement:
    """A replacement for the resolver's answer. None means an unreadable anchor, [] no placement."""

    source: str
    loci: list[ResolvedLocus] | None


@dataclass
class _CurrencyBatch:
    """Answers and the source records used to place them, including partial answers during an outage."""

    history: HistoryRecords | None
    statuses: dict[str, RsidStatus] = field(default_factory=dict)
    live_records: dict[str, Mapping[str, object]] = field(default_factory=dict)
    failure: IdentifierUnavailable | None = None
    unconfirmed: set[str] = field(default_factory=set)
    # A recorded withdrawal can withhold the merge from statuses until placement confirms it.
    # Keep the source with the pending merge so that confirmation still has it (RM633).
    unplaced_merges: dict[str, RsidStatus] = field(default_factory=dict)
    archive: HistoryAnswers = field(default_factory=HistoryAnswers)

    def _placements(
        self,
        ids: Collection[str],
        read_base: Callable[[str, int], str | None],
        *,
        placed: Collection[str],
        live_ids: Collection[str],
        covered: Collection[str] = (),
        recorded_live: Collection[str] = (),
        prior: dict[str, str | None] | None = None,
        reference: Path | None = None,
        rsid_index: Path | None = None,
        rejected: Callable[[str, list[ResolvedLocus]], bool] | None = None,
    ) -> dict[str, _CurrencyPlacement]:
        """Only the answers that displace the resolver's loci, keyed by authored rsID.

        A status-only caller needs no reference reads. Offline enrichment already has the archive's
        answers from its joint withdrawal and merge-target lookup, including prior target choices.
        """
        if self.history is not None:
            withdrawn = [rs for rs in ids if rs in self.statuses and self.statuses[rs].state == "withdrawn"]
            preserved = {
                rs for rs in recorded_live if rs in self.statuses and self.statuses[rs].live_asked is False
            }
            misses = {rs: target for rs, target in (prior or {}).items() if rs in self.unplaced_merges}
            if misses and rejected is not None:
                self.archive = _place(
                    self.history,
                    reference,
                    rsid_index,
                    misses,
                    read_base,
                    rejected,
                    set(placed).union(covered),
                    preserved,
                    withdrawals=withdrawn,
                    withdrawals_only=True,
                )
                for rs in misses.keys() & self.archive.withdrawn:
                    # A live merge without a placement cannot clear a recorded withdrawal.
                    # It entered unconfirmed without a status until the archive settled it.
                    live_asked = True if rs in self.unconfirmed else self.statuses[rs].live_asked
                    self.unconfirmed.discard(rs)
                    self.statuses[rs] = RsidStatus(
                        rs,
                        "withdrawn",
                        current=self.archive.current.get(rs),
                        source_release=self.history.release,
                        live_asked=live_asked,
                        replayed=self.unplaced_merges[rs].replayed,
                    )
            else:
                self.archive = place_unsupported(
                    self.history,
                    withdrawn,
                    read_base,
                    placed=set(placed).union(covered),
                    recorded_live=preserved,
                )
            for rs in self.archive.resupport_undecided:
                self.statuses.pop(rs, None)

        replacements: dict[str, _CurrencyPlacement] = {}
        # Read the newer record's actual SPDI, so its row cannot inherit the snapshot's coordinates.
        for rs in sorted(self.live_records.keys() & set(live_ids)):
            loci = _resupported_loci(self.live_records[rs], read_base)
            if loci == []:
                # dbSNP answered `live` but places the id on no GRCh38 primary contig this tier reads
                # (RM400's rule): its currency verdict stands, and its placement cannot replace another
                # link's answer, so whatever Ensembl placed stays (`@answered-is-not-absent`).
                continue
            replacements[rs] = _CurrencyPlacement("dbsnp", loci)
        for rs in sorted(self.archive.withdrawn - set(placed)):
            loci = None if rs in self.archive.unanswered else self.archive.loci.get(rs, [])
            replacements[rs] = _CurrencyPlacement("cache", loci)
        return replacements

    def _hint_status(self, rsid: str) -> tuple[RsidStatus | None, RsidStatus | None]:
        """The decision and any conflicting historical verdict a hint must show alongside it."""
        status = self.statuses.get(rsid)
        if status is None:
            return None, None
        if rsid in self.archive.loci:
            warning = retracted_but_placed(rsid, None, self.archive.release, "dbsnp")
            return replace(status, warning=warning), None
        if status.live_asked is True and rsid not in self.live_records:
            historical = history_status(rsid, self.history)
            if historical is not None:
                if (status.state, status.current) != (historical.state, historical.current):
                    return status, historical
                if status.state == "merged":
                    return replace(historical, live_asked=True, replayed=status.replayed), None
        return status, None


def _check_rsids_with_history(
    rsids: list[str],
    *,
    client: EutilsClient | None,
    dbsnp_history_cache: Path | None,
    placed: Collection[str] = (),
    ask_live: bool = True,
    recorded_withdrawn: Collection[str] = (),
) -> _CurrencyBatch:
    """Keep the currency verdict, the contributing records and any live failure together for each run."""
    wanted = dedupe(r for r in rsids if r)
    batch = _CurrencyBatch(currency_history(wanted, dbsnp_history_cache) if wanted else None)
    summary = SummaryAnswers(records={}, replayed={})
    if wanted and ask_live:
        eutils = client or EutilsClient()
        try:
            summary = _read_summary(eutils, "snp", [r.removeprefix("rs") for r in wanted])
        except EutilsError as exc:
            # dbSNP is a *different* module's client, so `EutilsError` is not this module's type
            # and `except IdentifierCheckError` around `check_rsids` never fired for a 5xx.
            batch.failure = IdentifierUnavailable(f"dbSNP could not be reached: {exc}")
            batch.failure.__cause__ = exc
        finally:
            if client is None:
                eutils.close()
    findings: dict[CodedWarning, list[str]] = defaultdict(list)
    for rs in wanted:
        status: RsidStatus | None
        uid = rs.removeprefix("rs")
        if uid in summary.records:
            record = summary.records[uid]
            status = _classify_rsid(rs, record, batch.history, placed=rs in placed)
            status.replayed = summary.replayed.get(uid)
            # A served target with no placement can still be current. Only the same merge in
            # the lane, with an unsupported target, warrants the Ensembl target check (RM506).
            if (
                status.state == "merged"
                and record.get("chrpos") == ""
                and record.get("spdi") == ""
                and batch.history is not None
                and status.current in batch.history.merged.get(rs, ())
                and status.current in batch.history.unsupported
            ):
                batch.unplaced_merges[rs] = status
            if rs in recorded_withdrawn and status.state != "withdrawn":
                # Neither an absent record nor one served without a placement clears a recorded withdrawal.
                if not (status.is_current and (record.get("chrpos") or record.get("spdi"))):
                    batch.unconfirmed.add(rs)
                    continue
                # The sidecar can be the only remaining evidence of the withdrawal. Keep the live
                # placement that supersedes it even when the history lane is no longer installed.
                batch.live_records[rs] = record
        else:
            # A withheld UID has no live evidence even if its neighbours were live.
            # As with a failed call, only the history lane can settle it.
            status = _status_from_lane(rs, batch.history, batch.failure, placed=rs in placed)
            if (
                batch.history is not None
                and status is not None
                and status.state == "merged"
                and any(t in batch.history.unsupported for t in status.history_targets)
            ):
                batch.unplaced_merges[rs] = status
        if status is not None:
            status.live_asked = uid in summary.records if ask_live else None
            batch.statuses[rs] = status
            if status.warning is not None:
                findings[status.warning].append(rs)
                if status.warning.code == "rsid_currency_disagrees":
                    batch.live_records[rs] = summary.records[uid]
    for warning, ids in findings.items():
        logger.warning(
            "%s: %s (%d rsID(s): %s)",
            warning.code,
            warning,
            len(ids),
            examples(ids),
        )
    return batch


# ── ontology terms (OLS4) and gene symbols (HGNC) ───────────────────────────────────────────────


@dataclass
class OntologyClient:
    """OLS4 + HGNC lookups. One class because both are unbatched GET-per-id REST services.

    Neither publishes a documented rate limit, so the gate is a courtesy rather than a budget — but it
    is here rather than absent, because a module with two hundred genes would otherwise open two
    hundred connections as fast as it could.
    """

    ols4_base: str = DEFAULT_OLS4_BASE
    hgnc_base: str = DEFAULT_HGNC_BASE
    min_request_interval: float = 0.2
    timeout: float = 30.0
    gate: PacingGate | None = None
    _client: httpx.Client | None = None

    def __post_init__(self) -> None:
        self._pace()

    def _pace(self) -> PacingGate:
        if self.gate is None:
            self.gate = PacingGate(self.min_request_interval)
        return self.gate

    def _http(self) -> httpx.Client:
        if self._client is None:
            self._client = httpx.Client(
                timeout=self.timeout,
                follow_redirects=True,
                headers={"Accept": "application/json"},
            )
        return self._client

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None

    def __enter__(self) -> "OntologyClient":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    @retry(
        before_sleep=_log_retry,
        retry_error_callback=_log_give_up,
        stop=attempt_floor(3),
        wait=_jittered_backoff(base=1.0, cap=10.0),
        retry=retry_if_exception_type((httpx.TransportError, httpx.TimeoutException)),
        reraise=True,
    )
    def _request(self, url: str, params: dict[str, str] | None = None) -> httpx.Response:
        self._pace().wait()
        return self._http().get(url, params=params)

    def _get(self, url: str, params: dict[str, str] | None = None) -> httpx.Response:
        """One GET, with `httpx` translated away — `@client-exception-contract`, RM97's leftover.

        RM97 repaired `gnomad._post` and `eutils._get` and this client kept the unrepaired shape, so
        a 5xx from OLS4 or HGNC arrived as a raw `httpx.HTTPStatusError`: `raise_for_status()` sat in
        the *callers* (`trait`, `_hgnc`) with `HTTPStatusError` in neither retry list, and the
        transport leg is re-raised bare on purpose for the decorator, so it escaped raw too once
        `reraise=True` exhausted the attempts. The guard that should have caught this walked eight
        named modules and `identifiers` was not one of them — `@registry-completeness`.

        **A 404 is returned, not raised.** It is this client's normal "no such term / symbol" answer
        and both callers read it as `absent`; translating it into an error would turn an answered
        question into an unasked one, which is the distinction this tier draws everywhere else.
        """
        try:
            response = self._request(url, params)
        except (httpx.TransportError, httpx.TimeoutException) as exc:
            raise IdentifierUnavailable(f"{url} could not be reached: {exc}") from exc
        if response.status_code == 404:
            return response
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise_if_retired(exc, IdentifierRetired, "The identifier registry")
            raise IdentifierUnavailable(f"{url} answered {response.status_code}: {exc}") from exc
        return response

    def trait(self, curie: str) -> TraitStatus:
        """Existence, obsolescence and the replacement term for one ontology CURIE."""
        match = _CURIE.match(curie.strip())
        if match is None:
            return TraitStatus(curie=curie, state="unchecked")
        prefix, local = match.group(1).upper(), match.group(2)
        route = _ONTOLOGY_IRI.get(prefix)
        if route is None:
            return TraitStatus(curie=curie, state="unchecked")
        ontology, iri_prefix = route
        response = self._get(
            f"{self.ols4_base.rstrip('/')}/ontologies/{ontology}/terms",
            {"iri": f"{iri_prefix}{local}"},
        )
        if response.status_code == 404:
            return TraitStatus(curie=curie, state="absent")
        payload = _json(response)
        try:
            embedded = _json_object(payload.get("_embedded", {}), expected="OLS4 _embedded")
            if "terms" not in embedded:
                # HAL omits `_embedded` for an empty page, and then the page's own count says so; a body
                # with neither is a shape this client cannot read, never "no such term" (RM361).
                # Only an integer zero establishes absence. JSON false also compares equal to zero.
                page = _json_object(payload.get("page", {}), expected="OLS4 page")
                if (
                    _json_number(
                        page.get("totalElements"),
                        expected="OLS4 page.totalElements",
                        integer=True,
                        nullable=False,
                    )
                    != 0
                ):
                    raise IdentifierUnavailable(
                        f"OLS4 answered for {curie} with no terms block and no page count"
                    )
            terms = _json_array(embedded.get("terms", []), expected="OLS4 terms")
            if not terms:
                return TraitStatus(curie=curie, state="absent")
            term = _json_object(terms[0], expected="an OLS4 term")
            if _json_bool(term.get("is_obsolete"), expected="OLS4 is_obsolete"):
                return TraitStatus(
                    curie=curie,
                    state="obsolete",
                    label=_json_text(term.get("label"), expected="label JSON text"),
                    replaced_by=_curie_from_iri(
                        _json_text(term.get("term_replaced_by"), expected="term_replaced_by JSON text")
                    ),
                    consider=_consider_curies(term),
                )
            return TraitStatus(
                curie=curie, state="current", label=_json_text(term.get("label"), expected="label JSON text")
            )
        except UnexpectedJsonShape as exc:
            raise IdentifierUnavailable(f"OLS4 term for {curie}: {exc}") from exc

    def gene(self, symbol: str) -> GeneStatus:
        """Approved / retired / unknown for one gene symbol.

        Uses the **exact** `fetch/` endpoints, never `search/`: `search/BRCA1` is fuzzy and returns 19
        hits including `ABRAXAS1`, which would make every symbol look ambiguous. `fetch/symbol` answers
        currency; `fetch/prev_symbol` answers retirement, and is only consulted when the first misses.
        """
        try:
            approved = self._hgnc(f"symbol/{symbol}")
            if approved:
                return GeneStatus(
                    symbol=symbol,
                    state="approved",
                    current=_json_text(approved[0].get("symbol"), expected="symbol JSON text"),
                    hgnc_id=_json_text(approved[0].get("hgnc_id"), expected="hgnc_id JSON text"),
                    location=_json_text(approved[0].get("location"), expected="location JSON text"),
                )
            previous = self._hgnc(f"prev_symbol/{symbol}")
            if previous:
                return GeneStatus(
                    symbol=symbol,
                    state="retired",
                    current=_json_text(previous[0].get("symbol"), expected="symbol JSON text"),
                    hgnc_id=_json_text(previous[0].get("hgnc_id"), expected="hgnc_id JSON text"),
                    location=_json_text(previous[0].get("location"), expected="location JSON text"),
                )
            return GeneStatus(symbol=symbol, state="unknown")
        except UnexpectedJsonShape as exc:
            raise IdentifierUnavailable(f"HGNC record for {symbol}: {exc}") from exc

    def _hgnc(self, path: str) -> list[JsonDict]:
        response = self._get(f"{self.hgnc_base.rstrip('/')}/fetch/{path}")
        if response.status_code == 404:
            return []
        body = _json(response).get("response")
        docs = body.get("docs") if isinstance(body, dict) else None
        if not isinstance(docs, list):
            # HGNC's answer is `response.docs`, empty for a symbol it does not hold; a body without it
            # answered nothing, so it is never the empty answer (RM361).
            raise IdentifierUnavailable(f"HGNC answered fetch/{path} with no response.docs block")
        return [_json_object(doc, expected="an HGNC document") for doc in docs]


def _json(response: httpx.Response) -> JsonDict:
    """The body as JSON, or `IdentifierUnavailable` — the third leg of the contract.

    A 200 whose body is not JSON (a maintenance page, a CDN interstitial) is the registry having
    answered with something that cannot be read, which is *could not be asked* and never *absent*.
    Left raw it was a `json.JSONDecodeError`, a `ValueError` subclass — and the CLI's `except
    ValueError` arm sits before its `except IdentifierUnavailable` one, so the run was filed as "a
    module whose rows will not load" and the `unreachable` attestation was skipped on exactly the
    run it exists for. Every sibling client already translates this leg (`pgs._get` names it).
    """
    try:
        payload = response.json()
    except ValueError as exc:
        raise IdentifierUnavailable(f"{response.url} did not answer JSON: {exc}") from exc
    if not isinstance(payload, dict):
        raise IdentifierUnavailable(f"{response.url} answered {type(payload).__name__}, not an object")
    return payload


def _consider_curies(term: JsonDict) -> list[str]:
    """An OLS4 term's `annotation.consider` IRIs as CURIEs, in the record's order; `[]` when absent.

    OLS4 lists them as IRIs. Skip a spelling that reduces to nothing rather than guessing
    at a candidate, but refuse a wrong-shaped value before it can shorten the list."""
    annotation = _json_object(term.get("annotation"), expected="OLS4 annotation", null_as_empty=True)
    values = _json_array(annotation.get("consider"), expected="OLS4 consider", null_as_empty=True)
    curies = (_curie_from_iri(_json_text(value, expected="consider IRI", nullable=False)) for value in values)
    return [curie for curie in curies if curie]


def _curie_from_iri(iri: str | None) -> str | None:
    """`http://purl.obolibrary.org/obo/MONDO_0005010` → `MONDO_0005010`."""
    if not iri:
        return None
    return iri.rstrip("/").rsplit("/", 1)[-1]


# ── the pass ────────────────────────────────────────────────────────────────────────────────────


def module_trait_ids(variants: list[VariantRow]) -> list[str]:
    """Every ontology CURIE the module's **`variants.csv` rows** name, in first-occurrence order.

    `trait_efo_id` is a multi-valued cell (comma/semicolon/pipe-separated), so one row can name
    several traits.

    **This is the roster of one table, and every table `_id_bearing_tables` names carries the
    column.** Kept as-is because a caller holding rows is the only thing it can serve, and widened
    where the tables are actually reachable: `authored_identifiers` below takes a spec directory and
    reads all of them.
    A caller passing `variants=` gets this narrow roster and is told so (S86).
    """
    out: list[str] = []
    for variant in variants:
        if not variant.trait_efo_id:
            continue
        out.extend(part.strip() for part in MULTI_SEP.split(variant.trait_efo_id) if part.strip())
    return dedupe(out)


def _id_bearing_tables(column: str) -> dict[str, type[BaseModel]]:
    """`{filename: model}` for every **authored** table whose model declares `column`.

    **Derived from `DRAFTABLE`, never restated** (`@registry-completeness`). The defect this repairs
    is a roster that named one table while many carried the column, so a hand-kept list here would be
    the same bug with a longer literal in it: a table kind added later must join this set by existing,
    not by someone remembering. `DRAFTABLE` is the filename→model map the authoring surfaces already
    share, and it is built from `TABLE_KINDS`, so it carries every optional kind by construction.

    `MeasureBinRow` is deliberately absent and nothing is missed: it is the abstract base, and its four
    concrete subclasses are each their own `DRAFTABLE` entry. A test asserts this set equals the walk
    over `_ALL_MODELS` minus that base, which is what would catch a kind that never reached `DRAFTABLE`.

    **Authored only.** `GeneMetricsRow`, `GeneValidityRow` and `GwasEffectRow` carry these columns too
    and are excluded: they are machine-written from a source, so a stale id in one is the *source's*
    currency and belongs to the pass that wrote it — checking it here would report a finding no author
    can act on, and `dataset_currency` is the surface that asks that question.
    """
    return {
        name: model
        for name, model in DRAFTABLE.items()
        if isinstance(model, type) and issubclass(model, AuthoredModel) and column in model.model_fields
    }


@dataclass
class IdentifierRoster:
    """The ids an authored spec names, with the tables that were and were not read (S86).

    `not_read` is the point of the type. A bare roster cannot distinguish *this module declares no
    trait* from *this module's traits are in a table nobody read*, and both render as `0 checked,
    0 clean, 0 flagged` — which reads as a clean run and let a module ship a retired CURIE with every
    gate green. Same three-valued rule as `gene_loci_not_checked` two fields down in the report, and
    as `unconsulted_rsids` one tier down: a question never put is not an answer.
    """

    ids: list[str] = field(default_factory=list)
    #: Filenames actually opened and parsed, sorted. The denominator behind `ids`.
    read: list[str] = field(default_factory=list)
    #: `{filename: why}` for a table that carries the column and was not read — it is absent from the
    #: spec (the common and benign case), or it could not be parsed (which is not benign at all, and
    #: is why the reason is carried rather than the file merely omitted).
    not_read: dict[str, str] = field(default_factory=dict)
    #: `{filename: the loader's first error}` for a table that exists and would not parse — the same
    #: tables `unreadable` names, carrying the message rather than the sentence built around it. A
    #: caller that *reports* wants the sentence; one that *refuses* wants the error, in the phrasing
    #: its own pass already uses (`gene_metrics.module_genes`), and re-deriving one from the other by
    #: string surgery is how the two drift.
    read_errors: dict[str, str] = field(default_factory=dict)

    @property
    def unreadable(self) -> dict[str, str]:
        """Only the tables that exist and failed to parse — the half worth warning about."""
        return {name: why for name, why in self.not_read.items() if why not in BENIGN_NOT_READ}


#: Reasons a table was not read that are **not** a failure to read it. Everything else in `not_read`
#: is a table that is present and could not be used — a parse error, or the same table under both
#: sidecar spellings — and those are what `unreadable` means.
#:
#: **Constants rather than literals at each site, because both filters below match on the sentence.**
#: `unreadable` filtered only `"not present"` and therefore counted the row-taking form's reason as a
#: read failure, so a caller passing `variants=` instead of `spec_dir=` was told eight tables would not
#: parse when none had been opened. The property's own docstring promised the opposite (*never merely
#: absent ones*) — a docstring is a claim, and this one had stopped being true on a path the CLI never
#: takes. Matching prose at all is still the weaker shape; the structural fix is to carry the roster's
#: `read_errors` onto the report, which is a field and therefore not a patch.
NOT_PRESENT = "not present"
ROWS_PASSED_IN = "rows were passed in, so only variants.csv was available"
BENIGN_NOT_READ: frozenset[str] = frozenset({NOT_PRESENT, ROWS_PASSED_IN})


def authored_identifiers(
    spec_dir: Path, column: str, *, exclude: frozenset[str] = frozenset()
) -> IdentifierRoster:
    """Every value of `column` across every authored table that declares it, and what was read.

    The roster `check_identifiers` runs on when it is given a spec directory. Rows are loaded with the
    same `load_csv_rows` the compiler uses, so a table this cannot parse is reported as unread rather
    than skipped silently — the distinction the whole item is about.

    Multi-valued cells are split on `MULTI_SEP` for **both** columns. A `gene` cell is single-valued in
    practice, and splitting it costs nothing and cannot mis-read one: a symbol contains no separator.

    `exclude` names tables to leave out of this roster altogether (neither read nor counted as unread):
    for a caller whose question is narrower than "every authored id", such as `module_genes`.
    """
    return authored_rows(spec_dir, column, exclude=exclude)[1]


def authored_rows(
    spec_dir: Path, column: str, *, exclude: frozenset[str] = frozenset()
) -> tuple[list[BaseModel], IdentifierRoster]:
    """The rows behind that roster, in table-then-file order, beside the roster itself.

    One loader for both shapes. RM163's drift check needs the **rows** rather than the ids — an
    accession's `training_ancestry` and `training_cohort` sit on the same row as its `pgs_id` — and
    walking the same tables a second time would be a second place for the read / not-read bookkeeping
    to go wrong, which is precisely the bookkeeping S86 exists to keep honest.
    """
    roster = IdentifierRoster()
    kept: list[BaseModel] = []
    for name, model in sorted(_id_bearing_tables(column).items()):
        if name in exclude:
            continue
        try:
            table = resolve_sidecar(spec_dir, name) or spec_dir / name
        except SidecarCollision as exc:
            roster.not_read[name] = str(exc)
            continue
        if not table.exists():
            roster.not_read[name] = NOT_PRESENT
            continue
        rows, errors, _ = load_csv_rows(table, model, table.name)
        if errors:
            # Read-only pass: an unparseable table is a *reason a question was not put*, never a
            # failure of this check. Dying here would say nothing about the ids the module does carry.
            roster.not_read[name] = f"could not be read ({errors[0]})"
            roster.read_errors[name] = errors[0]
            continue
        roster.read.append(name)
        kept.extend(rows)
        for row in rows:
            value = getattr(row, column, None)
            if not value:
                continue
            roster.ids.extend(part.strip() for part in MULTI_SEP.split(value) if part.strip())
    roster.ids = dedupe(roster.ids)
    return kept, roster


# ── the PGS Catalog, the fourth registry (RM163) ────────────────────────────────────────────────


def classify_pgs_accession(pgs_id: str, payload: JsonDict) -> PgsStatus:
    """One accession plus whatever the Catalog served for it → `known` / `unrecognised` / `malformed`.

    Pure and split out from the request, so the state machine is testable against a recorded payload
    the way `classify_rsid` is. **The grammar arm comes first and is settled without a request:** the
    Catalog answers 200 with `{}` for `PGSXXXX` exactly as it does for `PGS999999`, so its answer
    about a malformed id carries no information, and spending a request to learn nothing would also
    let the message read the absence as a possible withdrawal. Callers pass `{}` for an id they did
    not ask about.
    """
    accession = (pgs_id or "").strip()
    if not PGS_ID_PATTERN.match(accession):
        return PgsStatus(pgs_id=pgs_id, state="malformed")
    if not payload:
        # The Catalog's own negative, read off the body because the status is 200 either way.
        return PgsStatus(pgs_id=accession, state="unrecognised")
    try:
        traits = tuple(
            identifier
            for t in _json_array(payload.get("trait_efo"), expected="a trait_efo list", null_as_empty=True)
            if (
                identifier := _json_text(
                    _json_object(t, expected="a trait_efo entry").get("id"), expected="trait_efo.id"
                )
            )
        )
        number = _json_number(payload.get("variants_number"), expected="variants_number", integer=True)
        return PgsStatus(
            pgs_id=accession,
            state="known",
            name=_json_text(payload.get("name"), expected="name JSON text") or None,
            date_release=_json_text(payload.get("date_release"), expected="date_release JSON text") or None,
            trait_efo_ids=traits,
            variants_number=number,
            license=_json_text(payload.get("license"), expected="license JSON text") or None,
        )
    except UnexpectedJsonShape as exc:
        raise PgsCatalogUnavailable(f"PGS Catalog score {accession}: {exc}") from exc


def _compare_ancestry(
    pgs_id: str, authored: list[str], payload: JsonDict
) -> tuple[PgsDrift | None, str | None]:
    """`training_ancestry` against the score's dev/eval `ancestry_distribution`. Three outcomes.

    `(None, None)` agrees, `(drift, None)` disagrees, `(None, reason)` withholds. The withhold arm is
    the one the item turns on, and `score_ancestries` supplies its input: the two vocabularies are not
    the same list — `VALID_TRAINING_ANCESTRY` is 1000G superpopulations plus `multi`, the Catalog's
    categories include `NR`, `GME`, `ASN` and `OTH`, and its two multi-ancestry categories are bags of
    populations it did not break down. Either way an authored code the published set does not carry
    might be behind one of them, and reporting that would be a difference we cannot stand behind.

    The comparison is one-directional on purpose. An authored cell **narrower** than the published
    set is not flagged: claiming a score was developed and evaluated in fewer populations than the
    Catalog lists is the conservative direction, and it is a curation decision (a score the Catalog
    evaluated in eight ancestries at 1.5 % each is not thereby fit for all eight).
    """
    try:
        published, unresolved = score_ancestries(payload)
    except PgsCatalogUnavailable as exc:
        return None, str(exc)
    if not published and not unresolved:
        return None, (
            "the score record publishes no development or evaluation ancestry distribution, so "
            "there was nothing to compare the authored value against"
        )
    missing = [code for code in authored if not ancestry_agrees(code, published)]
    if not missing:
        return None, None
    if unresolved:
        return None, (
            "the score's ancestry distribution names "
            + examples(sorted(unresolved))
            + ", which this format either has no training_ancestry member for or cannot enumerate "
            "(the multi-ancestry categories stand for populations the Catalog did not break down) — "
            "so an authored code the published set does not carry may be behind one of them, and "
            "the difference is withheld"
        )
    return (
        PgsDrift(
            pgs_id=pgs_id,
            field_name="training_ancestry",
            authored=",".join(authored),
            published=(
                "its development and evaluation samples are " + (", ".join(sorted(published)) or "unstated")
            ),
        ),
        None,
    )


def _compare_cohort(pgs_id: str, authored: str, payload: JsonDict) -> tuple[PgsDrift | None, str | None]:
    """`training_cohort` against the score's `samples_training`. Same three outcomes, same shape."""
    try:
        names = score_cohort_names(payload)
    except PgsCatalogUnavailable as exc:
        return None, str(exc)
    if not names:
        return None, (
            "the score record lists no training samples, so there was no cohort description to "
            "compare the authored value against"
        )
    verdict = cohort_agrees(authored, names)
    if verdict is None:
        return None, (
            "the authored cohort carries no word long enough to match on, and a short token matches "
            "by accident — a clean bill nobody earned"
        )
    if verdict:
        return None, None
    return (
        PgsDrift(
            pgs_id=pgs_id,
            field_name="training_cohort",
            authored=authored,
            published="its training samples are described as " + examples(names),
        ),
        None,
    )


def compare_pgs_metadata(rows: list[BaseModel], records: dict[str, JsonDict]) -> PgsComparison:
    """The two-field drift check over the authored rows, against the records the Catalog served.

    **Two fields, and the other two authored columns beside them are deliberately not checked.**
    `match_rate_floor` is described in its own `Field` as an author-set floor and `research_tier` is a
    two-member curator judgement — the Catalog publishes neither, so there is nothing to drift them
    against, and a check with no source-side value is a check that cannot fail (`@tautology-zero`).
    Written down here so nobody adds them later on the symmetry.

    A row whose accession the Catalog does not hold is out of scope entirely: `pgs_accession_currency`
    has already said so, and a second finding about the same absence would count one problem twice
    under two denominators.
    """
    comparison = PgsComparison()
    seen: set[tuple[str, str, str]] = set()
    for row in rows:
        pgs_id = (getattr(row, "pgs_id", "") or "").strip()
        payload = records.get(pgs_id)
        if not payload:
            continue
        ancestry = getattr(row, "training_ancestry", None) or []
        cohort = (getattr(row, "training_cohort", "") or "").strip()
        # `(field, the authored value as written, the comparison)`. An absent cell is skipped rather
        # than withheld: no authored value is no claim to disagree with, and putting a cell nobody
        # wrote into the could-not-settle denominator would overstate what this check could not do.
        legs = []
        if ancestry:
            legs.append(
                ("training_ancestry", ",".join(ancestry), _compare_ancestry(pgs_id, ancestry, payload))
            )
        if cohort:
            legs.append(("training_cohort", cohort, _compare_cohort(pgs_id, cohort, payload)))
        for field_name, authored, (drift, reason) in legs:
            cell = (pgs_id, field_name, authored)
            if cell in seen:
                # The same accession stating the same value on two rows — a pleiotropic score reported
                # against two traits is two `PgsRow`s under one `pgs_id` — is one claim to this check,
                # and counting it twice would inflate both halves of the record. Two rows stating
                # *different* values are two claims and both are put: keying on the accession alone
                # dropped the second silently, and which one survived depended on row order.
                continue
            seen.add(cell)
            comparison.authored.append(cell)
            if reason is not None:
                comparison.withheld[cell] = reason
                continue
            comparison.compared.append(cell)
            if drift is not None:
                comparison.drift.append(drift)
    return comparison


def _pgs_source_rows(
    statuses: list[PgsStatus], release: str | None, asked: bool, declared_use: str = "unstated"
) -> list[SourceRow]:
    """The `sources.csv` rows this run owes: the floor, plus one per score whose licence was read.

    **`@write-the-sourcerow`, and the per-score half is a correctness requirement rather than
    thoroughness.** `license` is a field on the score record and it varies — most scores carry the
    Catalog's generic sentence, a handful are academic-research-use-only and a couple are CC0 — so one
    row claiming the source's terms would be a false claim for the minority, in the permissive
    direction. A score whose licence bars sale must not compile into a module claiming otherwise, and
    the `annotation` layer is where `taints_commercial_use` reads it.

    A run that asked nothing writes nothing: the floor row is keyed on the Catalog having actually
    been consulted, never on `pgs.csv` being present. `dataset` sits on the floor row alone — a
    release is a fact about the Catalog, and stamping it on every score row would put N identical
    unchecked legs into `verify_datasets` for one fact.
    """
    if not asked:
        return []
    # **`declared_use` is a parameter because a PGS score really can taint** (RM230). It was
    # hardcoded `"unstated"`, and the `academic_research_only` class is
    # `ScoreRights(commercial_use=False)` at the `annotation` layer — which is exactly what
    # `taints_commercial_use` reads, so the compile refuses and its message says *"Re-run the enricher
    # with a declared use (`--use non-commercial`)"*. `check-identifiers` had no `--use` flag, and
    # `merge_sources_csv` is never-clobber, so the only way out was editing the file by hand.
    #
    # Measured against the live Catalog on 2026-09-11: **6 of the first 250 scores** are in that class
    # (PGS000013–PGS000017 among them, "Freely available to the academic community for research
    # use"), so this was reachable rather than theoretical.
    rows = [PGS_TERMS.row("annotation", declared_use=declared_use, dataset=release)]
    for status in statuses:
        if status.state != "known" or status.license is None:
            continue
        rows.append(
            pgs_score_terms(status.pgs_id, status.license).row(
                "annotation", declared_use=declared_use, license_text=status.license
            )
        )
    return rows


def _catalog_release(catalog: PgsCatalogClient) -> CatalogRelease | None:
    """The Catalog's own release record, or `None` when it could not be read.

    **A failure here is not a failure of the check.** The release is a fact about the Catalog rather
    than about any accession, so an unreadable one leaves `pgs_release` unknown and every accession
    verdict standing. Its own function so `_check_pgs` keeps one `try` — a nested one hides which of
    two very different failures actually happened.
    """
    try:
        return catalog.release()
    except PgsCatalogUnavailable as exc:
        logger.info(
            "The PGS Catalog's release record could not be read (%s); the accessions were still "
            "checked, and no release is recorded for them.",
            exc,
        )
        return None


def _check_pgs(
    report: IdentifierReport,
    spec_dir: Path,
    *,
    client: PgsCatalogClient | None,
    write: bool,
    declared_use: str = "unstated",
) -> None:
    """Fill the report's PGS half: the accession verdicts, the drift comparison and the source rows.

    **It does not raise when the Catalog will not answer**, and that is the decision rather than an
    omission. `check_identifiers` puts questions to four registries, and the command records one skip
    per check — so a `PgsCatalogUnavailable` escaping here would make the CLI write `unreachable`
    against `trait_currency` and `gene_symbol_currency` too, for registries that answered perfectly
    well. The failure lands on `report.pgs_not_checked` and reaches exactly the two records it is
    about. Whatever was answered before the failure is **kept**: those accessions really were checked,
    and discarding them would be `@dont-discard-computed` in the direction that hurts.
    """
    rows, roster = authored_rows(spec_dir, "pgs_id")
    report.pgs_tables_read = roster.read
    report.pgs_tables_not_read = roster.not_read
    for name, why in sorted(roster.unreadable.items()):
        logger.warning(
            "%s carries pgs_id and could not be read (%s), so its accessions were not checked. "
            "The counts below are out of the tables that were.",
            name,
            why,
        )
    if not roster.ids:
        return

    owned = client is None
    catalog = client or PgsCatalogClient()
    records: dict[str, JsonDict] = {}
    asked = False
    try:
        report.pgs_release = dataset_label(_catalog_release(catalog))
        for accession in roster.ids:
            if not PGS_ID_PATTERN.match(accession.strip()):
                # Settled by the format's own grammar, with no request spent. See
                # `classify_pgs_accession`.
                report.pgs.append(classify_pgs_accession(accession, {}))
                continue
            try:
                payload = catalog.score(accession)
                status = classify_pgs_accession(accession, payload)
            except PgsCatalogUnavailable as exc:
                report.pgs_not_checked = (
                    could_not_ask_reason(exc),
                    f"the PGS Catalog could not be reached ({exc}); {len(report.pgs)} of "
                    f"{len(roster.ids)} authored accession(s) had been answered when it stopped",
                )
                logger.warning("%s", report.pgs_not_checked[1])
                break
            asked = True
            report.pgs.append(status)
            if status.state == "known":
                records[status.pgs_id] = payload
    finally:
        if owned:
            catalog.close()

    report.pgs_metadata = compare_pgs_metadata(rows, records)
    report.pgs_sources = _pgs_source_rows(report.pgs, report.pgs_release, asked, declared_use)
    if write and report.pgs_sources:
        # **The release is withdrawn before the merge, never re-stamped over it.** `merge_sources_csv`
        # is never-clobber, so a floor row written under an older release would otherwise hold that
        # label forever and `verify_datasets` would report it behind on every run, with the pass that
        # owns the row unable to refresh it. `withdraw_stale_dataset` is the one sanctioned overwrite
        # and it only ever blanks: one column cannot name two releases, so the honest value for a row
        # whose terms were read across a release boundary is unknown (`@rm4-dataset-marker`).
        withdrawn = withdraw_stale_dataset(
            spec_dir, PGS_SOURCE, "annotation", report.pgs_release, error=IdentifierCheckError
        )
        if withdrawn:
            logger.warning(
                "The recorded PGS Catalog release %s is not the one that answered this run (%s); it "
                "is withdrawn rather than re-labelled, because one column cannot name two releases.",
                withdrawn,
                report.pgs_release or "none",
            )
        # **Filtered back down to this source's own rows**, because `merge_sources_file` returns the
        # whole merged file and a module that also records ClinVar or gnomAD would otherwise put
        # those on a field whose name says PGS. Existing rows win the merge, so this is the PGS half
        # of the table **as it now stands** rather than the rows this run happened to build — which
        # is the honest reading of the field and the one a caller can act on.
        merged = merge_sources_file(report.pgs_sources, spec_dir, error=IdentifierCheckError)
        report.pgs_sources = [
            row for row in merged if row.source == PGS_SOURCE or row.source.startswith(f"{PGS_SOURCE}:")
        ]


def check_identifiers(
    variants: list[VariantRow] | None = None,
    *,
    spec_dir: Path | None = None,
    check_traits: bool = True,
    check_genes: bool = True,
    check_pgs: bool = True,
    client: OntologyClient | None = None,
    pgs_client: PgsCatalogClient | None = None,
    write: bool = True,
    declared_use: str = "unstated",
) -> IdentifierReport:
    """Ontology-term, gene-symbol and PGS-accession currency for one module's authored identifiers.

    rsIDs are deliberately **not** done here: they are checked inside `enrich()`, because their verdict
    lands on `resolution.csv` columns rather than being a standalone report. See `check_rsids`.

    The PGS leg (RM163) needs a spec directory and is a no-op without one, for a structural reason
    rather than a policy: `pgs_id` lives on `PgsRow` and `VariantRow` has no such column, so a caller
    holding `variants` rows has no accession to put. It is also the one leg here that **writes** —
    `sources.csv`, because the Catalog's terms are per score and a module carrying an
    academic-use-only score must not compile claiming the generic ones. `write=False` turns that off
    for a caller that only wants the report.

    **Pass either `variants` or `spec_dir` (RM41)** — the row-taking form is right for an in-process
    caller that already holds the rows, and `spec_dir=` is the shape every other pass in this tier has.
    Exactly one, never both: two answers in mind, and silently preferring one is a guess.
    """
    require_species(spec_dir, pass_name=check_identifiers.__name__)
    if spec_dir is not None and variants is None:
        # **An absent `variants.csv` is a module shape, not an error** — the format has never made the
        # table mandatory, and the four PGx kinds a module can be built entirely out of are among the
        # nine this pass now reads. Loading unconditionally raised `variants.csv is invalid: ... not
        # found` on every one of them, so the roster S86 widened could not be reached from a spec
        # directory at all: the CLI's own guard was returning before this line and hiding it. These
        # rows are wanted for exactly one thing — placing a gene symbol against the chromosome its
        # variant resolves to — and a module with none simply has nothing to place, which
        # `_gene_locus_conflicts` reports as its own reason rather than as a silent zero.
        #
        # Present-and-unparseable still raises. That is a module whose rows exist and cannot be read,
        # which is the author's to fix and not a shape.
        if (Path(spec_dir) / "variants.csv").exists():
            variants, errors, _ = load_spec_variants(Path(spec_dir))
            if errors:
                raise ValueError(f"variants.csv is invalid: {errors[0]}")
        else:
            variants = []
    elif variants is None or spec_dir is not None:
        raise ValueError(
            "pass exactly one of variants= (rows you already hold) or spec_dir= (a module spec "
            "directory, loaded with the module's declared genome_build)"
        )
    report = IdentifierReport()
    # **The roster is every authored table carrying the column, not `variants.csv` alone (S86).** It
    # read one table while eleven declare `trait_efo_id`/`gene`, so a module whose traits live in
    # `studies.csv` — where `StudyRow` has carried the column since 0.3 — reported `0 checked, 0 clean,
    # 0 flagged` and shipped a retired CURIE with every gate green. `0` said two things at once: *this
    # module declares no trait* and *its traits are in a table nobody read*.
    #
    # A caller passing `variants=` still gets the narrow roster, because rows in hand are all it has;
    # `tables_not_read` then records that, so the narrow case is stated rather than silently equal to
    # the wide one.
    if spec_dir is not None:
        trait_roster = authored_identifiers(Path(spec_dir), "trait_efo_id")
        gene_roster = authored_identifiers(Path(spec_dir), "gene")
    else:
        trait_roster = IdentifierRoster(
            ids=module_trait_ids(variants),
            read=["variants.csv"],
            not_read={
                name: ROWS_PASSED_IN
                for name in sorted(_id_bearing_tables("trait_efo_id"))
                if name != "variants.csv"
            },
        )
        gene_roster = IdentifierRoster(
            ids=dedupe(v.gene for v in variants if v.gene),
            read=["variants.csv"],
            not_read={
                name: ROWS_PASSED_IN for name in sorted(_id_bearing_tables("gene")) if name != "variants.csv"
            },
        )
    traits = trait_roster.ids if check_traits else []
    genes = gene_roster.ids if check_genes else []
    # Recorded whether or not anything was found, and **before** the early return below: a roster that
    # came back empty is exactly the case where a reader needs to know which tables were behind it.
    if check_traits:
        report.trait_tables_read = trait_roster.read
        report.trait_tables_not_read = trait_roster.not_read
    if check_genes:
        report.gene_tables_read = gene_roster.read
        report.gene_tables_not_read = gene_roster.not_read
    for column, roster in (("trait_efo_id", trait_roster), ("gene", gene_roster)):
        for name, why in sorted(roster.unreadable.items()):
            # An absent table is the normal case and says nothing; one that exists and will not parse
            # means the check silently skipped ids the module really does carry.
            logger.warning(
                "%s carries %s and could not be read (%s), so its identifiers were not checked. "
                "The counts below are out of the tables that were.",
                name,
                column,
                why,
            )
    # **The ontology legs run first, and the early return became a guard rather than a return.** The
    # PGS leg reads a different roster from a different registry, so returning before it would leave a
    # module whose only identifiers are accessions — `pgs.csv` and nothing else — having asked nothing,
    # which is S86's unreadable zero arriving in a fourth column. And this order is the one that keeps
    # a registry outage local: `OntologyClient` raises, so an OLS4 failure must abort before the PGS
    # leg spends requests and writes a licence table the run is about to discard.
    if traits or genes:
        owned = client is None
        ontology = client or OntologyClient()
        try:
            report.traits = [ontology.trait(curie) for curie in traits]
            report.genes = [ontology.gene(symbol) for symbol in genes]
        finally:
            if owned:
                ontology.close()
        if check_genes:
            (
                report.gene_loci,
                report.gene_loci_compared,
                report.gene_loci_not_checked,
            ) = _gene_locus_conflicts(variants, report.genes, Path(spec_dir) if spec_dir else None)

    if check_pgs and spec_dir is not None:
        _check_pgs(report, Path(spec_dir), client=pgs_client, write=write, declared_use=declared_use)
    elif check_pgs:
        # **`unsupported`, never `nothing_to_check`.** With rows passed in there is no `pgs_id`-bearing
        # table to read at all — `VariantRow` has no such column — so saying "no row carries a pgs_id"
        # would assert a fact about the module that this call never established. Same distinction
        # `IdentifierRoster.not_read` draws one level down.
        report.pgs_not_checked = (
            "unsupported",
            "rows were passed in rather than a spec directory, and no row model a caller can hold "
            "carries a pgs_id — pass spec_dir= to check accessions",
        )
    return report


def _variant_chromosomes(
    variants: list[VariantRow], spec_dir: Path | None
) -> tuple[dict[str | None, str], str | None]:
    """`{variant_key: chrom}` for every row whose chromosome is known, and why it may be empty.

    An authored `chrom` is used directly; for an rsID-only row the chromosome exists only after
    resolution, so an injected `resolution.csv` beside the spec is read — the same table the compiler
    consumes and `enrich()` treats as authoritative. Nothing is fetched here: this pass already spends
    its network budget on HGNC, and reaching for Ensembl would make a *currency* check depend on a
    resolver.
    """
    known = {v.variant_key: v.chrom for v in variants if v.chrom}
    if spec_dir is None:
        return known, None if known else "no coordinates authored and no spec directory to look beside"
    # Read-only, so a collision here is a reason the comparison could not run rather than a failure —
    # same shape as every other `gene_loci_not_checked` reason, and it must stay a reason: this check
    # reports on the module's rows, and dying on its layout would say nothing about them.
    try:
        table = resolve_sidecar(spec_dir, "resolution.csv") or spec_dir / "resolution.csv"
    except SidecarCollision as exc:
        return known, str(exc)
    if not table.exists():
        return known, None if known else "no coordinates authored and no resolution.csv beside the spec"
    rows, errors, _ = load_csv_rows(table, ResolutionRow, table.name)
    if errors:
        return known, f"resolution.csv could not be read ({errors[0]})"
    # The overlay, so this check reports on what the module asserts (RM136). Read-only, like the
    # load above, and a broken overlay is a *reason the comparison could not run* rather than a
    # failure — the same shape every other `gene_loci_not_checked` reason has, and it must stay that
    # shape: dying on the module's layout would say nothing about its rows.
    try:
        rows = overlaid_input_rows(spec_dir, "resolution.csv", rows, error=ValueError)
    except ValueError as exc:
        return known, f"overrides.csv could not be applied ({exc})"
    # load_spec_variants has already injected the module build. HGNC names
    # chromosomes, so unlike a GRCh38 sequence source this check works on GRCh37 too.
    build = variants[0].genome_build if variants else DEFAULT_GENOME_BUILD
    for row in _source_loci(rows, build, pass_name="Gene loci"):
        if row.chrom and row.variant_key not in known:
            known[row.variant_key] = row.chrom
    return known, None


def _gene_locus_conflicts(
    variants: list[VariantRow], genes: list[GeneStatus], spec_dir: Path | None
) -> tuple[list[GeneLocusConflict], int, str | None]:
    """Compare each row's `gene` against the chromosome its variant resolves to (S24).

    Returns the conflicts, **how many rows were actually compared**, and why the comparison did not
    run. The middle number is the attestation's denominator and is counted here rather than by the
    caller (RM72): only this loop knows which rows had both halves.

    **Chromosome granularity only, deliberately, and the stronger version is wrong.** A row may
    legitimately name a nearest or implicated gene for a variant outside the gene body, and the
    mechanism can be genuinely distal — `rs1421085` sits in an FTO intron and acts on *IRX3*/*IRX5*
    megabases away, so a row could reasonably name any of the three. An interval check would fire on
    correct rows and be switched off within a week. Chromosome disagreement has almost no legitimate
    cause, costs one comparison, and catches the whole fabrication class.

    Three-valued as everywhere else: a symbol HGNC does not carry, a band that will not parse, and a
    row with no known chromosome all **withhold** rather than accuse. The one deliberate exemption is a
    pseudoautosomal locus, which is one place on two contigs — `XG` and `SPRY3` straddle a PAR boundary,
    so an X-vs-Y disagreement there is a spelling, not a contradiction.
    """
    if not variants:
        # Placed before the gene check because it is the more specific fact. Since the roster widened,
        # a module carrying no `variants.csv` reaches here with symbols in hand — read off its
        # `haplotypes.csv` or `diplotypes.csv` — and nothing to place them against. Returning
        # `compared=0` with `None` beside it would be the `ran(0, 0)` this pass's attestation
        # explicitly refuses to write.
        return (
            [],
            0,
            (
                "the module carries no variants.csv rows, so no gene symbol could be placed against a "
                "variant's chromosome"
            ),
        )
    if not genes:
        # Named apart from the line below, which is a claim about HGNC: with no authored gene, HGNC
        # was never asked, and reporting it as an unhelpful answer would be the same "the source did
        # not say" / "there was nothing to ask" conflation this tier separates everywhere else.
        return [], 0, "no row names a gene, so there was nothing to place on a chromosome"
    chrom_of_gene = {gene_key(g.symbol): g.chromosome for g in genes if g.chromosome}
    if not chrom_of_gene:
        return [], 0, "HGNC returned no usable chromosome for any authored gene"
    chrom_of_variant, reason = _variant_chromosomes(variants, spec_dir)
    if not chrom_of_variant:
        return [], 0, reason or "no row has a known chromosome"

    conflicts: list[GeneLocusConflict] = []
    compared = 0
    for row in variants:
        if row.gene is None or row.variant_key is None:
            continue
        gene_chrom = chrom_of_gene.get(gene_key(row.gene))
        row_chrom = chrom_of_variant.get(row.variant_key)
        if not gene_chrom or not row_chrom:
            continue
        compared += 1
        if gene_chrom == row_chrom:
            continue
        if {gene_chrom, row_chrom} == {"X", "Y"}:
            continue  # a PAR locus is one place on two contigs — see `vrs.par_partner`
        conflicts.append(
            GeneLocusConflict(
                gene=row.gene,
                gene_chrom=gene_chrom,
                variant_key=row.variant_key,
                variant_chrom=row_chrom,
            )
        )
    return conflicts, compared, None


# ── the attestation (RM72) ──────────────────────────────────────────────────────────────────────


def verification_records(
    report: IdentifierReport,
    *,
    check_traits: bool,
    check_genes: bool,
    check_pgs: bool = True,
) -> list[VerificationRecord]:
    """The five checks this pass puts, as records `verification.json` can carry (RM72, RM163).

    Five records rather than one, because they are five questions over five different subject
    sets: the trait CURIEs the module names, the gene symbols it names, the rows where a symbol
    and a chromosome could both be established, the PGS accessions it keys on, and the authored cells
    beside those accessions. One record averaging them would be a number nothing could act on — the
    same argument `literature._verification_records` makes for its own three.

    **The two PGS records are two and not one, deliberately.** `pgs_accession_currency` asks whether
    an id still names a score and `pgs_metadata_agreement` asks whether two cells beside it still
    match: different questions, different subjects, and therefore different denominators. Folding
    them would publish a single findings count over two populations, which is a number that means
    nothing.

    **Every count is read off `report`, and nothing is recounted here.** The denominator belongs to
    the check that produced it; a count recomputed beside a check is one that can disagree with it,
    and then the document's two halves contradict each other.

    **A switched-off check is `not_requested`, an empty subject set is `nothing_to_check`, and a
    comparison whose input was missing is `no_reference` — never `ran(0, 0)`.** A zero out of zero
    reads as a clean bill, which is the whole confusion RM45 exists to end. Only the first of those
    three is cleared by re-running with a different flag, which is why the skip vocabulary keeps them
    apart rather than folding them into one absence.

    This pass fetches nothing on the caller's behalf beyond OLS4 and HGNC, so there is no `offline`
    branch to record: the command has no such flag, and inventing one here would name a state the run
    cannot be in.
    """
    records = [_trait_record(report, check_traits), _gene_symbol_record(report, check_genes)]
    records.append(_gene_locus_record(report, check_genes))
    records.append(_pgs_accession_record(report, check_pgs))
    records.append(_pgs_metadata_record(report, check_pgs))
    return records


def unreachable_records(
    *, check_traits: bool, check_genes: bool, check_pgs: bool = True, detail: str, reason: str = UNREACHABLE
) -> list[VerificationRecord]:
    """The same five checks, for a run whose registry never answered.

    A request that failed is `unreachable`, never an absence — S20's distinction, and the reason the
    twin command records it too. Without this the command would advertise *records that the question
    was put* and then write nothing on precisely the run where a reader most needs to know the
    question went unanswered.

    Derived from `verification_records` over an empty report rather than restated: the flag a caller
    set is still the truer reason for a check they switched off (a source being down does not make
    `--no-traits` a network problem), and the source names come from the one place that assigns them.
    """
    return [
        record
        if record.skipped == "not_requested"
        else skipped(record.check, reason, detail=detail, source=record.source)
        for record in verification_records(
            IdentifierReport(),
            check_traits=check_traits,
            check_genes=check_genes,
            check_pgs=check_pgs,
        )
    ]


def _trait_record(report: IdentifierReport, check_traits: bool) -> VerificationRecord:
    if not check_traits:
        return skipped("trait_currency", "not_requested", detail="--no-traits", source="ols4")
    if not report.traits:
        return skipped(
            "trait_currency",
            "nothing_to_check",
            detail="no row carries a trait_efo_id, so there was no term to ask OLS4 about",
            source="ols4",
        )
    # A CURIE whose prefix is outside `_ONTOLOGY_IRI` is answered `unchecked` without a request ever
    # being sent, and `stale_traits` excludes it — so counting it as a subject would put a term nobody
    # asked about into the denominator and never into the numerator, and the clean sentence would
    # claim OLS4 vouched for a term it was never shown. Same rule as `gene_loci_compared` and
    # `AcmgReport.checked`: the denominator is what was examined.
    unresolvable = [t for t in report.traits if t.state == "unchecked"]
    asked = [t for t in report.traits if t.state != "unchecked"]
    if not asked:
        return skipped(
            "trait_currency",
            "unsupported",
            detail=(
                f"all {len(unresolvable)} authored trait term(s) use a CURIE prefix this check "
                f"cannot resolve: " + examples([t.curie for t in unresolvable])
            ),
            source="ols4",
        )
    stale = report.stale_traits
    detail = (
        f"{len(stale)} of {len(asked)} authored trait term(s) are obsolete or absent: "
        + examples([t.curie for t in stale])
        if stale
        else f"every one of {len(asked)} authored trait term(s) is current in OLS4"
    )
    if unresolvable:
        detail += (
            f"; {len(unresolvable)} further term(s) use a CURIE prefix this check cannot resolve "
            f"({examples([t.curie for t in unresolvable])}) and are outside this denominator"
        )
    return ran(
        "trait_currency",
        subjects=len(asked),
        findings=len(stale),
        source="ols4",
        detail=detail,
    )


def _gene_symbol_record(report: IdentifierReport, check_genes: bool) -> VerificationRecord:
    if not check_genes:
        return skipped("gene_symbol_currency", "not_requested", detail="--no-genes", source="hgnc")
    if not report.genes:
        return skipped(
            "gene_symbol_currency",
            "nothing_to_check",
            detail="no row names a gene, so there was no symbol to ask HGNC about",
            source="hgnc",
        )
    stale = report.stale_genes
    detail = (
        f"{len(stale)} of {len(report.genes)} authored gene symbol(s) are retired or unknown to "
        f"HGNC: " + examples([g.symbol for g in stale])
        if stale
        else f"every one of {len(report.genes)} authored gene symbol(s) is HGNC-approved"
    )
    return ran(
        "gene_symbol_currency",
        subjects=len(report.genes),
        findings=len(stale),
        source="hgnc",
        detail=detail,
    )


def _gene_locus_record(report: IdentifierReport, check_genes: bool) -> VerificationRecord:
    """The gene↔chromosome comparison, whose skip reason the report already carries in prose.

    `gene_loci_not_checked` is the sentence and it stays the sentence — the closed member is what a
    consumer branches on, and the reasons this check declines all reduce to one of them: an input the
    comparison needed was not there (`no_reference`), or there was nothing to compare
    (`nothing_to_check`). Mapping is done here rather than in the CLI so no caller has to pick a
    vocabulary member from a message.
    """
    if not check_genes:
        return skipped(
            "gene_locus_agreement",
            "not_requested",
            detail="--no-genes: the comparison joins HGNC's cytoband, which was not fetched",
            source="hgnc",
        )
    if not report.genes:
        # Checked before the prose reason, because "nothing to ask" and "asked and got nothing back"
        # are the two absences this vocabulary exists to keep apart.
        return skipped(
            "gene_locus_agreement",
            "nothing_to_check",
            detail=report.gene_loci_not_checked or "no row names a gene",
            source="hgnc",
        )
    if report.gene_loci_not_checked:
        return skipped(
            "gene_locus_agreement",
            "no_reference",
            detail=report.gene_loci_not_checked,
            source="hgnc",
        )
    if not report.gene_loci_compared:
        return skipped(
            "gene_locus_agreement",
            "nothing_to_check",
            detail=(
                "no row has both a gene HGNC places on a chromosome and a chromosome of its own "
                "(authored, or resolved in an injected resolution.csv)"
            ),
            source="hgnc",
        )
    detail = (
        f"{len(report.gene_loci)} of {report.gene_loci_compared} comparable row(s) pair a gene with "
        f"a variant on another chromosome: "
        + examples([f"{c.variant_key}/{c.gene}" for c in report.gene_loci])
        if report.gene_loci
        else f"the gene and the chromosome agree on all {report.gene_loci_compared} comparable row(s)"
    )
    return ran(
        "gene_locus_agreement",
        subjects=report.gene_loci_compared,
        findings=len(report.gene_loci),
        source="hgnc",
        detail=detail,
    )


def _pgs_accession_record(report: IdentifierReport, check_pgs: bool) -> VerificationRecord:
    """`pgs_accession_currency` — does each authored `pgs_id` still name a score in the Catalog?

    The denominator is every authored accession, including the malformed ones: a malformed accession
    was examined and answered, just not by a request. Excluding it would leave a real finding out of
    the count it is a finding in, which is the opposite mistake from `_trait_record`'s `unchecked`
    prefixes — those were never *examined* by this check at all, because no route existed to put them.
    """
    if not check_pgs:
        return skipped("pgs_accession_currency", "not_requested", detail="--no-pgs", source=PGS_SOURCE)
    if report.pgs_not_checked is not None:
        # The Catalog was asked and did not answer, or there was no route to ask it. Either way this
        # record says so and the ontology records beside it are untouched — four registries, four
        # separate histories, and one outage may not speak for all of them.
        reason, detail = report.pgs_not_checked
        return skipped("pgs_accession_currency", reason, detail=detail, source=PGS_SOURCE)
    if not report.pgs:
        return skipped(
            "pgs_accession_currency",
            "nothing_to_check",
            detail=(
                "no row carries a pgs_id, so there was no accession to ask the PGS Catalog about"
                if not report.pgs_tables_not_read
                else "no readable table carries a pgs_id, so there was no accession to ask about"
            ),
            source=PGS_SOURCE,
        )
    stale = report.stale_pgs
    if stale:
        # Grouped by state rather than listed per row, because the two states want different actions
        # — one is a spelling, the other is an accession the Catalog does not hold — and a flat list
        # would leave a reader sorting them by eye.
        by_state: dict[str, list[str]] = {}
        for status in stale:
            by_state.setdefault(status.state, []).append(status.pgs_id)
        detail = "; ".join(
            f"{len(by_state[state])} of {len(report.pgs)} authored accession(s) are {state}: "
            + examples(by_state[state])
            for state in sorted(by_state)
        )
    else:
        detail = f"the PGS Catalog holds a score for every one of {len(report.pgs)} authored accession(s)"
    return ran(
        "pgs_accession_currency",
        subjects=len(report.pgs),
        findings=len(stale),
        source=PGS_SOURCE,
        release=report.pgs_release,
        detail=detail,
    )


def _pgs_metadata_record(report: IdentifierReport, check_pgs: bool) -> VerificationRecord:
    """`pgs_metadata_agreement` — do `training_ancestry` and `training_cohort` still match the record?

    Its own member rather than a second finding under the accession check, because the subject is a
    *cell* and not an id: a module with three accessions can put six cells, settle two of them and
    withhold four, and none of those numbers is expressible in a record whose denominator is the
    accession count.

    Five arms, and each has its own reason: switched off, the Catalog unreachable (or unaskable from
    this calling form), no accession at all, accessions but no authored cell beside a recognised one,
    and cells that were all withheld. The last two are the pair that matters — `nothing_to_check` is
    the module carrying no claim, `no_reference` is the Catalog carrying nothing to check the claim
    against, and they are cleared by opposite actions.
    """
    if not check_pgs:
        return skipped(
            "pgs_metadata_agreement",
            "not_requested",
            detail="--no-pgs: the comparison reads the score records, which were not fetched",
            source=PGS_SOURCE,
        )
    if report.pgs_not_checked is not None:
        reason, detail = report.pgs_not_checked
        return skipped("pgs_metadata_agreement", reason, detail=detail, source=PGS_SOURCE)
    if not report.pgs:
        return skipped(
            "pgs_metadata_agreement",
            "nothing_to_check",
            detail="no row carries a pgs_id, so there was no score record to compare anything against",
            source=PGS_SOURCE,
        )
    comparison = report.pgs_metadata
    if not comparison.authored:
        return skipped(
            "pgs_metadata_agreement",
            "nothing_to_check",
            detail=(
                "no row beside a recognised accession states a training_ancestry or a "
                "training_cohort, so the module makes no claim for the Catalog to disagree with. "
                "match_rate_floor and research_tier are not in this check's scope: the Catalog "
                "publishes neither, so there is nothing to compare them against"
            ),
            source=PGS_SOURCE,
        )
    withheld = pgs_withheld_sentences(comparison)
    if not comparison.compared:
        return skipped(
            "pgs_metadata_agreement",
            "no_reference",
            detail=(
                f"all {len(comparison.authored)} authored cell(s) were withheld rather than "
                "compared: " + "; ".join(withheld)
            ),
            source=PGS_SOURCE,
        )
    if comparison.drift:
        detail = (
            f"{len(comparison.drift)} of {len(comparison.compared)} compared cell(s) disagree with "
            "the Catalog's record: " + examples([f"{d.pgs_id}/{d.field_name}" for d in comparison.drift])
        )
    else:
        detail = f"all {len(comparison.compared)} compared cell(s) agree with the Catalog's record"
    if withheld:
        # The shortfall travels with the finding rather than beside it — a coverage figure whose
        # denominator is stated somewhere else is the defect `_vrs_coverage` exists for.
        detail += "; " + "; ".join(withheld)
    return ran(
        "pgs_metadata_agreement",
        subjects=len(comparison.compared),
        findings=len(comparison.drift),
        source=PGS_SOURCE,
        release=report.pgs_release,
        detail=detail,
    )


def pgs_withheld_sentences(comparison: PgsComparison) -> list[str]:
    """One sentence per *reason* for the cells that could not be settled — never one per cell.

    `@dont-discard-computed`: these were counted by the comparison and would otherwise vanish, and a
    reader who cannot see them reads `2 of 2 agree` as a clean bill over six cells.
    """
    by_reason: dict[str, list[str]] = {}
    for (pgs_id, field_name, _authored), reason in comparison.withheld.items():
        by_reason.setdefault(reason, []).append(f"{pgs_id}/{field_name}")
    return [
        f"{len(by_reason[reason])} cell(s) withheld because {reason}: " + examples(sorted(by_reason[reason]))
        for reason in sorted(by_reason)
    ]
