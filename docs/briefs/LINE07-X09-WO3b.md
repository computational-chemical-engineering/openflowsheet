# LINE07-X09-WO3b: `std.flash` T specification on the public route (KeyError at v2_compiled_run.py:577)

Build lane, `opus-engineer` (route compile and scaling: `reviewer` at X09's end). **Do not spawn sub-agents yourself.**
Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first). No push. **Never use `git stash`.**
Budget about 100k context. Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5
<noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 150 to
250 words. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n`.

## Where and what

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x09`, branch `wp/X09`. DECISION X09-WO3-1 in
`docs/X09_DECISIONS.md`: X09.A13's registered separator case (`std.flash`, T specification 253.15 K, ΔP 0) on the
public v2 route raises `KeyError('t_flash~x[T]')` at `src/openflowsheet/application/v2_compiled_run.py:577`
(`self.column_nominal = {v: _nominal(policy, topology.kinds[v]) ...}`): `topology.kinds` has no kind for a derived
specification's X input. The test `tests/x09/test_x09_route.py::test_x09_a13_separator_route_t_specification` is a
strict xfail for it. First find whether main has the same defect (a `std.flash` T-spec route case on main's head, or a
minimal one) and whether `std.heater`'s T mode (also a derived specification, F6-W5b2b) avoids it and how.

Fix it at the cause (the derived specification's X input gets its quantity kind where `topology.kinds` is built),
smallest change, no numerics change for any existing case. Remove the strict xfail so the registered A13 runs.

**STOP** (report, do not choose) if the fix needs a choice of quantity kind or nominal that no ADR or the derived-spec
design fixes, or if any existing case's scaling or result moves (F0, surface suites).

## Acceptance (judged on this alone)

The registered A13 (T specification) passes on the route (β_V, x, y, 11 cells, 1e-8 abs, every x_i > 0, certificate
VERIFIED); a regression test for the KeyError class; `tests/x09`, `tests/f6`, `tests/f5` 0 failures; F0 PASS (no move);
surface suites; ruff and mypy on touched files. DECISION X09-WO3b-<n> entries. Report: main affected yes/no, the cause,
the head SHA, counts.
