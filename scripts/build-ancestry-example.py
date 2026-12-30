"""Build `reference_examples/gnomad_ancestry_panel` from gnomAD's own per-group counts (RM761).

The example shows the shape of an ancestry panel: `ancestry_markers.csv` with one row per site and
one member per group, and `ancestry_groups.csv` naming the group at each position. Its sites are
picked by the rule below rather than copied from another project's panel, so the example carries
nothing whose terms we have not read: gnomAD's counts are CC0.

The rule, in four steps, each stated in the example's README too:

1. **Candidates.** Every biallelic single-base substitution with an rsID **below `--max-rsid`** on one
   chromosome of the local Ensembl variation snapshot, in the stated window, keeping the first of any
   two within `--spacing` bases. An rsID naming more than one ALT at its position is dropped: the
   panel holds one `alt` per position, and a second one would make the counts ambiguous.

   The rsID bound is a cheap prior on frequency, and it is only a prior: gnomAD still decides in step
   3. The snapshot carries identity and nothing else — `chrom, start, ref, alt, id` — so nothing local
   can tell a common site from a rare one, and the window holds **13.1 million** distinct positions
   over 34.8 Mb, about one every three bases. Those are overwhelmingly the ultra-rare singletons
   dbSNP took from gnomAD and TOPMed, which carry high accession numbers; the early builds, below
   about rs10000000, came from array and HapMap discovery and are enriched for common variation.
   Below that bound the same window holds 117,202 positions, one per 300 bases, which is the order of
   chromosome 22's common variation. Picking candidates without the bound spends the whole fetch
   budget on sites step 3 then throws away: the run of 2026-12-29 asked gnomAD about 6,000 such sites,
   3,260 were answered and **not one** reached `--min-frequency`.
2. **Counts.** gnomAD's joint dataset is asked about each candidate through the client the enricher
   already has, in its own batches and under its own pacing gate. A site is kept when every
   selection group has at least `--min-called` called alleles, so a marker is not chosen on a group
   that was barely genotyped.
3. **Common only.** A site is dropped unless its minor allele reaches `--min-frequency` over all the
   groups together. F_ST between two tiny frequencies is a ratio of noise: the first run of this
   script had no such step and kept 45 sites whose largest pairwise F_ST was 0.002, because
   Ensembl's variation set is mostly rare variants.
4. **Selection.** Hudson's F_ST is computed for every pair of selection groups from those counts,
   and the sites with the largest pairwise maximum are kept, never two within `--min-distance`
   bases. That is the same measure just-dna-lite's panel builder uses, computed here on a few
   hundred sites rather than a chromosome.

The groups are gnomAD's own genetic-ancestry groups, in the order the client returns them, and the
table keeps every one of them. `remaining` is no population and picks no marker; it is written with
its counts like any other group, since dropping it would shift the members of every list.

    uv run python scripts/build-ancestry-example.py --out reference_examples/gnomad_ancestry_panel

It writes the CSVs only. The spec, the licence row and the README are authored by hand beside them,
and `validate`, `close` and `compile` are run afterwards as the README records.
"""

import csv
import logging
from pathlib import Path
from typing import Annotated

import polars as pl
import typer
from just_dna_enricher.gnomad import GnomadClient, GnomadSettings
from just_dna_enricher.locations import default_ensembl_cache_dir
from just_dna_format.vocab import population_sort_key

logger = logging.getLogger(__name__)

#: The groups a marker is chosen to tell apart. `remaining` is no population and `ami` is a small
#: founder group inside European ancestry; both keep their counts and pick no marker.
SELECTION_GROUPS: tuple[str, ...] = ("afr", "amr", "asj", "eas", "fin", "mid", "nfe", "sas")

#: What a group's token folds onto, where one of the broad categories fits. gnomAD's own groups are
#: finer than the superpopulations, so most of them fold and two do not.
ANCESTRY_OF: dict[str, str] = {
    "afr": "AFR",
    "ami": "EUR",
    "amr": "AMR",
    "asj": "EUR",
    "eas": "EAS",
    "fin": "EUR",
    "nfe": "EUR",
    "sas": "SAS",
}

#: gnomAD's own spelling of each group, from its browser's population names.
SOURCE_LABEL: dict[str, str] = {
    "afr": "African / African American",
    "ami": "Amish",
    "amr": "Admixed American",
    "asj": "Ashkenazi Jewish",
    "eas": "East Asian",
    "fin": "Finnish",
    "mid": "Middle Eastern",
    "nfe": "European (non-Finnish)",
    "remaining": "Remaining individuals",
    "sas": "South Asian",
    "global": "All individuals",
}

_BASES = frozenset("ACGT")

app = typer.Typer(add_completion=False, help=__doc__)


def _candidates(
    snapshot: Path, chrom: str, window: tuple[int, int], spacing: int, limit: int, max_rsid: int
) -> list[tuple[int, str, str, str]]:
    """Thinned biallelic substitutions with an rsID: `(start, ref, alt, rsid)` in position order."""
    path = snapshot / "data" / f"homo_sapiens-chr{chrom}.parquet"
    if not path.exists():
        raise typer.BadParameter(f"no Ensembl snapshot file at {path}")
    rows = (
        pl.scan_parquet(path)
        .filter(
            pl.col("start").is_between(*window)
            & pl.col("id").str.starts_with("rs")
            & (pl.col("ref").str.len_chars() == 1)
            & (pl.col("alt").str.len_chars() == 1)
            # The accession number stands in for the build that minted it; see the rule in the
            # module docstring. A `rs` id whose tail is not a number is left out rather than guessed.
            & (pl.col("id").str.slice(2).cast(pl.UInt64, strict=False) < max_rsid)
        )
        .select("start", "ref", "alt", "id")
        .sort("start", "ref", "alt")
        .collect()
    )
    # An rsID stating two ALTs at one position, or two rsIDs at one position, is left out: the table
    # holds one alt per position, so either would make the counts ambiguous.
    counted = rows.group_by("start").len()
    alone = set(counted.filter(pl.col("len") == 1)["start"].to_list())
    out: list[tuple[int, str, str, str]] = []
    for start, ref, alt, rsid in rows.iter_rows():
        if start not in alone or ref not in _BASES or alt not in _BASES:
            continue
        if out and start - out[-1][0] < spacing:
            continue
        out.append((start, ref, alt, rsid))
        if len(out) >= limit:
            break
    return out


def _fst(a_count: int, a_number: int, b_count: int, b_number: int) -> float | None:
    """Hudson's F_ST for one pair of groups at one site, or None where it is not defined."""
    if a_number < 2 or b_number < 2:
        return None
    p, q = a_count / a_number, b_count / b_number
    numerator = (p - q) ** 2 - p * (1 - p) / (a_number - 1) - q * (1 - q) / (b_number - 1)
    denominator = p * (1 - q) + q * (1 - p)
    if denominator <= 0:
        return None
    return numerator / denominator


def _spread(counts: dict[str, tuple[int, int]]) -> float | None:
    """The largest Hudson F_ST over every pair of selection groups, or None where no pair is defined."""
    values = [
        value
        for i, first in enumerate(SELECTION_GROUPS)
        for second in SELECTION_GROUPS[i + 1 :]
        if first in counts
        and second in counts
        and (value := _fst(*counts[first], *counts[second])) is not None
    ]
    return max(values) if values else None


@app.command()
def build(
    out: Annotated[Path, typer.Option(help="The example's spec directory; its CSVs are overwritten.")],
    snapshot: Annotated[
        Path | None,
        typer.Option(help="The local Ensembl variation snapshot; by default the enricher's own cache lane."),
    ] = None,
    chrom: Annotated[str, typer.Option(help="Chromosome the candidates come from.")] = "22",
    start: Annotated[int, typer.Option(help="First position of the window, 1-based.")] = 16_000_000,
    end: Annotated[int, typer.Option(help="Last position of the window, 1-based.")] = 50_800_000,
    spacing: Annotated[int, typer.Option(help="Least distance between two candidates.")] = 10_000,
    candidates: Annotated[int, typer.Option(help="How many candidates to ask gnomAD about.")] = 4_000,
    max_rsid: Annotated[
        int, typer.Option(help="Largest rsID accession number a candidate may carry.")
    ] = 10_000_000,
    markers: Annotated[int, typer.Option(help="How many markers to keep.")] = 300,
    min_called: Annotated[int, typer.Option(help="Least called alleles in every selection group.")] = 1_000,
    min_distance: Annotated[int, typer.Option(help="Least distance between two kept markers.")] = 50_000,
    min_frequency: Annotated[
        float, typer.Option(help="Least frequency of either allele over all the groups together.")
    ] = 0.05,
) -> None:
    """Write `ancestry_markers.csv` and `ancestry_groups.csv` into `out`."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    # Resolved here and not as the option's default: a default computed as an argument runs before
    # the enricher has read its environment, and a literal path builds on one machine only.
    picked = _candidates(
        snapshot or default_ensembl_cache_dir(), chrom, (start, end), spacing, candidates, max_rsid
    )
    logger.info("%d candidates on chr%s:%d-%d", len(picked), chrom, start, end)
    ids = [f"{chrom}-{position}-{ref}-{alt}" for position, ref, alt, _ in picked]
    with GnomadClient(settings=GnomadSettings()) as client:
        answers = client.fetch_frequencies(ids)
    logger.info("gnomAD answered about %d of them", len(answers))

    # One counter per gate, because a single survivor count cannot say which gate emptied the panel:
    # the run of 2026-12-29 reported "0 common sites" and left open whether the called-alleles floor,
    # the group set or the frequency floor had done it.
    dropped = dict.fromkeys(("unanswered", "called", "groups", "rare", "undefined"), 0)
    groups: list[str] = []
    scored: list[tuple[float, int, str, str, str, dict[str, tuple[int, int]]]] = []
    for (position, ref, alt, rsid), variant_id in zip(picked, ids, strict=True):
        answer = answers.get(variant_id)
        if answer is None:
            dropped["unanswered"] += 1
            continue
        counts = {
            entry["population"]: (entry["allele_count"], entry["allele_number"])
            for entry in answer["populations"]
            if entry["allele_count"] is not None and entry["allele_number"] is not None
        }
        counts.pop("global", None)
        if not groups:
            groups = sorted(counts, key=population_sort_key)
        if any(counts.get(group, (0, 0))[1] < min_called for group in SELECTION_GROUPS):
            dropped["called"] += 1
            continue
        if set(counts) != set(groups):
            # A site gnomAD reports over a different set of groups cannot share one list layout.
            dropped["groups"] += 1
            continue
        # A rare site tells the groups nothing apart: its F_ST is a ratio of two small numbers, and the
        # first run of this script kept 45 sites whose largest pairwise F_ST was 0.002, because Ensembl's
        # variation set is mostly rare. A marker is common, in the panel as a whole.
        called = sum(number for _, number in counts.values())
        carried = sum(count for count, _ in counts.values())
        if called == 0 or min(carried, called - carried) / called < min_frequency:
            dropped["rare"] += 1
            continue
        spread = _spread(counts)
        if spread is None:
            dropped["undefined"] += 1
            continue
        scored.append((spread, position, ref, alt, rsid, counts))
    logger.info(
        "%d common sites carry counts for every group; dropped %s",
        len(scored),
        ", ".join(f"{count} {reason}" for reason, count in dropped.items()),
    )

    kept: list[tuple[float, int, str, str, str, dict[str, tuple[int, int]]]] = []
    for site in sorted(scored, key=lambda s: (-s[0], s[1])):
        if any(abs(site[1] - other[1]) < min_distance for other in kept):
            continue
        kept.append(site)
        if len(kept) >= markers:
            break
    if not kept:
        # Writing an empty pair of CSVs would leave an example that cannot compile; say which gate
        # emptied it instead, since the counts above are the only way to tell.
        raise typer.BadParameter(
            "no marker survived the rule: widen --start/--end, raise --max-rsid or --candidates, "
            "or lower --min-frequency; the dropped counts above say which gate took them"
        )
    # The range is read before the sort below: that one is by position, so after it the first and
    # last rows are the ends of the window rather than the ends of the F_ST range.
    spreads = [site[0] for site in kept]
    logger.info("%d markers kept, F_ST %.3f to %.3f", len(kept), min(spreads), max(spreads))
    kept.sort(key=lambda s: s[1])

    out.mkdir(parents=True, exist_ok=True)
    with (out / "ancestry_markers.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["rsid", "chrom", "start", "ref", "alt", "allele_counts", "allele_numbers"])
        for _, position, ref, alt, rsid, counts in kept:
            writer.writerow(
                [
                    rsid,
                    chrom,
                    position,
                    ref,
                    alt,
                    "|".join(str(counts[group][0]) for group in groups),
                    "|".join(str(counts[group][1]) for group in groups),
                ]
            )
    with (out / "ancestry_groups.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["population_index", "population", "source_label", "ancestry", "source_group"])
        for index, group in enumerate(groups, 1):
            writer.writerow([index, group, SOURCE_LABEL.get(group, group), ANCESTRY_OF.get(group, ""), ""])
    logger.info("wrote %s", out)


if __name__ == "__main__":
    app()
