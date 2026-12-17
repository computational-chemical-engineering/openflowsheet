# LINE07-W3-D4-2: D4 records and review S2 (Sonnet)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 100k context: read narrow (`grep -n`, `sed -n`). At the cap commit what is complete, write where you
stopped in `docs/W3_DECISIONS.md`, end. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head c07d54be (wp/W3-D4-1 merged
under card `ofs-line07-w3-d4-scope`, VERIFIED A 2026-12-12: "Land the enthalpy-flow trial path in W3 (W3-D4-1,
W3-D4-2). W3 exits with HR φ 0.1 and 0.01 VERIFIED and φ 0.001 recorded failed (UNVERIFIED, ill-conditioned under
K04) with the negative control; the K04 regularity question goes to 0.8."). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. Do not push. Do not touch
`.claude/worktrees/x08`.

## Task

Row W3-D4-2 of `docs/derivations/W3-round1-rulings.md` §15.7 (line 939 ff.), plus W3 review S2
(`/home/eajfpeters/Code/OpenFlowsheet/docs/reviews/W3-review.md` lines 38-41). Four parts, one commit each:

1. **S2 test.** In `tests/w3/test_row5_hr.py`, `test_d4_2_phi_0001_is_unverified_by_conditioning_only` (line 714):
   add the assertion that every limitation other than the one `rank_limitation` has kind `near_threshold` (the log
   has five). Mutation: change `near_threshold` to another kind in the assertion's expectation (or inject a fake
   `unsupported_check` limitation in a local copy of the list), show it fails, revert; record the mutation.
2. **W3_DECISIONS records.** Append `## W3-D4-2` at the end of `docs/W3_DECISIONS.md`: card A's outcome (the action
   text above, signed 2026-12-12T17:19Z); the falsifier table of §15.3 (φ, rcond_1, verdict, wall time: φ 0.1
   VERIFIED 27.9 s, 0.01 VERIFIED 29.1 s, 0.001 UNVERIFIED 39.7 s, rcond_1 3.765e-10; rcond_1 at φ 0.1/0.01/0.001
   3.067e-6, 3.670e-8, 3.765e-10 from §15.5); the D4-1 run numbers already in the `## W3-D4-1` section (cite, do not
   copy); the moved xfails (φ 0.01 xfails removed; A16 [0.001] strict xfail re-pointed at §15.5).
3. **Slice Q7 row.** `docs/derivations/LINE07-slice.md` line 337 (Q7): answer it in place, appending to the Default
   cell: "Answered 2026-12-12 (W3 rulings §15.8): EO with the enthalpy-flow trial path suffices for HR φ 0.1 and
   0.01; D-S2 unchanged." Do not edit other rows.
4. **U-2 card text draft.** Create `docs/derivations/W3-U2-card-text.md` with a header saying it collects the text for
   ADR 0065's U-2 W3 amendment card (one card, filed after the next design round), and a section "K03 §5.4" holding
   §15.8's sentence verbatim ("A problem may supply a trial map; ... (W3 rulings §15.4)."), and a section "§14.3 ADR
   0025 D3 sentence" holding the sentence from rulings §14.3 (lines 715-752; quote it verbatim), and a section
   "Open for the design round" listing: D3-Q2/Q3 defaults, the cycle-start ADR 0065 amendment, W3 review S1 and
   finding W3-RV-1-F1 (one line each, pointer only).

## Acceptance (the orchestrator judges on these alone)

(1) `tests/w3/test_row5_hr.py` 0 failed, its counts reported; the mutation fails and is recorded. (2) Every number in
parts 2-4 matches the rulings §15.3-§15.8 text (the orchestrator greps them). (3) ruff check and format clean on the
test file. (4) `python scripts/msg_catalogue.py check` PASS only if you touched a message (you should not). No code
change outside the test file. Commits prefix `W3-D4-2:`, named paths, trailers
`Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.

## Out of scope

S1, W3-RV-1-F1 (design round), the 31 mypy errors, F0 and suite runs (the orchestrator ran them on c07d54be).

## Report (200-300 words)

Items (1)-(4) PASS/MISS with numbers; commits; anything in §15 you could not match.
