# LINE08 state: the 0.8 line (dynamics: F7, TX, X13, X07b, and the items moved from 0.7)

Rewritten in place, about one screen. History: `docs/LINE08_DECISIONS.md` (append-only). Rules: `docs/LINE08_RULES.md`.
Procedure: `.claude/skills/line08/SKILL.md`. Work list: `docs/LINE08_WORKORDERS.yaml`. Host SMM-TR09, session OpenFlowsheet-TR09.

## Objective

0.8.0 released with the roadmap's "### 0.8" scope. Line acceptance: ADR 0066 Accepted; a flash drum with a phase-change event
and a PI level loop; a co-simulated unit; a Gibbs reactor; the integrator agrees with IDAS on the registered set.

## Position (2026-12-29 12:00Z; clock `date -u`)

`WO-LEDGER 0.8: wo 184 (merged 102, judged-pass 51, running 1, briefed 0, open 10, moved 0, dropped 0, judged-miss 20); exits 14 (met 10, partly 3, open 0, moved 1); line items 6 (met 3, open 3); problems 0`

- 0.7.0 is released. On main: F7, X13, X07b with Windows (367deb77e), SCALE-B, CI-SPLIT, CI-SPLIT-2 (a99f55949) and X13-WO13 (d16e8beb6: V7 follows a jump), with these records. Newer state, log and ledger, if any, are in worktree d08f7c (wp/D08-F7-CHECK).
- **Next free register number: R-1460 (R-1453 to R-1459 are given to TX-FIX-C, -D, -E and TX-WO17).** Next evidence id needs an amendment of ADR 0059 D3 (the last is 12).
- Worktrees: d08f7c (records), txwo4 (wp/TX-WO9 b6abe6deb = TX's head, main bdce5583a in it), tx (wp/TX-WO10 e268338fd), txwo8 (wp/TX-WO12, joined), d08tx (wp/D08-TX9), cisplit2 (merged), x07bwin (merged), k0, k1p, codex-review-20261212.
- main's CI is green on every job at bdce5583a (run 52474742754). Longest: `default-install` 244 min; TX adds to it, its limit is the default 360 min: two halves at once by TX-WO9b item 4, before TX is pushed.

## Next action

**Limit (hub, 12-29 evening): at most two agents at a time, also at night, until Thu 12-31 13:00 CET; hub measures again around midnight.** Prefer scripts and Sonnet, a review only where a landing needs one. TX first. **TX-WO9b and TX-WO16 are judged PASS and joined in txwo4 (wp/TX-WO9b = TX's head).** **TX-REVIEW-C1 is done: two must-fixes; TX-FIX-C repaired them (PASS at 00ce1be24, txfixc). TX-REVIEW-C2 is done: five must-fixes; TX-FIX-D (PASS at 45b86033d) and TX-FIX-E (PASS at 916758372)** repair them. **TX's head is wp/TX-FIX-C at 7107b8889 (C, D, E, T, WO17 joined, txfixc).** Its battery (12-29, `~/.cache/line07/txjoin/out`) has two real failures: **TX-FIX-F runs** (Opus, txfixf, `docs/briefs/LINE08-TX-FIX-F.md`). The tools-only client is done, its server stopped: `docs/reviews/LINE08-TX-client.md`; **no tool returns a trajectory's values (C-1)**, C2 proposes the repair. TX-WO17 PASS at d7ec14f53. TX-REVIEW-T done (07c1939b8): changes of words; TX-FIX-T PASS. **Card `ofs-08-read-a-run` sent to hub 12-29** (`docs/design/TX-WO17-card.md` on TX's head; act only on VERIFIED). The card of ADR 0083 Amendment 2 waits for FIX-F's hashes: add A2-3 (E-TX-9: `tests/f7` with `bdf.fixed1` bit-equal but for the runs at an outlet's reversal, D's nine and F's) and A2-4 (IDAS on TX-8 is no part of E-TX-2). Then: join FIX-F, one battery there; the card `ofs-08-read-a-run` (`docs/design/TX-WO17-card.md` on TX's head) and the one of ADR 0083 Amendment 2 to hub together; the card for ADR 0083 Amendment 2, the served surface and `submit_run.md`.

1. main is pushed at bdce5583a and its CI is green; nothing to do.
2. **TX-WO9b** (Sonnet, PASS at 13feea7ae: `docs/briefs/LINE08-TX-WO9b.md`, txwo4, wp/TX-WO9b from b6abe6deb) and **TX-WO16** (Opus, PASS at 661663229: `docs/briefs/LINE08-TX-WO16.md`, worktree txwo16, wp/TX-WO16 from b6abe6deb). Their agents' prompt: the brief's path, the worktree and branch, no sub-agents, no push. TX-WO9 is judged PASS, its card is `executed`. Base hashes: `~/.cache/line07/txwo9/out/hash`.
3. X07b-WIN is merged (367deb77e), main's CI after it green.
   **X13-WO13 is merged** (d16e8beb6, F0 PASS). The rule changes that X13-REVIEW2 proposes are D08-X13-R10, open.
4. **After both:** join wp/TX-WO16 into wp/TX-WO9b -> one session of a client with the tools only (TX-design 14.4) -> the closing review in two halves side by side, TX-REVIEW-C1 and -C2 (BRIEFED; fill in head, branch and worktree at the launch) -> fix round with the manifest `evidence/TX` -> CI -> a card for the merge if `codehealth diff` against main still fails (rule of 12-28) -> merge. F7 on main has the event fault of TX-WO11-A in the library; it goes with TX's merge.
   - Closing review: the place of `units_v2` and `std` in the layer list (TX-WO16's table); the signed text names four of eight options; no test for an event on an exchange, `step_too_short`, packing a run in time; the design-lane review of `submit_run.md`; FINDING TX-WO14-A (`step_too_short` near a disappearance at rtol 1e-8); FINDING TX-WO8d-1 (the control of E-TX-3 in ADR 0083); R-1433; TX-WO8b's "FOR THE REVIEWER" and its DECISIONS -3, -4, -6; what else the route accepts and ignores; a unit's own `set` (untyped `ValueError`); TX-R9-1; WO8a-A/B/C; TX-WO10-1; v2_separation, v2_controllers, the binder; R-1391; R7's rules; `zeros_passed`; FINDING TX-WO6A-3; typed ends not shown by a flowsheet; ADR 0083's mention of "the state stands".
5. **As the budget allows:** TX-WO4-C (a parameter, an event's value or a time input outside its `domain` is accepted: show by a run, then the design lane), W3-VCKEY, X13-WO2c (with FINDING SCALE-B2-1), X13-WO1, the trial figures of X13-UNITS to hub, F7-WO10, F4R-4, F5-TAIL, X11-EST, CH08. REL080: the line file needs an `rc_items` entry for job `environments`; the envelope must say that F7 Amendment 2 is Accepted. `.venv-nlp` of the root checkout is to be built again; M03 N1 lapses at the next release candidate.

**Cards.** None waits for the user. Every request to land code carries the line "health: codehealth diff PASS|FAIL at <commit>; debt of the touched files <before> -> <after>", and one sentence why if the debt rises (hub, 12-28; `~/session_communicator/shared/procedures/decision-desk.md` v2). `ofs-08-c1-windows` is executed. To prepare: ADR 0079 for SCALE-C (hub waits for the DECISION-REQUEST: the last digits that move, compiled code on four platforms); what of the moved items stays in 0.8; after 0.8, re-check of old results and resume across versions (ORCH-VER-1), with the replay bundle.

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
