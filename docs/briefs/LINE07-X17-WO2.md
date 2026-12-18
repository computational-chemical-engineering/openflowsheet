# LINE07-X17-WO2: S-KG, the kinetic-gas transport source (X17 registration §13 row 2)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read "Pre-1.0 policy", "Code health", "Before any
push"). No push. **Never use `git stash`.** Budget about 150k context; at the cap, commit what is complete, write
where you stopped in `docs/X17_DECISIONS.md`, and end. Commit named paths only, trailers `Co-Authored-By: Claude Opus
5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200
to 300 words. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n` (another engineer runs on wp/X11).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x17`, branch `wp/X17`, head **8eda6779** (X17-WO1 +
WO1b judged PASS: kinds, vocab-v2, `benchmarks/x17/x17-transport-v1.json`, `tests/x17/conftest.py`, chain link
`without_x17` c_18; read `docs/X17_DECISIONS.md` X17-WO1-1..9 first). Authority: `docs/derivations/X17-registration.md`
§1 (decision 1 S-KG scope line ~40, decision 2 (c)-(f)), §2 groups G, M, D, §4 the forms (constants as printed; use
exactly these), §6 tolerances (a) and (b) (line ~132-136), §7 refusal codes, §8 assertions A1-A5, R1-R3, E4
(lines ~155-169), §9 budgets (B1). Reference values: the JSON the registration names (`x17_reference.py --check`,
§15). ADR 0063 D3 (source stack) and the X17 amendments of ADR 0062/0063/0068 (Accepted, on this branch).

## Task

1. `methods/transport/kinetic_gas.py` (NumPy, batched over states) implementing §4's forms exactly; its
   `property_source` descriptor (registry tables regenerated with `scripts/registry_builtin.py`); the §7 refusal codes
   S-KG raises in `messages/catalogue/refusals.yaml`.
2. `tests/x17/test_x17_kinetic.py`: A1-A5, R1-R3, E4 (the negative control must make A2 fail), B1 reported.
3. A new descriptor moves the registry SHA and what carries it (as WO1b's list). That is this WO's own cause: re-take
   in one commit naming each old -> new digest with cause "X17-WO2 S-KG descriptor", after showing x, state values,
   checks, reasons and outcomes bitwise equal to 8eda6779 for F5 cold/c1/c2, PERF fresh (4) and FB-04 (form of commit
   c4b9aca9 on this branch). **STOP** if any numeric field, reason or outcome differs, or a digest moves for another
   cause. Routing (lifting F4-WO2-5's refusal) is WO3's, not this WO's.
4. Choices: isolated commit, DECISION X17-WO2-<n>, continue.

## Acceptance (judged on this alone)

A1-A5, R1-R3 pass at the registered tolerances; E4 shown to fail A2 at every mixture; B1 reported (and §6 (b)'s
comparison reported, not gated); `tests/x17` pass; F0 (`python scripts/corpus_identity.py --check`) PASS;
`scripts/registry_builtin.py --check` clean; `tests/test_f1_builtin_identity.py` passes; `tests/f4` 0 failures; the
LINE07 surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`) pass at
the final head; ruff and mypy on touched files. Code health: `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/
codehealth diff --base main --head HEAD` summary line before the last commit; a rise needs a logged DECISION. Report
the head SHA, counts, the moved digests and the bitwise proof by case.
