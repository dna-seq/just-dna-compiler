"""
Shared constrained vocabularies, identifier patterns, and reusable validator helpers.

A dependency-light leaf (stdlib only) so every authored-DSL model — `spec` (variants/studies),
`binning` (the measure→phenotype primitive), `pgx` (star-alleles), and `pgs` — validates against
one source of truth for the orthogonal axes and identifier grammars. Per CONSTITUTION Principle 6,
constrained vocabularies are `frozenset[str]` + a validator, never `Enum`/`Literal`.

`spec` re-exports the names it historically owned, so existing imports
(`from just_dna_format.spec import VALID_DIRECTIONS`) keep working unchanged.
"""

import math
import re
from collections.abc import Iterable
from typing import overload

# The symbolic/structural allele grammar (RM5). `alleles` is a stdlib-only leaf that imports nothing
# from this package, so the dependency runs one way and no cycle is possible.
from just_dna_format.alleles import (
    SYMBOLIC_ALLELE_TYPES,
    parse_symbolic_allele,
)

# ── Orthogonal axis vocabularies (the 0.3 split out of the overloaded `state`) ──────────────────
# Effect direction — the clean phenotypic scalar. Orthogonal to `clin_sig` and `stat_significance`.
#
# **`unknown` and `contested` are two different answers, and separating them is RM150.** `unknown` is
# an *absence* — nobody assessed the sign. `contested` is a *finding* — the sources were consulted and
# they disagree about which way the effect runs. Until 0.7 `unknown` carried both, and its own field
# description said so out loud without giving a consumer any way to tell which.
#
# `unknown` keeps its original meaning rather than being narrowed to the first sense, and that is a
# Principle 3 decision: re-pointing a shipped member would silently change what every published module
# already says by it — a retype in everything but name. Adding beside it is minor-legal.
#
# `contested` is the workspace's own word for this idea one table over (`clin_sig_concordance.csv` is
# one row per *contested* subject, and `clin_sig_concordance_contested` is an existing warning code),
# so coining a synonym would be the drift `@one-normalizer-two-spellings` records.
#
# **A third shade does NOT live here**: evidence that does not exclude either direction is the pair
# `direction=<sign>` + `stat_significance=not_significant`, because an unestablished sign is still a
# sign (RM148). A member for that would be a second spelling of a state the model can already express.
#
# Adding a member obliges an explicit entry in `derive._DIRECTION_TO_STATE` — see the rule stated
# there, and the test that walks this set against it.
VALID_DIRECTIONS: frozenset[str] = frozenset({"protective", "risk", "neutral", "unknown", "contested"})
# Graduated statistical significance (named `stat_significance`, NOT `significance` — that is the
# clinical axis).
VALID_SIGNIFICANCE: frozenset[str] = frozenset({"significant", "suggestive", "not_significant", "unknown"})
# ClinVar / ACMG clinical significance (VEP `CLIN_SIG` vocabulary). Distinct from `direction`.
VALID_CLIN_SIG: frozenset[str] = frozenset(
    {
        "pathogenic",
        "likely_pathogenic",
        "uncertain_significance",
        "likely_benign",
        "benign",
        "drug_response",
        "association",
        "risk_factor",
        "protective",
        "affects",
        "conflicting",
        "not_provided",
        "other",
    }
)

# ── Identifier grammars ─────────────────────────────────────────────────────────────────────────
RSID_PATTERN: re.Pattern[str] = re.compile(r"^rs\d+$")
ALLELE_PATTERN: re.Pattern[str] = re.compile(r"^[ACGT]+$", re.IGNORECASE)
# EFO/MONDO/OBA/HP-style ontology CURIE, e.g. EFO_0004340 or MONDO:0005265 (matches just-prs's
# `trait_efo_id`). Multiple ids may be given, comma/semicolon/pipe-separated.
TRAIT_ID_PATTERN: re.Pattern[str] = re.compile(r"^[A-Za-z][A-Za-z]*[:_]\w+$")
# Separators accepted inside a multi-valued CSV cell (`flags`, `trait_efo_id`, `training_ancestry`).
MULTI_SEP: re.Pattern[str] = re.compile(r"[,;|]")
# A VCF field-name pointer: a key, optionally namespace-qualified (`INFO/DP`, `FORMAT/DP`), and the
# whole thing optionally `|`-alternated (`CN|DS`). Lives here rather than on `binning` because three
# models now point into a VCF this way — `source_field` names where the measured quantity is,
# `callable_from` where the callability signal is, `quality_from` where the confidence floor is stated
# — and a grammar shared by three models belongs on the leaf all three can import (see
# `validate_field_token` below).
#
# The key charset is the spec's own (§1.6.1.8 for INFO, §1.6.2 for FORMAT): a dot is legal *inside* a
# key, and `1000G` is a legal key beginning with a digit, reserved by name. The old grammar
# (`[A-Za-z_][A-Za-z0-9_]*`) allowed neither, so it claimed to describe VCF field names while refusing
# two shapes the spec names by hand (RM61). Widening only — every token that matched before still
# matches.
#
# One charset serves both namespaces, on purpose. The spec reserves the legacy `1000G` under INFO
# alone, so `FORMAT/1000G` is strictly speaking not a legal *header* key — but this is a pointer at a
# field, not a header being emitted, and splitting the grammar in two to refuse a spelling nobody
# writes buys a distinction with no consequence.

#: The two key namespaces. A VCF field is identified by namespace *and* name; the two reserved-key
#: tables overlap deliberately, so a bare name names two different fields (RM53).
VCF_NAMESPACES: frozenset[str] = frozenset({"INFO", "FORMAT"})
_VCF_KEY = r"(?:[A-Za-z_][0-9A-Za-z_.]*|1000G)"
_VCF_POINTER_ATOM = rf"(?:(?:INFO|FORMAT)/)?{_VCF_KEY}"
SOURCE_FIELD_PATTERN: re.Pattern[str] = re.compile(rf"^{_VCF_POINTER_ATOM}(?:\|{_VCF_POINTER_ATOM})*$")

# ── The VCF field model: namespace, and cardinality (RM53 / RM54) ────────────────────────────────
# A VCF field is identified by *namespace* (which of the two reserved-key tables it is drawn from) and
# described by *cardinality* (`Number`, which says how many values come back and what each one is of).
# A bare token names neither, and where both readings are type-compatible nothing detects the
# confusion: a consumer reads a well-formed number of the wrong kind and bins it without error.
#
# Both constants below are transcribed from the VCFv4.5 specification's own reserved keys (Table 1,
# Table 2, and the keys §3 and §4 reserve for structural variants) and are fixed for that spec version
# — this is not a source convention (P2): nothing here describes what any particular caller emits, and
# a key the spec does not reserve is simply absent, which reads as *unknown* rather than as a claim
# (the house three-valued rule). A key a later spec version adds is unknown too, and withholds.
# Until RM315 this said 4.4 and held Tables 1 and 2 only, which left out §3's `RUC` — the field
# `binning` names for a repeat count — so the one pointer the schema recommends was never checked.

#: Keys reserved in **both** namespaces with different meanings. A bare one of these is ambiguous in a
#: way that costs a wrong answer rather than a parse error, which is why it earns its own warning.
VCF_COLLIDING_KEYS: frozenset[str] = frozenset({"DP", "AD", "ADF", "ADR", "MQ", "AF", "CN", "CICN"})

#: What each collision *costs* — the two readings, so a message can name them rather than saying
#: "ambiguous". Total over `VCF_COLLIDING_KEYS` (a test pins that).
VCF_COLLISION_REASONS: dict[str, str] = {
    "DP": (
        "INFO/DP is the combined read depth across all samples; FORMAT/DP is this sample's depth at "
        "the position"
    ),
    "AD": (
        "INFO/AD is the total read depth per allele across samples; FORMAT/AD is this sample's per "
        "allele depth"
    ),
    "ADF": ("INFO/ADF is the total forward-strand read depth per allele; FORMAT/ADF is this sample's"),
    "ADR": ("INFO/ADR is the total reverse-strand read depth per allele; FORMAT/ADR is this sample's"),
    "MQ": (
        "INFO/MQ is an RMS mapping quality typed Float; FORMAT/MQ is an RMS mapping quality typed "
        "Integer — the two differ in type, not only in scope"
    ),
    "AF": (
        "INFO/AF is the cohort allele frequency of the ALT; FORMAT/AF is not reserved by the spec but "
        "is universally emitted as this sample's allele fraction (VAF) — a heteroplasmy or tumour "
        "fraction is the second one, and the cohort frequency says nothing about this person"
    ),
    "CN": (
        "INFO/CN is the allele-specific copy number and FORMAT/CN is the sample's total copy number "
        "(redefined that way in VCF 4.4, §7.2) — the two answers differ by a factor of the ploidy"
    ),
    "CICN": (
        "INFO/CICN is the confidence interval around the allele-specific INFO/CN, an unbounded list "
        "(Number=.); FORMAT/CICN is the interval around the sample's total FORMAT/CN, a fixed pair "
        "(Number=2) — the same scope split as CN, and a different cardinality"
    ),
}

#: `Number` per **qualified** key, from the spec's reserved keys (VCF 4.5 §1.6.1 Table 1 for INFO,
#: §1.6.2 Table 2 for FORMAT, plus the keys §3 and §4 reserve for structural variants, copy number and
#: tandem repeats). Deliberately partial: it
#: carries the reserved keys and nothing else, because a caller-specific key's cardinality is a source
#: convention this tier does not get to assert. An absent key is *unknown*, and unknown withholds.
VCF_FIELD_NUMBER: dict[str, str] = {
    # INFO — Table 1.
    "INFO/AA": "1",
    "INFO/AC": "A",
    "INFO/AD": "R",
    "INFO/ADF": "R",
    "INFO/ADR": "R",
    "INFO/AF": "A",
    "INFO/AN": "1",
    "INFO/BQ": "1",
    "INFO/CIGAR": "A",
    "INFO/CN": "A",
    "INFO/DB": "0",
    "INFO/DP": "1",
    "INFO/END": "1",
    "INFO/H2": "0",
    "INFO/H3": "0",
    "INFO/MQ": "1",
    "INFO/MQ0": "1",
    "INFO/NS": "1",
    "INFO/SB": "4",
    "INFO/SOMATIC": "0",
    "INFO/VALIDATED": "0",
    "INFO/1000G": "0",
    # INFO — §3, the keys reserved for structural variants, copy number and tandem repeats.
    "INFO/IMPRECISE": "0",
    "INFO/NOVEL": "0",
    "INFO/SVTYPE": "1",
    "INFO/SVLEN": "A",
    "INFO/CIPOS": ".",
    "INFO/CIEND": ".",
    "INFO/CILEN": ".",
    "INFO/HOMLEN": "A",
    "INFO/HOMSEQ": "A",
    "INFO/BKPTID": "A",
    "INFO/MEINFO": ".",
    "INFO/METRANS": ".",
    "INFO/DGVID": "A",
    "INFO/DBVARID": "A",
    "INFO/DBRIPID": "A",
    "INFO/MATEID": "A",
    "INFO/PARID": "A",
    "INFO/EVENT": "A",
    "INFO/EVENTTYPE": "A",
    "INFO/SVCLAIM": "A",
    "INFO/CICN": ".",
    "INFO/RN": "A",
    "INFO/RUS": ".",
    "INFO/RUL": ".",
    "INFO/RUC": ".",
    "INFO/RB": ".",
    "INFO/CIRUC": ".",
    "INFO/CIRB": ".",
    "INFO/RUB": ".",
    # FORMAT — Table 2.
    "FORMAT/AD": "R",
    "FORMAT/ADF": "R",
    "FORMAT/ADR": "R",
    "FORMAT/CN": "1",
    "FORMAT/CNL": "G",
    "FORMAT/CNP": "G",
    "FORMAT/CNQ": "1",
    "FORMAT/DP": "1",
    "FORMAT/EC": "A",
    "FORMAT/FT": "1",
    "FORMAT/GL": "G",
    "FORMAT/GP": "G",
    "FORMAT/GQ": "1",
    "FORMAT/GT": "1",
    "FORMAT/HQ": "2",
    "FORMAT/MQ": "1",
    "FORMAT/PL": "G",
    "FORMAT/PQ": "1",
    "FORMAT/PS": "1",
    "FORMAT/PSL": "P",
    "FORMAT/PSO": "P",
    "FORMAT/PSQ": "P",
    "FORMAT/PP": "G",
    # FORMAT — Table 2, added in 4.5: the reference-block length and the local-allele family (§1.6.2).
    # `LA` is reserved with no meaning yet; the `L*` fields are read through `LAA` (RM316).
    "FORMAT/LEN": "1",
    "FORMAT/LA": ".",
    "FORMAT/LAA": ".",
    "FORMAT/LAD": "LR",
    "FORMAT/LADF": "LR",
    "FORMAT/LADR": "LR",
    "FORMAT/LEC": "LA",
    "FORMAT/LGL": "LG",
    "FORMAT/LGP": "LG",
    "FORMAT/LPL": "LG",
    "FORMAT/LPP": "LG",
    # FORMAT — Table 2, 4.5's base modifications. The spec reserves the pattern `M[0-9]+[ACGTUN]` (and
    # its `DPM`/`ADM` depths) keyed by ChEBI id; a pattern is not a key, so the numbered form stays
    # unknown and withholds, and only the named aliases the table lists are here.
    **{
        f"FORMAT/{prefix}{alias}": "M"
        for alias in ("5mC", "5hmC", "5fC", "5caC", "5hmU", "5fU", "5caU", "6mA", "8oxoG", "XaoN")
        for prefix in ("M", "DPM", "ADM")
    },
    # FORMAT — §4, the keys reserved for structural variants and copy number.
    "FORMAT/CICN": "2",
    "FORMAT/NQ": "1",
    "FORMAT/HAP": "1",
    "FORMAT/AHAP": "1",
}

#: What each multi-valued `Number` code means, for a message that explains rather than accuses.
VCF_NUMBER_MEANINGS: dict[str, str] = {
    "A": "one value per ALT allele, in ALT order",
    "R": "one value per allele, reference first",
    "G": "one value per genotype",
    "P": "one value per allele of the sample's GT",
    ".": "an unbounded list",
    "2": "a fixed pair",
    "4": "a fixed quadruple",
    "LA": "one value per local ALT allele, in the sample's LAA order",
    "LR": "one value per local allele, reference first, then the sample's LAA order",
    "LG": "one value per genotype over the sample's local alleles",
    "M": "one value per possible base modification for the ChEBI id",
}

#: Which element of a multi-valued field a pointer means — a **closed set of named rules**, applied by
#: the consumer (RM54). Not an index: `AD[1]` is the first line of an expression grammar, which
#: Principle 1 refuses and which is the reason these pointers were a bare token to begin with. A named
#: rule is data, it terminates, and it needs no evaluator.
#:
#: "Element" means *one of the values the field carries for this record*, and that is deliberately
#: wider than a VCF `Number` slot. The spec's own multi-valued cardinalities (`A`, `R`, `G`, `P`, `.`)
#: are the common case, but a caller may also pack several values into a single cell —
#: ExpansionHunter's `REPCN` reports both repeat alleles as `17/42` — and a rule that only spoke about
#: `Number` would have nothing to say about the flagship case it was built for. How the values are
#: encoded is the caller's business and this tier holds no opinion on it (P2); which of them the
#: annotation means is the module's, and that is what this column states.
#:
#: The reference-inclusion trap is written into the vocabulary rather than left to a footnote: on a
#: `Number=R` field the reference is element zero, so "the larger of the two" has two answers. Every
#: ranging rule therefore comes in a pair — the bare name ranges over every value, the `_alt` name
#: ranges over the ALT elements only — and on a field with no reference element (`Number=A`, `G`, `P`,
#: `.`, or a packed cell of the sample's own alleles) the two coincide.
VALID_ELEMENT_RULES: frozenset[str] = frozenset(
    {
        "largest",
        "largest_alt",
        "smallest",
        "smallest_alt",
        "sum",
        "sum_alt",
        "annotated_alt",
        "reference",
    }
)

#: One sentence per member, total over `VALID_ELEMENT_RULES` (a test pins that). This is where the
#: reference-inclusion answer actually lives, so a member can never be silent about it.
#:
#: Every sentence speaks of *the values the field carries*, and none of them speaks of a sample's
#: alleles. `largest` used to illustrate itself as "the longer of the sample's two alleles", which is
#: a claim about a diploid record: on chrX outside the pseudoautosomal regions a male sample is
#: hemizygous and the repeat field carries one value, and fragile X is the presentation FMR1 is known
#: for (`reference_examples/fmr1_cgg_repeat`). The rule was always right there — the greatest of one
#: value is that value — but an author reading the illustration could reasonably conclude otherwise,
#: and these strings are printed into the authoring reference rather than being internal commentary.
ELEMENT_RULE_MEANINGS: dict[str, str] = {
    "largest": (
        "the greatest of the values the field carries for this record, the reference element included "
        "where the field has one (Number=R). This is the rule a dominant repeat expansion wants: the "
        "longest tract the record reports, whether the record carries one value or several, and "
        "counted even where the longest of them is the reference-length element"
    ),
    "largest_alt": (
        "the greatest element among the ALT elements only; on a Number=R field this skips element "
        "zero, which is the reference"
    ),
    "smallest": (
        "the least of the values the field carries for this record, the reference element included "
        "where the field has one (Number=R)"
    ),
    "smallest_alt": (
        "the least element among the ALT elements only; on a Number=R field this skips element zero, "
        "which is the reference"
    ),
    "sum": (
        "the sum of every value the field carries, the reference element included where the field has "
        "one — the denominator of an allele fraction computed from AD"
    ),
    "sum_alt": (
        "the sum of the ALT elements only; on a Number=R field this skips element zero, which is the "
        "reference"
    ),
    "annotated_alt": (
        "the element aligned with the ALT allele this row is about — the allele the consumer matched "
        "the record on, at its index in the record's ALT list, which is element index+1 on a "
        "Number=R field because element zero there is the reference. Where the row names no single "
        "ALT, or the record carries none of the ones it names, the rule decides nothing and a "
        "consumer withholds rather than picking. A VCF 4.5 local-allele field (LAD, LPL, …; Number "
        "LA, LR or LG) orders its values by the LAA list beside it, not by ALT, so a consumer resolves "
        "it to its global equivalent through LAA before applying this or any rule"
    ),
    "reference": (
        "the reference element — element zero of a Number=R field. A field with no reference element "
        "(Number=A, G, P) has nothing for this rule to name, and a consumer withholds"
    ),
}

#: Every column that carries a VCF field pointer. The namespace question (RM53) is theirs equally —
#: `callable_from=DP` is the same error `source_field=AF` is, one column over — so the collision check
#: reads *this*, never `VCF_POINTER_COMPANIONS` below, which answers a different question.
VCF_POINTER_FIELDS: tuple[str, ...] = ("source_field", "callable_from", "quality_from")

#: Each element-rule column and the pointer column it qualifies. One map, so the pair rule, the
#: warning and the authoring reference read one relation instead of three copies of it.
#:
#: **One entry, deliberately.** The element rule (RM54) shipped on the binning tables' `source_field`
#: alone, because that is where the defect has an instantiation: `repeat_alleles.csv` is a table about
#: dominant repeat disorders, the clinical rule for HTT is *the larger of the two alleles*, and
#: `reference_examples/htt_repeat_expansion` stated four thresholds against a multi-valued field with
#: nowhere to say which value it meant. `callable_from` and `quality_from` can name a multi-valued
#: field too (`FORMAT/AD`), and no module does; under the 0.6 charter amendment an authored column
#: costs full price and `variants.csv` is the table every author writes, so those two wait for a real
#: case. Nothing is closed off — a companion column is additive whenever one is wanted (P3), the names
#: are held in `RESERVED_NAMES_0_4` so they survive the one-way door, and everything that reads this
#: map is generic over it.
VCF_POINTER_COMPANIONS: dict[str, str] = {
    "source_element": "source_field",
}

# ── Reserved namespace (0.4) ──────────────────────────────────────────────────────────────────
# Names reserved because they are **genuine anticipated module-side axes** (CONSTITUTION Principle 5:
# reserve future axes so they survive the one-way door), deliberately NOT built this run. This list is
# ONLY for names that will plausibly become real module columns — it is NOT a catalogue of things that
# "may not appear" (that space is unbounded and meaningless to enumerate: barring `caller` would be as
# arbitrary as barring `pasta_recipe`; `extra="forbid"` already rejects every unknown/misspelled column
# generically). So a name earns a slot here only if a future release is expected to claim it.
#
# Enforcement is two-layered: every authored model sets `extra="forbid"` (rejects any unknown column)
# AND runs the `reject_reserved` before-validator, so a reserved name fails with a *specific* diagnosis
# — what it is reserved for and that a release may claim it — rather than the generic "extra inputs not
# permitted" a random/typo'd column gets. That specific message (not a published dictionary) is the
# list's build-time value; it is honest precisely because these names really are future axes.
#
# `reference_sequence`, `suballele`, `tissue`, `assay_context`, and `source_field` are BUILT this run,
# so they are absent here.
RESERVED_NAMES_0_4: frozenset[str] = frozenset(
    {
        # A module-side hint naming WHICH reference database the app should join this annotation
        # against when several exist (implicit Ensembl for variants / ClinVar for clin_sig today; a
        # module may pin it explicitly, e.g. a specific PharmVar release). Annotation-side addressing,
        # not a measurement — a real future axis.
        "reference_db",
        "language",
        # The two element-rule columns RM54 did *not* build (0.6). `source_element` shipped on the
        # binning tables; these are its companions on `VariantRow`'s two pointers, withheld because no
        # module points either at a multi-valued field and an authored column costs full price. They
        # are reserved rather than merely absent precisely because the symmetry makes them guessable:
        # an author who reasons "if source_field has one, callable_from must too" should hear what the
        # name is held for, not the generic stray-column message.
        "callable_element",
        "quality_element",
    }
)
# NOTE: `tradeoff` was reserved here from 2026-11-03 (RM327) until 0.8 computed it on
# `meta_resolved.parquet`. It never becomes an authored column, so it did not simply leave this set: it
# moved to `MISPLACED_COLUMN_REASONS`, the map for a column real on a generated table.
# NOTE: `requires_callable`, `acmg_sf`, `actionability` were reserved here and are now BUILT as
# optional `VariantRow` columns — and `callable_from` joined them in 0.5 (RM6's second half: a
# declarative pointer at the VCF field a consumer establishes callability from). A built column must
# not also be reserved, or `reject_reserved` would refuse the very name the author is meant to write.
# `requires_callable` widened in 0.7 (RM70) to `HaplotypeRow` and `PharmVariantRow`, the two PGx
# tables that name a locus; `callable_from` did **not** travel with it and stays `VariantRow`-only.
# Neither name re-enters the reserved set on either model, for the reason in the sentence above.
# PharmGKB `drug`/`response`/`evidence_level` are built on
# `PharmVariantRow`/`DiplotypeRow`. And `caller`/`caller_version` were dropped from the reserved set
# entirely (round-2 Q2 origin): they name which tool produced a *call* — a consumer-side measurement,
# never module annotation — so there is no future module axis to reserve, and barring them by name
# would be arbitrary (a non-feature among unbounded non-features). A consumer records them on its own
# call data; a module never carries them, and `extra="forbid"` rejects them like any other stray column.

# Why each reserved name is withheld — surfaced verbatim in the author-time error so the author gets a
# *diagnosis* ("here is what the name is reserved for; a release may claim it"), not a bare rejection.
RESERVED_NAME_REASONS: dict[str, str] = {
    "language": (
        "names the language of the register text, a separate axis from register "
        "(a German lay text has register lay and language de)"
    ),
    "reference_db": (
        "names which reference database the app should join this annotation against — reserved so a "
        "module can pin its join target explicitly instead of relying on the implicit default"
    ),
    "callable_element": (
        "would say which element of a multi-valued `callable_from` to read, the way `source_element` "
        "does for `source_field` — reserved, not built: no module points `callable_from` at a "
        "multi-valued field, and the columns a human writes are the expensive kind"
    ),
    "quality_element": (
        "would say which element of a multi-valued `quality_from` the `min_quality` floor is stated "
        "against — reserved on the same grounds as `callable_element`"
    ),
}

# PharmGKB clinical-annotation evidence levels (item 9). Closed vocabulary (Principle 6).
VALID_EVIDENCE_LEVELS: frozenset[str] = frozenset({"1A", "1B", "2A", "2B", "3", "4"})

# How strongly CPIC recommends the prescribing action for a diplotype (0.5). Closed (Principle 6).
#
# **A different axis from `evidence_level`, and folding them together would be the `state`-overloading
# mistake again.** PharmGKB's 1A…4 grades *how well established the association is*; CPIC's
# classification grades *how firmly it tells a prescriber to act* — two bodies answering two
# questions, and they routinely disagree (a well-evidenced association can carry an optional action).
#
# Members are CPIC's own five, lowercased into the format's token style (its other vocabularies are
# `likely_pathogenic`-shaped, and these terms have clean lowercase forms — unlike ClinPGx's
# `Metabolism/PK`, which is why THAT one keeps source spelling). Live counts over CPIC's
# `recommendation` table on 2026-08-02: Optional 982, Strong 577, Moderate 340, No Recommendation 89,
# n/a 12. `n/a` is deliberately **absent**: it is CPIC recording that it did not classify, which is an
# empty cell here — `None` already means unknown, and inventing a member for it would let "unclassified"
# read as a classification.
VALID_RECOMMENDATION_STRENGTH: frozenset[str] = frozenset(
    {"strong", "moderate", "optional", "no_recommendation"}
)

# ClinGen dosage-sensitivity ratings, for `gene_metrics.csv` (0.5). Closed vocabulary (Principle 6).
#
# **These are stored as terms, not as ClinGen's numeric codes, and that is a deliberate departure
# from this repo's usual "keep the source value verbatim" rule.** Probing the live gene-curation list
# (1,520 genes, 2026-08-01) showed the codes are `{0, 1, 2, 3, 30, 40}` — an *ordinal-looking scale
# that is not ordinal*: 0–3 grade increasing evidence, but 30 means "gene associated with autosomal
# recessive phenotype" and 40 means "dosage sensitivity unlikely". A consumer sorting or thresholding
# on the raw number ranks `40` (unlikely) above `3` (sufficient evidence) — the exact inversion of the
# meaning — and the format would have handed it that trap. Verbatim is right for an *identity* (a star
# allele, an accession); it is wrong for a code whose numeric form lies about its own order.
#
# The mapping is total and lossless in both directions, so nothing is destroyed by carrying the term:
#   0 → no_evidence            1 → little_evidence     2 → some_evidence
#   3 → sufficient_evidence    30 → autosomal_recessive    40 → dosage_sensitivity_unlikely
#
# ClinGen also writes a literal `"Not yet evaluated"` in the triplosensitivity column (210 of 1,520
# genes). That is an absence, not a rating, so it maps to `None` — and it is why a naive `int(cell)`
# reader crashes on this file.
VALID_DOSAGE_SENSITIVITY: frozenset[str] = frozenset(
    {
        "no_evidence",
        "little_evidence",
        "some_evidence",
        "sufficient_evidence",
        "autosomal_recessive",
        "dosage_sensitivity_unlikely",
    }
)
# ClinGen's numeric code → the term above. Lives here beside the vocabulary so the enricher's reader
# and any consumer decoding a legacy column resolve the same mapping.
DOSAGE_SENSITIVITY_BY_CODE: dict[int, str] = {
    0: "no_evidence",
    1: "little_evidence",
    2: "some_evidence",
    3: "sufficient_evidence",
    30: "autosomal_recessive",
    40: "dosage_sensitivity_unlikely",
}

# ── Gene–disease validity (0.6; the `gene_validity.csv` fact table, RM24) ───────────────────────
# How strongly a curating body asserts that variation in a gene causes a disease. Closed vocabulary
# (Principle 6), and **one set for every submitter**: ClinGen writes `Definitive`/`Disputed`, GenCC
# writes `Definitive`/`Disputed Evidence`/`Supportive`, and a consumer filtering on one spelling would
# silently miss the other's rows. The mapping happens at the enricher boundary, the way ClinGen's
# dosage codes already do — builders store verbatim, readers map — so a mapping fix reaches a table
# that was already written.
#
# Ordinal, unlike `VALID_DOSAGE_SENSITIVITY`: definitive > strong > moderate > limited is genuinely a
# strength ladder in ClinGen's own SOP. `disputed`/`refuted`/`no_known_disease_relationship` are NOT
# points on it — they are the opposite claim — which is why this is a set with an intended reading
# rather than an integer column. `ORDERED_GENE_VALIDITY` below states the ladder explicitly for the
# consumer who wants to sort, and deliberately holds only the members that are on it.
#
# `supportive` is GenCC-only (5,274 of 30,410 submissions on 2026-08-13, most of them Orphanet's): a
# submitter asserting the association without grading it on ClinGen's ladder. `animal_model_only` is
# ClinGen-only and appears in no row of the 2026-08-13 release — kept for the `withdrawn` reason, that
# it is a classification the source's own SOP defines and a later release may emit, and Principle 3
# would otherwise make its absence a one-way door.
VALID_GENE_VALIDITY: frozenset[str] = frozenset(
    {
        "definitive",
        "strong",
        "moderate",
        "limited",
        "supportive",
        "disputed",
        "refuted",
        "no_known_disease_relationship",
        "animal_model_only",
        "provisional",  # STRchive has yet to curate the locus; outside the strength ladder.
    }
)

#: The strength ladder, weakest first — the members of `VALID_GENE_VALIDITY` that are actually ordered.
#:
#: A separate tuple rather than an integer column for the ClinGen-dosage reason inverted: those codes
#: look ordered and are not, so they had to be decoded; these are ordered, so the order is published
#: rather than left for each consumer to hardcode. `supportive` is absent because it is an assertion
#: made off the ladder, and the three negative verdicts are absent because they are a different claim
#: — putting `refuted` at position zero would read as "the weakest evidence for", which inverts it.
ORDERED_GENE_VALIDITY: tuple[str, ...] = (
    "limited",
    "moderate",
    "strong",
    "definitive",
)

#: How a gene–disease relationship is inherited, as the curating body states it. Closed (Principle 6).
#:
#: One set again, and it has to be: ClinGen writes two-letter codes (`AD`, `AR`, `XL`, `SD`, `MT`,
#: `UD`) while GenCC writes HPO term labels (`Autosomal dominant`, `X-linked recessive`, …). The same
#: fact, two spellings, and the column is part of the row's identity — 59 (gene, disease) pairs in the
#: 2026-08-13 ClinGen release carry two rows differing only by mode of inheritance, so dropping it
#: collapses real curations rather than duplicates.
#:
#: `undetermined` is a **stated** finding, not a missing cell: ClinGen's `UD` and GenCC's `Unknown`
#: mean an expert panel looked and could not settle the mode. A source that has no concept of
#: inheritance leaves the column empty instead, which is the ordinary null-is-not-a-value rule.
VALID_INHERITANCE_MODE: frozenset[str] = frozenset(
    {
        "autosomal_dominant",
        "autosomal_recessive",
        "x_linked",
        "x_linked_dominant",
        "x_linked_recessive",
        "y_linked",
        "mitochondrial",
        "semidominant",
        "undetermined",
    }
)

# PharmGKB/ClinPGx clinical-annotation phenotype categories. Closed vocabulary (Principle 6), and
# multi-valued via `MULTI_SEP` — ClinPGx writes `Efficacy;Toxicity` for an annotation that is about
# both, which is a real combination rather than a data error.
#
# This is part of a clinical annotation's *identity*, not decoration: one variant and one drug
# routinely carry several annotations that differ only by category. rs4149056 + simvastatin has three
# — Metabolism/PK at level 1A, Efficacy at 3, Toxicity at 1A — each with its own per-genotype rows.
# Without the category they collapse onto one another.
VALID_PHENOTYPE_CATEGORIES: frozenset[str] = frozenset(
    {"efficacy", "toxicity", "dosage", "metabolism_pk", "pd", "other"}
)


def validate_phenotype_categories(value: str | None, field_name: str = "phenotype_category") -> str | None:
    """Validate a multi-valued phenotype-category cell against `VALID_PHENOTYPE_CATEGORIES`.

    Accepts ClinPGx's own spellings (`Metabolism/PK`) case-insensitively and normalizes them to the
    vocabulary member (`metabolism_pk`), because the authored DSL should not make a human transcribe
    a slash-and-caps token exactly.
    """
    if value is None:
        return value
    normalized: list[str] = []
    for token in MULTI_SEP.split(value):
        token = token.strip()
        if not token:
            continue
        canonical = token.lower().replace("/", "_").replace(" ", "_").replace("-", "_")
        if canonical not in VALID_PHENOTYPE_CATEGORIES:
            raise ValueError(
                f"{field_name} tokens must be one of {sorted(VALID_PHENOTYPE_CATEGORIES)}, got: {token!r}"
            )
        normalized.append(canonical)
    return ";".join(normalized) if normalized else None


# Cited facts about report sections (0.16, RM648 and RM763).
VALID_TRAIT_STATUSES: frozenset[str] = frozenset(
    {"estimated", "not_estimated", "not_applicable", "withheld", "unknown"}
)
VALID_TRAIT_BOUNDS: frozenset[str] = frozenset({"at_most", "at_least"})
VALID_HERITABILITY_KINDS: frozenset[str] = frozenset(
    {"twin_or_family", "common_variants", "share_of_heritable", "one_region"}
)
VALID_TRAIT_MATCHES: frozenset[str] = frozenset({"same", "close", "broader", "narrower"})
# The shares differ by the time they cover: now, a stated period, ever, between two ages. The rest are ages
# (`trait_facts.CONDITION_AGE_KINDS`).
VALID_CONDITION_KINDS: frozenset[str] = frozenset(
    {
        "prevalence",
        "period_prevalence",
        "ever_had",
        "cumulative_incidence",
        "age_at_first_record",
        "age_at_diagnosis",
        "age_at_onset",
    }
)
VALID_CONDITION_STATISTICS: frozenset[str] = frozenset({"median", "mean"})
VALID_CONDITION_UNITS: frozenset[str] = frozenset({"percent", "per_1000", "per_10000", "per_100000", "years"})
#: `reported_range` is two ends the source gives with no more said, the one member that may stand without a value.
VALID_CONDITION_INTERVALS: frozenset[str] = frozenset({"middle_half", "confidence_95", "reported_range"})


# ── Data-source licensing (0.5; the `sources.csv` fact table) ───────────────────────────────────
# Which layer of a module a source contributed to. Closed vocabulary (Principle 6).
#
# The split is the whole point of tracking licences per (source, layer) rather than per source. All
# but the last are machine-produced fact sidecars carrying things a source *reports* — a coordinate,
# an AC/AN, a PMID, a curated verdict — which are not the expressive content a copyright licence
# covers, and which in the coordinate case are identically available from Ensembl. `annotation` is the
# module's own authored tables, where a curated annotation text or evidence level is *expressed* and a
# derivative work genuinely exists.
#
# Only `annotation` taints a module. A module that used CPIC purely to look up a coordinate must not
# be marked as carrying CPIC's restrictions, and a single `share_alike` boolean on the manifest would
# render that case identically to one embedding ClinPGx annotation prose.
#
# `gene_validity` and `clinical_assertion` joined in 0.6 with the two derived tables they name (RM24,
# RM25), and both are fact-class for the reason above rather than by analogy: a ClinGen gene–disease
# verdict and a ClinVar review status are values those sources publish identically to everyone, the
# same standing as a gnomAD frequency. Each is written by a pass, which is the half that matters —
# `VALID_SOURCE_LAYERS` having members no file ever carried is the bug that rule exists to prevent.
VALID_SOURCE_LAYERS: frozenset[str] = frozenset(
    {
        "resolution",
        "frequency",
        "gene_metrics",
        "literature",
        "gene_validity",
        "clinical_assertion",
        "gwas_effect",
        # 0.7 (RM194/RM200) — AlphaGenome's per-gene expression effects, same fact class: a model's
        # predicted direction is a value the service publishes identically to everyone. Written by
        # `alphagenome expression`, which is the half that matters.
        "expression_effect",
        # 0.8 (RM333/RM236) — the Open Targets lane's three tables, same fact class: a locus-to-gene
        # score, a colocalisation and a VEP consequence are values the release publishes identically to
        # everyone. Each is written by `opentargets enrich`, which also writes the lane's `gwas_effect`
        # row when it fills RM239's posterior on `gwas_effects.csv`.
        "locus_to_gene",
        "colocalisation",
        "consequence",
        # 0.8 (RM331) — the computed LD pair behind a proxy-measured study, same fact class: an r² from
        # a public reference panel is a value the reference computes identically for everyone. Written by
        # `ld-pairs`, from Ensembl's pairwise LD.
        "ld_pair",
        # 0.8 (RM379) — the clinical-significance calls `clin_sig_authority_calls.csv` records per
        # authority, same fact class: a ClinVar or PubMind call is a value the source publishes
        # identically to everyone. Written by `enrich` with the concordance record, for each authority
        # a call row names that was consulted.
        "clin_sig_authority_call",
        "annotation",
    }
)

# What `ld_pairs.csv.status` says about a (proxy, lead, panel) pair (RM331). Closed: each member is an arm
# the `ld-pairs` pass reaches, and only `resolved` carries a number. The CONSTANT carries the lane's name
# (`@a-lane-local-vocabulary-may-not-shadow-a-schema-one`), so it cannot be imported in place of
# `VALID_RESOLUTION_STATUS`. One member is shared with it, `resolved`, in the same sense (the source
# answered with the fact); `not_found` is deliberately not reused, because Ensembl's `200 []` is not
# "absent" but below its floor or not in LD, unknown which (`not_reported`), and its 400 is about an id
# (`rsid_unknown`). Read a `status` together with the table it sits in.
VALID_LD_PAIR_STATUS: frozenset[str] = frozenset(
    {
        "resolved",
        "not_reported",
        "rsid_unknown",
        "ancestry_mixed",
        "ancestry_unstated",
        "lead_has_no_rsid",
    }
)

# VEP's impact classes (RM236), the closed set `consequences.csv.impact` carries. Closed (Principle 6)
# because VEP's own documentation defines exactly these four and every annotator that reports an impact
# reports one of them; a fifth would be a different scale, not a new member.
VALID_IMPACTS: frozenset[str] = frozenset({"HIGH", "MODERATE", "LOW", "MODIFIER"})

# What the right-hand study of a colocalisation measured (RM333), as Open Targets 26.09 spells it.
# Recommended, not closed: a source may add QTL kinds between releases, and a
# closed set would make the next release unloadable.
RECOMMENDED_QTL_STUDY_TYPES: frozenset[str] = frozenset({"eqtl", "sqtl", "pqtl", "tuqtl", "sceqtl", "gwas"})

# `effect_measure` is intentionally NOT a closed vocabulary (kept permissive so PGS-Catalog
# `weight_type` additions survive). The recommended values describe known scales without restricting the field.
#
# **Lives here rather than in `spec.py`, where it was defined until 0.6**, because `gwas.py` binds the
# same vocabulary and a fact-table module importing the authored-DSL module to reach a shared
# constant is the wrong direction of dependency. `spec.py` re-exports it, the same backward-compat
# pattern `VALID_CLIN_SIG` and `VALID_DIRECTIONS` already use, so no importer had to change.
#: Null effect on each recommended scale. NR names no scale, so it supplies no comparison.
EFFECT_MEASURE_NULLS: dict[str, float | None] = {
    "OR": 1,
    "HR": 1,
    "RR": 1,
    "beta": 0,
    "log(OR)": 0,
    "log(HR)": 0,
    "NR": None,
}
RECOMMENDED_EFFECT_MEASURES: frozenset[str] = frozenset(EFFECT_MEASURE_NULLS)

# ── The 0.8 `StudyRow` batch (PROPOSAL_0_8_PT2 §3 items 11–15) ──────────────────────────────────
# What `StudyRow.sample_size` counts (RM325). A parental-lifespan study counts LIVES, two parents per
# genotyped participant, so "N = 1,012,240" is not the number of people genotyped, and a sample size
# with no unit beside it is refused (`@weight-has-no-unit`). Closed: a third unit is a new member.
VALID_SAMPLE_UNITS: frozenset[str] = frozenset({"individuals", "lives"})

# Which outcome a study measured (RM326): longevitymap v2's twelve phenotype classes, spelled as v2's
# requirements spell them (`FAMILIAL`, `MR`, `BIOMARKER`, never the long forms v2 also uses). OPEN,
# because three real studies fit none of them: a token outside the set is kept and draws
# `phenotype_class_unrecognized`, which catches a second spelling without refusing a new class. The
# trait term cannot stand in for it: measured on 2026-11-04, it separates 0 of the 12 classes in real
# rows, and OBA_VT0005372 alone covers at least four.
RECOMMENDED_PHENOTYPE_CLASSES: frozenset[str] = frozenset(
    {
        "EXTREME_SURVIVAL_CC",
        "PARENTAL_LIFESPAN",
        "OWN_SURVIVAL",
        "VIABILITY_AF",
        "HEALTHSPAN",
        "MULTIVARIATE_AGEING",
        "FAMILIAL",
        "DISEASE_DEPLETION",
        "RARE_BURDEN",
        "EVOLUTIONARY",
        "MR",
        "BIOMARKER",
    }
)

# The outcome strip (PT2 §3 item 10, RM326): which recommended phenotype class marks a locus's outcome
# cell as STUDIED on `weights.parquet` (`outcome_healthspan`, `outcome_lifespan`, `outcome_exceptional`).
# A format constant over the recommended classes. v2's requirements §5.1 names the three cells (healthy
# years / length of life / reaching very old age) and states no class map, so this is PT2's: every class
# not listed — MULTIVARIATE_AGEING, the annotation-only classes, any token outside the twelve — maps to
# no cell. A cell is true when a supporting study row of a mapped class exists and null otherwise, never
# false: a locus with no study of an outcome is untested, not "no effect".
OUTCOME_STRIP_CELLS: dict[str, str] = {
    "HEALTHSPAN": "healthspan",
    "PARENTAL_LIFESPAN": "lifespan",
    "OWN_SURVIVAL": "lifespan",
    "EXTREME_SURVIVAL_CC": "exceptional",
    "FAMILIAL": "exceptional",
}

# The 1000 Genomes superpopulation codes (RM328): the ancestry a study was measured in, and — with
# `multi` added — the ancestry a PGS was trained in (`pgs.VALID_TRAINING_ANCESTRY` is derived from this,
# so the five codes are one vocabulary, not two). Closed. A multi-ancestry study lists its codes rather
# than writing `multi`. NOT `RECOMMENDED_ANCESTRY_GROUPS` below, which is gnomAD's population list and a
# different axis (see the note beside it); a sub-superpopulation cohort (Ashkenazi, Finnish) stays in the
# free-text `population` beside the code.
VALID_SUPERPOPULATIONS: frozenset[str] = frozenset({"AFR", "AMR", "EAS", "EUR", "SAS"})

# Whose age a study row's band (`age_min`/`age_max`) is (RM329): the participant's own, or a parent's,
# which is how a parental-lifespan study bands its estimates (Timmers 2019's 40–60, 60–80, 80+). Closed.
# The event the age is taken at was cut on 2026-11-04 (no v2 row bands on anything but death).
VALID_AGE_OF: frozenset[str] = frozenset({"participant", "parent"})

# Which way the effect allele moves the MEASURED TRAIT — the GWAS Catalog's `betaDirection` (RM90).
#
# **Not `VALID_DIRECTIONS`, and the separation is structural rather than stylistic.** That vocabulary
# is protective|risk|neutral|unknown and states a *clinical* judgement; this one states the sign of a
# beta. Increasing a trait may be good, bad or neither — increasing HDL and increasing LDL are both
# `increase` — so a field carrying both axes would be exactly the overloading Principle 5 forbids, and
# the anti-pattern `state` is being unwound for. The source keeps them apart; so do we.
VALID_EFFECT_DIRECTIONS: frozenset[str] = frozenset({"increase", "decrease"})

# What the *acquirer* declared about their intended use when the data was fetched. A third orthogonal
# axis (Principle 5), never folded into the strictness `mode`: `mode` is a claim about how hard to
# fail, this is a claim about who is using the data and why. `unstated` is the honest default — the
# tooling must not assert a purpose on the user's behalf — and is distinct from `non_commercial`,
# which is a declaration actually made.
VALID_DECLARED_USE: frozenset[str] = frozenset({"unstated", "non_commercial", "commercial"})

# ── Resolution status (0.5; the source-independent resolution table) ────────────────────────────
# Closed vocabulary (Principle 6) for a `ResolutionRow`'s outcome. `not_found` is the resolution
# analogue of the binning tables' mandatory `unresolved` sentinel: it records "a source was consulted
# and the locus is genuinely absent", distinct from a variant that was never attempted (row absent).
# `ambiguous` marks a query that resolved to something the resolver could not disambiguate to a single
# locus (rare — a one-to-many rsid is expanded to distinct rows instead, so it is not `ambiguous`).
VALID_RESOLUTION_STATUS: frozenset[str] = frozenset({"resolved", "not_found", "ambiguous"})

# ── Placement verdict (0.8, RM267) ───────────────────────────────────────────────────────────────
# What a second authority answered about a `ResolutionRow`'s placement, beside `placement_witness`
# naming which one was asked. Three answers; an empty cell is the fourth state, nobody was asked.
# There is no `different_event` member on purpose: a placement two authorities disagree about is
# withheld, so that answer never reaches a written row.
#
# * `same_event`  — the witness places the same event (one VRS id, or one left-aligned spelling) for every
#                   ALT the row lists.
# * `undecided`   — the witness placed it in another spelling and nothing this run held could settle
#                   whether the two are one event (no sequence: an offline run). Never agreement.
# * `unplaced`    — the witness was asked and some ALT this row lists has no placement by it, so the row
#                   does not read as confirmed: one witness only. The verdict is over **every** ALT at the
#                   locus, never one allele (`placement.compare_placements`, RM493): a multi-allelic row
#                   whose witness holds the allele a module is about but not another ALT reads `unplaced`
#                   (HFE's `rs1800562` at 6:26092913 G>A,T, which ClinVar holds as G>A only).
VALID_PLACEMENT_VERDICTS: frozenset[str] = frozenset({"same_event", "undecided", "unplaced"})

# ── Authored-event verdict (0.8, RM375) ──────────────────────────────────────────────────────────
# Whether the coordinate a module authored for a subject spells the same event as the locus a link
# resolved it to, judged by the enricher against the reference genome and written on the locus's row.
# A separate axis from `placement_verdict` (who else places the rsID): this one compares the module's
# own cells with the answer. Written only where the two spellings differ; an empty cell is either
# "identical, nothing to judge" or "never judged" (a table written before 0.8), which the compiler
# tells apart by comparing the cells.
#
# * `same_event`      — the authored coordinate is another spelling of the locus's event (an indel
#                       anchored elsewhere inside its repeat, a padded substitution).
# * `different_event` — the reference was read, or the event is a substitution, and the authored
#                       coordinate lies outside every spelling of the event on the locus's contig. A Y
#                       coordinate at the pseudoautosomal partner of an X locus, with the same `ref`,
#                       reads `different_event` too: the same place on the other contig, which is no
#                       respelling the compiler can fill and which a GRCh38 analysis set does not call,
#                       so the compiler names it as that twin and the X spelling to author (RM492).
# * `undecided`       — nothing this run held could settle it: no reference read (an offline run), a
#                       symbolic allele, a repeat longer than the read window. Never agreement.
VALID_AUTHORED_EVENT_VERDICTS: frozenset[str] = frozenset({"same_event", "different_event", "undecided"})

# ── Frequency status (0.5.1) ────────────────────────────────────────────────────────────────────
# Closed vocabulary (Principle 6) for a `FrequencyRow`'s outcome. It borrows two members from the
# resolution table above and adds a third, because an allele-frequency source has one more way to
# answer than a coordinate lookup does:
#
# * `resolved`     — the source served counts for this allele.
# * `not_found`    — the source was asked and does not have this allele. A **fact** about a locus the
#                    source does cover: absent from the callset means absent from those samples.
# * `not_covered`  — the source does not cover this locus **at all**, so it has no answer to give and
#                    none can be inferred. gnomAD v4 is the motivating case: it excludes the Y
#                    pseudoautosomal region from its callset outright (probed 2026-08-04 — X PAR1
#                    640000-641500 serves 880 variants, the same interval on Y serves none), so
#                    recording an expanded Y-PAR row as `not_found` asserted an absence that was never
#                    established. That is the `None` ≠ `False` rule: an unknown may not be written down
#                    as a negative.
#
# `not_covered` rather than `unchecked`, which is this codebase's word for a question that was never
# put (`acmg.py`: the row named no gene, the list could not be reached). This is the stronger and more
# specific statement — the source was consulted, and its scope excludes the locus, so the answer is
# unknowable *from this source* rather than merely unobtained.
#
# `ambiguous` is deliberately absent: a frequency row names one allele in one population, so there is
# nothing for a source to be ambiguous between.
VALID_FREQUENCY_STATUS: frozenset[str] = frozenset({"resolved", "not_found", "not_covered"})

# Closed vocabulary (Principle 6) for what dbSNP currently says about an authored rsID. Provenance,
# not a resolution fact — see `ResolutionRow.rsid_status` for why it stays out of the fact set.
#
# **`withdrawn` is real but currently unreachable from the live API, and that is deliberate.** An rsID
# *withdrawn* after a mapping or clustering error (`rs11273140`) and one *never assigned*
# (`rs2000000000`) return byte-identical responses from `esummary`, `esearch` and Ensembl alike, so the
# automated check reports `absent` for both and its message names the two readings without choosing.
# The member is kept anyway for two reasons: a curator who has established the retraction by hand can
# record it in `resolution.csv` and have the tooling honour it, and a future source (a historical dbSNP
# dump, or an endpoint that starts exposing the distinction) can start producing it without a
# vocabulary change — which Principle 3 would otherwise make a one-way door.
#
# The two states are **not interchangeable in severity**: `absent` has benign causes (a very new rsID,
# API lag, a typo) and refuses only under `strict`, while `withdrawn` is a repudiation of the variant
# itself — the annotation resting on it may be worthless — and refuses in **both** modes when nothing
# places the id. A withdrawn id that a resolution row still places warns in both modes instead
# (`rsid_retracted_but_placed`, RM546, D13): the retraction is drift in a source, never a property that
# may split the modes.
VALID_RSID_STATUS: frozenset[str] = frozenset({"live", "merged", "absent", "withdrawn"})

# What a `provenance_quote`/`provenance_regex` was matched against. The distinction is load-bearing
# rather than descriptive: a **hit** is conclusive from either source, but a **miss** is only
# conclusive against fulltext — an abstract that does not contain the phrase says nothing about the
# body. Collapsing the two would let "not in the 200-word abstract" read as "not in the paper". And a
# fulltext miss is conclusive only when the article explicitly has no supplementary files (RM496): a
# quote may sit in a supplement the pass never searched, so unknown withholds as "has some" does.
# supplement means a wider search: the body and every file, so its misses settle too.
VALID_QUOTE_SOURCE: frozenset[str] = frozenset({"fulltext", "abstract", "supplement"})

# How the literature pass's fulltext question ended for one article (RM258). Three answers the two
# clients used to fold into one `None`: the text was **retrieved**; the article has no copy either
# service will serve (**absent**: a 404, BioC's "no result" body, or no PMCID at all), which is
# permanent; or the request never got an answer (**unreachable**: a 5xx or a transport failure),
# which is transient and is asked again on the next run. A null cell on a row is the fourth reading,
# *not asked*: a row with no quote to check, or one written before the column existed. **retired**
# (RM361) is a request answered HTTP 410: the service retired the route, so nothing was learned about
# the article; it is asked again, and it answers once the enricher reads the service's new route.
# Only a 404 and BioC's recorded "no result" body are `absent`: a 429, any other 4xx, and a 200 that
# does not parse are `unreachable`.
VALID_FULLTEXT_STATUS: frozenset[str] = frozenset({"retrieved", "absent", "unreachable", "retired"})

# ── The clinical-significance concordance record (0.7, RM130) ───────────────────────────────────
#
# Two vocabularies, and the *separation* is the design (Principle 5). A single set naming the
# authority inside the member — `clinvar_only`, `pubmind_only` — was drafted and failed a stress test
# at five authorities: one field was carrying two axes, "do the authorities agree with each other" and
# "where does the authored call sit", so a third source needed a third member and five needed every
# subset. Split, both sets are five members at N=2 and five at N=5, and *which* authority spoke is
# data in `clin_sig_authority_calls.csv` rather than a member name.
#
# Whether the authorities that were consulted agree **with each other**. Says nothing about the
# module's own call — that is the other axis.
#
#  * `concordant`  — two or more spoke, every one of them lands in the same camp, none was unreachable.
#  * `discordant`  — two or more spoke and they do not. Establishable even with an unreachable sibling:
#                    `unknown AND false` is `false` under Kleene, so a disagreement already seen is not
#                    unseen by a source that could not be asked.
#  * `single`      — exactly one spoke, all others were asked and had no record. One opinion is not
#                    agreement, and recording it as `concordant` would claim a corroboration nobody gave.
#  * `none`        — every authority was asked and none has a record for this subject. A fact about the
#                    archives, not an unknown: they were consulted.
#  * `unchecked`   — at least one authority could not be consulted at all and what the rest said leaves
#                    the question open. The third state beside asked-and-absent, and the reason a
#                    run with no snapshot never reports agreement.
VALID_AUTHORITY_CONCORDANCE: frozenset[str] = frozenset(
    {"concordant", "discordant", "single", "none", "unchecked"}
)

# Where the module's own `clin_sig` sits relative to the authorities that spoke. Camp-level, the same
# coarseness the cross-check itself uses: `pathogenic` against `likely_pathogenic` is a difference of
# confidence within one conclusion, not a position against it.
#
#  * `matches_all`  — at least one authority spoke and every one of them is in the authored camp.
#                     Requires the set to be closed, so an unreachable authority yields `unchecked`.
#  * `matches_some` — some agree and some do not. Establishable under an unreachable sibling, because
#                     both halves are witnessed by authorities that did speak.
#  * `matches_none` — authorities spoke and not one is in the authored camp. Needs the set closed for
#                     the same reason `matches_all` does.
#  * `absent`       — the module states no clinical call for this subject, so there is no position to
#                     take. Distinct from disagreeing with everyone.
#  * `unchecked`    — the relation could not be established, because an authority could not be asked
#                     and what the rest said does not settle it on its own.
#
# **Nothing here resolves a split.** With five authorities in a 2/3 disagreement, lexicographic
# precedence and majority give different winners, and choosing between them needs a weighting model
# this workspace has declined to invent three times. So the position is a relation to the *set*,
# computable with no weights and true at any topology, and a consumer holding its own model computes
# what it likes from the detail rows.
VALID_AUTHORED_POSITION: frozenset[str] = frozenset(
    {"matches_all", "matches_some", "matches_none", "absent", "unchecked"}
)

# What one authority did when it was consulted about one subject — the per-row half of the record.
#
#  * `recorded`  — the authority has a classification here, and `clin_sig` carries it.
#  * `no_record` — the authority was consulted and has nothing at this subject. An established
#                  absence, which is why it can make the concordance `none` rather than `unchecked`.
#  * `unchecked` — the authority could not be consulted at all (no snapshot provisioned, or one that
#                  is present and not queryable). Nobody-asked, the third state, and the one that
#                  must never be read as agreement.
#
# `clin_sig` is empty on both non-`recorded` states: an unknown is withheld, never negated.
VALID_AUTHORITY_CALL_STATUS: frozenset[str] = frozenset({"recorded", "no_record", "unchecked"})

# ── The verification attestation (0.6, RM45) ────────────────────────────────────────────────────
# Which question a recorded check put. **Closed, and audited once here rather than grown ad hoc**: a
# free-string key would recreate the failure RM44 documents one level down — the enricher writing one
# spelling, a registry another, and a consumer substring-matching the difference — and a name is
# permanent within a major (Principle 3), so the set is fixed now against everything that could
# plausibly join it.
#
# The membership rule is one question: **does this compare something the module ASSERTS against what
# a source says?** That is what a consumer means by "was anything verified", and it is what keeps the
# axis single (P5). The set was audited against every pass in the tier — the table at the top of
# ENRICHER.md plus the compiler's own cross-checks — rather than written from memory, and the audit
# moved it twice, which is the argument for doing it once and completely:
#
# * `pgx_evidence_level` and `rsid_coordinate_agreement` were **missing**. Both are real
#   authored-vs-source comparisons that ship today (`clinpgx.enrich_clinpgx` → `EvidenceConflict`,
#   which is also the only enricher cross-check that raises under `strict`; and
#   `resolver._check_rsid_coord_consistency`, which is the enricher's half of the pair the compiler's
#   `resolution._verify` checks — one question, two tiers, so one name).
# * `gene_disease_validity` has **no emitter yet** and is kept on the `withdrawn` precedent: a member
#   exists for a case its emitter has not reached, and adding one later is legal while adding it *late*
#   means the release that needs it has no name to write. Note precisely what this is *not* a member
#   for — 0.6's `enrich_gene_validity` **records** ClinGen/GenCC verdicts into a derived table and
#   compares nothing authored, so it does not emit this. The member is for a future pass that checks an
#   authored gene/phenotype pair against those verdicts.
# * `genome_build_agreement` gained its emitter in the same release: `grch37.diagnose_wrong_build`
#   compares an authored coordinate against the other assembly, and the compiler's offline
#   `_check_build_coordinates` asks the cheap half of the same question.
# * `dataset_currency` was added in 0.7 (RM85) and passes the membership rule on a row whose subject
#   is unusual: the thing the module asserts is `SourceRow.dataset` — *these rows came from that
#   release* — and the source is asked which release it publishes now. A recorded claim against what
#   a source says, so it is a check; contrast the recording passes below, which write down a source's
#   answer and compare nothing.
#
# It deliberately **excludes** the ClinVar assertion tier, whose own docstring says it "records what
# ClinVar says and adjudicates nothing" — a member for it would let a manifest report a check where no
# question was put, the exact confusion this block exists to end. `frequencies.csv`,
# `gene_metrics.csv` and the article-licence columns are the same class and have no member either.
#
# **Every member says on its own line what puts it, or that nothing does (RM72).** Two members are
# reserved — a member with no emitter is legitimate on the `withdrawn` precedent above, and the defect
# was that only one of the two said so, which is how a headline count of unreachable members read
# wrong. **Deliberately no total in this prose**: it said "two of the seventeen" while the set grew,
# and a number in a comment is a registry nothing iterates (`@registry-completeness`). The reserved
# ones are the members whose comment says RESERVED, and counting them is a `grep`.
# A comment per member, and it is free: the emitter is the first thing a reader
# asking "was this check run" needs, and it is the first thing to rot when a pass moves.
VALID_VERIFICATION_CHECKS: frozenset[str] = frozenset(
    {
        # ── wired: `enrich` writes these at the end of its run ──
        #
        # **No count here** (RM221). This read "these six" while `enrich` wrote eight — the block was
        # arithmetically true of itself and false about `enrich`, because `published_refutation` and
        # `evidence_status_currency` are filed under the heading below with `— \`enrich\`` beside
        # them. Membership is right; what drifted is the sentence. That is the same failure
        # `verification.py`'s docstring records having corrected three times, and
        # `test_verification_record.py` guards the *membership* equality rather than any block's
        # arithmetic — so a number here is a claim nothing walks. The enricher asserts this block
        # against `enrich._verification_records` instead.
        "hla_allele_assignment",  # RM350: authored HLA names against a tagged IPD release — `enrich`
        "reference_allele",  # authored `ref` vs the actual reference sequence — `enrich`
        "rsid_currency",  # authored rsID vs dbSNP (live / merged / absent) — `enrich`
        "clinical_significance",  # authored `clin_sig` vs ClinVar's own, allele-exactly — `enrich`
        "rsid_coordinate_agreement",  # an authored rsID+coordinate PAIR vs the reference — `enrich`
        "placement_agreement",  # the placement one authority gives an rsID vs a second loaded
        #   authority's (ClinVar, ClinVar-GKM) — `enrich` (RM267). A
        #   disagreement withholds the rsID's rows.
        "genome_build_agreement",  # authored coordinates vs the declared assembly — `enrich`
        "dataset_currency",  # a recorded `SourceRow.dataset` vs the release that source
        #   publishes NOW — `enrich`. The subject is the module's own
        #   claim about where its rows came from, which is why this is a
        #   check and not a recording pass: it compares something the
        #   module asserts against what the source says.
        "variant_impact_agreement",  # a module's variants vs AlphaGenome's AVI scores —
        #   `alphagenome check` (RM193). Its own member rather than a
        #   second writer of `reference_allele`: the Atlas answers the
        #   REF question too, and letting one registry's outage write a
        #   skip against another's check is exactly what
        #   `@one-registrys-outage-may-not-speak-for-another` forbids.
        # ── wired: one command each ──
        "citation_existence",  # an authored `pmid`/`doi` vs PubMed and Crossref — `literature`
        "citation_identifier",  # an authored `doi` vs the registry's own for that PMID — `literature`
        "provenance_quote",  # `provenance_quote`/`provenance_regex` vs the text — `literature`
        "allele_function",  # authored `function_status` vs PharmVar and CPIC — `pgx`
        "pgx_evidence_level",  # authored `evidence_level` vs ClinPGx's own — `clinpgx check`
        "vrs_allele_id",  # a recorded `ga4gh:VA.…` vs the re-minted one — `vrs mint`
        "acmg_secondary_findings",  # authored `acmg_sf` vs the published SF gene list — `check-acmg`
        "gene_symbol_currency",  # authored `gene` vs HGNC approved / previous — `check-identifiers`
        "trait_currency",  # authored `trait_efo_id` vs OLS4 (obsolete + replacement) — `check-identifiers`
        "gene_locus_agreement",  # the row's `gene` vs the chromosome its variant sits on — `check-identifiers`
        "pgs_accession_currency",  # an authored `pgs_id` vs the PGS Catalog's own record for it —
        #   `check-identifiers`. The Catalog answers 200 with `{}` for a
        #   never-assigned id AND for a malformed one, so the check reads
        #   the body; the verdict is about the accession, never the status.
        "scoring_digest",  # the bound score pin against the harmonized Catalog terms
        "pgs_metadata_agreement",  # authored `training_ancestry`/`training_cohort` vs the score
        #   record's `ancestry_distribution`/`samples_training` —
        #   `check-identifiers`. Its own member rather than a second
        #   finding under the line above: currency asks whether the id
        #   still names a score, and this asks whether two cells beside it
        #   still match. Two questions, two subjects, so two records.
        "repeat_band_agreement",  # an authored `repeat_alleles.csv` band table vs a published
        #   repeat-locus catalogue's bands — `check-repeat-bands`.
        #   Reports and never repairs: the corpus has one module the
        #   catalogue agrees with and one it is a band coarser than, and
        #   the format does not arbitrate between its own authorities.
        "literature_coverage",  # which papers a variant–literature index holds for a module's
        #   alleles, and AT WHICH TIER — `litvar coverage`. Allele-
        #   resolved, position-only and absent are three outcomes, and a
        #   position-level answer to an allele-level question is recorded
        #   as such rather than reported as the allele's.
        "regulator_label_agreement",  # authored gene/allele/drug claims vs the drug-label annotations
        #   five regulators publish — `clinpgx check-labels`. Named for
        #   the labels rather than for any one agency, because the file
        #   carries five and baking an authority into a published key is
        #   the mistake RM134 caught in `ClinSigConflict` before it
        #   shipped. Reports at two join tiers, allele and gene, and
        #   never escalates under `strict`.
        "published_refutation",  # an authored `direction` against the refutations CIViC publishes
        #   — `enrich`, folded in when a CIViC snapshot is available, the
        #   same way the ClinVar `clin_sig` leg is. Two findings under one
        #   record because they share a subject *set*: the source asserts
        #   and refutes, or the source has only ever refuted and the module
        #   asserts anyway. Never escalates under `strict` — a source
        #   disagreeing with itself is not an authoring error — and the
        #   record names its `status_basis`, because on the `accepted`
        #   basis the class is empty by construction.
        "evidence_status_currency",  # a recorded `StudyRow.confidence` — a curation status a
        #   citing source published when the row was drafted — against
        #   what that source says about the same item NOW: accepted
        #   since, rejected since, or a citation added since. `enrich`,
        #   for the CIViC citations `civic citations` recovers from the
        #   API. A sibling of `dataset_currency` and deliberately not
        #   the same member: that one asks which release a table came
        #   from, this one asks whether a per-item judgement has moved,
        #   and the two currency findings stay apart. Never escalates
        #   under `strict` — a source re-curating is not an authoring
        #   error.
        # ── RESERVED: no emitter, deliberately. Adding one later is legal; adding the *name* late
        #    would leave the release that needs it with nothing to write (the `withdrawn` precedent).
        "gene_disease_validity",  # RESERVED — see the bullet above: `enrich_gene_validity` RECORDS
        #   ClinGen/GenCC verdicts into a derived table and compares
        #   nothing authored, so it does not emit this. The member is for
        #   a future pass that checks an authored gene/phenotype pair.
        "dosage_sensitivity",  # RESERVED — `enrich_dosage_sensitivity` is the same shape: it
        #   records ClinGen's haplo/triplo curation into `gene_metrics.csv`
        #   and no model carries an authored dosage claim to compare it
        #   against. The member is for the pass that gains one.
    }
)

# Why a check did not run. Closed for the same reason the names above are, and for one more: backfill
# triage branches on *why*, so prose here would relocate the substring matching rather than end it.
# The human sentence travels **beside** the key (`VerificationRecord.detail`), never instead of it —
# `clinical.tautology_reason` already writes a good one and stays exactly as it is.
#
# `not_requested` and `offline` are different facts about the same absence and must not be merged: one
# is a caller's choice, the other a capability the run did not have, and only the second is cleared by
# re-running with egress. `tautology` is S4's case — a check whose inputs share a source cannot fail,
# and reporting its zero is the misinformation the skip exists to prevent. `not_permitted` is
# `licensing.check_declared_use`'s outcome and is deliberately its own member: a check skipped because
# a source's terms bar the fetch is cleared by a *declaration*, not by egress or by a flag, so folding
# it into `offline` would send a reader looking for a network problem that does not exist.
# The same rule gives `no_credential` its own member (RM689). Supplying the missing credential
# clears that skip even when the run already had egress and permission to ask.
#
# The set is the union of how the passes already spell their own skips (`skipped_offline`,
# `no_snapshot`, `unusable_snapshot`, `unchecked`, ClinPGx's licensing `skipped`), mapped onto one axis
# — which is the whole point: those six spellings are what a consumer would otherwise have to learn.
VALID_VERIFICATION_SKIPS: frozenset[str] = frozenset(
    {
        "not_requested",  # the caller switched this check off
        "offline",  # the check needs egress and the run had none
        "no_credential",  # the run did not supply a needed credential, or the source rejected it
        "no_client",  # the check needs a client the run could not load or was not given
        "no_reference",  # no snapshot / sequence / list was provisioned to compare against
        "unreachable",  # the source was asked and never answered (a failed request, not a no)
        "retired",  # the source answered HTTP 410: it retired the endpoint asked, cleared by an upgrade
        "nothing_to_check",  # the module carries no row this check applies to
        "tautology",  # the module was drafted from the very source the check reads (S4)
        "unsupported",  # this tier cannot put the question for these rows (e.g. an unbuilt assembly)
        "not_permitted",  # a source's terms bar the fetch under the declared use (`check_declared_use`)
    }
)

# Whether a check's witness was independent of what it checked (RM292, 0.8). Derived on
# `VerificationRecord` from its `checked_source` and `witness_source`, never typed: the same source on
# both sides is `self_consistent`, two different ones are `independent`, and either side unstated
# withholds the value (`None`). Named for its axis rather than `verdict`, which stays free for an
# outcome (passed / failed) a later release may want on the same record. `tautology` above is the
# skip a check takes when it would be self-consistent AND cannot fail; this is what a check that ran
# says about its witness.
VALID_VERIFICATION_INDEPENDENCE: frozenset[str] = frozenset(
    {
        "independent",  # the witness is a different source from the one the checked values came from
        "self_consistent",  # the checked values came from the witness itself — agreement proves nothing
    }
)

# The `checked_source` spelling for values the module's author wrote, as opposed to values a run
# established are a copy of some named source. A reserved spelling in an open field, like `global`
# among the ancestry groups: a source key is a licence-table name and none is spelled this way.
AUTHORED_SOURCE: str = "authored"

# ── Ancestry groups for the frequency table (0.5) ───────────────────────────────────────────────
# An OPEN, seeded vocabulary in the `RECOMMENDED_AUTHOR_KINDS` idiom — deliberately NOT a closed
# `frozenset` + rejecting validator, even though Principle 6 makes closed the default. The reason is
# that `frequencies.csv` must stay **source-independent**: it is shaped for allele frequencies in
# general, and gnomAD is only the first producer. TOPMed, ALFA, and 1000G label their groups
# differently, and a closed set would make each of those an additive vocabulary bump — turning a
# source swap into a schema change. What makes a label interpretable is not membership here but the
# row's `dataset` column, which names the release the label belongs to.
#
# Seeded with gnomAD v4's ancestry groups plus `global` (the whole-dataset row, which gnomAD
# reports under a bare empty id). Unknown labels are normalized and kept, not rejected.
RECOMMENDED_ANCESTRY_GROUPS: frozenset[str] = frozenset(
    {
        "global",  # the whole dataset — every source has this row, however it spells it
        "afr",  # African / African-American
        "ami",  # Amish
        "amr",  # Admixed American
        "asj",  # Ashkenazi Jewish
        "eas",  # East Asian
        "fin",  # Finnish
        "mid",  # Middle Eastern
        "nfe",  # Non-Finnish European
        "sas",  # South Asian
        "remaining",  # v4's name for what v2 called `oth` — individuals not assigned above
    }
)
# This is NOT `pgs.VALID_TRAINING_ANCESTRY` and must never be merged with it. Those are 1000G
# superpopulation codes describing *which cohort a PGS was trained on* — a property of a score's
# provenance and portability. These describe *whose alleles were counted* in a reference database.
# Two different axes that happen to share three letters; merging them would be the `state`-overloading
# mistake in new clothing.

# Emission order for the frequency table (Principle 7: deterministic ordering is load-bearing). The
# source returns groups in an order it never promises to keep — and, probed live, returns duplicates —
# so the writer imposes this order instead of preserving the server's. `global` leads because it is
# the row a reader wants first; the rest are alphabetical, which needs no justification and cannot
# drift. A label outside this list sorts after all of them, alphabetically, so an unseeded source's
# groups are still emitted deterministically.
POPULATION_ORDER: tuple[str, ...] = (
    "global",
    "afr",
    "ami",
    "amr",
    "asj",
    "eas",
    "fin",
    "mid",
    "nfe",
    "remaining",
    "sas",
)


# A well-formed ancestry-group label: a lowercase token that survives a CSV cell and a group-by.
POPULATION_PATTERN: re.Pattern[str] = re.compile(r"^[a-z0-9_]+$")


# ── Module authorship (RM14; docs/USE_CASES.md §5a) ─────────────────────────────
# A contribution's `role` is a small, stable, CLOSED vocabulary (Principle 6): what a contributor did
# to *this version*.
VALID_AUTHOR_ROLES: frozenset[str] = frozenset({"created", "edited", "audited", "reviewed"})
# A contributor's `kind` is an OPEN, multi-valued tag set — a *recommended seed* keyed for consumer
# faceting (route scrutiny by author-kind), but authors may coin new tags as AI topologies proliferate,
# so unknown tags are kept, not rejected (like `flags`). Facets:
#   • human, a rising ladder of assurance: `human` → `human_expert` → `human_certified`
#     (a medically / board-certified expert, e.g. a clinical geneticist);
#   • ai, plus a scale/topology tag: `ai` with `agent` | `team` | `swarm`.
# There is deliberately **no `hybrid` tag** — it was rejected as non-explicit (hybrid *what* — a human
# + a small model, or a certified expert + a SOTA swarm?). A joint contribution is expressed by two
# entries (a human and an ai), each with its own `kind`, so the mix is always spelled out.
RECOMMENDED_AUTHOR_KINDS: frozenset[str] = frozenset(
    {"human", "human_expert", "human_certified", "ai", "agent", "team", "swarm"}
)
# The `actionability` axis's vocabulary. **CLOSED and enforced** — `VariantRow._validate_actionability`
# is `check_vocab(v, VALID_ACTIONABILITY, "actionability")`, so a non-member is rejected.
#
# This comment used to say "the field is not built yet, so this is not enforced", which stopped being
# true when `VariantRow.actionability` shipped in 0.4.0 and was the third place that drift had been
# written down: `reference.py` once filed the axis under `open_recommended`, and `base.vocabulary`'s
# own docstring listed this set as one of the open ones. Closedness is the property a consumer acts
# on, so a comment claiming the opposite is worse than silence (RM225).
#
# Round-2 Q9 extended the round-1 seed with `descriptive` (a large fraction of findings are
# self-knowledge / no-action — an explicit "none", not forced into `actionable`) and `modifiable`
# (lifestyle-actionable, distinct from clinical `actionable`).
VALID_ACTIONABILITY: frozenset[str] = frozenset(
    {"actionable", "preventable", "pharmacogenomic", "incurable", "reproductive", "descriptive", "modifiable"}
)
#: The name this set shipped under, kept as a working derived alias (P3: anything superseded stays
#: readable inside the major). `_SEED` read as "suggestions you may extend", which is what the
#: validator refuses; new code should use `VALID_ACTIONABILITY`.
ACTIONABILITY_SEED: frozenset[str] = VALID_ACTIONABILITY


#: The cell a generated template writes where a human must decide the value. A *value* sentinel,
#: not a marker column: replacement happens one row at a time, so a half-filled file keeps failing on
#: exactly the rows still to do, and an author never has to delete a header column. Deliberately not
#: `MeasureBinRow.unresolved` — that sentinel means "the measurement is absent at read time" and is
#: designed to COMPILE, while this one must never compile. Two opposite lifecycles on one field would
#: be the overloaded-axis anti-pattern (CONSTITUTION P5).
TEMPLATE_PLACEHOLDER: str = "<<REPLACE>>"


def reject_template_placeholders(data: object, *, what: str = "row") -> object:
    """A `mode="before"` guard: refuse any cell still carrying `TEMPLATE_PLACEHOLDER`.

    Runs *before* field coercion so an unreplaced stub in a typed column (`start: int`, a closed
    vocabulary, the genotype grammar) is diagnosed as an unfilled template rather than as
    "Input should be a valid integer" — the author is told what to do, not what pydantic wanted.

    This tightens validation: a module carrying the literal string `<<REPLACE>>` in a free-text cell
    would now be invalid. Recorded deliberately rather than slipped in; the token is chosen so no
    curated prose contains it."""
    hits = sorted(_placeholder_paths(data, prefix=""))
    if hits:
        raise ValueError(
            f"unreplaced template placeholder {TEMPLATE_PLACEHOLDER!r} in {what}: "
            f"{', '.join(hits)}. Replace the value, or delete the row if you do not need it."
        )
    return data


def _placeholder_paths(data: object, *, prefix: str) -> list[str]:
    """Dotted paths of every placeholder cell, recursing into nested blocks and lists.

    Recursive because `module_spec.yaml` nests (`module.title`, `authorship[0].who`) and its inner
    blocks are plain `BaseModel`s, not `AuthoredModel`s — so they carry no guard of their own and a
    top-level-only scan would let a scaffolded `module:` block through."""
    found: list[str] = []
    if isinstance(data, dict):
        for key, value in data.items():
            found.extend(_placeholder_paths(value, prefix=f"{prefix}.{key}" if prefix else str(key)))
    elif isinstance(data, (list, tuple)):
        for index, value in enumerate(data):
            found.extend(_placeholder_paths(value, prefix=f"{prefix}[{index}]"))
    elif isinstance(data, str) and data.strip() == TEMPLATE_PLACEHOLDER:
        found.append(prefix or "<value>")
    return found


#: Columns that are real *somewhere* — on a generated table of the DSL, or (`tradeoff`) only on a
#: parquet the compiler writes — and so are a plausible confusion rather than a typo, keyed to what to
#: do instead. A name in here earns a specific diagnosis on a model that does
#: not declare it, exactly as a reserved name does — `extra="forbid"`'s generic "extra inputs are not
#: permitted" is a dead end for a column an author reached for *because* they had seen it elsewhere
#: (S17: a plausible name, rejected, with the reason discoverable only by reading the models).
#:
#: Kept as prose rather than as a cross-model registry, deliberately: `base` cannot import `spec`/`pgx`
#: to ask which models declare a name (the import cycle the vocabulary markers exist to avoid), and a
#: hand-kept list of models would be the drift this module keeps removing. A per-name sentence about a
#: stable table role does not go stale the way a column list does.
MISPLACED_COLUMN_REASONS: dict[str, str] = {
    "source": (
        "is recorded on GENERATED tables only — resolution.csv, frequencies.csv, gene_metrics.csv and "
        "literature.csv, where a pass names the link that answered. A hand-authored fact table has no "
        "such column by design: a curated annotation's provenance is the module's, not a per-row link. "
        "To declare a source you read by hand, add a ROW to sources.csv (whose own `source` column is "
        "the subject of the row, and is what the licence gate and manifest.sources join on)"
    ),
    # RM327 (0.8): reserved from 2026-11-03 until the compile computed it, then moved here, because it
    # is real on a generated table and still never authored.
    "tradeoff": (
        "is a verdict the compiler computes, a column of meta_resolved.parquet: true when one "
        "allele-bearing meta.csv member has a `protective` per-trait row and a `risk` per-trait row "
        "(each a one-member meta.csv row with `trait_efo_id` and `direction`). A hand-set cell could "
        "disagree with the rows it summarises, so no table authors it. Write each trait's judgement as "
        "its own meta.csv row instead; `direction: contested` means the sources disagree about the "
        "sign, which a trade-off is not"
    ),
}


def reject_misplaced(data: object, declared: Iterable[str], what: str) -> object:
    """A `mode="before"` guard naming a column that is real elsewhere in the DSL but not on this model.

    Sits between `reject_reserved` (a name no model has, held against a future release) and
    `extra="forbid"` (an unknown or misspelled name). `declared` is the model's own field names, so a
    model that genuinely carries the column — `FrequencyRow.source` — is never touched, and the check
    cannot drift out of step with the models the way a second name list would."""
    if isinstance(data, dict):
        fields = frozenset(declared)
        hits = sorted(k for k in data if k in MISPLACED_COLUMN_REASONS and k not in fields)
        if hits:
            reasons = "; ".join(f"{h!r} {MISPLACED_COLUMN_REASONS[h]}" for h in hits)
            raise ValueError(f"column(s) not authored on a {what}: {reasons}.")
    return data


def reject_reserved(data: object) -> object:
    """A `mode="before"` guard for every authored model, layered *on top of* `extra="forbid"`.

    `extra="forbid"` already rejects any unknown column, but treats a reserved name and a random/typo'd
    one identically (the generic "extra inputs are not permitted"). This guard runs first and, when the
    raw input carries a reserved-namespace column (`RESERVED_NAMES_0_4`), raises a *specific* error
    stating what the name is reserved for and that a future release may claim it — so `reference_db`
    fails differently from `xyzzy`. (It said `caller` until 2026-08-12, which had stopped being true:
    `caller` was *dropped* from the reserved set rather than built, so it takes the generic message like
    any other stray column, and the example claimed a diagnosis the code no longer produces.) That is
    the reserved list's build-time (author/compile-time) value:
    reserved ≠ arbitrary at the point of failure, not merely in a published dictionary. A misspelled or
    genuinely-unknown column still falls through to `extra="forbid"`'s generic message (a hint to check
    the field list). Non-mapping input passes through untouched (pydantic handles it)."""
    if isinstance(data, dict):
        hits = sorted(k for k in data if k in RESERVED_NAMES_0_4)
        if hits:
            reasons = "; ".join(
                f"{h!r} {RESERVED_NAME_REASONS.get(h, 'an anticipated future axis')}" for h in hits
            )
            raise ValueError(
                f"reserved column name(s), not authorable fields: {reasons}. Reserved against the "
                f"one-way door (CONSTITUTION P3/P5) — a future release may claim them; do not author "
                f"them into a module. (Reserved now: {sorted(RESERVED_NAMES_0_4)}.)"
            )
    return data


def split_field_pointer(value: str) -> list[tuple[str | None, str]]:
    """A pointer cell → its `(namespace, key)` atoms, in authored order.

    `|` is *alternation between fields* (try the first, fall back to the next) and never indexing, so
    a cell yields one atom per alternative. `namespace` is `None` for a bare key, which means
    **unqualified** — an honest absence, not a default: the whole point of RM53 is that guessing the
    namespace converts *unstated* into a *stated* answer, and it would be wrong for the very first
    module that used the column."""
    atoms: list[tuple[str | None, str]] = []
    for part in value.split("|"):
        head, sep, tail = part.partition("/")
        if sep and head in VCF_NAMESPACES:
            atoms.append((head, tail))
        else:
            atoms.append((None, part))
    return atoms


def vcf_field_number(namespace: str | None, key: str) -> str | None:
    """The `Number` the VCF spec reserves for this field, or `None` when it is not knowable here.

    Three-valued, and the third value is the common one. A qualified pointer is looked up directly.

    A **bare** key splits on whether it is a known collision. For a key only one namespace reserves,
    the bare form is not ambiguous at all — no INFO table defines `GQ` — so the single entry is the
    answer. For a colliding key both namespaces have to be in the table *and* agree: `AD` is `R`
    either way, so its cardinality is settled even though its meaning is not, while `CN` is `A` under
    INFO and `1` under FORMAT and has no answer until the pointer says which. `AF` is the case that
    makes the distinction load-bearing — the spec reserves `INFO/AF` and does **not** reserve
    `FORMAT/AF` (which every caller nevertheless emits), so reading the one known entry as the bare
    key's cardinality would answer a question about a field the spec never described.

    Anything the reserved tables do not carry (a caller's own key, `REPCN`) is unknown, and unknown
    withholds: asserting a cardinality for a field this tier has never seen described would be a
    source convention wearing a fact."""
    if namespace is not None:
        return VCF_FIELD_NUMBER.get(f"{namespace}/{key}")
    known = [
        VCF_FIELD_NUMBER[f"{ns}/{key}"] for ns in sorted(VCF_NAMESPACES) if f"{ns}/{key}" in VCF_FIELD_NUMBER
    ]
    if key in VCF_COLLIDING_KEYS and len(known) < len(VCF_NAMESPACES):
        return None
    return known[0] if len(set(known)) == 1 else None


def is_multi_valued_number(number: str | None) -> bool:
    """Whether a `Number` code describes a value list rather than a single value.

    `0` is a Flag (present or absent) and `1` is a scalar; everything else — `A`, `R`, `G`, `P`, `.`
    and the fixed counts `2`/`4` — returns more than one value, so a pointer at it names a list and
    not a number.

    **The return is a bare `bool` on purpose, and the tri-state is preserved by the caller's action
    rather than by this signature.** The sentence here used to read "`None` (unknown) is **not**
    multi-valued: withhold, never negate, and never accuse", which promised three outcomes from a
    total function that has two — a reader taking it at face value would look for a `None` this can
    never return (RM225). What actually holds: the sole caller
    (`compiler._vcf_pointer_warnings`) uses this as `if is_multi_valued_number(number):` to decide
    whether to *raise* a warning about an unselected element, so `False` there means **withhold the
    warning** — and withholding is exactly the right move on an unknown cardinality. Answering
    `False` for an unknown is the withhold, not a negation of it. The input is already three-valued
    (`vcf_field_number` returns `None` for unknown) and the two states this collapses call for the
    same action, so the narrowing happens at the point where it is safe.

    If a future caller ever needs to tell *unknown* from *scalar*, it must read `vcf_field_number`'s
    answer directly rather than widening this to `bool | None` — the collapse is the contract here,
    not an accident."""
    return number is not None and number not in {"0", "1"}


def validate_field_token(value: str | None, field_name: str) -> str | None:
    """Validate a **VCF field-name pointer**: a key, optionally namespace-qualified, optionally
    `|`-alternated (`FORMAT/REPCN`, `INFO/DP|FORMAT/DP`, `CN|DS`).

    The grammar is what keeps such a column a *pointer* and not an expression — no operators, no
    whitespace, no code — which is what lets Principle 1 (declarative, data-not-code) hold while a
    module still says where in a VCF its quantity, its callability signal or its confidence floor
    lives.

    Two widenings landed in 0.6, both strictly additive (P3 — every cell that validated before still
    validates and still means the same thing):

    * **The namespace qualifier** (RM53). A VCF field is identified by namespace *and* name, and the
      two reserved-key tables collide on `DP`, `AD`, `ADF`, `ADR`, `MQ`, `AF` and — new in 4.4 — `CN`.
      A bare key stays legal and keeps meaning *unqualified*; the compiler warns when an unqualified
      one is a known collision, which is what stops the bare spelling from looking like a decision.
    * **The spec's own key charset** (RM61). A dot is legal inside a key and `1000G` is a legal key,
      both reserved by name; the previous grammar refused them while claiming to describe VCF field
      names.

    The namespace is matched case-sensitively, unlike the `-`/`_` slip `match_vocab` absorbs: `INFO/`
    and `FORMAT/` are how every VCF header, every spec table and `bcftools` spell it, so there is no
    established lowercase spelling for an author to slip into.

    Shared by `binning.MeasureBinRow.source_field` (the measured quantity),
    `spec.VariantRow.callable_from` (the callability signal) and `spec.VariantRow.quality_from` (the
    field the `min_quality` floor is stated against), so it lives on `AuthoredModel` rather than being
    copied per model."""
    if value is not None and not SOURCE_FIELD_PATTERN.match(value):
        raise ValueError(
            f"{field_name} must be a VCF field-name pointer — a key, optionally qualified by its "
            f"namespace and optionally |-alternated (e.g. REPCN, FORMAT/REPCN, CN|DS, "
            f"INFO/DP|FORMAT/DP) — a pointer, not an expression, got: {value!r}. A namespace prefix "
            f"is one of {sorted(VCF_NAMESPACES)} followed by '/'."
        )
    return value


def match_vocab(value: str, vocab: frozenset[str]) -> str | None:
    """The vocabulary member `value` names, treating `-` and `_` as the same separator.

    **A hyphen where an underscore goes is the most common slip in a hand-written cell**, and this
    format's whole premise is that the DSL is authorable by a human. `--use non-commercial` was
    already accepted by the enricher CLI, which normalized the separator on its way in, while the
    identical string in a `licensing.csv` cell was refused — so the surface an author learns the
    vocabulary from taught a spelling the file rejected.

    Both directions are tried rather than one, and the exact value first: no vocabulary in this
    schema carries a hyphenated member today, but trying the value as written before swapping means a
    future one cannot be broken by this function. A swap can never be ambiguous either — it would take
    two members differing *only* in their separators, which would be two spellings of one thing.

    Returns the canonical member (so the stored cell is always the declared spelling), or `None` when
    the value names nothing. Widening what a field accepts, never narrowing: every value that
    validated before still validates, which is what keeps this Principle 3-legal.
    """
    if value in vocab:
        return value
    for candidate in (value.replace("-", "_"), value.replace("_", "-")):
        if candidate in vocab:
            return candidate
    return None


@overload
def check_vocab(value: str, vocab: frozenset[str], field_name: str) -> str: ...


@overload
def check_vocab(value: None, vocab: frozenset[str], field_name: str) -> None: ...


def check_vocab(value: str | None, vocab: frozenset[str], field_name: str) -> str | None:
    """Validate an optional categorical against a closed `frozenset` vocabulary (Principle 6).

    Passes `None` through (absent = unknown), and canonicalizes a `-`/`_` separator slip to the
    declared member (see `match_vocab`). The message format matches the pre-refactor per-field
    validators exactly (`<field> must be one of [...], got: <value>`)."""
    if value is None:
        return None
    matched = match_vocab(value, vocab)
    if matched is None:
        raise ValueError(f"{field_name} must be one of {sorted(vocab)}, got: {value!r}")
    return matched


def validate_trait_ids(value: str | None, field_name: str = "trait_efo_id") -> str | None:
    """Validate a multi-valued CURIE cell: each `[,;|]`-split token must be an ontology CURIE."""
    if value is None:
        return value
    for tok in MULTI_SEP.split(value):
        tok = tok.strip()
        if tok and not TRAIT_ID_PATTERN.match(tok):
            raise ValueError(
                f"{field_name} tokens must be ontology CURIEs like EFO_0004340 / MONDO:0005265, got: {tok!r}"
            )
    return value


def validate_allele(value: str | None, field_name: str = "allele") -> str | None:
    """Validate an optional allele: a nucleotide string (`^[ACGT]+$`, case-insensitive), or a
    symbolic/structural allele carrying its length (`<DEL:1500>`, `<CNV:TR:30>`) since 0.6 (RM5).

    A grammar change affects every field whose validator calls `validate_allele`, including
    `HaplotypeRow.allele` and `VariantRow.effect_allele`. Search for `validate_allele(` to find
    all affected fields before changing the grammar. A written count went stale in both
    `alleles.py` and CLAUDE.md before RM5.

    A *lengthless* symbolic allele passes here and is refused later, by the compiler. That split is
    forced, not chosen: rejecting it at load makes the row fail to parse, which is fatal in **both**
    modes, and the decided behaviour is a warning-and-drop under `best_effort`. So the schema says
    what the DSL can spell and the compiler says what makes a usable rulebook.

    **A symbolic allele's record is anchored as VCF 4.4 anchors it** (§1.6.1, item 4): the row's
    `start` is the padding base *before* the event and its `ref` is that base, so a `<DEL:1>` removing
    the base at P is written at P - 1 (S222). Nothing here or downstream checks that anchor, and nothing
    normalises a symbolic allele: it has no sequence to left-align or to mint a VRS id from, so it is
    keyed and matched as written. A deletion at a known position is spelled out in bases instead
    (SCHEMAS.md, the allele grammar).
    """
    if value is None or ALLELE_PATTERN.match(value):
        return value
    if parse_symbolic_allele(value) is not None:
        return value
    # The message names the length convention without claiming *this* validator enforces it — it does
    # not, deliberately (see the docstring), and the compiler is what refuses a lengthless one. An
    # author reading this is being rejected on the *type*, so telling them the full spelling here is
    # what stops the second rejection one command later.
    raise ValueError(
        f"{field_name} must be nucleotides (e.g. A, G, AC) or a symbolic/structural allele whose "
        f"first-level type is one of {sorted(SYMBOLIC_ALLELE_TYPES)} — the length belongs inside the "
        f"token (<DEL:1500>, <CNV:TR:30>), and a compile refuses one that states none. "
        f"Got: {value!r}"
    )


def validate_rsid(value: str | None) -> str | None:
    """Validate an optional dbSNP identifier (`rs<digits>`)."""
    if value is not None and not RSID_PATTERN.match(value):
        raise ValueError(f"rsid must match rs<digits>, got: {value!r}")
    return value


def population_sort_key(population: str) -> tuple[int, str]:
    """Deterministic sort key for an ancestry group: seeded groups in `POPULATION_ORDER`, then the
    rest alphabetically. Total and stable for any label, which is what the open vocabulary needs."""
    try:
        return (POPULATION_ORDER.index(population), "")
    except ValueError:
        return (len(POPULATION_ORDER), population)


def normalize_population(value: str) -> str:
    """Fold an ancestry-group label to its canonical form: stripped, lowercased, and a bare/empty
    label mapped to `global` (which is how gnomAD reports the whole-dataset row)."""
    token = (value or "").strip().lower()
    return token or "global"


def validate_population(value: str) -> str:
    """Validate an ancestry group against the OPEN seeded vocabulary.

    Enforces only that the label is a non-empty, well-formed token — membership in
    `RECOMMENDED_ANCESTRY_GROUPS` is a recommendation, not a gate (see the comment beside it). A
    label that is merely unfamiliar is kept, because the next source will bring its own naming; one
    that is *malformed* (empty, padded, or carrying a separator that would break a CSV cell or a
    group-by) is rejected, because that is a data error rather than a new source's naming.
    """
    if not value or value != value.strip():
        raise ValueError(f"population must be a non-empty label without padding, got: {value!r}")
    if not POPULATION_PATTERN.match(value):
        raise ValueError(
            f"population must be a lowercase token (letters, digits, underscore) — recommended: "
            f"{sorted(RECOMMENDED_ANCESTRY_GROUPS)}, got: {value!r}"
        )
    return value


def validate_finite(value: float | None, field_name: str) -> float | None:
    """Reject a non-finite float (`NaN`/`inf`). A `NaN` breaks round-trip equality (`NaN != NaN`
    makes `needs_upgrade`/idempotency checks oscillate) and serialises to the non-reloadable cell
    `"nan"`; an authored measure is always a finite number. Passes `None` through."""
    if value is not None and not math.isfinite(value):
        raise ValueError(f"{field_name} must be a finite number, got: {value!r}")
    return value


def canonical_double(value: float | None, field_name: str) -> float | None:
    """Store one finite IEEE-754 double, including one spelling for either sign of zero."""
    validate_finite(value, field_name)
    return 0.0 if value == 0.0 else value


# ── What a release changed about compiled output (RM126) ────────────────────────────────────────
# Principle 3, as amended 2026-08-21, lets a corrected derivation ship in any release but never
# *silently*: each release declares its corrections, readable offline and without recompiling. These
# two vocabularies are the machine keys of that declaration; `release_records.py` holds the table
# and the pure function over it.
#
# The axes are the **kinds of movement** a recompile can produce, separated because a consumer acts
# on each differently. `parquet_bytes` moving is a cache invalidation. `content_signature` moving is
# a permanent global duplicate-content claim that only a purge frees, so it is an answer to fail
# loudly on rather than merely to act on. `manifest_fields` moving is an index going stale with
# *both* hashes byte-identical — the case no existing surface could see, and the whole reason the
# record exists.
#
# `warnings` is a member and is deliberately OUTSIDE the set that drives a recompile
# (`release_records.RECOMPILE_DRIVING_AXES`). `compilation.warnings` is a published manifest field,
# so folding it into `manifest_fields` would report *a manifest field changed* on essentially every
# module in a release that reworded a message, and a registry acting on that mints an immutable
# PATCH across a whole catalogue for prose. It cannot simply join `compilation.compiled_at` in the
# excluded set either, because a **new** warning can be a real signal — hence its own declared axis.
VALID_RELEASE_OUTPUT_AXES: frozenset[str] = frozenset(
    {
        "parquet_schema",  # a parquet gained, lost or retyped a column
        "parquet_bytes",  # the compiled bytes moved (`artifact.digest` / a per-file hash)
        "content_signature",  # the authored-content identity moved — the loud one
        "manifest_fields",  # a published manifest field moved, the excluded set aside
        "warnings",  # `compilation.warnings` moved; NOT a recompile driver, see above
    }
)

# Whether a value we published was **wrong** or merely **absent** — the half no diff can compute.
# `stats.genes` was wrong (a star-allele module published `[]` while 1,332 of its rows named a gene);
# `curator` was absent (RM120 added the column, and no earlier artifact could have carried it). The
# two look identical to a differ, and only the person who fixed the bug knows which it was.
# `toolchain` (RM352, 0.8) is the third answer: nothing was wrong and nothing was absent — the bytes
# moved because the recorded toolchain (`manifest.compilation.toolchain`, RM342) did, content unchanged.
# polars 1 → 2 is the case: the parquet footer names the polars that wrote it. Legal on `parquet_bytes`
# only, and the release gate accepts it only when a sweep with the compiler held fixed backs it.
VALID_RELEASE_CHANGE_KINDS: frozenset[str] = frozenset({"correction", "addition", "toolchain"})


# ── What a warning IS, and whether an author can clear it (RM131) ────────────────────────────────
# `warnings` on a `ValidationResult`/`CompilationResult`/`ClosureResult` — and the published
# `manifest.compilation.warnings` — is a flat list of sentences. A 190-row module returned roughly
# 14 kB of them, and every document on both sides of this seam tells an author that warnings on a
# green run are the real output, which is only followable if the output can be read.
#
# Two axes, and they are separate (Principle 5) because they answer different questions:
#
#   * `VALID_WARNING_CODES` — *what is this finding?* One member per finding kind, so
#     `warnings_summary` can say `{"rsid_expanded_to_multiple_loci": 9, "module_not_closed": 1}`
#     without a consumer parsing prose. A member is named for the finding, never for the function
#     that builds it: a code derived from an emission site would be renamed by a refactor, and a
#     published key is permanent within a major under Principles 3 and 6.
#   * `CARRIED_WARNING_CODES` — *can the author do anything about it?* The subset naming a limit of
#     this tier or of a source, which no edit to the spec directory can remove. That includes
#     re-running the enricher: a derived sidecar is part of the spec, so "run `enrich`" clears a
#     finding and keeps it out of this set. `_carried_vrs_warnings` in the compiler is the shape this
#     generalises — its own docstring says of those lines that "none of them is fixable by an
#     authored edit at all".
#
# One code carries one remediation. Where two sentences are cleared by the same edit they share a
# code and the sentence says which cell (the weight-sign pair, the orphan fact tables); where
# the edit differs they do not (a VCF pointer collision is qualified, an unselected element is given
# a rule).
#
# This set is a one-way door. Adding a member is additive and minor-legal; removing or re-spelling one
# is not, so a new emission site takes an existing code where the finding is the same and earns a new
# one only where it is genuinely a new kind.
#
# **"Minor-legal" is a claim about the WRITER, and the qualifier matters.** The vocabulary is closed
# and `Compilation.warnings_summary` validates its keys, so a consumer pinned to an older
# `just-dna-format` will REFUSE a manifest carrying a code added after their pin — `read_manifest`
# raises rather than ignoring the key. That is the standing consequence of every closed vocabulary on
# a published field in this package (`VerificationRecord.check` and `VALID_VERIFICATION_CHECKS` are the
# shipped precedent, same shape, same cost), and Principle 6 chooses it over an open set on purpose:
# an inspectable vocabulary is what makes a value comparable at all. Stated here rather than left for
# somebody to discover, because "additive" reads as "nobody has to do anything" and it does not — a
# consumer reading manifests from newer compilers upgrades the schema package with them.
#
# Every emission site must name a member: `findings.classify` refuses a part-classified channel rather
# than bucketing the remainder, because a summary that silently omits findings is worse than no summary
# at all. It withholds — an empty pair — for a caller holding plain prose, which is what keeps the
# public result models accepting `warnings=["..."]` as they did in 0.6.
VALID_WARNING_CODES: frozenset[str] = frozenset(
    {
        # ── spec directory and module_spec.yaml ──
        "table_file_misplaced",  # an authored table sitting in `derived/`, read from nowhere
        "table_file_near_miss",  # a stray file one edit from a table name — probably a typo
        "sidecar_spelling_deprecated",  # a machine-written sidecar under a superseded filename
        "module_version_coerced",  # `module.version` was read as SemVer from another spelling
        "panel_block_deprecated",  # `panel:` is deprecated in 0.6 and removed at 1.0
        "panel_unmatched_not_requested",  # a `panel_provenance` unmatched gene that was never requested (RM265)
        "panel_unmatched_has_rows",  # a `panel_provenance` unmatched gene that has rows in variants.csv (RM265)
        "log_file_not_shipped",  # a file under `logs/` that discovery leaves behind, with why (RM337)
        "logo_magic_mismatch",  # the logo lacks the leading bytes its extension requires (RM764)
        # ── coordinates and the genome build ──
        "missing_species",
        "missing_genome_build",
        "unknown_genome_build",  # no known assembly has this spelling
        "non_grch38_variant_keys",  # VRS identity is GRCh38-only, so rows are coordinate-keyed
        "contig_ploidy_undecidable",  # chrom=Y on a build with no pseudoautosomal table here
        "contig_ploidy_mismatch",  # a two-allele genotype on a contig that is not diploid
        # ── resolution ──
        "resolution_disabled",  # `--no-resolve` switched off an injected table that exists
        "resolution_not_injected",  # nothing was injected, so unpositioned rows stay unresolved
        "resolution_off_primary",  # GRCh38 loci outside the primary assembly in resolution.csv (RM707)
        "resolution_skipped_cross_build",  # resolution is GRCh38-bound and this module is not (RM15)
        "positional_identity_contradicted",  # a positional row's authored identity the table disagrees with
        "haplotype_multiple_bases",  # one haplotype states alternative bases in defining rows
        "haplotype_site_without_ref",  # a definition omits a site whose reference base is missing
        "positional_rows_unjoinable",  # positional rows with no chrom+start, so they join by rsID only
        "rsid_currency_disagrees",  # live dbSNP places an id the history snapshot lists as unsupported
        "rsid_retracted_but_placed",  # the coordinate remains usable after a dbSNP withdrawal
        "rsid_served_without_placement",  # eutils serves the id without a GRCh38 placement
        "rsid_unresolved",  # an rsID the resolution table does not place
        "rsid_without_resolution_label",  # coordinate-authored rows the table knows no rsID for
        "rsid_expanded_to_multiple_loci",  # one authored row became several, because the source says so
        "unplaced_mirrored_genotype",  # an unplaced call spells both an insertion and its deletion
        "rsid_genotype_reads_as_two_events",  # the same genotype spells an insertion and a deletion at one site
        "rsid_ambiguous_one_variant",  # duplicate dbSNP labels on one position-authored variant
        "rsid_ambiguous",  # the table marks the rsID ambiguous; the pick is a pick
        "rsid_coordinate_disagrees",  # an authored rsID+coordinate pair the table contradicts
        "rsid_placements_disagree",  # one rsID placed two ways by two subjects of one table (RM374)
        "locus_hosting_undecidable",  # whether a locus can host the genotype could not be decided
        "locus_cannot_host_genotype",  # a locus contradicts the authored genotype and was dropped
        "rsid_no_hosting_locus",  # no position filled: loci contradict the genotype or are all claimed
        # ── VRS ──
        "vrs_id_unverifiable",  # a recorded `ga4gh:VA.` this tier cannot recompute
        "vrs_coverage_incomplete",  # alleles in resolution.csv that carry no VA at all
        "vrs_version_differs",  # a VA minted under a VRS minor other than the pinned one (RM304)
        # ── variants.csv coherence ──
        "state_direction_disagree",  # one row states opposite effect directions
        "clin_sig_opposite_sign",  # clinical call opposite an effect or a legacy flag on the row
        "weight_sign_disagrees_with_effect",  # `weight`'s sign contradicts `state` or `direction`
        "genotype_allele_not_at_locus",  # a genotype names an allele the locus does not carry
        "effect_allele_not_at_locus",  # `effect_allele` is not among the locus's alleles
        "genotype_coverage_gap",  # a site states two or more genotypes and misses one
        "conclusion_names_other_genotype",  # a conclusion naming another genotype and never its own (RM308)
        "quality_floor_inverted",  # RETIRED in 0.8 (RM313): stated the spec backwards; see below
        "qual_floor_on_reference_evidence",  # a QUAL floor on a row decided from a reference record (RM313)
        "missing_allele_marker_in_alts",  # `.` in `alts` — VCF's no-alternate marker, not an allele
        "vcf_pointer_key_collision",  # a pointer key INFO and FORMAT both define
        "vcf_pointer_unselected_element",  # a pointer at a multi-valued field with no element rule
        "composite_gene_cell",  # a single-valued `gene` cell that looks like a list
        "symbolic_allele_unusable",  # a symbolic allele this format cannot apply; the
        #   sentence says whether the row is dropped, fatal, or kept until 1.0 refuses it
        "symbolic_deletion_spellable",  # the reference spells the deletion at the stated anchor
        # ── binning tables ──
        "bin_tiling_inferred",  # the tiling was read off the data rather than declared
        "bin_tiling_contradicted",  # a declared `quantised` grid the data does not sit on
        "bin_coverage_gap",  # no bin covers an interior stretch of the measure axis
        "bins_ungrounded",  # a threshold with no studies.csv row and no bin `pmid`
        "measure_field_fractional",  # whole-number bins over a field that carries fractions
        "measurement_spans_bins",  # a measurement whose interval straddles a boundary (RM56)
        "deprecated_bin_modifier",  # a bin column deprecated in 0.6 and removed at 1.0
        # ── PGx tables ──
        "hla_allele_deleted",  # IPD records a withdrawal and its reason
        "hla_allele_not_assigned",  # no assignment at this resolution in the pinned release
        "star_allele_undefined",  # a star allele used but never defined in haplotypes.csv
        "diplotype_definitions_identical",  # diplotype rows naming haplotypes defined identically
        "diplotype_phase_ambiguous",  # diplotype rows indistinguishable without phase
        # ── studies and literature ──
        "variant_without_study",  # an authored variant that no studies.csv row names
        "study_variant_orphan",  # a studies.csv row naming a variant the module does not carry
        "duplicate_study_citation",  # two study rows on one (variant, pmid)
        "p_value_encodings_disagree",  # `p_value` and `p_value_num` are two readings of one number
        "study_effect_direction_disagrees_with_size",  # direction and estimate point opposite ways
        "study_effect_units_disagree",  # supporting studies state different units after whitespace folding
        "study_effect_allele_not_at_locus",  # a study's `effect_allele` is not among the resolved alleles
        "phenotype_class_unrecognized",  # a study's `phenotype_class` outside the recommended set (RM326)
        "population_without_ancestry",  # a study states population text without an ancestry code (RM557)
        "breed_on_human_module",  # a study states a breed on a module that is human (RM687)
        "paired_field_half_stated",  # a stated column whose advisory companion is empty
        "citation_not_in_pubmed",  # a `pmid` PubMed has no record of
        "citation_not_open_access",  # Europe PMC serves an abstract and marks the paper non-OA
        "literature_row_uncited",  # a literature row nothing in the module cites — kept in the CSV
        "quote_is_title",  # a literal quote matches a known title or a whole-word excerpt
        "quote_title_unknown",  # a literal quote has no usable title to compare
        "quote_counter_stale",  # missing row, wrong count, stale or absent locator or override digest
        "quoted_article_license_restrictive",  # a quote from an article whose licence forbids sale
        # ── sources and licensing ──
        "source_row_unused",  # a sources.csv row no table in this module uses
        "source_terms_unrecorded",  # a source the fact tables cite with no sources.csv row
        "declared_license_disagrees",  # the module's licence and its sources report differently
        # ── the injected fact tables ──
        "derived_rows_of_another_species",  # a derived source does not cover this module’s taxon
        "derived_row_orphan",  # a fact row about something no variant in the module names
        "fact_rows_contradict",  # two rows under one merge key stating different values (RM275)
        "faf95_exceeds_frequency",  # a 95% CI lower bound above its own point estimate
        "oe_lof_outside_interval",  # a point estimate outside the interval published beside it
        "oe_lof_disagrees_with_counts",  # obs/exp and `oe_lof` are one quantity and they differ
        "clin_sig_contradicts_frequency",  # a pathogenic call above the BA1 frequency threshold
        "clin_sig_concordance_contested",  # the concordance record names subjects still unanswered
        # ── gene-disease validity currency (RM108) ──
        "gene_validity_superseded",  # a later curation of the same claim replaced an earlier one
        "gene_validity_currency_undecidable",  # several curations of one claim and nothing orders them
        # ── the overlay (overrides.csv) ──
        "overlay_update_unmatched",  # an `update` naming a row the target table does not carry
        "overlay_update_target_unreachable",  # an `update` naming a row no artifact of this module can carry
        "overlay_answer_vindicated",  # a contested subject the authorities have since agreed on
        "overlay_targets_missing_table",  # an overlay correcting a table this module does not carry
        "overlay_rows_suppressed",  # rows removed by a `suppress`, invisible in the build product
        # ── the meta-table (meta.csv, 0.8) ──
        "scoring_digest_unpinned",  # the author can pin the materialized Catalog terms
        "scoring_digest_mismatch",  # the Catalog terms differ from the pinned fingerprint
        "catalog_term_overrides",  # authored terms replace, add to or remove Catalog terms
        "multiple_counted_alleles_at_site",  # dosages at one site are dependent
        "altered_score_reference_withheld",  # the effective model has no published calibration
        "model_term_strand_ambiguous",  # an A/T or C/G scoring term with no effect_allele_frequency to orient it
        "match_rate_floor_deprecated",  # pgs.csv states match_rate_floor; weight_coverage_floor replaces it (D15)
        "meta_count_unreachable",  # fewer distinct authored variants than the rule needs
        "meta_selector_matches_nothing",  # a meta member that matches no row of its table — a typo
        "meta_member_allele_ambiguous",  # a bare-locus member on a direction row whose rows disagree on effect_allele
        "meta_member_drug_disagrees",  # a drug-scoped meta row whose member reaches rows about another drug
        # ── cited section facts (0.16, RM648 and RM763) ──
        "trait_category_unused",  # no annotation row uses the report section
        "period_prevalence_missing_population",  # no cell names the observation period
        "condition_source_terms_unknown",  # no commercial verdict for a named condition source
        # ── structural-variant extents (sv_extents.csv, 0.15, RM688) ──
        "sv_extent_describes_nothing",  # an extent row whose allele no variant or haplotype row carries at that variant
        # ── keys (RM543, D9) ──
        "duplicate_row_by_spelling",  # two rows of a pre-0.8 table that are one key spelled two ways; refused at 1.0
        # ── verification and closure ──
        "verification_two_copies",  # an attestation under two legal spellings; neither is preferred
        "verification_unreadable",  # a `verification.json` that could not be read
        "verification_stale",  # an attestation that no longer describes these bytes
        "verification_findings_recorded",  # a check recorded a disagreement with a source
        "module_not_closed",  # nothing in the module says authoring is finished
        "closure_discarded_unreadable_record",  # `close` replaced a record it could not read
    }
)

#: Members of `VALID_WARNING_CODES` that nothing emits any more, each with the reason (RM313). A code
#: stays in the vocabulary after it is retired, because removing a member is a major change and
#: published manifests carry it; a reader pinned to any 0.x version keeps validating them. Declared
#: rather than exempted, so "in the vocabulary but emitted nowhere" is a stated state that the
#: emission-site walk and the scenario corpus both subtract, never an oversight either can hide.
RETIRED_WARNING_CODES: dict[str, str] = {
    "quality_floor_inverted": (
        "RM57 stated VCF QUAL backwards: it said a high QUAL on a reference record means probably "
        "variant, and QUAL there is the confidence in the reference call. Replaced in 0.8 by "
        "qual_floor_on_reference_evidence (RM313)."
    ),
}

# The subset an author cannot clear. Membership is a claim about REMEDIATION, not about severity:
# the compiler warns in both modes for its members here and for most codes outside this set.
# A citation lookup reports a source fact as info, with the same limit on what an author can change.
#
# The rule, stated once so a new member is decided rather than guessed: a code is carried when the
# finding names a limit of this tier (the compiler will never fetch a reference sequence, VRS
# identity is GRCh38-only, the format has no reading for a measurement that spans a boundary) or a
# fact of a source (dbSNP maps this rsID onto four loci), so the only thing an author can do with it
# is read it. Everything else — including every "re-run the enricher" finding, because a derived
# sidecar is part of the spec directory — is actionable, and a consumer gets that set by subtracting
# this one from `warnings`.
#
# `verification_findings_recorded` is the member most worth arguing, and it is carried on purpose: a
# recorded finding is a disagreement between the module and an archive, the archive is the stale side
# often enough that this never fails a build, and no edit to the spec clears the number sitting in
# `verification.json`. It is a question put to a human, not work owed.
CARRIED_WARNING_CODES: frozenset[str] = frozenset(
    {
        "non_grch38_variant_keys",
        "resolution_skipped_cross_build",
        "contig_ploidy_undecidable",
        "rsid_expanded_to_multiple_loci",
        "rsid_currency_disagrees",  # a later live placement is a change at the source
        "rsid_retracted_but_placed",  # the coordinate remains usable after a dbSNP withdrawal
        "locus_hosting_undecidable",
        "vrs_id_unverifiable",
        "vrs_coverage_incomplete",
        "measurement_spans_bins",
        "citation_not_open_access",
        "verification_findings_recorded",
        # RM108's pair. Both are facts of a SOURCE — ClinGen re-curated, or ClinGen published two
        # curations of one claim without enough to order them — and no edit to the spec directory
        # clears either. The only repair available to an author is deleting a row, which would
        # falsify the record rather than fix it, so this is a question put to a reader and not work
        # owed. Same reasoning that carries `verification_findings_recorded` next door.
        "gene_validity_superseded",
        "gene_validity_currency_undecidable",
    }
)

#: Derived by subtraction rather than restated, so a code added to `VALID_WARNING_CODES` without a
#: deliberate carried decision lands here — the safe default, since claiming a finding is unclearable
#: when it is not tells an author to stop looking at the one they could have fixed.
ACTIONABLE_WARNING_CODES: frozenset[str] = VALID_WARNING_CODES - CARRIED_WARNING_CODES

# ── What an error IS (RM378) ─────────────────────────────────────────────────────────────────────
# `errors` on a `ValidationResult`/`CompilationResult`/`ClosureResult` is a list of sentences, and a
# consumer grading a spec told one refusal from another by its wording (S129, S213). Each member
# here names one refusal, so `errors_summary` can count them without a consumer parsing prose. The
# rules are the warning codes' (RM131), unchanged: a member names the FINDING, never the function
# that builds it; one member carries one remediation, so two sentences cleared by the same edit share
# it and the sentence says which cell; and the set is a one-way door within the major (Principles 3
# and 6). A code used once is fine where its fix is its own.
#
# **A warning raised to an error by `strict` keeps its warning code** (`ladder.LadderFinding`), so an
# `errors_summary` key comes from either set, and the two sets share no member. `row_rejected` is
# the one member covering pydantic's own messages: every row a row model refused, whatever the
# column; the sentence says which column and why.
#
# No catch-all member, for RM131's reason: a summary with a bucket for the unclassified looks
# complete while omitting what nobody classified. An emission site that cannot name its refusal is
# a defect the registry guard over the source finds.
#
# Not in the manifest: a failed compile writes none, so no reader of a published artifact meets one.
VALID_ERROR_CODES: frozenset[str] = frozenset(
    {
        # ── spec directory and module_spec.yaml ──
        "spec_dir_missing",  # the path given is not a directory
        "not_utf8",  # module_spec.yaml or a spec table cannot be decoded as UTF-8
        "module_spec_missing",  # no module_spec.yaml in the spec directory
        "module_spec_malformed",  # module_spec.yaml does not parse into a mapping (bad YAML, empty, a scalar)
        "module_spec_rejected",  # a module_spec.yaml field the model refuses; the sentence names the key
        "species_disagrees_with_build",  # `species` is not the taxon `genome_build` belongs to
        "species_without_genome_build",  # a non-human `species` with no `genome_build` to read rows on
        "no_recognized_table",  # the directory holds no table kind at all
        "studies_missing",  # variants.csv without studies.csv: grounding is mandatory
        "table_empty",  # a table that is present with a header and no rows
        "sidecar_two_copies",  # a sidecar present under two legal spellings; neither is preferred
        # ── reading a CSV ──
        "table_file_missing",  # a table the caller named is not at the path
        "csv_malformed",  # the CSV parser refused the header or a record
        "table_header_missing",  # a CSV with no header row
        "row_extra_cells",  # a row with more values than the header has columns
        "row_rejected",  # a row the row model refused, whatever the column
        # ── keys and tilings ──
        "duplicate_row_key",  # two rows under one key
        "bin_sentinel_repeated",  # more than one `unresolved` sentinel in one bin group
        "bins_overlap",  # two bins select a phenotype for one measurement
        "bin_tiling_conflict",  # one bin group declares two tilings
        # ── star-allele haplotypes ──
        "haplotype_position_defining_and_open",  # one position both defining and open for one haplotype
        # ── variants.csv and coordinates ──
        "variant_position_inconsistent",  # one variant key at two positions
        "variant_ref_inconsistent",  # one variant key with two reference alleles
        "conclusion_wording_conflict",  # two wordings of one claim in one register
        "contig_not_in_build",  # a contig the module's build lacks and another build names, authored or filled
        "coordinate_beyond_contig",  # a position past the end of its contig on the build
        "table_emptied_by_drop",  # dropping unusable symbolic alleles would leave a table with no rows
        # Ancestry panels (0.16, RM761)
        "ancestry_marker_shape",
        "ancestry_mixed_shapes",
        "ancestry_list_length",
        "ancestry_half_known_count",
        "ancestry_count_above_number",
        "ancestry_number_above_people",
        "ancestry_repeated_position",
        "ancestry_site_allele",
        "ancestry_markers_missing",
        "ancestry_groups_missing",
        "ancestry_axes_missing",
        "ancestry_loadings_missing",
        "ancestry_population_missing",
        "ancestry_singular_value_missing",
        "ancestry_alleles_disagree",
        "ancestry_axis_not_unit",
        "ancestry_source_group_partial",
        "ancestry_index_gap",
        "ancestry_population_repeated",
        # ── structural-variant extents (sv_extents.csv, 0.15, RM688) ──
        "sv_extent_start_outside_range",  # an rsID-named extent's start range holds no start of its variant row
        "sv_extent_start_contradicts_variant",  # an rsID-named extent's lone start is no start of its variant row
        "sv_extent_chrom_contradicts_variant",  # an rsID-named extent's lone chrom is no chromosome of its variant row
        # ── resolution and VRS ──
        "rsid_withdrawn",  # dbSNP withdrew the rsID and nothing places it; fatal in both modes
        "unresolved_positions",  # strict only: rows left without a coordinate after resolution
        "vrs_id_mismatch",  # a stored `ga4gh:VA.` that is not the id recomputed from its row
        "vrs_id_on_incomplete_row",  # a `vrs_id` on a row lacking the coordinate or allele it names
        "enricher_not_installed",  # the deprecated `ensembl_cache` path needs just-dna-enricher
        # ── injected facts, licensing and verification ──
        "frequency_counts_impossible",  # allele/homozygote counts that cannot hold together
        "condition_source_missing",  # no annotation licence row for a condition source
        "no_sale_terms_undeclared",  # no-sale source terms with no non-commercial declaration
        "genome_build_disagreement",  # strict only: verification.json records rows on another assembly
        # ── the files shipped beside the parquets ──
        "provenance_invalid",  # provenance.json does not validate
        "provenance_unreadable",  # provenance.json could not be read
        "readme_unreadable",  # the selected readme, verification file or explicit log could not be read
        "logo_unreadable",  # the selected logo could not be read
        "ancillary_extension_unsupported",  # a logo or readme whose extension the manifest cannot carry
        # ── the overlay (overrides.csv) ──
        "overlay_operations_mixed",  # one key group carrying more than one operation
        "overlay_field_stated_twice",  # one cell stated twice under two spellings of a key
        "overlay_update_invalid",  # an update that produces a row the table refuses
        "overlay_insert_invalid",  # an insert that does not make a valid row
        # ── the meta-table ──
        "meta_tier_without_scale",  # `tier` stated with no `tier_scale` in module_spec.yaml
        "meta_rule_set_disagrees",  # the rows of one rule_set disagree on a scope column
        "meta_phase_needs_one_gene",  # a phase rule whose matches are not in one gene
        "meta_phase_impossible_contig",  # a phase rule on a contig where phase cannot hold
        # ── scored models (meta.csv, model_terms.csv, pgs.csv, score_references.csv) ──
        "score_rows_disagree",  # the rows of one model or one pgs_id disagree on a column
        "pgs_model_bound_twice",  # one model handle binding more than one pgs_id
        "score_identity_outcome_count_invalid",  # an identity-link model with other than one outcome row
        "score_outcome_reference_class_invalid",  # a model without exactly one reference class its versus names
        "score_terms_missing",  # an unbound model with no terms in model_terms.csv
        "score_term_zero_coefficient",  # coefficient 0, which means deletion only on a bound model
        "score_identity_term_extra_field",  # an identity model's term stating a phenotype
        "score_term_phenotype_unmatched",  # a term phenotype with no non-reference outcome
        "score_term_locus_repeated",  # two terms of one equation at one placed locus
        "score_equation_incomplete",  # an equation missing a locus term or a required class constant, or repeating a class constant
        "score_model_undeclared",  # terms or references for a model nothing declares
        "score_field_on_bound_model",  # meta.csv states a field a bound model takes from pgs.csv
        "score_link_not_identity",  # a distribution or a Catalog binding on a model whose link is not identity
        "score_auc_phenotype_unmatched",  # a multinomial AUC needs a declared outcome class
        "score_identity_auc_phenotype",  # an identity AUC must leave the class empty
        "score_reference_non_autosomal",  # a score distribution with terms on X, Y or MT
        "catalog_terms_missing",  # a bound score with no catalog_score_terms.csv rows: run `enrich`
        "catalog_terms_wrong_build",  # Catalog terms on another source_build than the module's
        "catalog_terms_repeated",  # catalog_score_terms.csv states one term twice
        "score_override_unappliable",  # an authored override of a Catalog score that cannot be applied
        "score_reference_mean_sd_unpaired",  # a reference group with a mean and no sd, or the reverse
        "score_reference_quantiles_decreasing",  # reference quantiles that decrease with the level
        # ── closure ──
        "closure_spec_invalid",  # `close` refused: the spec does not validate
    }
)

#: Members of `VALID_ERROR_CODES` nothing emits any more, each with the reason, the shape
#: `RETIRED_WARNING_CODES` has (RM313). A retired code stays a member, because removing one is major.
RETIRED_ERROR_CODES: dict[str, str] = {}
