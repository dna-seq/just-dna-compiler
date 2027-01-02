"""Reading a spec directory: `module_spec.yaml`, the per-table CSV loaders, the citing and binning
row sets, and `spec_tables`/`content_signature` over what was read.
"""

import csv
from collections.abc import Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from io import TextIOWrapper
from pathlib import Path
from typing import Protocol, runtime_checkable

import yaml
from just_dna_format.base import DEFAULT_GENOME_BUILD, AuthoredModel
from just_dna_format.binning import MeasureBinRow
from just_dna_format.findings import CodedError, CodedRefusal, error_code, restate_error
from just_dna_format.integrity import content_signature as _content_signature
from just_dna_format.normalize import strip_authority_keys
from just_dna_format.spec import Defaults, ModuleSpecConfig, StudyRow, VariantRow, extract_pmids
from just_dna_format.trait_facts import ConditionFactRow
from pydantic import BaseModel, ValidationError

from just_dna_compiler.compiler.binning_checks import _BINNING_TABLE_KINDS, _CITING_TABLE_KINDS
from just_dna_compiler.compiler.table_checks import _examples, _validate_table_kind
from just_dna_compiler.compiler.tables import (
    _PANEL_COMPANIONS,
    _PANEL_MODELS,
    _TABLE_DUPE_KEYS,
    AUTHORED_NON_KIND_TABLES,
    TABLE_KINDS,
    _model_rows,
    _RowKey,
    _Tables,
)
from just_dna_compiler.compiler.variant_checks import _another_build_names_contig, restamp_for_build

# ── File loading helpers ───────────────────────────────────────────────────────


class SpecError(ValueError):
    """A `module_spec.yaml` that could not be loaded — see `load_spec`.

    A `ValueError` subclass so a caller that already brackets a load with `except (OSError,
    ValueError)`, the way `read_verification`'s callers do, keeps working without knowing this type
    exists.
    """


def load_spec(path: Path, *, authority_keys: Iterable[str] | None = None) -> ModuleSpecConfig:
    """Load and validate a `module_spec.yaml`, raising on anything wrong (S74).

    The public route to a `ModuleSpecConfig`. The model has always been exported from
    `just_dna_format.spec` and the only thing that produced one was `_load_yaml`, underscored — so a
    consumer wanting `weighting:` or `authorship:` had to `yaml.safe_load` the file and read a raw
    dict, losing the authority-key handling and every diagnosis below, and carrying **PyYAML** for no
    reason except that ours was unreachable. Sibling of `just_dna_format.read_manifest` and
    `read_verification`: same shape, same contract, one per file a module carries.

    It lives here rather than in the format tier because loading it needs `pyyaml`, and the format
    tier is `pydantic` + `cryptography` by charter. A consumer already depending on the compiler —
    which every caller of `validate_spec` is — can drop their own PyYAML with this.

    `authority_keys` is inject-only and unchanged: pass
    `just_dna_format.normalize.IDENTITY_AUTHORITY_KEYS` so a registry-stamped
    `namespace:`/`owner:`/`canonical_id:` is stripped before validation rather than tripping
    `extra="forbid"`. The format applies none by default, and a key outside the injected set still
    trips. **Which keys were dropped is not reported here** — that is `validate_spec`'s `.info`, and a
    caller who needs it wants the validator rather than the loader.

    Raises `SpecError` with every diagnosis joined, where `_load_yaml` returns them for accumulation.
    That difference is the whole reason both exist: `validate_spec` collects errors from a dozen
    sources and reports them together, which is right for a validator and wrong for a loader — a
    caller who just wants the object should not have to check a tuple's second element to find out
    it got `None`.
    """
    config, errors, _dropped = _load_yaml(Path(path), authority_keys)
    if config is None:
        raise SpecError("; ".join(errors) or f"module_spec.yaml could not be loaded from {path}")
    return config


def _load_yaml(
    path: Path, authority_keys: Iterable[str] | None = None
) -> tuple[ModuleSpecConfig | None, list[str], list[str]]:
    """Load and validate module_spec.yaml. Returns (config, errors, dropped_authority_keys).

    When `authority_keys` is given, the format's reference stripper removes those consumer/registry-
    owned identity keys from the `module:` block *before* validation (inject-only — the caller supplies
    the set, e.g. `just_dna_format.normalize.IDENTITY_AUTHORITY_KEYS`). The validator itself stays
    strict: any key NOT in the injected set still trips `extra="forbid"`. `dropped` is the sorted list
    of keys actually removed, for the caller to surface as INFO."""
    if not path.exists():
        return None, [CodedError("module_spec_missing", f"module_spec.yaml not found at {path}")], []
    try:
        raw: object = yaml.safe_load(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError as exc:
        return None, [CodedError("not_utf8", _not_utf8(path, exc.start))], []
    except yaml.YAMLError as exc:
        # A syntax error is the most likely mistake in a hand-written file, and it used to come out as
        # an unhandled `yaml.parser.ParserError` traceback from inside `validate` — for the one command
        # whose whole job is to report problems in a form an author can act on. pyyaml's own message
        # locates the line and column, so it is kept verbatim and merely labelled.
        return None, [CodedError("module_spec_malformed", f"module_spec.yaml is not valid YAML: {exc}")], []
    if raw is None:
        return None, [CodedError("module_spec_malformed", "module_spec.yaml is empty")], []
    if not isinstance(raw, dict):
        # A scalar or a list parses fine and then dies in `model_validate` with a pydantic message
        # about the wrong input type, which does not name the actual problem.
        return (
            None,
            [
                CodedError(
                    "module_spec_malformed",
                    f"module_spec.yaml must be a mapping of top-level keys (module:, defaults:, …), not "
                    f"{type(raw).__name__}",
                )
            ],
            [],
        )
    dropped: list[str] = []
    if authority_keys and isinstance(raw, dict) and isinstance(raw.get("module"), dict):
        raw["module"], dropped = strip_authority_keys(raw["module"], authority_keys)
    try:
        return ModuleSpecConfig.model_validate(raw), [], dropped
    except ValidationError as exc:
        errors: list[str] = []
        for err in exc.errors():
            loc = " → ".join(str(x) for x in err["loc"])
            errors.append(CodedError("module_spec_rejected", f"module_spec.yaml [{loc}]: {err['msg']}"))
        return None, errors, dropped


def _stated_build_and_species(path: Path) -> tuple[bool, str | None, int | None]:
    """What a refused `module_spec.yaml` still states (RM679): whether it has a `genome_build` key,
    that build when it is a usable string, and the taxon when it is a positive integer.

    A refusal elsewhere in the file (a `species_name` naming another taxon, say) leaves no config.
    Loading a dog module's rows on the human default would then refuse every row on a contig humans
    lack, one cause reported once per row. A malformed value is the model's to refuse and reads as
    `None`; a malformed build still counts as stated, so nothing here calls it missing.
    """
    try:
        raw: object = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError):
        return False, None, None
    if not isinstance(raw, dict):
        return False, None, None
    build: object = raw.get("genome_build")
    species: object = raw.get("species")
    return (
        build is not None,
        build if isinstance(build, str) and build.strip() else None,
        species if isinstance(species, int) and not isinstance(species, bool) and species > 0 else None,
    )


def surplus_cells(raw_row: Mapping[str | None, str | list[str] | None]) -> list[str]:
    """Return the nonblank cells beyond the CSV header, in their original order."""
    # DictReader buckets any cells past the header under the `None` key (a list). Silently
    # dropping them would let a shifted/surplus column slip past `extra="forbid"` — a real
    # authoring error (a misaligned row) reported as valid. Flag a non-empty surplus instead.
    # A second pass reading authored cells cannot trust their column names on such a row.
    return [s for s in (raw_row.get(None) or []) if isinstance(s, str) and s.strip()]


def _cells_as_loaded(
    raw_row: Mapping[str | None, str | list[str] | None] | Mapping[str, str],
) -> dict[str, str | None]:
    """One CSV row's cells as a row model receives them: each cell stripped, an empty one `None`, the key kept.

    **The one normaliser for an authored cell, shared by the compile and the pre-flight lint (RM535).**
    `hints._validate_row` used to drop an empty cell, so the model's default filled it, where this loader
    keeps the key as `None` and a defaulted field with a non-optional type refuses it (`measure_kind`,
    `unresolved`). The lint then passed a file the compile refused (S195: 0 errors against 9 on FMR1's
    `repeat_alleles.csv`). The loader's reading is the one that decides, so the lint calls this.

    A key of `None` is `csv.DictReader`'s bucket for cells past the header, reported by the caller and
    never a column.
    """
    return {
        k.strip(): (v.strip() if isinstance(v, str) and v.strip() != "" else None)
        for k, v in raw_row.items()
        if k is not None
    }


def _not_utf8(path: Path, offset: int) -> str:
    return f"{path.name} is not UTF-8 (the first byte that does not decode is at offset {offset})"


def _unreadable_csv(errors: Sequence[str]) -> bool:
    """A raw second pass would hit the same read failure before it could explain a row refusal."""
    return any(error_code(e) in {"not_utf8", "csv_malformed"} for e in errors)


@contextmanager
def spec_csv_reader(path: Path, *, error: type[Exception] | None = None) -> Iterator[csv.DictReader[str]]:
    """Read raw spec cells, translating header and record failures to the caller's error or CodedRefusal.

    Use this for drafts whose placeholders preclude model validation. For validated rows use
    `load_csv_rows`, which collects the same refusals as coded errors.
    """
    with path.open("rb") as raw, TextIOWrapper(raw, encoding="utf-8", newline="") as stream:
        try:
            yield csv.DictReader(stream)
        except UnicodeDecodeError as exc:
            # The decoder saw only its last chunk, including any unfinished character carried
            # from the previous chunk. The binary cursor is just past those bytes, even at EOF.
            offset = raw.tell() - len(exc.object) + exc.start
            message = _not_utf8(path, offset)
            if error is None:
                raise CodedRefusal("not_utf8", message) from exc
            raise error(message) from exc
        except csv.Error as exc:
            message = f"{path.name} cannot be read as CSV: {exc}"
            if error is None:
                raise CodedRefusal("csv_malformed", message) from exc
            raise error(message) from exc


def load_csv_rows[T: BaseModel](
    path: Path,
    row_model: type[T],
    file_label: str,
    genome_build: str = DEFAULT_GENOME_BUILD,
    *,
    line_numbers_out: list[int] | None = None,
) -> tuple[list[T], list[str], list[str]]:
    """Load a CSV and validate each row against a Pydantic model. Returns (rows, errors, warnings).

    **Public as of 0.5.1 (RM41), and it was public in practice long before.** This is the only correct
    way to turn an authored CSV into row models, `just-dna-enricher` consumes it across a package
    boundary in a dozen places, and a downstream consumer wiring the pipeline server-side had the
    choice of reaching for a private symbol or re-implementing it. Re-implementing is a trap rather
    than a chore, because it is not `csv.DictReader` plus `Model(**row)` — it carries the two rules
    below, each of which this workspace has already had to fix once:

    * **an empty cell becomes `None`, and the key is kept.** `MeasureBinRow.measure_kind` has a
      default, so `is_required()` is `False`, but the model then receives `None` rather than its
      default and fails on type. A `""` where this would have put `None` is a different failure again.
    * **`genome_build` is told to each row** (below), so a loader that omits it mints GRCh38
      identities for a GRCh37 module.

    `_load_csv_rows` remains as an alias so no caller breaks.

    `genome_build` is **told to each row**, not read from it. A coordinate is not absolute, so a row
    deriving an identity from one needs the module's assembly — and a pydantic model built from a CSV
    dict has no `module_spec.yaml` in scope. Injecting it here keeps the build declared exactly once
    (the yaml) while reaching every row: it is a private attribute, so it is not a column, reaches no
    parquet, and moves no digest. See `AuthoredModel._genome_build` for why per-row or per-CSV
    declaration was rejected. Callers that load a build-independent table — the resolution and fact
    sidecars, which carry their own `genome_build` column — leave it at the default and are unaffected.
    """
    errors: list[str] = []
    grouped: dict[tuple[str | None, str, str], tuple[str, list[str]]] = {}
    panel = row_model in _PANEL_MODELS
    rows: list[T] = []
    if not path.exists():
        return [], [CodedError("table_file_missing", f"{file_label} not found at {path}")], []

    try:
        with spec_csv_reader(path) as reader:
            if reader.fieldnames is None:
                return [], [CodedError("table_header_missing", f"{file_label} has no header row")], []
            for line_num, raw_row in enumerate(reader, start=2):
                surplus = surplus_cells(raw_row)
                if surplus:
                    if panel:
                        extra = CodedError(
                            "row_extra_cells",
                            "more values than header columns. Check for a shifted or extra column.",
                        )
                        grouped.setdefault((error_code(extra), "row", "surplus"), (extra, []))[1].append(
                            str(line_num)
                        )
                        continue
                    errors.append(
                        CodedError(
                            "row_extra_cells",
                            f"{file_label} line {line_num}: more values than header columns "
                            f"(surplus: {surplus}) — check for a shifted or extra column",
                        )
                    )
                    continue
                cleaned = _cells_as_loaded(raw_row)
                try:
                    row = row_model.model_validate(cleaned)
                    if isinstance(row, AuthoredModel):
                        row.with_genome_build(genome_build)
                    rows.append(row)
                    if line_numbers_out is not None:
                        line_numbers_out.append(line_num)
                except ValidationError as exc:
                    for err in exc.errors():
                        loc = " → ".join(str(x) for x in err["loc"])
                        text = f"{file_label} line {line_num} [{loc}]: {err['msg']}"
                        if panel:
                            cause = (err.get("ctx") or {}).get("error")
                            if isinstance(cause, CodedRefusal):
                                refusal = cause.error
                            elif _names_another_builds_contig(
                                row_model, err["loc"], err["input"], genome_build
                            ):
                                refusal = CodedError("contig_not_in_build", err["msg"])
                            else:
                                refusal = CodedError("row_rejected", err["msg"])
                            column = str(err["loc"][0]) if err["loc"] else "row"
                            reason = (error_code(refusal), column, err["type"])
                            line_numbers = grouped.setdefault(reason, (refusal, []))[1]
                            if not line_numbers or line_numbers[-1] != str(line_num):
                                line_numbers.append(str(line_num))
                            continue
                        if _names_another_builds_contig(row_model, err["loc"], err["input"], genome_build):
                            errors.append(CodedError("contig_not_in_build", text))
                        else:
                            errors.append(CodedError("row_rejected", text))
    except CodedRefusal as exc:
        # A prefix is not a table. Do not let a partial read determine coverage or a draft key.
        if line_numbers_out is not None:
            line_numbers_out.clear()
        return [], [exc.error], []
    for (_, field, _), (finding, line_numbers) in grouped.items():
        errors.append(
            restate_error(
                finding,
                f"{file_label} [{field}]: {len(line_numbers)} rows ({_examples(line_numbers)} by line). {finding}",
            )
        )
    return rows, errors, []


def _names_another_builds_contig(
    row_model: type[BaseModel], loc: tuple[int | str, ...], cell: object, genome_build: str
) -> bool:
    """Whether a refused `chrom` cell is a contig only another build names (`GL000209.1` in a GRCh38
    module), which is a wrong build and not a malformed row (RM378, the pm's read).

    The row model refuses an unplaced scaffold whatever the build, so the refusal arrives here as a field
    error. The predicate is `variant_checks._another_build_names_contig`, the one the post-resolution
    check asks of a filled contig too, so a contig no build names, or one both builds carry, stays
    `row_rejected` here and is not refused as filled. A table carrying its own `genome_build`
    column (a sidecar) is loaded at the default build, so the module's build says nothing about its rows.
    """
    if loc != ("chrom",) or not isinstance(cell, str) or "genome_build" in row_model.model_fields:
        return False
    return _another_build_names_contig(cell, genome_build)


#: The pre-0.5.1 spelling. Kept because it is imported across a package boundary and by consumers
#: outside this workspace; a rename that breaks them buys nothing. Not deprecated — same function,
#: two names, one of which no longer lies about being internal.
_load_csv_rows = load_csv_rows


def load_authored_table(
    spec_dir: Path, csv_name: str, *, line_numbers_out: list[int] | None = None
) -> tuple[list[AuthoredModel], list[str], list[str]]:
    """Read one authored table that is not a table kind and answer `(rows, errors, warnings)` (RM357).

    The one loader body for every `AUTHORED_NON_KIND_TABLES` entry, called by `validate_spec` and
    `compile_module` alike, so the two cannot come to disagree about a row (`@validate-refuses-all`).
    `([], [], [])` when the file is absent. Otherwise, in this order: the rows parse or they do not; a
    present file with no rows is an error, the answer every authored table gives (a header somebody
    meant to fill); the duplicate key goes through `_validate_table_kind`, so it reads as every other
    keyed table's does; and the entry's own `row_checks` run last.

    **A refused table keeps its rows for the other checks.** Both callers refuse on any error before a
    parquet could be built from them, but the pre-flight's other checks still read them: a
    `literature.csv` row cited only by a refused `meta.csv` would otherwise be reported as uncited in
    the same run, sending the author to the wrong file. On a duplicate key or a `row_checks` error every
    row parsed, so all of them are kept. On a **parse** error the set is incomplete, and the rows that
    parsed are kept only for a table that cites (`NonKindTable.cites`): the citing view is the one reader
    for which a partial set is better than none (only the malformed row's own citation can then read as
    uncited), while the overlay applied half-parsed would raise findings against the tables it corrects.
    A parse error returns before the key and the row checks, which read only a whole table.

    Not for the derived sidecars: those live under `derived/` or beside the spec through
    `_locate_sidecar`, and an authored table has exactly one legal name in exactly one legal place.
    """
    table = next((entry for entry in AUTHORED_NON_KIND_TABLES if entry.csv == csv_name), None)
    if table is None:
        raise ValueError(f"{csv_name} is not an authored table outside the table kinds")
    path = Path(spec_dir) / table.csv
    if not path.is_file():
        return [], [], []
    model: type[AuthoredModel] = table.model
    rows, errors, warnings = load_csv_rows(path, model, table.csv, line_numbers_out=line_numbers_out)
    if errors:
        return (rows if table.cites else []), errors, warnings
    if not rows:
        return [], [CodedError("table_empty", f"{table.csv} is present but has no rows.")], warnings
    duplicates: set[int] = set()
    key_errors, key_warnings = _validate_table_kind(
        table.csv, table.model, rows, duplicate_indices=duplicates
    )
    if duplicates and table.model is ConditionFactRow:
        # Match each refusal to its own group, even when other keys intervene.
        keyfn = _TABLE_DUPE_KEYS[ConditionFactRow]
        intervals: dict[_RowKey, set[str]] = {}
        for row in _model_rows(rows, ConditionFactRow):
            if row.interval:
                intervals.setdefault(keyfn(row), set()).add(row.interval)
        repeated = iter(i for i, e in enumerate(key_errors) if error_code(e) == "duplicate_row_key")
        for index in sorted(duplicates):
            choices = intervals.get(keyfn(rows[index]), set())
            i = next(repeated)
            advice = "Unit does not split a group. Keep one figure, on the scale the source prints."
            if len(choices) > 1:
                advice = f"Choose one interval ({' or '.join(sorted(choices))}) for this figure."
            key_errors[i] = restate_error(key_errors[i], f"{key_errors[i]}. {advice}")

    if duplicates and table in _PANEL_COMPANIONS:
        keyfn = _TABLE_DUPE_KEYS[table.model]
        keys = [str(keyfn(rows[i])) for i in sorted(duplicates)]
        errors.append(
            CodedError(
                "duplicate_row_key",
                f"{table.csv}: {len(keys)} repeated keys ({_examples(keys)}).",
            )
        )
        return rows, errors, warnings
    errors.extend(key_errors)
    warnings.extend(key_warnings)
    errors.extend(table._check_rows(rows))
    return rows, errors, warnings


def load_spec_variants(spec_dir: Path) -> tuple[list[VariantRow], list[str], list[str]]:
    """A spec directory's `variants.csv`, loaded and re-stamped for the build the module declares.

    The other half of RM41. Two enricher checks take rows rather than a `spec_dir` —
    `acmg.verify_acmg_sf` and `identifiers.check_identifiers` — unlike every other pass, so a caller
    has to do this itself, and doing it *right* means three steps rather than one: read the declared
    build out of `module_spec.yaml`, inject it into every row, and then re-stamp the identities, since
    `VariantRow._freeze_identity` runs at construction where the yaml is not in scope.

    Missing or unreadable yaml falls back to `DEFAULT_GENOME_BUILD` (compiling that directory refuses
    it, and `validate` reads a refused file's stated build raw instead, RM679) — this is a read-only
    check helper, not the enrichment path, which refuses rather than choose a build for a module
    whose declaration cannot be read (it writes facts back).

    Returns `(variants, errors, warnings)`; an absent `variants.csv` is an empty list and one error,
    exactly as `load_csv_rows` reports it.
    """
    spec_dir = Path(spec_dir)
    config = None
    if (spec_dir / "module_spec.yaml").exists():
        config, _, _ = _load_yaml(spec_dir / "module_spec.yaml")
    build = config.genome_build if config else DEFAULT_GENOME_BUILD
    variants, errors, warnings = load_csv_rows(
        spec_dir / "variants.csv", VariantRow, "variants.csv", genome_build=build
    )
    # The stated species decides whether the warning carries the human join advice (RM679).
    warnings.extend(restamp_for_build(variants, build, species=config.species if config else None))
    return variants, errors, warnings


def _load_kind_rows[T: BaseModel](
    spec_dir: Path, kinds: tuple[tuple[str, type[T]], ...]
) -> dict[str, list[T]]:
    """The shared body behind `load_citing_rows` and `load_binning_rows` — load the named kinds that
    are present beside a spec, keyed by CSV name.

    One body rather than two, so the two public loaders cannot drift on where a table lives or on what
    an unparseable one does. Row errors are raised rather than returned: a caller wanting the per-row
    diagnosis has `validate_spec`, and a pass reading citations out of a table it could not parse would
    silently under-report.
    """
    spec_dir = Path(spec_dir)
    config, _, _ = _load_yaml(spec_dir / "module_spec.yaml")
    declared_build = config.genome_build if config else DEFAULT_GENOME_BUILD
    out: dict[str, list[T]] = {}
    for csv_name, model in kinds:
        # `spec_dir / csv_name`, never `_locate_sidecar`: that resolver is scoped to the
        # machine-written sidecars, and an authored table has exactly one legal name in exactly one
        # legal place (RM49/RM51). Both compile-side load loops read authored kinds this way, and a
        # reader that resolved them differently would find a table the compiler does not — which for
        # this function would mean the enricher writing `literature.csv` rows for citations
        # `_cross_check_literature` then reports as orphans.
        path = spec_dir / csv_name
        if not path.is_file():
            continue
        rows, errors, _ = _load_csv_rows(path, model, csv_name, genome_build=declared_build)
        if errors:
            raise ValueError(f"{csv_name} is invalid: {errors[0]}")
        out[csv_name] = rows
    return out


def load_citing_rows(spec_dir: Path) -> dict[str, list[BaseModel]]:
    """Every **citing** table present beside a spec, keyed by CSV name — the annotation rows that
    ground their own claim with a `pmid` (`MeasureBinRow.pmid` RM47, `PharmVariantRow.pmid` RM132).

    Public because a second tier needs it: the enricher's literature pass has to check these pointers
    alongside `studies.csv`, and its two alternatives were importing a private symbol or hand-keeping a
    parallel list of the citing kinds — the RM40/RM41 shape exactly, and the list would go stale on the
    next kind that declares the column.

    Supersedes `load_binning_rows`, which stays and still means what it always did: it reads the
    binning kinds only, so a caller wanting *the citations a module makes* wants this one.
    """
    return _load_kind_rows(spec_dir, _CITING_TABLE_KINDS)


def load_binning_rows(spec_dir: Path) -> dict[str, list[MeasureBinRow]]:
    """Every **binning** table present beside a spec, keyed by CSV name (RM47).

    Narrower than `load_citing_rows` since 0.7 and deliberately kept: a caller asking for the binning
    kinds is asking about thresholds, not about citations, and quietly widening what it returns would
    hand such a caller `PharmVariantRow`s where it expects `MeasureBinRow`s.
    """
    return _load_kind_rows(spec_dir, _BINNING_TABLE_KINDS)


@runtime_checkable
class _Pmid(Protocol):
    pmid: str | None


def _pmid(row: BaseModel) -> str | None:
    if not isinstance(row, _Pmid):
        raise TypeError(f"{type(row).__name__} has no pmid attribute")
    return row.pmid


def _citations_over(rows_by_csv: _Tables, kinds: tuple[tuple[str, type[BaseModel]], ...]) -> list[str]:
    """The shared body behind `table_citations` and `binning_citations`."""
    seen: dict[str, None] = {}
    for csv_name, _model in kinds:
        for row in rows_by_csv.get(csv_name) or []:
            if pmids := _pmid(row):
                for pmid in extract_pmids(pmids):
                    seen.setdefault(pmid, None)
    return list(seen)


def table_citations(rows_by_csv: _Tables) -> list[str]:
    """Digit-only PMIDs the module's annotation tables cite, de-duplicated — **every** citing kind
    (`MeasureBinRow.pmid` RM47, `PharmVariantRow.pmid` RM132).

    Takes the whole table-kind map a caller already holds and reads only the citing kinds out of it, so
    a caller cannot accidentally hand over a `haplotypes.csv` (no `pmid` column) and get an attribute
    error. The kind set is derived from the models, never hand-listed, so a kind that gains the column
    is read here without an edit.

    First-occurrence order rather than sorted, because it feeds emission order downstream (P7), and
    normalization goes through `extract_pmids` so a table pointer and `studies.csv` cannot drift into
    two spellings of one citation.
    """
    return _citations_over(rows_by_csv, _CITING_TABLE_KINDS)


def binning_citations(rows_by_csv: _Tables) -> list[str]:
    """Digit-only PMIDs the **binning** tables cite (`MeasureBinRow.pmid`), de-duplicated.

    Narrowed by `table_citations` since 0.7 the same way `load_binning_rows` is by `load_citing_rows`,
    and kept for the same reason. Nothing inside the compiler calls it any more: the literature
    cross-check must read every citation site, and this one answers a question about thresholds.
    """
    return _citations_over(rows_by_csv, _BINNING_TABLE_KINDS)


#: The `Defaults` fields a `VariantRow` may also carry on the row, resolved before hashing (RM37).
_DEFAULTED_VARIANT_FIELDS: tuple[str, ...] = ("curator", "method", "priority")


def _resolve_spec_defaults(rows: Sequence[BaseModel], defaults: Defaults) -> None:
    """Replace each row's `curator`/`method`/`priority` with its **effective** value, in place (RM37).

    `defaults:` in `module_spec.yaml` and the cell on the row are two spellings of one value, and
    which one a module uses is a matter of where the author typed it. Hashing the cell alone made the
    two spellings different content — so `compile → reverse → compile` moved `content_signature` for
    any module that wrote the value per row, because `reverse_module` re-emits it in the other place
    (it infers the module default from the commonest value and blanks the matching cells). The data
    was never lost: `artifact.digest` was byte-identical, because the *compile* side has always
    resolved the same `row value or default`. Only the pre-resolution identity disagreed with itself.

    Resolving here makes the signature a function of what the module *means* rather than of where it
    was written, which is the property a content-dedup key needs.

    **A value equal to the `Defaults` model's own default is written back as `None`, not as itself.**
    That is not a special case — it is the same normalization `integrity.content_signature` already
    applies to `genome_build` and to every unset optional column (`exclude_none=True`), and it is what
    keeps the change targeted: a module that never mentions `curator`/`method`, or names the built-in
    values, keeps its existing signature byte for byte. What moves is a module that states something
    else, which is exactly the module whose two spellings were being hashed apart.
    """
    model_defaults = {name: Defaults.model_fields[name].default for name in _DEFAULTED_VARIANT_FIELDS}
    for row in rows:
        for name, model_default in model_defaults.items():
            authored = getattr(row, name)
            effective = authored if authored is not None else getattr(defaults, name)
            setattr(row, name, None if effective == model_default else effective)


def spec_tables(spec_dir: Path) -> tuple[dict[str, list[BaseModel]], str]:
    """The parsed, defaults-folded authored rows `content_signature` hashes, and the declared build.

    PUBLIC, and the reason is that everything finer than a whole-module hash needs these rows and had
    no way to get them (S53). `content_signature` returned only the digest, so a tool answering *what
    moved between two versions of this module* — per table, per row — had to rebuild the mapping
    outside, and rebuilding it meant restating the then-private table roster (now `TABLE_KINDS`)
    and the `defaults:` fold (`_resolve_spec_defaults`, `_DEFAULTED_VARIANT_FIELDS`).

    **The fold is the part that silently produces a wrong answer**, which is why this returns the
    finished mapping rather than exporting the pieces. A caller hashing `load_csv_rows` output directly
    gets a different digest from `content_signature` for the same module: measured on
    `reference_examples/hfe_hemochromatosis`, writing one `curator` value on every variant row in one
    copy and the identical value under `defaults:` in another, `content_signature` agrees across the
    pair (correct — RM37) while the raw-rows build disagrees, so a per-table comparison built the
    obvious way reports twelve changed rows where there are none. Exporting `TABLE_KINDS` and
    `_resolve_spec_defaults` separately would hand out three pieces that must be assembled in one
    order — load with the declared build injected, fold, then hash — and the order is the easy half to
    get wrong. One function that returns the finished mapping cannot be assembled wrongly.

    **The roster is authored tables only**, so the licensing table is outside it: `sources.csv` /
    `licensing.csv` is hashed by `integrity.source_signature` instead, and neither renaming it nor
    editing a cell in it moves `content_signature`. Both verified on the same example. That is correct
    — the licence layer is its own identity — and it is stated here because it is the one authored,
    hand-editable table a licence audit sends an author looking for.

    Raises `SpecError` (a `ValueError`) if `module_spec.yaml` cannot be loaded, since 0.16 (RM748), and
    `ValueError` if a present data CSV fails validation, exactly as `content_signature` does. For the full hash also pass the stated species from
    `load_spec` to the format helper. This public pair keeps its original shape.
    """
    spec_dir = Path(spec_dir)
    return _tables_for_config(spec_dir, config=load_spec(spec_dir / "module_spec.yaml"))


def _tables_for_config(spec_dir: Path, *, config: ModuleSpecConfig) -> tuple[dict[str, list[BaseModel]], str]:
    """Read authored rows under a loaded config."""
    # The declared build is part of the content, not metadata about it: identical coordinate rows on
    # two assemblies describe two different loci. So there is no default to fall back to when the yaml
    # will not load: rows stamped for a guessed build are rows the signature would never hash (RM748).
    declared_build = config.genome_build
    kinds: list[tuple[str, type[BaseModel]]] = [
        ("variants.csv", VariantRow),
        ("studies.csv", StudyRow),
        *((csv_name, model) for csv_name, _parquet, model in TABLE_KINDS),
        # The authored tables that are not table kinds (RM357) are authored input, so they are content.
        # A cell a model marks `exclude=True` stays outside the hash: the overlay's three provenance
        # cells (`reason`/`decided_by`/`decided_at`, S87: rewording a reason is a patch, not a new
        # identity) and the meta-table's stamped `members_key`. No published module's signature moves:
        # `content_signature` skips a table this loop finds no file for, exactly as an unset optional
        # column contributes nothing.
        *((table.csv, table.model) for table in AUTHORED_NON_KIND_TABLES),
    ]
    tables: dict[str, list[BaseModel]] = {}
    for csv_name, model in kinds:
        path = spec_dir / csv_name
        if not path.is_file():
            continue
        rows, errors, _ = _load_csv_rows(path, model, csv_name, genome_build=declared_build)
        if errors:
            raise ValueError(f"cannot compute content_signature: {csv_name} is invalid: {errors[0]}")
        if model is VariantRow:
            # The only model carrying `Defaults`' fields. Safe to mutate: these rows were loaded here
            # and go nowhere else — the compile path loads its own copy.
            _resolve_spec_defaults(rows, config.defaults)
        tables[csv_name] = rows
    return tables, declared_build


def content_signature(spec_dir: Path) -> str:
    """Stable content identity over the raw authored data CSVs — name- and Ensembl-independent.

    Reads `variants.csv`, `studies.csv`, and any present 0.4 table CSVs, validates each row, and
    hashes the normalized + deterministically-sorted rows via
    `just_dna_format.integrity.content_signature`. The data is read **as authored** (no Ensembl
    resolution, no parquet build), so this is cheap and reference-independent — a client can compute
    it without recompiling and dedup against a registry, surviving both metadata-strip and a recompile
    against a different reference. Raises `ValueError` if `module_spec.yaml` cannot be loaded or a
    present data CSV fails validation.

    "As authored" means the *rows*, not the *spelling*: `module_spec.yaml`'s `defaults:` block is
    folded into each variant row first (`_resolve_spec_defaults`, RM37), because a value written once
    under `defaults:` and the same value written on every row are the same content.

    This hashes the `spec_tables` pair plus a stated species. A consumer wanting the rows behind
    the digest calls that instead of restating the roster and the fold (S53).
    """
    return _signature_for_config(Path(spec_dir), config=None)


def _signature_for_config(spec_dir: Path, *, config: ModuleSpecConfig | None) -> str:
    """Hash the same authored rows on both paths, keeping any authority-key strip from compile.

    The defaults, the build and the stated species all come from that one config (RM664, RM652).
    """
    if config is None:
        config = load_spec(spec_dir / "module_spec.yaml")
    tables, build = _tables_for_config(spec_dir, config=config)
    return _content_signature(tables, build, species=config.species)
