# W3-S1 card text: ADR 0065 Amendment 9 (reactions by reference; the W3 reactor and separator)

Text for one Decision Desk card, filed by the orchestrator through hub. Nothing here is filed yet. Suggested card id:
`ofs-line07-w3-s1`. Sources: ADR 0065 Amendment 9 (Proposed, 2026-12-17, `docs/adr/0065-F6-unit-model-framework.md`),
DECISIONs W3-S1-1 to W3-S1-7 (`docs/W3_DECISIONS.md`), W3 registration §2.1, §2.2 and VCM.A14 as amended.

## Card

**Title.** W3: how the conversion reactor gets its reaction (ADR 0065 Amendment 9)

**Context.** The W3 case (Seider's vinyl-chloride process) needs two new units, a conversion reactor and a component
separator. Building the reactor stopped on three questions: where its stoichiometry comes from, a singular zero-flow
form in its specification, and how a reaction duty computed without formation enthalpies is flagged. The design lane
answered all three in one ADR amendment. The run results and assertions of W3 do not change.

**What the amendment does.**
1. The reactor reads its reaction from the revision's existing reaction sets, named by the instance's `references`.
   The stoichiometry lives in one place, enters the model's structure hash, and the verifier can check the material
   balance against it independently.
2. Two small parameter forms: a component-valued parameter (the reactor's key component) and a per-component
   parameter (the separator's split fractions).
3. The reactor's outlet temperature and the separators' dew and bubble points become specifications, as the heater's
   temperature already is. This removes the singular zero-flow form.
4. The certificate's material balance includes the reaction term (without it no reactor run can ever be verified),
   and checks that no outlet amount is negative.
5. A reactor duty computed without formation enthalpies carries the notice `reaction_heat_datum` in the run's evidence
   report. The certificate is unchanged, as ADR 0067 requires.

**Options.**

- **A (recommended).** Action: "accept ADR 0065 Amendment 9 as proposed on 2026-12-17 (wp/W3): reactions by reference,
  component and per-component parameters, outlet states as specifications, the reaction term in the certificate, the
  reaction-heat notice as evidence". Then W3-WO2a (grammar) and W3-WO3a (dew and bubble points) start at once, W3-WO2c
  (certificate) after WO2a, and the two units (W3-WO2b, WO3b) after X10G-WO3 and X09-WO2 reach `main`.
- **B.** Action: "accept ADR 0065 Amendment 9 with decision 9-1 replaced: the stoichiometry is a per-component unit
  parameter `stoich`, not the revision's reaction sets". Costs one more design round before WO2a: a special rule so the
  structure hash still moves on a coefficient, and a verifier that reads the unit's own parameter.
- **C.** Action: "do not accept Amendment 9 now; the conversion reactor and the component separator stay unbuilt in
  0.7 and the W3 case is recorded `refused` at 0.7.0". W3.1a then has no verified run in 0.7.
- **D.** Action: "accept ADR 0065 Amendment 9 with decision 9-6 replaced: a reaction whose components lack formation
  enthalpies is refused, as v1 does, instead of carrying a notice". The W3 case is then `refused` at both reactors
  until formation data are registered (W3 registration Q3), although its flows and temperatures do not depend on the
  reactor duties.

**Recommendation: A.** It uses fields the revision format already has, keeps one copy of the stoichiometry, makes the
reactor's material balance verifiable from an independent source, and changes no existing result, hash or run.
wp/W3 does not merge before this card is signed.
