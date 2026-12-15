# RR build decisions (LINE07 RR1: the Rachford-Rice stop test, K1P-F1)

Brief `docs/briefs/LINE07-RR1.md` (on `main`); ruling codex RR-1 (`docs/derivations/RR-1-codex.md`, Q1, Q2). Branch
`wp/RR` from wp/PERF 65c67bcd in `.claude/worktrees/rr`. Each DECISION is isolated in the commit that introduces it.

## RR1-Q1: the diagnosis (codex Q1 "first log ... check 40-digit KKT")

**Verdict: the capped calls are NOT at KKT. They are far outside the scaled bound (5.5e14 units of (π+S)εr, |g_p|/r_p
about 0.61), so the cause is not the 1e-15 tolerance. The brief's stop applies: no rule is implemented, no tolerance
moved, no source line changed on this branch.**

How (reproducible; tools committed under `scripts/rr1/`, env of the brief, Python path, `OPENBLAS_NUM_THREADS=1`):
`scripts/rr1/record.py <pkl>` solves F5 (`benchmarks/x08/changeset.json`, `default`) in one process and records every
`_rachford_rice` call (operands, result, `_rr_direction` passes); `scripts/rr1/analyse.py <pkl>` replays every call
through an instrumented copy of the algorithm (checked bitwise against the recorded β: **0 mismatches of 2738**) and
logs pass kinds, holds, (|F|, lstsq rank), repeated β, line-search halvings, binary64 and 40-digit KKT;
`scripts/rr1/table.py` writes the table below and `tests/f5/data/rr1_f5_capped_operands.json` (the 52 distinct capped
operands, hex, with β at the cap and the minimiser); `scripts/rr1/probe.py` the minimiser and the variants below.

Census (F5 cold, wp/PERF 65c67bcd, outcome CONVERGED, wall 103.6 s in-process with the recorder):

| quantity | value |
|---|---|
| RR calls / passes | 2738 / 461 076 (K1P-F1: 2738 / 461 076, equal) |
| shape (π, S) of the calls | (2,2) 1627, (1,2) 208: none capped; **(3,2) 903: all capped** |
| pass histogram | ≤10: 1829; 11-84: 6 (K1P-F1's "none in between" is 6 calls); 500: 903 |
| exits | gradient stop (1e-15) 1835; cap 903; `direction None` 0; line-search exhaustion 0 |
| capped: pass kinds | (N) 451 500, (Fl) 0, (C) 0; hold re-solves 0; (|F|, rank) = (3, 2) on every pass |
| capped: line search | 0 halvings on every pass (λ = 1 accepted, F decreases) |
| capped: repeated β | none (500 distinct iterates in every capped call): no cycle, a slow zigzag |
| capped: distinct operands | 52 (repeats 3 to 96; every one has z = (40, 60)) |
| capped: KKT at the cap | binary64 v/((π+S)εr): 5.53e14 to 5.54e14; **40-digit on all 52 distinct: 5.53e14 to 5.54e14**; 0 within 3 |
| fast calls: KKT | binary64 max 0.75 units (all 1835 within 2) |
| exact minimiser (all 52) | β = (0, Σz, 0): slot 1 (1/φ the largest in both components) alone; 40-digit KKT ≤ 0.128 units |
| F(β at cap) − F(minimiser) | 60.5 to 61.1 (|F| ≈ 300): the capped β is not a rounding-level miss |

The 52 distinct capped operands (first 24 by first call; all 52 in the fixture; units (π+S)εr):

| call | repeats | z | β at the cap | passes N/Fl/C | holds | (\|F\|, rank) | repeated β | v64 units | KKT40 units | max\|g\|/r |
|---|---|---|---|---|---|---|---|---|---|---|
| 30 | 3 | (40, 60) | (23.7127, 29.3285, 25.4608) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 31 | 3 | (40, 60) | (23.592, 29.3835, 25.3907) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 32 | 3 | (40, 60) | (23.591, 29.3839, 25.3901) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 33 | 15 | (40, 60) | (23.591, 29.3839, 25.3901) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 34 | 15 | (40, 60) | (23.591, 29.3839, 25.3901) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 35 | 15 | (40, 60) | (23.1304, 29.5866, 25.1522) | 500/0/0 | 0 | (3,2):500 | none | 5.53e+14 | 5.53e+14 | 0.614 |
| 36 | 15 | (40, 60) | (23.5884, 29.3851, 25.3886) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 37 | 15 | (40, 60) | (23.1337, 29.5852, 25.1538) | 500/0/0 | 0 | (3,2):500 | none | 5.53e+14 | 5.53e+14 | 0.614 |
| 38 | 15 | (40, 60) | (23.5884, 29.3851, 25.3886) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 39 | 15 | (40, 60) | (23.1304, 29.5866, 25.1522) | 500/0/0 | 0 | (3,2):500 | none | 5.53e+14 | 5.53e+14 | 0.614 |
| 40 | 15 | (40, 60) | (23.5884, 29.3851, 25.3886) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 41 | 15 | (40, 60) | (23.1337, 29.5852, 25.1538) | 500/0/0 | 0 | (3,2):500 | none | 5.53e+14 | 5.53e+14 | 0.614 |
| 42 | 15 | (40, 60) | (23.1352, 29.5846, 25.1545) | 500/0/0 | 0 | (3,2):500 | none | 5.53e+14 | 5.53e+14 | 0.614 |
| 43 | 15 | (40, 60) | (23.5884, 29.3851, 25.3886) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 44 | 15 | (40, 60) | (23.1304, 29.5866, 25.1522) | 500/0/0 | 0 | (3,2):500 | none | 5.53e+14 | 5.53e+14 | 0.614 |
| 45 | 15 | (40, 60) | (23.1352, 29.5845, 25.1545) | 500/0/0 | 0 | (3,2):500 | none | 5.53e+14 | 5.53e+14 | 0.614 |
| 46 | 15 | (40, 60) | (23.1352, 29.5846, 25.1545) | 500/0/0 | 0 | (3,2):500 | none | 5.53e+14 | 5.53e+14 | 0.614 |
| 47 | 15 | (40, 60) | (23.5884, 29.3851, 25.3886) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 48 | 15 | (40, 60) | (23.1337, 29.5852, 25.1538) | 500/0/0 | 0 | (3,2):500 | none | 5.53e+14 | 5.53e+14 | 0.614 |
| 49 | 15 | (40, 60) | (23.5884, 29.3851, 25.3886) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 50 | 15 | (40, 60) | (23.591, 29.3839, 25.39) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 71 | 6 | (40, 60) | (23.7127, 29.3285, 25.4608) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 72 | 12 | (40, 60) | (23.592, 29.3835, 25.3907) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |
| 73 | 12 | (40, 60) | (23.591, 29.3839, 25.3901) | 500/0/0 | 0 | (3,2):500 | none | 5.54e+14 | 5.54e+14 | 0.615 |

**Mechanism.** These are π = 3 > S = 2 calls: the drum's three FLUID slots on the support {W, H} (HO has no feed, so
`z[on]` drops it). h = A diag(z/E²) Aᵀ has rank 2; F is linear along null(Aᵀ) and the gradient has a large
component there (the minimiser is a vertex, two slots at zero). Measured (`scripts/rr1/trace.py <pkl> 30`): |q|
decays from 1e-2 to 1e-4 over 500 passes with period-2 sign flips (about 0.99 per pass), so (N) applies every pass,
and (Fl), the pass meant for exactly this, is never reached. Reading, not proved: lstsq's minimum-norm step lives in
range(DhD) of the β-dependent Jacobi scaling, so the range iteration has no fixed point that Newton converges to
quadratically. Round 4's premise "the controller does not reach π > S (TP holds π ≤ C before substitution)" is
contradicted: C counts HO, S = |support| does not. A singular-step / active-set problem, as codex Q1 anticipated;
raising the tolerance would accept a β with |g|/r ≈ 0.6.

**Consequence beyond speed.** At the exact RR, `_substitution` would drop slots 0 and 2 (β = 0 ≤ τ_β n) on these 52
operands; at the capped β it keeps three slots of about (23.6, 29.4, 25.4). Any correct fix therefore changes the
substitution's set decisions and removal records on F5 (codex Q2's "closure decisions"), not only the pass count.

Probes (not product code, `scripts/rr1/probe.py`):

| variant | 52 capped operands | 1835 fast calls |
|---|---|---|
| today | 500 passes, KKT40 5.5e14 | ≤ 84 passes, KKT ≤ 0.75 |
| V1: (Fl) before (N) whenever some \|ρ_p\| > τ r_p | 8 passes, KKT40 ≤ 0.128 | sample of 263: 7 changed, some to the cap with KKT 3e17 (rejected) |
| V2: (Fl) before (N) only where lstsq truncated (a singular value of DhD below 1e-14 σ_max) and some \|ρ_p\| > τ r_p | **8 passes, KKT40 ≤ 0.128** | **all 1835 bitwise unchanged**, ≤ 84 passes, KKT ≤ 0.79 |

## Questions for codex (RR1 stopped here; nothing below is decided)

- **RR1-Q-a (the pass order for π > S).** Proposed default: V2 (take the flat pass first when lstsq truncated and ρ
  exceeds τ r), then codex RR-1's rule as written (accept iff every v_p ≤ 2(π+S)ε r_p at every exit; a repeated β,
  a cycle or an exhausted search outside the bound is not success). Evidence: the table above; V2 leaves every
  rank-full call bitwise unchanged on F5. Alternative: an active-set step for π > S (at most S positive slots), or a
  fixed (β-independent) scaling for the projection. Needs: codex's ruling on the pass order.
- **RR1-Q-b (nonconvergence).** What `_rachford_rice` returns when the rule refuses: a raise that `solve_set`'s
  fallback treats as `_NotDescentError`-like, or a FlashError for the attempt. Proposed default: an explicit
  `_RRNotConvergedError` that `_substitution`'s callers treat as a failed substitution (the attempt's existing refusal
  path), the outer fallback unchanged. Moot on F5 under V2 (every call accepted), live for the negative control.
- **RR1-Q-c (the substitution's set decisions move).** Fixing these 52 operands removes two slots per call in SS on
  F5; F5's outcome, phase set {FLUID, FLUID.2, FLUID.3} and VERIFIED must then be re-proved (codex Q2), and F0 may
  move under the pre-1.0 policy. Not run: it depends on Q-a.

## Not done (stopped at the brief's Q1 stop)

Task 2 (the rule), task 3 (tests; the capped operands are committed as a fixture for them), task 4 (proof: counts
after, F5 wall, F5/F1 outcome, suites, F0). Not checked: the native backend's 2253 capped calls (K1P-F1); prediction,
untested: they are the same (3, 2) shape, more of them because native's trajectory makes more three-slot SS calls.
No timing sample was taken (a PERF count job was running).
