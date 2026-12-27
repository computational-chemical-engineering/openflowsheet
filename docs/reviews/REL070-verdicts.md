# REL070: verdicts on V11–V20, W21–W26 and X31 for `0.7.0`

**Release candidate:** `60a3cd7a2c38dda6e1eac4b5b536e5802bdf6b3d`   **Judged:** 2026-12-24   **By:** design lane (`verdict` agent)

*RP §4 and §9.2 step 3 (`docs/derivations/release-procedure.md`, with amendment A-15). Line `0.7` (`release/lines/0.7.json`
at C2, gate set `v0.7-gate-v1`, inherits `0.6`; `claimed`, `not_claimed` and `clause` equal to the 0.6 line's, compared
here; `gates` differs only in `V17.documents`). K3 = `0aa42e02`, J = `b5a77800`, host SMM-TR09 (`ref-x86-64`). Seventeen
claimed gates, judged at C2 on C2's records and on the two registered carries that reach C2: the journey from J, and V17
by the `V17 carry` row accepted at C2. W27 is not claimed and has no row. Baseline: `docs/reviews/REL060-verdicts.md` (C' =
`139a20e7`, judged 2026-11-29); each of its rows was judged again on C2's evidence. In what follows C2 is `60a3cd7a`,
and `<C2>` in a path is its full id. The first cut `ce884f41` is named only in question 2; no row rests on it.*

| Gate | Verdict | Failing clauses | Travelling limitations | Basis |
| --- | --- | --- | --- | --- |
| V11 | PASS | — | L38, L-X04-1, L-X04-2, L-X04-3 | T08 §4.1 with MR-10; K06, T01, T06, T07, T08.A10, T08.A35 and M07a.A42 nodes green in step 1 on both Linux legs (push run 51469245905, attempt 1: x86-64 26160 passed, aarch64 26130 passed, 0 FAILED or ERROR lines) |
| V12 | PASS | — | L02, L26, L27, L28, L29, L30, L-CSTR-1, L-CSTR-2, L-CSTR-3 | T08 §4.2, denominator unchanged; T05 (1075), T05b and B10–B19 (147) nodes green in step 1 on both Linux legs, none skipped |
| V13 | PASS | — | L10, L22, L23, L24, L36, L38, L43, L-WS-1, L-WS-2 | T08 §4.3 and T08.A71 with MR-7; T01, T02, K03 (189) and B40–B49 nodes green in step 1; B50's counterpart: M07a.A51 green in step 1, digest and schemas by step 8 on three hosts, under the `V17 carry` row (`680bf0a9…3f26`, recomputed here) |
| V14 | FAIL | V14 (b) | L01, L08, L20, L21, L43, L-COL-10 | T08 §4.4 with T08-verdict-V14b.md; measured at C2: step 17's PTC-R1 item ran case `cfa994fe…` on both legs of dispatch 51469244729; recounted here from the raw records, PTC ends `MID` from 149 of 441 starts on ci-aarch64 and on ci-x86-64, the same 149 starts as at 0.6.0; no standing row at C2 (lapsed, 205 `src/` paths), so the user is asked after `Judged` (F-1) |
| V15 | PASS | — | L02, L14, L19, L20, L33, L-COL-5 | T08 §4.5; T02, T03 and T06 (ADV-05, THM-09) nodes green in step 1 on both Linux legs; step 10 100 certificates, 0 violations, on the local host, and 95 on each CI leg |
| V16 | PASS | — | L16, L17, L18, L32 | T08 §4.6; `docs/reviews/T06-verdicts.md` unchanged; T08.A48 (T06.A47, T06.A50) passed at step 7 on ref-x86-64, ci-x86-64 and ci-aarch64 |
| V17 | PASS | — | L11, L12, L13 | T08 §4.7 with MR-1, MR-2, MR-6 and RP §4.4 as amended by A-15; record `v17-c3` (G17 MET, 27 of 30, threshold 24), base D_13 in all 33 runs; step 8 on three hosts 26 of 26: rows (1,c_21), (2,c_21) … (2,c_1), (3,None), served `01991c15…f6a4` = D_21; G16-b 55 of 55 clean; the `V17 carry` row stands at C2 (`680bf0a9…3f26`, recomputed here); its date is refused by step 18 (F-1) |
| V18 | PASS | — | L03, L05, L06, L15, L19, L25, L34, L37, L39, L40, L41 | T08 §4.8 with MR-11 and MR-12; T08.A30 PASS on three hosts (381, 381 and 308 objects; required closures 150, 150, 147, equal to 0.6.0's); dependencies, extras and locks unchanged; step 17's MR12 items pass; licence rows stand (recomputed here) |
| V19 | PASS | — | — | T08 §4.9; ADR 0022 Accepted (R-145); `docs/v02-real-chemistry-dossier.md` and `benchmarks/t08/v19/` unchanged from 0.6.0's C' (git diff empty); A60–A64 nodes green in step 1 |
| V20 | PASS | — | L04, L07, L09, L31, L32, L38 | T08 §4.10; T08.A46 S = 437 of 440 on ref-x86-64 and ci-aarch64 (gate 418), 3 F-FALSE-SUCCESS-CAUGHT, same-class replay 25 of 25; T08.A47 worst success ratio 0.0968, none outside; 439 of 440 records equal 0.6.0's in every number but walls, one moved in its last digits (F-2) |
| W21 | PASS | — | L05, L06, L07, L15, L19, L20, L44, L45, L46, L48 | alpha §6.1 (ADR 0028 D7) with RP §6.4; step 12 at C2: G10v3, G11v3, G12 met, VERIFIED, every number but walls equal to 0.6.0's; `r375.audit` pass; reactor pin `6089593…`; `M02 N1` stands at C2 (recomputed here); the four reactor statements travel with this row's ids into the notes (F-4) |
| W22 | PASS | — | L42, L47 | alpha §6.2; M01 nodes and M02 G7, G8 in step 1; step 11: the cross-check matches the committed record; the IDAES re-run equals the committed record `add9557a…`, no differing member |
| W23 | PASS | — | L49 | M07 §7.3 and M04 §15; step 13 at C2: 11943 claims passed, schema fixtures exit 0, 1219 nodes, 1200 passed, 19 archived-history skips, all 281 M04 nodes passed |
| W24 | PASS | — | L19, L44, L46, L48, L49 | M07 §7.3 and RP §6.5; step 14 at C2: nlp tier 215 passed, selection 215 = 215; M03 and M05 tiers 713 nodes, 711 passed, 2 skipped (default-install refusals); REAL replay differences 0, host platform = record platform; M03 reference byte-identical; `M03 N1` stands at C2 (recomputed here) |
| W25 | PASS | — | L44, L45, L46, L48, L49 | M07 §5 on the journey of J = b5a77800 (RP §4.5): step 15 carried, check ACCEPT, replay bitwise; refined at 653.1500351610193 K, BOUND_LOWER; journey.json re-diffed here against 0.6.0's: 71 of 10794 leaves differ (27 walls, 44 digests, commits and paths), no other number |
| W26 | PASS | — | L-WEB-1, L-WEB-2, L-WEB-3, L-WEB-4 | M07 §7.3 with its first clause as RP §4.6 states it (RP.S19): step 16 4 of 4 (668 M06 nodes, 0 skipped; the 25 named nodes passed; the W27-R63 refusal exact, exit 1, no summary). G14 not judged at 0.7.0: W27 registration v1 refuses this build (ADR 0050 D9, W27-R63); W27 not claimed |
| X31 | FAIL | X31 (c) | L-COL-1, L-COL-2, L-COL-3, L-COL-4, L-COL-5, L-COL-6, L-COL-7, L-COL-8, L-COL-9, L-COL-10 | RP §4.3 as pre-registered; RC1–RC4 and the refusals green in step 1 on both Linux legs; S09 verdict 3 unchanged: "MET WHERE AVAILABLE, 3 of 4" (RC4 has one reference, BioSTEAM); the standing acceptance row stands at C2 (`59503316…1864`, recomputed here) |

## Read this first

**The seventeen.** Fifteen PASS (V11, V12, V13, V15, V16, V17, V18, V19, V20, W21, W22, W23, W24, W25, W26). Two
FAIL: V14 on clause (b) and X31 on clause (c), the two of 0.6.0. None BLOCKED. 15 + 2 + 0 = 17.

**The seven new items** of the 0.7 line establish what they assert, each within the scope stated in question 1.
**Line acceptance:** L07-1 to L07-6 met at C2; L07-7 met on FR.1 and FR.2, with FR.4's notes half open until the notes
are written. **The second candidate is sound;** nothing at C2 depends on the first cut. **V17's three conditions hold.**

**What step 18 needs and does not have (F-1).** The `V17 carry` row is dated 2026-12-23. The lapse report at C2 is dated
2026-12-24, and RP §8.4 requires a decision-item row on or after that date. `scripts/release_gate.py --line 0.7`,
run here read-only at `00e7dffb`, gives exactly that as a NO reason. The user's card waives RP §8.5's rule "on or after
`Judged`", which binds failure clauses, not this row. The same trap waits for `V14 (b)`: the engine refuses a new failure
row dated before `Judged`, and the pre-signed card is dated 2026-12-21. One new answer from the user, dated on or after
2026-12-24 and naming both rows, cures both. It needs no new C.

**V14 (b), for the pre-signed re-acceptance:** the numbers are identical to 0.6.0's on both legs (table under V14).

**Evidence classes.** Step 1: tested (CI). Steps 2 to 17: identity verification, tested, numerical verification. Empirical
validation appears only inside W22 (c), at its registered scope. No optimality evidence anywhere. No scientific review
is claimed: human numerical and process-modelling review stays `pending`, and an agent cannot give it.

## The user's answers each row waits on (`release/acceptances.md` at `00e7dffb`)

Fingerprints were recomputed here with separate code at C2 and at each row's `Accepted at`.

| Item | State at C2 | Bears on | To ask |
| --- | --- | --- | --- |
| `V14 (b)` | **lapsed**: 205 paths under `src/openflowsheet/` differ; fingerprint at C2 `fa39555e2ba1b1e55bf823c81a11a305d741c8525cfdf69ebbda40c60c0bbf83` against the row's `6d092ba6…e18d` | V14 FAIL: not releasable until a new row | yes, dated on or after 2026-12-24 (F-1) |
| `V17 carry` | stands by RP §8.3: `680bf0a9…3f26`, equal at C2 and at its `Accepted at` C2; the row names the campaign, all 21 links and the eight no agent has seen | V13 (e), V17 (a): met | yes, the same answer again, dated on or after 2026-12-24 (F-1) |
| `X31 (c)` | stands (`59503316…1864`) | X31 FAIL, releasable | no |
| `M02 N1`, `M03 N1` | stand (`7de4c931…4680`, `e7a21cfb…ebfae`) | W21 (c), W24 (a): met | no |
| `coolprop and lca licences`, `Claim set` | stand (`0bb1c634…2ce7`, `f4a3cfbe…a881`) | V18 (MR-12); the claim set | no |

## Evidence and provenance

| Evidence | Produced by, where | What was checked here | Class |
| --- | --- | --- | --- |
| RC record `docs/REL070-rc-record.md` (78 rows) | build lane, SMM-TR09, clean detached worktree at C2, `release_rc.py --line 0.7` | 62 rows state `PASS (k/n)` for a JSON record with a check list: 62 of 62 equal the record. The other 16 rows hold logs, junit files or a job conclusion (11 without a result, "success" twice, the A30 summary line three times) | record |
| The 148 cited records (`rc/records.json`) | as above, 6 gzipped | SHA-256 and byte count recomputed: 148 of 148 equal; the RC record cites every one with its digest | provenance |
| The 65 `t08-rc-v1` records | the records | each has `provenance.commit` = C2 and `tree_clean` true; 334 of 334 checks `pass`; all 56 of 0.6.0's have a counterpart with the same (id, result) list, except the three step-8 records (18 to 26 by the new links); 9 are new | provenance |
| Raw JSON records of steps 2 to 17 | the records | compared leaf by leaf with 0.6.0's: the only numbers that moved are walls, load and gap times, counts named in this document, and one ensemble record (F-2) | numerical verification |
| Step 1 | CI push run 51469245905, attempt 1, the only attempt | x86-64 26160 passed, 140 skipped, 227 deselected, 25 xfailed; aarch64 26130, 138, 227, 25 | tested (CI) |
| Re-take proofs (RP §7.1) | build lane; decisions log, REL070-J2 | five G10, REAL and IDAES `PASS`, `other=0`; **read from the log, not re-run** (F-7 for the first REAL attempt) | provenance |

**What pins nothing.** Wall times. A record that recomputes to the same bytes shows determinism, not correctness: steps
14 and 15 compare with records taken at J on the same host the same night. Step 17's PTC-R1 `pass` means that the
comparison ran to completion; V14's measurement is the class counts.

## V11, V12, V13, V15, V16: PASS

The criteria are T08 §4.1, §4.2, §4.3, §4.5 and §4.6 as registered, with MR-7 and MR-10. Every clause that a step-1 node
answers was read from both legs' junit files, by module and by named assertion; no gate test file has a failure or an
xfail on either leg. Node counts per gate, x86-64 / aarch64 (passed): V11 4438 / 4442, V12 1638 / 1644, V13 1208 / 1214,
V15 1344 / 1342, V16 1159 / 1157.

- **Gate tests changed since 0.6.0.** 42 of 356 files changed, 4 were added, none deleted. The diffs were read: they add
  cases for the 0.7 surfaces and re-pin two binding digests for `wilson-ig-v2` (F6GAP-REPIN-2). No assertion was relaxed.
- **V13's clause on B50** is met only under the `V17 carry` row, as RP §4.4 states.
- **V15.** Step 10 now audits 100 certificates against 77, because the bundle set holds the new items' certificates.
- **They do not establish** correctness outside the registered cases, or any validation against data.

## V14: FAIL on V14 (b)

| Clause | Judgement | Evidence at C2 |
| --- | --- | --- |
| (a) one typed homotopy | met | T04 nodes in step 1, both Linux legs (283 each) |
| (b) one PTC family qualified by §7.5 with tested SER | **not met** | the saddle clause fails, measured at C2 and recounted here from the raw records (882 per leg, `provenance.commit` C2) |
| (c) three recovery edges | met | T04 §5.5's edges, T02 and T08.A33 nodes (24) in step 1 |

The numbers beside 0.6.0's, both recounted here from the raw `results-ci-*.json.gz` of each candidate:

| Leg and arm | LOW / MID / HIGH / FAIL at 0.6.0 (`139a20e7`) | LOW / MID / HIGH / FAIL at 0.7.0 (`60a3cd7a`) |
| --- | --- | --- |
| ci-aarch64, Newton | 113 / 161 / 166 / 1 | 113 / 161 / 166 / 1 |
| ci-aarch64, PTC | 182 / **149** / 109 / 1 | 182 / **149** / 109 / 1 |
| ci-x86-64, Newton | 113 / 161 / 166 / 1 | 113 / 161 / 166 / 1 |
| ci-x86-64, PTC | 182 / **149** / 109 / 1 | 182 / **149** / 109 / 1 |

**Identical.** The class of every one of the 882 runs is the same in all four records, so the 149 starts are the same
starts. On ci-aarch64 every field equals 0.6.0's. On ci-x86-64 the last digits of the end states differ in 662 of 882 runs
(at most 5.4e-13 relative), because the runner's CPU differs (EPYC 7763, now Xeon 6973P-C); the three classes lie at 363.28,
364.66 and 378.55 K, so no class is near a boundary. `benchmarks/t08/ptc_r1/` and `docs/reviews/T08-verdict-V14b.md` are
unchanged since 0.6.0's C'. **Does not establish:** that PTC is useless elsewhere, or anything on another PTC family.

## V17: PASS

| Clause | Judgement | Evidence |
| --- | --- | --- |
| (a) agent evidence | met by carry | question 3: the three conditions of A-15, each checked here |
| (b) served surface | met | step 8 on ref-x86-64, ci-x86-64 and ci-aarch64, 26 of 26 each; G16-b 55 of 55 clean and attributable |

**Does not establish:** that an agent can use what 0.7 adds. No agent has seen links c_14 to c_21. The campaign ran on
0.6.0's product, with one pinned model, over MCP only.

## V18, V19, V20: PASS

- **V18.** Extras, dependencies, `requirements*.lock`, the licence inventories and `adapters/external/` are unchanged since
  0.6.0's C'. `pyproject.toml` differs in the version, two package-data lines (`s05/components.yaml`,
  `x17-transport-v1.json`) and lint settings. The clean-install, wheel and lock records of steps 3 and 4 pass on both legs.
- **V19.** Nothing it reads has moved; its nodes (39) pass on both legs.
- **V20.** S = 437 of 440 on both judged classes against 418. One start (case NET-10, start 18) ends in a state that
  differs from 0.6.0's in the last digits, on both classes; its class, outcome and certificate status are the same (F-2).
  **Does not establish** a success rate outside the registered generator.

## Skip audit (step 1, attempt 1, R-376)

48 skip or xfail lines are new since 0.6.0 on x86-64 and 42 on aarch64. All but six are in test files that 0.6.0 did not have.
On both legs: 22 new xfails in F5, F6 and W3 test files, each naming its registered miss (among them Q8.A7, Q8.A5 and
Q5.A10), one blocked STAB1 skip, and 19 skips of F0-diff, PERF-2, ledger and X11 tests that need the reference host, a
local pack or a `main` branch. On x86-64 only: the six `test_t08_ptc_r1_diagnostic` nodes, because no committed results
exist for that runner's CPU model; they ran on aarch64. **Only those six are in a gate's files (V14), and no skip can turn
its FAIL into a PASS.** The xfails are the line's declared misses, which the notes must state (question 4).

## W21: PASS

| Clause | Judgement | Evidence at C2 |
| --- | --- | --- |
| (a) port mapping | met | M02 G4, G8, G9 nodes (35) in step 1; step 12's M02 tests with the reactor: 575 nodes, 574 passed, 1 skip (A47 (a)'s node; (b) decides); A47 (b) 1.429e-8 against 1e-6 |
| (b) accuracy contract | met | A42 1.559e-8 against 1e-6; A45 3.838e-8 against 1e-7; A46 5.059e-5 against 1e-3; G12 `VERIFIED`, `CONVERGED`; G12's record equal to 0.6.0's but for walls |
| (c) out-of-process execution policy | met | G3 to G5 nodes in step 1; `docs/support-matrix.md` at C2 still states `external-subprocess-v1` and "not a sandbox" (L45); `M02 N1` stands at C2 |
| (d) timeout | met | G3 (b) node; G11v3 met: 121 points a run, two runs, all equal |
| (e) provenance | met | G6 nodes; `r375.audit` pass and its audit file equal to 0.6.0's; reactor lock `032a050c…` and pin `6089593…` = ADR 0022's |
| (f) parent-model validation | met | (f1) to (f3) on C2's numbers. (f4) **stated here**: the group's published comparison with experimental data (Gargiulo et al. 2025 §3.1, of Rossetti et al. 2006's rate law) is the group's evidence; this project has compared no reactor result with data; the numbers are the group's model at the pin, a regression; their discretization bias is 1.0 to 1.4 % in NH3 (M02 §13). The notes' half is L46 (F-4) |

**Does not establish:** that the reactor is right (L46); aarch64 or cross-machine runs (L44, L15); a sandbox, Windows
support or concurrency across hosts (L45); loop convergence beyond G11's corners and centre (L48).

## W22 to W26: PASS

- **W22.** Steps 11's three checks pass; the committed cross-check and IDAES records reproduce byte for byte. IDAES shares
  equations with the project, so this is cross-verification; the empirical part is W22 (c)'s registered bands only.
- **W23.** The 19 skips are the archived-history cases of `test_evidence_manifests`; the higher node count (985 before) is
  that module's cases for new manifests.
- **W24.** The 2 skips are the default-install refusals, which cannot run where the extra is installed.
- **W25.** T* = 653.1500351610193 K sits on the lower bound (BOUND_LOWER), J* = 0.4524965242483627 mol/s. **Does not
  establish** a global optimum, an optimum of the real process, or anything outside the registered box.
- **W26.** The refusal of the W27 dry run is the registered outcome (exit 1). **Does not establish** G14 or usability.

## X31: FAIL on X31 (c)

Pre-registered in RP §4.3: S09's verdict 3 is "MET WHERE AVAILABLE, 3 of 4", because RC4 has one reference (BioSTEAM), and
nothing in 0.7 adds another. (a) and (b) are met: S02, S03, S08, S09 and S10 nodes are green on both legs, and
`docs/reviews/S09-verdicts.md`, `benchmarks/s03/` and `benchmarks/s09/` are unchanged. The standing row stands. The agreements
are between implementations that share equations; they are not validation.

## Question 1: the seven new items and the line acceptance

All seven records have the line file's assertion text, `exit 0`, `pass`, `provenance.commit` C2 and a clean tree.

| Item | Judgement | What the record shows; what it does not |
| --- | --- | --- |
| WHEEL-V2-TURBINE | established, 8 of 8 | outlet quality 0.933093792218471, off the 50-digit reference by 4.1e-16; enthalpy off by 2.2e-10 J/kg; replay bitwise both ways. One case, one fluid |
| WHEEL-V2-DECANTER | established, 2 of 2 | VERIFIED with three fluid phases found, worst amount error 3.8e-15; replay bitwise both ways. One case |
| WHEEL-X17 | established | 7 checks and 4 negative controls; each control fails exactly the expected check. Packaging, not the accuracy of any correlation |
| L07-TURBINE | established | the same 18 cases (19 nodes) pass on Linux x86-64, Linux aarch64, Windows x86-64 and macOS arm64 |
| L07-LINE | established | the same 18 cases (34 nodes) pass on both Linux legs |
| L07-EQUIV | established | corpus `7dd98273…`: EQ-1 to EQ-4 pass, 3 controls fail as they must; 8 of 9 equivalent, 1 `legacy_refused` (GP-M2), 78 pending. Not parity of any legacy family |
| VS1-AUDIT | established, narrow | 2 certificates, 20 rows: 14 pass, 6 `not_applicable` (one component), 0 fail. The corpus issues no version 2 certificate, so its part of the audit is empty; stability is a local search |

F2-THREE-OS, inherited, passes on the four legs (56 + 1 each).

| Line acceptance | Judgement at C2 | Basis |
| --- | --- | --- |
| L07-1 ADRs 0063, 0064, 0065 Accepted | met | the ADR headers; step 18's own ADR check says every one is Accepted |
| L07-2 Seider's VCM against Table 2.7 | met | L07-LINE; largest temperature difference 2.35 K. A comparison with a published flowsheet, not validation |
| L07-3 the turbine with no declared phases | met | L07-TURBINE on four platforms, WHEEL-V2-TURBINE from the wheel |
| L07-4 a decanter with vapour and two liquids | met | L07-LINE, WHEEL-V2-DECANTER |
| L07-5 a complete coverage matrix | met | L07-LINE. The matrix has 168 rows: 61 `built`, 56 `built_as`, 28 `internal`, 18 `limitation`, 5 `not_meaningful`. Complete means every pair is classified, not that every pair is built |
| L07-6 `std.*` proved equivalent | met in the reading G4.1 to G4.6 registered | L07-EQUIV. GP-M2 is counted by the registered rule, not as an equivalence |
| L07-7 preview parts frozen | met on FR.1 and FR.2; FR.4 open | the preview-slot nodes pass at C2; the draft lists registered and preview slots and the 0.9 deferral, and FR.4 closes when the notes land with that list |

## Question 2: the second candidate (K3 `0aa42e02`, J `b5a77800`, C2 `60a3cd7a`)

**Sound.** The first cut stopped under RP §12, because two tests pinned digests that move with the version string.

- **What changed after J.** 12 journey files, 6 files under `docs/`, `tests/test_perf2_reconstruct.py` and
  `tests/x17/test_x17_exposure.py`. No D2.4 path and no lock file changed after the journey tree, so RP §5.1's ancestry rule
  holds and the re-takes at J remain valid (§7.1). K3 and J are ancestors of C2.
- **The two tests (R-1135).** Each first asserts that the version member equals the running `__version__`, then hashes
  the content with that one member held at `0.7.0.dev0`. Both pinned digests are unchanged and both tests pass on both
  Linux legs at C2, so every other byte is proved equal. That is §7.3's rule (the version is provenance; a recorded ruling,
  not an edited expectation). The user accepted it on card `ofs-line07-rel070-c2`, choice A; I read the brief, not the card.
- **Dependence on the first cut.** None found. Every record names C2; a search of C2's evidence for the first cut's id and
  its two CI run numbers finds only the text of a copied tool.

## Question 3: V17 on `v17-c3` (RP §4.4 as amended by A-15)

| Condition | Judgement | Checked here |
| --- | --- | --- |
| (i) the campaign's document says G17 is MET | met | `docs/reviews/V17C3-G17-verdict.md`: 27 of 30, threshold 24, exact lower 95 % bound 0.761402, zero terms 0. Not re-scored here |
| (ii) step 8 passes at C2 with `LINKS` unchanged | met | 26 of 26 on three hosts, 23 rows in §4.4's order, each strip giving its registered digest; both extracts of the row reproduce at C2 |
| (iii) every judged run recorded D_13 | met | 33 of 33 `run.json` files hold `de241b22…fd94`; 266 of 266 campaign files match `SHA256SUMS` |

**What the row says.** It names the campaign, the base c_13, all 21 links, the eight that no agent has seen, and the
alternative, a campaign `v17-c4` on 0.7's surface. Two reservations travel. First, the campaign does not measure task T10
on 0.7: the reference answer for T10 no longer matches the list of policies that 0.7 offers (`F6-compiled-v1` was added,
Amendment F8-1). Second, c_19 is named by its ADR amendment, PRISMA-A2, not by a register entry (F-5).

## Question 4: what 0.7.0 changes for users

**README at C2.** I read the whole diff since 0.6.0 and found no statement that contradicts a record. K3 acted on 0.6.0's
F-5 (which runs write bundle v2 is now said) and F-6 (the two items judged on Windows and macOS are named). **F-7 is not
acted on** (F-6 here). The README no longer says that human review is pending; the commit cites the user's card
`ofs-line07-review-wording-2`, choice A, and the notes draft keeps that sentence.

**CHANGELOG.** `## Unreleased` at C2 holds four package sections (X11, X09, PrISMa, X17). I found no statement in them
that contradicts a record, but did not compare them line by line. It is not the release entry; the draft replaces it.

**The notes draft** (`docs/briefs/REL070-notes-draft.md`). The line's 29 phrases are each present exactly once and in
order. TB.3's and G4.5's sentences are there word for word. The declared misses are stated: E-F5-2 at 75 of 82, and E-F5-3 and
E-F5-5 as partly met. Seven `PENDING` marks remain. The entry has 95 bullets and table rows. I compared 25
statements with the manifests or records they rest on: 23 agree and 2 do not (F-2, F-3). I did not compare the rest.

## Findings

- **F-1 (blocks step 18; the user's answer; new C: no).** As stated under "Read this first". `V17 carry`: RP §8.4's second
  bullet and `standing()` in `scripts/release_gate.py`. `V14 (b)`: `scripts/v0_2_gate.py` refuses a failure row dated before
  `Judged`, and RP §8.4's first sub-bullet says the same. Both cards waive "RP §8.5's 'dated on or after Judged'" and
  neither the gate nor the engine reads a waiver. **Not the cure:** re-dating a row without a new answer, or relaxing the
  check after seeing it fail.
- **F-2 (notes text; new C: no).** The draft says "Version 1 flowsheets, their hashes, bundles and replays are unchanged".
  That is wider than the evidence, in two ways. (1) The identity of `wilson-ig-v2` moved, as the draft's own digest table
  says, and F0 re-registered 10 rows for it (`s11-gp/GP-*`). A replay compares `model_version` exactly
  (`src/openflowsheet/run/compare.py:72, :82`), so a 0.6.0 bundle on that method may not match. I read that and did not run
  it. (2) One of the 440 ensemble starts, NET-10 start 18, ends at a state that differs from 0.6.0's by at most 1.5e-11 in
  any variable's SI unit on ref-x86-64, with 349 property calls instead of 353. I reproduced both records' state digests and traced the
  change to the merge of X08 (`b0ededd3`; the merge before it still gives 0.6.0's bytes). That merge carries R-1085 and
  R-1086, the registered changes to Newton's landing on a zero bound; I did not isolate the line. The F0 corpus does not
  contain this start. A true sentence: "The registered version 1 corpus gives the same numbers bit for bit; the
  identity of `wilson-ig-v2` moved, and a start outside the corpus can differ in its last digits (R-1085, R-1086)."
- **F-3 (notes text; new C: no).** "completed 27 of 30 registered tasks" should be 27 of 30 **runs**: there are ten tasks,
  three runs each. The G17 verdict lists limitations to carry; the draft lacks two of them: 11 certificates that were
  not judged, and tasks T09 at 1 of 3 and T10 at 2 of 3.
- **F-4 (notes; step-18 input; new C: no).** The section must gain the gate table with both FAIL lines, L46 or the four
  reactor statements of W21 (f4), and W26's sentence on G14 with version 0.7.0. Without L46, W21 must be judged again.
- **F-5 (register; new C: no).** RP §4.4 says every link has a register entry. The register names no entry for c_19. Its
  content is decided in ADR 0062 Amendment PRISMA-A2 (Accepted) and R-1114, and its digest and strip reproduce, so I hold
  the condition met; a strict reader could object. One entry for c_19, before step 18, removes the objection.
- **F-6 (README; a fix needs a new C; not required).** 0.6.0's F-7 stands: the lead says Python, the command line, HTTP and
  MCP "run the same operations with the same results", beside cost and LCA, which are Python-only, and the Install table
  does not say that `optimize` needs the nlp extra. The line's phrases say both. For the 0.8 README pass.
- **F-7 (procedure; new C: no).** The first REAL re-take failed its proof (`other=249`): a CPU quota of 2 cores made
  reactor children time out. RP §12 forbids a re-run to pass. The log cites the user's card
  `ofs-line07-rel070-real-rerun` for one re-run with 8 cores and nothing else changed, and that run gives `other=0`. The
  criterion was not touched, so I accept J. Both attempts belong in the release report. RP should register the core count.
- **F-8 (procedure; new C: no).** K3 was checked with `test_rel*.py` only, so the two version-moved digests surfaced in CI
  at the first cut. The full suite should run at K3 before J.
- **F-9 (wording; new C: no).** L07-EQUIV's log prints `not_equivalent` for GP-M2 at step 1, a binary label, while EQ-2
  classifies it `legacy_refused`. Not a contradiction; quote the class, not the label.

## Alternatives considered and rejected

- **V17 BLOCKED because step 18 refuses the row's date.** Rejected. RP §4.4 rests the verdict on a row that stands by §8.3,
  and it does. The date is a step-18 condition and stays a step-18 NO until it is cured.
- **V17 BLOCKED because c_19 has no register entry.** Rejected for the reason in F-5, and stated so that it can be reopened.
- **V14 PASS or BLOCKED.** The clause was measured at C2 and fails; an acceptance releases a failure and does not cure it.
- **X31 PASS because three of four references agree.** RP §4.3 pre-registered this reading as a FAIL.
- **V20 downgraded for the moved start.** T08 §4.10 registers S, the ratio and same-class replay, not equality with an earlier release.
- **A third candidate for F-2 to F-9.** None changes a D2.4 path that a clause reads.

## What would change these verdicts

- V17 and V13: the user declines the carry, a link changes, or a `v17-c3` run is shown to be wrongly scored. Then BLOCKED
  until a campaign on 0.7's surface.
- V14: a PTC family that passes §7.5's saddle clause on both registered platforms. X31: a second independent reference for RC4.
- W21: notes without L46, or a reactor lock or pin other than the ones above.
- Any row: a change to a D2.4 path after C2, or a cited record whose digest no longer matches.

## What this does not establish

Validation of any flowsheet, reactor or `std.*` result against plant or laboratory data. Global optimality. Behaviour on
Windows or macOS beyond F2-THREE-OS and L07-TURBINE. An agent's use of any operation new in 0.7. Accuracy of the transport
correlations or of the adsorbed-phase model against measurements. Parity of any legacy unit family. Human review.

**Limitations that must travel** into the manifest and the notes: each row's ids above; the declared misses E-F5-2, E-F5-3
and E-F5-5; V17's two reservations and F-3's two limitations; the empty corpus part of VS1-AUDIT; the 78 pending
equivalence cases; F-2's corrected sentence; W26's sentence on G14.

## How much was checked

Of the RC record's 78 rows, 62 results and all 148 digests were compared with the records; the other 16 rows carry no check
list, and I read the A30 lines and the junit files among them. Step-1 nodes were read from both junit files, not re-run.
The only computation run here was the NET-10 start (F-2) at 0.6.0's C', C2 and four merges between them. Not
decided: whether a 0.6.0 bundle on `wilson-ig-v2` replays under 0.7.0, and the uncompared statements of the notes draft.
Signed cards were read as the repository quotes them; I did not run the Desk verifier.
