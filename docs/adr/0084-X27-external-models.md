# ADR 0084: X27, detailed external models as units of a steady version 2 flowsheet

**Status:** Proposed, 2027-01-01 (design lane, `architect`, X27-DESIGN). Nothing is built on it before the derivation check DC1 of the note and the user's card.
**Design:** `docs/design/X27-external-models.md` ("the note"): the contract, the rows, the gates G1 to G15, the work orders, the measurements and the open questions U1 to U5.
**Amends, on acceptance:** ADR 0065 D1 (`ContributionV2.block_inputs`, `RowSpecV2.tolerance`), D2 (`multiplicity: "optional"`), D7 (a trigger that names several ports) and D14 (`external_process` is the class of this ADR;
it no longer points to ADR 0034 D6). Later, by its own amendment: ADR 0071 D1. **Does not change:** ADR 0034 and its route `revision_coupled`; ADR 0083 D8 (co-simulation).

## Context
The user decided on 2026-12-31 that detailed models from any tool can be units of a flowsheet, by a small neutral contract with the concepts of CAPE-OPEN, with FMI as the first standard format and tool-specific models through
adapters only. The present route has one inlet, one outlet, one extent and no derivatives, and solves the whole flowsheet again in every outer step. ADR 0065 D14 names two execution classes that no code handles.

## Decisions
- **D1. Contract.** `ofs-unit-v1`: a JSON description and JSON lines over stdin and stdout with a child process that stays alive: `hello`, `open`, `calculate`, `linearize`, `close`. SI units; flows, T and P cross the border, enthalpies do not. A missing optional
  stream is part of the structure; a zero flow is a state. Inputs have two ranges: outside the data a notice, outside the callable range a refusal. Alternative fitted constants are named sets with their misfit, and a run records its set.
- **D2. In Newton.** The unit's outlets are rows of the flowsheet's Newton through an opaque block. No outer iteration.
- **D3. Balances.** The answer is projected by a relative correction on the conserved rows; those rows stand in the flowsheet at the ordinary tolerance. A defect above the declared bound is refused.
- **D4. Energy.** The flowsheet's property method gives every enthalpy. Either the model's T holds and the duty follows, or the duty holds and one shift of the outlet temperatures is solved, reported and bounded.
- **D5. Tolerance.** A model row is accepted at 10 times the declared repeatability, and its scale follows its tolerance. The Newton core does not change.
- **D6. Derivatives.** The model's own, else forward differences. Optimisation is refused until a model of level `optimisation` is admitted by an amendment of ADR 0071.
- **D7. Record and replay.** Every distinct call is in the bundle; a replay needs no model and says that it used the record. Class R3.
- **D8. Certificate.** The verifier asks a fresh child at the solution. The status may be `VERIFIED` with a limitation in words: the inside of the model, its grid error and its fit were not checked (question U1).
- **D9. Trust.** Only an installed plugin or a registration made on the command line names a program. A revision never does.
- **D10. Specification and kit.** One self-contained document for authors with three levels, a template, and a check for every requirement. A fresh agent writes two models from it before the contract is called stable.
- **D11. Formats.** `ofs-unit-v1` is the first format. FMI, in Initialization Mode, is the first standard format, as an adapter outside the core. pymrm is an adapter outside the core.

## Alternatives rejected
In-process Python; one child per call; a class per model; least-squares projection in mol/s; extents as unknowns; the model's T for an adiabatic unit; the kind tolerances for model rows; a secant matrix in the first version; FMI as the contract. The note gives the reason or the measured
number for each (sections 3, 5 to 7, 10).

## Consequences
- A flowsheet without an external unit is bit-equal to today's (G1).
- In the prototype, a two-outlet reactor in a recycle converged in 3 to 5 iterations at a repeatability of 1e-6, with 6 to 9 model calls (exact derivatives) or 33 to 54 (differences). A model of 1 s without derivatives thus costs about a minute per solve on one core.
- The accuracy of a result is limited by the model's repeatability times the loop's gain. The certificate prints the tolerance that was used.
- `VERIFIED` never says that the external model is right.

## Migration
None. No released revision uses the class `external_process`.

## Acceptance evidence
Gates G1 to G14 of the note for the release that first has it; G15 with the FMI adapter.
