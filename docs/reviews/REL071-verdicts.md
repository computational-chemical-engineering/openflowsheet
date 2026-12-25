# REL071: verdicts on V11–V20, W21–W26 and X31 for `0.7.1`

**Release candidate:** `2944a87e01bf57dda23bac44a46f7e89058be474`   **Judged:** 2026-12-25   **By:** design lane (`verdict` agent)

*RP §4 and §9.2 step 3 (`docs/derivations/release-procedure.md`, with amendments A-15 and A-16). Line `0.7`
(`release/lines/0.7.json`, gate set `v0.7-gate-v1`). K3 = `ea2eab98`, J = `905fdb06`, host SMM-TR09 (`ref-x86-64`). In what
follows C is the commit above. Baseline: `docs/reviews/REL070-verdicts.md`, judged at 0.7.0's candidate `60a3cd7a`. No row is
carried from it: each was judged on C's records and on the two registered carries that reach C, the journey from J
and V17 by the `V17 carry` row.*

| Gate | Verdict | Failing clauses | Travelling limitations | Basis |
| --- | --- | --- | --- | --- |
| V11 | PASS | — | L38, L-X04-1, L-X04-2, L-X04-3 | T08 §4.1 with MR-10; its test files in step 1 at C: 4438 passed on x86-64, 4442 on aarch64, 0 failures (push run 51787632555, attempt 1); the counts of 0.7.0 |
| V12 | PASS | — | L02, L26, L27, L28, L29, L30, L-CSTR-1, L-CSTR-2, L-CSTR-3 | T08 §4.2, denominator unchanged; its test files in step 1: 1638 and 1644 passed, 0 failures |
| V13 | PASS | — | L10, L22, L23, L24, L36, L38, L43, L-WS-1, L-WS-2 | T08 §4.3 and T08.A71 with MR-7; step 1: 1208 and 1214 passed, 0 failures; B50's counterpart by step 8 on three hosts, under the `V17 carry` row (`680bf0a9…3f26`, recomputed here at C) |
| V14 | FAIL | V14 (b) | L01, L08, L20, L21, L43, L-COL-10 | T08 §4.4 with T08-verdict-V14b.md; measured at C (dispatch 51787649989) and recounted here from the raw records: PTC ends `MID` from 149 of 441 starts on ci-aarch64 and on ci-x86-64, the same 149 starts as at 0.7.0; the row of 2026-12-24 lapsed at C (four `src/` paths), so the user is asked after `Judged` (F-1) |
| V15 | PASS | — | L02, L14, L19, L20, L33, L-COL-5 | T08 §4.5; step 1: 1344 and 1342 passed, 0 failures; step 10 100 certificates, 0 violations, on the local host, and 0 violations on each CI leg |
| V16 | PASS | — | L16, L17, L18, L32 | T08 §4.6; `docs/reviews/T06-verdicts.md` unchanged; step 1: 1159 and 1157 passed; T08.A48 passed at step 7 on ref-x86-64, ci-x86-64 and ci-aarch64 |
| V17 | PASS | — | L11, L12, L13 | T08 §4.7 with RP §4.4 as amended by A-15; record `v17-c3` (G17 MET, 27 of 30, threshold 24), its files unchanged since 0.7.0; step 8 on three hosts 26 of 26, 23 chain rows in order, served `01991c15…f6a4`; G16-b 55 of 55 clean; the `V17 carry` row stands at C (question 3) |
| V18 | PASS | — | L03, L05, L06, L15, L19, L25, L34, L37, L39, L40, L41 | T08 §4.8 with MR-11 and MR-12; T08.A30 PASS on three hosts with 0.7.0's object counts and closures; `pyproject.toml` differs from 0.7.0's in the version only, no lock or licence file moved; step 17's MR12 items pass; the licence rows stand |
| V19 | PASS | — | — | T08 §4.9; ADR 0022 Accepted (R-145); `docs/v02-real-chemistry-dossier.md` and `benchmarks/t08/v19/` unchanged; its test files in step 1: 563 and 569 passed |
| V20 | PASS | — | L04, L07, L09, L31, L32, L38 | T08 §4.10; T08.A46 S = 437 of 440 on ref-x86-64 and ci-aarch64 (gate 418), 3 F-FALSE-SUCCESS-CAUGHT, same-class replay 25 of 25; T08.A47 worst success ratio 0.0968, none outside; every number of both run files but walls equals 0.7.0's |
| W21 | PASS | — | L05, L06, L07, L15, L19, L20, L44, L45, L46, L48 | alpha §6.1 with RP §6.4; step 12 at C: G10v3, G11v3, G12 met, every number but timings equal to 0.7.0's; `r375.audit` pass; reactor pin `6089593…`, lock `032a050c…`; `M02 N1` stands; the four reactor statements must be in the notes (F-4) |
| W22 | PASS | — | L42, L47 | alpha §6.2; step 1: 832 passed on each leg; step 11: the cross-check matches; the IDAES re-run equals the committed record `add9557a…`, no differing member |
| W23 | PASS | — | L49 | M07 §7.3 and M04 §15; step 13 at C: 11943 claims passed, schema fixtures exit 0, 1225 nodes, 1206 passed, 19 archived-history skips |
| W24 | PASS | — | L19, L44, L46, L48, L49 | M07 §7.3 and RP §6.5; step 14 at C: nlp tier 215 passed, selection 215 = 215; M03 and M05 tiers 713 nodes, 711 passed, 2 skipped (default-install refusals); REAL replay differences 0, host platform = record platform; `M03 N1` stands |
| W25 | PASS | — | L44, L45, L46, L48, L49 | M07 §5 on the journey of J (RP §4.5): step 15 carried, check ACCEPT, replay bitwise; journey.json re-diffed here against 0.7.0's: 71 of 10794 leaves differ (27 walls, 44 digests, commits and paths), no other number |
| W26 | PASS | — | L-WEB-1, L-WEB-2, L-WEB-3, L-WEB-4 | M07 §7.3 with its first clause as RP §4.6 states it: step 16 4 of 4 (668 M06 nodes, 0 skipped; the W27-R63 refusal exact, exit 1). G14 not judged at 0.7.1: W27 registration v1 refuses this build (ADR 0050 D9, W27-R63); W27 not claimed |
| X31 | FAIL | X31 (c) | L-COL-1, L-COL-2, L-COL-3, L-COL-4, L-COL-5, L-COL-6, L-COL-7, L-COL-8, L-COL-9, L-COL-10 | RP §4.3 as pre-registered; its test files in step 1: 1491 passed on each leg, none skipped; S09 verdict 3 unchanged: "MET WHERE AVAILABLE, 3 of 4"; the standing row stands at C (`59503316…1864`, recomputed here) |

## Read this first

**The seventeen.** Fifteen PASS. Two FAIL, V14 on clause (b) and X31 on clause (c), the two of 0.7.0. None BLOCKED.
**No finding needs a new C.** The user is asked for one new answer, `V14 (b)` (F-1), and not for `V17 carry` (question 3).

**Evidence classes.** Step 1: tested (CI). Steps 2 to 17: identity verification, tested, numerical verification. Empirical
validation appears only inside W22 (c), at its registered scope. No optimality evidence. Human numerical and
process-modelling review stays `pending`; an agent cannot give it.

## What moved since 0.7.0, and what was checked at C

`git diff` of the two candidates over the D2.4 paths: the version, the envelope pin with REL070's three harvest rows, the
README status, the re-taken records, the new journey, and the repair in three files of `src/`. No schema, lock, licence, gate
criterion but RP (A-16), registered reference, `scripts/m07a_rc.py` or `v17-c3` file moved.

| Check at C | Result |
| --- | --- |
| The 148 cited records | SHA-256 and size recomputed: 148 of 148 equal; each is in the RC record with its digest |
| The 70 records with a check list | 1322 of 1322 checks pass; the same (id, result) list as 0.7.0's in 70 of 70. This confirms the engineer's claim |
| `provenance` (69 records) | all name C, all with a clean tree |
| Every JSON record leaf by leaf against 0.7.0's | the numbers that moved: walls and other timings, archive sizes, CI run ids, one node count (step 13), and last digits on ci-x86-64 in the PTC-R1 file and the replay's count of bitwise-equal floats |
| Step 1 | x86-64 26201 passed, 136 skipped, 25 xfailed; aarch64 26167, 138, 25; 0 failures in the junit files of both legs |
| Skips against 0.7.0 | aarch64: the same list. x86-64: four fewer (tests bound to one BLAS kernel, which this runner has), none new. No gate rests on a skip |
| Gate test files changed | four: the version string, the A10 pin pairs and the harvest size. No assertion was relaxed |
| Re-taken study records (42 files) | only `wall_s`, `solve_s` and `startup_s` moved among the numbers. The re-take proofs were read from the log, not re-run |
| The two CI runs | read from GitHub: both at C, attempt 1, `success`; `codehealth` red (informational, no step) |

**What pins nothing.** Wall times. Equality with 0.7.0 shows that the patch moved nothing; it is a regression check and no new
evidence of correctness. Step 17's PTC-R1 `pass` means only that the comparison ran to completion.

## V14: FAIL on V14 (b)

(a) one typed homotopy and (c) three recovery edges: met, T04, T02 and T08 nodes in step 1 on both legs. (b) one PTC family
qualified by §7.5 with tested SER: **not met**, the saddle clause fails. Recounted here from the raw records (882 per leg):

| Leg and arm | LOW / MID / HIGH / FAIL at 0.7.0 | LOW / MID / HIGH / FAIL at C |
| --- | --- | --- |
| ci-aarch64, Newton | 113 / 161 / 166 / 1 | 113 / 161 / 166 / 1 |
| ci-aarch64, PTC | 182 / **149** / 109 / 1 | 182 / **149** / 109 / 1 |
| ci-x86-64, Newton | 113 / 161 / 166 / 1 | 113 / 161 / 166 / 1 |
| ci-x86-64, PTC | 182 / **149** / 109 / 1 | 182 / **149** / 109 / 1 |

**Same counts, same set of starts.** Class and outcome are equal start by start in all four files. On ci-aarch64 every field
equals 0.7.0's. On ci-x86-64 the last digits differ in 662 of 882 runs (at most 5.4e-13 relative) because the runner's CPU
changed (Xeon 6973P-C, now EPYC 7763); against 0.6.0's file, taken on an EPYC 7763, all 882 records are identical. The classes lie
at 363.28, 364.66 and 378.55 K. **Does not establish** anything on another PTC family.

## The other gates

- **V17.** (a) agent evidence: met by carry (question 3). (b) served surface: met on three hosts. **Does not establish** that an
  agent can use what 0.7 adds: no agent has seen links c_14 to c_21.
- **W21.** (a) to (e) met on step 12's numbers: A42 1.559e-8 against 1e-6, A45 3.838e-8 against 1e-7, A46 5.059e-5 against 1e-3,
  A47 (b) 1.429e-8 against 1e-6. (f4) **stated here**: the group's published comparison with experimental data (Gargiulo et al.
  2025 §3.1, of Rossetti et al. 2006's rate law) is the group's evidence; this project has compared no reactor result with
  data; the numbers are the group's model at the pin, a regression; their discretization bias is 1.0 to 1.4 % in NH3.
- **W22.** IDAES shares equations with the project: cross-verification. The empirical part is W22 (c)'s registered bands only.
- **W25.** T* = 653.1500351610193 K sits on the lower bound. **Does not establish** a global optimum or one of the real process.
- **X31.** The agreements are between implementations that share equations; they are not validation.

## Question 1: the patch

**The wrong result is gone.** I ran the public route on `git archive` copies of v0.7.0 and C (`std.heater`, `p_spec` 2634450 K).
At 0.7.0: `validate` READY_FOR_SIMULATION, `solve` CONVERGED, VERIFIED. At C: READY_FOR_SIMULATION, then the job fails with
`parameter_quantity_invalid(f5, p_spec)` and no output. `t_spec` as a pressure and `pressure_drop` as a temperature
were VERIFIED at 0.7.0 too and are refused at C. Five wrong kinds put on two specifications are refused by both
(`quantity_kind_mismatch`), so in this document the hole was in the parameters only.

| Evidence at C | What it covers |
| --- | --- |
| `tests/f6/test_line08_kind.py`, 6 of 6 on both Linux legs in step 1 | wrong kind, wrong dimension, the public solve, a member of a map, a template's parameter, `std.pid`'s port-kind parameter |
| F0 in the clean installs, step 5 (52 bundles), step 6 | no registered result moved. They hold no document of this error |
| Step 17's `std.*` items; the separator case run here (same state digest `5b8ac721…` at both) | valid `std.*` documents still solve, with the same numbers |
| The 11 committed JSON documents with `std.*` units outside `evidence/`, scanned here | 69 parameter quantities, none of another kind than declared |
| Step 10 (100 certificates, 0 violations) | **not the error:** the same audit passed at 0.7.0 |

**Is a valid document refused?** None that gives each parameter its declared kind, in anything run at C. But C also refuses
some documents whose 0.7.0 result was right: `split_top` stated as `mole_fraction` instead of the declared
`dimensionless` was VERIFIED at 0.7.0 with the correct number, and is refused at C (F-2).
**Not covered:** `validate` still answers READY; a plugin's units (same code path, read, not run); the replay under 0.7.1 of a
0.7.0 bundle made from a wrong document; results already computed with 0.7.0.

## Question 2: RP amendment A-16

**Sound for 0.7.1.** It replaces the three sentences of §5.1 that need `main` and keeps K3, J, C, the RC job, the dates and the
order of §9.2. It agrees with §7.4, because `main` already carries the next version. I read `release.yml` and the rules of the
environment `pypi` (branch `main`, tags `v*`): a run dispatched from the tag can upload, and the job `gate` judges the
checked-out commit and refuses a tag on another one.

- **(a) kept so far.** v0.7.0 is an ancestor of K3, K3 of J, J of C. The eight commits up to K3 are the two of the repair and six
  of the procedure; no merge. Over all D2.4 paths v0.7.0 to K3 changes seven files, each accounted for. K3 to C changes only
  the 42 re-taken records and the 12 journey files; C to `8d5f266e2` changes no D2.4 path.
- **(b) not due yet.** No `release` run exists since the two of 2026-12-24. The branch is not pushed; control (iii) needs its push
  run green at the gated commit.
- **Controls that are missing (F-3; none changes C).**

## Question 3: does the `V17 carry` row cover 0.7.1?

**Yes, it covers 0.7.1. No, the user need not answer again.** The release card should state the carry and not ask for it.

- **The rule.** ADR 0055 (Accepted by the user, 2026-11-08) made per-release answers standing answers, "which the gate checks by
  fingerprint", and asks again only for a lapsed row. RP §8.3 gives four conditions, and none is a release number.
- **The conditions of RP §4.4 at C.** The G17 verdict and all campaign files are byte-equal to 0.7.0's (33 of 33 runs on D_13 was
  checked there); step 8 passes with `LINKS` unchanged (21, read with `ast`); the row names the campaign, every link and the eight
  that no agent has seen. The fingerprint, recomputed with separate code at C and at `60a3cd7a`, is `680bf0a9…3f26` at both.
- **The wording "to 0.7.0"** says where the question arose. Precedents: `M02 N1` says "in 0.5.0" and stood at 0.6.0 and 0.7.0;
  the row given for 0.5 stood at 0.5.1 and was not asked. The patch changes no tool description and adds no operation.
- **Do not edit the row** to say 0.7.1 (RP §8.4). It would have to be asked again if a link or the served digest changed, or if
  the user says that the answer was meant for 0.7.0 alone.

## Question 4: what users read

**README at C:** the diff was read whole; I found no claim that a record contradicts. The new sentence on `parameter_quantity_invalid`
is what I measured. **CHANGELOG at C:** each statement of the entry was compared with a run or the code. It holds, including "0.7.0
only" (v0.6.0's tree has no `std` package) and the older units (`P.efficiency` in K: INVALID, `parameter_kind_unsupported`, at both
versions; run on `thermal` only, read for the others). It lacks F-2. **Line file:** only `covers`, the REL071 names, the envelope
and the comment moved.

**The 0.7.1 notes must say:**
1. The error, in 0.7.0 only: a `std.*` parameter with a quantity of the wrong kind was used by its number and could be VERIFIED.
2. What to do: install 0.7.1, solve `std.*` flowsheets of 0.7.0 again, correct a refused parameter, and do not rely on the 0.7.0
   result of such a document. `validate` does not see it yet. F-2's sentence.
3. No other change: the numbers of the registered cases are 0.7.0's; no new operation; no new agent run.
4. The line's 29 phrases, each word for word and exactly once, with "no W27 claim in 0.7.0" as registered (DECISION K3-2). Beside it,
   in other words, that 0.7.1 does not claim W27 either.
5. The gate table with both FAIL lines, and `- V14 (b) FAIL, accepted by Frank <date> (release/acceptances.md)` and
   `- X31 (c) FAIL, accepted by Frank 2026-10-30 (release/acceptances.md)`.
6. What the verdicts rest on: L46 or the four reactor statements (W21 (f4)); W26's sentence on G14 with 0.7.1; V17 as in the 0.7.0
   notes (27 of 30 runs on 0.6.0's product, c_14 to c_21 unseen, T09 1 of 3, T10 2 of 3 and not measured on 0.7, 11 certificates not
   judged). The declared misses E-F5-2, E-F5-3 and E-F5-5 stay; name them or point to the 0.7.0 section.

## Findings

- **F-1 (the user's answer; new C: no).** `V14 (b)` lapsed at C. A new row must be dated on or after 2026-12-25, with `Accepted at` C and
  fingerprint `331d94d3c26872cd82fcf155fd194cc8e625ee3fbdd18c02e12b3ad9a2dc73bb`.
- **F-2 (notes; new C: no).** Proposed sentence: "A parameter stated in another kind of the same dimension, for example a split
  fraction as `mole_fraction`, is refused too; its 0.7.0 result can be right, but the document must state the declared kind."
- **F-3 (RP A-16; new C: no).** (1) Control (i) reads `src` only; it should read all D2.4 paths (done here). (2) No control
  says that the dry run ended `success` before the tag is pushed; for 0.7.1 the tag card should say it. (3) `main` does not
  hold the repair today (its two `application` files equal v0.7.0's), and control (iv) does not run the release's own tests
  after the merge: add `tests/f6/test_line08_kind.py`. (4) The list in (d) omits `release/acceptances.md`,
  `docs/requirements.yaml`, the register and RP. (5) Once a later line is released, "the README names the newest release" no
  longer points at the patch. (2) and (3) matter for 0.7.1; the others before A-16's next use.
- **F-4 (notes; step-18 input; new C: no).** Items 4 to 6 above. Without L46 or the four statements, W21 must be judged again.
- **F-5 (0.7.0's own pages; the user's choice; new C: no).** The `## v0.7.0` section of the CHANGELOG has no pointer to the error, and 0.7.0
  stays installable. Whether its GitHub notes get a warning, or PyPI's 0.7.0 is yanked, is outward-facing: ask on the release card.
- **F-6 (README; new C: no).** 0.7.0's F-6 stands: the README does not say that cost and LCA are Python-only, nor that
  `optimize` needs the nlp extra. The line's phrases say both.
- **F-7 (record; new C: no).** The one local failure at K3 (`test_wo_ledger.py`) was repaired after K3 outside the D2.4 paths. CI skips that
  node (no `main` in the clone), so at C only the engineer's log shows it green. No gate names it.

## Rejected, and what would change these verdicts

- **V17 BLOCKED because the row says "to 0.7.0".** Rejected: question 3. **V14 PASS or BLOCKED:** the clause was measured at C and
  fails; an acceptance releases a failure and does not cure it. **X31 PASS on three of four:** RP §4.3 pre-registered FAIL.
- **A new C for F-2** (admit kinds of equal dimension). Rejected: the manifest declares the kind, the older units refuse the same
  mistake, and equal dimension is not enough (a temperature difference in degC is not a temperature).
- **Reopen** if a cited record's digest or a D2.4 path changes after C, a link changes, a `v17-c3` run proves wrongly scored, the notes lack
  L46, or a wrong-kind parameter is found that still reaches VERIFIED at C.

## What this does not establish

Validation of any result against plant or laboratory data; global optimality; that no other wrong input can reach VERIFIED (I probed one
flowsheet's parameters and specifications); behaviour on Windows or macOS beyond F2-THREE-OS and L07-TURBINE; an agent's use of 0.7's
operations; human review. **Limitations that must travel:** each row's ids, F-2, `validate`'s READY, and item 6 of question 4.

**How much was checked.** Of the RC record's 78 rows, the 62 with a count were compared with their records (62 equal), and all
148 digests; of the other 16 I read the A30 lines and the junit files, and I compared nine step-17 logs with 0.7.0's. That is
about 230 of some 260 statements; the clock times and loads of the local runs were not checked. Not decided: whether 0.7.0's
bundles of wrong documents replay. Cards were read as the repository quotes them.
