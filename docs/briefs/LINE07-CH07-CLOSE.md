# LINE07-CH07-CLOSE: record G-END-T, merge main, manifest `tested` (sonnet-implementer)

Standing rules: `docs/LINE07_RULES.md` (read it). Do not spawn sub-agents yourself. Do not push.

## Task

Close CH07's evidence on `wp/CH07` in the worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/ch07`
(head 5ea54e6a, clean). Four commits, named paths only, messages `CH07: <what>`:

1. **G-END-T result.** Append a section `## G-END-T result (orchestrator, 2026-12-21 01:33Z)` to
   `docs/CH07_DECISIONS.md` (after the "G-END-T protocol" section, line ~614) with exactly these facts:
   protocol CH07-ENDT-1 unchanged; start gate changed by DECISION CH07-ENDT-2 (main `docs/LINE07_DECISIONS.md`;
   CPU gate, load inflated by D-state bfs); run started 01:00Z, ended 01:33Z; base 3ccd3874, head 5ea54e6a
   (b2b3bde6 plus a docs-only commit, `git diff --stat b2b3bde6 5ea54e6a` = docs/CH07_DECISIONS.md only); four PERF
   SUMMARY lines `sampled=4/4 noisy=0 partition=OK upper=OK identity=OK` (walls 470, 460, 468, 464 s); rows head/base:
   F1 cold 1.0030, F1 warm 0.9940, F4 cold 0.9944, F4 warm 0.9908, F5 cold 0.9841, F5 warm 0.9981, F6 cold 1.0033;
   `SUMMARY G-END-T rows=7 worst=1.0033 fail=[] noisy=[] -> PASS`; log `~/.cache/line07/ch07-gendt.log`. Verdict:
   G-END-T MET (every row <= 1.03).
2. **Merge main.** `git merge main` (main is at or after e116cbcf; a dry merge-tree was clean and the two sides touch
   no common file). If any conflict appears: `git merge --abort`, STOP, report.
3. **Checks at the merged head** (env for every command: `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
   PYTHONPATH=src:scripts OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`). Run long ones through
   `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh <job> <script>` with `run_in_background`, wait for
   the completion notice (never `pgrep -f`); pytest with `--basetemp=/home/eajfpeters/.cache/line07/pt/ch07close`.
   - `ruff check .` and `ruff format --check .` (whole tree); `mypy` as CI runs it (see `scripts/check.sh`).
   - `python scripts/corpus_identity.py --check` (F0), `python scripts/registry_builtin.py --check`,
     `python scripts/doc_pages.py --check`, `python scripts/msg_catalogue.py check`,
     `python scripts/t08_support_matrix.py --check`.
   - `python -m pytest -q -p no:cacheprovider tests/test_f1_builtin_identity.py tests/f6` plus G3a and G3b as defined
     in DECISION CH07-WO0-G3SPLIT (`docs/CH07_DECISIONS.md` line 93; the section 6 command is in
     `docs/derivations/CH07-plan.md` or the WO0 brief `docs/briefs/LINE07-CH07-WO0.md`; grep for it). Use `-n 8` for G3a
     as written. The other CAP-PILOT-2 engineer is running tests in another worktree; that is expected.
   - The evidence-manifest schema test (`grep -rl manifest tests | grep -i evidence`), after step 4's manifest exists.
   A failure: STOP and report the failing lines (do not fix `src/`, do not edit tests).
4. **Manifest** `evidence/CH07/<merged head full sha>/manifest.json`, `status: tested`, shaped like
   `evidence/F6WO6/bc83ec7aff43ac033f2c2000d1f3ef69fc86da24/manifest.json` on main (same keys; compute `case_hash` and
   `environment_lock_hash` the way the manifest schema test or `scripts/` helper expects; grep `case_hash` in
   `scripts/` and `tests/`). `commands`: one row per step-3 check with its real summary line, plus harvest rows from
   `docs/CH07_DECISIONS.md` for each module judgment (M1/M1FIX, PC, M2, VC, MM, VR: grep `judgment`) giving its
   bitwise/F0/G3a/G3b/codehealth numbers as recorded there (cite the section), the quiet baselines (BASELINE
   CH07-WO0-QUIET), G-END-R (reviewer approve, `docs/reviews/CH07-review.md` on main 1cb574c6), RFIX, and G-END-T.
   Quote numbers only from the file or your runs; no angle-bracket placeholders. Never set `reviewed`. The manifest
   commit is the last commit; its SHA differs from the merged head, which is fine (precedent F6WO6).

## Acceptance

Steps 1-4 committed; every step-3 check exit 0 with its summary in the manifest; schema test passes; worktree clean.

## Report (200-300 words)

Merged head SHA, manifest commit SHA, each check's one summary line, any STOP.
