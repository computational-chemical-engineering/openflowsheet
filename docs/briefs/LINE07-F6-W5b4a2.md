# LINE07-F6-W5b4a2 (W2): the rest of W5b-4a: flash T specification, mutation, FLS-1, subcooled and dormant drums, E-F6-9

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context**: at the cap commit what is complete, write in `docs/F6_DECISIONS.md` where you stopped,
end. Items are ordered by priority; drop from the end, never from the acceptance runs. No push. Report 200 to 300
words. Read narrowly (`grep -n`, `sed -n`); read by function. Do not read whole test files; read the one you copy.

W5b-4a (brief `docs/briefs/LINE07-F6-W5b4a.md`, read it: its scope, edit list, binding lines and C-numbers hold
here) stopped at the cap after `std.flash` and C1's solve. **Read first** the handoff `docs/F6_DECISIONS.md`
`## F6-W5b4a` (DECISIONs F6-W5b4a-1..5 and its "Not done" list (a)-(e), which is your task list). Do not revisit
-1..-5: they stand for the F6 reviewer (orchestrator). **Do not edit `verify/`.** Certificate gaps from the routed
rows (CERT-2) or from F6-W5b2b-F4 stay strict xfails naming them and the failing check ids, as C1's
`test_f6s_a6_pure_b_drum_certifies`.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head 4bbfca63). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. No other agent runs. At
4bbfca63 the orchestrator measured: F0 PASS (9/9); `test_fb04_verified`, `test_f8_v2_route`, `test_routed_compiled`,
`test_route_c3`, `test_t08_w2_surface_digest` 62 passed; `tests/f6/test_std_flash.py` 3 passed, 1 xfailed.
`compiler_sha256` 66c96a43, `registry_sha256` d5636f2a.

## Task (one commit each, `F6-W5b4a2: ...`), the handoff's (a)-(e)

1. (a) The T specification on the drum: `compile._derived` puts the X-form row on the drum point's inputs for a
   routed outlet's T (sheet §3 C3; C5 swaps it for ĥ_D's label at dormancy). Hand-assembled where the route refuses
   `{derived}` (F6-W5b2b-F2). Then C1's refusal and C2's T half. A `units_v2/` change registers the
   `compiler_sha256` move in the same commit and keeps every existing unit's compile bitwise (say how you showed it).
2. (b) The slot-ordinal mutation (C1).
3. (c) C2 duty half, C3, C4.
4. (d) `SHEET_4_10` flash row, E-F6-9 (C5). The row is the flash with one inlet (DECISION F6-W5b4a-1): say so in the
   generator's comment, not in the sheet.
5. (e) C7's FB-04 bitwise check (x, residual, Jacobian data/indices/indptr vs 2588d76a) and the battery (C8).

## Acceptance

W5b-4a's C1 to C8 as written there, with C1's solve already PASS (do not redo it; the refusal and mutation are
yours). C8's battery: `~/.cache/line07/x08-w5b4a2.sh` (copy `~/.cache/line07/x08-w5b3.sh`, GATE tag `f6-w5b4a2`,
diff base 2588d76a) through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-w5b4a2 <cmd>`,
in the background; wait for its notice; report the GATE line, the pytest counts and the slice SUMMARY. Start the
battery with at least 40k context left; it takes about an hour.

## Report (200 to 300 words)

Commits; C1 (refusal, mutation) to C7 with the numbers and each case's route-or-hand and grade; C8's GATE line and
counts; DECISIONs and findings; tokens used. Next (not yours): F6-W5b4b (CERT-2 CR-1..CR-8, which must also certify
`fls_h_<port>` per opening as DECISION F6-W5b4a-2 builds it; E-F6-10 (e)).
