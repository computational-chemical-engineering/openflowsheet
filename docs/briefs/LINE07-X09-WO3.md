# LINE07-X09-WO3: the FL1 test split (X09-FL1-WO) and the route cases (X09 §15 row 3)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`
(read it first). No push. **Never use `git stash`.** Budget about 150k context; at the cap commit what is complete,
write where you stopped in `docs/X09_DECISIONS.md`, and end. Commit named paths only, trailers `Co-Authored-By: Claude
Opus 5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report
200 to 300 words. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n`. Long runs: log to a file, read the summary; run
each long suite in the foreground of one command with a timeout.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x09`, branch `wp/X09`, at its head (X09-WO2 code
0d62e833; ruling X09-FL1 36221d35; renumbering to ADR 0064 Amendment 7 after it). Do not merge main yourself.

## Part 1 (first, its own commit): X09-FL1-WO

Apply the engineer instruction in `docs/X09_DECISIONS.md` (the bullet "Engineer instruction (X09-FL1-WO, ...)", steps
1-8) exactly: only `tests/f5/test_fl1_early_union.py` changes. Acceptance as its step 8: the 5 tests that fail at
706d2315 (FL1.A9 θ 0.25/0.5/0.75, A10, A13 `pure_W`) pass, the new `test_fl1_a13_b_pure_w_on_the_route` passes,
`tests/x09` 31 passed, and mutations (m1) and (m2) are each caught (show both). Log X09-FL1-WO-1 as the step says.
Card `ofs-line07-x09-fl1` (ADR 0064 Amendment 7) is not signed yet; this commit stays revertible if it is rejected.

## Part 2: X09-WO3 route cases

Registration `docs/derivations/X09-registration.md` §15 row 3: `benchmarks/x09/{letdown,valve,compressor,separator}.json`
change sets and `tests/x09/test_x09_route.py`, asserting X09.A12 (NH3 1 mol/s at TP1 through `std.flash` Q = 0 to
101 325 Pa, `std.valve` TP1 to 1e6 Pa, `std.compressor` isentropic η = 1 from PS1's inlet to 1.5e6 Pa; each
certificate VERIFIED), A13 (SEP core and route, 11 cells, every x_i > 0, 1e-8 abs), A14 (the refusals unchanged),
A15 (HEOS band, outcome `mismatch` if missed, never hidden), A16 (identity). Read §2, §5, §7-§10, §12-§14 first; the
route starts from the std seeds (F6-WO5) with the feed as given (§9). Follow the existing route-case pattern in
`benchmarks/` and `tests/` (find a v2 change-set case with `std.flash`; name the one you followed). Also fix the
`tests/x09/conftest.py` collection clash with root `tests/*.py` in one pytest call (seen at WO2), smallest change.

**STOP** (report, do not choose) on a scientific ambiguity: a route state that misses its core value, a certificate
that is not VERIFIED, a refusal that changed, or any F0 or released-number move.

## Acceptance (judged on this alone)

Part 1 as above. Part 2: `tests/x09` all pass (A12-A16 by name); `tests/f5` and `tests/f6` 0 failures (f5 had 5 at
706d2315, all fixed by Part 1); F0 `python scripts/corpus_identity.py --check` PASS; the LINE07 surface suites;
`tests/test_f1_builtin_identity.py` and `scripts/registry_builtin.py --check`; ruff and mypy on touched files clean.
DECISION X09-WO3-<n> entries. Report the head SHA and the counts per suite.
