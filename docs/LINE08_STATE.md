# LINE08 state: the 0.8 line (dynamics: F7, TX, X13, X07b, and the items moved from 0.7)

Rewritten in place, about one screen. History: `docs/LINE08_DECISIONS.md` (append-only). Rules: `docs/LINE08_RULES.md`.
Procedure: `.claude/skills/line08/SKILL.md`. Work list: `docs/LINE08_WORKORDERS.yaml`. Host SMM-TR09, session OpenFlowsheet-TR09.

## Objective

0.8.0 released with the roadmap's "### 0.8" scope. Line acceptance: ADR 0066 Accepted; a flash drum with a phase-change event
and a PI level loop; a co-simulated unit; a Gibbs reactor; the integrator agrees with IDAS on the registered set.

## Position (2026-12-24; clock `date -u`)

`WO-LEDGER 0.8: wo 64 (merged 5, judged-pass 24, running 8, briefed 0, open 16, moved 0, dropped 0, judged-miss 11); exits 14 (met 5, partly 2, open 7, moved 0); line items 6 (met 1, open 5); problems 0`

- **0.7.0 is released** (12-24: PyPI and GitHub, run 51584300823 `success`; LINE07_DECISIONS, last entry).
- Register: the trial from R-1162, F7-WO5b from R-1170, D08-X13-A32 from R-1175; the trial also R-1180 to R-1189; F7-WO6a R-1190 to R-1199; REL071 R-1200 to R-1209; F7-WO6c R-1210 to R-1219; F7-WO6b R-1220 to R-1229; D08-X13-R5 R-1230 to R-1239; X13-WO7 and WO8 R-1240 to R-1249; D08-X13-R6 R-1250 to R-1254; X13-WO9 R-1255 to R-1259; D08-F7-R3 R-1260 to R-1269; F7-WO6d R-1270 to R-1279; F7-WO7a R-1280 to R-1284; F7-WO6e R-1285 to R-1289; next free R-1290 (R-1144 to R-1148 on wp/X13, R-1149 on wp/F7). Base for new branches: `main`. `wp/REL070-after` (91c450c4e, judged PASS: 0.8.0.dev0, catalogue freeze)
  lands on main together with the first 0.8 package, one CI run for both; a new package branch merges it in first.
- Worktrees: f7-gate (detached a3744a673, remove after its run), f7a (wp/F7-WO7a), d08f7r (wp/D08-F7R, merged into wp/F7), rel071 (wp/REL071), rc-c-071 (detached, RC job), d08x13 (wp/D08-X13), d08f7c (wp/D08-F7-CHECK), f7 (wp/F7), x13 (wp/X13), scaleb (wp/SCALE-B), k0, k1p, codex-review-20261212.

## Next action

**Limits (hub, 12-24):** to Thu 12-31 13:00 CET at most 2 agents (3 for a short review round; **3 allowed from 12-25 07:03 until hub says otherwise**, only where the work splits), about half of the weekly budget, all sessions
together about 14 % per day; about 7 cores for this line.

1. **Running:** (a) the signed trial X13-UNITS (X13-WO4 to WO6, worktree x13, `docs/briefs/LINE08-X13-UNITS.md`, checkpoint `docs/X13_UNITS_CHECKPOINT.md`): engineers 1 (9c39ca4d3, equilibrium units), 2 (bd6c2c2c3, `std.cstr`) and 3 (e9b7f174e, `std.pfr` and V7 written) ended; engineer 4 (062c9e4c3) ended with U1 to U8 met by its report; D08-X13-R5 judged PASS (`docs/derivations/X13-rulings.md`); X13-WO7 a miss on one clause (PF5's cause), ignited tanks solve (53f5c7b56); X13-WO8 (4772681d8: W5, W6 pass, W4 stopped at a design gap) and D08-X13-R6 (PASS, d21a367e9) ended; X13-WO9 (5b072e51d) a miss on one test of U9; **X13-WO10** (`sonnet-implementer`, `docs/briefs/LINE08-X13-WO10.md`, wide run `x13units-e6`) runs; then the one judgment (own cases `~/.cache/line07/x13own.boYN`), `reviewer`, one card for ADR 0082 Amendment 1 and ADR 0065 notes 14-1, 14-2, the cost report to the user. (b) D08-X13-A32 PASS (wp/D08-X13 672def357); engineer 2 merges it into wp/X13 with 859da7ce9; then W3-VCKEY. (c) F7-WO6b judged (3ad16db81; drum and level loop agree with an own solution; two clauses missed); D08-F7-R3 PASS (`docs/design/F7-rulings-R3.md`, Amendment 2 of ADR 0066 Proposed: one card); F7-WO6d ended (a3744a673, own cases agree; judged after `~/.cache/line07/f7wo6d_gate.sh`, worktree f7-gate, log `f7wo6d.log`, from 20:30 local 12-25); **F7-WO6e** (`opus-engineer`, worktree f7, wp/F7) and **F7-WO7a2** (`sonnet-implementer`, worktree f7a, wp/F7-WO7a: pins, layer, closing run of F7-WO7a) run; then WO7b.
   (d) **0.7.1** (card `ofs-08-patch-071` A, VERIFIED, executed at the start; it covers up to the RC and its checks): wp/REL071, worktree rel071, from v0.7.0; K3 = ea2eab989 judged; REL071-J judged PASS (J 905fdb06d, C 2944a87e0); **REL071-RC runs** (`docs/briefs/LINE08-REL071-RC.md`): CI at C 51787632555 and 51787649989, preflight and part A by `~/.cache/line07/rel071-rc/bin/chain_a.sh` (logs in `logs/`); both CI runs green 12-25; hub gave 8 cores 18:45 to 20:30 local: `bin/bc_at_1845.sh` starts `chain_bc.sh` (summary lines in its output and `logs/`; tell hub when C ends), then `rc_items.sh`, then the records engineer; then `verdict`, H. Released from the tag v0.7.1, not from main (RP A-16).
   One card after the verdict: V14 (b) (its row lapses with any `src/` change, and the answer must be dated after the verdict), the tag and the dispatch; PyPI is the user's approval on GitHub. No billed run expected (surface unchanged). REAL needs 8 cores for about 40 min: ask hub first.
   F7-WO5b PASS (wp/F7 e599c2b00).
2. **ADR 0066 is Accepted** (card A, executed) and applied on wp/D08-F7-CHECK, which also holds the newest state, log and ledger: **merge it into main**.
3. **ADR 0082 is Accepted** and applied (wp/X13, wp/F7 merged in at e45cadfd4). X13-WO3a: a miss on X13-Q8 (wp/X13 33762be15); D08-X13-R4 PASS and merged into wp/X13. X13-WO3c PASS (d1dba215c; closes finding N1). X13-WO3b: a miss, closed by WO3d (PASS) and WO3e (PASS); then the outcome brief of WO4 to WO6 (item 6), WO2c; X13-WO1 (Sonnet) can start any time, no brief yet.
4. F7-WO1, WO2a, WO4, WO2b, WO3 pass (wp/F7 e5aa1bc53). D08-F7-ABSENT PASS (`docs/derivations/F7-absent.md`); checked (CHECK3 PASS, two sentences corrected); F7-WO2c PASS (d35d9593a), F7-WO5 PASS (6b3e6409f), then F7-WO5b, F7-WO6a (WO5: calls `check_structure` and `check_steady_start`; scales of attribute holdups, F7-WO2b-2 to -4; iota floor), WO6a (starts at `held_start`; rules 2, 4, 6 of F7-absent section 3, Q-AB-3, Q-AB-4, FINDING LINE08-TRACE-FLASH).
5. **wp/INFRA-1 and wp/INFRA-1b are merged into main** (3ce6594f2, e5e240695; F0 PASS; pushed 12-25). Watch main's run. `scripts/prepush.py --base origin/main` runs before every push, in a clean worktree at the commit (in the root checkout the extracted W27 archive fails `test_m07a_a50`).
   One check stays red at `main`: T07, D08-T07-GC19 (`specifier`, no brief yet).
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
