# LINE07-W3-WO3b-1: W3-WO3b step 1, `std.component_separator` and the heaters' T mode (ADR 0065 Am. 9 row 5)

Build lane, `opus-engineer`. A fresh engineer continues W3-WO3b at step 1. **Read
`docs/briefs/LINE07-W3-WO3b.md` whole: it is binding** (rules, environment, constraints, acceptance, report), except
that steps 0 and 0b are done. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`.
Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head **d5a58172**. No push.
**Never use `git stash`.** Budget about 150k context: at 130k commit what is complete, write where you stopped
(which of row 5's items) under `## W3-WO3b` in `docs/W3_DECISIONS.md`, end.

**Done (judged PASS by the orchestrator):** step 0 W3-R5-WO (cd573657; policy digest now 21cc1f66, `dimensionless`
nominal 1.0, reproduced), step 0b W3-F1-WO (a4c96cd6; `verify/phase_check.py:1181` witness `tm_min < -TAU_TM`; stream
14 passes at T_ref and at the solver's T). Baseline at a4c96cd6: f5 689/1s/13x, f6+w3 902/2x, x09+x08 160, surface
2555/28s, policy set 648, F0 PASS, `COMPILER_SHA256_PIN` unchanged, codehealth vs 6c910e65 230.30 -> 230.30.

**Start here:** the handoff under `## W3-WO3b` in `docs/W3_DECISIONS.md` (line ~1816 on): W3-WO2b's
`std.conversion_reactor` as the pattern; the commits that list every pin a new std unit moves (`len(std) == 12` ->
13, the builtin sha, the descriptor counts); the equations at `docs/derivations/W3-seider-vcm-registration.md:144-177`;
`split_top` following the probe's `index: carried`.

**Acceptance (judged on this alone):** row 5's items (1) to (7) with each number against its registered value;
Q-R5-2 asserted in a test (a miss is a STOP with the iterate value); Q-S1-2 quoted; the regression, F0, check
scripts, ruff and codehealth lines of LINE07-W3-WO3b.md's acceptance against the baseline above. A moved number,
digest or outcome of an existing case beyond the new unit's registrations is a STOP.

**Report (200-300 words):** head SHA and commits; row 5 items (1) to (7) each with its number; Q-R5-2, Q-S1-2; test
counts; codehealth lines; DECISIONs; what is left.
