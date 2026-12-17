# LINE07-X17-recon: location table for the X17 specifier brief (read-only)

Role: `recon`. Read-only: no edits, no commits, no builds, no test runs. **Do not spawn sub-agents yourself.** Budget
about 80k context. Read narrowly (`grep -n`, `sed -n` ranges); never read `docs/LINE07_DECISIONS.md`,
`docs/F4_DECISIONS.md` or `docs/decision-register.md` whole: grep them. Repository `/home/eajfpeters/Code/OpenFlowsheet`,
branch main.

## Why

"X17: viscosity, conductivity, diffusivity · F4 · specifier" (roadmap `docs/roadmap/roadmap.md` "### 0.7") is next for
a `specifier` pass (card `ofs-line07-scope` B). Transport properties are new to the property layer, which so far
serves thermodynamic (equilibrium) properties. The specifier needs a digest.

## Question

Locate and quote (file:line, one-line quote or number each):

1. X17's origin and any prior text: ADR 0056 (`docs/adr/0056-capability-extension-plan.md`), ADR 0057, roadmap,
   `docs/USER_FEEDBACK.md`, design notes (grep "X17", "viscosity", "thermal conductivity", "diffusivity",
   "transport propert").
2. The F4 property-method interface (ADR 0063 `docs/adr/0063-F4-property-methods.md`: grep its D-sections for
   property kinds, "kind", "quantity", "evaluate", "PhaseModelValues"): how a method declares which properties it
   serves, and where a new property kind would be added (the quantity-kind vocabulary of F2, ADR 0062; the
   registry's property_method table; `methods/phase_model.py` `evaluate` return type).
3. Existing transport-property code anywhere: CoolProp or IAPWS transport calls, any correlation (Chung, Lucas,
   Wilke, Chapman-Enskog, Fuller, Wilke-Chang), any record field for critical volume, dipole moment, Lennard-Jones
   parameters, acentric factor (the records schema and `benchmarks/*/components.yaml`).
4. Consumers: which units or studies would read a transport property (pressure drop, heat exchanger, the pymrm
   reactor adapter `adapters/pymrm/`, `studies/`), and whether any consumer today hard-codes one.
5. Oracles available in main's venv for transport properties (CoolProp version and its transport support for the
   registry's fluids; `thermo` or `chemicals` installed or not: check `.venv/lib/*/site-packages` names only).
6. The output surface: how a served property reaches the user (stream table, `inspect`, MCP tool schemas), so a new
   kind's exposure can be named.

## Output

A numbered list matching the questions with anchors, then at most 8 lines on what X17's smallest coherent scope could
be from what exists. 300 words at most plus anchors.
