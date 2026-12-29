"""VRS allele-id minting for the resolution table — the enricher half of the identity story.

The format tier mints a `ga4gh:VA.…` for a **substitution** with pure stdlib and no sequence access
(`just_dna_format.vrs.derive_vrs_allele_id`). That covers most rows and costs nothing, online or off.
What it cannot do is an **indel**: a VRS allele id is defined over the *fully justified* allele, and
justifying an indel means reading the reference sequence around it to see how far the event can slide.
This tier reads those bases through seqrepo or a verified local GRCh38 FASTA.

**Complete allele identity is the default, not an extra.** The plan budgeted for `ga4gh.vrs[extras]`
— `seqrepo` + `pysam` + `hgvs`, a compiled extension and a multi-gigabyte local sequence store — on
the belief that normalization needs a *local* seqrepo. Probing showed it does not: core `ga4gh.vrs`
plus the seqrepo **REST** data proxy normalizes indels over HTTP, at a cost of 14 pure-Python packages
with no compiled dependencies. Reading a remote sequence is exactly what a network tier is for, so at
that price there is no reason to make complete identity opt-in. `ga4gh.vrs` is therefore a **core**
dependency and indels are minted by default when the reference answers.

(`AlleleTranslator` is deliberately unused despite being the obvious entry point: it imports `hgvs` at
module scope, which drags the heavy tree back in for a convenience wrapper we do not need.
`normalize()` + `ga4gh_identify()` are the two functions that matter.)

Three ways a row can get an id, in precedence order:

1. **Minted locally, stdlib** — a substitution. Zero egress, and verified against the library itself
   to be byte-identical (see `schema/tests/test_vrs.py`), so the offline answer and the online answer
   for a substitution are the same answer.
2. **Minted, normalized** — an indel/MNV, justified against seqrepo or the selected local FASTA.
3. **Left null** — an indel without a readable reference, an unreachable sequence service, an off-assembly
   contig, or an allele that names no sequence at all (`_sequence_free_reason`). A missing id is the
   honest outcome; an unjustified one would be a `ga4gh:VA.…` string that *looks* interoperable and
   silently is not.

The last of those is **permanent**, and keeping it apart from the rest is the point: an indel offline
is a re-run away, while a `<DEL:4977>` has no sequence for any run to justify, so a reason that offers
the re-run is a false remedy as well as a misdiagnosis.

All three are decided **per ALT, not per row**: `vrs_id` is a comma-joined parallel array of `alts`
(`just_dna_format.vrs.split_vrs_ids`), so a multi-allelic site names each of its alleles and a hole
marks the one that could not be minted. Deciding it per row is what left 909 of 1,613 rows in a real
module with no id at all while every input needed to mint them sat in the same row.

A source's own id (gnomAD serves one) is never written over a locally-minted value. It is compared
against it, and a disagreement is logged loudly — that cross-check is free provenance, and it is how a
bug in either implementation would surface.
"""

import logging
from dataclasses import dataclass, field

# ga4gh.core ships neither inline types nor stubs.
from ga4gh.core.identifiers import ga4gh_identify  # type: ignore[import-untyped]

# ga4gh.vrs ships neither inline types nor stubs.
from ga4gh.vrs import VRS_VERSION, models, normalize  # type: ignore[import-untyped]
from just_dna_format.alleles import MISSING_ALLELE, is_symbolic_allele, is_unobservable_allele
from just_dna_format.findings import CodedWarning
from just_dna_format.resolution import ResolutionRow
from just_dna_format.vrs import (
    VRS_SPEC_VERSION,
    UnsupportedBuildError,
    derive_vrs_allele_id,
    is_substitution,
    join_vrs_ids,
    refget_accession,
    split_vrs_ids,
    vrs_spec_release,
)
from pydantic import BaseModel

from just_dna_enricher._source_loci import _source_loci
from just_dna_enricher.fasta import FastaReference, SequenceMetadata
from just_dna_enricher.sequences import (
    DEFAULT_SEQREPO_URI,
    SequenceProxy,
    SequenceReference,
    _UnreadableStoredInterval,
    _window_length_problem,
    held_by_one_run,
)

logger = logging.getLogger(__name__)

#: The VRS spec version this minter implements, read off the library (`ga4gh.vrs.VRS_VERSION`, which
#: `ga4gh.vrs` 2.3.3 reports as `"2.0.1"`) and stored at the spec's minor, `"2.0"` — the grain the id
#: rule changes at (RM304). Stamped into `ResolutionRow.vrs_spec` on every row this pass mints. The
#: substitution path mints with the format tier's stdlib, whose rule is `VRS_SPEC_VERSION`; a test
#: asserts the two agree, so a library upgrade implementing another minor goes red before any id moves.
MINTER_VRS_VERSION: str | None = vrs_spec_release(VRS_VERSION)

# ── Alleles that name no sequence, and so can never carry an id ────────────────────────────────
#
# Three legal cells the schema holds and VRS has nothing to say about: RM5's symbolic/structural
# alleles, RM58's `.` and RM59's `*`. They were routed to `_mint_normalized` like any other
# non-substitution, and two of the three then reached `models.LiteralSequenceExpression`, whose
# `sequence` accepts `^[A-Z*\-]*$` — so `<DEL:4977>` and `.` each raised an unhandled
# `pydantic.ValidationError` out of the enricher, killing a whole run over one row. `*` is the
# quieter half: it passes that pattern, so it would have been normalized and handed a
# content-addressed id for a state that is not a sequence.
#
# One constant string per class, never interpolated with the allele: `MintResult.unmintable_reasons`
# groups on the reason, and a spelling in the text turns an aggregate back into a per-row wall. They
# are *named* rather than inlined because that prose is what a caller reading `EnrichmentResult.vrs`
# actually sees, so a consumer telling the permanent classes apart should have something to compare
# against rather than a substring of a sentence anyone may reword (RM44).
#
#: A symbolic/structural allele — `<DEL:1500>`, `<CNV:TR:30>`, and the malformed `<FOO>` too. Worded
#: without naming a column, because it is true of whichever of `ref`/`alts` carries the token.
SYMBOLIC_REASON: str = (
    "a symbolic/structural allele (RM5), which names no sequence by construction — there is nothing "
    "to justify against, so no run of any kind mints an id for it"
)
#: VCF's MISSING marker in `alts`. The one class here with an authored repair, which is exactly why
#: it is the one that must say **which** column it is about: a remedy pointed at the wrong cell is
#: the misdiagnosis this whole guard exists to remove, one column over.
MISSING_ALT_REASON: str = (
    "VCF's MISSING marker `.` in `alts` (RM58), which states that no alternate allele exists rather "
    "than naming one — leave the cell empty, which also stops the row keying under a second identity"
)
#: VCF's MISSING marker in `ref`, where emptying the cell is not the repair and the damage is
#: different: the mint interval is `len(ref)`, so a marker there is a length as well as an allele.
MISSING_REF_REASON: str = (
    "VCF's MISSING marker `.` in `ref` (RM58) — a reference allele is the sequence the record is "
    "anchored to, so `.` anchors nothing and states no span for the id to be minted over"
)
#: VCF's allele-missing-due-to-overlapping-deletion marker. Column-agnostic for the same reason
#: `SYMBOLIC_REASON` is: nothing in it is a repair, so nothing in it is about a particular cell.
UNOBSERVABLE_REASON: str = (
    "VCF's `*` (RM59), which records that a call could not observe the allele here — a fact about a "
    "sample rather than a sequence, so there is never an id to mint for it"
)


def _is_missing_allele(value: str | None) -> bool:
    """Whether `value` is the bare MISSING marker. The schema names the constant and classifies it
    inside `non_nucleotide_reason`; nothing there exposes the single test, and the two other classes
    here have their own predicate, so this is the one that spells it out."""
    return value is not None and value.strip() == MISSING_ALLELE


def _sequence_free_reason(ref: str | None, alt: str | None) -> str | None:
    """Why this allele can never be minted — *permanently*, on any run — or `None` when it can.

    Read by both `mint` (which returns nothing when this answers) and `why_not` (which returns the
    string), so the verdict and the explanation cannot drift apart. Computing the class twice is how
    a run ends up refusing an allele for one reason and reporting another, which is the defect this
    was written for, one level down.

    `ref` is asked as well as `alt` because `_mint_normalized`'s interval is `len(ref)` — arithmetic
    over characters a token like `<DEL:1500>` does not have — and because a locus spelled that way
    has no sequence at either end. `alt` is asked **first** throughout: it is the cell that carries
    one of these by far the most often, and on a row where both are spoiled it is the one the author
    wrote deliberately.

    The symbolic test is the **lenient** `is_symbolic_allele` (anything opening with `<`) rather than
    the parser: `<FOO>` and the unterminated `<DEL` are not usable symbolic alleles, and they carry
    exactly the characters the model refuses, so a guard keyed on well-formedness would let the two
    likeliest typos through to the crash it exists to stop.
    """
    if is_symbolic_allele(alt) or is_symbolic_allele(ref):
        return SYMBOLIC_REASON
    if _is_missing_allele(alt):
        return MISSING_ALT_REASON
    if _is_missing_allele(ref):
        return MISSING_REF_REASON
    if is_unobservable_allele(alt) or is_unobservable_allele(ref):
        return UNOBSERVABLE_REASON
    return None


@dataclass
class MintResult:
    """What a minting pass did — counted by *how*, because the routes have different costs and
    different verifiability (the compiler can recompute a stdlib id and cannot recompute a
    normalized one).

    The three minting counters are **per allele**, not per row: a multi-allelic site mints one id per
    ALT, so a row can contribute to `minted_stdlib` and `skipped_unmintable` at once. `already_present`
    is **per row**, because an existing `vrs_id` is left alone whole — the pass does not reach inside a
    cell it did not write. For the single-alt rows that are most of any table the two granularities
    coincide, which is why the counters kept their names.
    """

    minted_stdlib: int = 0
    minted_normalized: int = 0
    skipped_unmintable: int = 0
    already_present: int = 0
    mismatches: list[str] = field(default_factory=list)
    #: `reason -> allele count` for every allele left without an id. Grouped by reason rather than
    #: listed per row: this pass runs over whole tables, and a per-row line buries every other finding
    #: a run produces (the same collapse the CPIC provider needed four times).
    unmintable_reasons: dict[str, int] = field(default_factory=dict)
    #: Allele slots seen across the table, and how many came out named. The denominator is what makes
    #: the shortfall legible — "185 unmintable" says nothing without it.
    alleles: int = 0
    identified: int = 0
    #: `stated version -> row count` for the already-recorded ids whose `vrs_spec` names a VRS minor
    #: other than `MINTER_VRS_VERSION` (RM304). Per row, like `already_present`. Reported, never
    #: re-minted over: the pass does not reach inside a cell it did not write, and an id minted under
    #: another rule is neither corrupt nor a wrong event. A row with no `vrs_spec` is not counted — no
    #: version is the unknown arm, never another version.
    version_differs: dict[str, int] = field(default_factory=dict)

    @property
    def minted(self) -> int:
        return self.minted_stdlib + self.minted_normalized

    @property
    def complete(self) -> bool:
        """Whether every allele in the table now carries an id.

        The question a caller actually has, and the reason this pass reports more than counts: a VA is
        becoming the identity these tables are keyed on, and an identity scheme covering an unstated
        fraction of the table is not one anything can key on. `alleles == 0` (an empty table) is
        vacuously complete — there is no shortfall to report about nothing.
        """
        return self.identified >= self.alleles

    def coverage_warnings(self) -> list[str]:
        """The shortfall as text, one line plus one per reason — or nothing when coverage is complete.

        Returned rather than logged so the CLI, `enrich()` and a library caller all say the same thing.
        """
        if self.complete:
            return []
        share = f" ({self.identified / self.alleles:.0%})" if self.alleles else ""
        lines = [
            f"VRS allele identity covers {self.identified}/{self.alleles} allele(s){share} — "
            f"{self.alleles - self.identified} still carry no ga4gh:VA. id"
        ]
        lines.extend(
            f"  {count} allele(s): {reason}"
            for reason, count in sorted(self.unmintable_reasons.items(), key=lambda kv: (-kv[1], kv[0]))
        )
        return lines

    def version_warnings(self) -> list[str]:
        """One `vrs_version_differs` line per stated version, or nothing (RM304).

        A `CodedWarning`, so the code survives to a caller filtering on `.code`; the compiler emits the
        same code, in the same words, for the same rows at compile.
        """
        return [
            CodedWarning(
                "vrs_version_differs",
                f"{count} row(s) carry a vrs_id minted under VRS {stated!r}, and this minter implements "
                f"VRS {MINTER_VRS_VERSION!r}; left as recorded. Clear vrs_id and vrs_spec on those rows "
                f"and re-run `just-dna-enricher vrs mint` to re-mint them.",
            )
            for stated, count in sorted(self.version_differs.items(), key=lambda kv: (-kv[1], kv[0]))
        ]


#: Bases read on each side of an indel's locus for its VRS mint (RM407). `normalize` trims and then rolls
#: through a repeat one slice at a time; the window serves every slice from one read. A repeat longer
#: than this reaches past it, and that slice is read from the proxy as before, so the id never changes.
_MINT_WINDOW = 1024


class _WindowedReference:
    """A data proxy for one mint: one window of one sequence, read once, behind the run's proxy (RM407).

    vrs-python's `normalize` wraps whatever proxy it is given in its own `SequenceProxy`, whose every slice
    is a `get_sequence(alias, start, end)`; over seqrepo each one was an HTTP read, about ten per indel.
    This serves a slice inside the window from memory and hands any other read to the proxy unchanged, so
    a slice it cannot serve costs what it cost before and never a different base. Duck-typed: `normalize`
    calls `get_metadata` and `get_sequence` and nothing else.
    """

    def __init__(
        self,
        proxy: SequenceReference,
        alias: str,
        lo: int,
        window: str | None,
        metadata: dict[str, SequenceMetadata],
    ) -> None:
        self._proxy = proxy
        self._alias = alias
        self._lo = lo
        self._window = window
        self._metadata = metadata

    def get_metadata(self, identifier: str) -> SequenceMetadata:
        if identifier not in self._metadata:
            self._metadata[identifier] = self._proxy.get_metadata(identifier)
        return self._metadata[identifier]

    def get_sequence(self, identifier: str, start: int | None = None, end: int | None = None) -> str:
        if (
            self._window is not None
            and identifier == self._alias
            and start is not None
            and end is not None
            and self._lo <= start <= end <= self._lo + len(self._window)
        ):
            return self._window[start - self._lo : end - self._lo]
        bases = self._proxy.get_sequence(identifier, start, end)
        hi = self.get_metadata(identifier).get("length") if end is None else end
        if hi is not None:
            problem = _window_length_problem(identifier, start or 0, hi, bases)
            if problem:
                raise ValueError(problem)
        return bases


@dataclass
class VrsMinter:
    """Mints allele ids: substitutions always, indels whenever the selected reference answers.

    Sequence access comes from a shared `SequenceProxy`, so a run that both mints indels and checks
    reference alleles builds one proxy and shares one read cache between them.
    """

    seqrepo_uri: str = DEFAULT_SEQREPO_URI
    offline: bool = False
    sequences: SequenceProxy | None = None
    #: Ids this run already minted by normalization, so the placement comparison and the minting pass
    #: never normalize one allele twice (RM407). Only an id is kept: a failed mint is asked again.
    _normalized: dict[tuple[str, int, str, str, str], str] = field(default_factory=dict, repr=False)
    #: Each sequence's metadata, read once per run rather than once per allele (RM407).
    _metadata: dict[str, SequenceMetadata] = field(default_factory=dict, repr=False)

    _local_reference: FastaReference | None = field(default=None, init=False, repr=False)

    # Report the failure observed by normalize, including reads made directly by vrs-python.
    _failures: dict[tuple[str, int, str, str, str], str] = field(default_factory=dict, init=False, repr=False)

    def __post_init__(self) -> None:
        # A minter is one run: it holds the failures it sees, and the proxy it reads holds only answers.
        self._sequences()

    def _sequences(self) -> SequenceProxy:
        if self.sequences is None:
            self.sequences = SequenceProxy(uri=self.seqrepo_uri, offline=self.offline)
        # A run view is reused, including one supplied by a caller sharing the same run.
        self.sequences = held_by_one_run(self.sequences, offline=self.offline)
        return self.sequences

    def _data_proxy(self) -> SequenceReference | None:
        """The underlying data proxy, or `None` when offline or unreachable (a normal outcome —
        the caller leaves the indel's id unset, exactly as it leaves an unresolved position unset)."""
        sequences = self._sequences()
        proxy = sequences.reference_for_read()
        if isinstance(proxy, FastaReference) and proxy is not self._local_reference:
            self._metadata.clear()
            self._normalized.clear()
            self._failures.clear()
            self._local_reference = proxy
        return proxy

    def mint(
        self,
        chrom: str | None,
        start: int | None,
        ref: str | None,
        alt: str | None,
        *,
        build: str = "GRCh38",
    ) -> tuple[str | None, str | None]:
        """Return `(vrs_id, how)` where `how` is `"stdlib"`, `"normalized"`, or `None`.

        Reporting *how* rather than only *what* is deliberate: a normalized id depended on a live
        sequence service and a substitution's did not, and the compiler's verify pass — which can
        recompute one class and not the other — needs to be able to tell them apart.
        """
        if chrom is None or start is None or ref is None or not alt:
            return None, None
        # An allele that names no sequence is refused here rather than caught below: the crash is in
        # the `models.Allele(...)` *construction*, which sits outside `_mint_normalized`'s try — and
        # a broad `except ValidationError` there would swallow real defects while leaving `why_not`
        # free to keep calling a `<DEL:4977>` an indel. Same severity as any other unmintable allele:
        # no id, and the run carries on, exactly like the `UnsupportedBuildError` guard below.
        if _sequence_free_reason(ref, alt) is not None:
            return None, None
        if is_substitution(ref, alt):
            # `refget_accession` RAISES for a build with no table, deliberately — a caller asking for
            # GRCh37 must hear "not built", never get a GRCh38-flavoured id. So every call site has to
            # catch it, and this one did not: a single `genome_build: GRCh37` row in an otherwise fine
            # `resolution.csv` aborted the whole enrich run with an unhandled exception. The indel
            # branch below already caught it; the substitution branch is the cheap path that skipped
            # the guard. Same severity as any other unmintable row — no id, and the run carries on.
            try:
                return derive_vrs_allele_id(chrom, start, ref, alt, build=build), "stdlib"
            except UnsupportedBuildError:
                return None, None
        minted = self._mint_normalized(chrom, start, ref, alt, build)
        return minted, ("normalized" if minted is not None else None)

    def why_not(
        self,
        chrom: str | None,
        start: int | None,
        ref: str | None,
        alt: str | None,
        *,
        build: str = "GRCh38",
    ) -> str:
        """Why `mint` returned nothing for this allele — for grouping, not for a per-row line.

        Deliberately **not** shared with the compiler's `_recompute_vrs_id`, which answers a different
        question with different answers: an indel is permanently unrecomputable there (P2 keeps the
        reference sequence out of that tier) and merely *offline* here. Sharing the wording would make
        one of the two lie about what a re-run could fix, which is the whole point of reporting a
        reason at all.

        The branches are in `mint`'s order on purpose, which is what puts the permanent classes ahead
        of the build and the offline checks: a symbolic allele on a GRCh37 row is not waiting on a
        refget table, and a refget table would not make it mintable.
        """
        if chrom is None or start is None:
            return "no coordinate to mint from (an unresolved row)"
        if not alt:
            return "no ALT recorded, and a VRS allele id names exactly one allele"
        sequence_free = _sequence_free_reason(ref, alt)
        if sequence_free is not None:
            return sequence_free
        sequences = self._sequences()
        try:
            accession = refget_accession(chrom, build)
        except UnsupportedBuildError as exc:
            if sequences.local_fasta:
                return sequences.local_read_problem(chrom, build)
            return str(exc)
        if accession is None:
            if sequences.local_fasta:
                return sequences.local_read_problem(chrom, build)
            return f"{chrom} is outside the primary assembly, so there is no refget accession for it"
        if is_substitution(ref, alt):
            return f"{chrom}:{start} is past the end of the contig"
        failure = self._failures.get((chrom, start, (ref or "").upper(), alt.upper(), build))
        if failure:
            return failure
        if sequences.local_fasta:
            return sequences.local_read_problem(chrom, build)
        if self.offline or sequences.offline:
            return (
                "an indel/MNV, which must be justified against the reference sequence — re-run "
                "without --offline to mint it, or supply a local GRCh38 FASTA with --sequence-uri"
            )
        if self._data_proxy() is None:
            return "an indel/MNV whose sequence service was unreachable"
        return "an indel/MNV whose normalization failed (see the warning logged for it)"

    def _mint_normalized(self, chrom: str, start: int, ref: str, alt: str, build: str) -> str | None:
        """Justify an indel/MNV against the reference and mint its id, or return `None`."""
        key = (chrom, start, ref.upper(), alt.upper(), build)
        try:
            proxy = self._data_proxy()
        except OSError as exc:
            sequences = self._sequences()
            if not sequences.local_fasta:
                raise
            self._failures[key] = sequences.local_io_problem(exc)
            return None
        if proxy is None:
            return None
        try:
            accession = refget_accession(chrom, build)
        except UnsupportedBuildError:
            return None
        if accession is None:
            return None
        if key in self._normalized:
            return self._normalized[key]
        allele: BaseModel = models.Allele(
            location=models.SequenceLocation(
                sequenceReference=models.SequenceReference(refgetAccession=accession),
                start=start - 1,
                end=start - 1 + len(ref),
            ),
            state=models.LiteralSequenceExpression(sequence=alt.upper()),
        )
        # A failure here is a live-service problem (unreachable, a contig it does not know), never a
        # reason to fail the enrichment — a null id degrades exactly like an unresolved position does.
        try:
            window = self._window_for(proxy, accession, start, ref)
            minted: str = ga4gh_identify(normalize(allele, data_proxy=window))
        except Exception as exc:
            sequences = self._sequences()
            self._failures.pop(key, None)
            if isinstance(exc, _UnreadableStoredInterval):
                self._failures[key] = str(exc)
            elif sequences.local_fasta and isinstance(exc, OSError):
                self._failures[key] = sequences.local_io_problem(exc)
            elif sequences.local_fasta:
                self._failures[key] = f"local FASTA could not normalize an allele on {chrom} ({exc})"
            elif isinstance(exc, OSError):
                self._failures[key] = f"an indel/MNV whose seqrepo reference was unreachable ({exc})"
            logger.warning(
                "VRS normalization failed for %s:%s %s>%s (%s); leaving vrs_id unset",
                chrom,
                start,
                ref,
                alt,
                exc,
            )
            return None
        self._failures.pop(key, None)
        self._normalized[key] = minted
        return minted

    def _window_for(
        self, proxy: SequenceReference, accession: str, start: int, ref: str
    ) -> _WindowedReference:
        """The data proxy one mint normalizes against: `_MINT_WINDOW` bases each side of the locus, read once
        through the run's `SequenceProxy` (memoized), clipped at the contig's ends, never shifted (RM407)."""
        alias = f"ga4gh:{accession}"
        if alias not in self._metadata:
            self._metadata[alias] = proxy.get_metadata(alias)
        lo = max(0, start - 1 - _MINT_WINDOW)
        hi = start - 1 + len(ref) + _MINT_WINDOW
        length = self._metadata[alias].get("length")
        if isinstance(length, int):
            hi = min(hi, length)
        sequences = self._sequences()
        # A proxy may hold just the slices normalization needs, or a long repeat may
        # extend past a readable window. An unreadable stored answer raises before
        # slices can bypass the refusal. Local FASTA keeps its own read diagnostics.
        window = sequences._read_interval(accession, lo, hi) if lo < hi else None
        return _WindowedReference(proxy, alias, lo, window, self._metadata)


def _alt_list(alts: str | None) -> list[str | None]:
    """The ALTs of a row in authored order — the frame `vrs_id` is positionally aligned to.

    This function used to be `_single_alt`, returning `None` for a multi-allelic cell on the grounds
    that "a VA names exactly one allele, so a comma-joined cell has no single id — picking one would be
    a data error wearing an identifier". That argument is `derive_variant_key`'s and it is right *there*:
    `variant_key` is one column naming one thing, so a plural cell must fall through to the coordinate
    key. It is wrong here. `ResolutionRow.vrs_id` is a cross-reference the schema keeps **outside**
    `RESOLUTION_FACT_FIELDS`, nobody's identity rests on it, and nothing is being picked when every
    allele gets its own id. The enricher's own frequency pass already reasoned it out correctly —
    `frequencies._alleles_from_resolution` expands a multi-allelic cell into one entry per ALT — so the
    tier was giving two opposite answers about the same cell.

    An empty member is preserved as `None`, so a hand-written `A,,T` keeps its middle allele's position
    rather than silently becoming a 2-allele row.
    """
    if not alts:
        return []
    return [alt.strip() or None for alt in alts.split(",")]


def mint_resolution_rows(
    rows: list[ResolutionRow],
    *,
    minter: VrsMinter | None = None,
    offline: bool = False,
    source_ids: dict[str, str] | None = None,
) -> MintResult:
    """Stamp `vrs_id`/`vrs_spec` onto every mintable row, in place. Returns what it did.

    An **existing** `vrs_id` is never overwritten — the same "already there is authoritative" rule
    `enrich()` applies to the rest of the table, so a hand-corrected id survives a re-run. Nor is its
    `vrs_spec`: this run did not mint that id, so it may not claim the id's version, and an empty cell
    stays unstated (`@currency-cannot-be-a-column`). A recorded version other than this minter's is
    counted in `MintResult.version_differs` and reported as `vrs_version_differs` (RM304).

    `source_ids` maps `variant_key` to an id a *source* reported (gnomAD serves one per variant). It is
    used only as a cross-check against what we minted, never as the value: trusting it would make our
    identity depend on which sources happened to answer, and the whole point of a content-addressed id
    is that it does not.

    The result also reports **coverage** — allele slots seen, how many are named, and what the rest are
    blocked on (`MintResult.coverage_warnings`). Callers are expected to surface a shortfall rather than
    only the success count: a VA is on its way to being the key these tables are joined on, and a pass
    that says "minted 237" while leaving 185 alleles anonymous has reported its own success and hidden
    the number that decides whether anything can key on the result.
    """
    minter = minter or VrsMinter(offline=offline)
    result = MintResult()
    # Count every slot and respect recorded ids, even when we cannot ask about the locus.
    usable = {id(r) for r in _source_loci(rows, "GRCh38", pass_name="VRS mint")}
    for row in rows:
        alts = _alt_list(row.alts) or [None]
        result.alleles += len(alts)
        if row.vrs_id is not None:
            result.already_present += 1
            stated = vrs_spec_release(row.vrs_spec)
            if stated is not None and stated != MINTER_VRS_VERSION:
                result.version_differs[stated] = result.version_differs.get(stated, 0) + 1
            # Counted against coverage member by member: a pre-existing cell may itself carry holes,
            # and calling the row "already present" would report those as covered.
            for vrs_id in split_vrs_ids(row.vrs_id):
                if vrs_id is not None:
                    result.identified += 1
                else:
                    result.unmintable_reasons["already recorded with a hole, left as authored"] = (
                        result.unmintable_reasons.get("already recorded with a hole, left as authored", 0) + 1
                    )
        else:
            minted: list[str | None] = []
            routes: set[str] = set()
            for alt in alts:
                vrs_id, how = (
                    minter.mint(row.chrom, row.start, row.ref, alt, build=row.genome_build)
                    if id(row) in usable
                    else (None, None)
                )
                minted.append(vrs_id)
                if vrs_id is None:
                    result.skipped_unmintable += 1
                    reason = (
                        "no coordinate to mint from (an unresolved row)"
                        if row.status == "not_found"
                        else minter.why_not(row.chrom, row.start, row.ref, alt, build=row.genome_build)
                    )
                    result.unmintable_reasons[reason] = result.unmintable_reasons.get(reason, 0) + 1
                    continue
                result.identified += 1
                routes.add(how or "")
                if how == "stdlib":
                    result.minted_stdlib += 1
                else:
                    result.minted_normalized += 1
            # A row where only some alleles minted keeps the ones that did — the hole is what the
            # parallel-array shape is for. Refusing the whole row over the indel beside a substitution
            # would be the same abstention this function was just fixed for, one level down.
            row.vrs_id = join_vrs_ids(minted)
            if row.vrs_id is not None:
                # The rule that minted the row: the library's for any normalized allele, else the format
                # tier's stdlib. They are one minor today (a test asserts it); stamping by route keeps
                # an all-substitution row truthful the day a library upgrade makes them two.
                row.vrs_spec = MINTER_VRS_VERSION if "normalized" in routes else VRS_SPEC_VERSION
        reported = (source_ids or {}).get(row.variant_key)
        # A source serves one id per allele, so it is compared against the member for *its* allele,
        # never against the whole cell — on a multi-allelic row the joined value could not match any
        # single-allele id a source has, and the check would fire on every such row forever.
        if reported and row.vrs_id and reported not in split_vrs_ids(row.vrs_id):
            message = f"{row.variant_key}: source reported vrs_id {reported} but we minted {row.vrs_id}"
            logger.warning("%s — keeping the minted value", message)
            result.mismatches.append(message)
    return result
