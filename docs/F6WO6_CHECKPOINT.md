# F6WO6 checkpoint (capability-contract trial; brief `docs/briefs/CAP-PILOT-F6WO6.md`)

**Position:** engineer run 1, 2026-12-20, branch `wp/F6WO6` at main 9909ea50. ADR 0065 SHA-256 verified
0e3c4b6a...7a671d. **STOPPED** on section 4 (a premise of D17 that the current code contradicts). No code written,
no DECISION taken (`docs/F6WO6_DECISIONS.md` not created yet).

## Done
- Read the brief, LINE07_RULES, ADR 0065 D16/D17/exits/Amendment 8, target-architecture §2.4 (relation and Π, lines 632-647).
- Corpus survey (the corpora D17's bases can mean; no registry names "the corpus" for F6):
  T07 revision corpus (F0 RC set) 50 revisions, all `syn001.*` units on the SYN-001 basis -> `equivalence_pending(syn001)`;
  S11 thermal 4 (`TH-C1`, `TH-R1`, `TH-V1` IAPWS-95 H2O; `TH-C2` CoolProp R134a; units thermal.* + syn001 feed/sink/splitter, all in the seed);
  S11 GP 5 (Wilson, s10 records: `GP-C1..C3` syn001 heater/flash/valve/mixer, `GP-M1` thermal.compressor, `GP-M2` thermal.turbine);
  S11 flowsheets 16 (columns, J*/M*) -> pending (column outside the seed).
- Probe (scratchpad, uncommitted): `scripts/coverage_matrix.case_revision(std.heater, composed.iapws95-v1)` run by `run_v2_compiled`:
  `h_mass`/`mat-v1`/ELEMENTAL -> VERIFIED; same with `thermal_coordinate: T` on `mat-v1` -> `KeyError 'h'`;
  `T` with `nTP-v1` connections -> `capability_missing(std.feed, composed.iapws95-v1, conn:nTP-v1)`;
  `h_mass` with any non-ELEMENTAL convention -> `convention_mismatch`.

## STOP S1 (design lane, `specifier`/`architect`): step 1 and E-F6-21 need a `std.*` unit on a `T` flowsheet, which does not exist
- D17 step 1 (and §2.4): "`std.*` on a `T` flowsheet (`nTP-v1`, native convention, the legacy provider through its
  delegating composed method)". Step 2 compares against that same T run. E-F6-21: a legacy (nTP-v1, T) source
  "feeding `std.heater` runs".
- Code and records say no such path: std units name `conn:mat-v1` only and are h-slot only (probe above);
  ADR 0062 D11 (`revision_v2/validate.py:446`) forbids `nTP-v1` and non-std units in an `h_mass` revision;
  Amendment 8 (4): legacy methods stay refused `conn:mat-v1` on `std.*`, "D17's adapter is not their path";
  DECISION F6-W5b6c-6 (`docs/F6_DECISIONS.md:2292`): no T-form std variant is planned, building one "needs a design
  ruling: a second registered manifest or a variant per definition".
- Readings the ADR does not settle (pick one): (a) build `nTP-v1` T-form variants of the seed (new manifests; the
  registry and coverage-matrix digests move); (b) step 1 = std on `h_mass`/`mat-v1`/ELEMENTAL vs legacy on T,
  Π compared after removing the convention shift (merges steps 1 and 2; step 2 becomes vacuous); (c) amend D17.
  Engineer's preference: (b) for step 1/2 (no new unit code, Π already removes the shift), and for E-F6-21 a ruling on
  how an `nTP-v1` adapted port meets a `mat-v1` std port (a T->h conversion at the connection is new architecture).
## STOP S2 (identity, brief §4): the D17 codes are not catalogued
`legacy_family_closed`, `legacy_unit_not_adaptable`, `equivalence_pending` are absent from
`src/openflowsheet/messages/catalogue/refusals.yaml`; adding them moves the catalogue sha256 (precedent b99f16cb:
two `message_entry` fixtures). Needs: permission to register that move (pre-1.0 policy allows it; the brief lists it as a STOP).

## Next step (after the rulings)
1. Corpus default to confirm: S11 thermal 4 + S11 GP 5 on the three bases; everything else `equivalence_pending`.
2. Independent of S1: `benchmarks/f6/equivalence-map.yaml`; E-F6-20's refusal in `units_v2/binding.py:512` (not in
   `COMPILER_MODULES`); `legacy_adaptable.json` generator from the T05b signature units (needs S2 for its refusal).
3. Expected test-string moves when the adapter lands: `tests/f6/test_binding.py:52-63`, `tests/test_f2_amendment9.py:413`.

Numbers so far: A1-A7 none met (nothing built). Context at stop about 80k.

## Rulings before run 2 (orchestrator, 2026-12-20)
- **S1 RULED** by `specifier`: `docs/derivations/F6WO6-S1-ruling.md` (f4086100), reading (d): step 1 `std.*` on
  `h_mass` native convention vs legacy on `T`; step 2 native vs ELEMENTAL on `h_mass` (Wilson: registered refusal);
  E-F6-21 adapter to contract, mixing refused typed; admission guard in `units_v2/binding.admit`. Build to its
  assertions 1-18; corpus from `docs/derivations/scripts/f6wo6_corpus.py` (`--check` PASS: 87 cases, 9 compared,
  78 pending). Open questions OQ-1..OQ-3: take the ruling's defaults (OQ-1 ratio above 1 is a STOP).
  It is a **Proposed ADR 0065 Amendment 10** (ruling section 6): build on it now; the acceptance card is with the user;
  the merge waits for it (manifest may reach `tested`, no push/merge before the card is VERIFIED). Apply the
  amendment text to the ADR only after acceptance (orchestrator).
- **S2 RULED** by the orchestrator: the three D17 codes are listed in ADR 0065 lines 584-586, so adding them to
  `messages/catalogue/refusals.yaml` is mandated. One isolated identity commit, catalogue sha256 before and after in
  `docs/F6WO6_DECISIONS.md`, consumers' pins updated in that same commit, F0 PASS unchanged. The same rule covers the
  two codes of ruling section 2.5 if they are not yet catalogued. Any other identity move is still a STOP.
- Coordination: the ruling found `run_v2_compiled` returns VERIFIED when the document says `T` and the definition
  `h_mass` (route skips F2's coordinate check). Fix only through the `binding.admit` guard (2.5); do not edit
  `application/v2_compiled_run.py` (CH07 module).
