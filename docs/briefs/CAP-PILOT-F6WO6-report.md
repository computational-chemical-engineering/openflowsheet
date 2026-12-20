# CAP-PILOT-F6WO6 report (PRELIMINARY, 2026-12-20 09:45Z; CI and merge pending)

The one capability-contract trial (card `ofs-line07-cap-pilot-1` A) on F6-WO6 (ADR 0065 D17: `std.*` equivalence,
retirement rule, v1 adapter). Record and outcome brief `docs/briefs/CAP-PILOT-F6WO6.md`; log `docs/LINE07_DECISIONS.md`
(grep `CAP-PILOT`, `F6WO6-CARDS`); package log `docs/F6WO6_DECISIONS.md`. Rows marked *pending* are filled after CI,
merge and 0.7.0. Numbers are from the log, not re-measured.

## Section 7 rows

| Row | Trial (F6-WO6) | Baseline (W3, serial; includes registration and design rounds the trial did not need) |
| --- | --- | --- |
| Elapsed, first launch to main | 00:35Z to *pending*; to fix round met 09:45Z = 9 h 10 min; to branch push 09:29Z (+ cards) | 8 days (12-11 to 12-19) |
| Active engineer time | runs 1-5: 3.5 + 9 + 23 + 12 + 58 = about 1 h 46 min; fix round 5 h 38 min wall, of which about 4 h blocked (self-matching `pgrep -f` wait loop, host shared with CH07) | not separable from the log |
| Orchestrator interventions | 6: S2 ruled from ADR text (minutes), S3 ruled (no narrowed denominator), integrated judgment, review brief, fix brief, card texts; plus the card application 09:20Z | about 53 judged entries, 79 brief files |
| Engineer runs and tokens | 6 runs: 137k, 174k, 207k, 227k, 152k, fix 242k = about 1.14M | at least 28 agent runs, about 4.74M (all roles) |
| Other agents | specifier (S1 ruling) 291k, 22 min; reviewer 125k | in the 4.74M |
| Total agent tokens | about 1.55M | about 4.74M |
| STOPs and routing time | 2. S1 (design premise: D17 assumed T-form `std.*`, none exists; caught by a probe before any code), specifier ruling 22 min. S3 (std leg refused 5 of 9), ruled at once: report, do not fix inside the trial | many; per-WO |
| Cards and their latency | 3 cards (am10, merge, gap4), filed 00:50Z / 03:20Z, signed 09:22Z; the merge waited about 6 h for them | per package |
| CI submissions and reds | 1 submission (50607629379 at 9d606055), *pending* | 2 branch runs, first red in 5 categories |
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
   itself and to one host shared by two suites; about 6 h to card latency. Engineer work itself was under 2 h for the
   build.
4. **Context caps overshot again** (152k to 242k against about 150k), but the checkpoint file made every fresh run
   start correctly: no run re-planned.
5. **Local vs CI divergence remains a defect class:** run 4 found a test skipped locally (no `scripts` on `sys.path`)
   that would have failed in CI. Whether the local preflight (A6) prevents a red CI is answered by run 50607629379.
6. **Host contention:** one host; the full suite (36 min) and the code-health full gate (40 min) cannot run beside
   another battery without timeouts or load-dependent flakes (PC's G2: three runs, one mpmath `mp.dps` leak between
   xdist workers, one timeout while the F6WO6 battery ran).
