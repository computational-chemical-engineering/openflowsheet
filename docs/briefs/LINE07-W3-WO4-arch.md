# LINE07-W3-WO4-arch: the cycle start on the v2 compiled route (architect first)

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first). A
design note and a work order with numbered gates only; no production code, no push. Budget about 150k context.
Report at most 30 lines.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3` (head 330e1248). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. Another agent (sonnet-implementer, W3-WO1,
`benchmarks/w3/components.yaml` and one test) commits on the same branch meanwhile: commit only your named paths; if
`index.lock` exists, wait a few seconds and retry.

## The question

The v2 compiled public route cannot start a flowsheet with a recycle: `src/openflowsheet/application/v2_compiled_run.py`
seeds units in topological order (rules in its module docstring, lines 20-40) and refuses with
`construct_unavailable(initializer:cycle, F6-WO5)` when no unit can progress (:1058). Seider VCM
(`docs/derivations/W3-seider-vcm-registration.md`, §2 the case, §8 the registered start and budgets, §14 the WO table
row 4) has one recycle: stream 16 (EDC from T-101's bottoms via E-108) back into the mixer before the pump. The
registration fixes the start: tear at stream 16, seed pure EDC at 201.59660888888889 mol/s (1.5 x converged),
363.15 K, 4.8 atm, liquid; every other unit seeded in topological order by its own `initialize`; budget: the
registered v2 solve policy's caps unchanged, 300 s wall for the solve. Decide, with reasons and rejected alternatives:

1. **Tear selection:** declared by the case (a change-set field? which schema; frozen interfaces in plan §2.1/§2.2 and
   ADR 0065 change only by ADR: say if one is needed, and the smallest one) or found by the route (rule, determinism).
2. **The seed:** its source and form in D7 state terms (amounts, ĥ or T, P; how a T/P/phase seed becomes ĥ through
   the method; dormant components exactly zero), and where it is recorded (bundle, replay identity).
3. **The solve:** slice decision D-S2 (`docs/derivations/LINE07-slice.md:72-78`) and open question Q7 (:337): one EO
   solve of the whole cycle from the seeded start (default), or a tear iteration. Name the cheapest measurement that
   decides Q7 for this case before WO6, and what happens on its failure.
4. **Identity:** every acyclic flowsheet's start must stay byte-identical (F0, `scripts/slice_e2e.py` 8/8, the
   coverage matrix's 270 solves bitwise, the surface suites). Say how the change is constructed so this holds.

Legacy tear machinery exists (`numerics/anderson.py:174 solve_recycle`, `models/syn001/flowsheet.py:234
initial_recycle`; tests `tests/test_t02_recycle.py`); D-S2 rejected coupling v2 to the v1 plan; do not reopen that
unless Q7's measurement fails.

## Deliverable

`docs/derivations/W3-cycle-start.md`: decisions with rejected alternatives; the work order W3-WO4 (files with
anchors, steps, numbered gates C1.. with numbers, identity checks, lane Opus) ready to brief an `opus-engineer`;
findings (ADR silences or conflicts, numbered, each with a default); whether an ADR amendment is needed and its text.
One commit on `wp/W3`, message `W3: cycle start design (architect, W3-WO4)`, named paths only, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.

## Report (at most 30 lines)

The four decisions in one line each; the Q7 measurement; WO4's gates; ADR need; findings; commit sha.
