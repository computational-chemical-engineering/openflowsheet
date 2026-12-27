# REL070-WA2: build `wheel_data_check.py --x17` (W-6, note D-4 as amended 2026-12-23)

`opus-engineer`, worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rel070a`, branch `wp/REL070-WA`. Do not
spawn sub-agents yourself. Budget about 130k context; at the cap commit, write where you stopped, end. Read
`docs/LINE07_RULES.md` (Runs, Git, Cores), then `docs/briefs/REL070-line-0.7.md` D-4, the `WHEEL-X17` bullet: it is the
whole specification, both states, WX-1 to WX-6 and the four controls. Every assertion there is exact; if one cannot be
met on a correct product, commit what holds, report the measured answer and stop. Never relax it.

- Build it as `--f2` is built in the same script (`probe_f2`, `f2_findings`, `run_f2_checks`): both states' documents are
  built in the checkout and handed to both probes by `--inputs`; the findings are a pure function of the two probe
  documents and the index SHA, so the controls and the unit tests can use it.
- The controls run inside the item where the note says so, as `--f2`'s and `--f1-f3`'s do. Control 1 deletes the
  installed file in the venv, never in the checkout; restore it or use it last.
- `CoolProp` is made unimportable before the first `openflowsheet` import, on both sides, and each probe records it.
- Tests beside the script's existing ones (grep `wheel_data_check` in `tests/`): for each of WX-3 to WX-6 a flipped
  answer that fails it, and a passing pair. The other modes' behaviour and output do not change.
- Log choices in `docs/REL070-WA_DECISIONS.md`. Commits prefixed `REL070`, named paths, no push.

Runs through `~/.cache/line07/light.sh`; `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src`,
`--basetemp ~/.cache/line07/pt/wa2`, OPENBLAS, OMP and MKL_NUM_THREADS=1.

Acceptance, at the head you report: `python scripts/wheel_data_check.py --commit <head> --x17` ends PASS, exit 0, all four
controls failing exactly the assertions named for them; the default mode, `--f1-f3` and `--f2` still PASS; the tests that
name the script and `tests/test_rel_*.py` pass; `ruff check .` and `ruff format --check .` clean. Report at most 200
words.
