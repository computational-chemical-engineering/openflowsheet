# LINE07-F6-W4b3b ruling: reactivation at restart openings (ADR 0065 D8, Q1.R6; ADR 0064's attempt loop)

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Advice and a ruling
note only; no production code. Budget about 80k context. Output: a section `## F6-W4b3b ruling (reactivation at
restart openings)` appended to `docs/F6_DECISIONS.md` in the worktree, one commit on wp/X08
(`F6-W4b3b ruling: ...`, docs only, no push), and a report of at most 200 words.

## The question

Q1.R6 (`docs/roadmap/foundation-rulings.md` 52-58): "A stream flowing at an attempt opening (warm starts included)
whose ĥ was last written by a label row is re-seeded before any state point is evaluated ... No state point is ever
evaluated with a label as an input." ADR 0065 D8 (`docs/adr/0065-F6-unit-model-framework.md` 258-270) gives the kinds
and the counter. F6-W4b3b (wp/X08 4046e6bc, `units_v2/reactivation.py`) built the re-seed on the **start vector
only**, because the contract offers no hook at a restart. Measured: in a warm start from a dormant root only
specification values change; every amount Newton computes (FB-04's turbine outlet S2, a splitter branch, a flash
vapour port) is still the root's `+0.0` at the warm opening, so it does not flow there and is not re-seeded. It starts
to flow only at a **restart opening inside the contract** (a `zero_flow_form` closure present -> absent), where its ĥ
is still the label and `model.open` evaluates points before anything can re-seed. Q1.A9 (a), (c) and the S2 half of
(b) (foundation rulings 189-194) are restart reactivations.

Rule on: (1) whether re-seeding at a restart opening belongs in the contract's attempt loop, and if so its exact
shape: the protocol method (the engineer proposes `reopen(x) -> x` on `CompiledProblem`, default identity), where
`_open` and `_reopen` call it relative to `model.open`, `_open_forms` and `_open_routing`, and what it may change (ĥ
coordinates of labelled targets only?); (2) what the replay and the attempt record see (is the re-seeded start vector
the recorded start; does a problem without labelled targets keep every byte, F0 included); (3) default (iv), a dormant
point gaining flow at a restart: re-seed first, then the opening flash; (4) any alternative you prefer (the engineer
rejected re-propagating amounts upstream at a warm start: it changes what "warm" means). Say which reading changes no
existing byte.

## Read only these

- `docs/F6_DECISIONS.md` section `## F6-W4b3b` (1077-1125): DECISIONs -1 to -3, findings F2, F3, ESCALATION Q1, the
  numbers.
- `src/openflowsheet/phase/contract.py`: the protocol 220-262, `_open` 626, `_open_routing` 649, `_open_forms` 668,
  `_reopen` 681, `solve` 694; `select_restart` 201. The restart ruling precedent: `docs/F5_DECISIONS.md` section
  `## F5-W2a3 ruling (restart)` (534-578).
- `src/openflowsheet/units_v2/reactivation.py` (map with `grep -n '^def '`), `application/v2_compiled_run.py`
  (`V2Problem.reactivate`, `labelled`, `open_forms`: grep).
- ADR 0064 (`docs/adr/0064-*.md`) D3, D4 by section only (`grep -n '^#'`).

## Settled here (not for you)

- Q1.A9 (b)'s floor of 1.3e7 J/kg assumes `ELEMENTAL-ref-v1` (|Δf h°(H2O, g)|/M); FB-04's store uses the ideal-gas
  reference (ĥ = −2 435 326.64 J/kg at 300 K). The continuation runs Q1.A9 (b) on an ELEMENTAL-ref-v1 store
  (`tests/f6/probe_units.material()`), the reference the ruling cites (orchestrator DECISION LINE07-W4b3b-F3).
- Q1.R6 (2) (T_seed fallback) not built: finding F6-W4b3b-F2, continuation scope.
