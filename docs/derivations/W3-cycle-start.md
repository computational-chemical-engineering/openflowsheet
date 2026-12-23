# W3-cycle-start: declared tear seeds on the v2-compiled route (W3-WO4 design)

Design lane, `architect`, 2026-12-11. Branch `wp/W3` (base 330e1248). Brief `docs/briefs/LINE07-W3-WO4-arch.md`;
rules `docs/LINE07_RULES.md`. Serves `docs/derivations/W3-seider-vcm-registration.md` (the registration) §8 (start and
budget), §11 F4, §14 row 4, and the LINE07 slice's D-S2 and Q7 (`docs/derivations/LINE07-slice.md:72-78, :337`).
Anchors are at 330e1248. Decision ids `W4-D<n>`, gates `C<n>` (WO4) and `P<n>` (the Q7 probe), findings `W4-F<n>`.

## 0. Problem and scope

`_start` (`src/openflowsheet/application/v2_compiled_run.py:1002-1063`) propagates states downstream and refuses
`construct_unavailable(initializer:cycle, F6-WO5)` (:1058) when no pending unit has all its inlets seeded. Seider's
stream 16 closes a cycle, so the case cannot start. This note decides how a cycle starts, what the seed is, what the
solve does with the cycle, and how every existing start stays byte-identical. It specifies W3-WO4 and the measurement
that settles Q7.

**Out of scope** (each stays as it is, or belongs elsewhere): the start rules of `std.conversion_reactor`,
`std.component_separator` and the `std.heater` T mode (WO2, WO3; finding W4-F3 says what they must do); an automatic
tear finder; a tear iteration on the v2 route; hints on energy or signal connections, on `nTP-v1`, multi-substream or
attribute-carrying connections; a forced (metastable) phase root; starts from a previous job (ADR 0070); any change to
the registered start, budget or policy.

## 1. Facts the design stands on (read at 330e1248)

1. The v2 revision already has a per-connection `initialization_hint`: an object (or null) of `quantity` values, free
   keys (`schemas/process-revision-v2.schema.json:333-338`). A change set is generic JSON-path `set/remove/append`
   edits (`schemas/change-set.schema.json`, `$defs/edit`), so a change set can write it with no schema change.
2. No corpus, slice, coverage or fixture revision carries a hint; only `tests/test_f2_lowering.py:146-173` (a v1
   round-trip) and `tests/test_f2_revision_v2.py:332` (`{}`, a hash-mutation row) set one. No source module reads one;
   `revision_v2/lower.py:68` copies it and `compile/structure_v2.py:153-164` keeps it in the v2 configuration source.
3. The hint enters the v2 and v1 `content_hash` (`revision_v2/canonical.py:27-30` excludes only six members;
   `tests/test_f2_lowering.py:166-169` pins that removing a hint moves the hash), although ADR 0002 D4.2 lists it as
   excluded (W4-F2).
4. Blueprint §3 (`docs/blueprint-v3.1.md:134`): "A dormant stream may retain a labeled initialization hint, but that
   hint is not a physical constraint"; :140: "Tears are numerical choices in a SolvePlan, not physical units". ADR 0001
   D3.1: a hint is a labelled guess, never a constraint. ADR 0070 D1 (:67-73): "A start is method, not problem, so it
   does not belong in the revision" (stated for coupled/external warm starts); its rejected alternative :120 is an
   *instance*-level hint ("changes two frozen grammars and stores a start in the problem").
5. The framework already evaluates points that are no part of the compiled problem: `MaterialModel.detached()`
   (`material/model.py:448-453`), used by D8's Q1.R6 (2) seed, `Ḣ(T_seed, P, n)/ṁ` from a TP point with the method's
   equilibrium candidates (`units_v2/reactivation.py:220-244` `_Opening.detached`, :373-395 `_fallback`).
6. `_start`'s state tuple per connection is `(carried amounts..., ĥ, P)`, zipped strictly with `layout.slots` (:1059-1062),
   so the route handles only one-substream `h_mass` layouts without attribute slots. `topology.units` is the
   revision's instance order (:350-427). Outlet writes happen in four branches (:1037, :1042, :1046, :1048-1051, :1053).
7. `_unit_code_start` (:1124-1188) sets the outlet amounts to the inlet amounts (one inlet bitwise, several by fsum)
   and returns `{}` for a unit with more than one outlet connection; it is right for `std.mixer` and `std.heater`
   only.
8. No test asserts `initializer:cycle` (grep over `tests/`, `scripts/`, `src/`).
9. The catalogue has no code for a malformed start guess with arguments (`refusals.yaml`: `missing_initial_guess`,
   `initial_state_incomplete` take none). Unit conversion of an input quantity is `convert_input_value`, raising
   `UnitConversionError` (`units/__init__.py:615-672`); the route reads instance parameters through it (`_si`, :240).
10. Seider's loop (registration §2): conversions and component splits are fixed numbers, the mixer sums, so every
    material row on the cycle is linear in the amounts and no material row reads T, ĥ or P. The energy path round the
    loop is cut twice by T-mode heaters (E-101 sets T6, E-108 sets T16) and by the separators' dew/bubble specs.

## 2. Constraints and invariants

- **I1 Identity.** A revision with no non-empty hint executes exactly today's `_start` operations in today's order:
  same point openings, same arithmetic, same dict contents. x0, the compiled problem, `model_version`, every
  certificate and every served digest except the one catalogue entry (W4-D5) are unchanged, bitwise.
- **I2 D-S2.** One EO block, `phase/contract.py` owning the attempts, `numerics/newton.py` on the whole problem. The
  tear is a start only: no tear iteration, no `orchestrator/region.py`, no v1 plan types.
- **I3 Detached seed points.** A seed point is registered on the problem model's `detached()` sibling, never compiled,
  never moves `model_version`, never touches the problem model's openings, caches or label marking; Q1.A9's counter
  of label-input evaluations stays 0 (ADR 0065 D8).
- **I4 D7 zero.** Dormancy is exact `+0.0` on every carried amount; a dormant seed's ĥ is the label `+0.0` and no point
  is evaluated (as a dormant feed, docstring :37-39). An amount the hint omits, or gives as `-0.0`, is `+0.0`.
- **I5 Scales.** Column and row nominals stay the policy's kind nominals; the seed enters no scale (ADR 0001 D3.5,
  blueprint D06).
- **I6 Replay.** The start is a pure function of the revision bytes (hints included, in `content_hash` and in the v2
  configuration source), the data lock, the policy and the code. No new bundle, state or certificate member.
- **I7 Registration §8.** The seed is the case's; the policy's caps are unchanged; 300 s wall for the solve.
- **I8 Determinism.** Seeds are computed in ascending connection-id order (code-point order); no result depends on
  dict iteration order, pass order, time or randomness.

## 3. Decisions

**W4-D1 Tear selection: declared by the case, through the existing `initialization_hint`.** Every material connection
whose `initialization_hint` is a non-empty object is a declared tear: its start state comes from the hint, set before
propagation, and its source unit's propagated outlet never overwrites it. `null` and `{}` are no hint. The route finds
no tear; a cycle with no declared tear is refused as today (W4-D5). Seider declares one hint, on stream 16.
*Note 2026-12-22 (D08-SCALE §5.1, WO-A):* a hint sets the **first** start only. When the solve from it ends in
`STAGNATION`, `LINE_SEARCH_FAILED`, `BOUND_BLOCKED` or `BUDGET_EXHAUSTED`, the propagation is repeated once with each
tear at the outlet state the first pass discarded, and solved again; that result is used only if it converged.
*Rejected:*
- *A tear found by the route* (feedback-edge rule over the unit graph, ties by id). The route cannot derive the seed's
  values (the registration fixes 1.5 x converged, case knowledge), so the case would have to declare them anyway; a
  finder adds a tie-break surface that EO does not need, since in EO a tear only places the start.
- *A new change-set or revision member* (a `tears` list). A schema change on a frozen §2.2 interface for what an
  existing member already expresses.
- *`SolvePolicy.recycle.tear_streams`* (`schemas/solve-policy.schema.json:261`). The registered policy is
  case-independent and the registration forbids a case override; a policy cannot carry an iterate (ADR 0070,
  rejected alternatives).
- *A solve-request member like ADR 0070's `warm_start`.* Two schema changes (request and bundle), absent from the
  public change set -> revision -> run route, and outside `content_hash`, so two runs of one revision could start
  differently.
- *Hints read only when propagation stalls.* The start would then depend on the instance order and the pass in which
  the stall occurs, and a hint on a reachable connection would be silently unused. One rule ("a hinted connection
  starts from its hint") is simpler and order-free.

**W4-D2 The seed: form, conversion, record.**
- *Source:* the hint's quantities, read in SI by `convert_input_value` as instance parameters are (`_si`, :240).
- *Keys* are the connection's own rendered variable ids (ADR 0062 D7; `material/vid.py`): each carried amount's
  `layout.variable_id(slot)` (kind = the slot's `quantity_kind`), `VariableId((c,), "T", (), None).render()` (kind
  `temperature`) and `layout.variable_id(layout.slots[-1])` (kind `pressure`). Matched by rendering and equality only,
  never by parsing (R-019). T and P are required; an omitted amount is `+0.0`.
- *Form in D7 terms:* `(n_1..n_C, ĥ, P)` in carried order. If every amount is `+0.0` the seed is dormant: ĥ = `+0.0`
  (label), no point. Otherwise ĥ = Ḣ / ṁ with Ḣ the mixture `enthalpy_flow` of a TP point at `(n, T, P)` under the
  connection's substream method with `PhasePolicy("method", "equilibrium")` on the detached model, and
  ṁ = `_mass(layout, n)` (fsum of M_k n_k in carried order, :1221). T is not stored (an `h_mass` layout has no T slot);
  the phase is whatever the method's equilibrium discovery finds at `(n, T, P)`. The registration's "liquid" is a
  property the case checks (W4-F6), not a route input.
- *Recorded:* in the revision (the hint), hence in `content_hash`, the v2 configuration source and the bundle's
  revision document. Replay recomputes the identical start (I6). Nothing else is recorded.

**W4-D3 The solve: one EO solve of the whole flowsheet from the seeded start (D-S2 stands; Q7 default).** Reasons:
- Seider's material subsystem round the loop is linear (fact 10). With an exact Jacobian a full Newton step solves a
  linear block exactly, so the first full step closes the recycle amounts; what remains is per-unit thermo
  (TP, PH, PBETA points) that does not feed back into the amounts.
- With the registered seed r0 = n_F and start rules that apply each unit's own material rows (W4-F3), every stream's
  composition at x0 equals the converged one: the loop totals are scaled by (n_F + r0)/(n_F/X) = 2 x 0.6 = 1.2
  (stream 4: 403.19321777777778 at x0, 335.99434814814815 converged), streams 1 to 3 are exact, and E-108's
  propagated outlet would be 0.4 x 403.193 = 161.277 mol/s against the seed's 201.597 and the converged 134.398. Same
  intensive states give the same phase signatures at x0 as at the solution: the contract should open once.
- A tear iteration (substitution) contracts by (1 - X) = 0.4 per pass: from 50 % to 1e-10 relative is about 25
  passes, each a full flowsheet evaluation that needs a solve-for-outlets `evaluate` per unit, which no `std.*` unit
  has, and it would re-couple v2 to the v1 tear machinery that D-S2 rejected. Anderson on the tear would converge in
  a few passes but needs the same evaluators.
- The certificate is start-independent, so EO needs no tear-closure check of its own: the tear's closure is the
  residual of its source unit's rows (E-108 for stream 16), certified with every other row.
The measurement that decides Q7 for this case is the probe of §6.

**W4-D4 Identity by construction.** The tear set is computed once (`frozenset(topology.seeds)`); with no hint it is
empty, the seeding loop does nothing, no detached model is made, and the outlet-write guard
`if connection not in tears` is true for every write, so `states` receives the same keys with the same values in the
same insertion order. `_Topology.seeds` is a new trailing field defaulting to an empty mapping; `_compile`, the
verifier's `fresh_compile` and the evidence do not read it. Hint refusals are appended only for hinted connections.
Gates C1 to C5 measure this rather than assume it.

**W4-D5 Refusals.**
- A cycle with no declared tear keeps `construct_unavailable(initializer:cycle, F6-WO5)`, byte for byte (no catalogue
  move; the text stays true: no automatic cycle initializer exists).
- A hint on a connection the seed cannot represent (not `material`; layout with `len(substreams) != 1`, attribute
  slots, or a thermal coordinate other than `h`) is `construct_unavailable(initialization_hint:<connection>,
  unassigned)`.
- A hint key or value the rule cannot read is the new code **`initialization_hint_invalid`**, args
  `[connection, key]`, kind `input`, one refusal per offending key: an unknown key; a required key (`~T`, `~P`)
  absent (key = the missing rendered id); a `kind` other than the key's; a `UnitConversionError`; a non-finite value;
  an amount < 0; T <= 0 or P <= 0. *Rejected:* reusing `construct_unavailable` (a typo is not an unbuilt construct)
  or the arg-less legacy codes (they cannot name the connection and key, which an agent needs to repair the change
  set).
- A refused seed point (out of domain, provider refusal) propagates exactly as the feed point's does in `_start`;
  no new handling.

## 4. The design (normative for WO4)

**4.1 Reader** (new `_hint_seeds(document, layouts) -> (dict[str, TearSeed], list[Coded])`, called in `_topology`
after `layouts` is built; its refusals are appended after `specification_rows`' (:424), so a hint-free revision's
refusal list is unchanged). `TearSeed = (amounts: tuple[float, ...], t: float, p: float)`, frozen.

    for connection in document["connections"]:                 # document order
        hint = connection.get("initialization_hint")
        if not hint: continue                                    # None or {}
        c = connection["id"]
        if connection["kind"] != "material" or not _seedable(layouts[c]):
            refuse construct_unavailable(f"initialization_hint:{c}", "unassigned"); continue
        expected = {amount id: slot kind for each carried slot} | {T id: "temperature", P id: "pressure"}
        for key in sorted(set(hint) | {T id, P id}):            # one refusal per bad key, key order
            absent / unknown / kind mismatch / UnitConversionError / not finite / n < 0 / T <= 0 / P <= 0
                -> initialization_hint_invalid(c, key)
            else value = normalize_zero(_si(key, hint[key]))
        if c has no refusal: seeds[c] = TearSeed(amounts in carried order, +0.0 where omitted, T, P)

`_seedable(layout)`: `len(layout.substreams) == 1`, `len(layout.slots) == len(_carried(layout)) + 2`,
`layout.slots[-2].field == "h"`, `layout.slots[-1].field == "P"`.

**4.2 Start** (`_start`, :1002). Before the `while pending` loop:

    tears = frozenset(topology.seeds)
    for c in sorted(tears):
        states[c] = _tear_state(problem, c, topology.seeds[c])

Every outlet write in the loop goes through one guard: each branch builds `new: dict[connection, state]` for its
outlets and the loop does `states.update((k, v) for k, v in new.items() if k not in tears)`. The branches otherwise
stay as they are: a tear's source unit still runs its branch (its feed point opening, its `_flash_start` or
`_unit_code_start` owned-variable writes into `values`, and `initialize`), only its tear outlet state is discarded.
WO2 and WO3 add their units' branches in the same `new` form.

**4.3 Seed state** (new `_tear_state`): dormant (`zero_flow.port_dormant(amounts)`) -> `(*amounts, 0.0, p)`.
Otherwise register once per run a detached model `problem.model.detached()`, register point `tear_seed:<c>` with
`StateInputs(carried amount vids, ("tear_seed:<c>:T", "tear_seed:<c>:P"))`, spec `(("T","temperature"),
("P","pressure"))`, substream `layout.substreams[0].substream`, `PhasePolicy("method","equilibrium")`,
`OutputRequest(mixture=("enthalpy_flow",))`; `open` then `evaluate` at `(*amounts, t, p)`; return
`(*amounts, flow / _mass(layout, amounts), p)`. This is `_Opening.detached`'s call sequence; do not refactor
`_Opening.detached` in WO4 (it serves the reactivation path whose bytes C1 pins).

**4.4 Module docstring**, "Start" paragraph (:26-39): add "A material connection with a non-empty
`initialization_hint` is a declared tear (W3-cycle-start W4-D1): its state is set from the hint before propagation
and never overwritten; ... A cycle with no declared tear is refused `initializer:cycle`."

**4.5 The W3 case's hint** (WO6 writes it into `benchmarks/w3/changeset.json`; `<c>` and `<sub>` are the case's
connection and substream ids for stream 16): keys `<c>@<sub>~n[EDC]` (kind `molar_flow`, unit `mol/s`, value
201.59660888888889), `<c>~T` (`temperature`, `K`, 363.15), `<c>~P` (`pressure`, `Pa`, the registration's stream-16
P); `role: "free"`, `meaning` naming registration §8, `dimension` as the kind registers it. The four other amounts are
omitted (`+0.0`). Values float-equal to `benchmarks/w3/reference.json`'s n_F, T16 and P16 (a WO6 assertion).

**4.6 Cost.** One detached TP flash per declared tear at the start; nothing per iteration. The EO problem's size,
sparsity and Jacobian are unchanged (a cycle adds no variable or row).

## 5. Work order W3-WO4 (lane Opus; ready to brief an `opus-engineer`)

**Order.** WO4 lands before WO2's and WO3's `_start` branches (all three edit `_start`; WO4 introduces the guarded
`new` form they build on). WO1 runs beside it (other files). Commit only named paths; on `index.lock`, wait and retry.
Decisions and numbers go to `docs/W3_DECISIONS.md` as `W3-WO4-<n>`.

| Step | Commit | Files (anchors at 330e1248) |
| --- | --- | --- |
| 1 | Identity harness and baseline, no route change | `scripts/w3/start_digests.py` (new): for every admitted case of `scripts/coverage_matrix.py`'s generator, run `run_v2_compiled` under `F6-compiled-v1` with `v2_compiled_run._start` wrapped to capture x0; write `{case: [sha256(x0 float64 bytes), sha256(result.x bytes), status, refusal tuple or null]}` to the path given; print one line `SUMMARY start_digests <N> cases`. Baseline written at this commit to `evidence/W3/wo4/start-digests-base.json` (small text, committed). |
| 2 | Reader, new code | `application/v2_compiled_run.py` (`_Topology` :285-292 gains `seeds`; `_hint_seeds`; call in `_topology` :424-428); `messages/catalogue/refusals.yaml` (`initialization_hint_invalid`, complete entry with `why`, `action`, one example); the served-digest move registered as `test_t08_w2_surface_digest.py`'s `without_<pkg>` decomposition; `tests/f6/test_cycle_start.py` (C6, C12, C14) |
| 3 | Start | `_start` (:1002-1063) per 4.2; `_tear_state` per 4.3; docstring 4.4; `tests/f6/test_cycle_start.py` (C7 to C11, C13) |
| 4 | Identity run and record | `evidence/W3/wo4/start-digests-head.json`; C1 to C5 numbers in `docs/W3_DECISIONS.md` |

**The synthetic loop** used by C6 to C13 (build it from `coverage_matrix.case_revision` as
`tests/f6/test_route_start.py:31-60` does): method `composed.wilson-ig-v2` with its coverage base
(`benchmarks/f6/coverage-bases.yaml:58-73`: CH3OH, C2H5OH, H2O); `f` `std.feed` (z = 0.3, 0.3, 0.4, F = 1.0 mol/s,
320 K, 1.0e5 Pa) -> `s1` -> `m` `std.mixer` (inlets in the order `s1`, `s4`) -> `s2` -> `sp` `std.splitter`
(`split_fraction` 0.4; `outlet` port connections in the order `s4a` (recycle), `s3`) ; `s3` -> `k` `std.sink`;
`s4a` -> `v` `std.valve` (`p_spec` 9.0e4 Pa) -> `s4` -> `m`. Tear: `s4`. Registered seed for C10: amounts
0.3, 0.3, 0.4 mol/s (1.5 x the converged recycle), 330 K, 9.0e4 Pa (liquid: ideal bubble pressure about 0.4 bar at
330 K). Converged closed form: recycle `s4` = (2/3) z F; `s2` = z F / 0.6; `s3` = z F; every ĥ = the feed's ĥ_F
(adiabatic mixer, copying splitter and valve); P(`s1`, `s2`, `s3`, `s4a`) = 1.0e5 bitwise, P(`s4`) = 9.0e4 bitwise.

**Gates** (each PASS/FAIL with the number; a miss stays a miss):

| # | Gate | Pass criterion |
| --- | --- | --- |
| C1 | Starts and solutions bitwise | `start_digests` at step 4 equals the step-1 baseline on every case: x0 and x digests, status and refusal tuple, N/N, N >= 270 (report N) |
| C2 | F0 | `scripts/corpus_identity.py --check` PASS 9/9 |
| C3 | Slice | `scripts/slice_e2e.py` `SUMMARY slice_e2e PASS 8/8`, FB-04's G17 strings (model_version, structural, R0, state sha) equal to those printed at the step-1 commit; `--case x08-decanter` PASS 2/2 |
| C4 | Coverage | `scripts/coverage_matrix.py --check` PASS (table unchanged) |
| C5 | Surfaces | `tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`, `tests/f6`, `tests/x08` pass; the only served-digest move is the catalogue entry, decomposed by its `without_<pkg>` test |
| C6 | No tear, no change | the loop with no hint, with `null`, and with `{}` on `s4`: `V2RunRefusedError.refusals == (Coded("construct_unavailable", {"construct": "initializer:cycle", "foundation": "F6-WO5"}),)` |
| C7 | Seed form | x0 at `s4`: amounts and P bitwise the hint's SI values; ĥ within 1e-12 relative + 1e-9 J/kg of the ĥ that `_start` gives a `std.feed` outlet at the same (n, T, P) in a feed -> sink revision (independent path: compiled feed point and `point_enthalpy_flow`) |
| C8 | Never overwritten | x0 at `s4` equals the seed tuple bitwise; the valve's owned values in x0 equal those of its `initialize`/branch |
| C9 | Exact zeros | hint with H2O only: CH3OH and C2H5OH slots of `s4` are `+0.0` (`== 0.0` and `copysign(1, v) == 1`), ĥ finite. Hint with T and P only: amounts `+0.0`, ĥ bit pattern of `+0.0`, P = hint, `MaterialModel.detached` called 0 times (counter), `s4`'s `h` id in `reactivation.labelled_at(problem, x0)` |
| C10 | EO closes the loop | registered seed: `VERIFIED`, one run; every amount within max(1e-9 F, 10 tau_n) of the closed form (tau_n the policy's molar_flow row tolerance); every ĥ within 10 tau_E / m_min of ĥ_F (tau_E the mixer energy row's tolerance from `problem.declared_tolerance`, m_min the smallest loop mass flow); the P values bitwise; Newton iterations and contract attempts logged (W3-WO4-n) |
| C11 | Acyclic hint | the `std.heater` coverage case with a hint on its outlet at T_out + 20 K: x0 there equals the seed; `VERIFIED` |
| C12 | Refusals | exact tuples for: unknown key; `~T` absent; `~P` absent; `~T` given with kind `pressure`; a unit `convert_input_value` refuses (`furlong` on a temperature); amount -1.0; T = 0; P = 0; a hint on an energy connection (`construct_unavailable(initialization_hint:<c>, unassigned)`); several bad keys on one connection come out in key order |
| C13 | Determinism | the C10 run in two fresh processes: equal sha256 of x0, of result.x and of every R0 artifact `state_sha256` |
| C14 | Identity of the start | changing the hint's T value changes `content_hash` and `configuration_sha256`; removing the hint restores both to the hint-free values |

**Stops** (report, do not choose): any C1 to C5 difference (a changed digit is a bug in the change); C10 not
converging (that is a Q7-class result on a linear loop and goes to the design lane with the trace); a test that
passes only by relaxing a number above.

## 6. Q7: the measurement that decides it (W3-Q7 probe, lane Opus, before WO6's assertions)

**Cheapest decisive measurement:** one run of the actual case from the registered start, plus a solve-free precheck
at x0. Nothing cheaper decides Q7 *for this case*: a proxy loop lacks the separators' PBETA points and the reactors.
It needs WO2, WO3, WO4, WO5 and the case's `revision.json` (WO6's first file); it runs as WO6's step 1, before
A1 to A17 are written, and the orchestrator judges it before WO6 continues. Script
`scripts/w3/q7_probe.py` (one summary line; log in a file; via `.claude/skills/line07/run.sh`).

| # | Criterion | Pass |
| --- | --- | --- |
| P1 | Precheck at x0 (`_start` only, then each equilibrium point opened at its x0 inputs) | the exact-zero set of the 80 component cells equals `reference.json`'s 54 cells; every non-dormant stream's mole fractions within 1e-12 absolute of the reference's; totals of streams 4 to 16 equal 1.2 x the reference within 1e-12 relative (16: the seed, 1.5 x); every opened point's phase signature equals the converged run's for that point (stream 13 two-phase, the rest single-phase) |
| P2 | The solve | converged within F6-compiled-v1's caps; wall of `run_v2_compiled` (compile + solve + certify, a conservative bound for the registered "solve") <= 300 s; iterations, attempts and wall recorded |
| P3 | Loop closed (VCM.A2) | n_EDC of streams 7, 15, 16 within 2.016e-7 mol/s of 134.39773925925926; E-108's rows within their tolerances |
| P4 | Prediction (logged, not a pass criterion) | one contract attempt; at most 6 Newton iterations |

**Decision rule.** P1 to P3 PASS: Q7 closed, EO suffices, D-S2 stands, WO6 continues. A typed refusal: not a Q7
result; it goes to the work order that owns the refusing construct, then the probe reruns. P1 FAIL: a start-rule
defect (W4-F3), fixed in WO2/WO3, probe reruns. P2 or P3 FAIL with P1 PASS: **Q7 fails**: the run is recorded
`failed` (registration §8), nobody changes the registered start, WO6 still writes its assertions and the negative
control, and the design lane gets one question with the probe's trace: a nested-EO tear iteration (the cut problem
solved by EO with the tear as a pinned inlet, accelerated by `numerics/anderson.py` on the tear vector, which is
where D-S2's rejection of the v1 plan may be reopened) against a globalization change. P4's miss alone is logged and
changes nothing.

## 7. Findings (each with a default)

- **W4-F1 (preference)** ADR 0070 D1 says a start does not belong in the revision. *Default:* D1 governs starts
  declared in a solve request; the connection hint is the revision's own labelled guess that blueprint §3 and ADR
  0001 D3.1 already admit; the amendment (§8) says so. The alternative (a request member) is W4-D1's rejected fourth.
- **W4-F2 (fact, pre-existing)** ADR 0002 D4.2 lists `initialization_hint` among the members excluded from
  `content_hash`; the code includes it (`revision_v2/canonical.py:27-30`, `tests/test_f2_lowering.py:166-169`). WO4
  relies on inclusion (I6). *Default:* the code stands; the register notes the divergence; ADR 0002's text is not
  WO4's to change.
- **W4-F3 (fact; blocks the probe, not WO4)** No work order owns the start rules of the new units: WO2 and WO3 list
  unit files, WO4 lists `_start`. `_unit_code_start` would give a reactor its inlet amounts (VC, HCl exactly zero at
  x0, a dormant T-100 top and a reactivation at the first step) and leaves a two-outlet separator unseeded (stall,
  `initializer:cycle`). *Default:* WO2 adds a `std.conversion_reactor` branch to `_start` (xi = X n_I,key/(-nu_key),
  n_O,c = n_I,c + nu_c xi in binding order, P = p_spec, ĥ from the outlet's TP point at t_spec as the feed's); WO3
  adds `std.component_separator` (n_T,c = xi_c n_I,c, n_B,c = (1 - xi_c) n_I,c as the rows state them, P = p_top or
  p_bottom, ĥ from each outlet's PBETA point, a dormant outlet the label `+0.0`) and the heater T mode (`reseed` at
  t_spec). Each with a gate: its material rows at x0 within 4 ulp of their largest term, and R-100's C2H4 and Cl2
  exactly `+0.0`. Both in WO4's `new`-dict form (§4.2).
- **W4-F4 (fact)** The hint is kept in the v2 configuration source, so a hint moves `configuration_sha256` and the
  v2-compiled `model_version` although no row reads it. Consistent with ADR 0065 D3 as amended by F8 FR2 F-6 (members
  a solver reads stay): after WO4 the start reads it. *Default:* keep; two revisions differing only in a hint compile
  separately.
- **W4-F5 (preference)** `initializer:cycle` keeps its bytes and gives no repair hint. *Default:* keep; a later
  catalogue pass may add an `action` text ("declare an `initialization_hint` on one connection of the cycle").
- **W4-F6 (fact)** The hint holds quantities only, so the registered "liquid" is checked, not imposed. *Default:*
  WO6 asserts that a TP evaluation of the seed state under `cubic.pr-v1` has one phase outside the vapour group
  (`units_v2/routing.py:136`).
- **W4-F7 (fact; WO5)** The seed point is a PR TP flash on five carried components, four exactly zero. *Default:*
  WO5's checks at stream 16 cover it (same intensive state; scale 1.5 only).
- **W4-F8 (preference)** A hint on a reachable connection (acyclic, or a feed outlet) overrides propagation at x0;
  on a feed outlet it may start off the fixed specification, which Newton's first step restores. *Default:* as
  designed, documented in the docstring and the amendment.
- **W4-F9 (preference)** Omitted amounts are `+0.0`; T and P are required. *Default:* as designed. Alternative:
  require every carried amount explicitly (stricter against forgetting one; longer hints).
- **W4-F10 (fact; WO7)** The registration's 300 s is "for the solve"; the route does not expose the solve's own
  time. *Default:* the ledger's `wall_s` is `run_v2_compiled`'s total (compile + solve + certify), stated as such; if
  it exceeds 300 s, the solve alone is measured from the trace before a miss is recorded.

## 8. ADR amendment: needed (one, ADR 0065)

**Why one is needed.** No schema changes, but WO4 gives a member of the frozen v2 revision grammar a meaning on the
public route (a start, a key grammar), adds a catalogue code (ADR 0065 lists its codes under ADR 0058 C3), and reads
ADR 0070 D1 narrowly (W4-F1). Under the rules this is the user's card: ADR 0065 is Accepted, so `wp/W3` merges only
after the amendment is Accepted. The engineer builds on this note meanwhile; the orchestrator inserts the text below
into ADR 0065 after D8 and the code into "New catalogue codes" in one isolated docs commit once the card is signed
(as X08-DA's `52e09a7b`). Smallest form, text:

> **Amendment (card `<id at filing>`, W3-WO4).** *Declared tear seeds on the v2-compiled route.* A material
> connection of a v2 revision whose `initialization_hint` is a non-empty object is a declared tear: the start sets its
> state from the hint before upstream propagation and never overwrites it with its source unit's propagated outlet; a
> revision without one starts byte-identically. The hint's keys are the connection's own rendered variable ids (ADR
> 0062 D7): each carried amount's id (omitted: `+0.0`), `<connection>~T` and `<connection>~P` (both required), read in
> SI as instance parameters are. The seed is (n, ĥ, P), ĥ = Ḣ(T, P, n)/ṁ from a TP point under the connection's method
> with the method's equilibrium candidates on the problem model's `detached()` sibling (D8's Q1.R6 (2) mechanism:
> never compiled, never touching the problem's openings); every amount zero: dormant, ĥ the label `+0.0`, no point.
> The tear is a start only: the solve stays one EO block (LINE07 slice D-S2). A hint the seed cannot represent (not a
> one-substream `h_mass` material connection without attributes) is `construct_unavailable(initialization_hint:
> <connection>, unassigned)`; a key or value it cannot read is `initialization_hint_invalid(<connection>, <key>)`. A
> cycle with no declared tear stays `construct_unavailable(initializer:cycle, F6-WO5)`. The hint is part of the
> revision's `content_hash` and of the v2 configuration source (D3), so replay reproduces the start. ADR 0070 D1
> ("a start is method, not problem") governs starts declared in a solve request; the connection hint is the
> revision's own labelled guess (ADR 0001 D3.1), read as a start and never as a constraint.
> **New catalogue codes** (added): `initialization_hint_invalid`.

## 9. Open questions (each with a default; work proceeds on the default)

| # | Question | Needs | Default |
| --- | --- | --- | --- |
| O1 | Seed in the revision hint (W4-D1) rather than a solve-request member | the user's preference (on the amendment card) | the revision hint |
| O2 | The public name `initialization_hint_invalid` | the user's preference (public name) | as named; listed on the card |
| O3 | Omitted amounts `+0.0` vs every amount required (W4-F9) | the user's preference | `+0.0` |
| O4 | Does EO converge from the registered start (Q7) | a fact (§6 probe) | EO; on a genuine failure, §6's one design-lane question |
| O5 | N of C1 (coverage cases at the step-1 commit) | a fact | at least 270; more if WO2/WO3 descriptors land first (then their cases are in both runs) |
| O6 | Which order WO2/WO3 take their `_start` branches (W4-F3) | the orchestrator's call | after WO4, in WO4's `new`-dict form |

## 10. What this does not establish

That EO converges for Seider (the probe measures it; §3's argument predicts it); that the registered start is good
for any other recycle (W3.1b's hard recycle with a purge will have a non-linear loop and may need the tear iteration
this note does not design); anything about hints on energy connections or multi-substream streams; that the
`initializer:cycle` refusal text helps a user (W4-F5).
