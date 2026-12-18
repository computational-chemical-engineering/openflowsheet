# LINE07-X09-WO7: the hot-side round-2 trigger and the box rerun (X09 design note §8, Amendment R1)

Build lane, `opus-engineer` (workstation, reactor environment). **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read "Pre-1.0 policy", "Code health", the run-jobs
paragraph (jobwatch, `LINE07_EXPECT`, `LINE07_CORES`), "Before any push"). No push. **Never use `git stash`.** Budget
about 150k context; at the cap, commit what is complete, write where you stopped in `docs/X09_DECISIONS.md`, and end.
Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and `OMP_NUM_THREADS=1
MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1` for tests; the box job as §6 runs it.

## The user's decision

Card `ofs-line07-x09-n7`, signed A, VERIFIED: one more hot-side start round; the design lane picks one fix, one work
order implements it, the box job runs again (two full runs); W1 or W2 selected by the unchanged §6 rule, else X09
closes as B (no v4; `child_cont.py` and its CHILD_SCRIPTS entry leave the package; the record stays as evidence). The
selection rule and the certificate threshold do not change.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x09`, branch `wp/X09`, head **180cf187** (the
architect's amendment). **The work order is `docs/design/X09-reactor-start.md` §8 "Amendment R1: hot-side fallback"**:
read it whole, then §5-§6 of the same note, `docs/X09_DECISIONS.md` X09-WO5-1..9 (WO5's record and harness; drafts of
T6/T8 were in WO5's scratchpad, not committed). The architect's probe: `~/.cache/line07/x09-r1-probe/` (script and
inputs) and `~/.cache/line07/x09-r1-probe.log` (orchestrator spot-check: W1-10 cert1 1.128e-3 not ok, round 2 one step,
cert2 2.23e-8 ok).

## Task

Exactly §8's work order: (1) the code-health paydown of X09-WO5-8, structure only, before the trigger (prove it
changes no record: the WO5 record's entries reproduce bitwise where the paydown alone applies); (2) profile
`M01-S123C-v2` and the round-2 trigger in `child_cont.py` with tests T2 and the new T4 stub cases; (3)
`reactor_box.py` records the trigger and the first certificate's drift; copy WO5's record to
`benchmarks/x09/reactor-box-wo5.json`; (4) §6's box job unchanged (two full runs, ~40 min, under jobwatch with
`LINE07_EXPECT` and `LINE07_CORES` set). If W1 or W2 is selected: register v4 and run T5-T8 as §5.3/§6 say. If none:
**do not remove anything**; report (the orchestrator writes the card's close per B).

## Acceptance (judged on this alone)

§8's gates: R1 21/21 for the selected box in both runs (report W1 and W2 counts); R3 and DG0 21/21 bitwise; R4 61/61;
R2, R6 as §6; DG1 <= 1e-6; DG2; **DG3** the 93 single-run entries and the other 58 inlets bit-identical to WO5's record;
**DG4** wherever the trigger fires, the second certificate <= 1e-5; `child_cont.py` code-health debt <= 4.0. Plus
`tests/x09` pass (A13 xfail as it is), the touched suites §6 names, `tests/test_f1_builtin_identity.py`,
`scripts/registry_builtin.py --check`, F0 (`python scripts/corpus_identity.py --check`) PASS, the LINE07 surface
suites at the final head, whole-tree `ruff check .` and `ruff format --check .`, mypy on touched files; codehealth diff
summary line. A moved digest (v4 registration) is re-pinned with its cause after the bitwise proof of the pre-1.0
policy. DECISION X09-WO7-<n> entries. Report the head SHA, the selected box, the counts and wall times.
