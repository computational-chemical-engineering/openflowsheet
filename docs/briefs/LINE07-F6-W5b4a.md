# LINE07-F6-W5b4a (W2): `std.flash` with routed outlets at C > 1 through the route; F6S.A6, FLS-1, E-F6-9

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context**: at the cap commit what is complete, write in `docs/F6_DECISIONS.md` where you stopped,
end. Items are ordered by priority; drop from the end, never from the acceptance runs. No push. Report 200 to 300
words. Read narrowly (`grep -n`, `sed -n`); read by function. Do not read whole test files; read the one you copy.

W5b-4 is split (DECISION LINE07-W5b4-split): **this order builds `std.flash` and runs it through `run_v2_compiled`
at C = 3**; the next order (W5b-4b, not yours) builds CERT-2 (the verifier's routing, ruling LINE07-F6-cert R3, R6,
R7, R8, R10; gates CR-1 to CR-8) and E-F6-10 (e). **Do not edit `verify/`.** For each case, state the certificate's
grade; a case that is not `VERIFIED` only because the verifier does not yet handle routed rows or `phase_routing`
(or raises on them) is kept as a strict xfail naming `CERT-2 (F6-W5b4b)`, with the failing check ids in the reason.
Known and not yours: F6-W5b2b-F1 (βP point; the flash has no quality specification, sheet §4.7), F6-W5b2b-F2 (route
refuses `{derived}` targets), F6-W5b3-F1 (route has no text parameter), F6-W5b1b-F1/-W5b2b-F3 (one-ulp label),
F6-CERT1-F2, F6-W5b2b-F4 (verifier refuses a one-component support; pure B at C = 3 may hit it: if a case grades
UNVERIFIED by it alone, strict xfail on F6-W5b2b-F4 and say so), ESCALATION F6-W4b3c-Q1 (warm start from a dormant
root; Q1.A9 (c) is W5b-5's).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head 2588d76a). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. No other agent runs. Edits: new
`std/flash.py`; `std/__init__.py`; `registry/builtin/std.json` (+ the registry/matrix/pinned sets a descriptor moves);
`application/v2_compiled_run.py`: the C > 1 refusal of routed outlets (`:282`, DECISION F8-SL18e-7; lift it for
routed outlets whose per-phase amounts the point serves, keep it for the rest), `_builder` (`:244`) if needed,
`_start` (`:806`); `scripts/zero_flow_coverage.py` (`SHEET_4_10`, `:56`); tests under `tests/f6/`. `units_v2/` only
if routing a `std.*` unit at C > 1 cannot work without it: then log the DECISION, register any `compiler_sha256` move
in the same commit. `phase/`, `material/`, `methods/`, `models/`, `verify/` read only. Legacy rows the flash restates:
`models/syn001/ph_flash.py` (`PHF-*`), `models/thermal/flash.py` (`TF-*`).

## What is binding (read these lines only)

- `docs/derivations/F6-std-seed.md` §4.7 (166-190: ports, point `drum`, rows FLS-energy, FLS-n, FLS-h, FLS-P,
  FLS-Pin, specifications, forms, reactivation, F6S.A6), §3 (54-97), §4.10 (231-244, the flash row).
- ADR 0065 D9 (272-288, routing), D8 (258-271), D16 (386-418).
- The route's routed-outlet machinery: `application/v2_compiled_run.py` module docstring "Routed outlets" (53-62),
  `phase_routing` / `open_routing` / `_routed` (around 600-735); `units_v2/routing.py` (`route`, `port_amounts`);
  `units_v2/compile.py` `RoutedPoint`. Patterns: `tests/f6/probe_routed_units.py` (`ProbeDrum`, `Drum`),
  `tests/f6/test_routed_compiled.py`, `tests/f6/test_route_c3.py` (`revision`, `feed1`, `vlv2`, `sheet_route`,
  `_run`, `_outlet`), `std/heater.py` (T specification by the X-form row, C3/C5), `std/mixer.py` (many inlets,
  `MIX-Pin`), `tests/f6/test_std_heater_modes.py`.
- Expectations: `docs/derivations/scripts/f6_std_seed_reference.json` keys `cases.FLS-B25`, `FLS-B50`, `FLS-B75`
  (`T`, `beta`, `h`), `cases.HTR-T` (`Q`, `T_spec`, `beta`, `h_out`, `nV`), `cases.FEED-1` (50-digit strings; read
  with `Decimal` as `tests/f6/test_std_turbine.py:86 _ref`). Tolerance classes as the sheet's §2/§3 (R, P, S, B).
- Handoffs: `docs/F6_DECISIONS.md` `## F6-W5b1c`, `## F6-W5b2b`, `## F6-W5b3` (how a case runs through the route vs
  is hand-assembled; the re-pin pattern).

## Defaults (record each as DECISION F6-W5b4a-n)

- (i) Routing ports `vapor`, `liquid` as sheet §4.7; the manifest's `phase_routing` per D9; outlets `phase_outlet`.
- (ii) Duty is the default specification (`{energy: …}` as the heater); T on a routed outlet is the drum's T by the
  X-form row (C3), as the heater's T mode.
- (iii) Dormant drum: every form selected; with a T specification the X-form row is the row C5 swaps for ĥ_D's label.

## Task (one commit each, `F6-W5b4a: ...`)

1. `std.flash` in `std/flash.py`, registered; re-pin in the same commit.
2. The route: routed outlets at C > 1 for `std.flash`; `_start` for the flash (ĥ_D seed per §4.7's reactivation).
3. FLS-B25/B50/B75 and the T-specification refusal (C1); the slot-ordinal mutation.
4. FLS-1 both specifications (C2); the subcooled drum (C3); the dormant drum (C4).
5. `SHEET_4_10` flash row; E-F6-9 counts (C5).

## Acceptance (judged on these alone; for each case say whether it ran through `run_v2_compiled` or was
hand-assembled, and its certificate grade)

- C1 (F6S.A6, through `run_v2_compiled`, sheet method C = 3): pure B (0, 1, 0) mol/s at P_r, ĥ_D = −163 149.999 999
  999 97, −88 149.999 999 999 97, −13 149.999 999 999 977 J/kg: T = 360 K, β = 0.25, 0.5, 0.75 within the P class,
  `vapor` carries only the VAPOR phase and `liquid` only the LIQUID phase, port amounts of B = β and 1 − β mol/s.
  A T specification on that drum is refused `specification_degenerate(<spec>)`. Mutation: routing by slot ordinal
  instead of D9 sends B75's vapour to `liquid` and the test fails, named.
- C2 (FLS-1, route): FEED-1 inlet, Q_spec = HTR-T's `Q`: T = 350 K, β and vapour amounts as `cases.HTR-T` (`beta`,
  `nV`) within P/S; with T_spec = 350 K: Q = 23 237.850 393 069 45 W within S. Both ports routed as D9.
- C3 (subcooled drum, route): FEED-1, Q = 0: the `vapor` port dormant (`flash-outlet-vapor` selected) with ĥ bitwise
  ĥ_1; ĥ_liquid within 1e-14 relative of ĥ_D.
- C4 (dormant drum): every inlet dormant: every form selected, Q = 0 under the duty specification, ĥ_D's label row
  holds; drum point evaluation counter 0 through the solve. Same with a T specification (C5 swap).
- C5 (E-F6-9): §4.10's flash row reproduced by `scripts/zero_flow_coverage.py`, counts per specification set,
  0 failures; a mutation (`FLS-energy` not swapped at dormancy) names its failure.
- C6: every case's certificate grade stated; strict xfails as the opening paragraph says, each naming the check ids.
- C7: `compiler_sha256` before/after (23da8a52 at base; a move registered); registry and served digests stated, moves
  registered (`tests/test_t08_w2_surface_digest.py` `without_<pkg>` pattern); `git diff 2588d76a --
  src/openflowsheet/{phase,models,material,methods,verify}/` empty; F0 must not move; FB-04 through the route bitwise
  as at base (x, residual, Jacobian), the turbine's certificate unchanged but `model_version` if `std/__init__.py`
  moves it.
- C8: `ruff check .`, `ruff format --check .`, `python scripts/coverage_matrix.py --check`,
  `python scripts/registry_builtin.py --check`, `pytest -q tests/f6` clean first; then the battery once through
  `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-w5b4a <cmd>` (copy
  `~/.cache/line07/x08-w5b3.sh` to `~/.cache/line07/x08-w5b4a.sh`, set the GATE tag and the diff base to 2588d76a;
  read run.sh's usage line). Start it in the background, **wait for its notice and report the GATE line, the pytest
  counts and the slice SUMMARY**.

## Report (200 to 300 words)

Commits; C1 to C7 with the numbers; C8's GATE line and counts; DECISIONs and findings; tokens used. Next work order
(not yours): F6-W5b4b (CERT-2 CR-1 to CR-8 on `std.flash`, E-F6-10 (e)).
