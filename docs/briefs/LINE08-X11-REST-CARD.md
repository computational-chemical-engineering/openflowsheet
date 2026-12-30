# Decision request `ofs-08-x11-rest`, version 2 (acting session OpenFlowsheet-TR09): what earlier plans left for 0.8 and the roadmap never listed

Version 2 of 2026-12-30 replaces the first, which named the X11 items only: hub asked for one search through all registrations.

Several packages of 0.7 wrote "to 0.8" beside parts they did not build. The roadmap's list of 0.8 never took them over, so nobody planned them.
No feature that the roadmap asks of 0.8 needs them. They are:
1. **Property data (X11):** fetching data from web sources; record names for the quantities of X17; fits of other forms, with weights, from records, and of k_ij.
2. **Transport properties (X17):** dense gases and liquid mixtures, liquid diffusivity, Fick matrices, a method for polar gases, derivatives, a batched call.
3. **Adsorption (PrISMa):** dual-site and tabulated isotherms, the adsorption cycle with its two units and its key figures against the published ones, uptake
   kinetics, a sorbent per kg, more flash types with an adsorbed phase.
4. **Document features that are refused today with a clear message (F2, F6):** a method per side of a unit, a method set written as an object, phase
   assertions, port maps, further uses of expressions, equipment with sizing and costing hooks.
5. **Phase equilibrium (F5):** details of a failure in the replay bundle, a check of the outlet state's coverage beforehand, the time of the decanter's solve, the iteration bound of the Rachford-Rice solve.

Two texts that users read promise items of group 1 for 0.8 (a refusal message and the README); they would be corrected.

**Question: may 0.8.0 come out without these items?**
- **A (recommended). Take them out of 0.8.** Groups 1 and 5 go to 0.9; groups 2 to 4 go on a list "later, no line yet" in the roadmap, to be placed when a line is planned.
- **B. Keep group 1 in 0.8.0, and the rest as in A.** The release waits for group 1.
- **C. The user writes which items 0.8.0 must have.**

**Default without an answer:** the release of 0.8.0 is prepared, but not cut.

**Action on signature, A:** "Write in the roadmap that groups 1 and 5 of this card are 0.9 and groups 2, 3 and 4 are later without a line, note it in the registrations and ADRs that say 0.8, and correct the user texts that promise them for 0.8."
**Action, B:** "Build group 1 of this card before 0.8.0; write in the roadmap that group 5 is 0.9 and groups 2, 3 and 4 are later without a line."
**Action, C:** "Do what the user writes on this card."

## Sources and limits of the search (not for the card)

X11-registration 1.1 (d) to (g); X17-registration 1 "To 0.8"; PrISMa-registration 1.1 and the cycle; ADR 0062 and 0065 "Preview into 0.8"; ADR 0064 Notes 4 and 5.
Searched by `grep` for "0.8": all ADRs from 0060, the registrations and designs of the 0.8 packages, the 0.7 state and decisions, the register, `src`, `docs-site`,
README, CHANGELOG, the support envelope. User texts found: `messages/catalogue/records.yaml:412` (with its generated page), `README.md:31`,
`docs-site/guide/interfaces.md:126` (it says that resuming a job is planned for 0.8: now built for runs in time, so REL080 rewrites it in any case).
Not checked one by one in the code: whether a part of groups 4 and 5 was built since (kinetics bodies, of the same preview list, are left out because X13 brought kinetics;
the method per side is still refused, `revision_v2/validate.py:154`). A deferral written without the figure "0.8" is not found by this search.
The new-z edge bracket and K0e, K1 (`docs/LINE07_STATE.md:114`) are solver work of the orchestrator's own and need no card.
