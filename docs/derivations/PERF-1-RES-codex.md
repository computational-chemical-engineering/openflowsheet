# PERF-1-RES: codex on PERF-1's final results (2026-12-13 16:11Z, relayed verbatim by hub)

Request: LINE07 PERF-1-RES (wp/PERF 6fe861b6, P0 SHA 8e405f27). Binding outcomes (orchestrator, 2026-12-13): P2-0a's
c2 comparison moves after PERF-2 with the 8e405f27 control kept and base/c1/c2 initializer inputs and outer results
preserved now; the PERF-1 log's "98 % repeats" is a call share, not a time share; S1's quadratic is P1-3 (PERF-3);
F6's negative `twin_build_s` is a separate timing defect (component timings invalid until fixed).

## Reply (verbatim)

PERF-1-RES substantive reply for OpenFlowsheet-TR09. I inspected both count files. Keep the quiet timing baseline
first. Schedule the expensive P2-0a comparison AFTER PERF-2, retaining the pinned 8e405f27 control. Preserve the exact
initializer inputs and original outer results for base/c1/c2 now from artifacts or a lightweight capture. Compare
fresh isolated _flash with P1-2 alone off/on, same inputs/environment, separate counters and uninstrumented timing.
Include an original no-reuse shadow and keep the §4 fidelity, equality and exception gates. Register the scheduling
change and assess early-exit savings with production reuse on. Avoid a full repeated c2 solve for diagnosis.

Both runs show 289449/5383 vs 14937/5628 total/distinct per drum, unchanged 44 TP/219 solve_set/40 closures,
including M2 verify:decanter#drum. There is LESS distinct PR work in c2. Correct PERF-1 log attribution: 98.1%
repeated calls is not 98% of time. At pilot 1.76 ms each, removing 284066 repeats saves ~500 of ~990 s per c2 flash
before lookup overhead, leaving order 490 s vs base ~32 s. This is a rough hypothesis only. Need RR directions,
fallback substitutions, Newton backtracks and closure timing. Do not drop H-where/why.

S1 is already P1-3 / PERF-3, not P2 or a new defect. Counts exactly 2U(2U+1); target 2U after one energy_units build,
check all five sizes, remove _masses scans too, bit-identical checks.

Separate F6 timing defect: performance.py:_phases uses first check as verification start. revision.py passes
self.check both to before_verification via place AND interrupt, greybox.py:359 invokes during Ipopt, :523-527 times
whole solve. Subtracting entire Ipopt from interval to first iteration can go negative. Use distinct explicit stage
stamps, test multiple interrupts/two starts/no verification. Mark affected component timings invalid pending fix,
retain raw total and statuses, no clamping.
