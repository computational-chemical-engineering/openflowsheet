# PERF-P0-2: codex on the P0 timing baseline and gate P0 (2026-12-14 04:17Z, relayed verbatim by hub)

Request: the timing-run1 judgment (wp/PERF f6c001e3), the partition miss on F1 replay and F3's warm process, and the
plan A (PERF-2 Task 0 amends, orchestrator re-measures), B (PERF-2 P1 work), C (K0c in parallel). Binding outcomes
(orchestrator): corrections logged in wp/PERF c705a882 `docs/PERF_DECISIONS.md`; PERF-2 Task 0 rewritten to codex's
re-measure rules; the re-measure runs with K0c and every other job off.

## Reply (verbatim)

PERF-P0-2 substantive reply. Agree A/B/C with corrections. Re-measure affected workflows only on unchanged pre-P1 solver in isolation. F1 --kinds replay generates its own discarded cold warmup and cold source bundle (run.py:1305-26). F3 --kinds warm c1 c2 must run whole warm process including discard and separators, all N, not just failed samples. No joint F1/F3 process needed. If wrappers change shared paths beyond those rows remeasure all affected rows (F3 cold/F4 etc) or scope instrumentation narrowly. Do not just rename glue: name measured operations, exclusive, residual counts once. Archive original misses, amendment, protocol hashes and per-row supersession. P1 implementation can proceed separately, no P1 code in timing repair; quiet host, K0c off during timings. Recheck partition both bounds, identity, dispersion before declaring P0 PASS.
I checked raw samples vs summary.json. Correct log/card: F5 cold N=3 admitted of 4 attempts, min 394.654, median 398.082, max 398.948 s. 391.084 at load 2.31 was excluded load_rerun, replacement 398.082 at load 1.70. X1 warm judged set2 N=5 of 10, median 22.2025 ms, dispersion 158.71%, noisy. F3 8/20 includes two discarded warm-sep, 6/15 admitted. Each of eight has only 0.36-0.40 ms outside glue. Also both X1 warm-discard samples have other 40.39/41.28 ms over 10 ms; explicitly separate setup diagnostics from judged samples consistently. If gate includes all discarded rows include X1 warm in boundary repair; otherwise log these without calling every raw row within bound. F1 replay 5/5 confirmed. Suggest automate upper-bound report alongside partition>=0. Please relay and close.
