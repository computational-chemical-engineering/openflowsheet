# LINE08-INFRA-1: one reviewed list of generator checks and its runner

Build lane, `opus-engineer`; one `reviewer` pass after. Rules: `docs/LINE08_RULES.md` (and through it `docs/LINE07_RULES.md`). Worktree
`.claude/worktrees/infra1`, branch `wp/INFRA-1`. Do not spawn sub-agents yourself. Budget 130k; at the cap commit what is complete and say where you stopped.

**Task.** Replace the uncommitted `~/.cache/line07/gensweep.sh` (it greps for the text `"--check"` and runs every hit, one after the other) by a committed,
reviewed list of check commands and a runner, so that all generated files are checked in under 30 minutes and a failure means something.

**Facts (measured 2026-12-21, one serial sweep, `~/.cache/line07/f6gap-fix/out/gensweep.tsv`: script, exit code, seconds, last line).**
127 scripts, 3555 s, 37 non-zero. Of the 37 about 27 are invalid invocations (a manifest writer or a script with subcommands that has no plain `--check`), the rest
lack something in the environment (archive M06/W27, `.venv-nlp`, `iapws`, Cantera, another PYTHONPATH). Longest: `s07_reference.py` 753 s, `t04` 371, `s05` 314, `s02` 215,
`k04f9` 210. Longest-first on 4 workers would take about 890 s at those timings (an estimate, not measured).
A real defect hid in that noise: `docs/derivations/scripts/x10g_reference.py` fails at 31f1cadfa and passes at its child 088519610 (re-run 2026-12-24).

**Deliver.**
1. `scripts/generator_checks.yaml`: one entry per check: `id`, `argv` (repository-relative), `env` beyond the default, `requires` (named prerequisites, from a closed
   list in the file, each with a probe), `outputs` (the committed files it guards), `inputs` (globs whose change makes the check due; `null` means unknown), `cost_s`
   (measured), `expect` (exit code 0; nothing else is allowed). A subcommand script is listed with its real check command. A script that contains `"--check"` and has no
   entry stands under `not_a_check` with a reason.
2. `scripts/generator_checks.py`: `--all`, `--affected BASE` (entries whose `inputs` or `outputs` match `git diff --name-only BASE`, plus every entry with `inputs: null`),
   `--list`, `--workers N` (default 1). Thread pins (`OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS` = 1) set by the runner; each check gets its own `TMPDIR`; order: with 1 worker cheapest
   first, with more longest first. Result per check: PASS, FAIL or UNMET (a prerequisite absent, named). One summary line; exit 1 on a FAIL; UNMET is printed and counted, never
   reported as passed. A check that leaves the tree changed (`git status --porcelain`) is a FAIL.
3. `tests/test_generator_checks.py`: schema of the list; **coverage**: every script under `scripts/` and `docs/derivations/scripts/` containing `"--check"` is listed or in
   `not_a_check`; every `argv[1]` exists; the runner's three results and the dirty-tree rule on small fixture scripts; `--affected` on a fixture repository.
4. `tests/test_generated_paths.py`: no committed file named in `outputs` contains an absolute path of a build machine (`/home/`, `/Users/`, `/tmp/`, a drive letter with a backslash) or a backslash
   path separator in a field that holds a repository path. Existing hits: list them in the report and allow each by name with a reason; do not edit the files.

**Rules of the task.** No generator and no generated file changes. No tolerance or expected result of any generator is touched. An entry that fails at `main` today for a reason other than a prerequisite is
reported, listed as failing in your report, and not hidden (`t07_reference.py` had "72 of 73 claims"; find out whether that is a real failure).

**Acceptance.**
- `--all --workers 4` in the worktree through `.claude/skills/line07/run.sh` (`LINE07_CORES=4`, background): wall time under 1800 s; per-check results equal to a run with `--workers 1` (one such run, may be long).
- At 31f1cadfa (detached worktree, your list and runner copied in) the runner reports `x10g_reference` FAIL; at 088519610 PASS.
- The new tests pass; whole-tree `ruff check .` and `ruff format --check .`; `mypy` where it covers the files; `codehealth diff` summary.
Decisions go into `docs/LINE08_INFRA_DECISIONS.md`. **Report (200 to 300 words):** counts (PASS, FAIL, UNMET, not_a_check), both wall times, failures at `main`, absolute-path hits, what is left.
