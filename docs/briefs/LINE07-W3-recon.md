# LINE07-W3-recon: location table for the Seider VCM registration and the row-5 panel

Read-only, `recon`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Do not edit or commit
anything. Report at most 60 lines: a table of findings with `file:line` anchors, each a fact, no judgement.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08` (branch `wp/X08`, head 158c1dc6: main plus the
whole 0.7 F4/F5/F6/X08 work). Read there, not on main.

## Why

Step 3 of the 0.7 line is Seider's vinyl chloride (VCM) process `VERIFIED` against Table 2.7 (Seider et al., Product
and Process Design Principles, 4th ed., 2017, p. 43, Figure 2.17): ethylene + Cl2 -> 1,2-dichloroethane (EDC, 100 %
conversion, 90 C, 1.5 atm); EDC pyrolysis -> vinyl chloride + HCl (60 % conversion, 500 C, 26 atm); quench/cool;
two towers with perfect splits (HCl overhead at 12 atm, VCM overhead at 4.8 atm), bubble/dew temperatures; EDC
bottoms recycled to the pyrolysis feed (16 streams). Beside it, a row-5 panel: one hard recycle case and one
phase-boundary case. A `specifier` will register both; your table is its digest.

## Questions (answer each with anchors; "none found" is an answer, with what you searched)

1. **Components.** For ethylene, chlorine, 1,2-dichloroethane, vinyl chloride, hydrogen chloride: which property
   methods or data files carry each (search `src/openflowsheet/_data`, `methods/`, `thermo/`, `material/`,
   `benchmarks/**`, CoolProp fluid names used anywhere), and which constants exist per component (Tc, Pc, omega,
   vapour-pressure coefficients, ideal-gas cp, formation enthalpy, molar mass). List every registered method id
   (wilson-ig-v2, pr-c1, cubic.pr-v1, ...) with its component set and declared T, P domain.
2. **Units.** Every `std.*` unit (`src/openflowsheet/std/`) with its ports, specifications and bases (one line each).
   Any reactor on the v2 route or the legacy route (stoichiometric/conversion/equilibrium; search `reactor`,
   `conversion`, `stoich`, `extent`). Any component splitter or "separator" with given split fractions. What X10's
   "basis-independent conversion reactor" is and whether any of it exists (roadmap "X10 gaps", `docs/LINE07_*`).
3. **Recycle.** How a recycle loop is solved on the v2 compiled public route (EO solve, ADR/decision "D-S2", tear
   streams); any test or benchmark that runs a recycle through the public route today (anchors); slice note Q7 in
   `docs/derivations/LINE07-slice.md` §10.
4. **Bubble/dew specifications.** Which units accept a vapour-fraction specification (PBETA, TBETA, beta = 0 or 1)
   on the public route, and at which component count C.
5. **Existing cases.** Any VCM, EDC or chlorination case anywhere (`benchmarks/`, `tests/`, `docs/`); registered
   recycle benchmarks (e.g. `benchmarks/rrc`, `m0*`); the W27 / OpenIDAES-450 census files and whether they rank
   hard-recycle or phase-boundary cases (paths only).
6. **Templates.** Section headings of `docs/derivations/X08-decanter-registration.md` and its §12 WO table layout;
   the reference script pattern `docs/derivations/scripts/x08_reference.py` (`--check`); where a benchmark case's
   flowsheet file lives (e.g. `benchmarks/x08/`).
