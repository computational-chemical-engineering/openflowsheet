# LINE07-CH07-WO0: CH07 baseline and tooling (sonnet-implementer)

Standing rules: `docs/LINE07_RULES.md`. Do not spawn sub-agents yourself. Do not push.

## Task

Build the count-comparison script and record the CH07 baselines, exactly as the split plan's "WO-0 (baseline and
tooling)" paragraph and section 6 specify: `docs/design/CH07-split-plan.md` on `wp/CH07` (section 5, the WO-0
paragraph; section 6, the environment line and gates G3, G4, G5, G8, G9). Work in the worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/ch07` (branch `wp/CH07`, head 851cac31; code identical to
wp/PERF-VCM 9abd491c). Read `docs/CH07_DECISIONS.md` there first.

Fact established by the orchestrator: main has no change outside `docs/` and `.claude/` since b66f2a78, the merge base
of wp/PERF-VCM. So the code at this head is the code main will hold after PERF-VCM merges, and this baseline counts as
the post-merge baseline (no re-run needed after that merge unless the merge changes a file outside `docs/`).

## Deliverables

1. `scripts/ch07/counts_equal.py DIR_BASE DIR_HEAD [--moved k1,k2,...]` as specified (masks: keys ending in `wall_s`,
   keys `via` and `caller`, `model` values `M<n>:<name>` -> `M<n>`; `samples.jsonl` field by field except `--moved`
   fields). One output line: `PASS counts files=<n> samples=<n>` or `FAIL <first differing path>`; exit 0 or 1.
   Self-test, quoted in the commit message: base against itself PASS; a planted edit in a copy (one count changed)
   FAIL; a planted edit in a masked field (a `caller` line number) PASS. Keep it small and flat (code-health rule:
   functions within the tool's limits; run `codehealth diff --base 851cac31 --head HEAD` and report its line).
2. Baselines at the head of (1), with the thread pins and `PYTHONPATH=src` of section 6, long runs through
   `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh <name> ...` started in the background:
   - G3: the CH07 suite command of section 6: passed/failed/skipped counts and every failing node id (the standing set).
   - The full suite as the gate's tests tier runs it with `S19_GATE_FULL=1` (see `.codehealth/config.toml` around line
     111-120 and `.claude/skills/s19-refactor/gate.sh:46`): counts and failing ids.
   - G4: `scripts/corpus_identity.py --check` result line (M1..M9).
   - G9: `codehealth arch` violation count, cycles, cycle edges (the plan expects 102; 1 cycle, 11 edges).
   - G8: `python3 .claude/skills/s19-refactor/patch_noop.py .` line (expected one flag,
     `tests/test_f8_platform_refs.py:245`).
   - G5: the PERF count pilot command of section 6, output kept in `~/.cache/line07/ch07/base-counts` (record the commit
     it ran at in a `COMMIT` file there); then `counts_equal.py` base against a second pilot run at the same commit:
     PASS (proves the masks cover run-to-run noise). If the second run FAILs, stop and report the differing path.
3. Record all of (2) in `docs/CH07_DECISIONS.md` as one entry `BASELINE CH07-WO0` with the commit, the commands and the
   numbers. Commit (1) and (3) as separate commits, named paths, messages `CH07-WO0: ...`.

## Acceptance (the orchestrator judges on these alone)

Script self-test three lines as stated; the second-pilot comparison PASS; every number of (2) recorded; any result
that differs from the plan's expectation (G8, G9) reported, not fixed. `ruff check .` and `ruff format --check .`
clean on the whole tree. `git status` clean at the end.

## Report (200-300 words)

Commits; the self-test lines; G3 and full-suite counts with the number of standing failures; F0 line; arch and
patch_noop lines; the pilot comparison line; context used.
