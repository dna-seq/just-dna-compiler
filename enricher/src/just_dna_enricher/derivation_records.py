"""Offline declarations of changes to the tables an enricher release writes (RM399, RM441)."""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from typing import Annotated, Self

from just_dna_compiler.hints import DERIVED_TABLE_MODELS
from just_dna_format.base import field_first_seen, vocabulary
from just_dna_format.identity import Version, parse_version
from just_dna_format.layout import SOURCES_CSV, sidecar_key
from just_dna_format.release_records import release_version
from just_dna_format.vocab import check_vocab
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

from just_dna_enricher.caches import LANES_BY_NAME

VALID_ENRICHER_DERIVATION_CAUSES: frozenset[str] = frozenset({"lane_moved", "derivation_corrected"})

# The tagged writers shipped with their row models. Later optional columns and filename aliases
# do not move a table's first release.
_FIRST_PRODUCED = {
    sidecar_key(name): min(map(parse_version, field_first_seen(model).values()))
    for name, model in DERIVED_TABLE_MODELS.items()
}


def _table_key(table: str) -> str:
    key = sidecar_key(table)
    if key not in _FIRST_PRODUCED:
        raise ValueError(f"unknown derived table: {table!r}")
    return key


ReleaseLabel = Annotated[str, StringConstraints(min_length=1, pattern=r"\S")]
RoadmapItem = Annotated[str, StringConstraints(pattern=r"^RM[1-9][0-9]*$")]


class DerivationChange(BaseModel):
    """One change reaching a derived table. A lane's predecessor may have had no release label."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    table: str
    cause: str = Field(
        json_schema_extra=vocabulary("enricher_derivation_cause", VALID_ENRICHER_DERIVATION_CAUSES)
    )
    items: tuple[RoadmapItem, ...] = Field(min_length=1)
    lane: str | None = None
    old_release: ReleaseLabel | None = None
    new_release: ReleaseLabel | None = None

    @field_validator("table")
    @classmethod
    def _check_table(cls, table: str) -> str:
        return _table_key(table)

    @field_validator("cause")
    @classmethod
    def _check_cause(cls, cause: str) -> str:
        return check_vocab(cause, VALID_ENRICHER_DERIVATION_CAUSES, "cause")

    @model_validator(mode="after")
    def _check_lane_move(self) -> Self:
        if self.cause == "lane_moved":
            if self.lane not in LANES_BY_NAME:
                raise ValueError(f"a lane move requires a known cache lane, got {self.lane!r}")
            if self.new_release is None:
                raise ValueError("a lane move requires the new release label")
        elif any(value is not None for value in (self.lane, self.old_release, self.new_release)):
            raise ValueError("only a lane move carries a lane or its release labels")
        return self


def _correction(table: str, *items: str) -> DerivationChange:
    return DerivationChange(table=table, cause="derivation_corrected", items=items)


# RM372's old repo just-dna-seq/ensembl_variations (2205d5ed) carried no label. The split
# repo just-dna-seq/ensembl_variations_split (ee964d71) names its release in manifest.json.
DERIVATION_RECORDS: dict[str, tuple[DerivationChange, ...] | None] = {
    # RM372/RM267: the split Ensembl release changed insertion placements.
    "0.8.0": (
        DerivationChange(
            table="resolution.csv",
            cause="lane_moved",
            items=("RM372", "RM267"),
            lane="ensembl",
            old_release=None,
            new_release="ensembl-variation-2026_07_13-vep116.0",
        ),
        # RM383 retires an unearned resolution source on --rederive and an unearned authority
        # on a whole concordance rewrite. RM379 records the consulted authorities; RM373 labels them.
        _correction(SOURCES_CSV, "RM373", "RM379", "RM383"),
        # RM370 stopped writing header-only sidecars. RM361 withheld unanswered lookups and
        # unstated releases; RM373 replaced run dates and fixed release labels on fact rows too.
        _correction("frequencies.csv", "RM361", "RM370"),
        _correction("gene_metrics.csv", "RM361", "RM370", "RM373"),
        _correction("gene_validity.csv", "RM361", "RM370"),
        _correction("clinical_assertions.csv", "RM370", "RM373"),
        _correction("expression_effects.csv", "RM373"),
        _correction("gwas_effects.csv", "RM354", "RM373"),
        _correction("literature.csv", "RM258", "RM361", "RM370"),
        _correction("clin_sig_concordance.csv", "RM370"),
        _correction("clin_sig_authority_calls.csv", "RM370"),
    ),
    # RM398 changes the witness and its licence row, RM400 drops off-primary loci. RM397/401/403/407 do neither.
    "0.8.1": (_correction("resolution.csv", "RM398", "RM400"), _correction(SOURCES_CSV, "RM398")),
    # RM410 moves the constraint lane, RM417 relabels API rows. RM408/411/413–416 concern provisioning or warnings.
    "0.8.2": (
        *(
            DerivationChange(
                table=table,
                cause="lane_moved",
                items=("RM410",),
                lane="constraint",
                old_release="gnomad_v4.1_constraint",
                new_release="gnomad_v4.1.2_constraint",
            )
            for table in ("gene_metrics.csv", SOURCES_CSV)
        ),
        _correction("gene_metrics.csv", "RM417"),
        _correction(SOURCES_CSV, "RM417"),
    ),
    # RM420 refreshes whichever pulled lanes are stale. RM409/418/421–423 affect downloads, pacing, warnings and attestation.
    "0.8.3": None,
    # RM428 restores missing GWAS rows and their licence row after the first page was refused. RM425–427 change text.
    "0.8.4": (_correction("gwas_effects.csv", "RM428"), _correction(SOURCES_CSV, "RM428")),
    # RM438 checks back-filled rsIDs against alleles. RM432: offline over an unreadable constraint snapshot, 0.8.4
    # wrote `not_found` gene rows (and their licence row) naming a release it never opened; 0.8.5 writes none and
    # names the genes as never asked (the lead, 2026-11-27). RM434/436 change wording and a dependency floor.
    "0.8.5": (
        _correction("resolution.csv", "RM438"),
        _correction("gene_metrics.csv", "RM432"),
        _correction(SOURCES_CSV, "RM432"),
    ),
    # RM439 describes an authored field and RM440 reports the rsID loss already introduced in 0.8.5.
    "0.8.6": (),
    # RM442 corrects text written into AlphaGenome licence rows. RM444 changes advice to a caller.
    "0.8.7": (_correction(SOURCES_CSV, "RM442"),),
    # RM445 repairs caches serving old data under newer labels; the affected lanes and releases depend on the cache.
    "0.8.8": None,
    # RM448 restores withheld loci. RM446/447/449/451/452 affect diagnostics, drafting, compilation or failed reads.
    "0.8.9": (_correction("resolution.csv", "RM448"), _correction(SOURCES_CSV, "RM448")),
    # RM453 changes the compiler's reading of resolution.csv (a compiled-output change, the format's record), RM456 log
    # discovery. RM455 refuses a client built with `batch_size` 0, which answered `{}`; no default setting is 0, so
    # no derivation at the shipped settings moves ("Nothing a module resolves moves", its CHANGELOG entry).
    "0.8.10": (),
    # RM454 restores mixed-case constraint rows. RM404/412/430/431/437/443/458/461–467/470 add routes, gates or parity checks.
    "0.9.0": (_correction("gene_metrics.csv", "RM454"), _correction(SOURCES_CSV, "RM454")),
    # RM350 adds HLA attribution. RM498's STRchive assertions and terms come only from a new command
    # (`strchive-validity`), so a plain run fills them and nothing written earlier is wrong. RM471 answers a
    # provenance_regex that a loaded machine left null in quotes_found. RM385 lets an offline run
    # given a FASTA answer placements 0.9 could not ask. A plain run fills them, and an online run
    # reads the same bases as before (S164). S167 indexes that FASTA without changing its bases.
    # RM460 and desk #469 change compiled warning counts. RM399/RM441 describe derivations, RM435,
    # RM265 and RM302 add authored fields, and RM468 stores answers already given. RM487 adds CLI help, RM488
    # isolates a test build, RM490 changes a lookup's payload, RM491–RM493 change words, and RM494 orders drafted
    # citations, which are authored rows. RM499 moves the ClinVar-GKM build pin; a pull reads the hub's snapshot.
    "0.10.0": (
        _correction(SOURCES_CSV, "RM350"),
        _correction("literature.csv", "RM471"),
    ),
    # RM501: offline, 0.10 re-derived a merged rsID's recorded placement into `not_found` and lost an unsupported
    # one; 0.11 places both from dbSNP history (with `dbsnp_history_release`) or marks them withdrawn, and a placed
    # merge writes the dbSNP licence row. RM502: a first back-fill among several candidate rsIDs now takes the
    # lowest number, and a re-derivation keeps a recorded one. RM496: `supplementary_files` is a new
    # `literature.csv` column, unknown on every 0.10 row; an online run fills it without refetching. RM472, RM459
    # and RM505 answer lookups 0.10 withheld or failed on, which a plain run fills; RM473-RM481 and RM486 change
    # checks, words, permissions and concurrency. RM500 adds the local FASTA reason to a CPIC draft warning.
    # RM469, RM478, RM482 and RM503 are tests only. RM508: a failed ClinVar-only lookup used to record a cache
    # miss and credit Ensembl in sources.csv. Repair the snapshot and re-derive to replace that recorded answer.
    "0.11.0": (
        _correction("resolution.csv", "RM501", "RM502", "RM508"),
        _correction(SOURCES_CSV, "RM501", "RM508"),
        _correction("literature.csv", "RM496"),
    ),
    # RM515 (with review round 1's O1 and round 2's K1): an rsID dbSNP serves without a placement, or one the
    # history lane lists unsupported, is judged against the lane online as offline, so a re-derive may write
    # `withdrawn` where 0.11 kept Ensembl's placement, or a live dbSNP placement (`authority` dbsnp) with its
    # licence row. RM504 reads an online contig a local FASTA does not bind from seqrepo and RM525 keeps an
    # offline run's sequence reads local, so the sequence-derived cells move for those runs. RM518 asks ClinVar
    # at a right-shifted indel's leftmost spelling; review round 1's C1 corrected it, so a subject no authority
    # was asked about leaves the concordance and an unasked leg is recorded `unchecked`. RM495 and RM517 change
    # drafts, which are authored tables; RM514, RM489, RM516, RM519 and RM526 move no derived row. RM534, a patch
    # from main, stops a second gnomAD constraint pass writing ClinGen's licence row at layer `gene_metrics`.
    # The re-cut (D22) added: RM506, a merged rsID whose final target dbSNP withdrew takes that target's archived
    # placement and `withdrawn`; RM569, a re-run keeps a `source=manual` row of a variant no table names where 0.11
    # dropped it; RM570, CIViC and PubMind find an indel at every anchored spelling, so the concordance tables and
    # their licence rows move. RM580 to RM582 move only the `allele_function` record of `verification.json`, and
    # RM527, RM586 and RM556 only verification records too, which this record does not key. RM536 is the
    # compile's (RELEASE_RECORDS); RM572 stops new rows for a kept manual row and corrects none written before.
    "0.12.0": (
        _correction("resolution.csv", "RM504", "RM506", "RM515", "RM525", "RM546", "RM569"),
        _correction(SOURCES_CSV, "RM515", "RM534", "RM570"),
        _correction("clinical_assertions.csv", "RM518"),
        _correction("clin_sig_concordance.csv", "RM518", "RM570"),
        _correction("clin_sig_authority_calls.csv", "RM518", "RM570"),
    ),
    # RM597: a full --rederive kept the licence row of a source only a kept `source=manual` resolution.csv row names,
    # where 0.12.0 retired it. RM606: a gwas run whose one page outlasted the read timeout now writes the subjects
    # it answered, where 0.12.0 wrote nothing (as RM428's restored rows were declared). RM585, RM591, RM592 and RM612
    # change text, a log line, a verification record's detail or where `cache verify` looks; RM595 changes what a
    # CPIC draft writes into the authored `haplotypes.csv`, which no derivation record keys.
    "0.12.1": (
        _correction(SOURCES_CSV, "RM597", "RM606"),
        _correction("gwas_effects.csv", "RM606"),
    ),
    # RM616 changes `GwasResult.requests_made` for a client that is not ours, a count no table holds. RM614 makes a
    # refused `strict` gwas run leave `gwas_effects.csv` and its licence row as they were, where 0.12.1 wrote both
    # before refusing; the rows such a run wrote are the rows a best-effort run writes now, so none is corrected.
    "0.12.2": (),
    # RM631: a gnomAD rsID batch carrying a multi-allelic rsID now answers, where 0.12.2 lost the whole gnomAD link,
    # so the rows that link places are written. RM617, RM618, RM622, RM626, RM627 and S244 change text, an error's
    # type or what a draft writes into the authored `model_terms.csv`; RM623 changes a lookup hint, which no table
    # holds; RM629 makes duckdb 2 read as 1.x does; RM630 moves only a verification record, which this record does
    # not key.
    "0.12.3": (_correction("resolution.csv", "RM631"),),
    # RM601: `enrich --rederive` on a coordinate-only haplotype site now writes its authored alleles as ALTs into
    # `resolution.csv`, with their ids and a `left_aligned` verdict, where 0.12 wrote none (INTEGRATION_0_13's corrected
    # derivations); the published 0.13.0 wheel recorded this release as empty, corrected in the first patch after it.
    # RM560 repair 1 skips drafted copies per row in the ClinPGx and CPIC legs, which write verification records only;
    # ClinVar keeps its complete comparison, so clin_sig_concordance.csv is unchanged. RM646 (with review round 1's K1)
    # refuses a malformed value a client used to stringify; no recorded reply carried one, so no row written before is
    # wrong. RM647 part 1 corrects a bare-number rsID asked through `check_rsids`, `classify_rsid` and `lookup_variant`,
    # never through `enrich`, whose rsIDs are validated `rs<digits>` first. RM624, RM640, RM641 and RM562 change what a
    # drafter writes into authored tables; RM610, RM611, RM613, RM615, RM616, RM606 and RM612 add fields, a plan path or a
    # report; RM561 and RM630 move a lane status and a verification record; RM634 changes words. RM544 and C5 retype
    # and replace asserts with the same checks. RM545, RM593, RM604, RM605 and RM639 are the compile's.
    "0.13.0": (_correction("resolution.csv", "RM601"),),
    # RM602: a repeated `enrich --offline` keeps the `resolution.csv` placement filed under a study's lead rsID when the
    # variant is authored by coordinate, and the `not_found` row an `overrides.csv` correction applies to, where 0.13.0
    # dropped both on the next run. RM651 withholds one malformed subject where a whole call used to fail; no real reply
    # has carried such a value, so no row written before is wrong (RM646's reasoning in 0.13.0). RM657 and RM662 change a
    # verification record's `detail`, which this record does not key; RM659 changes a plan's count, RM419 the pacing,
    # RM654 a command's error line; RM603 and RM661 change what a drafter writes into authored tables; RM645 is tests.
    # RM664, RM632, RM635, RM636, RM649 and RM655 are the compile's.
    "0.13.1": (_correction("resolution.csv", "RM602"),),
    # RM607: both gwas routes sort a multi-trait association's `trait_efo_id` and `trait` by EFO id, the label kept with
    # its id, so a fresh run can move `gwas_effect_signature` on a table 0.13 wrote with such a row (INTEGRATION_0_14's
    # corrected derivations). RM496 (with RM671's preprint route) is a fill, not a correction: 0.13 left a body miss of an
    # article with supplements unsettled (`settled_quotes` settles a fulltext miss only when `supplementary_files` is
    # False), so no recorded count is wrong, and a `--rederive` with the `supplements` extra settles it (the 0.11.0
    # record's RM472/RM459/RM505 reasoning). RM609's `gwas_summary_stats.csv`, RM607's offline lane, RM608's drafted
    # rsIDs, RM669's open positions as resolution subjects and RM683's species placements add rows to tables or for
    # modules 0.13 had none for; RM667 and RM685 refuse or decline a module stating a species 0.13 cannot read. RM574
    # bounds how many model terms the frequency pass asks and, on a rerun, takes a Catalog pair's orientation from a
    # resolved row already written. RM551, RM552, RM555, RM583, RM628, RM633, RM642, RM647, RM656, RM658, RM665, RM668,
    # RM672 and RM684 change a lane, a report, a field, a check or words; RM533, RM608, RM620, RM625, RM626 and RM669
    # change what a drafter writes into authored tables; RM592 moves only a verification record. The reference
    # examples' re-verification for RM652 is data refreshed online, not a code change. RM266, RM378, RM587, RM594,
    # RM652's compile half, RM666, RM673 and RM679 are the compile's (RELEASE_RECORDS).
    "0.14.0": (_correction("gwas_effects.csv", "RM607"),),
    # 0.14.1 moves the enricher only to carry the compiler floor: RM678 is the compile's and the enricher's code is
    # unchanged since 0.14.0, so no derivation is corrected.
    "0.14.1": (),
    # RM643 corrects resolution.csv: the placement check keyed a missing position as 0 and a missing chromosome or
    # allele as the text `None`, so a row's witness verdict, or whether a disputed locus was withheld, could come from
    # another locus. RM712 refreshes only a verification record (`clinpgx check`), RM720 changes a warning's words and
    # a drafted note in an authored table, and RM644 types the Atlas client; RM681's selector withholding is the
    # compile's (RELEASE_RECORDS).
    "0.14.2": (_correction("resolution.csv", "RM643"),),
    # Examined, and empty. RM725 changes only what `clinpgx check` matches, a verification record beside the authored
    # tables (RM712 was recorded the same way); RM726 changes how the Atlas type stubs are generated at build time; S280
    # silences a polars warning in the GWAS Catalog builder, whose output a test pins unchanged.
    "0.14.3": (),
    # RM730 rewrites what `resolution.csv` records for an authored `<DEL:n>` beside its rsID: `authored_event` reads
    # `same_event` where 0.14.3 wrote `undecided`, so `--rederive` refreshes a verdict an earlier run left. RM729 changes
    # only `validate`'s and `compile`'s info lines, and RM732 part 1 a field description; neither moves a derived table.
    "0.14.4": (_correction("resolution.csv", "RM730"),),
    # Four changes reach `resolution.csv`. RM699: the species pass counts a recorded row as covered only on the module's
    # own assembly, so a GRCh38 row left from before a species was stated is asked again rather than kept. RM700: a
    # species placement of a substitution is written only after its reference base is read, where 0.14 wrote it unread.
    # RM701: the species pass prunes rows for variants the module no longer authors. RM747 (its symbolic half): a
    # recorded `authored_event` for a symbolic allele binds the ALT list, so a 0.14.4 `same_event` over an edited length
    # is refreshed by `--rederive`. RM695: the summary-statistics matcher reads an indel only in the study's
    # other-then-effect order, so a 0.14 `gwas_summary_stats.csv` may hold a row for the mirrored indel (the table merges,
    # so the fix is a delete and re-run, INTEGRATION_0_15). Not recorded: RM721 changes the terms `draft` and `pgx` write
    # for CPIC, but a re-draft keeps a pre-0.15 licence row and reports it, so no re-run corrects one (RM723 re-recorded
    # the examples' rows by hand); RM285 changes the `mitomap` lanes and what `draft-panel` writes into authored tables,
    # and no derived table reads either lane; RM703 changes only `enrich_clinpgx`'s warnings, a cross-check beside the
    # authored tables. RM714 guards the ClinVar publish and RM705 the GTEx and GWAS Catalog lanes' provenance, and no
    # lane's release moved; RM692 and RM718 change how the readers declare their comparisons, and no answer moves.
    # RM686, RM689, RM690, RM691, RM702, RM704, RM706, RM710, RM711, RM713, RM715, RM719, RM727 and RM728 change a result
    # field, a verification record, a transport, a gate, a refusal or words. RM707 is the compile's (RELEASE_RECORDS),
    # as are RM675, RM680, RM682, RM687, RM688, RM693, RM708, RM716 and RM717; RM697 and RM698 are the format's.
    "0.15.0": (
        _correction("resolution.csv", "RM699", "RM700", "RM701", "RM747"),
        _correction("gwas_summary_stats.csv", "RM695"),
    ),
    # RM753 and RM754 change what the CPIC readers and the `cpic` snapshot builder answer, and what `draft` writes into
    # authored tables (drafting appends, so a re-draft never rewrites an earlier row). No derived table a pass writes
    # beside a module moves, so nothing is for `--rederive` to correct.
    "0.15.1": (),
    # RM756 and RM760 move only the verification record of `check_variant_impact` (a key the Atlas rejects reads as
    # `skipped: no_credential`), as RM725 did. RM759 is a description, RM758 the compiler's warning, RM752 tests and
    # texts. No derived table moves.
    "0.15.2": (),
    # RM735 prints more, RM738 restarts a download, RM739 and RM740 refuse, RM749 moves where a cache is looked for, and
    # RM736 changes which cells a lookup by trait or tissue matches (no lane is known to hold one). No derived table moves.
    "0.15.3": (),
    # Each item was classified against v0.15.3's code, and the contested ones run on both trees over the same doubles.
    # `resolution.csv`, three items, all for `--rederive` (a plain run keeps what is recorded). RM747 (its insertion
    # half; 0.15.0 declared the symbolic one): `judged_coordinate` binds every stated ALT list, where 0.15.3 bound one
    # only when it held a symbolic allele, so an ALT-only edit kept a stale `same_event`. RM783: 0.15.3 judged the
    # first subject under a key alone; 0.16 judges every ALT list stated at the coordinate and binds the members that
    # agree, so `authored_event` can move both ways (a blank first row beside a wrong ALT reads `different_event`; a
    # first row elsewhere beside an agreeing one reads `same_event`), and no locus cell moves. RM745: a species
    # placement of a multi-base substitution is read against the whole reference span, where 0.15.3 read one base and
    # wrote the row `resolved` unread; a re-derivation drops the locus when a sibling survives, and a row whose only
    # locus it was is carried and named in `withheld_rsids`, so that one is deleted by hand (INTEGRATION_0_16).
    # `literature.csv`: RM789, a worksheet whose declared range is narrower than its cells. 0.15.3 searched the
    # declared range, counted the file as read and recorded a settled miss; `literature --rederive` finds the quote.
    # RM744: the passes that ask a source by coordinate skip a GRCh38 locus off the primary assembly, which 0.15.3
    # asked about. Such a locus reaches them only from a `resolution.csv` written before 0.8.1 or edited by hand.
    # `frequencies.csv` and `clinical_assertions.csv` merge, so a row 0.15.3 wrote there stays until it is deleted
    # and the pass re-run (as RM695's, 0.15.0); the two concordance tables are rewritten whole by the next run. Shown
    # on doubles (a `not_found` frequency row, a `resolved` assertion row, a ClinVar `no_record` call), not against
    # the live sources, which may refuse such a contig and so have written nothing.
    # Not recorded. RM808 repairs what RM783 broke on the branch, and RM674 and RM785 were built and taken out again:
    # none reaches a published table. RM767, RM670 and RM774 are fills: 0.15.3 left a miss open where it could not
    # read a `.docx` or an archive or where Europe PMC's delivery failed, and a re-derivation settles it (RM496's
    # reasoning, 0.14.0). RM767 would correct a settled miss only for an article whose Europe PMC archive read whole
    # while PMC's store lists one more file holding the quote, shown on a double and on no real article. RM770 refuses
    # a workbook 0.15.3 read, and a re-derivation keeps the earlier row, whose cells were read. RM787 and RM788 fix
    # the store and tar routes, new on the branch. RM731 and RM786 add and correct result fields, RM742 and RM743
    # refuse, RM755 changes what a fresh CPIC draft writes and never an existing licence row, RM660 drafts into an
    # authored table, RM790 is text. The rest is the compile's or the format's (RELEASE_RECORDS).
    "0.16.0": (
        _correction("resolution.csv", "RM745", "RM747", "RM783"),
        _correction("literature.csv", "RM789"),
        _correction("frequencies.csv", "RM744"),
        _correction("clinical_assertions.csv", "RM744"),
        _correction("clin_sig_concordance.csv", "RM744"),
        _correction("clin_sig_authority_calls.csv", "RM744"),
    ),
}

# Published enricher versions, independent of whether anyone examined their effects. The tag
# test checks this inventory against each tag's enricher/pyproject.toml; wheels need no checkout.
_RELEASES = tuple(
    Version(0, minor, patch)
    for minor, last_patch in (
        (5, 4),
        (6, 6),
        (7, 3),
        (8, 10),
        (9, 0),
        (10, 0),
        (11, 0),
        (12, 3),
        (13, 1),
        (14, 4),
        (15, 3),
        (16, 0),
    )
    for patch in range(last_patch + 1)
)


@dataclass(frozen=True)
class RederiveReasons:
    """Matching (release, change) pairs and unexamined releases, each in oldest-first order."""

    changes: tuple[tuple[str, DerivationChange], ...]
    unknown_releases: tuple[str, ...]


def _walk(
    releases: Iterable[Version], key: str | None
) -> Iterator[tuple[str, tuple[DerivationChange, ...] | None]]:
    """Yield matching changes, an examined empty tuple, or a withheld answer at each release."""
    for version in releases:
        release = str(version)
        entry = DERIVATION_RECORDS.get(release)
        if entry is None or (key is not None and version < _FIRST_PRODUCED[key]):
            yield release, None
        else:
            yield release, tuple(change for change in entry if key is None or change.table == key)


def rederive_reasons(from_release: str, to_release: str, table: str | None = None) -> RederiveReasons:
    """Explain (from_release, to_release], including a requested end beyond the installed history."""
    low = parse_version(release_version(from_release))
    high = parse_version(release_version(to_release))
    if low > high:
        raise ValueError(f"backwards enricher release span: {from_release!r} to {to_release!r}")
    key = None if table is None else _table_key(table)
    changes: list[tuple[str, DerivationChange]] = []
    unknown: list[str] = []
    releases = [version for version in _RELEASES if low < version < high]
    if low < high or (key is not None and high < _FIRST_PRODUCED[key]):
        releases.append(high)
    for release, entry in _walk(releases, key):
        if entry is None:
            unknown.append(release)
        else:
            changes.extend((release, change) for change in entry)
    return RederiveReasons(tuple(changes), tuple(unknown))


def needs_rederive(from_release: str, to_release: str, table: str | None = None) -> bool | None:
    """Whether any release in the span declares a matching change. Unknowns withhold a negative."""
    reasons = rederive_reasons(from_release, to_release, table)
    if reasons.changes:
        return True
    return None if reasons.unknown_releases else False


def newest_rederive_release(table: str) -> str | None:
    """Newest published release that could have changed this table, including a missing record."""
    key = _table_key(table)
    eligible = (version for version in reversed(_RELEASES) if version >= _FIRST_PRODUCED[key])
    return next((release for release, entry in _walk(eligible, key) if entry is None or entry), None)
