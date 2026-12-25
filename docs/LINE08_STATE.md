# LINE08 state: the 0.8 line (dynamics: F7, TX, X13, X07b, and the items moved from 0.7)

Rewritten in place, about one screen. History: `docs/LINE08_DECISIONS.md` (append-only). Rules: `docs/LINE08_RULES.md`.
Procedure: `.claude/skills/line08/SKILL.md`. Work list: `docs/LINE08_WORKORDERS.yaml`. Host SMM-TR09, session OpenFlowsheet-TR09.

## Objective

0.8.0 released with the roadmap's "### 0.8" scope. Line acceptance: ADR 0066 Accepted; a flash drum with a phase-change event
and a PI level loop; a co-simulated unit; a Gibbs reactor; the integrator agrees with IDAS on the registered set.

## Position (2026-12-24; clock `date -u`)

`WO-LEDGER 0.8: wo 87 (merged 5, judged-pass 44, running 3, briefed 0, open 24, moved 0, dropped 0, judged-miss 11); exits 14 (met 5, partly 2, open 7, moved 0); line items 6 (met 1, open 5); problems 0`

- **0.7.0 is released** (12-24: PyPI and GitHub, run 51584300823 `success`; LINE07_DECISIONS, last entry).
- Register: the trial from R-1162, F7-WO5b from R-1170, D08-X13-A32 from R-1175; the trial also R-1180 to R-1189; F7-WO6a R-1190 to R-1199; REL071 R-1200 to R-1209; F7-WO6c R-1210 to R-1219; F7-WO6b R-1220 to R-1229; D08-X13-R5 R-1230 to R-1239; X13-WO7 and WO8 R-1240 to R-1249; D08-X13-R6 R-1250 to R-1254; X13-WO9 R-1255 to R-1259; D08-F7-R3 R-1260 to R-1269; F7-WO6d R-1270 to R-1279; F7-WO7a R-1280 to R-1284; F7-WO6e R-1285 to R-1289; X13-WO11 R-1290 to R-1294; D08-T07-GC19 R-1295, R-1296; D08-TX R-1297 to R-1309; next free R-1310 (R-1144 to R-1148 on wp/X13, R-1149 on wp/F7). Base for new branches: `main`. `wp/REL070-after` (91c450c4e, judged PASS: 0.8.0.dev0, catalogue freeze)
  lands on main together with the first 0.8 package, one CI run for both; a new package branch merges it in first.
- Worktrees: f7reva (wp/F7-REVA), x13-gate (detached, run `x13rest`, remove after), d08tx (wp/D08-TX2), d08t07 (wp/D08-T07), f7a (wp/F7-WO7a), d08f7r (wp/D08-F7R, merged into wp/F7), rel071 (wp/REL071), rc-c-071 (detached, RC job), d08x13 (wp/D08-X13), d08f7c (wp/D08-F7-CHECK), f7 (wp/F7), x13 (wp/X13), scaleb (wp/SCALE-B), k0, k1p, codex-review-20261212.

## Next action

**Limits (hub, 12-24):** to Thu 12-31 13:00 CET at most 2 agents (3 for a short review round; **4 allowed from 12-25 21:34 until hub says otherwise; 6 cores, 8 overnight if quiet**, only where the work splits), about half of the weekly budget, all sessions
together about 14 % per day; about 7 cores for this line.

1. **Position and running work (12-25 22:20 local):**
   (a) **0.7.1:** cards `ofs-08-071-release` A and `ofs-08-070-notice` A VERIFIED (valid to 01-01 22:05 local). Row `V14 (b)` in (wp/REL071 02ae36ff4). REL071-H PASS; step 18 YES at f6c4e32d9, pushed 21:18Z: dry run 51849462781 `success`, CI 51849464563, Site 51849464562. When all three are green: tag v0.7.1 on f6c4e32d9, push it, dispatch `release.yml` from the tag (version 0.7.1, rc = 2944a87e01bf57dda23bac44a46f7e89058be474, dry_run=false), tell hub the address of the run when it waits for PyPI, after publication the warning on v0.7.0's page, `executed` on both cards, merge wp/REL071 into main (0.8.0.dev0 stays; about 11 conflicts), `tests/f6/test_line08_kind.py` and F0 there, push main.
   (b) **X13:** built and reviewed, WO11 PASS (wp/X13 24447c857). **X13-CLOSE** (`sonnet-implementer`, worktree x13) merges main and wp/D08-T07 in, writes the manifest; F7-REVIEW-A PASS, one must-fix (A1: order X13-CLOSE2 after X13-CLOSE; merge wp/F7-REVA in too; then wp/F7 takes the fix over); card `ofs-08-x13-amendment` A VERIFIED 12-25 (set the status lines to Accepted on wp/X13 when X13-CLOSE is out, then `executed`; lines in the decisions log). All three done: push, CI, merge into main. `x13rest` PASS at c9e262625, before WO11 (11924 passed); CI judges the head. X13-WO2c is with SCALE-C now. W3-VCKEY after the merge. The review's and CI's figures of the trial X13-UNITS go to hub.
   (c) **F7:** WO1 to WO6d PASS. F7-WO6e PASS (wp/F7 c7d600cc3); F7-WO7a2 PASS with three repairs of the orchestrator (in worktree f7: `w5_identity.py`, `test_t07_q26.py`, `test_k01_backend_dependency.py`; commit them when `~/.cache/line07/f7fix.log` is green). **F7-WO7b** (`opus-engineer`, worktree f7): coded, its gate `f7wo7b` runs on aecac7de7 in f7-7b-gate and will show the same failures (1) and (2). Worktree f7a may be removed. Then F7-FIX-A, WO8, WO9. ADR 0066 Amendment 2 is Proposed (one card, after review).
   (d) **TX:** design PASS (`docs/design/TX-design.md`, ADR 0083); the ledger rule is now two values per holdup (D08-TX-R2 PASS, 744880737). TX-REVIEW and TX-FIX PASS (7e3b69fe5). Card `ofs-08-tx-integrator` A executed: ADR 0083 Accepted (wp/D08-TX2 a6e86c1e5; merged into wp/TX). TX-WO1a: code accepted, closing run `txwo1a` (`~/.cache/line07/txwo1a_gate.sh`, worktree tx-1a-gate, prepush in `txwo1a-prepush.log`); judge PASS when both are green, then remove the worktree. TX-WO1b PASS in its numbers (436 steps, 3.5e-12); its wide run and prepush after `txwo1a` (copy `txwo1a_gate.sh`, base 2941c68e4). **Launch TX-WO2 in the next segment, after the self-reset** (its brief: DECISION LINE08-TX-SWITCH; findings TX-WO1b-5, -16, -17 in `docs/TX_DECISIONS.md`); then WO2b and so on as in the ledger. F7-WO8's brief must name `s`, `slope_length`, `t_r`.
   Next free slot: X07B's specification (`specifier`; no brief yet).
2. **ADR 0066 is Accepted** (card A, executed) and applied on wp/D08-F7-CHECK, which also holds the newest state, log and ledger: **merge it into main**.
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
