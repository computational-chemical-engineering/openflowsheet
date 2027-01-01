# OpenFlowsheet roadmap, 0.4 to 1.0

Status: **Accepted**, 2026-11-02 (Frank, stage 5, "Accept as is"). Recorded by ADR 0057. The design behind
it is `docs/roadmap/target-architecture.md` ("the note"); the scientific rulings are `docs/roadmap/foundation-rulings.md`.
This page is for Frank and for an agent about to start a package.

## How to read it

- **Foundations** (F0–F8) are the shared structures every feature stands on, built first and in order, so that no
  feature fixes a structure a later one would have to break. **Packages** are the features.
- Design pass: *architect* (software design), *specifier* (scientific semantics and test cases), or *none* (the build
  lane starts straight away). Lines are provisional except MSG before X04 (Frank). Every package keeps its own ADR,
  evidence manifest and reviewer pass.

## The foundations

- **F0 Corpus identity gate.** Proves released numbers, hashes and replays unchanged and no frozen file edited.
- **F1 Extension registry.** One place where extensions register; admission is computed from what they declare.
- **F2 Material model and revision schema v2.** Streams described as amounts, specific enthalpy and pressure; solids,
  attributes, electrolyte bases; energy and signal connections; reaction sets; the new revision document.
- **F3 Component data.** Content-addressed component records with provenance and rights, pinned by hash.
- **F4 Property methods.** Methods composed from records, one enthalpy reference per flowsheet, methods chosen per
  unit side and substream, and one thermo interface that units call.
- **F5 Phase equilibrium.** N-phase flash, stability tests, phases discovered rather than declared.
- **F6 Unit framework v2.** Generic `std.*` units for every method, a coverage matrix in CI, templates, user equations.
- **F7 Problem layer v2.** Dynamics (holdups, controller states, events), objectives and run kinds.
- **F8 Identity and replay v2.** Data locks in bundles, rights-aware replay, decision records for adaptive solvers.

## Packages by release line

Format: **package**: what it delivers · needs first · design pass.

### 0.4: boundary work, the gate and the design wave

- **MSG**: messages saying what, where, why and what to do; `explain <code>` · nothing · architect.
- **ST**: stream table and energy summary · nothing (soft: X04) · none, within the note's ST constraints.
- **X04**: units of measure at the boundary (°C, bar, kmol/h) · MSG · none.
- **X05**: an installed package replays its own bundles · nothing · none.
- **X02**: declared warm starts for external and coupled units · nothing · architect.
- **OPT**: the optimiser on revision flowsheets · nothing · architect.
- **X10 inventory**: measure which unit × property-basis pairs are refused today · nothing · none.
- **RRC**: revision-region continuation · nothing · architect.
- **F0**: the corpus identity gate, plus line-ending rules for hashed files · nothing · none.
- **W1**: design wave for all foundations (below) · rulings done · specifier, then architect.
- Release procedure (ADR 0055 parts 1–3) also runs in 0.4; it is outside this roadmap.
- *Line acceptance:* F0 green; the v2 core schema frozen. *(Amended 2026-11-09, Frank, decision board `rel04-line-acceptance`: "ADR-F1 to ADR-F8 Accepted" moved to 0.5; ADRs 0060–0067 stay Proposed.)*

### 0.5: platforms, registry, data and the new schema

- **X07a**: Windows and macOS CI legs and a platform layer (paths, processes, locks) · nothing · none.
- **F1**: the extension registry · F0 · architect (W1).
- **X01 rest**: plugin docs and the example plugin; the parts that need no F2, F4 or F6 · F1 · none.
- **F3**: component records and store · F1, rulings · architect (W1).
- *Line acceptance:* 0.3.0 bundles replay everywhere. *(Amended 2026-11-22, Frank, Decision Desk card `ofs-rel050-q-f1`, choice A: "ADR-F1 to ADR-F8 Accepted" (moved from 0.4, Frank 2026-11-09) moved to 0.6; ADRs 0062–0067 stay Proposed; ADR 0057 Amendment 2.)*
- *(Amended 2026-11-20, Frank, R-1065: a smaller 0.5. F2, F8 and X06 move to the head of 0.6, and with them the
  clause "a v2 revision with store-pinned records solves on the legacy route on all three OSes"; X01's selectability
  of library-only providers and units moves to 0.6 with F4 and F6, which it needs. Reason: F2 and F8 change stored
  records and identity, and F4 to F6 are designed against the same v2 records, so one release carries one migration.)*

### 0.6: the v2 revision, identity v2 and remote agents

*(Amended 2026-11-26, the user, R-1070, ADR 0057 Amendment 3: 0.6 is F2, F8 and X06; campaign LINE06.)*

- **F2**: material model and revision schema v2 · F1, F3, rulings · architect (W1, ADR 0062).
- **F8**: identity and replay v2, work orders WO1 to WO3 (manifest, bundle v2, replay) and WO5 (platform records) ·
  F2, F3, X07a · architect (W1, ADR 0067). WO4 (evidence, after F4-WO4) and WO6 (wiring, after F6-WO4) go with F4 and
  F6; WO7 stays in TX.
- **X06**: MCP over HTTP, branches, further solve policies, policy administration · nothing · architect
  (ADR 0078 Accepted, `ofs-x06-accept-adr0078`; designed on ADR 0056 row 8 in full, card `ofs-line06-x06-scope`; job
  resume moved to F7 D14 in 0.8, the ADR's Q1; MCP clients send a static bearer, OAuth later, `ofs-x06-mcp-clients`).
- *Line acceptance:* a v2 revision with store-pinned records solves on the legacy route on all three OSes (from 0.5,
  R-1065); ADR 0062, ADR 0067 and ADR 0078 Accepted (card `ofs-line06-adr-clause`, choice A, signed
  2026-11-26T20:39:05Z; before it the clause read "ADR-F1 to ADR-F8 Accepted", from 0.5, `ofs-rel050-q-f1`); X06's
  exits.

### 0.7: multiphase core and generic units

*(Left 0.6 on 2026-11-26, R-1070, and form this new line: Decision Desk card `ofs-line06-rest`, choice A, signed
2026-11-26T20:39:40Z. Dynamics, the design toolkit and batch/relief/synthesis/electrolytes each move one line up; 1.0
is unchanged.)*

- **V17 `v17-c3` (first item of 0.7; the user, 2026-11-29: "Carrying v17-c2 for 0.6.0, with v17-c3 the first item for 0.7. Make
  sure it is done then.")**: a registered V17 agent campaign on the 0.6 surface (F1's 2 and F3's 5 tools, X06's 9 tools and
  the ChangeSet `branch` member, F2's v2 revisions and quantity kinds, F8's replay-report members, the changed
  `commit_change.md`, `preview_change.md`, `check_admission.md`), via the design lane (registration, tasks, references,
  threshold), then the billed runs. 0.7.0 does not carry `v17-c2` again. · none · specifier.
- **X01 selectability**: library-only providers and units become selectable · F2, F4, F6 · none. *(from 0.5, R-1065)*
- **F4**: property methods and thermo interface · F2, F3 · architect (W1).
- **F5**: phase equilibrium, including regime discovery (FB-04 part 2) · F4 · architect (W1).
- **F6**: unit framework v2 and the `std.*` seed · F5 · architect (W1).
- **F8 WO4 and WO6**: evidence classes (after F4-WO4) and v2-compiled runs writing bundle v2 (after F6-WO4) · F4, F6.
- **X10 gaps**: every physically meaningful unit × basis pair built or refused with a reason · F6 · none.
- **X09**: PR liquid regime, pure-ammonia flash, wider reactor box · F6 · specifier.
- **X08**: decanter and extraction (LLE, VLLE) · F6 · specifier.
- **X17**: viscosity, conductivity, diffusivity · F4 · specifier.
- **X11 rest**: data fetchers, regression, estimation flagged as estimated · F3, F4 · specifier. *(Data fetchers and
  group-contribution estimation moved to 0.8 by the X11 registration, `docs/derivations/X11-registration.md` "To 0.8",
  `docs/X11_DECISIONS.md`; in 0.7 neither operation exists, and `explain` and the support matrix say "0.8".)*
- **PrISMa**: adsorption isotherms as an equilibrium phase · F5 · specifier.
- *Line acceptance:* ADR 0063 (F4), ADR 0064 (F5) and ADR 0065 (F6) Accepted (card `ofs-line06-adr-clause`, choice A);
  Seider's vinyl chloride process
  against its Table 2.7; the textbook turbine with no declared phases; a VLLE decanter; a complete coverage matrix;
  `std.*` proved equivalent to the legacy units; the preview parts of the v2 schema frozen.

### 0.8: dynamics

*(Was 0.7 until 2026-11-26; card `ofs-line06-rest`, choice A.)*

- **F7**: problem layer v2, including job resume from checkpoints (ADR 0066 D14; from X06, ADR 0078 Q1) · F6 ·
  architect (W1).
- **TX**: transient simulation with controllers and co-simulation · F7, F8 · architect and specifier.
- **X13**: Gibbs and kinetic reactors · F6 · specifier.
- **X07b**: optimisation and reactor environments on three OSes · X07a, F8 · none.
- *Line acceptance:* ADR 0066 (F7) Accepted (card `ofs-line06-adr-clause`, choice A; **Accepted 2026-12-24**, card `ofs-08-f7-adr-0066` A); a flash drum with a phase-change event and a PI level loop; a co-simulated unit; a Gibbs reactor;
  the integrator agrees with IDAS on the registered set.

*(Moved from 0.8 to 0.9, card `ofs-08-tx-merge` A, 2026-12-30: the compiled Peng-Robinson kernel with the reactor's faster call, the Joback estimator, three items of F5 and one of F4; listed there.)*

*(Taken out of 0.8, card `ofs-08-x11-rest` A, 2026-12-30: what earlier plans had left for 0.8 and this list never named. Two groups are in 0.9, three are under "Later, no line yet".)*

## After 0.8: the way to 1.0

*(Decision Desk card `ofs-road-to-1-0`, choice C, signed 2027-01-01T15:03:01Z; ADR 0057 Amendment 4. It replaces the lines 0.9, 0.10 and 1.0. No package leaves the scope; the order is by what others wait for.
Packages merge when they are ready. One or two releases come before 1.0, each when a useful set is ready. Older documents that say "0.9" or "0.10" for a package mean its place in the steps below.)*

### Step 1: what other work, or the promise of 1.0, depends on

- **X27**: a general interface for detailed external models from any tool (reactors first): a small neutral contract, a specification for model authors with a template and a test kit, FMI import as the first
  standard format, tool-specific models through separate adapters, derivatives from a converged model. Done when two different models work through it, one of them outside the first adapter's tool · F6 · architect.
- **X28**: optimisation of flowsheets built from `std.*` units, then with an external model that gives derivatives inside · OPT, F6, X27 for the second part · architect.
- **SCALE-C and X13-WO2c**: the compiled Peng-Robinson kernel (ADR 0079; `docs/design/D08-scale.md`), and with it a call for ln phi and its derivatives alone, for the reactor · SCALE-B, X13 · none.
- **FIT**: a design check that solids, polymers and electrolytes fit the version 2 document; if not, the format changes now · F2, F6 · specifier.
- **CENSUS**: a count of the scientifically distinct cases and of the comparisons with other programs that exist, against the 100 and 25 that 1.0 asks for (blueprint §14.6) · none · none.

### Step 2: side by side, each merged when ready

- **X12**: sizing, costing, utilities, profitability · F6 · specifier.
- **X14**: rigorous exchangers, pinch targets · F6, X17 · architect.
- **X16**: PFD editor and reports · ST, F6 · architect.
- **X15**: CAPE-OPEN thermo and units (Windows) · X07a, F6 · architect.
- **X22**: rate-based columns · X17, F6 · specifier, then architect.
- **X24**: superstructure (MINLP) synthesis, then HEN synthesis for X14 · OPT, F7, F8, X06 · architect.
- **X11-EST**: the Joback estimator, results flagged as estimated · X11 · specifier.
- **X11-DATA** (card `ofs-08-x11-rest` A, 2026-12-30): fetching data from web sources (NIST WebBook, PubChem, ThermoML); core record ids for X17's quantities; fits of other forms, with weights,
  from records, and of k_ij (X11 registration 1.1, (e) to (g)) · X11 · specifier.
- **F5-TAIL**: three phase-equilibrium items (ADR 0064 Amendment 10-2, card `ofs-line07-f5-adr-am10` A, 2026-12-22): Q5.A10 (a)'s attempt-level record (F5-W2a4-1); Q8.A7's kinetic heater
  (F5-W2d2-F2); Q8.A5's salt disappearance (F5-W2d-F1) · F5 · none.
- **F4R-4**: the check of a property method's own reference state against its enthalpy, each pure component at T0 and low P (ADR 0063 Amendment F4-REVIEW, card `ofs-line07-f4-adr-review` A, 2026-12-22;
  `docs/reviews/F4-review.md`, S-1 (b)) · F4 · none.
- **F5-NOTES** (card `ofs-08-x11-rest` A, 2026-12-30): details of a native failure in the replay bundle; a check beforehand that a method covers the outlet state; the iteration bound of the Rachford-Rice solve when there
  are more phases than components (ADR 0064 Amendment 10, Notes 4 and 5) · F5 · none. *(The card's fourth item, the decanter's solve time, was done in 0.7: 398 s to 2.54 s.)*

Each package brings its own registered cases and comparisons, so that the evidence for 1.0 grows with it.

### Step 3: 1.0

- Heat-exchanger network synthesis (X24's second half, for X14); stable public interfaces with a deprecation policy; the robustness runs; independent users (`docs/roadmap/1.0-contract-draft.md`, a draft that binds nothing
  until the user has reviewed it).
- *Acceptance:* blueprint §14.6; a costed flowsheet with utilities and a steam-heated exchanger, shown as a PFD; a rate-based absorber; a small synthesis whose answer matches full enumeration; two external
  models in solved flowsheets, one of them optimised.

### Special fields: released when ready; 1.0 does not wait for them

- **X19**: solids with particle size distributions · F6 · specifier, then architect.
- **X20**: polymers · X13 · specifier.
- **X23**: P&ID drawing and DEXPI exchange · X16 · architect.
- **X21**: petroleum assays · F5, F6, X09 · specifier.
- **X18**: electrolytes · X13 · specifier.
- **X25**: batch recipes · TX · architect.
- **X26**: relief, blowdown, relief sizing; holdup dormancy (emptied vessels that stay in a run, refilling), wall and rotor holdups
  (from F7, ADR 0066 Amendment 1, A-5) · TX · specifier.
- *Acceptance, each with its own package:* a solids train with a PSD; a polymerisation; a DEXPI round trip; an assay-based preheat train; an electrolyte case; a batch recipe; a relief scenario with blowdown.

## Later, no line yet

*(Card `ofs-08-x11-rest` A, 2026-12-30. Placed when a line is planned; until then each is refused with a typed message where a user can ask for it.)*

- **Transport properties** (X17 registration 1, "To 0.8"): dense gases and liquid mixtures, liquid diffusivity, Fick matrices, a conductivity method for polar gases, derivatives, a batched call.
- **Adsorption** (PrISMa registration 1.1): dual-site and tabulated isotherms with a loading-dependent heat; the adsorption cycle with its two units and its key figures against the published
  ones; uptake kinetics; a sorbent per kg; PS, TV, PBETA and TBETA flashes with an adsorbed phase.
- **Parts of the version 2 document** (ADR 0062 D13, ADR 0065 D19): a method per side of a unit; a method set written as an object; phase assertions; declared port maps; an expression as a kinetics
  body or a derived quantity (the events and outputs of a run in time take expressions since 0.8); equipment with sizing and costing hooks; the content of a custom section. X12, X16 and X23 may need the equipment part.

## Long-term goals (no line, no date)

- **The full OpenIDAES-450 set** (`benchmarks/m06/openidaes450`, the W27 cases): "Make it a (very) long term goal to be
  able to handle the full 450 cases" (the user, 2026-11-29, in the research-TR09 session's chat; relayed to this
  session the same day). No dates and no scope change are implied. At 0.3, 0 of 450 cases were representable
  (`docs/m06-w27-coverage.md`). research-TR09's rough reach estimate, which this session has not checked: about 33
  cases with 0.7, about 17 more with 0.8, about 400 later (WaterTAP, planning, PrOMMiS, biochemical, Reaktoro). A gap
  map that ranks missing features by the cases they unlock is a candidate student project.

## Design waves

- **W1, during 0.4.** A short specifier pass rules on the five open items (the conserved-basis boundary, the enthalpy
  anchor, EOS phase families, two dynamic-holdup questions). Then architect passes P1 (F1, F3), P2 (F2, F4, F5) and P3
  (F6, F7, F8), with one reviewer pass per ADR set. The v2 core schema freezes when W1 ends.
- **After W1, one line ahead:** during 0.5 the 0.6 packages are designed, during 0.6 the 0.7 packages, and so on. (0.7's foundations F4 to F6 were designed in W1.)
- At most two design agents at a time; one design pass and one reviewer pass per package.

## Gates

- **F0, the corpus identity gate,** before every foundation merge and on every CI leg once X07a exists: revision hashes,
  model versions, run fingerprints, state vectors, certificates, cache keys, 0.3.0 replays, schema round trips, and
  the bytes of every frozen legacy module. A failure blocks the merge.
- **Foundation exits.** Numbered exit tests per foundation (note §3), most taken from the rulings' assertions.
- **Coverage matrix** (from F6). Every admitted unit × method pair must reach `VERIFIED` in CI; every refused pair
  must name the missing capability.
- **Equivalence** (F6). `std.*` must match the legacy units on the same physical quantities, first on the old state
  variables, then on the new ones.
- **Freeze points.** The v2 core at the end of W1; the method, phase-assertion and template slots at the end of 0.7 (0.6 before R-1070).
- **Package gates:** the integrator against IDAS (TX), LOA against enumeration (X24), F6 scaling, F4 batching.
- **Always:** CLAUDE.md's one gate rule (the user, 2026-11-29): CI green on all four legs before a merge to `main`, F0
  after it; an RC preflight, then the local full gate once at K3.

## Decisions already taken

Mass-specific enthalpy on streams; water as the default first key for ordering liquids; a legacy unit family takes no
new v2 work once `std.*` matches it everywhere, while old revisions keep running it; the freeze points above; FB-04
part 1 dropped (F5 and `std.turbine` solve the turbine; MSG explains the limitation meanwhile); MSG in 0.4 ahead of X04;
the full scope (R-927).

## What would change the plan

- **A specifier ruling that departs from a proposed default** on one of the five open items. Each one changes one
  foundation ADR, not the order.
- **CasADi too slow at 10 000–100 000 variables** (the F6 scaling test). An architect pass on the expression layer
  follows, recorded as an ADR; rate-based columns and dynamics could slip.
- **The optimisation stack missing on Windows or macOS** (X07a). OPT and X24 would move behind X07b, or a pip-only
  route would be added.
- **Frank prefers the design toolkit before dynamics.** Swap 0.8 and 0.9; nothing breaks.
- **A package design finds a structure the sketches missed.** An additive ADR if possible; otherwise a new decision
  before the freeze point it touches.
- **Foundations taking longer than expected.** Only packages that fix no core structure may move earlier.
