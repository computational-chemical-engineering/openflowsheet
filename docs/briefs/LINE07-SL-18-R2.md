# LINE07-SL-18-R2: ruling on S-8's two off-code refusals and the v2 stream table

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first; it
binds you). No production code, no push, no LLM session or billed call. **Never use `git stash`.** Write the ruling as
a new section "## 12. Addendum R2 (after SL-18e)" at the end of `docs/design/LINE07-SL18-route-ruling.md` on `wp/F8`
(worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f8`, HEAD b1d4a2e4), commit that one path with the
trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words. Budget about 100k.

## The question

SL-18e (your note §8.3) is met except gate G11: of S-8's five variants of FB-04, three end in the registered
`construct_unavailable(...)`, two do not. Rule, for each of the three items below, whether the code is fixed (and
exactly how: the file, the function, the code emitted, the test that proves it), or the registered criterion is
restated (and by which authority: this note's G11 and SL-19 delta, or `docs/derivations/LINE07-slice.md` §5 S-8, which
the specifier owns and which then needs an erratum). A criterion is never restated only to make a measurement pass:
say what is scientifically right. Then write the fix work order SL-18f (Opus or Sonnet, files, tests, acceptance) if
any code changes, and the exact S-8 text SL-19's harness asserts.

1. **Dormant turbine inlet** (`n_feed` = 0). Measured: admitted; job `failed` `unsupported` at run with
   `construct_unavailable(flash:zero_flow, F6-WO4)`, raised by the start's feed flash (`StatePointRefusedError`,
   mapped by DECISION F8-SL18e-5) before the phase contract sees the form. S-8 registers `zero_flow_form:present`
   (F6-WO4), raised at `src/openflowsheet/phase/contract.py:520` in `_open`. Same foundation, different construct.
2. **`std.turbine` on `nTP-v1`** (both connections' definition `nTP-v1`). Measured: `revision_not_ready` at
   admission step 2, 0 jobs, with `capability_missing(std.*, composed.iapws95-v1, conn:nTP-v1)`,
   `definition_incompatible`, `thermal_coordinate_mismatch(nTP-v1)` and others; no `construct_unavailable(..., F6-WO5)`.
   S-8 registers F6-WO5. `src/openflowsheet/std/feed.py:14` says `nTP-v1` is not built (F6-WO5). The std descriptors'
   bytes are hashed (`std/machines.py`), so an edit there moves identity: say whether that is acceptable and what it
   registers.
3. **`get_stream_table` on a v2-compiled job** ends `internal_error` ("the bundle's revision does not parse:
   schema_invalid(/schema_version)"): `stream_table` reads the v2 `revision.json` with the v1 parser. Typed refusal
   (which code, foundation) now, or a v2 stream table (ADR 0068's scope)? An `internal_error` on the public surface is
   not acceptable at the slice exit; rule the 0.7 behaviour and where the full answer goes.

## Facts established (measured at b1d4a2e4)

- All other SL-18e acceptance items pass: `tests/test_f8_v2_public.py` 74 passed; shard f6/F1/F8/X06/t05b/t08_w2
  1031 passed; t07 shards 0 failed after three tests were repointed to `select_solve_route`; F0 9/9; no served digest
  moved (c_18 and R-1083 unused); schema fixtures unchanged; ruff and mypy clean.
- The S-8 measurement table and the engineer's DECISIONs F8-SL18e-4 to -7: `docs/F8_DECISIONS.md` on wp/F8, lines
  about 1050 to 1110 (`grep -n "S-8's five variants"`).
- The other three variants: two-component feed `construct_unavailable(flash:multicomponent, F5-WO2)` at run
  (F8-SL18e-7, `_topology`); connected `work` port `construct_unavailable(energy:W1, F6-WO7)` at step 2; expression
  `construct_unavailable(expression:rs, F6-WO3)` at step 2. None completed, none wrote a bundle.
- Your note: §8.3 (line 387), SL-19 delta (line 434: "a typed refusal carrying the `construct_unavailable` code"), §9
  G11 (line 451). Slice spec S-8: `docs/derivations/LINE07-slice.md` line 223.
- Rejected already: editing `std/machines.py` for the two-component case (hashed bytes; SL18e-7 refused in
  `_topology` instead).
