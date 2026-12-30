"""Cited facts about a report section (0.16). Neither table describes a sample."""

from typing import ClassVar, Self

from pydantic import Field, ValidationInfo, field_validator, model_validator

from just_dna_format.base import AuthoredModel, Companion, _stated, both_or_neither, since, vocabulary
from just_dna_format.meta import VALID_SEXES
from just_dna_format.spec import CitationPair, validate_pmid_cell
from just_dna_format.vocab import (
    VALID_CONDITION_INTERVALS,
    VALID_CONDITION_KINDS,
    VALID_CONDITION_STATISTICS,
    VALID_CONDITION_UNITS,
    VALID_HERITABILITY_KINDS,
    VALID_TRAIT_BOUNDS,
    VALID_TRAIT_MATCHES,
    VALID_TRAIT_STATUSES,
    canonical_double,
    check_vocab,
)


class _TraitFact(CitationPair, AuthoredModel):
    category: str = Field(
        min_length=1,
        json_schema_extra=since("0.16.0"),
        description="Report section as named on the annotation rows.",
    )
    trait: str | None = Field(
        None,
        json_schema_extra=since("0.16.0"),
        description="What the source measured. Empty means the section itself.",
    )
    population: str | None = Field(
        None, json_schema_extra=since("0.16.0"), description="Whom the source measured, in its own words."
    )
    status: str = Field(
        json_schema_extra={**since("0.16.0"), **vocabulary("trait_status", VALID_TRAIT_STATUSES)},
        description=(
            "Use `estimated` for a reported figure, including zero. For an absence, `not_estimated` means nobody "
            "has published an estimate, `not_applicable` means the measure does not apply to this group, and "
            "`unknown` means a search could not establish why the figure is absent. Only for condition facts, "
            "`withheld` means a source suppressed a small count. Name the source or cite it."
        ),
    )
    bound: str | None = Field(
        None,
        json_schema_extra={**since("0.16.0"), **vocabulary("trait_bound", VALID_TRAIT_BOUNDS)},
        description=(
            "For a single limit, `at_most` gives an upper bound and `at_least` a lower bound. "
            "Leave empty for a point or range."
        ),
    )
    pmid: str | None = Field(
        None, json_schema_extra=since("0.16.0"), description="PubMed citation, or NONE with a DOI."
    )
    doi: str | None = Field(
        None, json_schema_extra=since("0.16.0"), description="DOI of the cited work. Required for pmid NONE."
    )
    caption: str | None = Field(
        None, json_schema_extra=since("0.16.0"), description="Short label beside the figure."
    )
    note: str | None = Field(
        None,
        json_schema_extra=since("0.16.0"),
        description="The curator's description or qualification of the claim.",
    )

    @field_validator(
        "low", "high", "value", "value_low", "value_high", "age_min", "age_max", check_fields=False
    )
    @classmethod
    def _double(cls, value: float | None, info: ValidationInfo[object]) -> float | None:
        return canonical_double(value, str(info.field_name))

    @field_validator("pmid")
    @classmethod
    def _pmid(cls, v: str | None) -> str | None:
        return validate_pmid_cell(v, "pmid", required=False)

    @field_validator("status")
    @classmethod
    def _status(cls, v: str) -> str:
        return check_vocab(v, VALID_TRAIT_STATUSES, "status")

    @field_validator("bound")
    @classmethod
    def _bound(cls, v: str | None) -> str | None:
        return check_vocab(v, VALID_TRAIT_BOUNDS, "bound")

    def _check_figure(self, present: bool, cells: str) -> None:
        if not present and self.bound is not None:
            raise ValueError("a bound needs a single figure to limit")
        if not present and self.status == "estimated":
            raise ValueError(f"status estimated requires {cells}, including for a measured zero")
        if present and self.status != "estimated":
            raise ValueError(f"only status estimated can carry {cells}")


class HeritabilityRow(_TraitFact):
    """One reported share or absence in heritability.csv."""

    _KEY_FIELDS: ClassVar[tuple[str, ...]] = ("category", "trait", "population", "kind", "pmid", "doi")
    _PAIRED_FIELDS: ClassVar[tuple[Companion, ...]] = both_or_neither(
        "low", "high", "a point or limit repeats the same share in both cells, a range gives both ends"
    )

    kind: str | None = Field(
        None,
        json_schema_extra={**since("0.16.0"), **vocabulary("heritability_kind", VALID_HERITABILITY_KINDS)},
        description=(
            "Required with a figure. For a share of variation between people, `twin_or_family` uses twin or "
            "family studies and `common_variants` gives the share explained by common variants. "
            "`share_of_heritable` uses only the inherited part as its denominator. "
            "`one_region` covers one stretch of the genome."
        ),
    )
    low: float | None = Field(
        None,
        ge=0,
        le=1,
        allow_inf_nan=False,
        json_schema_extra=since("0.16.0"),
        description="Lower end of the share, or the single reported share.",
    )
    high: float | None = Field(
        None,
        ge=0,
        le=1,
        allow_inf_nan=False,
        json_schema_extra=since("0.16.0"),
        description="Upper end. Repeat low for a point or a limit.",
    )

    @field_validator("kind")
    @classmethod
    def _kind(cls, v: str | None) -> str | None:
        return check_vocab(v, VALID_HERITABILITY_KINDS, "kind")

    @model_validator(mode="after")
    def _share(self) -> Self:
        if self.status == "withheld":
            raise ValueError("withheld means a source hid a small count, which a heritability share is not")
        self._check_figure(self.low is not None, "low and high")
        if self.low is not None and self.high is not None:
            if self.low > self.high:
                raise ValueError("low must not exceed high")
            if self.bound is not None and self.low != self.high:
                raise ValueError("a bound cannot describe a range, repeat the limit in low and high")
            if self.kind is None:
                raise ValueError("a heritability figure needs its kind")
            if self.pmid is None:
                raise ValueError("a heritability figure needs pmid or pmid NONE with doi")
        return self


#: The kinds of `VALID_CONDITION_KINDS` that are an age: figures use `years`, central values need
#: `statistic`, and no other kind takes either. An age range can have no central value (RM775).
CONDITION_AGE_KINDS: frozenset[str] = frozenset({"age_at_first_record", "age_at_diagnosis", "age_at_onset"})

#: What a full share is on each scale. `years` has no ceiling.
_FULL_SHARE: dict[str, float] = {"percent": 100, "per_1000": 1000, "per_10000": 10000, "per_100000": 100000}


class ConditionFactRow(_TraitFact):
    """One population figure or stated absence in condition_facts.csv."""

    _KEY_FIELDS: ClassVar[tuple[str, ...]] = (
        "category",
        "trait",
        "population",
        "kind",
        "statistic",
        "sex",
        "age_min",
        "age_max",
        "source",
        "dataset",
        "endpoint",
        "pmid",
        "doi",
    )
    _PAIRED_FIELDS: ClassVar[tuple[Companion, ...]] = (
        Companion("trait", ("trait_match",), "say how the source condition compares with the section"),
        Companion("dataset", ("source",), "name the source that issued this release"),
        Companion("value", ("unit",), "a condition figure needs both magnitude and scale"),
    )

    trait_efo_id: str | None = Field(
        None,
        json_schema_extra=since("0.16.0"),
        description="Ontology CURIEs of the section's condition, even for a broader source trait.",
    )
    trait_match: str | None = Field(
        None,
        json_schema_extra={**since("0.16.0"), **vocabulary("trait_match", VALID_TRAIT_MATCHES)},
        description=(
            "Compare the source condition to the section. Use `same` for the same condition, `close` for a "
            "near match, `broader` when the source covers more and `narrower` when it covers less. "
            "Required with trait. Only `same` may stand without it."
        ),
    )
    kind: str = Field(
        json_schema_extra={**since("0.16.0"), **vocabulary("condition_kind", VALID_CONDITION_KINDS)},
        description=(
            "Frequency counts people who have the condition now (`prevalence`), have it on record during the "
            "period named in population (`period_prevalence`) or have ever had it (`ever_had`). "
            "`cumulative_incidence` counts those who develop it between two ages. Ages refer to the first "
            "entry in the source records (`age_at_first_record`), diagnosis (`age_at_diagnosis`) or the start "
            "of the condition (`age_at_onset`)."
        ),
    )
    statistic: str | None = Field(
        None,
        json_schema_extra={
            **since("0.16.0"),
            **vocabulary("condition_statistic", VALID_CONDITION_STATISTICS),
        },
        description=(
            "Use `median` for the middle age or `mean` for the average age. Required for an age with a value, "
            "optional for an age without a value and forbidden for all other kinds."
        ),
    )
    sex: str | None = Field(
        None,
        json_schema_extra={**since("0.16.0"), **vocabulary("sex", VALID_SEXES)},
        description="Empty for a figure not split by sex.",
    )
    age_min: float | None = Field(
        None,
        ge=0,
        allow_inf_nan=False,
        json_schema_extra=since("0.16.0"),
        description="Lower age in years. Empty for an open start.",
    )
    age_max: float | None = Field(
        None,
        ge=0,
        allow_inf_nan=False,
        json_schema_extra=since("0.16.0"),
        description="Upper age in years. Empty for an open end.",
    )
    value: float | None = Field(
        None,
        ge=0,
        allow_inf_nan=False,
        json_schema_extra=since("0.16.0"),
        description="The reported figure, or the limit when bound is stated. Empty beside a reported_range alone.",
    )
    unit: str | None = Field(
        None,
        json_schema_extra={**since("0.16.0"), **vocabulary("condition_unit", VALID_CONDITION_UNITS)},
        description=(
            "Keep the source scale. Ages alone use `years`. Shares use `percent` per 100, `per_1000` per 1,000, "
            "`per_10000` per 10,000 or `per_100000` per 100,000. No conversion."
        ),
    )
    value_low: float | None = Field(
        None,
        ge=0,
        allow_inf_nan=False,
        json_schema_extra=since("0.16.0"),
        description="Lower end in the same unit as value.",
    )
    value_high: float | None = Field(
        None,
        ge=0,
        allow_inf_nan=False,
        json_schema_extra=since("0.16.0"),
        description="Upper end in the same unit as value.",
    )
    interval: str | None = Field(
        None,
        json_schema_extra={**since("0.16.0"), **vocabulary("condition_interval", VALID_CONDITION_INTERVALS)},
        description=(
            "Give both ends with their meaning. The `middle_half` contains half the people. "
            "`confidence_95` gives the 95% confidence interval for the estimate. Both need a central value. "
            "Use `reported_range` when the source gives two ends without further explanation. "
            "Only this range can omit the central value."
        ),
    )
    source: str | None = Field(
        None,
        min_length=1,
        json_schema_extra=since("0.16.0"),
        description="Name in the licence table. A figure or withheld count needs this or a citation.",
    )
    dataset: str | None = Field(
        None, json_schema_extra=since("0.16.0"), description="Release of the named source."
    )
    endpoint: str | None = Field(
        None, json_schema_extra=since("0.16.0"), description="Source name or code for what was counted."
    )

    @field_validator("kind")
    @classmethod
    def _kind(cls, v: str) -> str:
        return check_vocab(v, VALID_CONDITION_KINDS, "kind")

    @field_validator("trait_match")
    @classmethod
    def _match(cls, v: str | None) -> str | None:
        return check_vocab(v, VALID_TRAIT_MATCHES, "trait_match")

    @field_validator("statistic")
    @classmethod
    def _statistic(cls, v: str | None) -> str | None:
        return check_vocab(v, VALID_CONDITION_STATISTICS, "statistic")

    @field_validator("sex")
    @classmethod
    def _sex(cls, v: str | None) -> str | None:
        return check_vocab(v, VALID_SEXES, "sex")

    @field_validator("unit")
    @classmethod
    def _unit(cls, v: str | None) -> str | None:
        return check_vocab(v, VALID_CONDITION_UNITS, "unit")

    @field_validator("interval")
    @classmethod
    def _interval(cls, v: str | None) -> str | None:
        return check_vocab(v, VALID_CONDITION_INTERVALS, "interval")

    @model_validator(mode="after")
    def _figure(self) -> Self:
        # A source can print two ends and no middle value. Such a range is a figure (RM771).
        ranged = self.interval == "reported_range" and self.value_low is not None
        present = self.value is not None or ranged
        self._check_figure(present, "value, or both ends of a reported_range")
        if self.unit is not None and not present:
            raise ValueError("a unit needs a value or a reported_range to scale")
        age = self.kind in CONDITION_AGE_KINDS
        if age and self.value is not None and self.statistic is None:
            raise ValueError("an age with a value needs a statistic")
        if not age and self.statistic is not None:
            raise ValueError("statistic is only for an age kind")
        if self.trait_match not in (None, "same") and not _stated(self.trait):
            raise ValueError(f"trait_match {self.trait_match} needs a trait to compare with the section")
        if self.status == "withheld" and not _stated(self.source) and self.pmid is None:
            raise ValueError("withheld needs a source or a citation (pmid or pmid NONE with doi)")
        if self.age_min is not None and self.age_max is not None and self.age_min > self.age_max:
            raise ValueError("age_min must not exceed age_max")
        if self.interval is not None or self.value_low is not None or self.value_high is not None:
            if self.bound is not None:
                raise ValueError("a bound limits one value and cannot have an interval")
            if self.interval is None or self.value_low is None or self.value_high is None:
                raise ValueError("value_low, value_high and interval must be stated together")
            if self.value is None and not ranged:
                raise ValueError(
                    f"interval {self.interval} needs its central value. Two ends the source gives without one are "
                    "a reported_range"
                )
            if self.value_low > self.value_high:
                raise ValueError("value_low must not exceed value_high")
            if self.value is not None and not self.value_low <= self.value <= self.value_high:
                raise ValueError("an interval must satisfy value_low <= value <= value_high")
        if present:
            if self.source is None and self.pmid is None:
                raise ValueError(
                    "a condition figure needs a source or a citation (pmid or pmid NONE with doi)"
                )
            if self.unit is None:
                raise ValueError("a reported_range needs the unit of its ends")
            if age != (self.unit == "years"):
                raise ValueError("years is required for an age figure and forbidden for other kinds")
            ceiling = _FULL_SHARE.get(self.unit)
            if ceiling is not None and any(
                end is not None and end > ceiling for end in (self.value, self.value_high)
            ):
                raise ValueError(f"the value and interval in {self.unit} cannot exceed {ceiling}")
        return self
