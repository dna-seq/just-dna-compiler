# Consumer suggestions

Field notes from consumers adopting the libraries — **the open ones**. An item answered with a
`**Status —**` reply moves to [CONSUMER_SUGGESTIONS_HISTORY.md](CONSUMER_SUGGESTIONS_HISTORY.md),
which carries an index of every one and where it landed; the runbook for answering them is
[CONSUMER_TRIAGE_LOOP.md](CONSUMER_TRIAGE_LOOP.md).

**This file is the inbox, so an empty one means nothing is owed** — which is the property the split
exists for, and the reason answered items do not stay here.

## The next item is S129

**Claim ids from here, never from what this file shows.** S1–S127 are all answered and live in the
history file, so an empty inbox says nothing about how many ids are taken — number from the corpus, or
the next report is a second S1. The number is computed rather than remembered:

```
python3 .claude/triage-state.py --next        # scans this file AND the history file
```

It reads this file's path from `.blueprints.toml`'s `[triage]` table. The pinned number above is the
answer when you cannot run it.

Ids are never reused, including for an item answered as a non-issue: the reply is part of the record and
a recycled id would collide with it.

## Everything before S30

S1–S29 are all answered, as of 2026-08-16 — see
[CONSUMER_SUGGESTIONS_HISTORY.md](CONSUMER_SUGGESTIONS_HISTORY.md), whose contents list is the one-line
summary of every one. Seven spawned roadmap items — **RM43**, **RM44**, **RM45**, **RM46**, **RM47**,
**RM48**, **RM49** — and all seven shipped in 0.6.0, RM44 and RM49 on 2026-08-12 and the rest with the
design round on 2026-08-13; **S29** spawned **RM80**, shipped 2026-08-16. [RM_TOC.md](RM_TOC.md) is the index for that half and carries their status. The distinction the sentence was written for still holds:
*answered* means a consumer has a reply, never that the work is finished.

**Answered is not installable, and this is the standing rule for every reply in both files (S34).**
A reply that says "shipped in the tree" means the code and tests are committed, never that a consumer
can `pip install` it — check [CHANGELOG.md](CHANGELOG.md) for whether the version it names has actually
been cut. S25 and S26 were the first replies to carry that state; everything labelled 0.6.0 sat in it
until **2026-08-17, when 0.6.0 was cut and tagged `v0.6.0`** across all three packages. Tagged is still
not installed — publishing is a separate step and the maintainer's call — so the rule is unchanged and
only the example moved. S34 is here because a document of ours presented a table of 0.6 fields as
"also shipped since you last synced", and a consumer spent an afternoon looking for fields no version
they could install has. Write the version, and write whether it was cut.

## Adding one

Append a `## Sn — <what happened>` section with the id above. Write the report, not a request: what you
ran, what you expected, what happened, and what you did about it meanwhile. A candidate fix is welcome
and so is a reason a candidate is wrong — several of the answers in the history file are shaped entirely
by a reporter's argument against their own first option.

Prose is left byte-for-byte when it is answered and when it is moved, so it stays the record of what was
observed rather than of what was decided.

---

# Field notes from just-dna-registry's correspondence, 2026-12-28

## S287 — `ancillary_errors` checks a logo's extension only, so any bytes named `logo.png` compile and ship as the module's picture

**From:** just-dna-registry (correspondence), relaying just-module-creator's measurement (their F337, our S50), 2026-12-28. Low.

**What was observed.** just-module-creator's tester amended a polygon module's logo with 123 bytes of plain text in a part
named `not_an_image.png`, and the registry stored it and answered `200`. That route is ours and is fixed on our `main`
(the leading bytes must be PNG's signature for `.png`, JPEG's start-of-image for `.jpg`/`.jpeg`, else `422 invalid_logo`).
The same bytes can also arrive inside a spec, and there the compile is the only gate.

**Where it is** (read at `v0.15.2`): `compiler/manifest.py`'s `ancillary_errors` validates `provenance.json`'s contents
(`provenance_invalid`) but passes the logo to `_extension_error` alone, which reads `src.suffix`. `_collect_logo` then
copies the file into the artifact and hashes it into `manifest.logo`. So a text file named `logo.png` compiles under
`strict`, ships, and every reader that trusts the extension (a browser, an `<img>`, a card) gets something that is not
an image. just-module-creator reports that `compile_module(strict)` carries such a file locally; we have not driven a
publish through our server with one, since the compile is what would decide it.

**What we would like.** The check in the tier that owns `LOGO_EXTENSIONS`: a logo whose leading bytes are not the image its
extension names is refused in `ancillary_errors` with a code of its own, as `provenance_invalid` is for its file. Ideally
the signature table is a public name beside `LOGO_EXTENSIONS` (in `just_dna_format.manifest`), so we read it rather than
keep our own copy: ours today is `LOGO_SIGNATURES` in `services/publish.py`, three entries, guarded by a test that
`LOGO_EXTENSIONS` is a subset of it.

**The argument against.** It turns a compile that succeeds today into a refusal, for a module that would ship a broken
picture and nothing worse: the logo is outside `artifact.digest` and `content_signature`, and the file is served as
`application/octet-stream`. A warning first would be the gentler step; we have no published module known to hold one.
Signature bytes also say nothing about whether the rest of the file decodes; we chose the leading bytes as enough to
tell text from an image without a decoder dependency.
