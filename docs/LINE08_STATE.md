# LINE08 state: the 0.8 line (dynamics: F7, TX, X13, X07b, and the items moved from 0.7)

Rewritten in place, about one screen. History: `docs/LINE08_DECISIONS.md` (append-only). Rules: `docs/LINE08_RULES.md`.
Procedure: `.claude/skills/line08/SKILL.md`. Work list: `docs/LINE08_WORKORDERS.yaml`. Host SMM-TR09, session OpenFlowsheet-TR09.

## Objective

0.8.0 released with the roadmap's "### 0.8" scope. Line acceptance: ADR 0066 Accepted; a flash drum with a phase-change event
and a PI level loop; a co-simulated unit; a Gibbs reactor; the integrator agrees with IDAS on the registered set.

## Position (2026-12-26; clock `date -u`)

`WO-LEDGER 0.8: wo 118 (merged 9, judged-pass 67, running 2, briefed 0, open 26, moved 0, dropped 0, judged-miss 14); exits 14 (met 10, partly 3, open 1, moved 0); line items 6 (met 1, open 5); problems 0`

- **0.7.0 is released** (12-24: PyPI and GitHub, run 51584300823 `success`; LINE07_DECISIONS, last entry).
- Register: the trial from R-1162, F7-WO5b from R-1170, D08-X13-A32 from R-1175; the trial also R-1180 to R-1189; F7-WO6a R-1190 to R-1199; REL071 R-1200 to R-1209; F7-WO6c R-1210 to R-1219; F7-WO6b R-1220 to R-1229; D08-X13-R5 R-1230 to R-1239; X13-WO7 and WO8 R-1240 to R-1249; D08-X13-R6 R-1250 to R-1254; X13-WO9 R-1255 to R-1259; D08-F7-R3 R-1260 to R-1269; F7-WO6d R-1270 to R-1279; F7-WO7a R-1280 to R-1284; F7-WO6e R-1285 to R-1289; X13-WO11 R-1290 to R-1294; D08-T07-GC19 R-1295, R-1296; D08-TX R-1297 to R-1309; F7-WO7b R-1310 to R-1316; F7-WO8 R-1319 to R-1326; TX-WO3 R-1327 to R-1330; TX-WO2c R-1331 to R-1335; D08-X13-R7 R-1336 to R-1338; F7-FIX-B R-1339 to R-1341; X13-WO12 R-1342; X07B card R-1343; X07B-D2 R-1344, R-1345; D08-X13-R8 R-1346; F7-WO9 R-1347, R-1348; X07B-3a R-1349, R-1350; F7-FIX-C R-1351, R-1352; F7-FIX-D R-1353, R-1354; next free R-1355 (R-1144 to R-1148 on wp/X13, R-1149 on wp/F7). Base for new branches: `main`. `wp/REL070-after` (91c450c4e, judged PASS: 0.8.0.dev0, catalogue freeze)
  lands on main together with the first 0.8 package, one CI run for both; a new package branch merges it in first.
- Worktrees: d08f7c (wp/D08-F7-CHECK, the records), x13 (wp/X13), x13mrg (detached, the merge for the push), f7 (wp/F7), f7reva (wp/F7-REVA, merged into wp/X13), tx (wp/TX), x07b (wp/X07b), d08tx (wp/D08-TX2, merged into wp/TX), d08t07 (wp/D08-T07, merged into wp/X13), d08f7r, d08x13, scaleb (wp/SCALE-B), k0, k1p, codex-review-20261212.

## Next action

**Limits (hub, 12-24):** to Thu 12-31 13:00 CET at most 2 agents (3 for a short review round; **4 allowed from 12-25 21:34 until hub says otherwise; 6 cores, 8 overnight if quiet**, only where the work splits), about half of the weekly budget, all sessions
together about 14 % per day; about 7 cores for this line.

1. **Position (2026-12-26 11:58Z, at the self-reset; the newest state, log and ledger are in worktree d08f7c, not on main).**
   **Work orders (`docs/briefs/LINE08-<WO>.md`), each in its own worktree:** (i) D08-X13-R8 PASS (wp/X13 8155fdfc1); **X13's push, step by step.** Built: wp/X13 5a30a455d (X13-WO14: A48 and J2's control); the merge of the records and main with 0.7.1 is 55929000a, detached in worktree x13mrg (six conflicts, unions).
   1. Rehearsal of the two tests, 42 runs, PID 3419038, `~/.cache/line07/x13reh.out`: every line must end `rc 0` (a red one: `x13reh/<seed>-<kernel>.log`, repair before the push).
   2. Gate of 55929000a, PID 3423232, `~/.cache/line07/x13mrg-gate.out` (ends `GATEEND`): the wide run (`x13mrg.log`) and `prepush --base origin/main` (`x13mrg-prepush.log`). A red `wo_ledger` step for the merge itself: a `non_wo_merges` entry for 55929000.
   3. Both green: in worktree x13 `git merge --ff-only 55929000a`; push wp/X13 (form in LINE07_RULES.md:103); watch the CI run in the background, every 300 s; remove x13mrg. CI green on the four legs: merge into main, F0 on main, push main, wp/F7 takes main in. The push of main also repairs its ledger test (red at bbd026115, known).
   4. main's CI run 51931397622 at bbd026115: watcher PID 3268708, expected red only at `test_live_ledger_passes[0.8]` (and T07).
   (ii) F7-REVIEW-C PASS (wp/F7 903d8c226); (iii) X07B-3a PASS (wp/X07b 448e7a326); next there X07B-3b (Opus, no brief). (iv) TX-WO2f MISS on (c): TX-WO2d builds S_g with the kept iteration (no brief). F7-REVIEW-B PASS. **Running since 2026-12-26 11:52Z: F7-FIX-C (f7fixc, wp/F7-FIXC), F7-FIX-D is judged PASS (wp/F7 = 8bdc028c4, both its cards executed), X07B-7 (x07bwin, wp/X07b-WIN).** X07B-7 has reported and is green on Linux (wp/X07b-WIN c17178dfa, pushed): its Windows run 1 of 3 is 51950670749 (watched; record in `~/.cache/line07/x07b7-win1/`); judge K1 to K5 on it, then one line to hub. After F7-FIX-C: merge into wp/F7 (8bdc028c4), re-take the manifest, wide run, F0. X13's rehearsal, wide run and F0 are green; prepush is left. Card `ofs-08-f7-amendment-2` A VERIFIED (valid to 01-02 11:42 local; `executed` when F7-FIX-D has written Amendment 2); card `ofs-08-submit-run-text` A VERIFIED too (valid to 01-02 11:43 local; `executed` when F7-FIX-D has written the human entry) (`docs/briefs/LINE08-F7-CARDS.md`). F7-WO9 PASS (wp/F7 f89093197); its order was: close-out by F7-refresh; E-F7-5 (a), (c) and E-F7-6 to X26; `tests/f7/test_held_bases.py` must import alone (`tests/f6` on its path). After it the orchestrator's wide run, F0 and prepush at that head; then F7's closing review (`reviewer`), whose brief holds the two points of DECISION LINE08-F7-REVIEW-Q.
   Plan orders at 80k to 110k: seven of the last orders went over their hard stop.
   (a) **0.7.1 is published** (PyPI and GitHub, 2026-12-26 09:23Z, run 51872864060 `success`). The warning is on v0.7.0's page, card `ofs-08-070-notice` executed. wp/REL071 merged into main (73af83bb4); pushed at bbd026115, CI run 51931397622 (a watcher runs; probably red at `test_live_ledger_passes`, repaired on local main by later documents-only commits, whose push the permission check refused: they go with the next push of main; red only at `t07_reference`'s test is known); card `ofs-08-071-release` executed. 0.7.1 is closed.
   (b) **X13:** built and reviewed, WO11 PASS (wp/X13 24447c857). X13-CLOSE and X13-CLOSE2 PASS (wp/X13 9d52bdc7f; ADR amendments Accepted, card executed). **Pushed at bc5be8dc1; CI run 51882856708: all legs red: A36, A50 and its control, KC2 at 1e7 m3 (rounding decides registered numbers, DECISIONS LINE08-X13-PLATFORM); on Windows also two recycle cases that must converge end `STAGNATION`; logs `~/.cache/line07/ci/x13-*.log`. D08-X13-R7 PASS (wp/X13 7a745f5cb); X13-WO12 PASS (wp/X13 037a9d7df: the stagnation is repaired; `scripts/platform_rehearsal.py`); D08-X13-R8 next, then prepush `--base origin/main` in a clean worktree and push again.** Green: merge into main, F0, push main; then wp/F7 takes main in. `x13rest` PASS at c9e262625, before WO11 (11924 passed); CI judges the head. X13-WO2c is with SCALE-C now. W3-VCKEY after the merge. The review's and CI's figures of the trial X13-UNITS go to hub.
   (c) **F7:** WO1 to WO6d PASS. F7-WO6e PASS (wp/F7 c7d600cc3); F7-WO7a2 PASS with three repairs of the orchestrator (wp/F7 3250c8f0e). F7-WO7b PASS (wp/F7 9adbb5dcc; `submit_run.md` needs the design review and then the user's card before wp/F7 can be green). F7-FIX-A PASS (wp/F7 e8ef3e1a9). WO8 and F7-FIX-B PASS, next WO9. Register: R-1317, R-1318 used. ADR 0066 Amendment 2 is Proposed (one card, after review).
   (d) **TX:** design PASS (`docs/design/TX-design.md`, ADR 0083); the ledger rule is now two values per holdup (D08-TX-R2 PASS, 744880737). TX-REVIEW and TX-FIX PASS (7e3b69fe5). Card `ofs-08-tx-integrator` A executed: ADR 0083 Accepted (wp/D08-TX2 a6e86c1e5; merged into wp/TX). TX-WO1a, WO1b, WO2 PASS (wp/TX 56ca0a3c1; G1 and G2 met). TX-WO2b a MISS (wp/TX 0a0444f50): the cubic drum ends where the liquid appears; to D08-TX-R3, repaired by TX-WO2c (PASS, E_S 6.5 of 100). D08-TX-R5 PASS and merged. Next: TX-WO2e judged (its rule a miss); **TX-WO2f** decides whether S_g is built; then the user's card for Amendment 1 with ruling 2 of R3 (scale of E), TX-WO2d (band, if needed; with the bubble's collapse 2.5 ms late at 1e-6), TX-WO4 after wp/F7. For WO6: `StartSettings`' numbers into the policy, the certificate's closure limit, and D08-TX-R3's four points; F7-WO8's brief must name `s`, `slope_length`, `t_r`.
   (e) **X07B:** specification PASS (wp/X07b 71d242a8b, `docs/design/X07b-environments.md`); X07B-1 PASS (wp/X07b dfc868260); X07B-2 PASS (wp/X07b d69815e30), next X07B-3; card `ofs-08-x07b-platforms` signed, choice C: runtime accepted and recorded (R-1343); X07B-D2 PASS (4fea93fd3), card executed; card `ofs-08-c1-windows` A VERIFIED (valid to 01-02 10:58 local): **X07B-7** (brief ready; new worktree x07bwin, branch wp/X07b-WIN), at most three Windows runs, one line to hub when K1 to K5 have an answer, `executed` when the package is done or stopped; 0.8.0 does not wait for it. ADR 0032 Amendment 2 is Proposed; its card after the package's reviewer.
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
