# LINE07-X17-spec: transport properties (viscosity, thermal conductivity, diffusivity), specifier pass

Design lane, `specifier`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first; note the
"Fast lane for literature numerics" rule). Write the registration, any ADR amendment text (Status: Proposed), the
reference values and the work-order table only; no production code, no push, no billed call. Budget about 150k
context; at the cap commit what is complete, write where you stopped, end. Report at most 30 lines.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x17`, branch `wp/X17` (base: main, SHA given at
launch). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`.

## Why

Card `ofs-line07-scope` B (the user, 2026-12-17) keeps "X17: viscosity, conductivity, diffusivity · F4 · specifier"
(roadmap `docs/roadmap/roadmap.md:95`) in 0.7.0. ADR 0056 :116: "X17 transport properties | Viscosity, thermal
conductivity, diffusivity, through X01 and X11 | FB-08". ADR 0063 :21: "X17 adds transport items by an additive
version". There is no transport code in the repository; you design X17's scope, semantics and tests.

## Facts (recon `docs/briefs/LINE07-X17-recon.md`, spot-checked by the orchestrator)

- F4 vocabulary `src/openflowsheet/methods/vocabulary.py` (`VERSION = "vocab-v1"` :19; `Item` :31; kinds :38-48;
  items h, s, g, v, Z, cp, lnphi, Psat, Tsat, h_ig, s_ig). Quantity kinds per basis: ADR 0062 D1 table
  (`docs/adr/0062-F2-material-model.md:37-58`); no transport kind exists. `methods/phase_model.py:76`
  `PhaseModelValues`, `:107` `evaluate(phase, temperature, pressure, n)`; `methods/delegated_face.py:163`; registry
  property_method `registry/__init__.py:635, :674`, `registry/capability.py:71`. `docs/F4_DECISIONS.md:48` (F4-WO2-5):
  an item routed to an add-on source refuses `construct_unavailable(property_source:<id>, X17)` today.
- Records carry critical temperature, pressure, acentric factor (`records/legacy_profiles.yaml:50-52`,
  `benchmarks/m01/components.yaml`, `benchmarks/l01/components.yaml`); no critical volume, dipole moment or
  Lennard-Jones parameters.
- Consumers: none reads a transport property; `adapters/pymrm/child.py:857-870` Ergun pressure drop takes no viscosity;
  `pressure_drop` in `verify/thermal.py:414`, `application/v2_compiled_run.py:1166`, `application/model_builders.py:301`.
- Oracles in main's venv: CoolProp 8.0.0 (viscosity and conductivity for its pure fluids and some mixtures; check
  diffusivity). `thermo`, `chemicals`, `fluids` are **not** installed. Literature examples with published worked
  numbers (e.g. Poling, Prausnitz and O'Connell, *The Properties of Gases and Liquids*, 5th ed., the chapters on
  viscosity, conductivity and diffusion) are admissible under the fast-lane rule, cited to page and example number.
- Output surface: stream table (`application/stream_table_format.py`, `application/cli_streams.py`,
  `schemas/stream-table.schema.json`), `inspect` and MCP (`application/bindings/mcp.py`, `application/operations.py`).
- The user (2026-12-17, chat): OpenFlowsheet must not be computationally wasteful; a batched property interface and
  compiled kernels are planned for 0.8 (LINE07_DECISIONS, entries of 2026-12-17). New methods should not preclude
  batched evaluation (a per-state-independent formulation).

## Deliverable

`docs/derivations/X17-registration.md` plus `benchmarks/x17/reference.json` and its generator with `--check`, in the
style of `docs/derivations/X09-registration.md` (on wp/X09; read it with `git show wp/X09:<path>`). Decide and register,
each with its argument:

1. **Scope for 0.7.0**: which properties (dynamic viscosity, thermal conductivity, and which diffusivity: binary gas,
   binary liquid at infinite dilution, Maxwell-Stefan or Fick), which phases (gas, liquid), which correlations or
   sources (CoolProp for its fluids; a named corresponding-states or kinetic-theory method for others, e.g. Chung et
   al., Lucas, Wilke mixing, Chapman-Enskog with Fuller, Wilke-Chang), and what is refused with which typed reason.
   Keep it to the smallest coherent set that a 0.7 user can use; name what goes to 0.8.
2. **Semantics**: quantity kinds and units (ADR 0062 D1 extension), the vocabulary version (vocab-v2 additive, ADR 0063
   D-section), whether transport items are phase properties of a method or a separate add-on property source, how a
   method declares support, and how a missing record parameter is refused.
3. **Records**: which new record fields (critical volume, dipole moment, association) and their provenance class; the
   relation to X11 (data fetchers) and X01.
4. **Exposure**: stream table and `inspect`, the schema change, and the MCP tool surface.
5. **References and tolerances**: per registered state, the independent reference (CoolProp at the state, or the
   literature example's printed value) and a tolerance that reflects the correlation's stated accuracy against
   **its own** published example (method-faithfulness) separately from its accuracy against experiment (validation,
   reported, not gated).
6. Any ADR amendment text (0062, 0063), Status: Proposed, for a card.

Work-order table: files, assertions, acceptance numbers, lane. Register entries from R-1100 (wp/X09 proposed
R-1092..R-1095, wp/X10G R-1096..R-1099).

## Acceptance (the orchestrator judges on these)

The registration committed on wp/X17 with numbered assertions; every assertion with an independent reference
(CoolProp, a cited literature example, or an analytic limit) and a tolerance argued from the source; the generator's
`--check` passes; items 1-6 decided with arguments; a work-order table with acceptance numbers; register entries.

## Report (at most 30 lines)

Head SHA, files, the 0.7 scope in three lines, what goes to 0.8, assertions count, oracles and literature cited,
ADR amendments proposed, work orders, open questions with defaults.
