# Upstream ledger — `ga4gh.vrs` (vrs-python)

Kept by the correspondence seat (`docs/seats/CORRESPONDENCE.md`); another seat that meets a symptom here sends it to the
correspondence seat rather than writing in this file. Upstream: <https://github.com/ga4gh/vrs-python>, releases on its
GitHub release page; clone and watcher as the liaison state file's `ga4gh-vrs` line says.

## Marks

- **Read mark: `2.3.3`**, the version `uv.lock` installs and the newest stable release (2026-06-09). Pin:
  `ga4gh.vrs>=2.3.3,<2.4` in `enricher/pyproject.toml`, capped by RM304.
- **Pre-releases read: `2.4.0-a0` … `2.4.0-a6`** (2026-02-24 … 2026-10-01), read 2026-11-03 for the question
  below. They are tagged on the `vrs/2.1` and `v3` branches, not on `main`.
- **Backlog mark: none.** The ledger began at the installed version; nothing before it is owed.

## What we use of it

Only the enricher imports it; the format tier reimplements the digest in stdlib and the compiler never
touches it (`@ga4gh-vrs-core-dep`).

| Ours | Theirs | What it decides |
| --- | --- | --- |
| `enricher/src/just_dna_enricher/vrs.py:51` | `ga4gh.core.identifiers.ga4gh_identify` | the `ga4gh:VA.` id of every indel/MNV we mint |
| `enricher/src/just_dna_enricher/vrs.py:52`, `:335` | `ga4gh.vrs.normalize` (fully justified allele, default RLE subunit mode) | where an indel slides to, and so its id |
| `enricher/src/just_dna_enricher/vrs.py:324`–`:331` | `models.Allele`, `SequenceLocation`, `SequenceReference`, `LiteralSequenceExpression` | the object that is digested |
| `enricher/src/just_dna_enricher/sequences.py:39`, `:80`, `:100` | `ga4gh.vrs.dataproxy.create_dataproxy`, `get_sequence` | reference reads over the seqrepo REST proxy |
| `schema/src/just_dna_format/vrs.py:403`–`:711` | the `sha512t24u` + canonical-JSON algorithm, reimplemented | substitution ids offline; `schema/tests/test_vrs.py` checks them byte for byte against the library |
| `schema/src/just_dna_format/vrs.py:45` | `VRS_SPEC_VERSION = "2.0"` | the spec our stdlib minter claims |

`AlleleTranslator` is deliberately unused (it imports `hgvs` at module scope; `vrs.py` module docstring).

## Verdicts

### `main` cef7f7f (#657, unreleased): nothing for us, measured (read 2026-12-23)

`ga4gh_identify(obj, in_place="never")` no longer writes `id`/`digest` on the caller's object, and cached digests are
reused in either mode (`ga4gh_digest`/`ga4gh_serialize` gain a keyword-only `store=False`). Our one call in `vrs.py` passes
the default mode on a freshly normalized allele, so nothing is cached ahead of it. Measured on october: an SNV, a deletion and
an insertion on GRCh38 chr6, each identified twice on one object, give byte-identical ids under the installed 2.3.3 and under
trunk at cef7f7f (`ga4gh.vrs` and `ga4gh.core` loaded from the clone; probe kept in the liaison backup). The 8dc71dd entry's
"read #657 again when it merges" is done; #704 is still open.

### `main` 8dc71dd (#699, unreleased, `2.3.3-38`): nothing for us (read 2026-12-16)

`ga4gh_enref` keeps list members that are already references instead of failing on them. We import neither `ga4gh_enref` nor
`vrs_enref`, and nothing in the library outside `enderef.py` calls them.

Two open PRs on `main` touch `ga4gh_identify`, which we do call; neither moves an id of ours as written. #704 serializes a location
given as a plain CURIE string by its digest, and we pass inlined objects. #657 makes `in_place="never"` leave the caller's object
alone and returns the same id. Read both again when one merges.

### `main` d6b0ee7 (#660, unreleased, `2.3.3-37`): `GA4GH_VRS_RLE_SEQ_LIMIT`, digest-neutral (read 2026-12-10)

The RLE `sequence` cap (50 bases, repeated in normalize, translator and the VCF annotator) moves to one setting,
`ga4gh.vrs.config.RLE_SEQ_LIMIT`, read from the environment **at import**: an integer, `0` to omit the optional
`sequence`, `none` for no cap; anything else raises `ValueError` when `ga4gh.vrs` is imported. **Sorted: nothing
moves an id we compute.** `ReferenceLengthExpression`'s digest keys are `length`, `repeatSubunitLength`, `type`
(`models.py:513`), never `sequence`, and the default stays 50. Not measured: a host that sets the variable to a bad
value would fail our enricher at import, with the variable named in the message. Read again at the release that
carries it.

### 2.4.0-a0 … 2.4.0-a6 — nothing moves a digest we compute (read 2026-11-03)

The question (first work, item 3): does a release past 2.3.3 change a digest the packages compute?

- **By diff:** `git diff 2.3.3 2.4.0-a6 --stat` over `src/ga4gh/vrs/normalize.py`, `src/ga4gh/core/identifiers.py`
  and `src/ga4gh/core/digests.py` is empty. The changed files are the models (`vrs/models.py`, `core/models.py`,
  new `core/metadata.py`, `core/version.py`): the VRS 2.1 / 2.1.1 and gkm-core 1.2.0 schemas, metadata mixins,
  and new classes (`RelativeAllele` `RA`, `RelativeSequenceLocation` `RSL`, `SequenceOffsetLocation`). The
  `ga4gh.inherent` lists of `Allele`, `SequenceLocation`, `SequenceReference` and `LiteralSequenceExpression`
  are unchanged.
- **By measurement:** the same three already-normalized Alleles on GRCh38 chr19 (an SNV, a deletion as a
  `LiteralSequenceExpression`, an insertion as a `ReferenceLengthExpression`) identified under each version
  (`uvx --isolated --from ga4gh.vrs==<v>`), byte-identical:

  | allele | 2.3.3 | 2.4.0a6 |
  | --- | --- | --- |
  | snv | `ga4gh:VA.CwlSoBa_jwEvG4U0LgeNOLw6etIcIjYi` | same |
  | del_lse | `ga4gh:VA.oO86xyhtLUiAlOSSPg5Jso2RFUT3dBT6` | same |
  | ins_rle | `ga4gh:VA.YFUR4oR_84b-rRFf0UzOjfI4eE5FTKAP` | same |

  The probe called `ga4gh_identify` only, not `normalize()` (no sequence proxy), so it tests serialization and
  digest, not justification. Justification is covered by the diff: `normalize.py` is identical.

**Sorted:** *nothing for us* up to 2.4.0-a6. The pin `<2.4` keeps all of it out anyway.

### The pending digest move: VRS 2.1's smallest-factor RLE rule — tracked as RM304

VRS 2.1 picks the **smallest** repeat-subunit factor for an ambiguous insertion, where 2.0 picked the largest;
affected Allele ids change (`docs/probes/GKS_SURVEY.md` headline 2). State upstream:

- **Changed 2026-11-10, read 2026-12-16: the subunit-mode option is not coming.** PR ga4gh/vrs-python#665, which added it with the
  2.0 rule as the default, was closed unmerged in favour of ga4gh/vrs-python#690 (open, base `v3`, updated 2026-12-02). Issue #637
  stays open until it merges. This ledger said until today that #665 would let us pin the 2.0 rule in `normalize`.
- #690 makes `normalize` use the smallest subunit only, marked breaking: an insertion's `repeatSubunitLength`, and so its id, moves
  wherever a smaller unit is valid (`AA` into a poly-A tract: 1, not 2). Deletions and reference alleles do not move.
- The 2.0 id stays available: `ga4gh_identify(allele, as_version=PrevVrsVersion.V2_0)`, computed from the stored state with no
  sequence read. It targets `v3`, so it may ship as a 3.0 and not a 2.4; the `<2.4` cap keeps both out.

**Sorted:** *breaks us* the day the `<2.4` cap is lifted. RM304 (shipped in 0.8) records the VRS version behind every `vrs_id`, and
the cap stays. By the PR's text, lifting it without moving an id would now go through that `as_version` argument at our one
`ga4gh_identify` call in `vrs.py`, not a mode on `normalize`; not measured here, so compare ids under both before relying on it. RM304's addendum of 2026-11-04 describes #665 and is superseded by this. Nothing to build
until #690 merges and a release carries it.

## Our pieces that duplicate an upstream feature

| Ours | Theirs | Since | Replacing ours would cost |
| --- | --- | --- | --- |
| stdlib substitution minter, `schema/src/just_dna_format/vrs.py` | `normalize` + `ga4gh_identify` | always | the format tier's dependency budget (pydantic + cryptography only); kept on purpose, not a bicycle |

## Outbound

None.
