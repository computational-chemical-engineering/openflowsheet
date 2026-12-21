# CAP-PILOT-F6WO6 report (2026-12-20; timeline corrected 10:20Z after codex's review; final at the merge 19:43Z)

The one capability-contract trial (card `ofs-line07-cap-pilot-1` A) on F6-WO6 (ADR 0065 D17: `std.*` equivalence,
retirement rule, v1 adapter). Record and outcome brief `docs/briefs/CAP-PILOT-F6WO6.md`; log `docs/LINE07_DECISIONS.md`
(grep `CAP-PILOT`, `F6WO6-CARDS`); package log `docs/F6WO6_DECISIONS.md`. The one row left *pending* (defects after the merge) is filled at
0.7.0. Numbers are from the log, not re-measured.

## Section 7 rows

| Row | Trial (F6-WO6) | Baseline (W3, serial; includes registration and design rounds the trial did not need) |
| --- | --- | --- |
| Elapsed, first launch to main | about 00:30Z to 19:43Z (main 1926d913): about 19 h 13 min; launch to branch push (9d606055, CI start) 09:27Z = about 8 h 57 min | 8 days (12-11 to 12-19) |
| Critical path (UTC, from commit times) | build runs 1-5 with the S1 ruling 00:30Z-02:41Z (2 h 11 min); review 02:41Z-02:52Z; fix round about 03:00Z-08:42Z (b4266e95; 5 h 42 min, of which about 4 h blocked: self-matching `pgrep -f` wait loop, host shared with CH07); cards from fix done to the last signature 08:42Z-09:23Z (41 min); cards applied 09:23Z-09:27Z; CI 09:27Z-19:42Z (10 h 15 min, three runs; the third 17:13Z-19:42Z, 2 h 29 min); merge, F0, push 19:42Z-19:45Z | not reconstructed |
| Active engineer time | runs 1-5: 3.5 + 9 + 23 + 12 + 58 = about 1 h 46 min; fix round about 1 h 40 min of work in 5 h 42 min | not separable from the log |
| Orchestrator interventions | 6: S2 ruled from ADR text (minutes), S3 ruled (no narrowed denominator), integrated judgment, review brief, fix brief, card texts; plus the card application 09:20Z | about 53 judged entries, 79 brief files |
| Engineer runs and tokens | 6 runs: 137k, 174k, 207k, 227k, 152k, fix 242k = about 1.14M | at least 28 agent runs, about 4.74M (all roles) |
| Other agents | specifier (S1 ruling) 291k, 22 min; reviewer 125k | in the 4.74M |
| Total agent tokens | about 1.55M (agents only; orchestrator not counted) | about 4.74M |
| STOPs and routing time | 2. S1 (design premise: D17 assumed T-form `std.*`, none exists; caught by a probe before any code), specifier ruling 22 min. S3 (std leg refused 5 of 9), ruled at once: report, do not fix inside the trial | many; per-WO |
| Cards and their latency | 3 cards (am10 filed about 00:50Z; merge and gap4 about 03:00Z), signed 09:22Z-09:23Z. The waits overlapped the fix round; on the critical path only 41 min (codex RES-1 P4) | per package |
| CI submissions and reds | 1st (50607629379 at 9d606055) red: one test (A21 support envelope pins manifest limitation text by sha256); introduced by the orchestrator's post-review card application, which skipped the A6 generator sweep; the same run's windows leg also failed `test_e_f6_20` (generated `parity.json` held Windows path separators; engineer's code, unread behind A21). 2nd (50630478307 at c6f08d27) red: windows only, that path defect (fix 8960cc8f). 3rd (50655184537 at 8960cc8f) green on all four legs (codehealth informational red, expected). Lesson: read every failing leg of a red run; the Linux preflight cannot see path separators | 2 branch runs, first red in 5 categories |
| Reviewer must-fix / should-fix | 1 / 5 (all fixed) | per WO |
| Rework commits after the review | 8 (d125f558..b4266e95) | |
| Defects found after the merge (to 0.7.0) | *pending* | |

## Outcome of the capability

E-F6-20 (retirement rule) and E-F6-21 (v1 adapter, for units that own no variable) met. E-F6-5 NOT MET (4 of 9 compared
cases equivalent) and E-F6-6 NOT MET (1 of 4): the trial measured real `std.*` gaps, GAP-1 (βP spec on a delegating
method, a CH07 module), GAP-2 (PS flash at zero amount), GAP-3 (harness: undeclared tear), GAP-4 (legacy leg refuses
GP-M2; ruled `legacy_refused`, Amendment 10 (7)). The 0.7 line item "`std.*` proved equivalent" stays open.

## Findings (process)

1. **Premise probe first pays.** Run 1 spent 3.5 min and 137k tokens to find that D17's step 1 could not run as
   written; under the serial process this premise would have surfaced after a brief, an engineer and a judgment.
2. **The integrated judgment was the weakest link.** The reviewer corrected three of the orchestrator's nine calls
   (A2 met -> not met; A6 and A7 not met -> met). Criteria written as prose ("or each rise logged with a reason") were
   misread under time pressure. Machine-checkable criteria (a command and an expected line) would remove that.
3. **Wall clock was lost to waiting, not to work.** About 4 h of the fix round went to a wait loop that matched
   itself and to one host shared by two suites. Card latency cost only 41 min on the critical path (it overlapped the
   fix round; the first draft counted about 6 h, a double count). Engineer work itself was under 2 h for the build.
4. **Context caps overshot again** (152k to 242k against about 150k), but the checkpoint file made every fresh run
   start correctly: no run re-planned.
5. **Local vs CI divergence remains a defect class:** run 4 found a test skipped locally (no `scripts` on `sys.path`)
   that would have failed in CI. The local preflight (A6) did not prevent a red CI: run 50607629379 was red (A21, introduced after the preflight by the card application), and so was the second run (Windows path separators, which a Linux preflight cannot see). Three CI submissions, against one planned.
6. **Host contention:** one host; the full suite (36 min) and the code-health full gate (40 min) cannot run beside
   another battery without timeouts or load-dependent flakes (PC's G2: three runs, one mpmath `mp.dps` leak between
   xdist workers, one timeout while the F6WO6 battery ran).

## Comparison caveat (codex RES-1 Q1)

W3 included registration and design rounds; the 1.55M against 4.74M and 9 h against 8 days are descriptive, not a
measured speedup. A fair comparison is between similarly scoped settled builds, authorization to merge: handovers,
first demonstration, unique blocked minutes, displaced work, total tokens (orchestration, review and rework included),
escaped defects, incomplete outcomes included. The second trial records these from its start.
