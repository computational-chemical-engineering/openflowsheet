# LINE08 state: the 0.8 line (dynamics: F7, TX, X13, X07b, and the items moved from 0.7)

Rewritten in place, about one screen. History: `docs/LINE08_DECISIONS.md` (append-only). Rules: `docs/LINE08_RULES.md`.
Procedure: `.claude/skills/line08/SKILL.md`. Work list: `docs/LINE08_WORKORDERS.yaml`. Host SMM-TR09, session OpenFlowSheet (Team account; until 2027-01-01 OpenFlowsheet-TR09).

## Objective

0.8.0 released with the roadmap's "### 0.8" scope. Line acceptance: ADR 0066 Accepted; a flash drum with a phase-change event
and a PI level loop; a co-simulated unit; a Gibbs reactor; the integrator agrees with IDAS on the registered set.

## Position (2027-01-01 14:58Z; clock `date -u`)

`WO-LEDGER 0.8: wo 204 (merged 174, judged-pass 4, running 0, briefed 0, open 1, moved 5, dropped 0, judged-miss 20); problems 0`

- 0.8.0 is released. **All packages of 0.8 are on main**: CH08 (merge 8b8d1ebde), TX (7c74220e9), F7, X13, X07b, SCALE-B, the CI splits and these records; the five items moved to 0.9 by card. Newer state, log and ledger, if any, are in worktree d08f7c (wp/D08-F7-CHECK).
- **Next free register number: R-1469**. The last amendment of ADR 0059 (evidence ids) is 13 (`CH08`).
- Worktrees and branches, with what may go: `docs/HANDOVER_2027-01.md`, section 3.

## Next action

**0.8.0 IS RELEASED** (tag v0.8.0 on fb2aa630f; PyPI and GitHub 2027-01-01 13:41Z; release log: `docs/REL080_DECISIONS.md`, "Publication"). wp/REL080 is in `main` at 87668a307, F0 PASS, ledger 0 problems.

   - Session OpenFlowSheet has taken over (2027-01-01). hub is reached through `hub-tue`; jobs run with owner `OpenFlowSheet`.
   - **POST080 merged** (3628cbadf; CI 53155185100 green on all legs; the two push runs of `main` too). Worktree clean-up per `docs/HANDOVER_2027-01.md` is open.
   - **Card `ofs-road-to-1-0` C is VERIFIED and the roadmap is rewritten** (ADR 0057 Amendment 4). Step 1 may start. Register entry R-1468.
   - **Agents: the ceiling is four; the aim is two until the weekly reset (Sunday 2027-01-03, 21:00),** a third only where it shortens the work (`hub-tue`, 2027-01-01). At most about 7 cores (the queue admits 8 per project while another waits). The ceiling is enforced from the next start of this session: when no agent runs, tell `hub-tue` that a restart fits. Rules: `~/session_communicator/shared/procedures/team-agents.md` (workstation). Only for work that other work waits for. After the reset up to four, if the work is there; Sunday 21:00 to Monday 01:00 is the best moment to start them. Report to `hub-tue` on Monday 2027-01-04 and Saturday 2027-01-09 (then with the work orders left until 1.0): the path `~/.cache/ofs-team/measure/WORK_ORDERS.md`, private. At each merge fill its columns "Merged" and "Rework", and run `agents.py` there.
   - **X27: ADR 0084 Accepted** (card `ofs-x27-external-models` A, VERIFIED; log `docs/X27_DECISIONS.md` on wp/X27). WO1 and WO2 are built and joined (07c252ce2, pushed, CI runs; worktree x27w2 can go). Next, reviewed (`docs/reviews/X27-review1.md`, 5d38dc39b: 2 must fix, 7 should fix); X27-FIX3 judged pass, merged with main and pushed at 7509c749c, **CI 53214372349 runs**; green on all legs -> evidence manifest, merge (WO1 and WO2). WO3 built (wp/X27-WO3, worktree x27w3, d380df58d: G4, G19, G20 met, 30 of 30 mutants). X27-DC3 refuted its remedy and gave a better rule (`docs/reviews/X27-DC3.md`), built at 68d65e80c. **wp/X27 stays at 7509c749c until that is merged into main**; WO3 and WO4 stack on it. **wp/X27 (WO1, WO2):** CI 53214372349 at 7509c749c failed on Windows 1/2 (two cases, one fault), repaired in c422e3070 (X27-FIX4, local); manifest made, wp/FIT merged in, pushed at 4605a05f1, CI 53233802861. Merge order: wp/FIT first, then wp/X27. wp/X27-WO4 lacks FIX4: the same two cases fail in its CI run; merge wp/X27 into it after REVIEW2. WO4 built and pushed for macOS and Windows (wp/X27-WO4, worktree x27w4, 4dd16431b, CI 53230787572). X27-REVIEW2 (af4da5717): WO3 sound, WO4 sound after M1. X27-FIX5 passed; pushed at f602a1a7e (holds wp/X27 and wp/FIT), new CI run to be watched, manifest before the merge. **WO5a built** (wp/X27-WO5, 96ebee646, worktree x27w5, not pushed): G1, G5, G6, G16 met; G2 and G3 missed on that branch (`BOUND_BLOCKED` at purge 0.005). Joined with wp/X28F on trial (local branch wp/X27-JOIN, worktree tryx27; its conflict resolution is to be used again): G2 21 of 21 converge, but 10 iterations at purge 0.005 where 8 is the limit, so still missed; G3 from the prototype start runs there (`~/.cache/line07/pt/tryx27-g3.jsonl`). WO5b (openings, closing rule, ring, reactivation, hard limit on the error output; G17, G18) after wp/X28F is on main; then one review of WO5. **Parked:** quantity kinds `length`, `area`, `mass` (local branch wp/X27-KINDS, f672c2c60): they move the served tool list, V17 carry link c_34; one link for the whole 0.9 line, on a card. G12 and G21 wait for the Newton core; the card allows no change of the core.
   - **Newton at a bound (X27 H4, perhaps also X28-F1):** a flow that falls steeply lands on 0 and the run ends `BOUND_BLOCKED`. After the report of X28F-COLD: one design question for both, if the cause is the same.
   - **X28: note and check done** (wp/X28: note 60e7b7484, ADR 0085 Proposed; verdict `docs/derivations/X28-check.md` a62da3631). **Runs now:** X28F-COLD (`opus-engineer`, worktree x28f, wp/X28F): three faults of the released cold route. When it reports: X28-FIX1 (`architect`): the verdict's four points and its section 5, and a prototype run of the vapour start that gave no result. Then the card with ADR 0085 and questions Q4 to Q6.
   - **Solver faults** (wp/X28F): X28-F3 repaired; design `docs/design/X28F-bound.md` there (40eeb11b3, Proposed), everything new runs only after today's starts have failed. Checked (`docs/derivations/X28F-check.md`, c905dbd50): sound, no redesign, texts and WO3's acceptance to correct. Revision 2 (b3ba7d1f7) repairs two of its findings. The second check (365832467) asked for corrections, in Revision 3 (071756096, with the notice `last_start_used`). **Card `ofs-09-solver-core` A, VERIFIED** (signed 2027-01-01T22:21:33Z, valid until 2027-01-08 23:21 CET; tell `hub-tue` by 7 January if the merge comes later). **Runs now:** WO3 (`opus-engineer`, worktree x28fc, wp/X28F-WO3, brief `docs/briefs/X28F-WO3.md`). Then WO4; then one review that also covers Revision 3; the known limitation on trace flows, naming 0.8.0, in the public documentation; CI; F0 on main before the push; then the `executed` text to `hub-tue`. Its action names the conditions of the merge and a public warning on trace flows (0.8.0 too). **WO1 and WO2 built and joined into wp/X28F** (b22904daa; wide 443 files, 10183 passed; ledger 791 converged runs, one certificate id filled by F4, no number moved; worktree x28fb can go). WO2b, the notice `empty_start_used`, done (wp/X28F at 269b088d8, ledger 796 converged runs, 0 moved). Then one `reviewer` pass over F3, WO1, WO2, WO2b, push, CI, merge. wp/X28F merges after them. X27's G21 is then part of WO5 of the note. **Position (2 January): WO1 to WO3 joined with main on wp/X28F (7aac19089, worktree x28f). Runs now: WO4 (`opus-engineer`, brief `docs/briefs/X28F-WO4.md` there). Then one `reviewer` pass over the whole package, push, CI, F0, merge before 8 January 23:21 CET (card `ofs-09-solver-core`), `executed` text to hub-tue.** Register numbers kept: R-1471 FIT, R-1472 X27, R-1473 to R-1476 X28F.
   - **X27, for the brief of WO5:** the conditions of the review's rulings 1 and 2, the `mol` part of `external_stream_unsupported`, and the identity of a row tolerance (X27-WO2-4).
   - **Census merged** (card `ofs-10-evidence-2` A, executed; CI 53184058077; R-1469, pushed at 0a0282228).
   - **Comparison rows 1 and 2 merged** (CI 53202814746, R-1470): 8 comparisons on real components, all AGREE; U5 at 2 of 5 families. Next rows of `docs/roadmap/1.0-census-ruling.md` section 6: when a slot is free (from Sunday 21:00).
   - **FIT** (wp/FIT, `docs/roadmap/1.0-format-fit.md`): no breaking item. FIT-1 built (`docs/FIT_DECISIONS.md` there), pushed at f2cfe4fa7, CI 53189002547 green on all legs. Reviewed (`docs/reviews/FIT-review.md` there, ae4628ef3): merge after the named repairs. **wp/FIT merged and pushed (CI 53232638924, R-1471).** Proposed still: the amendments of ADR 0062 and ADR 0068, for the card with R1. FIT-2 was (`sonnet-implementer`, brief `docs/briefs/FIT-2.md`): the repairs, a public warning that names 0.8.0 (a `solid` substream is computed as the fluid and ends `VERIFIED`), manifest. Then push, CI, merge. **For the user, with the deprecation ADR:** R1, may a refusal be added after 1.0 where a run never ended or its number was wrong (advice: yes). Before the merge: a short design pass that reviews its diff, rules the two open crashes (an adsorbed phase; an unused definition with a second substream) and writes R1 to R4.
   - Step 1, next: FIT when a design slot is free (at most two design agents); the card on ADR 0079 for SCALE-C; then the state, rules, ledger and skill of the new line.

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
