# LINE07-F8-1 (second pass, 2026-11-30): V17-T10's carried-surface reference after F6-compiled-v1 (T07 spec amendment, R-996 form)

Design lane, `specifier`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first; it
binds you). No push, no LLM session or billed call. **Never use `git stash`.** Commit named paths only, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f8`, branch `wp/F8`, HEAD 6a0c587b (clean): main
(v17-c3 build 78da88da, REL060-after) merged into wp/F8.

## Task

Write **Amendment F8-1** exactly as the first pass's recommended default in `docs/F8_DECISIONS.md` section
"### F8-1 stop: the brief's base is not the carried-surface reference on `main`" (line 939): read that section first;
it is your plan. In short: in `docs/derivations/T07-v17-tasks-spec.md`, after the latest amendment, in RRC-1's form
(Why, Decision, GC claims, Rejected alternatives, Build-lane changes, Watch for, What it does not establish); in
`docs/derivations/scripts/t07_reference.py` a section 12 with `--emit-f8` writing
`docs/derivations/scripts/t07_reference_f8.json` (c3's document, `t07_reference_c3.json` `b839c85e…`, with exactly
`carry`, `constants.offered_policy_ids` and `tasks.V17-T10.answer.offered_policy_ids.expected` changed; carry base
`v17-c3`) and GC-20 in `run_f8_claims`, run by `--check`; the module docstring's emit list; emit the document; one
register entry (next free number, see the register's tail; R-1081 is SL-18d's). Do **not** edit `src/`, `tests/` or
`benchmarks/`: the build lane applies the "Build-lane changes" paragraph after you.

## Facts established

- The T10 reference run on the merged tree answers six ids: `["F6-compiled-v1", "RRC-revision-v1", "T04-W12",
  "T06-revision-v2", "T08-ptc-v1", "T08-warm-v1"]` (first pass, live `get_project` at 24c644ef). On 6a0c587b
  `tests/test_t07_v17_reference.py` plus the surface digest suite: 219 passed, 15 failed, all T10-C3 six vs five (5
  clients times `test_g16b_reference_run[V17-T10-*]`, `test_rrc1_t10_answers_rrcs_five_and_fails_t08s_four[*]`,
  `test_c3_t10_answers_the_c3_items_and_fails_rrcs_t10_c2[*]`). The amendment says which of these the build lane
  rewrites and how (the successor test: meets under F8-1, fails under c3's; RRC-1's test keeps or changes its reading).
- GC-19 is v17-c3's family on this tree (`run_c3_claims`, section 11). F8-1's family is GC-20.
- `F6-compiled-v1`: R-1080 (policy row), R-1081 (c_17, D_16 `046edf69…` -> D_17 `46ab5311…`), policy sha256
  `b65f4377…`. Until SL-18e every public solve naming it is refused; the amendment registers what is offered.
- F8-SL18d-7 is ruled (DECISION F8-1-2, line 986). Not in scope.

## Rejected (first pass, measured)

An rrc-based document (read on no `main` tree after this merge; two documents for one content change); resolving the
scorer line toward an rrc-based document (reverts V17-c3 WO-4).

## Acceptance

`python docs/derivations/scripts/t07_reference.py --check` exit 0 with GC-20 counted (report the count beside
GC-01..19's); `t07_reference_f8.json` differs from `t07_reference_c3.json` in exactly the three paths; the five
earlier documents (`t07_reference.json`, `_c2`, `_t08`, `_rrc`, `_c3`) byte-identical, sha256 before and after in the
report; amendment, generator, document and register entry committed on wp/F8 (named paths); tree clean.
