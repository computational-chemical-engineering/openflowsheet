# LINE07-X09-WO5: reactor box runs (X09 §15 row 5; design `docs/design/X09-reactor-start.md` §6)

Build lane, `opus-engineer` (workstation reactor environment; one `reviewer` pass after, at X09's end). **Do not spawn
sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first). No push.
**Never use `git stash`.** Budget about 150k context; at the cap commit what is complete, write where you stopped in
`docs/X09_DECISIONS.md`, and end. Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5
<noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to
300 words. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n`. **The two full runs go through
`.claude/skills/line07/run.sh` with `LINE07_EXPECT=5400`** (one summary line, log in a file, PID recorded); run them in
the foreground of one command with a timeout, not as a background job you wait on.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x09`, branch `wp/X09`, at its head (X09-WO1..WO4 PASS;
X09-WO3 c91a576c). Do not merge main yourself.

## Task

Carry out the work order in `docs/design/X09-reactor-start.md` §6 exactly (read §2, §4, §5 and §7 first; the
registration `docs/derivations/X09-registration.md` §6, §8 R1-R6, §9): profile `M01-S123C-v1` in the new runner
`adapters/pymrm/child_cont.py` (loads `child.py` under a hash check; `child.py`, v3's JSON and v3's registry row stay
byte-unchanged), variant v4 `pymrm-6089593-g2-nz800-s123-v4`, `benchmarks/x09/reactor_box.py`, the record
`benchmarks/x09/reactor-box.json`, and the tests §6 names. Two full runs of the 60 inlets; the selection rule of
registration §6 (W1, else W2, else "none", reported, never hidden).

**STOP** (report, do not choose) on: any change needed to `child.py` or v3, a refusal at the anchor (DG2), DG0 not
bitwise, the two runs not bitwise equal (R4), or an F0 move.

## Acceptance (judged on this alone)

§6's numbers: R3 21/21 within 1e-6 and DG0 21/21 bitwise; R4 bitwise; R2 defect and Ar/CH4 within 1e-6 relative; R5,
R6 exact; DG1 three routes within 1e-6 at the 36 new inlets; DG2 no refusal at the anchor; the selected box (W1, W2 or
none) with every point's outcome in the record; wall time per run. Plus `tests/x09` all pass (the A13 xfail of
X09-WO3-1 stays as it is), F0 `--check` PASS, surface suites, `test_f1_builtin_identity.py`, `registry_builtin.py
--check`, ruff and mypy on touched files. DECISION X09-WO5-<n> entries. Report the head SHA, the box and the counts.

## Added 2026-12-17 (orchestrator)

Head is **f95b3039** (WO3b PASS at 2e529271, main merged). Code health (LINE07_RULES "Code health"): run
`/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main --head HEAD` before the last
commit; report the summary line and each src file whose debt rose beyond the branch's existing multiphase.py +47.0 and
v2_compiled_run.py +0.1. A rise of your own needs a logged DECISION with its reason.
