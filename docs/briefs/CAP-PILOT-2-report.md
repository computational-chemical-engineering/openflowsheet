# CAP-PILOT-2 report (2026-12-21, at the merge 19:14Z)

The second capability-contract trial (card `ofs-line07-cap-pilot-2` A) on F6WO6's GAP-1 (beta/P point on a delegating
one-component method) and GAP-2 (PS flash with a component at exactly +0.0). Record and outcome brief
`docs/briefs/CAP-PILOT-2.md`; acceptance record `docs/CAP2_ACCEPTANCE.md` (B1-B11); rulings
`docs/derivations/F6GAP-rulings.md` (A1-A5); logs `docs/LINE07_DECISIONS.md` (grep `CAP-PILOT-2`, `F6GAP`) and
`docs/F6GAP_DECISIONS.md`. Agent start and end times and token figures come from the subagent transcripts (first and
last timestamp; the final turn's context, the convention the harness reports and trial 1 used). The orchestrator's
context is not metered per task and is not counted. The one row left *pending* (defects after the merge) is filled at
0.7.0.

## Section 8 rows, trial 2 beside trial 1 and W3

| Row | Trial 2 (F6GAP) | Trial 1 (F6-WO6) | W3 (serial baseline) |
| --- | --- | --- | --- |
| Elapsed, first launch to main | 01:33Z to 19:14Z (main 221aea96): 17 h 41 min | 19 h 13 min | 8 days |
| Wait before the launch (CH07 merge order, reported apart) | base pinned 12-20 19:52Z; launch held for CH07's quiet G-END-T slot: 5 h 41 min | none recorded | |
| First demonstration (B1-B4 first measured) | engineer 9 at 5bab4d67, 06:04Z: launch + 4 h 31 min | not recorded as such | |
| Ready for CI (B1-B9 met) | integrated judgment c0290e9d 09:41:54Z: launch + 8 h 09 min | | |
| Launch to first push | 13:02Z (5cf48f1a): 11 h 29 min | 8 h 57 min | |
| Critical path after B1-B9 | merge of main (e23a708b) and re-measure 09:42Z-11:16Z (1 h 34 min); review 11:17Z-11:28Z; fix round 11:29Z-13:01Z (1 h 32 min); CI 13:02Z-19:09Z (6 h 07 min, two runs); merge, F0, push 19:14Z-19:40Z | review 11 min; fix round 5 h 42 min (4 h blocked); CI 10 h 15 min (three runs) | |
| Agent wall time on the path | engineers 1-10: 6 h 38 min (engineer 10 alone 3 h 16 min); rulings A1-A5: 1 h 23 min; merge, review, fix: 3 h 17 min. Gaps between agents: about 11 min in total | about 3 h 26 min of engineer work | not separable |
| Engineer runs and tokens | 12 runs: engineers 1-10 at 189k, 183k, 170k, 149k, 202k, 218k, 190k, 204k, 258k, 224k (1.99M); merge engineer 119k; fix engineer 151k: about 2.26M | 6 runs, about 1.14M | at least 28 runs, about 4.74M (all roles) |
| Design lane | before the launch: F6GAP-S rulings, 12-20 11:03Z-11:28Z, 353k. In the trial: A1 259k (16 min), A2 165k (9 min), A3 275k (19 min), A4 275k (20 min), A5 208k (19 min): 1.18M, 83 min | S1 ruling 291k, 22 min | in the 4.74M |
| Reviewer | 267k, 11 min | 125k | in the 4.74M |
| Total agent tokens | about 3.71M in the trial (4.06M with F6GAP-S) | about 1.55M | about 4.74M |
| STOPs and routing | 6: S1 (G2.4 bound contradicts P13) and S2 (F0 FAIL from wilson's self-hash, M3) to A1; S3 (`plan_id` stem under M3) to A2; S4 (`state_hash_counts`, W5c and PERF-2 pins) to A3; S5 (G1.5 bitwise +0.0) with F6GAP-6, -7 and E7-1 to A4; S6 (G1.7 cp_L 1.211e-6 against 1e-6: the falsifier's reference, not the column) to A5. Routing, engineer end to ruling: 9 to 20 min each | 2 (S1 ruled in 22 min; S3 ruled at once) | many; per WO |
| Handovers | 20 between the 21 agent runs on the path; every engineer started from `docs/CAP2_CHECKPOINT.md` | 6 runs | |
| Orchestrator interventions | about 14: A1-A5 accepted; F6GAP-5 and F6GAP-8 accepted without a ruling; B9 decision (LINE07-F6GAP-B9); integrated judgment; merge brief (the final `git merge main` conflicted in ADR 0059, the schema pattern and a test); B10 judgment and fix brief; fix judgment; CI1 read on every leg and fixed (53cfbf9b, a9de9cc8) | 6 | about 53 judged entries |
| Cards and their latency | `ofs-line07-f6gap-m3-reading` filed about 02:45Z, signed 08:36Z, needed only at the merge: 0 min on the critical path | 41 min on the path | per package |
| CI submissions and reds | 2. CI1 50806480342 at 5cf48f1a (13:02Z-16:29Z) red in 4 categories: a stale F0 pin consumer (`test_rel_wheel_f2.py`, every leg); a CoolProp guard after the `provided` branch (default-install, macos, windows); bitwise T at W-450 (macos); CoolProp last digits on aarch64 (arm). CI2 50847992927 at a9de9cc8 (16:36Z-19:09Z) green on all four legs; codehealth informational red at both | 3, two red | 2 branch runs, first red in 5 categories |
| Reviewer must-fix / should-fix | 0 / 3 (all fixed) | 1 / 5 | per WO |
| Rework commits after the review | 5 (fix round) plus 2 after CI1 | 8 | |
| Defects found after the merge (to 0.7.0) | *pending* | *pending* | |

## Outcome of the capability

B1-B11 met (`docs/CAP2_ACCEPTANCE.md`). GAP-1: 102 passed and 0 xfailed, worst G1.7 deviation 4.679e-9 against the bound
1e-6, mutation minimum 3.657e-2. GAP-2: 39 passed, GP-M1 S2 `n[C2H5OH]` bitwise +0.0, GP-M2 std VERIFIED. D17 step 1:
7 of 9 cases equivalent (was 4 of 9 after trial 1); step 2: 3 of 4 (was 1 of 4), both as predicted before the run.
The two cases still open are GAP-3 (TH-R1, harness: undeclared tear) and GAP-4 (GP-M2's legacy leg refuses,
`legacy_refused`). The trial's B3 and B4 verdicts on E-F6-5 and E-F6-6 are met as the record framed them. That does
not settle the exits in full (7 of 9, 3 of 4), and the 0.7 line item "`std.*` proved equivalent" stays open at least
until GAP-3 is closed. F0 needed a registered 13-row identity re-pin (card A, register R-1128, M3 judged by
substitution). Code health over the 8 touched files rose 160.30 -> 179.90 (each rise logged, paydown (2) done, paydown
(1) in the backlog as LINE07-CH-BL-SATBETA).

## Findings (process)

1. **The design was not settled before the launch.** The brief assumed it was (F6GAP-S in 25 min); the trial then
   needed five more rulings (1.18M tokens, a third of the trial's agent tokens). Each was quick (9 to 20 min), and
   none was a handover failure: every one was a premise or a bound that only an executed test could expose.
2. **The integrated judgment held this time.** The reviewer approved with no must-fix and accepted the held items;
   trial 1's reviewer had reversed three of nine calls. The difference: the B rows were commands with expected lines
   (trial 1 finding 2, applied).
3. **The serial generator sweeps cost the most pre-CI clock:** four sweeps, 3 h 57 min of the 11 h 29 min before the
   first push, mostly invalid invocations (FINDING LINE07-GENSWEEP-COST). The reviewed command manifest agreed for
   0.8 is the remedy.
4. **Local vs CI divergence again caused the red run.** Three of the four CI1 categories were platform-bound (macOS
   bitwise T, aarch64 CoolProp digits, the default-install guard), and one was a stale consumer the B8 sweep did not
   reach. The Linux preflight cannot see the first three.
5. **Context caps:** engineer runs ended at 149k to 258k against about 150k, as in trial 1. With fresh engineers
   handing over through the checkpoint, the orchestrator's gaps added up to about 11 min over the whole trial.
6. **Waiting on other packages was outside the trial clock** (5 h 41 min for CH07's quiet slot); a single host still
   serialises timing-sensitive gates.

## Did the speedup hold?

Not shown. Trial 2 took a similar elapsed time to trial 1 (17 h 41 min against 19 h 13 min, same endpoint), on a
scope that turned out to need five mid-trial design rulings. It used about 2.4 times the agent tokens. Neither trial
measures a speedup against W3 (W3 included registration and design rounds; codex RES-1 Q1). What the trials do show
is that the time went into waits and sweeps, not engineering work: 3 h 26 min of engineer work in trial 1, and
6 h 38 min in trial 2 including the sweeps.

## What to keep for a default rule (input to 0.8 planning; agreed with codex, LINE07_DECISIONS 12-21 15:20Z, 15:25Z)

Keep: one outcome brief with machine-checkable acceptance rows; fresh engineers handing over through a checkpoint
file; STOPs routed straight to a specifier and accepted by the orchestrator without an intermediate judgment; cards
filed early so that they overlap work. Change: a reviewed command manifest and runner instead of grep-discovered
sweeps; early local consumer tests and Windows path controls; merge main into the branch on any shared-surface change
and before the final review; one full integrated sweep after the reviewer's fixes. A default rule needs a Desk card
at 0.8 planning; card `ofs-line07-cap-pilot-2`'s rule lapses now until the user evaluates.
