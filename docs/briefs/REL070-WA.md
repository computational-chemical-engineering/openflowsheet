# REL070-WA: the installed-wheel checks (note section 9, W-1 and W-6)

`opus-engineer`, worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rel070a`, branch `wp/REL070-WA`.
Do not spawn sub-agents yourself. Budget about 130k context; at the cap commit, write where you stopped, end. Read
`docs/LINE07_RULES.md` first, then the sections of `docs/briefs/REL070-line-0.7.md` (the note) named here: they are the
specification. `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src`; every script or test run goes
through `~/.cache/line07/light.sh`, with `--basetemp ~/.cache/line07/pt/<name>` and OPENBLAS, OMP and MKL_NUM_THREADS=1.
Commit named paths only, messages prefixed `REL070`, no push or merge. A check is never made to pass by relaxing it: if
the product is wrong, stop and report. Before the last commit: `ruff check .`, `ruff format --check .`. No em dashes.
Log choices in `docs/REL070-WA_DECISIONS.md`. Report 200 to 300 words: commits, the exact last lines of the acceptance runs, what stopped you.

1. **W-1**, `scripts/slice_e2e.py` S-8 (about :1039 to :1092). Fact: the full script exits 1, 7 of 8, 161 s, because S-8
   still expects `get_stream_table` of a v2 run to be refused; ADR 0068's amendment of 2026-12-23 (`docs/adr/0068*`, A5,
   about :292) serves it. S-8 must check that the table is served and that `transport=True` is refused
   `construct_unavailable(stream_table:transport, unassigned)`. Check more than "no error": the table's rows equal the
   ones the source checkout serves. Every other refusal in S-8 is unchanged.
2. **W-6**, `scripts/wheel_data_check.py --x17`: WX-1 to WX-5 of the note's D-4, with its three controls (each must fail
   the check it names). First establish whether `g8/SYN-001-T06-NET02` meets WX-4 and WX-5 (note Q-3). If it does not,
   commit W-1, report what the state gives, and stop: another case is a design-lane edit.

Acceptance: `python scripts/slice_e2e.py` prints `SUMMARY slice_e2e PASS 8/8`; `--case x08-decanter` still PASS 2/2;
`python scripts/wheel_data_check.py --commit <head> --x17` PASS, its controls fail; the existing modes and the tests of
both scripts (grep `tests/`) pass. Files you own: these two scripts and their tests.
