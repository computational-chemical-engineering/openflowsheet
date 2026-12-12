# LINE07-W3-R1-4: the vanishing-slot conversion (Opus)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context (W3 agents have run 160-266k: read narrow, `grep -n` and `sed -n` ranges). At the cap commit
what is complete, write where you stopped in `docs/W3_DECISIONS.md`, end. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head e4d14463 (W3-D2-1 plus the
merge of wp/W3-R1-5b). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. Do not
push. Long runs through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh`, logs under
`~/.cache/line07/`. X08-CI1 works in `.claude/worktrees/x08`; `.claude/worktrees/w3-r16` is parked: touch neither.

## Task

The work order is `docs/derivations/W3-round1-rulings.md` §9 row **W3-R1-4** (line 215), built to §8 "R1-4
(conditional), the vanishing-slot conversion" (lines 181-196, steps 1-4) with §8's ADR sentence (lines 199-202) as the
rule it implements. The trigger is measured (Q-2, rulings line 240 and 386): PB-B hint still ends `BOUND_BLOCKED` with an
`amount:D#drum:FLUID` observation (W3-R1-3b-F2). Seats: the hook `blocked(result)` in `phase/contract.py` (line 665 for
the v2 contract; line 355 is the other contract, leave it unless §8 says otherwise), called by
`orchestrator/phase_contract.py` `_proposal` (line 423; `ops.blocked` before `kernel_disagrees`); the new blocked Newton
direction field on `NewtonResult` (`numerics/newton.py:172`), set only on `BOUND_BLOCKED`, out of every render, hash and
serialization; a `vanishing_slot` message catalogue entry.

## Facts established

- R5.A3 (`tests/w3/test_row5_pb.py:490`, strict xfail `F3` at 215) and R5.A10[PB-B hint] (`A10_MISSES`, line 618) are
  this WO's targets. R5.A2 (line 472, PB-B prop) is the final state A3 compares against.
- W3-D2-1 (rulings §13.1, born branch) is in: the HR drum's x0 TP flash is two-phase now. Its trace for HR φ 0.001
  ends `BOUND_BLOCKED` with blocker `h5@mixed~n[EDC]` and **no** amount observation (D2-Q2 = no), so HR is not this
  WO's target; record whether HR φ 0.01 and 0.001 change outcome under R1-4 (they must not change class without a
  reason you name).
- Baseline at e4d14463 (orchestrator's post-merge run, `~/.cache/line07/w3-merge-r15b.log`): `tests/w3` 92 passed,
  14 xfailed; `tests/x08` 18 passed; `tests/f5` 371 passed, 13 xfailed; `tests/f6` 555 passed, 2 skipped, 2 xfailed;
  surface 2546 passed, 28 skipped; F0 PASS (9/9); coverage 132 triples, 50 VERIFIED, 82 refused.

## Rejected (do not revisit)

A bound-policy projection (ADR 0015); a warm PH bracket (rulings §3); changing the restart gate (budget, cycling,
ADR 0005 D6 opening check), SS, RR, τ_β, or any registration (HR, PB, VCM) or tolerance.

## Acceptance (the orchestrator judges on these alone)

- C1 PB-B hint VERIFIED; R5.A3 passes unmarked (final state as A2, class zero flow); R5.A10[PB-B hint] ĥ_10 = ĥ_9
  within 1e-12 rel, unmarked. Drop `F3` if unused.
- C2 every existing test asserting a v2 `BOUND_BLOCKED` outcome unchanged: list them (file::test, outcome) in the log;
  any flip is a STOP. `scripts/msg_catalogue.py check` PASS.
- C3 `tests/w3`, `tests/x08`, `tests/f5`, `tests/f6`, the surface suites (`tests/test_t07_*.py`,
  `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`): 0 failed, counts against the baseline, each moved
  case named. `scripts/corpus_identity.py --check` PASS (F0); `scripts/coverage_matrix.py --check` PASS (132 triples,
  50 VERIFIED); no VERIFIED byte moves.
- C4 `ruff check`/`ruff format --check` clean on touched Python. Commits prefix `W3-R1-4:`, named paths, trailers
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
  `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log `## W3-R1-4` at the end of
  `docs/W3_DECISIONS.md` (decisions `W3-R1-4-<n>`, findings `W3-R1-4-F<n>`, the gate numbers).

**Stops:** a v2 `BOUND_BLOCKED` test flips; a VERIFIED byte of F0 or the coverage matrix moves; the conversion needs a
rule §8 does not give (state it and stop); a loosened tolerance or removed case.

## Report (200-300 words)

C1-C4 with numbers, the `BOUND_BLOCKED` test list count, HR φ 0.01/0.001 outcomes, commits, decisions, findings.
