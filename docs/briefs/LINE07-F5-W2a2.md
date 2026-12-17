# LINE07-F5-W2a2 (W2): wire the C > 1 flash into `flash()` and `MaterialModel`; the merge-seam failures; Q9.A4/A7

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context** (every W2 agent so far ran to 190-265k): at the cap commit what is complete, write in
`docs/F5_DECISIONS.md` where you stopped, end. No push. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head 75dd6206: F4-WO5, -5b,
-5c, F5-W1, F5-W2a merged). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`.
No other agent runs.

## Facts

- F5-W2a (`docs/F5_DECISIONS.md` § F5-W2a, decisions F5-W2a-1 to -7 at about :420-460): `phase/multiphase.py`
  `flash_face` (TP stage-wise, fixed-set Newton on ln n, τ_β removal, merging, `root_switch` records, PH/PS bracket
  union); X08.A2-A5, A7, Q4.A2, A4-A6 pass in `tests/f5/test_flash_cgt1.py`. **Not wired:** `flash()` and
  `MaterialModel` do not call `flash_face` (convention constants, IFT derivative rows, `EquilibriumResult` at C > 1);
  a composed method at C > 1 still refuses `flash:multicomponent` (`phase/flash.py:5`).
- F4-WO5c (`docs/F4_DECISIONS.md` § F4-WO5c): lock-composed `cubic.pr-v1` from `benchmarks/x08/components.yaml`; the
  public run route calls `compose_method`; `tests/f4/test_q9_route.py` asserted today's refusal then xfailed.
- **The merged tree fails 5 tests** (`~/.cache/line07/x08-merged2.log`; 3919 passed, 1 xfailed; slice_e2e 8/8; F0 PASS):
  - `tests/f4/test_q9_route.py` (3 tests): `NotImplementedError: cubic.pr-v1: flash is F5's (ADR 0064)` raised at
    `src/openflowsheet/methods/native.py:171`, reached now that F5-W2a's `candidates_of` admits `single`.
  - `tests/test_f1_operations.py::test_e_f1_10_...` and `tests/test_f3_operations.py::test_e_f3_11_...`: code
    `root_switch` (used at `src/openflowsheet/phase/multiphase.py:538`) has no complete catalogue entry.

## Task

1. A complete catalogue entry for `root_switch` (and any other new code the scans name), in the catalogue's existing
   form; `scripts/msg_catalogue.py check` (or the repo's catalogue check) PASS.
2. `NativeMethod.flash` (`methods/native.py:171`) goes to F5's service: the native method's flash is `flash_face`
   through `phase/flash.py`. No `NotImplementedError` on a public path; an unbuilt spec is a typed
   `construct_unavailable` refusal.
3. `flash()` and `MaterialModel` (ADR 0064 D1 :15-47, ADR 0063 D7 :136-148) call `flash_face` at C > 1:
   `EquilibriumResult` with every phase, convention constants (anchor `ig` datum 0 for the X08 records), IFT derivative
   rows on the converged augmented Jacobian; lift `construct_unavailable(flash:multicomponent, F5-WO2)` for TP, PH, PS
   (TV, PBETA, TBETA stay refused until F5-W2b). A test: PR-VLLE's drum as a test-only PH point through `MaterialModel`
   equals `flash_face`'s values bitwise and its derivative rows match central differences within the floor.
4. Q9.A4 and Q9.A7 (`docs/adr/0063-F4-property-methods.md:213-221`) run their written pass conditions on the route.

## Acceptance (judged on these alone)

The five tests above pass with their written conditions (no new xfail, no skip); task 3's test; C = 1 behaviour bitwise
unchanged; `tests/f4`, `tests/f5`, `tests/f6`, `tests/test_f1_*.py`, `tests/test_f3_*.py`, `tests/test_f8_*.py`, the
surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`);
`python scripts/slice_e2e.py` SUMMARY PASS 8/8; `scripts/registry_builtin.py --check`, `scripts/coverage_matrix.py
--check`, `scripts/records_legacy_index.py --check` clean; F0 `scripts/corpus_identity.py --check` PASS; ruff clean.
Any moved digest registered in the same commit (FR2 test proves only the compiler row moved). Commits `F5-W2a2: ...`.

## Report (200 to 300 words)

Commits; the five tests; task 3's numbers; Q9 outcome; digests moved; F0; slice_e2e; what is left for F5-W2a3 (the
canonical restart for X08.A6 / Q4.A1, Q4.A7-A11, Q5.A10 (a) test) and F5-W2b.
