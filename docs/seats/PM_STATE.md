**Where it stands** (2026-12-20). The current release on PyPI is **0.11.0**. **0.12.0 is finished, tested and merged into
`main`; it waits on one step of yours, the publish.** 0.13, a fix release, is being built by the lead on its own branch and
has no question for you; the lead publishes it itself (D3).

**What 0.12.0 brings**
- ✅ A module can carry a published prediction model: HIrisPlex eye and hair colour, or a PGS Catalog risk score.
- ✅ Two spellings of one thing (`A/G` and `G/A`, `0.5` and `0.50`, a gene's letter case) count as one entry everywhere.
- ✅ Offline runs handle more of the variant ids dbSNP has withdrawn or merged.

**Next**
1. ⏳ You: publish 0.12.0, about 1 minute, the script is ready ([desk #846](https://github.com/fogbank-isles/desk/issues/846)).
2. Lead: the tag, the GitHub release, the announcement, then the first patch after 0.12 (built or sized: RM344, RM312, RM321,
   RM570, RM545 part 2, RM569, RM572, RM573, RM576, RM577 to RM582, RM585). It waits only for the publish.
3. Lead: 0.13, being built now (RM506, RM528, RM529, RM557, RM558 merged so far).
4. ✅ Pm: the Hart 2013 trial (RM587) is done: it fits the existing tables except for rule order. How to add the order is a question for you at the next feature release's interview (default: one more optional column).
