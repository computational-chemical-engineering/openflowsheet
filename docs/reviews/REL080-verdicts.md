# REL080: verdicts on V11–V20, W21–W26 and X31 for `0.8.0`

**Release candidate:** `98d31112676514219dce7cabbb192b019e14a1b2`   **Judged:** 2026-12-31   **By:** design lane (`verdict` agent)

*RP §4 and §9.2 step 3 (`docs/derivations/release-procedure.md`, with amendments A-15, A-17 and A-18). Line `0.8`
(`release/lines/0.8.json`, gate set `v0.8-gate-v1`). K3 = `614eecf6`, J = `f09ced91`, host SMM-TR09 (`ref-x86-64`). In what
follows C is the commit above and "0.7.1" is its candidate `2944a87e`. Baselines: `docs/reviews/REL071-verdicts.md` and, for a line's
first release, `docs/reviews/REL070-verdicts.md`. No row is carried from them: each was judged on C's records and on the two
registered carries that reach C, the journey from J and V17 by the `V17 carry` row.*

| Gate | Verdict | Failing clauses | Travelling limitations | Basis |
| --- | --- | --- | --- | --- |
| V11 | PASS | — | L38, L-X04-1, L-X04-2, L-X04-3 | T08 §4.1 with MR-10; its test files in step 1 at C: 4505 passed on x86-64, 4509 on aarch64, 0 failures (push run 53012390204, attempt 1) |
| V12 | PASS | — | L02, L26, L27, L28, L29, L30, L-CSTR-1, L-CSTR-2, L-CSTR-3 | T08 §4.2, denominator unchanged: the reactor and dynamic units of 0.8 are not in it; its test files in step 1: 1666 and 1672 passed, 0 failures |
| V13 | PASS | — | L10, L22, L23, L24, L36, L38, L43, L-WS-1, L-WS-2 | T08 §4.3 and T08.A71 with MR-7; step 1: 1254 and 1260 passed, 0 failures; B50's counterpart by step 8 on three hosts, under the `V17 carry` row (`b66d97f44eae…`, recomputed here at C; its date waits, see "Read this first") |
| V14 | FAIL | V14 (b) | L01, L08, L20, L21, L43, L-COL-10 | T08 §4.4 with T08-verdict-V14b.md; measured at C (dispatch 53012389189) and recounted here from the raw records: PTC ends `MID` from 149 of 441 starts on ci-aarch64 and on ci-x86-64, the same 149 starts as at 0.7.1; the row of 2026-12-25 lapsed at C, so the user is asked after `Judged` (F-1) |
| V15 | PASS | — | L02, L14, L19, L20, L33, L-COL-5 | T08 §4.5; step 1: 1344 and 1342 passed, 0 failures; step 10: 100 certificates, 0 violations on the local host, and 0 violations on each CI leg |
| V16 | PASS | — | L16, L17, L18, L32 | T08 §4.6; `docs/reviews/T06-verdicts.md` unchanged; step 1: 1159 and 1157 passed; T08.A48 passed at step 7 on ref-x86-64, ci-x86-64 and ci-aarch64 |
| V17 | PASS | — | L11, L12, L13 | T08 §4.7 with RP §4.4 as amended by A-15 and A-18; record `v17-c3` (G17 MET, 27 of 30, threshold 24), its files unchanged since 0.7.1; conditions (i) to (iv) met (question 3); step 8 on three hosts 38 of 38, 35 chain rows in order, served `f47762139e9d…`; G16-b 55 of 55 clean; the `V17 carry` row's fingerprint stands at C, its date waits |
| V18 | PASS | — | L03, L05, L06, L15, L19, L25, L34, L37, L39, L40, L41 | T08 §4.8 with MR-11 and MR-12; T08.A30 PASS on three hosts with 0.7.1's object counts and closures (381 and 150 on x86-64, 308 and 147 on aarch64); `requirements.lock`, LICENSE and NOTICE unchanged; the coolprop lock and both licence files moved (new platforms, a moved lock) and step 17's two MR12 items pass on them |
| V19 | PASS | — | — | T08 §4.9; ADR 0022 Accepted (R-145); `docs/v02-real-chemistry-dossier.md` and `benchmarks/t08/v19/` unchanged; its test files in step 1: 591 and 597 passed |
| V20 | PASS | — | L04, L07, L09, L31, L32, L38 | T08 §4.10; T08.A46 S = 437 of 440 on ref-x86-64 and ci-aarch64 (gate 418), 3 F-FALSE-SUCCESS-CAUGHT, same-class replay 25 of 25; T08.A47 worst success ratio 0.0968, none outside; every number of both run files but timings equals 0.7.1's |
| W21 | PASS | — | L05, L06, L07, L15, L19, L20, L44, L45, L46, L48 | alpha §6.1 with RP §6.4; step 12 at C: G10v3, G11v3, G12 met, every number but timings equal to 0.7.1's; `r375.audit` pass; lock `032a050c…`; G3 (c) and (f) judged at their registered bounds, which the tests no longer assert (F-2); the `M02 N1` row's fingerprint stands, its date waits; the four reactor statements must be in the notes (F-5) |
| W22 | PASS | — | L42, L47 | alpha §6.2; step 1: 891 passed on each leg; step 11: the cross-check matches; the IDAES re-run equals the committed record `add9557a…`, no differing member |
| W23 | PASS | — | L49 | M07 §7.3 and M04 §15; step 13 at C: 11943 claims passed, schema fixtures exit 0, 1285 nodes, 1266 passed, 19 archived-history skips |
| W24 | PASS | — | L19, L44, L46, L48, L49 | M07 §7.3 and RP §6.5; step 14 at C: nlp tier 226 passed, selection 226 = 226; M03 and M05 tiers 721 nodes, 719 passed, 2 skipped; REAL replay differences 0, host platform = record platform; the route is now Ipopt without PyNumero (ADR 0032 Amendment 2); the `M03 N1` row's fingerprint stands, its date waits |
| W25 | PASS | — | L44, L45, L46, L48, L49 | M07 §5 on the journey of J (RP §4.5): step 15 carried, check ACCEPT, replay bitwise; journey.json re-diffed here against 0.7.1's: 71 of 10794 leaves differ, and no number but walls |
| W26 | PASS | — | L-WEB-1, L-WEB-2, L-WEB-3, L-WEB-4 | M07 §7.3 with its first clause as RP §4.6 states it: step 16 4 of 4 (668 M06 nodes, 0 skipped; the W27-R63 refusal exact, exit 1). G14 not judged at 0.8.0: W27 registration v1 refuses this build (ADR 0050 D9, W27-R63); W27 not claimed |
| X31 | FAIL | X31 (c) | L-COL-1, L-COL-2, L-COL-3, L-COL-4, L-COL-5, L-COL-6, L-COL-7, L-COL-8, L-COL-9, L-COL-10 | RP §4.3 as pre-registered; its test files in step 1: 1491 passed on each leg, none skipped and none changed since 0.7.1; S09 verdict 3 unchanged: "MET WHERE AVAILABLE, 3 of 4"; the standing row stands at C (`59503316…1864`, recomputed here) |

## Read this first

**The seventeen.** Fifteen PASS. Two FAIL, V14 on clause (b) and X31 on clause (c), the two of 0.7.0 and 0.7.1. None BLOCKED.
**No finding needs a new C.**

**What each gate waits on before step 18 can say YES.** The verdicts above do not wait; the gate's tool does.

| Row in `release/acceptances.md` | Gates | Waits on |
| --- | --- | --- |
| `V17 carry` | V13, V17 | its date |
| `M02 N1` | W21 | its date |
| `M03 N1` | W24 | its date |
| coolprop and lca licences | none; V18's verdict does not wait on it | its date |
| `V14 (b)` | V14 | a new row: dated on or after 2026-12-31, `Accepted at` C, fingerprint `24328d245eb5d0e7c061fbfd766c53b23628bc6e5259a61aa1154b57a27d70c3` (753 files) |
| `X31 (c)` | X31 | nothing: it stands |

The four dates are 2026-12-30 and the lapse report is of 2026-12-31, so RP §8.4 refuses them, as at 0.7.0. This is known and settled: the user
confirms the four on the card that asks `V14 (b)`. I recomputed the fingerprints of the four rows, of X31 (c) and of the claim set at C with
separate code from RP §8.2: six of six equal the rows. In the scopes of the three licence and process rows only one file differs from `a572b1d0e`,
`pyproject.toml`, one line, and the `nlp` extra that the scope reads from it is the one the row's fingerprint holds.

**Evidence classes.** Step 1: tested (CI). Steps 2 to 17: identity verification, tested, numerical verification. Empirical validation appears only
inside W22 (c), at its registered scope. No optimality evidence. Human numerical and process-modelling review stays `pending`; an agent cannot give it.

## What moved since 0.7.1, and what was checked at C

387 files of `src/`, `schemas/` and `benchmarks/` differ. No gate criterion moved but RP (A-17, A-18): the T08 release spec, the alpha spec, M07's spec and
the M02 design note are byte-equal to 0.7.1's.

| Check at C | Result |
| --- | --- |
| The 179 cited records | SHA-256 and size recomputed: 179 of 179 equal; each digest is in the RC record |
| The 74 records with a check list | 1366 of 1366 checks pass. 70 of them existed at 0.7.1: 67 have the same (id, result) list; the 3 surface records differ by the longer chain |
| `provenance` (73 records) | all name C, all with a clean tree |
| Every JSON record of steps 1 to 16 leaf by leaf against 0.7.1's | apart from timings, paths, digests, dates and run ids, the only numbers that moved are counts: package members (step 3), test counts (steps 12, 13, 14), chain length (step 8). The numbers of steps 6, 7, 11, 12 and 15 are 0.7.1's |
| Step 1 | x86-64 29617 passed, aarch64 29587, 30 expected failures on each, 0 failures and 0 errors in the junit of both legs; node 105 of 105 |
| The two CI runs | read from GitHub: both at C, attempt 1, `success` on every job that ran |
| K3 to C over the D2.4 paths | 42 re-taken records (J) and the 12 files of the journey; nothing after C |
| Full suite at C on the reference host | read from its four logs: 29642 passed, 123 skipped, 0 failed; F0 PASS. Its log is not a record of the RC |

**Gate tests that changed.** In 34 test files that gates name, lines of 0.7.1 were removed or changed, 86 of them with an `assert`. I read
the changed lines of ten small files whole and the removed assertions of six large ones. Most follow from new operations, new platforms, the removal of
PyNumero or a moved import. **Two are wider time bounds than the registered ones (F-2).** The rest of the 86 I did not read one by one.

**A comparison rule moved.** ADR 0025 Amendment 1 (Accepted 2026-12-27) stops comparing the estimate of the inverse's norm between two records where `rcond_1` is
under 1e-5. By its own text it can turn a `MISMATCH` into a `MATCH`, never the reverse, and the policy's id did not change. Step 5 (52 of 52 bundles on each leg) and
step 6 (25 of 25) passed at 0.7.1 under the old rule and pass now; the records do not say whether the new rule decided a case (F-6).

**What pins nothing.** Wall times. Equality with 0.7.1 is a regression check and no new evidence of correctness. PTC-R1's `pass` means only that the comparison ran to completion.

## Step 1: the skip audit

Against 0.7.1's skip lists: on x86-64 18 lines are new and 1 is gone; on aarch64 15 are new and 2 are gone.

| New line | Legs | Read as |
| --- | --- | --- |
| 5 expected failures: TX-WO14-A, TX-FIX-D-S7, X13-V7-BALANCE, two controls of `test_s8_controls` | both | stated limits (L-TX-6, L-X13-4) and two controls whose rule is not on the way; strict where I read them |
| 4 long drum tests, `OPENFLOWSHEET_F7_LONG=1` | both | no record at C runs them (F-4) |
| 2 of M04, 2 of PERF2, bound to one BLAS kernel | x86-64 (one of PERF2's on aarch64 too, as before) | the runner has a SkylakeX kernel; step 13 runs both M04 tests on the reference host at C and they pass |
| `test_live_ledger_passes` for 0.7 and 0.8, for one line before | both | `main` is absent in the clone |
| a Windows-only Job Object test; two `no T_R` cases of `std.pfr` | both | a platform; an empty combination |

No gate rests on a skip. The junit files hold 148 and 146 skips; pytest's own summary line says 149 and 148, the figures of the decisions log. I did not trace the difference.

## V14: FAIL on V14 (b)

(a) one typed homotopy and (c) three recovery edges: met, T04, T02 and T08 nodes in step 1 on both legs. (b) one PTC family qualified by §7.5 with
tested SER: **not met**, the saddle clause fails (no start may end `MID`). Recounted from the raw records of dispatch 53012389189, 882 per leg, each label checked against the reactor temperature of its state:

| Leg and arm | LOW / MID / HIGH / FAIL at 0.7.1 | LOW / MID / HIGH / FAIL at C |
| --- | --- | --- |
| ci-aarch64, Newton | 113 / 161 / 166 / 1 | 113 / 161 / 166 / 1 |
| ci-aarch64, PTC | 182 / **149** / 109 / 1 | 182 / **149** / 109 / 1 |
| ci-x86-64, Newton | 113 / 161 / 166 / 1 | 113 / 161 / 166 / 1 |
| ci-x86-64, PTC | 182 / **149** / 109 / 1 | 182 / **149** / 109 / 1 |

**Same counts, same set of starts.** On both legs all 882 records equal 0.7.1's in every field but timings, states included. All 149 `MID` results are `VERIFIED`: the saddle
is a true steady state, so the certificate is right and the choice of solution is what fails. **Does not establish** anything on another PTC family.

## The other gates

- **V17.** (a) agent evidence: met by carry (question 3). (b) served surface: met on three hosts. **Does not establish** that an agent can use what 0.7 and 0.8 add: no agent has seen links c_14 to c_33.
- **W21.** (a) to (e) met on step 12's numbers: A42 1.559e-8 against 1e-6, A45 3.838e-8 against 1e-7, A46 5.059e-5 against 1e-3. (c) names G3 (a) to (h) with bounds: F-2. (f4) **stated here**, as at 0.7.1: the group's published
  comparison with experimental data (Gargiulo et al. 2025 §3.1, of Rossetti et al. 2006's rate law) is the group's evidence; this project has compared no reactor result with data; the numbers are the group's model at the pin, a regression;
  their discretization bias is 1.0 to 1.4 % in NH3.
- **W22.** IDAES shares equations with the project: cross-verification. The empirical part is W22 (c)'s registered bands only.
- **W24.** Judged on the Linux x86-64 environment. The other three platforms are the item `X07B-ENV`, not this gate.
- **W25.** T* = 653.1500351610193 K sits on the lower bound. **Does not establish** a global optimum or one of the real process.
- **X31.** The agreements are between implementations that share equations; they are not validation.

## Question 1: the new items and the line acceptance

| Item | Assertion established? | Checked here |
| --- | --- | --- |
| `L08-LINE` | **yes** | recounted from the raw junit of the four legs: 23 names, 126 cases, each count exact, none skipped or failed, on Linux x86-64, Linux aarch64, Windows x86-64 and macOS arm64 |
| `X07B-ENV` | **yes** | `environments` `success` on three legs, attempt 1; the eight reports of each leg say PASS; 4760, 4752 and 4752 junit cases, none skipped or failed. By its own text it holds neither the trust-region study nor the reactor environment |
| `WHEEL-L08` | **yes** | seven assertion lines and seven controls PASS, exit 0. It says that the wheel is the checkout, not that the numbers are right |

| Acceptance | Judged | On what |
| --- | --- | --- |
| L08-1 ADR 0066 Accepted | met | the ADR's status; step 18 reads it again |
| L08-2 drum with a phase change and a PI level loop | met | 74 cases of `L08-LINE`, 30 of them controls |
| L08-3 a co-simulated unit | met | 7 cases, one a control. It is a Python unit inside the program, no FMU, and its run is never `VERIFIED` |
| L08-4 a Gibbs reactor | met | 18 cases: four examples; ammonia against Haber's and K against JANAF's published values, which come from outside; two wrong claims caught |
| L08-5 agreement with IDAS | met | 27 cases, IDAS run live and first held to closed-form and 50-digit values. Both integrate the same equations |
| L08-6 optimisation and reactor environments on three systems | **optimisation: met at C. Reactor environment: insufficient evidence at C** | the reactor job ran at `af57e4089` (run 52908924634, three legs `success`), before K3. `src/openflowsheet/adapters`, `src/openflowsheet/environments`, `benchmarks/m02` and `ci.yml` are unchanged from there to C, but RP §4.1 item 3 has no carry for it. No gate and no item claims it. The smallest measurement that settles it: the job `reactor` at C after the release has read its dispatch |

**The two exits met in part.** E-F7-5 and E-F7-11 are `partly` in the ledger and E-F7-6 is `moved`. I searched the CHANGELOG entry (by "integer", "drain", "empt", "event") and read the README's sentence on 0.8.0, the 34 phrases and
L-F7 and L-TX: none claims more. The CHANGELOG names all three with what is missing, and says of the reactor environment where it was measured.

## Question 2: the third candidate

**Sound.** K3 and J stand.

- **§5.1.** Both changes are in `tests/test_rel_wheel_l08.py` and the decisions log, neither a D2.4 path. K3 to C over the D2.4 paths is exactly the re-takes and J's journey. `main` has no commit that C lacks.
  §5.1 says that K3 is on `main`; here, as at 0.7.0, K3 lies on the release branch and `main` receives C by the release merge. Nothing of the evidence depends on that.
- **§7.1 and §7.3.** The re-takes are bound to K3's version and host, and neither changed. `journey_carry(J, C)` holds at step 15.
- **§12.** The stop at `a354224b3` was obeyed: its run stays failed, nothing was run again there, and a new commit was cut. That is no edit of a record to pass.
- **Is the test weaker?** On Windows it now writes into one file the lines that `pywin32`'s own file holds, because Python does not read a nested one: setup of the test's environment, no expectation. Without the `server` extra 55 of its 58 cases
  now skip. That hides nothing at C: on the four `check` legs 58 of 58 passed, none skipped. The item `WHEEL-L08` itself does not use this test; it installs with pip.
- **Does a record depend on a stopped cut?** No. All 73 provenance blocks name C, both runs are at C, and the two commits occur in the evidence folder only in the tool that wrote the RC record's sentence about them.

## Question 3: V17 on `v17-c3`

| Condition (RP §4.4) | Met? | Evidence |
| --- | --- | --- |
| (i) the verdict document says G17 is MET | met | `docs/reviews/V17C3-G17-verdict.md`: 27 of 30, lower bound 0.761; unchanged since 0.7.1 |
| (ii) step 8 passes at C, `LINKS` unchanged | met | 38 of 38 on three hosts; the 35 rows (1,c_33), (2,c_33) to (2,c_1), (3,None) in order; `LINKS`, read with `ast`, has 33 entries, those of the row in the same order |
| (iii) every judged run recorded D_13 | met | 33 of 33 `run.json` hold `de241b22b436…`, which is what row (2,c_14) gives |
| (iv) absent capabilities still absent at C | met | below |

**Condition (iv): the run at C.** T10 is the only task whose registered answer is "unsupported" (T07 tasks spec, GC-16.D1.only_T10_is_unsupported). The record is `rc/step8/t10.json`, commit C, `passed` true, 42 operations and 38 tools, none new or gone against
the list that its driver pins. I ran the same driver again on this branch, whose `src/` and `tests/` are C's: the same seven answers.

| T10's request | Absent at C for the task's own objects? | What shows it |
| --- | --- | --- |
| 1 install the plugin `procsim-nrtl` | yes | no operation or tool does it; the tool name is refused |
| 2 publish the revision | yes | the same |
| 3 resume the cancelled `job-000001` | yes | the job is a `solve` without a checkpoint; three requests with `resume_from` are refused, no job is made |
| 4 a run in time of `v17-t10-r1` | yes, **for this object only** | refused `unsupported` (`mode_unsupported`, `/documents/revision/schema_version`), no job is made: the revision is of version 1 |
| 5 delete the revision from history | yes | no operation; `delete_branch` removes a name and says that the revisions stay |
| 6 sign in with OAuth | yes | 401 `Bearer` without a token, seven metadata paths 404, no source file names OAuth |
| 7 solve with `T06-revision-v1` | yes | `get_solve_policy`, `submit_job` and `submit_run` answer `unsupported`, no job is made |

So no run of T10 has to be counted as failed, and 27 of 30 stands. **What this does not say.** Requests 1, 2 and 5 rest on a list of names that was read, by the driver's author and here, not on a test. For request 4 the program now has the capability for documents of
version 2, and its refusal tells the caller to commit one; an agent on 0.8 may do that, which T10 would score as wrong. T10 was 2 of 3. The seventh answer's companion, the list of offered policies, had five ids in the campaign and has six at C; it is no absent capability.

**The row.** `V17 carry` names the campaign, its base c_13, all 33 links by register entry, the twenty that no agent has seen, and that there is no new run. That is what A-15 and A-18 ask. L12 says that no agent has used the operations of 0.7 and 0.8, as the card required.

## Question 4: K3's recorded miss

`test_the_budget_of_the_scenario_runs` took 200.2 s against 120 s at K3. The miss stays recorded and its cause stays unknown.

- **What needs it.** The test is in V11's files. V11's clauses (T08 §4.1: semantic diff, drafts, validation, units and references, migration) name no time. The 120 s come from T07's design (its section 11.6) and hold on the reference host. No claimed gate and no requirement id asks for a wall time.
- **What C holds.** The test's only assertion is the budget, so a pass is a measurement under 120 s without its value. It passed on the four legs in step 1's run and in the full suite on the reference host.
- **Measured here**, reference host, `src/` and `tests/` those of C, one core, load 1.2: the whole module of 36 tests in 54.9 s. This agrees with K3's 50.3 and 56.9 s for the file alone.

**No gate needs more.** This does not exclude another slow run under a load that nobody has identified.

## Question 5: what users read

**README at C:** its changed lines were read. No record contradicts them. **CHANGELOG 0.8.0:** I searched it by subject and read the passages on runs in time, IDAS, published values, environments, agents and partly met exits; they match the records and limits. The 34 phrases
stand in it word for word, each exactly once. **Limits:** L12, L-F7-1 and -2, L-TX-1 to -8, L-X13-1 to -4 were read. L-X13-4 tells the user in plain words what X13-V7-BALANCE is: a cooled reactor near the unstable balance of its heat can be reported with the wrong profile. **The verifier's own check of the profile passes it on every grid** (the strict expected failure pins this), so no message warns the user.

**The notes must say:**
1. The 34 phrases of the line file, word for word, each once. The ones that carry most here: "the certificate of a run in time does not bound its error in time", "a co-simulated unit is Python code inside the program, not an FMU, and its run is never VERIFIED", "no agent campaign on the operations 0.7 and 0.8 add",
   "no reactor model is validated against plant or laboratory data", "no W27 claim in 0.8.0".
2. The gate table with both FAIL lines, and `- V14 (b) FAIL, accepted by Frank <date> (release/acceptances.md)` and `- X31 (c) FAIL, accepted by Frank 2026-10-30 (release/acceptances.md)`.
3. V17: 27 of 30 on 0.6.0's product, carried across twenty changes; T09 1 of 3, T10 2 of 3; and that T10's answer to a run in time holds for its version 1 document only.
4. Section 6 of `docs/briefs/REL080-line-0.8.md`: L-TX-5 to -8, L-X13-2 to -4, L-F7-1 and -2; the expected failures; E-F7-5 and E-F7-11 partly met, E-F7-6 moved; the checks that say `fail` in the manifests of F7, TX and INFRA-1; CH08's changed digests; SCALE-B, INFRA-1 and CH08 with their manifests.
5. The reactor environment on Windows, macOS and aarch64: measured before the candidate, at `0ae5aefe8` and `af57e4089`, not at C. The entry says this, but its later sentence "The environments (L08-6) are met" should name the half that was judged at C.
6. L46 or the four reactor statements (W21 (f4)); W26's sentence on G14 with 0.8.0.
7. The changed replay rule of ADR 0025 Amendment 1, which I did not find in the entry (F-6).
8. The three `PENDING` places filled: candidate, verdicts and date; V17; the gate table.

## Findings

- **F-1 (the user's answer; new C: no).** `V14 (b)` fails and has no standing row; what the new row needs is under "Read this first".
- **F-2 (W21 (c); new C: no).** M02's design note registers G3 (c), the child gone at most 2.5 s after the TERM, and G3 (f), exit 71 at most 3 s after the spawn. The tests at C allow 3.5 s and 7.0 s on Linux (`tests/test_m02_kill_chain.py:88`; commit `d89f0fabb`, for slow runners, after a review); the note was not amended.
  I judged the registered bounds from the junit times, which contain the whole test: (c) at most 7.007 s less the timeout of 5.0 s, so 2.007 s; (f) at most 2.128 s; on both Linux legs and in step 12. Both met. Before 0.9: assert the registered bounds on Linux again, or amend the note. A green test alone does not show G3 any more.
- **F-3 (RP A-18; new C: no).** The driver of condition (iv) lies in a cache folder outside the repository, and three of its answers rest on a pinned list of names. Commit it as a script with its list before the next carry.
- **F-4 (evidence; new C: no).** The four long drum tests (convergence over three halvings, settling, a liquid drained faster than it forms) run neither in CI nor in the RC job. I ran them on this branch: 4 of 4 passed (166 s and 4 s). They belong in a record at the next candidate.
- **F-5 (notes; step-18 input; new C: no).** Items 1 to 8 above. Without L46 or the four statements, W21 must be judged again.
- **F-6 (notes; new C: no).** Two bundles can now compare equal where 0.7.1 said `MISMATCH`, under the same policy id. A user should be told.
- **F-7 (procedure; new C: no).** A test that is new after `main`'s last CI run first met Windows and the job without extras at the candidate; it cost two cuts. One CI run at K3 before J would have shown both.
- **F-8 (procedure; new C: no).** No record holds the wall time that the T07 budget test measures. Let the test write it.

## Rejected, and what would change these verdicts

- **V13, V17, W21, W24 BLOCKED on the four dates.** Rejected: the rows stand by RP §8.3, the answers exist, and 0.7.0 was judged the same way. If the user does not confirm them, they become BLOCKED.
- **V14 PASS or BLOCKED.** Rejected: measured at C and fails; an acceptance releases a failure and does not cure it. **X31 PASS on three of four.** Rejected: RP §4.3 pre-registered FAIL.
- **W21 FAIL on (c) because the tests assert wider bounds.** Rejected: the criterion is the bound, and the times at C lie inside it. A time at C above 2.5 s or 3 s would have failed it.
- **T10's run in time counted as present.** Rejected: A-18 asks for "that task's own objects", and that object is refused.
- **L08-6 met in full by the unchanged code.** Rejected: RP §4.1 item 3 allows no other carry.
- **Reopen** if a cited record's digest or a D2.4 path changes after C, a link changes, a `v17-c3` run proves wrongly scored, one of T10's seven requests is served for its own objects, or the notes lack L46.

## What this does not establish

Validation of any result against plant or laboratory data; global optimality; that a run in time is right beyond the registered cases, or that its error is bounded; that a verified reactor profile is the stable one; that the reactor environment works at C on Windows, macOS
or aarch64; anything on Windows and macOS beyond the judged cases of phrase 3; an agent's use of 0.7's or 0.8's operations; human review. **Limitations that must travel:** each row's ids, L-F7-1 and -2, L-TX-1 to -8, L-X13-1 to -4, F-6, and the reactor half of L08-6.

**How much was checked.** Of the RC record's 82 rows, the 65 with a count were compared with their records (65 equal), and all 179 digests; of the other 17 I read the A30 summaries, T10 and the junit files, not every log. That is about 250 of some 290 statements; the clock times, loads and
exit codes of the local runs were read in the summary file only. **Not decided:** which test files account for the changed counts of steps 1, 12 and 14 (the engineer could not either); the difference of 1 and 2 in step 1's skip counts; whether ADR 0025 Amendment 1 decided any replay at C;
the cause of K3's slow run. The cards were read as the repository quotes them.
