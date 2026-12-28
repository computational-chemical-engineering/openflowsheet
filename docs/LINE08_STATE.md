# LINE08 state: the 0.8 line (dynamics: F7, TX, X13, X07b, and the items moved from 0.7)

Rewritten in place, about one screen. History: `docs/LINE08_DECISIONS.md` (append-only). Rules: `docs/LINE08_RULES.md`.
Procedure: `.claude/skills/line08/SKILL.md`. Work list: `docs/LINE08_WORKORDERS.yaml`. Host SMM-TR09, session OpenFlowsheet-TR09.

## Objective

0.8.0 released with the roadmap's "### 0.8" scope. Line acceptance: ADR 0066 Accepted; a flash drum with a phase-change event
and a PI level loop; a co-simulated unit; a Gibbs reactor; the integrator agrees with IDAS on the registered set.

## Position (2026-12-28 11:51Z; clock `date -u`)

`WO-LEDGER 0.8: wo 162 (merged 86, judged-pass 41, running 4, briefed 0, open 12, moved 0, dropped 0, judged-miss 19); exits 14 (met 10, partly 3, open 0, moved 1); line items 6 (met 2, open 4); problems 0`

- 0.7.0 is released. On main (= origin/main 5004e8157): F7, X13, X07b, SCALE-B. The newest state, log and ledger are in worktree d08f7c (wp/D08-F7-CHECK), not on main.
- **Next free register number: R-1445.** Next evidence id needs an amendment of ADR 0059 D3 (the last is 12).
- Worktrees: d08f7c (records), cisplit (wp/CI-SPLIT 3d74c095a, pushed), txwo4 (wp/TX-WO8b from wp/TX-WO6C 5cca79223 = TX's head, with TX-WO10 to -WO13), tx (wp/TX-WO10 e268338fd), txwo8 (wp/TX-WO12, joined), x13v (wp/X13-WO13), d08tx (wp/D08-TX9), x07bwin (wp/X07b-WIN ca0ea5273, not pushed since a0843ec40), k0, k1p, codex-review-20261212.
- main's Windows CI leg has not finished since X07b (300 min limit, no failure seen); it rests on the package runs 52143521240 and 52163123606 until CI-SPLIT's run on main.

## Next action

**Limit (hub, 12-28): at most 3 agents until Thu 12-31 13:00 CET; TX first.** Three run: TX-WO8b (txwo4), X07B-20 (x07bwin) and X13-WO13 (x13v, from main), launched 12-28; judge each on its brief's acceptance.

1. **CI-SPLIT, run 52259761955** at 3d74c095a (watcher: background shell of this session, `~/.cache/line07/cisplit-ci3/now`; it wakes at a red leg or the end). On green: the counts of the two Windows parts add up to a whole run's (28,397 expected: macOS's 28,396 and one new test) and the artifact `junit-Windows-X64` exists. Then judge it, merge into main (standing approval, LINE07_RULES:75; the steps as at SCALE-B, 12-28 00:15Z in the log), F0, push, read main's CI run, remove worktree cisplit. It must be in main before TX merges.
2. **TX-WO8b** (Opus, running, txwo4): the co-simulated unit, its scenario member, record and certificate; no checkpoints. Then **TX-WO8c** (Opus, same tree): the child's state in checkpoints, resume, replay (A12 at an exchange), from its list "For TX-WO8c". TX-WO6C is judged PASS (5cca79223); base hashes for what follows: `~/.cache/line07/txwo6c/out/fin/`, certificates `out/certs/end/`.
3. **X07B-20** (Sonnet, running, x07bwin; 0.8.0 does not wait for it): the review's repairs (`docs/reviews/LINE08-X07b-win-review.md`, one must-fix M1). Then the orchestrator: main with CI-SPLIT into the branch (ci.yml: keep both guards), push, one dispatch `gh workflow run ci.yml --ref wp/X07b-WIN -f reactor=all` at that head (M1; the 4th of the card's 3 to 6), commit its three records, L44's commit and the manifest's run id; read the full CI run (first run of 36 external-child tests on Windows); the merge; card `ofs-08-c1-windows` `executed`.
4. **After TX-WO8c:** main into TX (pins, `_canonical_number` in `canonical.py`, served-list link c_29 taken twice: renumber TX's) -> TX-WO9 -> the closing review -> merge. F7 on main has the event fault of TX-WO11-A in the library; it goes with TX's merge.
   - TX-WO9: `submit_run.md` text SHA-256 0649311f, REVIEW.json, `transient` implemented, then card `ofs-08-scenario-request` `executed` (ifVersion 2; valid to 01-03 15:56Z; if late, tell hub). TX-design section 9, row WO4: order 2, not `bdf.fixed1`. Documentation: no replay bundle for runs in time; an event exactly on an exchange reaches the child one H later; registered flowsheets through the public door also on a real method.
   - Closing review: R-1433; what else the route accepts and ignores; a unit's own `set` (untyped `ValueError`); TX-R9-1; WO8a-A/B/C; TX-WO10-1; v2_separation, v2_controllers, the binder; R-1391; R7's rules; `zeros_passed`; FINDING TX-WO6A-3; typed ends not shown by a flowsheet; ADR 0083's mention of "the state stands".
5. **As the budget allows:** TX-WO4-C (a parameter, an event's value or a time input outside its `domain` is accepted: show by a run, then the design lane), W3-VCKEY, X13-WO2c (with FINDING SCALE-B2-1), X13-WO1, the trial figures of X13-UNITS to hub, F7-WO10, F4R-4, F5-TAIL, X11-EST, CH08. REL080: the line file needs an `rc_items` entry for job `environments`; the envelope must say that F7 Amendment 2 is Accepted. `.venv-nlp` of the root checkout is to be built again; M03 N1 lapses at the next release candidate.

**Cards.** None waits for the user. Every request to land code carries the line "health: codehealth diff PASS|FAIL at <commit>; debt of the touched files <before> -> <after>", and one sentence why if the debt rises (hub, 12-28; `~/session_communicator/shared/procedures/decision-desk.md` v2). `ofs-08-c1-windows` A, VERIFIED, valid to 01-02 10:58 local: `executed` when X07b-WIN is done or stopped. To prepare: ADR 0079 for SCALE-C (hub waits for the DECISION-REQUEST: the last digits that move, compiled code on four platforms); what of the moved items stays in 0.8; after 0.8, re-check of old results and resume across versions (ORCH-VER-1), with the replay bundle.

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
