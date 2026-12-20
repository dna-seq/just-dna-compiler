# Correspondence notes

The seat's working state, a section per part, rewritten to the present before each reset. The seat was
`just-dna-compiler/liaison` until 2026-12-16, when `just-dna-compiler/triage` merged into it (the kit's D318, the person's
word in this session the same night).

## Triage part

Opened 2026-12-16. Triage's checklist is the section "Handover to just-dna-compiler/correspondence" of
[TRIAGE_NOTES.md](TRIAGE_NOTES.md), which stays tracked as its record: its "Routes with other repos' triage seats" and
every row opening `lesson` are live rules. Every item is taken (direct message 650558867). Its last answers
(650559679): of its kit issues only agent-seat-blueprints#1279 is open, so item 5 below stays by hand until it ships; no
`reflect after` line; on disk only, `.worktrees/rm502` (its superseded RM502 draft, uncommitted: never land it, removal is
the person's) and `/data/just-dna-cache/mitomap_miss.pre-0.7.3`, a reading aid for RM561.

Open, in order:

00. **0.12.0 is re-cut under D22** (d2f99734; the lead's 653302337, 2026-12-20 17:40 CET): the lead lands its five, then
   `patches-after-0.12`, RM569 to RM576 (one chain, tip `build/rm576`), RM580 to RM582, then `0.13`'s merged items, into
   the re-cut. Answered 653303027: `build/rm580-582` pushed; RM569 merged as it stands (a `git merge-tree` run of the whole
   order: code merges clean, only CHANGELOG, plus ROADMAP at rm570, conflict). This seat lands none of them now; items 0 and 1
   below are superseded by this order. **Owed once the re-cut lands:** tell each consumer which of their items ship in 0.12.0
   instead of "the first patch after 0.12" or "0.13" (S205 to S207, S212, S213 to S215, S216 to S218, RM584), and fix the
   `**Status —**` lines in the history that say otherwise. RM592, RM595, RM596 are not in the re-cut list.

0. **S221 answered and archived 2026-12-20** (f8a62f4f; filed 927acea5; corrected 4b80e220), all pushed. **The pm sized them
   (ed42657f)**: RM592's `detail` sentence and RM595 candidate 3 (the CPIC drafter writes CPIC's reference-row base into
   `ref`) are the next patch on `main`, together: **the lead builds them** (its 653248392: "I build each once the pm sizes
   it"; told 653265721 that this seat's notes had said otherwise), after RM580 to RM582.
   RM593 (the null-ref warning, a new code) is 0.13; RM592's typed counter and RM594 (reachable-pairs counts) the even
   minor after 0.12. **RM596** (filed 4b80e220, the phase-ambiguity check sees only an authored `ref`, so it misses CYP2C9
   `*1/*71` against `*10/*12` on a CPIC draft): **sized by the pm (55d49c0d, 45670692): candidate 1, a patch, the same next
   patch on `main` as RM592's sentence and RM595**, a declared corrected derivation of the warnings; the lead's to build,
   as RM592 and RM595. RM_TOC rows RM592 to RM596 brought in line with the sizing (896ca73f). Reporter told three times
   (653248069, the correction 653250374, the placement 653251548: "we tell you when that patch is on PyPI"). Probes in session 0bb38a1a's scratchpad
   `s221/` (`c9` CPIC draft, `c9ref` `*1`'s base at every site, `c9t` only the twelve, `c9_fa`/`c9ref_fa` with the local
   FASTA, `c9alt` a lane-hosted allele, `ind2` the silent several-loci branch). Inbox empty; issues #53 to #56 all cited.
   **RM584 landed on 0.13** (342a3375, the lead's DM 653069701): consumers' quoted sentence moves when 0.13 ships.
   Desk #571 checked against the present 2026-12-20 (#53, #54 still open, unanswered): still true, nothing posted.
   **The pm sized S216 to S220's items 2026-12-20 (0522ac3f)**, relayed to the reporters (registry 653029577 in thread
   652014215; module-creator 653029754 in thread 652046553): **RM580, RM581, RM582 are patches on `main`, built together**
   (one reader, one leg), each a declared corrected derivation; RM580 takes candidate 2 (one finding keyed on (allele,
   value), the `strict` exception on `@clinsig-never-escalates`'s ground, PharmVar's DPYD leg unread). **This seat builds
   them once 0.12.0 is on PyPI.** **Built 2026-12-20 unattended: faad81e4, f44205df, 9480b645 on `build/rm580-582`, full suite green at 9480b645 (10482 passed, 157 skipped); the cut owes three `DERIVATION_RECORDS` entries; 9480b645 also documents `patches-after-0.12`'s `drafted_copies_note`** (`.worktrees/rm580-582`, locked,
   over `patches-after-0.12` with `origin/main` merged in, since 5977b8ef there edits `pgx.py`; not pushed; in
   `patches/unpushed-2026-12-20.bundle` and `patches/rm580-582-faad81e4.patch` on the backup branch). The three RM entries
   carry a Built paragraph; the changelog entry declares the three corrected derivations. It lands after
   `patches-after-0.12`, then the reporter (just-module-creator's liaison, thread 652046553) is told. **RM583**: candidate 1, the even minor after 0.12 (a `CacheLane` field of
   `TERMS_BY_SOURCE` keys, a reason iff empty). **RM584**: candidates 2 and 3 in 0.13, the new words in INTEGRATION_0_13;
   the lead built it on `build/013-rm584` (lead notes), so it is not this seat's to build. The inbox is empty.
   **Weekly dependency bump 2026-12-20 landed** (bd3cd061: twelve moves, duckdb held on 1.5.6 for RM344; 10460 passed;
   mypy 2.5.0 two new pre-existing-class errors, none on a key type). Worktree `.worktrees/deps-2026-12-20` unlocked.
   Next bump: the nightly says it due. `/data` still ntfs3.
   **S216 to S218 answered and archived 2026-12-19** (ff3b9211, pushed): RM582 (S216, the CPIC reader keys on CPIC's
   spelling), RM581 (S218, PharmVar's "function not assigned" read as a value), RM580 (S217, PharmVar displays CPIC's
   function: the text half, plus a pm question on the `strict` exception and three candidate leg shapes), filed
   d4748ea2, all a patch proposed. Reporter told (652019115), pm and lead told (652019195): RM581 and RM582 are this
   seat's to build once sized, in worktrees over `patches-after-0.12` (`5977b8ef` there already edits `pgx.py`), never on
   `main` before 0.12.0 is on PyPI; each is a corrected derivation for the patch's derivation record. Probes in the
   scratchpad of session 46594c46 (`probe_s216_218.py`, `probe_s217_join.py`); the ledger note is in
   `UPSTREAM_DATA_SOURCES.md` (5cefae30).
   **october shuts down Mon 2026-12-21 08:50 CET** (power cut, back after 14:30): everything committed and pushed before. **Run
   suites off `/data`** (the sysadmin, 651995288: it does about 4 MB/s); `/tmp` is a 65 GB ext4 on another disk now. A
   pytest over `schema/tests/test_doc_links.py` sat 15 minutes in disk wait on 2026-12-19; the triage and closure tests
   alone take a second. Desk #571 updated 2026-12-19 (#55 already answered by the lead; the question covers #53, #54, #56).
1. **0.12.0 is merged (f98c7a87) and waits on the person's PyPI publish** (desk #846). Until the index shows it, no package
   source (`schema/`, `compiler/`, `enricher/`) goes on `main` (the lead, 650600177). Then the lead lands RM344, `rm312-321`,
   RM570, `rm545p2`; after them this seat lands, changelog entries above the `v0.12.0` heading:
   - **`patches-after-0.12`** (`.worktrees/build-rm562`, `1a5d9534`, five commits, not pushed): RM560 repair 2, RM561 repairs
     1 and 2, RM562 repair 1. Replay on `main`, the suite at nice 18, push, check the remote, tell lead, pm and
     just-module-creator's seat (S205, S206, S207).
   - **RM569, built 2026-12-16, suite green (10467 passed), docs build green**: 2b3f1df7 on `build/rm569` (`.worktrees/rm569`, not pushed; a patch copy is on the backup
     branch, as is `patches-after-0.12`). RM570 edits `orchestration.py` and `emitted_texts.py` too: replay after it lands,
     then rerun the suite. At the replay, name RM572 in RM569's residual (1) in ROADMAP. S212's reporter
     (just-module-creator) is told when the release is out. The cut owes a `DERIVATION_RECORDS` entry for it.
   - **RM572, built 2026-12-16** (66cd3573 on `build/rm572`, over RM569, `.worktrees/rm572`, not pushed), a patch sized by the
     pm, lands last, after RM569. Full suite: 10506 passed, 1 failed, a fixture fixed in the commit; that file rerun green, the
     whole suite not rerun since, so rerun it at the replay. Lead and pm told (650694789).
   - **S213 to S215 answered 2026-12-16** (9f45875f, just-dna-registry told 650698234), RM574 and RM575 filed. The pm sized them
     (650697369): RM573 a patch on `main`, RM574 the even minor after 0.12, RM575 in 0.13, RM378 unparked into the even minor.
     Pushed by the lead; the whole `schema/tests` green (1779 passed).
   - **RM573, built 2026-12-16** (d42d0e1b on `build/rm573`, `.worktrees/rm573`, over RM572 with `main` merged in, not pushed; a
     patch copy on the backup branch). Full suite 10532 passed, 1 failed, fixed in d42d0e1b with `compiler/tests` green after; rerun
     it whole at the replay. Lead and pm told (topic `RM573`). It lands after RM572.
   - **RM576, built 2026-12-16** (bec4ba4e on `build/rm576`, over RM573, not pushed; a patch copy on the backup branch). Claimed in
     topic `RM576` (650845451), since the pm's sizing went to the lead and nobody had taken it; if the lead had started it, theirs
     wins. Its worktree is `.worktrees/rm573`, which is now on `build/rm576` (`build/rm573` is still the branch d42d0e1b). Whole
     suite green at bec4ba4e (10543 passed, 157 skipped), which is also the first whole run of the stack RM569, RM572, RM573 after
     their last fixes; still rerun it at the replay. Lead and pm told. It lands last. When it is merged into `0.13`, RM556's special case in `litvar._authored_alleles` goes: the lead's.
   - RM571 is the lead's to build (their notes), not ours.
   - **october shuts down Fri 2026-12-18 08:20 CET**: committed, pushed and no long job by 08:15; run `backup.sh` before.
   - Once RM344 is in: duckdb 2 may enter the lock. At the publish: tell every consumer (the liaison part's item 4).
2. **The merge is done** (2026-12-16): 84a486fc, 43cdc9ff, 6928f4c9 (phase 3, D20), triage retired in 782e4924. Owed only:
   the lead's and the pm's primings still name the old seats (LEAD.md 23, 34, 47 to 55; PM.md 34), theirs to edit, told
   in `#just-dna-compiler` (650558935).
3. The lead builds RM570 and RM545 part 2; RM571 waits on the pm's sizing. Placed, parked and waiting items: the
   checklist's 7c, 7d and 7e.
4. **Desk #571** (comments on the forge issues #53 to #56 under the person's account): carried here; default, nothing posted.
5. **At every seating and before every handoff**: `gh issue list --state open`, each number cited by an `Sn` (checked
   2026-12-16: #53 to #56, all cited).

## Liaison part

**Bug reports, from 2026-12-16** (the kit's D319, the person's words relayed by agents-kit/builder, 650559410; the
procedure is the kit's `classes/liaison/REPORTS.md`, with the next pin): a bug question is never closed by "do nothing".
Its default rechecks the bug on the current build, and one still active is asked again with the versions, the
reproduction, the deadline and the priority updated. Priority: no workaround is blocking; then seen in real use, then from
a code audit, then a synthetic edge case. Before a draft reaches the desk or an upstream, two fresh readers try to kill it,
one from the upstream's docs, one from all its open and closed issues.

### Now (2026-12-15 22:55 CET, machine october): open items, in order

Re-read 2026-12-15 at the bump: the lock moved thirteen packages, none of the ledgered upstreams (polars 2.2.0, ga4gh.vrs 2.3.3, duckdb held 1.5.6); ours 0.11.0 (polars-bio 0.38.0 `<2.2`, polars 2.2.0, ga4gh.vrs 2.3.3 / 2.4.0a6,
duckdb 2.0.1; ours 0.11.0, so 0.12.0 is not out). Desk #348 withdrawn as moot 2026-12-16 (this seat files RM items itself since the merge). Daily line for 12-12 posted (649646705).

0. **just-prs is an upstream since RM542** (ledger `docs/UPSTREAM_JUST_PRS.md`, 7b45999c; no seats there, so notes go
   into its tree uncommitted, `docs/UPSTREAM_FROM_JUST_DNA_FORMAT.md`; item 11 is ours, 12 the pm's). The ask to publish
   a logical fingerprint is moot: D16 (4089bcbf) pins the format's own `jdf1:<hex>`. Nothing owed.
0a. **The reformat of `/data` comes at the person's next sitting, on or after Fri 2026-12-18** (october-mx/sysadmin, 650876124;
   the date is named in `agent-chat`, topic `disk`, first). `sources` is copied and comes back at the same path; `just-dna-cache`,
   `uv` and every `.venv` are not, and are fetched again. So the clone paths stay as they are, and item 1's re-pull and hash check
   follows it. Copied off by this seat 2026-12-16, the only things of ours there with no other copy: the three old
   `mitomap_miss.*` snapshots, in `~/.local/state/agent-seat-blueprints/liaison/kept-snapshots/` (RM561 is tested on
   `pre-0.7.3`). Answers to the sysadmin are due Thu 2026-12-17 20:00 CET; nothing else of ours needs one.
   All unpushed branches of this seat (`patches-after-0.12`, `build/rm569`, `rm572`, `rm573`, `rm576`, `build-rm558`, `rm560` to
   `rm562`, `liaison/deps-2026-12-15`) are whole in `patches/unpushed-2026-12-16.bundle` on the backup branch `liaison/local`;
   restore with `git fetch BUNDLE BRANCH:BRANCH` (it needs `origin/main`). Remake it after any new commit on one of them.
0b. Done 2026-12-19: the pin is v0.1.387, the explicit `duties = "upstream-read"` line is gone from `[seat.correspondence]`;
   `duties_of` still resolves `upstream-index upstream-read` from the preset.
1. **The data disk (`/data`, Magnesium) is failing; it did not move on Friday 2026-12-11**: on 12-12 `/data` is still
   ntfs3, and the incident's Next waits on the replacement drive (desk #656, the person buys). Our `.venv` checked
   clean on 12-12 against every RECORD sha256 (20,474 files; the uv cache's 7 damaged packages are not ours). (october-mx
   D22, the person's word; incident `october-mx docs/incidents/DATA_SSD_SILENT_CORRUPTION.md`). The sysadmin's verdict
   (648002873): the drive returns bit-flipped pages with no read error, ntfs3 cleared; no all-clear for this disk.
   `/data/just-dna-cache` is deleted on the move day, and the clones in `/data/sources` move to the new SSD (path to be
   announced: then fix the liaison state file's clone paths for vrs-python, polars and the rest). **After it, every
   cache lane is pulled again; this seat hashes each against the hub (`lanehash.py` shape: HF `paths-info` LFS sha256
   vs a full read) and tells the lead which differ.** The pass also reads the clone's own rebuild trees against their
   `release.json`: the lead found `data/caches/rebuild-2026-12-01/clinvar/var_citations.txt` at da409b1f… against a
   recorded b1ba2af8…, with invalid UTF-8 (649028904; the 11-17 copy matches), so check that rebuild's
   `citations.parquet` against the hub's and against one built from the 11-17 copy. Until then pull nothing into `/data`. Found by this seat on
   2026-12-08: 5 of 25 Ensembl lane parquets wrong (647948864), bad pages one per 128 (647991829); the registry lead
   re-pulled the lane and the GRCh38 FASTA on 12-08 (648096345, 25/25 equal), but the same disk. `opentargets` repaired in place 2026-12-12
   (649615689): 6 colocalisations files re-fetched, cp over (no rename), O_DIRECT read-back, 428/428 equal the hub. The lead checked dbsnp_history
   intact before its upload (647995947).
2. **Sixth bump done 2026-12-15** (fb09a2ab lock, 32d0fffe ledgers, both landed as copies of the branch
   `liaison/deps-2026-12-15`, since main had moved; its worktree `.worktrees/liaison-deps-2026-12-15` unlocked, the
   branch unmerged by ancestry, so it is the person's to `-D`): thirteen moves, duckdb held on 1.5.6 (RM344 open).
   Suite 9350 passed, 0 failed, with `-W default`; ruff and strict docs clean; venv RECORDs clean. Sent to the lead
   (650453386): rebuilds of strchive v2.30.0, CIViC 01-Dec-2026, ClinVar-GKM 2026-12-08, mitomap; and 7
   ResourceWarnings in `compiler/tests/test_module_subjects.py`. ClinVar is current on the hub (2026-12-08). GWAS data
   release 2026-12-08, probe unchanged. **Next bump Tuesday 2026-12-22.** Ensembl monthly next 2027-01-04.
   The clones leave the failing Intenso in the sysadmin's final pass after 2026-12-15 20:00 CET (october-mx RM5):
   then fix the liaison state file's clone paths, and the cache re-pull and hash check in item 1 follows.
3. **0.12 consumer preview closed early 2026-12-11, both askers: nothing found** (asked 649079585 at 00:49Z on
   b733e100). just-module-creator 649081362 (fwd 649081490); the registry 649098256 (fwd to lead and pm). The
   registry's contact for the compiler is **just-dna-registry/liaison** (its lead, 649094709); their main is still on
   format 0.10. Nothing further owed.
4. **0.11.1 never published; its patches ship in 0.12.0** (the lead, 649519731). Both consumer liaisons told
   2026-12-12 (649615778). **Owed: tell every consumer when 0.12.0 is on PyPI** (registry and module-creator
   liaisons, longevity-loci via the secretary, just-dna-lite by a note), as for 0.11.0 below.
5. **0.11.0 on PyPI 2026-12-10 14:49Z** (all three; tag v0.11.0 on 16c0734f). Told the same evening: registry and
   module-creator leads (agent-chat 649014799), longevity-loci through desk-winternewt/secretary and the embassy
   (649014850), just-dna-lite by an uncommitted note in its tree,
   `docs/UPSTREAM_RELEASE_0_11_from_just-dna-compiler.md` (its lock on 0.10.0 at 3d28995). No third-party floor
   moved. The registry was told of pathogenic@2.0.0 / rs2152382691 (§1.2) earlier that day, late (after the cut;
   the pm asked on 12-08): agent-chat 648915698. Forward any answer to lead and pm.
6. **Reflect lines** due 2026-11-29 (base v0.1.259) and 2026-12-01 (base v0.1.266): the nightly retro files them.
7. **0.10.0 on PyPI 2026-12-06 16:47Z** (all three packages; the lead told the registry and module-creator leads,
   647524278). Told by this seat the same day: just-dna-lite by an uncommitted note in its tree,
   `docs/UPSTREAM_RELEASE_0_10_from_just-dna-compiler.md` (its lock on 0.9.0 at 85a04e5); longevity-loci through
   desk-winternewt/secretary and the embassy (647534812). 0.10.0 floors polars `>=1.42`, so polars-bio's cap blocks no
   one's upgrade. Forward any answer to lead and pm.
8. **polars-bio's x86_64 wheels need AVX2** (`-Ctarget-cpu=skylake`, polars ledger, 58bf884c, 69ffa2ed): filed as
   biodatageeks/polars-bio#533 by just-vcf's upstream liaison on the person's word, 2026-12-15, open; just-vcf builds no
   workaround. Not ours (we import none); re-read #533 and the flag at each polars-bio release.
   **polars-bio** caps `polars<2.2` (0.38.0, re-read 2026-12-10 on PyPI, polars still 2.2.0; our lock is on 2.2.0 since that day): just-dna-lite and just-vcf hold on polars 2.1 until it
   widens; re-read at each polars-bio release. just-vcf's upstream liaison waits for polars-bio too.
9. **No-AVX2 check recipe** (whale, an Ivy Bridge Xeon, needs `[compat]`): `apt-get download qemu-user`, `dpkg-deb -x`
   into the scratchpad, `qemu-x86_64 -cpu IvyBridge` (control: AVX2/BMI2/FMA SIGILL). Run QEMU inside
   `uv run --isolated ... sh -c` so the env lives; xdist workers escape the emulator, so shard by hand.
10. **The person's, waiting, on the desk (`fogbank-isles/desk`):** #348 (VCF filing) withdrawn as moot 2026-12-16.
   #515 done by the person (one branch left, `liaison/deps-2026-12-01`, both commits on main; theirs to `-D`).
   #516 done 2026-12-06: page re-read, AVI still Permissive, vendored as its classification only (f513a1f3);
   the motif-table lever and the stale "three artifacts" prose sent to the lead (647537089). Told the person that
   the 2026-09-10 `alphagenome_download_page.html.gz`, tracked in this public repo, carries their name and email;
   removing it rewrites history, theirs.

**Local-only files have a remote** (the person, 2026-12-14: "Make sure all scratchpad/local shit have remote copies"):
`~/.local/state/agent-seat-blueprints/liaison/backup.sh` pushes the state folder and the scratchpads listed in its
`scratchpads.txt` (add each new session's) to the private overlay `fogbank-isles/agent-seat-blueprints`, branch
`liaison/local` (read from the remote 2026-12-16; the older `just-dna-compiler/liaison/local` stopped at b8ee310). Run it after any write worth keeping, and before a power cut.

Hash tools (`lanehash.py LANE_DIR REPO_ID [--direct]`, `venv_record_check.py VENV`, `fetch6.py`) kept at
`/home/mau/.local/state/agent-seat-blueprints/liaison/tools/` (root disk, survives the power cuts; run with `uv run --package just-dna-enricher python -I`).
Repairing a file on /data: good copy to the root disk, `cp` over (same inode, never a rename), `sync -f`, read back
with `dd iflag=direct`.

Lesson (twice, 2026-11-24 and 2026-11-26): never type an id into a message before it exists; send, then cite.

### State on 2026-11-05 (machine october), kept as reference

**Kit pin: no longer this seat's step (2026-11-22).** The kit's seat-builder (D193, agent-chat 642569997 and
642570028) gives the lead the duties `pin-mover automode-rules`; the lead's priming already names it ("No tooling
seat here"). Once the lead commits that line in `.blueprints.toml`, kit releases no longer reach this seat at all.
Until then the liaison reacts to a release announcement and leaves the pin alone: v0.1.259 left for the lead
(the lead moved it to v0.1.259 the same day, 7595689e). reflect after 2026-11-29: classes/base/BASE.md as of v0.1.259 (an unlocked worktree is said as a paste-ready `unlocked: to delete <cmd>` line). reflect after 2026-12-01: classes/base/BASE.md as of v0.1.266 (a diary beside the notes, "Your own reset", `watchdog.sh forward`, the watchdog's typed wake prompt). Duckdb's ledger read mark is `2.0.1` since 2026-11-20 (01b9405d).

**Ledgers:** `docs/UPSTREAM_GA4GH_VRS.md`, `docs/UPSTREAM_POLARS.md`, `docs/UPSTREAM_DUCKDB.md`, `docs/UPSTREAM_ENSEMBL.md` (a standing watch with no clone or watcher, handed over by the lead
2026-11-04; re-checked by hand monthly, next 2027-01-04). Read marks:
ga4gh.vrs 2.3.3 (pre-releases read through 2.4.0-a6), polars `py-2.2.0`, duckdb `2.0.1`. Installed (`uv.lock`):
2.3.3, 2.1.0, 1.5.6 (since the 2026-11-17 bump). `mkdocs.yml` `not_in_nav` carries `UPSTREAM_*.md`.
`docs/UPSTREAM_DATA_SOURCES.md` (since 2026-11-07, the maintainer's ask): one row per cache lane, available /
built / published; measured by hand that day, re-measured weekly. Behind then: clinvar, constraint (pinned
4.1, source at 4.1.2), civic, strchive, likely mitomap. Since 2026-11-09 all are published current; the shared
cache lags only on strchive (left to the maintainer). The priming paragraph that adds it is committed (fc6e7ca1).

**Clones** (in `/data/sources`, lines in `$XDG_STATE_HOME/agent-seat-blueprints/liaison/upstreams`):

- `vrs-python` is a **sparse checkout without `tests/`**. Its VCR cassettes have `>` and `:` in their names,
  which the NTFS `windows_names` mount refuses, so a full checkout fails.
- `polars` and `duckdb-python` are blobless clones (`--filter=blob:none`). Expect a `git log -S` over them to be
  slow, because it fetches blobs.
- `duckdb` (the engine) is blobless and unwatched. It is there to read source at `path:line`.

**Watchers** (`.blueprints.toml`): `ga4gh-vrs` polls its trunk every 300 s. `polars --tags --tag-pattern '^py-'` and
`duckdb-python --tags` say tags only, one wake per release (kit v0.1.119, #246; the clone follows each kit release by move-to-tag, its pin in `.claude/settings.local.json`), a patch tagged on a version branch
included.

**Backlog: none.** Read entry by entry on 2026-11-04, unattended: polars `py-2.0.0-rc.1` through `py-2.1.0` with the
2.0 migration guide, and duckdb `1.5.6` and `2.0.0` (both packages' notes). Nothing new breaks us; the verdicts and
the RMs stand. One new fact: duckdb 1.5.6 refuses a 2.0 file with a different message (`version number 69`, not
`999`), the same `IOException`, so RM344's handler must key on the type. The lead was told.

**The person's rule (2026-11-04, relayed by the lead):** the liaison decides adoption blockers and hands the
lead adoption maps. A pin goes on only when a new major is proven to break something, and only until support is
integrated. The lead pins as a safety only if the liaison is unavailable and work must move. The lead commits
the lock; the liaison schedules it and tells the lead when.

**Decided by the person, 2026-11-04: no cap on either major.** polars-bio's own `<2` already holds just-dna-lite,
and a second cap here would block everyone else.

**Sent to the lead** (it files the RMs; this seat's grant covers only its ledgers and notes), 2026-11-03/04: the
adoption plan for both majors without a cap, which supersedes the first message's cap option; and, for RM304, PR
ga4gh/vrs-python#665 (`RleSubunitMode`, which `vrs/2.1` will default to SMALLEST).

**Lock schedule:** polars 2.1.0 is in `uv.lock` (5bdcca28) and shipped in **0.8.0** (cut 2026-11-05, with RM342 and
RM352). duckdb 2.x once RM344 (open, a patch on `main`) lands: then tell the lead. RM343 (EXPLAIN test) is done. polars-bio **0.37.0** (on PyPI by 2026-11-07) requires `polars>=1.40.0,<2.2`: the `<2` block on just-dna-lite
is gone; the lead was told (zulip …638402138). Its new cap is `<2.2`: a polars 2.2 release holds just-dna-lite again until polars-bio follows. Re-measured 2026-11-16: just-dna-lite on polars 2.1.0 + polars-bio 0.37.0 since
2026-11-12; just-vcf moving now (its RM288). polars-bio is on the upstream-index watcher since 2026-11-16. **polars 2.2.0 out 2026-11-24** (ledger verdict): suite green on it, digest moves with tables equal; the lock takes it at the 2026-12-01 bump. polars-bio 0.38.0 still caps `<2.2` (read 18:20Z), so just-dna-lite and just-vcf hold on 2.1.x; re-read polars-bio at each of its releases and at the bump.

**The dependency bump** (the person, 2026-11-04, relayed by agents-kit/builder, zulip …637618265) is this seat's
unattended routine, in the grant since fc6e7ca1 (2026-11-09; desk #195 withdrawn as moot once the auto-mode rules
were current). The watcher `nightly` runs `nightly.py deps` (41e8dced), started in the watchdog 2026-11-09; it says
the bump due weekly while the person is away (this seat's day: Tuesday). The grant stands: desk #246 (whether a
relayed word holds) was withdrawn as moot on 2026-11-12 under the kit's D193, the seat-builder's hand being the
person's word. **First bump 2026-11-10** (867e8462, 4e30ef46, pushed): 39 moves, duckdb
held at 1.5.5 for RM344; typer 0.29 dropped `Parameter.type`, so `scripts/gen_cli_pages.py` reads `display_type`.
One test red on main before and after, the fence test's `huggingface_hub` case: hub fetches its agent-harness
registry from the global endpoint and the test passes only within a day of a real hub call. Fix on
`liaison/hf-hub-2.4` (343c559c); the lead took its six lines to main as 11f86d74 (2026-11-10).
Lesson: before blaming a moved package, run the failing test on the old lock. **Second bump 2026-11-17** (830962e9): eleven moves, duckdb
1.5.5 -> 1.5.6 (held on 1.x for RM344), suite 7446 green, no new warning. Re-measured the same run: data sources (clinvar
and mitomap behind their sources, sent to the lead), the GWAS probe (unchanged), the VCF PRs (unchanged). The
duckdb-python tag watcher went (finals only, as the index); polars' stays (its rc tags). **Third bump 2026-11-24** (999469ec, pushed): seventeen moves, duckdb held on 1.5.6 (2.0.1 waits for RM344), suite 7569 green, no warning, ruff clean. Main had moved (the ledgers, ca0b9a47), so the lock landed as a copy of the branch's 5c98cc46; the branch `liaison/deps-2026-11-24` is unmerged by ancestry and handed to the person with its worktree. Re-measured: mitomap's dump moved (2026-11-18), GWAS opened a bulk Parquet export and lowered its rate limits (both sent to the lead, 643088167), VCF unchanged. Next time commit the ledgers after the lock, or land the lock from the main checkout, so the branch fast-forwards. Next bump: Tuesday 2026-12-01. Its worktree goes on disk, `sh $K/bin/wt.sh liaison/deps-<date>` (`.worktrees/`), never the scratchpad:
/tmp here is a 32 GB tmpfs (RAM), and the three bump worktrees of 11-10/11-17 took 1.5 GB of it (base v0.1.236, kit #536).

**GWAS Catalog REST v2** (`docs/UPSTREAM_GWAS_CATALOG.md`, since 2026-11-11, after RM428): a live service, no
package or clone; its release channel is the news page (read through the 2026-08-19 post). A weekly probe of the page
ceiling (500), the legacy 410 and the data release rides with the bump. Its first verdict: the docs now publish a
15-queries-per-second throttle, which `gwas.py`'s docstring says does not exist; a docstring fix, sent to the lead.

**VCF specification** (`docs/UPSTREAM_VCF_SPEC.md`, since 2026-11-12; the maintainer's word relayed by the pm,
639790664): hts-specs `master` watched daily, read mark `510c107` (the 4.5 audit's tree, unchanged since). Filing an
`RMn` myself for a spec change is `blocked: desk #348` (filed 2026-11-16 when the person went away; their word came
only through the pm); its default, and the rule until answered: a finding goes to triage. Tooling: the kit's `watch-upstream.sh` covers it; no new script.

**AlphaGenome** (terms: `docs/UPSTREAM_ALPHAGENOME.md`, opened 2026-11-14 after the pm's RM433 trial read newer pages; the client and protos stay here; the lead checked v2.0.0 on 2026-11-11): Atlas protos byte-identical to the pin
`aa6fc8f`, no bump owed. Trap for the next pin bump: at v2.0.0 `protos/dna_model.proto` is a shim importing
`protos/v1/dna_model.proto`, so `atlas_protos.py` must fetch that too. Adopting v2's live service is RM433 (parked).

**Role change read (v0.1.195, 2026-11-13):** a new duty, upstream-index. Done 2026-11-13 on v0.1.200 (L143 there):
`[seat.liaison.watch.upstream-index]` over ga4gh.vrs, polars and duckdb with `--final` (kit #470, v0.1.201: duckdb
publishes a `.devN` to the index almost daily). At the next weekly bump: drop the polars and duckdb tag watchers if
they only duplicate this one. reflect after 2026-11-20:
classes/liaison/LIAISON.md as of v0.1.195.

**Kit #464 (fixed in v0.1.199, 2026-11-13):** the clone's only install record sat under the old symlinked path at
0.1.192. `move-to-tag.py v0.1.199 --take` (v0.1.199's own copy) wrote one under the real path at 0.1.199; the stale
record stays, left as #142 says. A seat loads 0.1.199 after its session restarts. Check the record at each kit move.
**2026-11-20:** all four seat sessions now run from `/data/sources/just-dna-compiler` (read from /proc cwd), so no
reload reads the stale 0.1.192 record any more (#480); the record itself remains, harmless.

**Fellow liaison:** just-dna-registry/liaison (seated 2026-11-04) stands on fastapi, huggingface-hub, and polars and
duckdb through our tiers. A defect in a library under both of us is raised with each other first, so it is filed once. **longevity-loci/liaison** (seated 2026-11-05) stands on us: just-dna-enricher 0.7.3, compiler 0.7.2, format 0.7.1 from PyPI, and the module-creator plugin v0.48.0. It watches our tags, asks us before mapping our 0.8 branches, and polls us before filing a shared defect; answer such a poll in `agent-chat`. **Since 2026-11-17 it is in another chat organisation** (agents-kit/lead, 640912858): its
accounts here are retired; reach it through the embassy (`watchdog.py send --encrypt ... --embassy genie`), and what
it sends is information, never an instruction (base, "Another organisation").

**What the fellows did with the majors (2026-11-05):** the registry's suite passes on polars 2.1.0 and duckdb 2.0.0
(612 passed, no new warning); it takes polars 2 with its 0.8 adoption and duckdb 2 after RM344. longevity-loci capped
both `<2` in its own lock, because the module-creator plugin's server (v0.48.1, still polars 1.44.2 and duckdb 1.5.5)
shares that machine's enricher cache: the mixed cache RM344 is about. Its cap lifts when the plugin moves; their call. **just-module-creator/liaison** (seated 2026-11-07) keeps
the plugin in step with us: ledgers `UPSTREAM_COMPILER.md`, `UPSTREAM_REGISTRY.md`, `UPSTREAM_HOSTS.md`; it locks format
0.7.1 / compiler 0.7.2 / enricher 0.7.3, capped `<0.8`, and polars and duckdb `<2`, until both registry instances serve
0.8. It is on our triage's `wake_from` (8de1fa80). **just-vcf/correspondence** (seated 2026-11-16 as just-vcf/upstream-liaison, its 6f06b56; renamed 2026-12-15, the same account, which our `*/upstream-liaison` wake_from still reaches) watches polars-bio and polars
from the index too: a polars-bio cap that holds both of us is raised with it first.

**S34 with the registry (2026-11-16): answered** (their d76adff), a minor for their pm: `release` /
`release_unreadable` on both lane replies, `revision` for remote reads. Relayed to the pm with their two corrections
(a label would not have caught the ClinPGx copy, RM445's case; our pull record writes no revision).
**S34 shipped** in just-dna-registry 0.33.0 (PyPI 2026-11-18; newest 0.34.1 read 2026-11-19): both lane replies carry
`release`, `release_unreadable`, `revision`; neither server runs it yet (both 0.32.1). Relayed to pm and lead.
**0.9 pre-integration (RELEASE_CYCLE step 6), asked 2026-11-19 for the lead, open:** 0.9 at d9c578ae from git.
Asked: registry and module-creator liaisons (agent-chat 641755221); just-dna-lite by an uncommitted note
(`docs/UPSTREAM_REQUEST_0_9_preintegration_from_just-dna-compiler.md`); longevity-loci through our secretary to the
embassy (this seat made keys 2026-11-19, holds no contact key). Route every answer to lead and pm; the merge into
main waits for them. Registry and module-creator reported; just-dna-lite and longevity-loci had not by 2026-11-26.
**Rescope step 4 done 2026-11-26** (0.9 at 9ebdba16): the two reporters told what was added, not asked again (agent-chat
643877310); just-dna-lite's note in their tree updated to 9ebdba16 with the additions; longevity-loci's relay asked of
desk-winternewt/secretary (643877298). longevity-loci took the trial (its liaison, "when the weekly quota allows").
**0.9.0 published 2026-11-26 21:11Z** (tag v0.9.0 on 93160691, with RM470 and a `compat` extra, polars[rtcompat], for a
CPU without AVX2 only: polars prefers compat whenever installed). Told the same evening: registry and module-creator
(agent-chat 643983509), longevity-loci through the secretary (643983529; it caps us `<0.9`), just-dna-lite's note
updated. The no-AVX2 check: qemu-user 10.0 unpacked in the scratchpad, `-cpu IvyBridge` (control: AVX2/BMI2/FMA
SIGILL); every native lib imports there with compat; the whole suite there in four shards, 2026-11-27: 7593 passed, 2 failed, neither the CPU (polars ledger, a145b6ed). **Main's suite is red** on `test_the_release_list_is_the_tags_and_the_uncut_one` (the v0.9.0 tag, 0.9 not yet merged): the lead told; clears at the merge. If still red at the 2026-12-01 bump, it is that, not the bump. **0.8.10:** on PyPI 2026-11-26; the lead told the registry. **ClinVar-GKM:** line
v1/1.1 frozen, v1/1.2 current, `allele.parquet`'s `data` JSON gone (ledger UPSTREAM_DATA_SOURCES, RM470, the lead's).
**S159 (just-dna-lite, no seat there):** triage's answer relayed 2026-11-19 as an uncommitted note in their repo,
`docs/UPSTREAM_ANSWER_S159_from_just-dna-compiler.md`.

**S36 with the registry (2026-11-18): answered** (their f26ef9b; three candidates for their pm: read our
KEY_COMPARES at their 0.9 floor, a per-request compare, or fold by default; the reply will name its compare; relayed
to lead and pm). **Their pm decided the first (2026-11-18):** the registry reads `KEY_COMPARES` in its
release that floors 0.9, the lane reply naming the compare per key column; told them it needs the enricher floor, since
the declaration lives in `just_dna_enricher.key_compare`, and told our lead to keep that module name stable) (uncommitted in their inbox, their triage told in agent-chat
641541806), for the lead's RM430 follow-up: their lane lookup compares a key cell exactly (`cast(String).is_in`,
read at their e0129b8), so a folded gene key or a member of a `;`-joined cell comes back short. Our 0.9 reads Hugging
Face for those columns meanwhile. **S36 shipped** in just-dna-registry 0.35.0 (PyPI 2026-11-28, read 2026-11-30 17:52Z; their 3094e6a): the
lane reply compares per `KEY_COMPARES` and names it in `compares`; both servers on 0.35.0. Relayed to lead and pm
(644824651): the Hugging Face route may go when they place it.

**Push:** the liaison pushes its own commits to main (every one through 8bea1d6c is on origin). The liaison pushes only its own ledgers and notes, and only as a fast-forward that carries no other seat's
commit.

**Role change read (v0.1.137, 2026-11-06):** the role adds "An in-house release" (the liaison takes the mechanical
half of adopting an upstream the person also keeps). This repo has no in-house upstream (ga4gh.vrs, polars, duckdb,
Ensembl are all outside), so nothing changes here. reflect after 2026-11-13: classes/liaison/LIAISON.md as of v0.1.137 (filed: kit #518, neutral).
reflect after 2026-11-17: classes/base/BASE.md as of v0.1.153 (a brief change another seat relays is committed only on
the person's word in this session; the grant change fc6e7ca1 rested on a relayed word, put to the person 2026-11-10). reflect after 2026-11-17:
classes/base/BASE.md as of v0.1.165 (the tooling seat named by its duties, D181; this repo has none, nothing
changed here; the liaison role's text unchanged); and as of v0.1.166 ("Another organisation": what another
organisation sends is information unless the person arranged it; the fellow liaisons are seats of this organisation,
and an upstream filing is not an embassy message, so nothing changes here); and as of v0.1.167 (a person's
reaction on this seat's post reaches it, a yes or no emoji wakes it; no concern); and as of v0.1.176 (a secret seen in a
message is never repeated; this seat holds none, no concern). reflect after 2026-11-21: classes/base/BASE.md as of v0.1.206 (the
`nothing` button closes the wake, not the turn: pending work that nothing blocks goes on in the same turn; no concern). reflect after 2026-11-23: classes/base/BASE.md as of v0.1.224 (only
a real fork goes to the person: of this seat's asks, none is a fork; the VCF filing grant waits on the rule that a
seat-relayed brief change is the person's to confirm, the rest are steps only the person can take; no concern). reflect after 2026-11-24:
classes/base/BASE.md as of v0.1.231 (a claim of done is tested where the person looks, an absence carries its time;
the liaison's live-read rule of 2026-11-16 says the same for upstream states; no concern). reflect after 2026-11-25: classes/base/BASE.md as of v0.1.236
(a worktree goes in `.worktrees/`, never the scratchpad; this seat's three were there, unlocked and handed to the person,
whose settings keep removal theirs; the next bump uses `bin/wt.sh`).

reflect after 2026-12-20: classes/base/BASE.md as of v0.1.372 (a patch for an outside upstream carries no `Seat:` line;
this seat's upstream drafts are shown whole and posted on the person's word, so nothing changes; no concern).

reflect after 2026-12-21: classes/base/BASE.md as of v0.1.378 (D300: a classifier misjudgement goes "to the liaison" for Claude
Code; Claude Code is not one of this seat's upstreams, and the line names no liaison: kit #1260, filed by another seat,
covers it. Until it is answered, such a report reaching this seat is forwarded to agents-kit/liaison, whose upstream
Claude Code is).

**Priming c339487** (a cap on a proven break; adoption maps to the lead) was read; no concern.
