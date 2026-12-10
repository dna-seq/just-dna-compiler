# Roadmap — 0.11 (closed)

**Closed on 2026-12-10, when 0.11.0 was cut.** This was `docs/ROADMAP_0_11.md`: 0.11's scope from the 0.10.0 cut,
the items that joined it while it was open, and the pm's placements. It is kept here for the record of what 0.11 took
in and why. Every item 0.11 scoped shipped but RM496's second half, and each record is in
[ROADMAP_HISTORY.md § The 0.11 minor](../ROADMAP_HISTORY.md#the-011-minor) with its `**Residuals**`; RM500, RM502's
parts 1–3 and RM503, patches from `main`, and RM505 and RM508, patches built for the cut, shipped inside it. The known
issues 0.11 ships with are in [INTEGRATION_0_11.md § 4](../INTEGRATION_0_11.md#4-known-issues).

**Where its contents went.** RM496, whose honest half shipped and whose supplement search is 0.12's, the methylation
minor and everything after it (the VCF 4.4 items, the vocabulary residue, RM149, RM84 and RM67) moved to
[ROADMAP_0_12.md](../ROADMAP_0_12.md) unchanged but for the file they sit in and RM496's status line. The known issues
0.11 ships with (RM506, RM507, RM509, RM510) and the homes of three closures' residuals (RM511, RM512, RM513) stay in
[ROADMAP.md](../ROADMAP.md), where they were filed, and ROADMAP_0_12.md lists them. [RM_TOC.md](../RM_TOC.md) indexes
every item and is where to look one up. Nothing here is edited as routine work, the same rule as the rest of this folder.

| Minor | Theme | Items |
|---|---|---|
| **0.11** | an **odd** minor (fixes and decided work, RELEASE_CYCLE.md § Tic/tac), started at 10–20 decided items | RM469; RM459; 0.10's known issues RM472–RM482; RM486; RM496's honest half; RM501; then RM502 part 4, RM505 and RM508 |
| **methylation** | after 0.10, undated until the PacBio samples are in hand | RM317–RM319, RM433, RM56, RM65, RM66 |

Everything here is **additive under Principles 3/4/8**; an item waiting on a version belongs in
[ROADMAP_1_0.md](../ROADMAP_1_0.md). The 0.10 minor's own record is [ROADMAP_0_10.md](ROADMAP_0_10.md).

---

# 0.11's scope — fixes and decided work

RM469 (decided fix work, built on `build/011-rm469` and merged into `0.11` on 2026-12-07), RM459 (unblocked: the registry shipped its S36 in
just-dna-registry 0.35.0 on 2026-11-28), and the known issues 0.10 ships with, each placed in 0.11 by the pm on
2026-11-28 and filed at the cut: RM472 to RM477 and RM479 to RM481 from the two review rounds' known-issue lists, RM478
(R4's second half) and RM482 (single 4's wider walk). RM486, filed after the cut, joined on 2026-11-29 (the pm): it
rewords report text a reader greps, which is minor-class. RM496's honest half joined on 2026-12-04 (the pm, sized
in 197d7d51 on `main`, where its entry was filed): a `fulltext` miss on an article with supplementary files stops
settling. RM501 joined on 2026-12-07 (the pm, on its trial: a dbSNP lane of merged and unsupported
rsIDs; its entry lives in [ROADMAP.md](../ROADMAP.md), where it was filed). That makes 16 items. The
table above is the list to count from; the pm sizes the minor and says when it starts.

## RM496 — how it left 0.11: its honest half shipped, its supplement search moved to 0.12

Kept here as RM459's move was kept in [ROADMAP_0_10.md](ROADMAP_0_10.md): the record of an item that left this minor
unfinished. **The pm, 2026-12-04:** RM496 has no patch half, so its honest half (a `fulltext` miss settles only on an
article known to have no supplementary files) went into 0.11 and its supplement search into 0.12. The honest half was
built and merged into `0.11` on 2026-12-07 (6b4a399c, merged 7968e3fb) and shipped in `v0.11.0`. The item is open in
[ROADMAP_0_12.md](../ROADMAP_0_12.md#rm496--the-literature-pass-searches-an-articles-body-and-never-its-supplementary-files-then-settles-a-supplement-quote-as-missed).
