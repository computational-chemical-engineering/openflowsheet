# X27: detailed external models as units of a steady version 2 flowsheet

Design note, 2027-01-01, branch `wp/X27`, design lane (`architect`). Status: proposed; ADR 0084 (draft) holds the decisions. Brief: `docs/briefs/X27-DESIGN.md`, with eight additions from the
coordinator of the same day. **Revision 1, 2027-01-01,** after the check DC1 (`docs/reviews/X27-DC1.md`): the list is section 15. Grades: **run** (measured here, `docs/design/prototypes/x27/`), **read** (this repository, or the FMI text), **inferred**.

## 1. Problem and scope
A detailed model written in any tool becomes a unit of a version 2 steady flowsheet on `h_mass`. It is solved inside recycles by the flowsheet's Newton, verified, recorded, and replayed without the model.

**In scope:** a neutral contract and its specification for authors; the path into the compiler; one or more material inlets and outlets, at most one duty; parameters; derivatives; a child process that stays
alive; record and replay; a test kit and a template; a separate pymrm adapter; FMI import.
**Out of scope:** dynamic runs (ADR 0083 D8 stays as it is); solids and charged species; an outlet in the two-phase region of one pure component (T and P do not fix its enthalpy); version 1 revisions and the
coordinate `T`; CAPE-OPEN (X15). The route of ADR 0034 (`revision_coupled`) is not changed: its results and replays keep their identity.

## 2. Invariants
- I1. A flowsheet without an external unit gives the same `model_version`, `state_sha256`, certificate and bundle, bit for bit (F0).
- I2. A residual and its derivative describe one function: within a run the model is a function of its inputs, by an exact-input cache. No coordinate is rounded before a call.
- I3. The material balance of the unit closes to the tolerance of every other unit (3.1e-8 mol/s, `verify/kind_tolerance.py`), whatever the model's own defect, its derivatives and the lengths of Newton's steps are.
- I4. No enthalpy and no reference state crosses the border. The flowsheet computes each enthalpy and the duty with its own property method.
- I5. Nothing in a revision starts a program. Only an installed or locally registered model can be called.
- I6. SI units everywhere: mol/s, K, Pa, W; heat is positive into the unit.
- I7. The core knows no tool. Everything that names pymrm or FMI is in a separate package.

## 3. Decisions
| # | Decision | Rejected, and why |
| --- | --- | --- |
| D1 | **One process protocol, `ofs-unit-v1`:** JSON lines over stdin and stdout of a child that stays alive, beside a JSON description of the model. In `execution.class` it is `external_process`. | In-process Python: a crash, global state, threads and another tool's pins then share the solver's process, and other languages need a second path. The overhead is small: 0.11 ms per call, 0.93 ms with a 24 by 24 Jacobian, against 171 ms to start a child (run). One child per evaluation: the start would cost 10 times a 0.015 s solve. |
| D2 | **The unit is one core class, `ExternalUnit`,** built from the description. A model is registered as a `unit_model` descriptor by a plugin. | A unit class per model: every author would write compiler code. |
| D3 | **The rows are in the flowsheet's Newton** (section 5). The block takes n, T, P and parameters; the answer is projected (D4); **all m C flow rows are the model's**, and the balances follow from the projection (5.2) and the opening rule (5.3). | The outer Broyden iteration of ADR 0034: one whole flowsheet solve per outer step, one extent, one outlet. Balance rows, in four forms: section 5.1. |
| D4 | **Projection by relative correction:** n_jc = f_jc (1 + a_c·λ), closed in its values and in its derivative. | Least squares in mol/s: it can make a trace flow negative. Extents as unknowns: they need the reactions, which a detailed model need not have. Element rows alone: the whole defect lands on the pivot components, which may be traces. |
| D5 | **Two thermal modes.** `temperature`: the model's T holds and the duty is computed. `duty`: the duty holds (0 if adiabatic) and one common shift θ of the outlet temperatures is an unknown. | Always the model's T: an adiabatic unit then got a duty of 1.8 to 5.0 kW at a fresh feed of 4.1 mol/s, and outlets 4 to 30 K off (run). |
| D6 | **The tolerance of a model row follows the declared repeatability ε,** and the scale of the row follows its tolerance. No change to the Newton core. | The kind tolerances: 0 of 60 solves converged at ε = 1e-6 (run). Kind scales: 55 of 60, and up to three times the iterations (run). An allowance in the line search: 60 of 60, but it changes the core and needed 184 calls against 54 in the stiffest loop (run). |
| D7 | **Derivatives:** the model's own, else forward differences by the flowsheet. No fall-back to an outer iteration. | A secant matrix inside Newton: see section 7. |
| D8 | **Record every distinct call; replay serves the record.** The run is R3. | Running the model again on replay: it needs the tool (ADR 0034 D6 decided the same). |
| D9 | **Optimisation stays refused** until WO11, which admits models of level 3 only. | Admission on a declaration alone: the KKT test (`TAU_KKT` 1e-6) is only as good as the derivatives. |
| D10 | **FMI import is the first standard format,** as a separate adapter that speaks D1's protocol. It is not the contract itself (section 10). | FMI as the contract: it has no material port, no component, no balance and no range of validity. |

## 4. The contract

### 4.1 The description, `external-unit.json` (schema `external-unit-v1`, closed objects)
| Member | Content |
| --- | --- |
| `format`, `id`, `version`, `title`, `level` | `id` is `<namespace>.<name>`; `level` is `connects`, `efficient` or `optimisation`: a claim that the kit checks |
| `command` | argument list, relative to the package; `{python}` is the interpreter of the environment that the registration names |
| `files` | every code and data file; its SHA-256 enters the identity (`modules` of the descriptor) |
| `components` | `[{name, formula}]` the model knows. The flowsheet's components map to them in the instance's `component_map`; an unmapped flowing component is refused `external_component_unknown(<unit>, <c>)` |
| `ports` | `{name, kind: material or energy, direction, presence: required or optional, zero_flow: accepted or refused, pressure: given or returned}` |
| `thermal` | `temperature` or `duty`; in mode `duty`, `duty_input: true` when the model takes Q as an input |
| `conserves` | `elements`, `components`, `{reactions: [...]}` or `mass` (only for components without a formula; it carries a limitation) |
| `parameters` | `{name, quantity_kind, default or null, movable: bool, integer: bool, data_range, call_range}`. A movable one is a real number |
| `constant_sets` | `[{id, note, misfit: {measure, value, unit, data}, file}]`, or absent |
| `ranges` | two lists, `data` and `call`, of `{quantity, min, max}`. `quantity` is `<port>.T`, `.P`, `.n_total`, `.x.<c>`, a ratio `<port>.n.<a>/<port>.n.<b>`, or a parameter |
| `nominal` | per port a total flow; per input an optional `typical` value for differences |
| `repeatability` | ε: the largest relative change of an outlet when the same question is asked again in any order, or an input moves by less than 1e-9 relative. At most 1e-4 |
| `element_defect` | the bound δ, default 1e-5, at most 1e-4 |
| `derivatives` | `{method: exact, approximate or none, inputs: all or a list}` |
| `grid_error` | `{quantity, value, unit, how}`: a statement, printed in the certificate; `null` is allowed at level `connects` |
| `time` | `{typical_s, limit_s}`; default limit 60 s per call, 120 s for the start |
| `reports` | scalars that the model also gives (peak temperature, its own duty); recorded, never used in a row |

### 4.2 The messages
One request line, one answer line, in order. Numbers are JSON numbers in shortest round-trip form; NaN and infinity are not allowed; `null` means "not defined". The child writes nothing else to stdout.
1. `hello {protocol}` gives `{protocol, description_sha256, fingerprint: {<name>: <version>}}`. Another description or protocol ends the run: `external_environment_changed`.
2. `open {ports, components, molar_masses, settings, constants}` gives `{status, problems, inputs, outputs}`. This is CAPE-OPEN's "validate". `ports` lists the **connected** ports only; `settings` are the parameters
   that do not move; `constants` is the chosen set. `inputs` and `outputs` are the ordered names of the vectors u and y.
3. `calculate {id, u}` gives `{id, status, y, reports}`.
4. `linearize {id, u}` gives the same and `J`, rows as `outputs`, columns as `inputs`; a column that is not offered is `null`.
5. `close`. End of file on stdin means the same, and the child must then end.

`status` is `ok`, `out_of_range` (with `quantity`), `not_converged` or `failed` (with a sentence). Order of u: per connected inlet n by component, T, P; per outlet of which the pressure is an input, its P; Q when
`duty_input`; the movable parameters. Order of y: per outlet n by component, T; then each returned pressure.

### 4.3 The rules of a model
- R1. **Cold.** The answer depends on u and on `open` only. A start from the previous solution is not allowed in `calculate`. Inside one `linearize`, disturbed solves may start from the solution at u.
- R2. **Flows** of outlets are 0 or positive, and the conserved sums agree with the inlets within δ (4.4).
- R3. **Zero flow** is a value: a port that accepts it gets n = 0 with T = `null`, and its P. The model must not use T there.
- R4. **A missing stream is a case of its own.** An optional port that is not connected is not in `open`, and has no numbers in u. A model that treats "no sweep" as "sweep of zero" says so itself. The absence is part of the
  unit's structure, so `model_version` shows it; a zero flow is a state and does not.
- R5. **Zero total feed** never reaches the model: the flowsheet answers (section 5.4). Between 0 and the lower `call` range of `n_total` the state is refused.
- R6. **Pressure at a named end.** Each port gives or returns its pressure. The number of returned pressures equals the number of outlets, or the description is refused `external_pressure_count(<unit>)`. A model that takes its
  outlet pressure and computes the inlet's is thus allowed: its row fixes the outlet pressure through Newton.
- R7. **Two ranges.** Outside `call` the host does not call: a trial state is refused as `DomainError`, so the solver shortens its step. Outside `data` the model is called, and the solution carries the notice
  `external_data_range_left(<unit>, <quantity>, <value>, <limit>)`.
- R8. **Alternative constants.** Where a fit is not unique, each set has an id and its misfit. The instance names one; there is no silent default when there are two or more. The run, the certificate and the record name the set and its misfit.

### 4.4 Levels; every requirement has a check in the kit
| Level | Requirement | Check |
| --- | --- | --- |
| `connects` | K1 the description is valid and R6 holds | schema and count |
| | K2 finite answers, R2 at 50 points of the `call` range (Sobol, seed 1) | the three limits of 5.2 at each; the largest correction and its component are printed; an `ok` at 95 % or more |
| | K3 repeatability: A, B, A in one process, then A in a new process | largest relative change ≤ ε |
| | K4 smoothness: 20 points at relative distance 1e-9 to 1e-7 from A | change beyond the linear part ≤ ε |
| | K5 zero flow of each port that accepts it; each optional port absent | status `ok`; the absent port is not in the answer |
| | K6 a point outside `call`, a wrong setting, an end of file | `out_of_range` or a problem in words; the child ends within 2 s |
| `efficient` | K7 A, B, A bit-equal on one machine; ε ≤ 1e-6; δ ≤ 1e-6 | equality of bytes |
| | K8 median ≤ 1 s and worst ≤ 10 s per call; one start ≤ 30 s for all calls | clock, one core |
| | K9 `grid_error` is given, and two grids reproduce it | within a factor 2 |
| `optimisation` | K10 `derivatives.method: exact` for all inputs and movable parameters | against central differences at 10 points, step 2 ε^(1/3) typical; scaled error ≤ max(1e-5, 10 ε^(2/3)) |
| | K11 ε ≤ 1e-8 | as K3, K4 |

"Scaled": an output by its `nominal`, an input by max(its value, its typical value). The kit runs without a flowsheet and without the tool of any adapter.

### 4.5 Derivatives from a converged model
At the solution R(y, u) = 0: dy/du = -(R_y)⁻¹ R_u, one factorisation and one linear solve per input (or one adjoint solve per output). **A converged Newton iteration does not show that R_y is right:** a wrong or partly
numerical Jacobian still converges to the right y, but its error goes into dy/du at first order. K10 therefore compares with differences of the *solutions*, which do not use R_y.

## 5. The unit in the compiler
Notation: inlets k = 1..K, outlets j = 1..m, components c = 1..C, conserved rows A (r by C, full row rank on the carried components, exact rationals, `reaction.structure.echelon`), f the model's answer.

### 5.1 Variables and rows
Owned variables: `x[T_in[k]]`; `x[T_out[j]]`; `x[par[<name>]]` per movable parameter; `Q[duty]` (or the connected energy variable); in mode `duty` also θ = `x[shift]` (temperature).
| Row | Equation | Tolerance |
| --- | --- | --- |
| `ext_Tin[k]` | T_in,k = T of the point at (ĥ_k, P_k, n_k) | kind |
| `ext_par[<name>]` | x[par] = p. p is the instance's value, or a signal's (ADR 0065 D10), so specifications and controllers move it with no new construct | kind |
| `ext_n[j][c]`, every outlet and every component | n_jc - p_jc(u) = 0 | τ |
| `ext_T[j]` | T_out,j - f_T,j(u) - θ = 0 (without θ in mode `temperature`) | τ |
| `ext_P[i]`, one per returned pressure | P_i - f_P,i(u) = 0 | τ |
| `ext_h[j]` | ṁ_j ĥ_j - Ḣ(n_j, T_out,j, P_j) = 0, a point at (T, P) as `std.pfr`'s `iso` | kind |
| `ext_energy` | Q + Σ_k ṁ_k ĥ_k - Σ_j ṁ_j ĥ_j = 0 | kind |

**Count:** mode `temperature`: outlet slots m(C + 2), owned K + m + N_par + 1 (Q); rows K + N_par + mC + m + m + m + 1. They are equal when Q is free. In mode `duty` θ adds one unknown, and the specification of Q (0 if adiabatic), or
the unit at the other end of a connected duty, closes it. **Rank:** the flow rows are [-dp | I] in (u, n), so they are independent at every state, whatever flows are zero.

**Why no balance row.** Newton keeps a flow on its bound 0 only when a row of its own says so bit for bit (`_released`, `numerics/newton.py`); n_jc - 0 = 0 is such a row, a balance over flowing components is not. So each flow needs its own row. Rejected:
- *r balance rows in place of the rows of r pivots* (Revision 0): `BOUND_BLOCKED`, or a residue of 1e-16 mol/s where the model says 0, in five of DC1's seven cases.
- *Pivots chosen per state or per outlet:* the row set then changes inside an attempt, or a pivot reaches 0 within it. A stream of pure CO2 has fewer flowing components than rows, so a pivot at zero cannot be avoided.
- *Balances as an added convergence test:* it changes the Newton core, and it forces steps at a state within the tolerances, where the model's repeatability decides the line search (inferred; compare the kind tolerances, 0 of 60 converged).
- *λ as r unknowns beside r balance rows:* an element that is absent gives a zero column, thus a singular Jacobian.

**What is lost:** the solver no longer tests the balances itself. Claim 4 and the opening rule (5.3) replace that test, and the certificate checks the result (section 9). In 400 rough starts the two row sets converged equally often (199 and 198; 273 and 273 with the opening rule).

### 5.2 The projection
Reference code for WO3: `project`, `d_project` and `least` in `docs/design/prototypes/x27/fix1.py`. b = A Σ_k n_k, and dn_i is the change of Σ_k n_k with input i (0 for T, P and parameters).
0. **Clean.** A flow |f_jc| ≤ 1e-13 Σ f is the roundoff of the model and becomes exactly 0. A flow below -1e-13 Σ f is refused: `external_negative_flow(<unit>, <outlet>, <component>, <value>)` (R2). F_c = Σ_j f_jc after that.
1. **Values.** s_c = √F_c. v is the smallest solution of A diag(s) v = b - A F, and q_c = s_c v_c. Then p_jc = f_jc w_c with w_c = 1 + q_c/F_c; w_c = 1 and p_jc = 0 where F_c = 0. This is f_jc (1 + a_c·λ) with M λ = b - A F, M = A diag(F) Aᵀ.
2. **Derivative,** per input i, with dF_ci = Σ_j df_jci and D_ci = Σ_j |df_jci|: ρ_i = A dn_i - Σ_c a_c w_c dF_ci. The weights are s_ci² = F_c where F_c > 0, and **1e-13 · typical_i · D_ci where F_c = 0** (typical_i of section 7): the flow that an absent component
   has an instant after the change. q_i from A diag(s_i) v = ρ_i as in 1, and dp_jci = w_c df_jci + h_jci q_ci, with h = f_jc/F_c where F_c > 0, else |df_jci|/D_ci (0 where D_ci = 0). All inputs by which nothing absent enters share one factorisation.
3. **Pass-through.** When a column i still leaves |A Σ_j dp_ji - A dn_i| > 1e-9 (1 + max_e Σ_c |A_ec| · max_c D_ci), the model's derivative lets nothing out of a component that enters. The column is then replaced: that component passes to outlet 1 (dp = 1 there, 0 elsewhere).
   This can only happen for a component flow; the record notes it. A wrong derivative costs iterations, never the balance; if the model really loses the component, the next call is refused.

Each small system: rows of A diag(s) scaled to norm 1 (1 where it is 0), pseudo-inverse with relative cut-off 1e-12, and one more pass on what is left. This works on √F, not on M, so a trace of 1e-13 of the flow stands at 3e-7, far above the cut-off: the rank is never in doubt.
Cost in numpy: 0.13 ms for the values; 0.2 ms for the derivative with 24 inputs, 2.3 ms when three components are absent (run).

Claims. 1 was confirmed by DC1; **2 to 4 need the check DC2**:
1. Where b - A F lies in span{a_c : F_c > 0}: A Σ_j p_j = b, p is unique, p_jc = 0 where f_jc = 0, and p_jc > 0 where f_jc > 0 while |q_c|/F_c < 1.
2. A Σ_j dp_ji = A dn_i for **any** df, also where components are absent and M is singular. (Every a_c with w_c dF_ci ≠ 0 has a weight above 0, so ρ_i is out of reach only when A dn_i itself is; step 3 takes those columns.)
3. dp is the derivative of p where every component with D_ci > 0 flows. Where an absent component enters, it is the one-sided derivative, to the relative size of the correction.
4. Let B = A (Σ_j n_j - Σ_k n_k) at a state. By 1 and 2 the flow rows, summed with A, read dB = -B. So a step α leaves (1 - α) B, and after any number of steps B = B_0 Π(1 - α). Landings on a bound differ from x + α d by roundoff only, and `trial_map` and `settle` move
   no flow. **B is 0 at the end if it was 0 at the start, also after a shortened last step, and else after the first full step.** τ, the errors of f and the errors of df do not enter.

**Refusals of a call.** At a trial state a refused trial; at the attempt's first state it ends the attempt. Each call's three numbers are in the record.
| Test | Limit | Code |
| --- | --- | --- |
| Defect of row e: \|b - A F\|_e / max(Σ_c \|A_ec\| Σ_k n_kc, Σ_c \|A_ec\| F_c) | δ | `external_balance_defect(<unit>, <row>, <value>)` |
| Correction of c with F_c > 0: \|q_c\| / F_c | 0.1 | `external_correction_limit(<unit>, <component>, <value>)` |
| Left open: \|A Σ_j p_j - b\|_e | 3.1e-10 mol/s (1 % of the flow tolerance), or 1e-14 of the denominator above when that is larger | `external_balance_defect(<unit>, <row>, <value> mol/s)` |

The denominator takes the larger of the two sides: for the row CO2 - H2 of a shift reactor the inlets alone carry 0.1 mol/s and the outlets 1.9, and a model right to 1e-6 would get 1.9e-5 against the inlets. With both sides a model with relative errors ε never exceeds ε.

**How large is the correction?** If every flow is right to a relative ε, it is at most C(A) ε whatever the traces are, with C = 9 for H2, CO, CO2, H2O, CH4 (DC1). If only the defect is known to be below δ, **a trace can take it all:** with 1e-6 of the hydrogen missing among olefins,
an H2 flow of 1e-3 mol/s changes by 0.35 %, 1e-4 by 3.6 %, and 1e-5 by 54 %, which is refused. What the user sees at the solution: below 1e-3 the number in the record; from 1e-3 to 0.1 the notice and limitation
`external_trace_corrected(<unit>, <component>, <relative>, <mol/s>)`, in words: "The model's balance of H is open by 7.0e-6 mol/s. To close it, the flow of H2 was changed by 3.6 %. Do not trust this flow to better than that."; above 0.1 no solution, with the component named and the advice to repair the model's balance.

**Recycles.** The correction is a function of u, so it is no source of drift. An inert that is lost only by a small purge feels the loop gain 1/purge: an unprojected defect is multiplied by it, a projected one is 0.

### 5.3 Tolerance, scale, and the start
- ε' = max(ε, 1e-8). τ_n = max(3.1e-8, 10 ε' · the nominal total flow); τ_T = max(1e-6, 10 ε' · 1000 K); τ_P = max(1e-2, 10 ε' · the nominal pressure). They are static, in the run document, and the same for solver and verifier. When τ_n
  exceeds 1e-3 of the unit's flow at the solution, the limitation `external_tolerance_coarse(<unit>)` is given: the nominal flow is wrong for this plant.
- Row scale = (nominal of the kind) · τ / (tolerance of the kind), in the solver's `Scaling.row` only. The verifier's rank screen keeps the kind nominals (`V2Problem.declared_nominal`).
- `RowSpecV2` gains `tolerance: float | None = None`; `None` is today's path.
- **A trace and τ.** Every flow row is tested, so no row is hidden. But τ_n is one number per unit, and a flow near it is not known well by the test alone. Where the verifier's own call finds a flow row off by more than 1e-2 of that flow, the limitation
  `external_flow_coarse(<unit>, <outlet>, <component>, <relative>)` names it.
- **Start:** `initialize` calls the model once at the unit's inlets in the start march; its answer, projected, is the outlets' start. Every new pass of the march calls once. Three passes saved 1 Newton iteration of 4 to 6 (run).
- **Opening rule.** The last act of every start, cold or from a stored state: for each external unit, in plan order, n, T, P and ĥ of its outlets are set to the projected answer at the inlets of the start vector. This holds for a connection that is a tear too: its seed has then set the
  unit's inputs (an exception to W3-cycle-start W4-D1, for these units only). So B_0 = 0. It costs no call, since the first residual needs the same answer. It stands in the route, where the start vector goes to `phase.contract.solve`; the contract and its restarts are not changed (a restart that
  moves an inlet flow leaves that flow's own row open, at 3.1e-8).
  *Why it is needed* (run): a stored state with a feed changed by 1e-7 to 1e-5 passes every row at iteration 0 with a balance open by 6e-7 to 6e-5 mol/s; with the rule 1e-15. With every step cut to 0.5 the end is open by 1.7e-7 mol/s without it, 2e-15 with it.
  *What it does not reach:* two external units that feed each other directly (risk F7).

### 5.4 Zero-flow forms
- `<inlet>_at_rest`, trigger that port: `ext_Tin[k]` is swapped for T_in,k = 0, as `std.pfr`'s `t_label`; the host sends `null`.
- `<outlet>_dormant`, trigger that port: `ext_h[j]` is swapped for the label ĥ_j = ĥ of the first inlet, as `std.component_separator`.
- **All inlets at zero:** the block answers without a call: n_j = 0, T_j = T of the first inlet port, P_j = P of the first inlet; derivative n_1 = n_in, 0 elsewhere (this is step 3 of 5.2, so claim 2 holds). In mode `duty`, form `unit_dormant` with trigger
  "every outlet port dormant" (new: a trigger that is a list) swaps `ext_energy` for θ = 0; Q ≠ 0 is then `zero_flow_conflict(ext_energy)`.
- Reactivation is `unit_code`, as `std.component_separator`.

### 5.5 The path into `ProblemSpec`
`ContributionV2` gains `block_inputs: Mapping[str, tuple[str, ...]] = {}` beside the existing `blocks`, as the version 1 `Contribution` has. `compile_units` passes `blocks=(*material.blocks(), *unit blocks)` and the merged inputs, units in their order.
The block's id is `<instance>#ext`; the unit's rows read its outputs as `o["ext.<output>"]`. Block inputs are variable ids only: that is why T_in and the parameters are owned variables, and no block feeds a block. The `h_mass` coordinate never meets the
model: the two (h, P) and (T, P) points stand between. Without an external unit the merged tuples are equal to today's, so I1 holds by construction and F0 proves it.

`units_v2` starts no process. `ExternalUnit.calls` is set by the route before the compile: live (a child), recorded (a replay), or a second live one (the verifier). `contribute` without it raises. Reading and checking a revision starts nothing.

## 6. The model's own enthalpy (modes `temperature` and `duty`)
The model's T_out rests on its own heats of reaction and heat capacities. The flowsheet's enthalpies differ, and one of T and Q must give way. **Energy is conserved on the flowsheet's method in both modes.**
- `duty`: for an adiabatic model, or one with a given duty. Q is exact; T_out,j = f_T,j + θ. θ is the difference, in one number with a meaning. It is reported always; above 1 K it is a notice; above `shift_limit` of the instance (default 30 K) a check fails.
- `temperature`: for a model with heat exchange inside, or an isothermal one. T_out is the model's; Q follows. If the model reports its own duty Q_m, the run reports Q - Q_m, and its size as a temperature, (Q - Q_m)/Σ ṁ_j c_p,j.
- Every component that the conserved rows allow to change needs a formation enthalpy: else `component_not_reaction_consistent(<c>)`, as `units_v2/reacting.py`.
- Wording in the specification: "Give T as your model has it. Do not correct it. State which heats of reaction you use."

The prototype's model has one heat capacity for all components, and θ was -25, -11 and -3 K at conversions that fall with the recycle (run). A careful model should give a few kelvin; that is a fact to measure (section 13, F2).

## 7. Derivatives
- **Model's own:** `linearize` once per Newton iteration, at a state whose `calculate` is in the cache. `null` columns are filled by differences.
- **Differences by the host:** forward, step h_i = 2 √ε' · max(|u_i|, typical_i); typical is 0.1 of the port's total flow for a component flow, 300 K, the value of P, and the parameter's default. The step turns round when it would leave the
  `call` range. Cost: K(C + 2) + N_par calls, fewer with an input known to be without effect. The option `workers` (default 1) spreads them over children; the result is the same for any number (R1).
- **How accurate must it be for Newton?** An error E in J gives a linear rate of about ‖J⁻¹E‖. At ε = 1e-6 a largest scaled error of 0.07 (largest entry 3.2) cost no iteration; 1.8 cost none here; 130 cost three (run).
  A trace component with a strong effect needs its own `typical`: a step of 2e-4 of the total flow is then too long.
- **Secant matrix (Broyden) instead of differences.** From a zero matrix, with D6's scales, it converged 180 of 180 times with 8 to 13 calls (medians; 19 at most), against 33 to 54 for differences (run). That is a real saving for a slow model without derivatives.
  Projected as any other derivative, it keeps the balances too (claim 2). It is **not** in the first version: the matrix depends on the path, so it is no property of a state (I2), the rank screen needs a true Jacobian anyway, and with the kind scales the variant that starts from differences failed once. It is WO12, and the
  trigger has a number: a median above 60 s per flowsheet solve on an acceptance model with `derivatives: none` and 4 workers.
- **Optimisation (WO11)** accepts level `optimisation` only (K10, K11), for every input and every decision. Else `OPTIMIZATION_ROUTE_UNAVAILABLE(external_unit)`, as today's refusals.

## 8. Prototype: what was measured
`recycle.py`: a shift membrane reactor with a closed form (6 components, one a 0.25 ppm trace that alone carries its element; outlets retentate and permeate), a mixer, a recycle with purge 0.5, 0.05 and 0.005, the package's own `solve_newton`. The repeatability error
is random in the bits of the input: the worst case. 20 draws per line; `measured.txt` has all lines.

| Purge | Derivative, ε = 1e-6 | Converged | Iterations | Calls | Flow error, relative | T error |
| --- | --- | --- | --- | --- | --- | --- |
| 0.5 | exact / differences | 20 / 20 of 20 | 3 / 3 | 6 / 33 | 1.5e-7 / 1.3e-7 | 1.1e-4 / 1.2e-4 K |
| 0.05 | exact / differences | 20 / 20 | 4 / 4 | 7 / 43 | 4.9e-7 / 4.7e-7 | 0.9e-4 / 2.0e-4 K |
| 0.005 | exact / differences | 20 / 20 | 5 / 5 | 9 / 54 | 8.4e-7 / 5.6e-7 | 1.4e-4 / 1.2e-4 K |

- At ε = 1e-4 both still converge 60 of 60; flow errors are then up to 9e-5 and T errors up to 0.015 K.
- **Failures, kept:** kind tolerances at ε = 1e-6: 0 of 60. Kind scales: 17, 18 and 20 of 20. The secant form that starts from differences, kind scales, purge 0.005: `LINE_SEARCH_FAILED` at iteration 1.
- **A solution outside the `call` range** ends as `STAGNATION` at the limit (H2O/CO 2.500 where 2.5 is the limit). The word does not help the user. So: when an attempt fails and a trial was refused for a range, the result names it:
  `external_range_limits(<unit>, <quantity>, <limit>, <refused trials>)`.
- A volume moved by a specification on a permeate flow: 3 to 4 iterations, with both derivatives.
- **Revision 1's rows and projection** (`fix1.py`, the lines F1 to F9; the table above has Revision 0's balance rows). The recycle with either outlet first, ε = 1e-8, 1e-6 and 1e-4, exact and differences, three purges: 720 of 720 converged, with the same medians of iterations and calls
  as the table; element balance at most 7e-15 mol/s and 3e-15 of the element's own flow. DC1's seven cases and three more: 400 of 400 converged, every absent flow exactly 0, except where CO is converted to about the limit 1e-13: there 27 of 40 end with a flow of at most 2e-18 mol/s where the cleaned answer is 0. Components that are absent from the start and enter in the first step, df wrong by 10 %: 40 of 40, and the balance
  after that step open by 2e-15 mol/s; the old derivative gave 40 `BOUND_BLOCKED` there, and 4e-4 mol/s at an error of 0.1 %. 19841 random cases with traces and absences: A dp - A dn at most 1.2e-14.
- **A failure, kept:** from 400 starts that were 1 to 3 times off in every flow, with CO inhibiting its own conversion, 127 do not converge with the opening rule and 201 without it; the old rows fail as often (127 and 202).
- **Not shown:** a strongly nonlinear reactor (ignition, several steady states), flowsheet property methods, more than one external unit.

## 9. Process, record, replay, certificate
**Process.** One child per unit and run, in the isolation profile `external-subprocess-v1` with its environment allowlist, one thread, private directory, lifeline and kill chain (`adapters/external/launcher.py`), on all four platforms. A call that passes
`limit_s`, or a crash, ends the run: `EVALUATION_ERROR`, `external_timeout(<unit>)` or `external_crashed(<unit>)`. Neither is ever a refused trial, since a clock must not steer the path. `not_converged` and `failed` at a trial state are refused trials; the first
state ends the attempt with the model's own sentence. Budget: 2000 distinct calls per run (`max_external_calls`).

**Cache.** Key: the exact bits of u, the unit, values or Jacobian. First answer counts, for the whole run.

**Record.** `external-calls.jsonl` in the bundle: per unit the description, its SHA-256, the file digests, the fingerprint, the platform, settings, constant set with misfit; then per distinct call in order: purpose (`start`, `trial`, `difference`, `jacobian`, `verifier`), u, status, y, J, the three numbers of 5.2, reports,
seconds (never compared). The manifest holds the SHA-256. Class R3.

**Replay without the model.** The unit is rebuilt from the recorded description, with no plugin: `extension_unavailable` is not raised for this class. Call n gets record n when its u agrees: bit for bit on the same platform identity, else within ADR 0007 D2. Otherwise
`external_record_diverged(<n>)`, verdict `MISMATCH`. The report says `external_results_replayed_from_record(<n>)`: it shows that the flowsheet follows from the recorded answers, not that the model gives them.

**Certificate.** The verifier starts a fresh child, calls once at the solution, and checks: every model row within τ; the three limits of 5.2; the projection with its own code; the ranges; the shift.
**Its balance check carries I3, since no row does:** |A (Σ_j n_j - Σ_k n_k)|_e ≤ 3.1e-8 mol/s, summed exactly as check V1 of `verify/reaction_check.py`, with the value relative to the row's own flow beside it; else `external_balance_open(<unit>, <row>, <mol/s>)` and no certificate. The energy check is the existing one. The rank screen uses `linearize` or differences from that child. Always: limitation `external_model(<unit>, <description sha>, <constant set>)`, in words: "The flowsheet's equations hold with the answer that this model gave at this state. The equations inside the model, its grid error
(as stated: ...) and its fit to data were not checked." With differences also `jacobian_approximate(<unit>)`. The status may be `VERIFIED`, with that limitation: the coupling is solved and re-evaluated, as in ADR 0034 D3. This differs from co-simulation, whose splitting error is unknown. In a replay the
fresh call is answered from the record, and the certificate says so (question U1).

## 10. FMI
**Read** in FMI 3.0.2 and 2.0.5 (fmi-standard.org):
- A steady algebraic model fits, in **Initialization Mode**. It computes v_unknown = f(v_known); "artificial or real algebraic loops over connected FMUs in Initialization Mode may be handled by using appropriate numerical algorithms" (3.0.2, 2.3.3; 2.0.5 has the same for both types). Inputs are set and
  outputs read as often as needed. Variables with `initial = exact`, parameters included, can be set there; after that mode `fixed` parameters cannot change.
- Derivatives: `fmi3GetDirectionalDerivative` (one column per call) if `providesDirectionalDerivatives`; in Initialization Mode its unknowns are the `InitialUnknown` elements and its knowns include inputs and `initial = exact` variables, so parameters too. FMI 2.0.5 allows its function there as well.
- Units: optional `BaseUnit` exponents, factor and offset. "A tool may also completely ignore the Unit definitions."
- `fmi3Discard` means that the call failed, the state is unchanged and other arguments may be tried: our refused trial. `fmi3Reset` and the FMU state functions give R1's cold start.
- For a dynamic FMU, "the importer can still initialize this FMU in steady-state" by adding ẋ = 0. That would give rows and owned states; it is out of scope here.
- In Step Mode of co-simulation the same loop is not possible without `doStep`.

**Verdict.** The fit is good for the calls and poor for the meaning. An FMU says nothing of ports, components, conservation, ranges, repeatability, or which variable is which flow. The adapter therefore needs a hand-written `external-unit.json` and a map from names to variables. FMI stays the first *standard* format; the first *format* is `ofs-unit-v1`,
because a Python or Fortran model speaks it with no FMU tool chain.
**Tools** (the list on fmi-standard.org, 2027-01-01): 172 of 307 tools export; 163 co-simulation, 64 model exchange; 74 of them name FMI 3.0. OpenModelica, Dymola and Simulink export both types; CasADi exports model exchange; PythonFMU exports co-simulation (2.0), PythonFMU3 both (3.0).
**Could not verify:** that any steady process simulator exports FMUs; that exporters evaluate outputs in Initialization Mode as the text says (the co-simulation exporters around Python classes may do their work in `doStep` only); that derivatives are right there. One defect of that kind was reported against OpenModelica (issue 18896,
December 2026: derivative 0 with status OK in Initialization Mode; closed). So the adapter trusts no derivative that fails K10.

## 11. Specification, template, trial, adapter
- **The specification** for authors is one document, `docs-site/guide/external-models.md`: sections 4 and 6 in plain words, one worked example, a table of the checks; it needs no other page. Annexes, one page each: pymrm first, then FMI.
- **The template**, `examples/external/template/`: a description, a model in plain Python, and `ofs_unit.py`, one file without dependencies that holds the message loop; an author copies it. Another language writes the loop itself (about 60 lines).
- **The kit:** `openflowsheet external check <directory> [--level L]`: one line per requirement K1 to K11, with the number measured and its limit.
- **Registration:** a plugin whose `package()` returns `external_descriptor(<description>)`. `openflowsheet external add <directory>` (command line only, never over HTTP or MCP) writes a local registration for people without a Python package.
- **The pymrm adapter** is a package of its own, `packages/openflowsheet-pymrm/`, built on the public contract only. Gate G11 is a search of the core for its name; the older `adapters/pymrm` (ADR 0034) is listed as the one exception.

## 12. Gates
| Gate | Criterion |
| --- | --- |
| G1 | F0 (`scripts/corpus_identity.py --check`): 0 rows move. Every steady `model_version` and digest unchanged, apart from pins with `compiler_sha256`, re-taken in their own commit |
| G2 | The prototype's flowsheet through the product, closed-form model, exact derivatives, purges 0.5, 0.05 and 0.005: flows within 1e-7 relative of a successive substitution in a separate script with the same property method, converged to 1e-12; at most 8 Newton iterations |
| G3 | The same with ε = 1e-6, 20 draws, exact derivatives and differences: and with either outlet declared first: 240 of 240 `CONVERGED` and certified; element balance ≤ 3.1e-8 mol/s and ≤ 1e-10 of the row's own flow in each |
| G4 | The block's Jacobian with the model's derivative against a complex or 60-digit reference: ≤ 1e-9 scaled; claim 2 for random df, with traces and absent components, 1000 cases: ≤ 1e-12; DC1's case of an absent inert: 1 to 1e-12 |
| G5 | Zero flow of the sweep, no sweep, all feeds zero, feed back to 1: each converges; "no sweep" and "zero sweep" have different `model_version` |
| G6 | An adiabatic model with heats of reaction 5 % off: Q = 0 within its kind tolerance, θ equal to a hand calculation to 1e-6 K; in mode `temperature` Q equal to one to 1e-6 relative |
| G7 | Record and replay in an environment without the model: `MATCH` on the same platform with equal `state_sha256`; the registered Linux pair within ADR 0007 D2. A record with one digit changed: `MISMATCH` |
| G8 | Overhead: at most 1 ms per `calculate` beyond the model's time with 24 inputs; one start of the child per unit and run, and one more for the verifier |
| G9 | Faults: each of crash, hang, NaN, text on stdout, wrong length, negative flow, defect 10 δ gives its code within `limit_s` + 5 s, and no child is left (four platforms) |
| G10 | The certificate fails when a recorded y is changed by 20 τ, when θ exceeds its limit, and when the description says `exact` but one column of J is 1 % off (K10 finds it; the certificate need not) |
| G11 | No tool's name in `src/openflowsheet` outside the listed exception |
| G12 | Acceptance: two models in one recycle flowsheet each, one with pymrm at level `efficient` or higher, one without it; both `CONVERGED` and certified from a cold start, at purge 0.05 or the model's own recycle, in at most 10 iterations |
| G13 | The pymrm model with its own derivatives: K10 passes; the time of one `linearize` ≤ 2 `calculate` + 0.1 `calculate` per input |
| G14 | The trial (WO9): both models reach level `connects` with no help; every guess is listed and the document repaired |
| G15 | FMI: an FMU of the closed-form model, exported in the test by CasADi (version 3.0), gives the same solution as the direct model to 1e-9 relative |
| G16 | **A product absent from an outlet:** the shift reactor whose permeate has no CO, H2O or H2S, permeate declared first and second, and one with an empty permeate; 40 feeds each, at ε = 1e-6 and 0: 240 of 240 `CONVERGED` and certified, each absent flow exactly 0.0, the empty outlet in its form `_dormant` |
| G17 | **A fully converted reactant:** CO converted to exactly 0, to about 1e-13 of the flow, and no CO in the feed; 40 feeds each: 120 of 120 `CONVERGED` and certified; CO exactly 0.0 in the first and the third, at most 1e-12 of the flow in the second |
| G18 | **Openings:** components absent from the start that enter in the first step, df wrong by 10 %: 40 of 40, element balance after the first full step ≤ 1e-12 mol/s. A stored state with the feed changed by 1e-7, 1e-6 and 1e-5: element balance ≤ 1e-12 mol/s. Two units that feed each other: certified, or `external_balance_open`; never certified above 3.1e-8 mol/s |

## 13. Work orders, in order
Each ends with its tests, codehealth 9.0 or higher for new files, and a line in `docs/X27_DECISIONS.md`. DC1 is done. **DC2** (claims 2 to 4 of section 5.2 and the opening rule) is checked by `derivation-checker` before WO3.
| WO | Lane | Content and files | Accepted when |
| --- | --- | --- | --- |
| WO1 | build, Sonnet | `schemas/external-unit.schema.json`, `schemas/external-calls.schema.json`; `registry/external.py` (`external_descriptor`); manifest: `multiplicity: "optional"`, trigger as a list; codes in the message catalogue | schema fixtures, 10 valid and 20 refused; G1 |
| WO2 | build, Opus; design review | `units_v2/types.py`, `units_v2/compile.py` (5.5), `RowSpecV2.tolerance`; scales in `application/v2_compiled_run.py` (5.3) | a toy block unit compiles and solves; G1 |
| WO3 | build, Opus; design review | `units_v2/external_block.py`: cache, the projection of 5.2 (steps 0 to 3, the three limits), differences, ranges, zero feed; numpy only | G4; claims 1 to 3 as property tests with 1000 random cases, traces and absences included; the refusals of `fix1.py`'s lines F7 |
| WO4 | build, Opus | `adapters/external/session.py` on `launcher.py`'s environment and kill chain; `examples/external/template/`; `examples/external/shift_reactor/` (the prototype's closed form, standard library only) | G8, G9 |
| WO5 | build, Opus; design review | `units_v2/external_unit.py`: declaration, rows, forms, start, the opening rule in the route, reactivation | G2, G3, G5, G6, G16, G17, G18 |
| WO6 | build, Opus; design review | the record, `run/replay_v2.py`, `verify/external_check.py` (own projection code, the balance check), the limitations, `external_range_limits` | G7, G10 |
| WO7 | build, Opus; text by design | the kit and its command; the specification and the pymrm annex | each of K1 to K11 has a model that passes and one that fails |
| WO8 | build, Opus | `packages/openflowsheet-pymrm/`; one existing pymrm model made cold and given derivatives (4.5) | G11, G13 |
| WO9 | trial: a fresh agent gets the specification, the template and the kit only, no repository | one pymrm model and one without it; list of guesses; repairs of the text | G14, then G12 |
| WO10 | build, Opus | `packages/openflowsheet-fmi/`: an FMI child that speaks `ofs-unit-v1`, the name map, the FMI annex | G15 |
| WO11 | design (ADR 0071 amendment), then build | level `optimisation` in the optimiser | the registered KKT tests with the closed-form model as a unit |
| WO12 | design, only on section 7's trigger | the secant matrix in the solver's wrapper | calls ≤ 15 where differences need ≥ 50 |

WO1 to WO7 are a complete, useful release. WO8 and WO9 give the acceptance. WO10 to WO12 can follow.

## 14. Risks and open points
**Facts to measure** (each with what to do meanwhile):
- F1. D6's scales take weight from the model rows far from the solution. The prototype's reactor is mild. *Measure:* G12's models and one reactor near ignition. *Meanwhile:* D6; the fall-back is the line-search allowance (60 of 60, no weight lost).
- F2. The size of θ for careful models. *Meanwhile:* notice at 1 K, limit 30 K.
- F3. How often an exporter's FMU computes its outputs in Initialization Mode. *Meanwhile:* WO10 accepts only FMUs that pass K2 and K3 there.
- F4. Whether the rank screen with difference Jacobians gives false alarms at small purges. *Meanwhile:* screen as today, with the limitation `jacobian_approximate`.
- F5. Replay across platforms when a line search is decided by the last digits. *Meanwhile:* `MISMATCH` is reported as such; exact replay is promised on one platform identity only.
- F6. `RowSpecV2`, the `ProblemSpec` and the manifest are read by the optimiser, the dynamic route and the template code: WO2 searches every reader of `blocks` before it writes.
- F7. Two external units that feed each other directly: the opening rule closes the second and opens the first again, so B_0 ≠ 0 there; a solve without one full step would then end open. It did not happen in 800 rough starts. *Measure:* G18. *Meanwhile:* no certificate (`external_balance_open`); the user can put a
  mixer between the two. If a real case meets it, the route opens once more from the converged state.
- F8. The limits 1e-13 (roundoff), 1e-3 (notice) and 0.1 (refusal) are chosen, not measured on real models. *Measure:* K2's largest correction for G12's models. *Meanwhile:* as written; they are three constants in one place.

**Questions that only the user can answer:**
- U1. May a flowsheet with an external unit be called `VERIFIED`, with the limitation in words? *Default:* yes, as ADR 0034 does now. Alternative: a word of its own, such as `VERIFIED_WITH_EXTERNAL`.
- U2. May the command line register a model that is not a Python package (`external add`)? It is the door for people with other tools, and it lets a local user point to any program. *Default:* yes, command line only.
- U3. Which release takes what? *Default:* WO1 to WO9 in one release, WO10 in the same one if it does not delay it, WO11 after.
- U4. Where do the adapters live? *Default:* as packages in this repository, released apart, until a second maintainer exists.
- U5. Which two acceptance models? *Default:* an existing pymrm reactor model that is public, and the closed-form or a small ODE model in plain Python.

## 15. Revision 1: what changed after DC1, by its numbers (not the gates of section 12)
- **G1** (a pivot at zero flow): the r balance rows are gone and all m C flow rows are the model's (5.1, D3). 400 of 400 converged in DC1's seven cases and three more; before, five of the seven failed. New: the opening rule (5.3), without which the change would let a state pass with open balances.
- **G2** (dp open where M is singular): weights for absent components and the pass-through (5.2, steps 2 and 3). Condition R is no longer an assumption.
- **G3** (no number for the range test): 3.1e-10 mol/s; the cut-off in M is replaced by a limit on the flow itself, 1e-13 of the total.
- **G4** (the defect's denominator): both signs, and the larger of inlets and outlets. DC1's own proposal, the inlets alone, still refused the shift reactor (1.9e-5 against 1e-6).
- **G5** (size of the correction): C(A) ε or up to 0.1; notice from 1e-3, refusal above 0.1, each with the component's name.
- **G6, G7** (two row sets, omitted rows): removed with the balance rows. What stays of G7 is the coarse τ for a trace: `external_flow_coarse`.
- **G8** (wording): the claims on pivots and on "the same iterates" are struck.
- Not in DC1: gates G16 to G18, check DC2, risks F7 and F8.
