# LINE07-PrISMa-spec: adsorption isotherms as an equilibrium phase (PrISMa), specifier pass

Design lane, `specifier`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first; note the
"Fast lane for literature numerics" rule and the user's wall-clock concern). Write the registration, any ADR amendment
text (Status: Proposed), the reference values and the work-order table only; no production code, no push, no billed
call. You may download the open Zenodo deposit and the open SI (section "Sources" of the scoping digest) into your
scratchpad to read numbers; commit to the repository only a small extract (the rows the registered cases need, with
the source file's SHA-256), never the 180 MB archive. Budget about 150k context; at the cap commit what is complete,
write where you stopped, end. Report at most 30 lines.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/prisma`, branch `wp/PRISMA` (base: main ba4a7ed5). Run
with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. Commit named paths only,
trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.

## Why

Card `ofs-line07-scope` B (the user, 2026-12-17) keeps "PrISMa: adsorption isotherms as an equilibrium phase · F5 ·
specifier" (`docs/roadmap/roadmap.md:97`) in 0.7.0. Read `docs/briefs/PrISMa-scoping.md` (the paper, its SI and the
Zenodo deposit digested 2026-10-27; §1 process model, §5 data, §8 a minimal faithful reproduction). You decide
PrISMa's 0.7 scope, semantics and tests.

## Facts (recon `docs/briefs/LINE07-PrISMa-recon.md`, spot-checked by the orchestrator)

- The design is settled at the level of the phase: foundation ruling Q8.R7 (`docs/roadmap/foundation-rulings.md:1144-1149`,
  N5 :1363): equilibrium as `SOLID.<isotherm model>` candidate with the isotherm as phase model and the sorbent a
  component **confined** to it; activity is no stability decision (active iff the sorbent's feed amount is nonzero, no
  trial, no tm); kinetics (LDF rate rows on a `solid` substream) is the other role, not asked for here.
  ADR 0062:183 (`SOLID(model=langmuir-co2)`), ADR 0064 D6 :81 (confined phases), ADR 0063:223 ("Unblocks ... PrISMa's
  equilibrium part (with F5)"), ADR 0061:10 ("an isotherm's parameters are an ordinary parameter_set; no new record
  type"), ADR 0056:39, :48.
- **Already in code:** the flash's adsorbed slot (`src/openflowsheet/phase/multiphase.py:22-26`, `_adsorbed_start`;
  `phase/labels.py:25-31, :85 adsorbed(model), :98`; `verify/phase_check.py:80`). **Not in code:** any isotherm phase
  model (`methods/phase_model.py:91` `PhaseModelEvaluator`, `:76` `PhaseModelValues`), any sorbent component record,
  IAST, Clausius-Clapeyron reconstruction, any cyclic or cyclic-steady-state construct (ADR 0066 :129 covers event
  sequences only; R-001 steady state).
- Units on main: `std.flash` (`std/flash.py:58`), `std.compressor` (`std/machines.py:81`), `std.heater`
  (`std/heater.py:57`), decanter, mixer, splitter, valve; no component separator on main (wp/X10G registers X10 gaps).
- Records: rights register `src/openflowsheet/records/rights-register.json` (ADR 0061 D11 :322); no CC-BY entry yet;
  parameter_set D5 :170.
- Venv: scipy 1.15.3; no `pyiast`, no `pygaps`.
- PrISMa's own model (scoping §1, §8): isotherms are tabulated GCMC points at 298.15 K, other temperatures by
  Clausius-Clapeyron with the loading-dependent heat of adsorption, binary CO2/N2 by IAST; the cycle model is an
  ideal equilibrium-stage model (adsorption to breakthrough, heating in 10 sub-steps, cooling and pressurisation in
  10 sub-steps), algebraic balances per sub-step. Cheapest target: Cement UK TSA-dry for 3-5 materials (13X, MgMOF74,
  CALF20), KPIs purity, recovery, working capacity, spec_heat (reference numbers in scoping §5; units of the CSV
  inferred, not documented).
- Neighbouring registrations for style: `git show wp/X17:docs/derivations/X17-registration.md`,
  `git show wp/X11:docs/derivations/X11-registration.md`.

## Deliverable

`docs/derivations/PrISMa-registration.md` plus `benchmarks/prisma/reference.json` and its generator with `--check`.
Decide and register, each with its argument:

1. **Scope for 0.7.0**, the smallest coherent set a 0.7 user can use, honest to the roadmap line ("adsorption
   isotherms as an equilibrium phase"). Candidates: (a) the isotherm phase model(s) behind `SOLID(model=<id>)`: which
   forms (single- and dual-site Langmuir with temperature dependence; PrISMa's tabulated points with
   Clausius-Clapeyron, if a smooth, derivative-consistent interpolation can be specified) and which mixture rule
   (extended Langmuir; IAST); (b) a flash of gas plus sorbent that returns the adsorbed amounts, verified against an
   analytic case; (c) a PrISMa reproduction: one TSA-dry step (adsorption equilibrium at feed) or the whole
   equilibrium cycle for one or more materials against the Zenodo KPIs. Decide what is in 0.7, what goes to 0.8
   (cycle driver, wet case, kinetics, TVSA, TEA), and what is refused with which typed reason. If the full cycle
   needs a construct the steady-state core lacks, say so and say whether a steady-state representation (for example
   a chain of flashes per sub-step with the sorbent inventory carried as a stream) is faithful to PrISMa's model.
2. **Semantics**: the isotherm's quantities and units (loading per sorbent mass vs per mole of the confined component;
   how the sorbent's amount is stated in a stream), the chemical potential of the adsorbed phase that the flash's
   equality condition needs (an isotherm gives loading from fugacity; the phase model must give what
   `PhaseModelValues` carries), the reference state, enthalpy of the adsorbed phase (isosteric heat) for an energy
   balance, and the validity range and its refusal.
3. **Records and rights**: isotherm parameters as `parameter_set` (ADR 0061:10), the sorbent as a component record
   (molar mass convention for a framework), the Zenodo deposit's CC-BY-4.0 row in the rights register, attribution.
4. **References and tolerances**: per registered case an independent reference: analytic limits (Henry regime,
   saturation, single-site Langmuir binary where IAST equals extended Langmuir in closed form when saturation
   capacities are equal), a cited worked example, or PrISMa's Zenodo KPI with the tolerance argued from what differs
   (their solver, rounding, inferred units: reported, not gated, where the model is not reproduced exactly).
5. Any ADR amendment text (0062, 0063, 0064 most likely), Status: Proposed, for one card.

Work-order table: files, assertions, acceptance numbers, lane (Sonnet where mechanical). Register entries from
**R-1111** (proposed on branches: X09 R-1092..R-1095, X10G R-1096..R-1099, X17 R-1100..R-1104, X11 R-1105..R-1110).
Log choices as DECISION PRISMA-S-<n> in a new `docs/PRISMA_DECISIONS.md`.

## Acceptance (the orchestrator judges on these)

The registration committed on wp/PRISMA with numbered assertions; every assertion with an independent reference and a
tolerance argued from the source; the generator's `--check` passes; items 1-5 decided with arguments (including the
cycle question in item 1); a work-order table with acceptance numbers; register entries; the committed data extract
with its source SHA-256 and licence.

## Report (at most 30 lines)

Head SHA, files, the 0.7 scope in three lines, what goes to 0.8, assertions count, references cited, ADR amendments
proposed, work orders, open questions with defaults.
