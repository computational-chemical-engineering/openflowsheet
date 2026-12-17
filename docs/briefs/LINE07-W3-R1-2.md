# LINE07-W3-R1-2: a material DomainError never ends the v2 run `unsupported` (Opus)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context (W3 agents have run 160-266k: read narrow, `grep -n` and `sed -n` ranges). At the cap commit
what is complete, write where you stopped in `docs/W3_DECISIONS.md`, end. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head fe7695c1 (R1-1, R1-3b and
R1-7 in). W3-R1-5 runs beside you on `wp/W3-R1-5` in `.claude/worktrees/w3-r15` (`phase/stability.py`,
`tests/w3/test_row5_pb.py`); you do not touch those two files. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. Do not push. Long runs through
`/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh`, logs under `~/.cache/line07/`.

## Task

Ruling: `docs/derivations/W3-round1-rulings.md` §1 (lines 25-64, "Second defect" and Ruling (b), (d)) and §9 row
W3-R1-2 (line 213). On the v2 route a material `DomainError` at a trial or at an iterate ends as a typed contract
result, never job `unsupported`:

1. Locate the escape for both HR cases (`tests/w3/test_row5_hr.py`, φ = 0.01 and 0.001). Start from
   `~/.cache/line07/w3r1-probes/p1_hr_drum_start.py` (written before R1-1: its `drumT` patch is now the route's own
   start, so run it with a mode that does not patch `_flash_start`, or trace from the test). Candidates the ruling
   names: the backend status `error` (not `invalid_trial_state`) closing as `EVALUATION_ERROR`
   (`compile/casadi_backend.py:455-462, 512-520`); the Jacobian at an accepted iterate re-solving the XP point with a
   different set test than the residual did. Record the seat as a finding before changing code.
2. Fix it so that a domain error at a trial is an invalid trial (the step halves, K03 §5.5, `compile/spec.py:103-109`)
   and a set change at an iterate is a contract phase event (conversion), with residual and Jacobian applying the
   same set test. Prefer the narrowest change at the seat; a choice that changes numerics of a run that does not hit
   the escape today is a STOP.
3. Strict xfails in `tests/w3/test_row5_hr.py` re-pointed at W3-R1-2 (A11-A14, A16 [0.01, 0.001], A12): unmark those
   that pass; re-point the rest at your finding (or at the Q7 result, below). A15 stays at W3-R1-1-F1.
4. Log `## W3-R1-2` in `docs/W3_DECISIONS.md` (append at the end): decisions `W3-R1-2-<n>`, findings `W3-R1-2-F<n>`,
   the gate numbers.

## Facts established

- After R1-1 (wp/W3 f29a339e): φ = 0.1 VERIFIED (3 attempts, 6 iterations, 41.8 s). φ = 0.01: job `unsupported`,
  text `t_drum#xp: removed FLUID.2: amount fraction 4.04e-14 (the set changed)` (at the trial landing h5's EDC on 0,
  iteration 3, measured before R1-1 by p1). φ = 0.001: `D#drum` spec outside the T box (240.0, 800.0).
- Known separate defect, **not yours**: W3-R1-1-F1 (`docs/W3_DECISIONS.md`): at x0 the drum's TP flash returns one
  phase where the 50-digit reference gives β 0.3514 (an SS β -> 0 removal labelled stable despite tm* −1.606). It goes
  to W3 design round 2. Do not change the flash's stability or removal logic (`phase/multiphase.py`, `phase/flash.py`
  stage/remove paths, `phase/stability.py`).
- R1-3b (merged at fe7695c1) changed `phase/multiphase.py` and `methods/phase_model.py`, `methods/cubic_pr.py`: a held
  root is read on its density branch (rulings §12). Every `cubic.pr-v1` certificate `model_version` moved with it
  (DECISION LINE07-W3-R1-3b-mv): expected, not a STOP.
- Baseline at fe7695c1: take the counts from `~/.cache/line07/w3m-*.log` (orchestrator's post-merge run; if absent,
  run the suites below at fe7695c1 first and record them). At a0bd33d0 they were: surface 2546 passed, 28 skipped;
  `tests/f5` 371 passed, 13 xfailed; `tests/f6` 555 passed, 2 skipped, 2 xfailed; `tests/x08` 18 passed; `tests/w3`
  65 passed, 19 xfailed; F0 PASS; coverage 50 VERIFIED.

## Rejected (do not revisit)

A warm PH bracket (rulings §3); changing the bound policy to projection (ADR 0015, moves K03 trajectories); a
positive seed for VC and HCl (rulings §1); re-registering the HR case (rulings §1 (c)).

## Acceptance (the orchestrator judges on these alone)

- C1 HR φ = 0.01 and 0.001 each end in a typed contract outcome after >= 1 iteration (VERIFIED, or FAILED with a
  core outcome and attempt records), never job `unsupported`. Report per φ: outcome, attempts, iterations, wall. If
  FAILED: it is the **Q7 result** (rulings §1 (d), Q-1): record it `failed` in the log, assertions stay strict
  xfails re-pointed at it. φ = 0.1 stays VERIFIED with the same attempts and iterations.
- C2 surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`),
  `tests/f5`, `tests/f6`, `tests/x08`, `tests/w3`: 0 failed, counts against the baseline, each difference named.
  `scripts/corpus_identity.py --check` PASS (F0). `scripts/coverage_matrix.py --check` PASS (VERIFIED >= 50).
- C3 `ruff check`/`ruff format --check` clean on touched Python. Commits prefix `W3-R1-2:`, named paths, trailers
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
  `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.

**Stops:** a VERIFIED byte moves (report the run and value, never re-pin); any F0 move; a loosened tolerance; a fix
that needs the flash's stability or removal logic (that is F1's seat: report the evidence and stop).

## Report (200-300 words)

The seat (file:line), C1-C3 with numbers, commit shas, decisions, findings, stops.
