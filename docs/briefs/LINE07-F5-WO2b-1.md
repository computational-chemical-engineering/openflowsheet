# LINE07-F5-WO2b-1 (F5-WO2, part b, order 1 of 5): the delegated face

Build lane, `opus-engineer` (a method-side evaluator whose floats Newton and the certificate will read). **Do not
spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` on main (read it first). **Hard budget 150k context**: read
by line range, never whole files. No push. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, base **652164de** (clean).
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. Scratch
`~/.cache/line07/f5-wo2b1-scratch/`. Log: a new section `## F5-WO2b-1` in the worktree's `docs/F5_DECISIONS.md`.

## Authority

The design note on main `docs/derivations/F5-WO2b-design.md` (adopted, DECISION LINE07-F5-WO2b-adopt). This order's
spec is **section 5.1** (lines 118-134), with **section 4 Q2** (lines 66-82, supports) and **section 2** (lines 18-31,
the measured facts your tests pin). Gates: **section 7 G1, G2, G3** (lines 211-218). Read sections 3 (constraints) and
8 R4/R8 too. Nothing else in the note is this order's: sections 5.2-5.6 are WO2b-2..5.

## Facts

- Protocol: `methods/phase_model.py:91-112` (`PhaseModelEvaluator`: `components`, `fluid_model`, `phase_models`,
  `evaluate(phase, T, P, n) -> PhaseModelValues`); `PhaseModelValues` and `Field` just above (:60-89). The native
  implementation to mirror for shapes and NaN conventions: `methods/native.py:114` (`NativeProvider`, its `face`).
- `ComposedProvider`: `methods/compose.py:131-162` (`evaluate_phase(request, context)`; `describe()`,
  `describe_method()`). `evaluate_phase` needs an `EvaluationContext`: the face takes one at construction (or the
  factory does); record the choice as a DECISION if the note's signature `DelegatedFace(provider)` does not fit.
- `PropertyRequest` `thermo/__init__.py:112`; delegates `thermo/pr_c1.py:797`, `thermo/wilson_ig_v2.py:142`.
- The note's numbers come from `~/.cache/line07/f5-wo2b-design-scratch/measure.py` (read-only delegate calls; reuse
  its state construction and context setup, do not re-derive them). Key pins: pr-c1 LIQUID at pure NH3, 240 K,
  5e5 Pa, `lnphi_NH3` = -1.6100082029076006, d/dn_j 0.0, d/dT 0.049704256721791976; `lnphi_H2` refused
  `light_gas_in_liquid`. Wilson vapour ln phi = 0.0 with zero derivatives; wilson ds/dn_c at n_c = 0 refused
  `derivative_singular` (the 5.1 retry rule; R4).
- Module rule (5.1): `methods/delegated_face.py` imports `methods.*`, `thermo`, `material.state` only, never `phase/`.
- Identity: the new module is **not** added to `COMPILER_MODULES` in this order (that is WO2b-3), and no file in a
  registered descriptor's `implementation.modules` is edited. Expect `compiler_sha256`, `registry_sha256`, FB-04 and
  served digests unchanged; a moved one is a STOP.

## Task (commits `F5-WO2b-1: ...`)

1. `src/openflowsheet/methods/delegated_face.py`: `SUPPORTS` (`{"composed.pr-c1-v1": {"LIQUID": ("NH3",)}}`, source
   R-143 in a comment), `WILSON_SKIPPED`, `DelegatedFace`, `DelegatedProvider`, `delegated_face(method)`, all per 5.1.
   Field values and derivatives are the delegate's floats unchanged (no arithmetic on them beyond placement and the
   +0.0 fill of the `derivative_singular` retry).
2. `tests/f5/test_delegated_face.py`: G1 (20 states: both methods, both phases, section 2's splits and coverage
   states; `==` against `evaluate_phase`), G2 (test-only central differences, the note's steps and tolerances,
   homogeneity), G3 (support pin; `delegated_face` is `None` for iapws95, coolprop-heos, cubic.pr-v1, and for a C = 1
   delegating method), plus the retry rule (a wilson state with one z_c = 0: the zero column +0.0, the rest bitwise)
   and a refused-root case (`present` False, NaN fields, message in `refusals`).
3. Log DECISIONs (each isolated) and any finding; anything 5.1 leaves open that changes what Newton would read is a
   STOP with the question, not a choice.

Edit only `methods/delegated_face.py`, `tests/f5/test_delegated_face.py`, the log. Any other `src/` edit is a STOP.

## Acceptance (judged on these alone)

- **C1.** G1, G2, G3 as section 7 states them, in `tests/f5/test_delegated_face.py`, passing; numbers in the log
  (worst G2 relative error per method and field; homogeneity worst).
- **C2.** No other `src/` byte moved (`git diff 652164de -- src/openflowsheet` lists only the new module); no digest
  moved (print `compiler_sha256`, `registry_sha256`; the battery does).
- **C3.** Battery: copy `~/.cache/line07/f5-wo2a.sh` to `~/.cache/line07/f5-wo2b1.sh` (GATE tag `f5-wo2b1`, diff base
  652164de, src exclusion `methods/delegated_face.py` only), run through
  `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh f5-wo2b1 bash ~/.cache/line07/f5-wo2b1.sh` in the
  background, wait for the notice: GATE `matrix=1` standing (33/55, the same 22 misses), all else 0; pytest 0 failed;
  slice 8/8; F0 PASS; src diff lines outside the allowed file 0.
- A miss is a STOP: commit what is complete, log where you stopped, report.

## Report (200 to 300 words)

Commits; C1-C3 with numbers (G2 worst errors, battery counts, digests); DECISIONs, findings, STOPs; tokens used.
