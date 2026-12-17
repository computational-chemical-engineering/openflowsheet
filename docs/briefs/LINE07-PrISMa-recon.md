# LINE07-PrISMa-recon: location table for the PrISMa specifier brief (read-only)

Role: `recon`. Read-only: no edits, no commits, no builds, no test runs, no network. **Do not spawn sub-agents
yourself.** Budget about 80k context. Read narrowly (`grep -n`, `sed -n` ranges); never read `docs/LINE07_DECISIONS.md`,
`docs/F5_DECISIONS.md`, `docs/F6_DECISIONS.md` or `docs/decision-register.md` whole: grep them. Repository
`/home/eajfpeters/Code/OpenFlowsheet`, branch main. Rules: `docs/LINE07_RULES.md`.

## Why

"PrISMa: adsorption isotherms as an equilibrium phase · F5 · specifier" (`docs/roadmap/roadmap.md:97`, 0.7; card
`ofs-line07-scope` B) is next for a `specifier` pass. The scoping digest `docs/briefs/PrISMa-scoping.md` (2026-10-27)
covers the paper (Charalambous et al., Nature 632, 2024): §1 process model, §5 Zenodo data (CC-BY-4.0), §8 a minimal
faithful reproduction (isotherm reconstruction by Clausius-Clapeyron from 298.15 K GCMC points plus IAST; equilibrium
cycle steps as flashes on a sorbent phase; cheapest target: Cement UK TSA-dry for 3-5 materials). ADR 0056 :39, :48
place PrISMa "on X01's isotherm models". The specifier needs a digest of what exists in the code.

## Question

Locate and quote (file:line, one-line quote or number each):

1. PrISMa's prior text: ADR 0056 :39, :48 and any other mention of "PrISMa", "isotherm", "adsorb", "sorbent", "IAST",
   "Langmuir" in `docs/adr/`, `docs/derivations/`, `docs/roadmap/`, `docs/USER_FEEDBACK.md` (grep; list hits with one
   line each, at most 20).
2. Isotherm or adsorption code in `src/` (grep the same words): any isotherm model, any X01 isotherm method, any
   sorbent component type. If none, say so.
3. The F5 phase framework a new equilibrium phase plugs into: ADR 0064 (`docs/adr/0064-*.md`) sections on phase
   kinds, phase attempts and the equilibrium contract (grep `^#`, "phase kind", "aggregation", "SOLID", "phase
   model"); in code the phase-kind enum and where a phase model is declared (`src/openflowsheet/phase/`,
   `methods/phase_model.py`, `methods/vocabulary.py`). Is there a solid or adsorbed phase kind; how a non-fluid phase
   (no volume from an EOS) would be represented.
4. The F2 material model (ADR 0062): how a non-volatile, non-flowing component (a sorbent) or a held-up phase could be
   expressed (grep "holdup", "inventory", "solid", "fixed bed", "batch"); and whether steady-state only (R-001)
   blocks a cyclic process (look for a cyclic-steady-state or "sequence of states" construct, ADR 0066 run kinds).
5. Units PrISMa's cheapest target uses: flash (`std.*` names), compressor or polytropic work, heater/cooler,
   component separator; file and the unit names.
6. Records and rights: how a CC-BY-4.0 dataset would be registered (ADR 0061 D11 rights register,
   `records/rights-register.json` entries with CC-BY), whether tabular per-material data (not per-component) has a
   record type (ADR 0061 D1 record types; `parameter_set` D5).
7. Oracles in main's venv for IAST or isotherms (`.venv/lib/*/site-packages` names only: `pyiast`, `pygaps`,
   `scipy` version).

## Output

A numbered list matching the questions with anchors, then at most 8 lines on what PrISMa's smallest coherent 0.7
scope could be from what exists (and what would have to be built first). 300 words at most plus anchors.
