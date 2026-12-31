# LINE08 state: the 0.8 line (dynamics: F7, TX, X13, X07b, and the items moved from 0.7)

Rewritten in place, about one screen. History: `docs/LINE08_DECISIONS.md` (append-only). Rules: `docs/LINE08_RULES.md`.
Procedure: `.claude/skills/line08/SKILL.md`. Work list: `docs/LINE08_WORKORDERS.yaml`. Host SMM-TR09, session OpenFlowsheet-TR09.

## Objective

0.8.0 released with the roadmap's "### 0.8" scope. Line acceptance: ADR 0066 Accepted; a flash drum with a phase-change event
and a PI level loop; a co-simulated unit; a Gibbs reactor; the integrator agrees with IDAS on the registered set.

## Position (2026-12-30 22:04Z; clock `date -u`)

`WO-LEDGER 0.8: wo 192 (merged 161, judged-pass 3, running 1, briefed 0, open 2, moved 5, dropped 0, judged-miss 20); exits 14 (met 11, partly 2, open 0, moved 1); line items 6 (met 6, open 0); problems 0`

- 0.7.0 is released. **All packages of 0.8 are on main**: CH08 (merge 8b8d1ebde), TX (7c74220e9), F7, X13, X07b, SCALE-B, the CI splits and these records; the five items moved to 0.9 by card. Newer state, log and ledger, if any, are in worktree d08f7c (wp/D08-F7-CHECK).
- **Next free register number: R-1464.** The last amendment of ADR 0059 (evidence ids) is 13 (`CH08`).
- Worktrees: d08f7c (records); rel080 (wp/REL080); rel080wa and rel080wb (wp/REL080-WA, wp/REL080-WB, made 12-30 at 5444aacb7 for the two briefed orders, no agent yet); k0, k1p, codex-review-20261212.

## Next action

**Limit (hub, 12-31 02:32 CET): ONE agent at a time until Thu 12-31 13:00 CET, two after it** (budget at 93 %). REL080-WB is judged PASS and merged into the records branch. REL080-WA has reported (wp/REL080-WA, 926980b4a with the orchestrator's A32 clause, which the `reviewer` must confirm); **jobs `wa-judge` and `wa-prepush` run** (`~/.cache/line07/<name>.log`): when green, judge PASS, merge it here, then brief REL080-WC (release notes and their audit; the notes also say that `docs/m03-ipopt-audit.md` section 12 has an old status line). CI and test runs go on; a reviewer before 13:00 only after asking hub.

1. **CI of `main`**: run 52832669879 (af57e4089, with CH08) is green on every leg (12-30 23:53Z). Nothing to repair.
2. Known: `test_m07a_harvest` a50 fails in the root checkout only (FINDING LINE08-HARVEST-ARCHIVE); run it in a worktree.
3. **Now REL080** (preparing). REL080-L1 is judged: `release/lines/0.8.json`, note `docs/briefs/REL080-line-0.8.md` (its section 7 is the work before K3). **Next, when the limit ends: launch REL080-WA (Opus) and REL080-WB (Sonnet) side by side, each in its own worktree from wp/REL080** (WB's launch message gives what the cards say); then REL080-WC (notes and audit), the `reviewer`, one dispatch of the job `reactor: all`, K3. Cards `ofs-08-rel080-standing` A and `ofs-08-rel080-v17-carry` A (`docs/briefs/REL080-CARDS.md`) are VERIFIED: their four rows are written at the release candidate, **which must exist before 2027-01-06 22:00Z**; verify again then (`~/.cache/line07/desk_check.py`), and write `executed` only after the rows. **No new served-surface link (c_34) before the cut**: the card names 33, the last order of 0.8: `rel050` skill's order, LINE07's release entries as precedent. Before it: the message `messages/catalogue/records.yaml:412` promises other fits for 0.8, to be corrected; the line file needs an `rc_items` entry for job `environments`; the envelope must say that F7 Amendment 2 is Accepted; the points for the release notes from CH08 (log, 12-30 13:22Z). `.venv-nlp` of the root checkout is built again and verified (the old one and its cache end in `.before-0.8`; delete after the release); M03 N1 lapses at the next release candidate.
4. To rule by the design lane, as the budget allows: S7 (a method that refuses gives the end `step_too_short`), FINDING TX-WO14-A, D08-X13-R10. X13-WO1; the trial figures of X13-UNITS to hub.

**Cards.** `ofs-08-x11-rest` A is VERIFIED (12-30): roadmap, ADRs and registrations are written; the user texts are done (REL080-WB, 80339e91f); `executed` is on the card. **Nothing but the work before K3 holds the cut now**; the tag, dispatch and PyPI need their own card. REL080 also corrects `docs-site/guide/interfaces.md:126` and `README.md:31` (fetchers, and estimation too: Joback is in 0.9 by `ofs-08-tx-merge`). Every request to land code carries the line "health: codehealth diff PASS|FAIL at <commit>; debt of the touched files <before> -> <after>", and one sentence why if the debt rises (hub, 12-28; `~/session_communicator/shared/procedures/decision-desk.md` v2). `ofs-08-c1-windows` is executed. To prepare: ADR 0079 for SCALE-C, now in 0.9 (no hurry; the DECISION-REQUEST: the last digits that move, compiled code on four platforms); after 0.8, re-check of old results and resume across versions (ORCH-VER-1), with the replay bundle.

**After 0.8.0:** the card on the plan of 0.9 also proposes the agent campaign `v17-c4` (PROPOSAL V17-C4 in the log); more focus on pymrm models inside flowsheets (the user, 12-30); details and what is still open in the project memory `ai-for-science-focus`. The roadmap and the release order do not change until the user decides.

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
