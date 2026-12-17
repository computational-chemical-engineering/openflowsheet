# LINE07-F5-W2a4 (W2): Q4.A7, A8, A9, A11 and Q5.A10 (a)'s attempt-level test

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context** (W2 agents so far ran 146-265k): at the cap commit what is complete, write in
`docs/F5_DECISIONS.md` where you stopped, end. No push. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head aa86aa48,
not pushed). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. No
other agent runs.

## The assertions you implement (read them in full; they are binding)

`docs/roadmap/foundation-rulings.md`: Q4.A7, A8, A9, A11 (about lines 736-755, under `## Q4` `### Assertions`) and
Q5.A10 (a) (about line 970). ADR 0064 `## Exit tests` E-F5-3 (τ_tm = 1e-8; every registered feed outside
[1e-9, 1e-7]). X08 registration `docs/derivations/X08-decanter-registration.md` §3 PR-WSAT (T_sat =
374.52605110843489 K, sanity for Q4.A8 and Q5.A10 (a)), §7 (coverage row E-F5-3), §8 (what to report when an
assertion cannot run).

**Scope DECISION (orchestrator, LINE07_DECISIONS):** Q4.A10 (the confined `FLUID(water)` on an ideal-gas `single`
method) needs a confined phase model and goes to its own work order F5-W2a5. Not yours.

## Facts (orchestrator battery at aa86aa48, `~/.cache/line07/x08-w2a3.log`)

3935 passed, 28 skipped, 0 xfailed, 0 failed; slice_e2e 8/8; F0 PASS; registry, records index, coverage matrix, ruff
clean. Native methods (`cubic.pr-v1`) reach `phase/multiphase.py`'s `_newton` at any C, C = 1 included (the Q9 inlet
runs X08 water through it); the C = 1 legacy path does not import `multiphase.py`. `root_switch(<point>, <slot>)` is
recorded at `phase/multiphase.py:635-641` (`_least_gibbs_root` per slot, then `continue`), never tested as an attempt.
Q5.A10 (a)'s service half passes in `tests/f5/test_stability_cgt1.py:360` (witness on the vapour-like root,
tm* − (ln φ_V − ln φ_L) = 5.6e-17; F5-W1-4: C = 1 enumerates the face's roots, W = x, tm* = −0.177168 at PR-WSAT +
5 K). Labels: `phase/labels.py` (FLUID families), `phase/order.py` (order by v̂ for FLUID, Q4.R2). Existing family
tests to extend or follow: `tests/test_k04f9_family.py`, `tests/test_t04_edge3.py`. Record W is in
`benchmarks/x08/components.yaml` / `reference.json`. Open records relevant here (do not reopen): F5-W1-4, F5-W2a-6,
F5-W2a3-3 (TP π = 1 sets n = z).

## Task (one commit each, `F5-W2a4: ...`, DECISIONs F5-W2a4-n in `docs/F5_DECISIONS.md`)

1. **Q5.A10 (a), attempt level.** A test that holds an attempt on the liquid-like root of PR water at 101 325 Pa,
   T_sat + 5 K: the closure's witness is W = x on the vapour-like root with tm* equal to (g_V − g_L)/(RT) from the
   method's own roots within 1e-12; the attempt fails with that witness; the next opening records `root_switch` and
   converges on the vapour-like root, count 1. Mutation control: the composition-only triviality rule discards the
   witness and passes. If the current loop switches roots inside the attempt (line 635) instead of failing first, the
   assertion and the code disagree: record it as a finding with the trace, do not change the controller, and continue.
2. **Q4.A8.** Pure PR water at 101 325 Pa, ĥ at β ∈ {0.25, 0.5, 0.75}: x = 1.0 bitwise in both phases, FLUID
   liquid-like and FLUID.2 vapour-like at all three, decided by v̂; masses bitwise equal at β = 0.5; the mutation (order
   by mass with v̂ dropped) swaps labels between 0.25 and 0.75.
3. **Q4.A9.** Warm-started isobaric paths in the method's T_c, P_c: 1.13 P_c, T 0.93 to 1.08 T_c, {FLUID: 1} at every
   point, no restart, at least one `character` change; 0.9 P_c, ĥ compressed liquid to superheated vapour, counts
   1 → 2 → 1 by adjacent steps. Mutation control: a `split` test double with the same identification rule restarts
   non-adjacently on the first path. State the step counts you chose.
4. **Q4.A11 and Q4.A7.** The R0 family scan over the v2 records these tests and the slice produce: no `single` record
   has VAPOR/LIQUID, no `split` record has FLUID, `character` is outside ids and fingerprints;
   `records_legacy_index.py --check` clean is the legacy half. Q4.A7: point at the existing E-F5-1 decision-equivalence
   test (give its id); add a Q4.A7-named test only if it is a re-run of that test, not a copy.

## Acceptance (judged on these alone)

- B1: tasks 1-4 each pass as stated with their numbers, or carry a recorded finding (§8 of the registration) for the
  part that cannot run.
- B2: `tests/f4 tests/f5 tests/f6 tests/test_f1_*.py tests/test_f3_*.py tests/test_f8_*.py`, the surface suites
  (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`) pass; `python scripts/slice_e2e.py`
  SUMMARY PASS 8/8; `scripts/registry_builtin.py`, `coverage_matrix.py`, `records_legacy_index.py --check` clean; F0
  `scripts/corpus_identity.py --check` PASS; ruff check and format clean. No served digest moves.
- B3: `git diff aa86aa48 -- src/openflowsheet/verify/` empty; any `src/` change is a separate DECISION commit with a
  byte-identity proof on the five X08 fixtures.

## Report (200 to 300 words)

Commits; B1 with each assertion's number (A10 (a)'s tm* error, A8's labels and β = 0.5 masses, A9's step counts and
character change index, A11's record count), B2's battery counts, findings. Next work orders (not yours): F5-W2a5
(Q4.A10), then F5-W2b.
