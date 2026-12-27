# LINE08-X13-WO7: the second start of the kinetic reactors and the verifier's root (W1 to W3 of the X13 rulings)

Build lane, `opus-engineer`. Rules: `docs/LINE08_RULES.md` sections on stops, git and runs only. Worktree `.claude/worktrees/x13`, branch `wp/X13`. Do not spawn sub-agents, do not push. **Budget:** 300k tokens planned, 350k hard stop; at most 60k for reading before the first code. It belongs to the trial X13-UNITS: no judgment between it and the trial's end.

**Authority.** `docs/derivations/X13-rulings.md`: section 9 rows **W1, W2, W3** (files, sizes, tests), with rulings 3, 7 and 8a; `docs/derivations/X13-spec.md` 3.2, 3.3, 6.4, A42 to A47; ADR 0082 Amendment 1 (Proposed: build it, the merge waits for its acceptance). Then `docs/X13_UNITS_CHECKPOINT.md` for where things are. W4 to W6 are another order after yours; leave them.

**Established by the orchestrator.** Own scalar solution of the reported tank (KC6's family: feed CO 1, H2O 1.7, CO2 0.05, H2 0.2 mol/s, 640 K, 0.9 m3, 1 bar): the slope at xi = 0 changes sign at k_ref 1.992 for an ideal gas; the march d xi/ds = V r - xi ends at 0.652883, 0.672681 and 0.711465 for k_ref 3, 4.2 and 42. The service gives BOUND_BLOCKED for all three at 062c9e4c3, and STAGNATION at k_ref 2.

**Besides the rows' own tests.**
- What the ruling did not verify, you test: two ignited `std.cstr` in series, and one with its feed preheated in a flowsheet with a recycle if the unit set allows it without new code. If the second start does not reach a solution there, the run must end with the typed notice; report it, do not design.
- A45 is the gate for "no converging run changes": every kinetic case that converges at 062c9e4c3 gives the same state vector and attempts, bitwise. Record the reference before the first edit.
- The second start costs time only on a failed first solve: show that a converged run makes no extra property evaluation.
- The two starts share no code with the verifier's own march.

**Rules of the task.** No tolerance changes. No result, document, manifest or pin of another unit moves; if `compiler_sha256` or a PERF-2 pin moves because a module of that set is touched, re-take it by the checkpoint's method in its own commit. A design question goes to the checkpoint's list with its numbers.

**Acceptance.** W1 to W3 with A42 to A47 and their controls (each control run in a scratch copy); `x13_ignition.py --check` and `x13_reference.py --check` pass; tests/x13 all pass; ruff check, ruff format, mypy; `codehealth diff --base 062c9e4c3` no rise, or the reason. **No wide run:** it follows once, after W4 to W6. The checkpoint rewritten; decisions with register rows R-1240 to R-1249.
Until about 14:30 local time on 2026-12-25 one core only (`light.sh`), a release run has the machine. Habits as in the brief `LINE08-X13-UNITS.md`: threads at 1, own temporary folder, named paths, a process stopped only by its own id. **Report (200 to 300 words):** per row the numbers, what series and recycle gave, code health, head commit, questions.
