# LINE07-W3-R1-3b: a held root is read on its density branch (Opus)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context (W3 agents have run 160-266k: read narrow, `grep -n` and `sed -n` ranges). At the cap commit
what is complete, write where you stopped in `docs/W3_DECISIONS.md`, end. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3-r13`, branch `wp/W3-R1-3`, base f8e54722. W3-R1-1
runs beside you on wp/W3 in `.claude/worktrees/w3` (`application/v2_compiled_run.py`); you do not touch it. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. Do not push. Long runs through
`/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh`, logs under `~/.cache/line07/`.

## Task

The design is ruled and adopted (DECISION LINE07-W3-Q4-adopt): `docs/derivations/W3-round1-rulings.md` §12 (lines
250-386 at f8e54722). Your work order is §12.1's row **W3-R1-3b** and its numbered steps (lines 331-378): files,
scope and acceptance T1-T5, PB-D prop, PB-D hint, PB-B hint, identity, exactly as written. Open questions §12.2
(Q-6, Q-8, Q-2) with their defaults: a Q-8 hit stops that item only.

## Facts established

- R1-3's unit reproduction and root table: `docs/W3_DECISIONS.md` `## W3-R1-3` (F1-F3);
  `tests/w3/test_w3_flash_totality.py` at 78bcfab9 gives 2 passed, 3 strict xfails (orchestrator rerun).
- The architect's branch probe: `~/.cache/line07/w3r1-probes/q4_branch_check.py`, log `~/.cache/line07/w3q4-branch.log`
  (8 root-count changes, 0 mismatches against Z > (1 − B)/3).
- At 219796f3/78bcfab9: F0 9/9, `coverage_matrix --check` 50 VERIFIED, slice 8/8. The "same counts as at 78bcfab9"
  criterion needs a baseline: **run tests/f5, tests/x08, tests/f6 and the surface suites at f8e54722 first (no src
  change since 219796f3) and record the counts**, then again after your change.
- Q-7 default adopted: the rule is recorded as `DECISION W3-R1-3b-1` (step 9), not an ADR 0064 amendment;
  `PhaseModelValues` is not a frozen interface (not in plan §2.1 or any ADR).

## Rejected (do not revisit)

A warm PH bracket (rulings §3; moves every PH opening's bits); a lone root at every index (§12, reintroduces F2's
warm-start hazard); the O-11 character rule as the branch test (§12).

## Acceptance

§12.1's row, every item judged with its number. Any moved byte outside PB-D prop, PB-D hint, PB-B hint: STOP. Report
each item PASS/MISS with its number, the baseline and after counts, Q-6/Q-8/Q-2 facts, commits.
