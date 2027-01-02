# X27: detailed external models as units of a steady version 2 flowsheet

Design note, 2027-01-01, branch `wp/X27`, design lane (`architect`). Status: proposed; ADR 0084 (draft) holds the decisions. Brief: `docs/briefs/X27-DESIGN.md`, with eight additions from the
coordinator of the same day. **Revisions 1 and 2, 2027-01-01,** after the checks DC1 and DC2 (`docs/reviews/X27-DC1.md`, `X27-DC2.md`): the lists are section 15. Grades: **run** (measured here, `docs/design/prototypes/x27/`), **read** (this repository, or the FMI text), **inferred**.

## 1. Problem and scope
A detailed model written in any tool becomes a unit of a version 2 steady flowsheet on `h_mass`. It is solved inside recycles by the flowsheet's Newton, verified, recorded, and replayed without the model.

**In scope:** a neutral contract and its specification for authors; the path into the compiler; one or more material inlets and outlets, at most one duty; parameters; derivatives; a child process that stays alive; record and replay; a test kit and a template; a separate pymrm adapter; FMI import. **Out of scope:** dynamic runs (ADR 0083 D8 stays as it is); solids and charged
species; an outlet in the two-phase region of one pure component (T and P do not fix its enthalpy); version 1 revisions and the coordinate `T`; CAPE-OPEN (X15). The route of ADR 0034 (`revision_coupled`) is not changed: its results and replays keep their identity.

## 2. Invariants
- I1. A flowsheet without an external unit gives the same `model_version`, `state_sha256`, certificate and bundle, bit for bit (F0).
- I2. A residual and its derivative describe one function: within a run the model is a function of its inputs, by an exact-input cache. No coordinate is rounded before a call.
- I3. The material balance of the unit closes to 3.1e-8 mol/s, the verifier's tolerance for a unit's balance (`verify/kind_tolerance.py`), whatever the model's own defect, its derivatives and the lengths of Newton's steps are. (The rows of every other
  unit are solved and checked at the policy's numbers, 1e-9 mol/s in `F6-compiled-v1`; 5.3.)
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
| `files` | every code and data file; its SHA-256 enters the identity (`modules` of the descriptor). A file of the package that `command` names must be in it: `external_command_file_unlisted(<path>)` |
| `components` | `[{name, formula}]` the model knows. The flowsheet's components map to them in the instance's `component_map`; an unmapped flowing component is refused `external_component_unknown(<unit>, <c>)` |
| `ports` | `{name, kind: material or energy, direction, presence: required or optional, zero_flow: accepted or refused, pressure: given or returned}` |
| `thermal` | `temperature` or `duty`; in mode `duty`, `duty_input: true` when the model takes Q as an input |
| `conserves` | `elements`, `components`, `{reactions: [...]}` or `mass` (only for components without a formula; it carries a limitation) |
| `parameters` | `{name, quantity_kind, default or null, movable: bool, integer: bool, data_range, call_range}`. A movable one is a real number with a finite `call_range` |
| `constant_sets` | `[{id, note, misfit: {measure, value, unit, data}, file}]`, or absent. The descriptor declares the choice parameter `constants` with the ids, also for one set; every instance gives it |
| `ranges` | two lists, `data` and `call`, of `{quantity, min, max}`. `quantity` is `<port>.T`, `.P`, `.n_total`, `.x.<c>`, a ratio `<port>.n.<a>/<port>.n.<b>`, or a parameter |
| `nominal` | per port a total flow; per input an optional `typical` value above 0 (section 7) |
| `repeatability` | ε: the largest relative change of an outlet when the same question is asked again in any order, or an input moves by less than 1e-9 relative. At most 1e-4 |
| `element_defect` | the bound δ, default 1e-5, at most 1e-4 |
| `derivatives` | `{method: exact, approximate or none, inputs: all or a list}` |
| `grid_error` | `{quantity, value, unit, how}`: a statement, printed in the certificate; `null` is allowed at level `connects` |
| `time` | `{typical_s, limit_s}`; default limit 60 s per call, 120 s for the start |
| `reports` | scalars that the model also gives (peak temperature, its own duty); recorded, never used in a row |

### 4.2 The messages
One request line, one answer line, in order. Numbers are JSON numbers in shortest round-trip form; NaN and infinity are not allowed; `null` means "not defined". The child writes nothing else to stdout.
1. `hello {protocol}` gives `{protocol, description_sha256, fingerprint: {<name>: <version>}}`. Another description or protocol ends the run: `external_environment_changed`.
   The host reads `protocol` first, and nothing else when it is another one; the members of every message are closed. Answer in the protocol that `hello` names, or give your own name and expect the end.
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

**Count:** mode `temperature`: outlet slots m(C + 2), owned K + m + N_par + 1 (Q); rows K + N_par + mC + m + m + m + 1. They are equal when Q is free. In mode `duty` θ adds one unknown, and the specification of Q (0 if adiabatic), or the unit at the other end of a connected duty, closes it. **Rank:** the flow rows are [-dp | I] in (u, n), so they are independent at every state,
whatever flows are zero.

**Why no balance row.** Newton keeps a flow on its bound 0 only when a row of its own says so bit for bit (`_released`, `numerics/newton.py`); n_jc - 0 = 0 is such a row, a balance over flowing components is not. So each flow needs its own row. Rejected:
- *r balance rows in place of the rows of r pivots* (Revision 0): `BOUND_BLOCKED`, or a residue of 1e-16 mol/s where the model says 0, in five of DC1's seven cases.
- *Pivots chosen per state or per outlet:* the row set then changes inside an attempt, or a pivot reaches 0 within it. A stream of pure CO2 has fewer flowing components than rows, so a pivot at zero cannot be avoided.
- *Balances as an added convergence test:* it changes the Newton core, and it forces steps at a state within the tolerances, where the model's repeatability decides the line search (inferred; compare the kind tolerances, 0 of 60 converged).
- *λ as r unknowns beside r balance rows:* an element that is absent gives a zero column, thus a singular Jacobian.

**What is lost:** the solver no longer tests the balances itself. Claim 4 and the opening rule (5.3) replace that test, and the certificate checks the result (section 9). In 400 rough starts the two row sets converged equally often (199 and 198; 273 and 273 with the opening rule).

### 5.2 The projection
Reference code for WO3: `project`, `d_project` and `limits` in `docs/design/prototypes/x27/fix2.py` (`least` in `fix1.py`). n = Σ_k n_k are the inlet flows by component, b = A n, and dn_i is the change of n with input i (0 for T, P, the duty and parameters). Σf is the sum of all outlet flows of the answer, and d = 1e-13 is the roundoff that a model may have, as a share of Σf.
typical_i is section 7's, always above 0.
0. **Clean.** (a) A flow |f_jc| ≤ d Σf becomes exactly 0. A flow below -d Σf is refused: `external_negative_flow(<unit>, <outlet>, <component>, <value>)` (R2).
   (b) The derivative of a cleaned flow, or of a flow that is 0, becomes 0 too: df_jci = 0 for every input i, **except** where i is a component flow that is itself exactly 0 and df_jci typical_i > d Σf (it enters).
   (c) A component of which nothing is left (F_c = Σ_j f_jc = 0) but that has 0 < n_c ≤ m d Σf κ_c **passes** to the outlet J: f_Jc = n_c, and df_Jci = dn_ci, 0 in the other outlets. J is the outlet with the largest flow, the first on a tie; κ_c is the largest Σ_c' |A_ec'| / |A_ec| over the rows e that hold c, fixed per unit. From here on f and F are the flows after step 0.
1. **Values.** s_c = √F_c. v is the smallest solution of A diag(s) v = A (n - F), formed from the differences n_c - F_c and not as b - A F, and q_c = s_c v_c. Then p_jc = f_jc w_c with w_c = 1 + q_c/F_c, **but w_c = 1 where q_c ≤ -F_c** (DC3); w_c = 1 and p_jc = 0 where F_c = 0. Step 2 uses this w. This is f_jc (1 + a_c·λ) with M λ = b - A F, M = A diag(F) Aᵀ.
2. **Derivative,** per input i, with dF_ci = Σ_j df_jci and D_ci = Σ_j |df_jci|: ρ_i = A dn_i - Σ_c a_c w_c dF_ci. The weights are s_ci² = F_c where F_c > 0, and **d · typical_i · D_ci where F_c = 0**: the flow that an absent component has an instant after the change. q_i from A diag(s_i) v = ρ_i as in 1, and dp_jci = w_c df_jci + h_jci q_ci, with h = f_jc/F_c where F_c > 0,
   else |df_jci|/D_ci (0 where D_ci = 0). All inputs by which nothing absent enters share one factorisation.
3. **Pass-through.** When a column i still leaves |A Σ_j dp_ji - A dn_i| > 1e-12 (1 + max_e Σ_c |A_ec| · max_c D_ci), the model's derivative lets nothing out of a component that enters. The column is then replaced: that component passes to the outlet J (dp = 1 there, 0 elsewhere; for T, P, the duty and a parameter the whole column is 0). The record notes it. A wrong derivative
   costs iterations, never the balance; if the model really loses the component, the next call is refused. A column below this threshold stays as it is: of 161528 random flow columns 38 were open by more than 1e-12 mol/s per mol/s, the worst by 9.1e-12 (run). A last step would have to move such a flow by 3000 mol/s to leave 3.1e-8 mol/s, and the closing rule of 5.3 stands
   behind it.

**Why (b) and (c), and why (b) has no number.** While |f_jc| stays below d Σf, p_jc is 0, so 0 *is* its derivative. The core holds a flow on its bound 0 only when its row has no entry of a variable above 0 (`_released` and `_exact_targets`, `numerics/newton.py`). With any other entry, a falling input or the factorisation's roundoff points the flow outward: `BOUND_BLOCKED`. Only
an input at exactly 0 cannot fall; there the one-sided derivative is the useful one. A limit on |df| typical_i, as DC2 proposed (1e-10 Σf), cannot draw this line. For a converted reactant |df| typical_i is f times |∂ln f/∂ln u|, so it is small; but for a share σ of a trace, f = σ n_i is below the dust while |df| typical_i = σ typical_i has no bound. With an inert of 0 to 1e-8 mol/s in the recycle, that form blocked 551 of 960 solves, as many as Revision 1's; (b) and (c) none (run). Without (c), step 3 would put an entry of n_c > 0 in the row of a flow 0, the same fault. The price: a trace that grows out of the dust costs one more iteration. The jump of p at a threshold is at most d Σf, or m d Σf κ_c for a component that passes: 1e-12 Σf for
the shift reactor, far below τ.

Each small system: rows of A diag(s) scaled to norm 1 (1 where it is 0), pseudo-inverse with relative cut-off 1e-12, and one more pass on what is left. This works on √F, not on M, so a trace of 1e-13 of the flow stands at 3e-7, far above the cut-off: the rank is never in doubt. Cost in numpy: 0.17 ms for the values; 0.24 ms for the derivative with 24 inputs, 0.5 ms when three
components are absent; 0.05 ms for the limits (run).

Claims. 1 was confirmed by DC1, 2 to 4 by DC2 for the algebra of steps 1 to 3. Step 0 only hands another f and another df to that algebra, so they hold with it:
1. (Corrected by DC3.) Where b - A F lies in span{a_c : F_c > 0} and q_c > -F_c for all of these c: A Σ_j p_j = b and p is unique. Always p_jc > 0 where f_jc > 0 and p_jc = 0 where f_jc = 0. A component with q_c ≤ -F_c keeps p_jc = f_jc and leaves row e open by |A_ec q_c|, with |q_c| ≤ (|q⁰_c| + m d Σf)/0.9.
2. A Σ_j dp_ji = A dn_i for **any** df, also where components are absent and M is singular. (Every a_c with w_c dF_ci ≠ 0 has a weight above 0, so ρ_i is out of reach only when A dn_i itself is; step 3 takes those columns. With step 0 an input i with n_i > 0 is out of reach only if the model loses it, which the limits refuse, or at the kink where two reactants in exact
   proportion are both used up; the run may then end `BOUND_BLOCKED` (not run).)
3. dp is the derivative of p where every component with D_ci > 0 flows, cleaned flows included (both are 0). Where an absent component enters, it is the one-sided derivative, to the relative size of the correction.
4. Let B = A (Σ_j n_j - Σ_k n_k) at a state. By 1 and 2 the flow rows, summed with A, read dB = -B. So a step α leaves (1 - α) B, and after any number of steps B = B_0 Π(1 - α). Landings on a bound differ from x + α d by roundoff only, and `trial_map` and `settle` move no flow. **|B| is at most the largest |A Σp - b| of the states passed (DC3), which is roundoff unless a component has q_c ≤ -F_c. Without such a component B is 0 at the end if it was 0 at the start, also after a shortened last step, and else after the
   first full step.** τ, the errors of f and the errors of df do not enter.

**Refusals of a call.** At a trial state a refused trial; at the attempt's first state it ends the attempt. Each call's three numbers are in the record. F⁰_c is Σ_j f_jc **before** step 0.
| Test | Limit | Code |
| --- | --- | --- |
| Defect of row e: \|b - A F⁰\|_e | δ · max(Σ_c \|A_ec\| n_c, Σ_c \|A_ec\| Σ_j \|f_jc\|) + E_e | `external_balance_defect(<unit>, <row>, <value>)` |
| Correction of c with F_c > 0: \|q_c\| | 0.1 F_c + \|q⁰_c\| + m d Σf | `external_correction_limit(<unit>, <component>, <value>)` |
| Left open: \|A Σ_j p_j - b\|_e | max(3.1e-10 mol/s (1 % of the flow tolerance), 1e-14 of the max above) + E_e + Σ \|A_ec q_c\| over the c with q_c ≤ -F_c (DC3) | `external_balance_defect(<unit>, <row>, <value> mol/s)` |

**The allowances are what step 0 can remove.** It takes at most d Σf from each of the m C flows, so at most **E_e = m d Σf Σ_c |A_ec|** from row e. q⁰ is the correction that step 0 itself causes: the solution of step 1 for the right-hand side A (F⁰ - F), a second column of the same solve. An exact model has A F⁰ = b, so its whole correction is q⁰, and it passes whatever its
traces are. Of 10000 exact splitters and 10000 exact reactors with traces down to 1e-18, Revision 1 refused 2572 and 2242; now none, and none gets a notice (run).

**What no test on sums can see:** an error in the null space of A (a wrong conversion or selectivity: a CO slip 4.5 times too high passes); a wrong split over the outlets; a wrong T, P or θ. Only the model's own validation can show them, and the certificate's limitation says that it was not checked. Seen only in part: a trace that shares its elements may be up to 10 % off (notice from 0.1
%); the sole carrier of an element may be 2 % off at 1e-11 of the flow, and off by anything at 2e-13. The defect's limit takes the larger of the two sides: for the row CO2 - H2 of a shift reactor the inlets alone carry 0.1 mol/s and the outlets 1.9, and a model right to 1e-6 would get 1.9e-5 against the inlets. With both sides a model with relative errors ε never exceeds ε.

**How large is the correction?** If every flow is right to a relative ε, it is at most C(A) ε whatever the traces are, with C = 9 for H2, CO, CO2, H2O, CH4 (DC1). If only the defect is known to be below δ, **a trace can take it all:** with 1e-6 of the hydrogen missing among olefins, an H2 flow of 1e-3 mol/s changes by 0.35 %, 1e-4 by 3.6 %, and 1e-5 by 54 %, which is refused.
What the user sees at the solution: below 1e-3 the number in the record; from 1e-3 to 0.1 (both with the allowance above) the notice and limitation `external_trace_corrected(<unit>, <component>, <relative>, <mol/s>)`, in words: "The model's balance of H is open by 7.0e-6 mol/s. To close it, the flow of H2 was changed by 3.6 %. Do not trust this flow to better than that."; above
0.1 no solution, with the component named and the advice to repair the model's balance.

**Recycles.** The correction is a function of u, so it is no source of drift. An inert that is lost only by a small purge feels the loop gain 1/purge: an unprojected defect is multiplied by it, a projected one is 0.

### 5.3 Tolerance, scale, and the start
- ε' = max(ε, 1e-8). τ_n = max(3.1e-8, 10 ε' · the nominal total flow); τ_T = max(1e-6, 10 ε' · 1000 K); τ_P = max(1e-2, 10 ε' · the nominal pressure). They are static, in the run document, and the same for solver and verifier. When τ_n exceeds 1e-3 of the unit's flow at the solution, the limitation `external_tolerance_coarse(<unit>)` is given: the nominal flow is wrong for
  this plant.
- **These floors are not the kind's tolerances in the product** (corrected after review 1, S1). The public default `F6-compiled-v1` has 1e-9 mol/s, 1e-9 K and 1e-6 Pa (`orchestrator/compiled_policy.py`); 3.1e-8, 1e-6 and 1e-2 are those of `verify/kind_tolerance.py`, and the prototype measured with them. The
  floors stay. So in the product a model row weighs at least 31 (flow), 1000 (T) and 10000 (P) times less than a row of its kind, where the prototype's floor had weight 1. **The product's own runs of G2 and G3 are the evidence for the scales; the tables of section 8 are not.**
- **Who may ask for it** (review 1, M1): a tolerance above the policy's for the kind is refused, `row_tolerance_unsupported(<row>, <tolerance>, <kind's>)`, unless the registered manifest of the unit says `external_process`. The certificate then has the limitation
  `row_tolerance_raised(<unit>, <quantity>, <tolerance>, <kind's>)` for each unit and kind of quantity. With the floors above every external unit has it.
- Row scale = (nominal of the kind) · τ / (tolerance of the kind), in the solver's `Scaling.row` only. The verifier's rank screen keeps the kind nominals (`V2Problem.declared_nominal`). `RowSpecV2` gains `tolerance: float | None = None`; `None` is today's path.
- **A trace and τ.** Every flow row is tested, so no row is hidden. But τ_n is one number per unit, and a flow near it is not known well by the test alone. Where the verifier's own call finds a flow row off by more than 1e-2 of that flow, the limitation `external_flow_coarse(<unit>, <outlet>, <component>, <relative>)` names it.
- **Start:** `initialize` calls the model once at the unit's inlets in the start march; its answer, projected, is the outlets' start. Every new pass of the march calls once. Three passes saved 1 Newton iteration of 4 to 6 (run).
- **Opening rule.** The last act of every start, cold or from a stored state: for each external unit, **in flow order**, n, T, P and ĥ of its outlets are set to the projected answer at the inlets of the start vector. Flow order: a unit comes after every unit of which an outlet connection is its own inlet connection; the plan's order decides between the rest (`flow_order` in
  `fix2.py`; the plan's order alone is the order of the instances in the revision, and opened E2 before E1 it left up to 2.4e-5 mol/s, DC2). Only a direct connection counts: a mixer, a splitter or any other unit has outlets of its own, which the rule does not move. So nothing moves the inlets of a unit after its turn, and B_0 = 0 for all. This holds for a connection that is a
  tear too: its seed has then set the unit's inputs (an exception to W3-cycle-start W4-D1, for these units only). It costs no call, since the first residual needs the same answer. It stands in the route, where the start vector goes to `phase.contract.solve`; the contract is not changed. *Why it is needed* (run): a stored state with a feed changed by 1e-7 to 1e-5 passes every
  row at iteration 0 with a balance open by 6e-7 to 6e-5 mol/s; with the rule 1e-15. With every step cut to 0.5 the end is open by 1.7e-7 mol/s without it, 2e-15 with it.
- **A closed ring of direct connections,** a unit that feeds itself included, has no flow order. The check of the revision refuses it: `external_ring(<unit>, ...)`, with the connections and the sentence "Put a mixer on one of these connections." No flowsheet is lost: `std.mixer` takes one inlet and leaves flows, pressure and enthalpy as they are, so the same flowsheet without a
  ring costs C + 2 variables. Rejected: several rounds of opening (each only shrinks B by the ring's gain), and a full step forced in the core.
- **Closing rule.** After the solve the route forms B of each external unit. If one |B|_e > 3.1e-8 mol/s, the opening rule is applied once to the end state and the solve runs once more; a second miss stays a miss, without a certificate (section 9). One way to need it is known: a restart of the phase contract that sets a vanishing flash outlet to 0 (`_restart_point`) when that
  stream feeds the unit. The flash's rows accept that at 3.1e-8 per component, so B reaches up to 3.1e-8 Σ_c |A_ec|. In 40 cases: 1.6e-7 mol/s, and 3e-15 after the rule, with at most 1 iteration more (run).

### 5.4 Zero-flow forms
- `<inlet>_at_rest`, trigger that port: `ext_Tin[k]` is swapped for T_in,k = 0, as `std.pfr`'s `t_label`; the host sends `null`.
- `<outlet>_dormant`, trigger that port: `ext_h[j]` is swapped for the label ĥ_j = ĥ of the first inlet, as `std.component_separator`.
- **All inlets at zero:** the block answers without a call: n_j = 0, T_j = T of the first inlet port, P_j = P of the first inlet; derivative n_1 = n_in, 0 elsewhere (this is step 3 of 5.2, so claim 2 holds). In mode `duty`, form `unit_dormant` with trigger "every outlet port dormant" (new: a trigger that is a list) swaps `ext_energy` for θ = 0; Q ≠ 0 is then
  `zero_flow_conflict(ext_energy)`. Reactivation is `unit_code`, as `std.component_separator`.

### 5.5 The path into `ProblemSpec`
`ContributionV2` gains `block_inputs: Mapping[str, tuple[str, ...]] = {}` beside the existing `blocks`, as the version 1 `Contribution` has. `compile_units` passes `blocks=(*material.blocks(), *unit blocks)` and the merged inputs, units in their order. The block's id is `<instance>#ext`; the unit's rows read its outputs as `o["ext.<output>"]`. Block inputs are variable ids
only: that is why T_in and the parameters are owned variables, and no block feeds a block. The `h_mass` coordinate never meets the model: the two (h, P) and (T, P) points stand between. Without an external unit the merged tuples are equal to today's, so I1 holds by construction and F0 proves it.

`units_v2` starts no process. `ExternalUnit.calls` is set by the route before the compile: live (a child), recorded (a replay), or a second live one (the verifier). `contribute` without it raises. Reading and checking a revision starts nothing.

## 6. The model's own enthalpy (modes `temperature` and `duty`)
The model's T_out rests on its own heats of reaction and heat capacities. The flowsheet's enthalpies differ, and one of T and Q must give way. **Energy is conserved on the flowsheet's method in both modes.**
- `duty`: for an adiabatic model, or one with a given duty. Q is exact; T_out,j = f_T,j + θ. θ is the difference, in one number with a meaning. It is reported always; above 1 K it is a notice; above `shift_limit` of the instance (default 30 K) a check fails.
- `temperature`: for a model with heat exchange inside, or an isothermal one. T_out is the model's; Q follows. If the model reports its own duty Q_m, the run reports Q - Q_m, and its size as a temperature, (Q - Q_m)/Σ ṁ_j c_p,j.
- Every component that the conserved rows allow to change needs a formation enthalpy: else `component_not_reaction_consistent(<c>)`, as `units_v2/reacting.py`.
- Wording in the specification: "Give T as your model has it. Do not correct it. State which heats of reaction you use."

The prototype's model has one heat capacity for all components, and θ was -25, -11 and -3 K at conversions that fall with the recycle (run). A careful model should give a few kelvin; that is a fact to measure (section 14, F2).

## 7. Derivatives
- **Model's own:** `linearize` once per Newton iteration, at a state whose `calculate` is in the cache. `null` columns are filled by differences.
- **Differences by the host:** forward, step h_i = 2 √ε' · max(|u_i|, typical_i). The step turns round when it would leave the `call` range. Cost: K(C + 2) + N_par calls, fewer with an input known to be without effect. The option `workers` (default 1) spreads them over children; the result is the same for any number (R1).
- **typical_i is above 0 for every input,** since 5.2 weighs an entering component with it and the step must not be 0. The description's own value, else: component flow max(0.1 · the port's total flow, 0.01 · the port's nominal total flow); T 300 K; P max(its value, 1e3 Pa); duty max(|Q|, 1e3 J/mol · the nominal total flow of the inlets); parameter max(|its default|, 0.01 · the
  width of its `call_range`), the latter alone for a `null` default. At a port without flow the error of a difference is then 50 √ε' of Σf over the nominal flow, 0.05 at ε = 1e-6.
- **A parameter at which a product is absent** has derivative 0 for that product (5.2, step 0). A specification on it then needs a start at which the product flows.
- **How accurate must it be for Newton?** An error E in J gives a linear rate of about ‖J⁻¹E‖. At ε = 1e-6 a largest scaled error of 0.07 (largest entry 3.2) cost no iteration; 1.8 cost none here; 130 cost three (run). A trace component with a strong effect needs its own `typical`: a step of 2e-4 of the total flow is then too long.
- **Secant matrix (Broyden) instead of differences.** From a zero matrix, with D6's scales, it converged 180 of 180 times with 8 to 13 calls (medians; 19 at most), against 33 to 54 for differences (run). That is a real saving for a slow model without derivatives. Projected as any other derivative, it keeps the balances too (claim 2). It is **not** in the first version: the
  matrix depends on the path, so it is no property of a state (I2), the rank screen needs a true Jacobian anyway, and with the kind scales the variant that starts from differences failed once. It is WO12, and the trigger has a number: a median above 60 s per flowsheet solve on an acceptance model with `derivatives: none` and 4 workers.
- **Optimisation (WO11)** accepts level `optimisation` only (K10, K11), for every input and every decision. Else `OPTIMIZATION_ROUTE_UNAVAILABLE(external_unit)`, as today's refusals.

## 8. Prototype: what was measured
`recycle.py`: a shift membrane reactor with a closed form (6 components, one a 0.25 ppm trace that alone carries its element; outlets retentate and permeate), a mixer, a recycle with purge 0.5, 0.05 and 0.005, the package's own `solve_newton`. The repeatability error is random in the bits of the input: the worst case. 20 draws per line; `measured.txt` has all lines.

| Purge | Derivative, ε = 1e-6 | Converged | Iterations | Calls | Flow error, relative | T error |
| --- | --- | --- | --- | --- | --- | --- |
| 0.5 | exact / differences | 20 / 20 of 20 | 3 / 3 | 6 / 33 | 1.5e-7 / 1.3e-7 | 1.1e-4 / 1.2e-4 K |
| 0.05 | exact / differences | 20 / 20 | 4 / 4 | 7 / 43 | 4.9e-7 / 4.7e-7 | 0.9e-4 / 2.0e-4 K |
| 0.005 | exact / differences | 20 / 20 | 5 / 5 | 9 / 54 | 8.4e-7 / 5.6e-7 | 1.4e-4 / 1.2e-4 K |

- At ε = 1e-4 both still converge 60 of 60; flow errors are then up to 9e-5 and T errors up to 0.015 K. A volume moved by a specification on a permeate flow: 3 to 4 iterations, with both derivatives.
- **Failures, kept:** kind tolerances at ε = 1e-6: 0 of 60. Kind scales: 17, 18 and 20 of 20. The secant form that starts from differences, kind scales, purge 0.005: `LINE_SEARCH_FAILED` at iteration 1.
- **A solution outside the `call` range** ends as `STAGNATION` at the limit (H2O/CO 2.500 where 2.5 is the limit). The word does not help the user. So: when an attempt fails and a trial was refused for a range, the result names it: `external_range_limits(<unit>, <quantity>, <limit>, <refused trials>)`.
- **All model rows and the repaired projection** (`fix1.py`, lines F1 to F9; again with Revision 2 in `fix2.py`, lines R1 to R8; the table above has Revision 0's balance rows). The recycle with either outlet first, ε = 1e-8, 1e-6 and 1e-4, exact and differences, three purges: 720 of 720 converged, with the medians of the table; element balance at most 7e-15 mol/s. DC1's seven
  cases and three more: 400 of 400, every absent flow exactly 0. Components absent from the start that enter in the first step, df wrong by 10 %: 40 of 40, the balance after that step open by 2e-15 mol/s; Revision 0 gave 40 `BOUND_BLOCKED`.
- **A failure, kept:** from 400 starts that were 1 to 3 times off in every flow, with CO inhibiting its own conversion, 127 do not converge with the opening rule (101 `BOUND_BLOCKED`, see F9) and 201 without it; the old rows fail as often (127 and 202).
- **Revision 2** (`fix2.py`, the lines C2 to R8): DC2's failed cases 3b, 3c, 4a, 5a and 5b all pass. CO slips of exp(-30) to exp(-1e5), starts up to 50 % above the feed, ε = 0 and 1e-6: 400 of 400 converged (Revision 1: 369). An inert of 0 to 1e-8 mol/s, 24 settings of share and start: 960 of 960 (Revision 1: 409). 600 random recycles with traces from 1e-18 mol/s: 598 (Revision
  1: 307; DC2's limit 1e-10: 395). Flowsheets of two and three units in series, every plan order tried, and both rings with a mixer: |B| ≤ 2.2e-15 mol/s.
- **Not shown:** a strongly nonlinear reactor (ignition, several steady states), flowsheet property methods, external units in a flowsheet with a flash, a reactant that vanishes steeply (F9).

## 9. Process, record, replay, certificate
**Process.** One child per unit and run, in the isolation profile `external-subprocess-v1` with its environment allowlist, one thread, private directory, lifeline and kill chain (`adapters/external/launcher.py`), on all four platforms. A call that passes `limit_s`, or a crash, ends the run: `EVALUATION_ERROR`, `external_timeout(<unit>)` or `external_crashed(<unit>)`. Neither is
ever a refused trial, since a clock must not steer the path. On POSIX only the child is ended: **a program that the model has started computes on, unless the model itself ends it**, as `run` of the template's `ofs_unit.py` does (ruling (d) of review 2). `not_converged` and `failed` at a trial state are refused trials; the first state ends the attempt with the model's own sentence. Budget: 2000 distinct calls per run (`max_external_calls`).

**Cache.** Key: the exact bits of u, the unit, values or Jacobian. First answer counts, for the whole run.
**Record.** `external-calls.jsonl` in the bundle: per unit the description, its SHA-256, the file digests, the fingerprint, the platform, settings, constant set with misfit; then per distinct call in order: purpose (`start`, `trial`, `difference`, `jacobian`, `verifier`), u, status, y, J, the three tests of 5.2 (each `{at, value, limit}` of the row or component with the largest value over limit, or `null`), the components that step 0 (c) passed through with their outlet, reports, seconds (never compared). y is the model's own answer,
never p. The manifest holds the SHA-256. Class R3.

**Replay without the model.** The unit is rebuilt from the recorded description, with no plugin: `extension_unavailable` is not raised for this class. Call n gets record n when its u agrees: bit for bit on the same platform identity, else within ADR 0007 D2. The replay then projects the recorded y again with its own u, as it does J; a recorded p would leave B open by the
difference of the two u. Otherwise `external_record_diverged(<n>)`, verdict `MISMATCH`. The report says `external_results_replayed_from_record(<n>)`: it shows that the flowsheet follows from the recorded answers, not that the model gives them.

**Certificate.** The verifier starts a fresh child, calls once at the solution, and checks: every model row within τ; the three limits of 5.2; the projection with its own code; the ranges; the shift. **Its balance check carries I3, since no row does:** |A (Σ_j n_j - Σ_k n_k)|_e ≤ 3.1e-8 mol/s, summed exactly as check V1 of `verify/reaction_check.py`, with the value relative to
the row's own flow beside it; else `external_balance_open(<unit>, <row>, <mol/s>)` and no certificate. The energy check is the existing one. The rank screen uses `linearize` or differences from that child. Always: limitation `external_model(<unit>, <description sha>, <constant set>)`, in words: "The flowsheet's equations hold with the answer that this model gave at this state.
The equations inside the model, its grid error (as stated: ...) and its fit to data were not checked." With differences also `jacobian_approximate(<unit>)`. The status may be `VERIFIED`, with that limitation: the coupling is solved and re-evaluated, as in ADR 0034 D3. This differs from co-simulation, whose splitting error is unknown. In a replay the fresh call is answered from
the record, and the certificate says so (question U1).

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
| G2 | The prototype's flowsheet through the product, closed-form model, exact derivatives, purges 0.5, 0.05 and 0.005: flows within 1e-7 relative of a successive substitution in a separate script with the same property method, converged to 1e-12; at most 8 Newton iterations. Run through the public route with its default policy: this run, not the prototype's, is the evidence for the scales of 5.3 |
| G3 | The same with ε = 1e-6, 20 draws, exact derivatives and differences: and with either outlet declared first: 240 of 240 `CONVERGED` and certified; element balance ≤ 3.1e-8 mol/s and ≤ 1e-10 of the row's own flow in each. As G2: the product's run with its default policy is the evidence for the scales |
| G4 | The block's Jacobian with the model's derivative against a complex or 60-digit reference: ≤ 1e-9 scaled; claim 2 for random df, the cases of `closure` in `fix2.py`: ≤ 1e-11 mol/s per mol/s, at most 0.1 % of the columns above 1e-12; no entry of an input above 0 in the row of a flow 0; DC1's case of an absent inert: 1 to 1e-12 |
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
| G17 | **A fully converted reactant:** CO slips exp(-30), exp(-48), exp(-100), exp(-600) and exp(-1e5), and no CO in the feed; 40 starts each between 0 and 50 % above the feed: 240 of 240 `CONVERGED` and certified; CO exactly 0.0 from exp(-48) on and without CO in the feed |
| G18 | **Openings:** components absent from the start that enter in the first step, df wrong by 10 %: 40 of 40, element balance after the first full step ≤ 1e-12 mol/s. A stored state with the feed changed by 1e-7, 1e-6, 5e-6 and 0.3, for one unit, two and three in series in every plan order, and two in a ring with a mixer: element balance ≤ 1e-12 mol/s. A ring without one: `external_ring` |
| G19 | **Traces:** the 24 settings of the inert in `dust` of `fix2.py`: 960 of 960 `CONVERGED`. Its 600 random recycles: none blocked by a flow of which the model's answer is 0, and at most 2 blocked in all (F9) |
| G20 | **Limits:** 10000 exact splitters and 10000 exact reactors with traces to 1e-18: 0 refused, 0 notices. The wrong models of `refusals`: each refused, accepted or noticed as in `measured.txt`, lines H2 |
| G21 | **Steep reactant, open (F9); not a gate of WO1 to WO7:** slip 5 % with +30 K, 5e-5 with +10 K, 2e-9 with +10 K (`steep`): 3 of 3 `CONVERGED`. Today 0 of 3 |

## 13. Work orders, in order
Each ends with its tests, codehealth 9.0 or higher for new files, and a line in `docs/X27_DECISIONS.md`. WO1 to WO7 are a complete, useful release; WO8 and WO9 give the acceptance; WO10 to WO12 can follow. DC1 and DC2 are done; no third check is planned. **The tests of WO3 repeat `fix2.py`'s runs** and are the evidence, with the list below the table.
| WO | Lane | Content and files | Accepted when |
| --- | --- | --- | --- |
| WO1 | build, Sonnet | `schemas/external-unit.schema.json`, `schemas/external-calls.schema.json`; `registry/external.py` (`external_descriptor`); manifest: `multiplicity: "optional"`, trigger as a list; codes in the message catalogue | schema fixtures, 10 valid and 20 refused; G1 |
| WO2 | build, Opus; design review | `units_v2/types.py`, `units_v2/compile.py` (5.5), `RowSpecV2.tolerance`; scales in `application/v2_compiled_run.py` (5.3) | a toy block unit compiles and solves; G1 |
| WO3 | build, Opus; design review | `units_v2/external_block.py`: cache, the projection of 5.2 (steps 0 to 3, the three limits), differences, ranges, zero feed; numpy only | G4, G19, G20; the list below |
| WO4 | build, Opus | `adapters/external/session.py` on `launcher.py`'s environment and kill chain; `examples/external/template/`; `examples/external/shift_reactor/` (the prototype's closed form, standard library only) | G8, G9 |
| WO5 | build, Opus; design review | `units_v2/external_unit.py`: declaration, rows, forms, start, flow order and `external_ring`, the opening and the closing rule in the route, reactivation | G2, G3, G5, G6, G16, G17, G18; G21 as a known failure, marked as such |
| WO6 | build, Opus; design review | the record, `run/replay_v2.py`, `verify/external_check.py` (own projection code, the balance check), the limitations, `external_range_limits` | G7, G10 |
| WO7 | build, Opus; text by design | the kit and its command; the specification and the pymrm annex | each of K1 to K11 has a model that passes and one that fails |
| WO8 | build, Opus | `packages/openflowsheet-pymrm/`; one existing pymrm model made cold and given derivatives (4.5) | G11, G13 |
| WO9 | trial: a fresh agent gets the specification, the template and the kit only, no repository | one pymrm model and one without it; list of guesses; repairs of the text | G14, then G12 |
| WO10 | build, Opus | `packages/openflowsheet-fmi/`: an FMI child that speaks `ofs-unit-v1`, the name map, the FMI annex | G15 |
| WO11 | design (ADR 0071 amendment), then build | level `optimisation` in the optimiser | the registered KKT tests with the closed-form model as a unit |
| WO12 | design, only on section 7's trigger | the secant matrix in the solver's wrapper | calls ≤ 15 where differences need ≥ 50 |

**More acceptance, from review 1** (`docs/reviews/X27-review1.md`; its labels). Each line is a test of the work order named.
| WO | Accepted when, also |
| --- | --- |
| WO4 | `hello` compares `description_sha256` by the rule of `ExternalDescription.sha256` (line ends read as LF): a checkout with CRLF does not end the run `external_environment_changed` (N3) |
| WO4 | `external_timeout` and `external_crashed` reach the run typed: an exception of a block other than `DomainError` now leaves `values` as CasADi's text, so the work order adds a typed way out of `compile/casadi_backend.py` (N2) |
| WO5 | a required port without a connection is refused at validation, typed; today `solve` ends `internal_error` (N1) |
| WO5 | each of these moves `model_version` or `constants_sha256` (ruling 2): (a) one byte of the description and of each listed file; (b) one byte of the core's `external_unit.py` and `external_block.py`, which neither the descriptor's modules nor the compiler's set covers today; (c) each setting, so the unit fills `structural_parameters`; (d) the constant set |
| WO5 | (e) two compiles give equal tolerances and block inputs: both are functions of (a) to (d) and the policy alone (ruling 2) |
| WO5, WO6 | `fresh_compile` and `pinned_compile` get unit objects with their own `calls`: a test counts the children and shows that the verifier's answer comes from a fresh one, not from the solver's cache (ruling 1) |
| WO7 | the kit refuses, or names in words: a default outside `call_range`; a `data` range that does not meet `call`; one quantity with two ranges; and it takes both limits where a parameter is limited in `ranges` and in itself (N4) |
| WO7 | the kit says that it cannot see the modules that the command imports, nor the files of a directory that it is given (M2) |

**The tests of WO3** (names are the functions of `fix2.py`, whose seeds and numbers they keep; the flowsheets of the prototype become test support, `solve_newton` is called directly):
1. `closure`: claim 2 with two inlets, df of order 1 and down to 1e-20, cancelling entries, four flow scales; no foreign entry in the row of a flow 0. 2. `one_sided`: claim 3, largest gap ≤ 2e-5 at a model derivative wrong by 1e-3. 3. Claim 1 against rationals (`dc1_check.claim_1`) and DC2's 3a at traces of 1e-4 to 1e-12.
4. `dust`: the ten lines of CO slips (DC2's 3b), the 24 of the inert, the four of `heated` (3c). 5. `traces`: 600 recycles. 6. `refusals`: 5a (5 models), 5b (20000), the 7 wrong models, the 7 lines of F7. 7. `floors`: CO that enters outlet 2 stays there at typical 0.1, 0.01 and 1e-6. 8. `cases`: DC1's ten. 9. In `dust`, two outlets of equal flow and either one empty, with an inert of 1e-15 mol/s: 120 of 120 converged. WO5 repeats `opening`, `restart`, `small`, `recycles` and `steep` in the product.

## 14. Risks and open points
**Facts to measure** (each with what to do meanwhile):
- F1. D6's scales take weight from the model rows far from the solution. The prototype's reactor is mild. *Measure:* G12's models and one reactor near ignition. *Meanwhile:* D6; the fall-back is the line-search allowance (60 of 60, no weight lost).
- F2. The size of θ for careful models. *Meanwhile:* notice at 1 K, limit 30 K.
- F3. How often an exporter's FMU computes its outputs in Initialization Mode. *Meanwhile:* WO10 accepts only FMUs that pass K2 and K3 there.
- F4. Whether the rank screen with difference Jacobians gives false alarms at small purges. *Meanwhile:* screen as today, with the limitation `jacobian_approximate`.
- F5. Replay across platforms when a line search is decided by the last digits. *Meanwhile:* `MISMATCH` is reported as such; exact replay is promised on one platform identity only.
- F6. `RowSpecV2`, the `ProblemSpec` and the manifest are read by the optimiser, the dynamic route and the template code: WO2 searches every reader of `blocks` before it writes.
- F8. The limits 1e-13 (roundoff), 1e-3 (notice) and 0.1 (refusal) are chosen, not measured on real models. A model that solves with an absolute tolerance above 1e-13 of its flow is refused at its traces. *Measure:* K2's largest defect and correction for G12's models. *Meanwhile:* as written; they are three constants in one place.
- F9. **A reactant that vanishes steeply stops Newton** (DC2, H4; in the Newton core, not in the unit). When one step changes ln f of a small flow by more than about 1, it lowers the flow below 0 to first order. The step is cut, the flow lands on 0, and the next direction points outward, although the model's answer there is above 0: `BOUND_BLOCKED`. *Measured* (`steep`,
  exponent growing 2 % per K): blocked at a slip of 5 % and +30 K, 5e-5 and +10 K, 2e-9 and +10 K; converged at 5 % and +10 K, 5e-5 and +3 or -10 K, 2e-9 and +3 K. 101 of 400 rough starts (DC2 counted 97 of its 99 at CO in the retentate); 2 of 600 random recycles, at slips of 4e-13 and 9e-13 of the flow. An isothermal recycle, slips exp(-3) to exp(-28): none of 640. It is never a wrong
  result, only a missing one. *Fact needed:* the cause that X28F-COLD finds for a similar ending; whether the package's own reactors have it too. Then a decision of the design lane on the core. *Goes on without it:* WO1 to WO8 and WO10, gates G1 to G11, G13 to G20. *Needs it:* G12, since a reactant that is almost used up while the temperature rises is ordinary for a reactor;
  with it WO9's close, and G21. *Meanwhile:* `BOUND_BLOCKED` with the flow's name (`blocked_by`); if G12 meets it, G12 has failed, and no start made by hand repairs it.

**Questions that only the user can answer:**
- U1. May a flowsheet with an external unit be called `VERIFIED`, with the limitation in words? *Default:* yes, as ADR 0034 does now. Alternative: a word of its own, such as `VERIFIED_WITH_EXTERNAL`.
- U2. May the command line register a model that is not a Python package (`external add`)? It is the door for people with other tools, and it lets a local user point to any program. *Default:* yes, command line only.
- U3. Which release takes what? *Default:* WO1 to WO9 in one release, WO10 in the same one if it does not delay it, WO11 after.
- U4. Where do the adapters live? *Default:* as packages in this repository, released apart, until a second maintainer exists.
- U5. Which two acceptance models? *Default:* an existing pymrm reactor model that is public, and the closed-form or a small ODE model in plain Python.

## 15. What changed after the checks
**Revision 1, after DC1** (its G-numbers): no balance row, all m C flow rows are the model's, so the opening rule (G1, G6, G7); weights for absent components and the pass-through (G2); the limit 1e-13 on the flow itself (G3); the defect's denominator with both signs and both sides (G4); notice and refusal of a correction (G5); two claims struck (G8).

**Revision 2: what changed after DC2** (its H-numbers)
- **H1** (a cleaned flow kept its derivative): step 0 (b), by the input's own value and without a limit; (c), a residue passes. The repair is wider than the finding: an inert at 1e-10 mol/s blocked as well, also with DC2's limit of 1e-10.
- **H2** (exact models refused at a trace): allowances E_e, q⁰ and m d Σf in the three limits, and the list of errors that sums cannot show.
- **H3** (B_0 ≠ 0 in series): opening in flow order; `external_ring`. New beside it: the closing rule, for the restart that DC2 read.
- **H4:** risk F9 and gate G21, not solved here. **H5:** the threshold of step 3 is 1e-12 instead of 1e-9. **H6:** floors for typical_i (section 7).
- The replay projects the recorded y again (section 9). Step 3 passes to the outlet with the largest flow, not to outlet 1, which may be empty. New gates: G19 to G21. Risk F7 (two units that feed each other) is closed by H3.
- **After WO3 and DC3** (`docs/reviews/X27-DC3.md`): a trace that alone can close the rows took their roundoff and got a flow below 0. Step 1, the limit of "Left open", and claims 1 and 4 are changed in 5.2. *Still open:* a trace fed at 1e-16 mol/s or less into a recycle whose bulk reacts can end `BOUND_BLOCKED` (39 of 720; at 1e-15 none of 640); above some 7000 mol/s the remainder can pass the certificate's 3.1e-8 mol/s, and the run then converges without a certificate. Neither gives a wrong result.
