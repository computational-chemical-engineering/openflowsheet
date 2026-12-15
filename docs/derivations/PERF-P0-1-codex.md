# PERF-P0-1: codex's review of the P0 pilot and profile (2026-12-13 13:35Z, relayed verbatim by hub)

Request: LINE07 PERF-P0-1 (pilot `evidence/PERF/cd25661405d8.../summary.json`, cold profiles
`evidence/PERF/8e405f27aebd.../profile-run2/`, wp/PERF). Codex reviewed the cd256 pilot, the 8e405 F5 pstats and
`multiphase.py`. Input to the P2 design (`docs/briefs/LINE07-PERF-P2D.md`).

## Reply (verbatim)

(a) Keep C++/nanobind after Step 0. Target one native call per supported flash, including PR, RR and the inner
iterations, with separate calls/stores for each verifier model. Validate in stages: PR+derivatives, then RR +
substitution, then fixed-set/closure and the driver, as measured. Preserve the Python reference, the differential
tests and the fallback. PR alone at 53% has an ideal cold ceiling of ~2.13x on this profile. RR cumulative is
227.9/529 s, lstsq only 43.1 s inclusive, closure 357.5 s inclusive (nested, do not add). Compiling lstsq alone
misses the iteration explosion. Keep the scaled rank/hold/flat logic, no unchecked tiny inverse.

(b) c2 start/solve/compiled/points ~990/3946/1973/999 strongly suggests 1:4:2:1 copies of a slow PH. First capture
the exact inputs + model at the initializer and compare ONE isolated PH each for base/c1/c2, not another 7909 s run.
Stream counters by:
- bracket trial, T bits, endpoints, phase/root and witness;
- exact repeated fixed-set candidate;
- closure outcome (drop/failed/retained);
- TP vs closure vs over_limit;
- solve_set and PR distinct/total.
Split the initial 5 substitutions from the no-descent fallbacks up to 200, and count Newton steps/backtracks.
RR histogram by: slots vs positive components, free set/rank, N/Fl/C, holds, halvings, repeated beta, termination
reason and KKT residual, including the 500-pass and 60-halving exits.
Key: closure stages a witness at :1147, so check 3 slots/2 active components despite the :369 doc assuming pi<=C.
1,225,173 directions/6663 RR is ~184 mean, so at the same call count the 500 cap permits only 2.72x the direction
count, not 20x. Look for multiplied substitutions, repeated closure or inner backtracking. Compare the first
divergent trial, no tolerance changes.

(c) Keep P1, including verifier independence. P1-2 may later move into native or retire on measured hit cost. Add
distinct public-overhead work: F5 cold has ~2.038 s OUTSIDE start/solve/certify.compiled/points, incl 846 ms import
and 814 ms store; F1 warm job 113 ms + bundle 42 ms alone exceeds 100 ms. Separate cold and warm budgets, and fix
the overhead too. This is a single pilot and the F5 load is flagged: confirm before setting budgets.
