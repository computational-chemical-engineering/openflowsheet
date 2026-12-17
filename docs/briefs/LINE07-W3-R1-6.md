# LINE07-W3-R1-6: the class map reads a converged run's closure (Sonnet)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 100k context: read narrow (`grep -n`, `sed -n`). Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3-r16`, branch `wp/W3-R1-6`, base a4360060
(wp/W3-R1-5b: wp/W3 8f0224d9 plus W3-R1-5 and R1-5b, the C > 1 near flag carried to the certificate). W3-D2-1 works
beside you on wp/W3 in `.claude/worktrees/w3` (`phase/multiphase.py`, `methods/phase_model.py`, `tests/w3/test_w3_flash_totality.py`,
`tests/w3/test_row5_hr.py`): you do not touch those files or that tree. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. Do not push. Long runs through
`/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh`, logs under `~/.cache/line07/`.

## Task

Ruling: `docs/derivations/W3-round1-rulings.md` §5 (lines 121-130) and §9 row W3-R1-6 (line 217). The map is test
code, `tests/f5/test_boundary_diagnostics.py` `classify` (lines 381-406; `NOTES`, `BEFORE_FAILURE` at 354-359). New
rule: on a `CONVERGED` result a note `indicator_untracked(P, L)` reads `ambiguous` only when the closure's stability
report for point P has `tm_min is None` (reason `no_inactive_candidate_answered`); otherwise the note is skipped, and
the run is `none` unless a closure report carries `near_threshold` (then `ambiguous`). On a failed run the note keeps
its current place (`BEFORE_FAILURE` order unchanged; `root_absent` still decides before a failure outcome).

1. Find where a converged `ContractResult` (or what `classify` can be given beside it) carries the closure's
   per-point stability report (`tm_min`, `reason`, `near_threshold`). Look at `phase/contract.py` (`ContractResult`,
   its closure), and at how `application/v2_compiled_run.py:1515-1527` builds the phase report from
   `StabilityReport`. **If no per-point closure report is reachable from the result: STOP** (the row's own stop),
   report what is there.
2. Change `classify` to the rule (if it needs a second argument, add it with a default that keeps every current
   caller's behaviour, and pass it from `tests/w3/test_row5_pb.py` `_class` at line 336-340). Comment the rule with
   "rulings §5 (W3-R1-6)".
3. `tests/w3/test_row5_pb.py`: R5.A6 (PB-D hint, line ~554, strict xfail `F4`) should pass (class `none`): unmark it
   and drop `F4` if unused. Leave R5.A3 (`F3`, PB-B hint `BOUND_BLOCKED`, W3-R1-4's) as it is.
4. Log `## W3-R1-6` in `docs/W3_DECISIONS.md` (append at the end): decisions `W3-R1-6-<n>`, findings `W3-R1-6-F<n>`,
   the gate numbers.

## Facts established

- PB-D hint converges VERIFIED at the reference state; today's class is `ambiguous` from the notes
  `indicator_untracked(F9#feed, FLUID.2)` and `indicator_untracked(D#drum, FLUID.3)` (W3-R1-3b-F1).
- After R1-5b: PB-C prop's drum stability report has `near_threshold` true (tm_min 4.5166e-11) and its certificate
  lists a `near_threshold` limitation; PB-A, PB-B prop false.
- Baseline at a4360060 (R1-5b's run): `tests/w3` 90 passed, 15 xfailed; `tests/f5` 371 passed, 13 xfailed;
  `tests/f6` 555 passed, 2 skipped, 2 xfailed; `tests/x08` 18 passed; surface 2546 passed, 28 skipped; F0 PASS;
  coverage 50 VERIFIED.

## Acceptance (the orchestrator judges on these alone)

- C1 `tests/f5/test_boundary_diagnostics.py`: same counts as at a4360060 (pass, xfail; report both). PB-A, PB-B prop
  class `none`; PB-C `ambiguous`; PB-D hint `none` (R5.A6 passes, unmarked). Print each class in the report.
- C2 `tests/w3`, `tests/x08`, `tests/f5`: 0 failed, counts against the baseline, each difference named. (No `src/`
  change is expected: if you change `src/`, also run `tests/f6`, the surface suites and F0, and say why.)
- C3 `ruff check`/`ruff format --check` clean on touched Python. Commits prefix `W3-R1-6:`, named paths, trailers
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
  `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.

**Stops:** no per-point closure report reachable (above); a test in `tests/f5` or `tests/x08` changes its class
outcome (report the case, the old and new class); a loosened tolerance or removed case.

## Report (200-300 words)

Where the closure report came from, C1-C3 with numbers, commit shas, decisions, findings, stops.
