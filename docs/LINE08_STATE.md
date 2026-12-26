# LINE08 state: the 0.8 line (dynamics: F7, TX, X13, X07b, and the items moved from 0.7)

Rewritten in place, about one screen. History: `docs/LINE08_DECISIONS.md` (append-only). Rules: `docs/LINE08_RULES.md`.
Procedure: `.claude/skills/line08/SKILL.md`. Work list: `docs/LINE08_WORKORDERS.yaml`. Host SMM-TR09, session OpenFlowsheet-TR09.

## Objective

0.8.0 released with the roadmap's "### 0.8" scope. Line acceptance: ADR 0066 Accepted; a flash drum with a phase-change event
and a PI level loop; a co-simulated unit; a Gibbs reactor; the integrator agrees with IDAS on the registered set.

## Position (2026-12-26; clock `date -u`)

`WO-LEDGER 0.8: wo 125 (merged 9, judged-pass 76, running 3, briefed 0, open 22, moved 0, dropped 0, judged-miss 15); exits 14 (met 10, partly 3, open 1, moved 0); line items 6 (met 1, open 5); problems 0`

- **0.7.0 is released** (12-24: PyPI and GitHub, run 51584300823 `success`; LINE07_DECISIONS, last entry).
- Register: the trial from R-1162, F7-WO5b from R-1170, D08-X13-A32 from R-1175; the trial also R-1180 to R-1189; F7-WO6a R-1190 to R-1199; REL071 R-1200 to R-1209; F7-WO6c R-1210 to R-1219; F7-WO6b R-1220 to R-1229; D08-X13-R5 R-1230 to R-1239; X13-WO7 and WO8 R-1240 to R-1249; D08-X13-R6 R-1250 to R-1254; X13-WO9 R-1255 to R-1259; D08-F7-R3 R-1260 to R-1269; F7-WO6d R-1270 to R-1279; F7-WO7a R-1280 to R-1284; F7-WO6e R-1285 to R-1289; X13-WO11 R-1290 to R-1294; D08-T07-GC19 R-1295, R-1296; D08-TX R-1297 to R-1309; F7-WO7b R-1310 to R-1316; F7-WO8 R-1319 to R-1326; TX-WO3 R-1327 to R-1330; TX-WO2c R-1331 to R-1335; D08-X13-R7 R-1336 to R-1338; F7-FIX-B R-1339 to R-1341; X13-WO12 R-1342; X07B card R-1343; X07B-D2 R-1344, R-1345; D08-X13-R8 R-1346; F7-WO9 R-1347, R-1348; X07B-3a R-1349, R-1350; F7-FIX-C R-1351, R-1352; F7-FIX-D R-1353, R-1354; F7-R4 R-1355, R-1356; X07B-11 R-1357, R-1358; X07B-3b R-1359, R-1360; TX-WO2d R-1361, R-1362; F7-FIX-E R-1363, R-1364; X07B-4a R-1365, R-1366; D08-TX-R6 R-1367, R-1368; X07B-4 R-1369, R-1370; X07B-8 R-1371, R-1372; F7-MRG R-1373, R-1374; next free R-1375 (R-1144 to R-1148 on wp/X13, R-1149 on wp/F7). Base for new branches: `main`. `wp/REL070-after` (91c450c4e, judged PASS: 0.8.0.dev0, catalogue freeze)
  lands on main together with the first 0.8 package, one CI run for both; a new package branch merges it in first.
- Worktrees: d08f7c (wp/D08-F7-CHECK, the records), x13 (wp/X13), f7 (wp/F7), f7reva (wp/F7-REVA, merged into wp/X13), tx (wp/TX), x07b (wp/X07b), x07bwin (wp/X07b-WIN), f7-fix-gate (detached, wp/F7's wide run), d08tx (wp/D08-TX2, merged into wp/TX), d08t07 (wp/D08-T07, merged into wp/X13), d08f7r, d08x13, scaleb (wp/SCALE-B), k0, k1p, codex-review-20261212.

## Next action

**Limits (hub, 12-24):** to Thu 12-31 13:00 CET at most 2 agents (3 for a short review round; **4 allowed from 12-25 21:34 until hub says otherwise; 6 cores, 8 overnight if quiet**, only where the work splits), about half of the weekly budget, all sessions
together about 14 % per day; about 7 cores for this line.

1. **Position (2026-12-26 16:44Z, at the self-reset).** The newest state, log and ledger are in worktree d08f7c (wp/D08-F7-CHECK), not on main. **X07B-4 runs** (`opus-engineer`, x07b, launched 16:52Z, told that the CasADi card is not signed) **X07B-8** (`opus-engineer`, x07bwin) and **F7-MRG** (`opus-engineer`, f7, branch wp/F7-X13: 55929000a merged into wp/F7, 28 conflicts, fixtures re-taken); then what fits beside it (W3-VCKEY and the X13 orders wait for X13's merge). The hook needs `.venv/bin` of the root checkout first on PATH.
   **Two cards are with hub, which rings when one is signed:** `ofs-08-casadi-runtime` (text `docs/briefs/LINE08-X07B-CASADI-CARD.md`) and `ofs-08-tx-amendment-1` (text `docs/briefs/LINE08-TX-A1-CARD.md`; on A: status and register on wp/TX, `executed`).
2. **Running, with what to do when it ends:**
   - **X13's CI run 51953174340** at 55929000a (wp/X13, pushed; a watcher polls every 300 s; the last run took 3 h 46). Green on the four legs: merge wp/X13 into main, F0 on main, push main (this also repairs main's red ledger test and `identity`), then merge main into wp/F7, wp/TX and wp/X07b. Red: `gh api --allow-escape-sequences repos/computational-chemical-engineering/openflowsheet/actions/jobs/<id>/logs`; repair and rehearse (`scripts/platform_rehearsal.py`) before a new push. wp/D08-F7-CHECK's commits after 55929000a are merged in before the push of main.
3. **Next orders** (plan above the estimate: nearly every order went over its hard stop):
   - **X07B-4** (Opus, x07b, brief written `docs/briefs/LINE08-X07B-4.md`): **launch it first after the self-reset**, and tell it whether card `ofs-08-casadi-runtime` is signed and VERIFIED. Then push with `[skip ci]` and dispatch again (`gh workflow run ci.yml --ref wp/X07b -f environments=true`). At the merge with wp/X07b-WIN: the resolutions are in `docs/X07b_DECISIONS.md` (X07B-4a), and this branch's text of `gone` stays.
   - **X07B-8** (Opus, wp/X07b-WIN, worktree x07bwin; 0.8.0 does not wait): design `docs/design/X07b-c1-windows.md` section 7.
4. **F7, before wp/F7 merges into main:** all orders are done (wp/F7 dfebc54eb; F7-FIX-E PASS); **F7-MRG** takes X13 in now on wp/F7-X13 and re-takes the application-results fixtures (LINE08-F7-FIXTURE). After its report: the wide run (`~/.cache/line07/f7fix_gate.sh` as model, plus the X13 tests); when X13 is in main, main merged in (documents only expected) and wp/F7 fast-forwarded; prepush against origin/main; push; CI green on the four legs. Both cards are executed. All reviews are done. wp/F7's surface links c_26, c_27 (R-1353, R-1354) and wp/X07b's c_22 collide: the second to merge renumbers.
5. **TX after it** (wp/TX cb882cc0d; WO2d built, its miss is logged): TX-WO4 needs wp/F7. For TX-WO6: `StartSettings`' numbers into the policy, the certificate's closure limit, D08-TX-R3's four points, findings C-13 and C-16. `submit_run.md` changes when `transient` becomes available and needs a new card. TX's closing review also reads `v2_separation.py`, `v2_controllers.py` and the binder.
6. **X07B:** X07B-1, -2, -3a and -7 PASS. wp/X07b-WIN is pushed with `[skip ci]`; before its merge a full CI run judges it; two Windows dispatches are left. Card `ofs-08-c1-windows` A (valid to 01-02 10:58 local): `executed` when the package is done or stopped. ADR 0032 Amendment 2 is Proposed; its card after the package's reviewer. When X07B-3a lands on main: `.venv-nlp` of the root checkout is built again, and M03 N1 lapses at the next release candidate.
7. **After X13's merge:** W3-VCKEY, X13-WO13 (with X13-TWO-NOTICES), X13-V7-TWO-OUTLETS (before 0.8.0), X13-WO1; the review's and CI's figures of the trial X13-UNITS to hub. 0.7.1 is closed.
8. Cards to prepare: ADR 0079 (compiled kernels, SCALE-C), what of the moved items stays in 0.8.

9. **Design-lane question, after X07B-4's report** (`specifier`): NLP-INF on other platforms: a per-start classification that changes on Windows (iteration limit) and final decisions beyond the policy on all three; evidence in `docs/X07b_DECISIONS.md` part X07B-4. No platform is admitted before it.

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
