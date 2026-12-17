# LINE07-F5-WO2b-2 (F5-WO2, part b, order 2 of 5): the phase service on a delegated face

Build lane, `opus-engineer` (phase logic: fixed-set Newton, stability, trials, indicators). **Do not spawn sub-agents
yourself.** Rules: `docs/LINE07_RULES.md` on main (read it first). **Hard budget 150k context**: read by line range,
never whole files (`phase/multiphase.py` is over 1400 lines). No push. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, base **6ab05011** (clean).
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. Scratch
`~/.cache/line07/f5-wo2b2-scratch/`. Log: a new section `## F5-WO2b-2` in the worktree's `docs/F5_DECISIONS.md`
(read `## F5-WO2b-1` there first: the face's API and DECISIONs F5-WO2b-1-1..4).

## Authority

Design note on main `docs/derivations/F5-WO2b-design.md` (adopted): **section 5.3 bullets 1-4** (lines 140-159:
`flash_face(..., opening=)`, `tangent_plane` one-component support, `_check_heads`, unanswered trials, absent root in
`solve_set`), with section 4 Q1 and Q2 (lines 52-82) and section 3 (constraints). Gates: **section 7 G4 and G6**
(lines 219-226). Section 8 R1, R3. Not this order's: 5.2 `provider_opening`, 5.3's last bullet (`flash()`), 5.4, 5.5,
5.6 (WO2b-3..5). Orchestrator ruling **LINE07-F5-WO2b1-R4** (`docs/LINE07_DECISIONS.md` on main, last entries).

## Facts

- Face (WO2b-1, 40db847a): `methods/delegated_face.py` `DelegatedFace` :70 (`support(phase)` :103, `call` :107 holds
  the retry, `evaluate` :142), `DelegatedProvider` :214, `delegated_face()` :249.
- Phase service anchors: `phase/multiphase.py` `_at` :219, `_carries` :243, `_check_heads` :256, `solve_set` :452,
  `_closure_within_tau_beta` :1067, `_tp` :1101, `flash_face` :1224, `_bracketed` :1450; `phase/stability.py`
  `tangent_plane` :300; `phase/trials.py` `evaluate_point` :136, `run_trials` :256; `phase/indicators.py`
  `indicator_untracked` :73-78. Confined chains already take a one-component support (`multiphase` docstring
  "Confined chains"): mirror that path, do not build a second one.
- G4's targets are note section 2's measured values: pr-c1 240 K, 5e5 Pa, z_light 1e-5 each: TWO_PHASE, beta_V
  5.0731639844824394e-05, liquid lights exactly 0.0; wilson 350 K, 1e5 Pa, z (0.3, 0.3, 0.4): beta_V
  0.44646124851453095, residual 8.2e-14. The test opening is the provider's own TP flash called in the test (the
  production `provider_opening` is WO2b-3's); reuse `~/.cache/line07/f5-wo2b-design-scratch/measure.py`'s setup.
- Every change here must be inert without `opening=` or a narrower support, so the native route stays bitwise (G6).

## Task (commits `F5-WO2b-2: ...`)

0. **R4 split** (one commit, `methods/delegated_face.py` only): ruling LINE07-F5-WO2b1-R4. When the retry is refused
   again, split the call: h and lnphi with the retry's derivatives (zero-amount columns +0.0), s with T, P derivatives
   only, its n-columns NaN. Replace WO2b-1's test pinning the wilson refusal by: at 350 K, 1e5 Pa, n (0.5, 0, 0.5),
   h and lnphi present and bitwise the delegate's, s value and d_t, d_p bitwise, s d_n NaN.
1. **Phase service** (note 5.3 bullets 1-4, one commit per bullet where it fits): `flash_face(..., opening=None)` and
   `_tp` / `_bracketed` as written; `tangent_plane` scalar test for a support meeting the point's in one component;
   `_check_heads` refusal for a several-component proper support; unanswered trials (`trial_unanswered`, tm = +inf);
   an absent root in `solve_set` (check the line search first, R3; else `FlashError` at `_at`).
2. **Tests** `tests/f5/test_delegated_phase_service.py`: G4 (both cases, every quantity the gate names), the R1 check
   (no slot added by a witness; log any witness's tm and W), an unanswered-trial case (pr-c1 VAPOR near-pure NH3 is
   refused `vapour_root_metastable`, note section 2), the `_check_heads` refusal, TV/PBETA/TBETA refused with the
   note's code. Plus G6 below.
3. Log DECISIONs (each isolated) and findings. A face-test witness at a pr-c1 state (R1), or anything 5.3 leaves open
   that changes what Newton reads, is a STOP with the numbers, not a choice.

Edit only `methods/delegated_face.py` (step 0), `phase/{multiphase,stability,trials,indicators}.py`, the new test
file, the WO2b-1 test file (step 0's test), the log. Any other `src/` edit is a STOP.

## Acceptance (judged on these alone)

- **C0.** Step 0's test as stated.
- **C1.** G4 as section 7 states it, both cases, numbers in the log (beta_V error, |ln f_V - ln f_L| for NH3,
  residual, LIQUID's pure_phase tm, stability claim).
- **C2.** G6: the matrix table's numeric fields of every VERIFIED row byte-identical to base (say how compared);
  `tests/f5`, `tests/f6`, E-F5 and `tests/test_f8_*` pass unchanged; `compiler_sha256` 3b056009 and `registry_sha256`
  90b72525 unmoved unless a `phase/` file is in `COMPILER_MODULES` (then register old -> new and say which).
- **C3.** Battery: copy `~/.cache/line07/f5-wo2b1.sh` to `~/.cache/line07/f5-wo2b2.sh` (GATE tag `f5-wo2b2`, diff base
  6ab05011, src exclusions the files above), run through
  `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh f5-wo2b2 bash ~/.cache/line07/f5-wo2b2.sh` in the
  background, wait for the notice: GATE `matrix=1` standing (33/55, the same 22 misses), all else 0; pytest 0 failed;
  slice 8/8; F0 PASS.
- A miss is a STOP: commit what is complete, log where you stopped, report.

## Report (200 to 300 words)

Commits; C0-C3 with numbers; DECISIONs, findings, STOPs; tokens used.
