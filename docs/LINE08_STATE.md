# LINE08 state: the 0.8 line (dynamics: F7, TX, X13, X07b, and the items moved from 0.7)

Rewritten in place, about one screen. History: `docs/LINE08_DECISIONS.md` (append-only). Rules: `docs/LINE08_RULES.md`.
Procedure: `.claude/skills/line08/SKILL.md`. Work list: `docs/LINE08_WORKORDERS.yaml`. Host SMM-TR09, session OpenFlowSheet (Team account; until 2027-01-01 OpenFlowsheet-TR09).

## Objective

0.8.0 released with the roadmap's "### 0.8" scope. Line acceptance: ADR 0066 Accepted; a flash drum with a phase-change event
and a PI level loop; a co-simulated unit; a Gibbs reactor; the integrator agrees with IDAS on the registered set.

## Position (2027-01-01 14:58Z; clock `date -u`)

`WO-LEDGER 0.8: wo 204 (merged 174, judged-pass 4, running 0, briefed 0, open 1, moved 5, dropped 0, judged-miss 20); problems 0`

- 0.8.0 is released. **All packages of 0.8 are on main**: CH08 (merge 8b8d1ebde), TX (7c74220e9), F7, X13, X07b, SCALE-B, the CI splits and these records; the five items moved to 0.9 by card. Newer state, log and ledger, if any, are in worktree d08f7c (wp/D08-F7-CHECK).
- **Next free register number: R-1468** (R-1466 and R-1467 are on wp/POST080-BUILD). The last amendment of ADR 0059 (evidence ids) is 13 (`CH08`).
- Worktrees and branches, with what may go: `docs/HANDOVER_2027-01.md`, section 3.

## Next action

**0.8.0 IS RELEASED** (tag v0.8.0 on fb2aa630f; PyPI and GitHub 2027-01-01 13:41Z; release log: `docs/REL080_DECISIONS.md`, "Publication"). wp/REL080 is in `main` at 87668a307, F0 PASS, ledger 0 problems.

   - Session OpenFlowSheet has taken over (2027-01-01). hub is reached through `hub-tue`; jobs run with owner `OpenFlowSheet`.
   - **NEXT:** `docs/HANDOVER_2027-01.md`, section 2. Run 53154451145 (c0653f67c) is red in `default-install` only (log); repaired at 0fe3ec9f9, **CI run 53155185100** judges it: green on all legs, then merge, F0, ledger rows POST080-BUILD, -RULE, -KILL to `merged`, one push. Also open: the push runs of `main`, 53147047108 and 53154642023.
   - **Card `ofs-road-to-1-0` C is VERIFIED and the roadmap is rewritten** (ADR 0057 Amendment 4). Step 1 may start. Still to do: its register entry, R-1468, after the merge of wp/POST080-BUILD (that branch holds R-1466 and R-1467).
   - **Agents: the ceiling is four.** `hub-tue` sets it; this session chooses the number below it, only for work that other work waits for. For more than four: ask `hub-tue` with the reason, the duration and the cores. Report every Monday, first on 2027-01-04: finished work orders and cost per work order.
   - **X27: ADR 0084 Accepted** (card `ofs-x27-external-models` A, VERIFIED; log `docs/X27_DECISIONS.md` on wp/X27). **Runs now:** WO1 (`sonnet-implementer`, worktree x27, brief `docs/briefs/X27-WO1.md`) and WO2 (`opus-engineer`, worktree x27w2, wp/X27-WO2). Next, each on a branch of its own, when an agent slot is free: WO3, WO4 (`opus-engineer`); then WO5. G12 and G21 wait for the Newton core; the card allows no change of the core.
   - **Newton at a bound (X27 H4, perhaps also X28-F1):** a flow that falls steeply lands on 0 and the run ends `BOUND_BLOCKED`. After the report of X28F-COLD: one design question for both, if the cause is the same.
   - **X28: note and check done** (wp/X28: note 60e7b7484, ADR 0085 Proposed; verdict `docs/derivations/X28-check.md` a62da3631). **Runs now:** X28F-COLD (`opus-engineer`, worktree x28f, wp/X28F): three faults of the released cold route. When it reports: X28-FIX1 (`architect`): the verdict's four points and its section 5, and a prototype run of the vapour start that gave no result. Then the card with ADR 0085 and questions Q4 to Q6.
   - **Solver faults** (wp/X28F): X28-F3 repaired; design `docs/design/X28F-bound.md` there (40eeb11b3, Proposed), everything new runs only after today's starts have failed. **Runs now:** X28F-DC (`derivation-checker`, brief `docs/briefs/X28F-DC.md`). Then a card for its WO3 (Newton core, K03 5.3 (f)) and WO4 (phase controller, ADR 0065 D9). WO1 (F4, F5) and WO2 (third start for every tear) need no approval: one `opus-engineer` at the next free place; wp/X28F merges after them. X27's G21 is then part of WO5 of the note.
   - **X27-WO1 built** (wp/X27, ceec46400, not pushed; log `docs/X27_DECISIONS.md` there). Full suite not run. Two open points go into the brief of WO5: a rule for two or more constant sets, and the `mol` part of `external_stream_unsupported`; for the design review: the record holds one number for each of the three of section 5.2, not one per row. When WO2 joins wp/X27, `compiler_sha256` is taken again (WO1 d76c30c6, WO2 9e2ddf9f, each from 70343f4a) with the certificate digests that follow it.
   - **Census approved** (card `ofs-10-evidence-2` A, VERIFIED 2027-01-01): wp/CENSUS pushed at 6d304eac8, CI runs. When green on all legs: merge into `main`, F0, register entry. **Runs now:** CENSUS-R12 (`specifier`, worktree `cmp12`, branch wp/CMP-R12, brief `docs/briefs/CENSUS-R12.md`): registration of plan rows 1 and 2, before any tool runs. Then send `hub-tue` the `executed` text (definitions adopted, both rows started).
   - **FIT** (wp/FIT, `docs/roadmap/1.0-format-fit.md`): no breaking item. **Runs now:** FIT-1 (`sonnet-implementer`, brief `docs/briefs/FIT-1.md` there): three constructs that the run cannot handle are refused. Then a short design pass for its rules R1 to R4.
   - Step 1, next: FIT when a design slot is free (at most two design agents); the card on ADR 0079 for SCALE-C; then the state, rules, ledger and skill of the new line.
   - wp/POST080-BUILD holds POST080-BUILD, -RULE and -KILL, all judged PASS, and card `ofs-09-release-rules` A carried out (A-19, M02 §14.8, R-1466, R-1467).

1. **CI of `main`**: run 52832669879 (af57e4089, with CH08) is green on every leg (12-30 23:53Z). Nothing to repair.
2. Known: `test_m07a_harvest` a50 fails in the root checkout only (FINDING LINE08-HARVEST-ARCHIVE); run it in a worktree.
3. REL080 is done. Kept for 0.9: no carry of `v17-c3` once more (PROPOSAL V17-C4); `.venv-nlp.before-0.8` of the root checkout may go.
4. To rule by the design lane, as the budget allows: S7 (a method that refuses gives the end `step_too_short`), FINDING TX-WO14-A, D08-X13-R10. X13-WO1; the trial figures of X13-UNITS to hub.

**Cards.** `ofs-08-x11-rest` A is VERIFIED (12-30): roadmap, ADRs and registrations are written; the user texts are done (REL080-WB, 80339e91f); `executed` is on the card. Every request to land code carries the line "health: codehealth diff PASS|FAIL at <commit>; debt of the touched files <before> -> <after>", and one sentence why if the debt rises (hub, 12-28; `~/session_communicator/shared/procedures/decision-desk.md` v2). `ofs-08-c1-windows` is executed. To prepare: ADR 0079 for SCALE-C, now in 0.9 (no hurry; the DECISION-REQUEST: the last digits that move, compiled code on four platforms); after 0.8, re-check of old results and resume across versions (ORCH-VER-1), with the replay bundle.

**After 0.8.0:** first a short design note on a general interface for external detailed models, then a model specification with a test kit, on one Desk card with the plan of 0.9 (the user, 12-31; `docs/HANDOVER_2027-01.md`, section 6). Also: the card on the plan of 0.9 also proposes the agent campaign `v17-c4` (PROPOSAL V17-C4 in the log). The roadmap and the release order do not change until the user decides.

**Machine.** The commit hook needs `.venv/bin` of the root checkout first on PATH. Agents run through `~/.cache/line07/light.sh`, wide runs through `wide.sh`.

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
