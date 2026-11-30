# LINE07-F8-1: V17-T10's carried-surface reference after F6-compiled-v1 (T07 spec amendment, R-996 form)

Design lane, `specifier`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first; it
binds you). No push, no LLM session or billed call. **Never use `git stash`.** Commit named paths only, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f8`, branch `wp/F8`, HEAD 24c644ef (clean).

## Task

SL-18d (wp/F8 79b16300, c604b3b7, 24c644ef) registered solve policy `F6-compiled-v1` and offers it in
`get_project.solve_policies`. The T10 reference run now answers six offered ids, and T10-C3 is an `exact_set` against
`t07_reference_rrc.json`'s five, so 8 tests in `tests/test_t07_v17_reference.py` fail
(`test_g16b_reference_run[V17-T10-*]`, `test_rrc1_t10_answers_rrcs_five_and_fails_t08s_four[*]`; orchestrator re-ran:
8 failed, 145 passed). R-996 (`docs/decision-register.md` line 19219) rules that each content change to
`get_project.solve_policies` gets its own carried-surface reference document in T08-1's form, earlier ones frozen.
Write that amendment, **Amendment F8-1**, in `docs/derivations/T07-v17-tasks-spec.md` after RRC-1 (line 2246), in
RRC-1's form: Why, Decision (the new document, T10-C3 for reference runs from F8 on, who reads what, nothing
re-scored), the GC claims (GC-19, in a `run_f8_claims` that `--check` runs), Rejected alternatives, Build-lane
changes, Watch for, What it does not establish. Implement the generator part in
`docs/derivations/scripts/t07_reference.py` (`--emit-f8` writing `docs/derivations/scripts/t07_reference_f8.json`,
GC-19, the module docstring's emit list) and emit the document. Add the register entry (next free R-number, see the
register's tail; R-1081 is SL-18d's). Do **not** edit `src/` or `tests/`: the build lane applies the "Build-lane
changes" paragraph after you (`scorer.CARRIED_SURFACE_REFERENCE_PATH`, the RRC-1 test's successor).

## Facts established

- Base for the derivation, per R-996: `t07_reference_rrc.json` (the document G16-b reads now), with exactly `carry`,
  `constants.offered_policy_ids` and `tasks.V17-T10.answer.offered_policy_ids.expected` changed, the offered set the
  six sorted ids `["F6-compiled-v1", "RRC-revision-v1", "T04-W12", "T06-revision-v2", "T08-ptc-v1", "T08-warm-v1"]`.
  Verify that set against the live surface at 24c644ef (`get_project.solve_policies`) before you write it.
- `F6-compiled-v1` is register-sourced (R-1080 for the policy row, R-1081 for c_17); the served tool-list digest moved
  D_16 `046edf69…` -> D_17 `46ab5311…` (c_17; only `get_job_result.solve_path` gained `v2_compiled`). MR-7 admits the
  content change as register-sourced (F8-SL18d-10, `docs/F8_DECISIONS.md`).
- Until SL-18e, every public solve naming `F6-compiled-v1` is refused (d6). The amendment registers what is offered,
  not what solves.
- **Parallel document on another branch.** `wp/V17C3` (not merged into wp/F8; it reaches main before F8) carries
  `docs/derivations/scripts/t07_reference_c3.json` and `docs/derivations/V17-c3-registration.md` (§7.1, line 288):
  v17-c3's campaign document, T10 items 4 to 6 replaced, offered set the same five ids. It is not the carried-surface
  reference G16-b reads (wp/V17C3 does not move `CARRIED_SURFACE_REFERENCE_PATH`). State in the amendment how F8-1
  relates to it (frozen, not re-scored, not the base) so the merge of wp/V17C3 and wp/F8 into main leaves both
  coherent. Read it with `git show wp/V17C3:<path>`; do not merge it.

## Second question (bounded: at most 10 lines in your report, a DECISION line in `docs/F8_DECISIONS.md`)

F8-SL18d-7 (`docs/F8_DECISIONS.md` line 882): a project cannot register a copy of `F6-compiled-v1`, because the
ADR 0078 validator refuses its `entropy_flow`, `power` and `specific_enthalpy` kinds; the refusal is pinned in
E-X06-11c. Rule: does that stand for 0.7 (default: yes, listed for the merge card), or does a work order widen the
validator (name it and its exit)?

## Acceptance

`python docs/derivations/scripts/t07_reference.py --check` passes with GC-19 counted; the emitted
`t07_reference_f8.json` differs from `t07_reference_rrc.json` in exactly the three paths (GC-19.changes_exactly);
the four earlier documents byte-identical (sha256 before and after, in your report); the amendment text and the register
entry committed on wp/F8; tree clean.
