"""One clinical-significance normalizer, shared by every source that reports one (RM134 section A).

**Why this is a module and not a helper inside `clinvar_build`.** The three-way concordance check
this release builds toward reports agreement between two authorities by comparing their *normalized*
calls. A second hand-written map would make any drift between the two maps read as a disagreement
between ClinVar and PubMind, which is a finding about our own code wearing the costume of a finding
about the field. So there is one map, one severity order and one function, and every snapshot builder
calls it.

**It is deliberately dependency-free.** Only the format's vocabulary and axis derivations are
imported, so a runtime pass can read it without the `[dev]` polars extra the builders need — which is the
whole argument for a shared home rather than one builder importing another.

**Two defects were fixed on the way out of `clinvar_build`, and both were invisible from ClinVar's
side alone.** The map's keys are underscored because that is how ClinVar spells `CLNSIG`; PubMind
spells the same concepts with spaces. So `Uncertain significance` and `Conflicting` both fell through
to `other`, against `uncertain_significance` and `conflicting` for ClinVar's own wording of the same
two concepts — a manufactured disagreement, on the largest disagreeing class in the measured corpus
join. The repair is a whitespace→underscore step in the tokenizer, which is an identity on every key
below, plus the bare `conflicting` key PubMind's single-word token needs.

**A composite token is still resolved by severity, not by a special case.** PubMind's
`Benign/Likely benign` folds to `likely_benign`, exactly as ClinVar's `Benign/Likely_benign` does,
because that is what one normalizer means: the same concept gets the same answer whoever spelled it.
"""

import re

from just_dna_format import derive
from just_dna_format.vocab import VALID_CLIN_SIG

# ── raw significance token → VALID_CLIN_SIG ─────────────────────────────────────────────────────
#
# ClinVar's aggregate germline classifications and PubMind's six `pathogenicity_sum` values, keyed by
# the token as it is spelled after `_tokenize` below. A token a source coins that has no module axis
# maps to `other` via the default; the raw value is always kept beside the mapped one in the snapshot
# (`clin_sig_raw`), so nothing is lost and the mapping stays auditable.
CLIN_SIG_MAP: dict[str, str] = {
    "pathogenic": "pathogenic",
    "pathogenic_low_penetrance": "pathogenic",
    "likely_pathogenic": "likely_pathogenic",
    "likely_pathogenic_low_penetrance": "likely_pathogenic",
    "uncertain_significance": "uncertain_significance",
    "uncertain_risk_allele": "uncertain_significance",
    "likely_benign": "likely_benign",
    "benign": "benign",
    "drug_response": "drug_response",
    "association": "association",
    "association_not_found": "other",
    "risk_factor": "risk_factor",
    "established_risk_allele": "risk_factor",
    "likely_risk_allele": "risk_factor",
    "protective": "protective",
    "affects": "affects",
    # PubMind's whole-token spelling of the concept ClinVar states as a sentence. It is a key rather
    # than a prefix match because a vocabulary is a set of members, not a substring test.
    "conflicting": "conflicting",
    "conflicting_classifications_of_pathogenicity": "conflicting",
    "conflicting_interpretations_of_pathogenicity": "conflicting",
    "not_provided": "not_provided",
    "no_classification_provided": "not_provided",
    "no_classification_for_the_single_variant": "not_provided",
    "no_classifications_from_unflagged_records": "not_provided",
    "no_assertion_provided": "not_provided",
    "other": "other",
    "confers_sensitivity": "other",
    "low_penetrance": "other",
    # ── The ClinGen VCEP five-class abbreviations (RM171) ────────────────────────────────────────
    #
    # A third spelling of the same vocabulary, not a third vocabulary. MITOMAP publishes the ClinGen
    # mtDNA VCEP's rating as a bracketed abbreviation inside its `status` column (`Cfrm [LP]`), and
    # the five classes it uses are exactly the five this map already carries under ClinVar's
    # underscored wording. So the abbreviations are keys here rather than a MITOMAP-local translation
    # table that would then have to agree with this one (`@one-normalizer-two-spellings`).
    #
    # **What is deliberately NOT here is the point of the entry.** MITOMAP's starred `[VUS*]` is the
    # panel's VUS, resolved to `VUS` in `mitomap` before it reaches this map (RM285); `rtmutation`
    # leaks APOGEE's `[VUS+]` / `[VUS-]` on one row each. Neither is a documented class, so neither is a
    # key — and because an unmapped token falls through to `other`, which is a *definite* member rather
    # than an unknown, the withholding cannot be left to this function. `mitomap.vcep_clin_sig` decides whether a bracket is one of the five before anything
    # reaches here, and passes nothing else (`@lookup-with-a-default-hides-a-new-member`).
    "p": "pathogenic",
    "lp": "likely_pathogenic",
    "vus": "uncertain_significance",
    "lb": "likely_benign",
    "b": "benign",
}

# When a single value carries several tokens (`Pathogenic/Likely_pathogenic`,
# `Benign/Likely benign`, joined by | or / or ,), the winner is the most clinically consequential —
# picked by this explicit order, never set iteration (Principle 7: deterministic). Every member of
# VALID_CLIN_SIG appears exactly once.
CLIN_SIG_SEVERITY: tuple[str, ...] = (
    "pathogenic",
    "likely_pathogenic",
    "drug_response",
    "risk_factor",
    "affects",
    "association",
    "protective",
    "conflicting",
    "uncertain_significance",
    "likely_benign",
    "benign",
    "not_provided",
    "other",
)
if set(CLIN_SIG_SEVERITY) != VALID_CLIN_SIG:
    raise RuntimeError("severity order must cover VALID_CLIN_SIG exactly")
# The map is a registry too, and its *range* is the thing a drift would break: a key mapped to a
# member this vocabulary does not have would write an unwritable cell. Equality rather than a subset,
# because a member no key reaches is a member no source can ever produce — which is a gap worth
# failing on rather than a harmless slack.
if set(CLIN_SIG_MAP.values()) != VALID_CLIN_SIG:
    raise RuntimeError("the map's range must be VALID_CLIN_SIG exactly")

CLIN_SIG_SPLIT = re.compile(r"[|/,]")
_WHITESPACE = re.compile(r"\s+")


def _tokenize(raw: str) -> str:
    """One split token → its map key: lowercased, with internal whitespace folded to `_`.

    The whitespace fold is an **identity on every `CLIN_SIG_MAP` key**, all of which are already
    underscored because ClinVar underscore-encodes spaces in `CLNSIG`. It exists for the sources that
    do not — PubMind writes `Uncertain significance` — and it is a pre-step rather than a second map
    precisely so the two spellings cannot drift apart.
    """
    return _WHITESPACE.sub("_", raw.strip()).lower()


def normalize_clin_sig(raw: str | None) -> str:
    """Fold a raw clinical-significance value into a single `VALID_CLIN_SIG` member.

    Absent, empty **or whitespace-only** is `not_provided` — the source states no classification,
    which is a member of the vocabulary rather than an unknown to withhold. A token with no module
    axis becomes `other`, and the two are different answers: a source that said nothing has not
    disagreed with anybody, while one that said something we do not model has.

    A value that splits into no tokens at all (`"|||"`) reaches `not_provided` for the same reason.
    The extracted original answered `other` there, which read a blank cell as an unmodelled wording;
    no ClinVar `CLNSIG` takes that shape, so nothing built to date moves.
    """
    if not raw or not raw.strip():
        return "not_provided"
    tokens = {_tokenize(tok) for tok in CLIN_SIG_SPLIT.split(raw) if tok.strip()}
    if not tokens:
        return "not_provided"
    mapped = {CLIN_SIG_MAP.get(tok, "other") for tok in tokens}
    for sig in CLIN_SIG_SEVERITY:
        if sig in mapped:
            return sig
    return "other"


#: `clin_sig` → the required `state`, the legacy axis every `variants.csv` row must carry.
#:
#: **A fold of the source's own call, not an interpretation** — and it lives here, beside the
#: normalizer, for the normalizer's own reason (RM171). It was private to `clinvar_draft` while
#: ClinVar was the only source folding a call into `state`; a second drafter needing the same fold
#: would have grown a second map, and two maps for one concept is how a difference between our own
#: tables comes to read as a difference between two authorities.
#:
#: Anything outside this map leaves `state` to the human rather than guessing a default. That is why
#: it is deliberately **not** total over `VALID_CLIN_SIG`: `drug_response`, `risk_factor`,
#: `uncertain_significance` and `conflicting` have no honest `state`, and a drafted row carrying one
#: would be a judgement no source made.
STATE_BY_CLIN_SIG: dict[str, str] = {
    "pathogenic": "risk",
    "likely_pathogenic": "risk",
    "benign": "neutral",
    "likely_benign": "neutral",
}


def _state_cells(clin_sig: str | None) -> dict[str, str]:
    """Write the direction the source's fold already states, with the same axes as VariantRow.upgraded().

    A clinical call supplies no statistical test. An undecided call leaves even state to the author,
    so the drafter stubs it and withholds both optional axes.
    """
    state = STATE_BY_CLIN_SIG.get(clin_sig or "")
    if state is None:
        return {}
    return {
        "state": state,
        "direction": derive.direction_from_state(state),
        "stat_significance": derive.stat_significance_from_state(state),
    }
