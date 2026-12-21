# LINE07-X11-WO1: X11 fit core (X11 registration §12 row 1)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first, especially "Pre-1.0 policy", "Code health"
and "Before any push"). No push. **Never use `git stash`.** Budget about 150k context; at the cap, commit what is
complete, write where you stopped in `docs/X11_DECISIONS.md`, and end. Commit named paths only, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and `OMP_NUM_THREADS=1
MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`. Another engineer works on wp/X17 at the same time: keep your test runs
serial (no `-n`).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x11`, branch `wp/X11`, head **e03fca43** (main with
E0 merged). Authority: `docs/derivations/X11-registration.md` on this branch, ADR 0061 Amendment 1 (Accepted; end of
`docs/adr/0061-*.md`). Read the registration by section (`grep -n '^#'`): 1.3 (fit semantics and identity, the record
build), 2 (registered cases, tables in `benchmarks/x11/tables/`), 3 (reference values, `benchmarks/x11/reference.json`
key `cases`), 4 (floors), 5 (tolerances), 6 (refusal codes), 7 (assertions), 8 (unsupported paths), 9 (findings with
defaults). Reproduce: §14.

## Task

1. `src/openflowsheet/records/fit.py`: table validation and normalisation, `table_sha256`, the exact fit, rounding,
   statistics, the transformation and the record build, exactly as §1.3 states them.
2. The three refusal codes of §6 in `messages/catalogue/records.yaml` (catalogue tests must stay green).
3. `tests/x11/test_x11_fit.py` reading `benchmarks/x11/reference.json` and the tables: assertions F1-F4, F6, F7 at
   library level, R1-R3, R5 (§7).
4. A choice the registration leaves open: make it as an isolated commit, log it as DECISION X11-WO1-<n> in
   `docs/X11_DECISIONS.md`, and continue. **STOP** (commit, log, report) only if a choice would change a registered
   number or identity rule.

## Acceptance (judged on this alone)

F1-F4, F6, F7, R1-R3, R5 pass, all bitwise against `reference.json`; each registered fit <= 50 ms (measured 4 ms);
R6's 10001-point refusal <= 1 s; a 10000-point fit <= 2 s (measured 0.51 s); report the measured times. F0
(`python scripts/corpus_identity.py --check`) PASS; the LINE07 surface suites (`tests/test_t07_*.py`,
`tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`) pass; the catalogue tests; ruff and mypy on touched
files. Code health: run `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main --head
HEAD` before the last commit and report the summary line; a rise needs a logged DECISION with its reason. Report the
head SHA and the counts.
