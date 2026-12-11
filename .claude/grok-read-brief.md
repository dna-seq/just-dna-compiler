Report only: change nothing, run nothing that writes.

You are reading one build of the roadmap item @ITEM@ in the Python library repository whose tracked code and
documents are in this folder (the build applied; a copy, with private names replaced by `[name]`). A second model
family wrote the build from a brief; you give an outside pass/fail read before it lands. The lead of the
repository reads your verdict and checks each finding against the code itself.

Beside the copy, in `_grok/`:

- `_grok/brief.md`: the build brief the builder was given (the item's plan, the rules it was held to);
- `_grok/item.md`: the item's section of the roadmap, as the build leaves it;
- `_grok/build.diff`: the build's diff, base @BASE@ to the build (@FILES@ files), over the files in this copy;
- `_grok/files.txt`: the files the diff touches.

`docs/CONSTITUTION.md` is the repository's charter; `CLAUDE.md` its working rules. Read them where a finding turns
on one.

Answer, each as PASS or FAIL with the evidence (file and line in this copy, or a line of the diff):

1. **Does the build do what the item and the brief ask**, every part of it? Name a part asked and not built.
2. **Does it change anything the brief did not ask for**: a file, a public name, a behaviour outside the item?
3. **Do its tests pin the behaviour**, so that they would fail on the code before the build? A test that only
   restates the code it tests, or asserts existence where a value is known, fails this.
4. **Does any pass now fail outright, or write a wrong answer, when an input service or file is unavailable?**
5. **Does it break a rule of the charter** (backward compatibility within a major, no network in the format and
   compiler packages, deterministic ordering, the three-valued "unknown is never false")?
6. **Is the prose it changed true to the code**: a docstring, a document, a changelog line it wrote?

If evidence the brief points to is not in this copy (a data file, a cache, a file the copy left out), say
"not in the copy" for that check; never FAIL a check only because the copy cannot show it.

Keep it under 700 words. End with one line, exactly `VERDICT: PASS` or `VERDICT: FAIL`, FAIL when any check failed.
