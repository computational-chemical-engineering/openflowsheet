# LINE08 state: the 0.8 line (dynamics: F7, TX, X13, X07b, and the items moved from 0.7)

Rewritten in place, about one screen. History: `docs/LINE08_DECISIONS.md` (append-only). Rules: `docs/LINE08_RULES.md`.
Procedure: `.claude/skills/line08/SKILL.md`. Work list: `docs/LINE08_WORKORDERS.yaml`. Host SMM-TR09, session OpenFlowsheet-TR09.

## Objective

0.8.0 released with the roadmap's "### 0.8" scope. Line acceptance: ADR 0066 Accepted; a flash drum with a phase-change event
and a PI level loop; a co-simulated unit; a Gibbs reactor; the integrator agrees with IDAS on the registered set.

## Position (2026-12-24; clock `date -u`)

`WO-LEDGER 0.8: wo 32 (merged 0, judged-pass 3, running 2, briefed 1, open 26, moved 0, dropped 0, judged-miss 0); exits 14 (met 0, partly 0, open 14, moved 0); line items 6 (met 0, open 6); problems 0`

- **0.7.0 is not finished:** tag and build done, release run 51584300823 waits for the user's PyPI approval. Its tail is item 0 below;
  its details are in `docs/LINE07_STATE.md` (Next action 0).
- Register next free: R-1137. Base for new branches: `main`. `wp/REL070-after` (91c450c4e, judged PASS: 0.8.0.dev0, catalogue freeze)
  lands on main together with the first 0.8 package, one CI run for both; a new package branch merges it in first.
- Worktrees: d08x13 (wp/D08-X13), d08f7c (wp/D08-F7-CHECK), rel070-after, scaleb (wp/SCALE-B), k0, k1p, codex-review-20261212.

## Next action

**Limits (hub, 12-24):** to Thu 12-31 13:00 CET at most 2 agents (3 for a short review round), about half of the weekly budget, all sessions
together about 14 % per day; about 7 cores for this line.

0. **0.7.0's tail:** a background shell polls run 51584300823 every 300 s (it dies with the session; after a reset, look once with
   `gh run view 51584300823`). When `pypi` is done: check `github-release` `success` and the PyPI page, log in LINE07_DECISIONS, one line to hub.
1. **Running:** D08-X13-R3 (`specifier`, worktree d08x13, wp/D08-X13, `docs/briefs/LINE08-D08-X13-R3.md`) and INFRA-1 (`opus-engineer`,
   worktree infra1, wp/INFRA-1, `docs/briefs/LINE08-INFRA-1.md`; its sweeps run in the background). Judge each on its brief, log, ledger row.
2. **wp/D08-F7-CHECK is judged PASS and holds the newest state, log and ledger: merge it into main.** ADR 0066's card `ofs-08-f7-adr-0066` is on the Desk, not signed
   (text `docs/briefs/F7-ADR-card.md`, pinned to 6f2ee18c9). When signed: verify, insert the amendment, apply F7-refresh section 7, write `executed`.
3. X13: X13-WO1 (Sonnet) and X13-WO5 are not blocked; X13-WO2 (Opus) after R3 passes its sweeps, with no third check (LINE08-X13-R3-LAST).
4. F7-WO1 (its text is complete in `docs/design/F7-refresh.md` "F7-WO1, ready to run") takes the next free slot; brief `docs/briefs/LINE08-F7-WO1.md`.
5. Cards to prepare: the 0.8 workflow (outcome briefs as default), ADR 0079 (compiled kernels, SCALE-C), what of the moved items stays in 0.8.

## Gates (pass criteria fixed before the run; a miss is recorded as a miss)

| Gate | Pass criterion |
| --- | --- |
| D (design) | F7: done; X13-R3: sweeps S1 to S4 with 0 failures; ADR 0066's card VERIFIED before wp/F7 merges |
| INFRA-1 | full generator check under 30 min with the coverage of the old sweep; it finds F6GAP cand-1's known defect and passes on its fix |
| F7 | E-F7-1 to -14 met, or moved to X26 as Amendment 1 says; the numbers in F7-refresh section 4; F0 PASS |
| X13 | X13.A1 to A30 at their registered tolerances; F0 PASS |
| TX | TX-registration section 8; IDAS agreement on the registered set |
| CH08 | repository health above 9.0 at the release (v0.6.0 9.04, 0.7 about 8.8); no file worse without a logged reason |
| Per package | reviewer with no open must-fix; ADR card; CI green on four legs at the head; F0 on main |
| REL080 | the release procedure; step 18 YES; PyPI approved by the user |

## Open decisions (defaults stand until the user says otherwise)

- Order: INFRA-1, F7 and X13 side by side in two slots, TX after F7-WO5, X07b when a specification exists. Default: as the ledger's `order`.
- Outcome briefs instead of per-work-order briefs as the 0.8 default: needs a Desk card. Until then per-work-order briefs.
- The 0.7 state file's "Open decisions" on 0.8 infrastructure and code health are the source for INFRA-1 and CH08.
