# REL070-WB: the line-acceptance checks (note section 9, W-3, W-4, W-5)

`opus-engineer`, worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rel070b`, branch `wp/REL070-WB`.
Do not spawn sub-agents yourself. Budget about 130k context; at the cap commit, write where you stopped, end. Read
`docs/LINE07_RULES.md` first, then the sections of `docs/briefs/REL070-line-0.7.md` (the note) named here: they are the
specification. `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src`; every script or test run goes
through `~/.cache/line07/light.sh`, with `--basetemp ~/.cache/line07/pt/<name>` and OPENBLAS, OMP and MKL_NUM_THREADS=1.
Commit named paths only, messages prefixed `REL070`, no push or merge. A check is never made to pass by relaxing it: if
the product is wrong, stop and report. Before the last commit: `ruff check .`, `ruff format --check .`. No em dashes.
Log choices in `docs/REL070-WB_DECISIONS.md`. Report 200 to 300 words: commits, the exact last lines of the acceptance runs, what stopped you.

1. **W-3**: `test_tb_2_no_phase_is_declared` in `tests/f6/test_fb04_verified.py`: TB.2 of
   `docs/derivations/L07-SPEC1-rulings.md` ("a test reads both": read the ruling for what the two are). One test id, one
   case. It must fail on one planted `phase_assertion`; show that inside the same test or in a separate one.
2. **W-4**: `scripts/vs1_audit_preflight.py`: a full run that audits fewer than its `REGISTERED` cases, or misses one of
   them, is FAIL with exit 1; `--case` runs are unchanged. A test with an empty list gives exit 1. Today a run over 0
   certificates prints PASS.
3. **W-5**: `scripts/f6_equivalence.py --check`: EQ-1 to EQ-5 of the note's D-5, each with a test that flips one record and
   sees FAIL. Today the script exits 0 whatever it finds without `--write`. `--write` and the committed record are
   unchanged, and no tolerance is added or moved.

Acceptance: `python scripts/f6_equivalence.py --check` ends `equivalence check: PASS`, exit 0 (needs CoolProp, 0
skipped; about 47 s); `python scripts/vs1_audit_preflight.py` PASS with 2 certificates (about 41 s);
`tests/f6/test_fb04_verified.py` and the two scripts' tests pass. Files you own: these two scripts, that test file and
the two scripts' tests.
