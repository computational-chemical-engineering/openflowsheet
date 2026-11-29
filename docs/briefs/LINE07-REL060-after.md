# LINE07-REL060-after: main carries 0.7.0.dev0 after 0.6.0 (RP §7.4)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first;
it binds you). No push, merge, tag, dispatch, LLM session or billed call. Never read or touch `~/.config/procsim/`.
Budget about 120k context. Commit named paths only, messages prefixed `REL060-after`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rel060-after`, branch `wp/REL060-after`, from main.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. The nlp environment and the
re-take machinery are as RP §7.1 (`docs/derivations/release-procedure.md` lines 660-700 and 1216-1230) states.

## Facts

- 0.6.0 is released: tag `v0.6.0`, `v0.6.0^{}` = a663d951 (full sha: `git rev-parse v0.6.0^{}`); PyPI and the GitHub
  release are published. `pyproject.toml:12` and `src/openflowsheet/__init__.py:14` read `0.6.0` on main.
- The recipe is 0.5.1's, done twice before. Read these commits whole, then do the same for 0.6.0:
  - `8a2c5b17` (REL051-after): `.dev0` of the next minor, the envelope back to `v0.2-envelope-dev` /
    `release: 0.2.0.dev0` in `benchmarks/t08/support_envelope.yaml`, `ENVELOPE_ID` in `scripts/t08_support_matrix.py`,
    `RELEASED` gains the released version = its tag commit, the `docs/RELEASING.md` line, the support matrix
    regenerated, the schema fixtures and the version tests it touched.
  - `0252f93f` (REL051-after): the five in-process G10 records (TR-E2, TR-E2-FAR, TR-E2-FD, LOOP-R, LOOP-S) re-taken
    from a **new clean detached worktree** at the first commit (`git status --porcelain --ignored` prints 0 lines
    before the first re-take), each proved with `scripts/m05_retake_diff.py --digest-only --old-version 0.6.0
    --old-host <the committed environment sidecars' machine>` and copied over only after its proof prints `PASS`
    with `platform=0` and `other=0`; the proof lines go in the commit message.
  - `docs/REL051_DECISIONS.md` lines 176-185: the lesson of 0.5.1's first after-push. A 102-character comment failed
    `ruff check` on all four CI legs. Run `ruff check` and `ruff format --check` on every `.py` you touch.
- Read the committed records' version first: if they do not read 0.6.0, use what they read for `--old-version` and say so.

## Acceptance (judged on this alone)

1. Commit 1: version `0.7.0.dev0` in both places; envelope working form; `RELEASED` gains `0.6.0` = the tag's commit;
   the version-sensitive tests (the set 8a2c5b17 ran; name your command) pass, nlp deselected; ruff clean on the
   touched `.py`; `scripts/t08_support_matrix.py --check` 0 problems.
2. Commit 2: the five re-takes, each proof line PASS with `platform=0 other=0`; file count stated; `-m nlp
   tests/test_m05_g10_replay.py` passes.
3. F0 (`scripts/corpus_identity.py --check`) PASS at the head; `tests/test_evidence_manifests.py` and
   `tests/test_m07a_harvest.py` pass. Tree clean.

## Stops

As the rules; plus: a proof that is not PASS or has `other` > 0; a test that fails for a reason the recipe does not
cover. Report it with the line; do not adjust a tool or a tolerance.

## Report

Commits; the version-test command and counts; the five proof lines; F0; ruff; anything that differed from 0.5.1's recipe.
