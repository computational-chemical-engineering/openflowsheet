# REL060: verdicts on V11–V20, W21–W26 and X31 for `0.6.0`

**Release candidate:** `139a20e774ee45c506a7577414f01231e12b5b42`   **Judged:** 2026-11-29   **By:** design lane (`verdict` agent)

*RP §4.7 and §9.2 step 3 (`docs/derivations/release-procedure.md`). Line `0.6` (`release/lines/0.6.json` at C', gate
set `v0.6-gate-v1`, inherits `0.5`; `claimed`, `not_claimed`, `clause` and `gates[*]` equal to the 0.5 line's,
compared here; `changed` names only `changelog_what_it_is_not`, seven `gate_set` fields and `rc_items`, which gains
WHEEL-F2 and F2-THREE-OS), K3' = `8583730c`, J' = `412dd30b`, host SMM-TR09 (`ref-x86-64`). Seventeen claimed gates,
judged at C' on C''s records and on the two registered carries that reach C': the journey from J', and V17 by the
`V17 carry` row renewed at C'. W27 is not claimed and has no row. With D2 deferred every row is judged here.
Baseline: `docs/reviews/REL051-verdicts.md` (C' = `ee934680`, judged 2026-11-23); each of its rows was re-judged on
C''s evidence, none carried unchecked. In what follows C' is `139a20e7` and `<C'>` in a path is its full id. The first
cut C = `c9380cac` is named only where the second cut is judged; no row rests on it.*

| Gate | Verdict | Failing clauses | Travelling limitations | Basis |
| --- | --- | --- | --- | --- |
| V11 | PASS | — | L38, L-X04-1, L-X04-2, L-X04-3 | T08 §4.1 with MR-10; K06, T01, T06 and T07 nodes, T08.A10, T08.A35 and M07a.A42 green in step 1 on both Linux legs (push run 46203913060, attempt 1: x86-64 22109 passed, aarch64 22073 passed, 0 FAILED lines); X06's re-scoped U08 (three refusal tests removed with the limitation ADR 0078 lifted, one re-scoped test added) read here, no assertion relaxed |
| V12 | PASS | — | L02, L26, L27, L28, L29, L30, L-CSTR-1, L-CSTR-2, L-CSTR-3 | T08 §4.2, denominator unchanged; T05, T05b and B10–B19 nodes green in step 1 on both Linux legs, none skipped |
| V13 | PASS | — | L10, L22, L23, L24, L36, L38, L43, L-WS-1, L-WS-2 | T08 §4.3 and T08.A71 with MR-7; T01, T02, K03 and B40–B49 nodes green in step 1; B50's counterpart: M07a.A51 green in step 1, digest and schemas by step 8 on three hosts (15 chain rows each), under the `V17 carry` row renewed at C' (`f35ce5d5…bd37`, recomputed here); see F-2 |
| V14 | FAIL | V14 (b) | L01, L08, L20, L21, L43, L-COL-10 | T08 §4.4 with T08-verdict-V14b.md; measured at C': step 17's PTC-R1 item ran case `cfa994fe…` on both legs of dispatch 46203912943, results with `provenance.commit` C'; recounted here from the raw records, PTC ends `MID` from 149 of 441 starts on ci-aarch64 and on ci-x86-64; T04, T02 and T08.A33 nodes green in step 1; no standing row at C' (lapsed, 93 `src/` paths), so the user is asked after `Judged` (F-1) |
| V15 | PASS | — | L02, L14, L19, L20, L33, L-COL-5 | T08 §4.5; T02, T03 and T06 (ADV-05, THM-09) nodes green in step 1 on both Linux legs; step 10 77 certificates, 0 violations, on the local host and every CI leg |
| V16 | PASS | — | L16, L17, L18, L32 | T08 §4.6; `docs/reviews/T06-verdicts.md` unchanged; T08.A48 (T06.A47, T06.A50) passed at step 7 on ref-x86-64, ci-x86-64 and ci-aarch64, 12 of 12 each |
| V17 | PASS | — | L11, L12, L13 | T08 §4.7 with MR-1, MR-2, MR-6 and RP §4.4; the `V17 carry` row (thirteen links) stands at C' (`f35ce5d5…bd37`, recomputed here); step 8 on three hosts, 18 of 18 each: rows (1,c_13), (2,c_13) … (2,c_1), (3,None), served `de241b22…fd94` = D_13, the strips give `ba4b5ce5…`, `8eee5313…`, `f7ec3c94…` (0.5.1's served digest) … `171dd768…`, with v17-c2's texts `6d13e13d…`; G16-b 40 of 40 clean; the row's answer is the user's general release authorization, to be confirmed (F-2) |
| V18 | PASS | — | L03, L05, L06, L15, L19, L25, L34, L37, L39, L40, L41 | T08 §4.8 with MR-11 and MR-12; T08.A30 PASS on three hosts (381, 381 and 308 objects; required closures 150, 150, 147; check content equal to 0.5.1's); extras and dependencies of `pyproject.toml` equal to 0.5.1's; step 17's MR12 items pass; licence rows stand (recomputed here) |
| V19 | PASS | — | — | T08 §4.9; ADR 0022 Accepted (R-145); `docs/v02-real-chemistry-dossier.md` and `benchmarks/t08/v19/` unchanged from 0.5.1's C' (git diff empty); A60–A64 nodes green in step 1 |
| V20 | PASS | — | L04, L07, L09, L31, L32, L38 | T08 §4.10; T08.A46 S = 437 of 440 on ref-x86-64 and ci-aarch64 (gate 418), 3 F-FALSE-SUCCESS-CAUGHT, same-class replay 25 of 25; T08.A47 12 of 12 on three hosts, worst success ratio 0.0968; check content equal to 0.5.1's |
| W21 | PASS | — | L05, L06, L07, L15, L19, L20, L44, L45, L46, L48 | alpha §6.1 (ADR 0028 D7) with RP §6.4; step 12 at C': G10v3, G11v3, G12 met, reproduce MATCH, VERIFIED, every number equal to 0.5.1's; `r375.audit` pass; reactor pin `6089593…`; `M02 N1` stands at C' (recomputed here); the four reactor statements travel with this row's ids into the notes (F-3) |
| W22 | PASS | — | L42, L47 | alpha §6.2; step 1: M01.A05–A22, A34, A37, M02 G7, G8 nodes; step 11: cross-check matches (0.012675, 0.040096, 0.042371 against 0.02, 0.05, 0.05); IDAES re-run equals the committed record `add9557a…`, no differing member |
| W23 | PASS | — | L49 | M07 §7.3 and M04 §15; step 13 at C': 11943 claims passed, schema fixtures exit 0, 985 nodes, 966 passed, 19 archived-history skips, all 281 M04 nodes passed (including the two x86-64 platform skips of step 1) |
| W24 | PASS | — | L19, L44, L46, L48, L49 | M07 §7.3 and RP §6.5; step 14 at C': nlp tier 215 passed, selection 215 = 215, both inventory checks pass; M03 and M05 tiers 713 nodes, 711 passed, 2 skipped; REAL replay differences 0, host platform = record platform; M03 reference byte-identical; `M03 N1` renewed at C' on a signed card and stands (recomputed here) |
| W25 | PASS | — | L44, L45, L46, L48, L49 | M07 §5 on the journey of J' = 412dd30b (RP §4.5): step 15 carried, check ACCEPT, replay bitwise; refined at 653.1500351610193 K, BOUND_LOWER; journey.json re-diffed here against 0.5.1's: 71 of 10794 leaves differ (27 walls, 43 digests, 1 path), no number |
| W26 | PASS | — | L-WEB-1, L-WEB-2, L-WEB-3, L-WEB-4 | M07 §7.3 with its first clause as RP §4.6 states it (RP.S19): step 16 4 of 4 (668 M06 nodes, 0 skipped; the 25 named nodes passed; the W27-R63 refusal exact, exit 1, no summary). G14 not judged at 0.6.0: W27 registration v1 refuses this build (ADR 0050 D9, W27-R63); W27 not claimed |
| X31 | FAIL | X31 (c) | L-COL-1, L-COL-2, L-COL-3, L-COL-4, L-COL-5, L-COL-6, L-COL-7, L-COL-8, L-COL-9, L-COL-10 | RP §4.3 as pre-registered; RC1–RC4 and the refusals green in step 1 on both Linux legs; S09 verdict 3 unchanged: "met where available, 3 of 4" (RC4 has one reference, BioSTEAM); the standing acceptance row stands at C' (`59503316…1864`, recomputed here) |

## Read this first

**The seventeen.** Fifteen PASS (V11, V12, V13, V15, V16, V17, V18, V19, V20, W21, W22, W23, W24, W25, W26). Two
FAIL: V14 on clause (b) and X31 on clause (c). None BLOCKED. 15 + 2 + 0 = 17. The words are 0.5.1's; every row was
re-judged on C''s records.

**What 0.6.0 changes under the gates.** F2, F8 WO1–WO3 and WO5, and X06 change 93 files under `src/openflowsheet/`,
the schemas and the served surface (three new chain links). No judged number moved: of the 53 `t08-rc-v1` records with a
0.5.1 counterpart, 50 have its check list and step 8's three differ exactly by the three new links;
in steps 6, 7, 9, 10, 11 and the step-12 experiment record every check equals 0.5.1's in every member that is not a
time, path, digest or commit; step 12's numbers (A42, A45, A46, A47 (b), G12) are 0.5.1's bit for bit; the journey's
numbers are 0.5.1's. Two items are new (WHEEL-F2, F2-THREE-OS) and both pass.

**What waits before the tag. Two step-18 inputs, both the user's.**
1. **V14 (b) has no standing row at C'** (F-1). V14's FAIL is not releasable until the user's new row, asked after
   this `Judged` line (RP §8.5). The orchestrator's plan to use the 2026-11-29 01:40 chat answer as that row
   (`docs/LINE06_STATE.md` on `main`) does not meet §8.5: that answer was given before this verdict and before
   the RC job at C' had finished.
2. **The `V17 carry` row stands, but its answer cell is not an answer to the item** (F-2). It quotes the user's
   general authorization ("if all CI is green, you can proceed with the 0.6 release"), which names neither V17 nor the
   carry, and the user's previous answer on the item was "Carry for 0.5, campaign in 0.6". V17 is PASS under the
   registered criterion (§4.4, §8.3: the row stands). It should be confirmed in plain words before the tag; if the
   user declines the carry, V13 (e) and V17 (a) are BLOCKED.

RP.S02, 0.5.1's F-7, does not recur: measured here, `version_table('0.6', 0)` classifies the 0.6 line's `covers`
with 4 covered, 13 not covered, 0 misclassified, and `line_release` gives `0.6.0` (→ REL060).

**Standing.** An agent verdict, numerical and procedural only. It is not scientific review, and it is not the human
numerical and process-modeling sign-off, which is recorded separately and which no agent may claim. It sets no
manifest to `reviewed`, moves no tolerance, band or classification rule, and edits no record.

**Criteria, read before the evidence:** RP §4.1–§4.7, §5.1, §7.1, §8.2–§8.5, §12, §3.4, §17.7 (A-14 and its second
part, which RP gained between 0.5.1's C' and this one: the RP.S02 table for a patch release; at Z = 0 unchanged);
the clause criteria §4.2 names, unchanged since 0.5.0's verdict; `docs/reviews/HOSTMOVE-ruling.md` §2 and §6 (R-1020).

## The user's answers each row waits on (`release/acceptances.md` at `921e8126`)

Every fingerprint below was **recomputed here with independent code** from RP §8.2's definitions (`git ls-tree -r -z
--full-tree`, own glob matcher, `ast` on `LINKS`, the step-8 records `rc/records.json` lists, `tomllib`), at C' and
at each row's `Accepted at`. It agrees with the committed rows and with the lapse report (`c9e35754`) on all seven.

| Item or clause | State at C' | Rows that wait on it | When it is asked |
| --- | --- | --- | --- |
| `V14 (b)` | **lapsed**: 93 paths under `src/openflowsheet/`; fingerprint at C' `6d092ba63b7bbb4f796638643568ab00069f1c2e65153d2ae356f6372223e18d` against the row's `5718167d…f509` (0.5.1's C') | V14 FAIL: not releasable until a new row | after `Judged` (RP §8.4, §8.5); dated on or after 2026-11-29, Accepted at C' (F-1) |
| `V17 carry` | stands: renewed at C' (`f35ce5d58ee8dcc7a4311ba19e2f0d96e3b823f00fb11d7532e21b262009bd37`, the same at C' and at its `Accepted at` C'); `LINKS` is thirteen registers, R-192 … R-1051, R-1072, R-1073, R-1076; served digest `de241b22…fd94` equal in all three step-8 records | V13 (e) and V17 (a): met | answered 2026-11-29 01:40 (chat); confirmation recommended (F-2) |
| `M02 N1` | stands (`7de4c931…4680`, equal at C' and at `0a800e69`) | W21 (c): met | not asked |
| `X31 (c)` | stands (`59503316…1864`, equal at C' and at `a3e508e3`) | X31 FAIL, releasable | not asked |
| `M03 N1` | stands: renewed at C' (`e7a21cfb…ebfae`) on Decision Desk card `ofs-rel060-m03n1`, choice A (signed 2026-11-29T09:00:19Z); the old row's `8eafbfef…a430` recomputes at K3 `92e1b20b`, so it lapsed only by K3''s inventory re-take | W24 (a): met | answered (message 1) |
| `coolprop and lca licences` | stands (`0bb1c634…2ce7`) | V18 (MR-12): met | not asked |
| `Claim set` | stands (`f4a3cfbe…a881`, the 0.6 line's claim set) | the claim set judged here | not asked |

## Evidence and provenance

| Evidence | Produced by, where | Independent expectation | Class |
| --- | --- | --- | --- |
| RC record `docs/REL060-rc-record.md` (71 rows, 0 failing) | build lane, SMM-TR09, clean detached worktree at C' (`git status --porcelain --ignored` empty), `release_rc.py local --line 0.6` in four invocations, then `ci`, `step1`, `records` | none: it reports | record |
| The 131 cited records (`rc/records.json`) | as above; 6 gzip-compressed | **recomputed here: 131 of 131 SHA-256 and byte counts equal**; the RC record's 128 distinct 64-hex tokens are all in `records.json`, and every listed record is cited | provenance |
| The 56 `t08-rc-v1` records | the records | checked here: each has `provenance.commit` = C' and `tree_clean` true, every check `pass`; 50 have 0.5.1's (id, result) list at the same path, the 3 step-8 records differ by the new links only, 3 are new (WHEEL-F2, F2-THREE-OS and its `junit-cases.json`) | provenance |
| Step 1 | CI push run 46203913060, attempt 1, the only attempt, `success` | summary lines grepped here: x86-64 22109 passed, 114 skipped, 226 deselected, 3 xfailed; aarch64 22073, 118, 226, 3; 0 FAILED or ERROR lines on either leg | tested (CI) |
| Steps 2–17 | local and CI legs (dispatch 46203912943, attempt 1) | as at 0.5.1: registered digests, S_min, A34's rule, M01/M02 bounds, IDAES's own numbers, reference EOS bands, committed records; WHEEL-F2 and F2-THREE-OS: F0's registered M3 (below) | identity verification; tested; numerical verification; empirical validation (W22 (c) only) |
| Re-take proofs at K3' (RP §7.1) | build lane, committed at J'; decisions log 2026-11-29 (J2) | five G10 `platform=0 other=0 environment=equal host=0` (version 4/7/4/3/4 against `0.6.0.dev0`); REAL `version=0 platform=0 other=0 environment=equal host=0`; IDAES byte-identical; **read from the log, not re-run here** | provenance |
| Journey at J' | build lane, `PYTHONPATH=src` (0.5.0's line, F-3 of 0.5.0) | `check` ACCEPT and replay bitwise at C' (step 15); **re-diffed here** against 0.5.1's record: same 10794 leaf paths, 71 differ (27 `wall` leaves, 43 64- or 40-hex digests including the commit, 1 `m05_record` path), no numeric leaf other than walls | numerical verification; replay |
| Local full gate at C' | `GATE PASS 139a20e7: 22116 passed, 107 skipped, 226 deselected, 3 xfailed` | none beyond the suite | tested (quoted; gates nothing) |
| Acceptance fingerprints | committed rows and lapse report | recomputed here independently (table above) | provenance |

**What pins nothing.** Wall times. A record that recomputes to the same bytes shows determinism, not correctness:
steps 14 and 15 compare against records taken at J' on the same host the same night; their link to 0.5.1's numbers
is the re-take proofs (`other=0` in each), read and not re-run, and for the journey the re-diff above. Step 17's
PTC-R1 item `pass` means the comparison ran to completion (N-2); V14's measurement is the class counts. The step-13
junit count 985 (0.5.1: 961) is 24 more `test_evidence_manifests` cases for manifests added since; the nlp tier's 215
(0.5.1: 213) is one node each of `test_x06_solve_policies` and `test_f2_amendment9` (node names compared here); the 226
deselected (0.5.1: 223) are the `nlp` and `pymrm` markers, the third added node not traced here and no clause input of
step 1. Step 12's `fingerprint_sha256` of the reactor environment differs from 0.5.1's while every other recorded
member (lock `032a050c…`, platform, CPU, packages, runner) is equal; not traced here (the environment is built
afresh under a new directory each RC, and §7.1 lists that directory in the fingerprint); no clause reads it.

## V11: PASS

(a) T07 `diff_revisions`/`semantic_diff`, (b) K06 revision nodes, (c) T01 STR-01…06 and R-022's rule, (d) T06 A43,
A55–A57, A67–A74, THM-05 and T01 A09, (e) T08.A35 and M07a.A42: green in step 1 on both Linux legs. Of the 37 gate
test files changed since 0.5.1's C', none was deleted and one lost test functions: `test_t08_w2_unsupported.py` drops
U08's three refusal tests (branches refused by the change-set schema, no policy-administration operation, MCP not on
HTTP) because ADR 0078 D1, D2 and D5 lift R-110 for exactly those, and gains a re-scoped U08 test (no operation
installs, publishes, creates a project or sets the executor or the administration switch; `create_project` added).
That removes a limitation with its ADR (X06 review ruling 4), not a check of a clause. **Does not establish:**
gauge-pressure input; migration of instances emitted after `v0.1.1` beyond step 5's 52 bundles.

## V12: PASS

As at 0.5.1, on C''s step 1: every model of §14.3's list has passing contract, limiting/failure, balance and
derivative nodes and a coupled case (T05, T05b, B10–B19), none skipped on either leg. **Does not establish:** units
outside the list; F2's v2 documents beyond the run set E-F2-3 names.

## V13: PASS

(a) T01, (b) T02 A13–A15, A32, A34 (E1/E2 library-level, L43), (c) K03 and T02, (d) K03 §10.1 (L10), (e) B40–B49 in
step 1, and B50's counterpart under MR-7: M07a.A51 in step 1 (in neither skip file), digest and schemas by step 8 on
three hosts under the `V17 carry` row, which stands at C'. **Does not establish:** agent behaviour on the 0.6 surface;
warm starts beyond exact id-set compatibility (L-WS-1, L-WS-2).

## V14: FAIL on V14 (b)

| Clause | Judgement | Evidence at C' |
| --- | --- | --- |
| (a) one typed homotopy | met | T04 A02–A12 nodes in step 1, both Linux legs |
| (b) one PTC family qualified by §7.5 with tested SER | **not met** | (b1)'s saddle clause fails, measured at C': step 17's `PTC-R1` item ran T08's registered comparison (case `cfa994fe…`) on both legs of dispatch 46203912943, results with `provenance.commit` C'. Recounted here from `results-ci-aarch64.json.gz` and `results-ci-x86-64.json.gz`, 441 starts per arm: Newton LOW/MID/HIGH/FAIL 113/161/166/1, PTC 182/149/109/1 on both legs, and the (arm, i, j, class) map is identical across the legs. PTC ends `MID` from 149 starts on `ci-aarch64`, a registered platform; `ci-x86-64` gives the same. T08-verdict-V14b.md's counts; its verdict is FAIL on the saddle clause |
| (c) three recovery edges | met | T04 §5.5's edges, T02 and T08.A33 nodes in step 1 |

`benchmarks/t08/ptc_r1/` and `docs/reviews/T08-verdict-V14b.md` are unchanged since 0.5.1's C'. This time the six
`test_t08_ptc_r1_diagnostic` nodes ran on x86-64 (0.5.1: skipped, no committed results for that runner's CPU model);
no skip can change a FAIL. **Acceptance:** no standing row at C' (F-1). **Does not establish:** that PTC is useless
elsewhere; any other PTC family.

## V15: PASS

(a) T03 A00–A26, (b) T02 (A02), (c) T03's root fingerprint and branch provenance, T06 ADV-05 (A15) and THM-09 (A31),
green in step 1 on both legs. Step 10 at C' audited 77 certificates under A34 with 0 violations, as did each CI leg
(`rc-steps` both legs, `clean-install` both legs, `bundle-set`). **Does not establish:** root completeness,
uniqueness or stability (L19); any column multiplicity claim (L-COL-5).

## V16: PASS

T06 verdict 1 stands (`docs/reviews/T06-verdicts.md` unchanged). T08.A48 at step 7 (`corpus-ref-x86-64.json` and both
CI copies, 12 of 12 each): T06.A47 and T06.A50 passed on three hosts, none skipped. **Does not establish:** agreement
beyond the registered near-sharp ε (L16); DWSIM's environment past .NET 8's end of life (L17).

## V17: PASS

- **(a) met under RP §4.4.** `LINKS` at C' (read with `ast`): R-192, R-234, R-295, R-934, R-950, R-960, R-1000,
  R-1010, R-1030, R-1051, R-1072, R-1073, R-1076, so n = 13. Each new link has its register entry (R-1072 F2 c_11,
  R-1073 X06 c_12, R-1076 F8 c_13 in `docs/decision-register.md`, each with its strip function and evidence). Step 8
  at C' on three hosts (`surface/rc-alpha-surface.json` and both CI copies, 18 of 18 each), read here: item 1 c_13
  found `de241b22…fd94` = D_13; item 2 c_13 … c_1 found, in order, `ba4b5ce5…`, `8eee5313…`, `f7ec3c94…`,
  `e2c44b6b…`, `6be1c002…`, `553b7612…`, `3fdc797a…`, `f51b69bf…`, `eaff4585…`, `455d01eb…`, `383b4e2c…`,
  `6c4375b4…`, `171dd768…` (D_12 … D_0), each equal to its expected; item 3 R-137 `6d13e13d…`; item 4 no problems.
  Fifteen rows, n + 2, in §4.4's order. Stripping F8, X06 and F2 returns `f7ec3c94…`, 0.5.1's served digest. The
  `V17 carry` row stands at C' and at its `Accepted at` (recomputed), so `v17-c2`'s evidence carries to C'.
- **(b) met.** G16-b 40 of 40 clean on three hosts; `a16` attributable.

**The row's answer (F-2).** The criterion is the standing rule, and it holds; this verdict does not judge whether the
user's words cover the item, which is the user's to say. **Does not establish:** agent behaviour on the 0.6 surface.
No agent has driven F1's or F3's tools (0.5.0's F-5), nor F2's widened `check_admission`, X06's nine operations or MCP
over streamable HTTP, nor F8's job and replay schema changes. The `v17-c3` campaign the 2026-11-22 answer planned "in
0.6" was not run.

## V18: PASS

(a) T08.A30 PASS at C' on `ref-x86-64`, `ci-x86-64` and `ci-aarch64` (381, 381 and 308 objects; required closures
150, 150, 147; no undispositioned object; every check's content equal to 0.5.1's). MR-12: `pyproject.toml`'s optional
dependencies and dependencies equal 0.5.1's (parsed here); the licence rows stand; step 17's MR12-coolprop and
MR12-lca items pass. X05's lock checks pass on both legs (step 4). (b)–(d) T06 A32, A33, A37–A46 and T08.A33 nodes in
step 1; T08.A34 0 violations over 77 certificates. **Does not establish:** closures beyond the audits; a licence
opinion.

## V19: PASS

(i) ADR 0022 Accepted with Frank's selection (R-145); (ii)–(v) the dossier and `benchmarks/t08/v19/` unchanged since
0.5.1's C', A60–A64 nodes green in step 1. **Does not establish:** a comparison of the selected chemistry with data by
this project.

## V20: PASS

(a)–(c) T08.A47 at step 7, 12 of 12 on three hosts; T08.A10 in step 1. (d) T08.A46 at step 6 with the registered
starts: S = 437 of 440 on `ref-x86-64` and on `ci-aarch64` (gate 418), the other 3 `F-FALSE-SUCCESS-CAUGHT`;
`a46.registered_class` passes on `ref-x86-64`; no `VERIFIED` outside S3 (worst success ratio 0.0968); A33 0 failures;
same-class replay 25 of 25 on each class. The Clopper–Pearson figure (0.98247 at 437 of 440) is 0.5.0's computation;
the count is unchanged; it is reported, never gated.

## Skip audit (step 1, attempt 1, R-376)

0.5.1's table (`docs/reviews/REL051-verdicts.md`, "Skip audit", and 0.5.0's before it) holds line by line, with one
change. The aarch64 skip set equals 0.5.1's exactly (121 junit lines = 118 + 3). The x86-64 set is 0.5.1's minus six
lines (117 = 114 + 3): the six `test_t08_ptc_r1_diagnostic` nodes, skipped at 0.5.1 for want of committed results on
that runner's CPU model, ran and passed here. The two M04 platform-bound x86-64 skips of 0.5.1 recur; step 13 ran
both nodes on `ref-x86-64` and they passed (281 of 281 M04 nodes). No node of the F2, F8 or X06 test files is skipped
on either Linux leg (the skip sets contain no new line). Step 13's 19 skips are the archived-history
`test_evidence_manifests` nodes (0.5.0's F-4). No clause judged here rests on a node skipped at every place it could
run.

## W21: PASS

Judged by alpha §6.1 as ADR 0028 D7 reads it, with RP §6.4. Read here from `step12/rc-step12.json` (6 of 6) and
`step12/experiments/rc-step12-experiments.json` (1 of 1), compared member by member with 0.5.1's records:

| Clause | Judgement | Evidence at C' |
| --- | --- | --- |
| (a) port mapping | met | M02 G4, G8, G9 nodes in step 1; step 12's M02 tests with the reactor 573 nodes, 0 failures, 1 skip (A47 (a)'s node; (b) decides); A47 (b) as at 0.5.1 (1.43 × 10⁻⁸ against 10⁻⁶) |
| (b) accuracy contract | met | A42, A45, A46, A48 as at 0.5.1 (check content equal); G12 floor ratios 13.301000546006525 (T) and 65.32035659939199 (ξ) against ≥ 10, `VERIFIED`, `CONVERGED` in 4 outer iterations |
| (c) out-of-process execution policy | met | G3–G5 nodes in step 1; `docs/support-matrix.md` at C' still states `external-subprocess-v1`, "not a sandbox" (L45), Linux x86-64 measured (L44); the line says Windows refuses external models; `M02 N1` stands at C' |
| (d) timeout | met | G3 (b) node; G12 `VERIFIED` in 4 outer iterations; G11v3 met |
| (e) provenance | met | G6 nodes; `r375.audit` pass, check content equal to 0.5.1's (210 boundary points, 210 results); G10 (g) A47 (a) bitwise; G12 reproduce MATCH, bitwise floats; reactor lock `032a050c…` and pin `6089593…` = ADR 0022's |
| (f) parent-model validation | met | (f1)–(f3) as at 0.5.1 on C''s numbers; (f4) **stated here**: the group's published comparison with experimental data (Gargiulo et al. 2025 §3.1, of Rossetti et al. 2006's rate law) is the group's evidence; this project has compared no reactor result with data; the numbers are the group's model at the pin, a regression; their discretization bias is 1.0–1.4 % in NH₃ (M02 §13). The notes' half is L46, which this row carries (F-3) |

**W21 does not establish:** that the reactor is right (L46); aarch64 or cross-machine runs (L44, L15); a sandbox,
Windows support or concurrency across hosts (L45); coupled-loop convergence beyond G11's corners and centre (L48).

## W22: PASS

(a) M01.A05–A22, A34 in step 1. (b) M01.A37 in step 1; step 11's IDAES re-run equals `benchmarks/m01/idaes-conformance.json`
(`add9557a…`, `differing_members` []), whose re-take at J' was byte-identical. (c) empirical validation of
pure-component behaviour: step 11's `external_crosscheck.py --check` "external-crosscheck.json matches"; the record
holds 0.012675 against M01.A38's 0.02, 0.040096 against A39's 0.05 and 0.042371 against A40's 0.05 (R-160's
validation bands, not tolerances); step 11's checks equal 0.5.1's in content. (d) G7, G8 nodes; G12 `VERIFIED` on
`pr-c1-v1`. **Does not establish:** mixture VLE; the near-critical region; liquid-density fitness (L47).

## W23: PASS

(a)–(g), M04 §15's rows, on numerical verification: step 13 at C' (3 of 3): "11943 claims passed", schema fixtures
exit 0, 281 M04 nodes passed, none skipped; M04 and manifest nodes green in step 1. Amendment 4 (R-1068) read as at
0.5.1; unchanged since. **Does not establish:** a promotable surrogate of the real reactor (L49).

## W24: PASS

| Clause | Judgement | Evidence at C' (step 14, `step14/rc-step14.json`, 5 of 5) |
| --- | --- | --- |
| (a) M03's NLP with final parent checks | met | nlp tier 215 passed, 0 skipped (junit read here); selection 215 = 215 (RP.S20); both `m03_ipopt_inventory.py --check` pass against the inventories K3' re-took; `M03 N1` renewed and standing |
| (b)–(e) | met | M03 and M05 tiers 713 nodes, 711 passed, 2 skipped (the default-install answers, read here); `REPLAY PASS REAL differences=0`, host platform = record platform `Linux-6.12.86+deb13-amd64-x86_64-with-glibc2.41` |
| (f) constraints kept as constraints | met | the same tiers; the REAL record |
| (g) costs reported | met | the truth-ledger nodes; `m03_reference.py --check` byte-identical |

The REAL record was re-taken at K3' on this host; its proof reads `version=0 platform=0 other=0 environment=equal
host=0` (read from the log). **Does not establish:** global optimality; any run outside the audited linux x86-64 nlp
environment (L44); a promotable surrogate (L49).

## W25: PASS

M07 §5's (a)–(h) on the journey record of J' = `412dd30b`, committed under `benchmarks/m07/journey/412dd30b…/` and
carried to C' by step 15 (3 of 3: carried; `check: ACCEPT`; `replay: bitwise`, host platform = record platform).
Read here from `journey.json`: decision `refined`, T = 653.1500351610193 K, `BOUND_LOWER`; R3's candidate
`PARENT_LOCAL_EVIDENCE`. Re-diffed against 0.5.1's record (`6cf18bb1…/journey.json`): no numeric leaf other than the
walls differs, so R0 `INDIFFERENT`, R1 `DECIDED`, R2 `SURROGATE_NOT_PROMOTABLE`, R3 `DECISION_STABLE`, `TC1_HOLDS` and
the cold-experiment counts (R1 36 of 60, R3 48 of 400, none exhausted) are 0.5.1's. (b), (d), (e), (h) asserted by
`check`. Run with `PYTHONPATH=src`, 0.5.0's line (0.5.0's F-3, still unregistered). **Evidence class:** numerical
verification of a workflow over the group's model; the decision is a parent evaluation, not an optimality
certificate. **Does not establish:** the objective beyond the lower bound; replay on another kernel or host (L44);
validation against data (L46).

## W26: PASS

(a) as RP §4.6 states it while W27 is not claimed: step 16 at C', 4 of 4: 668 M06 nodes with
`OPENFLOWSHEET_REQUIRE_BROWSER=1`, 0 skipped (junit read here); `node --test` exit 0; the 25 named nodes, each
passed; the dry run's exit 1 with the registered refusal and no `summary.json`. Check content equal to 0.5.1's except
the junit digest. (b) CI x86-64 exports the browser requirement; the only browser skip is aarch64's collection skip.
**Travelling limitation (RP §4.6), verbatim:** `G14 not judged at 0.6.0: W27 registration v1 refuses this build (ADR
0050 D9, W27-R63); W27 not claimed`. **Does not establish:** G14 or the W27 preflight on this build; usability beyond
headless Chromium (L-WEB-3).

## X31: FAIL on X31 (c)

Judged by RP §4.3, which pre-registers (c)'s reading; applied, not chosen. (a) and (b) met in step 1 on both legs as
at 0.5.1 (S02, S03, S08, S08b, S09, S10c modules in neither skip file). (c) **not met**: `docs/reviews/S09-verdicts.md`
verdict 3, `benchmarks/s03/` and `benchmarks/s09/` unchanged (the `X31 (c)` row's `paths:` term recomputes equal):
"MET WHERE AVAILABLE, 3 of 4"; RC4 has one reference (BioSTEAM). Releasable by the standing row. **Does not
establish:** "met with two references"; validation of any column against data (L-COL-8).

## Question 1: the new RC items and the line clause

**Judgement: each record establishes its line-file assertion at C'. The line clause ("a v2 revision with
store-pinned records solves on the legacy route on all three OSes", ADR 0057 Amendment 3, ADR 0062 D8, E-F2-3) is met
in the form the line registers it: F2-THREE-OS on four legs, with WHEEL-F2 for the installed wheel on Linux x86-64.**

- **WHEEL-F2** (`step17/rc-step17-WHEEL-F2.json`, log `WHEEL-F2.log`; local `ref-x86-64`, commit C', tree clean,
  threads 1/1/1): six checks pass. `f2.inputs`: the raised documents differ from their sources only at
  `/materials/thermal_coordinate` (N) and carry five document digests. `f2.probes`: wheel and checkout probes both
  exit 0, the checkout module from the RC tree's `src/`, the installed one from the wheel venv, threads `"1"` on both
  sides. `f2.v2_runs_as_v1`: g8/SYN-001-T06-NET02 and s11-gp/GP-C1 `CONVERGED` for v1 and v2 on both sides, artifact
  index equal (`667dc251…`, `2eeb2ad2…`). `f2.r0_registered`: R0 `414fba51…` and `6e6ab158…` on all four (side, form)
  pairs. **Independent expectation, checked here:** those are exactly F0's registered
  `measures.M3.<case>.artifact_r0_sha256` in `benchmarks/f0/corpus.json` at C', last re-recorded 2026-11-20 (S19),
  before F2 merged, so the v2 route is compared with a value F2's code did not produce. `f2.refusal`: N is refused
  `revision_unsupported` with `unsupported(construct_unavailable(thermal_coordinate:h_mass, F6))` on both sides; the
  base's v2 is `{"admitted": true}` (the machinery review's F-1, fixed by R-FIX-1). Class: identity verification of
  the installed wheel, x86-64 Linux.
- **F2-THREE-OS** (`step17/rc-step17-F2-THREE-OS.json`, `F2-THREE-OS/junit-cases.json`): `legs.push_run` is run
  46203913060, the run step 1 judged, `completed`; `legs.junit` fetched the check job's junit on x86_64, aarch64,
  Windows-X64 and macOS-ARM64, and the two Linux legs' files equal step 1's hashes (`compared_with_step1` both,
  `differs_from_step1` none); `legs.cases` 56 run cases and 1 count case on each leg, `count_mismatch` []; `legs.passed`
  no failing case; `legs.same_set` one names digest `0afd81d3…` on all four. The pinned case asserts, per leg, that
  the raised v2 run's manifest identity and artifact index equal the v1 run's, its `artifact_r0_sha256` equals F0's
  registered M3, its state hashes and `solution-state.json` bytes equal the v1 run's; the run set is F0's 47 g8
  revisions and 9 basis cases, raised by `raise_v1` with the legacy record store's providers (`tests/test_f2_amendment9.py`
  read here). So on Linux, Windows and macOS a v2 revision with store-pinned records solves on the legacy route to
  the registered R0. Class: tested (CI), with an independent registered expectation per case.
- **What the items do not establish.** The refusal half of E-F2-3 and the wheel are measured on Linux x86-64 only;
  Windows and macOS judge the run half only (the release is otherwise judged on Linux, as the line's
  `changelog_what_it_is_not` says); `solution-state.json` is compared within a leg, not across legs; no v2 solve
  route beyond lowering exists in 0.6.0.

## Question 2: the second cut (K3' = `8583730c`, J' = `412dd30b`, C' = `139a20e7`)

**Judgement: sound against RP §5.1, §7.1 and §12, the HOSTMOVE ruling §2 and §6 (R-1020) and HM-22's purpose. No
record or step at C' depends on the first cut. It changes no step-18 input except through M03 N1, which is answered.**

- **Why a new K3.** The first RC job at C = `c9380cac` stopped (RP §12) on step 14 and E01-G6-nlp with one cause:
  `m03_ipopt_inventory.py --check` "differs in workload", the committed inventory (2026-10-17) predating X06-WO1's
  `bindings.mcp_http`, which the nlp environment skips as a server binding. The fix changes `benchmarks/m03/`, a D2.4
  path, and RP §5.1 admits between K3 and C only J's re-takes and the journey, so the fix had to precede a new K3.
  RP §12's "new J from the same K3" remedy is for a platform mismatch and does not apply.
- **§5.1, measured.** `git diff --name-only 92e1b20b 8583730c`: the two inventories, `tests/test_m03_inventory_host_state.py`
  (not a D2.4 path) and the build log; K3 is an ancestor of K3', so the version, envelope and pins are K3's.
  `8583730c..139a20e7`: 42 `benchmarks/m05/records` files (J'), 12 journey files, and two docs-only log commits.
  `139a20e7..HEAD` over the D2.4 paths: 0 files. Preconditions re-measured at K3' (P1 28 of 28, P3 36 of 36, P4
  RP.L01–L11 PASS, P6 `ref-x86-64`; log).
- **The re-take against R-1020.** Read here in the diff K3..K3': the m03 inventory moves in libc6 `deb13u4` → `deb13u5`
  (seven origins, two platform-object SHA-256), `pynumero_asl_lookup_without_pyomo_config_dir` `~/.pyomo/…` →
  `(none)`, and `mcp_http` added to the two workload `skipped_modules` lists; the trsp inventory moves in libc6 only.
  The first two are what `--check` sets aside as host state (HOSTMOVE §6: "as it sets aside `host.libc` and the
  platform objects' hashes"); the third is the compared member whose change is the stop's cause, explained by a code
  change, not by the host. No banner, termination or other compared value moved. A full re-take by the committed
  writer in a clean tree is R-1020 rule 1's form; the rejected hand edit would have been a constructed fixture.
- **HOSTMOVE §6.** That ruling declined to re-take the inventory *for host state* because a re-take lapses M03 N1 for
  a change that touches no licence. Here a compared member changed, and any fix, a hand edit included, changes the
  file's blob and so lapses M03 N1. The ruling's reason therefore does not reach this case, and its consequence was
  handled as RP §8.5 requires: the lapse was reported (`acceptance-lapses.txt`), asked as a decision item, and answered
  on a signed card; the `nlp` pins are unchanged (term `1d8e69bd…` equal at K3 and C').
- **HM-22 (`test_hm22_the_lookup_without_pyomo_config_dir_is_host_state`).** Its purpose (R-1020 §6, WO-H3): the
  member is host state, `--check` sets it aside and prints the drift. Before, its first line asserted the committed
  file's value, which tied the test to the host that wrote the record, the very dependency §6 rules out. Now both
  sides are set; the assertions on `_comparable` equality, on the exact drift line and on no drift for an identical
  copy are unchanged, and the module's rule ("the committed file is only read") still holds. Not a relaxed check. A
  note (N-1, no action required for 0.6.0): the case tests the drift in one direction only; the direction now likely on
  this host (`(none)` → a `~/.pyomo` build appearing) is not tested by name.
- **Dependence on the first cut, measured.** C''s committed records reference neither `c9380cac`, `2eef9baf` nor the
  first cut's CI runs 46178787013 and 46178795650 (grep over `evidence/REL060/<C'>/rc/`); `evidence/REL060/` holds
  only C''s directory and `release/rc-trees/` only C''s record of this line; neither `c9380cac` nor J is an ancestor of
  the line's head. J''s re-takes were made at K3' in a new clean tree and proved against K3''s committed records
  (`--old-version 0.6.0.dev0`); the cross-check against J's records is extra, not a step input. The CI runs, the full
  gate and the RC job are C''s own. The first line survives only as the local branch `wp/REL060-c1` and the stale
  remote branches `wp/REL060` (`02239230`) and `rc/c9380ca`; none is an input of step 18 (an operational note for
  whoever pushes `wp/REL060`).
- **A process gap, for the design lane (N-2).** The nlp inventory check runs in no CI leg and not in `scripts/gate.sh`,
  so a module added to a server binding passes every merge check and is caught first at the RC (log, 2026-11-28).

## Question 3: what 0.6.0 changes for users (README Status, CHANGELOG, the claimed gates)

**Checked.** README at C' differs from 0.5.1's C' only in the version strings, the row title, the claims line's
version and the quickstart URL, plus K3's "New in 0.6.0" clause (diff read here). That clause names F2 (the material
model, `Specification` v2 and `ProcessRevision` v2, "lowered to the same solve as before"), F8 (the replay-bundle v2
format, "no solve writes it yet"), X06 (MCP over streamable HTTP at `/mcp`, branches, project solve policies,
in-band administration "off by default") and "job resume is not in 0.6.0". Each has shipped code at C' and an
Accepted ADR (0062 2026-11-27, 0067 2026-11-27, 0078 2026-11-26; ADR 0019 Amendment 18 Accepted 2026-11-28). Measured:
solve paths write v1 bundles only, and the application's replay of a v2 bundle returns `inspected_archived_results` /
`NOT_RUN` with `construct_unavailable(v2 bundle rerun, F8-WO6)` (`application/revision_replay.py:124-146, 321`), and
`run.bundle_v2` is imported only by the CLI's reader and by `run.replay_v2` (grep over `src/`). F8
WO5 and evidence classes are not claimed (K3-README). The release dates equal the tags' (tagger dates read here). No claimed gate's verdict is
contradicted by the README; nothing is claimed that 0.6.0 does not ship. Findings:

- **F-4 (notes; no new C').** CHANGELOG `## Unreleased` at C' lists X06 only. F2 (ADR 0062) and F8 WO1–WO3 and WO5
  (ADR 0067), which the README's "New in 0.6.0" names, have no entry, and X06's bullet still calls ADR 0019 Amendment
  18 "proposed". The `## v0.6.0` section must add F2 and F8, carry the line's 26 `changelog_what_it_is_not` phrases
  verbatim (among them "v2 revision documents solve only on the legacy route" and "no run writes a v2 bundle, and a v2
  bundle is inspected, not rerun"), the two FAILs with their acceptance lines, W21's L46 (F-3) and W26's G14 sentence
  with `0.6.0`. CHANGELOG is not a D2.4 path.
- **F-5 (README wording; a fix needs a new C'; not required for 0.6.0).** "the replay-bundle v2 format (writer and
  replay, …)" can be read as "v2 bundles are re-run", which the line's own phrase denies ("a v2 bundle is inspected,
  not rerun"). Not false: `run.replay_v2` implements ADR 0067 D5's seven steps and the replay operation answers for a
  v2 bundle, with `NOT_RUN`. The notes' verbatim phrase (F-4) states the limit.
- **F-6 (README wording; a fix needs a new C'; not required).** The claims line says "judged on Linux only"; the 0.6
  line's phrase is "the release is judged on Linux only, except that v2 lowering is also judged on Windows and macOS".
  An under-claim, not a false claim.
- **F-7 (0.5.1's F-10 not acted on; a fix needs a new C'; not required).** K3's README pass changed only the "New in
  0.6.0" clause. The lead still says "Python, the `openflowsheet` command line, HTTP and MCP run the same operations
  with the same results" beside a row listing cost estimation and LCA, which are Python-only, and the Install table
  still does not say that `optimize` needs the nlp extra. Both are stated in the line's phrases ("cost and LCA are
  Python-only", "the optimization routes need the optional nlp extra"), which the notes carry. Recommended again for
  the next release's README pass.
- **F-8 (by design; no new C').** "Version 0.6.0 is released" and the quickstart's `v0.6.0` URL become true at the tag
  (as 0.5.1's F-11).
- **N-3 (wording in `src/`; no action for 0.6.0).** `src/openflowsheet/run/replay_v2.py`'s docstring still opens
  "DRAFT until ADR 0067 is Accepted"; ADR 0067 is Accepted. A D2.4 path; fix after the tag.

## Findings (step-18 inputs and design-lane items)

- **F-1 (the user's answer after `Judged`; step-18 input).** V14 (b) fails at C' without a standing row. The replacing
  row keeps the lapsed row's scope (`paths:src/openflowsheet/**,benchmarks/t08/ptc_r1/**,docs/reviews/T08-verdict-V14b.md`),
  carries its fingerprint at C' (recomputed here as `6d092ba63b7bbb4f796638643568ab00069f1c2e65153d2ae356f6372223e18d`;
  the gate's own `Scopes.evaluate` is the authority), names C' as `Accepted at`, and is dated on or after 2026-11-29.
  The measurement it accepts is 0.5.x's exactly (149 of 441 `MID` on both legs). RP §8.5 asks it in the second
  message, after `Judged`, "so it cannot be asked earlier". The 2026-11-29 01:40 chat answer was given before this
  verdict and before the RC job at C' had finished (step 17 ran 02:55Z to 02:59Z); it meets §8.4's date rule only by
  falling on the same calendar day, and it does not name V14. At 0.5.1 the row's answer was asked after the verdict,
  with the measurement in the option text. Step 18 reads the row's date and fingerprint, not when it was asked, so it
  would accept either; this verdict holds that only an answer given after `Judged` meets §8.5. Without a row, step
  18 gives NO for V14.
- **F-2 (the user's confirmation, recommended before the tag; changes V17's verdict only if declined).** The `V17
  carry` row renewed at C' quotes "if all CI is green, you can proceed with the 0.6 release" as the answer to the
  carry across three new links, "after being told that message 1 would hold the predicted lapses V14 (b) and V17's
  carry-over" (the orchestrator's account; the chat is not in the repository). The words name neither the item nor
  its alternative; the user's last answer on the item was "Carry for 0.5, campaign in 0.6 (Recommended)"; the row's
  alternative text no longer says "planned for 0.6"; and the orchestrator's log of 09:20 records the dropped campaign as
  "flagged to the user" in the entry that renews the row, with no answer to that flag recorded. The Decision Desk card `ofs-rel060-m03n1` the user signed covers
  M03 N1 and the resume, not V17 (hub's own note). Under RP §4.4 and §8.3 the row stands and V17 is PASS; whether the
  answer covers the item is the user's to say. One plain-words line in the second message ("carry `v17-c2` across
  R-1072, R-1073, R-1076 for 0.6.0, no `v17-c3` campaign at 0.6.0; yes or a campaign") settles it. If the user
  declines, the row is withdrawn and V13 (e) and V17 (a) are BLOCKED until a campaign.
- **F-3 (notes; step-18 input, carried from 0.5.0).** The `## v0.6.0` section must carry L46, by the gate's table
  (W21's row lists it) or by the four statements. If it does not, W21 must be judged again.
- **F-3, F-4, F-5 of 0.5.0** stand unchanged: the journey's invocation line is still unregistered; step 13's 19
  archived-history skips recur; V17's carry has no agent run on the current surface (F-2 widens it to 0.6's).
- 0.5.1's **F-7** (RP.S02) is resolved by A-14's second part and does not recur on the 0.6 line (measured above).
- F-4 to F-8, N-1 to N-3: above.

## Alternatives considered and rejected

1. **V14 PASS or BLOCKED because its acceptance lapsed.** Rejected: the clause fails on measurement at C'; an
   acceptance decides releasability, never the verdict word (RP §4.1 item 1).
2. **V14 judged from step 17's PTC-R1 item `pass`, or carried from 0.5.1 because "the PTC files are unchanged".**
   Rejected: the item asserts completion (N-2); the counts were recounted here from C''s raw records.
3. **The 01:40 answer taken as V14 (b)'s row, as the orchestrator's state plans.** Rejected as meeting §8.5 (F-1):
   the second message follows `Judged`; this verdict does not choose the row, it states what the row needs.
4. **V17 BLOCKED now because the answer cell does not name the item.** Rejected: the registered criterion is the
   standing rule (§8.3) with §4.4's register, strip and digest conditions, all of which hold; "answer cells are
   Frank's words, verbatim" holds (the words are quoted verbatim). Inferring that the user did not mean it would be
   this verdict deciding the user's question; F-2 asks it instead.
5. **V17 carried from 0.5.1's verdict because 0.5.1's served digest reappears under the strips.** Rejected: §4.4
   needs the row to stand at C' and every one of the n + 2 rows to pass at C'; both were read at C'.
6. **The second cut unsound because HOSTMOVE §6 says the inventory is not re-taken.** Rejected: §6 rules on host state;
   here a compared workload member changed, and §6's reason (an avoidable lapse of M03 N1) does not apply because
   every fix lapses it.
7. **HM-22's edit as a relaxed check.** Rejected: the function under test and every assertion on it are unchanged;
   only the dependence on the record host's value is gone, which R-1020 §6 classifies as host state.
8. **X31 written "met with two references".** Rejected by RP §4.3 (R-643).
9. **A new C' for F-5, F-6 or F-7.** Not required by any criterion: the README makes no false claim; each limit is in
   the line's phrases that the notes carry verbatim.
10. **The U08 test removals as a relaxed V11 check.** Rejected: ADR 0078 lifts the limitation they tested, and U08 is
    re-scoped with an added operation, not narrowed.

## What would change these verdicts

- The user's dated `V14 (b)` row as F-1 states: V14 stays FAIL, releasable. No row: not releasable, no tag.
- The user declining the V17 carry (F-2): V13 (e) and V17 (a) BLOCKED until a `v17-c3` campaign; confirming it changes
  nothing here.
- The `## v0.6.0` notes without L46 or the four statements: W21 judged again (F-3).
- Any record whose bytes differ from `rc/records.json`, any step re-run at C' with another result, or a new C' (for
  example for F-5 to F-7): every row judged again.
- A re-take proof found not to hold (read from the log, not re-run): W22 (b), W24 and W25 judged again.
- Evidence that a compared member of the m03 inventory other than the workload list moved at K3': W24 (a) and the
  second-cut judgement reopened.

## What this does not establish

- Agent behaviour on the 0.6 surface (L12); V17 is PASS on a carry that measures nothing on F1's, F2's, F3's, F8's or
  X06's surface.
- Empirical validation beyond W22 (c)'s pure-component bands; the reactor's validation is the group's, cited (L46).
- Optimality: the journey's decision sits at the lower bound of the reactor's registered domain.
- Portability: the reactor, the journey, steps 6 and 11–16 and W24's environment are measured on one Linux x86-64
  host, SMM-TR09; steps 14 and 15 replay only on its kernel. Windows and macOS are judged only by F2-THREE-OS, for
  E-F2-3's run half; every gate clause is judged on Linux.
- That v2 documents solve by any route other than lowering to v1, or that a v2 bundle re-runs.
- That J''s re-take proofs are correct: read from the log, not re-run.
- Human numerical and process-modeling sign-off, which is recorded separately and is not claimed here.

**Limitations that travel with these verdicts** into the manifest, the gate's report and the notes: each row's
travelling ids; W26's G14 sentence with `0.6.0`; the two FAILs with their acceptance lines (V14 (b) once the user's row
exists); the four reactor statements (L46); the V17 carry's scope, now thirteen links with no agent run on 0.5's or
0.6's additions, and F-2's confirmation; Linux only for every gate, with v2 lowering's run half also on Windows and
macOS; one host for the reactor and the journey; the journey's invocation line.
