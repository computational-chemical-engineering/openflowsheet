# LINE07-W3-WO3b-3: W3-WO3b, the rest of row 5 (Q-R5-2, items (3), (5), (6), coverage, pins, battery)

Build lane, `opus-engineer`. A fresh engineer continues W3-WO3b. **Read `docs/briefs/LINE07-W3-WO3b.md` whole: it is
binding** (rules, environment, constraints, acceptance, report), except that steps 0, 0b, 1b and row 5 items (1),
(2), (4) are done. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`.
Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head **e79f3290**. No push.
**Never use `git stash`.** Budget about 150k context, strictly: commit after each item; at 130k write where you
stopped under `## W3-WO3b` in `docs/W3_DECISIONS.md` and end. Do not re-read the rulings whole; read only what an
item needs.

**Done (judged by the orchestrator, PASS):** step 1b W3-S2-WO (268e1c4a; W3S2.A1 to A7; `COMPILER_SHA256_PIN`
3fceeeca -> 9facce4f; mutations (i), (iii), (iv) caught, (ii) caught at stream 7 only: FINDING W3-S2-F1, design lane,
not yours to fix); item (1) (8e3d3b50: 24 residuals exactly 0.0); item (2) (A2 to A4 VERIFIED). Measured at
268e1c4a: f5 689/1s/13x; f6+w3+f1 identity/legacy 931/2x/10 failed (the 10 std-count pins, expected); x09+x08 160;
surface 2555/28s; F0 PASS; `coverage_matrix --check` FAIL (expected until the coverage step); ruff clean; codehealth
vs 6c910e65 499.20. DECISION W3-WO3b-3 (multi-slot claim at a β edge refused `unsolved`).

**Start here:** "Where WO3b-2 stopped" in `docs/W3_DECISIONS.md` (~line 1962). In this order: Q-R5-2 as an assertion
in `test_2` (a miss is a STOP with the iterate value); item (3) zero flow; item (5) `tests/w3/test_w3_heaters.py`;
item (6) E-F6-9 and E-F6-4's VERIFIED rows; the bases sub-entries; `coverage_matrix.py --write`; the 10 std-count
pins; then the full row 5 battery and F0.

**Acceptance (judged on this alone):** row 5's items (3), (5), (6), (7) each with its number against its registered
value; Q-R5-2 asserted; the 10 std-count failures become passing pins; `coverage_matrix.py --check` clean; the
regression, F0, check scripts, whole-tree `ruff check .` and `ruff format --check .`, and codehealth lines of
LINE07-W3-WO3b.md's acceptance against the numbers above. A moved number, digest or outcome of an existing case
beyond the new unit's registrations is a STOP.

**Report (200-300 words):** head SHA and commits; each item with its number; Q-R5-2; test counts against the numbers
above; codehealth lines; DECISIONs; what is left.
