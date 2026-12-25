# TX registration: the 0.8 dynamic cases, their references and the integrator criteria

**Status:** registered 2026-12-22, design lane (`specifier`), work order LINE07-D08-TX; amended the same day by LINE07-D08-S0 (section 12). **Not reviewed.**
**Authority:** this document fixes *what is computed and how it is judged* for the roadmap's 0.8 acceptance ("a flash drum
with a phase-change event and a PI level loop; a co-simulated unit; the integrator agrees with IDAS on the registered set").
It does not fix how the software is built: ADR 0066 (F7, Proposed) and TX's own ADR do.
**Consistent with:** ADR 0066 D2, D4 to D7, D14, D15; ADR 0065 D10; ADR 0008 Amendment 1 (U-H.1 to U-H.7); foundation rulings
Q1.R7 to R10, Q1.A11 to A13, Q5.R9, Q5.R11; `F7-rulings.md` R1 to R3; `target-architecture.md` 2.5.4 and 9.6. Where it finds one of them short, section 9 says so.

**Files** (all in `docs/derivations/scripts/`):

| File | Content |
| --- | --- |
| `tx_cases.py` | data, rows, events, grids and scales of every case, in one definition for all arithmetics |
| `tx_radau.py` | Radau IIA collocation in 40-digit `decimal` |
| `tx_reference.py` -> `tx_reference.json` | the expectations; `--check` recomputes and compares bytes (about 80 s of one core); refuses to emit when a claim fails |
| `tx_idas_probe.py` -> `tx_idas_probe.json` | IDAS on every case: measured floors, class R3, never an expectation; `--check` re-measures and judges the inequalities |

The tables below quote rounded values. **The JSON is the expectation**; the text is not.

## 1. The registered set

| Case | What only it exercises | Reference | Key numbers |
| --- | --- | --- | --- |
| TX-1 linear heated tank | time event; two coupled holdups; derived T | closed form | m(2000 s) -> 1500 kg |
| TX-2 two tanks, PI level loop | `state_rate` column, `steady_at_t0`, piecewise-linear input, oscillation | closed form | r(0) = -8 s, damped |
| TX-3 dimerisation loop | nonlinear algebraic loop with a second, wrong root | closed form (Lambert W) | x(0) = 0.3, y(0) = 0.9 exactly |
| TX-4 flash drum, fixed valve | phase appears and vanishes; compressible flooded state; 0.05 s layer in a 4000 s run | Radau, 2 orders | 357.857107 s, 2490.824606 s |
| TX-5 evacuate to empty | drain event at a finite rate; the run ends there, typed | closed form | drained at 125.276297 s |
| TX-6 Robertson | stiffness over 11 decades | Radau, 2 orders | C = 0.01 at 0.264019078 s |
| **TX-7B** PI loop that saturates | regime events, back-calculation | Radau, 2 orders, and closed form | saturated 72.289365 to 179.798140 s |
| TX-8 co-simulated jacket | exchange step, interface energy, splitting error | closed form | splitting error 1.396e-3 at H = 10 s |
| **TX-9B** drum with PI level loop | everything at once: the line's acceptance case | Radau, 2 orders | 4 events: 357.857, 608.489, 2218.972, 2417.896 s |

These nine are **the set**. The controller law is `F7-rulings.md` R1 (back-calculation, tracking time tau_i).

**Counterexample, not in the set:** TX-7 and TX-9 under the frozen integral, the rule of `target-architecture.md` 9.6 until R1. They have solutions, kept in the JSON unchanged, and serve as mutations of
TX-7B and TX-9B; their neighbours TX-7S and TX-9 with tau_i = 100 s have none (section 3.7). TX-7S under back-calculation is a further test of the law (TX-A11).
**Moved to X26:** TX-5's dormancy and refill, t > t_d. F7 ends a run at the drain event (F7-refresh U-1, ADR 0066 A-5), because dormancy needs the zero-holdup forms and re-seeding that X26 is the first to use.
Their values stay in the JSON, marked by `scope`.

## 2. Form, weights and the criterion

**Form.** Every case is semi-explicit: `dx_i/dt = F_i(t, x, z)` on the first `nd` rows, `0 = F_i(t, x, z)` on the others.
This is ADR 0066 D4's `G = F(x) - M xdot` with M a constant 0/1 selection. Differential columns are amounts, masses,
internal energies or rate states, never T, P or an enthalpy. An implementation may carry more algebraic columns (flows,
split fractions, compositions) if it reports the registered ones; it may not replace a differential column.

**Level.** The cases are problems (rows with a `differential_map`), so the integrator can be judged before any dynamic
`std.*` unit exists. TX-1, TX-2 and TX-7B are liquid tanks with a free level and *no pressure*; their liquid has v = 0, so
h = u and no boundary work arises. They do not admit ADR 0008's isobaric free-volume vessel (U-H.8), which stays refused.
TX-4 and TX-9B are rigid vessels (U-H.2, U-H.3) and may also be built as a flowsheet; the same tables judge that run.

**Error measure.** For a run y with reference y*, over all grid times and all columns,

    E = max |y_q(t) - y*_q(t)| / s_q,        s_q = `scales` in the JSON.

**Weights.** The run uses reltol = rtol and abstol_q = rtol s_q in the weighted RMS norm, algebraic columns included.

**Criterion constant: C = 100.** A run passes when E <= C rtol. *Why 100:* IDAS, an independent code with the same method,
measured E/rtol between 0.004 and 22.1 at rtol = 1e-4, 1e-6 and 1e-8 over the nine cases, so C leaves at least a factor of 4.5
above a mature code. *Why not larger:* every mutation control moves E by at least 2.2e-3 (section 7), 22 times the band of
1e-4 at rtol = 1e-6 and 2200 times the one at 1e-8. **rtol = 1e-4 alone decides nothing**: its band, 1e-2, is wider than
some mutations. The reference error (at most 1e-17) and roundoff are far below: the worst roundoff is the flooded drum's
P = P_r + (1 - V/(n v_0))/kappa, where one ulp of n is 2e-7 Pa, 2e-12 of s_P, against a band of 1e-6 at rtol = 1e-8.

**Event times.** Each event carries tau_e = sum_q |dg/dv_q| s_q / |dg/dt|: to first order a trajectory within E of the
reference locates the event within tau_e E. The band is |t - t*| <= C rtol tau_e. IDAS measured at most 4.3 rtol tau_e at
rtol = 1e-4 to 1e-8 and 5.8 at 1e-10. Example: TX-4's appearance has tau_e = 2075 s, so 0.21 s at rtol = 1e-6 and 2.1 ms at 1e-8 (IDAS: 0.45 ms and
0.030 ms). This is the accuracy of the *trajectory*; the accuracy of the *root on the interpolant* is Q1.R10's
tau_loc = 1e-14 (|t| + |h|) and is asserted apart (TX-A3). There g is evaluated on the *interpolated* columns, T and P included: its roundoff is
then a few 1e-15 at TX-4's appearance, against a band of 6e-14. Re-solving P from the interpolated N would put 1e-12 of noise on g and break the band.

## 3. The cases

Rows are written here for the reader; `tx_cases.py` is the exact form. Grids: TX-1 every 100 s to 2000; TX-2 every 50 s to
1000; TX-3 every 10 s to 200; TX-4, TX-9 every 200 s to 4000; TX-5 every 20 s to 300; TX-6 t = 0 and 4 x 10^k s, k = -1 to 10;
TX-7 every 50 s to 1000; TX-8 every 50 s to 1000. At a grid time that is also an event, the value is the one before it.

### 3.1 TX-1: linear heated tank

    dm/dt = F_in - F_out,   dU/dt = F_in c (T_in - T_ref) - F_out c (T - T_ref) + Q
    0 = F_out - k m,        0 = U - m c (T - T_ref)

F_in = 2 kg/s, then 3 kg/s from t_s = 400 s. *Solution:* both holdups relax with rate k: y(t) = y_ss + (y_a - y_ss) exp(-k (t - t_a))
with m_ss = F_in/k and U_ss = (F_in c (T_in - T_ref) + Q)/k. *Consistency:* (m_0, U_0) = (400 kg, 3.2e7 J) give F_out = 0.8 kg/s and
T = 320 K; not a steady state. *Why:* the cheapest case with a time event off any natural step.

### 3.2 TX-2: two interacting tanks under a PI level loop

    dm1/dt = F_in(t) - F12,   dm2/dt = F12 - F_max u,   dr/dt = sp - pv
    0 = F12 - k12 (m1 - m2),  0 = pv - m2/M,  0 = u - [b + K_c (sp - pv + r/tau_i)]

F_in ramps from 10 to 13 kg/s between 100 and 200 s. The integral row is ADR 0066 D2(b)'s: gains act in the output row. K_c = -2
(a high level opens the outlet). *Consistency:* `steady_at_t0`: m1 = 1000, m2 = 500 kg, u = 0.5 and
r_0 = tau_i (u - b)/K_c = -8 s. The bias is 0.3, not 0.5, so that r_0 = 0 is wrong. The run must hold this steady state for 100 s.
*Solution:* the exponential of the linear system, with the ramp as two extra states. u stays inside (0, 1): no saturation.

### 3.3 TX-3: index 1 with an algebraic loop

A monomer (x) and its dimer (y = K x^2) in fast equilibrium; only the monomer is consumed. The holdup is the conserved group
n = x + 2 y (Q1.R7: a fast reaction adds no balance term).

    dn/dt = -k x,   0 = n - x - 2 y,   0 = y - K x^2

Eliminating, (1 + 4 K x) dx/dt = -k x, so ln x + 4 K x = ln x_0 + 4 K x_0 - k t, that is
x = W(4 K x_0 exp(4 K x_0 - k t))/(4 K). *Consistency:* n_0 = 2.1 with K = 10 gives x_0 = 0.3, y_0 = 0.9 exactly. The initial guess
of the algebraic columns is registered as (1, 1), which is **inconsistent**; re-initialisation at fixed n must reach (0.3, 0.9).
The other root, x = -0.35, y = 1.225, satisfies the rows and is wrong.

### 3.4 TX-4: flash drum through its bubble point and back

A rigid drum of V = 1 m3 holds components A and B (SYN-001's A and B: c_p = 100 J/(mol K) in both phases, L = 25 and 30 kJ/mol, T_b = 320 and 360 K
at P_r = 1 bar, v_0 = 1e-4 m3/mol) with one change: the liquid is compressible, v_L = v_0 [1 - kappa (P - P_r)], kappa = 1e-9 1/Pa. Without it a
flooded vessel does not determine its pressure (U-H.7). With G(P) = integral of v_L dP = v_0 [dP - kappa dP^2/2], dP = P - P_r:

    h_L = c_p (T - T_r) + G(P),   h_V = c_p (T - T_r) + sum y_i L_i,   v_V = R T/P
    K_i = (P_r/P) exp[(L_i/R)(1/T_b,i - 1/T) + G(P)/(R T)]

These follow from g_L = a(T) + G(P) + RT ln x_i and g_V = a(T) + L_i - T L_i/T_b,i + RT ln(y_i P/P_r) (SYN-001 with v_i (P - P_r) replaced by G), so the
model is thermodynamically consistent; the generator checks equal potentials at every two-phase grid point.

Columns N_A, N_B, U; T, P, psi (vapour mole fraction of the contents), n = N_A + N_B, z = N/n:

    dN_i/dt = F z_F,i - F_L x_i - F_V y_i
    dU/dt   = F h_F - F_L h_L - F_V h_V + Q
    0 = n [(1 - psi) v_L + psi v_V]/V - 1
    0 = n [(1 - psi) h_L + psi h_V] - P V - U
    0 = sum z_i (K_i - 1)/(1 + psi (K_i - 1))   with vapour;     0 = psi   without
    x_i = z_i/(1 + psi (K_i - 1)),  y_i = K_i x_i,  F_L = C_L u (P - P_b),  F_V = C_V phi (P - P_b),  phi = n psi v_V/V

u = 1. The vapour outlet draws in proportion to the void fraction phi, so it opens continuously. (Corrected: a flow that jumps at psi = 0 does *not* chatter here. The flooded drum is rigid, a larger draw
lowers P, and the vapour grows faster, 0.052 against 1.4e-5 mol/s. TX-9B with such a valve gets 12 phase events, a slow cycle. A *liquid* that forms in a dry drum under an open valve does slide: `F7-rulings.md` 3.2.) Q = 100 kW until t_c = 2000 s, then 20 kW.
Events: `vapour_appears`, g = sum z_i K_i - 1, rising, without vapour; `vapour_vanishes`, g = psi, falling, with vapour.
Neither changes a holdup; T and P are continuous across both.

*Consistency:* the drum starts flooded at the unheated steady state: T = T_F = 320 K, P_0 = P_b + F/C_L = 1.5 bar, psi = 0,
N_i = z_i V/(v_0 [1 - kappa (P_0 - P_r)]) = 5000.25001250 mol, U_0 = n h_L - P_0 V. Only the heater moves it. T and P follow from (N, U).

*What happens:* boiling starts at 357.857107 s; pressure rises to about 1.9 bar while liquid is expelled, then settles at 1.37 bar and
349 K with 36 % void; after the duty drops the bubble shrinks and vanishes at 2490.824606 s at 1.07 bar, and P then jumps to 1.5 bar with time
constant n kappa/C_L = 0.05 s. That layer is why the case is stiff only after an event.

### 3.5 TX-5: evacuate to empty (0.8); dormancy and refill (X26)

Q1.A11's rigid gas vessel (its gas and its R), with an outflow that is not constant, so BDF has a truncation error:

    dm/dt = F_in - F_out,   dU/dt = F_in c_p T_in - F_out c_p T + F_out R_s T_0,   0 = U - m c_v T,   F_out = F_p + k m

The duty F_out R_s T_0 keeps the contents at T_0 = 300 K. *Solution:* m = (m_0 + F_p/k) exp(-k t) - F_p/k, U = m c_v T_0, empty at
t_d = ln(1 + k m_0/F_p)/k = 100 ln 3.5 s. The vessel empties at the finite rate F_p, so the event is transversal. **In 0.8 the run ends here,** `holdup_dormancy_unsupported(<unit>)`, trajectory kept: grid 0 to 120 s and the event are judged.

*The rest is X26's.* The event's action (Q1.R8) sets m and U to `+0.0`,
switches pump and duty off and books the removed content; T is null until t_r = 200 s, when 0.01 kg/s at 300 K enters. Then m = 0.01 (t - 200), U = m c_p T_in,
T = gamma T_in = 420 K exactly. *Consistency on leaving:* m = U = 0 and the T row is empty; the seed is u = h_in (Q1.R8), hence T = 420 K.
The null-T grid times are 140, 160, 180 and 200 s.

### 3.6 TX-6: Robertson

    dA/dt = -k1 A + k3 B C,   dB/dt = k1 A - k3 B C - k2 B^2,   dC/dt = k2 B^2,    (k1, k2, k3) = (0.04, 3e7, 1e4)

from (1, 0, 0) (H. H. Robertson 1966; Hairer and Wanner, *Solving ODEs II*, IV.1 and IV.10; problem ROBER of the *Test Set for IVP Solvers*). All three amounts are
differential, so A + B + C = 1 is a linear invariant of the method, not an equation. The reference meets the Test Set's published
solution at 1e11 s within 2e-14 relative, an independent check of the collocation. One record-only event: C = 0.01.

### 3.7 TX-7B: saturate and recover; TX-7 and TX-7S: the frozen integral as a counterexample

    dm/dt = F_in - F_max u,   dr/dt = e (tracking) or e + (1 - v)/K_c (saturated),   0 = pv - m/M,   0 = u - v (tracking) or u - 1 (saturated)
    e = sp - pv,   v = b + K_c (e + r/tau_i)

F_in = 23 kg/s on [50, 150) s, more than the valve's 20. Events: `out_max_reached`, v - 1 rising while tracking; `out_max_left`, the same function falling while
saturated. *Solution:* matrix exponentials while tracking; while saturated m is a straight line and r relaxes, independent of the level, to r_e = tau_i (1 - b)/K_c = -33.33 s: r = r_e + (r_in - r_e) exp(-(t - t_in)/tau_i).
So the output returns at 591.107 kg, below the 655.956 kg at which it saturated. *Consistency:* m = 500 kg, r = 0, steady until the pulse.

**TX-7** is the same case with dr/dt = 0 while saturated. Its output returns at exactly the level at which it saturated, at 173.313191 s. It is one frozen case that happens to have a solution.

**TX-7S** (frozen) uses tau_i = 6 s, F_0 = 14 kg/s, r_0 = -0.4 s. At the return, t = 195.601202 s, the tracking law gives dv/dt = +8.96e-3 1/s (back into the limit)
and the frozen law gives -1.8e-2 1/s (off the limit). Neither regime is admissible: **the frozen rule has no solution there**, and a
step loop switches on every step, for ever. The Filippov solution holds u = 1 until 198.587879 s. TX-9 with tau_i = 100 s fails
the same way at 521.168 s, so ordinary tuning reaches this. Under back-calculation both pass: TX-7S saturates at 58.797596 s and returns once, at 204.587879 s; TX-9B with tau_i = 100 s has its four events.

### 3.8 TX-8: a tank with a co-simulated jacket

The owner integrates the tank; the child (external, stateful) owns the jacket and is not visible to the owner's Jacobian:

    owner:  dU/dt = Fc (T_in - T) + q,   0 = U - mc (T - T_ref)
    child:  C_j dT_j/dt = q_h - UA (T_j - T_held)

**Exchange, step H = 10 s, t_n = n H:** (1) the owner sends T(t_n); (2) the child advances from t_n to t_n + H with that T held and returns the *mean* heat flow
q_n = (heat given up over the interval)/H; (3) the owner integrates the same interval with q = q_n held. Zero-order hold both ways, child first. The interface then
conserves energy exactly for any H. The child is its own closed form, so no error of the child enters. *Start:* everything at 300 K.

The registered values are those of *the co-simulated system*, an exact recurrence. They differ from the monolithic system, also in the
JSON, by a **splitting error of 1.396e-3, 6.917e-4 and 3.442e-4** at H, H/2 and H/4: first order, 14 times the band at rtol = 1e-6. No rtol reduces it. A report that calls the
result a solution of the coupled equations is wrong.

### 3.9 TX-9B: the line's acceptance case

TX-4 with u from a PI level loop on pv = 1 - phi (columns r, differential, and u, algebraic): sp = 0.8, K_c = -4, tau_i = 500 s, b = 0.5, limit 1, law as TX-7B. *Consistency:* specified:
the flooded drum has level 1, v = 1.3, so the run starts in `saturated_high` with r_0 = 0, and r = -62.5 (1 - exp(-t/500)) until the output leaves its limit; until then N and U are TX-4's. Event
sequence (R0): `vapour_appears` 357.857107, `out_max_left` 608.489361, `out_max_reached` 2218.971916, `vapour_vanishes` 2417.895850 s. **TX-9** (frozen, counterexample): 357.857107, 521.167840, 2225.681284, 2418.260702 s.

## 4. How the references were made

- **Closed forms** (TX-1, 2, 3, 5, 7, 7B, 7S, 8), 40 digits. TX-7B and TX-7S under back-calculation are registered from collocation and agree with their closed form below 1e-18; TX-9B's r agrees with its own while saturated. Each except TX-8 is also compared with collocation of the same registered rows
  (below 1e-18 in E, 1e-16 s in event times), so a slip in the formula or in the rows stops the generator. Second routes are missing for TX-7S's Filippov branch and for TX-5's refill, where only
  the T row is checked (the rest is linear in t).
- **Collocation** (TX-4, 6, 9, and the B variants): Radau IIA, stiffly accurate, on prescribed meshes, run at orders 13 and 17 (TX-6: 17 and 21). The registered
  bound is the difference of the two: at most 5.5e-20 in E for the drum, 8.7e-18 for TX-6. An event is located by solving for the step length, so no interpolant enters.
  During the work, halving the mesh moved TX-4 by 4e-20.
- **Not independent:** collocation and IDAS read the same rows. A wrong row in `tx_cases.py` would pass both. What guards the drum's rows is the potential
  check above, the ledger, and the reader of section 3.4: an implementation must take its rows from section 3, not import `tx_cases.py`.

## 5. IDAS

**What it is.** `casadi.integrator(name, "idas", dae, t0, grid, opts)`, CasADi 3.8.0, pinned in `requirements.lock` and importable in the environment today; nothing is installed.
CasADi vendors a patched SUNDIALS of the 2.6 line (inferred from its symbols and from CasADi pull request 4447; the wheel carries no version string).
Licences: SUNDIALS BSD-3-Clause (LLNL), CasADi LGPL-3.0-or-later; both ship in the wheel. IDAS runs in tests and in this probe only, never in a product route.
Not importable today, and not needed: `scikits.odes`, `scikit-sundae`, `sundials4py`, Assimulo.

**How it is run** (`tx_idas_probe.py`): one integrator per segment between discontinuities, restarted at order 1 from the consistent state; the weights of
section 2; `init_xdot` from the differential rows; `calc_ic` on, except at TX-5's refill; an event is the root of g(y(T)) in the end time T, bracketed around
the reference and solved by Illinois. CasADi's own event option is not used.

**"Agrees with IDAS" means**, on every case of section 1 and for the owned integrator at rtol = 1e-6 and 1e-8:

1. IDAS at rtol = 1e-10 meets its own reference, E <= 100 x 1e-10 (measured: at most 6.97e-9, TX-8; 2.72e-9 elsewhere; the counterexamples TX-7 and TX-9 are measured but not judged). If not, the comparison is **invalid**, not passed.
2. E(owned, IDAS) <= C rtol, with IDAS's values at 1e-10 in place of y*; the same for event times with tau_e.
3. The event ids and assignments are identical and in the same order.

It is a second, weaker judge: the references are the first. It has value where the references share a slip with neither code, and as the published gate of the roadmap.

**Measured** (E/rtol; accepted steps):

| Case | rtol 1e-4 | 1e-6 | 1e-8 | 1e-10 |
| --- | --- | --- | --- | --- |
| TX-1 | 1.60; 62 | 13.68; 212 | 6.22; 292 | 10.80; 485 |
| TX-2 | 2.66; 77 | 4.57; 153 | 6.54; 233 | 27.16; 526 |
| TX-3 | 2.99; 35 | 4.83; 74 | 5.11; 220 | 8.48; 423 |
| TX-4 | 3.21; 174 | 6.56; 411 | 22.07; 752 | 15.45; 1414 |
| TX-5 | 1.49; 42 | 4.26; 60 | 8.28; 104 | 4.79; 212 |
| TX-6 | 1.42; 257 | 2.27; 586 | 2.74; 1144 | 11.14; 2344 |
| TX-7, frozen | 3.74; 111 | 1.39; 192 | 5.43; 382 | 8.58; 622 |
| TX-8 | 0.00; 1100 | 0.33; 1362 | 21.73; 2105 | 69.71; 3174 |
| TX-7B | 3.76; 117 | 1.96; 207 | 6.96; 382 | 9.21; 844 |
| TX-9B | 3.02; 179 | 7.50; 418 | 11.59; 854 | 14.07; 1534 |
| TX-9, frozen | 4.08; 167 | 10.60; 398 | 6.98; 739 | 15.19; 1368 |

## 6. Order, error control, restart, conservation

**Order table** (`bdf` in the JSON). For dm/dt = F_0 - k m of TX-1 with exact history, the *numerical* result of a fixed-leading-coefficient BDF is itself a closed
recurrence: P interpolates the last k + 1 values, alpha_s = -sum_{j<=k} 1/j, and P'(t_n) - (alpha_s/h_n)(y_n - P(t_n)) = F_0 - k y_n (Brenan, Campbell and Petzold 1996, 5.2). The JSON gives y(1000 s) for orders 1 to 5
at h = 50 and 25 s (observed orders within 0.35 of k) and for steps alternating 60 and 40 s. This judges coefficients, not just a slope. A variable leading coefficient, a plausible
wrong implementation, agrees at constant steps and differs by 7.6e-5 (k = 2) to 5.7e-7 (k = 5) at alternating ones. The run imposes steps and orders through a decision record (ADR 0067 D8)
and history through the checkpoint body (ADR 0066 D14), so no test-only seam is needed. The corrector must use the current iteration matrix; the problem is linear, so one iteration is exact.

**Ledger** (O-10, ADR 0066 D15). Each flux of a balance is integrated by the same multistep formula as the holdups. Then `closure` is a linear invariant of the method: it is zero to
roundoff *whatever the truncation error*. The measure is |closure| / (|initial| + |final| + sum |integral of each flux|). IDAS measured at most 5.4e-13. The band is 1e-10: 180 times that floor, and
far below the rtol-sized closure of a ledger that integrates its fluxes by a separate quadrature. Closure says nothing about accuracy; TX-A1 does.

**O-10's trajectory tolerance.** Q1.A11's 1e-10 relative holds for a holdup that grows linearly, which BDF integrates exactly. It does not carry over to TX-5's exponential evacuation; there the band is C rtol. O-10's 1e-8 m_0 for
the drain defect stands: at a located event the content is at most |dm/dt| tau_loc = 0.004 x 1.3e-12 kg.

**Restart.** A checkpoint at an accepted step holds everything the next step reads (t, x, history, order, h, counters, discrete states, pending events, ledger partials, the child's state). What is *not* in it must not
influence the next step: if the iteration matrix is not stored, writing a checkpoint must force its re-evaluation in the uninterrupted run too. Then resuming is **bitwise** (same build and platform). A restart at order 1 from
x alone (a *cold* restart) changes the trajectory at the truncation level: IDAS measured at most 6.4 rtol at 1e-4 to 1e-8 except TX-1's 12.9 at 1e-6, and 27.3 at 1e-10. It is admissible only when the report says so.

## 7. Mutation controls

E of the mutated problem against the reference (generator claims: each is above 1e-3):

| Case | Mutation | E |
| --- | --- | --- |
| TX-1 | the inflow step taken 10 s late | 5.5e-03 |
| TX-1 | 1 % of the outlet enthalpy flow lost | 9.6e-03 |
| TX-2 | the ramp applied as a step at t_a | 1.6e-01 |
| TX-2 | the integral row dropped | 6.2e-01 |
| TX-3 | the dimer counted as one monomer unit | 8.8e-01 |
| TX-4 | U closed as an enthalpy (the -PV term dropped) | 6.5e-03 |
| TX-4 | the duty step taken 2 s late | 3.9e-03 |
| TX-5 | the vessel emptied at the last output before the event | 2.2e-02 |
| TX-5 | the refill seeded with T_in instead of the enthalpy | 1.2e+00 |
| TX-6 | k3 one per cent low | 2.3e-03 |
| TX-7B | the integral frozen while saturated (this is TX-7) | 1.2e+00 |
| TX-7B | no anti-windup: the integral runs while saturated | 1.5e+00 |
| TX-8 | flux sampled at the start of the interval | 2.4e-03 |
| TX-9B | the integral frozen while saturated (this is TX-9) | 4.1e-01 |
| TX-9B | no anti-windup: the integral runs while saturated | 3.1e+00 |

A suite in which any of these passes TX-A1 at rtol = 1e-6 is broken.

## 8. Assertions

Unless stated, "every case" is the set of section 1 (TX-7B and TX-9B, not TX-7 and TX-9; TX-5 to its drain event), the build is TX's owned integrator, and rtol is 1e-6 **and** 1e-8.

| Id | Assertion | Band | Floor below, error above |
| --- | --- | --- | --- |
| **TX-A1** | Trajectory: E <= C rtol on the registered grid, every case | 1e-4; 1e-6 | IDAS 22.1 rtol; mutations 2.2e-3 |
| **TX-A2** | Events: the ids, order and discrete states after each equal the JSON's; abs(t - t*) <= C rtol tau_e | per event | IDAS 4.3 rtol tau_e; a missed event changes the sequence |
| **TX-A3** | Location, as restated by ADR 0083 D5 (accepted 2026-12-25, card `ofs-08-tx-integrator`): At the end of the step that was solved to the located length, abs(g) <= 10 abs(dg/dt) tau_loc, tau_loc = c_loc (abs(t) + abs(h)), with the c_loc of the locator: 1e-14 for a function of t and differential columns, 1e-10 for every other; the event is not at the end of a normal step unless g is zero there. The test holds the two numbers itself | tau_loc = c_loc (abs(t) + abs(h)), c_loc 1e-14 or 1e-10 | the same step solved to a length 100 tau_loc longer |
| **TX-A4** | Order: y(1000 s) of the BDF table, orders 1 to 5, constant and alternating steps | 1e-12 relative | about 40 eps x growth, below 1e-13 (estimated, O-TX4); variable coefficient 5.7e-7 |
| **TX-A5** | Error control: also at rtol = 1e-4, E <= C rtol, and E(1e-4)/E(1e-8) >= 100 (not TX-8, whose step is capped by H) | 100 | IDAS ratios 1450 to 6900; a code that ignores rtol gives 1 |
| **TX-A6** | Work: accepted steps <= 5 times IDAS's in section 5 at the same rtol | 5 | catches E bought with tiny steps, and a crawl |
| **TX-A7** | Ledger: closure of every holdup column of TX-1, 4, 5, 6, 9B | 1e-10 of gross | IDAS 5.4e-13; separate quadrature is rtol-sized |
| **TX-A8** | Initial state: TX-3 from the guess (1, 1) gives (0.3, 0.9); TX-2's `steady_at_t0` gives r_0 = -8 s; TX-4's (N, U) give 320 K, 1.5 bar | 1e-10 of s_q | Newton; the wrong root is 2.2 s_q away |
| **TX-A9** | Drain (TX-5): the event at t_d ends the run `holdup_dormancy_unsupported`; the content left is <= 1e-8 m_0, not negative; every grid time to 120 s is in the kept trajectory | exact code; C rtol tau_e; 1e-8 kg | a run that stops at the last output leaves 2.2e-2 kg |
| **TX-A9-X26** | *X26, not judged in 0.8.* m, U exactly `+0.0`, T null, on (t_d, 200 s]; no property call with a label; `drain_defect` <= 1e-8 m_0; refill T = 420 K | exact; 1e-8 kg; C rtol | seeding T_in errs by 1.2 s_T |
| **TX-A10** | TX-7B: at 100 and 150 s r is the closed form of section 3.7, and m at the return is 591.107 kg (JSON), not m at saturation | C rtol s_q | frozen: E = 1.2, m = 655.956 kg |
| **TX-A11** | TX-7S returns the registered `back_calculation` values with exactly two regime events. A typed end is no longer a pass: the law has a solution | C rtol | a frozen integral switches once per step |
| **TX-A12** | Restart: resuming from a checkpoint inside a tracking segment, inside TX-4's 0.05 s layer, inside TX-9B's first saturated segment (r moving) and at a TX-8 exchange point gives every later step, event and ledger entry bitwise | exact | any omitted history changes a digit |
| **TX-A13** | Cold restart, if offered, stays within C rtol of the uninterrupted run and carries a typed limitation | C rtol | IDAS 12.9 rtol |
| **TX-A14** | TX-8: exchanges occur at n H exactly; the heat given up by the child equals the heat received | 1e-12 relative | roundoff over 100 sums; start-of-interval flux 1.2e-2 |
| **TX-A15** | TX-8: the certificate names the unit, H and the hold, says the interior was not verified and that splitting error is not controlled; the exact cache is not used; a child that cannot export its state gives R3 and a checkpoint refusal, typed | exact words | a clean `VERIFIED` is the failure |
| **TX-A16** | IDAS: section 5's three conditions | C rtol | section 5 |
| **TX-A17** | rcond_1 of the scaled algebraic block at t_0 and after every event is recorded, and no case carries `dae_index_near_singular` | > 1e-7 | smallest registered 6.3e-5 (flooded drum) |
| **TX-A18** | `tx_reference.py --check` passes (bytes) and `tx_idas_probe.py --check` passes (inequalities) | | |

Q1.A11 (b) and Q1.A13 are re-run on TX's integrator; Q1.A11 (a), (c) and Q1.A12 are X26's (ADR 0083 D5, accepted 2026-12-25, card `ofs-08-tx-integrator`); their own text judges them. An implementation without a needed feature reports its typed refusal and
the assertion is **not met**; it is never skipped.

## 9. Findings (reported; no other document was changed)

- **TXR-F1. The frozen-integral rule is ill-posed. Closed by `F7-rulings.md` R1; for the user's signature on ADR 0066's card.** When the output comes back to its limit with K_c de/dt < 0 < K_c (de/dt + e/tau_i), no regime is admissible (TX-7S, and TX-9 with
  tau_i = 100 s). `event_chattering` (Q1.R10) does not catch it: it counts firings at one t*, and here each switch is one step later. *Recommended:* back-calculation. While saturated,
  dr/dt = e + (out_max - v)/K_c x tau_i/tau_t with tracking time tau_t = tau_i by default. At v = out_max both regimes have the same dv/dt, so the switch is continuous and sliding cannot
  occur; while tracking the row is still sp - pv. Values are ready: TX-7B, TX-9B, TX-7S `back_calculation`. This changes a sentence of `target-architecture.md` 9.6 and is for TX's ADR.
- **TXR-F2 (closed by R1). `steady_at_t0` is singular for a saturated controller under the frozen rule**: dr/dt = 0 holds for every r. Back-calculation removes this too. Until then it needs a typed refusal.
- **TXR-F3. Absolute tolerances per column are needed.** One scalar abstol cannot serve mol, J, Pa and psi. TX's options schema (preview, ADR 0066 D17) must accept them or derive them from policy scales.
- **TXR-F4. The first step out of an empty volume is delicate.** The T row's pivot is the content, zero at t_r. IDAS failed there at rtol = 1e-10 with its own first step and passed with
  one of 1e-3 s. An owned loop that keeps halving after a failed corrector makes it worse.
- **TXR-F5.** No registered code exists for a co-simulated child that cannot export its state (TX-A15). TX's ADR must name one.
- **O-16 (tau_idx), evidence:** the smallest rcond_1 is 6.3e-5, with the scales registered here rather than the policy's. No case is near 1e-7, so nothing calls for a change of the default.

## 10. Open questions

| # | Question | Kind | Default |
| --- | --- | --- | --- |
| O-TX1 | Anti-windup rule (TXR-F1) | ruled (`F7-rulings.md` R1); needs the user's signature, ADR 0066's card, default 7 | Judge TX-7B and TX-9B. If the user declines, TX-7 and TX-9 are the set again and TX-A10, TX-A11 return to their first text (git history); no new reference is needed. |
| O-TX2 | Is C = 100 right for the owned integrator? | needs a fact: its E/rtol on this set | 100. A miss is a miss; amend only with the measured cause. |
| O-TX3 | Bitwise restart across platforms | needs a fact: the two CI platforms | Not promised; same build and platform only. |
| O-TX4 | The roundoff floor of TX-A4 | needs a fact: the first run in double precision | 1e-12; amend if the measured floor is above 1e-13. |
| O-TX5 | Must TX-9B also run as a flowsheet of `std.*` dynamic variants for the line acceptance? | needs the user's preference | Yes: the roadmap says "a flash drum", so the problem-level run is necessary, not sufficient. |

## 11. What this document does not establish

- Nothing here is validated against a plant, an experiment or a commercial simulator. The drum's fluid is synthetic; its numbers say nothing about a real mixture.
- No owned integrator exists; no assertion of section 8 except TX-A18 has been run. IDAS's numbers are one platform's.
- The references verify the *solution of the registered equations*. They do not show that a perfectly mixed drum in phase equilibrium, a linear valve or a void-proportional vapour outlet is a good model.
- C = 100 is an engineering margin over one code, not a theorem. tau_e is first order and says nothing about grazing events; every registered event is transversal by a generator claim.
- Not covered: grazing and simultaneous events (Q1.A13, Q9.A9), wall holdups (Q1.A12), index above 1, dead time, derivative action, manual/auto transfer, low-limit saturation (its algebra: `F7-rulings.md` S4, S5, S8),
  flow reversal, liquid appearing from vapour, liquid-liquid splits, reacting drums, extrapolated or iterated co-simulation, more than one child, and systems larger than eight columns (so nothing about scaling).
- Agreement with IDAS is agreement between two BDF codes on the same rows. It is not evidence that the rows are right.

## 12. Changes by LINE07-D08-S0

| Change | Reason |
| --- | --- |
| TX-7B and TX-9B are the registered cases; TX-7 and TX-9 (frozen) are a counterexample and a mutation of them | `F7-rulings.md` R1 |
| TX-5 ends at its drain event; dormancy, refill and TX-A9-X26 move to X26 | F7 ends the run there (F7-refresh U-1) |
| TX-A9 to TX-A12 restated; TX-A11 no longer accepts a typed end | follow from the two above |
| Section 3.4: the reason for the void-proportional outlet corrected | measured, `f7_rulings.json` `new_phase_growth_mol_s` |
| `tx_reference.json`: **no value changed.** Added: 8 claims (closed forms of TX-7B, of TX-7S under back-calculation and of TX-9B's r; event order; 4 mutations), `mutations` of TX-7B and TX-9B, `scope` of TX-5 | compared key by key with the first version |
| `tx_idas_probe.json`: TX-7B and TX-9B added; the other rows reproduced to every digit | same |
