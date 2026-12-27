# REL070-X17-case: which case WHEEL-X17 runs (one ruling, `specifier`)

Do not spawn sub-agents. Budget 60k context. Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rel070a`,
branch `wp/REL070-WA`. Read only what is named here. Rules: `docs/LINE07_RULES.md`, Runs and Git.

**Question.** Note `docs/briefs/REL070-line-0.7.md` D-4 registers `WHEEL-X17` (WX-1 to WX-5, three controls) on
`g8/SYN-001-T06-NET02`. That case cannot meet it. Rule the case or cases, and the exact assertions and controls on each.

**Facts, measured (`docs/REL070-WA_DECISIONS.md` WA-2; code read by the orchestrator).**
1. NET02 in the checkout: 8 stream phases, 0 numbers, with and without CoolProp. WX-4 fails. `s11-gp/GP-C1`: 0 too.
2. NET02's record file (syn001) is not package data. There an installed package answers **by design** every cell a source
   would serve with `data_unavailable(<sha>)`, the committed index's SHA of the first component's record
   (`src/openflowsheet/application/stream_transport.py:201-221`, DECISION X17-FIX-1, `docs/X17_DECISIONS.md:322`). So WX-3
   (wheel equals checkout) cannot hold on it either, on a correct product. This path is the one that raised
   `FileNotFoundError` in the wheel (X17 review M1). A checkout test covers it with the file made unavailable
   (`tests/x17/test_x17_exposure.py:340-374`); nothing runs it on a real wheel.
3. `m02/C1-FLASH-F1-M02-v1` at 1.0e6 Pa with the flash at 240 K (the same file's `vapour_bundle`, :108): S1 and S2 give
   `mu`, `lambda` and 10 of 10 `D_ms` as numbers, liquid S3 typed refusals, without CoolProp. Its records
   (`benchmarks/m01/components.yaml`) and `x17-transport-v1.json` are package data. Measured in the checkout only.

**Orchestrator's proposal, to confirm, correct or reject.** Two states. (a) The C1 flash of fact 3 for WX-3, WX-4, WX-5
and the note's three controls. (b) NET02 on the wheel only: the call returns a table, every cell that a source serves in
the checkout's routing is `data_unavailable(<sha>)` with the committed index's SHA, the other cells equal the
checkout's, and no error document; with one control that fails it.

**Output.** Edit the note (D-4's WX rows, section 7's and section 9's W-6 text, Q-3 closed) and, only if its assertion
text is no longer true, `WHEEL-X17` in `release/lines/0.7.json` (id, script and command unchanged). State what was wrong
and why this is not a relaxation. Commit both by name, prefix `REL070`. Report at most 120 words.
