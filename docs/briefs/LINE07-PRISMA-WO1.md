# LINE07-PRISMA-WO1: the isotherm phase model `langmuir-iast-v1` (PrISMa registration §11 row WO1)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read "Pre-1.0 policy", "Code health", "Before any
push"). No push. **Never use `git stash`.** Budget about 150k context; at the cap, commit what is complete, write
where you stopped in `docs/PRISMA_DECISIONS.md`, and end. Commit named paths only, trailers `Co-Authored-By: Claude
Opus 5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.
Report 200 to 300 words. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`
and `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n` (another engineer runs on wp/X17).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/prisma`, branch `wp/PRISMA`, head **8fca10ed** (main
with E0 merged; main has moved on since, do not merge it). Authority: `docs/derivations/PrISMa-registration.md` on
this branch: §1.1-1.5 (decisions; scope A is the default of Q1 and the card signed scope), §2 (the phase model: pure
isotherms 2.1, IAST inverse 2.2, `PhaseModelValues` fields 2.3 at `methods/phase_model.py:76`, derivatives 2.4),
§3.1-3.3 (parameter sets, sorbent S1, phase-model states), §4 reference values (`benchmarks/prisma/reference.json`),
§5 floors, §6 tolerances, §7 assertions A1-A8, A18 (model side; line ~287), §8 Q2 (line ~350), §9.1 and 9.3 (the
ADR 0064 and 0063 amendments, Accepted on this branch). Read by section (`grep -n '^#'`).

## Task

1. **Premise check Q2 first:** can a `SOLID` phase model of a composed method read the method's `h_ig` and `s_ig` of
   the adsorbates (ADR 0063:20, `ig` state) without a new interface? One grep and one call; log the answer as DECISION
   PRISMA-WO1-1. **STOP** if not (§9.3's amendment then carries the interface; report what it needs).
2. `src/openflowsheet/methods/isotherm.py` (new): `langmuir-iast-v1` exactly as §2 states it; its registration in
   the method composition (ADR 0063).
3. `tests/prisma/test_isotherm_model.py`: A1-A8 and A18 (model side) against `reference.json` at §6's tolerances; log
   the measured worst errors in `docs/PRISMA_DECISIONS.md`. The generator's `--check` (§13) passes.
4. **Identity:** a new method or descriptor moves the registry digest and what carries it, and a `COMPILER_MODULES`
   file moves the compiler digest. That is this WO's own cause: show x, state values, checks, reasons and outcomes
   bitwise equal to 8fca10ed for F5 cold/c1/c2, PERF fresh (4) and FB-04 (form of commit 1928bbf9 on main), then
   re-take in one commit naming each old -> new with cause "PRISMA-WO1 <file>". **STOP** if a numeric field, reason or
   outcome differs. Choices: isolated commit, DECISION PRISMA-WO1-<n>, continue.

## Acceptance (judged on this alone)

Q2 answered (or the STOP); A1-A8, A18 pass at §6's tolerances with the worst errors logged; the generator `--check`
passes; `tests/prisma` pass; `tests/f5` 0 failures; F0 (`python scripts/corpus_identity.py --check`) PASS;
`scripts/registry_builtin.py --check` clean; `tests/test_f1_builtin_identity.py` passes; the LINE07 surface suites
(`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`) pass at the final head;
whole-tree `ruff check .` and `ruff format --check .`; mypy on touched files. Code health:
`/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main --head HEAD` summary line before
the last commit; a rise needs a logged DECISION with reason and paydown. Report the head SHA, counts, the worst errors
and any moved digests with the bitwise proof.
