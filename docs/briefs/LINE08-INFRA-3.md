# LINE08-INFRA-3: the fix round of the pre-push command

Build lane, `sonnet-implementer`. Rules: `docs/LINE08_RULES.md` sections on stops, git and runs only. Worktree `.claude/worktrees/infra1`, branch `wp/INFRA-1`. Do not spawn sub-agents, do not push.
**Budget: 130k tokens.** Read `docs/reviews/LINE08-INFRA-review.md` (all of it), `scripts/prepush.py`, `scripts/generator_checks.py` lines 165 to 400, `tests/test_prepush.py`. Not the whole of `generator_checks.yaml`: `grep` the rows you edit.

**Task.** Every item below, as the review states it, each with a test that fails without it.

| Item | What to build |
| --- | --- |
| M1 | First step `clean-tree`: FAIL when `git status --porcelain --untracked-files=all` is not empty, naming at most 10 paths; the same step again at the end. `SUMMARY` shows the short HEAD sha. The other steps run also when it fails. |
| M2 | The missing `inputs` of the five rows. Then rerun the review's three tried faults: each check must be selected and FAIL. |
| M3 | `tests/test_generator_checks.py` and `tests/test_generated_paths.py` in `COUNT_TESTS`. |
| S1 | After the generator step, one line: how many changed files no row matches, and the names of those that are not under `docs/` and not `*.md` (at most 20). |
| S2 | A row that differs from the base's list, or is new, is due. A base without the list: every row is due. |
| S3 | The count of skipped tests in a pytest step's line; `OPENFLOWSHEET_REQUIRE_COOLPROP=1` in the environment, as CI sets it (check how, `.github/workflows/`). |
| S4 | `PYTHONPATH` is the absolute path of this tree's `src`. |
| S5 | The table under Q2: the snapshot, fixture, separator, wheel and version-pin tests, `pytest --collect-only -q`, and all of `tests/web/*.test.mjs`. **Not** the changed tests with CoolProp and `mcp` hidden: log it as left. |
| S7 | RULING: `prepush.py` returns 3 when nothing failed and something was UNMET, 1 when something failed, 0 otherwise. `generator_checks.py` keeps its codes. The docstring says so. |
| N1 | A check runs in its own process group, and a timeout ends the whole group. Only a group this program started. |

S6 is D08-T07-GC19's, N2 and N3 stay as they are.

**What not to do.** No change of a generator, a reference file, a pin or a claim. No check removed or made weaker. A step that is red at the start commit is reported, not repaired (`t07_reference` is known).

**Acceptance.**
1. The review's demonstration (one commit with the three faults of M1 to M3, in a scratch clone): `prepush.py --base HEAD~1` exits 1 and names all three. Quote its lines.
2. A clean one-line change of a document: exit 0 or 3, with its time. A clean change of one `src/` module that few rows read: the same. The time without the generator step is at most 420 s (it was 164 s; the review's additions are about 125 s).
3. `tests/test_prepush.py`, `tests/test_generator_checks.py`, `tests/test_generated_paths.py`; whole-tree `ruff check`, `ruff format --check`, `mypy`.
4. Every row whose inputs you changed passes its own check once, but `s07_reference` (5595 s; not run, say so).

Environment: `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src`, `OPENBLAS_NUM_THREADS=OMP_NUM_THREADS=MKL_NUM_THREADS=1`, at most 3 cores. Scratch clones under a new directory of your own in `~/.cache/line07/infra3/`; delete only what you made.
Interpretations go into `docs/LINE08_INFRA_DECISIONS.md`. **Report (200 words):** each acceptance number, what was left out, what was not run.
