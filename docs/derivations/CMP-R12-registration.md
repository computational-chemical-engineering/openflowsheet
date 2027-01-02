# CMP-R12: a steam cycle against IDAES and TESPy, equilibrium reactors against IDAES

Design lane (`specifier`), 2027-01-01, brief `docs/briefs/CENSUS-R12.md`, rows 1 and 2 of section 6 of
`docs/roadmap/1.0-census-ruling.md` with its Amendment 1 (approved: card `ofs-10-evidence-2`, option A).
**Registered before any other program has run on a registered state.** Machine-readable and governing for every number:
`benchmarks/cmp/r12_registration.json`, written by `docs/derivations/scripts/cmp_r12_reference.py` (`--check`). **Amended: section 15.**

## 0. Authority and scope

- **Authority.** The ruling (pairs, targets, order of work), S03 section 6 and 7.1 (form of the tolerance, order of the rules), S09 and S10 (procedure),
  X13-spec 6.3 and FB04-registration (expectations). No frozen interface and no ADR is touched; nothing in `src/` changes.
- **Scope.** Six cases, eight pairs, three controls. It decides what is compared, with what tolerance, in what order, and when a pair is not comparable.
- **Readers.** The engineer of `docs/briefs/CMP-R12-WO1.md`, who has seen neither the brief nor the ruling, and the `verdict` agent.

## 1. The pairs

| Pair | Case | Other program | Booked as a comparison |
| --- | --- | --- | --- |
| R1-TH-C1-IDAES, R1-TH-C1-TESPy | Rankine cycle, once through | IDAES 2.13.0; TESPy 0.12.4 | on `AGREE` |
| R1-FB-04-IDAES, R1-FB-04-TESPy | steam turbine with a wet outlet | the same two | on `AGREE` |
| R2-EQ3-IDAES, R2-AD2-IDAES | reforming of methane, at 1000 K and adiabatic | IDAES 2.13.0 | on `AGREE` |
| R2-AD1-IDAES | water-gas shift, adiabatic | IDAES 2.13.0 | on `AGREE` |
| R2-EQ4-IDAES | ammonia synthesis at 150 atm with argon | IDAES 2.13.0 | **only after section 8** |

## 2. The cases

**Water (row 1).** IAPWS-95, one component, M = 0.018015268 kg/mol. Every machine is adiabatic and has an isentropic efficiency:
pump W = n (h_s − h_in)/η, turbine W = n η (h_s − h_in), with h_s at the inlet's entropy and the outlet's pressure. Heaters have no
pressure drop; Q = n (h_out − h_in). W and Q are positive when the stream receives them.

| | TH-C1 (`benchmarks/s11/thermal/TH-C1.json`) | FB-04 (`benchmarks/f5/fb04/revision.json`) |
| --- | --- | --- |
| Flow | 1 mol/s (0.018015268 kg/s) | 100 mol/s (1.8015268 kg/s) |
| Path | liquid 318.15 K, 1e4 Pa; pump to 3e6 Pa, η 0.75; heated to 673.15 K; turbine to 1e4 Pa, η 0.85; condensed to saturated liquid | steam 623.15 K, 3e6 Pa; turbine to 7.5e4 Pa, η 0.85 |
| Compared | W_pump, Q_boiler, W_turbine, Q_condenser, efficiency (−W_t − W_p)/Q_b, T after the pump, the turbine and the condenser, vapour fraction β after the turbine | W_turbine, T and β after the turbine |

TH-C1 is not closed: the feed is 0.8 K colder than the condensate. No tool model may close it. Its nine quantities hold seven independent numbers
(the two saturated T are one, the efficiency follows from three others).

**Reactors (row 2).** One vapour phase, Peng-Robinson with Ω_a 0.45724, Ω_b 0.07780, κ of 1976, k_ij = 0, P° = 1e5 Pa, T° = 298.15 K, records of
`benchmarks/x13/components.yaml`. The outlet is the state of least Gibbs energy with the feed's elements; energy: Q = H_out − H_in with formation enthalpies.

| Case | Feed, mol/s | Feed T, P | Outlet | Compared |
| --- | --- | --- | --- | --- |
| EQ3 | CH4 1, H2O 3 (CO, CO2, H2 absent) | 1000 K, 25 bar | 1000 K | five amounts, Q |
| AD2 | CH4 1, H2O 3, H2 0.2 | 1000 K, 25 bar | Q = 0 | five amounts, T |
| AD1 | CO 1, H2O 3 | 600 K, 1 bar | Q = 0 | four amounts, T |
| EQ4 | N2 1, H2 3, Ar 0.1 (NH3 absent) | **600 K**, 15 198 750 Pa | 700 K | four amounts, Q |

X13 registers EQ4 without a feed temperature, because it is a kernel case there. **600 K is fixed here**, different from the outlet so that the feed's own
departure enters Q. At all eight feed and outlet states the cubic has one real root above B (claim), so the tool's "vapour root" and our least-G root are one.

**Why these states.** TH-C1 passes liquid, superheated and wet states and has a power 755 times smaller than its largest duty. FB-04 has a flow other than 1, so a
lost factor n or M shows. EQ3 and AD2 have two reactions and a change of moles; AD2 falls by 163 K, AD1 rises by 226 K, so heat of reaction enters with both signs.
EQ4 has the largest non-ideality and an inert. AD1 is nearly ideal: the weakest case for ln φ, registered because its T carries the heat of reaction alone.

## 3. What each program is, and what it shares with us

Read in the programs' own files: IDAES in `.venv-idaes`; TESPy in the wheel of 0.12.4 (sha256 `711a100c…cca`), unpacked and read, not installed.
Paths below are under `idaes/models/` and `tespy/`.

| | IDAES, water | TESPy, water | IDAES, reactors |
| --- | --- | --- | --- |
| Shared data | the published IAPWS-95 constants and M; not our file | **the same numbers**: our coefficient file was transcribed from CoolProp 8.0.0's fluid data | our nine component records, all of them |
| Shared formulation | the equation IAPWS-95, **less two terms** (below) | the equation IAPWS-95 in full | the Peng-Robinson equation with the same Ω_a, Ω_b and κ (`eos/ceos_common.py`, `func_fw_PR`) |
| Its own | compiled property functions, unit equations, Ipopt | CoolProp's code for the properties, its own unit equations and Newton solver | element balances with Lagrange multipliers (`unit_models/gibbs_reactor.py`); we use a reduced basis and steps that lower G |
| Shared code | none | none: our `thermo/iapws95.py` does not import CoolProp | none; the c_p form `RPP5` and the class `Cubic` are IDAES's, nothing of ours is added |

- **TESPy's water is CoolProp's** (`tools/fluid_properties/wrappers/coolprop.py`, default back end `HEOS`), and so is TH-C1's old reference. It is **not a
  second source for the water properties**. What its two pairs test is the cycle: the unit equations, the connections and the solve.
- **IDAES leaves two terms out.** Its data file `h2o.json` lists 56 residual coefficients, but the expression it evaluates
  (`properties/general_helmholtz/expressions/phi_residual_type02.py`) sums terms 1 to 54, and the two coefficients 55 and 56, the non-analytic terms for the critical region,
  do not occur in the file the compiled library reads (`h2o_expressions_eos.nl`). Its n_39 ends in …743 where the release's value, as CoolProp and `iapws` have it, ends in …734.
  Effect at our states, computed with the terms removed: at most **1.7e-7 tolerance** (1.5e-8 W). So "all sides use IAPWS-95" holds here to 4e-13 relative in every power and duty; near the critical point it would not.
- **IDAES's own `Pump` is another equation.** `add_pump` (`unit_models/pressure_changer.py`) has W = V_out ΔP/η. The registered model is `PressureChanger` with
  `compressor=True` and `ThermodynamicAssumption.isentropic`. TESPy's `Pump` and `Turbine` have our definition (`eta_s_func` in both files).
- IDAES's gas constant is 8.314462618 J/(mol K); ours has the exact 8.31446261815324: 1.8e-11 relative, nothing at these tolerances.

## 4. Expectations and tolerances

**Rule: |ours − tool| ≤ τ for every quantity of the case**, τ = a + r |expected|:

| Kind | a | r | Source |
| --- | --- | --- | --- |
| power, duty | 1e-2 W | 1e-6 | S03 section 6; Amendment 1, row 1 |
| T, water; T, reactors | 1e-4 K; 1e-3 K | 0 | the ruling's targets; a relative part of an absolute temperature means nothing |
| β | 1e-6 | 0 | the W and Q tolerances over n Δh_vap: (1e-2 + 1.6e-2) W / 43 kW = 6e-7 |
| efficiency | 1e-6 | 1e-6 | follows from the powers and the duty: (36 mW + 0.29 × 65 mW) / 54.8 kW = 1.0e-6 |
| amount | 1e-6 of the total feed | 0 | the ruling's target |

| Case | Expected (25 digits in the JSON), tolerance |
| --- | --- |
| TH-C1 | W_pump 72.487406588 ± 0.0101 W; Q_boiler 54 752.497 876 7 ± 0.065 W; W_turbine −15 905.094 362 3 ± 0.026 W; Q_condenser −38 859.164 892 5 ± 0.049 W; efficiency 0.289 166 843 ± 1.3e-6; T_pump 318.488 296 1 K; T_sat 318.956 328 9 K; β 0.901 741 355 |
| FB-04 | W −1 091 880.297 66 ± 1.10 W; T 364.907 998 885 K; β 0.933 093 792 |
| EQ3 | CH4 0.498 008 066, H2O 2.181 541 001, CO 0.185 524 869, CO2 0.316 467 065, H2 1.822 442 867, each ± 4.0e-6 mol/s; Q 102 424.022 ± 0.112 W |
| AD2 | CH4 0.830 740 742, H2O 2.676 740 584, CO 0.015 259 100, CO2 0.154 000 158, H2 0.861 777 932, each ± 4.2e-6 mol/s; T 837.241 952 7 K |
| AD1 | CO 0.106 792 483, H2O 2.106 792 483, CO2 and H2 0.893 207 517, each ± 4.0e-6 mol/s; T 825.950 660 7 K |
| EQ4 | N2 0.578 134 761, H2 1.734 404 282, NH3 0.843 730 478, Ar 0.1, each ± 4.1e-6 mol/s; Q −33 272.504 6 ± 0.043 W |

**Where the expectations come from.** Row 1: IAPWS-95 in full at 40 digits with the functions of `s05_reference.py`. So TH-C1 now has an expectation that is not
CoolProp's; CoolProp's committed values differ from it by at most 1.3e-8 W, and by 4e-12 K after the pump. FB-04 repeats its own 50-digit registration. Row 2: the 50-digit kernel `x13_kernel.py`; the amounts, AD1's and AD2's T and EQ3's Q
equal `x13_reference.json` within 1e-25 or better (claims); EQ4's Q is new.

**Where a tolerance is weak, it says so.** W_pump's 1e-2 W is 1.4e-4 of its value: 1e-6 alone would be 7e-5 W, 1.3e-9 of the boiler duty. The record therefore always gives |Δ|/τ beside the verdict.

## 5. The floor

**Measured on other states.** `cmp_r12_probe_idaes.py` ran IDAES on six states that are not registered (`benchmarks/cmp/r12_probes.json`: two of water, four reactors of the
same kinds), with two settings. Every run converged. Largest distance to the closed form: 1.4e-7 τ for water, 2.5e-5 τ for the reactors (the gas constant
in Q of the ammonia probe). Largest change between the settings: 1.8e-7 τ. Both controls of IDAES behaved as computed: its own `Pump` is off by 20.4 τ on that cycle, the ideal gas by 656 to 51 500 τ. Log: `benchmarks/cmp/r12_probe_idaes.json`. So IDAES can state all four kinds of problem, and a floor of 0.1 τ is within its reach.

**Settings.** `A` is the compared run, `B` the floor run; both are in the JSON. IDAES: Ipopt with tol 1e-8 and 1e-10; constr_viol_tol 1e-6 and 1e-7 (row 1, rows in W and J/mol up to 6e6, where one unit in the last place is 9e-10)
or 1e-8 and 1e-9 (row 2, where a balance row in mol/s must close far below 4e-6). After the initializer `B` multiplies every free variable by 1.01 and 0.99 in turn. Without that step both settings stop at the bits the initializer left,
and the check is void: that happened in the first trial. TESPy: `A` is `solve(mode="design")`; `B` adds `min_iter=10`, `block_solve=False`, `increment_filter=None`, `init_previous=False`, so another algorithm that goes on after its stop is met.
TESPy accepts a residual of 1e-7 of the row's response to relative changes of order one (`tools/global_vars.py`, `solver/problem.py`): at h = 1.9e5 J/kg and 0.018 kg/s that is 0.3 to 1 mW in W_pump, up to 0.1 τ. Its floor must be measured, not assumed.

**Rule.** For every quantity |A − B| ≤ 0.1 τ. If not, in the tool-only commit, τ of that quantity becomes 10 |A − B|, by an amendment of this document made **before** any comparison, and only if the
case's control (section 6) still fails by a factor 3 on some quantity. Otherwise the pair is `NOT_COMPARABLE(reference_accuracy)`.

## 6. Controls: each must end `DISAGREE`

| Control | How | Expected difference, tool minus expectation (size in τ) |
| --- | --- | --- |
| **C-IF97**, TESPy | TH-C1 and FB-04 with the fluid `IF97::water`, CoolProp's IF97 back end | TH-C1: W_turbine +0.669 W (26), Q_condenser +1.522 W (31), T_sat +1.22 mK (12), β −4.36e-5 (44). FB-04: W +18.55 W (17), T −0.21 mK (2.1), β +6.57e-6 (6.6) |
| **C-IF97**, IDAES | IDAES has no IF97 that we found (no `*.py` file of the package contains the string), so the classifier gets the IF97 numbers in the place of ours, against IDAES's records of TH-C1 and FB-04 | IF97's forward equations, and the sign turned because IF97 stands for ours. TH-C1: W_turbine −0.9014 W (35), Q_condenser −1.290 W (26), T_sat −1.22 mK (12), β +3.82e-5 (38), Q_boiler +2.119 W (33). FB-04: W −15.34 W (14), T +0.21 mK (2.1), β −5.79e-6 (5.8) |
| **C-PUMP**, IDAES | TH-C1 with IDAES's own `Pump` | W_pump −0.038 69 W (3.8); V_out taken at the isentropic model's outlet, which on the probe was right to 0.014 τ |
| **C-PHI**, IDAES | the four reactors with IDAES's class `Ideal` in the place of `Cubic`: ln φ and the departure enthalpy dropped | largest change of an amount: EQ3 H2 +0.009 771 (2440), AD2 H2 +0.003 400 (809), AD1 CO +1.185e-4 (30), EQ4 H2 +0.060 48 (14 800); and EQ3 Q +66.0 W (587), AD2 T −1.496 K (1500), AD1 T +0.324 K (324), EQ4 Q +2975 W (68 800) |

- Two sets of IF97 sizes, both in the JSON. TESPy finds the isentropic state from s(h, p) and then h(p, s) (`wrappers/coolprop.py`, `isentropic`), and for a wet state CoolProp's IF97 back end gives an h(p, s) that is 15 J/kg (TH-C1) from the lever rule between its own saturated values.
  So the sizes along TESPy's calls differ from those of the forward equations by up to 26 %. For TH-C1's W_pump, Q_boiler, efficiency and T_pump no size is asserted in TESPy.
- C-IF97 is weakest in FB-04 (14 and 17 τ) and invisible in W_pump (0.06 τ). C-PUMP is what guards the pump.
- **An `AGREE` on a control stops the package**: the comparison cannot see what it exists to see, and this document is wrong. A control that is `NOT_COMPARABLE` makes that tool's pairs on the same case `NOT_COMPARABLE(control)`.

## 7. Procedure and rules

**Order, one commit each:** (1) this registration; (2) the tool-only run: both settings and all controls on the registered states, records committed, and no difference to an expectation or to our values computed, printed or looked at;
(3) an amendment, if the floor asks for it; (4) our values and the comparison.

**Rules per pair, in this order; the first that applies decides.** Rules 0 to 2d read tool records only. The classifier recomputes each from the raw numbers.

| Rule | Condition | Class |
| --- | --- | --- |
| 0 | the tool cannot state the case with the models of section 3 | `NOT_COMPARABLE(capability: …)` |
| 1 | the environment's fingerprint is not that of `docs/reference-environments.md` | `NOT_COMPARABLE(access: …)` |
| 2 | not converged. IDAES: 0 degrees of freedom and "Optimal Solution Found". TESPy: `status == 0`; its `converged` also accepts 1, "some results violate physical limits" | `NOT_COMPARABLE(no_convergence)` |
| 2c | a specification read back from the tool's record is off: a flow by 1e-12 relative, a pressure by 1e-3 Pa, a given T by 2e-5 K, a machine's power by more than 0.1 τ from the one recomputed with the registered η and the tool's own h_in and h_s, the condensate's n (h − h_liq,sat) by 4e-3 W, an adiabatic Q by 1e-3 W | `NOT_COMPARABLE(semantics: …)` |
| 2d | a balance or the floor fails: energy by 1e-3 W (FB-04: 0.1 W); an element by 1e-7 of the total feed; \|Σ ν_i g_i\|/(RT) of every independent reaction, from the tool's own g_i, by 1e-7; \|A − B\| > 0.1 τ | `NOT_COMPARABLE(reference_accuracy: …)` |
| 3 | ours is not `CONVERGED` and accepted by its own verifier, or is more than 0.1 τ from the expectation | `NOT_COMPARABLE(ours_not_verified)`, and a finding |
| 4 | every quantity within τ | `AGREE`, otherwise `DISAGREE` |

Each threshold of 2c and 2d moves no compared quantity by more than 0.1 τ: 2e-5 K is 2.5 mW of EQ4's Q (0.06 τ) and 1.5 mW of TH-C1's Q_boiler (feed, c_p 75 J/(mol K)); 4e-3 W is 0.08 τ of Q_condenser;
1e-3 W over about 150 W/K at the outlets of AD1 and AD2 is 7e-6 K. An efficiency is checked as a power, because TESPy's stop allows 1e-5 relative in the pump's small h_s − h_in. In C-IF97 h_s is the back end's own h(p, s).
**Controls** run at `A` and `B` and pass rules 0 to 2d too, each against its own model. Two checks are left out, because they would catch the planted error first and hide it: the pump's power of rule 2c in C-PUMP, and rule 3 in C-IF97 for IDAES, where the IF97 numbers stand in the place of ours.

**Starts.** IDAES: each unit's own initializer in the order of the flow; reactors from 0.5 mol/s of every reacting species at the given or the feed's T. TESPy: its own starting values; if that ends without convergence, once more with `h0` of 2e5 J/kg for liquid, 3.2e6 for steam
and 2.4e6 for the wet outlet. Nothing else is tried. A state that does not converge is recorded, not tuned.

**A `DISAGREE`** goes to the `verdict` agent with the full table (quantity, ours, tool, expectation, τ, ratio). No setting, tolerance or model is changed after step 4 has begun.

## 8. EQ4: what must be built before its pair is booked

EQ4 is tested on the kernel only (`tests/x13/test_x13_kernel.py`, A4); no test solves it as `std.gibbs_reactor` from a revision, and the census has it as `unsure`, route `kernel`. Needed: one test in
`tests/x13/test_x13_units.py` that solves `document("std.gibbs_reactor", …)` with the feed of section 2 at 600 K and 15 198 750 Pa and the outlet at 700 K. It asserts `CONVERGED`, `VERIFIED`, the amounts within 3.1e-8 mol/s (X13.A12's bound) and Q within 4e-3 W of −33 272.504 624 W (0.1 τ).
No source code changes: on trial our side ended `CONVERGED` and `VERIFIED`, amounts within 1e-14 mol/s, Q −33 272.504 624 W. Then the census row becomes `counted`, route `revision`.

## 9. TESPy's environment

`spikes/references/tespy-requirements.in` holds `tespy==0.12.4` and `coolprop==8.0.0`; the lock is compiled with hashes, as BioSTEAM's was (`docs/reference-environments.md` section 9), for Python 3.13 on x86_64-manylinux_2_28, and installed with `--require-hashes` into `.venv-tespy`
(git-ignored) by a new branch `tespy` of `scripts/build-reference-envs.sh`. CoolProp is pinned because TESPy asks only for 8.0.0 or later. Licence: MIT (`LICENSE` in the wheel; CoolProp is MIT too); nothing is redistributed. TESPy needs Python 3.11 or later. Its optional `iapws` engine (GPL-3) is not
used: the expectation already comes from the formulation itself, and a second engine has a second floor.

## 10. Assertions

| Id | Assertion | Tolerance and its argument |
| --- | --- | --- |
| CMP.A1 | `cmp_r12_reference.py --check` exits 0, with 170 claims. It exits 2 without CoolProp 8.0.0, never 0 | byte for byte |
| CMP.A2 | The tool scripts read `r12_inputs.json` and `r12_probes.json` only, import nothing of `openflowsheet`, and contain neither `r12_registration` nor the path of an expectation (`x13_reference`, `thermal_reference`, `fb04/reference`) | string scan, with a mutated copy that must fail |
| CMP.A3 | The code that solves the registered states first solves the probes: IDAES all six, TESPy PROBE-W1 and W2, within 0.1 τ of the closed forms; each probe's control within 0.1 τ of its own closed form | IDAES measured 2.5e-5 τ; a wrong mapping errs by 3.8 τ (pump) or more |
| CMP.A4 | `.venv-tespy` built twice gives one fingerprint; every record carries its tool's | equal |
| CMP.A5 | The registration commit is an ancestor of the tool-only commit, and that of the first commit that holds `comparison.json`. Between them `r12_registration.json` changes only by an amendment of this document | exact; without history the test refuses |
| CMP.A6 | Every registered record passes rules 0 to 2d, or is `NOT_COMPARABLE` with the rule and the number | section 7 |
| CMP.A7 | Ours within 0.1 τ of the expectation, in all six cases | today's tests hold TH-C1's powers, duty and β to 1e-7, FB-04 to 1e-9, the reactors to 3.1e-8 to 1e-7 mol/s and 1e-4 K: all at or below 0.1 τ. TH-C1's temperatures and Q_condenser have no test yet |
| CMP.A8 | The class of each of the eight pairs by rule 4, each with its largest \|Δ\|/τ | τ of section 4 |
| CMP.A9 | C-IF97, C-PUMP and C-PHI end `DISAGREE`, and each difference listed in section 6 is met within 5 % of itself or 0.1 τ, whichever is larger | the sizes do not come from the tool under test. 5 % is above the floor of 0.1 τ for every size over 2 τ, and below the 13 to 26 % that separate the two IF97 paths in W, Q and β |
| CMP.A10 | The classifier on mutated copies: each threshold of rules 2c, 2d and 4 at 0.5 and 2 times itself gives the expected class; a record with one value `nan` fails rule 2 | exact |
| CMP.A11 | `comparison.json` recomputed from the committed records is byte-identical; no test runs a tool | exact; floats from a live solve of ours are compared by class only (S03 19.1) |
| CMP.A12 | EQ4 as a unit (section 8) | 3.1e-8 mol/s; 4e-3 W; ln φ dropped errs by 2975 W |
| CMP.A13 | Census: one comparison per `AGREE`, EQ4 counted. If all eight agree: 8 more comparisons, all on real components, and the families "thermal and power" and "reactors" have their first | exact; another count is a finding, not adjusted |

## 11. What has been seen (exposure)

- **TH-C1 is not blind for the water properties.** CoolProp's own answers have been in `benchmarks/s11/thermal_reference.yaml` since S11, and TESPy calls CoolProp. Its answer can be foretold to 1e-8 W if its network solve is right.
- For this document CoolProp's IF97 back end was evaluated at the states of TH-C1 and FB-04, for the sizes of C-IF97, by the forward equations and by TESPy's own sequence of calls. TESPy's control run uses the same back end, so that control tests the harness, not CoolProp.
- IDAES was run on the six probes only, TESPy not at all. Our side was run on EQ4. No tool's answer for a registered state has been computed or seen, apart from the first point.
- The first trial of IDAES had settings `A` and `B` without the displacement and the T bound at 1000 K, which is EQ3's and AD2's own temperature; both were changed here before any registered run.

## 12. What this does not establish

- No agreement. Any pair may end `DISAGREE` or `NOT_COMPARABLE`; the counts then fall, and it is reported.
- **Not a check of the water properties by a second source** in the TESPy pairs, and in the IDAES pairs only of the code, since both evaluate one published equation with one set of constants.
- **Not a check of any reaction datum**: IDAES takes our records, so a wrong s° or h° passes. X13-spec 6.2 compares the equilibrium constants with published ones.
- Not validation: no plant, laboratory or textbook value enters. Peng-Robinson with k_ij = 0 is off by 4 % at 100 atm and 8 % at 200 atm for ammonia (X13-spec 12).
- Nothing about condensing reactors, several phases, traces, the critical region of water, recycles or pressure drop, and nothing about IDAES's or TESPy's answers with their default models.
- The probes show that IDAES can state these kinds of problem, not that it converges at the registered states.

## 13. Open questions (each has a default; none blocks the work order)

| # | Question | Kind | Default |
| --- | --- | --- | --- |
| Q1 | TESPy's floor | needs a fact: runs A and B | section 5's rule |
| Q2 | Is 1e-2 W too wide for W_pump? 1e-3 W would make C-PUMP 36 τ | needs a fact: TESPy's floor there | keep S03's 1e-2 W, which was approved, and report \|Δ\|/τ |
| Q3 | Does TESPy's IF97 back end return all properties its network asks for? | needs a fact: the control run | if it does not run, C-IF97 is judged for TESPy by substitution, as for IDAES, and the record says so |
| Q4 | Do the two TESPy pairs count as independent, given CoolProp's water? | the user's preference; the ruling counts them | they count, with the sentence "TESPy's water is CoolProp's, whose constants we share" wherever the count is given |

## 14. Decisions and findings

**Decisions** (register numbers are given at the merge). *T without a relative part*; rejected: S03's 1e-6 |T|, 0.3 mK at 319 K, where C-IF97 on T_sat is 1.2 mK. *TH-C1's expectation from the formulation at 40 digits*; rejected: CoolProp's committed values, which are TESPy's own.
*Isentropic `PressureChanger` for IDAES's pump, its `Pump` as a control*; rejected: `Pump` as the model, a different equation by 3.8 τ. *EQ4's feed at 600 K*; rejected: 700 K, which leaves the feed's enthalpy untested. *C-IF97 by substitution for IDAES*; rejected: no control on the IDAES pairs of row 1 for the property method.

**Findings for other documents** (not changed here). F1: the ruling's argument for row 1, "all sides use IAPWS-95, so only solver error remains", is true only away from the critical point, because IDAES leaves out two terms; row 11 must check its states. F2: the ruling's C-PHI size, 0.0098 mol/s, is EQ3's;
AD1's is 1.2e-4 mol/s, still 30 τ. F3: every later row with an IDAES pump must name the thermodynamic assumption. F4: `tests/test_generator_checks.py` fails on this branch without this document, because `scripts/case_census.py` has a `--check` and is not listed; the work order lists it. F5: `s11_thermal_reference.py` says that TH-C1's expectation is CoolProp's; the value in `r12_registration.json` may replace it.

## 15. Amendment 1 (2027-01-01), before any comparison

**It holds wherever it differs from sections 5 to 7, 10 and 13; nothing else changes.** Brief `docs/briefs/CMP-R12-AM1.md`; input `docs/CMP_R12_DECISIONS.md` ("Part C", "Q-1") and the tool-only run `4402c07e3`.
Read for it: rules 2c and 2d, |A − B| and the residual histories of the records, and the probes. No difference between a tool's number for a registered state and an expectation or a value of ours was computed, printed or seen.
`r12_inputs.json` and `r12_probes.json` keep their bytes and the tool scripts do not change, so **no new tool run is needed**. All new numbers are in `r12_registration.json` (`rule_limits`, `given_temperature_read_back_K_in_C-IF97-TESPy`, `first_residual_of_TESPy_B_above`).

### A1.1 Rule 2c in C-IF97 for TESPy (Q-1): option (a), stated in T

**Rule.** In this control a given T is checked as |T_record − (T_given + d)| ≤ 5e-6 K, where T_given + d is IF97's own T(p, h(p, T_given)), computed by the generator from CoolProp's IF97 back end and not taken from a record:

| | TH-C1 feed | TH-C1 boiler outlet | FB-04 inlet |
| --- | --- | --- | --- |
| d, mK | +12.9562 | +0.250 973 | −0.330 104 |
| 5e-6 K as an enthalpy, J/kg | 0.021 | 0.011 | 0.012 |

- **Why the old reading is wrong.** TESPy holds a given T as h = h(p, T). IF97 has a separate equation for T(p, h). The release (IAPWS R7-97(2012), Eq. 12 and Table 23) gives its distance from the basic equation: region 1, 25 mK tolerated, 13.4 mK root mean square, 23.6 mK at most;
  subregion 2a, 10, 2.9 and 9.3 mK. So a correct run on IF97 fails the old rule at all three states, and that failure says nothing about the run.
- **What the control must show:** that another property method *inside the tool* reaches the record and is then seen with the sizes of section 6. Rule 2c must therefore confirm two things: the registered T was given, and IF97 answered. This form does both: a control that ran on `water` by mistake has d = 0 and misses by 50 to 2590 limits.
  The record's own `h_at_given_T` cannot show it. TESPy sets h by that same call, so the difference is 0.0 whichever fluid ran; it is not used.
- **The pairs keep T_given.** There T(p, h) inverts the same equation, and reading h instead would remove the one check that sees the error of CoolProp's inverse function (9.5e-8 K at TH-C1's feed).
- **The sizes of section 6 stand.** They were computed from h(p, T_given), as TESPy holds it. With T(p, h) = T_given instead, no listed size would move by more than 5 % (claim; the most is 3.4 %, β of FB-04).
- **Only the quantities listed in `controls.C-IF97-TESPy` count for this control's `DISAGREE`.** T after the pump is read by the region 1 equation, whose 13.4 mK is 134 τ: it would make any IF97 run disagree by itself. It, W_pump, Q_boiler and the efficiency are reported without a judgement.
- **Rejected.** (a) in h, with the generator's h(p, T_given): the same check with a second limit to keep. (b) Substitution shows that the classifier sees IF97's numbers, not that the tool's run carries its property method into the record; it was the default for a back end that does not run, and this one runs. (c) As registered: two pairs would fall by a check that no correct control can meet. That (a) keeps the pairs is not a reason for it.

### A1.2 TESPy's floor (R 13 Q1)

- **|A − B| = 0 is a valid answer to what section 5 asks, the error of the iteration.** `B` starts away from the solution (first scaled residual 0.23 in TH-C1, 0.014 in FB-04; TESPy stops at 1e-7), solves all equations at once, goes on to ten iterations and ends at 5e-17; `A` solves block by block. Both end at the same bits. The estimate of up to 0.1 τ in section 5 is not met.
- **It does not hold the error of the property functions**, because `A` and `B` make the same calls. That number exists already: on the probes TESPy is at most 8.6e-4 τ from the closed form (W_turbine of PROBE-W2; 6.9e-4 τ in T after the pump of PROBE-W1). No other number is needed before part D, and no τ changes.
- **Added to rule 2d:** if |A − B| is 0 in every quantity, TESPy's `B` must have at least 10 entries in `residual_history` and a first one above 1e-3 (10⁴ times the stop, 14 times below the smallest seen); otherwise `NOT_COMPARABLE(reference_accuracy: void floor)`. It can happen: PROBE-W2's `B` begins at 0.0.
- `comparison.json` gives both numbers per tool as its floor: the largest |A − B|/τ and the largest distance on the probes.

### A1.3 Limits of rules 2c and 2d that were too wide

Section 7 says that each threshold moves no compared quantity by more than 0.1 τ. That was prose, and it is false for five of them. They are tightened; none is widened. The generator now computes the effect of every limit and refuses above 0.1 τ.

| Limit | Old | New | Old effect, τ | New effect, τ | Largest in the records |
| --- | --- | --- | --- | --- | --- |
| given T | 2e-5 K | **5e-6 K** | 0.20 (T after the pump), 0.18 (Q of EQ4) | 0.050 | 9.5e-8 K |
| power of a machine | 0.1 τ | **0.05 τ** | 0.13 (T after the pump) | 0.067 | 4.2e-10 τ |
| saturation of the condensate | 4e-3 W | **5e-4 W** | 0.53 (its T, if subcooled) | 0.066 | 0 |
| energy, TH-C1 | 1e-3 W | **5e-4 W** | 0.13 (T after the pump) | 0.067 | 7.5e-12 W |
| element, of the total feed | 1e-7 | **1e-8** | 0.68 (Q of EQ3), 0.55 (T of AD1) | 0.068 | 2.9e-16 |

Every record of a pair passes the old and the new limits, the nearest at 0.019 of its limit, so the change decides no class. With A1.1 both TESPy controls pass rules 0 to 2d too. The classifier reads the limits from `rule_limits`.

### A1.4 Assertions and open questions

- **CMP.A1**: 196 claims in the place of 170. **CMP.A6**: with the rules of this amendment. **CMP.A9**: C-IF97 of TESPy is judged on its listed quantities only.
- **CMP.A10** takes every limit from `rule_limits` and has two more mutated copies: C-IF97 of TESPy with T_record = T_given must fail rule 2c, and a `B` of TESPy that equals `A` and begins at residual 0.0 must fail rule 2d.
- **Section 13.** Q1 and Q3 are closed (Q3: the back end returns every property, so the control is judged in the tool). Q2: both tools' floors in W_pump are below 1e-7 τ, so 1e-3 W could be met, but S03's approved 1e-2 W stays; |Δ|/τ ≤ 0.1 in the record is the stricter test. Q4 is unchanged.
- **Not established here:** that any pair agrees, or that C-IF97 disagrees. Neither has been computed.

Correction to section 3 (2027-01-01, review N2): FB-04 is one turbine, so TESPy's two pairs test the cycle and the turbine, not the cycle alone.
Correction to section 11 (2027-01-01, review N3): "foretold to 1e-8 W" holds for s(T, p) only; TESPy takes s(h, p), and its W_pump is 9.6e-6 W off (review, section 4).
