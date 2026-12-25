# LINE08-INFRA-REVIEW: independent review of the check list and the pre-push command

Design lane, `reviewer`. Read-only on the code: findings go into one new file, `docs/reviews/LINE08-INFRA-review.md`, committed on `wp/INFRA-1` in the worktree `.claude/worktrees/infra1`. Do not push. Do not spawn sub-agents.
**Budget: 120k tokens.** Time-box: no full run of the 115 checks (it was run: 1595 s at 7 workers, log `~/.cache/line07/infra2-full2.log`).

**What it is for.** Defects that only CI found cost a 2.5 h run each. `python scripts/prepush.py` must find them before a push: whole-tree lint and types, pinned identities, repository-wide counts, generated files, changed tests.
It is a tool for one repository and its CI: judge whether it can say PASS when something is wrong, before style.

**Read.** `git diff main...wp/INFRA-1 --stat` first; then `scripts/prepush.py` (192 lines), `scripts/generator_checks.py`, the header and about ten rows of `scripts/generator_checks.yaml`, `tests/test_generator_checks.py`, `tests/test_prepush.py`,
`tests/test_generated_paths.py`, the diff of `docs/derivations/scripts/x10g_reference.py`, `docs/LINE08_INFRA_DECISIONS.md`. The branch contains merged records of other packages (`docs/LINE08_*`, briefs): not yours.

**Questions, each answered with evidence (a run or a `file:line`).**
1. *False PASS.* Can `prepush.py` or `generator_checks.py` report PASS or exit 0 while a check did not run, ran on the wrong tree, or failed? In particular: `--affected` when a changed file is matched by no row, when a file was deleted or renamed, when it is
   uncommitted, or when the base is wrong; the timeout; `UNMET`, which exits 0.
2. *Coverage.* Compare with what CI runs (`scripts/check.sh`, `.github/workflows/`). Which kinds of failure that CI has found in 0.7 (`grep -n 'CI' docs/LINE07_DECISIONS.md docs/REL070_DECISIONS.md`) would still pass here? Name them; say which are cheap to add.
3. *The selection.* Pick five rows of the list and check their `inputs` against what the script really reads. A missing input is a silent miss.
4. *The core count* (DECISION INFRA-9) and the dirty-tree rule with several workers: a deadlock, or a change charged to the wrong check?
5. *x10g:* is the claim as strong as before `std.pid` came?

Mark each finding must-fix, should-fix or note, with the concrete input that goes wrong. "Not found" is not "absent": say what you searched, how many rows you checked of how many, and what you could not decide.
Environment: `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src`, `OPENBLAS_NUM_THREADS=OMP_NUM_THREADS=MKL_NUM_THREADS=1`, at most 2 cores; try faults only in a scratch clone outside the repository.
**Report (200 words):** the must-fixes, the count of the others, the verdict: may this branch merge after its must-fixes.
