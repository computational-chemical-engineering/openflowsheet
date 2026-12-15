# LINE07-RR1: the Rachford-Rice stop test (K1P-F1) on the Python reference path (opus-engineer)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (the pre-1.0 policy
bullets first); ADR 0080 (accepted; D5 for algorithmic changes, D4.7 for an F0 move before `--diff` exists). Budget
about 150k context, tight week: read by `sed -n` and `grep -n`, never a log whole; at the cap commit what is complete,
write where you stopped, report. Report 200-300 words.

Ruling (binding): codex RR-1, verbatim `docs/derivations/RR-1-codex.md` (Q1, Q2; Q3 is not this WO).

## Where

New worktree `.claude/worktrees/rr`, branch `wp/RR` from wp/PERF 65c67bcd (the P1 head; merges after wp/PERF). Env
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts:tests OPENBLAS_NUM_THREADS=1
MKL_NUM_THREADS=1 OMP_NUM_THREADS=1`. Commits named paths, prefix `RR1:`, trailers `Co-Authored-By: Claude Opus 5.5
<noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Decisions in
`docs/RR_DECISIONS.md`. Do not push. Long runs through `.claude/skills/line07/run.sh`. Scratch only under
`/tmp/claude-1000/-home-eajfpeters-Code-OpenFlowsheet/4310e94e-938c-4dba-8026-4ad912e6a3f0/scratchpad/rr1/`.

## Facts

- `src/openflowsheet/phase/multiphase.py`: `_rachford_rice` :369, loop `for _ in range(500)` :397, stop test
  `max|g[free]| <= 1e-15` :402 (one exit of several), `_rr_direction` :405 (already screens q and rho at the scaled
  level), `_rr_newton` :488.
- K1 pilot (pilot/K1P 8d15e63c, `docs/K1P_DECISIONS.md` there, "Finding K1P-F1"): F5 cold, Python: 2738 RR calls,
  1829 end within 10 iterations, 903 at the 500 cap (451 500 of 461 076 iterations); none in between. F5 cold 106 s.
- Round-4 rulings: `docs/derivations/F6-X08-round4-rulings.md` (F1-F4 falsifiers, the 40-digit 3(pi+S) eps r* gate,
  two-slot forward bounds).

## Task

1. **Diagnose first** (codex Q1): on F5 cold, log every capped call's operands, the scaled projected KKT residual v,
   rank, N/Fl/C, holds and repeated beta; check KKT at 40 digits (mpmath) on a sample of at least 20 capped calls.
   Table in `docs/RR_DECISIONS.md`. **Stop and report** if the capped calls are far outside the scaled KKT bound
   (then the cause is singular flat steps or active-set cycling, not the tolerance; do not raise a tolerance).
2. **The rule**: at feasible finite beta with E > 0, r = a @ (z/E), g = 1 - r, v_p = |g_p| if beta_p > 0 else
   max(0, -g_p); accept iff every v_p <= 2(pi+S) eps64 r_p (eps64 = 2^-52), no tiny-positive cutoff; applied at every
   exit, including direction None and after the last update. A repeated iterate or cycle, or an exhausted search
   outside the bound: safeguarded recovery or explicit nonconvergence, never success. The outer fallback stays.
3. **Tests** (codex Q2): round-4 F1-F4 (trace, disappearing, held, flat); either side of beta = 0 and of the removal
   threshold; duplicate slots and rank ties; actual F5 capped and fast 3x2 calls; +-1 ulp around T3; the 40-digit
   3(pi+S) eps r* gate and two-slot forward bounds kept; pi > S compared on E, g and KKT; closure decisions, balances,
   phase/root identity, final verified split; a stalled off-KKT negative control that must not be accepted.
4. **Proof**: F5 cold RR call and cap counts before/after; F5 cold wall one sample (only when no timing job runs:
   check `~/.cache/line07/*.pid` with `ps`); F5 and F1 outcome, phase sets, VERIFIED equal and x within (gamma) of the
   reference; `tests/f5 tests/x08 tests/f6 tests/test_t03_phase*`; surface suites; F0 (a move: write ADR 0080 D4.7's
   report by hand in the decisions file); ruff, mypy on touched files.

## Rejected (do not reopen)

A stall-only exit; raising 1e-15 or any tolerance to make calls stop; changing the outer fallback.

## Report (200-300 words)

The diagnosis verdict (KKT at the cap: yes or no, numbers); the rule's commit; cap counts and F5 wall before/after;
test results; F0 result and any moves; anything for codex.
