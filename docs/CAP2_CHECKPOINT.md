# CAP-PILOT-2 checkpoint (engineer 4, 2026-12-21)

Brief `docs/briefs/CAP-PILOT-2.md` (main repo, B8 (2) amended for A3, df2be9b3), rules `docs/LINE07_RULES.md`, ruling
`docs/derivations/F6GAP-rulings.md` (§2 GAP-1, §9 A1, §10 A2, §11 A3), decisions and STOPs `docs/F6GAP_DECISIONS.md`.

## Closed: STOP F6GAP-S4 (A3), commit 6df291d5
- W5c identity pin (A3.C (1)): `pin PASS: base ba10a9ae95d7, |E| 1, pinned 1 (2 read(s) from 1 caller(s)), unpinned 0,
  vacuous 0, foreign 0; command exit 0`; pinned table = base EXPECTED 80/80 in key order; head differs in exactly
  S11:C-MW (8fb2721b → c9f1d7fa) and S11:GP-M1 (004bdba0 → 39ffb015). Logs `~/.cache/line07/f6gap-e4/`.
- Edits A3.a-A3.e, T10; DECISIONs F6GAP-REPIN-2, F6GAP-PIN-3. `git diff --name-only ca3a6da2 6df291d5`: only the three
  test files and docs (no `src/`, `scripts/`, `benchmarks/`, `evidence/`, `registry/`).
- Acceptance A3.C: `-k "a1_ or a2_ or a3_"` 11 passed; job `f6gap-e4-consumers` at 6df291d5 clean: consumers 88 passed,
  `registry_builtin --check` rc=0 (registry_sha256 b24c6d6b…), surface 2464 passed 28 skipped (540 s), noncanonical
  95 passed, `SUMMARY PASS`; job `f6gap-e4-perf2`: 32 passed, 8 skipped; ruff check and format clean on the 3 files.

## Next: GAP-1 (ruling §2; nothing built yet). Plan, in commit-sized steps
1. **Flash layer** (`phase/fixed_set.py`, `phase/flash.py`). Read already (engineer 4):
   - `flash()` l.171 refuses PBETA on every non-native method. Admit it when `len(components) == 1` and
     `"Tsat" in capabilities.properties` (the legacy adapters list Tsat for iapws95 and coolprop-heos; pr-c1 does not);
     otherwise keep `flash_spec:beta/P`. Normalise β −0.0 to +0.0 (`beta + 0.0`); β not finite or outside [0, 1]
     refused before any provider call (the material layer's `invalid_spec` is §2.3's; the flash layer's form is a
     build choice: log a DECISION).
   - `discover()` l.577: for PBETA return `canonical` of the candidates' VAPOR and LIQUID ids (the PH route's order)
     without the bracket search; FlashError if the pair is not among the candidates.
   - `solve_fixed_set` two-phase branch: a PBETA branch before the TP refusal. Tsat as `lever_rule` reads it
     (`evaluate_state(..., active[0].family, n, domain T low, P, ("Tsat",))`, a str → FlashError verbatim); amounts by
     family (VAPOR β·n, LIQUID n − β·n); rows over (n_c, spec values in spec order): T (+0.0…, P: τ', β: +0.0),
     n_V (β…, β: n, P: +0.0), n_L (1.0 − β…, β: 0.0 − n, P: +0.0); residual 0.0, iterations 0. PH/PS code untouched.
   - `flash()` outlets: E1, evaluate `v` at the whole amount n when the slot's amount is exactly +0.0 (PBETA only);
     the outlet keeps the +0.0 amounts. `stability()` already evaluates at n. Route `"saturation"` by `len(active)`.
2. **Material layer** (`material/model.py`): `_beta_admitted` l.1696 admits the same static rule; `_beta_refusal`
   l.1710 adds §2.3's `invalid_spec` (params point, quantity "beta", value repr) for the delegating route; the
   two-phase evaluation reads the flash; E1, E2 (+0.0 extensive on the empty slot); Tsat domain → `DomainError` with the
   provider message verbatim.
3. `verify/phase_check.py` (§2.4 spec and saturation rows), registry `flash:PBETA` on the two methods,
   `registry_builtin --write`, `coverage_matrix --write`, ADR 0062 D2 / ADR 0065 count errata in the matrix commit;
   tests G1.1-12 against `docs/derivations/scripts/f6gap_reference.json` `gap1` (keys `states`, `trial_states`,
   `refusals`, `tau_tm`). Re-take `F6GAP_MOVED` and `without_perf2` in `tests/test_perf2_reconstruct.py` (A3 §11.2
   item 6) when GAP-1 moves the compiler and registry pins; sweep the provider-naming modules (A3 F9).
4. F2/F5 register entries, B3-B6 end measurement (§4.4), `docs/CAP2_ACCEPTANCE.md`, B7a-B9.

No open STOP. No job running. Venvs: main `.venv` (no xdist) for serial runs, `.venv-testmap` for `-n 8`; pytest under
xdist needs the `--basetemp` parent to exist. Orchestrator: B8 (2) already carries A3 §11.2 item 4's wording (df2be9b3).
