# LINE07-REL070-after: main carries 0.8.0.dev0 after 0.7.0 (RP §7.4)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first;
it binds you). No push, merge, tag, dispatch, LLM session or billed call. Never read or touch `~/.config/procsim/`.
Budget about 120k context. Commit named paths only, messages prefixed `REL070-after`, trailers
`Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rel070-after`, branch `wp/REL070-after`, from main.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.` and
`OPENBLAS_NUM_THREADS=OMP_NUM_THREADS=MKL_NUM_THREADS=1` for the ordinary tests. About 6 cores in total: run independent
test files in parallel parts, not one after the other. Long runs in the background, with the log in a file.

## Facts

- 0.7.0 is tagged: `v0.7.0^{}` = 2587057879fb7093b5ddaaed9cd6c19906836d11. `pyproject.toml` and
  `src/openflowsheet/__init__.py` read `0.7.0` on main.
- The recipe was done after 0.6.0; read these commits whole and do the same for 0.7.0: `6afaf3207` (version, envelope,
  `RELEASED`, RELEASING line, support matrix, two schema fixtures, version tests), `d1bae546a` (the five G10 re-takes),
  `aaa835701` (CHANGELOG heading; the date here is 2026-12-24).
- What went wrong then (`docs/LINE07_DECISIONS.md:248-264`): the re-takes were run without the release's environment, so
  user-site packages entered and all five proofs failed on `environment differs (['distributions'])`. The re-takes need
  `env -i`, `PYTHONNOUSERSITE=1` and `PYTHONPATH=src:<nlp-test-tools>`, as 0.7.0's J ran them: brief
  `docs/briefs/REL070-J2.md`, its log `~/.cache/line07/rel070-retakes.log`; 0.7.0's script is `~/.cache/line07/rel070-cut/bin/retakes.sh` (G10 part only), 0.6.0's is
  `~/.cache/line06/rel060-cut/bin/retakes.sh`. No `OPENBLAS_NUM_THREADS`/`MKL_NUM_THREADS` in the nlp environment.
- R-1135: two pinned digests contained the package version and broke CI at the first candidate. If a version-moved pin
  fails here, stop and report it; do not edit the pin.
- `messages/catalogue/released-codes.txt` was not frozen at v0.7.0 (DECISION H-A-F1, `docs/LINE07_DECISIONS.md:6339`).
  It holds 363 codes and two comment lines. main's catalogue still equals the tag's: check that with
  `git diff --stat v0.7.0 HEAD -- messages/` (empty) before the freeze.
- `scripts/release_evidence_manifest.py:965`: the default temp root is `artifacts / "tmp"`, inside `evidence/`, so the
  first H1 run counted its own fixtures (H-B-2).

## Commits and acceptance (judged on this alone)

1. Freeze: `python scripts/msg_catalogue.py freeze`, then `check` passes and the MSG tests that read the file pass. State
   the number of codes before and after; no code is removed.
2. `release_evidence_manifest.py`: the default temp root is a fresh directory outside the repository (`tempfile`);
   `--tmp` works as before; one test that fails on the old default. Its existing tests pass.
3. Version `0.8.0.dev0` in both places; envelope working form; `RELEASED` gains `0.7.0` = the tag's commit; CHANGELOG
   heading `released 2026-12-24`; the version-sensitive tests (name your command) pass, nlp deselected;
   `scripts/t08_support_matrix.py --check` 0 problems.
4. The five in-process G10 records re-taken from a **new clean detached worktree** at commit 3 (`git status --porcelain
   --ignored` prints 0 lines first), each proved with `scripts/m05_retake_diff.py --digest-only --old-version 0.7.0
   --old-host <the committed sidecars' machine>` and copied over only after `PASS` with `platform=0` and `other=0`. The
   proof lines go in the commit message. `-m nlp tests/test_m05_g10_replay.py` passes. Remove the worktree you made.
5. At the head: F0 (`scripts/corpus_identity.py --check`) PASS; `tests/test_evidence_manifests.py` and
   `tests/test_m07a_harvest.py` pass; whole-tree `ruff check .` and `ruff format --check .` clean; tree clean.

## Stops

As the rules; plus: a proof that is not PASS or has `other` > 0; a test that fails for a reason the recipe does not
cover. Report it with the line; do not adjust a tool, a pin or a tolerance.

## Report

Commits; the test commands and counts; the five proof lines; F0; ruff; anything that differed from 0.6.0's recipe.
