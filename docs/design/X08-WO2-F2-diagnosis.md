# X08-WO2-D: diagnosis of X08-WO2-F2 (tm* -8.2e22 at the saturated aqueous outlet)

Tree 876a0877 (detached). Probes in `~/.cache/line07/x08-wo2-f2/{repro.py,probe/}`, logs beside them. Nothing kept under `src/`.

**Reproducer** (inputs dumped from the converged case with the F1 one-line dispatch probe: n = (36.05321583181188,
8.124624488318845e-17) mol/s, h = -2371749.474742852, P = 101325 Pa):
`cd <tree>; PATH=<main>/.venv/bin:$PATH PYTHONPATH=src:.:scripts:tests/f6 python ~/.cache/line07/x08-wo2-f2/repro.py`
-> `n_H 8.125e-17: REFUSED: sp: the stage-wise flash did not settle: [... 'stage: FLUID.16 from near_pure[H] (tm* -8.20401129984443e+22)', ...]`

**Where.** The loop is not at 335 K: all 16 tangent-plane calls are at **T = 200.0 K**, the lower end of the PH
bisection's T box (`_bracketed` evaluates `at(lo)` first, `multiphase.py:1297`). tm* is formed by `tm_star`
(`trials.py:163`) from `run_trials`; it is **correct**. Operands (200 K, ref x = (1, 2.2535e-18)): d = (-13.2149,
44.4501) (ln φ_H^∞ in water 85.08); near_pure[H] converged (grad 0), ln W = (-15.6034, 52.7615), ln φ(W) = (2.3885,
-8.3114), so ln W_H = d_H - ln φ_H(W) exactly and tm* = 1 - ΣW = -8.204e22 = -x_H/x_H,sat(200 K), x_H,sat =
exp(-8.31-85.08) = 2.7e-41. At 335.1678 K the same trial gives tm* = **-3.09e-14** (|tm*| < τ_tm 1e-8): the outlet is
on its binodal and stable. No trace amount divides tm*; WO2's "stability-scaling defect" hypothesis is refuted.

**Sweep** (n_W, P fixed; TP flash per T; `sweep*.log`). tm*(near_pure[H]) is linear in n_H (-1.01e+21·(n_H/1e-18) at 200 K,
-1.23e+04·(n_H/1e-12) at 335 K). PH point at main: REFUSED for every n_H > 0 (1e-18 ... 1e-6), SETTLED at n_H = 0.

| n_H | main: TP 200/300/335/360 K | +RR fix (i)+(ii): TP 200/300/335/360 K | +RR fix: PH point |
|---|---|---|---|
| 1e-18, 1e-17, 8.12e-17 | NS/NS/1ph/1ph | NS/NS/1ph/1ph | REFUSED |
| 1e-16, 1e-15 | NS/NS/NS/1ph | NS/NS/NS/1ph | REFUSED |
| 1e-14 ... 1e-11 | NS/NS/NS/NS | NS/NS/NS/NS | REFUSED |
| 3e-11 | NS/NS/NS/2ph | NS/NS/NS/2ph | REFUSED |
| 1e-10 ... 1e-6 | NS/NS/NS/2ph | **2ph/2ph/2ph/2ph** | **SETTLED** |

(NS = "stage-wise flash did not settle". Fix (i) alone already settles 335 K at 1e-7, 1e-6; (ii) is needed below.)

Threshold with the RR fix: n_H between 3e-11 and 1e-10 = τ_β·Σn = 1e-12·36.05 = 3.6e-11 mol/s.

**Defect 1 (local bug, `multiphase.py:323-367` `_rachford_rice`).** With a trace component whose 1/φ differs by e^40-e^93
between slots, the RR Hessian h = (a z/E²)aᵀ spans >25 decades. (a) `lstsq(h, -g, rcond=1e-14)` (line 344) truncates
the bulk slot's direction as "singular", so β_bulk stays at its start Σz/2 (captured: 335 K, n_H 1e-6 -> β = (4.08e-17,
18.06), true (1.0019e-6, 36.0532)). (b) The stop `max|Δβ| <= 1e-16·Σz` (line 365) is absolute: Newton on the trace
slot's log barrier doubles β from ~Σz·e^-40 upward, and the first steps (~1e-16) end the iteration (300 K, 1e-6 ->
β_H 7.96e-19). The SS step then removes the slot as β <= τ_β Σz (line 456); the next test re-stages it: the loop.

**Defect 2 (policy gap, design lane).** Where the true incipient amount β* = n_H - n_H,sat(T) is in (0, τ_β Σn], the
test's witness (accepted on tm* < -τ_tm alone, `stability.py:351`) and ADR 0064 D1's removal (τ_β, lines 456, 638)
contradict each other: stage, remove, re-stage, forever. The X08 case is in this band at 200 K (β* = 8.12e-17).

**Proposed fix.** (i) Jacobi-scale the RR Newton solve: D = diag(h_ff)^-1/2, y = lstsq(D h D, -D g, rcond 1e-14),
step = D y. Same Newton step in exact arithmetic when h is regular; rcond then measures true rank deficiency (π > S).
Parameter-free. (ii) Make the move stop per slot and relative: stop when |Δβ_p| <= 1e-16·max(β_p, β_p') for all p (the
gradient stop 1e-15, the line-search failure and the 500 cap still end it). Argument: the RR minimum is unique (F
convex), so a stop may not depend on an absolute β scale. (iii) Defect 2 needs a rule: e.g. a witness whose staged slot
is removed by τ_β in the next solve, on the same set, closes the attempt as single-phase "stable within τ_β" with a
record. This is a tolerance/claim-level question: **design lane (ADR 0064 D1)**; I propose (iii) but did not probe it.

**Falsifiers.** RR on the captured operands (ln φ = [[4.640350003565635, -0.254828502729767], [-1.6320628519178406,
40.37730666383858]], z = (36.05321583181188, 1e-6)) must give β = (1.00189e-6, 36.0532158) (main: (4.08e-17, 18.06)).
TP at 335.1677757530086 K, n_H = 1e-8 must settle 2ph with the aqueous slot's n_H = 8.1246e-17 (the case's outlet
amount, an independent check that the outlet is saturated). PH at n_H = 1e-10 SETTLED. With (iii): the repro SETTLED,
one FLUID near 335.168 K.

**Blast radius.** `_rachford_rice` runs only in `_substitution` (SS_STEPS = 5 in every multi-slot `_tp` round; the
`_NotDescentError` fallback, `solve_set:421`). Every 2+-slot TP/PH/PS flash passes it; (i) changes round-off of the SS
iterates and could move digits after the final Newton. Measured with (i)+(ii) patched in (`probe/blast.sh`, the F1
dispatch probe reverted): **F0 PASS** (M1 50/50 ... M9 42/42); tests/f5 + tests/f6 + test_t03_phase: 724 passed, 8
xfailed, 2 failed. Both failures also fail on the unpatched tree at 876a0877 (`test_admission_sides::
test_the_committed_verdict_table_is_clean`, `test_coverage_cases::test_check_on_the_builtin_registry`: the committed
tables lack the new std.decanter rows; X08-WO2's, not this fix's). The X08 case stays REFUSED until (iii) is ruled.
The surface suites were not run.
