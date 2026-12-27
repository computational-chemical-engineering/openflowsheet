# REL070-WC: RP A-15, L12, the draft notes, the tests' line list (note section 9, W-2, W-7, W-8, W-9)

`sonnet-implementer`, worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6run`, branch `wp/REL070`.
Do not spawn sub-agents yourself. Budget about 130k context; at the cap commit, write where you stopped, end. Read
`docs/LINE07_RULES.md` first, then the sections of `docs/briefs/REL070-line-0.7.md` (the note) named here: they are the
specification. `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src`; every script or test run goes
through `~/.cache/line07/light.sh`, with `--basetemp ~/.cache/line07/pt/<name>` and OPENBLAS, OMP and MKL_NUM_THREADS=1.
Commit named paths only, messages prefixed `REL070`, no push or merge. A check is never made to pass by relaxing it: if
the product is wrong, stop and report. Before the last commit: `ruff check .`, `ruff format --check .`. No em dashes.
Log choices in `docs/REL070_DECISIONS.md`. Report 200 to 300 words: commits, the exact last lines of the acceptance runs, what stopped you.

One commit per item.

1. **W-2**: apply amendment A-15 (the note's section 4, word for word) to RP `docs/derivations/release-procedure.md` §4.4
   and add its record as §17.8, in the form of §17.5; register entry **R-1134** in `docs/decision-register.md`, status
   "applied 2026-12-23 by the design lane's text; the `V17 carry` row itself waits for the user's card
   `ofs-line07-rel070-v17-carry`". New `tests/test_rel_v17_record.py`: for the line file whose `gates.V17.documents` names
   a `benchmarks/t07/v17/runs/` directory, every `run.json` under it records the registered digest D_b
   (`scripts/m07a_rc.py` `LINKS`; b = 13 for `v17-c3`, 33 files, `sha256.tool_descriptions`); one altered digest fails it.
   Leave `release/acceptances.md` alone: its row is the user's.
2. **W-7**: L12 in `benchmarks/t08/support_envelope.yaml`, the text in the note's D-3, numbers checked against
   `docs/reviews/V17C3-G17-verdict.md`. Search `v17-c3`'s records for INJ-4 before deciding on that clause, and say what
   you searched. Then re-emit `docs/support-matrix.md` and `docs-site/messages/limitations.md` with their generators.
3. **W-8**: `docs/briefs/REL070-notes-draft.md`: the note's section 5 and all 29 phrases of `release/lines/0.7.json`, each
   exactly once and word for word. Fix the errors the note names: exponent 1.254, not 1.261 (check it in the F6
   manifest); `get_stream_table` serves `std.*` runs, without transport. Check every other statement you touch against
   its source, not against a summary.
4. **W-9**: `tests/test_rel_*.py`: where a test lists the lines by hand (`tests/test_rel_junit_cases.py:234` reads 0.6
   only), add 0.7. A case that fails only because WA's or WB's work is not merged yet is reported, not skipped.

Acceptance: `tests/test_rel_*.py`, `tests/test_t08_w2_support_envelope.py`, `tests/test_m07a_harvest.py`,
`tests/test_decision_register*.py` (if present) pass; every generator's `--check` over the files you moved is clean. You
do not touch `scripts/slice_e2e.py`, `wheel_data_check.py`, `f6_equivalence.py`, `vs1_audit_preflight.py`,
`release/lines/0.7.json` or `docs/LINE07_*`.
