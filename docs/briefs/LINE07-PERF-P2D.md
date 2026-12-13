# LINE07-PERF-P2D: the P2 design, a fast and compiled solver core (architect)

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first; the
section "The user on solver speed" binds this note). Budget about 150k context: read by `sed -n` range and
`grep -n`, never whole files, logs or JSON dumps. Report 200-300 words.

Authority: card `ofs-line07-perf-gate` VERIFIED A (no feature work until PERF passes). The user, 2026-12-13: "For a
solver, maximizing speed (while maintaining accuracy and robustness) is essential."; "It might be the case that parts
of the solver code needs to be compiled to reduce overhead. It seems a good idea to me to try to get the solver as
efficiently executing as possible."; decanter aspiration about 2 s ("you need to move far"). DECISION
LINE07-PERF-compiled: compiled kernels in scope, an ADR before any build or packaging change.

## Question

Design the path from today's decanter (F5, 395 s) and FB-04 (F1) to the aspirations (X08 about 2 s, FB-04 warm
100 ms) without a looser check, a narrower case set or a weaker certificate. Output: a committed design note
`docs/derivations/PERF-P2-design.md` and a draft ADR `docs/adr/00NN-compiled-solver-kernels.md` (status `proposed`;
take the next free number). No production code. Work on `main` in the main checkout; commit only those two files
(prefix `PERF-P2D:`, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`); do not push.

The note must decide or state, with numbers:

1. **Where the time goes**, from the profile below: what is interpreter overhead on tiny operations (dual-number
   arithmetic, numpy calls on arrays of a few elements, `lstsq` per Rachford-Rice step) and what is algorithmic
   (call counts: PH bisection, Rachford-Rice iterations, repeated flashes).
2. **The algorithmic changes** (§7 P2-a, P2-c of the plan, plus what the profile adds): the PH search (Newton on T
   with the bracket as fallback), the Rachford-Rice solver (1.2 M direction solves via `lstsq` in one cold solve),
   batching independent PR evaluations. Each with its effect on robustness (phase appearance and disappearance,
   failed starts, near-boundary cases) and the tests that hold it.
3. **The compiled core**: which kernels (PR with analytic derivatives instead of the Python dual type; Rachford-Rice;
   the flash inner loop; anything else the profile names), the boundary between Python and the kernel (call
   granularity: one call per flash, not per PR evaluation), data layout, and the interpreted reference kept as the
   oracle. Toolchain per the joint position below; Step 0 is the packaging trial.
4. **Numerics and identity**: every P2 change moves numbers; the note fixes how (registered moves with removal
   proofs, the pin re-take procedure, the cross-platform policy given strict FP and MSVC), what stays bitwise (the
   interpreted path against its own pins), and the tolerance between kernel and oracle (with the argument for it).
5. **The F5 c2 anomaly**: a 1 % change of one specification takes 7909 s against 395 s. Name the measurement that
   explains it (call counts per PH flash, bisection steps, failed attempts) before any design depends on it; treat a
   robustness defect as in scope.
6. **FB-04 (F1)**: warm 343 ms public route, cold 2.19 s; the profile is 99.8 % "other" (YAML scanning, jsonschema,
   canonical strings, sqlite, IAPWS jets). Design the data-path part (P2-d, P2-e of the plan) to the 100 ms aim.
7. **Order with P1**: P1 (exact reuse, PERF-2 to PERF-6, bit-identical) is designed and comes first; state which P1
   items P2 makes moot (for example P1-2 PR reuse if PR becomes cheap) and whether any should be dropped, with the
   saving it would forgo.
8. **Work orders and gates**: small WOs (about 150k context each), lanes, acceptance with numbers, an expected
   time per fixture after each stage with its basis (measured or estimated, labelled), and what goes on the budget
   card for the user (Decision Desk).

## Read (by section only)

- `docs/derivations/PERF-plan.md`: §0.1 (A1-A5), §2 (invariants), §4 (pilot facts), §5 headings and "Expected P1
  position", §6 (budget card form), §7 (P2 candidates), §9 (gates), §10 (open questions).
- `docs/derivations/PERF-P0-1-codex.md` (whole; short): codex's review of this pilot and profile. It binds the note
  unless you argue a departure with numbers: one native call per flash, staged validation (PR+derivatives, then RR +
  substitution, then fixed-set/closure and driver), keep P1 and verifier independence, the c2 diagnosis by ONE
  isolated PH per base/c1/c2 with the listed counters (not another 7909 s run), separate cold and warm budgets and the
  public-overhead work (F5 has about 2.04 s outside the solver; F1 warm job 113 ms + bundle 42 ms).
- `docs/derivations/PERF-REV-2-codex.md`: codex's PERF-REV-2 and PERF-REV-3 replies, the joint position, the PEC-1
  Peclet facts.
- Profiles (one cold sample each, profile mode, at wp/PERF 8e405f27): `.claude/worktrees/perf/evidence/PERF/
  8e405f27aebd7578f06943946667dde21b50897f/profile-run2/profile/F{1..5}.json` (keys under `cold`: `groups_attributed`,
  `groups_by_file`, `top` (40 rows), `total_self_s`); pstats in the sibling `artifacts/` for any deeper question
  (use `pstats` with `print_callers` on one function, never a full dump).
- Pilot timing: `.claude/worktrees/perf/evidence/PERF/cd25661405d87b939a4a1d84e69dd4631e8ba695/summary.json`
  (`timing-pilot` -> `rows` -> `<fixture>:<kind>` -> `median_s`, `split_at_median`).
- Code by `grep -n` and narrow ranges only: `src/openflowsheet/methods/cubic_pr.py` (the dual type `:148-187`,
  `cubic_roots :195`, `ideal_gas :270`, `evaluate :288`, `_dot :433`, `_split :455`, `_character :465`),
  `src/openflowsheet/phase/multiphase.py` (`_rachford_rice :369`, `objective :392`, `_rr_direction :439`,
  `_rr_newton :488`, `system :683`), `phase/*.py` for the PH search, `pyproject.toml` (build backend, `_data`
  symlink at :86), `scripts/t08_dist.py:128,217,243`, `.github/workflows/ci.yml:684`, `release.yml:181`.

## Facts established (measured; wp/PERF; one thread; TR09)

- Pilot medians (one sample, outside the statistic): F5 cold 395.5 s (solve 190.8, start 47.9, certify.compiled
  94.5, certify.points 60.2); F5 warm 396.2 s; F5 c1 (one-ulp change) 545.0 s; **F5 c2 (40.0 -> 40.4 mol/s on
  `n_I_W`) 7908.8 s** (start 990, solve 3946, certify.compiled 1973, certify.points 999). F1 cold 2.19 s (import
  0.85), warm 0.343 s, replay 2.14 s. F2 cold 2.52 s, warm 1.39 s (certify 1.0 s). S1 cold U10 3.7 s, U100 19.2 s.
  F7 (reactor env) 344.5 s, F6 (nlp env) 38.7 s.
- F5 cold profile (529 s self time under cProfile): groups attributed PR 53.0 %, flash search 46.5 %, Newton and
  linear algebra 0.003 %, other 0.6 % (by file: PR 40.6, flash 21.9, numerics/numpy 33.8, other 3.7). Top rows:
  `cubic_pr.evaluate` 127 012 calls, 349 µs self each; `_rachford_rice` 6 663 calls, 6.36 ms self each;
  `ideal_gas` 381 042 x 90 µs; `_rr_direction` 1 225 173 x 27.6 µs; dual `__mul__` 6.35 M x 4.6 µs, `__truediv__`
  3.05 M, `__sub__` 2.79 M, `__add__` 2.29 M; numpy `lstsq` 1 225 197 x 21.2 µs; ufunc reduce 8.0 M; `cubic_roots`
  127 012 x 157 µs; `_dot` 3.81 M; `_rr_newton` 1.23 M; `np.stack` 2.79 M; `ix_` 2.59 M; `issubdtype` 5.18 M.
- PERF-0 pilot (§4): 8 drum PH flashes at one input digest; per PH flash 14 937 PR calls, 5 628 distinct; P1
  prototype 402 -> 103 s; three PH flashes of about 32 s remain after P1 (initializer, verifier fresh, verifier
  second fresh M2).
- Batch PR (F4-WO5b-3): 53x cheaper per point at batch 64, exact per point.
- Joint position with codex (PERF-REV-3): C++/nanobind first (Peclet's stack: nanobind >= 2.0, scikit-build-core
  >= 0.8, CMake), as a bounded trial after design approval; Step 0 a packaging and call-boundary trial (the bare
  backend switch breaks `t08_dist.py`, the `_data` symlink, the cross-architecture wheel reuse in ci.yml/release.yml);
  setuptools plus Cython the fallback; strict FP, `-ffp-contract=off`, an explicit MSVC FP mode, no fast-math; the
  interpreted reference stays as oracle; a reference-only install and an sdist install check. Peclet ships
  four-platform wheels (cibuildwheel) but tests them by import only and runs numerics on Linux x86-64 only.

## Rejected (do not reopen)

- Caches across runs, quantized or approximate property caches, any looser tolerance or narrower case set.
- Scaling budgets by a speed index; dropping a failed sample.
- A bare build-backend switch without Step 0.

## Report (200-300 words)

The commit; the stage table (fixture x stage: expected time, basis); the c2 diagnosis plan; the kernel list and
boundary; the identity policy in three lines; the WO list; the questions for the user's budget card; anything you
could not settle.
