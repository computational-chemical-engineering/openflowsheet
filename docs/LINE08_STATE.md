# LINE08 state: the 0.8 line (dynamics: F7, TX, X13, X07b, and the items moved from 0.7)

Rewritten in place, about one screen. History: `docs/LINE08_DECISIONS.md` (append-only). Rules: `docs/LINE08_RULES.md`.
Procedure: `.claude/skills/line08/SKILL.md`. Work list: `docs/LINE08_WORKORDERS.yaml`. Host SMM-TR09, session OpenFlowsheet-TR09.

## Objective

0.8.0 released with the roadmap's "### 0.8" scope. Line acceptance: ADR 0066 Accepted; a flash drum with a phase-change event
and a PI level loop; a co-simulated unit; a Gibbs reactor; the integrator agrees with IDAS on the registered set.

## Position (2026-12-26; clock `date -u`)

`WO-LEDGER 0.8: wo 101 (merged 5, judged-pass 54, running 6, briefed 1, open 23, moved 0, dropped 0, judged-miss 12); exits 14 (met 5, partly 2, open 7, moved 0); line items 6 (met 1, open 5); problems 0`

- **0.7.0 is released** (12-24: PyPI and GitHub, run 51584300823 `success`; LINE07_DECISIONS, last entry).
- Register: the trial from R-1162, F7-WO5b from R-1170, D08-X13-A32 from R-1175; the trial also R-1180 to R-1189; F7-WO6a R-1190 to R-1199; REL071 R-1200 to R-1209; F7-WO6c R-1210 to R-1219; F7-WO6b R-1220 to R-1229; D08-X13-R5 R-1230 to R-1239; X13-WO7 and WO8 R-1240 to R-1249; D08-X13-R6 R-1250 to R-1254; X13-WO9 R-1255 to R-1259; D08-F7-R3 R-1260 to R-1269; F7-WO6d R-1270 to R-1279; F7-WO7a R-1280 to R-1284; F7-WO6e R-1285 to R-1289; X13-WO11 R-1290 to R-1294; D08-T07-GC19 R-1295, R-1296; D08-TX R-1297 to R-1309; F7-WO7b R-1310 to R-1316; F7-WO8 R-1319 to R-1326; TX-WO3 R-1327 to R-1330; TX-WO2c R-1331 to R-1335; D08-X13-R7 R-1336 to R-1338; next free R-1339 (R-1144 to R-1148 on wp/X13, R-1149 on wp/F7). Base for new branches: `main`. `wp/REL070-after` (91c450c4e, judged PASS: 0.8.0.dev0, catalogue freeze)
  lands on main together with the first 0.8 package, one CI run for both; a new package branch merges it in first.
- Worktrees: d08f7c (wp/D08-F7-CHECK, the records), x13 (wp/X13), f7 (wp/F7), f7reva (wp/F7-REVA, merged into wp/X13), tx (wp/TX), x07b (wp/X07b), d08tx (wp/D08-TX2, merged into wp/TX), d08t07 (wp/D08-T07, merged into wp/X13), rel071 (wp/REL071), rc-c-071 (detached, may go), d08f7r, d08x13, scaleb (wp/SCALE-B), k0, k1p, codex-review-20261212.

## Next action

**Limits (hub, 12-24):** to Thu 12-31 13:00 CET at most 2 agents (3 for a short review round; **4 allowed from 12-25 21:34 until hub says otherwise; 6 cores, 8 overnight if quiet**, only where the work splits), about half of the weekly budget, all sessions
together about 14 % per day; about 7 cores for this line.

1. **Position and running work (12-26 03:2xZ; the newest state, log and ledger are in worktree d08f7c):**
   **Agents:** D08-TX-CHECK5 (`derivation-checker`, d08tx read-only: the two new rules of D08-TX-R4, which reported at 04ace25d6 and is judged after it), F7-WO8 (Opus, f7), TX-WO3 reported (wp/TX-WO3 72b0be9b9; closing check `~/.cache/line07/txwo3_gate.sh`, `txwo3-gate.log`, `txwo3-prepush.log`: judge it, then merge into wp/TX), X07B-2 (Opus, x07b); briefs `docs/briefs/LINE08-<WO>.md`. D08-TX-R3 PASS, merged into wp/TX (31f4451ae).
   Next: R4 judged, merged into wp/TX, then **TX-WO2c** (brief ready, to be matched to R4, worktree tx) and the user's card on ADR 0083 Proposed Amendment 1 with the scale of E (ruling 2); then TX-WO5. After F7-WO8: F7-FIX-B (note section 7 end and section 9; no brief yet), F7-WO9, F7's review. X07B-3 after X07B-2.
   Running shells: 2586607 watcher of the PyPI run (a); a watcher of X13's CI run 51882856708 (`codehealth` red there is informational).
   (a) **0.7.1:** cards `ofs-08-071-release` A and `ofs-08-070-notice` A VERIFIED (valid to 01-01 22:05 local). Row `V14 (b)` in (wp/REL071 02ae36ff4). REL071-H PASS. CI green; **tag v0.7.1 pushed on f6c4e32d9, release run 51872864060 dispatched 00:45Z** (https://github.com/computational-chemical-engineering/openflowsheet/actions/runs/51872864060). It waits at `pypi` since 00:47Z, hub told. Watcher: `~/.cache/line07/rel071pypi.sh completed`. After publication the warning on v0.7.0's page, `executed` on both cards, merge wp/REL071 into main (0.8.0.dev0 stays; about 11 conflicts), `tests/f6/test_line08_kind.py` and F0 there, push main.
   (b) **X13:** built and reviewed, WO11 PASS (wp/X13 24447c857). X13-CLOSE and X13-CLOSE2 PASS (wp/X13 9d52bdc7f; ADR amendments Accepted, card executed). **Pushed at bc5be8dc1; CI run 51882856708: ubuntu and macOS red on A36, A50 and its control (rounding decides registered numbers, DECISIONS LINE08-X13-PLATFORM); watcher `~/.cache/line07/x13ci_legs.sh`, all tests/x13 on Nehalem in `~/.cache/line07/x13ci.*/neh`. D08-X13-R7 (`specifier`, x13) runs; then push again.** Green: merge into main, F0, push main; then wp/F7 takes main in. `x13rest` PASS at c9e262625, before WO11 (11924 passed); CI judges the head. X13-WO2c is with SCALE-C now. W3-VCKEY after the merge. The review's and CI's figures of the trial X13-UNITS go to hub.
   (c) **F7:** WO1 to WO6d PASS. F7-WO6e PASS (wp/F7 c7d600cc3); F7-WO7a2 PASS with three repairs of the orchestrator (wp/F7 3250c8f0e). F7-WO7b PASS (wp/F7 9adbb5dcc; `submit_run.md` needs the design review and then the user's card before wp/F7 can be green). F7-FIX-A PASS (wp/F7 e8ef3e1a9). WO8 runs, then F7-FIX-B, WO9. Register: R-1317, R-1318 used. ADR 0066 Amendment 2 is Proposed (one card, after review).
   (d) **TX:** design PASS (`docs/design/TX-design.md`, ADR 0083); the ledger rule is now two values per holdup (D08-TX-R2 PASS, 744880737). TX-REVIEW and TX-FIX PASS (7e3b69fe5). Card `ofs-08-tx-integrator` A executed: ADR 0083 Accepted (wp/D08-TX2 a6e86c1e5; merged into wp/TX). TX-WO1a, WO1b, WO2 PASS (wp/TX 56ca0a3c1; G1 and G2 met). TX-WO2b a MISS (wp/TX 0a0444f50): the cubic drum ends where the liquid appears; to D08-TX-R3, then a repair order, then the wide run of WO2 and WO2b; WO5 waits. Next TX-WO3 (own worktree). D08-TX-R3 also holds the four points for WO6; F7-WO8's brief must name `s`, `slope_length`, `t_r`.
   (e) **X07B:** specification PASS (wp/X07b 71d242a8b, `docs/design/X07b-environments.md`); X07B-1 PASS (wp/X07b dfc868260); next X07B-2 (no brief yet); card `ofs-08-x07b-platforms` is on the Desk (blocks only Windows). ADR 0032 Amendment 2 is Proposed; its card after the package's reviewer.
2. ADR 0066 is Accepted and applied; wp/D08-F7-CHECK (records) goes to main with wp/X13, which holds it to 2429ea666; merge the rest in before the push.
3. **ADR 0082 is Accepted** and applied (wp/X13, wp/F7 merged in at e45cadfd4). X13-WO3a: a miss on X13-Q8 (wp/X13 33762be15); D08-X13-R4 PASS and merged into wp/X13. X13-WO3c PASS (d1dba215c; closes finding N1). X13-WO3b: a miss, closed by WO3d (PASS) and WO3e (PASS); then the outcome brief of WO4 to WO6 (item 6), WO2c; X13-WO1 (Sonnet) can start any time, no brief yet.
4. F7-WO1, WO2a, WO4, WO2b, WO3 pass (wp/F7 e5aa1bc53). D08-F7-ABSENT PASS (`docs/derivations/F7-absent.md`); checked (CHECK3 PASS, two sentences corrected); F7-WO2c PASS (d35d9593a), F7-WO5 PASS (6b3e6409f), then F7-WO5b, F7-WO6a (WO5: calls `check_structure` and `check_steady_start`; scales of attribute holdups, F7-WO2b-2 to -4; iota floor), WO6a (starts at `held_start`; rules 2, 4, 6 of F7-absent section 3, Q-AB-3, Q-AB-4, FINDING LINE08-TRACE-FLASH).
5. **wp/INFRA-1 and wp/INFRA-1b are merged into main** (3ce6594f2, e5e240695; F0 PASS; pushed 12-25). Watch main's run. `scripts/prepush.py --base origin/main` runs before every push, in a clean worktree at the commit (in the root checkout the extracted W27 archive fails `test_m07a_a50`).
   One check stays red at `main`: T07, repaired on wp/D08-T07, lands with X13.
6. Cards `ofs-08-workflow-limit` A (applied) and `ofs-08-workflow-briefs` A: **X13-WO4, WO5, WO6 as one outcome brief after X13-WO3b**, signature valid to 12-31 23:22Z, `executed` at the start. Cards to prepare: ADR 0079 (compiled kernels, SCALE-C), what of the moved items stays in 0.8.

## Gates (pass criteria fixed before the run; a miss is recorded as a miss)

| Gate | Pass criterion |
| --- | --- |
| D (design) | F7: done; X13-R3: done, S1 to S4 with 0 failures; ADR 0066 Accepted 12-24; X13: ADR 0082 Accepted 12-24 |
| INFRA-1 | full generator check under 30 min with the coverage of the old sweep; it finds F6GAP cand-1's known defect and passes on its fix |
| F7 | E-F7-1 to -14 met, or moved to X26 as Amendment 1 says; the numbers in F7-refresh section 4; F0 PASS |
| X13 | X13.A1 to A30 at their registered tolerances; F0 PASS |
| TX | TX-registration section 8; IDAS agreement on the registered set |
| CH08 | repository health above 9.0 at the release (v0.6.0 9.04, 0.7 about 8.8); no file worse without a logged reason |
| Per package | reviewer with no open must-fix; ADR card; CI green on four legs at the head; F0 on main |
| REL080 | the release procedure; step 18 YES; PyPI approved by the user |

## Open decisions (defaults stand until the user says otherwise)

- Order: INFRA-1, F7 and X13 side by side in two slots, TX after F7-WO5, X07b when a specification exists. Default: as the ledger's `order`.
- Outcome briefs: one trial on X13-WO4 to WO6 (signed); per-work-order briefs elsewhere.
- The 0.7 state file's "Open decisions" on 0.8 infrastructure and code health are the source for INFRA-1 and CH08.
