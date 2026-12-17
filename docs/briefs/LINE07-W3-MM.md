# LINE07-W3-MM: merge main into wp/W3 (after wp/STAB1F lands), make the branch green again

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first; it binds you). No push. **Never use `git
stash`.** Budget about 150k context; at the cap, commit what is complete, write where you stopped in
`docs/W3_DECISIONS.md`, and end. Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5
<noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300
words. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n`. Long runs: log to a file, read the summary.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head 0f52eaac (clean). wp/W3 was
branched from wp/X08 158c1dc6 (DECISION LINE07-W3-branch) and is about 700 commits behind `main`. Since then `main`
gained: X08 (merge b0ededd3, which carries wp/W3's base), VR (9df14399), PERF (749f67ef, exact reuse), and wp/STAB1F
(RR, STAB1 = ADR 0064 Am. 5, FL1 = Am. 4, VS1 = ADR 0081; the orchestrator launches you after it is on main). The
orchestrator gives the exact `main` head at launch.

What wp/W3 carries (grep, never read whole): `docs/W3_DECISIONS.md`; rulings `docs/derivations/W3-round1-rulings.md`
(§9, §12.1, §13.5, §14.5, §15.7 work orders, all judged); registration `docs/derivations/W3-seider-vcm-registration.md`
§14. Source areas W3 touched: `application/v2_compiled_run.py`, `numerics/newton.py` (`trial_map`), `phase/contract.py`,
`phase/multiphase.py`, `phase/stability.py`, `methods/cubic_pr.py`, `methods/phase_model.py`, the message catalogue.
STAB1/FL1/VS1 and PERF touched `phase/multiphase.py`, `phase/stability.py`, `phase/reuse.py`, `verify/`, `methods/`.

## Task

1. `git merge main` (merge commit). Resolve conflicts so that **both** sides' behaviour survives: W3's rules (R1-1 to
   R1-8, D2-1, D3-1, D4-1 trial path, D5 items 2-3) and main's (exact reuse, RR stop rule, STAB1 trial set and skip rule
   S, FL1, VS1 binding). Log each non-trivial resolution as a DECISION W3-MM-<n> in `docs/W3_DECISIONS.md` (file, the
   two sides, what was kept, why).
2. **STOP** (`git merge --abort`, report) when a conflict can only be resolved by choosing one side's numerics: the
   same function changed by both sides with different results at a registered state, and no composition keeps both.
   Name the function, both commits, and the state.
3. Re-emit generated files with their generators, never by hand: `scripts/t07_schema_fixtures.py --write` only for
   fixtures that differ, `scripts/registry_builtin.py`, the message catalogue check, coverage matrix
   (`scripts/coverage_matrix.py --check`; report admitted/VERIFIED counts, main has 132/50), the support envelope if
   touched. A moved VERIFIED byte of F0 or the coverage matrix is reported with the run and the value and judged by
   ADR 0080 D4 (the re-pin rule): re-pin only what D4 admits, each with its reason in the commit message.
4. Fix the mypy errors (31 at the W3 base; report the count after the merge and after your fixes; target 0 new against
   main's count, which you measure on main first).
5. Run and report counts per suite: `tests/w3 tests/f5 tests/f6 tests/x08`, the surface suites (`tests/test_t07_*.py
   tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`), `tests/test_f1_builtin_identity.py`,
   `tests/test_f3_operations.py -k e_f3_11`, `scripts/registry_builtin.py --check`, `scripts/t07_schema_fixtures.py`
   (check), `scripts/corpus_identity.py --check` (F0), `scripts/slice_e2e.py` (8/8), `ruff check`, `mypy`.

## Acceptance (judged on this alone)

One merge commit (plus fix commits) with no STOP; every command in item 5 passes, or each failure is shown to fail
identically on `main` at the given head (pre-existing, named) or is a strict xfail that W3 already carried (named by
its finding id); F0 PASS; coverage counts reported; mypy no worse than main. W3's HR φ 0.1 and 0.01 still VERIFIED
(`tests/w3/test_row5_hr.py`), and F5's decanter still CONVERGED VERIFIED.
