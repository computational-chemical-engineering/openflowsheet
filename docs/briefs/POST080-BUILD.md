# POST080-BUILD: the T10 driver in the repository (F-3) and the wall time of the T07 budget test (F-8)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE08_RULES.md`. Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/post080b`, branch `wp/POST080-BUILD`, from fb2aa630f. Nothing else: no push, no edit in the worktree `rel080`,
none in `evidence/REL080/`, `release/`, `src/`, `schemas/`, `benchmarks/`. Commit named paths, messages prefixed `POST080`, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`.
Budget 90k tokens, hard stop 200k. Findings: F-3 and F-8 of `docs/reviews/REL080-verdicts.md`.

1. **F-3.** Condition (iv) of RP amendment A-18 (`docs/derivations/release-procedure.md` 17.11) is shown by a driver in a cache folder: `~/.cache/line07/rel080-rc2/bin/rc_t10.sh` and `t10.py` beside it. Bring it in as `scripts/rel_t10_unsupported.py`, with its pinned list of names in the script or a data file beside it,
   each name with its source (read the verdict document on the three answers that rest on the list). Arguments: the output path. The JSON it writes has the members of the record `evidence/REL080/98d31112676514219dce7cabbb192b019e14a1b2/rc/step8/t10.json`. Exit 0 only if 7 of 7 are unsupported. No path outside the repository.
   Test: `tests/test_rel_t10_unsupported.py`: the script run on this tree gives the record's seven answers; a control in which one capability is present (by a stub, not by a change of `src/`) exits non-zero and names it.
2. **F-8.** `tests/test_t07_conformance.py:917` holds the six scenario runs to 120 s and writes no time. On K3 it once took 200 s; the cause is unknown. Let the test write, pass or fail, each run's wall time, their sum, the load average where the system has one, and the CPU count: as junit properties (`record_property`), so that CI's and the release job's junit files hold them.
   The bound of 120 s and every other assertion stay. Check by a run with `--junitxml` that the values are in the file.

**Checks:** both test files; `ruff check`, `ruff format --check`, `mypy` as `scripts/check.sh` calls them; the tests that count or list `scripts/` and `tests/` (grep for them); `codehealth diff`. Independent checks side by side, at most 4 processes, through `~/.cache/line07/light.sh` or one core each; logs to files.
**Environment:** `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src:.:scripts`, OPENBLAS, OMP and MKL threads at 1.
**Stops:** an answer that differs from the record; a need to change `src/`.
**Report, 15 lines:** commits, test counts, the seven answers, the measured wall times, the health line (`codehealth diff PASS|FAIL at <commit>; debt of the touched files <before> -> <after>`), what you did not check.
