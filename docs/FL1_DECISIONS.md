# FL1 build decisions (LINE07 FL1: ADR 0064 Amendment 4, the early union)

Append-only. Brief `docs/briefs/LINE07-FL1-WO1.md` (on `main`). Branch `wp/STAB1` (STAB1 + FL1 + VS1, fast lane) in
`.claude/worktrees/stab1`, from e94c384f (STAB1-WO1 done). Rules `docs/LINE07_RULES.md`.

## FL1-WO1 (2026-12-16, opus-engineer)

Commits: abf7b5d8 (`phase/multiphase.py`), e3387aaf (`tests/f5/test_fl1_early_union.py`). Wall clock about 50 min.

### DECISIONs

- **FL1-WO1-1** Structure. `_bracketed` calls one gate-and-union helper, `_early_union` (settling, G1 to G4, the
  record), after the in-set attempt and before the collapse test, at every bracket including the last one (64-i: "at
  each bracket"). Its acceptance is split into private pieces: `_early_code` (A1 to A5), `_early_converged` (A1's
  recomputed bounds), `_collapsed` (G3 and A4) and `_kappa`. Seams: `_EARLY_UNION` (the EU switch), `_union_solve`
  (= `solve_set`) and `_union_test` (= `_test`), each replaced by the tests alone. Not used with a given opening.
- **FL1-WO1-2** Check order: A1's exception, then A2 (no removal; every amount finite and > τ_β n), then A1's
  recomputed residuals and a finite T, then A3, A4, A5. A2 comes before the residuals because they read the amounts
  (a non-finite amount would compare false). A state that fails both is `vanished` (settled), not `no_convergence`.
  Alternative: A1 first. Reversible by: two blocks in `_early_code`.
- **FL1-WO1-3** The union is sorted into `solve_set`'s state order (model index, x, then root) before the lever.
  Without it the 4 slot-order permutations of FL1.A7 gave lever amounts differing in the last bit (composition
  2.8e-17), so the solved results were not bitwise equal. Alternative: none that meets A7. Reversible by: one line.
- **FL1-WO1-4** A5 coverage: a candidate model is covered by an entry in the report's `solids` or by a trial outcome
  on it with finite tm*. A scalar model whose component is absent has neither, so it reads `uncovered` and the union
  is rejected (conservative: the fallback decides). No registered case reaches it. Alternative: exempt such a model.
- **FL1-WO1-5** A1's bounds are module constants `_EARLY_BALANCE` = `_EARLY_SPEC` = 1e-11 beside `_LN_F_TARGET`;
  the spec row's scale is `_lever`'s (|Y*|/Σz, 1 when Y* = 0); ln f pairs (p, i) with the first slot holding i.
- **FL1-WO1-6** Test helper (γ) at C = 1: ℓ_p = 0 (both slots x = 1), so the slot-total bound is 1e-8 N_p alone (the
  4e-13 n/ℓ term is dropped, the stricter reading). Test only.
- **FL1-WO1-7** Test setups: FL1.A8 (d) stubs A1 (`_early_converged`) so A4 alone decides (a converged collapsed
  three-slot state at the target does not exist); A8 (e) presents the 300/350 K ends as the bracket [300, 330] K (the
  union converges at T3, outside it); A8 (f) uses `drum_single_LL`'s target on the drum gate's ends (lever amount
  ≤ τ_β n) and a `_at` double raising `root_absent` at t0; A8 (j) engineers X's h at t0 (σ_min/σ_max 1.6e-17: rank 2;
  eps 1e-9: 1.05e-10, the gate opens). A12 uses the Wilson delegated face with box (300, 400) K (its domain). A16
  uses the method's box (200, 1000) K and the `_Selected` face for v1. A17's reports are the real test's report with
  `dataclasses.replace` (all jobs refused for (a) and (d)).

### Assertions (E-F5-11) in `tests/f5/test_fl1_early_union.py`: 58 tests pass (478 s for the file)

| assertion | result | numbers |
| --- | --- | --- |
| A0 | pass | `fl1_reference.py --check`, 49 claims |
| A1, A2, A3 | pass | 7 states; T on − off within 5.7e-14 K; 3 slots; β within 1e-8 |
| A4, A5 | pass | 7 states, no early record at all (gate closed), bitwise equal to EU off |
| A6 | pass | 4 edges, no early record, bitwise equal |
| A7 | pass | greedy union 3 and 3; strict rule 4 (hexane), 3 (drum); 4 permutations bitwise |
| A8 (a) to (k) | pass | (a) 2 solves, accepted at [325, 350] K; (g) 39 attempts all `no_convergence`, bitwise fallback |
| A9, A10 | pass | pure W θ = 1/4, 1/2, 3/4 within (γ); PS drum and pure W accepted |
| A11 | pass | dβ/dĥ L1 −2.517168732217645e-5, V 3.113914400336044e-5, aq −5.967456681184005e-6; dT/dĥ below 0.006775156929341751, above 0.0020034767880665947 |
| A12 | pass | given opening: no early record, bitwise EU on = off; E-F5-1/2 suites green |
| A13 | pass | drum (X08) N_TP 6 (old 44), k 4; pure W 4 (old 43), k 2; hexane side 8 (old 44), k 6 |
| A14 | not run | FL1-WO2's |
| A15 | pass | A1 rerun in a fresh process bitwise |
| A16 | pass | both paths L1 + V at 339.99806094966465 K, no attempt; v1 forced EU off 1 slot at 341 K; v1 EU on: 1 slot at 341.00000000000006 K, no early record (reported) |
| A17 (a) to (d) | pass | codes distinct; each settled, 1 test call, bitwise fallback |
| A18 | pass | gate held, `vanished`, second call no solve; full flash no early record, bitwise |

A13 counts, old → new: drum `solve_set` 219 → 13, `tangent_plane` 143 → 11; pure W 101 → 10, 59 → 7; hexane side 213
→ 15, 140 → 14 (F5-trials-v2 on; job 2 runs inside `tangent_plane`, not counted separately).

### Open questions answered (FL1 §6)

- **OQ-1 trace.** Drum (all θ and X08): one attempt, [300.0, 350.0] K, accepted (5 Newton steps per the probe);
  hexane side: one attempt, [325.0, 337.5] K, accepted; pure W: one attempt, [200.0, 400.0] K, accepted. No
  rejection on any registered A1/A9 state. N_TP equals the prediction (6, 4; hexane 8).
- **OQ-2 floor.** |dT/dĥ| inside the jump (drum θ = 1/2): 1.47e-18 K mol/J, against A11's bound 6.8e-9 (1e-6 × the
  value at `drum_below`): a factor 4.6e9 below. The tolerance stands.
- **OQ-3.** `FaceFlash.records` reaches `EquilibriumResult.records` (`phase/flash.py:289`) and is read only in
  `material/model.py:553` (a comparison with the dormant constant). No certificate, R0 projection or bundle reads it
  (grep of `src/`); F0 `--check` PASS confirms no identity row moved. Answer: no (diagnostics).
- **OQ-6.** On the implemented F5-trials-v2: drum 6, pure W 4, hexane side 8, WH-340 11 TP flashes on both paths with
  no attempt (9 helper calls, every one a gate failure), L1 + V at 339.99806094966465 K. Equal to the emulation.

### Other evidence

- F0 `scripts/corpus_identity.py --check`: PASS (M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7
  52/52, M8 105/105, M9 42/42). No corpus run reaches an accepted union.
- F5 cold, diagnostic (N = 1, `benchmarks/perf/run.py --mode timing --smoke --fixture F5 --kinds cold`, host loaded
  by four test suites): 16.9 s, CONVERGED VERIFIED (warm-up 16.8 s); wall of the runner 53 s.
- ruff and mypy clean on the two FL1 files; mypy clean tree-wide. Tree-wide `ruff check`/`format --check` fail on
  `src/openflowsheet/phase/trials.py:115` (STAB1-WO1's `TRIAL_SET_TITLE`, 105 characters): not FL1's, left as found.

### Suites (`tests/f5`, `tests/f6`, `tests/x08`, `tests/test_t03_phase*`)

x08 42 passed, t03 8 passed; f5 4 failed / 528 passed; f6 1 failed / 531 passed. Pins, not re-pinned (FL1-WO2's
re-take):

| test | old | new | cause |
| --- | --- | --- | --- |
| `tests/f6/test_structure_v2.py::test_the_compiler_digest_is_pinned` | 45b1e19e... (612a676a... after STAB1) | 735b8a0969c4... | source self-hash over `phase/multiphase.py` |
| `tests/f5/test_fluid_labels.py::test_q4_a8_pure_fluid_order_by_v_hat[0.5]` | masses bitwise equal | 0.009007634 vs 0.009007633999999999 | pure W PH, early union accepted at [200, 400] K: slot totals 0.5 / 0.49999999999999994 (1 ulp; EU off 0.5 / 0.5) |
| `tests/f5/test_fluid_labels.py::test_q4_a8_mutation_mass_alone_swaps_the_labels_between_a_quarter_and_three_quarters` | as above | as above | same flash |
| `tests/f5/test_delegated_route.py::test_native_method_flashes_bitwise_as_before` | 6960479b... | 8337c97f... | STAB1's move; identical with EU off and on |
| `tests/f5/test_stability_cgt1.py::test_q5_a4_pr_lle_state` | {0, 1} | {0, 1, None} | STAB1's move (TP, no `_bracketed`) |

Every new move is at a flash where a union is accepted; no pin moved without one.
