# LINE08 state: the 0.8 line (dynamics: F7, TX, X13, X07b, and the items moved from 0.7)

Rewritten in place, about one screen. History: `docs/LINE08_DECISIONS.md` (append-only). Rules: `docs/LINE08_RULES.md`.
Procedure: `.claude/skills/line08/SKILL.md`. Work list: `docs/LINE08_WORKORDERS.yaml`. Host SMM-TR09, session OpenFlowsheet-TR09.

## Objective

0.8.0 released with the roadmap's "### 0.8" scope. Line acceptance: ADR 0066 Accepted; a flash drum with a phase-change event
and a PI level loop; a co-simulated unit; a Gibbs reactor; the integrator agrees with IDAS on the registered set.

## Position (2026-12-26; clock `date -u`)

`WO-LEDGER 0.8: wo 156 (merged 60, judged-pass 57, running 4, briefed 0, open 17, moved 0, dropped 0, judged-miss 18); exits 14 (met 10, partly 3, open 0, moved 1); line items 6 (met 2, open 4); problems 0`

- **0.7.0 is released** (12-24: PyPI and GitHub, run 51584300823 `success`; LINE07_DECISIONS, last entry).
- Register: the trial from R-1162, F7-WO5b from R-1170, D08-X13-A32 from R-1175; the trial also R-1180 to R-1189; F7-WO6a R-1190 to R-1199; REL071 R-1200 to R-1209; F7-WO6c R-1210 to R-1219; F7-WO6b R-1220 to R-1229; D08-X13-R5 R-1230 to R-1239; X13-WO7 and WO8 R-1240 to R-1249; D08-X13-R6 R-1250 to R-1254; X13-WO9 R-1255 to R-1259; D08-F7-R3 R-1260 to R-1269; F7-WO6d R-1270 to R-1279; F7-WO7a R-1280 to R-1284; F7-WO6e R-1285 to R-1289; X13-WO11 R-1290 to R-1294; D08-T07-GC19 R-1295, R-1296; D08-TX R-1297 to R-1309; F7-WO7b R-1310 to R-1316; F7-WO8 R-1319 to R-1326; TX-WO3 R-1327 to R-1330; TX-WO2c R-1331 to R-1335; D08-X13-R7 R-1336 to R-1338; F7-FIX-B R-1339 to R-1341; X13-WO12 R-1342; X07B card R-1343; X07B-D2 R-1344, R-1345; D08-X13-R8 R-1346; F7-WO9 R-1347, R-1348; X07B-3a R-1349, R-1350; F7-FIX-C R-1351, R-1352; F7-FIX-D R-1353, R-1354; F7-R4 R-1355, R-1356; X07B-11 R-1357, R-1358; X07B-3b R-1359, R-1360; TX-WO2d R-1361, R-1362; F7-FIX-E R-1363, R-1364; X07B-4a R-1365, R-1366; D08-TX-R6 R-1367, R-1368; X07B-4 R-1369, R-1370; X07B-8 R-1371, R-1372; F7-MRG R-1373, R-1374; X07B-R1 R-1375, R-1376; X07B-12 R-1377, R-1378; TX Amendment 1 R-1379; X07B-13 R-1380, R-1381; X07B-R2 R-1382; TX-MRG R-1383, R-1384; X07B-14 R-1385, R-1386; X07B-5 R-1387, R-1388; TX-WO4 R-1389, R-1390; F7-FIX-F R-1391, R-1392; X07B-R3 R-1393, R-1394; X07B-15 R-1395, R-1396; TX-WO5 R-1397, R-1398; TX-FIX-A R-1399, R-1400; X07B-6 R-1401, R-1402; next free R-1403 (R-1144 to R-1148 on wp/X13, R-1149 on wp/F7). Base for new branches: `main`. `wp/REL070-after` (91c450c4e, judged PASS: 0.8.0.dev0, catalogue freeze)
  lands on main together with the first 0.8 package, one CI run for both; a new package branch merges it in first.
- Worktrees: d08f7c (wp/D08-F7-CHECK, the records), txwo4 (wp/TX-WO6A), tx (wp/TX-WO6), x07b (wp/X07b), x07bwin (wp/X07b-WIN), d08tx, scaleb (wp/SCALE-B), txwo8 (wp/TX-WO8a), k0, k1p, codex-review-20261212. Removed 12-27, merged: x13, f7, f7reva, d08t07, d08x13, d08f7r.

## Next action

**Limits (hub, 12-24):** to Thu 12-31 13:00 CET at most 2 agents (3 for a short review round; **4 allowed from 12-25 21:34 until hub says otherwise; 6 cores, 8 overnight if quiet**, only where the work splits), about half of the weekly budget, all sessions
together about 14 % per day; about 7 cores for this line.

1. **Position (2026-12-27 13:55Z).** The newest state, log and ledger are in worktree d08f7c (wp/D08-F7-CHECK), not on main. Running: **TX-WO6B** (`opus-engineer`, txwo4, wp/TX-WO6B from 5cf7b2c4e); **TX-WO12** (`opus-engineer`, txwo8, wp/TX-WO12 from TX-WO8a 6dfa48429, which is PASS); **TX-WO10** (`opus-engineer`, tx, wp/TX-WO10 from 5fe153ae6); **SCALE-B's package run 52163123606 at 0f11b23c0** (`~/.cache/line07/scaleb-ci/now`): on green, after X07b, judge SCALE-B, merge, one line to hub; D08-TX-CHECK7 PASS; card `ofs-08-resumed-run` signed A, VERIFIED, executed (cee00b195 on wp/D08-TX9: TX-WO11 starts from it; it also adds the program version to the result, ORCH-VER-1). TX-PROF PASS (`docs/reviews/LINE08-TX-PROF.md`). TX-WO7 MISS (three items, each with its follow-up; the function works). TX-WO6, TX-WO6A, D08-TX-R8, SCALE-B-REVIEW PASS. D08-TX-R9 PASS. After TX-WO6B: TX-WO11, then TX-WO6C, TX-WO8b;  **X07b's second package run 52143521240 at 0b00b998c** (`~/.cache/line07/x07b-ci/now2`; the first was red on one macOS test only): on green the merge; ninth environments run 52104444060 at 0f817d499 GREEN, manifest cd26d8c4d; X07B-MRG and X07B-16 PASS. The hook needs `.venv/bin` of the root checkout first on PATH.
   No card waits for the user. After 0.8, as a card: re-check of old results and resume across versions (LINE08_DECISIONS, ORCH-VER-1). `ofs-08-scenario-request` is signed A, VERIFIED, valid to 01-03 15:56Z: Amendment 3 of ADR 0066 Accepted on wp/D08-TX8; the text of `submit_run.md` (SHA-256 0649311f) goes in at TX-WO9, then `executed` (ifVersion 2); after 01-03, or without TX-WO7's resume, tell hub. `ofs-08-coolprop-windows` is signed A, VERIFIED (`executed` written).
2. **Running, with what to do when it ends:**
   - **X13 is in main** (278883e61, records ce3a975a7; F0 PASS; pushed 12-26 at efe12d4ff). Main's CI run 51986321662 is green on all jobs, `identity` and the ledger test included.
3. **Next orders** (plan above the estimate: nearly every order went over its hard stop):
   - **X07b:** X07B-13 PASS; dispatch 4 (52013540335 at 52a898a65) green but for the two records, now admitted on the branch (X07B-ADMIT-1 in `docs/X07b_DECISIONS.md`). X07B-14 and X07B-R3 PASS (ADR 0025 Amendment 1 Proposed, text in `docs/derivations/X07b-ruling-1.md` 11.7). X07B-R3C PASS with corrections (11.10). X07B-15 PASS: 7de6ba69b, e61d64030, 73c422fc4 and 08f8bf91f are reverted together if the user does not sign Amendment 1. X07B-5 PASS. Fifth dispatch 52048769117: aarch64 green; Windows red on `coolprop` only (the card); macOS red on one digest test, repaired in a5958441e. X07B-6 PASS (7748d9420; "CoolProp is tested on macOS" and the manifest's G7 rows wait for the next dispatch). X07B-REVIEW done (3 must-fix, `docs/reviews/LINE08-X07b-review.md`); X07B-FIX-A PASS (33c642c06, all its repairs; pushed at 328f7a61d). Run 52069696469: `verify` holds everywhere, macOS' `coolprop` green, aarch64 green; red only on Windows' `coolprop` (card) and on one Linux-only test (X07B-MRG leaves it out by name). **Card `ofs-08-x07b-amendments` signed A, VERIFIED** (both amendments at 33c642c06; merge into main when CI is green; valid to 01-03 07:09Z; then write `executed`, ifVersion 2): after X07B-MRG set their status lines to Accepted, texts unchanged. **X07B-MRG runs** (main with F7 into wp/X07b, c_22 becomes c_29); then the manifest is taken again, one full CI run and one dispatch at that head. At REL080: an `rc_items` entry for the job `environments` in the line file. **X07B-16 (brief written, Sonnet) follows X07B-MRG:** CoolProp's Windows wheel, the amendments' status lines. Then one more dispatch at the merged head. At the merge with wp/X07b-WIN: the resolutions are in `docs/X07b_DECISIONS.md` (X07B-4a), and this branch's text of `gone` stays.
   - **X07B-9** (Opus, x07bwin; 0.8.0 does not wait): after wp/X07b is settled and merged into wp/X07b-WIN; two Windows dispatches are left; the list of what the first must print is in `docs/X07b_DECISIONS.md`, part X07B-8.
4. **F7 is in main** (d377620f6, F0 PASS; CI 52044857074 at 4c3898eca, four legs and `identity` green). All jobs of that run green; main pushed with these records; its CI run 52071703621 (`~/.cache/line07/main-ci-f7/now`) is read at its end. Left of F7: F7-WO10 (E-F7-1's solved tank on the group basis). wp/X07b's c_22 is renumbered to c_29 when it merges main.
5. **TX:** TX-MRG and TX-WO4 PASS; wp/TX = wp/TX-F7 = 71cf067b6 (F7 4c3898eca and X13 in it, not pushed); checked: the sweep 188 of 188, 6 tests of tests/tx red -> **TX-FIX-A judged MISS, work kept** (781c01ce2; two open points in D08-TX-R7; the "steps without a solution" were partly rounding; TX-design 2.5 and ADR 0083's sentences are measured again). **TX-WO5 PASS** (7f24f42bd); wp/TX-F7 merged into it (fced87ad7: TX's head from now on; 1213 passed); **D08-TX-R7 PASS** (39daa766a; nothing to sign), **TX-FIX-B PASS** (0b6358c98); TX-WO6A and TX-WO6 run side by side (briefs written; what they must know: `docs/TX_DECISIONS.md`, part TX-WO4). At TX-WO9: TX-design section 9, row WO4 (order 2, not `bdf.fixed1`). A steady parameter outside its `domain` is accepted (TX-WO4-C): show by a run, then the design lane. For TX-WO6: `StartSettings`' numbers into the policy, the certificate's closure limit, D08-TX-R3's four points, findings C-13 and C-16, FINDINGS F7-MRG-A and TX-MRG-A (untyped exceptions). `submit_run.md` changes when `transient` becomes available and needs a new card. TX's closing review also reads `v2_separation.py`, `v2_controllers.py` and the binder.
6. **X07B:** X07B-1, -2, -3a and -7 PASS. wp/X07b-WIN is pushed with `[skip ci]`; before its merge a full CI run judges it; two Windows dispatches are left. Card `ofs-08-c1-windows` A (valid to 01-02 10:58 local): `executed` when the package is done or stopped. ADR 0032 Amendment 2 is Proposed; its card after the package's reviewer. When X07B-3a lands on main: `.venv-nlp` of the root checkout is built again, and M03 N1 lapses at the next release candidate.
7. **After X13's merge:** W3-VCKEY, X13-WO13 (with X13-TWO-NOTICES), X13-V7-TWO-OUTLETS (before 0.8.0), X13-WO1; the review's and CI's figures of the trial X13-UNITS to hub. 0.7.1 is closed.
8. Cards to prepare: ADR 0079 (compiled kernels, SCALE-C; hub waits for the DECISION-REQUEST: the last digits that move, compiled code on four platforms), what of the moved items stays in 0.8.

9. **The three inventory records** of run 51982268206 are in `~/.cache/line07/x07b4-env3/art/`: aarch64 without a failure, to be reviewed and committed by X07B-12; macOS (1) and Windows (3) fail only on the libraries of card `ofs-08-casadi-runtime`.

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
