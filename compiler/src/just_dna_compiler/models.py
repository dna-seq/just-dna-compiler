"""Result types returned by the compiler. The compiled *manifest* itself is the
`just_dna_format.manifest.ModuleManifest` — these wrap validation/compilation outcomes."""

from pathlib import Path
from typing import TYPE_CHECKING

from just_dna_format.findings import classify, classify_errors
from just_dna_format.manifest import ModuleManifest
from just_dna_format.vocab import VALID_ERROR_CODES, VALID_WARNING_CODES
from pydantic import BaseModel, Field, model_validator

# The compiler produces counts, labels, label lists and counts by label. The public
# result constructors have always passed through arbitrary caller-supplied stats.
# A runtime union here would make Pydantic coerce or reject those values.
if TYPE_CHECKING:
    _Stat = int | str | list[str] | dict[str, int]
else:
    _Stat = object


class _Findings(BaseModel):
    """The two derived halves of a warnings channel, filled from `warnings` at construction (RM131).

    Every result type here carries `warnings: list[str]` and three of them are built at 30-odd call
    sites between them, so the derivation lives in a `mode="before"` validator rather than at each
    site: a caller cannot forget it, and there is no failure path where a result comes back with a
    populated channel and an empty summary.

    `mode="before"` is load-bearing and not a style choice. Pydantic coerces a `str` subclass to a
    plain `str` on its way into a `list[str]` field, so a validator running any later would be looking
    at messages that no longer know their own code. Before it, the raw `Finding` objects are still
    there.

    A caller passing `carried`/`warnings_summary` explicitly is left alone, which is what lets a
    result be rebuilt from a dump of itself — but the pair is then checked, because a caller claiming
    to have derived them and getting it wrong is worse than one that withheld.

    **Plain strings are accepted and withheld on, never refused.** These are public result types and
    `warnings=["..."]` has been legal since 0.6, so Principle 3 keeps it legal; `findings.classify`
    owns that decision and returns an empty pair rather than raising.
    """

    warnings: list[str] = Field(default_factory=list, description="Non-fatal findings, in full")
    carried: list[str] = Field(
        default_factory=list,
        description=(
            "The subset of `warnings` no edit to the spec directory can clear — a limit of this tier "
            "or a fact of a source. Subtract it from `warnings` for the findings still worth acting "
            "on. Empty means every finding here is actionable, which is an answer rather than a gap."
        ),
    )
    warnings_summary: dict[str, int] = Field(
        default_factory=dict,
        description=(
            "`warnings` counted by kind — keys from VALID_WARNING_CODES. Either empty (the channel "
            "was not classified, which a caller passing plain prose gets) or summing to "
            "`len(warnings)` and accounting for the whole of it. Never partial."
        ),
    )

    @model_validator(mode="before")
    @classmethod
    def _derive_from_warnings(cls, data: object) -> object:
        if not isinstance(data, dict) or not data.get("warnings"):
            return data
        supplied = {"carried", "warnings_summary"} & set(data)
        if supplied == {"carried", "warnings_summary"}:
            return data  # rebuilt from a dump of itself; the two halves came together
        if supplied:
            # Half-supplied is the one shape that would publish a channel and a digest that
            # disagree — `sum(warnings_summary.values()) == len(warnings)` is the claim *this summary
            # is complete*, and a caller filling one field and leaving the other to default would
            # break it silently. Refused rather than half-derived, since which half the caller meant
            # to own is not knowable from here.
            missing = sorted({"carried", "warnings_summary"} - supplied)
            raise ValueError(
                f"a result carrying `warnings` supplies both derived halves or neither; "
                f"{missing[0]} is missing. They are derived together from the classified findings."
            )
        carried, summary = classify(data["warnings"])
        return {**data, "carried": carried, "warnings_summary": summary}

    @model_validator(mode="after")
    def _the_derived_halves_agree_with_the_channel(self) -> "_Findings":
        """A supplied pair is a claim, and an inconsistent claim is worse than a withheld one.

        Both halves default to empty, which is the honest *withheld* answer, so the only thing to
        check is a pair that says something: `carried` must name messages the channel actually holds,
        and a non-empty summary must account for the whole channel rather than part of it. Runs after
        coercion, over plain strings, so it holds for a result rebuilt from a dump of itself too.
        """
        stray = [w for w in self.carried if w not in self.warnings]
        if stray:
            raise ValueError(
                f"carried names {len(stray)} message(s) that are not in warnings: {stray[0][:120]!r}."
                f" It is a SUBSET of the channel, so a consumer can subtract it."
            )
        counted = sum(self.warnings_summary.values())
        if self.warnings_summary and counted != len(self.warnings):
            raise ValueError(
                f"warnings_summary counts {counted} finding(s) and warnings holds "
                f"{len(self.warnings)}. A non-empty summary accounts for the whole channel; leave it "
                f"empty to say the channel was not classified."
            )
        return self


class _Refusals(_Findings):
    """`errors_summary`, derived from `errors` the way `warnings_summary` is from `warnings` (RM378).

    Its own `mode="before"` validator, because `_derive_from_warnings` returns early on a result with
    no warnings, and a refused spec often has none. Same three cases as the warnings half: a coded
    channel is summarised whole, plain prose from an outside caller is withheld (`{}`), and a
    part-coded channel raises. A caller passing `errors_summary` explicitly — a result rebuilt from a
    dump of itself, or one rebuilt from another result's errors, which pydantic has already turned to
    plain `str` — is left alone and then checked.

    Each subclass declares `errors` itself, keeping the field order every caller has dumped since 0.6.
    """

    if TYPE_CHECKING:
        errors: list[str]

    errors_summary: dict[str, int] = Field(
        default_factory=dict,
        description=(
            "`errors` counted by refusal — keys from VALID_ERROR_CODES, or the warning code of a finding "
            "`strict` raised to an error. Either empty (the channel was not classified, which a caller "
            "passing plain prose gets) or summing to `len(errors)`. Never partial."
        ),
    )

    @model_validator(mode="before")
    @classmethod
    def _derive_from_errors(cls, data: object) -> object:
        if not isinstance(data, dict) or not data.get("errors") or "errors_summary" in data:
            return data
        return {**data, "errors_summary": classify_errors(data["errors"])}

    @model_validator(mode="after")
    def _the_summary_accounts_for_the_errors(self) -> "_Refusals":
        """A supplied summary is a claim: its keys are published codes and it counts the whole channel."""
        unknown = sorted(set(self.errors_summary) - VALID_ERROR_CODES - VALID_WARNING_CODES)
        if unknown:
            raise ValueError(
                f"errors_summary names {unknown}, which no vocabulary publishes. A key is a member of "
                f"VALID_ERROR_CODES, or of VALID_WARNING_CODES for a finding strict raised to an error."
            )
        counted = sum(self.errors_summary.values())
        if self.errors_summary and counted != len(self.errors):
            raise ValueError(
                f"errors_summary counts {counted} error(s) and errors holds {len(self.errors)}. A "
                f"non-empty summary accounts for the whole channel; leave it empty to say the channel "
                f"was not classified."
            )
        return self


class ValidationResult(_Refusals):
    """Result of spec validation."""

    valid: bool = Field(description="Whether the spec is valid")
    errors: list[str] = Field(default_factory=list, description="Validation errors")
    info: list[str] = Field(
        default_factory=list,
        description=(
            "Informational notes — neither errors nor warnings (nothing is wrong). Used to surface "
            "accepted-but-noteworthy input, e.g. non-reserved `flags` tags (the flags vocabulary is "
            "open, so an unknown tag is INFO, not a warning). See ROADMAP 0.3 item 4."
        ),
    )
    stats: dict[str, _Stat] = Field(
        default_factory=dict,
        description=(
            "Summary stats for the module. Contract keys: `variant_count` (distinct variant keys), "
            "`unique_rsids`, `gene_count`, `genes` (sorted, None filtered), `categories` (sorted, "
            "None filtered), `study_count`, `clinvar_count`, `pathogenic_count`, `benign_count`, "
            "`module_name` (when the yaml loaded), `table_rows` (**every** authored table kind the "
            "module carries → its row count) and `row_count` (their sum: the family-independent "
            "size of the module).\n\n"
            "**Read `table_rows`/`row_count` rather than `variant_count` when you want *how big is "
            "this module*.** The scalar counters above them describe `variants.csv` and nothing "
            "else, so a module led by `pharm_variants.csv`, `diplotypes.csv` or any other kind "
            "reports `variant_count: 0` and `unique_rsids: 0` however many rows it has — 0 there "
            "means *no variants.csv rows*, never *no data* (S72). `gene_count`/`genes` are the "
            "exception and do describe the whole module, since RM121."
        ),
    )


class ClosureResult(_Refusals):
    """Result of closing a module's authoring phase (RM73).

    Closing is refused rather than reported-and-done when the spec does not validate: the phase
    boundary means *this authored set is finished*, and a set the compiler will not accept is not
    finished. Warnings do not refuse — an unresolved rsID or an ungrounded bin is a legitimate state
    to declare done, and treating every warning as a blocker would make closure impossible on modules
    whose findings no authored edit can clear.
    """

    closed: bool = Field(description="Whether the closure was written")
    path: Path | None = Field(
        default=None, description="The `verification.json` written (None when nothing was closed)"
    )
    module_hash: str | None = Field(default=None, description="The authored bytes the closure was bound to")
    signed: bool = Field(default=False, description="Whether the closure carries an Ed25519 signature")
    dropped_checks: list[str] = Field(
        default_factory=list,
        description=(
            "Check records discarded because they had been attested over different authored bytes, or "
            "because the attestation carrying them no longer holds. Re-binding them would claim a "
            "check was put against rows it never saw, so they are dropped and named rather than "
            "carried across."
        ),
    )
    errors: list[str] = Field(default_factory=list)


class CompilationResult(_Refusals):
    """Result of spec compilation, including the emitted manifest."""

    success: bool = Field(description="Whether compilation succeeded")
    output_dir: Path | None = Field(default=None, description="Directory with output parquets")
    errors: list[str] = Field(default_factory=list)
    stats: dict[str, _Stat] = Field(default_factory=dict)
    manifest: ModuleManifest | None = Field(
        default=None, description="The manifest written next to the parquets (None on failure)"
    )
