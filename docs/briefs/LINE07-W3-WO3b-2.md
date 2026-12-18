# LINE07-W3-WO3b-2: W3-WO3b step 1b (W3-S2-WO, the claimed opening at a β edge) and the rest of row 5

Build lane, `opus-engineer`. A fresh engineer continues W3-WO3b. **Read `docs/briefs/LINE07-W3-WO3b.md` whole: it is
binding** (rules, environment, constraints, acceptance, report), except that steps 0, 0b and row 5 item (4) are done.
**Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`. Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head **10ffca69**. No push. **Never use
`git stash`.** Budget about 150k context: at 130k commit what is complete, write where you stopped (which step and
which of row 5's items) under `## W3-WO3b` in `docs/W3_DECISIONS.md`, end.

**Done (judged by the orchestrator):** steps 0, 0b PASS (baseline below); W3-WO3b-1 partial (fc8f01ff..2f248180: the
unit, its registration, the route start DECISION W3-WO3b-1, item (4) passing; Q-R5-2 and Q-S1-2 measured); STOP
W3-WO3b-S1 ruled by W3-S2 (10ffca69, W3 rulings §20, DECISION W3-S2-1..-4). Baseline at a4c96cd6: f5 689/1s/13x,
f6+w3 902/2x, x09+x08 160, surface 2555/28s, policy set 648, F0 PASS, codehealth vs 6c910e65 230.30.

**Order.**
1. **Step 1b = W3-S2-WO** (`docs/derivations/W3-round1-rulings.md` §20.2, §20.3, §20.7 table and W3S2.A1 to A7, the
   four mutations): `phase/flash.py` `claimed_flash` only, plus the tests §20.7 names. One isolated commit.
   `COMPILER_SHA256_PIN` re-pinned with old -> new in the commit message; any other pin, digest or corpus (id, result)
   move is a STOP, never a re-pin. Mutations run and reported in the log, not committed. The specifier's probes are in
   `/home/eajfpeters/.cache/line07/w3s2/` (diagnostic monkeypatch; reuse its numbers, not its code shape).
2. Row 5 items (2), (3) VERIFIED and E-F6-4's `built`/VERIFIED rows (were blocked by S1; W3S2.A2 to A4 are their tests).
3. The rest, from "Where WO3b-1 stopped" in `docs/W3_DECISIONS.md` (~line 1915): item (1), item (5), item (6) E-F6-9,
   the bases sub-entries, `coverage_matrix.py --write` (VERIFIED rows now included), the 10 std-count pins, Q-R5-2 as
   an assertion (the `q.py` hook described there), then the full row 5 battery and F0.

**Acceptance (judged on this alone):** W3S2.A1 to A7 with each number quoted against §20's; the four mutations caught;
row 5's items (1) to (7) with each number against its registered value; Q-R5-2 asserted in a test (a miss is a STOP
with the iterate value); the regression, F0, check scripts, whole-tree `ruff check .` and `ruff format --check .`, and
codehealth lines of LINE07-W3-WO3b.md's acceptance against the baseline above. The known `len(std) == 12` failure
becomes a passing 13 pin. A moved number, digest or outcome of an existing case beyond the new unit's registrations
and `COMPILER_SHA256_PIN` is a STOP.

**Report (200-300 words):** head SHA and commits; W3S2.A1 to A7 and the mutations; row 5 items (1) to (7) each with
its number; Q-R5-2; test counts against the baseline; codehealth lines; DECISIONs; what is left.
