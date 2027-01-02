# LINE08 state: the 0.8 line (dynamics: F7, TX, X13, X07b, and the items moved from 0.7)

Rewritten in place, about one screen. History: `docs/LINE08_DECISIONS.md` (append-only). Rules: `docs/LINE08_RULES.md`.
Procedure: `.claude/skills/line08/SKILL.md`. Work list: `docs/LINE08_WORKORDERS.yaml`. Host SMM-TR09, session OpenFlowSheet (Team account; until 2027-01-01 OpenFlowsheet-TR09).

## Objective

0.8.0 released with the roadmap's "### 0.8" scope. Line acceptance: ADR 0066 Accepted; a flash drum with a phase-change event
and a PI level loop; a co-simulated unit; a Gibbs reactor; the integrator agrees with IDAS on the registered set.

## Position (2027-01-02, about 11:45Z; clock `date -u`)

`WO-LEDGER 0.8: wo 204 (merged 177, judged-pass 1, running 0, briefed 0, open 1, moved 5, dropped 0, judged-miss 20); exits 14 (met 11, partly 2, open 0, moved 1); line items 6 (met 6, open 0); problems 0`

- 0.8.0 is released (tag v0.8.0 on fb2aa630f, 2027-01-01 13:41Z; log `docs/REL080_DECISIONS.md`). Session OpenFlowSheet works on 0.9 since then; hub is reached through `hub-tue`; jobs run with owner `OpenFlowSheet`.
- The way to 1.0: card `ofs-road-to-1-0` C, `docs/roadmap.md` (ADR 0057 Amendment 4). Aim for 0.9: the end of January, no fixed date; the release itself waits for the user.
- On `main` and pushed since the release: POST080, census (R-1469), comparison rows 1 and 2 (R-1470), FIT (R-1471), X27 WO1 to WO4 (R-1472, R-1477). Later local commits on `main` are records only.
- **Next free register number: R-1480** (R-1478 is kept for X27-WO5, R-1479 for X28F-S1; R-1473 to R-1476 are on wp/X28F). Evidence ids: ADR 0059, its last amendment.
- **Runs now:** X27-FIX7 (`opus-engineer`, worktree x27w5, brief there), the repairs of review 3. X28F-S1 is built (d593ca39a, not pushed); its ledger runs (PID 2587759 base, 2616713 head; `~/.cache/line07/x28fs-ledger-head.log` ends with SUMMARY). Then, in worktree x28fs: `python docs/design/prototypes/x28f/ledger.py ~/.cache/line07/x28fs-ledger-base.d/ledger.jsonl ~/.cache/line07/x28fs-ledger-head.d/ledger.jsonl`: 0 moved and 0 failed files needed; list the changed runs of the last start in `docs/X28F_DECISIONS.md`; remove the worktrees `~/.cache/line07/x28fs-base` and `x28fs-head`; then manifest, one `reviewer`, push, CI. Background: watchers of CI runs, in this session only; after a restart, look at the runs by their number.

## Next action

1. **wp/X28F, the solver core** (worktree x28f, pushed at 9990f4d90, CI 53283288880, which will fail on macOS in two strict tests; they are repaired, pushed at 967507da2, **deciding run CI 53295556572**). Built, reviewed (`docs/reviews/X28F-review.md`), repaired, manifest in `evidence/X28/`. The older run 53267943226 (401984afc) failed only in two tests that are repaired since.
   When all legs are green: set ADR 0065 Amendment 15, the K03 text and R-1474 to R-1476 from Proposed to Accepted (card `ofs-09-solver-core` A); merge into `main` (`--no-ff`); F0 on `main`; push; wait for the Site run and check that the live limitations page shows the trace flows; send `hub-tue` the `executed` text with that result; fill `WORK_ORDERS.md`. **The card is valid until 8 January 23:21 CET;** tell `hub-tue` by 7 January if it will be later. An objection of the user before the merge goes first.
2. **X27-WO5** (worktree x27w5, wp/X27-WO5, pushed at 2faac43e6, CI 53311896059 for macOS and Windows). WO5a and WO5b built, joined with wp/X28F; all gates met but G2 (21 of 21 `VERIFIED`, 10 to 13 iterations at purge 0.005 from three of seven starts, limit 8); G21 passes now. Review 3 (`docs/reviews/X27-review3.md` there, 8595df141): **not ready, a wrong result can end `VERIFIED`** in three ways (M1 mass from nothing, M2 a range that is not judged, M3 the trace fault, larger with an external unit). X27-FIX7 repairs M1, M2 and, by the closing rule, most of M3. Ruling (e) lists what WO6 takes over; **its items 1 to 3 must be in before a release.** Find the cause of G2 before WO9. After FIX7: judge M1 to M3 with the review's own cases, manifest, `main` in after the merge of 1, CI, merge; register entry R-1478. Then WO6 (record, replay, stream table, notices) to WO11 (ADR 0084, card `ofs-x27-external-models` A: no release and no change of the solver core under it).
3. **From Sunday 3 January 21:00:** the next comparison rows (`docs/roadmap/1.0-census-ruling.md`, section 6); X28-FIX1 (`architect`): the four points and section 5 of `docs/derivations/X28-check.md` and a prototype run of the vapour start, then the card with ADR 0085 and Q4 to Q6; the state, rules, ledger and skill of the 0.9 line; `release/lines/0.9.json` with F7-LONG.
4. **Cards to prepare:** R1 (may a refusal be added after 1.0 where a run never ended or its number was wrong; advice yes) with the deprecation ADR and the Proposed amendments of ADR 0062 and 0068; quantity kinds `length`, `area`, `mass` (local branch wp/X27-KINDS) with V17 carry link c_34, one link for all of 0.9 (also PROPOSAL V17-C4); ADR 0079 for SCALE-C.

**Card `ofs-09-trace-check` A, VERIFIED** (signed 2 January 15:46 CET, **valid until 9 January 15:46 CET**; tell `hub-tue` by 8 January if the merge will be later). Its action has two parts. (1) X28F-S1: judge every passing state in the last start, and only there; worktree x28fs, wp/X28F-S1 on top of wp/X28F, brief there; conditions of the merge: 0 moved of all runs that converge today without the last start, 3 reactant cases, 400 random steps, an independent review, CI on all legs, F0 on `main` before the push; R-1479. (2) A design with measurements for the same check in the other starts, without a change in `main`: `architect`, from Sunday 3 January 21:00. Then the `executed` text to `hub-tue`.

**Agents.** Ceiling four; aim two until Sunday 21:00, then up to four if other work waits for them; about 7 cores. The limit is enforced from the next start of this session: tell `hub-tue` when no agent runs. Rules: `~/session_communicator/shared/procedures/team-agents.md`. Reports to `hub-tue` on Monday 4 January and Saturday 9 January (then with the work orders left until 1.0): `~/.cache/ofs-team/measure/WORK_ORDERS.md` and `agents.py` there, private; fill "Merged" and "Rework" at each merge. **If "limit reached" appears: stop and wait for the reset (Sunday 3 January 21:00).**

**Known.** Two tests in `tests/test_perf_runner.py` measure real time and can fail on a busy CI machine (log, 2 January): run that job again; X27-FIX7 gives them a clock of their own. `test_m07a_harvest` a50 fails in the root checkout only (FINDING LINE08-HARVEST-ARCHIVE); run it in a worktree. Worktrees that may go: tryx27 now (its resolution is used), x27w4; keep cmp12 (`.venv-tespy`), x28, d08f7c. To rule by the design lane: S7 (`step_too_short`), FINDING TX-WO14-A, D08-X13-R10. Later: re-check of old results and resume across versions (ORCH-VER-1). Older clean-up: `docs/HANDOVER_2027-01.md`, section 3.

**Requests to land code** carry the line "health: codehealth diff PASS|FAIL at <commit>; debt of the touched files <before> -> <after>", and one sentence why if the debt rises.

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
