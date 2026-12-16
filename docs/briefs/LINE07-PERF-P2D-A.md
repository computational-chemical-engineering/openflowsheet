# LINE07-PERF-P2D-A: amend the P2 design on codex's review PERF-P2D-1 (architect)

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 120k context: read by `sed -n` range and `grep -n` only. Report 200-300 words.

## Task

Amend `docs/derivations/PERF-P2-design.md` and ADR 0079 (`docs/adr/0079-compiled-solver-kernels.md`, proposed) at
main 44f534ba so that every point of codex's review `docs/derivations/PERF-P2D-1-codex.md` (read it whole; it is
short) is either adopted in the text or answered with a measured or derived argument. Add a section "Amendments
from codex's review PERF-P2D-1" near the top listing each point and where it landed. Work on `main` in the main
checkout `/home/eajfpeters/Code/OpenFlowsheet`; commit only those two files (prefix `PERF-P2D-A:`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`); do not push. No production code; a short
probe of one function is fine; no long runs (PERF-1 measures in `.claude/worktrees/perf`; do not touch it).

## Facts established

- **§5.1's no-op proof is refuted** (codex point 1, reproduced by the orchestrator on main): `_rachford_rice(-np.log(a),
  z)` with a = [[1,.25],[.25,1],[.5,.5]], z = [.5,.5] gives beta = (0.5, 0.5, 0), g = (0, 0, 0.2): pi > S with a unique
  constrained minimum, slot 3 strictly excluded. pi > S implies a deficient Hessian, not a nonunique minimum. So the
  guard P2-a1 is either (a) a no-op under a proved sufficient condition for nonconversion, or (b) a change of phase
  semantics needing a design-lane ruling and registered moves; until one holds, the original closure stays as the
  fallback. Write which, with the shadow test codex lists (all three sites incl. end union and spec bracket; witness
  near tau; T3 perturbed both sides; trace feeds; varied roots and trial order; exceptions and records counted; STOP
  on any difference). Restate the decanter's expected times without the guard where they depended on it.
- **§4's harness is wrong** (codex point 5): `dup_probe.py:101,107` hashes `MaterialModel._flash` inputs and
  result/face, not `_bracketed` (native_target conversion before; `_closure`, implicit_rows after). Redesign the c2
  capture/replay on the outer `_flash` with a fresh identical model and counters inside `_bracketed`, or register
  separate inner hashes. 80 % and 1.3x stay screening thresholds; timing separate from counters; borderline repeats;
  guard on/off equality for base, c1, c2 independently; separate "cost dominated by closures" from "more fallback
  substitutions caused it".
- Points 2-4 (adopt): post-P1 call counts and crossing cost measured (3 + 4 flashes, not 12, if the streams are
  unchanged); K4 reconsidered whenever the controller could close an observed gap; E1 per-commit gates plus a
  cumulative comparison to pre-E1 including classifications; reference bit identity tied to the exact environment and
  dispatch, shipped defaults tested; 2^-40 an empirical gate, not a proof; ADR D4 reconciled with §7's ln_phi absolute
  exception; independent high-precision checks near zero scales and near coalescence; real MSVC and arm64 builds
  tested (rank threshold, ties, subnormals, runtime contraction, default dispatch); reference fallback on unqualified
  legs; the stage table labelled a scenario, the §3 product corrected (8/3 x 3 x (4-5) = 32-40, not 100), c2 not
  projected from cold numbers, K5 and E0 needing their own pilot evidence.

## Report (200-300 words)

The commit; for each of points 1-5 the change made; the revised stage table (labelled); any point you reject, with
its argument.
