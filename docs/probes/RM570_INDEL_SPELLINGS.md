# RM570 — how CIViC's and PubMind's snapshots spell their indels, and what a lookup misses

The pm's probe, run 2026-12-16 on this machine. Inputs: the `civic` snapshot `civic_01-Nov-2026`, the `pubmind`
snapshot `pubmind_ca224ebf5ef3`, and Ensembl's GRCh38 primary assembly. Every judgement uses the enricher's own
`sequences.left_normalize`. The scripts are on the private overlay, branch `pm/surveys`, folder `rm570/`.

## The question

An insertion or deletion inside a repeat can be written at several positions, all naming one event. CIViC's and
PubMind's legs join on the exact `(chrom, start, ref, alt)`. RM570 asked how each source spells such indels, and how
many a right-shifted row would miss.

## What each snapshot holds

Distinct alleles with a coordinate. "Can slide" means the event has more than one spelling.

| | CIViC | PubMind |
|---|---|---|
| indels | 20 | 16,847 |
| `ref` is not the GRCh38 base there | 0 | 1,591 |
| one spelling only, or a delins | 7 | 5,479 |
| can slide, filed leftmost | **0** | 5,859 |
| can slide, filed elsewhere | **13** | 3,918 |

**CIViC's 13 are all at the rightmost spelling, and they are ours.** They are the hand-placed VHL identities of
`civic_identities.py`, anchored from the ClinGen registry's interbase point, which follows HGVS's 3' rule. RM273
left-aligned the registry route of the drafter and not this table, so `draft` writes these 13 right-shifted into
`variants.csv`. CIViC's other rows with a coordinate are equal-length. Its `rsid` and `caid` rows carry no coordinate,
so no spelling reaches them.

**PubMind's are mixed:** of its sliding records, 5,859 are leftmost, 3,451 rightmost, 463 between the two and 4 anchored
on the base after the event (and 361 events are filed under two or more spellings, so the records outnumber the 9,386
events).

## What a lookup finds

Events that can slide, by the spelling the module's row has and the way the leg asks:

| | CIViC, of 13 | PubMind, of 9,386 |
|---|---|---|
| a leftmost row, asked as recorded (today) | 0 | 5,859 (62 %) |
| a rightmost row, asked as recorded (today) | 13 | 3,451 (37 %) |
| a rightmost row, asked as recorded and leftmost (RM518's way for ClinVar, plus the recorded one) | 13 | 9,018 (96 %) |
| any row, asked at every spelling of the event | **13** | **9,382** (99.96 %) |

So the miss is not the right-shifted row's alone, as RM570 was filed: **the ordinary, left-aligned row misses more than a
third of PubMind's sliding indels and every one of CIViC's.** Shown through `pubmind.lookup_pubmind_calls`:
`1:1014264 CC>C` answers `pathogenic` (PVID497279) and the same deletion at `1:1014263 AC>A` answers nothing.

Asking at every spelling cannot reach a wrong variant: each generated spelling was left-normalized back and gave the
event it came from (asserted for all 9,399 events). It is cheap: an event has a median of 2 further spellings in PubMind,
28 at the 99th percentile, 164 at most.

## What this does not say

- The 1,591 PubMind indels whose `ref` is not the GRCh38 base are out of reach of any spelling. 248 of them fit within 3
  bases of where they are filed; why, and whether the rest are on another build, was not looked into.
- ClinVar was not measured here; RM518 covers its leg.
- The count is of snapshot records, not of module rows: how many real modules hold such an indel is unknown.
