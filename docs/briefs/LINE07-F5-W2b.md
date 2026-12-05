# LINE07-F5-W2b (W2): TV, PBETA, TBETA; binary PH at π = C + 1; the sweep; near-pure (solver half)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context** (W2 agents ran 146-265k): at the cap commit what is complete, write in
`docs/F5_DECISIONS.md` where you stopped, end. No push. Report 200 to 300 words. Read narrowly (`grep -n`, `sed -n`);
do not read whole large files (`phase/multiphase.py` is 1014 lines: read by function).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head de5a01f4, not pushed).
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. No other agent runs.

## What is binding (read these sections only)

- ADR 0064 (`docs/adr/0064*.md`) lines 16-45: "Equilibrium at a fixed set, every spec" (unknowns: T free for PH, PS,
  PBETA; P free for TV, TBETA; residual V − ṁv̂ for TV and n_{p,tot} − β n_tot for the β specs, scaled per ADR 0063 D6;
  the β = 0 incipient phase as unknowns ln W_i with ln W_i + ln φ_i(W) − d_i = 0 and Σ W_i = 1; π = C + 1 stays
  regular). E-F5-10 (line 132).
- `docs/derivations/X08-decanter-registration.md` §6 X08.A10 to A13 (`grep -n 'X08.A1[0-3]'`), §3 registered states,
  §5 tolerances. Reference values: `benchmarks/x08/reference.json` keys `MG_PBETA`, `MG_TBETA`, `MG_TV`, `MG_VLLE`,
  `MG_NEARPURE`, and the sweep block (about line 264).
- `docs/roadmap/foundation-rulings.md` Q1.A3 (line 171), Q1.A4 (line 174), Q1.A7 (line 185).

## Facts

- At de5a01f4: battery 3954 passed, 28 skipped, 1 xfailed (F5-W2a4-1, strict), 0 failed
  (`~/.cache/line07/x08-w2a5.log`); slice_e2e 8/8; F0 PASS; registry, records index, coverage matrix, ruff clean.
- `phase/multiphase.py`: `flash_face(face, z, form: "TP"|"PH"|"PS", pressure, value, molar_masses, ...)` (line 805);
  `_bracketed` (845) is the PH/PS route (T bracket over a set change); `_newton` (369) `free_t = form != "TP"`;
  `solve_set` (276); `implicit_rows` (534) for the native `flash()` route. `phase/types.py:34` `SPECS` holds TP, PH,
  PS only and says TV, PBETA, TBETA are the widening.
- `tests/f5/x08_methods.py`: `mg()` (line 337) is the Margules system (ideal gas + synthetic Antoine, `split`);
  `MG_M` its molar masses. `tests/f5/test_flash_cgt1.py` `_mg_vlle` (line 68) already runs both MG-VLLE PH points
  (X08.A3): A11 builds on those two states.
- X08.A10's mutation (no Poynting term: PBETA's T = 347.66421698080627 K) needs the MG liquid's Poynting term to be
  switchable in the test method; check how `ActivityMethod` builds ln φ of the liquid before designing the switch.
- Open records (do not reopen): F5-W2a3 R1/R2 (settle), F5-W2a4-1, F5-W2a5-5, F5-W2a5-1..6.

## Task (one commit each, `F5-W2b: ...`, DECISIONs F5-W2b-n in `docs/F5_DECISIONS.md`)

1. TV, PBETA(<phase>), TBETA(<phase>) on the native face flash per ADR 0064 lines 26-37, including the β = 0
   incipient-phase form (and β = 1 by the same construction on the other phase). How `flash_face` takes the second
   spec value and the free P (signature, `form` literal) is yours: take the reading that changes no existing byte,
   log it as a DECISION. The TP, PH, PS paths stay operation for operation the same.
2. `SPECS` and `spec_form` in `phase/types.py` gain the three pairs only if no served digest moves; if one moves,
   register it (the `without_<pkg>` pattern in `tests/test_t08_w2_surface_digest.py`) or leave `SPECS` and record why.
   `implicit_rows` and the `flash()`/`MaterialModel` route for the new forms: give an explicit refusal
   `construct_unavailable(implicit_rows:<form>, F5-W2c)` unless wiring is free.
3. Tests: X08.A10 (PBETA, TBETA, TV on MG, the numbers and the Poynting mutation); X08.A11 (Q1.A3 on A3's two points:
   T equal within 1e-9 K, β_V differ by 0.22607 (> 1e-3), Σ_p ṁ_p ĥ_p = ṁĥ within 1e-11 relative); X08.A12 (Q1.A4:
   200 PH points linear in ĥ, monotone within 1e-9 K, a plateau of ≥ 2 equal T, one step > 1 K; warm-continue along
   the path if a cold start fails, and say which); X08.A13 solver half (MG-NP: T, β_V, x_A, y_A within 1e-8 relative
   of `MG_NEARPURE`). Mark these with the assertion id in the test name.

**Not this work order** (F5-W2c and later): X08.A13's verifier half (Q1.A7, `temperature_degenerate`, the
independent PH split), `phase_check` at FLUID, per-slot output names, `implicit_rows` for confined slots, X08.A14 and
A15 (Q8: solid and sorbent chains). If a test needs one of these, record the gap as a finding, not a workaround.

## Acceptance (judged on these alone)

- C1: X08.A10, A11, A12 and A13's solver half pass as stated with their numbers, or a recorded finding (X08 §8) for
  the part that cannot run.
- C2: `tests/f4 tests/f5 tests/f6 tests/test_f1_*.py tests/test_f3_*.py tests/test_f8_*.py`, the surface suites
  (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`) pass (the one strict xfail stays);
  `python scripts/slice_e2e.py` SUMMARY PASS 8/8; `scripts/registry_builtin.py`, `coverage_matrix.py`,
  `records_legacy_index.py --check` clean; F0 `scripts/corpus_identity.py --check` PASS; ruff check and format clean.
  Run the battery once, at the end, through `.claude/skills/line07/run.sh x08-w2b <cmd>`.
- C3: the five X08 fixtures' flash results (MG-LL, MG-VLLE third and two-thirds, PR-LL, PR-VLLE, forward and
  reversed, `repr(FaceFlash)`) byte-identical at de5a01f4 and after (as F5-W2a5-2 did; state the sha256);
  `git diff de5a01f4 -- src/openflowsheet/verify/` empty; no served digest moves unless registered (a moved
  `compiler_sha256` is expected and stated).

## Report (200 to 300 words)

Commits; C1 with the numbers (worst relative error per assertion, the sweep's plateau count and largest step, the
mutation's T); C2 battery counts; C3's check; findings. Next work order (not yours): F5-W2c.
