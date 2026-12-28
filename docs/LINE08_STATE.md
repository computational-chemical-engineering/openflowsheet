# LINE08 state: the 0.8 line (dynamics: F7, TX, X13, X07b, and the items moved from 0.7)

Rewritten in place, about one screen. History: `docs/LINE08_DECISIONS.md` (append-only). Rules: `docs/LINE08_RULES.md`.
Procedure: `.claude/skills/line08/SKILL.md`. Work list: `docs/LINE08_WORKORDERS.yaml`. Host SMM-TR09, session OpenFlowsheet-TR09.

## Objective

0.8.0 released with the roadmap's "### 0.8" scope. Line acceptance: ADR 0066 Accepted; a flash drum with a phase-change event
and a PI level loop; a co-simulated unit; a Gibbs reactor; the integrator agrees with IDAS on the registered set.

## Position (2026-12-28 12:16Z; clock `date -u`)

`WO-LEDGER 0.8: wo 163 (merged 87, judged-pass 43, running 2, briefed 0, open 12, moved 0, dropped 0, judged-miss 19); exits 14 (met 10, partly 3, open 0, moved 1); line items 6 (met 2, open 4); problems 0`

- 0.7.0 is released. On main: F7, X13, X07b, SCALE-B, CI-SPLIT (b0bc051b9), with these records. Newer state, log and ledger, if any, are in worktree d08f7c (wp/D08-F7-CHECK).
- **Next free register number: R-1446.** Next evidence id needs an amendment of ADR 0059 D3 (the last is 12).
- Worktrees: d08f7c (records), txwo4 (wp/TX-WO8b from wp/TX-WO6C 5cca79223 = TX's head, with TX-WO10 to -WO13), tx (wp/TX-WO10 e268338fd), txwo8 (wp/TX-WO12, joined), x13v (wp/X13-WO13), d08tx (wp/D08-TX9), x07bwin (wp/X07b-WIN 0ae5aefe8, pushed), k0, k1p, codex-review-20261212.
- main's Windows leg stopped at 300 min twice since X07b; main's run after CI-SPLIT is the first that can judge it there. Until then it rests on the package runs 52143521240, 52163123606 and 52259761955.

## Next action

**Limit (hub, 12-28): at most 3 agents until Thu 12-31 13:00 CET; TX first.** Two run: TX-WO8b (txwo4) and D08-X13-R9 (x13v), launched 12-28; judge each on its brief's acceptance.

1. **main's CI run 52293195388** at cc3200298, after CI-SPLIT (watcher: background shell of this session, `~/.cache/line07/main-ci-split/now`): green on all jobs means Windows is judged on main again; log it. CI-SPLIT itself is merged.
2. **TX-WO8b** (Opus, running, txwo4): the co-simulated unit, its scenario member, record and certificate; no checkpoints. Then **TX-WO8c** (Opus, same tree): the child's state in checkpoints, resume, replay (A12 at an exchange), from its list "For TX-WO8c". TX-WO6C is judged PASS (5cca79223); base hashes for what follows: `~/.cache/line07/txwo6c/out/fin/`, certificates `out/certs/end/`.
3. **X07b-WIN, reactor run 52304169727** (`reactor=all` at 0ae5aefe8, M1; watcher: background shell of this session, `~/.cache/line07/x07b-reactor5/now`; 0.8.0 does not wait for it). X07B-20 is judged PASS and main with CI-SPLIT is in the branch. When it ends: read K1 to K5 and every gate of the records; commit its three records, L44's commit and the manifest's run id; no change of `env.py`, `launcher.py`, `worker.py`, `reactor_platform.py` or the job `reactor` after 0ae5aefe8; push (this one with the full CI: the first run of 36 external-child tests on Windows); then the merge; card `ofs-08-c1-windows` `executed`.
   **D08-X13-R9** (`specifier`, running, x13v; 0.8.0 needs it): the rule that makes V7 refuse a false ignition with two or more reactions (X13-V7-SLOW-SECOND), and X13-V7-NO-INTERMEDIATE. Then `derivation-checker` on its numbered claim, one build order, one review, merge of wp/X13-WO13 (X13-WO13 is judged PASS at 90fa287b0, not merged alone).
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
