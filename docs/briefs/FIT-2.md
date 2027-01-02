# FIT-2: the repairs of the FIT review

Agent: `sonnet-implementer`, worktree `.claude/worktrees/fit`, branch `wp/FIT` (main is merged in). Do not spawn sub-agents. Context: 180k planned, 200k hard stop (commit, write where you stopped, end).

**Specification:** `docs/reviews/FIT-review.md`, section 2 as it stands: A, B, C and the seven tests. Also S3 (ADR 0062 amendment, Proposed) and the rulings R1 to R4 of section 3, written into `docs/roadmap/1.0-format-fit.md` in the place of its drafts, with the mark that R1 (2) waits for the user.

1. Code and tests of section 2, each test seen to fail on the code before the repair (say which did). If a repair needs more than the text says, leave that one, report it, go on.
2. **Public warning.** 0.8.0 has M2: a stream whose substream is of kind `solid` is computed as the fluid and ends `VERIFIED`; and, by FIT-1's A1, attributes and group bases are not computed either (read `docs/roadmap/1.0-format-fit.md` for what exactly was measured, and say no more than that). Add to `CHANGELOG.md`, in the section for unreleased changes (make it if there is none, in the style of the file), an entry "Fixed: ... In 0.8.0 ...", and the same in the limitations guide, in the way that page is made (`docs-site/guide/limitations.md`; if it is generated, in its source). Plain words: what was wrong, in which version, how a user sees whether a document is affected.
3. `docs/FIT_DECISIONS.md`: what was built, items 1 and 2 closed.
4. **Manifest last,** `evidence/FIT/<commit>/manifest.json`, `status: tested`, never `reviewed`. If the schema's id pattern does not admit `FIT`, add this one id in the way `CH08` was added (commit adf0d9e77) with everything that pins the schema. wp/CMP-R12 does the same for `CMP-R12`: keep the change to one alternative in the pattern, so that the two merge.

Checks: the tests named in section 2's evidence, `tests/test_format_fit.py`, `tests/w3/test_w3s1_grammar.py`, `tests/prisma/test_isotherm_admission.py`, the message and generator-check tests, F0 (`scripts/corpus_identity.py --check`), ruff, mypy, `codehealth diff` against main (`/home/eajfpeters/Code/cce-code-health/.venv/bin/codehealth`). No wide run: CI does it. Root `.venv/bin` first on PATH, `PYTHONPATH=src`; runs through `~/.cache/line07/light.sh`, at most 2 cores. Paths staged by name. Do not push.

**Report:** at most 200 words: commits, tests with counts, which tests failed before, what is not done.
