# LINE07-K1P: K1 pilot, a lean C++ Peng-Robinson evaluate behind OFS_KERNEL (opus-engineer)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first,
especially "The user on solver speed" and "The user on bit equality of compiled kernels"). Budget about 150k context:
read by `sed -n` range and `grep -n`; never read a log whole. Report 200-300 words. Launch only on card
`ofs-line07-k1-pilot` VERIFIED A (the orchestrator checks it).

## Goal

Answer the user's question with a measurement: how much faster is the decanter (F5) when `CubicPR.evaluate` runs in
C++? A pilot: nothing merged, nothing pushed, ADR 0079 stays proposed. Lean and fast wins over faithful: the kernel
does **not** have to reproduce the Python bits or operation order (the user, 2026-12-14); it must be deterministic.

## Where

New worktree `.claude/worktrees/k1p`, branch `pilot/K1P` from wp/PERF 65c67bcd (the P1 head), then `git merge
wp/K0` (f9d1396e; resolve conflicts minimally, log each in the decisions section). Env: `PATH=
/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts:tests OPENBLAS_NUM_THREADS=1
MKL_NUM_THREADS=1 OMP_NUM_THREADS=1`; build the native module into a private venv or `--target` dir under the scratch
directory, never into main's `.venv`. Scratch only under
`/tmp/claude-1000/-home-eajfpeters-Code-OpenFlowsheet/4310e94e-938c-4dba-8026-4ad912e6a3f0/scratchpad/k1p/`. Commit
named paths, prefix `K1P:`, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Decisions in a new file `docs/K1P_DECISIONS.md`. Do not
push. Long runs through `.claude/skills/line07/run.sh`. Do not touch other worktrees.

## Anchors

- Oracle: `src/openflowsheet/methods/cubic_pr.py` `CubicPR.evaluate` (:297), `_Dual` (:139), `cubic_roots` (:195),
  `ideal_gas` (:279), `_split` (:464), `_character` (:474). Returns `PhaseModelValues` (values and derivatives in T, P, n).
- Native package on wp/K0: `native/` (`src/module.cpp` NB_MODULE `_core`, the seed `cubic_roots`, `dot`,
  `structured_probe`), backend selection `src/openflowsheet/kernels.py` (`OFS_KERNEL` = auto/native/reference),
  build decisions `docs/K0_DECISIONS.md` (K0-1 to K0-5, the build pins). ADR 0079 D5 flags stay
  (`-O2 -ffp-contract=off`, no fast-math, no threads).
- Design context only (not binding where it asks for bit equality): `docs/derivations/PERF-P2-design.md` §6.2-6.3
  (K1 row, data layout, `native_handle()`), §11 (scenario: PR about 53 % of solver time, 1.76 ms per call Python).
- P1's reuse proxy and cache forward to the phase model: the native evaluate must sit under them, not around them.

## Task

1. A C++ `evaluate` for the PR phase model (values and all T, P, n first derivatives the Python returns; second
   derivatives only where Python returns them): analytic derivatives or a small dual type, your choice; one native
   call per `evaluate` (batch N >= 1). Wire it under `OFS_KERNEL=native`; `reference` keeps Python.
2. **Determinism**: the same inputs give the same bits across 3 repeated calls and in 2 fresh processes (captured
   states and full F5/F1 solves: digests equal native vs native).
3. **Agreement with Python** (report, not gate): over at least 10^4 states captured from F5, F1 and `tests/f5`,
   `tests/x08`, the largest relative difference per field (scale as ADR 0079 D4.3), with 2^-40 as a reference mark;
   root count and character equal everywhere (a difference is a finding to report with the state). Full solves F5
   and F1 native vs reference: outcome, phase sets, verification `VERIFIED` equal; `x` largest relative difference.
4. **Speed**: per-call time native vs Python (median, incl. wrapper, 3 sizes of N); F5 cold N=3 native and N=3
   reference, same host, interleaved (native, reference, native, ...) so the host's own load (1-3 on TR09 in the
   evening) falls on both alike, with `uptime` recorded before and after; start timing only after the orchestrator's
   `vrpush-checks` job has ended (`~/.cache/line07/vrpush-checks.pid`, check with `ps`); F1 cold and warm once each.
5. Tests a commit touches, plus `tests/x08 tests/f5` under `OFS_KERNEL=native` (results reported; a failure is a
   finding, not a reason to relax a check).

## Rejected (do not reopen)

Porting the Python operation order for bit equality; relaxing any certificate or test; touching F0 pins (the pilot
does not merge).

## Report (200-300 words)

The speed numbers (per call; F5 cold native vs reference medians; F1); the agreement table's maxima and any discrete
difference; determinism result; tests under native; what K1 for real would still need (packaging, other legs).
