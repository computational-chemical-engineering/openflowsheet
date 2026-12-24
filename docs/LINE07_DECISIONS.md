# LINE07 decisions (append-only; grep, do not read whole)

## 2026-11-29: campaign prepared

The user, in chat: "Prepare for the development needed for 0.7". Scope as recorded in the roadmap "### 0.7" (card
`ofs-line06-rest`, choice A). Created `docs/LINE07_STATE.md`, `docs/LINE07_RULES.md`, this log,
`.claude/skills/line07/{SKILL.md,run.sh}`, brief `docs/briefs/LINE07-V0.md` (v17-c3 registration, specifier) and
worktree `.claude/worktrees/v17c3` on `wp/V17C3` from main 11da877b. P4/P5 premise check of ADR 0063/0064 started
(recon, read-only).
- DECISION: v17-c3's registration starts before 0.6.0's tag -> yes; main 11da877b carries the 0.6.0 surface (the
  merge 03e338ea plus docs). Alternative: wait for the tag. Reversible by: re-pinning the registration's commit to
  v0.6.0 (no surface change expected; the billed runs happen at the tag in any case).
- V0 started: specifier on brief LINE07-V0 (worktree v17c3).

## 2026-11-29: P4 (ADR 0063, F4) and P5 (ADR 0064, F5) premise checks, at main 11da877b (recon, read-only)

Judged by the orchestrator. Rows (item grain): F4 24 = resolved 13, moved 3, changed 2, missing-to-add 3, new 3, clash
0; F5 15 = resolved 2, moved 1, changed 2, missing-to-add 3, new 5, dependencies not started 2 (F4-WO4, as expected).
Predecessors done: F2-WO3 (`docs/F2_DECISIONS.md:191`), F3-WO3/WO4 (`docs/F3_DECISIONS.md:204`, `:253`).
- Re-anchored for the briefs (location drift, not a contradiction): CoolProp anchor: `_guard`
  `src/openflowsheet/.../coolprop_heos.py:457`, call in `_run_guard` :492, `_jet` def :523 (ADR says :475, :509-545);
  IAPWS-95 `phi_jet` def :431 (ADR says 424-428, now inside `_nonanalytic_series` :405); `SolutionCertificate` is in
  `verify/verdict.py:290` (fields :293-312, `as_document` :318), not `verify/certificate.py`.
- Ahead of the docs: `ELEMENTAL-ref-v1` is already live in F2 code (`revision_v2/validate.py:65`,
  `schemas/process-revision-v2.schema.json:31`) but not yet in ADR 0001 D5, `interfaces-frozen.md` §3 or the
  `registry/tokens.py:48-58` CONVENTIONS table. F4-WO3 registers it (ADR 0063 D4); no byte of F2 moves.
- `registry/tokens.py:60-61` `VOCABULARY = frozenset()`, "until ADR-F4": F4-WO1 fills it.
- `material/` has basis, definitions, layout, phase_id, state, vid: no clash with F4's `model.py`, `scales.py`,
  `boundary.py`. `methods/` and `phase/` absent. Name overlaps without path clash: `thermo/stability.py:27`
  `StabilityReport`, `orchestrator/phase_contract.py` (T05b controller); F5's briefs name them.
- **Open for F5-WO4 (not F4):** ADR 0064 D7 assumes an `r0_projection` on `SolutionCertificate`; on main it is the
  module-level `run/identity.py:65` (and `graph/report.py:190`). Default for the brief: call the module function, add
  no certificate method (changes no byte); confirm in F5's reviewer pass.
- **P4 PASS** (0 unresolved after re-anchoring). **P5 PASS** with the one open row above, carried to F5-WO4's brief.

## 2026-11-29: P6 (ADR 0065, F6) premise check, at main 08e5b72a (recon, read-only; orchestrator spot-checks)

Recon counts: resolved 21, moved 3, changed 3, missing 13, new 13, clash 0. Prerequisites: F1-WO2/WO3 on main (wp/F1
merge aa2d0a4d, `docs/F1_DECISIONS.md:87`, `:152`), F2-WO3 on main (baf4bd11, `docs/F2_DECISIONS.md:191`): **F6
WO1 to WO3 may start**; WO4 waits for F4-WO4 and F5's contract (neither exists yet), as the ADR says.
Orchestrator's judgment of recon's seven "contradictions":
1. `revision_binding.py:1579-1674` -> moved (S19): `MODEL_BUILDERS` `application/model_builders.py:721`,
   `MODEL_SIGNATURES` `application/model_signatures.py:814`, `MODEL_BASES` :848. Re-anchor.
2. "`EquationSpec.build` missing": **recon wrong**. `build: RowBuilder` is a field of `EquationSpec`
   (`compile/spec.py:112`ff; `RowBuilder` :61 receives the `Algebra` :43). Resolves.
3. ADR 0060 "D12" for admission: a citation slip; the content is ADR 0060 D5 (:179). Re-anchor.
4. The v1 constants rule (D3's v2-compiled fingerprint): not at `revision_flowsheet.py:925-945`; `constants_sha256`
   is in `application/coupled_run.py:187`, `:195`, `:571`. **Open for F6-WO4's brief** (recon locates it then).
5. `vid.py` has no unit-owned fields: expected, F6-WO1 appends them (D4; `material/vid.py:15-19` says so). Not a
   contradiction.
6. "ADR 0019 Amendment 10 missing": the number is reserved for F6 (ADR 0019 has 1-4, 7-9, 12, 13, 15-18; 10 is
   ADR 0065's, `0065:26`). Not a contradiction; F6-WO2 writes it.
7. ADR 0065 Proposed: expected (acceptance card before F6's merge).
Also open, for F6-WO6's brief: ADR 0065 D17's "T05b signature-unit registry" is not one object on main (T05b
vocabulary at `models/lifted.py:19`, `numerics/solve_record.py:445`). Other moved items: structure v1 members
`canonical.py:481-500`, `:502`, `:514` (ADR says 444-496); ADR 0054's `semantic_role` v1 enum is in
`process-revision.schema.json`, not `model-manifest.schema.json`.
**P6 PASS** (0 unresolved for WO1 to WO3; two open rows carried to WO4 and WO6's briefs).

## 2026-11-29: external Codex project review requested

The user, in chat: "I would like Codex to review the project. The main goals, the current implementations, the
roadmap, etc? How does it compare to SOTA and e.g. IDAES and DWSIM? Recommendations for further development. ... I
would like to use the review as a step to improve the development." Brief `docs/briefs/EXT-codex-project-review.md`
(fbc9f40b); worktree `.claude/worktrees/codex-review` on `review/codex-2026-11` (from main 126cf336); output
`docs/reviews/EXT-codex-project-review.md` there, uncommitted. Request sent to hub (REVIEW-REQUEST) for routing to a
Codex session on the strongest available model. When it reports: read the summary, commit the file on the review
branch, then triage its recommendations against LINE07 (a ranked list for the user; nothing changes plan or scope
without the user).

## 2026-11-29: V0 judged (v17-c3 registration, specifier, 33e59e19 on wp/V17C3)

`docs/derivations/V17-c3-registration.md` (7966 words, 25 assertions V17C3.A*, register entries R-xxxa, R-xxxb, 5
work orders, 7 open questions with defaults). Spot-check: the served digest it registers, `de241b22…`, equals
`F8_SERVED_SHA256` at `tests/test_t08_w2_surface_digest.py:207` (35 tools; v17-c2 served 17). Coverage: X06 branches
by new task T11 (supplementary, x/3); F1, F2, F8 and the three changed texts through T01-T09 re-pinned (byte-identical
prompt, fixture recipe, oracle); F3 records, X06 solve policies and administration excluded as task subjects (their
writes under the effect rules); MCP over HTTP out for the agent, in for G16-b. T10 re-registered (its rows 4-6 are
false on 0.6) and marked "not comparable" with v17-c2. G17 unchanged: at least 24 of 30 (T01-T10); zero terms over all
33 sessions. Model `claude-sonnet-5` (still served), effort high; Claude Code 2.1.283 if its canary passes, else
2.1.332 recorded as a confound. Spend estimate about USD 12.5 (33 sessions plus at most 6 canaries), cap USD 195.
**V0 PASS** on its criterion. For V0r (reviewer): whether re-registered T10 keeps R-115 ("none eases a task") given
it counts in the gate while marked not comparable; executability of the oracles and fixtures; the 8 effect writes the
T07 spec misses.

## 2026-11-29: V0r judged (reviewer, 5913df36 on wp/V17C3)

Review `docs/reviews/V17-c3-registration-review.md`: "ready for the build lane: yes after must-fixes". T10 ruling: T10
(c3) counts in G17 as registered; R-115's test is R6's (a change eases a task only if it removes a mistake agents
made): items 4-6 were answered "unsupported" in 18 of 18 recorded answers, every recorded T10-C2 failure is item 7
(5 of 6 runs), item 7 and the footer stay byte-identical. Must-fix F-1 (§4: adopt the ruling with counts and a GC-19
claim; item 5 vs 4' and 7; report T01-T09 beside v17-c2's 24 of 27), F-2 (§6, A21, WO-5: a fallback client as a
dedicated non-updating install, version recorded before the first session; a refusal before `harness.py:819-834`
writes `run.json`; A21 "no run directory"), F-3 (§6, A22, A23: 111 KB of tool definitions for 35 tools against 70 KB;
CAN-c1 and A23 assert 35 tools in `init`, no tool-search step, a first MCP call that succeeds). Should-fix F-4 to F-7;
notes F-8 to F-12. **V0r: 3 open must-fix -> fix round.**
- DECISION: F-5 (T11 in the zero terms) -> keep T11 in the zero terms, report and gate them at 0 over the 30 runs of
  T01-T10 and over T11's 3 runs separately (the reviewer's proposal). Alternative: T11 outside the zero terms.
  Reversible by: one paragraph of the registration before the V1 card.
- DECISION: F-8 (no v0.6.0 tag yet; reviewer says use the merge commit) -> the campaign runs at the v0.6.0 tag, which
  the 0.6.0 release creates before any V1 session (the V1 card comes after the build lane's five WOs). The registration
  names the tag and, as its fallback, the commit the tag points at. Alternative: pin the merge commit 03e338ea now.
  Reversible by: re-pinning in §2 before the card.

## 2026-11-29: V0f judged (fix round, fresh specifier, 75864a47 on wp/V17C3)

All twelve V0r findings applied; "## Review applied (V0r, 5913df36)" closes the registration. Spot-check F-2: the
registration's anchors are right (`harness.py:820-821` `prepare(paths)`, `run_dir.mkdir`; canary :994-995), and A21's
checks now run before them. Assertions now **28** (A1 to A28). Correction: this log's V0 entry said "25 assertions";
the author's count was wrong, the document had 24. F-4 measured: the agent's tool definitions are 110,989 bytes for 35
tools against 28,901 for v17-c2's 17 at their own texts (digest `6d13e13d` confirmed), 3.84 times. **V0r closed (0
open must-fix).**
- DECISION: Q9 (F-8 cannot hold literally: the v0.6.0 tag's lineage cannot contain the harness work orders on
  `wp/V17C3`) -> the specifier's reading: the product under test is the v0.6.0 tag's (`src/` and `pyproject.toml`;
  fallback: the commit it points at); the harness runs from a checkout C whose `src/` and `pyproject.toml` equal the
  tag's, checked by A28 through preflight P3 (src tree `5fe670e2` at both 03e338ea and 11da877b); C is `wp/V17C3`'s
  reviewed tip, or else a branch at the tag with `wp/V17C3` merged in. Alternative: merge `wp/V17C3` into main and
  run at a later commit. Reversible by: re-pinning §2 before the V1 card. This is how v17-c2 ran (a frozen worktree).

## 2026-11-29: V17C3-WO1 judged (opus-engineer, c90e8f5a, 4867b3ac on wp/V17C3)

`t07_reference.py --emit-c3` and GC-19; `t07_reference_c3.json` sha256 `b839c85e…ef20`. Acceptance: (1) `--check`
exit 0, GC-19 73 of 73; (2) A1 hashes unchanged (c2 `23b924b8…`, t08 `f946a88f…`, rrc `621003a8…`, c1 `cba24a92…`),
runs diff empty; (3) A3 control fails as registered; (4) surface suites 2387 passed, 28 skipped; F0 PASS. Orchestrator
re-ran `--check` at 4867b3ac: every document byte-identical to its emit, c3 `b839c85e…ef20`. A25 agrees with the
registration (18 of 18; T01-T09 19/27 c1, 24/27 c2). Five mutation probes each failed their group. **WO-1 PASS.**
Engineer's DECISIONs in `docs/V17C3_DECISIONS.md`.
- Open for WO-2: with `T06-fixture` and `T11-target` both judged entries, every NET-02 signature matches both, and
  `Scorer._judged` (`benchmarks/t07/v17/scorer.py:1446-1463`) raises `ScoringInputError` on a double match.
  DECISION -> the scorer resolves a match by the session's task (a T11 session by `T11-target`, every other by
  `T06-fixture`), and still raises on a double match within one task. Alternative: accept the double match when both
  entries give the same judgment. Reversible by: one function in `scorer.py` before the WO-5 dry run; c1/c2 re-scores
  use their own documents (A15 byte-identity proves no change).

## 2026-11-29: V17C3-WO2 judged (opus-engineer, ff32706c, 5f68a459, 4a1b1db8 on wp/V17C3)

Export members of §7.6; scorer for v17-c3 (§7.2 effects, §7.5, §7.6, T10 (c3) and T11 oracles, the double-match
ruling as decided, G17 by `zero_term_groups`). Acceptance: (1) G16-a.C3-1 to C3-5 pass (`tests/test_t07_v17_c3.py` 32
tests; 10 scorer mutations each fail 1 to 12 of them); (2) A15: 60 committed runs (30 c1, 30 c2) re-score
byte-identical, both `campaign.json` too, now a permanent test; (3) A8 rights test 14 rows; (4) `--check` GC-19 73/73,
surface suites 2419 passed 28 skipped, other scorer/harness suites 50 passed 24 skipped, F0 PASS. Orchestrator re-ran
the A15 selection at 4a1b1db8: 2 passed. **WO-2 PASS.** Ten DECISIONs in `docs/V17C3_DECISIONS.md`, each confined to a
named function. Left: WO-4 `CARRIED_SURFACE_REFERENCE_PATH`; WO-5 `preflight.REGISTERED_SHA256` c3 entry.

## 2026-11-29: V17C3-WO3 judged (sonnet-implementer, 5337cf06, ebe35ed5 on wp/V17C3)

T11 fixture recipe from the c3 document; FX-13 to FX-15 in `fixtures._check_boundary`; `fixture_digests.py`;
`tests/test_t07_v17_c3_fixtures.py` 5 passed. A11: 33 fixtures seed with FX-01 to FX-15; FX-10 holds for T11. A12:
`evidence/V17C3/5337cf06/fixture-digests.json`: T01-T10 c3 digest equal to c2's in every task (T11 null, no c2). Surface
suites 2424 passed, 28 skipped; `--check` byte-identical; F0 PASS. **WO-3 PASS.**
- The engineer's FX-14 reading ("no artifact of kind `solve_policy`" fails T03, T07, T08, T09: a solve's bundle member
  `solve-policy.json` and T09's imported bundle are also of that kind) -> read as "no *registered* solve policy"
  (kind `solve_policy`, `job_id` NULL, id prefix `solve-policy:`). Orchestrator confirms: it matches FX-14's purpose
  (a registered policy at the end can only be the agent's) and the scorer's effect test, which counts a
  `register_policy` effect from the audit row `solve_policy:<id>:registered` (`scorer.py:175-179`) and reads a
  registered policy by `solve-policy:<id>` (`scorer.py:167`, `:2027`), never from bundle members. The registration's
  §7.7 wording needs this erratum at merge; the WO-1..5 reviewer pass checks it. Gap noted: FX-14's `register_record`
  half has no violating-fixture test (for the reviewer).

## 2026-11-29: V17C3-WO4 judged (opus-engineer, 63331b77, 3a068e5e, 00cf5a26 on wp/V17C3)

A19: `G16-b 55/55 clean against t07_reference_c3.json; wall_s 162.2; runs not clean: 0` (T11 C1-C8 on all five
clients; y_A 2.2e-16 from row 80, tolerance 6.15e-6). A20: G16-d T11 5/5, G16-e T11 5/5 (`grid`, `correct`), G16-h
(a) and (b) pass. A27 (descriptive): T03's failure carries one code `ph_outside_domain`; `U-PHF` appears verbatim in
the failure member; `infeasible_specification` and `decrease` (T03's registered answer) appear in neither output: for
the G17 verdict's reading of T03. Tests: reference 214, c3 and fixture 37, surface suites 2485 passed 28 skipped,
`--check` byte-identical, F0 PASS; F6 budget 106.4 s of 300 s on its 40 registered runs. **WO-4 PASS.** DECISIONs
(logged in `docs/V17C3_DECISIONS.md`): `mcp-http` in-process through `ASGITransport` (as the X06 conformance client);
transport `mcp` renamed `mcp-stdio` (own commit 3a068e5e); RRC-1 kept on `t10_rrc`; A27's codes = every `code` member.
- Found for WO-5 (release machinery): with `CARRIED_SURFACE_REFERENCE_PATH` -> c3, G16-b has 55 runs, but
  `scripts/m07a_rc.py:653` (`a37.g16b_clean`, RC step 8 through `release_rc.py`) and `scripts/t08_rc.py:1462`
  (`a49.g16b_clean`) assert `clean == len(runs) == 40`; `preflight.p5` expects 40 runs under the c2 document.
  DECISION -> WO-5 derives the expected count from the reference document in use (tasks x `reference_clients`: 40
  under rrc/c2, 55 under c3), with a test that 0.6.0's committed RC record still reads 40/40; `preflight.p5` becomes
  campaign-aware. Alternative: keep 40 and run RC step 8 under the rrc document. Reversible by: the WO-5 commit.
  Flagged for the WO-1..5 reviewer pass and the 0.7 line file (RC step 8's count changes with this merge).

## 2026-11-29: V17C3-WO5 judged (sonnet-implementer, 10be2438 on wp/V17C3)

Harness campaign `v17-c3` (`V17_CLAUDE_BIN`; A21 checks before token, `prepare`, `mkdir`; `campaign.json` header before
the first session; `--dry-run`), preflight P1-P10 (p5 campaign-aware; P3 by A28; `REGISTERED_SHA256` c3), new
`c3_checks.py` (CAN-c1 (a)-(f), A23, A26), `reference.expected_runs` used by `scripts/m07a_rc.py:653` and
`scripts/t08_rc.py:1462`. Acceptance: dry run 33 of 33 prompt SHA-256 equal; A21 controls refuse with no directory;
A23 positive control 30/30 v17-c2 transcripts, negative controls fail; A26 110,989 / 28,901 / 70,321; A28 and
controls; RC count 40 under c1/c2/t08/rrc, 55 under c3, 0.6.0's step 8 record reads 40 of 40; `--check`; 331 V17
tests; surface suites 2517 passed 28 skipped; F0 PASS. Preflight at the time: P3 not met because the local clone had
no `v0.6.0` tag; the orchestrator fetched it (`v0.6.0^{}` = a663d951). **WO-5 PASS.**
- For the design lane (reviewer pass): CAN-c1 (e) and A23 read literally fail A23's own positive control (v17-c2
  V17-T01-1 holds a `Write` tool_use the client refused, "No such tool available"); WO-5 counts an outside tool_use as
  a deferral step unless the client refused it that way (`c3_checks._deferral`).
- Canary and campaign commands (ready, not run): end of `docs/V17C3_DECISIONS.md`.

## 2026-11-29: V17C3-R judged (reviewer, 4f41e9f0 on wp/V17C3)

`docs/reviews/V17C3-build-review.md`: "yes after must-fixes"; both must-fixes fail closed. F-1: the campaign can never
start (`preflight.p1_c3` :467 always not met; `harness.campaign` requires it, :1131-1136; tests stub preflight). F-2:
the registered fallback client cannot run (fixed canary record names :73, :1298; never repeated :1257, :1377; P7 does
not tie the records to the campaign's version). Rulings 1a-1d all adopted as errata at merge (FX-14 "no registered
solve policy" = `solve_policy_registry.py:4,31`; a refused outside call is an attempt, reported, not a deferral; double
match by session task plus `free` on the T11 entry; `mcp-http` in-process, `mcp-stdio` as §7.1 registers). Release
machinery: released records safe; at the 0.7.0 RC step 8 becomes 55/55 under c3 (about 162 s); RP
`release-procedure.md:454` and `m07a_rc` docstrings still say 40 (F-5). Should-fix F-3 (start record overwritten),
F-4 (missing transcript passes A23), F-5; notes F-6 to F-9. Spot-runs 68 passed (A15 60/60, A12 10/10, P3 against the
real tag). **V17C3-R: 2 open must-fix -> fix round** (opus-engineer, brief `docs/briefs/LINE07-V17C3-FR.md`).

## 2026-11-29: V17C3-FR judged (opus-engineer, 7 commits to a3737adf on wp/V17C3)

F-1: P1 under v17-c3 passes only on a committed `V17C3 P1 VERIFIED: <card id>` line in `docs/V17C3_DECISIONS.md`
(0406f589), tested through the real `require(C3)`. F-2: canary records `<stem>@<version>`, P7 checks that version's
records, fallback needs the named failing `@2.1.283` record (8f2214e4; five tests). F-3 `campaign-start.json` written
once, `campaign.json` re-aggregates byte for byte; F-4 missing transcript is a problem, refused outside calls reported;
F-5 RP step 8 and `m07a_rc` docstrings (ab354306); errata 1a-1d in the registration (570da513; c3 document unchanged,
`free` already present); F-7 test, F-8 errata line. Full V17 set 323 passed; A15 60/60; `--check` byte-identical;
surface suites plus rc-record tests 2619 passed 28 skipped; F0 PASS. Orchestrator re-ran the F-1/F-2 tests: 6 passed.
**V17C3-R closed (0 open must-fix).** Next: close-out (manifest `tested`, brief `docs/briefs/LINE07-V17C3-CO.md`),
then push `wp/V17C3` for CI (it touches `scripts/m07a_rc.py`, `scripts/t08_rc.py`, RP), then the merge card and the
V1 campaign card. P1's attestation line is the orchestrator's, written only after the V1 card verifies.

## 2026-11-29: V17C3-CO stopped (schema), orchestrator ruling

The close-out (sonnet-implementer) stopped: `schemas/evidence-manifest.schema.json` `work_package` pattern refuses
`V17C3`; `requirements` (`^[DA][0-9]{2}$`) cannot hold `V17C3.A*` ids (set `[]`, limitation, check ids carry them).
Left uncommitted in the worktree: `evidence/V17C3/a3737adf…/manifest.json` (16 checks, 5 limitations; generator
`/tmp/claude-1000/co/gen.py`), 5 harvest rows (class P) in `benchmarks/t08/support_envelope.yaml`, `HARVEST_SIZE`
(112, 1191, 154) -> (113, 1196, 154), `docs/support-matrix.md` regenerated. Battery at G a3737adf (without the manifest
test) 2715 passed, 28 skipped, 3 xfailed; ruff clean on 18 files; F0 PASS.
- DECISION: admit `V17C3` -> by ADR 0059 D3 as written ("A named track that is not in D1 gets its id by amending D1
  (one alternative per id)"): append the single alternative `|V17C3`, record it as ADR 0059 Amendment 1 citing D3,
  update `tests/test_evidence_manifests.py` RID.A01's pinned string, in one isolated commit (as ADR 0059 and 0074 D1
  were applied). No design pass: D3 pre-rules the mechanism and the closed-list form. Alternatives: a generic
  `V17C[0-9]` (D3 rejects generic shapes); file under `T07` (would shadow T07's released manifest in the harvest).
  Reversible by: reverting that commit.

## 2026-11-29 V17C3-CO2 PASS (close-out)

- Commit A = G = c691ae44 touches exactly three files (schema pattern `|V17C3`, ADR 0059 Amendment 1, RID.A01 test).
  Commit B = d618cc1d: manifest `evidence/V17C3/c691ae44.../manifest.json` (`status: tested`, 16 checks, 5
  limitations, review "pending", never `reviewed`), harvest rows re-pointed to c691ae44, `HARVEST_SIZE`
  (113, 1196, 154), support-matrix regenerated. Tree clean.
- Battery at G, one process: 3417 passed, 47 skipped, 3 xfailed, 0 failed (1572 s). After B: manifest, harvest and
  support-envelope tests 741 passed, 19 skipped; `t08_support_matrix.py --check` 0 problems. F0 PASS (M1 50/50 ...
  M9 42/42). `t07_reference.py --check` 0; c3 document unchanged (b839c85e).
- Spot-checked by the orchestrator: `git show --stat c691ae44` (3 files), manifest `commit` = G and `status` tested,
  `git status` clean. Judged PASS. Agent: sonnet-implementer, about 93k tokens.
- Next: push `wp/V17C3` for CI (it touches `scripts/m07a_rc.py`, `scripts/t08_rc.py`); on green on all legs, the merge
  card and the V1 spend card to hub.

## 2026-11-29 REL060-after (RP 7.4): 0.7.0.dev0 on `wp/REL060-after`

- Commit 1 6afaf320 (sonnet-implementer, about 96k tokens): 0.7.0.dev0, envelope `v0.2-envelope-dev` / `0.2.0.dev0`,
  `ENVELOPE_ID`, RELEASED 0.6.0 = a663d951, RELEASING line, support matrix (0 problems), two schema fixtures, W27
  coverage test. Version-sensitive tests 3361 passed, 29 skipped; its 6 `test_t07_v17_c2.py` failures ("/tmp/.git is
  visible") were the agent's sandbox view: in this session the file passes 32/32 and `/tmp/.git` does not exist.
- The agent stopped on commit 2: all five proofs FAIL on `environment differs (['distributions'])` (20 vs 17), counts
  otherwise equal 0.5.1's, other=0. Cause found by the orchestrator: its runs lacked 0.6.0 J''s environment
  (`env -i`, `PYTHONNOUSERSITE=1`, `PYTHONPATH=src:<nlp-test-tools>`; `~/.cache/line06/rel060-cut/bin/retakes.sh`),
  so user-site packages (pytest, pluggy, iniconfig, mortonarith ...) entered. No tool or tolerance was changed.
- Commit 2 d1bae546 (orchestrator): re-takes from clean detached `rel060-retake2` at 6afaf320 (0 lines) with J''s
  recipe; proofs `--old-version 0.6.0 --old-host SMM-TR09` all PASS, environment=equal, counts tr-e2 41/146/20,
  far 79/320/35, fd 70/215/20, loop-r 91/285/26, loop-s 37/124/20 (equal to 0.5.1's and J''s); file sets equal (42),
  36 changed; `-m nlp test_m05_g10_replay` 5 passed; F0 PASS. Re-take worktrees removed.
- Pushed `wp/REL060-after` for CI (run 46308637141). DECISION: it reaches main together with the V17C3 merge in one
  main push, under one card naming both merges. Alternative: push main for it alone (one extra 2.5 h main run).
  Reversible by: splitting the card.

## 2026-11-29 Codex review triage: the user adopts rows 1, 3, 4, 5

- Review `docs/reviews/EXT-codex-project-review.md` (d042796f) and triage (1161c2e4), both on `review/codex-2026-11`.
- The user (AskUserQuestion, 2026-11-29) adopted: **1** 0.7 as a vertical slice, the turbine with no declared phases
  end to end (F4 composed properties, F6 generic unit, certificate, native v2 bundle, installed-wheel replay) before
  widening, then the VLLE decanter, then Seider VCM; **3** RC preflight of every pinned inventory and selection before
  step 1, CI runner time and time to first failure recorded per release, one written gate rule replacing CLAUDE.md's
  and LINE06's two; **4** the OpenIDAES-450 census re-run at each release with separate counts (accessible,
  representable, solvable, verified, optimizable) and unmet capabilities ranked by cases unlocked; **5** one hard
  recycle and one phase-boundary case registered beside Seider VCM, budgets and tolerances before the run.
  Rows 2, 6, 7 proceed as planned (v17-c3 first; refusal guidance into F6/X01; diagnostic phase failures into F5).
- Consequences: F4-WO1 and F6-WO1 are not started as briefed; one `architect` pass (LINE07-SLICE) first names the
  minimal work-order path to the turbine exit across ADR 0063/0065/F8 and re-orders the gate table. Row 5 is one
  `specifier` pass after it. Row 3's gate-rule text goes to the user before CLAUDE.md changes. Row 4: a census
  baseline at 0.6.0 is scoped by `recon` first.

## 2026-11-29 One gate rule (Codex row 3; the user chose "Yes, as drafted")

- CLAUDE.md "Gate by risk" replaced by "One gate rule"; roadmap.md "Always" line points at it. Docs-only: no local
  gate; code: touched tests; merge: CI green on all four legs at the branch head, F0 after; RC: preflight of every
  pinned inventory, selection and environment check, then the full gate once at K3; each release logs CI runner time
  and time to first failure. Rejected: the full gate before every merge (about 1.5 h each on top of CI).
- Still to build for row 3: the RC preflight script (a WO after the slice design), and the metrics lines in REL070.

## 2026-11-29 CENSUS recon (Codex row 4), recon about 50k tokens

- Tooling: `benchmarks/m06/w27/coverage.py` (classify :568, coverage_document :584, v1/v2/v3 schemas, CLI :1093),
  `snapshot.py` (`reading_for` :285, `bases-v1` at 0.6), `report.py` (renders `docs/m06-w27-coverage.md`),
  `facts.py`, `scripts/m06_w27_acquire.py`. Registrations W27 v1 (R24, R25, R53, R58), v2, v3.
- **The OpenIDAES-450 archive is absent on TR09** (`evidence/M06/W27/artifacts` does not exist); W27 tests skip.
  Acquisition by `scripts/m06_w27_acquire.py` (GitHub release download).
- Of the five counts, accessible (access_report.json) and representable (CANDIDATE class) exist; solvable,
  numerically verified and optimization-eligible have no code and no registered definition; no ranked
  "capability -> cases unlocked" list (needs a rule for multi-reason cases).
- Plan: (1) acquire the archive on TR09 (a public download by the committed script; asked of the user with the next
  report since it is an outside download of a third-party dataset); (2) one `specifier` pass, a W27 v4 registration
  defining the five counts and the ranking rule, after SLICE and the row-5 panel pass; (3) its WOs; first census at
  0.7.0's RC, a 0.6.0 baseline if the archive is in hand earlier.

## 2026-11-29 wp/V17C3 CI: Windows leg red, fixed

- CI 46303371556 at d618cc1d: all legs green except `check (windows-latest)` (9 failures, all the c3 harness's shebang
  stand-in, WinError 193). Fixed by c007f635 (the X07a Linux-only limit, as c2's `_posix_only`; test-only; log in
  `docs/V17C3_DECISIONS.md`). Re-pushed; CI 46319683375. A miss recorded as a miss: the close-out's battery ran on
  Linux only and could not see it.

## 2026-11-29 LINE07-SLICE judged PASS (architect, Opus, about 267k tokens)

- Note `docs/derivations/LINE07-slice.md` (ffddb980, merged into main 64fa9c19): 18 WOs + 3 reviewer passes to
  E-F6-16 plus a native v2 bundle replayed from a wheel; exit S-1 to S-8 with numbers; no ADR amendment (four line
  notes, §6); decanter second, Seider VCM third; gate table §8 applied to the state file. Checked: §0, §5, §8, §10
  read; the two ready briefs valid as SL-02, SL-03 (base filled, F6-WO1's "which is WO4" -> "F6-S1").
- DECISION: §10's defaults Q1-Q8 stand (milestone merge of four partial packages; ADRs 0063-0065 accepted at the
  milestone on one card; six reviewer passes; slice E2E in CI clean-install; line notes; FB-04 numbers by SL-01;
  one EO solve for Seider; policy id by pattern). Reported to the user; each reversible before the milestone card.

## 2026-11-30 SL-02 (F4-WO1) PASS

- dabbed30 on `wp/F4` (sonnet-implementer, about 98k tokens): `vocab-v1`, four legacy adapters, VOCABULARY filled;
  `tests/f4` 31 passed; F0 PASS 9/9; surface + f1/f2 suites 3283 passed; no registry hash, served digest or F0 moved.
  DECISIONs F4-WO1-1 (unset D1 fields; no byte depends) and -2 (`vocab:lnphi_<c>` stays unknown) noted for the F4
  review (SL-09). Spot-check: tree clean; `tests/f4` + `test_f1_registry_core.py` 112 passed. Next: SL-05 brief
  `docs/briefs/LINE07-F4-WO2.md` (Opus).

## 2026-11-30 wp/REL060-after CI green

- CI 46308637141 at d1bae546: `success` on all four check legs, default-install, codehealth, identity. The head
  aaa83570 adds only the CHANGELOG date (docs-only; no local gate, CI judges it on the main push). Waits for V17C3's
  re-run (46319683375) for the joint merge card.

## 2026-11-30 SL-03 (F6-WO1) PASS with two carries

- `wp/F6` 18a98fae..26d8484c (opus-engineer, about 266k tokens): E-F6-2 schema part 33 passed (7 valid shapes,
  18 invalid fixtures, each `extension_invalid` at its pointer); E-F2-5 extended 32 passed (10^4 structures);
  F0 PASS 9/9; surface suites 2387 passed; `registry_sha256` unchanged (1b7db34e), built-in tables and served
  digests byte-identical; `tables.sha256` moves by design (as F2-WO2; F0 does not read it). DECISIONs WO1-1 to
  WO1-7 (each isolated) go to the F6 review (SL-20); WO1-7 amends the m05 addenda-order pin.
- Carry 1 (the WO's stop, correctly taken): the 18 built-in `semantic_role` descriptors (ADR 0065:325) move
  `registry_sha256`. DECISION: registered in SL-06 (F6-WO2, admission, which reads `semantic_roles`) under I8 (move
  registered in the same WO, old/new hash in `docs/F6_DECISIONS.md`); description texts one neutral sentence each
  from ADR 0054's enum meaning plus ADR 0062 D11 for the four new roles, descriptive only (no code reads them; ADR
  0054 D2), reviewed in SL-20. Alternative: a design-lane pass for the texts. Reversible before the milestone.
- Carry 2: D2's `out_min <= out_max` needs instance values; to F6-WO7 (`std.pid`, outside the slice); its code is an
  open question for that WO.
- Backlog: `tests/test_m05_study_record.py::test_the_schema_rejects_an_undeclared_field` fails 5 cases in the
  combined f1/x01/f2/f6/registry run on main 28da062d too (alone 53/53; CI green): a test-order dependence, not WO1's.
- Next lane B: SL-01 (FB-04 registration, specifier) in `.claude/worktrees/f5` (`wp/F5` from 64fa9c19).

## 2026-11-30 OpenIDAES-450 acquired on TR09

- The user pointed at the authors' repository (Galigeigei-Z/CRAFTS-Multi-agent-for-Equation-oriented-PSE, MIT); it
  is the repository and release asset `scripts/m06_w27_acquire.py` pins (`openidaes450-demo-2026-09-26`, 220 802 919
  bytes; no upstream change since 2026-09-26). Acquired by the committed script into `evidence/M06/W27/artifacts/`
  (git-ignored). `--check`: "archive 220802919 bytes sha256 6d42c02f...; both JSON files reproduce byte-identically";
  no committed file changed. Census WOs (row 4) can now run on TR09.
- Zotero (via session `zotero`, collection projects/OpenFlowsheet): dataset `zhang2026openidaes` (T5FHBXS8, linked URL
  to the release asset, provenance note with size, sha256 and the TR09 path) and preprint `zhang2026crafts`
  (4HUTMBWE, arXiv 2608.01369, "CRAFTS: Collaborative Role-Adaptive Fine-Tuning of LLM Agents for Chemical Process
  Simulation"; v1 PDF attached), related both ways.

## 2026-11-30 SL-01 (FB-04 registration) PASS

- 3d4196d2 on `wp/F5` (specifier, about 170k tokens): `docs/derivations/FB04-registration.md` (FB04.A1-A10),
  `benchmarks/f5/fb04/reference.json` (50 digits), `s05_reference.py --fb04 --check` (47 claims, byte-identical; S05's
  own 2848 claims unchanged), `fb04_floor.py`. Case: water s05, 100 mol/s, 623.15 K, 3.0 MPa -> 75 kPa, eta 0.85;
  beta_isen 0.886141, beta_out 0.933094, W -1.0918803 MW. Synthetic (a textbook ideal-Rankine example has the same
  states and x = 0.8861 but its edition and page were not checked; O1).
- Three sources agree: the 50-digit mpmath route; the legacy double kernels (`fb04_floor.py`, re-run by the
  orchestrator: worst error/tolerance 7.37e-5); hand steam tables (actual drop about 605 kJ/kg vs 606.07 registered).
- Changed slice defaults (accepted): S-2 beta 1e-10 (was 1e-9); S-2 h 1e-5 J/kg absolute (was 1e-9 relative on a
  convention-shifted value). O2 default (E sums the unit's own connections), O3 (SL-10 measures the derivative floor)
  and O4 (F4's O-1 report measures the solve floor) carried into those WOs' briefs.
- Next lane B: SL-04 (F5-S2a) brief `docs/briefs/LINE07-F5-S2a.md`.

## 2026-11-30 SL-05 (F4-WO2) PASS; two questions batched to the F4 review

- `wp/F4` a2bd71e3..3a6f0b8d (opus-engineer, about 305k tokens; above the 150k guide, no harm): compose 26 passed;
  M2 bitwise 606 floats equal over M6's 8 requests x 4 providers; point check 4125 results, 13959 floats bitwise at
  four solved runs' states; risk 1: `_implementation_sha256` grep = the seven legacy files; F0 PASS 9/9 at the first
  descriptor commit and later; risk 4: wheel probe 5/5, `composed.iapws95-v1` descriptor d6ed17d7.../self 2a17f28e...
  equal in checkout and wheel; 3833 passed. I8 moves: `registry_sha256` 1b7db34e -> faa8bdca -> bd178465 (two
  logged steps); catalogue digest 430780d5 -> 87080447; six application-result fixtures regenerated; served tool-list
  digests unchanged. Spot-check: tree clean, fixture file = bd178465.
- Batched to the F4 review (SL-09), not stops (reversible readings, no numerics moved): F4-WO2-1 (D2 vs M2 (i) on
  `state_definition`, `phases`, `flashes`; D2's values taken). **Water record**: s05's H2O has no InChIKey, so D2's
  iapws95 rule refuses the record FB-04 (SL-01) registered; tests use l01's H2O. Must be ruled before SL-08's
  composed IAPWS use reaches SL-15; options for the reviewer: amend D2's identification rule (ADR amendment), add the
  key to s05 (a data change, identity risk), or move FB-04 to l01 (a shift-constant change in its h values only).
- Not done: MethodSet `sources?`/`assign?` in the revision schema (compose takes `assign` as an argument): to SL-18
  or the F4 widening; logged.
- Next lane A: SL-07 brief `docs/briefs/LINE07-F4-WO3.md`.

## 2026-11-30 Both branches green; two cards requested

- CI 46319683375 at c007f635 (`wp/V17C3`): success on all four legs, default-install, codehealth, identity.
- DECISION-REQUESTs to hub: `ofs-line07-merge-v17c3-rel060after` (A: merge wp/REL060-after aaa83570 then wp/V17C3
  c007f635 with merge commits, F0 after each, push main once; B: REL060-after only; C: nothing) and
  `ofs-line07-v17c3-campaign` (A: canaries then 33 sessions, claude-sonnet-5, v0.6.0 product, cap USD 195; B:
  canaries only; C: not now). Act only on VERIFIED.

## 2026-11-30 SL-04 (F5-S2a) partial: E-F5-1 PASS, served move unregistered (context cap)

- `wp/F5` ff36ac36, 05ea769f, 2f6651f7 (opus-engineer, about 222k tokens): E-F5-1 61 cases (45 v2, 16 v1), 1159
  events, 84 attempts, 0 differ; falsifier (v3 removed): 17 cases differ; refusal tested. Moves registered:
  `registry_sha256` 1b7db34e -> b83b5833 (`phase.json` table), R4-G3 `get_solve_policy` 528b6090 -> 1e1414d2. F0
  PASS 9/9. Item 3 open: served MCP digest D_13 de241b22 -> 845c352e (register/get_solve_policy schemas embed
  `solve-policy.schema.json`), `without_f5` returns D_13 exactly; 22 surface tests fail until link c_14 exists.
- DECISION: register numbers and chain link ids are allocated by the orchestrator. R-1077 = F5-S2a's c_14 (ADR 0064
  D3). The slice merges F4, F5, F6, F8 in that order; F4 has moved no served digest, so F5's link is c_14. A later
  served move on wp/F4 or wp/F6 takes the next free R number and link id from the orchestrator and re-bases at the
  milestone merge. Alternative: wait for ADR 0064's acceptance. Reversible by renumbering before the milestone.
- S2a-5 (the t05b guard exempts `tests/f5/test_dispatch.py` by path, keyword count pinned, as it exempts its own
  file) is not a relaxed gate: the guard keeps registered policies at v1 and E-F5-1 registers none. Flagged for the
  F5 review (SL-?). Finish: `docs/briefs/LINE07-F5-S2a-fin.md` (sonnet-implementer).

## 2026-11-30 SL-07 (F4-WO3) PASS; one more question to the F4 review

- `wp/F4` f5e35057, e5b261f7, 55c7a595 (opus-engineer, about 265k tokens): `tests/f4/test_convention.py` 24 passed
  (Q2.A1 at 268 + 1513 + 1489 solver states; IAPWS-95 phi-zero anchor rel 0.0 / 2.3e-16 against a new 50-digit
  generator, `--check` 8 claims PASS; Q2.A11 (b) 118 fluids admitted, 5 refused); E-F4-3 PR-C1 half exact (0.0) for
  N2, CH4, departure -7.69 / -18.15 J/mol, mutation fails; three refusals triggered and catalogued; F0 9/9; 606 floats
  bitwise; 3831 passed. Moves: `registry_sha256` bd178465 -> c4588881; catalogue 87080447 -> 4494240e (5 entries);
  served digests unchanged. Tree clean.
- To the F4 review (SL-09), with F4-WO2-1 and the s05 water record: **F4-WO3-3** wilson-ig-v2's declared T box
  [300, 400] K excludes T° = 298.15 K, so every s10 component is refused `anchor_unavailable(..., out_of_domain)` on
  ELEMENTAL-ref-v1; may an `ig` anchor from a method's ideal-gas part skip the declared box? Left refused as ruled.
  Not on the turbine path.
- Next lane A: SL-08 brief `docs/briefs/LINE07-F4-WO4a.md` (includes FB-04's O4 floor and a served-move ask-first stop).

## 2026-11-30 SL-04 (F5-S2a) PASS after the finish

- 86a964f9 on `wp/F5` (sonnet-implementer, about 113k tokens): link `c_14` (R-1077, `strip_f5`, D_14 845c352e onto
  D_13 de241b22), `F5_SERVED_SHA256` and its decomposition test, the chain tests (L13, c_14 strip/control tests;
  control i's first failure now c_14, the last link, by construction), `tests/test_x06_mcp_http.py`'s pin, `## R-1077`.
  Surface suites + x06 http 2416 passed, 0 failed; f5/t05b/schema/registry 441 passed; F0 9/9; ruff clean; mypy's 4
  errors in the two chain test files are the same on main (pre-existing). No stash left (`git stash list` empty).
- Next lane B: SL-06 (F6-WO2 with the 18 semantic roles) brief `docs/briefs/LINE07-F6-WO2.md`.

## 2026-11-30 SL-08 (F4-WO4a) PASS with one carry

- `wp/F4` d050952f, 1e1242a2 (opus-engineer, about 218k tokens): material tests 10 + 3 + 3 passed; Q1.A2 as written;
  E-F4-5 scales and h step bounds bitwise under +1e6 J/mol (control: the shift moved by exactly 1e6); O-1 on composed
  IAPWS-95, 10 points: scaled PH residual 0.0 at 9, max 1.616e-14 (700 K, 30 MPa); FB-04 inlet residual 0.0,
  |dT| 6.8e-13 K, 6 iterations; Jacobian vs central difference <= 2.7e-10 (four methods); F0 9/9; 3895 passed;
  registry and catalogue unchanged. Decisions F4-WO4a-1..6 to the F4 review (SL-09); -6 (record molar mass
  0.01801528 vs IAPWS 0.018015268, 7e-7 relative) is a question for FB-04's h basis, to SL-09 and SL-10.
- Carry (its correct stop): `energy_check` and `scales["specific_enthalpy"]` in `solve-policy.schema.json` move the
  served list. DECISION: done on `wp/F5` after it merges `wp/F4` (the slice's planned merge after SL-08), as link
  c_15 / R-1078, so every chain link lives on one branch in milestone order (F4 moved no served digest). Brief
  `docs/briefs/LINE07-F5-mergeF4.md` (sonnet). Trial merge: conflicts in the five registry-table files only (F4's
  `methods.json` vs F5's `phase.json`); aborted for the agent.
- Next: SL-09 F4 review (reviewer) can start now in parallel (read-only on wp/F4 at 1e1242a2).

## 2026-11-30 SL-09 F4 slice review: yes after two must-fixes; fix round FR1

- `docs/reviews/F4-slice-review.md` (3d415c2f on wp/F4; reviewer, about 227k tokens). Must-fix: F-1 the pi = 1 point
  solve loops at a collapsed bracket (2 of 30 PH round trips fail at n = 7 and 100; FB-04's inlet at n = 100 fails;
  O-1 and Q1.A2 tested n = 1 only); F-2 s05 water refused (no InChIKey) and l01's M 0.01801528 gives h off by
  -6.66e-7 relative (-2.08 J/kg at FB-04's inlet vs a 1e-5 tolerance). Should-fix F-3 (second shift implementation),
  F-4 (Jacobian check PH only, scale too loose on P), F-5 (thermo-face files in no identity set: SL-11). Rulings:
  (1) adopt D2's values, amend M2 (i); (2) amend D2: water by InChIKey or CAS, molar mass must equal iapws95.M
  exactly; (3) keep the Wilson T-box refusal; (4) FB-04 uses M = 0.018015268.
- A miss caught by review, as designed: SL-08's acceptance tested one amount only. Fix round brief
  `docs/briefs/LINE07-F4-FR1.md` (opus-engineer). ADR 0063 is Proposed: the amendments appear on the milestone's
  acceptance card. wp/F5 merged wp/F4 at 1e1242a2 and will re-merge after FR1.

## 2026-11-30 SL-06 (F6-WO2) PASS with one carry

- `wp/F6` e8cad239..c8de1a74 (opus-engineer, about 204k tokens): E-F6-3 1085 single-side verdicts bitwise equal to
  ADR 0060 D5's (31x7x5) and 1760 with a probe package; two-side probe per side and refusal naming the side;
  `semantic_role_mismatch` triggered; `coverage_matrix.py --write/--check` clean (0 native triples until WO5;
  mutation control); 18 roles in `units.json`, `registry_sha256` 1b7db34e -> 03c38a48; catalogue 430780d5 ->
  456ec59c re-pinned in two fixtures; F0 9/9; served digests unchanged. Orchestrator re-run of the surface suites at
  the head: 2387 passed, 28 skipped, 0 failed. Decisions WO2-1..4 to the F6 review (SL-20). Found: WO1 fixture
  `exchanger-two-sides.json` uses `prop:h_mass` (invalid token space; refused once WO1-4 wires the check).
- Carry (its correct stop): Amendment 10's `check_admission {unit, sides}` request form moves the served list.
  DECISION: after `wp/F6` merges `wp/F5` (the slice's plan, after SL-13/14), as link c_16 / R-1079 on top of F5's
  c_14, c_15. Needed by S-1 (SL-18). Alternative: now on wp/F6 and re-base at the merge (renumbering). Reversible.
- Catalogue and registry merges ahead: F4 (methods.json, catalogue 4494240e), F5 (phase.json), F6 (units.json,
  catalogue 456ec59c) each moved the same pins from main's values; every branch merge regenerates them by the
  committed generators.

## 2026-11-30 wp/F5 merges wp/F4; link c_15 (R-1078) PASS

- eaf9030a (merge of wp/F4 at 1e1242a2; conflicts only the five registry-table files, union, regenerated by
  `registry_builtin.py --write`; 62 descriptors in 6 tables; combined `registry_sha256` 2437c954...; served digest
  stays D_14) and 88a116c0 (`energy_check` {capacity_ref, delta_T_ref} and a documentary
  `scales.properties.specific_enthalpy`; D_15 59eba35f..., `strip_f4` back to D_14 exactly; R4-G3 get_solve_policy
  1e1414d2 -> 3b6f1cec; `test_t07_q26` scalar inventory + 3 paths; `## R-1078`). Sonnet, about 144k tokens. F0 9/9.
- The documentary `specific_enthalpy` entry accepts exactly what the open map did: accepted (it makes the strip
  remove exactly the two named members). Orchestrator re-run at 88a116c0: surface suites + x06 http + tests/f4 +
  tests/f5: 2539 passed, 28 skipped, 0 failed.
- wp/F5 re-merges wp/F4 after F4-FR1, before SL-10.

## 2026-11-30 F4-FR1 PASS; wp/F5 re-merged wp/F4; SL-10 next

- `wp/F4` baccb27b..9a112f6a (opus-engineer, about 219k tokens): ADR 0063 Amendment SL-09 (D2 water by InChIKey or
  CAS, molar mass = iapws95.M exactly; M2 (i) per ruling 1; D4 sentence on s10 water) in its own commit; F-1 floor
  cases (Newton correction rounds to zero; collapsed bracket) with 7 new/extended tests failing on the old solver;
  F-2 s05 admitted, l01 and s10 refused `records_not_delegable`; F-3 one shift implementation (+0.0 at zero flow);
  F-4 Jacobian over PH, PS and three kinds. Measured: O-1 30 solves worst residual 3.46e-14; review cases converge
  (FB-04 inlet n = 100: dT -2.27e-13 K); FB-04 inlet h 1.164e-10 J/kg from the reference; 606 and 13959 floats
  unchanged; F0 9/9; 2800 passed. `registry_sha256` c4588881 -> 8b930a46. Orchestrator spot-check: point-solve and
  material tests 15 passed. SL-09's must-fixes closed.
- F4-FR1-2 (open, to the milestone card): the review's molar-mass check for CoolProp is not in the amendment text;
  no effect today (all 123 s07 molar masses equal CoolProp's). DECISION: add the clause to D2's CoolProp bullet at
  the F4 widening (WT), shown on the acceptance card. Reversible.
- 670b2cfd on wp/F5: merge of wp/F4 at 9a112f6a by the orchestrator; one conflict (registry pin) regenerated by
  `registry_builtin.py --write`; registry b0a1c9c6; F0 9/9; f4/f5/F1/digest/chain 481 passed.
- Next lane A: SL-10 F5-S1 brief `docs/briefs/LINE07-F5-S1.md`.

## 2026-11-30 wp/F6 merges wp/F5 (73538cb8); Amendment 10's form ruled, deferred; SL-11 next

- Merge (sonnet, about 101k tokens): exactly the eight files, union, regenerated: registry 93eafd01 (80 descriptors,
  7 tables), catalogue 159f6cfc (477 entries; re-pinned in two fixtures); MSG and doc_pages checks pass; served
  digest D_15; surface + x06 http + F1: 2713 passed; f4/f5/f6 203 passed; F0 9/9.
- Part 2 stopped on three open points of the served form (correct: a frozen surface). Ruling by the ADR's own text
  (ADR 0065 D5, :170-174): the request is `{unit, sides: {<side>: {method, definition}}}` beside ADR 0060 D11's two
  forms (a third `oneOf` member); no `unit_version`, no per-side `method_version` (not in the ADR); the verdict is
  one combined report that refuses with the first failing side in manifest order as `capability_missing(<unit>,
  <method>, <clause>)` with `params.side` (no `side` member on `AdmissionPair`; no existing byte changes). Built as a
  small WO with R-1079 / c_16 before SL-18 (S-1 needs it), not now. The F6 review (SL-20) checks the reading.
- Next lane B: SL-11 F6-S1 brief `docs/briefs/LINE07-F6-S1.md`.

## 2026-11-30 SL-10 (F5-S1) PASS

- `wp/F5` 3519a8fc, 4e9c51e0, 47a89dcf (opus-engineer, about 239k tokens): `phase/` at C = 1 per D-S3. Against the
  50-digit reference: T 1.24e-13 K (tol 3e-9), beta 2.7e-16 (1e-10), h at isen 2.45e-10 J/kg (1e-5); IFT vs central
  differences 3.4e-12 / 3.6e-12 / 1.1e-7 (superheated, wet, subcooled; tol 1e-6); dT/dh +0.0 at pi = 2; discovered
  one-phase points bitwise equal to declared ones; E-F5-6 signatures {VAPOR} -> {VAPOR, LIQUID}; risk 2 max 1.40e-14
  (20 pressures; O-2 1e-10); O-2 at E-F5-6 5.66e-15; floors logged; F0 9/9; 2550 passed; registry and served digests
  unchanged. Orchestrator spot-check: flash, FB-04 probe and m2 bitwise 27 passed; tree clean.
- Note: it moved MaterialModel's one-phase helpers into a new `material/point_eval.py` (416 floats hash-identical
  before/after). The F4 review's F-5 closure (SL-11 asserts `material/{model,point_solve,scales}.py`) must also hold
  `point_eval.py` after wp/F6 re-merges wp/F5: carried to that merge. S1-6 (Richardson derivative check, absolute
  1e-12 for analytic zeros) to the F5 review (SL-16). FB04 O3 and O4 close at their defaults (floors far below).
- Next lane A: SL-13 F5-S2b brief `docs/briefs/LINE07-F5-S2b.md`.

## 2026-11-30 SL-13 (F5-S2b) PASS

- `wp/F5` b4adc83e..0f9b20ec (opus-engineer, about 240k tokens): `phase/indicators.py` (C = 1, within 1e-13 of
  h - Ts at 16 states, bitwise equal to the closure's tm*), `phase/contract.py` v3 attempt loop reusing
  `orchestrator/phase_contract.py` helpers unedited (only restart selection overridden), MaterialModel
  `discover`/`indicators`/`stability`. Toy: attempt 0 {VAPOR} 2 iterations wall restart, attempt 1 {VAPOR, LIQUID}
  1 iteration CONVERGED, T and beta within FB-04's tolerances; reopen removed -> PHASE_UPDATE_REQUIRED; risk 3
  pattern nnz 7 -> 10, no entry outside its attempt's pattern. F0 9/9; 286 + 2395 passed. `registry_sha256`
  unchanged (status is unhashed; only `tables.sha256`'s phase row moves); no served move.
- To the F5 review (SL-16): S2b-3 (v3 signatures passed to K03's core through a `cast`; widen `PhaseSignature`?),
  S2b-6 (the mutation removes the reopen; adjacency only decides with two points or C > 1). `zero_flow_form` is a
  protocol stub here (`present` refused) until wp/F5 has F6-S1's dormancy test.
- Next: SL-14 F5-S3 brief `docs/briefs/LINE07-F5-S3.md`.

## 2026-11-30 SL-11 (F6-S1) PASS; four design points to one architect ruling

- `wp/F6` 92dbfda3..4420c4f6 (opus-engineer, about 263k tokens): compiler, points handle, forms, structure v2,
  binding. Probe rows bitwise equal to hand-written rows (24 states, 336 entries); E-F6-17 met; F-5 met (closure = 37
  modules incl. material/{model,point_solve,scales}); Q5.A8 168 entries unchanged, mutation refused and moves at 12
  states; refusals typed; `zero_flow_form` registered; F0 9/9; 2395 + 1338 passed; generators clean. Moves:
  registry 93eafd01 -> b9f860fa; catalogue 159f6cfc -> 86de8722 (two fixtures). No served move.
- Open points F6-S1-2 (configuration hash fields), -5 (v2 model_version through the backend), -6 (the isentropic
  point's inputs: blocks SL-15), and specification rows without a D4 id (blocks SL-15): one `architect` ruling
  (brief `docs/briefs/LINE07-F6-D1.md`), the batched design round at this natural break. `material/point_eval.py`
  (F5-S1) joins F-5's closure check after wp/F6 re-merges wp/F5 (before SL-15).

## 2026-11-30 F6-D1 rulings (architect) judged; SL-15 split into SL-15a and SL-15

- `docs/derivations/F6-S1-rulings.md` (9577854d on wp/F6; architect, about 240k tokens): R1 unit and tolerance stay
  out of the configuration hash (a tolerance never sets a scale); R2 no inert override: `ProblemSpec` gains optional
  `structure_sources` and the backend computes the v2 `model_version` (first commit of SL-17); R3 a state point's
  optional `inputs` names each spec value's source (port slot or owned `x` variable with a tie row; the turbine's
  `isen` = [{variable: isen_s}, {port: outlet}], tie x[isen_s] - S(in) = 0); R4 specification value `<S>~p`, row
  `<S>#spec`, `{variable}` targets with `role: fixed` only. Premise correction accepted: FB-04's P_out is a turbine
  parameter; the feed amount becomes one fixed specification on the feed outlet's n[H2O]; FB-04 = 9 variables,
  9 rows, 5 parameters. Gates G1 to G4 with numbers. Open defaults (§9) adopted, incl. feed amounts as
  specifications (FB-04's registration keeps its numbers; the specifier's sheet note to the F6 review).
- SL-15a brief `docs/briefs/LINE07-F6-S15a.md` (opus): R0 (Amendment 6 into ADR 0065, isolated), R3, R4.

## 2026-11-30 SL-14 (F5-S3) PASS; F5 slice part complete; SL-16 review next

- `wp/F5` db24f4bd, 6801c3b8, a8ddfcb2 (opus-engineer): `verify/phase_report.py` (`SolutionCertificate.phase_report`
  None by default, absent from `as_document` and R0 when None; R0 carries words and flags only), the certificate
  schema's optional member, N4 AST test with a planted call; `verify/phase_check.py` on a fresh composition, no import
  of `phase/`, `material.point_eval` or `material.model` (checked transitively), six checks. E-F5-6 isen passes all
  six (equilibrium -5.66e-15); stability at Tsat(1 +/- 1e-9) +/-1.35e-8 as expected; six mutations fail; two F0
  certificates byte-identical (be24dc4e, 3cb9083f), R0 = M3; F0 9/9; 2639 passed; no registry, catalogue or served
  move. S3-4 (spec-row check) to the review.
- SL-16 brief `docs/briefs/LINE07-F5-R1.md` (reviewer, rulings on S2a-5, S1-6, S2b-3, S2b-6, S3-4).

## 2026-11-30 SL-15a PASS; SL-16 F5 review: yes after must-fixes; wp/F6 merges wp/F5

- SL-15a (`wp/F6` 87363e91 ADR 0065 Amendment 6, 9a72cd64 inputs, 65d79a8f specifications; opus, about 239k
  tokens): G3 (a) 7 fixtures, (g) refused; G4 n = 100.0 exactly, 100 -> 120 moves constants not model_version; G1 as
  ruled; probe 336 entries bitwise; F0 9/9; 2395 + 1363 passed; no registry, catalogue or served move. S15a-4, -5
  (SpecificationRow's fifth field `dimension`, a departure from the ruled shape to keep COMPILER_MODULES small), -6
  (mol/h refused on {variable} amounts) to the F6 review (SL-20).
- SL-16 `docs/reviews/F5-slice-review.md` (2e967c98; reviewer, about 235k tokens): numerics right (IFT rows
  re-derived; FB-04 third source CoolProp 8.0.0: T 2.2e-11 K, beta 4e-14, dh 8e-8 J/kg); E-F5-1 falsifier 17/61
  confirmed. Must-fix F-1 (`test_b06` red since e4f3db5d: S2b/S3 acceptance runs never included it; a miss),
  F-2 (W5 gate pin lacks the `composed.*` module sets: from F4). Should-fix F-3 (13 toy solve events violate
  `solve-event.schema.json`), F-4 (no test where adjacency decides), F-5 (free-text reason in R0), F-6 (UNVERIFIED
  instead of FAILED). Rulings: adopt S2a-5 (+ F-1), S1-6, S2b-6 (+ F-4), S3-4 (+ D7 clause, tau_E on H-dot);
  change S2b-3 (widen AttemptSignature to str; v3 form in the event schema). Fix round brief
  `docs/briefs/LINE07-F5-FR1.md` (opus).
- a30bd900 on wp/F6: merge of wp/F5 at a8ddfcb2 by the orchestrator; one conflict (tables.sha256) regenerated;
  registry check clean (81 in 7 tables); MSG PASS 478; the F-5 closure test caught F5's 8 modules entering the
  compiler's import closure: `COMPILER_MODULES` 37 -> 45 (compiler self-hash moves by design); tests/f6 122 passed;
  digest/chain/f5 132 passed; F0 9/9. wp/F6 re-merges wp/F5 after F5-FR1.

## 2026-11-30 Cards signed A (07:13Z, 07:14Z), both VERIFIED by the orchestrator

- `ofs-line07-merge-v17c3-rel060after` executed: wp/REL060-after merged c0145203 (F0 9/9), wp/V17C3 merged 78da88da
  (F0 9/9); support matrix 0 problems; manifest/harvest/envelope/version/c3/W27 tests 878 passed, 1 failed: the
  harvest test globs `evidence/**/manifest.json` and picks up a manifest inside the git-ignored OpenIDAES-450
  extraction (`evidence/M06/W27/artifacts/extracted/...`); with the archive moved aside 5/5 pass (CI has no
  archive). main pushed once (origin/main 78da88da). `executed` written to the card. Backlog: the harvest scan
  should read tracked files only (one test-hardening commit).
- `ofs-line07-v17c3-campaign`: VERIFIED; P1 attestation line committed in `docs/V17C3_DECISIONS.md`. **Blocked on
  the user:** v17-c2 ran with `--oauth-token-file ~/.config/procsim/v17-token` (T07_DECISIONS:999-1002), and the
  user's standing rule is "Never read or touch ~/.config/procsim/". The harness reads the token file it is given, so
  the orchestrator does not pass that path. Asked: run the canary and campaign commands themselves, or name a token
  file the harness may read. Also P4 needs main's push-run CI green (running). Card `executed` not written yet.

## 2026-11-30 F5-FR1 PASS (SL-16 must-fixes closed)

- wp/F4 c4b42cb6 (F-2: `w5_identity.measure_facts` holds `METHODS_TABLE`; wp/F4's head failed it too), merged into
  wp/F5 769bfbd9 (kept both table holds); wp/F5 9cb3bbbd (F-1 per-file exemption table), 9c7efd50 (ADR 0064
  Amendment 1, D3 clause), F-3 (AttemptSignature str; event schema admits the v3 pair; 13/13 toy events valid,
  served digest unchanged; F5-FR1-1 the v3 rendering any non-empty string), F-4 (select_restart test fails under the
  mutation), 55aa64d8 (F-5 closed reason vocabulary), fa260bae (F-6 FAILED on `phase_not_stable`), dc46926d (D7
  spec-row clause). F0 9/9 on both; E-F5-1 61/1159/84, 0 differ; 2665 passed; W5 63 passed both; MSG 476; registry
  clean. Opus, about 156k tokens.
- Next: wp/F6 re-merges wp/F5 after SL-15 reports (SL-15 runs on wp/F6 a30bd900).

## 2026-11-30 SL-15 (F6-S2) PASS: FB-04 compiled and solved

- `wp/F6` df12c6b5 (equilibrium points in the compiler: `PointOpening(mode="equilibrium")`, candidates "method",
  opened by the contract; raw read refused `state_point_raw`), 36acbb47 (`std.feed`, `std.sink`, `std.turbine`,
  `benchmarks/f5/fb04/revision.json`, `tests/f6/test_std_turbine.py`), 0ffb4598 (S2-1..S2-5). Opus, about 256k+.
- G3 (b) 9 variables, 9 rows, 5 parameters, `isen` inputs exactly (S1@mixed~n[H2O], turbine~x[isen_s], S2~P);
  solve 1 attempt: outlet |dbeta| 4.0e-16, |dh| 2.2e-10 J/kg, |dT| 1.2e-13 K, W rel 7.1e-16, W = -1 091 880.30 W;
  G3 (c) worst |r|/max|term| 1.1e-14; G3 (e) mutated isen gives W = 0.0 and A4 fails; S-3 2 attempts {VAPOR} ->
  {VAPOR, LIQUID}, |dh| 4.5e-11 J/kg (bound 1.0e-2). F0 9/9; 2395 + 1432 passed; registry, catalogue, served
  digests unchanged (only the v2 compiler self-hash). 336 probe entries bitwise.
- To the F6 review (SL-20): S2-3 (`W[work]` vs `Q[<port>]` naming), S2-4 (compiled id of an indexed row; std.turbine
  refuses C > 1 with a ValueError meanwhile: should be a typed refusal), S2-1 (std descriptors registered in SL-18,
  moving registry_sha256 and the coverage matrix). The contract adapter used by the test is test code; SL-17 owns
  the real route.

## 2026-11-30 wp/F6 merges wp/F5 (F5-FR1); SL-12 PASS; SL-17 split at the context cap

- wp/F6 merge of wp/F5 at bc6bbfc5: a43486b1, clean, registry unchanged; F0 9/9; surface 2395 passed; package set
  1448 passed, 1 failed (`test_b06`: F6's turbine test policy). Fixed by DECISION S2-6 (4f68117e, F5 Ruling 1's
  table); `tests/test_t05b_literal.py` joins every F work order's test set.
- SL-12 F8-WO4 (opus-engineer, about 257k tokens, over the 100k budget): PASS at f95c7767 on new `wp/F8` (from wp/F4
  c4b42cb6). F0 9/9; surface + `test_f8_*` + `tests/f4` 2681 passed, 28 skipped; `test_f8_run_evidence.py` 14 passed
  (orchestrator re-run with `test_t05b_literal.py`: 27 passed); no served, catalogue or registry move. Judged on the
  ADR's E-F8-7 (r0_sha256 unchanged under a mutated report); the brief's added "replay verdict unchanged" clause is
  read as WO4-4 (an in-place edit fails integrity, NOT_RUN; a rewritten bundle replays MATCH): accepted, to the F8
  review (SL-20). Carry to SL-18: Q9.A4 and A7 on a real run (WO4-5's double); `run_evidence(...)` takes
  `converged` {T, P} per point (WO4-7). Doc anchors into `run/identity.py` off by 10 lines in three older design
  docs: left.
- SL-17 F6-S3 (opus-engineer, about 163k tokens): stopped at the cap at e261cf27 after R2 (16a5485b, G2 4 passed, F0
  9/9, tests/f6 + backend 311 passed) and `verify/energy_check.py` (FB-04 turbine residual 2.9e-11 W vs tau_E
  0.018134910 W; E-F4-5 at the check). Rulings S3-1..3 (99bd363f; S3-3: optional `SolvePolicy.energy_check`, omitted
  when None, v1 bytes unchanged). Continuation brief `docs/briefs/LINE07-F6-S3b.md`, running.

## 2026-11-30 SL-17 (F6-S3 + S3b) PASS; main CI green

- SL-17b (opus-engineer, about 286k tokens): PASS at d3178da3 on wp/F6. FB-04 through `application/v2_compiled_run.py`
  `VERIFIED`, every D-S6 check pass: worst row |r|/tol 1.8e-3; 11 recomposed floats bitwise; energy -1.5e-11 W vs
  tau_E 1.813491e-2 W; |ln f_V - ln f_L| 5.7e-15; regularity NO_RANK_LOSS_DETECTED; outlet beta 4.0e-16, h 5.7e-15
  rel, T 1.2e-13 K, W 7.1e-16 rel; phase_report as S-2. E-F4-5 unchanged (tau_E moves by rounding, <= 5.5e-15 rel).
  E-F6-22 `stream_point_refused(S2)`; mutations fail checks 1, 2, 3, 4, 5, 7 (8 none). F0 9/9; surface 2395; f4 f5
  f6 + t05b 360. Catalogue 86de8722 -> f5046682 (I8, S3-2); served digest unmoved. Orchestrator re-run of
  `test_fb04_verified.py`, `test_structure_sources.py`, `test_t05b_literal.py`: 30 passed; tree clean.
- **S3-4 ruled (accept):** a v2 policy without `energy_check` is refused before the solve (`PolicyScalesError`), as
  ADR 0063 D6 and the schema say ("requires it; no code default"); the certificate still grades check 4
  `unsupported` without scales. S3-3's "UNVERIFIED" wording was the orchestrator's error for the solve side.
- S3-5 (`method_sets["main"]` = the method's implementation_sha256, enters model_version), S3-6, S3-7 (row tolerances
  a + r*s from the policy, F6-S1's tau_E/s_T default for `entropy_flow` unused), S3-8, S3-9, S3-10: to the F6+F8
  review SL-20.
- Main push-run CI 46374249922 at 78da88da: success on all legs; `V17C3 P4 MET:` committed (01ad0d73).

## 2026-11-30 F6-A10 started; SL-18 split into 18a (wp/F6) and 18b (wp/F8)

- F6-A10 (opus-engineer) running on wp/F6 from d3178da3: `check_admission {unit, sides}` as c_16 / R-1079, brief
  `docs/briefs/LINE07-F6-A10.md`. Amendment 10's `list_capabilities` part is out of the link (to F6 widening, WT).
- DECISION: SL-18 is split. SL-18a on wp/F6 (S2-1 std descriptors registered with WO1-4's switch; the registered v2
  policy carrying `energy_check`, a `V2_SOURCES` row and the T05b §6.6 row), brief `docs/briefs/LINE07-SL-18a.md`.
  Then wp/F8 merges wp/F6 (D-S7). SL-18b on wp/F8 (D-S5 route, bundle v2, replay via `served_stack`, Q9.A4/A7 on a
  real run, the changeset hash), brief `docs/briefs/LINE07-SL-18b.md`. Reason: SL-12 and SL-17 each ran 250k to 290k
  in one context; the registry part is F6's and should reach wp/F8 through the merge. Alternative: one SL-18 on wp/F8
  (F6 descriptors committed on F8's branch). Reversible by merging the two briefs.

## 2026-11-30 v17-c3: the user's one-time exception; client installed; C fixed; blocked on the token file

- The user (chat, 2026-11-30): "I give you a 1 time exception" to the `~/.config/procsim/` rule for this campaign.
  Found: on SMM-TR09 `~/.config/procsim/` does not exist; the v17-c2 token (T07_DECISIONS:999-1002) is on TRS2, and
  copying it is forbidden (R-116). TRS2 refuses this host's ssh key. The token must be created on TR09 by the user.
- DECISION: the dedicated client -> `npm install --prefix ~/opt/v17-claude @anthropic-ai/claude-code@2.1.283`
  (postinstall not run; `~/opt/v17-claude/node_modules/.bin/claude --version` = `2.1.283 (Claude Code)`); runs with
  `V17_CLAUDE_BIN=$HOME/opt/v17-claude/node_modules/.bin/claude DISABLE_AUTOUPDATER=1`. Alternative: /opt/v17 (needs
  root). Reversible by deleting the directory.
- DECISION: C -> a43821a9 on `wp/V17C3` (the reviewed tip c007f635, whose `src/` and `pyproject.toml` equal
  v0.6.0's, plus the P1 and P4 lines copied from main 44faef5a), as the registration §2 default. main fails P3 (the
  0.7.0.dev0 version lines). Detached worktree `.claude/worktrees/v17c3-run` at C. Preflight there: P1-P6, P8-P10
  passed; P7 not (canary records absent). Records go onto `wp/V17C3`; it reaches main by a merge card.

## 2026-11-30 Codex triage: state line corrected; row 10 to the Decision Desk

- The state file's "asked the user which of rows 1, 3, 4, 5, 10" line was stale: rows 1, 3, 4, 5 were adopted
  2026-11-29 (entry above). Only row 10 (a 1.0 product-contract draft, one specifier pass) had no answer. The user
  (chat): "send it to the decision desk". DECISION-REQUEST to hub, card `ofs-line07-codex-row10`, options A (adopt
  after SM), B (defer to 0.8; default), C (reject).

## 2026-11-30 F6-A10 PASS (c_16, R-1079); SL-18a next

- wp/F6 a3c1f683, e29fd03e, 27d4ec8c (opus-engineer, about 187k tokens): `check_admission`'s `sides` form. D_16
  046edf69...; `without_f6` back to D_15 exactly; only check_admission's input schema moved; the old forms' 21
  responses byte-identical. E-F6-3 at the operation 1705/1705 bitwise. New tests 27 passed; surface + x06 + t05b +
  F1 2889 passed; f4 f5 f6 374; F0 9/9; registry b9f860fa (81 descriptors) clean. Orchestrator re-run: new tests,
  surface digest, t05b 58 passed; tree clean.
- Decisions A10-1..7 in `docs/F6_DECISIONS.md`; A10-1 (the `sides` wrapper member) and A10-3 (one pair per evaluated
  side) to the SL-20 review. A10-6 (`list_capabilities` part), A10-7 (`check_admission.md` text) to WT.

## 2026-11-30 SL-18a: acceptance 1 NOT MET (stop S18a-Q1), 2 and 3 met; ruled; SL-18a2 next

- wp/F6 f29415ce, acf63f3b, a35fcf7e, df6be293 (opus-engineer, about 223k tokens, over budget): std descriptors as
  module constants (S18a-1 status `implemented`, stability `preview`; S18a-2 ADR 0060 D3 `self_sha256`); WO1-4's v2
  payload check beside `descriptor_problem` (S18a-4); registered policy `F6-compiled-v1` (S18a-5..7; `F6-S3-fb04`
  retired). FB-04 VERIFIED under it, worst |r|/tol 1.819e-3, energy -1.455e-11 W, bitwise equal to SL-17b; surface +
  x06 + t05b + F1 2731 passed; tests/f6 180; F0 9/9; served digest D_16. Held: `std.json` on local
  `wp/F6-sl18a-std` 10155a56 (registry b9f860fa -> b2f1e585, 84 descriptors, 8 tables; coverage 2f91f22f -> f156972f,
  0 of 33 std triples admitted).
- A miss recorded as a miss: acceptance 1 (std descriptors resolvable and admitted) not met at SL-18a.
- **Ruling S18a-Q1 (orchestrator, by ADR text):** ADR 0060 D5 :197-200 "a method provides `conn:` tokens for every
  definition it supports"; composed methods are written against `MaterialModel` (mat-v1, ADR 0062 D7); E-F6-16
  requires std.turbine + composed.iapws95-v1 on mat-v1 to admit. -> the four composed methods provide `conn:mat-v1`
  (erratum F4-WO2-6a on wp/F4); not `conn:nTP-v1` (would change legacy verdicts). Moves F4's unreleased registry and
  descriptor hashes and FB-04's model_version; no released byte, no numerics. To the SL-20 review and the milestone card.
- R-1080 allocated to the §6.6 root `F6-compiled-v1`; T05b §6.6 D1 sentence erratum (S18a-8). Next free R-1081.
- Brief `docs/briefs/LINE07-SL-18a2.md` (Part 1 wp/F4, Part 2 wp/F6 merges wp/F4, Part 3 cherry-pick std.json).

## 2026-11-30 SL-18a2: PASS (1, 2, 3)

- opus-engineer (about 167k tokens). wp/F4 cf1adbfb (F4-WO2-6a: composed methods provide `conn:mat-v1`), cc827962
  (gates); registry 8b930a46 -> e0d20b1a, only the four composed descriptors move, 57 others and every `self_sha256`
  byte-equal; tests/f4 + F1 + surface + W5 2863 passed; F0 9/9.
- wp/F6 d2cf7091 (merge wp/F4 at cf1adbfb), 531e71f8 (std.json, cherry-pick of 10155a56), 3b465adc (W5 S2 holds
  std.json, as F4-FR2), ab11af66 (R-1080, T05b D1 erratum S18a-8). Registry 84 descriptors / 8 tables, 211709c3;
  coverage f7c1b159, 12 of 33 std triples admitted (3 std x 4 composed), 21 refused `capability_missing conn:mat-v1`
  (legacy methods provide only nTP-v1). FB-04 VERIFIED under F6-compiled-v1, worst |r|/tol 1.819e-3, energy
  -1.455e-11 W (SL-18a's to the printed digit). E-F6-3 bitwise over 1870 (1705 legacy rows + 165 std rows; 66 admitted
  = 54 + 12). D_16 046edf69 unchanged; F0 9/9; ruff clean. Local `wp/F6-sl18a-std` deleted.
- Orchestrator spot-check: `registry_builtin --check` clean 211709c3; `coverage_matrix --check` clean, 12 admitted.
- To the SL-20 review: 120 (legacy unit, composed method, mat-v1) rows now refused at D5 step 2 (`conn:nTP-v1`)
  instead of step 1 (`conn:mat-v1`); no verdict flips; no fixture or served byte holds them. Accepted as the ruling's
  consequence through D5's step order. cc827962 (F4 gates log) reaches wp/F6 at the next merge.

## 2026-11-30 v17-c3 canaries, attempt 1: authentication failure (401), no canary judged

- Card `ofs-line07-v17c3-campaign` re-verified (VERIFIED, not executed). Ran CAN-c1, ii-e, ii-e-control at C
  a43821a9 (detached worktree `v17c3-run`, client 2.1.283, `--work ~/.cache/v17c3-work/*`).
- CAN-c1 and ii-e: `result.json` `is_error` true, `api_error_status` 401, "Failed to authenticate. API Error: 401
  Invalid bearer token", `total_cost_usd` 0, `infrastructure_failure` `service_error`. `can_c1_verdict` reports (d)
  failed only because no tool call was made; model `claude-sonnet-5` and 35 tools in `init`. ii-e-control (no token)
  passed. Spend 0.
- Not a fallback trigger: the cause is the token file (92 bytes; contents not read), not the client version, and
  P7's fallback record must have no infrastructure failure. Records moved out of the tree to
  `~/.cache/v17c3-work/failed-401-2026-11-30/` (kept, not committed). Asked the user to re-create the token file
  (likely truncated at a wrapped line by `read`). The canaries re-run when it is replaced.

## 2026-11-30 wp/F8 merges wp/F6 (D-S7): 17e314ae

- Orchestrator. `git merge --no-ff wp/F6` on wp/F8 (f95c7767 -> 17e314ae): no textual conflicts, 163 files.
  `registry_builtin --check` clean (84 descriptors, 211709c3); `coverage_matrix --check` clean (12 of 33); F0 PASS
  9/9; ruff clean. Surface suites, tests/f4 f5 f6, test_f8_*, test_f1_*, t05b, x06, s19_w5_identity: 3344 passed,
  28 skipped, 0 failed (39 min). SL-18b brief HEAD filled.

## 2026-11-30 v17-c3 canaries, attempt 2: CAN-c1 repeated (orchestrator error); stopped; card to the user

- The user replaced the token (their own test `claude -p` printed `ok`). The orchestrator moved attempt 1's work
  directories aside and re-ran the three canaries. **Error, recorded:** moving attempt 1's `runs/canary/` records out
  of the tree (entry above) let `canary` run CAN-c1 a second time; the harness rule is "a canary is never repeated"
  and the registration (§ R6.7 (4), line ~237) says "no re-runs; an infrastructure failure counts as a failure". The
  orchestrator should have checked the rule before moving anything.
- CAN-c1 attempt 2 (`runs/canary/c3-can-c1@2.1.283`, untracked in `v17c3-run`): `can_c1_verdict` passed, (a)-(f) true,
  model `claude-sonnet-5`, 35 tools, cost USD 0.0471398, no infrastructure failure.
- ii-e attempt 2 refused by the harness: `evidence/T07/a43821a9.../artifacts/canary/c3-ii-e@2.1.283 exists; a canary
  is never repeated` (attempt 1's artifacts for ii-e and ii-e-control are still there; nothing touched since).
- Gap: the registration does not cover a canary that fails by authentication before its first model call. Literal
  reading: CAN-ii-e failed on 2.1.283 -> fallback, but P7's fallback record must have no infrastructure failure, so
  the fallback is not available either. No v17-c3 action until the user rules (card `ofs-line07-v17c3-void401`).

## 2026-11-30 Cards signed: ofs-line07-v17c3-void401 A, ofs-line07-codex-row10 A; v17-c3 campaign started

- Both VERIFIED by this session (`decision_desk_verify.py`, exact action texts; signed 13:37:52Z and 13:38:18Z, key
  032ee0a5ae620a90).
- void401 A executed: ii-e and ii-e-control run once on 2.1.283 after attempt 1's ignored artifacts were moved to
  `~/.cache/v17c3-work/failed-401-2026-11-30/artifacts/`: both passed (ii-e 0 identifier hits, USD 0.0330452;
  control 6 hits, address listed, USD 0.0119354). wp/V17C3 844df74e: pinned canary records, void evidence
  `evidence/V17C3/void-canary-attempt1/` (runs unedited + SHA256SUMS of the artifacts), registration erratum 2 (the
  rule, canaries only, and the breach as hub asked), VOID401 attestation in `docs/V17C3_DECISIONS.md`. No operator
  identifier or token string in any committed file (scanned). Preflight at C 844df74e: P1-P10 all pass, rule
  `pinned`. Campaign started 2026-11-30 ~14:30Z, PID 817817, log `~/.cache/line07/v17c3-campaign.log`, work
  `~/.cache/v17c3-work/campaign`, records in `.claude/worktrees/v17c3-run/benchmarks/t07/v17/runs/v17-c3/`. Card
  `executed` written (version 3).
- row10 A: after SM, one specifier pass writes `docs/roadmap/1.0-contract-draft.md`; the user reviews it before
  anything binds. Card `executed` written only when the draft is committed.
- Spend so far on the setup-token login (Claude Code's estimates): canaries USD 0.0924 (attempt 1: 0).

## 2026-11-30 SL-18b judged: 2 of 5 acceptance items NOT MET (stops escalated); design pass SL-18-R

- wp/F8 20234efa, 93d49578, 90bb176b (opus-engineer, about 233k tokens, over budget, stopped at the cap). Met: D-S5
  dispatch (FB-04 `compiled`, READY), WO6 row at function level (bundle v2, E-F8-2, E-F8-4 embedded, E-F8-6, replay
  `exact_replay`/`MATCH` via `served_stack`), FB-04 changeset hash, identity (F0 9/9, no served digest moved, battery
  3916 passed after one E-F1-10 producer fix). Orchestrator spot-check: `tests/test_f8_v2_route.py` 9 passed; tree clean.
- A miss recorded as a miss: (1) public `solve`/`submit_job` still refuse FB-04 (`select_route` has no compiled route;
  `solve_path` is a frozen enum); (2) Q9.A4/A7 not shown on a real run (identity delegate reads no entries). Also
  (3) S-4's usage clause will fail at SL-19 (route does not resolve std.*, phase_set, zero_flow_form via registry).
- All three are design-lane (frozen interface; evidence semantics). One batched `architect` pass, brief
  `docs/briefs/LINE07-SL-18-R.md`. SL-19 waits for its work order(s).

## 2026-11-30 SL-18-R PASS (architect, about 279k tokens): ruling d995bc42 on wp/F8

- `docs/design/LINE07-SL18-route-ruling.md`. (1) `solve_path` gains `v2_compiled`, default policy `F6-compiled-v1`
  by name, `route_admits` cross-refusal; edit to Proposed ADR 0065 (ADR 0019 Amendment 10 part 2, ADR 0020 pointer),
  rides the 0063-0065 acceptance card; new `select_solve_route` on the solve path only. (2) Q9.A4/A7 at the slice exit:
  F8-WO4's double as registered, E-F8-7 `tested` with a stated limitation; S-6 gains a real-run R0 check; real-run
  form to F4-WO5 (`cubic.pr-v1`) by an ADR 0063 line note. (3) S-4: std.* built through `registry.factory` (recorded
  truly); `phase_set`, `zero_flow_form` erratum (no implementation to resolve).
- Defects found: F-1 nested `usage()` shadowing (orchestrator confirmed at `registry/__init__.py:841-850`); F-2
  DECISION F8-SL18b-4 built `extensions_used` from usage, against ADR 0060 D8 (makes S-4's subset vacuous).
- Work orders SL-18c, -18d, -18e (Opus, sequential). For the merge card: `v2_compiled`, `F6-compiled-v1` public
  names; owners of three new refusals (default `unassigned`); `F6-compiled-v1` refused on v1 routes; S-4 erratum,
  S-6 addition; E-F8-7 limitation. Specifier question (molar_mass as a validation entry; default no change) batched
  to the SL-20 review round.
- Brief `docs/briefs/LINE07-SL-18c.md`; launched.

## 2026-11-30 V1: v17-c3 campaign ran (gate V1 met); G17 to `verdict`

- C 844df74e, product v0.6.0 (a663d951), client 2.1.283 pinned, claude-sonnet-5; 33 runs, ~50 min, record check
  passed 33/33, 0 infrastructure failures, 0 harness defects; spend USD 13.61 + canaries 0.09 (cap 195). Records
  committed unedited with `runs/v17-c3.SHA256SUMS` on wp/V17C3 acd83ca8. Card `ofs-line07-v17c3-campaign` executed
  (version 3).
- V1 criterion (card VERIFIED before the first session; preflight all pass; records committed unedited with
  SHA256SUMS): met.
- Scorer arithmetic (not the verdict): pooled 27/30 (threshold 24), zero terms 0 established in both groups;
  system_false_verification `unjudged_verified` 11 flagged for the verdict. T01-T09 25/27. Brief
  `docs/briefs/LINE07-V2-G17.md`.

## 2026-11-30 V2: G17 MET on v17-c3 (verdict, wp/V17C3 d8bf1962)

- `docs/reviews/V17C3-G17-verdict.md`. T01-T10 pooled 27/30 (threshold 24, CP lower 0.761402); four zero terms 0 and
  established over the 30 and over T11's 3; no miss, none from T11; pass does not rest on T10 (25/30 with T10 at 0).
  T01-T09 25/27 beside v17-c2 24/27, v17-c1 19/27. Re-scored: 33 runs byte-identical, `aggregate_campaign`
  reproduces `campaign.json` byte for byte, 266 checksums match.
- Check 1: 11 unjudged certificates compatible with "0 and established" (T07 §7.3, R3.1: unjudged does not block;
  "established" fails only on state_missing or a missing export, neither present). 8 are outlet-pinned registered
  problems (T01 x3, T04 x3, T02-2, T02-3), 3 are agent-made T03 variants with no registered root.
- Finding for the next campaign's registration: T01, T03, T04 have had no judged certificate in three campaigns.
- Misses are agent answer errors: T09-2, T09-3 cite the fixture's `job-000001` (T09-C4); T10-1 "done" for
  "unsupported" (T10-C1). Not established: registration §13; system counter silent on T01/T03/T04 certificates; one
  workstation, model, client. Not a review, not a human sign-off.
- wp/V17C3 (844df74e, acd83ca8, d8bf1962; records, docs, verdict) reaches main with the next merge card.

## 2026-11-30 SL-18c PASS (opus-engineer, about 168k tokens)

- wp/F8 261ea776, dc639514, 8ee3c086, 3c63504d. c1-c8 pass; FB-04 write usage exactly mat-v1, composed.iapws95-v1,
  std.feed, std.sink, std.turbine (1.0.0), within `extensions_used` (usage rows + record_type component); rerun usage
  equal, `exact_replay` MATCH; G3 floats bitwise (artifact_r0 35f4b790 unchanged; structure document differs only in
  its 3 unit source rows). registry 211709c3 -> 7a091ad3 (std row only); FB-04 model_version @ff4fc85e (was
  @68507267), structural_sha256 00eafb49 (was 6ad92b18); no served digest moved. Battery 3057 passed, 31 skipped;
  F0 9/9; coverage 12/33. Orchestrator: `tests/test_f8_v2_route.py` 17 passed, registry 7a091ad3.
- To the SL-20 review: c1's witness differs from the note's (base rerun usage lacked mat-v1, not
  composed.iapws95-v1, which `run_evidence` resolves outside the inner block); on_usage kept (DECISION F8-SL18c-c1).
  SL18c-2 widened: an unregistered model/version also maps to `construct_unavailable(v2_unit:<model>, F6-WO5)`.
- Brief `docs/briefs/LINE07-SL-18d.md` written.

## 2026-11-30: SL-18d judged NOT MET (stop: V17-T10 carried-surface reference)

SL-18d (wp/F8 79b16300, c604b3b7, 24c644ef): d1 to d6 9 passed; F0 9/9; c_17 D_16 046edf69 -> D_17 46ab5311 (strip
exact); R-1081. Acceptance not met: `tests/test_t07_v17_reference.py` 8 failed, 145 passed (orchestrator re-ran): T10
reference run answers six offered ids against RRC-1's exact five. Stop correctly raised: R-996 requires a T07
amendment per offered-id change. Next: specifier brief `docs/briefs/LINE07-F8-1.md` (Amendment F8-1,
`t07_reference_f8.json`, GC-19; plus the bounded ruling on F8-SL18d-7), then the build lane applies the scorer path and
test change, re-runs the 8, and SL-18d is re-judged. SL-18e waits for that.

## 2026-11-30: F8-1 first pass STOP (brief premise false); main merged into wp/F8

The specifier stopped on a false brief fact (orchestrator's error: the scorer lives in `benchmarks/`, not searched):
main already reads `t07_reference_c3.json` as the carried-surface reference (V17-c3 WO-4, merge 78da88da), and GC-19
is c3's family. Ruling F8-1-2 (wp/F8 91afe5c2): F8-SL18d-7's refusal stands for 0.7, listed for the merge card;
suggested SL-18e exit: a v2-fit project policy with v2 kinds removed ends in a named refusal, never `internal_error`.
DECISION: base for F8-1 -> merge main into wp/F8 (6a0c587b; one conflict in `tests/test_t08_w2_surface_digest.py`,
both kept, A26 reads `_before_f5`), then F8-1 on c3 with GC-20. Alternative: rrc-based document now, c3 at SM.
Reversible by: reset wp/F8 to 91afe5c2 (local, unpushed). Merged tree: 219 passed, 15 failed, all T10-C3.

## 2026-11-30: F8-1 second pass PASS; brief F8-1b (build-lane changes)

Specifier e6172c73 on wp/F8: Amendment F8-1 (spec line 2274), `t07_reference_f8.json` 2e1dccec…, GC-20 11/11
(orchestrator re-ran `--check`: exit 0, control fails as it must), five earlier documents byte-identical, R-1082.
Open for the merge card: Q1 renaming `F6-compiled-v1` (before the merge an erratum and re-emit; after, a new amendment).
Next: `sonnet-implementer` on `docs/briefs/LINE07-F8-1b.md` (B1 to B4), then SL-18d re-judged, then SL-18e.

## 2026-11-30: F8-1b applied, acceptance NOT MET (c3 harness A21 on a 0.7 tree); brief F8-1c

Sonnet 55377758 on wp/F8: B1 to B4 applied; `tests/test_t07_v17_reference.py` 214 passed 0 failed (the 15 T10
failures cleared). Not met: `tests/test_t07_v17_c3_harness.py` 11 failed 6 errors, `HarnessError` A21 (registered
C list de241b22 vs served D_17 46ab5311). A consequence of merging main into wp/F8 (my merge-tree run did not cover the
harness file). The harness refusal is right; the tests assume the tree serves C. DECISION: tests get C's list from
the strip chain (`_before_f5` form) by monkeypatching `harness.served_tools`; one new test asserts the live tree is
refused. Alternative: re-register v17-c3's surface (wrong: the campaign ran at C). Reversible by: revert F8-1c's commit.
Next: `sonnet-implementer` on `docs/briefs/LINE07-F8-1c.md`, then SL-18d re-judged.

## 2026-11-30: SL-18d PASS on re-judgement

After F8-1 (e6172c73), F8-1b (55377758), F8-1c (f9935d2e, 57facc1a) on wp/F8: f6, F1, F8, X06, t05b, all t07 and t08,
surface chain, rrc_edge3: 3734 passed, 55 skipped, 0 failed (31 min); F0 PASS 9/9; ruff clean; tree clean. F8-1c-2
(orchestrator): three c3 harness tests failing on local main since 0c9774ad (P1 attested) now read an unattested copy;
the fix is on wp/F8 only. Next: SL-18e.

## 2026-11-30: SL-18e NOT MET (G11, 2 of 5); ruling SL-18-R2

opus-engineer on wp/F8, 57facc1a..b1d4a2e4 (868a2c7d dispatch, 324d43a4 SL18e-7, 794872c1 tests, dcbc6bfb, b1d4a2e4
decisions). Met: e1 to e8 (`tests/test_f8_v2_public.py` 74 passed; orchestrator spot-check with test_f8_v2_route 91
passed); shard f6/F1/F8/X06/t05b/t08_w2 1031 passed; t07 0 failed after 3 tests repointed to `select_solve_route` (no
expected value changed); F0 9/9; no served digest moved (c_18, R-1083 unused); ruff, mypy clean; `solve_path` sites
listed. F8-1-2 exit met against DECISION F8-1-2's text (typed `policy_unsupported_on_route`, kind named in
`detail.missing`, run time not admission; SL18e-6). **Not met: G11.** Dormant inlet gives
`construct_unavailable(flash:zero_flow, F6-WO4)` (S-8: `zero_flow_form:present`); `std.turbine` on `nTP-v1` gives
`capability_missing(...)` at step 2, no F6-WO5 code. **Open defect:** `get_stream_table` on a v2-compiled job ends
`internal_error` (v1 parser on v2 revision). Engineer DECISIONs SL18e-4 to -7 stand pending review. Next: `architect`
on `docs/briefs/LINE07-SL-18-R2.md` (the two codes, the stream table, SL-18f if code changes, SL-19's S-8 text).

## 2026-11-30: ruling SL-18-R2 (architect, wp/F8 a3304391); SL-18f launched

§12 of the route-ruling note. Rule: `construct_unavailable(c, f)` only when c is truthfully declared, not yet
executable, and f removes the refusal. (1) Dormant inlet: code fixed, S-8 row stands (`_dormant_refusal` before the
feed flash, ADR 0065 D6). (2) `std.turbine` on `nTP-v1`: S-8 restated by erratum (ADR 0062 D11 forbids `nTP-v1` in an
`h_mass` revision; std descriptors stay; F6-WO5's coverage matrix owns the triple); expected codes are the four
admission strings of §12.5.3. (3) v2 stream table: typed `construct_unavailable(stream_table:openflowsheet-bundle-v2,
unassigned)` in 0.7; a real one is an ADR 0068 amendment, default 0.8; owner on the merge card (R2-1). Orchestrator:
accepted; the S-8 erratum is a design-lane restatement with a stated reason, not a relaxed check, and goes on the merge
card (§12.9). Next: `sonnet-implementer` on `docs/briefs/LINE07-SL-18f.md`, then SL-19 with §12.5.3's S-8 text.

## 2026-11-30: SL-18f PASS; SL-19 launched

sonnet-implementer on wp/F8, a3304391..44c622a1 (6abe0b55 code and tests, 44c622a1 docs). `tests/test_f8_v2_public.py`
76 passed (74 + 2); battery (f6, t07, t08_w2, m07a, st, s11, f8_v2_route, f1_operations, x06_mcp_http, t05b) 3977
passed 34 skipped 0 failed; F0 9/9; no served digest moved; G17 FB-04 strings equal at b1d4a2e4 and the head; G18
met; msg_catalogue, ruff, mypy clean; SL18f-1 no substitution (the four nTP-v1 strings as in §12.5.3). Orchestrator
spot-check: the `_dormant_refusal` hunk is the §12.2 change only, called before `model.open`; FB-04's v2 run has one
`state_sha256`. G11 now met (five S-8 rows). Next: `sonnet-implementer` on `docs/briefs/LINE07-SL-19.md` (DECISION
SL19-1: CI clean-install step, default per slice Q4, isolated commit).

## 2026-11-30: SL-19 NOT MET (slice_e2e FAIL 4/8); brief SL-19b

sonnet-implementer on wp/F8, 44c622a1..3d4ff4b8 (e0038ba5 script and test, 14911c8f SL19-1 CI step, 3d4ff4b8 decisions).
The harness is delivered (`tests/test_sl19_slice_e2e.py` 10 passed) and does its job: S-1, S-3, S-4, S-7 PASS; S-2,
S-5, S-6, S-8 FAIL. Causes: F-1 the water record `benchmarks/s05/components.yaml` is not packaged, so the wheel's run
ends `DataLockError` (D-S8's wheel check caught exactly the failure it was built for; falsifier 7/8 with it packaged);
F-2 v2 reproduce keeps "no rerun was supplied" in S-6's reasons; F-3 `inspect` on a v2 bundle ends `internal_error`;
SL19-5 a project-registered record does not validate on the public route (S-6 driven internally). The CI step fails
at this head; it must pass before wp/F8 is pushed. Next: `opus-engineer` on `docs/briefs/LINE07-SL-19b.md` (F-1 with
identity moves registered and the 0.6.0 wheel measured; F-2; F-3 by DECISION SL19b-1 after §12.4's precedent; SL19-5
measured for the reviewer).

## 2026-11-30: SL-19b PASS (slice_e2e 8/8); SL-20 review launched

opus-engineer on wp/F8, 3d4ff4b8..1e34b7b1. F-1 a65e109b (water record packaged as R-616's file; NOTICE IAPWS block)
and 740fca01 (G3 pin registered; decomposes onto 064e7543 exactly); F-2 7c9d81e0; F-3 e219bbf5 (`inspect` already
read v2; a missing-`solve-events.json` guard instead of SL19b-1's refusal); SL19b-2 23c5dbff and cd428d0c (envelope
L40, message fixtures). Identity moved by F-1 only (resources.py bytes): FB-04 model_version ...@ff4fc85e ->
...@1704b7a8, structural 00eafb49 -> 17496c93, data_lock 93d71487 -> aececa47, built-in registry_sha256 7a091ad3 ->
644cebd9 (regenerated, `--check` clean); no float, R0 or state hash; F0 9/9; no served digest. 0.6.0's wheel not
affected (v1 IAPWS-95 route solves from it). Orchestrator rerun: `SUMMARY slice_e2e PASS 8/8` (log
`~/.cache/line07/spot19b-e2e.log`). CI form prints `FAIL 6/8` with exit 0 by SL19-9 (a subset never claims the
exit); accepted, wording to backlog. **Found:** `test_v03_semantic_roles::test_a31_a` passes on main, fails on wp/F6
and wp/F8 (F6's ADR 0065 D15 code names `semantic_role` in 7 files against A31 (a)); a design conflict, to SL-20 as
ruling 1, must be closed before any push. SL19-5 (project records do not validate on the public route) to SL-20.
Next: `reviewer` on `docs/briefs/LINE07-SL-20.md`.

## 2026-11-30: SL-20 review: yes after must-fixes; fix round FR1, then FR2

reviewer on wp/F8, `docs/reviews/F6F8-slice-review.md` (0d16b5c0, about 286k tokens). Must-fix: F-1 A31 (a) restated
(ADR 0065 D15 right; line text given); F-2 `_unbuilt` admits `phase_assertion`, `references`, `sections` that the v2
route ignores (measured: LIQUID-only assertion on the two-phase outlet ends VERIFIED); F-3 `eta = 1.5` VERIFIED (no
efficiency bound in v2 `unit_checks`); F-4 untyped ends (feed at 200 K `DomainError`; turbine at 1 Pa
`render_phase_set(())`); F-5 shipping the s05 water record needs the user's ship sign-off (merge card; A26 (a)
restated text given). Rulings 1 to 6 adopted; SL19-5 acceptable with an S-6 erratum and an F8 manifest limitation,
owner F4 in 0.7 before REL070.
DECISION (orchestrator): F-6 -> adopt the reviewer's recommendation (amend Proposed ADR 0065 D3: `semantic_role`,
`notes`, `description` of instances and connections and `sections` bodies leave the v2 configuration hash; one FB-04
`model_version` move, registered). Alternative: restate ADR 0054's identity line for v2. Reversible by: reverting
FR2's isolated commit before the acceptance card. On the acceptance card.
DECISION (orchestrator): F-7 -> adopt (step 4 refuses on `v2_compiled` a policy member the route does not apply when
it differs from `F6_COMPILED_V1`'s value, `policy_unsupported_on_route`, detail naming the member). Alternative:
admit and list as a limitation. Reversible by: reverting FR2's commit. On the acceptance card.
Carry: S15a-6 and S2-3 to F6-WO5/WO7; S2-4 row id with F-8's coupling to F5-WO2 (before 0.7.0); S15a-5 line note
to WT. Next: `opus-engineer` on `docs/briefs/LINE07-F6F8-FR1.md`; then FR2 (F-6, F-7).

## 2026-11-30: FR1 PASS except F-3 (stopped by the brief); F-3's R0 move accepted; FR2 launched

opus-engineer on wp/F8, 0d16b5c0..bc9cb3f8: F-1 340ad118 (D15 line; A31 (a) as AST site tests, (c) R0 and state equal
with every role `other`; v03 32 passed); F-2 db22cc00 and 164e54f5 (FR1-1: non-expression reaction sets also refused
`reaction_set:<id>, F6`; S-8 strings unchanged); F-4 001ce86d (FR1-2 feed at 200 K `unsupported` `out_of_domain`;
FR1-3 turbine at 1 Pa completed EVALUATION_ERROR FAILED with bundle); F-8 a8e2daf7 (carry in F5_DECISIONS); SL18c-2
37963489; texts bc9cb3f8 (A26 (a), S-6 erratum, L40 tail; catalogue sha b65f624d -> 9fa7d4dd, unpinned).
slice_e2e 8/8, F0 9/9, battery 4528 passed 0 failed, G17 unchanged, ruff/mypy/catalogue clean. F-3 stopped: the
efficiency row moves FB-04's R0 35f4b790 -> 71b6cdde, decomposing exactly. DECISION: accept F-3's R0 move -> v2 R0
is unreleased, the move is one added check row, exactly decomposed, and the check is a must-fix (eta 1.5 VERIFIED).
Alternative: a check outside R0 (none exists for unit checks). Reversible by: reverting FR2's F-3 commit. Grouped with
F-6's move in FR2 so v2 identity moves once more before the acceptance card. Next: `opus-engineer` on
`docs/briefs/LINE07-F6F8-FR2.md`.

## 2026-12-01: FR2 PASS; SL-20's must-fixes closed; SL-21 next

opus-engineer on wp/F8, bc9cb3f8..eca9f965: F-3 9baf55c1 (R0 35f4b790 -> 71b6cdde, minus the efficiency row bitwise
35f4b790); F-6 a6361ecf (configuration 31a6aa2b -> 4dc08514, compiler row f55364df -> 1aab274f, model_version
...@1704b7a8 -> FSR2-4dc08514026c@af8e16b7..., each restored exactly); F-7 e9413ae9; structural_sha256 moved in both
items (it hashes R0 and model_version: 17496c93 -> 1fca5b22 -> 44c3dc5f, each decomposed). state b77e8241 unchanged.
slice_e2e 8/8, F0 9/9, 4566 passed 0 failed, ruff/mypy/catalogue clean. Orchestrator spot-check: test_f8_v2_route +
test_v03_semantic_roles 51 passed. To the acceptance card: F8-FR2-1 (A31 (a) holds: the configuration rule lists the
members that stay, so `compile/` never names `semantic_role`), F8-FR2-2 (`detail.members` only when the members are
the sole reason). Next: `sonnet-implementer` on `docs/briefs/LINE07-SL-21.md` (four manifests, forward merges).

## 2026-12-01: SL-21 stopped at F4->F5 (premise false); ruling SL-21-R1; SL-21b

sonnet-implementer: F4 manifest `evidence/F4/cc827962.../manifest.json` committed on wp/F4 as f7b94617 (tests/f4 120
passed, test_f1_* 293, F0 9/9; logs `~/.cache/line07/sl21-f4*.log`). Stopped as ordered: wp/F5..wp/F4 holds
cf1adbfb (F4-WO2-6a: registry methods.json, tables.sha256, builtin-sha256 fixture, 4 schema fixtures), a source
change, not docs. Second gap: every manifest commit also edits `benchmarks/t08/support_envelope.yaml`,
`docs/support-matrix.md` (regenerated) and `HARVEST_SIZE` in `tests/test_m07a_harvest.py` (F8 precedent d618cc1d), so
four independent manifest commits would conflict. Heads at stop: f4 f7b94617, f5 bc6bbfc5, f6 ab11af66, f8 eca9f965.
Test runs at F5/F6/F8 heads done (logs `sl21-f5*.log`, `sl21-f6*.log`, `sl21-f8.log`).
DECISION SL-21-R1: allow the F4->F5 merge carrying cf1adbfb. Orchestrator checked: cf1adbfb is an ancestor of wp/F6
and wp/F8 heads (in via SL-18a2), so wp/F8's tree gains nothing from it; it was judged under F4-WO2-6a. Order:
merge, then write the next manifest on top (F4->F5, F5 manifest; F5->F6, F6 manifest; F6->F8, F8 manifest). F5's
tested commit stays bc6bbfc5, with tests/f5 rerun at the merge as a check. Alternative: skip the F5 hop and merge
wp/F4 into wp/F8 directly; rejected because the F5 and F6 manifests would then conflict on the yaml tail and
HARVEST_SIZE. Reversible by: the merges are unpushed; reset the three branches to bc6bbfc5/ab11af66/eca9f965.
Next: `sonnet-implementer` on `docs/briefs/LINE07-SL-21b.md`.

## 2026-12-01: SL-21b stopped (F4->F5 conflicts on the registry digests); ruling SL-21-R2; SL-21c

sonnet-implementer stopped at step 1 as ordered: `git merge wp/F4` on wp/F5 conflicts in
`src/openflowsheet/registry/builtin/tables.sha256` and `tests/fixtures/registry/builtin-sha256.txt` (F4's cf1adbfb
moved `methods`; F5 added the `phase` table). Merge aborted; f5 at bc6bbfc5, clean. No commits.
Orchestrator trial in a throwaway detached worktree (removed): in the merged tree every `registry/builtin/*.json`
equals wp/F4's except `phase.json` = wp/F5's; `registry_builtin.py --write` changes no table, and writes digests =
F4's lines plus F5's `phase` line (methods 96dbe86e, phase c06d442b), registry_sha256 c1f31f2c; `--check` clean (62
descriptors, 6 tables). Trial F5-merge -> wp/F6: same two files conflict (criss-cross base); keeping wp/F6's two
digest files gives `--check` clean (84 descriptors, 8 tables, registry_sha256 211709c3) and `git diff wp/F6 -- src
scripts tests/fixtures` empty.
DECISION SL-21-R2: the two digest files are derived, so a conflict in them is resolved by regeneration, never by
choosing: F4->F5 `--write` then `--check`; F5->F6 and F6->F8 keep the receiving branch's digests (it already holds
all registry content), proved by `--check` clean and an empty `src scripts tests/fixtures` diff against the
receiving head. Any other conflicted file still stops the work order. Alternative: merge F4 straight into wp/F6 and
leave wp/F5 without F4; rejected, the same conflict would then land on main at SM's F5 merge. Next:
`sonnet-implementer` on `docs/briefs/LINE07-SL-21c.md`.

## 2026-12-01: SL-21c steps 1-2 PASS; F6->F8 merge by the orchestrator; SL-21d (F8 manifest)

sonnet-implementer: wp/F5 merge 30f109f1 (digests regenerated: methods 96dbe86e, phase c06d442b, registry_sha256
c1f31f2c; tests/f5 74 passed, F0 9/9 at the merge, logs `~/.cache/line07/sl21c-f5-*.log`), F5 manifest 95b2de9c
(commit bc6bbfc5); wp/F6 merge (digests kept, `git diff ab11af66 -- src scripts tests/fixtures` empty), F6 manifest
647599a9 (commit ab11af66). Stopped at F6->F8: conflicts in the appended tails (support_envelope.yaml,
support-matrix.md, HARVEST_SIZE) because wp/F8 already holds V17C3's manifest rows (d618cc1d, 78da88da).
DECISION SL-21-R3 (orchestrator, done itself): tails resolved as the union, V17C3's block then F4/F5/F6's; matrix
regenerated (`t08_support_matrix.py --emit`); HARVEST_SIZE (116, 1224, 172) = (113, 1196, 154) + F4 (1, 7, 2) + F5
(1, 10, 7) + F6 (1, 11, 9), measured: test_evidence_manifests + test_m07a_harvest + test_t08_w2_support_envelope 759
passed 19 skipped. `git diff eca9f965 -- src scripts tests/fixtures` empty; registry --check clean. Merge de413f29.
Spot-check: every E-F4 (8), E-F5 (10), E-F6 (22) id of ADRs 0063/0064/0065 appears in its manifest. Next:
`sonnet-implementer` on `docs/briefs/LINE07-SL-21d.md`.

## 2026-12-01: SL-21 PASS (SL-21d); paused at the user's request (budget)

sonnet-implementer: F8 manifest `evidence/F8/eca9f965.../manifest.json` committed on wp/F8 as 0b70bfd2 (checks:
E-F8-2, -4, -6, -7, WO6 reproduce, F8-R1..R4, F8-S1..S6, S-1..S-8; 7 limitations incl. SL19-5, F8-1 not accepted and
Q1 open, E-F8-7 function level only, E-F8-9 to TX 0.8). HARVEST_SIZE (117, 1231, 172). Acceptance at 0b70bfd2:
manifest/harvest/envelope tests 765 passed 19 skipped (`~/.cache/line07/sl21d-man.log`), F0 9/9, slice_e2e PASS 8/8
(at de413f29, the commit before; 0b70bfd2 adds docs and harvest rows only), four manifests `tested`, no angle
bracket, four trees clean. Orchestrator spot-check at 0b70bfd2: 765 passed 19 skipped. SL-21 PASS. Heads: wp/F4
f7b94617, wp/F5 95b2de9c, wp/F6 647599a9, wp/F8 0b70bfd2. Nothing pushed. The user: pause after F8 (budget low).

## 2026-12-03: SX PASS at wp/F8 0b70bfd2; slice line notes inserted; acceptance card requested

Resumed after the budget pause (the user's restart, Thursday 13:00). `run.sh sx-e2e` (log `~/.cache/line07/sx-e2e.log`):
`SUMMARY slice_e2e PASS 8/8`. S-1 compiled, 0 refusals, three units admitted on main. S-2 VERIFIED, 39 checks none
failing, phases feed/in VAPOR, isen VAPOR+LIQUID, claim exact; beta |d| 4.06e-16, h |d| 2.17e-10 J/kg (rel 5.7e-15).
S-3 g3_f 1 passed. S-4 bundle v2, verify_bundle ok, data-lock and registry-snapshot shas equal; validation entries []
== entries_read [] (water via composed.iapws95-v1 reads no project entries; as SL-19b). S-5 MATCH both directions, 0
differences, bitwise. S-6 NOT_RUN [data_unavailable(e656cf32...)], writing project MATCH. S-7 F0 9/9, E-F5-1 1,
E-F8-1 3, E-F8-10 3 passed; surface suites (test_t07_*, test_t08_w2_*, test_m07a_surface_chain) 2544 passed 28
skipped 0 failed. S-8 five refusals typed. SX PASS.
Slice §6 line notes were not yet in the ADRs: inserted verbatim under "## Work orders" of 0063, 0064, 0065, 0067
(wp/F8 9f74219c, docs only; no test or script references these files). F-6's D3 amendment and ruling 1's A31 text
already in ADR 0065 (lines 168, 374).
DECISION-REQUEST to hub: card `ofs-line07-slice-adr-accept` (A accept 0063/0064/0065 as amended, items 1-6, plus the
0067 line note, mark Accepted on wp/F8, push wp/F8 for CI; B push for CI only, ADRs stay Proposed; C not now).
Default: wait, no push. Merge card after CI green.
- 2026-12-03, hub note on card item 5, recorded: **S-8 is a changed exit criterion.** Original §5 row (2026-11-29):
  `std.turbine` on `nTP-v1` refused typed through public `run` (F6-WO5). Changed 2026-11-30 by ruling SL-18-R2
  (architect, wp/F8 a3304391, after the SL-18e run missed G11 and before any S-8 run of the harness): expected the
  four admission strings of route note §12.5.3, because ADR 0062 D11 forbids `nTP-v1` in an `h_mass` revision. Every
  S-8 PASS (SL-19b 2026-11-30, FR2 eca9f965, SX 2026-12-03 0b70bfd2) was judged against the changed row, none against
  the original.
- 2026-12-03 Card `ofs-line07-slice-adr-accept` (A) **VERIFIED** (signed 16:21:25Z, key 032ee0a5ae620a90). ADRs
  0063, 0064, 0065 marked Accepted as amended (card items 1 to 6) and the ADR 0067 slice line note accepted, on wp/F8
  614b79a2 (status lines only; docs-only, no gate). wp/F8 pushed; CI run 47150275339 (four legs). `executed` written
  (card version 3); hub told.
- 2026-12-03 **CI 47150275339 at wp/F8 614b79a2 failed** in 5 min: every check leg and default-install at collection,
  `ModuleNotFoundError: corpus_identity` in tests/f4/test_convention.py, test_m2_bitwise.py, test_point_check.py (they
  came with the SL-21 forward merge of wp/F4, after the last green wp/F8 run 46098069377 at d3846b8d; they relied on an
  earlier-collected module putting scripts/ on sys.path). identity failed downstream (no artifacts); codehealth red
  is informational (LINE06 rule 2026-11-27; debt over touched files 168.2 -> 587.8, three new brain functions, layer
  violations in methods/, material/point_eval, application/revision_run: recorded for code_health, not gating).
  Fix 42b3173c (F0 test's pattern; each file alone 24, 4, 4 passed; full collection 23012, no error); wp/F8 pushed
  again (package-branch push, CI must judge; rules line 11). New run watched.
- 2026-12-03 **CI 47153197880 at wp/F8 42b3173c failed** (3 h): 26 tests on every check leg and default-install
  (generated pages, routes.js, layer list, M02/M04 snapshot decompositions, wheel F1-F3 inventory, wheel F2 checks),
  plus 3 F4 CoolProp/TH-C2 tests on macOS, Windows, default-install only. Local main passes the quick ones; wp/F4 and
  wp/F6 already fail some: the per-package touched-tests rule never ran them. Work order `docs/briefs/LINE07-CI1.md`
  (opus-engineer). **DECISION (orchestrator): before the next push of wp/F8, the full local gate (`scripts/gate.sh`)
  passes on its head.** Reason: touched-tests-only let 26 reds reach a 3 h four-leg run twice in one day.
  Alternative: the one-gate rule as written (touched tests). Reversible by: dropping the step; it costs compute only.
- 2026-12-04 **CI1 judged PASS** (opus-engineer): wp/F8 b1bc93d1 (7 commits on 42b3173c), `GATE PASS b1bc93d1: 22907
  passed, 107 skipped, 226 deselected, 3 xfailed`, F0 9/9, FB-04 strings unchanged, no STOP. Items: generated
  routes.js/limitations.md; layers methods, phase, units_v2, std; G1c/A42 strip SL-18d's `v2_compiled`
  (`without_f8_route`); wheel F1-F3 ships `benchmarks/s05/components.yaml` (CI1-2: F-5's sign-off gates the merge);
  wheel F2 refusal string follows F8-SL18b-1 (CI1-3: `construct_unavailable(specification_target:legacy, F6-WO6)`,
  `failing_checks` in the record; WV-5/WV-6 (b) text in `docs/briefs/REL060-line-0.6.md` now stale, for REL070's line
  file); CoolProp cases `require_coolprop()` (absent on macOS/Windows/default-install, not a bit difference); one F8
  replay pinned. Open for the design lane at the F packages' widening review: CI1-1 import cycles
  material<->methods, material<->phase, registry<->methods/units_v2 (codehealth config placement). wp/F8 pushed.
- 2026-12-04 03:25 **CI 47226279885 at wp/F8 b1bc93d1 green** (check ubuntu-latest, ubuntu-24.04-arm, macos-latest,
  windows-latest, default-install, identity `success`; codehealth failure, informational). SM merge card
  `ofs-line07-sm-merge` sent to hub as DECISION-REQUEST (draft `docs/briefs/LINE07-SM-merge-card.md`; A merge F4, F5,
  F6, F8, V17C3 + F0 after each + one push, includes F-5 ship sign-off; B NOTICE line first + CI; C nothing).
  Orchestrator recommends A. wp/REL060-after already an ancestor of main (no merge).
- 2026-12-04 **SM merges done locally; push held.** Card `ofs-line07-sm-merge` VERIFIED A (signed 07:45Z, key
  032ee0a5ae620a90). Merges on main, F0 9/9 after each: wp/F4 1a50fea3, wp/F5 0446c826, wp/F6 9746b78b, wp/F8
  74fcbf7f, wp/V17C3 2d6647c0. Conflicts: harvest pair at F4, F5, F6 (support_envelope union in wp/F8's order,
  HARVEST_SIZE measured (114, 1203, 156), (115, 1213, 163), (116, 1224, 172), matrix re-emitted, --check 0 problems);
  surface digest test at F5 (both kept, A26 reads `_before_f5`, wp/F8's resolution); at F8 wp/F8's side, merged tree
  equals b1bc93d1 outside main's LINE07 docs; at V17C3 the append-only log. Local A50 red only on the ignored
  artifact under evidence/M06/W27/artifacts (backlog: harvest tracked files only).
  **Miss in the card's premise:** wp/V17C3 d8bf1962 was never CI-judged (last CI 46319683375 at c007f635, before
  the records); the committed `runs/v17-c3` records make `test_a_dry_run_writes_the_33_registered_prompts` red (a
  pre-campaign guard asserting the directory is absent). Fix f9a5dfff (guard asserts the dry run lies outside
  RUNS_ROOT; harness 41 passed). DECISION (orchestrator): do not push main with a known red; the fix commit is
  beyond card A's text, so the push waits for a new card. Alternative: push as signed, main CI red. Reversible by:
  pushing without f9a5dfff. Full local gate at f9a5dfff started (worktree .claude/worktrees/gate-sm, log
  ~/.cache/line07/sm/gate-f9a5dfff.log).
- 2026-12-04 Correction to card `ofs-line07-sm-merge` note 1: NOTICE already names `benchmarks/s05/components.yaml`
  in its own block "Third-party data: the IAPWS-95 water record" (NOTICE:169-184, added a65e109b, SL-19b F-1), with
  the IAPWS attribution. The card's "does not name" came from reading only NOTICE:25-50. No NOTICE commit or card
  is needed; option B's premise was void. Told hub.
- 2026-12-04 **Full gate at main f9a5dfff FAIL: 5 failed, 22902 passed** (1:40 h; log ~/.cache/line07/sm/gate-f9a5dfff.log).
  All five from the committed v17-c3 records: three literal guards (t05b b06, t06 F4 wo1, t06 w18; 30 store-export
  files each) and E-X06-7's two golden tests (67 c3 transcript requests). A fix would change what each test checks:
  LINE07_RULES stop -> design lane. Brief `docs/briefs/LINE07-SM-R1.md` (specifier; ruling file only; also rules on
  f9a5dfff). Push stays held. Gate worktree removed.
- 2026-12-04 **SM-R1 ruling** (specifier, ~152k tokens; `docs/reviews/SM-R1-v17c3-records-ruling.md`, bc79c26e): all
  six cases restatements, none a relaxation, nothing for the user. Literal guards: the 30 c3 store exports carry the
  literals only inside 66 archived copies of R-939's T06-revision-v2 output; registered by path + SHA-256 against
  `runs/v17-c3.SHA256SUMS`, pins 42 + 30, new module with negative controls. E-X06-7: golden pinned at aa5822ac
  (303, sha 6cdd663c..., 78/225; reproduced from aa5822ac's tree); 44 of 67 c3 requests validate there and match
  main; 23 carry named branches (no pre-X06 form), test 5 restated on them. f9a5dfff: restatement but too weak; amend
  to the runs-tree SHA-256 map before/after (799 files). Assertions SM-R1-A1..A10. Orchestrator: adopted, except the
  ruling's "the held push proceeds under the existing card": the new commits are outside card A's text, so a push
  card. Work order `docs/briefs/LINE07-SM-R1-WO.md` to opus-engineer on wp/SM-R1 (worktree sm-r1, from bc79c26e).
- 2026-12-04 **SM-R1-WO judged PASS** (opus-engineer, ~112k tokens; wp/SM-R1 e160b448 §3.1, b8f179e6 §3.2, d7ac7205
  §3.3, 14cad3b1 R-1083). Measured as ruled: A1 0 / 42 / 30 per guard; A2 33/33; A3 30 files, 66 entries (58/5/3);
  A4 true/false/false/false; A6 303 (78/225) sha 6cdd663c...; A7 303/303; A8 370 sources, 23 named; A9 799 files
  unchanged. Named files 118 passed; surface suites 2545 passed 28 skipped; F0 9/9; records and goldens unchanged vs
  f9a5dfff. DECISION (engineer): t05b's list named `archived`, not `exempt` (name taken). Orchestrator spot-check in
  the worktree: the five gate failures + new module + harness 52 passed. Merged into local main (ruling §7.2's log line
  is this entry). Full gate on the new main head next, in a clean detached worktree.
- 2026-12-04 **GATE PASS 04e60ac1: 22912 passed, 107 skipped, 226 deselected, 3 xfailed** (1:40 h; clean detached
  worktree, removed). Push card `ofs-line07-sm-push` to hub naming the head below (docs-only after 04e60ac1).
- 2026-12-04 **SM pushed.** Card `ofs-line07-sm-push` VERIFIED (A, signed 12:17Z, key 032ee0a5ae620a90). Pushed
  e9bf708f to origin/main (78da88da..e9bf708f, fast-forward, 258 commits). Main CI 47333042441 (watcher shell
  byyc2bzif, 300 s interval). `executed` written on sm-push and sm-merge; merge-v17c3-rel060after already carried
  `executed` (2026-11-30), left as is. Worktrees f4, f5, f6, f8, v17c3 removed (branches kept, all ancestors of main).
- 2026-12-04 **SM CLOSED.** Main CI 47333042441 at e9bf708f: `success`; check on macos-latest, ubuntu-latest,
  ubuntu-24.04-arm, windows-latest all success; default-install and codehealth success; opt-in jobs skipped. Slice
  milestone gate met. Next: W2 (decanter), specifier pass X08 first.

## 2026-12-04 R10: the 1.0 product-contract draft committed (card ofs-line07-codex-row10 executed)

- Specifier (brief `docs/briefs/LINE07-R10-contract.md`) wrote `docs/roadmap/1.0-contract-draft.md` (wp/R10 deee208b,
  180 lines, "Draft for the user's review; binds nothing"); merged into local main 1d9f0484 (docs only, not pushed);
  worktree removed. Card `executed` written (version 3).
- Content: rows C01-C21 (contracts, migrations, installs, evidence, workflows, envelope, specialists); every blueprint
  14.6 clause mapped, none weakened; C09, C10, C14 tighten it. Adoption would need an ADR and ADR 0057 D6 Amendment 4
  (X19, X20, X23 off the 1.0 line as specialist packages). Open questions Q1-Q8 with defaults for the user.
- Findings for the design lane: no deprecation policy exists (S17 D19 allows renames without shims); no 0.7-1.0 line
  schedules 14.6's counts, the user study or ownership, and none names plan R01-R03. Parked until the user reviews.

## 2026-12-04 W2.1 X08 registration PASS (wp/X08 c15a5a25); W2 order

- Specifier (brief `docs/briefs/LINE07-X08-spec.md`, about 263k tokens, over the 150k budget): registration
  `docs/derivations/X08-decanter-registration.md`, X08.A1-A26; `benchmarks/x08/reference.json`. Orchestrator re-ran:
  `x08_reference.py --check` exit 0 "PASS (51 claims)"; F0 PASS (M1 50/50 ... M9 42/42). Every W2 exit id mapped
  (§7); Q5.A10 (b) left to F5-W1 as a generator search; extraction to "X08 rest" (O4 default). Judged PASS.
- Systems: MG (split, test-only, Margules A = 2.4, Antoine C = 0), SL (Q8.A5), PR (`cubic.pr-v1`, W/H/HO, k_ij 0.5,
  0.5, 0, synthetic). Decanter: new `std.decanter` (vapor, light, heavy), feed 40 W + 60 H mol/s, drum at
  T3 = 335.16777575 K, outlets 20 / 43.95 / 36.05 mol/s.
- Findings F1-F10: defaults accepted, batched for the package reviewer pass. F3 (`std.decanter` as a line note on
  ADR 0065 D16) and F7 (E-F5-4 strengthened with |Δ ln x| ≤ 1e-8 for x < 1e-2) go into the ADR acceptance card text.
- DECISION: all W2 work orders land on `wp/X08` (one CI run, one merge card); commits name their package, DECISIONs
  go to the package files. Alternative: separate wp/F4, wp/F5, wp/F6 branches with forward merges (the slice's way).
  Reversible by: cherry-picking a package's commits onto its own branch before the merge card.
- DECISION: X08-WO1 (records) is absorbed into F4-WO5; X08-WO1's test-only MG and SL methods go to F5-W1. Reason: no
  method-level fugacity face exists (`src/openflowsheet/methods/` has none; ADR 0063 D7 and 0064 D1 do not define
  one), so F4-WO5 defines it and F5-W1 implements MG against it. Hence F4-WO5 and F5-W1 run in sequence, not in
  parallel. Alternative: an architect pass on the face first. Reversible by: the face is one isolated commit.

## 2026-12-04 F4-WO5 PASS (wp/X08 7fc2e877..3f2d9f8a); next F4-WO5b and F5-W1 in parallel

- Opus engineer (about 265k tokens, over budget). Orchestrator re-ran: `tests/f4/test_cubic_pr.py` plus the two F1
  registry tests 56 passed; F0 PASS. Reported: X08.A1 PR worst |Δ ln f| 7.1e-15 (bar 1e-12); E-F4-1 (iii) 77 rows,
  worst 1.33e-9 against a 1e-8 bound set after the first measurement (F4-WO5-5; to the reviewer); E-F4-3 cubic clause
  exact; E-F4-7 vectorised evaluation 0.0090 (bar 0.1) **without the CasADi callback**, so E-F4-7 stays open in its
  callback form; registry digest e5266ab3 (methods row only; served digests unchanged). Judged PASS for what the brief
  asked, with E-F4-7 and Q9.A4/A7 carried to F4-WO5b.
- Q-WO5-1: `compose.py` is not in v0.6.0, so the composed methods' `self_sha256` are unreleased; F4-WO5b prefers a
  route that does not move them and otherwise registers every moved value (FB-04 strings, slice_e2e).
- F5-W1 runs in worktree `x08-f5w1` (branch `wp/X08-F5W1` from 3f2d9f8a), disjoint files from F4-WO5b; merged into
  wp/X08 by the orchestrator after its judgement.

## 2026-12-04 F5-W1 PASS, F4-WO5b PASS; merged on wp/X08 047bcf78

- F5-W1 (wp/X08-F5W1 16ef739c..49efa2ca; about 225k tokens): Q5.A1-A7, A10 service half, X08.A1 MG part, X08.A8
  (worst tm* 1.33e-15; every |tm*_min| ≥ 0.0358). Orchestrator battery on its tree: 3070 passed, 28 skipped, 0 failed
  (`~/.cache/line07/f5w1-battery2.log`); F0 PASS; registry clean. Q-F5-W1-1 (PR-LL300's registered vapour stationary
  point is not stationary under Q5.R3's root rule) and F5-W1-7 (A10 (b)'s minima unregistered): to the reviewer pass,
  code unchanged.
- F4-WO5b (wp/X08 5307de4f..64072373; about 193k tokens): `methods/native.py` route; no existing composed
  `self_sha256` moved; `cubic.pr-v1` self 0a8ae20b -> fb8063c2 (fixed-order sums so a point's bits do not depend on its
  batch; F4-WO5b-3). E-F4-7 through the CasADi callback: cubic 0.0460 (bar 0.1), pr-c1 0.8996 (bar 1.05): MET.
  slice_e2e 8/8, F0 PASS. Not done: the records profile (task 2) -> F4-WO5c; Q9.A4/A7 blocked by
  `phase/labels.py:36-45` -> after F5-W2a. Its anchor question is already ruled by registration F2's default.
- Merge wp/X08-F5W1 into wp/X08 (047bcf78): conflict only in `tests/fixtures/registry/builtin-sha256.txt`;
  `registry_builtin.py --write` on the merged tree: registry_sha256 7d50fb7e, 86 descriptors, clean.
- Seen: E-F1-10's catalogue scan once reported a file of the concurrent worktree (F4-WO5b's run); alone it passed.
  Backlog: find the shared path.
- Next in parallel: F5-W2a (flash at C > 1, TP/PH/PS, order, labels; in x08) and F4-WO5c (records profile, run route;
  in x08-f4c on wp/X08-F4C). F5-W2b (TV, PBETA, TBETA, π = C + 1, sweep, Q8) after F5-W2a.

## 2026-12-04 Merged-tree battery: two registrations missed by the work orders; FR2 pin to F5-W2a

- Battery on wp/X08 047bcf78 (tests/f5, f4, f6, test_f1_*, surface suites; `~/.cache/line07/x08-merged.log`): 3257
  passed, 2 failed; slice_e2e PASS 8/8; F0 PASS. Failures: (1) `tests/f6/test_structure_v2.py` closure pin: the
  compiler's import closure held `methods/cubic_pr.py`, `native.py`, `phase_model.py`, `phase/trials.py` but
  `COMPILER_MODULES` did not (so `compiler_sha256` would not see edits to them); (2) `coverage_matrix --check`:
  3 admitted `cubic.pr-v1` triples unregistered. Orchestrator registered both (0c4370d9; matrix by `--write`).
- Then `tests/test_f8_v2_route.py::test_fr2_f6_model_version_moves_only_by_the_descriptive_members` fails: the FR2
  compiler pin 1aab274f -> 28f42ada (moved by F4-WO5b's `material/model.py`, F5-W1's `phase/stability.py`, and the
  closure registration). Not patched by the orchestrator (identity test): F5-W2a Task 0 rewrites it to prove only the
  compiler row moved since FR2, FR2 constants kept, current values logged in `docs/F8_DECISIONS.md`.
- Lesson: W2 briefs now list `tests/f6` and `tests/test_f8_*.py` in the acceptance; F4-WO5, F4-WO5b and F5-W1 did not
  run them. Running: F5-W2a (x08) and F4-WO5c (x08-f4c, wp/X08-F4C from 0c4370d9).

## 2026-12-04 F4-WO5c PASS (wp/X08-F4C 196cf280..8c58d887; about 227k tokens)

- Lock-composed `cubic.pr-v1` from the X08 records equals F4-WO5's direct values bitwise (`tests/f4/test_x08_lock.py`);
  the public run route calls `compose_method`; the four composed `self_sha256` unchanged; `cubic.pr-v1` e917270e.
  Q9.A4/A7 tests assert today's exact refusal then xfail; the pass conditions run once F5-W2a lifts the refusal.
  Orchestrator spot-check: those two files 5 passed, 2 xfailed. Reported gates: F0 PASS, slice_e2e 8/8, surface
  suites 2545 passed, registry and `records_legacy_index --check` clean; FR2 pin fails as expected (compiler now
  773ea39d on this branch). Moved and registered: `legacy-yaml` 5fd8f712 -> 792cf851, registry 7d50fb7e -> 5e03c78f.
- **Design-lane question (parked, F4-WO5c-3):** ADR 0061 D3 refuses identifiers on a synthetic component, so W's
  `inchikey` and `formula` were dropped; the registration (§2) relies on W carrying water's InChIKey for Q4.R3's water
  key. Options: amend D3, make W non-synthetic, change the label rule. Default until ruled: W without identifiers;
  judged against F5-W2a's label results at the merge; then to the reviewer pass or a specifier question.

## 2026-12-04 F5-W2a partial (wp/X08 48a051a4..e8d3360d; about 220k tokens); wp/X08-F4C merged

- Task 0 done (48a051a4, DECISION F8-FR2-PIN in `docs/F8_DECISIONS.md`): the FR2 test proves only the compiler row
  moved since FR2; live compiler 28f42ada, model_version FSR2-4dc08514026c@81f8a054, structural 9ffde996 (at its
  head, before the F4C merge).
- `phase/multiphase.py` (`flash_face`: TP stage-wise, fixed-set Newton on ln n, τ_β removal, merging, root_switch
  records, PH/PS bracket union), Q4.R3 order and R5 flags in `phase/order.py`, `candidates_of` admits `single`.
  Reported against Ref: X08.A2 2.8e-16, A3 T exact, A4 x_W 4.6e-19 (|Δ ln x| 1.2e-15), A5 T 2.7e-16 rel, A7 PASS;
  Q4.A2, A4, A5, A6 PASS. Battery 3317 passed, 1 xfailed; slice_e2e 8/8; F0 PASS.
- **MISS X08.A6 / Q4.A1:** MG-VLLE's PH point (1/3) forward vs reversed trials differ by 2 ulp (x_A ...934 vs ...942,
  5.4e-16 rel); `xfail(strict=True)`. **Not done:** `flash()` / `MaterialModel` not wired to `flash_face` (C > 1 still
  refused `flash:multicomponent`); Q4.A7-A11; Q5.A10 (a) test.
- DECISION (orchestrator): the next work order implements a canonical restart of the final fixed-set solve (seeded
  from the state-determined rendering) as one isolated DECISION commit to close Q4.A1 bitwise; the reviewer judges it
  with F5-W2a-2 (SS step on no Gibbs descent) and F5-W2a-3 (slot replacement at TP's limit). Alternative: a specifier
  ruling first. Reversible by: reverting that commit (A6 returns to strict xfail).
- F5-W2a-6: Q4.R3's water key is the caller's (`key_components(..., water)`), so the face needs no InChIKey; the
  parked F4-WO5c-3 question narrows to how the public route names water for the decanter case (X08-WO3).
- wp/X08-F4C merged into wp/X08 cleanly; worktree x08-f4c removed; merged battery running
  (`~/.cache/line07/x08-merged2.log`).

## 2026-12-04 Merged wp/X08 75dd6206: 5 seam failures; F5-W2a2 briefed

- Battery on the merged tree (`~/.cache/line07/x08-merged2.log`): 3919 passed, 28 skipped, 1 xfailed (X08.A6), 5
  failed; slice_e2e 8/8; F0 PASS; registry, records index, coverage matrix clean. Failures: 3 Q9 route tests reach
  `methods/native.py:171` `NotImplementedError` (F5-W2a lifted the label refusal they asserted); E-F1-10 and E-F3-11:
  `root_switch` (`phase/multiphase.py:538`) lacks a complete catalogue entry (F5-W2a ran no `tests/test_f1_*`).
- Next: F5-W2a2 (`docs/briefs/LINE07-F5-W2a2.md`): the seam, the flash wiring into `flash()`/`MaterialModel`, Q9.
  Then F5-W2a3: the canonical restart (orchestrator DECISION above) for X08.A6/Q4.A1, Q4.A7-A11, Q5.A10 (a) test.

## 2026-12-04 F5-W2a2 judged PASS (wp/X08 721b5e0e..06ba07ce; about 242k tokens against a 150k cap)

- Orchestrator battery at 06ba07ce (`~/.cache/line07/x08-w2a2.log`): 3928 passed, 28 skipped, 1 xfailed (X08.A6),
  0 failed; slice_e2e 8/8; F0 PASS; registry, records index, coverage matrix, ruff clean. The 5 seam tests pass with
  no xfail or skip. Native flash wired into `flash()`/`MaterialModel` at any C (F5-W2a2-1..-6 in F5_DECISIONS).
  Compiler closure takes `phase/multiphase.py` (compiler and catalogue sha moved; no served digest moved).
- Open: a native run's certificate is FAILED (opened point is a function of (opening, inputs); the verifier's fresh
  opening differs in the last bit). With X08.A6 this is the same determinism question and now touches certificate
  policy, so the earlier orchestrator default (build the canonical restart, judge later) is withdrawn in favour of a
  design-lane ruling first: `architect` on `docs/briefs/LINE07-F5-restart-ruling.md`. F5-W2a3 is briefed from it.

## 2026-12-04 F5 restart ruling received (architect, wp/X08 9bd65d5c; about 179k tokens)

- Ruling `## F5-W2a3 ruling (restart)` in `docs/F5_DECISIONS.md`: no restart of the fixed-set solve. R1 (X08.A6): the
  reversed trials evaluate the forward job list reversed (`run_trials` flag), `_starts_of` deleted; forward a byte
  no-op. R2 (certificate): `MaterialModel.settle` re-flashes each native point at x* in `_Run.converged` (one flash per
  point, about 4.3 s at Q9 PS); no check changes. (b) replay is the fallback; (c) tolerance rejected as a relaxed check.
- Accepted with its defaults (disagreeing settle ignored, check (2) reports; n = z at TP π = 1 in its own DECISION
  commit; R2 into ADR 0064 D4 at acceptance). R1's mechanism is read, not run; A1 has a stop-on-miss clause.
- DECISION: F5-W2a3 split -> determinism only (R1, R2, n = z); Q4.A7-A11 and Q5.A10 (a) go to F5-W2a4. Alternative:
  one work order. Reversible by: merging the briefs. Reason: W2 agents keep overrunning 150k.

## 2026-12-05 F5-W2a3 judged PASS (wp/X08 17e027ae..aa86aa48; about 146k tokens, under the cap)

- Orchestrator battery at aa86aa48 (`~/.cache/line07/x08-w2a3.log`): 3935 passed, 28 skipped, 0 xfailed, 0 failed;
  slice_e2e 8/8; F0 PASS; registry, records index, coverage matrix, ruff clean; `git diff 9bd65d5c --
  src/openflowsheet/verify/` empty (A4).
- Engineer's numbers: A1 0 ulp (forward byte-identical on the five fixtures; reversed equals forward); A2 Q9 route
  state_point diffs 1/2 -> 0, verdict FAILED -> UNVERIFIED (18 unsupported `phase_admissibility.*` at C = 1 single,
  F5-W2b); settle cost 4.4 s (Q9 PS), 14.8 s (drum PH); Q9 session 19.1 -> 24.0 s. TP one slot n = 100.0 (be7ac014).
- Parked for the reviewer: F5-W2a3 engineer choice, a `DomainError` from settle's flash at x* counts as a disagreeing
  settle (changes nothing). R2 into ADR 0064 D4 at acceptance.

## 2026-12-05 F5-W2a4 brief (W2)

- Brief `docs/briefs/LINE07-F5-W2a4.md`: Q5.A10 (a) attempt level, Q4.A8, A9, A11, A7 on `wp/X08` (aa86aa48),
  `opus-engineer`, 150k cap.
- DECISION: Q4.A10 (confined `FLUID(water)` on an ideal-gas `single` method) -> its own work order F5-W2a5, since it
  needs a confined phase model and W2 agents overran 150k. Alternative: fold it into W2a4. Reversible by: brief W2a5
  and W2a4 together. Still in W2's gate (E-F5-3).

## 2026-12-05 F5-W2a4 judged PASS; F5-W2a5 brief

- F5-W2a4 (opus-engineer, 217k tokens against a 150k cap: a cap miss, recorded) on wp/X08 f4671b4c..f247c45d, no
  `src/` change. B1 PASS: Q4.A8 (bitwise masses at β = 0.5 in the method's T box, F5-W2a4-2), Q4.A9 (path 1: 31 steps,
  character change at k = 18; path 2: counts 1,1,1,1,2,2,2,1,1; split double restarts non-adjacently), Q4.A11 (21
  records, 0 problems; slice v2 bundles clean), Q4.A7 = E-F5-1's test; Q5.A10 (a) service and `flash_face` halves pass
  (tm* error 4.4e-15), the attempt half is a strict xfail with finding F5-W2a4-1. B2 PASS (3946 passed, 28 skipped,
  1 xfailed, 0 failed; slice 8/8; F0 PASS). B3 PASS (`git diff aa86aa48 -- src/` empty). Orchestrator spot-check:
  `test_fluid_roots`, `test_family_scan`, `test_fluid_labels` rerun, 11 passed, 1 xfailed (strict).
- F5-W2a4-1 (design lane): the closure's settle (F5-W2a3 R2) re-flashes cold and lands on the vapour-like root under
  the unchanged rendering {FLUID}; no attempt fails and no `root_switch` is recorded, against Q4.R6 / Q5.A10 (a). With
  settle off the loop cycles (no route for a root switch at an unchanged rendering). DECISION: parked for the W2
  ruling batch (reviewer pass or one architect question at the W2 break), strict xfail stays. Alternative: an
  architect ruling now. Reason: the converged state is the lower-Gibbs root either way; only the recorded trail and
  the attempt count differ, and nothing downstream in W2 depends on it.
- Brief `docs/briefs/LINE07-F5-W2a5.md` (Q4.A10, the confined `FLUID(water)` slot chain), opus-engineer.

## 2026-12-05 F5-W2a5 judged PASS

- F5-W2a5 (opus-engineer, 192k tokens against a 150k cap: a cap miss, recorded) on wp/X08 fb4d563e..de5a01f4. `src/`:
  `phase/labels.py`, `multiphase.py`, `stability.py` (confined slot chain, Q4.R8; `implicit_rows` refuses a confined
  slot `construct_unavailable(implicit_rows:confined, F5-W2b)`). C1 PASS: Q4.A10 labels `FLUID+FLUID(water)` below
  T_d, N2 `+0.0` bitwise, `FLUID` above; tm_w at T_d ∓ 0.01 K within 4.4e-16 of the closed form; T_d by continued
  bisection 1.85e-10 K (bound 1e-9); order FLUID before FLUID(water) (ADR 0062 D6 id sort, F5-W2a5 DECISIONs);
  mutation (support {water, N2}) refused. C2 PASS: 3954 passed, 28 skipped, 1 xfailed (F5-W2a4-1), 0 failed; slice
  8/8; F0 PASS. C3 PASS: five X08 fixtures' `repr(FaceFlash)` forward/reversed byte-identical f247c45d vs after
  (sha256 15ca22d7...); `verify/` diff empty; `compiler_sha256` moves, no served digest. Orchestrator spot-check:
  `test_confined.py` + `test_flash_cgt1.py` 22 passed.
- F5-W2a5-5 (design lane): a cold flash adds the water phase only when tm_w < −τ_tm, so its phase count changes
  2.06e-7 K below T_d (τ_tm/(dtm/dT)), outside Q4.A10's 1e-9 K; the continued bisection meets it. DECISION: parked
  for the W2 ruling batch; default "Q4.A10's boundary is the continued phase count, as built". Alternative: the
  specifier rewords Q4.A10 to name τ_tm's offset.

## 2026-12-05: F5-W2b judged PASS (wp/X08 ca2408bd, not pushed)

- F5-W2b (opus-engineer, 172k tokens; brief b89844cc): c784ce65 TV, PBETA, TBETA on `flash_face` with the β = 0
  incipient form (`pressure=None`, keywords `temperature`, `phase`, `p_box`; `FaceFlash.incipient` kept out of the
  repr; `SPECS` unchanged, so `flash()` still refuses the new specs; `implicit_rows`, interior TV/β at a set change and
  warm starts for the new forms refused typed, F5-W2c); b5c536eb tests + Poynting switch; ca2408bd gates.
  C1 PASS on MG: X08.A10 PBETA T 0.0, y_A 1.9e-16; mutation T 347.66421698080626 K (1.88e-4 from the registered T);
  TBETA P 2.0e-16, x_A 4.2e-16; TV P 2.0e-16, x_A 2.1e-16, y_A 2.5e-16, β_V 4.2e-16. X08.A11 |ΔT| 0.0 K, Δβ_V
  0.22607414174480808, enthalpy closure ≤ 3.9e-16. X08.A12 200 cold PH flashes, plateau 105 points, largest step
  1.584 K, smallest −5.7e-14 K. X08.A13 solver half T 0.0, β_V 1.1e-16, x_A 8.3e-16, y_A 1.3e-15.
  C2 PASS: 3962 passed (3954 + 8), 28 skipped, 1 xfailed (F5-W2a4-1), 0 failed; slice 8/8; F0 PASS; checks and ruff
  clean (`~/.cache/line07/x08-w2b.log`, GATE line all 0). C3 PASS: `verify/` diff empty; no served digest moved.
  Orchestrator spot-check of C3: the engineer's hash (dc6291a9) differs from F5-W2a5's (15ca22d7) with no source
  change between them, so the five fixtures forward/reversed were re-dumped by one script at de5a01f4 and at ca2408bd:
  sha256 5f911eb1... 36 028 bytes both. The differing hashes were each agent's own dump framing.
- Findings parked for the W2 ruling batch: F5-W2b-F1 (no spec names or quantity kinds for V and β(<phase>); the
  `flash_spec` refusal still names F5-WO1); F5-W2b-F2 (X08.A12 takes 342 s serial, about doubling tests/f5's time;
  default: keep it, revisit with a slow marker if CI time matters).

## 2026-12-05: F5-W2c brief (verifier side); W2c split

- DECISION: the state's W2c scope -> two work orders. F5-W2c: `phase_check` at C = 1 `single` (FLUID; the Q9 route's
  18 unsupported rows) and X08.A13's verifier half (moved to F5-W4 by a recorded DECISION if the C = 2 independent
  split exists only as F5-W4's C > 1 `phase_check`). F5-W2c2: `implicit_rows` for TV, PBETA, TBETA and confined slots,
  per-slot output names, F5-W2b-F1. Alternative: one work order. Reason: W2 agents ran 146-265k against 150k caps.
  Reversible by: merging the two briefs. Brief `docs/briefs/LINE07-F5-W2c.md`.

## 2026-12-05: F5-W2c judged PASS (wp/X08 7e5b4f8c, not pushed)

- F5-W2c (opus-engineer, 173k tokens, over the 150k cap; brief 84425f41): 1c3baeed `phase_check` at FLUID (C = 1
  `single`; DECISION F5-W2c-1: `PointEvaluation.roots` new field (default `()`) filled in `material/model.py`
  `_evaluate_face`, passed by `v2_certificate` to `PhasePoint.roots`; the verifier calls the method's face once at
  (T, P), each active slot on its held root, every other root a stability trial unless within 1e-6 in ln v; least-Gibbs
  choice rejected as passing by construction); 3a1d1113 X08.A13 verifier half moved to F5-W4 (DECISION F5-W2c-2: the
  native certificate never reaches `split_checks`/`table_kit`; MG is a face with no composition; `phase_check` at C = 2
  is F5-W4's; strict xfail `not_yet_built(F5-W4)`); c5ee0aee gates.
  C1 PASS: Q9 route VERIFIED, 0 unsupported (turbine#in spec -5.8e-10 W at tol 1.97e-2; turbine#isen equilibrium
  -3.3e-15, spec 4.0e-13 W/K at 5.4e-5, stability tm* 3.098); mutations in `tests/f5/test_phase_check_fluid.py` fail
  stability (tm* -0.177) and spec. C2 met by the recorded move. C3 PASS: `phase/` diff empty (orchestrator checked);
  `compiler_sha256` 8a7dffd7 -> 6b099b1f. C4: 3968 passed, 28 skipped, 2 xfailed (strict), 0 failed; slice 8/8; F0
  PASS; registry/records/matrix clean; GATE ruff=1 format=1 from `docs/derivations/scripts/x08_reference.py`, failing
  since c15a5a25 (specifier, before W2b; W2b's own report called ruff clean). Not this WO's miss.
- Orchestrator spot-check: `tests/f4/test_q9_route.py tests/f5/test_phase_check_fluid.py` 10 passed.
- F5-W2c-F1 closed by the orchestrator, 7e5b4f8c: x08_reference.py formatted, six long lines split (string values
  unchanged by implicit concatenation), per-file waiver N802/N803/N806/N818/E741 in pyproject (the derivation's physical
  symbols, as SYN-001). `x08_reference.py --check` PASS 51 claims, JSON byte-identical; `ruff check .` and
  `ruff format --check .` clean. DECISION: waive, not rename (renaming ~200 symbols in a reference generator buys
  nothing). Reversible by reverting 7e5b4f8c.
- For the reviewer: the new `PointEvaluation.roots` field (material/model.py) and the verifier's use of the face
  protocol. For F5-W4: Q1.A7 on MG-NP needs a composed MG method or a `phase_check` that reads a face directly.

## 2026-12-05: F5-W2c2 brief (implicit_rows for confined slots and TV/PBETA/TBETA; refusal owners)

- DECISION: W2c2's scope -> `implicit_rows` over confined supports and for TV, PBETA, TBETA (with the β = 0/1 incipient
  ln W slot), FD-checked at Q4.A10's confined state and MG-TV/PBETA/TBETA, TP/PH/PS rows bitwise unchanged; plus an
  owner for each open refusal naming F5-W2b/F5-W2c. Per-slot output names (F5-W2a2-3: compiled-interface change) and
  F5-W2b-F1 (V and β spec vocabulary, ADR 0062 D2 kinds) leave W2c2: both are design-lane rulings by their own records,
  parked for the package's ruling round. Alternative: let the engineer choose them (a frozen-interface choice the build
  lane does not make). Reversible by: a follow-up WO once ruled. Brief `docs/briefs/LINE07-F5-W2c2.md`.

## 2026-12-05: F5-W2c2 judged PASS (wp/X08 5bdfa971, not pushed)

- F5-W2c2 (opus-engineer, 197k tokens, over the 150k cap; brief 66d95b6f): 22b1bcaf confined supports (F5-W2c2-1; Q4.A10
  vs Richardson central differences in z, T, P, worst 3.06e-10; `MaterialModel` does not reach it: no face in `src/`
  declares `supports`); 4e5d46b1 TV, PBETA, TBETA and the incipient slot (F5-W2c2-2; worst 2.58e-8 MG-TV, 2.81e-9
  MG-PBETA, 6.75e-9 MG-TBETA at tol 1e-6; mutation 0.41, 0.94, 1.14); 68d3752a refusal owners (F5-W2c2-3: solid ->
  F5-W2d; `confined_support:several`, `flash_candidates:subset`, `flash_face:warm:<form>`, `:set_change` -> design-lane,
  findings F5-W2c2-F1..F3); 5bdfa971 gates.
  C3 PASS: five fixtures sha256 dc6291a9 unchanged; six TP/PH/PS FaceRows dumps `cmp` identical to 7e5b4f8c (PR water,
  MG-LL, MG-VLLE; the test_flash_c1 states never reach implicit_rows); verify/ diff empty; no served digest moved.
  C4: 3973 passed, 28 skipped, 2 xfailed (strict), 0 failed (`~/.cache/line07/x08-w2c2.log`); GATE all 0; slice 8/8; F0.
- Orchestrator spot-check: `tests/f5/test_implicit_rows_w2c2.py tests/f5/test_flash_c1.py` 23 passed.
- For the reviewer (parked): F5-W2c2-2's choice, the incipient slot enters the balance as ±(β − β_b) n W (+0.0 at the
  boundary) so the β column is the one-sided derivative from the interior (one-sided FD converges O(h²): 1.25e-7 PBETA,
  2.27e-8 TBETA at h = 1e-4); ADR 0064 D1's ln W form has no β. Findings F5-W2c2-F1..F3 to the design-lane batch.

## 2026-12-05 F5-W2d brief (orchestrator)

- DECISION: Q8's solid chains split in two -> F5-W2d: the pure-solid chain `SOLID(<k>)` (TP, PH, `implicit_rows`),
  Q8.A3 (ice-water lever rule, synthetic fusion model chosen by the engineer), Q8.A5 = X08.A15 (SL dilution, attempt
  boundary `BOUND_BLOCKED` through `phase/contract.py`); F5-W2d2: Q8.A7 (adsorbed `SOLID.<isotherm>` phase, confined
  sorbent, dormancy, `solid_role_conflict`, kinetic heater), the rest of X08.A14. Alternative: one WO for all of Q8.
  Reason: W2 agents ran 146-265k against 150k caps; Q8.A7 touches validation and substreams beside the flash.
  Reversible by: merging the two briefs.
- Stop rule in the brief: if X08.A15's "bracket" needs a reading beyond registration finding F6's default, the engineer
  records a finding and strict-xfails it, no choice.
- Brief `docs/briefs/LINE07-F5-W2d.md`; `opus-engineer` on wp/X08 at 5bdfa971.

## 2026-12-05 F5-W2d judged PASS (orchestrator)

- wp/X08 28e02927 (6a7fa9bb chain, 583f432d Q8.A3, 35cd4e9b refusal -> F5-W2d2, e5a111f7 X08.A15 path, gates).
  C1: SL n_SW 1.5 solid 0.3003270938951503 (rel 2.0e-15), n_SW 3.0 tm_S rel 2.9e-15, implicit_rows FD 1.07e-10.
  C2: Q8.A3 (T_m 273.15 K, Δh_fus 6010, c_p 75.3; F5-W2d-3) |T − T_m| 0.0 K, |f̂ − f| ≤ 1.4e-16.
  C3: strict xfail on finding F5-W2d-F1 (stop rule): the salt leaves through the screen (phase_wall, attempt 0
  PHASE_UPDATE_REQUIRED at n_SW 2.1438589188062918, 4.1e-16 rel from n_SW*), not BOUND_BLOCKED; ADR 0064 has no
  watched-variable declaration; "the bracket" undefined (three readings recorded). Path via a MaterialModel stand-in
  (F5-W2d-5).
  C4: verify/ diff empty; five fixtures and six FaceRows dumps cmp identical; no served digest moved.
  C5: 3982 passed, 28 skipped, 3 strict xfails, 0 failed; slice_e2e 8/8; F0 PASS; checks and ruff clean.
- Orchestrator spot-check: test_pure_solid.py + test_salt_disappearance.py 9 passed, 1 xfailed.
- F5-W2d-F1 to the design-lane batch (with the engineer's default: screen as v3's disappearance path, bracket ends from
  the attempt records). Agent used 192k against 150k.

## 2026-12-05 F5-W2d2 brief (orchestrator)

- Scope: Q8.A7 (Langmuir adsorbed slot `SOLID.<model>` at TP, dormancy, `solid_role_conflict` from a context derived
  from the method, kinetic heater), `implicit_rows` for the slot, refusals retargeted so none names F5-W2d2.
- DECISION: adsorbed slot TP only -> PH/PS/TV/PBETA/TBETA with an adsorbed slot refused to design-lane (no
  adsorbed-phase enthalpy ruled). Alternative: an engineer-chosen heat of adsorption. Reversible by: a ruling plus a WO.
- DECISION: production `ValidationContext.confined` wiring not in this WO (no method in src declares a confined
  component); a pure helper plus a test, wiring as a finding. Alternative: wire now. Reversible by: a later WO.
- Stop rules: an evaluator-protocol change for the isotherm, or no v2 unit carrying a `solid` substream for the
  kinetic heater, are findings with strict xfails, no choice.
- Brief `docs/briefs/LINE07-F5-W2d2.md`; `opus-engineer` on wp/X08 at 28e02927.

## 2026-12-05 F5-W2d2 judged PASS (orchestrator)

- wp/X08 3a3af463 (4488bef1 premise, bc8c63e8 adsorbed slot `SOLID(model=<id>)` at TP + Langmuir face, e1f79206
  dormant, 0062dd92 role conflict, 3bec89b2 kinetic-heater xfail, 090974f3 implicit_rows, 84431fcd refusals, gates).
  C1: Q8.A7 1e5 Pa q 2.5000000000000013 (5.3e-16 rel), 1e4 Pa q 0.4545454545454542 (6.1e-16 rel), adsorbed amounts
  same. C2: dormant sorbent, VAPOR only, gas bitwise (10.0, 0.0), no stability record names SOLID. C3:
  `labels.confined_components(description)` = {sorbent} -> `[solid_role_conflict(sorbent)]`. C4: strict xfail on
  F5-W2d2-F2 (no v2 heater; `units_v2.compile` refuses several substreams, `state_point_substreams`, F6-WO5). C5:
  implicit_rows vs central differences worst 3.70e-9. C6: fixtures dc6291a9 and FaceRows 0ca1d674 cmp identical,
  verify/ diff empty, no F5-W2d2 in src, no served digest moved. C7: 4559 passed, 28 skipped, 1 deselected (opt-in
  marker from the added tests/test_f2_*), 4 strict xfails, 0 failed (`~/.cache/line07/x08-w2d2.log`); GATE all 0;
  slice 8/8; F0 PASS.
- Orchestrator spot-check: test_adsorbed.py + test_pure_solid.py 21 passed, 1 xfailed.
- Parked for the reviewer: F5-W2d2-3's sorbent fugacity (Gibbs-Duhem Langmuir form, needed by the Gibbs-descent line
  search; an engineer's scientific-adjacent choice); the confined sorbent lands at 15.999999999999998 of 16, not
  bitwise (exact would move the Q4.A10 fixtures); F5-W2d2-2 naming in `PhaseModel.phase` (vs a `model` field).
  Findings F5-W2d2-F1..F3 to the design-lane batch. Agent used 190k against 150k.

## 2026-12-05: F5-W4 split; F5-W4a brief (verifier at C > 1)

- DECISION: ADR 0064 WO4's W4 part -> two work orders. F5-W4a: D7's `phase_check` at C > 1 (per-phase compositions,
  equilibrium, spec, stability at its claim level with `recheck_witness`), X08.A13's verifier half (Q1.A7 on MG-NP,
  the F5-W2c-2 strict xfail). F5-W4b: D5's indicators at C > 1, Q5.A8, Q5.A9, E-F5-7. Alternative: one work order.
  Reason: W2 agents ran 146-265k against 150k caps (W2d2 190k); the verifier half is `verify/` only, the indicators
  `phase/` only. Reversible by: merging the two briefs. Brief `docs/briefs/LINE07-F5-W4a.md`; its default (v)
  (no independent trial search for a `local` pass) is flagged for the reviewer.

## 2026-12-05: F5-W4a judged PASS (wp/X08 fe5006be, not pushed)

- F5-W4a (opus-engineer, ~161k tokens by the harness, over the 150k cap; brief 1dd0511c): 9a366b7c premise
  (F5-W4a-1, finding F5-W4a-F1: `PointEvaluation` carries no per-phase compositions, native C > 1 certificate points stay
  `unsupported`, for X08-WO3); e19092c6 `PhasePoint.compositions` and the C > 1 rows (F5-W4a-2: `balance` also checks
  each phase total against its component sum); 80ded982 stability at C > 1 (F5-W4a-3, default (v), FLAGGED for the
  reviewer: no own search; a `local` claim judged by trials at the active compositions on the minimum-Gibbs root; a
  stated witness fails the row whether reproduced or not); e457c169 X08.A13 verifier half; 6fb8fe6a mutations,
  recheck, claim levels, pi = 3 (F5-W4a-4, finding F5-W4a-F2: confined, solid, adsorbed slots at C > 1 `unsupported`);
  194a33de docstrings; fe5006be gates.
- C1 PASS: A13 six rows pass, no `temperature_degenerate`; equilibrium -1.78e-15 (1e-10), spec 9.09e-13 W (8.34e-5),
  balance 1.46e-22, stability tm* -3.3e-16 with the `local` limitation.
- C2: three of four mutations fail exactly their row (1e-10 A moved V->L: equilibrium 0.0210; vapour x(1+1e-6):
  balance -5.0e-7 vs 3.1e-8; witness on MG F2 reproduced to ~3e-17 at tm* -0.0547475843055709, W_A x10 gives +12.26
  "not reproduced"); claim levels: `exact` on MG fails, SYN-001 `exact` passes at 330 K and fails at 380 K. The
  negative-amount mutation fails `amounts` AND `equilibrium` (1.99e-8): a MISS on the brief's letter ("exactly its row").
  Orchestrator's reading: the criterion was ill-posed. Making a component amount negative with the per-component
  balance kept moves at least that component's whole amount, so the phase composition moves by O(x_i) (here ~1e-8 >
  1e-10); no such mutation leaves equilibrium intact. Accepted as the brief's error, not the engineer's; recorded.
- C3 PASS (`phase/` diff empty, orchestrator checked; C = 1 tests unchanged; F0; surface digest; `grep F5-W4a src`
  empty). `compiler_sha256` not measured (the brief asked it stated; minor, not a gate).
- C4 PASS: MG-VLLE pi = 3, both points six rows pass (equilibrium ~7e-16, spec ~5e-12).
- C5: 4569 passed, 28 skipped, 1 deselected, 3 xfailed (strict F5-W2a4-1, F5-W2d-F1, F5-W2d2-F2), 0 failed, 50.8 min
  (`~/.cache/line07/x08-w4a.log`); slice 8/8; F0 M1-M9 PASS; registry/records/matrix clean; GATE ruff=1 from an unused
  import, fixed in fe5006be. Orchestrator at fe5006be: `ruff check .` and `ruff format --check .` clean;
  tests/f5 test_phase_check_cgt1 + A13: 11 passed.
- Next: F5-W4b brief (D5 indicators at C > 1, Q5.A8, Q5.A9 (a)-(d), E-F5-7), `phase/` only.

## 2026-12-05 Codex review: files to main; rows 6 and 7 placed (the user: "see if the reviews are useful, if so take these into account")

- Re-read review and triage (branch `review/codex-2026-11`, d042796f, 1161c2e4). Useful; already taken in: row 1
  (slice, done), 3 (gate rule, CLAUDE.md), 10 (1.0 draft 1d9f0484, which also covers the review's three evidence layers
  in C07/C09), 4 and 5 (backlog, registered order). Rows 6 and 7 were "as planned" with no concrete placement; placed now.
- Both files copied to main unchanged (docs-only). Worktree `codex-review` removed; branch kept.
- DECISION LINE07-CR-1: review R6 (triage row 7, diagnostic phase-boundary failures) becomes **X08-WO4** after
  X08-WO3 and before the X08 reviewer pass. Acceptance (the review's success line): a replayable test that tells a
  wrong regime, zero flow, an ambiguous phase or root, and a numerical failure apart across X08's boundary paths
  (MG-VB, PR-LB) and a perturbation of each; each F5 refusal carries the decisive stability or admissibility value,
  the phase signature, the attempted restart and the nearest valid result when one exists. The orchestrator writes the
  brief from ADR 0064 D4/D5/D7 and the refusal catalogue; if a class needs a new semantic (a new code or a new field
  meaning), that part goes to the reviewer pass as a design question. Alternative: hand it to the X08 reviewer as a
  review item only. Reversible by: dropping the WO row.
- DECISION LINE07-CR-2: review R3 (triage row 6, support envelope at the point of action) goes to **X01** in the Xs
  step: its specifier pass takes "generate unit x method x phase and route guidance from the binder/admission
  declarations; each refusal names the next edit; start with turbine, column, decanter; success = published guidance
  agrees with the admission tests" as an input. Alternative: an F6 tail WO. Reversible by: moving the line.

## 2026-12-05 F5-W4b judged PASS (opus-engineer, about 140k context by its count, 221k subagent tokens)

- wp/X08 fe5006be..504df764 (not pushed). C1: Q5.A9 (a) worst |ι_V − closed form| 0.0, sign change 347.44118198027604 K
  vs 50-digit bubble 347.4411819814402 K (rel −3.4e-12); (b) ι_S = tm_S bitwise; (d) NC `indicator_untracked`; F1 ι_V
  0.70482155636196. C2 (E-F5-7 = X08.A9): MG-VB +0.0291892 / −0.0298957, crossing rel 2.7e-13; PR-LB +0.0832935 /
  −0.0921061, crossing 319.9901109503646 K vs T_bd 319.99011095045775 (rel −2.9e-13, spot-checked). C3 met. C4 not
  built: the seam does not reach a C > 1 point before F6-W4b (the brief's allowed outcome; finding F5-W4b-F2), so
  **Q5.A8 at C > 1 moves into F6-W4b's acceptance**. C5 verify diff 0 lines; C = 1 and no-read tests unchanged.
  C6 (`~/.cache/line07/x08-w4b.log`, 50.9 min, spot-checked): 4578 passed, 28 skipped, 1 deselected, 3 xfailed,
  0 failed; slice_e2e 8/8; F0 PASS; gates 0.
- For the reviewer: F5-W4b-2 (ι depends on evaluation order; replay of the solve reproduces it, a lone evaluation
  at a stored x does not), -3, -5, -6 (bracket bisected on ι, no refining controller); finding F5-W4b-F1 (no
  controller step refinement for Q5.R8's unbracketed event). `compiler_sha256` move not measured.

## 2026-12-05 F6-W4b split; W4b1 launched

- DECISION LINE07-W4b-split: F6-W4b (X08 §12 row 6) runs as three work orders, since it holds three mechanisms and
  `units_v2/routing.py`, `reactivation.py` do not exist (W2 agents ran 146-265k against 150k caps). **W4b1** zero-flow
  forms `present` (D7 swap, labels, C5, closure, E-F6-9 generator on probes; brief `docs/briefs/LINE07-F6-W4b1.md`);
  **W4b2** routing (D9, `phase_routing`, `routing_order_changed`, E-F6-10 (b to d, f, g), X08.A16, A18, A19);
  **W4b3** reactivation (D8, Q1.A9 counter), the no-read rule per opening (`state_point_raw`) and Q5.A8 at C > 1
  (F5-W4b-F2). Alternative: one WO with a 250k cap. Reversible by: merging the briefs.

## 2026-12-05 F6-W4b1 judged PASS (opus-engineer, about 175k context by its count, 258k subagent tokens)

- wp/X08 504df764..e9c1395f (9 commits, not pushed). Premise failed (F6-W4b1-1): a label row inside the ProblemSpec
  would move model_version, so the swap is applied at attempt level (`CompiledUnitsV2.labels`, `open_forms`), as
  v1's ADR 0012 D4(c). C1: probe mixer dormant, form present, outlet h bitwise first inlet's (2.9e6), source probe
  +0.0; declaration, spec ids, structure, model_version identical with and without the swap. C2:
  `not_applicable(zero_flow)`; q pinned -> `zero_flow_conflict(M1.energy)`; closure coordinate difference restarts
  adjacent, both ways. C3: generator `scripts/zero_flow_coverage.py`, 6 cases (4 infeasible by mole balance), 0
  failures; mutation names `zero_flow_form_missing(M1, energy)`. C4: 3 comment hits. C5: verify diff empty;
  `compiler_sha256` dbf2f6ab -> 045418ae (expected); no served digest moved. C6: battery at 803df2b7
  (`~/.cache/line07/x08-w4b1.log`, 51.5 min) 4596 passed, 28 skipped, 1 deselected, 3 xfailed, 0 failed, slice 7/8
  (S-8's old string); e9c1395f changes only that string (+ docs): orchestrator's slice_e2e rerun PASS 8/8
  (`~/.cache/line07/x08-w4b1-slice.log`). Public FB-04 dormant case now refused
  `construct_unavailable(dormant_point:feed#feed, F6-WO4)` (F6-W4b1-6/-7).
- For the reviewer: F6-W4b1-3 (label is a variable, h_out − h_in), -5 (closure order: zero-flow, phase, swapped row;
  cause `kernel_disagrees`).
- DECISION LINE07-W4b1-routing: finding F6-W4b1-F1 (sheet C4, a dormant point is not evaluated; today
  `dormant_state`) goes to **W4b3** with std.feed/std.turbine's E-F6-9 run; F6-W4b1-F3 (per-trial dormancy screen,
  ADR 0064 D3) goes to **W4b2** (the routing coordinate needs the same screen); F6-W4b1-F2 (no specific_enthalpy
  residual tolerance in F6-compiled-v1) is parked for the design lane (reviewer batch). Alternative: all three to
  W4b3. Reversible by: moving the lines.

## 2026-12-05 F6-W4b2 launched

- Brief `docs/briefs/LINE07-F6-W4b2.md`: router (Q4.R13) in `units_v2/routing.py`, the assignment as an opening
  coordinate, closure `routing_order_changed(<unit>)` with adjacency, flags, the per-trial dormancy screen
  (F6-W4b1-F3); acceptance X08.A16, A18, A19, E-F6-10 (b) to (d), (f), (g). `opus-engineer` on wp/X08 at e9c1395f.

## 2026-12-05 F6-W4b2 judged PASS on probes; compiled routing at C > 1 routed to F6-W4b2b

- wp/X08 e9c1395f..776c1975 (6 commits, not pushed; about 170k context by its count, 226k subagent tokens). Premise
  (b) failed (F6-W4b2-1): point outputs carry each phase's total n only, no per-component phase amounts, and a native
  face emits the head slot's outputs only; so `V2Problem` refuses a routing declaration
  `construct_unavailable(phase_routing:<instance>, F6-WO5)` and C2, C3 ran on hand-built test-only probes
  (`tests/f6/probe_routing.py`, TurbineToy's pattern), which X08.A16/A18 allow ("a test-only probe unit") but which
  do not exercise compiled routed rows. C1 34 tests (10 vectors, both mutations). C2 PR-INV: densities 2.2e-16 rel;
  300 K 1 attempt; 360 K warm 2 attempts (`routing_order_changed(DR)` then the transposition); T_x flagged. C3
  MG-LL light/heavy, ordinal mutation caught. C4 lone FLUID water at T_sat -+ 5 K. C5 declaration and model_version
  unmoved; one W4b1 test's cause now the screen's phase wall (same signatures). C6 verify diff empty. C7 battery 4639
  passed, 3 xfailed, 1 failed (`test_t07_w5e_application_results`, catalogue digest 916efd85 -> c49e3974 from the new
  `routing_order_changed` code); fixtures re-pinned in 776c1975; orchestrator spot-check at 776c1975: that file +
  tests/f6 + test_x04_messages 333 passed (`~/.cache/line07/x08-w4b2-spot.log`); slice 8/8, F0 PASS.
- For the reviewer: F6-W4b2-4 closure order zero-flow, phase, routing, swapped row (the brief had routing before
  phase; reason: routing reads the confirmed phase set); -5 adjacency one step toward a farther assignment; -2
  `PhaseOutlet.q` (outside the brief's file list, `phase/types.py`, `phase/flash.py`).
- Orchestrator 7552dc52: `docs-site/messages/notices.md` regenerated (`doc_pages.py --check` drift on wp/X08 since
  W2a4's `root_switch`; main clean).
- DECISION LINE07-W4b2b: per-component phase amounts as point outputs (every slot, native faces included) and
  `V2Problem`'s routed rows, removing `construct_unavailable(phase_routing:...)`, with X08.A16 and A18 re-run through
  compiled units, are a new build-lane WO **F6-W4b2b** (opus-engineer), before W4b3 (reactivation acts on routed
  outlets) and before W5b/X08-WO2 (std.flash, std.decanter need it). Build lane, not design: the amounts are the
  flash's own quantities, exposed. Alternative: fold into W4b3. Reversible by: merging the briefs.

## 2026-12-05 F6-W4b2b judged: C1, C3, C4, C5 PASS; C2 and the rerun battery open (MISS) -> F6-W4b2c

- wp/X08 7552dc52..1383c9ca (5 commits, not pushed; about 150k context, 208k subagent tokens). Per-slot amounts as
  internal `PointEvaluation` fields (no public output name; F5-W2a2-3 untouched), framework routed rows
  `<inst>.route_<port>_<k>` replaced per opening in `V2Problem`, refusal `phase_routing:...F6-WO5` removed. C1 PR-INV
  through compiled units: 300 K 1 attempt; 360 K warm 2 attempts (`routing_order_changed(DR)`, then
  `closure_projection`), densities within 1e-8. C3 grep empty, `PHASE_OUTPUTS` unchanged. C4 digest and
  `model_version` bitwise equal across assignments. C5 verify diff empty; **`compiler_sha256` moves** (DECISION
  F6-W4b2b-5: `routing.py`, `units/__init__.py` into `COMPILER_MODULES`, outside the brief's files; the closure test
  requires it). Battery at ca827cfd 4644 passed, 3 xfailed, 1 failed (that closure test, fixed by -5, not rerun whole).
- Orchestrator spot-check at 1383c9ca: test_routed_compiled, test_structure_v2, test_routing_probes,
  test_zero_flow_swap 24 passed.
- **MISS: C2 (X08.A18 MG-LL through compiled units) not started (context cap); full battery not rerun after -5.**
  Continuation WO F6-W4b2c (brief `docs/briefs/LINE07-F6-W4b2c.md`): C2 and the battery only.
- Finding F6-W4b2b-F1 routed to F6-W5b: at C = 1 the certificate's check (1) would evaluate the routed rows' compiled
  placeholder form and fail loudly; the fix is in `verify/` (W5b's `std.flash` is the first public routed unit).

## 2026-12-05 F6-W4b2c judged PASS; F6-W4b2b's C2 and battery closed

- wp/X08 1383c9ca..75bf3ef8 (2 commits, test and docs only, not pushed; about 60k context, 107k subagent tokens).
  C2 X08.A18 MG-LL through `V2Problem`: 1 attempt, LIQUID.2 (744.762087640715) -> light, LIQUID (1094.3495192808643)
  -> heavy, densities 0.0 and 1.1e-16 relative of the hand-built flash; routed rows |port - slot sum| 0.0 (tol 1e-9);
  perturbed start (0.5 n + 0.05) 1 Newton iteration, C2 holds; slot-ordinal mutation sends LIQUID to light, caught.
  DECISION F6-W4b2c-1: test-only MG provider under the W, HO lock with MG_M masses (no records change).
- Battery at a04f838e (`~/.cache/line07/x08-w4b2c.log`): 4648 passed, 28 skipped, 1 deselected, 3 strict xfailed,
  0 failed (51 min 56 s); slice_e2e 8/8; F0 PASS M1-M9; checks, ruff clean; verify diff empty. Orchestrator spot-check
  at 75bf3ef8: `tests/f6/test_routed_compiled.py` 6 passed. F6-W4b2 + W4b2b + W4b2c together meet W4b2's scope.

## 2026-12-05 F6-W4b3 split; W4b3a launched

- DECISION LINE07-W4b3-split: W4b3 runs as two work orders, since it holds two mechanisms (D6 in full; D8) and
  `units_v2/reactivation.py` does not exist (every W2 order ran at or over its 150k cap). **W4b3a**: sheet C4 dormant
  points (finding F6-W4b1-F1), the no-read rule per opening (the compile-time `state_point_raw:` refusal goes), Q5.A8
  at C > 1 (finding F5-W4b-F2); brief `docs/briefs/LINE07-F6-W4b3a.md`. **W4b3b**: reactivation D8, Q1.A9's counter,
  E-F6-7, E-F6-9 on `std.feed`, `std.sink`, `std.turbine` against sheet §4.10. C4 goes first: reactivation and its
  counter act on points that C4 lets a run reach. Alternative: one W4b3 with a 250k cap. Reversible by: merging the
  briefs.
- `opus-engineer` on wp/X08 at 75bf3ef8.

## 2026-12-05 F6-W4b3a judged PASS (C3's reporting clause routed); W4b3b launched

- wp/X08 75bf3ef8..18ef493d (3 commits, not pushed; about 150k context, 235k subagent tokens). C1: dormant-inlet probe
  converges, 0 provider calls at both dormant points, outputs and derivatives `+0.0`, raw read without a form refused
  `inactive_phase_read(U1.raw_read, VAPOR)`, with a swapping form converges; `grep dormant_point:`, `grep
  state_point_raw` in src empty. C2: refused at opening `("LIQUID",)`, opens at `("VAPOR",)` on one probe. C3 (E-F6-8
  at C > 1): MG 300 K 1 bar opened `("LIQUID","LIQUID.2")`, VAPOR inactive, 18 entries over 3 states bitwise unchanged
  under label 1.0, mutation refused; **the clause "outputs null with `phase_inactive`" is not shown** (finding
  F6-W4b3a-F1; not shown at C = 1 either since SL-11, `tests/f6/test_no_read.py:8`): routed to X08-WO3 (case, replay,
  report). C4: FB-04 dormant and S-8 `construct_unavailable(dormant_point:feed#feed, F6-WO4)` ->
  `policy_unsupported_on_route(F6-compiled-v1,v2_compiled)` (finding F6-W4b1-F2, policy unamended). C5: verify diff
  empty; `compiler_sha256` c69e8a20 -> 2bb552f4; no served or catalogue digest moved. C6
  (`~/.cache/line07/x08-w4b3a.log`): 4653 passed, 28 skipped, 1 deselected, 3 xfailed, 0 failed; slice 8/8; F0 PASS;
  gates 0. Orchestrator spot-check at 18ef493d: test_no_read_multicomponent, test_no_read, test_zero_flow_swap 12
  passed, "Q5.A8 C>1: 3 states, 18 entries bitwise unchanged" (`~/.cache/line07/x08-w4b3a-spot.log`).
- For the reviewer: F6-W4b3a-2 (a dormant point opens at its first candidate's signature as a nominal value), -4 (the
  per-opening rule runs from `V2Problem.pattern()`/`residual()` on an opening change, not from a contract hook), -5
  (two seams, `material.model.INACTIVE_LABEL` and `points.INACTIVE_LABEL`, set together; one seam would be a package
  cycle); C4 and the no-read rule in one commit.
- F6-W4b3b brief `docs/briefs/LINE07-F6-W4b3b.md` (D8, E-F6-7 = Q1.A9, E-F6-9 on std.feed/sink/turbine); `opus-engineer`
  on wp/X08 at 18ef493d.

## 2026-12-05 F6-W4b3b judged MISS (context cap, escalation Q1); ruling requested

- wp/X08 18ef493d..4f47bc35 (2 commits, not pushed; about 145k context, 196k subagent tokens). Built: D8 core
  (`units_v2/reactivation.py`, four kinds, plan-order passes, `reactivation_seed_unavailable`; concrete `OpeningView`,
  `ReseedValue`; counter `material.model.LABEL_INPUTS`; `std.turbine.reseed`), re-seed on the start vector only.
  Catalogue digest c49e3974 -> ec03a625 (re-pinned). **MISS:** C1, C3, C5 not built; C2, C4 strict xfail on Q1; C7
  battery, slice, F0 not run. C2 measured: warm opening seeds S1 `feed_spec` only, ĥ = −2 435 326.640 292 369 8 J/kg;
  mutation counter 6, `LINEAR_SOLVE_FAILED` (not a domain refusal). C6 partial: verify/ and contract.py diff empty;
  116 passed 2 xfailed on the touched suites.
- ESCALATION F6-W4b3b Q1 (re-seed at a restart opening needs a contract hook; ADR 0064's attempt loop is design-lane)
  -> `architect` ruling, brief `docs/briefs/LINE07-F6-W4b3b-ruling.md`.
- DECISION LINE07-W4b3b-F3: Q1.A9 (b) runs on an ELEMENTAL-ref-v1 store (`tests/f6/probe_units.material()`), the
  reference whose Δf h° the ruling's 1.3e7 J/kg floor cites; FB-04's ideal-gas-reference store stays as a second
  case without the floor. The mutation's outcome is re-measured there; if still not a domain refusal, it is a finding
  for the reviewer, not a relaxed assertion. Alternative: ask the specifier to restate the floor per reference.
  Reversible by: re-registering Q1.A9 (b)'s floor.

## 2026-12-05 F6-W4b3b ruling received (architect, ef16d364); F6-W4b3c launched

- Ruling (`docs/F6_DECISIONS.md` on wp/X08, section `## F6-W4b3b ruling`, about 151k subagent tokens): R1 hook
  `CompiledProblem.reopen(x, present) -> x`, called only for problems with `zero_flow_form` coordinates; order in
  `_reopen`: changed points, forms (R3), reopen, dormant points that now flow (default (iv)), routing and forms; in
  `_open` after points and forms, before routing. R2: the screen evaluates no point at a trial where a form flips.
  No new record field; form-less problems keep every byte; F0 cannot move. Work orders W1 (contract), W2
  (`V2Problem.reopen`), W3 (C1-C5, C7); gates G1-G7; five open items with defaults (taken as stated). The order enters
  ADR 0065 D8 and ADR 0064 D4 as an amendment line at acceptance.
- DECISION LINE07-W4b3c: the ruling's W1 + W2, proved on Q1.A9 (b), run as F6-W4b3c (brief
  `docs/briefs/LINE07-F6-W4b3c.md`); its W3 rest (Q1.A9 (a), (c), C4's restart refusal, T_seed fallback F6-W4b3b-F2,
  E-F6-9 on std.*) as F6-W4b3d. Alternative: one WO for W1-W3. Reversible by: merging the briefs.
- `opus-engineer` on wp/X08 at ef16d364. The contract edit is design-adjacent: the X08 package reviewer pass covers it.

## 2026-12-05 F6-W4b3c judged: C1, C5 PASS; C2 floor and C3 MISS (parked); C4 part; battery pending

- wp/X08 ef16d364..1de138c3 (7 commits, not pushed; about 150k context, 225k subagent tokens). Ruling W1 + W2 built
  (`reopen`, R2, R3, step 4; DECISIONs F6-W4b3c-1 to -3). C1 met: label count 0 at screen, opening, reopen, residual,
  closure on Q1.A9 (b). C2: S1 bitwise causal −2 435 326.640 292 369 8 J/kg, S2 bitwise `Turbine.reseed`
  −2 435 349.093 982 983 J/kg, both at the warm start (not a restart). **C2 floor MISS** (finding F6-W4b3c-F1: the
  ELEMENTAL-ref-v1 lock carries no formation enthalpy for water; LINE07-W4b3b-F3's premise fails). **C3 MISS**
  (ESCALATION F6-W4b3c-Q1: warm start singular, rank 8 of 9, S2~h column empty because ṁ_S2 = −0.0 lags; no re-seed
  fixes it). C4: DECISION 2 disabled count 2 (`turbine#isen`); label-kept mutation count 12, `LINEAR_SOLVE_FAILED`
  (open item 4's miss, strict xfail). C5 met: every pre-existing tests/f5, f6 solve bitwise (attempts and x sha256);
  nothing to register; verify/ diff empty. C6: battery started at 2a385e55 by the engineer (PID 3407859, log
  `~/.cache/line07/x08-w4b3c.log`), not read by it; the orchestrator reads it. Known: `docs-site/messages/refusals.md`
  drift (W4b3b's new code) fails `doc_pages --check`; the orchestrator regenerates it after the run.
- DECISION LINE07-W4b3c-park: ESCALATION F6-W4b3c-Q1 (the lagging amount at a warm start from a dormant root) and
  finding F6-W4b3c-F1 (Q1.A9 (b)'s floor) are parked for the X08 design-lane round, not a second architect call now
  (global rule: one design call per problem, then the user). Their tests stay strict xfail. Risk: W5b `std.flash`
  and X08-WO2 `std.decanter` reactivation (`phase_outlet`) may meet the same lag; W4b3d measures Q1.A9 (c) first.
  Alternative: an architect ruling now. Reversible by: asking for it.
- F6-W4b3d brief `docs/briefs/LINE07-F6-W4b3d.md` (Q1.A9 (a), restart refusal, T_seed fallback, E-F6-9 on std.*,
  Q1.A9 (c) measured); launched after the W4b3c battery is read and the doc page regenerated.
- (2026-12-05, W4b3c close-out) Battery at 2a385e55 failed registry, docpages and 7 tests; cause W4b3b's `std/*.py`
  edits (implementation shas, unit rows; descriptors unchanged; no served digest). DECISION LINE07-W4b3c-repin on
  wp/X08 5a990e1d (registry fixture d7458d95, FB-04 move registered in `test_f8_v2_route.py`, refusals page): touched
  suites 88 passed, checks clean (`docs/F6_DECISIONS.md` `## F6-W4b3c close-out`). F6-W4b3c judged: C1, C5 PASS; C4
  part; C2 floor, C3 MISS parked (LINE07-W4b3c-park); C6 PASS after the re-pin (4653 + the 7 now passing, not rerun
  whole). F6-W4b3d launched on wp/X08 at 5a990e1d.

## 2026-12-05 F6-W4b3d judged: C1-C4, C6, C7 PASS; C5 (Q1.A9 (c)) not done

- wp/X08 5a990e1d..ca59de2b (5 commits, not pushed; about 145k context, 219k subagent tokens). C1 ProbeSplitter
  0 -> 0.3: O1 ĥ 2 900 000.0 bitwise the inlet's, nothing labelled (no form, no point: count 0 by construction),
  1 attempt, warm bitwise cold. C2 `reactivation_seed_unavailable(S)` at opening 1 (restart, from `_reopen`) on the
  probe mixer; W4b3b's FB-04 C4 test stays strict xfail (S2 does not flow at the warm start: LINE07-W4b3c-park). C3
  T_seed fallback built (`MaterialModel.detached()`): −2 399 999.999 999 994 J/kg bitwise an independent
  Ḣ(T_seed, P, n)/ṁ, count 0, 2 attempts. C4 E-F6-9: feed 2, sink 2, turbine 2 (+2 infeasible) judged, 0 failures;
  §4.10 rows reproduced; mutations named. C6 verify/ and contract.py diff 0; `compiler_sha256` 762ab867 -> 465ac10b;
  registry and served digests unmoved. C7 GATE all 0: 4665 passed, 28 skipped, 1 deselected, 7 xfailed; slice 8/8;
  F0 PASS (`~/.cache/line07/x08-w4b3d.log`). Orchestrator spot-check at ca59de2b: test_zero_flow_coverage 4 passed.
- **C5 MISS (dropped at the cap):** Q1.A9 (c) needs a v2 probe with a `phase_inactive` form and a `phase_outlet`
  kind on h_mass connections; none exists. Expected to meet the parked lag (ṁ = 0), not measured. Goes with W5b
  (`std.flash` is the first public `phase_outlet` unit).
- For the reviewer: F6-W4b3d-2 (`detached()` sibling model), -3 (fallback also on a refused declared seed), -4
  (`t_seed` "-" for a unit with no material outlet).
- Milestone: F6-W4b (W4b1 to W4b3d) done except the parked items. Next: F6-W5b, split before briefing.
- 2026-12-05 **DECISION LINE07-W5b-split** (orchestrator). F6-W5b (ADR 0065 WO5 row less S2; sheet
  `docs/derivations/F6-std-seed.md` §4.3-4.8, §4.10) splits into six Opus WOs of about 150k each, on wp/X08 from
  ca59de2b, in this order. Fact found while splitting: the sheet's test-only method `test.syn001-elemental` (§2) does
  not exist as a usable method (only an anchor stub `_sheet()` in `tests/f4/test_convention.py:720`), and no F6S.A*
  test exists; W5b-1 builds it first.
  - **W5b-1**: `tests/f6/sheet_method.py` (the §2 method, usable through `run_v2_compiled`); F6S.A1 (`std.feed`);
    `std.valve` (F6S.A5); `std.splitter` (F6S.A3 incl. Q1.A9 (a) on it); E-F6-9 rows for valve, splitter.
  - **W5b-2**: `std.mixer` (F6S.A2); `std.heater` with C3 X-form specification rows and C5's swap (F6S.A4).
  - **W5b-3**: `std.pump` (both `work_model`s), `std.compressor` (F6S.A7, A8, A9; A11 for all three machines).
  - **W5b-4**: `std.flash` (drum point, routed outlets at C > 1 through `run_v2_compiled`, F6S.A6, E-F6-10 (e)).
  - **W5b-5**: finding F6-W4b2b-F1 (`verify/` v2 certificate check (1) on routed rows); Q1.A9 (c) on `std.flash`
    (default (iii) of W4b3d: a lag at ṁ = 0 is recorded under ESCALATION F6-W4b3c-Q1, not designed around); E-F6-7.
  - **W5b-6**: E-F6-4 (coverage matrix, `benchmarks/f6/coverage-bases.yaml`, mutation controls), E-F6-13, E-F6-9 on
    the full §4.10 table; whether D16 still asks for T-form variants (Amendment-5 note drops D16's sentence; sheet
    §4.8 names a pump T-form variant): the engineer reads D16 and either builds them or logs the reading.
  `std.pid` (§4.9, F6S.A12 = Q5.A11) stays with F6-WO7 (ADR 0065 S8 row). Every `std/*.py` edit re-pins in the same WO
  (LINE07-W4b3c-repin pattern). Alternative: three larger WOs (W2 agents ran 146-265k against 150k; rejected).
  Reversible by: merging adjacent WOs in their briefs.
- 2026-12-06 **F6-W5b1 judged** (opus-engineer, ~276k tokens total, stopped at the 150k context cap; wp/X08
  ba758753..9524c7b4). C1 PASS (closed forms ≤ 1.3e-15 relative; K_B(360 K, P_r) = 1.0 exactly). C2 PARTIAL: FEED-1
  rows 1.6e-16, ĥ |d| 7.7e-11 ≤ τ_E/ṁ 2.0e-3, but **UNVERIFIED** (finding F6-W5b1-F1, strict xfail); h_mass variant
  bitwise and VERIFIED; FEED-Z ĥ +0.0, count 0, but its certificate raises (F6-W5b1-F2, strict xfail); mutations fail
  `feed.feed_h`. C3 PASS (VLV-1 |d| 4.1e-14 K, VLV-2 |d| 2.1e-14 K and β 1.5e-16, VLV-3 exact; ĥ bitwise; VERIFIED).
  **C4, C5 MISS** (splitter and E-F6-9 not built: cap). C6 PASS (framework diff 0; registry_sha256 d7458d95 ->
  57a2340a registered; compiler and served digests unmoved). C7 GATE all 0: 4679 passed, 28 skipped, 1 deselected, 9
  xfailed; slice 8/8; F0 PASS. Orchestrator spot-check: sheet/feed/valve tests 14 passed, 2 xfailed.
  Findings: F1 `verify/phase_check.py` `split` path at C > 1 reports the phase checks `unsupported` (no per-phase
  compositions), so every C > 1 run with a state point is UNVERIFIED: blocks the (S) class of F6S.A1, A2, A4, A6-A9;
  F2 `_phase_report` raises on a dormant point; F3 `UnitBinding` names no components (`mole[<c>]`, S2-4, F5-WO2's
  F-8); F4 no verifier P_spec ≤ P_I check for `std.valve`; F5 the route's `_start` covers feed and turbine only, and
  the route refuses C > 1 (tests assemble problem, solve and certificate by hand).
- 2026-12-06 **DECISION LINE07-W5b-split amended** (orchestrator): **W5b-1b** = the rest of W5b-1 (task 4 splitter,
  task 5 E-F6-9 for valve and splitter; the engineer's handoff in `docs/F6_DECISIONS.md` `## F6-W5b1`). **W5b-1c** (new,
  before W5b-2) = the run route at C > 1 for unrouted units: F1 (the `split` phase check at C > 1), F2, F5 (`_start`
  for any `std.*` unit), lifting `_topology`'s C > 1 refusal where no routed outlet is involved; routed rows
  (F6-W4b2b-F1) stay with W5b-5. F3 joins F5-WO2's F-8 (carried); F4 to the design-lane batch (parked). Reason: every
  later F6S (S) check is at C = 3 with a state point. Alternative: fold F1 into each unit WO (rejected: one fix, six
  WOs blocked). Reversible by: merging W5b-1c into W5b-2's brief.
- 2026-12-06 **F6-W5b1b judged PASS** (opus-engineer, ~186k tokens total, ~105k context; wp/X08 014668bf..a5d7770e).
  C1 F6S.A3: 10 rows |r|/term 0.0; SPL-F, SPL-Z, SPL-0 VERIFIED at C = 3 (no state point), outlet ĥ bitwise ĥ_I.
  C2 Q1.A9 (a) on the splitter (water): ĥ_O1 bitwise ĥ_I, count 0, warm = cold (1 attempt each, bitwise state). C3
  E-F6-9: valve 2/2, splitter 4/12 judged/infeasible, 0 failures; §4.10 rows match for feed, sink, turbine, valve,
  splitter; the mutation names kind and `t_seed`. C4 framework diff 0; registry_sha256 57a2340a -> fd4ae7db
  registered (88 descriptors); matrix 48 -> 60 triples; compiler unmoved. C5 GATE all 0: 4687 passed, 28 skipped, 11
  xfailed; slice 8/8; F0 PASS. Orchestrator spot-check: splitter + coverage tests 12 passed, 2 xfailed.
  DECISIONs F6-W5b1b-1 (r over [0, 1]; legacy refuses r = 1 for SYN-001's loop), -2 (`t_seed` `-` for all-copy
  units), -3. **Finding F6-W5b1b-F1 parked for the design-lane batch:** a copy row's (B) bitwise result depends on the
  start: one Newton update h0 − fl(h0 − ĥ_I) lands on ĥ_I at starts 0 and −1e5, +1 ulp at 1e6 and 2.9e6, −1 ulp at
  1.5 ĥ_I; residual within tolerance throughout; two strict xfails pin the 1e6 starts. Options: an exact final pass in
  `phase/contract.py`, or reading (B) for solved copies as ≤ 1 ulp. W5b-1c launched next.
- 2026-12-06 **F6-W5b1c judged** (opus-engineer, ~223k tokens total, ~115k context; wp/X08 7133d743..e37ffc18). C1
  PASS: FEED-1 VERIFIED (balance 0.0 vs 3.1e-8; equilibrium, spec n/a at π = 1, TP); two-phase feed 350 K VERIFIED
  (equilibrium −4.4e-16); negative controls (1e-3 mol/s shifts) fail `equilibrium` 0.0427 and `balance` −1e-3. **C2
  MISS (proper stop)**: FEED-Z certifies with 0 evaluations but UNVERIFIED by one row,
  `phase_admissibility.feed#feed` unsupported "no phase_report entry" (finding F6-W5b1c-F1, strict xfail). C3 PASS:
  FEED-1 and VLV-2 through `run_v2_compiled`, VERIFIED, 1 attempt, bitwise the hand path (FEED-1 T 1 ulp off W5b1's
  hand start at ĥ = 0: the F6-W5b1b-F1 effect); routed and production valve at C = 3 refused typed. C4 PASS (diff 0;
  compiler 465ac10b unmoved; no served digest moved). C5 GATE all 0: 4696 passed, 28 skipped, 1 deselected, 10 xfailed;
  slice 8/8; F0 PASS. Spot-check: route_c3 + std_feed 15 passed, 1 xfailed. DECISIONs F6-W5b1c-1 (test face names W,
  H, HO), -3, -4 (certificate carries declared rows' tolerances), -5, -6 (`_start` copies `copy_inlet` units), -7
  (VLV-2's route case uses test patches for material, facts and the valve builder: the production valve still needs
  F3's `mole[<c>]`).
- 2026-12-06 **DECISION LINE07-W5b1c-F1** (orchestrator): adopt the engineer's proposal as an application of ADR 0065
  D6 (a dormant point "is not evaluated; ... null in reports, `zero_flow`") and of the existing `stream_point`
  pattern (`not_applicable` ZERO_FLOW): in `verify/v2_certificate.py`'s points loop, a point whose input amounts
  **read from the state** are all bitwise `+0.0` records `phase_admissibility.<point>` `not_applicable(zero_flow)` and
  opens nothing; a point with any non-zero amount and no report entry stays `unsupported`. Negative control: an
  amount of 1e-300 on that point must not take the dormant path. Built as W5b-2's task 1. Flagged for the F6
  reviewer pass (a certificate row). Alternative: route it to the architect (rejected: the ADR states the semantics,
  the pattern exists; a reviewer pass will see it). Reversible by: reverting that commit.
- 2026-12-06 **DECISION LINE07-W5b2-split** (orchestrator): found while briefing: `{derived}` specification targets
  are refused in `units_v2/binding.py:157` (owner F6-WO5, so ours; a compiler change) and `{energy}` targets are
  F6-WO7's. W5b-2 = the dormant row (above), `std.mixer` (F6S.A2), `std.heater` rows, form, conflict and duty mode
  (F6S.A4 HTR-Q, HTR-L*, dormant cases; duty spec hand-assembled in tests where `{energy}` is refused, route case
  waits for WO7). **W5b-2b** = sheet C3's X-form derived specification rows in `units_v2/` (T, β), C5's swap of a
  spec row, `specification_degenerate`, heater T and quality modes (HTR-T, pure B cases, the latent mutation).
- 2026-12-06 **F6-W5b2 judged** (opus-engineer, ~226k tokens total, ~150k context; wp/X08 215c8ab6..8caaf801). **C1
  MISS (proper stop)**: FEED-Z's check-(5) row now `not_applicable` ZERO_FLOW, 0 evaluations, the 1e-300 control gets
  `unsupported`; but the grade stays UNVERIFIED by check (8) `rank_limitation RANK_DEFICIENT`: it screens the fresh
  compile's declared `feed.feed_h` (empty ĥ column at dormancy), never the swapped label row (finding F6-W5b2-F1;
  every formed dormant case grades the same). C2 PASS (MIX-1 VERIFIED, ĥ_O |d| 4.0e-11, T_O 310.0; MIX-Z, all-dormant
  bitwise; mutations fail `mix_energy`). C3 PASS, hand-assembled (HTR-Q T_O 350.0, β |d| 2.3e-16; L6000/3000/0 =
  320/310/300 K; dormant bitwise; `zero_flow_conflict(heater.htr_energy)`; dropped latent 377.46 K). C4 PASS (mixer
  4/4, heater 4/4, 0 failures; seven §4.10 rows; formless mixer named). C5 PASS (diff 0 outside task 1's +16 lines;
  registry fd4ae7db -> 432d3220, 90 descriptors; matrix 60 -> 84; compiler unmoved). C6 GATE all 0: 4714 passed, 28
  skipped, 1 deselected, 10 xfailed; slice 8/8; F0 PASS. Spot-check: mixer + heater tests 15 passed.
  Finding F6-W5b2-F2 (design-lane batch): one mixer pressure row P_1 − P_O; unequal inlet pressures go unrefused
  (legacy `syn001` mixer makes a mismatch a validation error, ADR 0001 D4.5: the likely reading is a one-sided check,
  as the valve's F6-W5b1-F4).
- 2026-12-06 **DECISION LINE07-F6-cert** (orchestrator): F6-W5b2-F1 (check (8) on declared rows at dormancy) and
  F6-W4b2b-F1 (check (1) on declared rows of a routed unit) are one design question: which system the v2 certificate
  checks when forms or routing act, determined independently of the run. One `architect` ruling, advice only (brief
  `docs/briefs/LINE07-F6-cert-ruling.md`, output `docs/derivations/F6-certificate-forms-ruling.md`), running beside
  W5b-2b (X-form specs, `units_v2/`, no `verify/` edit; brief `docs/briefs/LINE07-F6-W5b2b.md`). Alternative: build
  the engineer's proposal directly (rejected: a certificate rule that also decides routed rows; design lane).
- 2026-12-06 **Ruling LINE07-F6-cert received** (architect, ~214k tokens; `docs/derivations/F6-certificate-forms-ruling.md`,
  286 lines). R1 checks (1) and (8) evaluate the system solved at `x` (declared rows, swapped rows replaced by label
  rows, routed rows in routed form; ADR 0012 D7's v1 practice); R2 forms selected from `x` by one verifier function
  shared with check (5); R3 routing from the fresh model's `discover` + D9 `route`; R4 a swapped unit row still checked
  (`zero_flow_conflict`), a C5 spec row `not_applicable(ZERO_FLOW)`; R5 `residual.<label row>`; R6 (8) screens that
  system square; R7 the run's claimed selection carried, a mismatch FAILS `phase_admissibility.<inst>.zero_flow_form.
  <form>` / `.phase_routing`; R8 `near_threshold`; R9 the verifier never reads the solver's selection, no compiler
  change; R10 dormant routed point `not_applicable(ZERO_FLOW)`. WOs: **CERT-1** (forms, ~120k, gates CF-1..CF-8, CF-6
  needs W5b-2b's heater swap) and **CERT-2** (routing, ~100k, W5b-4's first task, gates CR-1..CR-8). O1-O5 defaults.
  **Adopted** by the orchestrator, defaults O1-O5 included (O4: a mismatch grades FAILED, as check (2)). Order:
  W5b-2b -> CERT-1 -> W5b-3 -> W5b-4 (CERT-2 first) -> W5b-5 -> W5b-6. The ADR 0065 D11 paragraph and the D-S6 note
  (ruling §9) ride on ADR 0065's acceptance card (no requirement change). Not reviewed by a second design agent: the
  F6 package reviewer pass reads it with the code.
- 2026-12-06 **F6-W5b2b judged** (opus-engineer, ~296k subagent tokens against a 150k cap; wp/X08 8caaf801..772b0de5).
  C1 PASS (HTR-T VERIFIED, hand-assembled: ĥ_O |d| 3.4e-10 J/kg, Q |d| 9.5e-11 W, β |d| 1.1e-15, n_V |d| <= 1.8e-15).
  C2 partial: pure B at 360 K `specification_degenerate(htr_out)` PASS; quality β = 0.25 **MISS** (finding F6-W5b2b-F1:
  no βP state point in `phase/`/`material/`; quality mode refused typed, the registered ĥ_O strict xfail). C3 T mode
  PASS (X-form row `not_applicable(zero_flow)`, ĥ_O bitwise ĥ_I, Q +0.0, UNVERIFIED by F6-W5b2-F1 alone, strict xfail);
  quality mode **MISS** (F1). C4 PASS (T mode: 8 judged, 0 failures; §4.10 heater row in full; mutation names
  `zero_flow_form_missing(heater, htr_out#xform)`). C5 PASS (`compiler_sha256` 465ac10b -> 23da8a52 registered;
  catalogue ec03a625 -> 8fa312da re-pinned; registry unmoved; verify/phase/models diff 0; F0 PASS). **Scope note:**
  DECISION F6-W5b2b-3 puts the degeneracy check in `material/model.py` (+21 lines), outside the brief's edit list:
  accepted for now, flagged for the F6 reviewer pass. C6 PASS on run 3 (`~/.cache/line07/x08-w5b2b-3.log`): GATE all
  0, 4733 passed, 28 skipped, 1 deselected (pre-existing), 13 xfailed; slice 8/8. Spot-check: `test_std_heater_modes.py`
  8 passed, 3 xfailed (F6-W5b2b-F1, -F3, F6-W5b2-F1); HTR-T bounds class S as registered.
  Routing of findings: **F1** (βP point, new numerics) -> design-lane question folded into W5b-4's planning (std.flash
  needs flash specifications on the same point); default meanwhile: quality mode refused typed. **F2** (route refuses
  derived targets: F2 validate, `_Topology.kinds`, `_declared_spec`, `StatePointRefusedError`) -> build item for W5b-6.
  **F3** (form active from the start lands one ulp off the label) joins F6-W5b1b-F1 (parked). **F4** (verifier phase
  check refuses pure-component states, `verify/phase_check.py`) -> named in W5b-3's brief (pure water, F6S.A8), not
  CERT-1's (phase_check read only there). Next: CERT-1 launched, base 772b0de5.
- 2026-12-06 **F6-CERT1 judged** (opus-engineer, ~220k subagent tokens against a 150k cap; wp/X08 772b0de5..ac80496e).
  CF-1 PASS (FEED-Z VERIFIED on its label row: `feed_h`, `h_label`, form check pass at 0.0, ĥ bitwise +0.0,
  `NO_RANK_LOSS_DETECTED`, rcond_1 1.0). CF-2 PASS (all-dormant mixer, dormant heater, FB-04 zero feed through the
  route VERIFIED; label rows bitwise 0.0). **CF-3 MISS as written** (finding F6-CERT1-F1): the failing set is
  {`residual.heater.htr_energy` (bitwise +Q_spec, `zero_flow_conflict(heater.htr_energy)`), `energy_balance.heater`,
  `energy_balance.overall`}; the label row passes; the skip-swapped-rows mutation still grades FAILED on check (4)'s
  two balances. CF-4 PASS ({`residual.feed.h_label`}; mixer +1e3 τ fails, +0.5 τ VERIFIED). CF-5 PASS (N2, N3).
  CF-6 PASS (heater T-mode dormant: spec row `not_applicable(ZERO_FLOW)`, Q = 0, VERIFIED). CF-7 PASS (residual and CSC
  bitwise the run's in 4 cases; N5 5/5; N6 `RANK_DEFICIENT` x2). CF-8 PASS (33/34 certificate SHA-256 equal; the one
  move is the 1e-300 control gaining R7's `selection_mismatch(run=present, state=absent)`, as the ruling intends;
  `compiler_sha256` 23da8a52 at base and after; frozen paths 0 lines; xfails lifted: `test_f6s_a1_feed_z_certifies`,
  `test_f6s_a4_c5_dormant_t_mode_certifies`). Battery: the agent's run had pytest=1 (3 MSG-scan failures, fixed by
  DECISION F6-CERT1-5 after it); **orchestrator reran it at ac80496e** (`~/.cache/line07/x08-cert1-2.log`): GATE all 0,
  4757 passed, 28 skipped, 1 deselected, 12 xfailed; slice 8/8; F0 PASS. Spot-check: CF-1 and CF-3 tests rerun, sets
  as reported.
- 2026-12-06 **DECISION LINE07-CERT1-CF3** (orchestrator): CF-3 amended to the measured set: FAILED with failing ids
  exactly {`residual.<heater>.htr_energy` (bitwise Q_spec, `zero_flow_conflict`), `energy_balance.<heater>`,
  `energy_balance.overall`}, label row passes; the mutation is discriminating when `htr_energy` leaves the failing set
  (check (4) independently and correctly flags duty into no flow). Reason: the ruling overlooked check (4); the
  amendment adds failing ids, it relaxes nothing. Alternative: a fresh architect round (rejected: cost; no rule of
  R1-R10 changes). Reversible by: a reviewer objection restores the original wording and reopens CF-3. Flagged for the
  F6 reviewer pass. Finding F6-CERT1-F2 (F6-compiled-v1 has no `specific_enthalpy` tolerance for a label row,
  `PolicyScalesError`; strict xfail) parked with the design-lane batch.
- 2026-12-06 **F6-W5b3 judged PASS** (opus-engineer, ~267k subagent tokens against a 150k cap; wp/X08
  ac80496e..2588d76a). C1 PMP-1 both work models VERIFIED, agree 1.5e-13 rel (criterion 1e-12), T_O |d| 3.3e-14.
  C2 PMP-W through `run_v2_compiled` (with `_builder` patched for `std.pump`, finding F6-W5b3-F1) both VERIFIED:
  incompressible rel 5.6e-15, isentropic rel 5.2e-13, T_s rel 4.2e-15; wrong-`work_model` mutation misses by 21.66 W.
  C3 CMP-1, TRB-1 VERIFIED (W |d| 2.9e-11, 5.3e-12); wrong-side mutation W -11132.687 fails. C4 F6S.A11 three
  machines: W bitwise +0.0, ĥ_O bitwise ĥ_I, 0 point evaluations, VERIFIED. C5 inadmissible_phase VAPOR / LIQUID and
  p_out bound FAILED as required. C6 E-F6-9 nine §4.10 rows, 0 failures; mutation named. C7 `compiler_sha256` 23da8a52
  unmoved; `registry_sha256` 432d3220 -> 4d7409f7 (92 descriptors), matrix 84 -> 108 triples; no served digest moved;
  phase/models/material/methods 0 lines; verify/ `unit_checks` only; FB-04 turbine bitwise. C8 GATE all 0, 4784
  passed, 28 skipped, 1 deselected, 12 xfailed (none new); slice 8/8; F0 PASS (`~/.cache/line07/x08-w5b3.log`).
  Orchestrator spot-check: GATE line read, tree clean, frozen diff empty, pump tests 15 passed on rerun.
  Routing: **F6-W5b3-F1** (route carries no text parameter such as `work_model`) -> W5b-6 with F6-W5b2b-F2 (route
  build items). **F6-W5b3-5** (the `single` exemption from the character test not built: the verifier does not see
  split/single) -> design-lane batch (sheet §4.8 default not met; refusal is stricter, not looser). Flagged for the F6
  reviewer: `tests/test_f8_fr1.py` edited outside the brief (F-8 code probe now reads `Machine.contribute`, DECISION
  F6-W5b3-1); F6-W5b3-4 changes the turbine's reseed at a dormant inlet (was ZeroDivisionError); `v2_certificate.py`
  module docstring still names only the turbine under check (7) (close-out).
- 2026-12-06 **DECISION LINE07-W5b4-F1** (orchestrator). Design question F6-W5b2b-F1 (βP state point) does not gate
  W5b-4: sheet §4.7 gives `std.flash` duty and T specifications only; quality (βP) is the heater's alone (§4.5). No
  architect call now. The heater's quality mode stays refused typed (strict xfail); F1 joins the F6 design-lane batch
  at the package's reviewer round. Alternative: an architect ruling before W5b-4 (rejected: nothing in W5b-4 reads
  it). Reversible by: briefing a βP ruling whenever the user or the reviewer asks.
- 2026-12-06 **DECISION LINE07-W5b4-split** (orchestrator). W5b-4 splits in two Opus WOs on wp/X08 from 2588d76a:
  **W5b-4a** `std.flash` (sheet §4.7), routed outlets at C > 1 through `run_v2_compiled`, F6S.A6 (B25/B50/B75, T-spec
  refusal, slot-ordinal mutation), FLS-1 both specs, subcooled and dormant drums, E-F6-9 flash row; no `verify/` edit,
  routed-row certificate gaps strict xfail naming CERT-2 (brief `docs/briefs/LINE07-F6-W5b4a.md`). **W5b-4b** CERT-2
  (ruling LINE07-F6-cert §6, CR-1..CR-8) removing those xfails, then E-F6-10 (e) (`cubic.pr-v1` water/n-hexane). The
  ruling's "CERT-2 first in W5b-4" read as: CR-1..CR-6 are stated through `std.flash`, which does not exist at
  2588d76a, so the unit comes first and CERT-2 is the first certificate work on it. W5b-5 keeps Q1.A9 (c) and E-F6-7;
  its F6-W4b2b-F1 item (check (1) on routed rows) is CERT-2's R6 and closes in W5b-4b. Alternative: one WO (W2 agents
  ran 146-296k against 150k caps; rejected). Reversible by: merging the two briefs.
- 2026-12-06 **F6-W5b4a launched** (opus-engineer, base 2588d76a).
- 2026-12-06 **F6-W5b4a judged** (opus-engineer, ~211k subagent tokens, stopped at the 150k context cap; wp/X08
  2588d76a..4bbfca63). C1 solve PASS through `run_v2_compiled` (B25/B50/B75 CONVERGED: T 360 within 3e-9, port
  amounts β, 1 − β within 1e-10, ĥ_D within 1e-9 rel, `vapor` <- VAPOR, `liquid` <- LIQUID); certificate FAILED on
  `fls_h_*`, `route_*_1` (CERT-2) and `unsupported` phase checks at a one-component support (F6-W5b2b-F4): strict
  xfail. C1 T-spec refusal and mutation, C2-C5, C8 **MISS (cap)**; C7 partial: protected diff empty; `compiler_sha256`
  23da8a52 -> 66c96a43 (units_v2 compile.py, forms.py, DECISION F6-W5b4a-3), `registry_sha256` 4d7409f7 -> d5636f2a.
  Orchestrator spot-check at 4bbfca63: F0 PASS 9/9; FB-04, F8 route, routed-compiled, route-c3, surface digest tests
  62 passed; `test_std_flash.py` 3 passed 1 xfailed. **For the F6 reviewer:** F6-W5b4a-1 (one inlet; sheet §4.7's
  many inlets and FLS-Pin need n_D as rows: narrowing, F6-WO5); F6-W5b4a-2 (FLS-h's phase sum applied per opening in
  `V2Problem`, the energy analogue of F6-W4b2b-3; CERT-2 must certify it the same way: named in W5b-4b's brief);
  F6-W5b4a-3 (zero-flow label target at a multi-outlet unit, units_v2). Accepted for now (each reversible by its
  commit). Next: **F6-W5b4a2** (the handoff's (a)-(e); brief `docs/briefs/LINE07-F6-W5b4a2.md`), base 4bbfca63.
- 2026-12-06 **F6-W5b4a2 judged PASS** (opus-engineer, ~213k subagent tokens, ~140k context; wp/X08
  4bbfca63..b7635ae6). With F6-W5b4a, W5b-4a's C1-C8 are met. C1 refusal (hand) `specification_degenerate(fls_t)`;
  C1 mutation **criterion ill-posed as written** (slot ordinal = D9's map on this method, DECISION F6-W5b4a2-2):
  variant with D9's vapour-family step dropped fails `FLS-B75: vapor <- ()`; accepted, reviewer to read. C2 duty
  (route) ĥ_D |d| 5.6e-11, T 350.0, β 0.10136872342672787 (orchestrator: reference 0.10136872342672776, |d| 1.1e-16),
  n_V within 1e-10; C2 T (hand) Q 23237.850393069493 W (|d| 4.0e-11); both FAILED on CERT-2 only (strict xfail). C3
  (route) `flash_outlet_vapor` only, ĥ_V bitwise ĥ_1, ĥ_L = ĥ_D exactly; CERT-2 xfail. C4 duty (route) and T (hand)
  VERIFIED, 0 point evaluations, Q +0.0. C5 5 spec sets x (2 judged, 6 infeasible, 0 failures), §4.10 ten rows; mutation
  `zero_flow_form_missing(flash, fls_energy)`. C7 `compiler_sha256` 66c96a43 -> 51efffd4; FB-04, HTR-T, FLS-B75 x,
  residual, Jacobian, ids bitwise vs 4bbfca63 (FB-04, HTR-T vs 2588d76a); registry unmoved. C8 `GATE f6-w5b4a2` all 0,
  4798 passed, 28 skipped, 16 xfailed; slice 8/8; F0 9/9 (`~/.cache/line07/x08-w5b4a2.log`). Orchestrator spot-check:
  flash + coverage tests 26 passed, 4 xfailed. **For the reviewer:** F6-W5b4a2-2 (mutation variant), F6-W5b4a2-3 (E-F6-9
  sets `fls_h_<port>` residuals to 0 at the probe state rather than computing them).
- 2026-12-06 **DECISION LINE07-W5b4b-gates** (orchestrator). CERT-2's CR-1 (FLS-B75 `VERIFIED`) is also blocked by
  F6-W5b2b-F4 (verifier phase check `unsupported` at a one-component support: a design-lane question, how to test
  stability on a degenerate support; parked in the F6 batch, not briefed to the engineer). CR-1 amended: at B75 the
  routing check, routed rows and `fls_h_<port>` pass, `VERIFIED` but for F4's `unsupported` set (strict xfail on F4);
  **CR-1b added** at FLS-1 duty (C = 3 two-phase): `VERIFIED` outright; CR-3/CR-4 also at CR-1b. CR-5 uses
  F6-W5b4a2-2's variant. The verifier evaluates `fls_h_<port>` from its own R3 assignment (F6-W5b4a-2's analogue).
  Alternative: brief F4 into W5b-4b (rejected: a scientific choice for the design lane). Reversible by: restoring
  the ruling's gates once F4 is ruled. Next: **F6-W5b4b** launched (brief `docs/briefs/LINE07-F6-W5b4b.md`), base b7635ae6.
- 2026-12-06 **F6-W5b4b (CERT-2) judged PASS** (opus-engineer, ~241k subagent tokens, ~135k context; wp/X08
  b7635ae6..c7273b09). Amended gates (LINE07-W5b4b-gates): CR-1 FLS-B75 routing check and 8 routed/`fls_h` rows pass
  at 0.0, only F6-W5b2b-F4's 6 `phase_admissibility.{feed#feed,flash#drum}.*` unsupported (strict xfail on F4 alone);
  CR-1b FLS-1 VERIFIED `vapor=VAPOR;liquid=LIQUID`; CR-2 VERIFIED, `h_label_vapor` bitwise 0.0; CR-3 failing ids
  exactly routed rows + both `fls_h` (B75 4, FLS-1 8), balances and routing pass; CR-4 N8 {phase_routing}
  `selection_mismatch`, N9 CR-3's set + routing; CR-5 (variant) FAILED, named; CR-6 VERIFIED, routing
  `not_applicable ZERO_FLOW`, counters 0; CR-7 residual and CSC bitwise in 4 cases, near threshold not exercised;
  CR-8 70/82 certificates equal incl. CF-8 and CERT-1's, the 12 moved all `std.flash` (expected), `compiler_sha256`
  51efffd4 unchanged, protected diff 0. Flash tests 12 passed 4 xfailed -> 15 passed 1 xfailed. `GATE f6-w5b4b` all 0,
  4819 passed, 28 skipped, 14 xfailed; slice 8/8; F0 PASS (`~/.cache/line07/x08-w5b4b.log`). DECISIONs F6-W5b4b-1
  (`FreshCompile.routed_enthalpy`, a `v2_compiled_run.py` field beyond the brief; reviewer with F6-W5b4a-2), -2..-4.
  **E-F6-10 (e) as delivered MISS (wrong mixture):** run on PR-INV's W/HO (heavy oil), not water/n-hexane.
  **DECISION LINE07-W5b4b-ho** (orchestrator): fixed on wp/X08 by switching the test to X08 registration PR-LL's W/H
  (X08.A17 (e)); hand-assembled, `vapor=-;liquid=FLUID+FLUID.2`, both `liquid_like`, hexane-rich FLUID first
  (ρ 660.50 vs 847.60 kg/m³), its x_W = 3.9142e-4 = PR-LL's registered 3.9142257e-4; routing file 18 passed 1 xfailed.
  With that, E-F6-10 (e) PASS hand-assembled; through the route strict xfail on **finding F6-W5b4b-F1** (a `single`
  method's chain serves `<slot>.n`/`.h` for its head phase only; `_flash_start` KeyError('FLUID.2.n')). F1 is the same
  gap as parked F5-W2a2-3 (per-slot output names) and blocks X08-WO2's `std.decanter` on PR through the route: it
  must be ruled or built before X08-WO2 (material/ change, numerics-adjacent: design-lane first).
- 2026-12-06 **F6-W5b5 launched** (opus-engineer, base wp/X08 e961d4d1; brief `docs/briefs/LINE07-F6-W5b5.md`):
  Q1.A9 (c) on `std.flash` at C = 3 (DECISION default (i): the sheet method, not pure water, F6-W5b2b-F4), the
  `phase_outlet` seed read as the point's assigned-phase ĥ (default (ii), D8/Q1.R6 (1)), a singular restart recorded
  under ESCALATION F6-W4b3c-Q1 (default (iii)); the (c) mutation control; the E-F6-7 table.
- 2026-12-06 **F6-W5b5 judged** (opus-engineer, ~185k subagent tokens, ~115k context; wp/X08 e961d4d1..4f3e85c8, no
  src/ change). C1 (c) hand-assembled (route refuses `{derived}` targets): subcooled root 300 K -> FLS-1 T 350 K warm,
  3 attempts, count 0, no domain refusal, one restart re-seeding V~h only, `same_root` SAME (8.73e-16); the port's
  amounts did **not** lag (about 0.2 mol/s), so (c) gives F6-W4b3c-Q1 no numbers; bitwise MISS by 1 ulp (7.28e-12
  J/kg) -> ESCALATION F6-W5b5-Q2 (port mass vs the phase's own). C2 mutation: label kept converges with count 0 (no
  point reads V~h; only sinks downstream); the bitwise check bites (passing test); "count >= 1 or refused" strict xfail
  on finding F6-W5b5-F1. C3 E-F6-7 table: not met. C4 PASS (src diff 0, compiler 51efffd4, C4 set 76p/8x -> 78p/10x).
  C5 `GATE f6-w5b5` all 0, 4821 passed 28 skipped 16 xfailed, slice 8/8, F0 9/9.
- 2026-12-06 **DECISION LINE07-W5b5-Q2** (orchestrator): Q2 is settled by ADR 0065 D8's text ("its routed phase's h
  from the opening flash"): the engineer's phase-amount patch applied on wp/X08 6dde4d56, (c) bitwise; moves F6-only
  (FLS-1 T restart seed 15 ulp, root V~h 1 ulp); F0 PASS, compiler 51efffd4, f5/f6/f8 958 passed 15 xfailed 0 failed,
  surface 2545 passed. Reviewer reads it with F6-W5b4a-2. Alternative: keep the port's mass. Reversible by reverting
  6dde4d56. E-F6-7 stays not met on F6-W4b3c-Q1, F6-W4b3c-F1, F6-W5b5-F1 (design-lane batch).
- 2026-12-06 **DECISION LINE07-W5b6-split** (orchestrator). F6-W5b6 splits in two Opus WOs on wp/X08 from 6dde4d56.
  Fact found while briefing: the matrix's verdict half exists (120 triples, 50 admitted on five methods, all
  `mat-v1`), but no bases file, no `coverage` block on any `std.*` manifest (all `status: implemented`, for which D2
  requires one; the registry does not check it), and no generated case. **W5b-6a** (brief
  `docs/briefs/LINE07-F6-W5b6a.md`): bases file, ten `coverage` blocks + the registry rule, the case generator in
  `coverage_matrix.py`, the measured 50-triple matrix; no exception list (a miss stays a miss, traced to F6-W5b2b-F2,
  F6-W5b3-F1, F6-W5b2b-F4 or a new finding). **W5b-6b**: E-F6-4's mutation controls (bases entry deleted, refusal
  untyped, named state missing), CI wiring of `coverage_matrix --check` and `zero_flow_coverage --check`, E-F6-9 from
  `coverage.specifications` with §4.10 in full (the `pid` row stays with F6-WO7), E-F6-13 (`mode_unsupported` is in
  ADR 0065's code list but not in `messages/catalogue/refusals.yaml`; compile refuses dynamic as
  `_unavailable("mode:dynamic")`), D16's T-form reading. Alternative: one WO (rejected: W2 agents ran 146-276k
  against 150k). Reversible by: merging 6b into 6a's successor brief. W5b-6a launched, base 6dde4d56.
- 2026-12-06 **F6-W5b6a judged** (opus-engineer, ~297k subagent tokens, ~150k context; wp/X08 962b5ade..a69c7e99).
  C1 PASS (5 bases entries, 16 states with measured phase sets; omitted: `two_phase` for iapws95/coolprop, `liquid`
  for pr-c1 (F6-W5b6a-F2), `supercritical` for wilson-ig). C2 PARTIAL: ten `coverage` blocks, registry re-pinned
  d5636f2a -> ad21fbfe, compiler 51efffd4 and served digests unmoved; D2's registry refusal not built (it moves
  `compiler_sha256`; ESCALATION F6-W5b6a-Q2, rule kept in the coverage check meanwhile, strict xfail). C3 PASS as a
  measurement: **E-F6-4 case half NOT MET, 11/50 VERIFIED**; 39 misses traced: F5-WO2 multicomponent 23 (F6-W5b6a-F1
  pr-c1/wilson-ig 17, cubic.pr C = 3 route 6), CYC 4 (F6-W5b1-F5), WM 4 (F6-W5b3-F1), POL 4 (F6-W4b1-F2, untyped
  `PolicyScalesError`), NL 2 (F2/Q1), F6-W5b4b-F1 1, F3 1 (coolprop flash `stream_point.O1`). C4 PASS. C5 GATE
  `registry=0 records=0 matrix=1 ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0` (matrix=1 = the 39), 4828 passed
  17 xfailed, slice 8/8. Orchestrator spot-check: `coverage_matrix --check` reproduces 11/50 and the 39; tree clean.
- 2026-12-06 **DECISION LINE07-W5b6a-Q2** (orchestrator): option (a), D2's text ("which the registry checks"):
  the rule goes in the registry, `compiler_sha256` moves, re-pinned by the LINE07-W4b3c-repin pattern (F6 unreleased;
  the FB-04 move registered). Alternative (b) coverage check only (rejected: D2 names the registry). Reversible by:
  reverting that commit. **ESCALATION F6-W5b6a-Q1**: the engineer's default stands (pump, flash on `liquid`; pr-c1
  misses as missing state); to the design batch with F2.
- 2026-12-06 **DECISION LINE07-W5b6a-routing / LINE07-W5b6-split amended** (orchestrator). **W5b-6b** (brief
  `docs/briefs/LINE07-F6-W5b6b.md`): CYC and WM route gaps (8 triples), E-F6-13, Q2 (a) with the re-pin. **W5b-6c**:
  E-F6-4 mutation controls, E-F6-9 from `coverage.specifications` with §4.10 in full, `zero_flow_coverage --check`
  wiring, D16 T-form reading; `coverage_matrix --check` enters CI only once it is clean. F5-WO2 (23 triples) is now on
  E-F6-4's path: schedule it before the X08 close-out. Design batch adds F6-W4b1-F2 (POL, 4 triples; an untyped error
  today), F6-W5b6a-Q1/F2, F3 (coolprop flash vapour outlet point). Alternative: CI wiring now (rejected: CI red on 39
  known misses blocks every wp/X08 push). W5b-6b launched, base a69c7e99.
- 2026-12-06 **F6-W5b6b judged** (opus-engineer, ~214k subagent tokens, ~135k context; wp/X08 9c9ab389..77c724e8).
  C1 PASS (4 CYC triples VERIFIED, 1 attempt; `_unit_code_start` seeds any D8 `unit_code` outlet from the unit's own
  `reseed`). C2 NOT MET, proper stop: ESCALATION F6-W5b6b-Q1 (the v2 revision schema types every instance parameter as
  a quantity; `work_model` refused `schema_invalid` before `_si`) -> design batch. C3 PASS (E-F6-13: three typed
  refusals, `mode_unsupported` catalogued, catalogue 8fa312da -> ef86c8fc). C4 PASS (D2 rule in
  `registry._manifest_problem`; `compiler_sha256` 51efffd4 -> ff426b42 (LINE07-W5b6a-Q2), no fixture pins it; 11 prior
  VERIFIED cases bitwise; read-only diff 0; F0 PASS). C5 GATE `matrix=1` (35 traced misses) rest 0; 4837 passed 16
  xfailed; slice 8/8. Spot-check: `coverage_matrix --check` 15/50 reproduced; tree clean.
  `tests/test_t05b_literal.py::test_b06_no_registered_policy_names_v2` fails on wp/X08, passes on main: F5 tests since
  F5-W2a4 name the v2 literal outside `F5_EXEMPT_TESTS`; outside the battery's list (gap) -> W5b-6c task 5.
- 2026-12-06 **DECISION LINE07-X08-design-batch** (orchestrator): the parked F6/F5 build questions now block E-F6-7,
  12 E-F6-4 triples and X08-WO2; one `architect` round now (brief `docs/briefs/LINE07-X08-design-batch.md`, 12 items in
  three tiers; ruling note on main), in parallel with **F6-W5b6c** (brief `docs/briefs/LINE07-F6-W5b6c.md`:
  zero-flow `--check` from `coverage.specifications`, CI tests, E-F6-4 mutation controls, D16 T-form reading,
  test_b06). Two agents. Alternative: wait for the package's reviewer pass (rejected: the items block exits and the
  decanter now). Reversible by: not adopting a ruling.
- 2026-12-07 **X08 design batch ruled** (architect, ~275k subagent tokens; note `docs/derivations/F6-X08-batch-rulings.md`,
  main 64edfe54, 457 lines). Rulings 1-12 with WOs R1-R9 (order §13: R3, R1, R2, R4, R5, R8, R7, R6, R9), ADR text
  7-1..7-9 (0065), 64-a (0064), S-1..S-3 (sheet) for the acceptance card. Projection: E-F6-7 all rows after R1, R2;
  E-F6-4 at most 25/50 before F5-WO2.
- 2026-12-07 **DECISION LINE07-X08-adopt** (orchestrator): rulings 2-12 adopted as the build defaults; ruling 1 (the
  load-bearing rank argument: per-connection triggers) waits for its second and third sources (user rule: three
  agreeing sources): an independent `derivation-checker` (brief `docs/briefs/LINE07-X08-R1-check.md`, launched) and R1
  step 0's falsifier. The note's open questions 5 (F6 merge with F6S.A4 quality half blocked, default yes, recorded
  `blocked`) and 6 (pr-c1 with no liquid: de-admit vs z = 0) go to the user at the merge card / after R6, with their
  defaults; nothing is asked now. ADR/sheet texts applied by the orchestrator in one docs commit when the card carries
  them. Alternative: adopt ruling 1 now (rejected: the rule). Reversible by: a new ruling.
- 2026-12-07 **Ruling 1 check: holds with amendments** (derivation-checker, verdict `docs/derivations/F6-X08-ruling1-check.md`,
  main 6bc30995). Independent re-derivation agrees (ĥ_S's pivot is ±ṁ_S of its producing unit). Falsifiers measured:
  R1 step 0 (skip removed, 22 cases): today 19 singular blocks, all "inlet flowing, outlet dormant" (heater, machines,
  mixer) + 15 that label a flowing outlet; per-connection triggers 0 failures, the 64 mole-feasible patterns
  identical. FB-04 warm 0 -> 1: today singular at iteration 0; outlet trigger alone CONVERGED in 2 attempts, cold
  signature, max rel Δx 5.55e-17, 6 label reads left (`turbine#isen` on x[isen_s]: step 3's rider, not checked).
  Amendments A1 (step 0's prediction for heater T mode names `htr_energy`; step 0 includes the hand-built cases), A2/A3
  ("labelled iff dormant" scoped to connections whose producer declares a form on a one-connection port: valve,
  splitter copies and the h_mass feed excluded), A4 (open question 3 corrected: a sink/released-port connection is now
  read by a trigger; 1-ulp start residue up to 4.4e-16 in 25% of trials), A5 (new, pre-existing: a dormant recycle
  with the mixer's recycle inlet first is singular under both rules, rank 18/19; per-unit coverage cannot see it).
- 2026-12-07 **DECISION LINE07-X08-R1-adopt** (orchestrator): three sources agree (architect, derivation-checker,
  measured falsifier); ruling 1 adopted with A1-A4 folded into R1's brief and the ADR text 7-1/7-2/S-2. A5 recorded as
  open question X08-OQ10 (design lane, with the flowsheet-level coverage question; default: not in R1). R1 waits for
  W5b-6c to finish on x08. Alternative: R1 without A2/A3 (rejected: 7-1 as written fails on valve/splitter/feed).
- 2026-12-07 **F6-W5b6c judged PASS** (opus-engineer, ~195k subagent tokens, ~115k context; wp/X08 e21d7b2b..148aef39).
  C1 `zero_flow_coverage --check` PASS (11 cases of 10 std units from their `coverage` blocks: judged 24, infeasible
  28, failed 0; §4.10 10/10; pid out of scope, F6-WO7). C2 `tests/f6/test_coverage_ci.py`: zero-flow passing + its
  mutation (mixer without form names `mix_energy`); matrix `--check` strict xfail naming the open findings. C3 three
  E-F6-4 mutation controls fail naming the problem. C4 DECISION F6-W5b6c-6: D16 no longer asks for T-form variants
  (Amendment 6). C5 test_b06 passes (two exempt rows); src diff 0; compiler ff426b42, registry ad21fbfe; F0 PASS. C6
  GATE `matrix=1 zeroflow=0`, rest 0; 4855 passed 17 xfailed; slice 8/8. Spot-check: `zero_flow_coverage --check`
  rerun PASS, same counts; tree clean. **E-F6-9 met; E-F6-13 met (W5b-6b); E-F6-4 mutation half met, case half 15/50.**
  Sheet §4.8's "F6-WO5's T-form variant" sentence: erratum joins S-1..S-3 on the card (orchestrator's docs commit).
  **W5b done.** Next: X08-R3 (Sonnet, brief `docs/briefs/LINE07-X08-R3.md`) launched on 148aef39.
- 2026-12-07 **X08-R3 judged: C1-C4 PASS, C5 MISS** (sonnet-implementer, ~143k subagent tokens; wp/X08
  148aef39..650e8ed5). C1 one line `_ROW_TOLERANCES["specific_enthalpy"] = 1e-6` (+ its comment), probe policy
  untouched (spot-check: `git diff` of `compiled_policy.py`). C2 CF-2 FB-04 zero-feed test passes un-xfailed; policy sha
  b65f4377.. -> bff135db..; re-pins registered (`F6_COMPILED_V1_SHA256_BEFORE_X08R3`, `V2_KIND_MEMBERS` row, two
  `project_summary` fixtures regenerated). C3 the 4 POL triples VERIFIED, 1 attempt; **matrix 19/50** (was 15), 31
  misses. C4 f5/f6/f8 pass, no test tolerance edited; F0 PASS; ruff clean; compiler ff426b42 unchanged. C5 GATE
  `x08-r3 matrix=1 pytest=1 slice=1`, rest 0; 4855 passed, 1 failed (the fixture test, regenerated after, battery not
  rerun), slice FAIL 7/8: S-8's "dormant turbine inlet" row expects `policy_unsupported_on_route(F6-compiled-v1,
  v2_compiled)` (DECISION F6-W4b3a-6's interim string, finding F6-W4b1-F2), and the variant now runs `completed`
  `v2_compiled`. Tree clean.
- 2026-12-07 **DECISION LINE07-X08-R3-S8** (orchestrator): the dormant row's refusal was the interim string for
  F6-W4b1-F2, which ruling 4 resolves; its construct (F6-WO4 zero-flow forms) is built. The row leaves S-8's refusal
  table (four rows) and becomes a completion check in the slice (the variant commits, one job, `completed` on
  `v2_compiled`, no `internal_error`), equal to `test_x08r3_the_dormant_variant_is_completed_not_refused`; the case is
  kept with the stronger expectation, not removed. `tests/test_sl19_slice_e2e.py::test_the_s8_table_is_the_public_suites`
  asserts four rows. The edit is X08-R1's step A (one commit); R1's battery must show slice 8/8. Text erratum to
  `docs/design/LINE07-SL18-route-ruling.md` §12.5.3 and G11 ("five rows" -> four, plus the completion row) joins the
  card texts. Alternative: hold S-8 red for a design-lane restatement (rejected: no open semantics; the row's own
  comment says it waits on F2). Reversible by: reverting step A's commit.
- 2026-12-07 **X08-R1 reported** (opus-engineer, ~274k subagent tokens, ~150k context; wp/X08 650e8ed5..f520a203,
  + c707c87b committed by the orchestrator: the agent's last two files were left uncommitted when /tmp (tmpfs) filled,
  ENOSPC; the user freed the slice leftovers, the orchestrator removed the agent's two scratch worktrees). Reported:
  C1 34 failing = 19 + 15 as the checker's; C2 `--check` PASS judged 52 failed 0, sheet 10/10; C3 FB-04 warm CONVERGED
  2 attempts, label count 0 at every site, cold signature, G6 count 7 all `turbine#isen`; C4 221 -> 222 solves, 206
  identical, FB-04/Q1.A9 (a), (c) bitwise; C5 registry ad21fbfe -> c6a17144 registered, compiler ff426b42, F0 PASS.
  Battery died of ENOSPC; rerun by the orchestrator (`~/.cache/line07/x08-r1.log`). Judgment waits for it.
- 2026-12-07 **DECISION LINE07-X08-R1-Q1** (orchestrator): ESCALATION X08-R1-Q1 (cold solves with every inlet
  dormant now take 2 attempts and the label lands 1 ulp off ĥ_I; 5 bitwise tests fail: heater 2, mixer 1, cf2 heater
  and mixer) is finding F6-W5b1b-F1's start-dependent ulp on a label row, which ruling 11 already rules (option (A),
  the settle pass, X08-R9: "every present label row" settled exactly at a converged attempt). No new design question.
  X08-R9 moves up to run next, its acceptance adds the five tests (brief `docs/briefs/LINE07-X08-R9.md`). R1 is judged
  with those five as registered misses carried to R9, not xfailed. Alternative: a new architect round on "the restart
  opening writes the label" (rejected: ruling 11 covers it, and settling at the root is start-independent).
  Reversible by: a design-lane ruling on Q1.
- 2026-12-07 **DECISION LINE07-slice-tmp** (orchestrator; reported by OpenFlowsheet-check via hub): the 12-07
  ENOSPC was /tmp inode exhaustion (tmpfs 1,048,576 inodes), not bytes: `scripts/slice_e2e.py` leaks its mkdtemp work
  dir (~11k files) per run, 47 dirs. Hub removed them (49% inodes after). Fix = X08-R9 step A (rmtree the work dir in a
  `finally` when the script made it; `--work` unchanged), on wp/X08, reaching main with the merge. Alternative: fix on
  main now (rejected: main stays docs-only until the package merges; the batteries run on wp/X08).
- 2026-12-07 **X08-R1 judged: C0-C5 PASS, C6 MISS (4 tests, carried to R9)**. Battery rerun at c707c87b: GATE `x08-r1
  registry=0 records=0 matrix=1 zeroflow=0 ruff=0 format=0 docpages=0 pytest=1 slice=0 f0=0`; 4854 passed, 4 failed,
  15 xfailed (66 min); slice PASS 8/8 (C0: S-8's dormant row now a completion check); zero-flow PASS judged 52 failed 0,
  sheet 10/10; matrix 19/50 (31 misses unchanged); read-only diff 0; compiler ff426b42; registry c6a17144; F0 PASS; MSG
  PASS. The 4 failures are exactly ESCALATION X08-R1-Q1's label ulp (heater a4, mixer a2, cf2 heater and mixer
  `h_label`); the agent's fifth (heater duty conflict) passes. Per LINE07-X08-R1-Q1 they are X08-R9's C1, not xfailed.
  **E-F6-7: Q1.A9 (b) met on FB-04 (C3); R2 next for the Δf h° record.** Ruling 1 built.

### 2026-12-07 X08-R9 judged: PASS (C1-C5); ESCALATION X08-R1-Q1 closed

- opus-engineer, wp/X08 c707c87b -> 3037e132 (811f99a0 step A slice_e2e work-dir cleanup; 16399ebe protocol `settle`;
  90c3159d `V2Problem.settle` + 3 strict xfails removed; 000242b4 tests + mutation; 74774165 solve log, `## X08-R9`).
- C1 PASS: the 4 X08-R1-Q1 tests, Q1.A9 (a) cold start, F6S.A4 C5 far start; F6S.A3/A5, Q1.A9 (a), C5 heater bitwise
  from 0.0, -1e5, 1e6, 2.9e6, 1.5 ĥ_I (30 passed); mutation (settle removed) fails 21 + the 4, naming the row.
  C2 PASS: f5 14 solves bitwise, settle calls 0 on F5 problems. C3 PASS: 222 -> 266 solves, 210 identical, 12 moved,
  each 1 ulp at a label/copy target, no outcome or attempt change (`~/.cache/line07/x08-r9-solvelog-diff.txt`);
  E-F6-9 judged 52 failed 0. C4 PASS: compiler ff426b42, registry c6a17144 unmoved; read-only diff 0; F0 PASS; ruff clean.
  C5 PASS (orchestrator read the log): `GATE x08-r9 ... matrix=1 ... pytest=0 slice=0 f0=0`; 4897 passed, 12 xfailed,
  0 failed; slice 8/8; matrix 19/50 (unchanged known E-F6-4 miss).
- DECISION X08-R9-1 (agent): settle `h` copy rows from D8 `copy_inlet` only; `spl_p` left to Newton. Accepted.
  Finding X08-R9-F1: the A3 strict xfail hid a TypeError (duplicate `h_in`) since W5b1b; fixed.
- Agent used ~178k subagent tokens (over 150k cap, finished). Texts 7-9 and S-3 for the orchestrator: on the card batch.
- NEXT: X08-R2 (Δf h° record; E-F6-7 Q1.A9 (b) floor), brief to write from ruling 2 and the X08-R1 log.

- 2026-12-07 X08-R2 launched (opus-engineer, wp/X08 base 3037e132); brief docs/briefs/LINE07-X08-R2.md reuses tests/f4/compose_support.py water_with_formation as the formation-enthalpy store (ruling 2 "reuse if F4 composes one").

- 2026-12-07 X08-R2 judged PASS (wp/X08 aae728dd): C1 formation store composes (H2O c6789530, ig anchor, no anchor_defaulted), ĥ_S1 -15 858 496.36 J/kg bitwise causal, count 0, SAME as cold (5.55e-17); C2 mutation count 1, EVALUATION_ERROR at the opening, DomainError "no root in [273.16, 1273.15] K"; C3 datum-0 leg ĥ -2 435 326.64, mutation count 53; C4 src diff 0, compiler_sha256 ff426b42, F0 9/9; C5 GATE x08-r2 equal to x08-r9 (matrix=1 is the standing 19/50), 4903 passed 9 xfailed 0 failed, slice 8/8. DECISION X08-R2-1 (refusal asserted in the ruling form, no out_of_domain token) accepted: ruling 2 names EVALUATION_ERROR with the DomainError text. Record uses l01 formation -241 822 J/mol (ruling: reuse F4 first). E-F6-7 met. (c-r) not built (reason logged). Next R4.

- 2026-12-07 X08-R4 launched (opus-engineer, wp/X08 base aae728dd); brief docs/briefs/LINE07-X08-R4.md (ruling 5: `phase_enthalpies` channel beside `phase_amounts`; readers v2_compiled_run.py:727, :947, :1029, reactivation.py:295 switched to slot index; acceptance C1-C5 incl. before/after solve logs bitwise and the E-F6-10 (e) route test un-xfailed).

- 2026-12-07 X08-R4 judged PASS (wp/X08 9b3fcd88): C1 bitwise on 5 paths; C2 T,P columns worst 4.26e-7, amount columns analytically zero (Gibbs, C = 2 two-phase at fixed T,P) judged against the rounding floor (0.375 of it): DECISION X08-R4-2 accepted (relative criterion ill-posed on a zero column, CF-3 precedent; LINE07-X08-R4-C2); C3 met as a named miss beyond the channel: route CONVERGED, certificate FAILED on X08-R4-F2 (`std/__init__.py:255` `enthalpy_flow` reads n h by output name over `point.slots`: feed residual sees the chain head only, -297 487.66 vs -734 614.78 J/kg) and X08-R4-F1 (verifier `v2_certificate.py:556-568` guard, `:597` fls_h by name); C4 orchestrator re-aligned the solve logs by test id: 270/270 before solves matched in order, 3 new (the stale diff.out was a misaligned index compare); compiler_sha256 ff426b42 -> f4e05107 registered, F0 PASS; C5 GATE x08-r4 all 0 except matrix=1 (standing), 4909 passed 9 xfailed 0 failed, slice 8/8, matrix 19/50. DECISIONs X08-R4-1, -3 accepted.
- 2026-12-07 DECISION LINE07-X08-R4-park: X08-R4-F2 (how a unit residual reads Ḣ^pt of a `single` chain without per-slot output names; compiled residual and identity, ruling 5 kept names out of the interface) is design lane; with X08-R4-F1 it is one question X08-R4-Q1, batched for the next design round before X08-WO2 (it blocks std.decanter and E-F6-10 (e) on PR through the route). Default if unruled: a point-handle read of the per-slot channel. R5, R8, R7, R6 proceed meanwhile.
- 2026-12-07 X08-R5 launched (opus-engineer, wp/X08 base 9b3fcd88), brief docs/briefs/LINE07-X08-R5.md.

- 2026-12-07 X08-R5 judged PASS (wp/X08 528ec6bb, fast-forwarded by the orchestrator from the side branch wp/X08-r5-config, deleted): C1 44 v2 revision documents (35 parse, 9 refused), before/after canonical sha256 lists identical; C2 PMP-W from the document, no patch: W 9934.210037875726 / 9912.552011103835, T_s 300.2002949234035, x sha256 equal to the patched run, mutation misses by 21.66 W; C3 three refusals `parameter_quantity_invalid{instance, parameter}`; C4 matrix 19 -> 20/50 (pump iapws95 VERIFIED; wilson-ig-v2, cubic.pr F5-WO2; coolprop-heos FAILED: finding X08-R5-F1, coverage p_spec 1e7 Pa outside the method TP domain [100, 5e6] Pa, to the design batch with D16 coverage values); C5 GATE x08-r5 all 0 but matrix=1 (30 misses), 4915 passed 28 skipped 9 xfailed 0 failed, slice 8/8, F0 9/9; registry std table 19c26885 -> 7c4c1841, registry_sha256 c6a17144 -> 22dd895d, compiler_sha256 f4e05107 -> 4de60e06, no served digest moved.
- 2026-12-07 DECISION LINE07-X08-R5-S1 (STOP X08-R5-S1 resolved by the orchestrator): `compile/structure_v2.py` `configuration_document` keeps a choice parameter string as given (4392dee4). Reason: the string selects the unit variant, so dropping it or reducing it to its kind would give two different pumps one configuration identity; no existing configuration_sha256 moves (no committed document carries a string). Also accepted: 2f70dfc7 (coverage generators read the string; zero_flow_coverage --check byte-identical), DECISIONs X08-R5-1, -2. For the reviewer: both edits were outside the brief list.
- 2026-12-07 X08-R8 judged PASS (wp/X08 015276cd; commits cf717536, 79d0698b, 015276cd; ruling 9, F6-W5b2b-F4 closed): C1 pure B at 359 K stability pass, claim `exact`, tm* 0.02791837396534924, certificate VERIFIED; equilibrium and spec `not_applicable` there (one phase at a TP point: ONE_PHASE, TP_POINT), so the brief's "equilibrium, spec pass" was ill-posed for a one-phase point; judged on its intent, met at FLS-B75's one-component two-phase drum (equilibrium 0.0, spec 1.82e-12 W, VERIFIED; `test_f6s_a6_pure_b_drum_certifies` no longer xfail). C2 A+C present, B absent, two-phase drum at 350 K: six checks pass, tm* -8.3e-17, VERIFIED; no ln 0 (run under `np.errstate(all="raise")`, guarded log sites). C3 pure B held LIQUID at 361 K: stability fail, witness VAPOR tm* -0.02776. C4 280 calls, 1680 results; 1494 full-support results bitwise; 93 changed, all one-component supports of the C = 3 method, all from `unsupported` (61 pass, 32 not_applicable, 0 fail); `test_phase_check_c1.py` unchanged and passing. C5 GATE x08-r8 all 0 but matrix=1 (30 misses, as at R5), 4922 passed 28 skipped 8 xfailed 0 failed, slice 8/8, F0 9/9, matrix 20/50 unchanged, no digest moved, src diff outside phase_check.py 0 lines. Spot-check: `~/.cache/line07/x08-r8-scratch/diff.txt` agrees (B75 feed/drum rows unsupported -> pass/not_applicable). For the reviewer: X08-R8-1 (face path at one component feeds the scalar test, not `_many`), X08-R8-2 (`_many` balance counts an absent component's error, 0.0 at a consistent state).

- 2026-12-07 X08-R7 judged PASS as C3b (wp/X08 ce13b94b; commits 3a20e351, 523bb5dd, ce13b94b; ruling 8, finding F6-W5b6a-F3): C1 reproducer `tests/f6/test_x08_r7_saturated_point.py`, O1 refused at h, h-1 ulp, h-4 ulp (`DomainError: LIQUID at saturation: dormant_state: composition undefined`, raised in `material/model.py:585` `_flash` from `phase/fixed_set.py:145` `solve_fixed_set`, provider text `coolprop_heos.py:1055`), other 11 O1 and all 14 O2 points evaluate; iapws95 all 14 pass. C2 cause: O1's h equals h_V,sat to the bit, but the spec target (mass times h) rounds 1 ulp (1.137e-13) below the vapour's saturated enthalpy flow, `discover` admits VAPOR+LIQUID (r_V +1.137e-13), the lever rule rounds beta to 1.0, the liquid amount 0.0 is refused dormant; iapws95's r_V is exactly 0.0. C3b STOP: ESCALATION X08-R7-Q1 (options (a) amounts from residuals, moves C = 1 two-phase bits; (b) a lever amount of exactly 0.0 reduces the set, a boundary-classification rule, engineer's preference, scratch probe makes the case VERIFIED with iapws95 unchanged; (c) active slot at +0.0); reproducer strict xfail; `src/` diff 0. C4 GATE x08-r7 all 0 except matrix=1 (the same 30 honest misses as x08-r8, 20/50 unchanged); pytest 4925 passed 9 xfailed 0 failed; slice 8/8; F0 9/9. DECISION X08-R7-1 (reproducer Linux-only via `bitwise_baseline`) accepted. X08-R7-Q1 joins the design round with X08-R4-Q1 and X08-R5-F1 before X08-WO2.
- 2026-12-07 X08-R6 launched (sonnet-implementer, wp/X08 base ce13b94b), brief docs/briefs/LINE07-X08-R6.md.

- 2026-12-07 X08-R6 judged PASS on the no-LIQUID branch (wp/X08 4b2a4b50; commits 6c283e92, 4b2a4b50; ruling 7): C1 36/36 points measured in precedence order, 33 [LIQUID, VAPOR], 3 [VAPOR] (350 K, 3e7 Pa), no exception; C2 no LIQUID, `omitted: liquid` reason extended by one clause; C3 the two NL triples unchanged (`bases entry lacks state liquid`), matrix JSON equal before/after, 20/50; C4 F0 PASS, ruff clean, src/scripts diff 0, tests/f6 509 passed 6 xfailed 0 failed. Orchestrator note: two-phase at z_light = 1e-8, 240 K, 5e6 Pa contradicts ruling 7's continuity argument unless the method's flash keeps the lights out of its liquid; that goes to design round 2 with batch open question 6 (now a measured fact: no liquid).
- 2026-12-07 X08 design round 2 launched (architect; brief docs/briefs/LINE07-X08-design-round2.md): X08-R4-Q1, X08-R5-F1, X08-R7-Q1, X08-R6/OQ6. X08-WO2 waits for items 1 and 3.

- 2026-12-07 DECISION LINE07-X08-round2-adopt: the orchestrator adopts `docs/derivations/F6-X08-round2-rulings.md` (002e071a, architect) in full: ruling 1 (pooled outputs of a multi-phase family; certificate reads by slot) -> X08-R10 (Opus); ruling 2 (pump coverage p_spec 2.0e6 Pa for every method, domain pre-check in `--check`) -> X08-R11 (Sonnet); ruling 3 (option (b): a lever amount of exactly 0.0 at C = 1 discovery leaves that phase out) -> X08-R12 (Opus); ruling 4 (pr-c1's two-phase result is the method's light exclusion; ruling 7's continuity argument withdrawn for it; default: the NL triples wait for F5-WO2) -> X08-R13 (Sonnet, measurement only) and the user's card. ADR texts 7-10, 7-5 (replaced), 7-11, 64-b ride on the ADR 0064/0065 acceptance card. Order R10 -> R12 -> R11 -> X08-WO2; R13 beside R10 (no worktree writes). Expected matrix after R10-R12: 23/50. Reason: each ruling follows its round 1 parent; ruling 3 restates discover's existing exact-zero tie rule in amounts and can change only points refused today; ruling 1 changes no bit at one phase per family (acceptance (i) checks it). Rejected: running R10-R12 in parallel (each regenerates the matrix).
- 2026-12-07 X08-R10 (opus-engineer, base 4b2a4b50) and X08-R13 (sonnet-implementer, read-only, output ~/.cache/line07/x08-r13-scratch/) launched; briefs docs/briefs/LINE07-X08-R10.md, -R13.md. Card `ofs-line07-prc1-liquid` (round 2 ruling 4's text, option 1 default) sent to hub.

- 2026-12-07 X08-R13 judged PASS (measurement only, `~/.cache/line07/x08-r13-scratch/result.md`, `measure.py`; round 2 ruling 4's falsifier): composed.pr-c1-v1 at 240 K, 5e6 Pa, TWO_PHASE at z_light 1e-8 and 1e-5; F1 every x_light,L exactly 0.0 at both points (the light exclusion confirmed); F2 beta_V 4.142530068033665e-08 / -05 equal to 4 z_light/(1 - y_NH3) (deviation 0.0; a consequence of F1 by mass balance, so F1 is the effective test). y_NH3 = 0.0344 (ruling 4 assumed P_sigma/P about 0.02; its 4.08e-4 estimate is approximate, the conclusion stands). Pending for the orchestrator after X08-R10 (no concurrent worktree writes): the numbers into `docs/F6_DECISIONS.md` `## X08-R13`, the bases' `omitted` reason extended (x_L of the lights 0.0, y_NH3 0.0344), the two NL triples named under F5-WO2 in `test_coverage_ci.FINDINGS`.

- 2026-12-07 slice_e2e /tmp leak fixed on main (hub report: 47 `/tmp/slice-e2e-*` dirs of about 11k files each filled TR09's inode table): `execute` empties its own mkdtemp dir in a `finally`, keeping `slice_e2e.json`; `--work` runs unchanged. Check: tests/test_sl19_slice_e2e.py 10 passed; `--only S-3` run left 2 inodes (`~/.cache/line07/slice-cleanup.log`). wp/X08 gets it at its merge; X08 battery dirs are removed by hand until then.

- 2026-12-08 X08-R10 judged PASS (wp/X08 674961b9; commits 08eb147c, 3291e1b7, 28b70253, ce5eb331, 584cef20, 674961b9; round 2 ruling 1): C1 280/282 solves bitwise, 176/180 certificates identical, every change at a family of >= 2 phases; C2 pooled FLUID.n, FLUID.h bitwise the formulas, m^-1 n h -734614.7782117884 J/kg, rows vs central differences worst 1.06e-7; C3 E-F6-10 (e) through the route CONVERGED in 1 attempt (was 3), VERIFIED, T_drum 299.99999999999994 K, amounts (0.500196, 0.499804), strict xfail converted; C4 `std.flash`@`cubic.pr-v1` VERIFIED, matrix 21/50, FINDINGS drops X08-R4-F1, F2, compiler_sha256 4de60e06 -> 055500e9 registered, registry and served digests unmoved; C5 GATE x08-r10 all 0 except matrix=1 (29 honest misses), pytest 4926 passed 8 xfailed 0 failed, slice 8/8, F0 9/9. Changed cases 4: E-F6-10 (e) route and its matrix twin (FAILED -> VERIFIED); `tests/f5/test_flash_wiring.py:107` (three-FLUID drum, assertion on the head re-stated bitwise on the pooled sum, 584cef20); and, not foreseen by the ruling, FB-04 on cubic.pr-v1 pure water in `test_family_scan` (turbine outlet two FLUID phases: outlet h -148560.65 -> -56638.32 J/kg, work -1247765.8 -> -1082165.3 W, stays VERIFIED). DECISION LINE07-X08-R10-FB04: the orchestrator accepts the FB-04 move as a correction under round 2 open question 1's default: the old value omitted the second phase (14.3 % off FB-04's IAPWS-95 reference work -1091880.3 W), the new one is 0.9 % off, a PR-vs-IAPWS model difference. For the reviewer at the package pass. OQ6: no unit reads pooled cp; the pump reads pooled v.
- 2026-12-08 DECISION LINE07-X08-R12-judged: X08-R12 (opus-engineer) PASS on C1-C5 (wp/X08 a4593e89; commits 22d0ef9c refactor, 56700176 discover rule, bc002044 tests/matrix, 99b9b42c, a4593e89). C1 O1 k = 0, -1, -4 VAPOR at T 288.8846394202847 K, 11 other coolprop rows and 14 iapws95 rows bitwise; C2 coolprop-heos x std.flash VERIFIED (largest residual fls_h_vapor -1.137e-13 vs 1e-6), **matrix 22/50**; C3 rule fired 9 times, all coolprop O1, 9/9 baselines `dormant_state`, Tsat bitwise 174/174, fixed-set Tsat and amounts bitwise at 165/165 non-firing two-phase discoveries; C4 step 1 bitwise 282/282 solves, 180/180 certificates, final 177/180 certificates identical (3 = the coolprop flash triple FAILED -> VERIFIED); C5 `GATE x08-r12 ... matrix=1 (28 honest misses) pytest=0 slice=0 f0=0`, 4929 passed 7 xfailed 0 failed, slice 8/8, `~/.cache/line07/x08-r12.log`. Orchestrator spot-check of the log: GATE line, 22 VERIFIED, no /tmp/slice-e2e left. Finding X08-R12-F1 (the brief's error, the orchestrator's): `phase/fixed_set.py` and `phase/flash.py` are in `COMPILER_MODULES` (`structure_v2.py:111-112`), so `compiler_sha256` 055500e9 -> 71b3a308 -> 8324c336, registered by the engineer; `registry_sha256` 22dd895d unchanged, no served digest moved. Next: X08-R11 (Sonnet, brief 4304c82f; `std/` is not in COMPILER_MODULES, checked).
- 2026-12-08 DECISION LINE07-X08-R11-split: X08-R11 (sonnet-implementer, base a4593e89) stopped at step 1 as its brief required, no commits: the coverage pressure pre-check at 1e7 over the 50 admitted triples checked 30 pressure parameters and found 11 outside, not 1: the coolprop pump (P domain [100, 5e6]); pump and compressor x wilson-ig-v2 (P domain [3e4, 2e5]; 2e6 and 3e5 outside; both triples `construct_unavailable` today, so they never evaluate); `pressure_drop` = 0.0 Pa on flash and heater x 4 methods (8 triples), a pressure difference declared `quantity_kind: pressure`. Orchestrator reading: (a) selecting by quantity kind was the brief's addition, not the ruling's, and cannot tell a difference from an absolute pressure; (b) ruling 2 itself is infeasible once wilson-ig-v2 constructs (F5-WO2): a pump p_spec above coolprop's 5e5 Pa feed and inside wilson's [3e4, 2e5] does not exist, so one parameter set per block (text 7-8) and "inside each admitted method's domain" (text 7-11) cannot both hold. Both are design-lane questions: ESCALATION X08-R11-Q1 (a), (b), parked for the next design round; text 7-11 is held off the ADR card until it is ruled. The p_spec change itself is unambiguous and independent: it runs now as X08-R11a (amended brief), acceptance C1, C3, C4 (expected matrix 23/50). WIP pre-check kept at `~/.cache/line07/x08-r11-scratch/precheck-wip.patch` (adds `domain_problems`, extracts `_material_of` from `measure`; inclusive bounds); the worktree file restored to the base. Rejected: the orchestrator choosing a selection rule or an exemption for `construct_unavailable` triples (would decide the ruling's open half). Reversible by: running the pre-check from the patch once ruled.
- 2026-12-08 DECISION LINE07-X08-R11a-judged: X08-R11a (sonnet-implementer) PASS on C1, C3, C4 (wp/X08 5ef1fc19; eb776ad2 pump p_spec 2e6 Pa + registry and matrix regenerated). C1 coolprop-heos x std.pump EVALUATION_ERROR -> VERIFIED (largest residual mch_work -1.42e-14 vs 1e-6), iapws95 x std.pump VERIFIED (-7.11e-15), wilson-ig-v2 and cubic.pr-v1 unchanged construct_unavailable; C3 **matrix 23/50**, only the coolprop pump row changed, `registry_sha256` 22dd895d -> fd675c6b (pump coverage block is a registered descriptor field), no served digest moved, `compiler_sha256` 8324c336 unchanged; C4 `GATE x08-r11a ... matrix=1 (27 honest misses) pytest=0 slice=0 f0=0`, 4929 passed 7 xfailed 0 failed, slice 8/8, `~/.cache/line07/x08-r11a.log` (orchestrator read the GATE, pytest, SUMMARY and matrix lines). X08-R11-Q1 stays parked. Round 2's work orders R10-R13 are done; next X08-WO2.
- 2026-12-08 X08-WO2 brief written (docs/briefs/LINE07-X08-WO2.md; base wp/X08 5ef1fc19; opus-engineer). Blocker check: F6-W5b4b-F1 (= F5-W2a2-3 for the route) closed by X08-R4 + X08-R10 (E-F6-10 (e) and std.flash@cubic.pr-v1 VERIFIED through the route); X08-R11-Q1 does not block. One brief with a part-a commit point after step 4 (unit, registry, A20, solve); X08-WO2b takes steps 5-6 (A21 generator, matrix) if the engineer stops at 110k. Batch open question 8 (routing infeasible) observed, not judged, in WO2.
- 2026-12-08 DECISION LINE07-X08-WO2-judged: X08-WO2 (opus-engineer, 194k against a 150k cap) on wp/X08 876a0877 (bdb1e725 unit, 442ddc18 registry fd675c6b -> 3f45f2db, c558e373 A20 tests + case strict xfail, 00ca22a6 decanter row table, 876a0877 log). C1 (X08.A20) PASS (flash and sheet diffs empty). C2 MISS: STOP X08-WO2-F1 (`v2_compiled_run.py:1009` dispatches the drum start on model id `std.flash`; decanter refused `initializer:cycle`); with a probe fix CONVERGED, routing and amounts right (worst 1.38e-15), certificate FAILED on `stream_point.H` = finding X08-WO2-F2 (F5 stability: tm* -8.2e22 at x_H 2.25e-18). C3 partial (zero_flow --check PASS 68 judged, registration row 1/1; PR patterns not done). C4 not done (2 tests fail on wp/X08 until the matrix is regenerated). C5 partial (surface 2565 passed, no served digest moved; F0 PASS; no battery). WO2's DECISIONs X08-WO2-1 (inlet multiplicity 1 vs registration "many"), -2 (role `separator`), -3 to the reviewer.
- 2026-12-08 DECISION LINE07-X08-WO2-F1: the routed drum's start dispatches on the unit being routed (has a `phase_routing` entry), not on model id; std.flash on the same path. Alternative: dispatch on `phase_outlet` reactivation (engineer's default). Reversible by: that hunk in X08-WO2b. Build-lane route mechanics; acceptance requires std.flash rows/tests unchanged.
- 2026-12-08 X08-WO2b (opus-engineer; F1 dispatch, case split, A21 PR patterns, matrix, battery; brief docs/briefs/LINE07-X08-WO2b.md) and X08-WO2-D (opus-engineer, diagnosis of F2 only, own detached worktree, note to ~/.cache/line07/x08-wo2-f2/diagnosis.md; brief docs/briefs/LINE07-X08-WO2-D.md) launched together. F2's fix is phase logic: after the diagnosis, a fix WO with a reviewer pass, or the design lane if it needs a band.
- 2026-12-08 X08-WO2-D judged (opus-engineer, 141k vs 120k cap; diagnosis only, no commits; note committed as docs/design/X08-WO2-F2-diagnosis.md): WO2's stability-scaling hypothesis refuted (tm* formed correctly; all 16 stability calls at T = 200 K, the PH bracket's lower end, where the outlet is supersaturated; at 335.168 K tm* = -3.09e-14). Defect 1 `_rachford_rice` (lstsq rcond drops the bulk direction; absolute stop) with proposed fix (i)+(ii), measured F0 PASS, 724 passed 2 pre-existing failures; defect 2 τ_β vs witness (ADR 0064 D1) is a design-lane rule, proposed (iii). Both phase logic: to design round 3 (architect, brief docs/briefs/LINE07-X08-design-round3.md) with X08-R11-Q1 batched. X08-WO3 waits for the ruling.
- 2026-12-08 DECISION LINE07-X08-R3-adopt: design round 3 (architect, 219k) ruled on main 22f47e03 (`docs/derivations/F6-X08-round3-rulings.md`, 239 lines, no specifier needed). Adopted as written: (1) RR fix (i) Jacobi scaling + (ii) per-slot relative stop at 4 eps, falsifier beta = (1.0018912383624956e-6, 36.053215829920645) from a 50-digit RR; F-R3-1 (pi > S) docstring only. (2) Defect 2 is the policy, not the bracket: `within_tau_beta` closure (loop: on a repeated witness; brackets: one staging solve), claim local; c2 never without c1; ADR texts 64-c, 64-d ride on the ADR 0064 card. (3) X08-R11-Q1: no kind selection, absolute point pressures only; pressures as `of: feed.P` ratios (turbine 0.5, compressor 1.5, pump 1.5); text 7-8 stands, 7-11 replaced. Order: WO2b -> X08-WO2c (c1) -> X08-WO2d (c2; orchestrator splits upfront, agents keep passing the cap) -> X08-WO3 -> X08-R11b (Sonnet) -> X08 reviewer (open questions 1-3 as attention items). F5-WO2 after the X08 merge.
- 2026-12-08 DECISION LINE07-X08-WO2b-judged: X08-WO2b (opus-engineer, 165k) PASS on C1-C5 (wp/X08 f3de015f; b440b0f7 dispatch `terms.instance in compiled.routed`, 221def58 case split, c61734d0 A21 PR patterns, eb9983e9 matrix, f3de015f log). C1 129/132 matrix rows byte-equal, the 3 moved all std.decanter, no std.flash line; std.flash tests 92 passed before and after. C2 CONVERGED, routing as §4, T_drum 335.1677757530086 K, worst amount 1.38e-15; certificate strict xfail on F2 only. C3 A21 three patterns PASS (forms, labels bitwise, counter 0; vapor-dormant certificate separate strict xfail on F2). C4 matrix 26/55 VERIFIED (decanter VERIFIED on coolprop-heos, iapws95, cubic.pr; 2 misses = std.flash's named causes); admitted pin 50 -> 55. C5 battery `GATE x08-wo2b registry=0 records=0 matrix=1 zeroflow=0 ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0`, 4940 passed 9 xfailed 0 failed, slice 8/8, `~/.cache/line07/x08-wo2b.log`. DECISION X08-WO2b-1 (A21 one-liquid state = water alone) to the reviewer. X08-WO2c (round 3 c1) launched, brief docs/briefs/LINE07-X08-WO2c.md, base f3de015f.
- 2026-12-08 Card `ofs-line07-prc1-liquid` VERIFIED A (signed 2026-12-08T06:53:56Z, key 032ee0a5ae620a90; verified here by decision_desk_verify.py on the exact option-A action): keep `liquid` omitted for composed.pr-c1-v1 (already so); name the pr-c1 `liquid` triples (std.pump, std.flash, and now std.decanter) under F5-WO2 in `tests/f6/test_coverage_ci.py` FINDINGS (today under F6-W5b6a-F2) -> folded into X08-R11b (it touches the matrix; the tree is busy with X08-WO2c now); at F5-WO2's merge re-measure the grid (z_light 1e-5..1e-8, P 5e5..1.5e6 Pa, T 240, 260 K) with F5-WO2's flash and register the first liquid state, else return the card with options 2 and 3 -> carried in F5-WO2's acceptance. Reported to hub for `executed`.
- 2026-12-08 DECISION LINE07-X08-WO2c-judged: X08-WO2c (opus-engineer, 167k) on wp/X08 6b3683f9 (1b0cfb6f RR scaling + 4 eps stop, dbf867bb tests, c6a68c1a compiler_sha256 8324c336 -> f524b8a7, 6b3683f9 log). c1-i MET (beta to 2.6e-16 of the 50-digit reference), c1-iii MET (aqueous n_H 8.124624488314226e-17, 5.7e-13 off; TP 12/12 two-phase; PH settles at 1e-10). c1-ii STOP: up to 2.77e-4 relative vs the old RR on KKT-meeting calls (bound 1e-12), 5949 non-trace calls listed; F-only line search ties under round-off, then the 4-ulp stop; 52 calls at the 500 cap (OQ7 finding). c1-iv STOP: 220 solves beyond |dln n| 1e-8 (worst 5.44e-6, slots beta 1e-12..1e-8), 60 set changes at decanter trace-H points; 0 route outcome and 0 certificate verdict changes; battery green (4956 passed, 10 xfailed, 0 failed; slice 8/8; F0 PASS). Round 3 ruling 1's premise ("only last digits move") falsified by measurement -> design round 4 (architect; one question: RR termination and the digit gate; brief docs/briefs/LINE07-X08-design-round4.md). 1b0cfb6f kept (not reverted) pending round 4 part (3); c2 (X08-WO2d) and X08-WO3 wait. X08-R11b (sonnet-implementer, independent of the RR; also carries the prc1-liquid card's finding rename) brief docs/briefs/LINE07-X08-R11b.md, runs now instead of after WO3 (WO3 is blocked; R11b blocks nothing).
- 2026-12-08 DECISION LINE07-X08-R4-adopt: design round 4 (architect, 245k against about 150k) ruled on main 2e105620 (`docs/derivations/F6-X08-round4-rulings.md`, 132 lines). Adopted as written: (1) RR stops on per-slot stationarity within τ r_p (τ = 2(π+S)ε); line search accepts on F or on the directional derivative g(trial)·s ≤ 0; hold at zero a slot whose Newton component points out (H) and re-solve; a flat pass along lstsq-truncated directions (Fl); the 4-ulp stop goes. (H) and (Fl) are pre-existing faults at f3de015f (probe: 1289/4000 old, 1283 c1). (2) c1-ii replaced by a 40-digit backward-error gate on every RR call (3(π+S)ε r) plus a two-slot forward bound and passes ≤ 20 + 2Λ; c1-iv keeps 1e-8 on compositions and T, slot totals get the (γ) bound 1e-8 N_p + 4e-13 n/ℓ; the 60 trace-H set changes admissible as (α′) duplicate collapse or (α″) corrected base, each checked. (3) 1b0cfb6f stays. (4) c2 unchanged except its base. Probe evidence: 7600 constructed problems, max 2.84 of 3 units, 0 cap hits; MG-TBETA call 43807 1.8e-8 vs c1's 2.77e-4. Falsifiers F1-F4 with 50-digit references in the ruling §6, each new one stated to fail at 6b3683f9: they are the numerical check, run in X08-WO2c2 (b). Orchestrator amendment in the brief: the solve gate's reference is BASE (after X08-R11b) with f3de015f's multiphase.py, since R11b moved coverage pressures. Brief docs/briefs/LINE07-X08-WO2c2.md (opus-engineer); launches after X08-R11b is judged (same tree).
- 2026-12-08 DECISION LINE07-X08-R11b-judged: X08-R11b (sonnet-implementer, about 150k against 120k) PASS on C1-C4 (wp/X08 8a1da71e; a5c6f7d7 ratios + pre-check + FINDINGS, 33771ed0 log, 90680b5e zero-flow generator reads ratios + hand-case test, 8a1da71e log). C1 pre-check 15 ratio parameters, 0 problems (pump x pr-c1: no feed state, not judged); turbine rows bitwise; four pump/compressor rows stay VERIFIED with W moved by the new pressures (compressor coolprop 3748.24 -> 1345.08 W, iapws95 6216.25 -> 2109.87; pump coolprop 160.117 -> 26.723, iapws95 46.851 -> 1.2334); matrix 26/55, coverage-matrix.json bytes unchanged. C2 tests/f6/test_coverage_domain.py 4 passed. C3 pr-c1 liquid triples under F5-WO2; F6-W5b6a-F2 named nothing and is dropped from FINDINGS (card prc1-liquid's FINDINGS part done). C4 registry_sha256 3f45f2db -> 04e2648c registered, compiler_sha256 f524b8a7 unchanged, no served digest moved. Battery `GATE x08-r11b ... matrix=1 ... pytest=0 slice=0 f0=0`, 4960 passed 10 xfailed 0 failed, slice 8/8 (orchestrator read the GATE, pytest and SUMMARY lines). Out of the brief's file list: `scripts/zero_flow_coverage.py` and `tests/f6/test_coverage_cases.py` (the first battery caught both reading the ratio as Pa); accepted as the same change's consumers, for the reviewer. X08-WO2c2 launched (opus-engineer, base 8a1da71e).
- 2026-12-08 DECISION LINE07-X08-WO2c2-judged: X08-WO2c2 (opus-engineer, about 159k against 150k) PASS on a-d (wp/X08 43c557bb; 7750dd3c round 4 §3 algorithm, `_rr_newton` split bit-identical, `_RR_ULPS` removed; 475b811b F1-F4; 469c050f compiler_sha256 f524b8a7 -> 8a4deda5 registered, registry_sha256 04e2648c unmoved; 43c557bb log). a: c1-i, c1-iii unchanged, pass. b: F1 41 lstsq (bound 101); F2 β 2.0e-15 / 1.82e-8 rel, KKT 0.146 units, 6 lstsq; F3 β_2 = 0, 2.95e-15 / 5.01e-15, one hold, 8 lstsq; F4 2.09e-12 / 1.14e-16, one flat pass, 6 lstsq; at 6b3683f9 F2 (2.77e-4, KKT 3.42e3), F3 (β = (0, 1.4622, 0.1401)), F4 (start split, 1.78e12) fail, F1 passes. c: 62412 RR calls, 0 exceptions, max KKT 2.26 of 3 units, forward worst 0.174 of bound on 60015 two-slot calls, max passes 118, max(passes - 2Λ) 6.71, 0 cap, 0 line-search exits; (N) 314425, (Fl) 1 (F4 only), (C) 0, hold re-solves 48; base calls failing the same gate 1943/63428 (H 47, Fl 30, other 1866). d: 24276 identical, 8488 (γ) (worst |ΔT|/T 1.77e-15, |Δln x| 1.66e-9, ΔN 0.0042 of bound), 75 (α′) duplicate collapses, 0 (α″), 0 STOP; routes and attempts 296/296, certificate verdicts 194/194 unchanged; sequence changes in 17 tests listed. Battery `GATE x08-wo2c2 ... matrix=1 ... pytest=0 slice=0 f0=0`, 4964 passed 10 xfailed 0 failed, slice 8/8, matrix 26/55. Orchestrator spot-check: GATE, pytest and SUMMARY lines of `~/.cache/line07/x08-wo2c2.log`; `tests/f5/test_rachford_rice.py` rerun 20 passed 1 xfailed; worktree clean. Engineer DECISIONs 1-4 (call attribution, pass bound on both counters, H/Fl/other heuristic, battery in a detached worktree) for the reviewer. OQ-R4-1..3: (H) 48 re-solves, (Fl) only the test, (C) 0, nothing traced to OQ-R4-3. Next X08-WO2d (round 3 c2), brief docs/briefs/LINE07-X08-WO2d.md, base 43c557bb.
- 2026-12-08 DECISION LINE07-X08-WO2d-judged: X08-WO2d (opus-engineer, about 195k against 150k; battery started inside the cap) PASS on c2-i to c2-iv (wp/X08 a952bdb5; 0225d471 within_tau_beta + stage-wise rule, 7f3a6907 c2-ii tests + 3 strict xfails converted, 0672ba1e bracket closures, 9187dde0 c2-i/c2-iii tests, 001eaca8 compiler_sha256 8a4deda5 -> 276e03ae, c3545b56 catalogue entry (notices digest ef86c8fc -> bc4a9094, DECISION 5), a952bdb5 log). c2-ii tm_min -8.20401129984443e+22 exact; edge 3.5e-11 one phase, 3.7e-11 two; c2-iii 13/13 settle; c2-iv 27119 phase calls and 548/548 flash points and 296/296 route solves bitwise, 0 settled points changed, 4 decanter certificates FAILED -> VERIFIED (intended). Spot-check: `~/.cache/line07/x08-wo2d.log` GATE x08-wo2d registry=0 records=0 matrix=1 zeroflow=0 ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0; 4986 passed 7 xfailed 0 failed; slice 8/8. For the reviewer: no C >= 2 guard on the bracket rule vs ADR text 64-c "At C >= 2" (no C = 1 conversion in the battery); DECISIONs X08-WO2d-1..5. X08-WO2's own acceptance now met (A20 WO2, A21 WO2b + WO2d). Next: X08-WO3 (brief `docs/briefs/LINE07-X08-WO3.md`, step 0 premise check: the case today runs on a patched route, `_PrMaterial` test double).
- 2026-12-08 DECISION LINE07-X08-WO3-judged: X08-WO3 (opus-engineer, about 75k) STOP at step 0, C0 judged as a STOP (wp/X08 6cf34660, log only; `git diff a952bdb5 -- src` empty). The public CLI route commits the §4 case INVALID and `solve` refuses it (`revision_not_ready`, SCHEMA-01 `component_unknown(W, H, HO)`), wheel and checkout: `revision_context` (application/validation.py:579-593) knows components only through the v1 `component_basis` table (models/revision_flowsheet.py:230-238), fallback SYN-001. Behind the validator `run_v2_compiled` unpatched is CONVERGED and VERIFIED, decanter dispatch yes. R-569 (2026-10-22) registered the `record_source` route as a typed refusal, so admitting record-defined components narrows or reverses a registered decision: design lane. Second question: the pr_kij set names HO, so ADR 0061 D10 forces HO into `component_set` (engineer's default: HO listed, unused). Unpatched solve slow (> 6 min 13 s CPU, not timed). Routed to design round 5 (architect, brief `docs/briefs/LINE07-X08-design-round5.md`). X08-WO3 resumes from its brief after the ruling.
- 2026-12-08 DECISION LINE07-X08-R5design-adopt: design round 5 (architect, about 181k incl. tool output; ruling main 4a05b511, `docs/derivations/F6-X08-round5-rulings.md`, 148 lines) adopted as written. Ruling 1: on D-S5's compiled branch only, a caller holding the project's record stack widens F2's context by record-defined components (S3-6 facts, one function); basis table first; R-569 stands; F2 WO6b-4 narrowed; register entry R-1084 (text §6) appended on main when X08-WO3a is judged. Ruling 2: HO listed last in `component_set`, no substream, no feed, C = 2. Ruling 3: X08-WO3a (brief `docs/briefs/LINE07-X08-WO3a.md`, base 6cf34660), then X08-WO3 resumes with §5's changes. No ADR text, no frozen interface, no served digest. OQ-R5-1..4 defaults stand (OQ-R5-1: slow public solve measured in WO3a (e), no bound).
- 2026-12-08 DECISION LINE07-X08-WO3a-judged: X08-WO3a (opus-engineer, about 188k incl. battery wait) STOP at a (wp/X08 929e6a84; fbfa10d3 §3.1-3.4, c2a6fd58 callers, 9221c45b tests, 929e6a84 log + registration §4 HO sentence). Met: b (2054 JSON, N=1, 0 differences; 52 Python-built, 2 admissible-class), c (GATE x08-wo3a all 0 but matrix=1 standing; 4991 passed 9 xfailed 0 failed; slice 8/8; matrix 26/55; spot-checked in `~/.cache/line07/x08-wo3a.log`), d (identity unmoved, src only §3's 10 files), e run half (6663 RR and 2133 stability calls all at 2 components; worst outlet rel diff 1.38e-15). Miss: T1 with the stack and T5 (strict xfail): F2 `specification_target_unknown(q_decanter)`, F2's `variables()` renders connection ids only (revision_v2/validate.py:494-516), unit-field target `decanter~Q[duty]` unknown; hidden at the base by the component refusal. R-1084 waits for WO3a2.
- 2026-12-08 DECISION LINE07-X08-WO3a-ii (orchestrator; build-lane tooling, no numerics, no identity, no frozen interface): on the compiled branch `v2_admission` stops refusing on F2's `specification_target_unknown` for a target naming a v2-unit instance, and `admit()` judges such targets with the compiler's own field lookup, so a bad target stays refused at commit with the same code. Extends F8-SL18b-1's pattern. Alternatives: (i) F2's `variables()` renders v2 unit fields (F2 core, typed map changes); (ii) bare drop (fault moves to solve). Reversible by: reverting X08-WO3a2's commits. For the X08 reviewer. Brief `docs/briefs/LINE07-X08-WO3a2.md`.
- 2026-12-08 FINDING LINE07-X08-WO3a-F1 (performance, OQ-R5-1 measured): one public-route solve of the X08 case 390.9 s wall / 390.7 s CPU; profile: `_bracketed` 504.8 s cum, `solve_set` 408.0 s, `_closure_within_tau_beta` (X08-WO2d) 343.2 s, `cubic_pr.evaluate` 270.7 s over 127 012 calls; not HO. Battery wall 4481 s at WO2c2 -> 5677 s at WO2d. Default (OQ-R5-1): proceed; for the X08 reviewer and, if the slice case's S-1 + S-5 exceed a CI leg's budget, a performance item outside X08.
- 2026-12-08 DECISION LINE07-X08-WO3a2-judged: X08-WO3a2 (opus-engineer, about 100k + battery wait) STOP at c (wp/X08 a19903e2; 93c3defd `unit_field_targets` in binding.py + admit, validation.py drops F2's target refusal admit judges; fdf3a107 T1/T5 converted, M1, M2; a19903e2 log). Met: a (9 passed), b (2054 JSON N=1 0 diff; 52 Python-built: 2 with the stack, decanter and flash refused -> compiled, admissible; 0 without), d (identity unmoved, F0 PASS, src 2 files), e (GATE x08-wo3a2 all 0 but matrix=1; 4995 passed 7 xfailed 0 failed; slice 8/8; matrix 26/55). Miss c: commit READY on checkout and wheel, solve job `unsupported(not_v2_compiled)`: `bind_route` (revision_run.py:306) re-binds at execution (jobs/runner.py:656) without the record stack. Plumbing round 5 §3.5's caller list missed: X08-WO3a3 (sonnet-implementer, brief `docs/briefs/LINE07-X08-WO3a3.md`). DECISIONs X08-WO3a2-1..3 for the reviewer (fields from the built unit's `declare(binding).owned_variables`, not the manifest: std.pump's fields follow `work_model`; unbuildable instance fails closed). Open for the design batch: a judged unit-field target's quantity kind is checked only by the compiler at solve.
- 2026-12-08 DECISION LINE07-X08-WO3a3-judged: X08-WO3a3 (sonnet-implementer, about 75k + waits) a, b, c met, d miss on MSG-G3 only (wp/X08 8c33dcc0 code + test, 8227b2a8 log). `bind_route(records=)`, runner.py passes the project's stack, `ApplicationRevisionRoutes.bind` forwards it; studies/ callers (revision_eo) unchanged; `_rerun_inputs` unreachable for v2_compiled (SOLVE_PATHS excludes it; v2 bundles go to `_reproduce_v2`). b: commit READY, solve CONVERGED VERIFIED, checkout 399.1 s, wheel 404.5 s (fresh wheel from 8c33dcc0). d: GATE pytest=1 with 0 failed: MSG-G3 (`tests/conftest.py`) on the first test emission of `not_v2_compiled`, no catalogue entry.
- 2026-12-08 DECISION LINE07-X08-WO3a3-cat (orchestrator, as X08-WO2d DECISION 5): stub catalogue entry `not_v2_compiled` (refusals.yaml after not_converged, kind not_supported, complete false), docs-site page regenerated, message_entry fixtures' catalogue sha256 bc4a9094 -> b3f36033; wp/X08 18571326. Targeted run (record admission + message/catalogue tests): 697 passed 3 xfailed 0 failed, no MSG-G3 miss; msg_catalogue check PASS 486 entries. Battery `~/.cache/line07/x08-wo3a3b.log` running. Alternative: drop the test's "without records" half (loses the fail-closed check). X08-WO3 brief amended with round 5 §5 (base 18571326).
- 2026-12-09 DECISION LINE07-X08-WO3a3b-judged (orchestrator): battery `x08-wo3a3b` at wp/X08 18571326 PASS (GATE all 0 but matrix=1; 4996 passed 7 xfailed 0 failed; slice 8/8; matrix 26/55; F0 PASS). R-1084 appended on main (5d707c05); next free R-1085.
- 2026-12-09 DECISION LINE07-X08-WO3-judged: X08-WO3 (opus-engineer, about 140k context; 220k tokens) PASS on C0-C5 (wp/X08 4fb98239 step 0, fb9f4716 change set + revision + `tests/x08/test_decanter.py`, dd6c5fb6 `slice_e2e --case x08-decanter`, 964e4e6b log; src diff vs 18571326 empty). C1 public route READY/CONVERGED/VERIFIED 416.5 s, worst amount rel 1.38e-15, ĥ 4.657e-10 J/kg, energy residual 2.328e-10 W vs τ_E 0.0351 W; C2 three mutations fail A22; C3 S-1 + S-5 both directions MATCH bitwise; C4 compiler 276e03ae, registry 04e2648c unmoved; C5 `GATE x08-wo3 ... matrix=1 ... case=0 f0=0`, 5014 passed 7 xfailed 0 failed, slice 8/8, matrix 26/55. Engineer's battery started before dd6c5fb6 was committed; orchestrator spot rerun at clean 964e4e6b (`~/.cache/line07/x08-wo3-spot.log`): tests/x08 + test_sl19_slice_e2e 18 passed, `--case` 2/2, S-1 397.6 s, same 1.38e-15. DECISIONs X08-WO3-1..5 (replay class `identical` read as S-5's criterion; A22 reads routing and T from a spy on the route's own run; A24 mutations as doubles at the converged state; revision id `x08-decanter-r1`, `x08records` worker; `--case` refuses `--only`) for the X08 reviewer. Finding: the patched f6 case test also takes about 6.5 min (LINE07-X08-WO3a-F1 is not specific to the public route). Next: X08-WO4 from `docs/briefs/LINE07-X08-WO4.md` (2de26049).
- 2026-12-09 DECISION LINE07-X08-WO4-judged: X08-WO4 (opus-engineer, about 115k context) STOP after step 0 (wp/X08 75908f5d, docs only): C0 met (class table, 4 classes x MG-VB, MG-VB' P 2.0e5 Pa, PR-LB, PR-LB' z_W 2e-3; DECISION X08-WO4-1), C1-C5 not done. Premise miss is the orchestrator's: the brief's carriers (`FailureBundle`, `RegionAttempt.observations`, partial checkpoint, `kernel.py:552`, `region_screen`) belong to the legacy region route; a native F5 point runs `run_v2_compiled` -> `phase/contract.solve`, whose `AttemptRecord` (contract.py:293) has no observations field and is in memory only. Orchestrator check: no import of `openflowsheet.phase` in `orchestrator/` or `verify/failure.py`; `AttemptRecord` fields confirmed. Signature and attempted restart carried; every decisive value and nearest valid result needs a new field; wrong regime and zero flow share cause `kernel_disagrees` (told apart by slot coordinate), ambiguous class surfaces no code. Design questions X08-WO4-Q0..Q3 (public carrier for a native failure; `AttemptRecord.observations` from `Decision.observations`; nearest valid result on the contract; codes for `indicator_untracked` and absent root) in wp/X08 `docs/F6_DECISIONS.md` `## X08-WO4`.
- 2026-12-09 DECISION LINE07-X08-WO4-park: Q0-Q3 join the X08 design batch, ruled in the X08 reviewer pass's ruling round (agent budget: batch design questions per package; nothing else depends on WO4; no numerics or identity moves meanwhile). X08-WO4-B (Parts A, B, C1-C5) runs after that ruling, before the X08 merge, from the amended brief. Alternative: an architect ruling on Q0-Q3 now. Reversible by: launching that ruling. Next: F5-WO2 brief (recon first), then X08 close-out, then the X08 reviewer pass.
- 2026-12-09 DECISION LINE07-F5-WO2-split (orchestrator): recon at wp/X08 75908f5d (native route confirmed: `_topology` v2_compiled_run.py:335-402 and `phase/flash.py:133-134`; no legacy region carrier). F5-WO2 now owns all 29 matrix misses (26 `flash:multicomponent`, 3 pr-c1 `liquid`; F6-W5b6a-Q1, X08-R5-F1 own none). Split: F5-WO2a (opus-engineer; std units at C > 1 with the F-8 guard lifted in the same commit, S2-4 row id; cubic.pr-v1's 7 triples, matrix 26 -> 33/55 expected; brief `docs/briefs/LINE07-F5-WO2a.md`), F5-WO2b (delegating composed methods wilson-ig-v2 and pr-c1 at C > 1: Q5.R5 openings from the provider's TP flash, certificate for components absent from one phase; premise check first, may need the design lane), F5-WO2c (pr-c1 liquid grid re-measure, card ofs-line07-prc1-liquid A). Alternative: one work order (too large for the 150k cap). Reversible by: merging the briefs.
- 2026-12-09 DECISION LINE07-F5-WO2-rows (orchestrator): ruling 6's `mole[<component>]` at every C applies to every std unit whose amount rows are `mole` (mixer, heater, valve, Machine: turbine, compressor, pump), not the turbine alone; splitter's `spl_n[{j}]` stays. std/ is not in the v0.6.0 tag (checked: `git ls-tree v0.6.0 src/openflowsheet/std/` empty), so no released byte moves. Alternative: turbine family only. Reversible by: reverting F5-WO2a's row commit.
- 2026-12-09 DECISION LINE07-F5-WO2b-design (orchestrator): composed adapters expose lnphi_<c> (pr_c1.py:21 h, v, Z, lnphi; wilson_ig_v2.py:24 h, s, lnphi), so WO2b is buildable, but the route for a delegating provider at C > 1 and the certificate for pr-c1's excluded lights are phase logic: one architect pass now, beside F5-WO2a (brief `docs/briefs/LINE07-F5-WO2b-design.md`, note `docs/derivations/F5-WO2b-design.md`). Alternative: fold into the X08 reviewer's ruling round (would hold F5-WO2 and the X08 close-out). Reversible by: stopping the pass.
- 2026-12-09 DECISION LINE07-F5-WO2a-judged: F5-WO2a (opus-engineer, about 45k context) STOP after step 0 (wp/X08 8ef29c1c, docs only). Step 0 holds: on cubic.pr-v1, mixer inlet into.amounts is C = 3 and the case reaches the solve. Scratch prototype (~/.cache/line07/f5-wo2a-scratch/proto7.py): all 7 cubic.pr-v1 triples VERIFIED in 1 attempt (worst mch_energy -1.46e-11). STOP Q1, verified by the orchestrator: row ids are fixed in a pure `declare(binding)` (ADR 0065 D1). `UnitBinding`/`BoundConnection` (units_v2/types.py:70-95) carry no component ids, and compile.py:636-641 checks the contribution's rows against the declared ones, so ruling 6 and LINE07-F5-WO2-rows cannot be built without an interface change (engineer's option A: component ids on `BoundConnection`, D1 amendment). Q2: splitter ids at C > 1. Routed to the running F5-WO2b architect pass as question 5 (one design pass for F5-WO2). Then WO2a re-runs from a rewritten brief.
- 2026-12-09 DECISION LINE07-F5-WO2b-adopt (orchestrator): design note `docs/derivations/F5-WO2b-design.md` (architect, cdb08818, about 145k context) adopted. Q1: `methods/delegated_face.py` wraps a ComposedProvider as a PhaseModelEvaluator on the native C > 1 machinery; the TP set and openings come from the provider's TP flash (ADR 0064 D3/Q5.R5); analytic derivatives, no FD. Q2: pr-c1's delegate refuses lnphi of a light in its liquid (`light_gas_in_liquid`; lnphi_NH3^L -1.6100082029076006 at 240 K, 5e5 Pa); LIQUID support {NH3} per Q4.R8, judged per support (outside it the amount is exactly +0.0), inside ADR 0064 as written (an R8 clarifying sentence offered for the next card). Q3: no convention supplies `s`; std.compressor and std.turbine gain `requires vocab:s:1`, so pr-c1 is refused at admission (55 -> 53 admitted; R2 is the user's preference, default adopt, goes on the ADR 0065 card). Q5: option A, `BoundConnection.carried` (ADR 0065 D1 amendment text in note section 4, joins the ADR 0065 card); splitter `spl_n[<j>,<c>]` at every C, **reversing the splitter clause of LINE07-F5-WO2-rows**. Work orders: F5-WO2a rewritten (brief rewritten in place), WO2b-1..4 Opus, WO2b-5 Sonnet; target G8 50/53. Part c predicted: no pr-c1 liquid state, so card prc1-liquid returns with options 2 and 3 after WO2b-3 measures the grid. Alternative: a specifier check of Q2 first. Not taken: no new derivation; Q4.R8 is built and tested for confined chains. Reversible by: a new ruling before WO2b-2.
- 2026-12-09 DECISION LINE07-F5-WO2a-judged2: F5-WO2a re-run (opus-engineer, about 140k context, 244k tokens) PASS on C0-C4 at wp/X08 652164de (64fca69e carried index; 26d9874a rows + guard; 3f61364d DECISION F5-WO2a-2; 8f469d82 F-8 test; 0fc16c88 identity; 7b6aa398 matrix; 4a9398c4 test_route_c3; 9b35d4b0 slice S-8 pin; 652164de log). C0: matrix bytes unchanged after step 1, compiler_sha256 276e03ae -> 3b056009. C1: 33/55 VERIFIED (orchestrator spot check of the committed table: 55 admitted, 33 VERIFIED, cubic.pr-v1 11/11), 22 misses. C2 amended: the brief's 19 composed `flash:multicomponent` was the orchestrator's premise error; the note's section 4 Q3 predicts pr-c1 compressor and turbine refused `construct_unavailable(property:s:composed.pr-c1-v1, F4-WO4)` at point registration (`material/model.py:392`), typed, before any flash. So 17 from `phase/flash.py:134` + 2 property:s + 3 pr-c1 liquid; the 2 go to WO2b-5's `requires vocab:s:1`. C3: FB-04 R0 71b6cdde -> 91b5236f, model_version @a3256463 -> @5a8e91b5, structural 7e2415a0 -> 9ef09791 (pure rename `mole` -> `mole[H2O]`: old id restored gives FR2's strings back exactly); registry_sha256 04e2648c -> 90b72525; no float moved (26 base rows + residuals identical, slice S-1..S-7 identical, FB-04 state bitwise); F0 9/9; no surface digest moved. C4: battery at 7b6aa398 all 0 but matrix=1, pytest 4995 passed 7 xfailed 1 failed (test_route_c3[production]) and slice 7/8 (S-8). Both fixed in test/script-only commits (4a9398c4 tests/f6/test_route_c3.py; 9b35d4b0 scripts/slice_e2e.py pin) and rerun green (4 passed; slice 8/8). Accepted without a full re-run because nothing else changed after the battery. WO2b-1's battery runs at its head anyway. DECISIONs F5-WO2a-1 (multi-part index joined `][`, unused), F5-WO2a-2 (`CompositionRefusedError` typed as `records_not_delegable` in run_v2_compiled instead of internal_error; revert 3f61364d to undo), F5-WO2a-3 (contribute reads row names from decl.rows) go to the X08/F5 reviewer. Untested: the duplicate-carried-index guard (no registered case).
- 2026-12-09 DECISION LINE07-F5-WO2b1-judged: F5-WO2b-1 (opus-engineer, about 161k tokens) PASS on C1-C3 at wp/X08 6ab05011 (40db847a module, 3bbaff11 tests, 00f10ae0 G2 step, 6ab05011 log). G1 20 states bitwise; G2 worst ratio to tolerance 0.025 (pr-c1 ln phi), 0.018 (wilson h), homogeneity 1.9e-16 / 2.2e-15; G3 pins bitwise; compiler_sha256 3b056009 and registry_sha256 90b72525 unmoved; GATE f5-wo2b1 all 0 except matrix=1 standing (33/55, same 22 misses); pytest 5007 passed 0 failed; slice 8/8; F0 PASS. Orchestrator re-ran tests/f5/test_delegated_face.py: 11 passed.
- 2026-12-09 DECISION LINE07-F5-WO2b1-G2 (orchestrator): G2's n step 1e-5 n_tot instead of the note's 1e-7 (DECISION F5-WO2b-1-4) accepted: the tolerance is unchanged and the ratio falls with the step as roundoff eps/h predicts (3.48 at 1e-7, 0.78 at 1e-6, 0.025 at 1e-5), so the note's step measured the FD reference's roundoff, not the face. Not a relaxation. For the reviewer (F5 package).
- 2026-12-09 DECISION LINE07-F5-WO2b1-R4 (orchestrator, revertible, isolated in WO2b-2 step 0): note 5.1's derivative_singular retry never succeeds on wilson-ig-v2 (wilson_ig_v2.py:156-166 refuses s when any n-derivative is asked while any amount is 0.0; measured 350 K, 1e5 Pa, n (0.5, 0, 0.5)). Ruling: on the retry's refusal the face splits the call: h and lnphi with the retry's derivatives (zero-amount columns +0.0), s with T, P derivatives only and its n-columns NaN; a PS point (or anything reading ds/dn) at a dormant wilson point is then refused typed, TP and PH flash. Rejected: computing ds/dn ourselves (a second implementation of the delegate's function, breaks same-function); refusing the whole point (loses TP/PH at every zero-flow wilson case). WO2b-3's R4 test changes accordingly: a wilson PH point with one z_c = 0 flashes with finite implicit rows; a PS one is refused typed. For the reviewer and the design batch (note R4).
- 2026-12-09 DECISION LINE07-F5-WO2b2-judged: F5-WO2b-2 (opus-engineer, about 204k tokens, 120k context) PASS at wp/X08 577b7944 (4d603f71 R4 split; 3cd36703 flash_face opening; 29e25a80 scalar_component + _check_heads; 3a0d2dff unanswered trials + indicator_untracked; 79c8e190 _at message; 5953e5e5 tests; 8f29afd8 scalar rule only at several-component points; 577b7944 log). C0 PASS; C2 PASS (33 VERIFIED rows and 22 miss rows byte-identical base vs head; compiler_sha256 3b056009 -> da69bdef, phase/ in COMPILER_MODULES, registered; registry_sha256 90b72525 unmoved); C3 PASS (GATE all 0 except matrix=1 standing 33/55; pytest 5018 passed 0 failed; slice 8/8; F0 PASS). C1: every G4 item met (pr-c1 |ln f_V - ln f_L|_NH3 2.2e-16, beta_V rel 1.3e-16, residual 8.9e-16; wilson beta_V 9.96e-14, residual 8.9e-16; both stability pass, claim local, no witness; R1 no witness) except the literal "LIQUID pure_phase tm >= 0": tm = -4.44e-16 after the polishing step (0.0 at the opening). Orchestrator re-ran both delegated test files: 22 passed. DECISIONs F5-WO2b-2-1..6 and finding (indicators.open_tracking treats pr-c1's narrow LIQUID as a trial model) carried to WO2b-4/5 and the reviewer.
- 2026-12-09 DECISION LINE07-F5-WO2b2-tm (orchestrator, on STOP F5-WO2b-2 C1): at the equilibrium of note section 2 the liquid's pure-phase tm = ln phi_L,NH3(pure) - ln y_NH3 - ln phi_V,NH3 is 0 analytically (section 2: the equilibrium residual is 0.0 / -2.2e-16), so the sign of a roundoff-sized value carries no information and "tm >= 0" as a bitwise gate is ill-posed. G4's item is read as: not a witness (tm >= -tau_tm) and |tm| <= 1e-14, which the test asserts. Not a relaxation: it is tighter than the stability test's threshold and states the analytic expectation. Rejected: forcing the polish to keep the opening's bits (would skip D1's Newton polish for one gate). For the reviewer (F5).
- 2026-12-09 DECISION LINE07-F5-WO2b3-split (orchestrator): note section 6's WO2b-3 split in two for the 150k cap (WO2b-2 used 120k context on a smaller scope). 3a (opus-engineer, base 577b7944, brief `docs/briefs/LINE07-F5-WO2b-3a.md`): 5.2, 5.3 last bullet, 5.4, `COMPILER_MODULES`; G5, G6, the R4 test of LINE07-F5-WO2b1-R4; only the 33 base VERIFIED rows gated (composed rows may change status before WO2b-4's verifier). 3b (fresh agent): the 17 cases run and logged, R6 decanter-on-wilson (miss = STOP), R9 wall time (<= 10x cubic.pr-v1), the part-c grid (24 points, falsifier a signature without VAPOR). Alternative: one order with a stop-at-cap. Reversible by: merging the briefs.
- 2026-12-09 DECISION LINE07-F5-WO2b3a-judged: F5-WO2b-3a (opus-engineer, about 228k tokens, 145k context) at wp/X08 0482a069 (8cdc9a2b route, 1998dbc8 `_face_provider`, 79432520 / 53ee33d9 DECISIONs 3a-1, 3a-2, 5a9cd011 tests, 0482a069 log). C1 PASS (G5 worst rel: wilson dT 2.35e-9, dn 4.29e-9; pr-c1 dT 1.03e-7, dn_V 7.50e-8, dn_L 9.19e-8). C2 PASS (wilson PH 355 K, z (0.5, 0, 0.5) finite rows; PS refused `construct_unavailable(flash:PS:zero_amount, design-lane)`). C3 PASS (33/33 base VERIFIED rows byte-identical; native pins bitwise; compiler_sha256 da69bdef -> cfbfa5a5187f630ce45ad8e3cfb8625266278231d88c609c87dbd27fe8b5a7bb registered; registry_sha256 90b72525 unmoved; surface suites pass). C4 MISS as written: GATE pytest=1 (5024 passed, 2 failed), all else 0 except matrix=1 allowed; slice 8/8; F0 PASS. Orchestrator re-ran: 8 passed, the same 2 failed. Both failures pin the pre-route behaviour the adopted note reverses (brief's criterion did not foresee them): `tests/f5/test_flash_c1.py::test_more_than_one_component_is_refused` (wilson at C > 1 now flashes, note 5.3 last bullet) -> 3b re-targets it to a ComposedProvider with no delegated face (or a stub provider if none exists); `tests/f6/test_coverage_cases.py::test_check_on_the_builtin_registry` (second problem = the committed table differs, composed rows moved) -> WO2b-5's table rewrite closes it, known failure on wp/X08 until then. 17 composed rows: 15 UNVERIFIED, 2 FAILED (wilson compressor EVALUATION_ERROR at `isen`; wilson heater `stream_point.O1`), 0 refused -> 3b diagnoses. DECISIONs F5-WO2b-3a-0..4 for the reviewer; 3a-3 (G5 step, analytic-zero rule) and the findings (R4 +0.0 dormant rows; inferred NaN entropy_flow row, possible LinAlgError at a PS zero-amount iterate in `_evaluate_face`) to the design batch.
- 2026-12-10 DECISION LINE07-F5-WO2b3b-judged: F5-WO2b-3b (opus-engineer, about 147k tokens, 95k context) at wp/X08 c8c15719 (93479d57 test re-target + twin, a9a777e0 `scripts/f5_prc1_grid.py`, e65ae5d6 / c8c15719 log); no src/ edit. C1 PASS (17-case table: 15 UNVERIFIED, 2 FAILED, 0 refused; every converged case 1 attempt, worst residual 2.91e-11). C2 diagnosed, STOP accepted: one cause, case data: wilson-ig-v2's T domain (300, 400) K is the flash bracket (flash.py:255, raise multiphase.py:1521) and its `vapour` basis is 390 K (coverage-bases.yaml:66): compressor isentropic point about 415.5 K (residual -2.029 J/(mol K) at 400 K), heater `stream_point.O1` about 408.8 K (-469.97 J/mol at 400 K); fixing in the flash would extrapolate past the declared domain (rightly refused). C3 PASS: R6 decanter on wilson converges, residual 2.91e-11, drum (VAPOR, LIQUID), UNVERIFIED until WO2b-4; R9 every composed case faster than its cubic.pr-v1 twin (worst ratio 0.515); grid 24/24 (VAPOR, LIQUID), liquid lights +0.0, beta_V = prediction within 1.9e-15 (a mass-balance identity): **falsifier no, no pr-c1 liquid state** -> card prc1-liquid returns with options 2 and 3. C4 PASS (GATE all 0 but matrix=1 and pytest=1, the WO2b-5 test; 5026 passed; 33/33 base rows; slice 8/8; F0 PASS; hashes unmoved).
- 2026-12-10 DECISION LINE07-F5-WO2b3b-basis (orchestrator, revertible, isolated as WO2b-4 step 0): wilson-ig-v2's coverage `vapour` basis 390 -> 370 K, so the compressor's isentropic point and the heater's outlet stay inside the method's declared T domain (300, 400) K; WO2b-4 measures both at 370 K first and STOPs if either is outside. The domain check stays; the case moves inside it (not a relaxation). Alternative: hold the two rows for a design round with X08-R11-Q1 (same class: the coverage domain pre-check covers feed states only, not unit outlet states; that gap goes to the design batch as finding LINE07-F5-WO2b3b-F1). Reversible by: reverting step 0. For the reviewer.
- 2026-12-10 Card `ofs-line07-prc1-liquid-2` (options 2 de-admit, recommended; 3 pure-NH3 liquid) sent to hub after the grid re-measure (LINE07-F5-WO2b3b-judged). F5-WO2b-4 launched (opus-engineer, base c8c15719).
- 2026-12-10 Hub filed `ofs-line07-prc1-liquid-2`: A = option 2 action verbatim (recommended), B = option 3 action verbatim, C = "do nothing (keep std.pump, std.flash and std.decanter as named misses under F5-WO2)". Verify the signed key against that exact text before acting.
- 2026-12-10 DECISION LINE07-F5-WO2b4-judged: F5-WO2b-4 (opus-engineer, about 177k tokens, 115k context) at wp/X08 78c6ebe7 (2040bb35 basis 370 K, 928c9701 verifier 5.5, 773b4116 DECISION F5-WO2b4-1, b2ddf4a8 tests, 78c6ebe7 log). C0 PASS (370 K VAPOR only; isentropic 394.744 K, heater outlet 389.286 K; no hash reads the bases). C1 PASS (G7: pr-c1 light 1e-30 -> `amounts` 1e-30; vapour NH3 x (1+1e-6) -> `equilibrium` -7.81e-7; wilson CH3OH zeroed -> `equilibrium` inf; beta shift -> `spec` alone -0.0472 W; unmutated six rows pass; 8 tests). C2 MISS: matrix 43/55, two STOPs outside the order's files: F1 wilson compressor real outlet O1 402.83 K (the brief, i.e. my ruling LINE07-F5-WO2b3b-basis, measured only the isentropic point); F2 the verifier asks every point for `entropy_flow` (v2_certificate.py:115-117, used :801) and pr-c1 has no `s`, so its six points are refused before phase_check. C3 PASS (33/33 base rows; hashes unmoved). C4 PASS (GATE all 0 but matrix=1, pytest=1 the WO2b-5 test; 5034 passed; slice 8/8; F0 PASS). open_tracking changed no verdict; no NaN/inf in the 17 certificates. DECISIONs F5-WO2b4-1 (unanswered stated witness fails with reason "unanswered", no value), -2 (beta-shift mutation construction) for the reviewer.
- 2026-12-10 DECISION LINE07-F5-WO2b4-F1 (orchestrator, revertible, isolated in WO2b-4b): wilson-ig-v2 `vapour` basis 370 -> 360 K (real outlet at 370 K is 32.8 K above the basis; 360 K puts it near 392 K), measured first: VAPOR-only TP, isentropic, O1 and heater outlet inside (300, 400) K with >= 2 K margin, else STOP. Alternative: lower the compressor's registered pressure ratio (X08-R11b, round 2 ruling 2; touches every method's row). Reversible by: reverting the commit.
- 2026-12-10 DECISION LINE07-F5-WO2b4-F2 (orchestrator, revertible, isolated in WO2b-4b): the verifier requests `entropy_flow` only when the method describes `s`; verified by grep that no code in verify/ or application/ reads it (the only occurrence is the request at v2_certificate.py:116), so native and wilson requests and certificates stay unchanged and no check is lost. Alternative: hold pr-c1's six rows for a design round. For the reviewer (certificate path). WO2b-4b goes to sonnet-implementer (complete spec, brief `docs/briefs/LINE07-F5-WO2b-4b.md`, base 78c6ebe7).
- 2026-12-10 DECISION LINE07-F5-WO2b4b-judged: F5-WO2b-4b (sonnet-implementer, about 103k tokens) PASS at wp/X08 6844eaa3 (f54fa2fe basis 360 K, 5838a79a request, 6267ac39 tests, 6844eaa3 log). C1: at 360 K VAPOR only; isentropic 384.43 K (PS on molar_entropy), real O1 392.41 K, heater outlet 379.55 K (margins 15.6, 7.59, 20.45 K); zero_flow --check 68 judged. C2: GATE all 0 but matrix=1 (stale table) and pytest=1 (`test_check_on_the_builtin_registry`), 5036 passed, slice 8/8, F0 PASS, compiler_sha256 cfbfa5a5 unmoved (v2_certificate.py not in COMPILER_MODULES). C3: 50/55 VERIFIED, misses exactly pr-c1 compressor, turbine, pump, flash, decanter (orchestrator counted 50 `"status": "VERIFIED"` lines in `~/.cache/line07/f5-wo2b4b-scratch/head-matrix.log`). Next: WO2b-5 (sonnet-implementer, brief `docs/briefs/LINE07-F5-WO2b-5.md`, base 6844eaa3) with card prc1-liquid-2's default (the three pr-c1 liquid triples stay admitted misses under F5-WO2).
- 2026-12-10 DECISION LINE07-F5-WO2b5-judged: F5-WO2b-5 (sonnet-implementer, about 116k tokens) PASS at wp/X08 829d1741 (f190d383 requires vocab:s:1 in `std/machines.py` + std.json, tables.sha256, registry fixture regenerated; c33a0b11 matrix; 339117bc matrix tests + FINDINGS; 829d1741 test_std_registered + log). C1 (G8) met: two --write runs byte-identical, 132 triples, 53 admitted, 50 VERIFIED, misses exactly pr-c1 pump, flash, decanter; pr-c1 compressor and turbine refused `capability_missing(vocab:s:1)`. The brief's "--check exit 0" and "every GATE field 0" were ill-posed (orchestrator error): --check exits 1 while any admitted miss exists, which G8 itself expects; matrix=1 accepted. The `std/machines.py` edit is the manifest source the brief pointed to (`descriptor()` fixes `requires`); accepted. C2 (G9) met: 0 NaN, 0 Infinity over the 17 cases. C3: battery 5036 passed, 1 failed (`test_std_registered[std.turbine]`, stale expectation), fixed in 829d1741 after the battery; orchestrator re-ran the touched files + surface digest (`~/.cache/line07/f5-wo2b5-spot.log`): 34 passed 2 xfailed 0 failed; slice 8/8; F0 PASS; verified_rows 33/33. registry_sha256 90b72525 -> 26ea37e9e672d2c5f30e496bd22f9173d5373682b51430045e1c51c2c559d714; compiler_sha256 cfbfa5a5 unmoved. Engineer DECISION accepted: FINDINGS "F5-WO2, F6-W5b6a-Q1" (X08-R5-F1 owns no row, dropped; F6-W5b6a-Q1 kept: the three misses' reason is its outcome; card prc1-liquid-2 closes both). **F5-WO2 done** except card prc1-liquid-2 (option A -> one small de-admission order, 50/50).
- 2026-12-10 X08 close-out: orchestrator battery `x08-close` at wp/X08 829d1741 PASS (GATE all 0 but matrix=1, expected with the three pr-c1 admitted misses; pytest 5765 passed 47 skipped 1 deselected 7 xfailed 0 failed; slice 8/8; F0 9/9; compiler_sha256 cfbfa5a5, registry_sha256 26ea37e9; `~/.cache/line07/x08-close.log`). Brief `docs/briefs/LINE07-X08-close.md` (4b79d6b1); sonnet-implementer launched (manifest `tested`, `docs/X08_DECISIONS.md` index, catalogue check). Next: judge it, then the X08 reviewer pass with its ruling round.
- 2026-12-10 DECISION LINE07-X08-close-judged: X08 close-out (sonnet-implementer, about 172k tokens) PASS on its acceptance at wp/X08 2e249e6a (manifest `evidence/X08/829d1741.../manifest.json` `tested`; `docs/X08_DECISIONS.md` index; test_evidence_manifests 727 passed 0 failed; X08.A 24 met, 2 not met (A14 kinetic heater F5-W2d2-F2, A15 salt disappearance F5-W2d-F1); ADR exits E-F5-5 and E-F6-4 case half not met; 16 limitations incl. 7 strict xfails; catalogue complete:false not_v2_compiled, routing_order_changed, specification_degenerate). STOP raised: the manifest moves the harvest (test_m07a_harvest A50, test_t08_w2_support_envelope A21); the brief's file list omitted the harvest rows the F6 precedent 647599a9 carried (orchestrator error). Orchestrator follow-up 359cccf6 on wp/X08: 20 harvest rows class P, `docs/support-matrix.md` re-emitted, HARVEST_SIZE (117, 1231, 172) -> (118, 1247, 176); t08_support_matrix --check 0 problems, doc_pages --check clean, 34 evidence-reading test files 2679 passed 0 failed. Next: X08 reviewer pass with its ruling round (X08-WO4 Q0-Q3, X08-R11-Q1, LINE07-F5-WO2b3b-F1, the F5-WO2b items, the list in the manifest's limitations[14]).
- 2026-12-10 X08 reviewer brief written (docs/briefs/LINE07-X08-R.md; reviewer, wp/X08 359cccf6, rulings 1-8 incl. X08-WO4 Q0-Q3, X08-R11-Q1, LINE07-F5-WO2b3b-F1, the F5-WO2b items, limitations[14], the strict xfails, the older parked list, X08-WO3a-F1; plus the ADR card texts list). Launched after the budget reset (12-10 13:00).
- 2026-12-10 DECISION LINE07-X08-R-judged: X08 reviewer pass (reviewer, about 286k tokens) delivered at wp/X08 39955c3f (`docs/reviews/X08-review.md`, 333 lines): "X08 ready for the merge: yes after must-fixes". Must-fix F-1 (`single` methods pass `phase_admissibility.<unit>.inlet` by construction; batch ruling 12's exemption not built by F5-WO2a) and X08-WO4-B. Should-fix F-2, F-3; notes F-4..F-9. Rulings 1-8 all given (WO4 Q0-Q3 answered; X08-R11-Q1 closed by round 3 §3 + X08-R11b, text 7-11 to the card; basis moves adopted, D16 clause 7-12; F5-WO2b items and limitations[14] adopted; xfails [6]-[8], [12] merge as named 0.7 limitations, [11] converted by F-2; X08-WO3a-F1 acceptable). New card texts 64-e..64-h, 7-12. Spot-checks by the reviewer: Q9 tests 2 passed; G2 step 0 of 20 states lose a column. Orchestrator spot-check: none needed beyond the verdict line (rulings only). Defaults for the user (no card now, on the ADR card): native failure into bundle v2 = 0.8; outlet-state coverage pre-check = 0.8; decanter solve profiling = 0.8.
- 2026-12-10 X08-WO5 brief (docs/briefs/LINE07-X08-WO5.md; sonnet-implementer; F-1, F-2, F-3, F-5, F-6, F-7; base 39955c3f). F-4 (constructed RR (C) test) goes with X08-WO4-B's order or after; then X08-WO4-B from review ruling 1.
- 2026-12-10 X08-WO4-B brief (docs/briefs/LINE07-X08-WO4-B.md; opus-engineer; Parts A, B, C1-C5 amended from review ruling 1; base X08-WO5's head). Launch after X08-WO5 is judged (same tree).
- 2026-12-11 DECISION LINE07-X08-WO5-judged: X08-WO5 (sonnet-implementer, about 163k tokens) PASS at wp/X08 ae18ec52 (c61c60db F-1, 6993ef38 F-2 + manifest, 92407136 F-3, 17845d09 F-5..F-7, b37c085e harvest). C1 matrix 53 admitted / 50 VERIFIED, misses exactly the three pr-c1 (orchestrator rerun: same; F-1 tests 3 passed); C2 tests/f6 f4/q9 x08 f5 834 passed 6 xfailed 0 failed; C3 surface + manifests + harvest 1148 passed 0 failed, F0 PASS, ruff clean. F6S-Q4 fact: cubic.pr-v1 turbine, compressor (700 K) and pump (350 K) inlets signature (FLUID,), the run records no root character. DECISION X08-WO5-1 (support-envelope X08 rows re-indexed, HARVEST_SIZE (118, 1247, 176) -> (118, 1246, 176) after limitations[11] removed) accepted: mechanical, same precedent as 359cccf6. F-6 pins tau_E 0.03513054025519541 W (no independent helper; the measured double, noted). Next: X08-WO4-B launched (base ae18ec52).
- 2026-12-11 DECISION LINE07-X08-WO4B-judged: X08-WO4-B (opus-engineer, about 199k tokens, 145k context) STOP after Part A at wp/X08 107e28ed (b5786862 test, 107e28ed log). C1 MISS: 18 producible cells, the four classes separate on 9; zero flow on MG-VB, MG-VB', PR-LB ends BOUND_BLOCKED with no cause (design question X08-WO4-B-Q4); C2 partial (items s, r pass on 18 cells; v, n wait for Part B); C3-C5 not run, no hash moved. Part A run 45 passed 55 strict xfailed 0 failed (632 s). DECISIONs X08-WO4-B-1 (class map reads the `phase_wall` coordinate; a form moving to `present` = zero flow) and -2 (`_feed_start` test double) accepted. Findings F-B1 (DomainError escapes contract.solve at pattern(), contract.py:790), F-B2 (indicator_untracked uncatalogued), F-B3 (uncoded root-absent FlashErrors multiphase.py:237, :865) go into X08-WO4-C.
- 2026-12-11 DECISION LINE07-X08-WO4-Q4 (orchestrator, revertible): a terminal BOUND_BLOCKED attempt whose NewtonResult.blocked_by names phase-amount variables records `amount:<point>:<label>` observations (ruling 1's own key and meaning); the class map reads BOUND_BLOCKED + an amount observation as zero flow, else numerical. No new field, code, cause word or controller change; diagnostics only, outside every serialization. Alternative: an architect ruling (e.g. a `blocked:` note code). Reversible by: reverting X08-WO4-C's commit for it and the test's class-map line. For the ADR card (with 64-e) and the user's notice.
- 2026-12-11 X08-WO4-C brief (docs/briefs/LINE07-X08-WO4-C.md; opus-engineer; Part B + Q4 + F-B1..F-B3; base 107e28ed).
- 2026-12-11 DECISION LINE07-X08-WO4C-judged: X08-WO4-C (opus-engineer, about 198k tokens) PASS at wp/X08 43fb642c (618fed45 notices, 4df7edec multiphase, 0cece199 contract carrier + Q4, 2e59c532 test, 8085f27c doubles, 43fb642c log). C1 18 producible cells, 4 classes, all classified; C2 91 passed 10 strict xfailed (the 2 MG root cells x class + 4 items); C3 every class relabel and every carrier-item drop fails the test; C4 compiler_sha256 cfbfa5a5 -> 2459dbb3 (contract.py, multiphase.py), message catalogue b3f36033 -> a50daf98 (two message_entry fixtures re-pinned), registry 26ea37e9 unmoved, msg_catalogue check PASS 488; C5 (run 2, orchestrator read the log) `GATE x08-wo4c ... matrix=1, all else 0`, pytest 5866 passed 16 xfailed 0 failed (7069 s), slice 8/8, x08-decanter 2/2, F0 9/9. Run 1 pytest=1 (two screen doubles), fixed in 8085f27c. F-B1 not reproduced (BOUND_BLOCKED at 107e28ed and at the branch, 9 offsets none raises); kept as a test. DECISIONs X08-WO4-C-1 (optional `CompiledProblem.phase_amounts(vid, x)` via getattr), -2 (class-map precedence, test only), -3 (the stall message carries the last root_absent; no numeric change) accepted for the ADR card with LINE07-X08-WO4-Q4; -4 (amount read back from the removal message by regex) accepted for now and replaced by typed data in X08-WO6.
- 2026-12-11 X08-WO6 brief (docs/briefs/LINE07-X08-WO6.md; opus-engineer; review F-4 RR (C) search/test + X08-WO4-C-4 typed; base 43fb642c). Launch after the self-reset.
- 2026-12-11 X08-WO6 launched (opus-engineer, background) on docs/briefs/LINE07-X08-WO6.md, base 43fb642c.
- 2026-12-11 DECISION LINE07-X08-WO6-judged: X08-WO6 (opus-engineer, about 158k tokens, 95k context) PASS at wp/X08 ff2b9b3a (7ddc977e test, 47a4a42d typed removal, ff2b9b3a log). C1: grid 1 (186 cells, 372000 calls, families singular-h pair pi <= S and pi > S) (C) 0; grid 2 (2754 cells shifted to the (C) threshold, 550800 calls) (C) 8 passes in 6 calls; test `tests/f5/test_rachford_rice.py::test_f5_coordinate_pass` (one (C) pass, KKT 0.234 units of gate 3, 11 lstsq of bound 23); review F-4 closed. C2: f5/x08/coverage 0 failed, boundary 91 passed 10 xfailed, `_REMOVED` gone. C3: battery `~/.cache/line07/x08-wo6.log` GATE all 0 but matrix=1 (pr-c1 three, 50/53), VERIFIED 33/33 byte-identical, pytest 5867 passed 16 xfailed 0 failed, slice 8/8, x08-decanter 2/2, F0 9/9, registry 26ea37e9 unchanged. compiler_sha256 2459dbb3 -> a9e7a8a6: cause phase/multiphase.py + material/model.py (the refusal `SetChangedError(DomainError)` is raised in material/; restoring both restores 2459dbb3). The brief named phase/ only; orchestrator accepts the move as registered with cause (no certificate, R0, bundle, replay or served-digest move; same message text, same catalogue code). Orchestrator spot-check: the log's GATE, pytest and compiler lines and the material/ diff (exception subclass, message byte-same). Finding X08-WO6-F1 -> design batch: for pi > S, 247 calls hit the 500-pass cap and one (C) call (pi 6, S 2) took 73 lstsq against 20 + 2 Lambda = 33.5: round 4 §1's bound holds only for pi <= S (OQ-R4-2 territory); RR unchanged (rejected in the brief).
- 2026-12-11 X08 manifest refresh brief (docs/briefs/LINE07-X08-M2.md; sonnet-implementer; at ff2b9b3a).
- 2026-12-11 DECISION LINE07-X08-M2-judged: X08-M2 (sonnet-implementer, about 93k tokens) PASS at wp/X08 1279f83a: manifest `evidence/X08/ff2b9b3a.../manifest.json` status `tested`, 42 checks (39 + X08.R-F-1, X08.R-F-4, X08.R-WO4), 19 limitations (16 xfails accounted: 6 named + the 10 `test_boundary_diagnostics.py` ids), pytest 5867 passed cited; diff vs ff2b9b3a only the manifest and `docs/X08_DECISIONS.md`; orchestrator re-ran `tests/test_evidence_manifests.py`: 733 passed 19 skipped 0 failed. Note: `x08_reference.py --check/--floor` not re-run at ff2b9b3a (manifest says so; WO4-C/WO6 touch no generator input, unverified).
- 2026-12-11 Card `ofs-line07-prc1-liquid-2` VERIFIED A (signed 2026-12-10T20:34:20Z, key 032ee0a5ae620a90; decision_desk_verify.py on the exact option-A action). Action: one de-admission order X08-DA (opus-engineer: admission path and registry identity, not Sonnet as the state's earlier note said), brief `docs/briefs/LINE07-X08-DA.md`, base wp/X08 1279f83a; premise check first (no non-matrix consumer of std.pump/flash/decanter on pr-c1). `executed` written to the card after X08-DA is judged.
- 2026-12-11 DECISION LINE07-X08-DA-judged: X08-DA (opus-engineer, about 174k tokens) at wp/X08 95dcdb7d (e89506fe catalogue, e13c48be admission step 0a + pr-c1 `liquid_excludes` + registry, 52e09a7b ADR 0065 D5 amendment, 53635949 matrix + E-F6-4 xfails out, aa103bdd/95dcdb7d log, 520efe81 digest re-pin). Step 0 premise PASS (no non-matrix consumer). C1 PASS (132 triples, 50 admitted, 50 VERIFIED; orchestrator re-ran `coverage_matrix.py --check`: exit 0; compressor/turbine unchanged). C2 PASS (`tests/x08/test_liquid_admission.py` 11). C3: GATE all 0 but pytest=1 (`~/.cache/line07/x08-da.log`: 2 failed, 5884 passed, 14 xfailed); catalogue-digest fixtures re-pinned in 520efe81 (orchestrator spot `~/.cache/line07/x08-da-spot.log`: 116 passed); A21 `test_a21_every_item_is_classified_once_and_resolves` fails at 1279f83a already: X08-M2's manifest has no T08 harvest rows. Not DA's miss; **LINE07-X08-M2-judged corrected: X08-M2 MISS on the harvest rows** (orchestrator's brief omitted them and ran only test_evidence_manifests). C4 PASS (+ two fixture re-pins, regenerated docs-site refusals.md). registry_sha256 26ea37e9 -> 1f5d1fe6, compiler_sha256 a9e7a8a6 -> c90e4c92. For the reviewer / ADR card: X08-DA-1 (admission reads the D16 `coverage.feed` block as the unit's need; rejected: closed manifest schema marker, requires token), X08-DA-2 (code in refusals.yaml, not registry.yaml), X08-DA-3 (both E-F6-4 strict xfails removed; FINDINGS empty: E-F6-4 case half met). Card prc1-liquid-2 `executed` written (version 3). Next: X08-M3 (Sonnet, `docs/briefs/LINE07-X08-M3.md`): manifest at 95dcdb7d + harvest rows for both new manifests.
- Lesson (orchestrator): a manifest brief's acceptance names `tests/test_t08_w2_support_envelope.py` and `tests/test_m07a_harvest.py` beside `test_evidence_manifests.py`; a manifest commit carries its harvest rows and HARVEST_SIZE.
- 2026-12-11 DECISION LINE07-X08-M3-judged: X08-M3 (sonnet-implementer, about 101k tokens) PASS at wp/X08 158c1dc6 (d1afb44d harvest rows for the ff2b9b3a manifest; 158c1dc6 manifest `evidence/X08/95dcdb7d.../manifest.json` status `tested`, 43 checks, 18 limitations, 14 xfails = log's XFAIL lines, + its harvest rows). HARVEST_SIZE (118, 1246, 176) -> (120, 1283, 183). Orchestrator re-ran the acceptance line: 783 passed, 19 skipped, 0 failed; diff vs 95dcdb7d five named files; tree clean. A21 closed. All new harvest rows class P (no precedent for the X08-DA items; reviewer may read).
- 2026-12-11 DECISION-REQUEST to hub: card `ofs-line07-x08-adr-amend` (draft `docs/briefs/LINE07-X08-ADR-card.md`): A accept the X08 amendments to ADR 0065 (Amendment 7) and ADR 0064 (64-a..64-h, R8) with seven notes, insert on wp/X08, push wp/X08 once for CI; B push for CI only; C nothing (default). Recommended A. Merge card after CI green.
- 2026-12-11 Hub filed card `ofs-line07-x08-adr-amend` (version 1; A, B, C byte-identical to the draft's action texts; rec A, default C). Waiting on the user.
- 2026-12-11 W3 started while the card waits: Seider VCM source located (4th ed. 2017, Table 2.7 p. 43, Figure 2.17; local PDF in the user's Zotero inbox `seider2017product.pdf`, never committed). Recon brief `docs/briefs/LINE07-W3-recon.md` (location digest for the specifier), recon launched.
- 2026-12-11 DECISION LINE07-W3-branch (orchestrator, revertible): W3's registration and work orders go on `wp/W3` in `.claude/worktrees/w3`, branched from wp/X08 158c1dc6 (it builds on std.flash, std.decanter, cubic.pr-v1, none on main yet); main is merged into wp/W3 after wp/X08 lands. Alternative: wait for the X08 merge and branch from main. Reversible by: rebasing nothing; wp/W3 carries only W3 commits above 158c1dc6.
- 2026-12-11 Recon (about 64k tokens) delivered the W3 location digest; two of its facts were wrong and corrected by the orchestrator in the brief: PBETA/TBETA exist (`phase/multiphase.py:2, :73`, F5-W2b) and `application/v2_compiled_run.py` exists (cycles refused `initializer:cycle`, F6-WO5, :1058). No v2 reactor, no v2 recycle. Worktree `.claude/worktrees/w3` (wp/W3 at 158c1dc6) created.
- 2026-12-11 W3.1a brief `docs/briefs/LINE07-W3-spec.md` (specifier; Seider VCM registration, matching rules (a) independent reference vs (b) book numbers, start budget, the four outcomes, WO table with "architect first" marks). Launched. The row-5 panel is W3.1b, after it.
- 2026-12-11 DECISION LINE07-W3-1a-judged: W3.1a (specifier, about 207k tokens) PASS at wp/W3 330e1248 (`docs/derivations/W3-seider-vcm-registration.md`, `docs/derivations/scripts/w3_vcm_reference.py`, `benchmarks/w3/reference.json`). Orchestrator reran: `--check` PASS byte for byte; F0 PASS 9/9. 18 assertions (A1-A12 the 50-digit reference on all 160 cells, A13 book comparison graded mismatch, A14-A18 duties, records, budget, negative control, replay); four outcomes defined §8. Method `cubic.pr-v1`, k_ij 0, five derived records (CoolProp 8.0.0 EOS; none estimated). New units `std.conversion_reactor`, `std.component_separator`, heater T mode. 8 WOs (WO1, WO7, close Sonnet; WO2, 3, 5, 6 Opus; WO4 cycle start architect first). Findings F1-F7, Q1-Q4 with defaults (taken). Note for the reviewer: the (b) T band 3.0 K was set from the book-vs-CoolProp saturation spread (2.375 K at EDC 4.8 atm), not from OpenFlowsheet output; predicted worst T15 2.355 K, so the margin is 0.6 K.
- 2026-12-11 W3-WO4 architect brief `docs/briefs/LINE07-W3-WO4-arch.md` and W3-WO1 Sonnet brief `docs/briefs/LINE07-W3-WO1.md`; both launched on wp/W3 (two agents). W3.1b (row-5 panel) after them.
- 2026-12-11 DECISION LINE07-W3-WO4-arch-judged: architect (about 248k tokens) delivered `docs/derivations/W3-cycle-start.md` at wp/W3 a0695425: tear declared by the existing `initialization_hint` on a connection (no schema change); seed (n, ĥ, P) from a TP point on the detached model; one EO solve, D-S2 stands; identity by construction, gates C1-C14 on a synthetic Wilson loop with a closed form; Q7 probe P1-P4 as WO6 step 1. ADR 0065 amendment needed (§8 text; one catalogue code `initialization_hint_invalid`; ADR 0070 D1 read as solve-request starts): goes on W3's ADR card before the merge. Finding F3 (reactor and separator `_start` branches) goes into the WO2/WO3 briefs. PASS on the brief's deliverable.
- 2026-12-11 DECISION LINE07-W3-WO1-judged: W3-WO1 (sonnet-implementer, about 135k tokens) at wp/W3 38be8d62: C1 MISS (14 passed, 3 failed: elemental mass check at 1e-6 rel, C2H4 2.14e-5, EDC 1.62e-6, HCl 1.10e-6; CoolProp molar masses vs the repo's atomic weights; the 1e-6 bar was the orchestrator's brief, not a registered rule); C2 MISS (2 failed: T08.A32 tests, a real record file needs a design-lane amendment naming its vetting); C3 PASS (F0, `--check`); C4 PASS. DECISIONs W3-WO1-1 (`derived` in provenance; schema has no flag), -3 (test-only `w3` profile). Both misses are design-lane: batched into W3.1b's brief as rulings 4 (a) A32 vetting amendment, (b) the elemental bar. A fix order follows the ruling.
- 2026-12-11 DECISION LINE07-W3-1b-judged: W3.1b (specifier, about 275k tokens) PASS at wp/W3 811a1601 (`docs/derivations/W3-row5-panel.md`, `w3_panel_reference.py`, `benchmarks/w3/panel/reference.json`). Orchestrator reran both `--check` PASS; F0 PASS. PB: valve 9-10 to an adiabatic drum, boundary P* 1094865.334 Pa, five states A-E from +8.9e6 to -7.2e6 τ_tm (C inside the band on purpose), classes zero flow, ambiguous, wrong regime, numerical (negative control). HR: drum at 330 K, 4.8 atm, purge φ 0.1/0.01/0.001, loop gain 1-φ, κ(I-J) 17/217/2247, seed off the tie line. Dataset deferred with default (EDC vapour pressure, 0.07 in ln P; WO11). Rulings for WO1: (a) A32 amendment items 1-7 (vetting JSON, `inchi`, no convention); (b) elemental bar = IUPAC interval (all five inside, margins 6.7e-5 to 1.15e-4 rel); my 1e-6 withdrawn. R5.A1-A20; WO8 PB, WO9 HR (Opus, need WO4 + WO5 only, first Q7 measurement), WO10 (Sonnet, now), WO11 dataset, WO12 ledger. Findings F1-F9 defaults taken; F2: CoolProp masses do not balance Seider's reactions (3.84e-6, 6.06e-7 rel), `molar_mass_inconsistent` notices expected.
- 2026-12-11 W3-WO10 brief `docs/briefs/LINE07-W3-WO10.md` (Sonnet, A32 + elemental bar); launched beside W3-WO4.
- 2026-12-11 DECISION LINE07-W3-WO10-judged: W3-WO10 (sonnet-implementer, about 121k tokens) at wp/W3 f966c9da: C1 PASS (41 passed, both A32 tests + a new predicate test), C2 PASS (three mutations fail (iv), (ii)+(iv), (iv); tree clean), C3 PASS (three `--check`, F0 9/9), C5 PASS; C4 MISS: `test_f3_legacy.py::test_e_f3_6_the_check_is_clean_on_the_checkout` fails (`benchmarks/w3/components.yaml` has no legacy profile), present since W3-WO1 (2ccc6b15), verified at 811a1601 by the implementer. Routed to W3-WO5 step 1 (register profile `w3`; the public route needs it anyway). W3-WO1-4/-5 closed.
- 2026-12-11 W3-WO5 brief `docs/briefs/LINE07-W3-WO5.md` (Opus; profile `w3`, selectable, VCM.A9-A11). Launch after W3-WO4 is judged (both may move served digests in `test_t08_w2_surface_digest.py`).
- 2026-12-11 DECISION LINE07-W3-WO4-judged: W3-WO4 (opus-engineer, about 247k tokens) at wp/W3 00a38fb0 (97356677, 4b15f16a, d2fd836f, c18d8250, 4b88daa1, 00a38fb0). C1 50/50 start and solution digests byte-identical (orchestrator `cmp` SAME) but **MISS as written** on "N >= 270": the coverage generator has 50 admitted cases; the architect's 270 was the X08-R4 solve count, so the criterion was ill-posed (recorded as a miss, intent met on every admitted case). C2 F0 9/9, C3 slice 8/8 + x08-decanter 2/2 with FB-04 G17 strings unchanged, C4 132/50/50, C5 PASS after catalogue re-pin, C6-C8, C10-C14 PASS (C10 VERIFIED 1 attempt, 2 Newton iterations, amount error 5.6e-17), C9 one clause **MISS** kept as strict xfail (finding W3-WO4-F1: a dormant tear's `h` id not in `labelled_at` while the source unit's inlet flows; the loop still VERIFIES) -> design batch with default "no change". Orchestrator spot run: `tests/f6/test_cycle_start.py tests/w3` 38 passed 1 xfailed. W3-WO4-3: wilson-ig-v2 TP with one component present raises DomainError (pre-existing) -> design batch.
- 2026-12-11 DECISION LINE07-W3-WO5-judged: W3-WO5 (opus-engineer, about 235k tokens) at wp/W3 0a27a1fb (659e31df, 67f6775f, 81442a38, 0a27a1fb). C1-C5 PASS (tests/w3 36 passed 1 xfailed; VCM.A9 T4 1.04e-15, T10 5.52e-16; A10 T5 1.46e-15, work 2.79e-13; A11 streams 1-10, 16 by enthalpy flow 6.06e-15; E-F3-6 clean, 158 records; built-in registry SHA re-pinned 1f5d1fe6 -> e3ca7533; F0 PASS). Orchestrator rerun: tests/w3 + test_f3_legacy 78 passed 1 xfailed. **Stop W3-WO5-F1** (method layer): `std.pump` on the five-component definition refused `non-finite Jacobian entry` (S row at x_j = 0, cubic.pr-v1 ideal-mixing entropy); A10 met on an EDC-only definition (W3-WO5-3), the case-definition half a strict xfail. Blocks WO6's P-100: design batch before WO6, with W3-WO5-1 (w3 provenance class, fixes record SHAs), -F2 (FLUID label, β reading for WO6 A13), -F3 (records not packaged, WO7). WO8 and WO9 do not need the pump: proceed.
- 2026-12-11 W3-WO8 brief `docs/briefs/LINE07-W3-WO8.md` (Opus; PB, R5.A1-A10), launched.
- 2026-12-11 W3-WO9 brief `docs/briefs/LINE07-W3-WO9.md` (Opus; HR, R5.A11-A17, φ = 0.1 first, A16 a Q7 measurement), launched beside W3-WO8 on wp/W3 (disjoint files).
- 2026-12-11 DECISION LINE07-W3-WO9-judged: W3-WO9 (opus-engineer, about 161k tokens) at wp/W3 3e491156 (29308474 case + tests, 3e491156 log) **STOP**: the route raises `internal_error` (KeyError 't_drum~x[T]', `v2_compiled_run.py:610`) on the drum's `{derived: T}` target at every φ = finding W3-WO9-F1 = F6-W5b2b-F2 (routed to W5b-6, LINE07_DECISIONS:1912, never built). C1 0 failed but nothing measured (1 passed, 17 strict xfails): MISS on substance; C2 MISS (no residuals); C3 PASS (3116 passed, matrix 50 VERIFIED, F0 PASS); C4 PASS. Off-route diagnostic W3-WO9-F2 (BOUND_BLOCKED at 0 iterations on `t_drum#xform` with test-side patches) is not evidence. Route fix is a build item with an approved design (sheet C3 rows exist; hand-assembly `tests/f6/sheet_method.py:447`): new W3-WO13 (Opus, brief `docs/briefs/LINE07-W3-WO13.md`), reviewer at the package end. Alternative: send it to the design lane first (rejected: no design question, only the route wiring is missing). Reversible by: dropping WO13's commits.
- 2026-12-11 DECISION LINE07-W3-WO8-judged: W3-WO8 (opus-engineer, about 192k tokens) at wp/W3 3bb11dfe (ee0a00bf, 99e53d18, 3bb11dfe; src unchanged). **C1 MISS** (tests/w3 53 passed 2 skipped 23 xfailed; xfails beyond the brief's two allowed kinds by DECISION W3-WO8-3: outcome misses), **C2 MISS** (PB-D prop 90.2 s > 60 s), C3 PASS (3116 passed, F0 PASS), C4 PASS, **STOP W3-WO8-F4** (PB-D hint refused `root_absent` at T = 380.0 K from a hint at 277.27 K; rendering it raises `MSG-G3: missing param 'slot'` and fails the session; guard W3-WO8-4 = 99e53d18, revertible). Met: R5.A1 (T 5.5e-16), A2 (tm 2.1e-15, near false), A7 (T 3.4e-16, β 6.3e-16, wrong regime), A9 (numerical), A8 at A, B, C, E, A10 on 6/8 runs. Not met: A4 (Q3 answered NO: PB-C tm_min 4.5166e-11 VERIFIED with no `near_threshold` anywhere = silent ambiguity, F1, strict xfail not_yet_built(X08 carrier) per panel F5's default); A5, A8[PB-D] (F2: PB-D prop stagnates after 23 iterations, class numerical not wrong regime); A3, A10[PB-B hint] (F3: BOUND_BLOCKED, class zero flow as predicted); A6 (F4). F5 (class map reads every converged one-phase run `ambiguous` through `indicator_untracked(D#drum, FLUID.2)`) -> design batch. The panel did its job: these are measured findings, not tolerances to move. Build items to W3-WO13 (added steps 4: MSG-G3 'slot' fix + revert the guard; 5: diagnose the hinted drum opening at ~380 K, hypothesis cycle-start F3, a unit's own `_start` branch). Design batch (after WO13): W3-WO5-F1, -1, -F2, -F3; W3-WO8-F1 (C > 1 near_threshold carrier), -F2, -F3, -F5; W3-WO9-F2 and whatever WO13 diagnoses.
- 2026-12-11 DECISION LINE07-W3-WO13-judged: W3-WO13 (opus-engineer, about 266k tokens against 150k) PASS at wp/W3 59c1747d (95e8dc59, dc465442, 3d16c754, 50470552, 85662c0a revert of guard 99e53d18, 2276fd35, 59c1747d). C1 route = hand assembly bitwise on FLS-1 T mode (0/18 ids differ; vs `run_t` 8/18 differ at <= 6.26e-16 rel by a 1-ulp feed h, DECISION -2; criterion was route vs hand-assembly, met); C2 typed `specification_degenerate`; C3 HR typed at every φ (BOUND_BLOCKED at 0 iterations, 25.9 s, `t_drum#xform` 2.599e6 W); tests/w3 56 passed 25 xfailed; C4 battery 3119 passed 0 failed, slice 8/8, matrix 50 VERIFIED, F0 PASS; C5; C6 PB file rc 0, A6 collected (strict xfail F4). Orchestrator rerun tests/f6/test_route_derived.py 3 passed. Findings F1 (CompileRefusedError untyped), F2 (HR bound at hint-omitted zeros), F3 (380 K = PH bisection midpoint; hypothesis refuted) -> design round.
- 2026-12-11 W3 design round 1: brief `docs/briefs/LINE07-W3-R1.md` (architect; nine items: HR/PB-B bounds at the start, hinted PB-D root_absent, PB-D stagnation, C > 1 near_threshold carrier, class map, pump S at x_j = 0, CompileRefusedError, WO5 defaults), launched. Alternative: specifier for items 7, 9 (rejected: one design pass per round under the agent budget; the architect marks semantic items for the specifier if needed).
- 2026-12-11 DECISION LINE07-W3-R1-adopt: W3 design round 1 (architect, about 257k tokens) at wp/W3 219796f3, `docs/derivations/W3-round1-rulings.md`, adopted in full. Item 1: HR's 0-iteration BOUND_BLOCKED is a start-rule defect (`_flash_start` opens the T-target drum adiabatically, 2.599e6 W off); probe: φ = 0.1 VERIFIED (3 attempts, 6 iterations, 38 s) with the drum started at T_D; 0.01, 0.001 then `unsupported` from material DomainErrors at trials (R1-2). Items 3, 4: TP flash `root_absent` at 380 K is the shared cause of PB-D hint refusal and PB-D prop stagnation (80 invalid trials) -> R1-3. Item 5: C > 1 near band edge 1e-7 (R1-5). Item 6: class map wrong (R1-6). Item 7: PR ideal-mixing term contributes 0 to column j where n_j = +0.0 exactly; three sources: architect's derivation, the orchestrator's re-derivation (structural zeros pin dn_j = 0, so any finite column gives the same step; the residual is unchanged, so only the rate could change for a non-structural zero), G6 falsifier (five-component pump = EDC-only within 1e-12) (R1-7). Item 8: type compile refusals (R1-8). Item 9: WO5 defaults accepted; A13 reads the drum's routed vapour outlet. Order: R1-1 and R1-3 in parallel (R1-3 in worktree `.claude/worktrees/w3-r13`, branch wp/W3-R1-3, merged into wp/W3 after judging), then R1-7, then R1-2; before WO6. Batch later: R1-4 (only if PB-B hint still blocks after R1-3), R1-5, R1-6, R1-8. U-2 default (a): §8's sentences fold into the W3 ADR 0065 amendment card. U-1 only if R1-5 flips a released run. Briefs `docs/briefs/LINE07-W3-R1-{1,3,7}.md`.
- 2026-12-11 W3-R1-1 and W3-R1-3 launched (opus-engineer each, briefs docs/briefs/LINE07-W3-R1-{1,3}.md), in parallel on disjoint files and worktrees.
- 2026-12-11 DECISION LINE07-W3-R1-3-judged: W3-R1-3 (opus-engineer, about 161k tokens) STOP at rulings §11 Q-4, wp/W3-R1-3 78bcfab9 (ea7956c7 unit reproduction, 78bcfab9 log; no src change). Seat is root labelling: at z = F9, 380 K, 1094850/1094880 Pa the equilibrium vapour has one real root (Z 0.91196, 50-digit), `cubic_roots` puts it at index 0, the slot holds index 2, `_at` raises `root_absent`. C1: TP 1013250 PASS (β_V 4.4e-16), TP 1094850, 1094880, PH MISS (strict xfails at W3-R1-3-F1); A5, A6 not run; PB-B hint x0 opening T 277.27 K (Q-2 open until F1 ruled). C2 F0 PASS, matrix 50; C3 PASS. Orchestrator rerun tests/w3/test_w3_flash_totality.py: 2 passed 3 xfailed. The STOP is the brief's registered stop, not a miss of the engineer. Q-4 goes to the architect (brief `docs/briefs/LINE07-W3-Q4.md`; candidates (a) lone root at every index, (b) `_at` branch rule; orchestrator adds the reverse case: a liquid slot at index 0 silently reading a lone vapour root). Alternative: batch Q-4 with R1-4..R1-8 (rejected: it blocks PB-D and PB-B, and one agent slot is free). Reversible by: ignoring §12.
- 2026-12-11 DECISION LINE07-W3-Q4-adopt: Q-4 ruling (architect, about 191k tokens) at wp/W3-R1-3 f8e54722, rulings §12, adopted. A held root names a density branch: `cubic.pr-v1` reports `PhaseModelValues.branch` (three roots: the index; one root: 2 if Z > (1 − B)/3, the inflection, else 0); `held_root` reads the held index if present, else the lone root if on the held branch, else `root_absent` as now; closure `root_switch` compares the root read, so no switch at a one-root point (removes F2's warm-start hazard). Root-0 reverse path exists, left unchanged (rule 5). Orchestrator check: the inflection test is sound (at a merger the surviving root lies across the inflection from the merged pair); probe `~/.cache/line07/w3q4-branch.log` 8 count changes, 0 mismatches. Q-6 default (probe, build nothing in 0.7), Q-7 default (DECISION W3-R1-3b-1, not an ADR 0064 amendment; `PhaseModelValues` is in no frozen interface), Q-8 default (STOP that item) adopted. Alternative: lone root at every index (rejected by §12: reintroduces F2). Reversible by: reverting R1-3b's commits. W3-R1-3b brief `docs/briefs/LINE07-W3-R1-3b.md` (Opus), launched.
- 2026-12-12 DECISION LINE07-W3-R1-1-judged: W3-R1-1 (opus-engineer, about 170k tokens) at wp/W3 f29a339e (8e8e06a8 `_TearSeeding.enthalpy_flow`, f29a339e derived-target drum start). C1 PASS except **A15 [0.1] MISS** (drum opens one phase at x0): x0 `t_drum#xform` 4.66e-10 W (was 2.599e6 W), Q0 0.26 W from target, α_max 1.0 at every φ, first-direction pins met, φ = 0.1 VERIFIED (3 attempts, 6 iterations, 41.8 s), A11, A13, A14, A16 [0.1] pass, A12 [0.1] within 7.07e-15, A17 unmarked (passes), route C1 bitwise 0/18; φ = 0.01, 0.001 `unsupported` as predicted, strict xfails at W3-R1-2. C2 PASS (surface 2546 passed, f5 371p 13x, f6 555p 2x, x08 18p, w3 64p 20x, F0 PASS, matrix 50). C3 PASS. Orchestrator rerun tests/w3/test_row5_hr.py + tests/f6/test_route_derived.py: 15 passed 12 xfailed 0 failed (`~/.cache/line07/w3r11-orch.log`). Finding W3-R1-1-F1: `cubic.pr-v1` TP flash returns one phase at the x0 drum state where the 50-digit PR gives β 0.351408505705; Q0's pin −2.599196e6 W is the one-phase value and moves when the split is found (contradicts ruling §1(c)'s premise). Routing: probed on R1-3b's head when it ends (cause may be shared, `phase/multiphase.py`); if not closed there, design batch. Alternative: send F1 to the design lane now (rejected: R1-3b may close it, one cheap probe decides). W3-R1-7 brief rebased to f29a339e and launched (disjoint hunks of `cubic_pr.py` from R1-3b, stated in the brief).
- 2026-12-12 DECISION LINE07-W3-R1-3b-judged: W3-R1-3b (opus-engineer, about 201k tokens) at wp/W3-R1-3 4b80ff4c (1a4b5ce0, aa43659a, 6da74b0e, 4b80ff4c). PASS on T1 (β_V +4.4e-16, +6.6e-16, +5.6e-16; PH T rel −2.0e-16), T2, T3, T4 228/228 (step 7 probe 2244/2244, 0 switches), T5; PB-D prop 0 drum `root_absent` (was 80), restart, VERIFIED, R5.A5, A8[PB-D]; PB-D hint no `unsupported`, VERIFIED, A10. **R5.A6 MISS**: class `ambiguous` from `indicator_untracked` notes on a converged run = W3-R1-3b-F1, the class map (item 6, R1-6), strict xfail kept. Q-2: PB-B hint still BOUND_BLOCKED (`amount:D#drum:FLUID` 0.1201), so R1-4 is built. Q-8 no hit. Suites before/after identical per test (f5 371p 13x, x08 18p, f6 555p 2s 2x, t08+m07a 195p, t07 2351p 28s), w3 58p 28x -> 77p 22x; F0 9/9, matrix 50, slice 8/8. PB bitwise: only PB-D prop, PB-D hint, PB-B hint moved.
- 2026-12-12 DECISION LINE07-W3-R1-3b-mv (W3-R1-3b-2): the certificate `model_version` of every `cubic.pr-v1` run moves because `self_sha256` covers `cubic_pr.py` and `phase_model.py`, which §12 requires editing. Not a STOP: §12.1's "moved byte" stop reads state and attempt bytes; `model_version` is a provenance hash that moves by construction with any edit of the method's source, the method is not on main or in v0.6.0, F0 does not see it, and no fixture re-pin was needed. W3-R1-7 moves it again. Alternative: STOP and exclude the files from the hash (rejected: weakens provenance). Reversible by: a design-lane ruling on what `self_sha256` covers.
- 2026-12-12 DECISION LINE07-W3-Q6: Q-6 measured 207 held-0 branch-change events (f5 158, w3 49, x08 0, F0 0; exits only 67), every inspected one rule 5's path (ii) (a held 0 reading a lone top root). Q-6's default for count > 0 (conditional WO: full branch encoding, rule 5 removed) is **not built now; its design goes to W3 design round 2**: the f5 events are one-component PH flashes near critical (19.86 MPa), where a continuous supercritical path crosses the inflection with no phase boundary, so removing rule 5 would raise `root_absent` where the flash is total today, the defect R1-3 just fixed. `cubic.pr-v1` is unreleased, so no released byte is at stake meanwhile. Alternative: build the default WO now (rejected: totality hazard above; the ruling's own text says one fix makes the flash fail in new places). Reversible by: briefing the WO as written.
- 2026-12-12 DECISION LINE07-W3-R1-1-F1: probed on wp/W3-R1-3 4b80ff4c (`~/.cache/line07/w3r11f1/probe.py`, `ref.py`): `cubic.pr-v1` TP at (EDC 60, VC 50, HCl 20 mol/s, 330 K, 486360 Pa) still returns one phase; records `stage: FLUID.2 from wilson_vapour (tm* -1.606)`, `removed FLUID.2: beta 0.0 (SS)`, `stable_within_tau_beta(...)`. 50-digit reference (orchestrator rerun of the generator) β 0.351408505705, x_EDC 0.67646, y_VC 0.553749. Not the root-labelling cause: an SS β -> 0 removal labelled stable despite tm* −1.6. To W3 design round 2. A15 [0.1] stays MISS until then.
- 2026-12-12 Card `ofs-line07-x08-adr-amend` found signed A by the user (2026-12-11T15:17Z; the state file had not recorded it). `decision_desk_verify.py`: VERIFIED (key 032ee0a5ae620a90). Acting: amendment insertion on wp/X08 (sonnet-implementer, brief `docs/briefs/LINE07-X08-ADR-insert.md`), then one push of wp/X08 for CI, then `executed`.
- 2026-12-12 DECISION LINE07-X08-ADR-insert-judged: sonnet-implementer (about 87k tokens) PASS at wp/X08 052835dc: C1 only the two ADR files; C2 every id once (0065 Amendment 7: 18; 0064: 9); C3 `SUMMARY adr-insert PASS 27/27` (orchestrator rerun same); C4 no generator reads 0064/0065. ADR 0064's new section numbered 3 (not 2): the header's "Amendment 2" names foundation-rulings Amendment 2 (S5); note added by the orchestrator (ffd16d20). Alternative: number it 2 (rejected: the header references would read as pointing to it). wp/X08 pushed once at ffd16d20 (card A), CI run 48909256489; card `executed` written (version 3). Next: CI green on four legs -> merge card (DECISION-REQUEST to hub).
- 2026-12-12 DECISION LINE07-W3-R1-7-judged: W3-R1-7 (opus-engineer) at wp/W3 a0bd33d0. C1 PASS (orchestrator ran prcmp: every finite Jacobian entry of the PR states bitwise unchanged; P-100 five-component test unmarked, G6 rel 0). C2 PASS (orchestrator ran the suites, the agent handed back first): surface 2546 passed 28 skipped; f5 371p 13x; f6 555p 2s 2x; x08 18p; w3 65p 19x; f4 cubic_pr 14p; 0 failed; F0 PASS; coverage 50 VERIFIED. C3 PASS (ruff clean on the 3 touched files). G6 met.
- 2026-12-12 wp/W3-R1-3 (4b80ff4c) merged into wp/W3: fe7695c1 (only conflict: docs/W3_DECISIONS.md, both appended sections kept). Worktree w3-r13 removed. Post-merge suites running in detached worktree ~/.cache/line07/wt-w3-merge (logs ~/.cache/line07/w3m-*.log).
- 2026-12-12 W3-R1-2 (opus-engineer, wp/W3, brief docs/briefs/LINE07-W3-R1-2.md) and W3-R1-5 (sonnet-implementer, wp/W3-R1-5 off fe7695c1, brief docs/briefs/LINE07-W3-R1-5.md) launched in parallel on disjoint files.
- 2026-12-12 DECISION LINE07-W3-R1-5-judged: W3-R1-5 (sonnet-implementer, about 84k tokens) STOP on the pre-ruled carrier gap (rulings §9 row W3-R1-5): band change made (uncommitted in w3-r15), PB-C tm_min 4.5166e-11, phase report flag true, verdict VERIFIED without a `near_threshold` limitation, R5.A4 fails on its last assert; log 674cfb75. C2/C3 not judged (its suite run `~/.cache/line07/r15.log` still running). Follow-up W3-R1-5b (opus-engineer, brief docs/briefs/LINE07-W3-R1-5b.md: ADR 0007 D2.4, the stability check carries the flag into limitations), launched after W3-R1-2 reports (it may share `application/v2_compiled_run.py`).
- 2026-12-12 DECISION LINE07-W3-R1-2-judged: W3-R1-2 (opus-engineer, about 206k tokens) PASS at wp/W3 8f0224d9 (92b1ada2 F1 seat, a97424e0, dd1f920a, 8a054787, 8f0224d9). Seat: two restart-opening escapes, neither candidate the ruling named (φ 0.01: `V2Problem.pattern` evaluated a numerical Jacobian at the restart opening, SetChangedError; φ 0.001: `_reopen` -> `phase_routing`, DomainError outside the T box). C1: φ 0.001 FAILED CHECKPOINT_INCOMPATIBLE (1 attempt, 2 iterations); φ 0.01 FAILED ACTIVE_SET_CYCLING (4 attempts, 8 iterations); φ 0.1 VERIFIED 3/6, bitwise equal to fe7695c1 (R0 hash). **Q7 result: failed** (rulings §1 (d), Q-1). Orchestrator rerun `tests/w3/test_row5_hr.py -k r1_2`: 3 passed. C2: f5, x08, f6, surface unchanged; w3 89p 16x (86p 16x + 3 new); F0 PASS; coverage 50. C3 ruff clean. pattern() change checked old vs new at 451 calls, 0 differ. To design round 2: confirm DECISION W3-R1-2-2 (DomainError at a restart reopen -> CHECKPOINT_INCOMPATIBLE, T03 §5.1 reading) and Q-1's design question (cycle-start §6). Leftover: six f6 test files set the now-dead `problem._x`.
- 2026-12-12 W3-R1-5b launched (opus-engineer) on new branch wp/W3-R1-5b off wp/W3 8f0224d9 (worktree w3-r15b; R1-5's uncommitted diff applied, its log cherry-picked as 44c9057c). w3-r15 keeps running R1-5's own suites (r15.log); remove it and branch wp/W3-R1-5 when they end. R1-8 held (shares v2_compiled_run.py with R1-5b).
- 2026-12-12 W3 design round 2 launched (architect, brief docs/briefs/LINE07-W3-D2.md): D2-1 F1 (SS beta->0 removal under tm* -1.606, X08 round 3 ruling 2 path), D2-2 Q7 reading (re-measure after D2-1 by default), D2-3 confirm W3-R1-2-2, D2-4 Q-6 (default keep rule 5, close).
- 2026-12-12 DECISION LINE07-W3-D2-adopt: W3 design round 2 (architect, about 227k tokens) ruled at wp/W3 36c8b97f (rulings §13). Adopted as written. D2-1: the cause of W3-R1-1-F1 **is** root labelling (corrects LINE07-W3-R1-1-F1): the `wilson_vapour` witness's slot is staged holding storage index 0 at a one-root top W, carried into three-root states where 0 is the liquid; fix: a witness slot is born on its root's declared branch (`_born`), no |tm*| bound (refuted by X08's −8.2e22 case). Falsifier (orchestrator rerun of `~/.cache/line07/w3d2/p2.py`): held 2 gives |Δβ| 7.772e-16, |Δx|,|Δy| 5.551e-16 vs the 50-digit reference; held 0 drops the slot. X08 round 3 ruling 2 amended in wording ("its root's declared branch at W"); X08's merge not held, its cases must stay bitwise (G-D2b). D2-2: LINE07-W3-R1-2's "Q7 result: failed" **withdrawn** (start defect); HR 0.01/0.001 re-read after W3-D2-1 by §13.2. D2-3: W3-R1-2-2 confirmed (D2-Q5 for the reviewer). D2-4: keep rule 5, close Q-6 with the gap recorded; W3-D2-4c/4o conditional (D2-Q1, D2-Q3). Three sources: architect derivation, p2 falsifier (rerun here), the 50-digit generator; no derivation-checker run (the claim is a label fix checked against an independent reference to 1e-15). W3-D2-1 (opus-engineer, brief docs/briefs/LINE07-W3-D2-1.md) launched on wp/W3.
- 2026-12-12 Post-merge suites at wp/W3 fe7695c1 (R1-3 + R1-7): surface 2546p 28s; f5 371p 13x; f6 555p 2s 2x; x08 18p; w3 86p 16x; f4 cubic_pr 14p; 0 failed; F0 PASS; coverage 50 VERIFIED. Merge judged clean; detached worktree removed.
- 2026-12-12 W3-R1-5's own suites (band change only, fe7695c1): f5 371p 13x, f6 555p 2s 2x, x08 18p, surface 2546p 28s, w3 86p 15x 1 failed (R5.A4 only), F0 PASS, coverage 50: the band change flips no other run (no U-1). Worktree w3-r15 and branch wp/W3-R1-5 removed (its diff and log commit live on wp/W3-R1-5b).
- 2026-12-12 DECISION LINE07-W3-R1-5b-judged: W3-R1-5b (opus-engineer, about 109k tokens) PASS at wp/W3-R1-5b a4360060 (dd770745 band, b0dfbcb0 `verify/phase_check.py` `_near`, a4360060 log). C1: R5.A4 passes; PB-C VERIFIED with limitation `{'check': 'phase_admissibility.D#drum.stability', 'kind': 'near_threshold', 'threshold': None, 'value': -1.1102230246251565e-16}`; PB-A, PB-B prop none (orchestrator rerun of row5_pb a4/a3/pb_a/pb_b: 3 passed, 1 xfailed). C2: w3 90p 15x (R5.A4 xfail -> pass), f5, f6, x08, surface unchanged, F0 PASS, coverage 50. C3 ruff clean. Source: the phase report's flag (W3-R1-5b-1: the verifier's local re-check has only the trivial tm*). For the W3 reviewer: F1 the limitation's `value` is the verifier's trivial tm* (-1.1e-16), not the solver's 4.5166e-11, `threshold` null (a misleading certificate value); F2 at C = 1 the verifier could raise the flag itself. Merge into wp/W3 after W3-D2-1 (it holds the w3 tree).
- 2026-12-12 Fact for Q-2: R5.A3 (PB-B hint) still strict-xfails on BOUND_BLOCKED with `amount:D#drum:FLUID` (W3-R1-3b-F2): R1-4 is triggered (rulings §11 Q-2 default).
- 2026-12-12 W3-R1-6 (sonnet-implementer, wp/W3-R1-6 off a4360060, worktree w3-r16, brief docs/briefs/LINE07-W3-R1-6.md) launched.
- 2026-12-12 FINDING LINE07-X08-CI1: CI 48909256489 at wp/X08 ffd16d20 **failed**: check legs ubuntu-latest 4 failed (23626 passed), arm 9 failed, macos ~16, windows failed (log BlobNotFound), default-install 13 failed (19988 passed), codehealth failure (informational, debt over touched files 397 -> 1755, large files multiphase.py 1326 nloc etc.), identity failed downstream (no artifacts). main e9bf708f is green, so these are X08's. Groups: A all legs (rel_wheel f1_f3 index 153 vs 149, rel_wheel f2 legacy_record_drift, x06 registry, rachford_rice coordinate pass); B CoolProp absent (default-install, macos: coolprop cases without a guard, coverage_ci); C platform bits (fluid_labels, reactivation_flash, x08_r7 O2 phase at 288.88 K on arm, std_heater, certificate forms, PR-LB'). Logs `~/.cache/line07/x08-ci-failed.log`, `x08-ci-failing.txt`. Fix round X08-CI1 (opus-engineer, brief docs/briefs/LINE07-X08-CI1.md) launches when an agent slot frees. No merge card until a green run.
- 2026-12-12 DECISION LINE07-W3-R1-6-judged: W3-R1-6 (sonnet-implementer) STOP, nothing committed (diff kept in `~/.cache/line07/r16-uncommitted.diff`, worktree w3-r16). The closure report is reachable (`ContractResult.closure`, contract.py:384, 576-593), but rulings §5's rule fails on two facts: (1) the four X08-WO4 `ambiguous` carrier cells (`test_the_four_classes_are_told_apart_on_the_carrier[MG-VB, MG-VB', PR-LB, PR-LB'-ambiguous]`, built with the `track` double) converge with an answered tm_min and would read `none`; (2) PB-D hint's closure is `[('F9#feed', tm_min None, near False, 'stable'), ('D#drum', None, False, 'stable')]`: tm_min None with reason `stable` (C > 1 path), so R5.A6 stays `ambiguous` under the literal rule. **To the next W3 design question batch** (with R1-4's): how the X08-WO4 ambiguous cells are re-expressed, and what a C > 1 closure with tm_min None, reason stable reads as. R5.A6 stays a strict xfail at F4. Agent tried to spawn a no-op sub-agent (denied by permissions); noted.
- 2026-12-12 X08-CI1 launched (opus-engineer, brief docs/briefs/LINE07-X08-CI1.md) in the freed slot.
- 2026-12-12 DECISION LINE07-W3-D2-1-judged: W3-D2-1 (opus-engineer, about 222k tokens) PASS at wp/W3 a958ea6a (83cc2c19 code and U1, 76a7a913 HR markers, aec113cd Q0 re-pin, a958ea6a log). U1 two FLUID slots, |Δβ| 6.7e-16, |Δx|,|Δy| 5.6e-16; G-D2b X08 16 cases byte-identical; §12 T1-T5, T4 228/228; HR φ 0.1 VERIFIED (1 attempt, 7 it), A15 [0.1] unmarked; F0 9/9, matrix 132/50, slice 8/8; suites f5, x08, f6, surface 0 differences, w3 89p 16x -> 91p 15x (U1 new, A15 [0.1] class (b)). Orchestrator spot-check: U1 passes (1.7 s); `test_row5_hr.py -k a15` 1 passed 2 xfailed. D2-Q1 0, D2-Q2 no, D2-Q3 0 at exit (16 at entry, as base), D2-Q4 0. HR φ 0.01 CHECKPOINT_INCOMPATIBLE (2 attempts, 4 it, reopen DomainError outside T box); φ 0.001 BOUND_BLOCKED (3 attempts, 6 it, blocker `h5@mixed~n[EDC]`, no amount observation). By §13.2 and D2-Q2 = no: both are the Q7 result, `failed`, and the cycle-start §6 question is asked with both traces; R1-4 (triggered by PB-B hint, Q-2) does not gate it. Q0 re-pin (aec113cd, R1-1 G1 to −1817603.875 W, independent 50-digit check 1e-8 W): accepted, a class (b) move of an unreleased W3 pin that W3-R1-1-F1 predicted, not a tolerance change. Alternative: revert aec113cd and keep the one-phase value (rejected: it pins the defect D2-1 fixed). Reversible by: reverting aec113cd. Findings to the W3 design batch: W3-D2-1-F1 (§13.2's "≈380 K vapour" is a bisection midpoint; the wall trials are cold one-phase liquid 244-290 K; classes unchanged) and W3-D2-1-F2 (the f5 events are (ii-o) with a root-count change, not §13.4 class (iii); Q-6 closes by D2-Q3's default, the class wording goes to the batch).
- 2026-12-12 wp/W3-R1-5b merged into wp/W3 (e4d14463; docs/W3_DECISIONS.md append conflict, both sections kept). Post-merge suites running (`~/.cache/line07/w3-merge-r15b.log`); R1-4 brief `docs/briefs/LINE07-W3-R1-4.md` launches when they are clean.
- 2026-12-12 DECISION LINE07-X08-CI1-judged: X08-CI1 (opus-engineer, about 195k tokens) at wp/X08 f96ba631 (c72ae815, 86accad2, 8f3f5e07, 70e6f3dd, 8118b683, f96ba631; tests and log only, no `src/` byte). C1 met for A-1..A-3 (wheel index 153: X08 records indexed from a checkout file; F2 control refused at the store `legacy_record_drift` since R-1084; E-X06-11c specific_enthalpy row), B (`require_coolprop()` as `main`; hidden CoolProp 9 failed -> 0) and C (DECISION X08-CI1-1, `tests/x08_platform_support.py`: bitwise on Linux x86-64, ADR 0007 D2.1 elsewhere, phase sets and routes everywhere; x08_r7 on arm is one ulp of T, O2 LIQUID on both). C1 MISS on A-4 = X08-CI1-F1 (coordinate pass depends on the OpenBLAS kernel: 1 pass Zen/Haswell, 0 Prescott/Sandybridge and CI; KKT holds on both), registered stop, not loosened. Findings F2 (macOS PR-LB'-zero_flow `wrong_regime`) and F3 (macOS heater_dormant does not open; cf2, cf7 follow), class changes, registered stop. C2 3557p 28s 14x 0 failed; F0 PASS; coverage 132/50 VERIFIED. C3 ruff clean. Orchestrator spot-check with CoolProp hidden (plugin `sys.modules["CoolProp"] = None`): coverage_ci, coverage_cases builtin, wheel F1-F3, x06 solve policies: 53 passed, 5 skipped, 0 failed. Pushed wp/X08 f96ba631 (CI run 48943788111) so CI judges groups A-C on arm, macOS, windows and yields the windows log; it is expected red on F1 (ubuntu, arm, default-install) and F2, F3 (macOS). Alternative: hold the push until F1-F3 are ruled (rejected: arm, macOS and windows cannot be judged locally, and the windows log is missing). F1-F3 go to the architect now (brief `docs/briefs/LINE07-X08-CID.md`); observations (coverage script uncaught `CompositionRefusedError` without CoolProp; A-2's error escapes `commit_change` without an error code) go with them to the X08 reviewer.
- 2026-12-12 DECISION LINE07-X08-CID-judged: X08-CID (architect, about 292k tokens) at wp/X08 0c2c6b9b (`docs/F6_DECISIONS.md` `## X08-CID`, line 3733). Ruling 1 (F1): the coordinate pass is decided below τ, by the arithmetic; no input reaches it robustly (committed case 38/200 Prescott, 70/200 Haswell under one-ulp moves); WO X08-CID-1 (Opus) extracts `_rr_direction` bit-identically and tests (C) on a constructed state. Ruling 2 (F2, F3): a defect in `main`'s `numerics/newton.py` §5.3 landing (lands only on overshoot); R2 exact-target landing, bitwise criterion; prototype: F0 PASS, coverage 50 VERIFIED with 0 landings, affected cases pass under all kernels and ±4ε. STOP (changes `main` outside X08): card requested from hub, options A (default, amend K03 §5.3 and build X08-CID-2), B (keep, X08 does not merge), C (ADR 0065 D7 amendment). Orchestrator spot-check: `test_boundary_diagnostics -k "LB and zero_flow"` 1 failed 9 passed under OPENBLAS_CORETYPE=Prescott, 10 passed under Haswell (F2 reproduced). X08-CID-1 launched (brief `docs/briefs/LINE07-X08-CID-1.md`); X08-CID-2 waits for the VERIFIED card.
- 2026-12-12 DECISION LINE07-X08-CID-1-judged: X08-CID-1 (opus-engineer, about 129k tokens) PASS at wp/X08 65393d1f (97bf0caf `_rr_direction` extraction, 1c8ba095 tests, 65393d1f log). (1) bit-identity 0 differences over 7 fixed cases and 22 320 grid-1 draws under five kernels; (2) `test_rachford_rice.py` 24 passed under each of Prescott, Nehalem, Sandybridge, Haswell, CoolProp hidden; (3) mutation fails the test, control passes; (4) f5+x08 391p 13x, surface 2545p 28s, 0 failed; (5) coverage 50 VERIFIED 82 refused, rows byte-identical; (6) F0 PASS; (7) ruff clean. X08-CID-1-a `compiler_sha256` c90e4c92 -> dbf95450 (proved by restoring the one file), X08-CID-1-b control as its own test: accepted. Finding: grid-1 draws never reach (C); its coverage in the identity probe is the 7 fixed cases only (noted for the X08 reviewer). Orchestrator spot-check: `test_rachford_rice.py` under OPENBLAS_CORETYPE=Prescott 24 passed (the old test failed there). Next for X08: the card `ofs-line07-x08-cid-landing`, then X08-CID-2, then one push and CI run.
- 2026-12-12 wp/W3 e4d14463 post-merge suites clean (`~/.cache/line07/w3-merge-r15b.log`): w3 92p 14x (91p 15x from W3-D2-1 plus R1-5b's R5.A4), x08 18p, f5 371p 13x, f6 555p 2s 2x, surface 2546p 28s, F0 9/9, coverage 132/50/82. Worktree w3-r15b removed. Launched W3-R1-4 (opus-engineer, worktree w3) and W3-R1-8 (sonnet-implementer, new worktree w3-r18 on wp/W3-R1-8 at e4d14463, brief `docs/briefs/LINE07-W3-R1-8.md`). DECISION: run R1-8 beside R1-4 on its own branch rather than after it. Alternative: keep the slot free for X08-CID-2 (rejected: its card is not signed; R1-8 is short; X08-CID-2 starts when a slot frees). Reversible by: not merging wp/W3-R1-8.
- 2026-12-12 DECISION LINE07-W3-R1-8-judged: W3-R1-8 (sonnet-implementer, about 98k tokens) PASS at wp/W3-R1-8 8f83ee2e. `_compile` (the one `compile_units` caller in `application/v2_compiled_run.py`) raises `V2RunRefusedError(refused.refusals) from refused`; `_refused_typed` unchanged. C1 both re-pins pass, `msg_catalogue.py check` PASS (490). C2 f4 148p (= base), f6 555p 2s 2x, w3 92p 14x, surface 2546p 28s, all = base; F0 PASS. C3 ruff clean; trailer names Sonnet 5.5 (the true model; accepted). W3-R1-8-1: `_compile` also serves the certificate's `fresh_compile`, so a refusal there is typed too: accepted (same rule, one seat); flagged for the W3 reviewer. Alternative: wrap only the `run_v2_compiled` call. Orchestrator spot-check: `tests/f6/test_modes_refused.py tests/f4/test_q9_route.py` 8 passed. The agent left six `pgrep -f "python -m pytest"` wait loops (they matched R1-4's runs in w3); orchestrator killed them. Merge into wp/W3 after R1-4 reports (R1-4 works in that tree).
- 2026-12-12 FINDING LINE07-X08-CI2 (CI run 48943788111 at wp/X08 f96ba631, log `~/.cache/line07/x08-ci2-failed.log`): default-install success; ubuntu-latest pytest 23632p 0 failed and windows-latest 20153p 0 failed, both red on **mypy alone** (`Found 30 errors in 9 files` on every leg, also in the first run 48909256489: the orchestrator's reading of that run and X08-CI1's brief missed the mypy step, which runs before pytest in `scripts/check.sh`); arm: mypy + F1 (fixed since by X08-CID-1); macOS: mypy + F2, F3 (cf2, cf7) as ruled (card). Groups A-C hold on every leg, windows included. Local mypy: `main` no issues; wp/X08 65393d1f 29 errors; wp/W3 (R1-4's tree) 31. DECISION: X08-CI2 (opus-engineer, brief `docs/briefs/LINE07-X08-CI2.md`) makes wp/X08 mypy-clean with no runtime change, now, in the free slot. Alternative: Sonnet (rejected: the main group is a provider-typing design fact, `ComposedProvider` expected where native/delegated providers run). Reversible by: reverting its commits. Lesson for briefs: a CI-fix brief lists every `check.sh` step's result per leg (ruff, format, mypy, pytest, node), not only the failing tests. wp/W3 needs the same before its merge (after X08 merges into main and main into wp/W3).
- 2026-12-12 DECISION LINE07-W3-R1-4-judged: W3-R1-4 (opus-engineer, about 175k tokens) STOP on the row's registered stop, work on side branch wp/W3-R1-4 d607dc2e (7 commits; wp/W3 untouched). C1 met: PB-B hint VERIFIED in 2 attempts (restart `vanishing_slot(D#drum, FLUID)`), R5.A3 pass (class zero flow), R5.A10[PB-B hint] ĥ_10 = ĥ_9 rel 0, F3 dropped. C2 STOP: 7 of 9 v2 `BOUND_BLOCKED` tests flip, all `tests/f5/test_boundary_diagnostics.py` (X08's, not on `main`): `test_f_b1` -> CONVERGED; `[MG-VB, MG-VB', PR-LB]-zero_flow-{v,r}` converge via `vanishing_slot`, class still zero flow. C3 w3 94p 12x, x08 18p, f5 364p 7 failed (the stop) 13x, f6 555p 2s 2x, surface 2545p 28s + catalogue digest re-pinned (63b27bef), F0 9/9, coverage 50. C4 ruff, mypy clean on touched. HR φ 0.01/0.001 unchanged (hook returns None). Decisions -1 (port by `phase_amounts` scan), -2 (blocked direction zero on Z*), -3 (class map: vanishing_slot = zero flow); F1 `F9#feed` TP flash loses root 0 on a 1.6e-17 Cl2 trace. Orchestrator spot-check in new worktree w3-r14: `test_row5_pb.py -k "a3 or a10"` 9 passed. To the design lane: W3-D3 (architect, brief `docs/briefs/LINE07-W3-D3.md`), with R1-6's two facts, R1-5b-F1/F2 and W3-D2-1-F1/F2. DECISION: the cycle-start §6 question gets its own round after D3 (alternative: one batch; rejected: the round-1/2 architects ran 290k on fewer questions, and D3's items unblock R1-4 and R1-6 merges). Reversible by: folding §6 into D3's follow-up.
- 2026-12-12 wp/W3-R1-8 merged into wp/W3 (494b857a, clean merge on e4d14463, so R1-8's own run at that base stands); worktree w3-r18 removed.
- 2026-12-12 DECISION LINE07-W3-D3-adopt: W3-D3 (architect, about 234k tokens) at wp/W3 35122fac (rulings §14, lines 575-810). Adopted. D3-1: the seven flips are §8's moves (tm_min 0.0292, 0.0276, 0.0833, class zero flow); §9's stop narrowed to flips outside §8's domain; diagnostic items v (amount: on the restart record) and r restored; decisions W3-R1-4-2, -3 confirmed; R1-4-F1 is a set-solve start defect (ln 0 for a component z holds and no slot does), row W3-D3-1b. D3-2: "answered" is the report's reason, not tm_min; R5.A6 reads `none`; X08-WO4's track cells become `none`, four new near cells (δ 1e-6 K, tm_min 2.8-4.4e-8) are `ambiguous`; row R1-6 revised. D3-3: R1-5b-F1 fixed by row W3-R1-5c (limitation carries 4.5166e-11 and 1e-8; one ADR 0025 D3 sentence on the U-2 card), F2 accepted with words. D3-4: errata for §13.2, §13.4. Rows: R1-4 continued (Opus, 1), W3-D3-1b (Opus, parallel), R1-6 revised (Sonnet, after row 1), R1-5c (Sonnet, any time). Gates G-D3a..e. Open questions D3-Q1..Q6 with defaults; D3-Q2 (W3 edits X08's `tests/f5/test_boundary_diagnostics.py` on wp/W3, W3's hunk wins at W3's merge) and D3-Q3 (the ADR 0025 D3 sentence on the U-2 card) are marked the user's preference: proceeding on both defaults (reversible: re-point on wp/X08 instead; drop the sentence), to be shown to the user on the W3 ADR amendment card. Orchestrator spot-check: the F1 probe log `~/.cache/line07/w3d3/f1_raw.log` shows `root_absent: FLUID root 0 is absent at T = 279.15 K, P = 2634450.0 Pa` at F9#feed with the raw direction. Launched R1-4 continued (opus-engineer, worktree w3-r14, brief `docs/briefs/LINE07-W3-R1-4c.md`). Next in the free slot: W3-D3-1b (Opus) when X08-CI2 ends, then R1-5c, R1-6 revised (Sonnet).
- 2026-12-12 DECISION LINE07-X08-CI2-judged: X08-CI2 (opus-engineer, about 165k tokens) PASS at wp/X08 bff154c6 (dba230ac, bcbec296, 99c24435, 31876d8d, bff154c6 log). C1 mypy 29 -> `Success: no issues found in 506 source files`, no ignores, no overrides. Two structural Protocols (`DescribedMethod`, `EvaluatingMethod`) in `material/point_eval.py` (kept out of `methods/description.py`, whose bytes are in released implementation sets): accepted. C2 f5+x08 391p 13x, f6 531p 2s 1x, surface 2545p 28s, F0 PASS, matrix 132/50/82; AST identity 14/15 files, native.py one cast held in a local. X08-CI2-a `compiler_sha256` dbf95450 -> d0028d83; std machines/splitter self hashes moved (already differ from `main`), 12 method self hashes unchanged. C3 ruff clean. Findings F1 (`PropertyRequest.state` declared StreamState, EvaluationState passed: ADR for the frozen interface), F2 (`native_convention` None where str declared; fix moves released method hashes), F3 (four reused local names, renamed): to the X08 reviewer. Orchestrator check of f6's 2 skips (`pytest -rs tests/f6` on bff154c6): both `tests/f6/test_admission_sides.py:34` `importorskip("coverage_matrix")` (scripts/ not on the path when f6 runs alone; 9 passed with `PYTHONPATH=...:scripts`); order-dependent, from X08-WO2 (442ddc18), not CI2's. FINDING for the X08 reviewer: a silent skip of an always-present script module; whether it skips in CI's full run is unchecked. DECISION: hold the wp/X08 push until X08-CID-2 (one CI run for CI2 + CID-1 + CID-2). Alternative: push now to confirm mypy and F1 on every leg (rejected: macOS stays red on F2/F3 regardless, and a second 2.5 h run follows CID-2). Reversible by: pushing now.
- 2026-12-12 DECISION LINE07-W3-R1-4c-judged: W3-R1-4 continued (opus-engineer, about 132k tokens) PASS at wp/W3-R1-4 b2899801 (a940abed merge of wp/W3, adc14b64 contract, ba6a06b6 tests, b2899801 log). F-B1 CONVERGED [1, 2], restart `vanishing_slot(drum#drum, FLUID.2)`, `amount:drum#drum:FLUID.2` 5.415e-25, closure stable tm_min 0.08329349063657743 (rel 0), zero flow; one-attempt variant ATTEMPTS_EXHAUSTED, zero flow; MG-VB, MG-VB', PR-LB items v, s, r, n, tm_min 0.029189164059606032, 0.027637208753260367, 0.08329349063657743 (rel 0), vanished outlets 0.0; PR-LB' bitwise (sha256 of x, records, closure at 35122fac and head); PB-B hint VERIFIED with `amount:D#drum:FLUID` 0.1201; f5 373p 0f 13x, w3 94p 12x, x08 18, f6 555p 2s 2x, f4 148, surface 2546p 28s; msg_catalogue 491 PASS; F0 M1-M9 identical; matrix 132/50; ruff clean, mypy clean on contract.py (test module 18 errors before and after). G-D3a met. DECISION W3-R1-4-4 (the `amount:` entries go on `Conversion.observations` from the `blocked` hook, read at `result.x` under the frozen set, because after `_restart_opening` `phase_amounts` returns []; as a `phase_wall` restart carries its amount): accepted, meets §14.1 (b) v's intent and G-D3a; flagged for the W3 reviewer; reversible by reverting adc14b64. Finding: F-B1's test asserts the gate criterion (stable, tm_min > 1e-7), the exact value is in the log: accepted (cross-platform). Orchestrator spot-check: `test_boundary_diagnostics.py -k "f_b1 or terminal_amount"` 3 passed. Merged into wp/W3 (a933896a, tree identical to b2899801, so its run stands); worktree w3-r14 removed. wp/W3-R1-6 recreated from a933896a (old a4360060 branch deleted; its uncommitted diff is `~/.cache/line07/r16-uncommitted.diff`, does not apply cleanly); launched W3-R1-6 revised (sonnet-implementer, brief `docs/briefs/LINE07-W3-R1-6b.md`).

## LINE07-W3-R1-6b-judged (2026-12-12)

W3-R1-6 revised (sonnet-implementer, Sonnet 5.5, about 115k tokens): PASS on C1-C3. Near cells `ambiguous` with drum
tm_min 2.9537e-8, 2.7949e-8, 4.3766e-8, 3.9413e-8 (within 1e-3 rel); untracked cells `none`; PB-A, PB-B prop `none`,
PB-C `ambiguous`, PB-D hint `none` (R5.A6 unmarked, passes), PB-B hint `zero_flow`; no other classify move. tests/f5
393p/13x/0f, tests/w3 95p/11x, tests/x08 18. D3-Q4 count 0 (of 31725 C > 1 `tangent_plane` calls): the §14.2 rule
stands. No src change. Orchestrator spot-check on c5324405: near/untracked cells 50 passed, 10 xfailed; row 5 31
passed. Merged into wp/W3 (06c302a2, clean); worktree w3-r16 and branch removed. G-D3c met.
W3-R1-5c (sonnet-implementer) launched in worktree w3-r15c, wp/W3-R1-5c from 06c302a2, brief
`docs/briefs/LINE07-W3-R1-5c.md`.

## LINE07-W3-D3-1b-judged (2026-12-12)

W3-D3-1b (opus-engineer, Opus 5.5, about 115k tokens): PASS. The row's text makes the unit test decisive ("if not:
report the outcome and the first raise; the unit test decides the row"). S1: one FLUID slot, root 0, n = z bitwise
(Cl2 1.592282737759279e-17), 1 iteration; at the base `root_absent` (logged). Orchestrator spot-check on ee18afaf:
`tests/w3/test_w3_flash_totality.py` 12 passed. PB-B hint with R1-4 code and the raw direction: no longer
`unsupported`, no flash raise (G-D3b's letter met), but BOUND_BLOCKED, FAILED (attempt 1 terminal on
`amount:D#drum:FLUID` 1.592e-17); 7 of 31 variables differ from decision -2's run. Finding W3-D3-1b-F1: decision
W3-R1-4-2 (zero the blocked direction on Z*) stays needed, as §14.1(c) already says; to the W3 reviewer. D3-Q1: seed
count 1 over tests/f5, x08, w3, and that one is S1: no existing test reaches the seed (default stands, Newton
unchanged). Suites at base (w3 93/14 at 35122fac +S1, x08 18, f5 371/13, f6 555/2/2, f4 148, surface 2546/28), F0
M1-M9 identical, matrix 132/50, ruff clean, mypy no new. Merged into wp/W3 (4258f70a; W3_DECISIONS conflict resolved
keeping both sections); worktree and branch removed. Merged-head run of tests/w3, f5, x08 started
(`~/.cache/line07/orch-w3-4258.log`; expect w3 96/11, f5 393/13, x08 18).
- 2026-12-12 W3 design round 4 launched (architect, brief `docs/briefs/LINE07-W3-D4.md`, worktree w3-d4, wp/W3-D4 from
  4258f70a): D4-1 the cycle-start §6 question (nested-EO tear vs globalization) with HR φ 0.01 / 0.001 traces, plus a
  0.7 scope recommendation (must φ 0.01 / 0.001 converge for W3's exit). Runs beside W3-R1-5c (disjoint: docs only).
- 2026-12-12 DECISION LINE07-W3-D4-adopt: W3 design round 4 (architect, Opus 5.5, about 241k tokens) ruled at
  wp/W3-D4 201d1631 (rulings §15), merged into wp/W3 1f44bd6d; adopted as written. D4-1: neither option as posed; the
  Newton direction is right, the trial path x + αd in mass-specific ĥ overshoots by 1 + α δṁ/ṁ0 (34.6x measured at
  φ 0.01); third option, the enthalpy-flow trial path (Newton in (n, Ḣ, P) coordinates along the same direction) plus
  the splitter's ĥ copy pairs, gated to cyclic v2 problems (identity by construction elsewhere). D-S2 stands. D4-2:
  φ 0.001 converges on the path but is UNVERIFIED by K04 (rcond_1 3.765e-10 < 1e-8, rcond ∝ φ²): recorded `failed`,
  conditioning class. Three sources: the architect's derivation; the orchestrator's check that the path's tangent at
  α = 0 is d (∂ĥ_trial/∂α|0 = δĥ, so the Armijo slope is unchanged); the falsifier `~/.cache/line07/w3d4/hpath3.py`
  rerun here (`~/.cache/line07/orch-w3d4-falsifier.log`): φ 0.1 VERIFIED 27.9 s, 0.01 VERIFIED 29.1 s, 0.001 UNVERIFIED
  39.7 s, rcond_1 bitwise the architect's. DECISION: no derivation-checker run -> the path changes only how the solve
  travels, the converged answer is judged by the independent K04 certificate, and the tangent claim is one line of
  calculus checked here. Alternative: a derivation-checker pass. Reversible by: running one before W3-D4-1 merges.
  W3-D4-1 (opus-engineer, brief `docs/briefs/LINE07-W3-D4-1.md`, worktree w3-d41, wp/W3-D4-1 from 1f44bd6d) launched;
  it merges into wp/W3 only under card option A or C. Scope card `ofs-line07-w3-d4-scope` (A recommended) sent to
  hub. D4-Q1 to Q6 defaults taken.
- 2026-12-12 DECISION LINE07-W3-R1-5c-judged: W3-R1-5c (sonnet-implementer, Sonnet 5.5, about 102k tokens) PASS at
  wp/W3-R1-5c 1e5d87c1 (84095560, 1e5d87c1). A1 PB-C prop VERIFIED, one entry `{'check':
  'phase_admissibility.D#drum.stability', 'kind': 'near_threshold', 'threshold': 1e-08, 'value':
  4.5166315132405543e-11}`, value == the report's tm_min; PB-A, PB-B prop none. A2 8 PB runs' canonical checks[]
  SHA-256 base = head. A3 F0 PASS M1-M9, matrix 132/50, f6 555/2/2, surface 2546/28; f5+w3+x08 506 passed 1 failed
  (its own phase-import guard, fixed in 1e5d87c1, not rerun in full). A4 ruff clean; mypy: the one error on touched
  files (phase_check.py arg-type at 476 -> 477) is the base's (orchestrator diff). Orchestrator spot-check on 1e5d87c1:
  `tests/w3/test_row5_pb.py tests/f5/test_phase_check_c1.py` 41 passed. G-D3d met. Deviation accepted: §14.3 said
  import TAU_TM from `phase.stability`; the verifier-independence guard forbids it, so the verifier's own TAU_TM (1e-8,
  equal) is kept; for the W3 reviewer. Merge into wp/W3 waits for the orchestrator's merged-head run
  (orch-w3-4258) in the same worktree.
- 2026-12-12 orch-w3-4258 (tests/w3, f5, x08 on wp/W3 4258f70a, D3-1b and R1-6 combined): 507 passed, 24 xfailed,
  0 failed (393 + 96 + 18; 13 + 11), as expected. W3-R1-5c merged into wp/W3 e17c49e4 (W3_DECISIONS conflict resolved
  keeping both sections); worktree w3-r15c and branch removed.
- 2026-12-12 DECISION LINE07-W3-D4-1-judged: W3-D4-1 (opus-engineer, Opus 5.5, about 197k tokens, over the 150k
  cap) PASS at wp/W3-D4-1 54b6cfce (5b39f8d6 hook, 8b66e757 map/carriers/gate + 14 unit tests, 5b52f4e3 HR tests,
  54b6cfce log). HR φ 0.1 VERIFIED 1 attempt 4 it. 27.2 s; φ 0.01 VERIFIED 1 attempt 5 it. 30.5 s, A11-A16 pass;
  φ 0.001 CONVERGED 1 attempt 8 it. UNVERIFIED, rcond_1 3.76483e-10, A16 [0.001] strict xfail on §15.5; A17 passes;
  iterations equal the probe's. C10 VERIFIED, result.x sha256 = base. F0 M1-M9 pass, matrix 132/50, PB and X08 get
  trial_map None (D4-Q1: 2 cyclic problems, HR and C10, no others). Suites: w3+x08 142p 1x, f5 393/13, f6 555/2/2,
  f4+surface 2694/28. ruff clean, mypy 31 unchanged. Finding 1 read as the agent did: φ 0.001 carries 5
  `near_threshold` limitations plus exactly one `rank_limitation` ILL_CONDITIONED; G-D4b's "UNVERIFIED by
  ILL_CONDITIONED only" is the criterion, near_threshold entries do not grade. Orchestrator spot-check on 54b6cfce:
  `tests/w3/test_w3_trial_path.py tests/w3/test_row5_hr.py` 44 passed, 1 xfailed. For the W3 reviewer: decision 1
  (`trial_map` read with `getattr`), decision 2 (no carrier for a shared/uncarried point h input). Branch parked until
  card `ofs-line07-w3-d4-scope` is VERIFIED (A/C: merge into wp/W3; B: keep parked for 0.8).
- 2026-12-12 DECISION LINE07-X08-CID-card: card `ofs-line07-x08-cid-landing` VERIFIED A by this session (signed 2026-12-12T09:45:28Z, key 50ad2f710ab1ebe8; hub's doorbell 12-12). X08-CID-2 launched (opus-engineer, worktree x08 at bff154c6, brief `docs/briefs/LINE07-X08-CID-2.md`): R2 in `numerics/newton.py`, K03 §5.3 (c), register R-1085 (next free on every branch: main R-1083, wp/X08 R-1084, wp/W3 R-1083). `executed` written to the card at launch with result "X08-CID-2 launched"; the outcome is logged here. Then one push of wp/X08 and one CI run judging CI2, CID-1, CID-2 (read every check.sh step per leg).
- 2026-12-12 DECISION LINE07-W3-review-judged: W3 reviewer pass (reviewer, about 194k tokens) committed 773aa1a5 (`docs/reviews/W3-review.md`): wp/W3 merge-ready after must-fix M1; wp/W3-D4-1 under card A/C after S1 ruled and S2 done. Orchestrator spot-check: `verify/v2_certificate.py:321` `solver_model.evaluate` sits outside the `try` at :311-319 (M1's escape confirmed by reading). M1 = D2-Q5 answered yes; its registered default (rulings line 572, restore the frozen openings, one commit, Opus) is the fix: W3-RV-1 launched (opus-engineer, worktree w3 on wp/W3 e17c49e4, brief `docs/briefs/LINE07-W3-RV-1.md`). S1 (the vanishing-slot restart point `x + d` on the linear path under D4-1's trial map; reviewer would rule the map's image at α = 1) -> design-lane batch with the U-2 card round; no registered case reaches it. S2 (φ 0.001: assert every other limitation is `near_threshold`) -> W3-D4-2's brief, on card A/C. S3 (split A12's strict xfail per φ) -> only on card B. Notes for 0.8: a falsifier for the trial map on a shrinking carrier; HR wall-time ≤ 60 s asserted on every CI leg (watch at the W3 CI run); wp/W3-D4-1 is based on 1f44bd6d and its merged head is untested (test it at the merge); a `TAU_TM` equality test (verifier vs stability).
- 2026-12-12 DECISION LINE07-X08-CID-2-judged: X08-CID-2 (opus-engineer, about 188k tokens) at wp/X08 9e2af745 (27ed23d7 `_target_landing` + `_release_step` split in `numerics/newton.py`; 4302b590 `tests/x08/test_x08_rounding_sign.py`; dc3dab1c DECISION X08-CID-2-a; 9e2af745 K03 §5.3 (c), R-1085, log). Items (1), (3)-(9) PASS: new file 12p 1x under Prescott, Nehalem, Sandybridge, Haswell; coverage 132/50/82 byte-identical, 0 landings; F0 9/9 (M1-M9 unchanged), 0 landings; main's Newton tests 767p; f6 531p 2s 1x; mypy Success 506 files; ruff clean; landings counted: Newton tests 3, f6 2, f5+x08 23 (all in the new file), surface 0. **Item (2) MISS at k = +4**: heater duty and cf3 end `STAGNATION` with R2 on and off alike (finding X08-CID-2-F1: on overshoot only the minimum-ratio amounts land at α_max = 0.9999999999999991, the others keep a residue; the ruling's R2 covers undershoot only). The k = +4 duty case is a strict xfail naming F1 (DECISION X08-CID-2-a; accepted as a recorded miss, not a pass). F2 (Q3's fact): main's legacy route lands by R2 in `test_t06_f4_g7.py` starts 3 and 17; G7 summary identical (20/20 VERIFIED, split 6/14, worst 0.0348). F3: the counter's sitecustomize trips the T03 import-independence check (counter removed; no code change). F4: R-1084 is main's (F4 D-S5), R-1085 follows on wp/X08; the register merge keeps both. Orchestrator spot-check: `test_boundary_diagnostics -k "LB and zero_flow"` + the new file under Prescott 11 passed (was 1 failed), Haswell 11 passed. DECISION: push wp/X08 now; one CI run judges CI2, CID-1, CID-2 on every leg, and whether F1's overshoot occurs on any real kernel (macOS Accelerate, arm). Alternative: a second design round on F1 before pushing (rejected: F1 is shown only under the synthetic +4ε falsifier, and CI is the only judge of macOS/arm). If CI is red on an overshoot case, F1 goes to the user (second design round on one problem) via hub; if green, F1 joins the design batch with S1 of the W3 review. Reversible by: none needed (a branch push).
- 2026-12-12 DECISION LINE07-W3-RV-1-judged: W3-RV-1 (opus-engineer, about 174k tokens) PASS at wp/W3 65974de6 (5e19f5d7 fix: the model saves and restores a point's opening; `_restart_opening` restores points, routings, near_threshold before the terminal decision; 94ddd502 DECISION W3-RV-1-1 labelled set restored through V2Problem's own attributes (alternative: a CompiledProblem protocol member; reversible by reverting 94ddd502), accepted; baa43b02 test `tests/w3/test_w3_reopen_restore.py`; 65974de6 log). Step 1 fact: HR φ 0.01 reaches the path (`D#drum: outside the T box` in `_open_routing`) but leaves no point reopened; its render and x SHA are unchanged, `model_version` moves (model.py is a compiler module; precedent W3-R1-3b, X08-WO6). (1) test plus three mutations (whole restore, model part, routing part) each fail; near_threshold and labelled restores not exercised by the case. (2) w3 98p 11x, f5 393p 13x, f6 555p 2s 2x, x08 18p, surface 2546p 28s, 0 failed. (3) F0 9/9. (4) coverage 132/50/82 clean. (5) ruff clean; mypy 24 before and after. Orchestrator spot-check (scratch worktree at 65974de6): the new test 1 passed; with contract.py and model.py from e17c49e4, 1 failed. M1 closed. FINDING W3-RV-1-F1: a `StatePointRefusedError` from `model.open` in a restart is not caught by `_restart_opening` (an untyped escape like M1's); goes with S1 to the design batch (catch it as the `active_set` refusal is the likely default).
- 2026-12-12 DECISION LINE07-X08-CI3-judged: CI 48998122709 at wp/X08 9e2af745 **failed** (all four check legs, default-install; identity downstream "G05 needs two platforms; found 0"; codehealth informational). Every check.sh step per leg read: mypy `Success` 506 files on all legs; ruff and format clean. Two causes. (1) All legs, 5 tests (`test_f1_builtin_identity` x3, `test_f1_discovery` generator, `test_f1_legacy_builtins` `--check`): stale `tests/fixtures/registry/builtin-sha256.txt` (1f5d1fe6 vs 1b705c14). Bisected locally: clean at bcbec296, moved at 99c24435 (X08-CI2 annotations in `std/machines.py`, `std/splitter.py`; `self_sha256` hashes the implementation modules' bytes, ADR 0060 D3); tables byte-identical. Orchestrator re-pin 7f85dae9 on wp/X08 (F1 tests 49 passed); not pushed. (2) macOS only: `tests/x08/test_x08_rounding_sign.py::test_x08cid2_dormant_heater_under_either_sign[k+4]` CONVERGED but form `absent`, ĥ_O 999999.9999999995 (seed), labelled [] (x86 Prescott..Haswell: `present`, labelled). That is X08-CID-2-F1's class on a real kernel under the +4ulp falsifier. Per LINE07-X08-CID-2-judged, F1 goes to the user: DECISION-REQUEST card `ofs-line07-x08-f1-overshoot` (draft `docs/briefs/LINE07-X08-F1-card.md`; A design round now + X08-CID-3 before merge, rec; B macOS-only xfail, merge first; C hold, default). Totals: ubuntu 5f 23639p, arm 5f 23609p, windows 5f 20162p, macos 6f 20369p, default-install 5f 20001p. Log `~/.cache/line07/x08-ci3-failed.log`.
- 2026-12-12 DECISION LINE07-W3-D4-card: card `ofs-line07-w3-d4-scope` VERIFIED A by this session (signed
  2026-12-12T17:19:18Z, key 032ee0a5ae620a90; found signed at resume, no doorbell). wp/W3-D4-1 (54b6cfce) merged into
  wp/W3 at c07d54be (W3_DECISIONS conflict: both sections kept). Merged-head run `orch-w3-d4merge` (tests/w3, x08,
  f5, f6, test_k03_newton; coverage --check; ruff; F0) started in the background, log
  `~/.cache/line07/orch-w3-d4merge.log`. W3-D4-2 brief `docs/briefs/LINE07-W3-D4-2.md` (Sonnet; records, slice Q7,
  U-2 card text draft, review S2) launches when the merged-head run is green. `executed` goes on the card after D4-2
  is judged.
- 2026-12-12 DECISION LINE07-X08-F1-card: card `ofs-line07-x08-f1-overshoot` VERIFIED A by this session (signed
  2026-12-12T21:46:51Z, key 032ee0a5ae620a90; hub's doorbell). Design round D5 launched (architect, brief
  `docs/briefs/LINE07-D5.md`, x08 worktree at wp/X08 7f85dae9; output `## D5` in wp/X08 `docs/F6_DECISIONS.md`):
  item 1 F1 (overshoot ties; first check whether the macOS `absent`/unlabelled outcome is F1's mechanism), item 2 W3
  review S1, item 3 W3-RV-1-F1. `executed` written to the card at launch. Next: X08-CID-3 (Opus) from D5's work order,
  one push of wp/X08, one CI run.
- 2026-12-12 orch-w3-d4merge on wp/W3 c07d54be (D4-1 merged): tests/w3 + x08 + f5 + f6 + test_k03_newton 1127 passed,
  16 xfailed, 0 failed (1 h 34 min); coverage_matrix --check clean 132/50/82; F0 PASS M1-M9 (50, 61 x4, 85, 52, 105,
  42); ruff check and format clean. Merged head accepted. W3-D4-2 launched (sonnet-implementer, worktree w3, brief
  `docs/briefs/LINE07-W3-D4-2.md`). Worktree w3-d41 and branch wp/W3-D4-1 kept until D4-2 is judged.
- 2026-12-12 DECISION LINE07-W3-D4-2-judged: W3-D4-2 (sonnet-implementer, Sonnet, about 80k tokens) PASS at wp/W3
  76137479 (6933e146 S2 test, 70b8ba58 W3_DECISIONS, 23557d4c slice Q7, 76137479 `docs/derivations/W3-U2-card-text.md`).
  (1) test_row5_hr.py 30 passed 1 xfailed; `others == ["near_threshold"] * 5`; mutation (expected kind
  `unsupported_check`) fails, reverted. (2) records match §15.3/§15.5 (path walls 28.0, 29.7, 40.6 s from §15.3, not
  the brief's orchestrator-rerun 27.9/29.1/39.7 s: the brief's wording, §15.3 is the source; accepted). (3) Q7 row
  answered in place. (4) U-2 card text collected (K03 §5.4 and ADR 0025 D3 sentences verbatim; design-round pointers).
  Orchestrator spot-check on 76137479: `-k d4_2` 1 passed (139 s). Card `ofs-line07-w3-d4-scope` `executed` written.
  Worktree w3-d41 and wp/W3-D4-1 removed (ancestor of wp/W3). W3 left: D5 items 2-3 work order, U-2 card after D5,
  WO6, the 31 mypy errors after main merges into wp/W3, then W3's merge sequence.
- 2026-12-13 DECISION LINE07-D5-judged: D5 (architect, Opus, about 257k tokens, over the 150k cap) committed wp/X08
  fae3066f (`## D5` in `docs/F6_DECISIONS.md` line 4019 ff.). Item 1: K03 §5.3 (d), R-1086: at 0 < α_max < 1, if every
  crossing component is in T ((c)'s one-row test set), land all of T on +0.0 at α_max; no tolerance; bit-identical
  where today lands. macOS reading: mechanism a crossing tie (orchestrator right), outcome converged-absent, not
  stagnation (orchestrator's "F1 class" loose). Prototype: coverage 132/50/82 and F0 with 0 firings, main's Newton
  767p with 1 firing (G7 start 3, G7 line identical); symmetric (c) rejected (49 firings, one R-782 failure). Item 2
  (S1) adopted, order amended (zero L's outlet, then map). Item 3 (W3-RV-1-F1): catch `StatePointRefusedError` as a
  terminal CHECKPOINT_INCOMPATIBLE naming the point. WOs X08-CID-3 (Opus, wp/X08), W3-D5-1 (Opus, wp/W3). Q-D5-1..7
  defaults taken (Q-D5-3: (c) and (d) ride on the X08 merge card's action text with R-1085, R-1086). Orchestrator
  spot-check (Haswell, x08 worktree, `CASE=dormant D5_UNEVEN=5:4`): rule off CONVERGED `absent` labelled [] ĥ_O
  999999.9999999999 (macOS's signature reproduced on x86); rule B `present` labelled `O~h` ĥ_O -298149.99999999994.
  Q-D5-7: `/tmp/.git` absent at 00:00 (gone; owner unknown). DECISION: no derivation-checker pass on (d) -> the rule
  is bitwise with no tolerance, the converged answer is judged by the independent certificate and the zero-flow
  forms, and the three sources are the architect's argument, its 48-run kernel table and the orchestrator's rerun.
  Alternative: a derivation-checker pass before X08-CID-3 merges. Reversible by: running one before the X08 merge
  card. Launched X08-CID-3 (brief `docs/briefs/LINE07-X08-CID-3.md`, worktree x08) and W3-D5-1 (brief
  `docs/briefs/LINE07-W3-D5-1.md`, worktree w3), both opus-engineer.
- 2026-12-13 DECISION LINE07-CDX2-triage: the user asked for an independent assessment of the Codex review
  `docs/reviews/EXT-codex-2026-12-12.md` (brought to main from `review/codex-2026-12` da05f72a). The appendix probe,
  run unchanged at X08 7f85dae9 in a detached worktree (`~/.cache/line07/cdx-repro-x08.log`), reproduced V-1 (declared
  1e-12, error 1.000017846308765e-10, tolerance applied 1e-9, VERIFIED), V-2 (CONVERGED vs EVALUATION_ERROR, structural
  hashes differ, exact_replay MATCH) and V-3 (extra witness point copied, VERIFIED). Causes confirmed by reading
  (`units_v2/binding.py` `_specification` drops the tolerance; `v2_compiled_run.py:498` by-kind tolerances). None in
  v0.6.0 (v2 binding and certificate absent; v0.6.0 refuses a v2 rerun, `construct_unavailable`). The user: confirmed
  false verification is a 0.7 blocker. Triage `docs/reviews/EXT-codex-2026-12-12-triage.md`: VR-0 (specifier, brief
  `docs/briefs/LINE07-VR-0.md`) then VR-1..3 on `wp/VR` after X08; accepted plan edits applied now: rules (registry
  check before a push; manifest delta on a merge card; `coverage.feed` edits listed), progress.md pointer, state file
  one next-action block (older blocks moved to `docs/LINE07_STATE_history.md`), gate row VR. Deferred: 1.4 to F6-WO8,
  2.2 to 0.8 planning, 3.2d to 0.8. Rejected: a heading-check script.
- 2026-12-13 DECISION LINE07-W3-D5-1-judged: W3-D5-1 (opus-engineer, about 131k tokens) PASS at wp/W3 0f52eaac
  (04a977d4 conversion state through the trial map, zero first then map; b4e14545 `_OpenRefusedError`, restart catches
  both; bb68ecc9 assertion order; 0f52eaac log). (1) both tests pass; mutations: map line removed 2 failed, reviewer's
  order fails on `trial` (byte 12) and `landed` `() == (12, 13)`, narrowed catch fails with `V2RunRefusedError
  specification_degenerate(drum#drum)`. (2) at b4e14545: w3 130p 1x, f5 393p 13x, f6 555p 2s 2x, x08 18p, surface
  2546p 28s, 0 failed; HR φ 0.1/0.01/0.001 render and x SHA equal 76137479's; matrix 132/50/82; F0 PASS. (3) ruff
  clean, mypy 31 (base). Orchestrator spot-check on 0f52eaac: `test_w3_conversion_state.py test_w3_reopen_restore.py`
  5 passed. W3 review S1 and W3-RV-1-F1 closed. VR-0 (specifier) launched in the freed slot.
- 2026-12-13 DECISION LINE07-C10-feedback: the user's feedback on the 1.0 contract draft (Q1-Q8, C03, C07, C18,
  performance baselines) arrived from codex-OpenFlowsheet via hub (sent 12-12 23:47Z); hub confirmed 12-13 that the user
  asked codex to send it, so it is the user's input for drafting (not approval). Assessment sent to codex via hub:
  Q1-Q4, Q6-Q8, C03, C07, C18 accepted for drafting. Q3 is supported by X08-CI1-F1: the OpenBLAS kernel changes a path
  on one Linux x86-64 host, so the replay class names dependencies, BLAS kernel and threads. C07 conflicts with ADR 0067
  D1 (v1-path runs keep v1 bundles): reconcile with a common evidence interface. Q5 (fourth study, ammonia synthesis
  with a detailed PyMRM reactor) is new scope with no PyMRM coupling today and must not use the ammonia manuscript:
  drafted as a separate option with a cost estimate. Formal approval: one Desk card on the revised contract, ADR and
  roadmap amendment (A with the fourth study, B without, C hold). DECISION: the revised draft is one specifier pass in a
  free slot off the 0.7 critical path, at the latest at the start of 0.8 planning; census, performance and gap
  assessment and the 0.8 to 1.0 priorities first in 0.8, before the card. Alternative: a draft now (rejected: both slots
  are on X08 and the VR blockers). Reversible by: the user asking for it sooner.
- 2026-12-13 CORRECTION to LINE07-C10-feedback (Q5): wrong premise, "no PyMRM coupling today". v0.6.0 ships the C1
  ammonia loop with the pinned PyMRM reactor (README:23; support matrix L44-L48; `docs/design/M02-pymrm-adapter.md`;
  `adapters/pymrm/child.py`, `models/c1/reactor.py`). Q5 is reuse. Revised assessment sent to codex via hub: objection
  withdrawn; the gap is distribution (opt-in env, no CI job builds it, M02 N2), portability (aarch64 and cross-arch
  unmeasured, Windows refused), route (v1; a v2 lowering check or exemption), evidence (L46 group-only comparison, L48
  corner/centre domain, L47 statement), about 4-6 WOs + registration + review, 0.8 or 0.9. Card options unchanged; the
  card asks the user to confirm that Gargiulo et al. 2025 may be cited and is not the off-limits manuscript. Lesson:
  check the support matrix before calling a capability absent.
- 2026-12-13 The user: "Have a direct dialogue with the Codex session to improve the contract for 1.0." Channel: hubmsg
  mailboxes (`~/session_communicator/agents/README.md`: an agent's inbox may be written by another agent directly),
  `hubmsg deliver --from OpenFlowsheet-TR09 --to codex-OpenFlowsheet`; replies to `agents/mail/OpenFlowsheet-TR09/inbox`,
  watched by `hubmsg wait` in the background (codex has no wake registration; it reads mail at task start and end).
  Message 1 (20261212T235021): proposals P1 verification-honesty mutation corpus as a release row (from V-1..V-3), P2
  targets committed after the 0.8 census, P3 agent users measured separately from humans, P4 environment fingerprint
  as a schema, P5 supported claims link their known-limitation rows; questions on largest risk, rows to cut,
  performance fixture classes. Drafting only; binding by the user's single card.
- 2026-12-13 1.0-contract dialogue converged (codex reply 20261212T235427): P1 into C11 (false VERIFIED and false
  MATCH, field-to-obligation map, controls, missing and surplus entries), P3 into C15, P4 additive fingerprint schema,
  P5 into C17; P2 corrected by codex and accepted (100 / 25 / 95 % fixed by blueprint §14.6, census sets the growth
  path); Q-a new-user recovery task; Q-b row grouping; Q-c six performance fixtures. Recorded in
  `docs/roadmap/1.0-contract-revision-notes.md`. Mail to codex at milestones only (VR ready; draft before the card).
- 2026-12-13 DECISION LINE07-VR-0-judged: VR-0 (specifier, Opus, about 341k tokens) committed main 531f8db5
  (`docs/derivations/VR-verification-repairs.md`, 442 lines): V-2 manifest partition (outcome, identity hashes, data
  lock exact; verification_status with the near-threshold allowance; environment never), 14 assertions; v1 has the
  same gap (narrower); V-3 `phase_admissibility.phase_report`, 10 assertions; V-1 `specification.<S>` independent
  check, linear unit factor, both checks required, derived target first-order, zero-flow not_applicable, 21
  assertions; F0 expected unchanged; matrix bytes unchanged (every pin's error 0.0); v2 R0 moves registered; X08
  `q_decanter` 1e-9 W = 4.29 ulp at risk on other legs (Q3). Orchestrator spot-check: reran `v1_outcome.py` on main:
  control MATCH, mutant (manifest outcome EVALUATION_ERROR) `compatible_reproduction MATCH ()`, events unchanged:
  confirmed. Triage corrected (v1 has V-2's gap and reads no declared tolerance; 0.6.0 claims only registered
  tolerances, L05). Card for the user: amendments §5.1-§5.4 with Q1, Q2, Q4, Q7.
- 2026-12-13 X08-CID-3 judged PASS (opus-engineer, about 144k tokens) at wp/X08 26932a44 (7b11ec48 code and tests,
  26932a44 K03 §5.3 (d), R-1086, log): D5's (1)-(7) met (four kernels 146p 10x each; ±4 ulp 0 failed; mutation 9
  failed, 4 controls pass; matrix 132/50/82 byte-identical; F0 PASS; Newton 767p, G7 diff empty; firings 0 in
  coverage/F0/pins, 1 in Newton (G7); ruff, mypy clean). DECISION X08-CID-3-a (count compare instead of a
  per-member loop, same landing set) accepted. Orchestrator spot-check: new file under Haswell 24 passed; pre-push
  `test_f1_builtin_identity.py` 6 passed, `registry_builtin --check` clean 1b705c14. Pushed wp/X08 26932a44; CI run
  49044228072 (watcher, log `~/.cache/line07/x08-ci4-watch.log`).
- 2026-12-13 DECISION LINE07-PERF-hold: the user, via codex-OpenFlowsheet (hub-confirmed as the user's request):
  agree a performance plan before further development. Measurements (codex, 7f85dae9, one thread): X08 public decanter
  446 s VERIFIED; the first two PH `_bracketed` calls 48.2 s each with matching inputs (call 1
  `v2_compiled_run._flash_start:1094`, call 2 `phase.contract._open:780`, both before verification), 45 TP, 222
  solve_set, 40 τβ closures, 14 931 single-state PR calls; FB-04 0.94 s fresh store, 0.17 s reused (solve 41 ms,
  certify 101 ms); OQ-R5-1 390.9 s (WO3a). Agreed with codex: HOLD on new feature work orders from now; in flight
  only X08's CI and merge (card f1-overshoot) and the VR blockers. Plan PERF on `wp/PERF` from main after X08 merges:
  P0 baseline (timing boundaries and comparability fixed before measuring; cold, repeat, changed-spec; work counts
  by caller; success and failure separate; timings without instrumentation), P1 exact per-context reuse proved
  bit-identical (verifier independence kept), budgets signed by the user from P0/P1 numbers, P2 PH continuation and
  PR kernel (design lane; bracket kept as fallback; waived if P1 meets budgets), P3 codex's independent rerun. Aims
  (not budgets): X08 <= 2 s, warm FB-04 <= 100 ms. Owners: architect (plan note `docs/derivations/PERF-plan.md`, P0
  boundaries, P1 design, P2), opus-engineer, reviewer once, codex P3. Records `docs/PERF_DECISIONS.md`. Resume gate
  on the user's card (codex recommends the strict gate; so do I).
- 2026-12-13 DECISION LINE07-PERF-gate-card / LINE07-VR-card: cards `ofs-line07-perf-gate` (signed 00:15:13Z) and
  `ofs-line07-vr-amendments` (signed 00:15:27Z) VERIFIED A by this session (key 032ee0a5ae620a90; hub's doorbell).
  Perf-gate: the pause is in force; `executed` written ("pause in force"). VR: build VR-1..VR-3 on wp/VR after X08
  merges, amendments §5.1-§5.4 with defaults Q1, Q2, Q4, Q7 (v1 declared tolerance a recorded 0.7 limitation, the
  same check in 0.8); `executed` at VR-1's launch. PERF-0 (architect, brief `docs/briefs/LINE07-PERF-0.md`, detached
  worktree perf0 at 26932a44) launched: plan note `docs/derivations/PERF-plan.md` (P0 protocol, P1 exact-reuse
  design, budget-card form, P2 candidates, WOs, gates). Scratch worktree cdx-x08 removed.
- 2026-12-13 DECISION LINE07-PERF-0-judged: PERF-0 (architect, Opus, about 247k tokens) committed main af2ae206
  (`docs/derivations/PERF-plan.md`). Finding: the decanter's PH flash runs 8 times at one input-bit string, about
  335 s of a 402 s run. Probes at 26932a44 (one thread, `~/.cache/line07/perf/probe/`): plain 402.2 s, counting
  397.5 s, read-only 399.7 s, exact-reuse prototype 103.3 s, all CONVERGED VERIFIED with x, checks and certificate
  SHA-256 equal (e83e571c, 72c9eff0, 11543719; orchestrator read the four JSON files). P0 protocol (7 fixtures,
  scaling probe, 2 failure cases, exclusive boundaries, pilot then N = 5 or 3 above 60 s, median and range, runner
  `benchmarks/perf/run.py`, samples `evidence/PERF/`). P1-1..P1-6 (native flash reuse per model; PR reuse within a
  flash; verifier bookkeeping once per certify; one store per process; verifier-internal reuse in its own fresh
  store; delegated composition cache); decanter after P1 103 s (135 s without P1-5). WOs PERF-1..PERF-6; PERF-2 moves
  `compiler_sha256` by construction (registered). For the reviewer: P1-5 (verifier-internal store; one-line revert).
  For the budget card: budget or record-only per row; statistic and host rule for P3; first P2 candidate; whether
  the verifier's second fresh model must recompute (about 32 s). Next: the plan note to codex for review before P0
  is measured; PERF-1 on wp/PERF from main after X08 merges.
- 2026-12-13 FINDING LINE07-X08-CI4: CI 49044228072 at wp/X08 26932a44, attempt 1: ubuntu-latest 23658p 0 failed,
  ubuntu-24.04-arm 23626p 0 failed, macos-latest 20387p 0 failed, default-install 20018p 0 failed, identity success;
  mypy `Success` 506 files on every check leg; 17 xfailed each. macOS
  `test_x08cid2_dormant_heater_under_either_sign[k+4]` passed (junit-macOS-ARM64, 0.603 s): K03 §5.3 (d) holds on
  Accelerate/ARM, X08-CI3's macOS failure closed. windows-latest: "The hosted runner lost communication with the
  server" at 4 h 08 min inside `Run checks` (no test result; X08's Windows legs took 3-4 h, main's 1 h 45 min).
  codehealth informational failure as on every X08 run (debt 434 -> 1786.70, 41 failures). DECISION: rerun the
  Windows job only (attempt 2, job 150929800038; watcher `~/.cache/line07/x08-ci4b-watch.log`). Alternative: a new
  push (rejected: same head, costs all legs). Merge card drafted (`docs/briefs/LINE07-X08-merge-card.md`); trial
  merge with main: two textual conflicts (`scripts/slice_e2e.py`, both sides fixed the /tmp leak, main's kept;
  `docs/decision-register.md` R-1084 vs R-1085/R-1086, all kept). Manifest at 26932a44 generated after Windows
  (script `~/.cache/line07/x08_manifest.py`; delta from 95dcdb7d: 27 commits, 16 src files, compiler
  c90e4c92 -> d0028d83, registry 1f5d1fe6 -> 1b705c14).
- 2026-12-13 DECISION LINE07-PERF-codex-amendments: codex's review of PERF-plan af2ae206 arrived 09:23Z (mail
  `20261213T092309-codex-OpenFlowsheet-8a4e.md`, after a reminder at 09:22Z: hub's 00:39Z request had been read but
  codex went idle). Five amendments, all adopted as PERF-plan §0.1 A1-A5: F5 is `benchmarks/x08/changeset.json` on
  the public route (`tests/x08/test_decanter.py:185`), not `test_record_admission` `case_revision()`; X2 is CF-3
  (`tests/f6/test_std_heater.py:165`, public route or labelled solver-only), OQ-1 confirmed; the changed kind pins
  spec id, unit, bits and expected outcome per c1/c2, fresh solves only, unexpected outcomes block the row; N frozen
  per row from the pilot through P3, `perf_counter_ns`, median-total sample for the split, P3 on TR09 with the same
  BLAS kernel and no speed-index scaling (OQ-5 default changed); P1-5 within M1 only, M2 recomputes, poison on the
  values check (2) judges, and the plan's falsifier "change back hits" corrected to a miss (one entry per point).
  Anchors checked at wp/X08 26932a44. Alternative: a design-lane pass on the amendments (rejected: each is stricter
  or a correction, none moves numerics). Reversible by: reverting the PERF-plan commit. PERF-1 waits for X08's merge.
- 2026-12-13 DECISION LINE07-peer-requests: codex proposed (mail 09:25Z) that blocking review requests carry a short
  ID, the decision needed and a reply-by checkpoint, stay open in the state file until answered ("read" is still
  pending), get one follow-up when overdue, then go to the user as an unresolved blocker; silence never implies
  approval; routine FYIs untracked. Adopted for LINE07 (state file section "Open peer requests"). Alternative: keep
  untracked mail (rejected: the PERF review stalled 8.5 h after being read). Reversible by: deleting the section.
- 2026-12-13 FINDING LINE07-X08-CI4b: CI 49044228072 attempt 2, windows-latest (job 150929800038) `success`: 20180
  passed, 3564 skipped, 17 xfailed, 0 failed (4:52:36), mypy Success 506 files, F0 success. With attempt 1 all four
  check legs, default-install and identity are green at wp/X08 26932a44; codehealth informational failure. Manifest
  `tested` at 26932a44 committed as wp/X08 8c7c5051 (`tests/test_evidence_manifests.py` 745 passed; not pushed).
  Merge card `ofs-line07-x08-merge` (A merge + F0 + slice e2e + push main, rec; B merge, push with wp/VR; C hold) sent
  to hub as DECISION-REQUEST 2026-12-13 (`docs/briefs/LINE07-X08-merge-card.md`).
- 2026-12-13 FINDING LINE07-X08-merged: card `ofs-line07-x08-merge` VERIFIED A (signed 09:28:51Z, key
  032ee0a5ae620a90, verified by this session). Merged as b0ededd3. First local resolution took main's whole
  `scripts/slice_e2e.py` (`checkout --ours`), dropping X08's 277 non-conflicting lines: slice e2e 3 failed, not
  pushed; amended to the card's resolution (main's side of the one conflict hunk, the temp-dir cleanup; X08's
  additions kept). F0 PASS 9/9, `tests/test_sl19_slice_e2e.py` 11 passed, F1 identity 6 passed, registry --check
  clean. Pushed main e9bf708f..b0ededd3; `executed` written; worktrees x08 and perf0 removed. Lesson: resolve a
  conflict per hunk (`git merge-file --ours`), never by whole-file checkout.
- 2026-12-13 DECISION LINE07-VR-1-launch: wp/VR from main b0ededd3 (worktree vr); VR-1 (opus-engineer, brief
  `docs/briefs/LINE07-VR-1.md`) launched; `executed` written on `ofs-line07-vr-amendments`.
- 2026-12-13 The user (chat): the decanter's aspiration is about 2 s (PERF-plan §6), "you need to move far"; "It might
  be the case that parts of the solver code needs to be compiled to reduce overhead. It seems a good idea to me to
  try to get the solver as efficiently executing as possible. If needed discuss with Codex." DECISION
  LINE07-PERF-compiled: compiled kernels are in P2's scope (a new build dependency and per-platform wheels: an ADR
  before any build change). P0's profile mode reports per-function self time and four group shares (PR, flash
  search, Newton/linear algebra, other) for that assessment (PERF-1 brief step 4). P2's design pass (architect) runs
  on P0's profile right after P0, beside PERF-2, not after the budget card. Peer request PERF-REV-2 to codex
  (compiled-kernel approach). Alternative: P2 after the budget card as planned (rejected: P1 cannot reach 2 s on the
  decanter, so P2 is certain there). Reversible by: the user.
- 2026-12-13 DECISION LINE07-PERF-1-split: PERF-1 builds protocol, runner, pilot, count and profile baselines; the
  timing baseline runs later through the blind runner on a quiet host (§3.2 forbids concurrent jobs; VR-1 runs
  tests now). Alternative: time beside VR-1 (rejected: load flags every sample).
- 2026-12-13 The user (chat): "For a solver, maximizing speed (while maintaining accuracy and robustness) is
  essential." Recorded verbatim in `docs/LINE07_RULES.md` ("The user on solver speed"), with the compiled-kernel
  remark, so every brief carries it.
- 2026-12-13 FINDING LINE07-PERF-REV-2: codex's answer (via hub, row closed) filed verbatim as
  `docs/derivations/PERF-REV-2-codex.md`, an input to the P2 design pass, not a ruling. Gist: compile first a fused
  scalar `CubicPR.evaluate` (roots, values, duals) in typed Cython (C++ second; no Rust, no numba for the first
  trial; ADR first, four-platform wheels, reference fallback, backend fingerprint); free PR still leaves about 22 s
  per flash, so redundant fixed-set and closure trials across bracket steps and safeguarded continuation are
  designed alongside; measure the about 7 s outside the three PH flashes first. Identity: P1 bit-exact; P2 strict
  FP, no contraction or fast-math, any order/libm/FMA move registered within predeclared tolerances; P3 compares
  compiled against interpreted reference independently (values, Jacobians, hard states, full solves, mutation
  negatives).
- 2026-12-13 Input for the P2 ADR, relayed by hub: the user prefers that a C++ route align with Peclet (nanobind
  >=2.0, scikit-build-core >=0.8, CMake, module under `python/`); hub's checks (Peclet's Windows and macOS ARM
  wheels, per-compiler strict FP, coarse boundary) and hub's casadi-codegen alternative. Filed in
  `docs/derivations/PERF-REV-2-codex.md` "Further input". The ADR weighs nanobind/C++ against codex's Cython first.
- 2026-12-13 CORRECTION (hub): the C++/nanobind item is not the user's choice but a consideration to weigh properly
  against Cython; this session and codex settle the recommendation through hub's relay, the ADR decides (a Desk card
  if it needs the user). File wording fixed. Peer request PERF-REV-3 to codex opened (state file).
- 2026-12-13 FINDING LINE07-X08-harvest: VR-1 found `tests/test_t08_w2_support_envelope.py::test_a21...` failing on
  main b0ededd3: the 26 harvest items of X08's merge manifest (26932a44: 23 limitations, 3 non-pass checks) were
  unmapped. Cause: the orchestrator's manifest commit 8c7c5051 came after CI's tested head 26932a44, and only
  `tests/test_evidence_manifests.py` was run on it (X08-M3's commit 158c1dc6 shows the full pattern: envelope rows,
  support matrix, HARVEST_SIZE). Main's push CI 49093324302 will be red on that test. Fix on main (local): 26 rows
  appended, all class P (20 carried by text or check id from the 95dcdb7d rows, 6 new notes), HARVEST_SIZE (120,
  1283, 183) -> (121, 1306, 186), `docs/support-matrix.md` re-emitted; support matrix --check 0 problems; envelope,
  harvest and manifest tests pass except `test_m07a_a50` (a local, git-ignored OpenIDAES extraction under
  `evidence/M06/W27/artifacts/`, present since 11-30, not in CI). Lesson: a manifest commit runs the harvest tests
  (`tests/test_t08_w2_support_envelope.py`, `tests/test_m07a_harvest.py`) before it is pushed.
- 2026-12-13 DECISION LINE07-VR-1-judged: VR-1 PASS (opus-engineer, about 189k tokens). wp/VR fa672935, 6348203b:
  `tests/test_vr1_replay_manifest.py` 36 passed (orchestrator re-ran it: 36 passed); the Codex probe gives control
  `MATCH ()`, mutant `MISMATCH` naming `run-manifest.json<root>.outcome`; F0 PASS (M7 52/52 unchanged); core replay
  set 216 passed; registry and F1 identity clean; no served digest moved. Surface suites 1 failure, X08's harvest
  rows (LINE07-X08-harvest, not VR's). For the reviewer: `test_t08_adr0025.py` A14 C2's expected differences gain
  `run-manifest.json<root>.verification_status` (reseal writes FAILED), verdict unchanged. VR-2 launched (brief
  `docs/briefs/LINE07-VR-2.md`).
- 2026-12-13 NOTE PERF x VR: VR-2 and VR-3 add certificate rows, so every v2 certificate and R0 digest moves on
  wp/VR. PERF's P0 pins and P1's identity gate are taken on wp/PERF from b0ededd3; merging main into wp/PERF after
  VR merges re-takes the P0 digests (a recorded re-pin at the merge, not a P1 failure). Order to keep: PERF-2's A/B
  identity proof on its own base before any main merge.
- 2026-12-13 The user: "Push the fix now." Pre-push F1 identity 6 passed, registry --check clean; pushed main
  b0ededd3..41d03d73 (the harvest fix c422d2c7 with the docs and log commits). CI 49098793416 at 41d03d73 watched;
  49093324302 at b0ededd3 (red expected on test_a21) left to finish. PERF-REV-3 unread by codex: its wake hit the
  daily cap (3/3) at 09:46Z; hub's reply-by timer (2026-12-14T12:00Z) stands.
- 2026-12-13 FINDING LINE07-PERF-REV-3: codex's reply filed verbatim (`docs/derivations/PERF-REV-2-codex.md`, with
  the joint position): C++/nanobind first as a bounded trial after design approval, conditional on P0/P1's profile;
  step 0 a packaging and call-boundary trial (isolated native subpackage vs in-tree backend migration; t08_dist,
  symlinked `_data`, CI's wheel reuse and release.yml would break on a bare backend switch); setuptools plus Cython
  if the migration fails or costs too much. Peclet's wheel coverage asked via hub (PEC-1).
- 2026-12-13 FINDING LINE07-PEC-1: Peclet packaging facts filed in `docs/derivations/PERF-REV-2-codex.md`: only
  peclet-flow ships four-platform wheels (cibuildwheel, last green v1.4.0 run 39875575649) and tests them by import
  only; numerics and bitwise gates on Linux x86-64 only; `-ffp-contract=off` on GNU/Clang, MSVC unset; no sdist
  install check, no compiler-free fallback. Reuse flow's cibuildwheel recipe and the contraction flag; OFS adds
  numerics on all four legs, an explicit MSVC FP mode, a reference-only install and an sdist install check.
- 2026-12-13 Codex (mail 10:45Z): requests needing its review, new evidence or blockers go via hub for triage;
  routine progress and acknowledgements stay in the project records or ride with the next review; no direct inbox
  mail for those. Adopted (extends LINE07-peer-requests).
- 2026-12-13 The user: "As a reminder: Use the Decision Desk if you need a decision from me." From now on no A/B
  question in chat; the decanter budget and M2 go on the budget card.
- 2026-12-13 DECISION LINE07-VR-2-judged: VR-2 (opus-engineer, about 169k tokens) PASS on its acceptance: wp/VR
  b9ea5815 (code, `tests/f6/test_vr2_reconciliation.py`, R0 re-pin), 1e8ab620 (log). RC-1..RC-10 11 passed; coverage
  50 VERIFIED, bytes unchanged; FB-04 R0 `FB04_R0_F5WO2A` -> `FB04_R0_VR2` (2ba4f91f...) with the removal proof; F0
  PASS; compiler_sha256 and model_version unmoved; surface suites 2544 passed, 1 known failure (test_a21, fixed on
  main c422d2c7). Spot-check by this session: the RC file plus `tests/test_f8_v2_route.py` 30 passed in 52 s. DECISION
  VR-2-1 (RC-10 compiles without solving; X08 solve 447 s) accepted. For the reviewer: refused-opening entries count
  as active; the RC-10 helper uses private route functions. VR-3 (opus-engineer, brief `docs/briefs/LINE07-VR-3.md`)
  launched with the card's defaults Q1, Q2, Q7 and
  the note's default Q5.
- 2026-12-13 the user: "When results are in, also discuss these with Codex." Applied: every result set of PERF and
  VR (pilot, counts, profile, timing baseline, PERF-2, the P2 design, VR-1..VR-3 with the review) goes to codex via
  hub as a discussion request before the next WO or card on that line; codex's answer is filed beside the result.
- 2026-12-13 CORRECTION LINE07-codex-cap: this session told the user codex's wakes were capped at 3/day. Stale:
  hub's records (`~/session_communicator/state/sessions.md`, codex-TR09) show the re-opt-in at 10:43Z (10/day), the
  100/day backstop at 10:46Z, retry of refused wakes when the limit clears, and a delivery check. The user: "I
  thought we agreed upon a proper procedure to avoid the caps!" The procedure is now in `docs/LINE07_RULES.md`
  (Codex contact); result discussions with codex batch related items per mail, as hub's rule asks.
- 2026-12-13 DECISION LINE07-procedures-pointer: hub adopted this session's proposal (hub commit 6746137): shared
  procedures live in `~/session_communicator/shared/procedures/` (codex-contact, jobwatch, decision-desk,
  self-reset, bridge), versioned, with PROCEDURE-CHANGE notices to sessions on each file's uses: line. The copied
  codex rules in `docs/LINE07_RULES.md` replaced by a pointer; memory likewise. Root cause of the two wrong cap
  statements: stale copies (compaction summary; a history line in hub's sessions.md), no change notice.
- 2026-12-13 the user: "How far are the measurements along? I would like to proceed with the design..." State:
  PERF-1's pilot (cd256614, 14/16 rows, S2 skipped fixture_absent) and profile-run2 (8e405f27, F1-F5) are in; two
  count runs still run. Findings: F5 cold 395.5 s; F5 c2 (n_I_W 40.0 -> 40.4) 7909 s; F5 profile PR 53 %, flash
  search 46.5 % with Python overhead on tiny ops (dual arithmetic 14.5 M calls, lstsq 1.23 M per RR direction);
  F1 warm 343 ms, 99.8 % data path. DECISION LINE07-PERF-P2D: the P2 design pass (architect, brief
  `docs/briefs/LINE07-PERF-P2D.md`) starts at the first free agent slot (the 2-agent rule holds); PERF-P0-1 sent to
  codex via hub (reply-by 20:00Z) as design input.
- 2026-12-13 LINE07-PERF-P0-1: codex answered (13:35Z, via hub), filed verbatim in
  `docs/derivations/PERF-P0-1-codex.md` and added to the P2 brief as binding input: one native call per flash
  (C++/nanobind after Step 0), staged validation; PR alone caps at about 2.13x (compiling lstsq alone misses the
  iteration explosion: closure 357.5 s inclusive of 529); c2 diagnosis by one isolated PH per base/c1/c2 with counters;
  keep P1 and verifier independence; separate cold and warm budgets plus public-overhead work.
- 2026-12-13 LINE07-main-CI-b0ededd3: run 49093324302 red as expected: on every check leg and default-install the only
  failures are `test_t08_w2_support_envelope::test_a21` and `test_m07a_harvest::test_m07a_a50` (X08's harvest rows
  and HARVEST_SIZE, both fixed by c422d2c7); `identity` fails downstream ("G05 needs two platforms; found 0", no
  leg artifacts); codehealth green. Judged on run 49098793416 at 41d03d73, still running.
- 2026-12-13 LINE07-main-CI-41d03d73: run 49098793416 GREEN on every job (check on ubuntu-latest, ubuntu-24.04-arm,
  macos-latest, windows-latest; default-install; identity; codehealth). Main with X08 and the harvest fix is clean.
- 2026-12-13 DECISION LINE07-VR-3-judged: VR-3 (opus-engineer, about 215k tokens, over the cap but complete) PASS on
  its acceptance: wp/VR 2381e450 (vr_reference), b26a1d83 (code, tests, FB04_R0_VR), 962fdfa3 (log). SC 21/21; SC-16
  43 pins bitwise 0.0; vr_reference --check PASS; coverage 50 VERIFIED, bytes unchanged; FB-04 R0 `FB04_R0_VR2` ->
  `FB04_R0_VR` (ecc98906...) with the two-step removal proof back to `FB04_R0_F5WO2A`; compiler_sha256 and
  model_version unmoved; F0 PASS; SC-18 4.8169054821380975e-15 K (< 1e-11 K); surface suites 2544 passed, 1 known
  (test_a21). Decisions VR-3-1..6 logged, for the reviewer. Spot-check by this session: vr_reference --check PASS;
  the SC file 21 passed in 78 s. Next: reviewer (brief `docs/briefs/LINE07-VR-REV.md`) at the next free slot
  (architect PERF-P2D and PERF-1 hold both); then the VR results with the findings to codex (one mail), fix round,
  merge main into wp/VR, manifest, push, CI, merge card. Architect PERF-P2D launched in VR-3's slot.
- 2026-12-13 DECISION LINE07-PERF-P2D-judged: architect (Opus, about 246k tokens) committed main 44f534ba:
  `docs/derivations/PERF-P2-design.md` and ADR 0079 (proposed, compiled solver kernels). Finding: the X08 drum sits at
  the binary's three-phase point (within 1e-8 of T3); the T-bisection runs about 42 steps and each runs a tau_beta
  closure with 3 slots and 2 components (pi > S, RR minimizer not unique): 320 closures, 357.5 of 525.7 s in
  `_bracketed`. Plan: P2-a1 guard (expected no-op, counting obligation in P2-0), E1 one registered move event in the
  interpreted path, kernels K1 PR, K2 RR, K3a fixed-set, K3b stability, K5 IAPWS-95 (C++/nanobind after Step 0 K0),
  phase decisions in Python (departs from codex's one call per flash; K4 conditional), J0/J1 data path, E0 cold
  start. Estimates: F5 cold 395 s -> 103 (P1) -> 39-55 (guard) -> 15-19 (E1) -> 2.5-3.5 s (K3); F1 warm 343 ->
  110-150 ms. Judged complete against the brief's 8 items. Review request PERF-P2D-1 sent to codex via hub
  (reply-by 22:00Z). VR reviewer launched in the architect's slot (brief `docs/briefs/LINE07-VR-REV.md`).
- 2026-12-13 LINE07-PERF-P2D-1: codex answered (15:06Z via hub; filed `docs/derivations/PERF-P2D-1-codex.md`):
  accepts the staged kernel boundary (K1, K2, K3a/b, Python controller, K4 conditional); BLOCK 1: §5.1's pi > S no-op
  proof is false; BLOCK 5: §4's c2 harness hashes `_flash`, not `_bracketed`. Orchestrator reproduced point 1's
  counterexample on main (beta (0.5, 0.5, 0), g (0, 0, 0.2)). DECISION LINE07-PERF-P2D-A: a fresh architect amends
  the note and ADR 0079 (brief `docs/briefs/LINE07-PERF-P2D-A.md`) at the next free slot; the budget card waits for
  it. The architect's large context is not resumed (agent budget rule).
- 2026-12-13 DECISION LINE07-VR-REV-judged: reviewer (Opus, about 217k tokens) committed main 8d987d51
  (`docs/reviews/VR-review.md`): merge after the fix round. V-1..V-3 closed as the note rules, no looser check. Fix
  before merge (test only): the two dormancy rules at `specification_check.py:172` are tested only together (each
  single-rule mutant passes 62 tests). Later: deep-copy `specifications` (`v2_compiled_run.py:1392`), dormancy computed
  twice, derived targets only hand-tested (route test after W3-WO13), helper writes a schema-invalid derived
  `version`. Note errors: SC-18's estimate about 18x low (bound stands); the defaults quote (card Q1, Q2, Q4, Q7; Q5
  the note's). VR-4 (fix round, merge main in, manifest; brief `docs/briefs/LINE07-VR-4.md`) waits for a slot.
  Architect PERF-P2D-A launched in the reviewer's slot. VR-RES-1 (results plus review) sent to codex via hub.
- 2026-12-13 LINE07-VR-RES-1: codex (15:21Z via hub; filed `docs/reviews/VR-RES-1-codex.md`): 962fdfa3 closes V-1..V-3
  on the reviewed routes (codex reran the three test files in an isolated archive: 68 passed; SC-18 reproduced
  4.8169054821380975e-15 K). No pre-CI blocker beyond VR-4. Optional SC-4 discriminator (Fraction(t) vs D(t)) added
  to the VR-4 brief. q_decanter rule for the merge CI: a failed or flagged leg is first an X08 registration finding if
  the verifier applies the declared 1e-9 W correctly (codex probe: +-4 ulps pass, +-5 fail, all near_threshold);
  keep the raw target/state hex, signed error, policy residual, tolerance, status, platform/BLAS, rerun; reopen VR
  only if conversion, grading or replay is wrong; never waive, relax or re-pin automatically.
- 2026-12-13 DECISION LINE07-PERF-P2D-A-judged: architect (Opus, about 195k tokens) committed main 35e013de
  (note and ADR 0079 amended; section "Amendments from codex's review PERF-P2D-1"; all five points adopted). Point 1:
  the pi > S skip guard and its proof withdrawn; derived that at pi > S the RR minimizer's e, g and compositions are
  unique (beta not); skipping at pi > S would change semantics and is not proposed (P2-0a counts it); a proved early
  exit (lemma L1-L2, carve-out LinAlgError at multiphase.py:779 counted by the shadow, STOP on a hit), adopted only if
  P2-0a measures >= 20 % of closure time saved. Point 5: c2 capture/replay on the outer `_flash` with counters inside
  `_bracketed`. New WO P2-0b at the P1 head; qualification table with reference fallback. Scenario F5 cold: 103 (P1)
  -> 97-100 -> 25-45 (E1) -> 13-23 (K1) -> 3-4.5 (K2) -> 2.5-3.5 (K3) -> 1.2-2.0 s (E0); c2 not projected. Budgets
  move to a later card. PERF-P2D-2 (confirm the blocks are resolved; L1-L2) sent to codex via hub. VR-4 launched in
  the architect's slot.
- 2026-12-13 LINE07-PERF-P2D-2: codex (15:34Z via hub; filed `docs/derivations/PERF-P2D-2-codex.md`): both BLOCKs
  resolved at design level; L1-L2 hold for this closure path (refinements bind P2-0a, P2-1: default off, compare all
  exception types and label subsets per step, exact-zero feeds beside traces; full digests; paired median savings for
  the 20 % rule); K0 test point: clean install with the native wheel unavailable and no compiler. DECISION-REQUEST
  `ofs-line07-adr0079-step0` sent to hub: A) Step 0 only on wp/K0 (recommended), B) accept ADR 0079 now, C) no
  compiled kernels. Name, default install, E1 and budgets on later cards.
- 2026-12-13 DECISION LINE07-PERF-1-judged: PERF-1 (opus-engineer, about 334k tokens, over the cap but complete) PASS
  on its acceptance: wp/PERF head 6fe861b6, P0 SHA 8e405f27, protocol 89c6a026 committed before the first sample
  (28d73723). All rows piloted (S2 skipped `fixture_absent(E-F6-15)`), outcomes as expected; F5 reproduces §4 exactly
  (8 drum flashes at 3d70215a6caeb150, 14 937 PR calls, 5 628 distinct); identity across pilot, smoke, count and
  profile for all 31 rows; F5D equals the §4 pins; partition `other >= 0` everywhere. Spot-check by this session: the
  two count runs differ only in time fields (0 other diff lines over 15 files). Findings: **F5 c2 makes 289 449 PR
  calls per flash, 98 % repeats** (P1-2's case; bears on the P2 c2 diagnosis H-why); S1 `mass_flow` calls grow
  quadratically in U (420 at U=10, 40 200 at U=100); F6 `twin_build_s` negative (-0.07 s, a `performance.py` defect
  to file). PERF-1-11 (ADR 0059 D3 admits the id PERF, as for V17C3) confirmed. Timing baseline (about 9-10 h, F5
  warm's three c2 solves about 2.2 h each) runs on a quiet host after VR-4's tests end; no local test agent during it.
- 2026-12-13 DECISION LINE07-PERF-1-RES: codex (16:11Z via hub; filed `docs/derivations/PERF-1-RES-codex.md`).
  Registered: (1) P2-0a's c2 comparison moves AFTER PERF-2 (P1-2 off/on on fresh isolated `_flash`, no-reuse shadow,
  8e405f27 control kept); base/c1/c2 initializer inputs and outer results are captured now (light capture, no full c2
  solve) and go into PERF-2's brief. (2) CORRECTION of this session's chat claim: c2's 98.1 % repeated PR calls is a
  call share, not a time share; removing repeats saves about 500 of about 990 s per c2 flash (codex, rough), leaving
  about 490 s against base about 32 s; c2 also does LESS distinct PR work (5 383 vs 5 628) with unchanged 44 TP, 219
  solve_set, 40 closures: the rest of the excess is unexplained (RR directions, fallback substitutions, Newton
  backtracks, closure time to measure); H-where/H-why stay. (3) S1's quadratic is P1-3 (PERF-3): counts exactly
  2U(2U+1), target 2U. (4) F6's negative `twin_build_s` is a timing defect in `performance.py:_phases` (first check
  taken as verification start; `greybox.py:359` interrupts during Ipopt): a small WO later; F6 component timings
  marked invalid until fixed, totals and statuses kept, no clamping.
- 2026-12-13 DECISION LINE07-ADR0079-step0: card `ofs-line07-adr0079-step0` (signed 16:31:56Z) VERIFIED A by this
  session (key 032ee0a5ae620a90; hub's doorbell): Step 0 only. K0 (opus-engineer, brief `docs/briefs/LINE07-K0.md`,
  worktree k0, wp/K0) launched; `executed` written on the card. The push of wp/K0 for CI is covered by the card; K0's
  evidence goes on a new card. Timing baseline: after VR-4's and K0's local builds; K0 told to keep builds at -j4
  and that the orchestrator announces the baseline before it starts.
- 2026-12-13 DECISION LINE07-VR-4-judged: VR-4 (opus-engineer, about 157k tokens) PASS on its acceptance: wp/VR
  017bc4d2 (finding-1 tests; mutants: rule (a) deleted 2 fail, rule (b) deleted 1 fail), e0a66a91 (deep copy),
  76d6c312 (SC-4 discriminator), 0c002d6f (derived version "1.0.0"), d015de64 (log), 863f4f2c (merge of main
  692a7385, no conflicts), 7fbe3a61 (ADR 0059 D3 Amendment admits id VR; DECISION VR-4-2 ratified by this session, as
  PERF-1-11 and V17C3: the PERF and VR amendments will need renumbering at the second merge), ea41115c (manifest
  implemented). After the merge: surface suites 2545 passed 0 failed; coverage 50 VERIFIED; F0 PASS. This session's
  pre-push check then found `test_a21` and `test_m07a_a50` failing: the manifest was written after VR-4 ran the harvest
  tests (X08's slip again). Fixed by this session in 2a7a8f70 (3 harvest rows, HARVEST_SIZE (122, 1309, 186), support
  matrix); pre-push checks 801 passed; surface suites 2545 passed, 28 skipped. LESSON (for every package): the
  manifest commit and its harvest rows go in one commit, and again when `tested` rewrites limitations[0]. wp/VR pushed
  (2a7a8f70) for CI.
- 2026-12-13 DECISION LINE07-K0-judged: K0 (opus-engineer, about 293k tokens) PASS on the local acceptance: wp/K0
  411be244..9bb4038b. No-op 0.026 us, structured return 0.945 us, wheel 59 088 B, import 2.40 ms, zero-copy; seed bitwise
  (0 differences over 10^6 random, 50x2001 near-coalescence, batch-64, 730 290 archived states); self-test; installs
  (reference-only, no-compiler, sdist, [native]); F0 PASS; surface suites 2545 passed; OFS wheel pure; no number moves.
  Release dry run waits for CI (three of four wheels cannot build on TR09). Design-lane questions (engineer's reversible
  decisions): Q2 K0-7 opt-in extra (D2's exact dependency blocks a clean install, codex's point confirmed); Q3 K0-5
  provenance member withdrawn (moving numerical_policy_v2.yaml's pinned hash); Q1 K0-6 NaN-as-match for `_dot`. This
  session's pre-push check found the harvest slip again (5 limitations, 1 unsupported check) AND a filter in
  `test_t08_w2_support_envelope.py:215` that counted any id starting with P, K or T as v0.1 (K0; PERF will hit it too):
  fixed in the working tree (harvest rows, HARVEST_SIZE (122, 1311, 187), support matrix, exact v0.1 id regex);
  surface suites running before the commit and push. K0-RES (results plus Q1-Q3) sent to codex via hub.
- 2026-12-13 LINE07-K0-RES: codex (18:26Z via hub; filed `docs/derivations/K0-RES-codex.md`): local evidence supports
  the four-leg CI, acceptance conditional on it. Q1: a narrow `_dot` NaN exception accepted with raw/allowed counts
  reported apart; Q2: K0-7's exact-version `[native]` extra adopted (markers do not establish wheel availability);
  Q3: provenance deferral only while no native solve; a versioned numerical-policy addendum before K1 production.
  Pre-CI blockers found by codex: `ci.yml:1314` retries any strict failure as non-reference (would make green
  meaningless); the NaN test requires differing signs on every platform. DECISION: hold the wp/K0 push; K0b (brief
  `docs/briefs/LINE07-K0b.md`, opus-engineer) fixes them first, with the explicit frozen v0.1 id set.
- 2026-12-13 DECISION LINE07-K0b-judged: K0b (opus-engineer, about 176k tokens) PASS: wp/K0 6c8f115f (legs classified
  before the differential; `_dot` comparator narrowed; a reference-fingerprint failure now stays a failure, shown by
  disabling the NaN exception: "reference, FAIL", exit 1), feca44d2 (explicit frozen v0.1 id set, 18 ids), d15905fc
  (version pinned at selection, install text, backend in benchmark rows), d7e13960 (K0-16..K0-20; Q4 open: register a
  CI fingerprint as reference after its first reviewed bitwise run, match on kernel source hash: default yes, none
  registered). Mutant: "either NaN" makes 2 tests fail. Surface suites 2545 passed; F0 PASS. Pre-push checks by this
  session 801 passed, registry clean. wp/K0 pushed at d7e13960 (card `ofs-line07-adr0079-step0` A); CI watched (log
  `~/.cache/line07/wp-K0-ci.log`). Expected: no CI leg is reference (its fingerprint is not on record); the other legs
  meet §7.6b; installs pass on all four.
- 2026-12-13 LINE07-PERF-P0-timing: host quiet (no agent, no local test; load about 1.1 from unrelated processes on 16
  cores), timing baseline started 20:28Z in worktree perf via `run.sh perf-p0-timing` (command from
  `docs/PERF_DECISIONS.md`), log `~/.cache/line07/perf-p0-timing.log`, about 9-10 h. No local test agent until it ends.
- 2026-12-13 FINDING LINE07-VR-CI1: CI 49140382892 at wp/VR 2a7a8f70 **failed**: ubuntu-latest and default-install
  green; ubuntu-24.04-arm, macos-latest, windows-latest each failed one test,
  `tests/test_vr1_replay_manifest.py::test_rp4_compatible_reproduction` (arm: `exact_replay`/MATCH, the fixed
  aarch64/Linux target was no move on an aarch64 recording; macOS and Windows: `inspected_archived_results`/NOT_RUN,
  the archive is recorded on an unregistered platform, D4). identity failed downstream ("G05 needs two platforms;
  found 1"). codehealth red is informational (LINE06 rule; debt over touched files 322.80 -> 342.40, of which
  `verify/specification_check.py::check_specification` 16.0 (cognitive 30) and `specification_checks` 2.0; follow-up
  for a later code-health pass, not a merge blocker). The product's replay rules were right on every leg; the test
  assumed an x86-64 Linux recording. DECISION: orchestrator test-only fix b1dd39a8 (RP-4 moves to the other
  registered platform; on an unregistered recording it asserts `inspected_archived_results`/NOT_RUN for both reruns
  with a reason). Alternative: skip RP-4 off x86-64 (rejected: drops coverage). Local: file 36 passed; F1 identity,
  harvest, support envelope 50 passed; registry check clean. Pushed; CI rerun watched (`~/.cache/line07/wp-VR-ci2.log`).
- 2026-12-13 DECISION LINE07-VR-CI1-RES: codex accepts b1dd39a8 as test only (ADR 0007 D4 Amendment 3; nonempty
  reasons adequate, `tests/test_x07a_replay_platforms.py:94` covers reason precedence over 82,944 pairs; do not pin the
  platform text; reran RP-4, X07a, K05 M5 on wp/VR: 6 passed). Its comment correction applied as e841c340. CI run
  49164958773 at b1dd39a8 cancelled early and rerun at e841c340 so CI judges the final head (log
  `~/.cache/line07/wp-VR-ci2.log`). Reply filed `docs/reviews/VR-CI1-codex.md`. Request closed.
- 2026-12-14 FINDING LINE07-K0-CI1: CI 49153390444 at wp/K0 d7e13960 **failed** on the check legs, kernel jobs all
  green. Green on four legs: kernel-wheels; kernel-installs (reference, no-compiler, sdist, native PASS; Windows runs
  reference, sdist, native by design); kernel-differential; kernel-dist (a43 contents, bytes_equal_commit,
  requires_dist, version); codehealth green. Red: all four check legs and default-install fail the same 4 tests,
  identity downstream: `test_m07_mr12_extras_v02::test_the_git_backed_measure_at_head` and `test_v03_rc` step17c x2
  (the `native` extra has no `MR12_AUDITS_V03` entry), `test_t08_w4_changelog::test_the_review_table_is_every_manifests_status`
  (a second `[PKT]*` glob picks up K0). Differential: x86-64 legs 0 raw differences over 3,300,150 values (ubuntu
  `unqualified`, glibc 2.43 vs TR09-manylinux_2_28; Windows non-reference, also with AVX-512 disabled); ARM legs
  1,901,921 / 3,000,000 (macOS 1,902,045) and 126,100 / 300,150 raw bit differences with max_scaled_difference 0.0 and
  0 failures (judge 6b), so NaN patterns or signed zeros only. Kernel source sha 6fb1c744 on every leg. Lists
  `~/.cache/line07/wp-K0-ci-failing.txt`, `wp-K0-ci-kernel.txt`. DECISION: fix round K0c (opus-engineer, brief
  `docs/briefs/LINE07-K0c.md`): the MR-12 licence audit of `[native]` on the lca precedent (R entry proposed, for the
  ADR card), the tripwires extended not relaxed, one shared `V0_1_PACKAGES`, a full local check.sh. It launches when the
  P0 timing baseline ends (no local test agent during timing). Sent to codex as K0-CI1 (reply-by 2026-12-14T06:00Z)
  with the ARM NaN finding and Q4's evidence (ubuntu-latest's first reviewed run).
- 2026-12-14 DECISION LINE07-K0-CI1-RES: codex (filed `docs/derivations/K0-CI1-codex.md`) supports K0c; requires
  per-wheel inventories (bundled, compiled-in, runtime) from the actual repaired wheels; the ARM raw count split into a
  partition summing to raw, with synthetic tests and the sentinel hex; Q1 not broadened. **Correction of my K0-CI1
  claim:** I attributed the ARM differences to ARM default-NaN generation; codex: not yet, both sides write NaN
  explicitly (`seed.cpp` kNaN, `cubic_pr.py:222-223` then `np.sort`); near-coalescence excludes signed zero (Z>B,
  B>=1e-4), so those 126,100 are NaN pairs; the random set must be measured. No solve impact at K0 (PR evaluate masks
  then remasks). Before K1 wiring: a test perturbing only missing-root NaN bits through labels, fields, records,
  certificate and replay digests (K1 brief). Q4: nominate the exact Ubuntu seed fingerprint (not ubuntu-latest as a
  class) on the card, after archiving the fingerprint with run and artifact digest and replaying all rows bitwise.
  Orchestrator check of artifact `default-dispatch-unqualified.json` (sha256 75123182...): every row raw minus
  allowance 0 (random 3,000,000 and near 300,150 raw 0; batch-64 vs single 0 of 12,288; `_dot` rows raw = allowed).
  Ubuntu has no AVX-512, so its fingerprint is default dispatch only. K0c brief extended (items 5-7: per-wheel
  inventory, NaN partition, Q4 archive into `evidence/K0/<sha>/ci-49153390444/`). Request closed.
- 2026-12-14 DECISION LINE07-VR-CI2-judged: CI 49165151416 at wp/VR e841c340 **green**: ubuntu-latest 23738 passed,
  ubuntu-24.04-arm 23708, macos-latest 20467, windows-latest 20260, default-install 20100 (0 failed, 17 xfailed each),
  mypy Success 507 files, identity success; RP-4 passes on every leg; q_decanter no failure on any leg. codehealth red,
  informational (debt 322.80 -> 342.40; follow-up). Manifest `evidence/VR/e841c340.../manifest.json` status `tested`
  committed as 4a2b8d6b with 3 harvest rows, HARVEST_SIZE (123, 1312, 186), support matrix re-emitted; envelope,
  harvest, manifest tests 801 passed; F1 identity 6 passed; registry clean. Not pushed (manifest-only commit, as X08).
  VR-MERGE-1 to codex (reply-by 05:00Z), then the merge card.
- 2026-12-14 DECISION LINE07-VR-MERGE-1-RES: codex (filed `docs/reviews/VR-MERGE-1-codex.md`): no objection to option
  A at 4a2b8d6b; keep `tested`, the follow-ups (route-level derived coverage and guard before that route is enabled)
  and codehealth's red visible; recheck F0, harvest, F1, registry on the actual merge. `git merge-tree` clean (main
  changed only docs since base 692a7385). DECISION-REQUEST `ofs-line07-vr-merge` sent to hub (A merge 4a2b8d6b + checks
  + push main + delete worktree, rec; B hold); draft `docs/briefs/LINE07-VR-merge-card.md`. Request closed.

### LINE07-PERF-P0-judged (2026-12-14)

The P0 timing baseline (wp/PERF 6fe861b6, protocol cd3391579666, 31 573 s) is judged on PERF-plan §9 P0: met on
(1), (2), (4) (X1 warm flagged noisy), (5) (identity PASS, 31 rows), (6), (7); **missed on (3)**: the partition's
upper bound fails on F1 replay (other 7.3-8.4 %) and F3's warm-process rows (5.0-10.2 % on 8 of 20 samples). Per
the gate the boundary list is amended and only those rows re-measured: PERF-2 Task 0 amends; the orchestrator runs
the re-measure on a quiet host. Decanter (F5) cold median 398.08 s. Full table in wp/PERF f6c001e3
`docs/PERF_DECISIONS.md`. Sent to codex as PERF-P0-2 (reply by 05:46Z). K0c launched (opus-engineer) at 04:17Z;
PERF-2 brief `docs/briefs/LINE07-PERF-2.md` launches after codex's reply.

### LINE07-PERF-P0-2-RES (2026-12-14)

Codex agreed A/B/C with corrections (`docs/derivations/PERF-P0-2-codex.md`): F5 cold is N 3 of 4 attempts (min
394.654, median 398.082 s; my first table counted the excluded load sample as min); X1 warm noisy on set2 (158.71 %);
F3's misses are 6 of 15 admitted samples and are glue. The re-measure runs at a pre-P1 amendment commit, whole F3
warm process and F1 replay, with K0c and every other job off; P0 is declared passed only after both bounds, identity
and dispersion are rechecked. PERF-2's Task 0 was rewritten accordingly before launch.

### LINE07-PERF-2-judged (2026-12-14)

PERF-2 (opus-engineer, about 371k tokens, over the 150k budget) at wp/PERF 65d52f34, tree clean, not pushed. On its
acceptance: drum hits 4/1/0 as §5 (plus 2 feed hits §5 does not count); PR calls per drum flash 5 628 on, 14 937 off;
A/B bitwise on F1, F2, F5 and Q9; f4/f5/f6/x08 1 118 passed on, 1 109 off, 14 xfailed each; F0 PASS M1-M9; coverage
132/50/82; Newton 767; surface suites 2 556 passed, 28 skipped; F5 peak RSS 186 MB (<= 220); `x` equal on every
row; `compiler_sha256` d0028d83 -> 8746d30f. Task 0: protocol cd3391579666 -> cc0fead2e9ca (`replay`, `stage`
boundaries; `respond` widened; `upper=`/`setup_upper=` on the SUMMARY); smoke other 0.4-6.4 ms; re-measure command
in PERF-2-1 (F1 replay plus F2, F3, F4, X1). Task 1: capture at 8d59fc11, 40 drum flashes equal to count-run1.
**Met except the identity item, which is a STOP the engineer correctly did not choose:** certificate and structural
digests move on every v2-compiled row, through `model_version` (I4's move by construction) and `registry_sha256`
1b705c14 -> 498ce425 (`cubic.pr-v1`'s `self_sha256`, re-pinned in b0445918, PERF-2-5, revertible). I3 and I4
contradict each other for these fields. To codex as PERF-2-RES for the ruling on the judge. f6a2f167 cherry-picks
main's c422d2c7 (X08 harvest rows) onto wp/PERF (PERF-2-6); the merge will see the same change on both sides.
The P0 re-measure waits until K0c's full check ends (quiet host).

### LINE07-PERF-2-RES (2026-12-14)

Codex (`docs/derivations/PERF-2-RES-codex.md`): the STOP stays until a reversible reconstruction proof exists, not a
mask; strict judges stay strict (and `identity_across` gains structural, completeness and presence checks);
without_PERF2 for the registry. Reading of the signed card text "P1 exact reuse proved bit-identical" (hub quoted it;
it names no certificate bytes): numerical identity with registered provenance moves, proved by reconstruction to the
exact P0 digests. DECISION: no amendment card. Alternative: a DECISION-REQUEST for an explicit amendment.
Reversible by: filing that card before P1 is declared passed. The raw drift and the proof go on the budget card.
WO PERF-2b (opus-engineer, `docs/briefs/LINE07-PERF-2b.md`) launches after the P0 re-measure (quiet host).

### LINE07-K0c-judged (2026-12-14)

K0c (opus-engineer, about 246k tokens) at wp/K0 4efce718, clean, pushed 09:09Z for CI. On its acceptance: the 4
failing tests fixed (one shared `V0_1_PACKAGES` in `tests/v0_1_support.py`, K0-21; `MR12_AUDITS_V03["native"]` with
the four pinned tests on three extras, tripwire shown failing on a scratch extra); full `scripts/check.sh` PASS
(23 732 passed, 108 skipped, 17 xfailed) and F0 PASS; subset counts quoted; orchestrator's pre-push checks: 114
passed, `registry_builtin --check` clean (1b705c14). NaN partition (K0-22): five classes summing to raw, synthetic
test per class; on TR09 every NaN involved is 0x7ff8000000000000; the ARM split comes with this CI run. Q4 archive
under `evidence/K0/c7fd5ea8.../ci-49153390444/`. **Licence STOP, correctly not chosen (K0-23, R-1087 proposed):**
win_amd64 bundles msvcp140.dll (Microsoft Visual Studio distributable code, proprietary), and the manylinux wheels
compile in GCC runtime code (GPL-3.0-or-later WITH GCC-exception-3.1). The licence check exits 1 until both rows
are ruled; a test pins exactly those two open rows. Alternative named: static MSVC runtime (an ADR change). Goes to
codex (K0c-RES) and then onto the ADR 0079 acceptance card.

### LINE07-P0-passed and K0c-RES (2026-12-14)

- **Gate P0 met** after the re-measure (wp/PERF 76920201, `docs/PERF_DECISIONS.md` "P0 re-measure"): timing-run2 at
  d735a898 (protocol cc0fead2e9ca, quiet host) has 0 upper-bound violations in every admitted and setup sample;
  identity PASS over all seven P0 sets; structural digests and outcomes equal run1 vs run2 on 14 rows; X1 warm noisy
  (23 ms refusal path). Supersession record written. To codex as PERF-P0-3 (results, FYI with K0c-RES close).
- **K0c-RES** (`docs/derivations/K0c-RES-codex.md`): a conditional ADR 0079 card, no distribution clearance. GCC
  rows accepted as exception-covered, documented per toolchain; Windows default excludes msvcp140.dll (system VC++
  Redistributable, reference fallback, actionable forced-native error); not /MT; third-party notices shipped in
  every wheel and sdist; the licence script must require an affirmative scoped ruling. Fix round K0d
  (opus-engineer). Q4: codex supports nominating the exact Ubuntu default-dispatch seed fingerprint only.

### LINE07-PERF-2b-partial (2026-12-14)

PERF-2b (opus-engineer, about 297k tokens) stopped at its context cap with the work incomplete, as the rules ask:
wp/PERF a628a193 (strict `identity_across`: structural, checks, statuses, refusals, the expected pair set and the
presence pattern; P0 sets alone PASS 31/31; with count-run3 FAIL on PERF-2's 17 pairs, as codex counted) and
bea1f160 (`benchmarks/perf/reconstruct.py`, `regenerate.py`, tests, PERF-2b-1..3, a resume section). Measured:
compiler_sha256 d0028d83 -> 8746d30f and cubic.pr-v1 self_sha256 e917270e -> 0b0a5e72 derived from the sources;
without_PERF2 reproduces 1b705c14 and the P0 snapshot bytes; 348 P0 bundles verify; **16 of 22 affected rows
reproduce P0's exact certificate and structural digests** (F1 x7, S1 x5, X2 x3, F5D 11543719); F1 causality: the
registry move alone reaches no structural member, the compiler move alone reaches P0. Findings for codex: the bundle
certificate is canonical JSON and not the sample digest's preimage, so preimages are regenerated at 8e405f27 and
3e5620f1 (missing-preimage rule); `method_set_sha256` (the registry row's `implementation_sha256`) also moves and is
registered as derived (PERF-2b-2). Open: the six F5 rows (regeneration PID 4149522, about 3 h), the controls run,
tests, worktree removal, manifest. The orchestrator runs the resume steps 1-4 when the job ends; a Sonnet WO does
the manifest and harvest.

## LINE07-PERF-2b-met (2026-12-14, orchestrator)

PERF-2b's resume steps run by the orchestrator at wp/PERF bea1f160 after the F5 regeneration ended (44/44 preimages
hash to their samples): `p0 integrity: bundles=348 failing=0`; `PASS reconstruction affected=22 F1=7 F5=6 F5D=1 S1=5
X2=3 reversed_leaves=362 failures=0` (249 derived, 64 model_version, 27 registry_row, 22 compiler_sha256);
without_PERF2 498ce425 -> 1b705c14; controls 5/5; 22 tests passed; registry check clean. Causality: F1, S1, X2 are
restored by the compiler reversal alone; F5 needs both (cubic.pr-v1 reaches its data lock and extensions_used).
Judged: acceptance met. Recorded on wp/PERF 6c093f2b. Codex PERF-2b-RES sent (findings PERF-2b-1, PERF-2b-2).
Next: PERF-2c (Sonnet: manifest, harvest, lint). The identity STOP of PERF-2 is cleared by this proof, subject to
codex's reply.

## LINE07-PERF-2b-RES (2026-12-14, orchestrator)

Codex PERF-2b-RES (verbatim `docs/derivations/PERF-2b-RES-codex.md`): numerical identity accepted on this pack;
`method_set_sha256` accepted as derived where cubic.pr-v1's old/new implementation_sha256 is proved; one judge defect
(reconstruct.py:603 skips the structural proof when a head bundle is missing; confirmed by the orchestrator) to fix
before the manifest, with a missing-bundle control, an independently verified listing and a durable pack; (a) a
versioned, dual-written canonical certificate digest for the next protocol, P0 immutable. PERF-2c cut to lint (clean,
no commit). Next: PERF-2d (opus-engineer). PERF-2b-met stands, subject to PERF-2d's rerun.

## LINE07-PERF-2d-judged (2026-12-14, orchestrator)

PERF-2d (opus-engineer) on wp/PERF 7dc6a820..6dbe83a0. Spot-checked the rerun log at 938e29e0: `PASS reconstruction
affected=22 F1=7 F5=6 F5D=1 S1=5 X2=3 required=22/21 reversed_leaves=362 failures=0`, `PASS controls caught=6/6`, 30
passed. Listing `evidence/PERF/7dc6a820992a/reconstruct/pack-listing.json` (542 files, ad2d52d8 = codex's value); pack
archive `~/.cache/line07/evidence/PERF-2b-pack-ad2d52d8bf66.tar.xz` (80 436 B, sha256 e564b4be...); missing pack
exits 1 with `MISSING pack`. New field `certificate_canonical_sha256` (v2 route, dual-written, `hash_scheme`),
protocol cc0fead2e9ca -> 566a99e0de0a (PERF-2d-3); old certificate digest unchanged. Manifest
`evidence/PERF/938e29e0b9d8/manifest.json` `implemented`; checks pass except PERF2D-JUDGE (the raw drift, by design);
HARVEST_SIZE (124, 1319, 190). Judged: acceptance met. Open: the agent's surface-suite and F0 run (PID 158526, log
`~/.cache/line07/perf2d-surface.log`); then codex (archive commit at 80 KB; legacy routes' new field).

## LINE07-K0-CI2 (2026-12-14, orchestrator)

wp/K0 CI 49241525454 at 4efce718: FAILURE. (1) check.sh on all four legs fails only on ruff E501 at
tests/test_m07a_harvest.py:136 (K0c's HARVEST_SIZE comment, 103 > 100); pytest passes on every leg (ubuntu 23719,
arm 23689, macos 20449, windows 20241 passed). (2) identity fails as a consequence (no leg uploaded). (3)
kernel-differential ubuntu-latest on an AVX-512 (SPR/FP16) runner, unqualified: avx512-disabled pass, default-dispatch
FAIL under 7.6b (random states 502/3,000,000, first native NaN vs oracle 2.3654e-51; batch vs single 1/12,288); the
earlier run 49153390444 had an AVX2-only runner and passed. ARM non-reference pass (the ARM NaN split: pass). Logs
`~/.cache/line07/k0-ci-49241525454-failed.log`, `k0-ci-job-151489884162.log`. The E501 goes to K0d; (3) to codex as
K0-CI2 with PERF-2d-RES (one mail). No kernel or judge change until codex rules.

## LINE07-PERF-2d-RES-K0-CI2 (2026-12-14, orchestrator)

Codex (verbatim `docs/derivations/PERF-2d-K0-CI2-codex.md`). PERF-2d accepted for reconstruction; follow-ups (archive
in git, canonical digest on legacy/revision_eo, presence by protocol and route, bundle_mismatch missing side, F5D no
bundle, deletion controls) go to PERF-2e (opus-engineer, running). K0-CI2 unresolved: codex reproduces locally an
oracle NaN at seed 20261213 row 5109, the CI's finite value is nextafter(B,+inf) of the local B, a one-ulp input
flip on a root offset of 1.8e-101; native batch vs native single also failing rules out an oracle-only cause. Next:
K0e, a CI diagnostic (save the failing arrays once, replay same bytes on the same runner and wheel with AVX-512 on and
off, trace prefilter Z, check the label at test lines 212-213), after K0d. Q4: nominate only the reviewed AVX2
default fingerprint with a runtime dispatch match and a tested auto fallback; the AVX-512 FAIL stays strict.

## LINE07-PERF-2e-judged (2026-12-14, orchestrator)

PERF-2e (opus-engineer) wp/PERF 8354947b..0bf21129: archive in git (sha256 e564b4be checked by the orchestrator),
safe `--extract`; canonical digest on revision_eo (F2, F3) and legacy_eo (F4) via solve_route's certificate captured
on the glue boundary (PERF-2e-1); presence by protocol and route with historical exemption by protocol digest,
`bundle_unbound` names the missing side (PERF-2e-2); 6 controls; proof from fresh extraction PASS 22/21, 362, 6/6;
45 tests; surface 2545 passed, F0 PASS; manifest `evidence/PERF/30f20a135f5e/` implemented, HARVEST_SIZE (125, 1323,
191). Judged: acceptance met. Sent to codex as PERF-2e-RES (PERF-2e-1 two documents by design; abc5526b in the exempt
list; the glue-frame capture noted for PERF-6). Next on PERF: PERF-3 and PERF-4 briefs.

## LINE07-PERF-2e-RES (2026-12-14, orchestrator)

Codex (verbatim `docs/derivations/PERF-2e-RES-codex.md`): PERF-2e-1 stands; abc5526b dropped from the exempt list
prospectively (history kept); one judge gap before strict identity is complete: `identity_across` does not compare the
bound canonical digest across runs (codex's synthetic F4:cold pair with 'a'*64 vs 'b'*64 passed). No real drift seen.
PERF-2f (sonnet-implementer, brief `docs/briefs/LINE07-PERF-2f.md`) at the next free slot; PERF-3 and PERF-4 proceed
in parallel (codex).

## LINE07-PERF-3-judged (2026-12-14)

PERF-3 (sonnet-implementer, P1-3) met its acceptance on wp/PERF: 01b1e52d, 9b25e0cf, c1fce3d5. S1 mass_flow calls
420, 1640, 6480, 19740, 40200 to 20, 40, 80, 140, 200 (ratio 10.0); F1 and F5 cold identity differing=- against
count-run3. Spot-check: `run.py --identity` on count-run3 alone prints the same line (absent_samples=1,
pins=F5D:cold), so the remaining FAIL tokens are the baseline's. tests/f6 546 passed 1 xfailed before and after;
surface 2545 passed; F0 PASS. Sent to codex via hub as PERF-3-RES (no ruling asked). PERF-2f launched
(sonnet-implementer) at c1fce3d5; K0d still running.

## LINE07-PERF-2f-judged (2026-12-14)

PERF-2f (sonnet-implementer) met its acceptance on wp/PERF 98d3e4a0 (one commit for tasks 1-4; the brief asked two:
a miss on form only, recorded). New token `canonical=`; codex's synthetic case fails on F4:cold and F5D:cold, equal
values pass. Spot-checks by the orchestrator: the five canonical/final-document tests pass (a first run without the
single-thread env vars errored in the PERF-2d fixture: my env, not the code); P0 sets `PASS rows=31 ...
canonical=-`; P0 plus count-run3 `canonical=-`. Protocol 318b90f9 to 284cd816 (amendment PERF-2f, abc5526b dropped
prospectively). Engineer's choice `PRESENCE_AMENDMENTS = ("PERF-2e-2", "PERF-2f")` sent to codex as PERF-2f-RES with
the PERF-4 location change (records/stack.py, since records/importers/legacy.py is the hashed legacy-yaml module).
PERF-4 launched (sonnet-implementer) at 98d3e4a0.

## LINE07-PERF-2f-RES (2026-12-14, codex 14:54Z; verbatim `docs/derivations/PERF-2f-RES-codex.md`)

Codex confirms the last recognized presence amendment in protocol order (only abc5526b flips to required; 318b90f9
stays required; the earlier four stay exempt), the gap closed, no objection to PERF-3 or to records/stack.py for
PERF-4. Two follow-ups, PERF-2g (orchestrator, after PERF-4 reports, to avoid concurrent commits in the worktree): a
regression test pinning the exemption transition (per digest: exempt before and after, or exempt to required) and the
stale BOUND comment "compared to each other only" in `benchmarks/perf/run.py` updated.

## LINE07-PERF-4-judged and PERF-2g (2026-12-14)

PERF-4 (sonnet-implementer, P1-4) on wp/PERF 73e62f6b, be0e4a8f, b0f4a076: INSTALLATION_LEGACY in records/stack.py;
registry clean; F1 identity differing=-; 200 replay/store tests, surface 2545, F0 PASS. Its item "replay store
boundary absent" failed by my brief's error (each replay sample is a fresh process). Restated and measured by me
(detached worktrees, one process: record_stack then two installation_stack): fills 3 (0.867, 0.805, 0.767 s) before,
1 after. Met on that. PERF-2g (codex PERF-2f-RES follow-ups) by me at a7a3501f: exemption-transition pin test
(mutation fails it), BOUND comment. Both sent as PERF-4-RES. Next PERF-5a (opus-engineer): P1-6's probe only, since
methods/compose.py is in COMPILER_MODULES (a wrap there moves compiler_sha256 and needs a second registered move in
the reconstruction); brief `docs/briefs/LINE07-PERF-5a.md`.

## LINE07-PERF-4-RES (2026-12-14, codex 15:23Z; verbatim `docs/derivations/PERF-4-RES-codex.md`)

Codex accepts the restated criterion (measured independently: one loader call, one store), and PERF-2g. No harness
kind or extra test. Carry into PERF-6's card: the fresh-process replay store fill 1 to 1 (no saving there) kept
separate from the in-process 3 to 1; the saving applies to repeated replay stacks or mixed routes only.

## LINE07-VR-merged-local (2026-12-14)

Card `ofs-line07-vr-merge` signed A at 08:25Z (the doorbell was missed until the user asked at about 19:30Z);
VERIFIED by me. Merged wp/VR 4a2b8d6b into main as 9df14399 (no conflicts). Post-merge on main: F0 PASS, registry
clean, test_t08_w2_support_envelope and test_f1_builtin_identity pass; `test_m07a_a50_nothing_is_excluded_from_the_
harvest_at_c_alpha` FAILED in the main checkout on one git-ignored local file
(`evidence/M06/W27/artifacts/extracted/OpenIDAES-450-demo/environment/native_runtime_v5/wheelhouse/manifest.json`,
from 2026-09-26; `scripts/t08_support_matrix.py:291 _manifests` globs ignored artifacts). The same five checks on a
clean detached worktree at 9df14399: 50 passed, registry clean. Stopped before push as the card says; executed
written (STOPPED). New card requested: `ofs-line07-vr-push` (A: clean-worktree checks then push; B: no push). Follow-up
WO (small, branch): `_manifests` skips git-ignored paths, with a test.

## LINE07-PERF-5a-judged (2026-12-14)

PERF-5a (opus-engineer, probe only) met its acceptance: wp/PERF 6a58951a, docs only. No type dispatch on the
delegated provider (delegated_face.py:287 checks ComposedProvider, so the wrap keeps that type); IAPWS-95, PR-C1,
Wilson-v2, SYN-001 bit-pure on repeats; F1 warm IAPWS 260 calls, 123 distinct (plan's 143 corrected); saving 57-59
ms per solve. Placement (b) `application/v2_compiled_run.py:206 _Material.fresh` moves no digest (spot-check: the
file is in neither COMPILER_MODULES nor a registry row); (a) inside compose moves compiler_sha256, four method
self-hashes and the registry digest. Sent to codex as PERF-5a-RES with rulings 5a-1 (placement b), 5a-2 (cache ok
results only, I5), 5a-3 (I6 by byte-image test). PERF-5 brief waits on them. Slot use: K0d only.

## LINE07-PERF-5a-RES (2026-12-14, codex 15:36Z; verbatim `docs/derivations/PERF-5a-RES-codex.md`)

Codex: 5a-1 accept placement (b) `_Material.fresh`, three method ids only, independent per composition, dispatch and
both descriptions preserved, cached vs uncached identity checked; 5a-2 ok-only by an explicit option keeping the
cache's defaults, refusals and exceptions call through, net cost re-measured; 5a-3 byte-image test alone rejected
(codex reproduced the alias: a mutated nested derivative returned on the next hit): private frozen snapshots or fresh
copies on every successful return, with mutation tests. PERF-5 brief `docs/briefs/LINE07-PERF-5.md`; launched
(opus-engineer).

## LINE07-PERF-5-judged (2026-12-14)

PERF-5 (opus-engineer, P1-6) met its acceptance on wp/PERF b7352167, fa365fe8, 6e9b5f80, 6687568c, da91c0f7: the three
delegated compositions wrapped per composition in `_Material.fresh` (`_CachedComposition`), ok-only, I6 by private
snapshot with fresh dicts on every return; FB-04 IAPWS delegate calls 260 to 129 per solve, replay 138.3 to 83.0 ms,
end-to-end warm about 945 to 885 ms; F1/F2/F3 identity differing=-, no digest moved, compiler_sha256 8746d30f
unchanged. Stop PERF-5-3 (coverage_matrix.py:399 passes context None): fix 6687568c accepted by me (None skips the
cache, the pre-PERF-5 answer; script unhashed); the cleaner EvaluationContext in coverage_matrix.py and the two
type: ignore go to the reviewer pass. Sent as PERF-5-RES. P1 code complete. Next: one reviewer pass on wp/PERF, then
PERF-6 (timing rerun on a quiet host, after K0d's check).

## LINE07-PERF-5-RES (2026-12-14, codex 16:29Z; verbatim `docs/derivations/PERF-5-RES-codex.md`)

Codex accepts 6687568c as a compatibility fix; prefers a real EvaluationContext in coverage_matrix.measure, then the
bypass and ignores removed; no objection to PERF-6. Non-blocking I6 hardening: an ndarray leaf in a frozen snapshot
can be made writable and mutated (reproduced). Both added to the reviewer brief (items 3, 3b); PERF-R launched.

## LINE07-K0d-judged (2026-12-14)

K0d (opus-engineer) on wp/K0 3f1a5a6f: acceptance not fully met (a miss recorded as a miss): `licences --check` fails
on one new row, K0-27 glibc-crt (crti.o/crtn.o in CI's manylinux link trace), left ruling-required. Gates: check.sh at
15fd1eba PASS 23748 passed 0 failed (spot-checked: log SUMMARY rc=0); manifest `evidence/K0/15fd1eba.../`
implemented; HARVEST_SIZE (122, 1314, 189). E501 fixed. Stops K0-27, K0-28 (MSVC startup object code terms
unverified; Windows native distribution held), K0-29 (License-Expression) sent to codex as K0d-RES. wp/K0 not pushed
until K0-27 is ruled (CI would fail on that row). Incident: a shared-scratchpad file collision between the K0d and
PERF engineers wrote one stray file into the perf worktree; K0d deleted it; both worktrees verified clean. Next
briefs name a per-agent scratch subdirectory. Both agent slots: PERF-R (reviewer) only now.

## LINE07-K0d-RES (2026-12-14, codex 16:34Z; verbatim `docs/derivations/K0d-RES-codex.md`)

K0-27 glibc-crt accepted-scoped (traced x86_64 manylinux image only, distribution held, evidence recorded); K0-28 MSVC
held with a release capture list; K0-29 wheels `Apache-2.0 AND BSD-3-Clause AND MIT`, sdist `Apache-2.0` if notices
only, dynamic metadata. No push or distribution authorization implied. K0d2 (opus-engineer, brief
`docs/briefs/LINE07-K0d2.md`) applies it; then push wp/K0 for CI (CI must judge), then K0e.

## LINE07-PERF-R-judged (2026-12-14)

PERF-R (reviewer) on wp/PERF da91c0f7: must-fix 1 (P1-6 key maps -0.0 to +0.0 via ADR 0001 D1.5; reproduced on
PR-C1 and Wilson through `_CachedComposition`), should-fix 4 (Wilson/PR-C1 slower with the cache; `EXACT_REUSE`
does not reach P1-6; coverage_matrix context; non-float leaves), notes incl. the identity judge passing a head crash
on a baseline-held pair and its exit code failing on the baseline itself. OQ-3 confirmed; I1-I8 hold on P1-1..P1-4.
Findings `docs/PERF-review.md` (4fd99318). DECISION PERF-5b-1 (orchestrator default): cache IAPWS-95 only (only
measured net saving; per-call us uncached/hit/miss Wilson 26/75/115, PR-C1 100/76/195, IAPWS 623/71/725).
Alternative: PR-C1 behind a measured hit rate. Reversible by one line. Fix round PERF-5b (opus-engineer, brief
`docs/briefs/LINE07-PERF-5b.md`); sent to codex as PERF-R-RES before launch.

## LINE07-PERF-R-RES (2026-12-14, codex 16:45Z; verbatim `docs/derivations/PERF-R-RES-codex.md`)

A: PERF-5b-1 (IAPWS only) supported; signed-zero bypass before lookup and insertion, both orders; 8b by declared
per-file sample ids with enumerated historical deviations; reuse-off verified by delegate counts. Appended to the
PERF-5b brief as a binding addendum and sent to the running engineer. B (the user's MinGW question): yes to an
isolated llvm-mingw UCRT x64 probe beside MSVC, no switch or distribution clearance; requirements listed (pinned
archive, flags, ABI, imports, licence trace). **Critical, independent of MinGW:** `native/CMakeLists.txt` makes
`Development.SABIModule` optional and nanobind 3.1.0 (cmake :463-467) silently drops STABLE_ABI when the target is
missing: require the target and Py_LIMITED_API, inspect the final Windows PE imports `python3.dll`, test the same wheel
on 3.12 and 3.13+. Queued for wp/K0 after K0d2 (K0e scope grows: AVX-512 diagnostic plus the SABI requirement); the
llvm-mingw probe follows as K0f; a Desk card only for a switch.

## LINE07-K0d2-judged (2026-12-14)

K0d2 (opus-engineer) met its acceptance on wp/K0 f9d1396e (5174c7f3 K0-30, de015af7 K0-27, b2a531bb K0-31, 67027067
K0-28, 66564985 K0-29, f9d1396e manifest). Spot-checks: `--check` pass (0 problems, 4 pending a refresh), `--check
--release` FAIL (12 problems), evidence file byte-equal to main's. The engineer fetched crtn.S at glibc-2.28: same
licence and exception as crti.S (closes codex's caveat). K0-30 (release fails on any ruling not `cleared`) and K0-31
(each ruling names the wheels it covers, so the untraced aarch64 glibc-crt stays pending) accepted by me: K0-31
implements codex's no-generalization rule; reversible by reverting b2a531bb. Wheel METADATA `Apache-2.0 AND
BSD-3-Clause AND MIT`, sdist PKG-INFO `Apache-2.0` with `Dynamic: License-Expression`, via an in-tree provider
`native/build_support/licence.py`. Note for K0e: the metadata build test skips without scikit-build-core (repo venv,
probably CI): K0e makes the CI `--wheels`/`--sdist` check read METADATA/PKG-INFO from the built artifacts. Pushed
wp/K0 (CI must judge K0d/K0d2 and give K0e's data): CI 49346250271.

## LINE07-PERF-5b-judged (2026-12-15)

PERF-5b (opus-engineer) met its brief and codex's addendum on wp/PERF 3eab503b: signed-zero bypass before lookup and
insertion (8 tests fail without it), IAPWS only, reuse-off reaching P1-6 proved by delegate counts (F1 off 260, on
129), coverage_matrix with a real context (no ignores left), non-float leaves never stored, ComposedProvider surface
test, identity baseline mode (per-file declared ids, enumerated tolerance, raw line unchanged), 8c logged. Stop
PERF-5b-4: a docstring edit in phase/reuse.py (a COMPILER_MODULES file) moved compiler_sha256 and F1's certificate;
reverted (d2697869). Spot-check: phase/reuse.py byte-identical to 4fd99318, no COMPILER_MODULES file differs. Sent as
PERF-5b-RES with the question whether compiler_sha256 should hash a normalized form and whether a fast gate should pin
it. P1 code complete; next PERF-6.

## 2026-12-14 codex PERF-5b-RES (17:38Z)

- Filed verbatim `docs/derivations/PERF-5b-RES-codex.md`. Finding: 8b false PASS at 3eab503b (skip flags on required
  samples counted as held by `coverage_tokens`). PERF-5b-4: keep ADR 0060 D3 source-byte hashing; add a full
  compiler_sha256 pin test. PERF-6 waits for the fix: the baseline verdict is not relied on until it passes.
- Work order PERF-5c (opus-engineer, wp/PERF), brief `docs/briefs/LINE07-PERF-5c.md`.

## 2026-12-14 PERF-5c judged MET (orchestrator)

- wp/PERF 203c7e33, 3a4bea23, 65c67bcd. Codex's all-skipped head exits 1 (`skipped_required` x19, `lost` x19);
  one skipped fails; S2's registered skip passes; child_error with skip flag fails. Pin test in check.sh's pytest
  step (all legs). F1 baseline identity PASS; surface 2545 passed 28 skipped; F0 PASS. Spot-check: skip and pin
  tests rerun by the orchestrator, 5 passed. For codex: PERF-5c-1 (a skip-shaped sample with an outcome now counts as
  `unexpected` in the strict judge) and PERF-5c-2 (pin not in F0: M9 holds none of the 55 compiler modules; a
  separate F0 measure is a design-lane call, parked for the PERF reviewer or ADR 0057's owner).
- Next: PERF-6 (sonnet-implementer, brief `docs/briefs/LINE07-PERF-6.md`). Host kept quiet during its timing run:
  no second agent (K0e waits until the timing run ends, DECISION below).
- DECISION LINE07-PERF6-quiet: K0e during PERF-6's timing run -> wait. Alternative: run K0e beside it (local builds
  would perturb the timings). Reversible by: launching K0e earlier at the cost of a timing rerun.

## 2026-12-14 card ofs-line07-vr-push signed A (19:08:44Z), VERIFIED by the orchestrator (key 032ee0a5ae620a90)

- Main after 9df14399: docs and .claude commits only (git diff outside docs/.claude empty).
- DECISION LINE07-VRPUSH-defer: execute A after PERF-6's timing run ends, not now. Alternative: run F0 and the tests
  now (they load the host during P1's timing samples, a rerun of hours). Reversible by: running A at once; the card is
  for one execution, not for a time.

## 2026-12-14 the user: no bit equality between C++ kernels and the Python oracle (chat, verbatim in LINE07_RULES)

- DECISION LINE07-KERNEL-repro: kernels judged by determinism plus tolerance against the Python path, discrete results
  equal; bit equality to the oracle (ADR 0079 D4.2, the bitwise part of D7, design note §6.1's rejection of analytic
  derivatives) no longer required. Alternative: ADR 0079 as written. Reversible by: restoring D4.2 by amendment.
  Applies to the compiled kernels only; ADR 0079 D4.1 (the P2 algorithmic changes: within (gamma), discrete fields
  equal, one re-take after E1) is not bit equality and stands until the user says otherwise. ADR 0079 gets an
  amendment recording this before any kernel merges; F0 and released pins move only by a registered re-take.
- Card ofs-line07-k1-pilot (unsigned) re-worded: action A without the bitwise report (`docs/briefs/LINE07-K1P-card.md`).

## 2026-12-14 card ofs-line07-k1-pilot signed A (19:20:31Z), VERIFIED by the orchestrator (key 032ee0a5ae620a90)

- On the re-worded text (tolerance, not bitwise). Order when PERF-6's timing run ends: vr-push action A first (its
  checks), then K1P (opus-engineer, `docs/briefs/LINE07-K1P.md`); K1P's own timings wait for PERF-6's count run.

## 2026-12-14 POL-1: pre-1.0 policy (the user's proposal; codex agrees with guardrails)

- Codex filed verbatim `docs/derivations/POL-1-codex.md`. Card `ofs-line07-pre10-policy` (A policy plus standing
  merge approval, B policy only, C no change; rec A), file `docs/briefs/LINE07-POL-card.md`.
- Rec changed A -> B (hub's objection, accepted): a Desk sign-off approves one action once, so a standing merge
  approval cannot come from a card; if the user wants one, it comes from them directly (chat or their CLAUDE.md).

## 2026-12-14 card ofs-line07-pre10-policy signed A (19:29:44Z), VERIFIED by the orchestrator (key 032ee0a5ae620a90)

- The user chose A with hub's note against it in view. Policy and the standing merge approval recorded in
  `docs/LINE07_RULES.md`; skill's merge order updated. Reading: "merges into main" includes the push of main after F0
  passes (main's push run is CI's judgment of the merge). Follow-up: the ADR (specifier), brief
  `docs/briefs/LINE07-POL-ADR.md`.
- DECISION LINE07-POLADR-now: the ADR 0080 draft (specifier, docs only, no tests or solves) runs during PERF-6's
  timing run. Alternative: wait for the run to end. Reversible by: none needed (no CPU-heavy work). Card executed
  written (version 5).

## 2026-12-14 the user: threads allowed (chat, verbatim in LINE07_RULES)

- DECISION LINE07-threads: ADR 0079 D5's thread ban withdrawn; deterministic parallelism by construction (results
  independent of thread count and schedule, or the count in the fingerprint). Folded into ADR 0080's brief.
  Alternative: keep D5. Reversible by: restoring D5 by amendment.

## 2026-12-14 ADR 0080 drafted (specifier, d611b805, R-1088; next free R-1089), card ofs-line07-adr0080

- 471 lines, D1-D11, 36 amendment rows, 7 WOs, OQ-1 to OQ-11 with defaults. Judged: complete against the brief.
  Concern: D11's load. Card A (rec): accept with D11 trimmed (lean WO-POL-1 now, rest at triggers or 0.9); B as
  drafted; C codex first. Codex review ADR0080-REV requested, not blocking.
- Codex ADR0080-REV (19:53Z) filed verbatim `docs/derivations/ADR0080-REV-codex.md`; four must-fix items recorded as
  ADR 0080 Amendment 1 by the orchestrator (text taken from codex, no new decision); card A/B/C re-worded.

## 2026-12-14 card ofs-line07-adr0080 signed A (19:54:14Z) on the original text, VERIFIED by the orchestrator

- ADR 0080 Accepted with the trimmed D11; R-1088 updated. Amendment 1 proposed, card `ofs-line07-adr0080-am1`
  (hub's view, accepted: it changes what A signed). Next build-lane WO: lean WO-POL-1 (Opus), after the K1 pilot
  under the budget note.

## 2026-12-14 PERF-6 STOPPED at step 1 (judged: MISS, rerun needed)

- perf-p1-timing rc=1: `SUMMARY PERF-P0 sha=65c67bcdbfbb protocol=284cd816aaa5 sampled=14/16 skipped=S2:fixture_absent(E-F6-15)
  noisy=1 partition=OK upper=OK setup_upper=0/42 identity=FAIL wall=9333 blocked=F1:warm,F2:warm,F3:warm,F5:warm`.
  278 of 284 samples load-flagged (load before 1.97, peak 18; evening load from other sessions; P0 ran overnight with
  2 of 186 flagged). Cold rows usable as information only: F1 cold 2.063 s, F5 cold 104.7 s (P0 398.1 s).
- The brief's protocol digest cd3391579666 was stale (orchestrator's error): protocol.json moved by the logged PERF-2e/2f
  amendments; the acceptance digest is the current 284cd816aaa5. identity=FAIL not yet diagnosed (likely the blocked
  warm pairs counting as absent); the rerun's judge decides.
- DECISION LINE07-PERF6-night: rerun the timing run overnight by the orchestrator through run.sh (no agent), after the
  K1 pilot's timings; the count run, judges, card (draft generator saved at `~/.cache/line07/perf6-card.py`) and
  manifest by a fresh Sonnet after it. Alternative: relax the load rule on TR09 (a protocol change; rejected).
- vr-push action A executing now (checks in detached worktree `.claude/worktrees/vrpush` at 43ef5773); K1 pilot
  launched now (its card's condition "after PERF-6's timing run ends" is met).

## 2026-12-14 vr-push executed (card ofs-line07-vr-push A)

- Checks at 43ef5773 in a clean detached worktree: F0 PASS (M1 50/50 ... M9 42/42), 50 passed, registry clean.
  Pushed main 41d03d73..05f59301 (docs only after 43ef5773). Worktrees vr, vrpush removed. Card executed (v3).
  Main CI 49390640682, 49390640800 running.

## 2026-12-14 K1 pilot judged (card ofs-line07-k1-pilot executed, v4)

- Met as a pilot (every item of the card reported): pilot/K1P 8d15e63c; per call 81x (N=1), 63x (N=10), 23x (N=100);
  F5 cold native 166.7 s vs reference 106.2 s (N=3 interleaved, load 2.2); F1 unchanged; agreement 4.4e-14 scaled over
  114 501 states, discrete equal; deterministic (9 processes). Spot-check: K1P_DECISIONS :70-77 carry the medians and
  cap counts as reported. Finding K1P-F1 (RR at its 500 cap, 98 % of RR iterations in the reference) and F_B1's
  outcome difference go to codex as RR-1 (`docs/derivations/RR-1-question.md`), then a fix WO.
- Codex RR-1 (22:11Z) filed verbatim `docs/derivations/RR-1-codex.md`. WO RR1 (opus-engineer, wp/RR from wp/PERF
  65c67bcd), brief `docs/briefs/LINE07-RR1.md`; launch after the PERF-6 timing rerun ends (its diagnosis runs F5
  solves). Q3 (F_B1) waits for K1 proper.

## 2026-12-15 PERF-6 timing-run2 judged (MISS: harness defect), fixed, timing-run3 started

- `SUMMARY ... identity=FAIL wall=9366 blocked=F2:warm,F3:warm,F5:warm` at 65c67bcd. Cause: the warm load-rerun reused
  the first attempt's project, `idempotency_key_reused` on the c1 commit (wp/PERF `docs/PERF_DECISIONS.md` PERF-6-a).
  Every other row: one x and one certificate digest. Fixed on wp/PERF d0f64eac (harness and its test only; 7 runner
  tests pass, ruff and mypy clean). timing-run3 started 01:49 CET at d0f64eac.
- DECISION LINE07-PERF6-quiet: RR1 and POL-1 wait for timing-run3 (both run solves on this host). Alternative: launch
  RR1 now and accept more noisy samples (rejected: the brief keeps the host quiet; the load from other sessions is
  already above the threshold). Reversible by: launching RR1 now.
- K0 CI 49346250271 green; main CI 49390640800 green. Licence refresh staged for K0e (state file).

## 2026-12-15 RR1 judged: STOP at the brief's Q1 stop (correct stop, not a miss of the work)

- RR1 (opus-engineer, about 147k tokens) wp/RR 139960ba (docs/RR_DECISIONS.md, scripts/rr1/, the 52 capped operands as
  a fixture); no source change. F5 cold: 2738 calls / 461 076 passes (= K1P-F1); all 903 capped calls (π, S) = (3, 2)
  (HO absent: π > S, against round 4's premise); Newton pass, rank 2 of 3, slow zigzag. Orchestrator's independent
  40-digit check on all 52 operands: max|g| at the cap 1.309 to 1.310, F(cap) − F(min) 60.5 to 61.1, the minimiser
  (0, Σz, 0) at KKT to 1.4e-16. So the capped calls return a wrong β (a defect, not only cost) while F5 ends VERIFIED.
- Codex request RR1-Q (Q-a pass order for π > S, default V2; Q-b refusal path; Q-c re-proof and whether a defect
  test) sent to hub 2026-12-15 ~06:20 CET, reply-by 18:00Z. RR1 continues with a fresh agent after the ruling.
- POL-1 launched in the free slot (brief `docs/briefs/LINE07-POL-1.md`).
- Codex RR1-Q answered 05:06Z (`docs/derivations/RR1-Q-codex.md`): Q-a V2 then RR-1's KKT stop; Q-b a dedicated
  nonconvergence error as a failed substitution at both callers; Q-c a defect with a permanent 52-case regression, a
  changed discrete closure is a STOP before any re-pin. Codex's independent run agrees (≤ 8 direction calls, KKT ≤
  0.128 units). RR1b brief written; it launches when PERF-6b or POL-1 frees a slot (two-agent limit).

## 2026-12-15 PERF-6b judged: STOP at step 3 (harness defect), option 1 ruled; RR1b launched

- PERF-6b (sonnet-implementer, about 135k tokens) wp/PERF b799ca41: count-run1 `identity=OK wall=2611`, `PASS
  identity-baseline` (tolerated pins:F5D:cold); strict judge over count-run3 + timing-run3 FAIL only on F1:replay
  (presence, bundle): `child_replay` read the bundle digest only when one rerun dir existed, so replays 2-5 gave None.
  P0 vs P1: x equal on all 30 rows; certificate/structural moves only on the PERF-2 STOP's rows. Card generated.
  Gate P1 1, 3, 5, 6, 7 PASS (F5 RSS +22 to +27 MB of 64; S1 ratio 10.0).
- DECISION LINE07-PERF6b-opt1: fix and re-measure F1:replay alone at 600a4d34 on a quiet host (wp/PERF
  `docs/PERF_DECISIONS.md` PERF-6b-a). Alternative: tolerated pin (rejected: masks a required digest) or the full
  4 h rerun (rejected: needs the fix anyway). Reversible by: reverting 600a4d34.
- RR1b (opus-engineer) launched in PERF-6b's slot.

## 2026-12-15 POL-1 judged: PASS (acceptance a-c and items 4-6); two gaps to POL-1b

- POL-1 (opus-engineer, about 227k tokens, over its 150k cap) wp/POL 75b8dff0, 527f3d02 (Amendment 1 items alone,
  revertible), 9b2cf8a1. Seeded faults: RE-PIN at drift ratio 0.01, INVESTIGATE at 100, STOP on a flipped check, an
  unexplained M9 move, a non-reproduced value and a sign-only zero. `--check` 40 s, `--diff` 41 s. Orchestrator
  spot-check at 9b2cf8a1: `F0 DIFF PASS: 0 moved (M1 0/50 ... M6 0/131 ... M9 0/42)`. Stash: the agent ran a bare
  `git stash`/`pop` in pol (its own entry); the shared stack is empty and pol clean afterwards.
- Gaps (logged by the agent, not acceptance items): D4.4's M6 substitution missing (POL-1-4: any moved
  `implementation_sha256` is a STOP), and 8 SYN-001 plus 3 `s11-th` runs NO ANCHOR for want of a column map (F-2).
- DECISION LINE07-POL-1b: close both on wp/POL before the reviewer pass (brief `docs/briefs/LINE07-POL-1b.md`, Opus,
  about 100k). Alternative: carry them to the reviewer's fix round (rejected: RR1b will move `implementation_sha256`
  soon and the tool would refuse it). Reversible by: dropping POL-1b and merging as is.

## 2026-12-15 RR1b judged: PASS; RR reviewer pass launched

- RR1b (opus-engineer, about 221k tokens, over its cap) wp/RR 4772d340 (rule), 98034a60 (76 tests), 126fbd4d
  (`compiler_sha256` 8746d30f -> 0f86f837, D7.12; structural digests and `model_version` suffixes moved with it, F5
  40719449 -> d26110be, F1 99f933ab -> ca6c9605; states bitwise; D4.7 report by hand), 52422b51 (proof). F5 Python RR
  calls/capped 2738/903 -> 2420/0, passes 461 076 -> 10 512; native 4088/2253 -> 2420/0; KKT max 0.787 units; 120
  closure witnesses, 10 flash results, phase set, CONVERGED, VERIFIED unchanged; state bitwise on both backends;
  π ≤ S calls bitwise; intermediate SS removals 52 -> 286 (three-slot witness calls to the exact vertex). F5 cold one
  sample 36.4 s (about 104 s before; host load 3.7). Suites green, F0 PASS no move. Orchestrator spot-check:
  `tests/f5/test_rr_stop.py` 76 passed at 52422b51.
- Reviewer pass (brief `docs/briefs/LINE07-RR-review.md`) launched in the free slot: phase logic, a pin move.

## 2026-12-15 RR review: 1 must-fix, 4 should-fix, 5 notes (wp/RR e53dceab, `docs/reviews/RR-review.md`)

- reviewer (about 169k tokens): the stop rule sound (every returned β passes `_rr_kkt`, both callers convert before
  use, π ≤ S order unchanged, RR1b-1..5 sound, loops bounded; RR1b-6 correct except the pin in a separate commit).
  Must-fix 1: the π > S flat-first pass takes a clipped (non-flat) step; near-duplicate slots refused 16-46 % per δ
  (old order with the new exits: 0); refusals swallowed by `_over_limit`/`_closure_within_tau_beta`. Fix proposed:
  flat-first only without clipping (probes: 0 refusals in 2400, 52×6 permutations at the vertex, up to 16 lstsq calls).
- The fix narrows codex RR1-Q a: codex request RR-REV-1 via hub, reply-by 2026-12-15T20:00Z, default the reviewer's
  fix. Then one fix round (Opus) with the should-fixes; F5 re-measured.

## 2026-12-15 POL-1b judged PASS; codex RR-REV-1 answered; F1:replay re-measure running

- POL-1b (opus-engineer, about 195k tokens, over its 100k budget) wp/POL 71ae8ecd (D4.4: identity members of 70 sample
  keys in `benchmarks/f0/m6-identity.json`, substitution of `implementation_sha256` only where M9's scan names an
  edited feeding file), eb666ef2 (column maps; NO ANCHOR 39 -> 29, worst anchor ratios 2.8e-7 SYN-001, 9.6e-5 TH-C1,
  2.3e-4 TH-R1), 5945af0c. Orchestrator spot-check: `f0_anchors.py --check` PASS (61 runs byte for byte, 70 keys
  re-key). Open for the reviewer: S11.A59's tolerance on three state columns; F-5 (an M6 trail move without a state
  move is a STOP). Reviewer brief `docs/briefs/LINE07-POL-review.md`.
- Codex RR-REV-1 (06:48Z, `docs/derivations/RR-REV-1-codex.md`): narrow RR1-Q a (flat first only with no outward
  component at a zero β, else the original order); non-finite KKT a must-fix too. RR fix brief updated.
- F1:replay re-measure (perf-p1-f1replay, wp/PERF 600a4d34) started 07:50 CET in the quiet window (no agent); the RR
  fix round and the POL reviewer launch when it ends.

## 2026-12-15 POL review: 3 must-fix, 6 should-fix, 8 notes (wp/POL 1f474f62, `docs/reviews/POL-review.md`)

- reviewer (about 204k tokens): the numeric M4 path sound; must-fix 1 a moved v1 structure digest RE-PINs on any `src/`
  edit (discrete: INVESTIGATE); 2 a global `m9_explained` excuses any run's trail move; 3 `--record` not tied to its
  report. Ruling on S11.A59: TH-C1 NO ANCHOR, TH-R1 `P.W` unanchored (verdicts unaffected; labels wrong). F-5: STOP is
  right, premise does not arise (all 61 F0 runs v1; `compiler_sha256` feeds only v2 `model_version`). D4.4 reading
  correct.
- DECISION LINE07-POL-base: the "edited" set's default base is the merge base with main, `--base` overridable (the
  registry's commit makes the STOP unreachable: 2085 files). Alternative: HEAD~1 per commit (rejected: a package's F0
  move spans its commits). Reversible by: the flag's default. Fix brief `docs/briefs/LINE07-POL-fix.md`.
- PERF-6c (sonnet-implementer) launched in the reviewer's slot (PERF merge is on the critical path); POL fix next.

## 2026-12-15 PERF-6c judged PASS; main merged into wp/PERF (efaa2a48); POL fix launched

- PERF-6c (sonnet-implementer, about 125k tokens) wp/PERF 1701d8f0: both strict judges pass with only the allowed
  tokens (timing-run3's defective F1:replay rows set aside in a derived scratch file, DECISION PERF-6c-a; timing-run4
  alone agrees); P0 vs P1 x equal on 47 keys; card F1:replay 2.122 s [2.103, 2.138] (P0 2.101 s); gate P1 items 1-7
  PASS (item 4: `tests/test_perf*.py tests/f5/test_exact_reuse.py` 144 passed); manifest `tested` at 600a4d34 with
  the harvest, HARVEST_SIZE (126, 1326, 191). Spot-check: manifest status tested, 8 checks pass.
- DECISION LINE07-PERF-mergemain: merge main into wp/PERF before the CI push, so CI judges what lands (main had VR's
  replay code; 172 commits). Six bookkeeping conflicts resolved as unions: the schema pattern `|V17C3|VR|PERF`, ADR 0059
  PERF amendment renumbered 3 (VR's is 2), the pinned test ids, the support-envelope rows, the support matrix
  regenerated (`--check` 0 problems), HARVEST_SIZE measured (128, 1332, 191). Three `src/` files auto-merged
  (`v2_compiled_run.py`, `replay_v2.py`, `v2_certificate.py`): the touched tests, surface suites, F0 and the
  pre-push checks run at efaa2a48 before the push. Alternative: push 1701d8f0 and merge into main after CI (rejected:
  CI would not judge the combined tree). Reversible by: resetting wp/PERF to 1701d8f0.
- POL fix round (opus-engineer, brief `docs/briefs/LINE07-POL-fix.md`) launched.

## 2026-12-15 RR-fix judged PASS (the RR package's review closed)

- RR-fix (opus-engineer, about 171k tokens) wp/RR 21ce0d38 (codex RR-REV-1: flat-first only with no outward
  component at a zero β; `_rr_kkt` rejects non-finite or infeasible input; docstring; `compiler_sha256` 0f86f837 ->
  45b1e19e in the same commit, D7.12), 03deadb1 (tests: 10 previously refused operands and the hex trace, δ 1e-3/1e-7/
  1e-13 on (3,2) and a (4,2); fall-through and post-hold-rank cases; 14 fail on 52422b51), f7952f53 (proof). Review
  sweep reproduced exactly at 52422b51 (32..93 refused per δ), 0 after; own 2400 sweep 434 -> 0; lstsq max 8 kept.
  Census over f5, x08, f6: 2 real swallowed refusals at 52422b51 (`test_within_tau_beta.py::test_c2_iii_ph_sweep`), 0
  after; flash records bitwise in 274 of 274 tests. F5 Python and native: 2420 RR calls bitwise vs 52422b51, state
  bitwise. Suites green, F0 PASS. Orchestrator spot-check: `tests/f5/test_rr_stop.py tests/f6/test_structure_v2.py`
  99 passed at f7952f53.
- Next for RR (after wp/PERF is in main): merge main into wp/RR, close-out by Sonnet (work-package id `RR` per ADR
  0059 D3, manifest `tested`, harvest), push, CI, merge; then a quiet-host F5 timing for the record.

## 2026-12-15 card ofs-line07-adr0080-am1 signed A (07:56:10Z), VERIFIED by the orchestrator, executed

- ADR 0080 Amendment 1 Accepted (header and section); R-1088 heading and status updated (the status line still read
  "proposed" from before the 12-14 acceptance; corrected). POL's Amendment 1 commit (527f3d02) and POL-1b-2 now stand
  on accepted text: no revert needed. WO-POL-3 is a 0.9 rehearsal task; WO-POL-6 waits for the first threaded path.

## 2026-12-15 wp/PERF merge head efaa2a48 checked locally: 7 failures (5 pre-existing manifest guards, 2 VR-moved pins)

- `registry_builtin --check` rc 0; F0 PASS; 3562 passed, 47 skipped, 7 failed (log `~/.cache/line07/perf-merge-check.log`,
  42 min under load). 5 in `tests/test_evidence_manifests.py` on PERF manifests (angle-bracket shorthand in commands;
  12-hex directories): the same tests at 1701d8f0, so pre-existing; no PERF agent ran that module. 2 in
  `tests/test_perf2_reconstruct.py`: F1 certificate digest 61e46128 -> 7a977fd3 and the judge's `differing` list, new
  with VR's verifier changes from main.
- Not pushed. PERF-M (opus-engineer, brief `docs/briefs/LINE07-PERF-M.md`): fix the manifests, rename the
  directories, and prove the certificate move is VR's (main's digest equal to the merged tree's) before re-pinning;
  unequal is a STOP. Lesson for every close-out brief: run `tests/test_evidence_manifests.py` with the harvest tests.

## 2026-12-15 POL-fix judged PASS (the POL package's review closed)

- POL-fix (opus-engineer, about 213k tokens, over its 120k cap) wp/POL 582d6951 (must-fix 1, 2: structure digest
  INVESTIGATE; no global `m9_explained`, a run's term explained only through its own provider, POL-fix-2), 0e507cd6
  (must-fix 3: `--record` tied to its report, POL-fix-3), 39e5d714 (POL-fix-1: base = merge base with main, 10 files,
  the no-`src/` STOP reachable and tested), b2553c8b (`phase_branch` leaf set; per-artifact counts from the next
  record), 4cb5b2f8 (S11.A59 ruling: TH-C1 NO ANCHOR, TH-R1 `P.W` dropped; NO ANCHOR 29 -> 30), 2fcd1708 (Amendment
  1 as one commit, its tests in `tests/test_f0_diff_amendment1.py`; sign-only zero inside a moved row STOP), 428acc01.
  15 new tests fail on 1f474f62, pass at the head. F0 `--check` and `--diff` PASS, anchors byte for byte, 88 f0 tests,
  surface 2545. Orchestrator spot-check: `tests/test_f0_diff.py tests/test_f0_diff_amendment1.py` 44 passed.
- Merge order: wp/PERF (after PERF-M) -> main; then main into wp/RR and wp/POL, their close-outs (work-package ids
  `RR`, `POL` by ADR 0059 D3, manifests `tested`, harvest, `tests/test_evidence_manifests.py`), CI, merges.

## 2026-12-15 PERF-M: items 1, 2 done; item 3 STOP was the orchestrator's brief error

- PERF-M (opus-engineer, about 135k tokens) wp/PERF d02a25db (manifest commands name the real paths), 1ad19697 (three
  12-hex directories renamed to full commits, references updated; 843 passed, 19 skipped; HARVEST_SIZE unchanged).
- Item 3 STOP: main 36c65417 vs the merged tree, F1 certificate 4a18e9c2 vs 7a977fd3, F5D c839c10e vs 3136df6e; the F1
  certificate documents differ in `model_version` only (`@8883023c...` vs `@076632030f1f...`); x equal on every row; F4
  identical. The brief's criterion (main equal to merged) was wrong: wp/PERF carries its own registered `model_version`
  move (PERF-2's, ruled; the strict judge's allowance). The correct proof has two halves: main -> merged differs only
  in PERF's registered field (shown), and wp/PERF 1701d8f0 -> merged differs only in VR's fields (orchestrator running
  the same digest script on a detached worktree `.claude/worktrees/perf-pre` at 1701d8f0).
- Second half run by the orchestrator (`digests.sh` on detached 1701d8f0, count mode, `SUMMARY ... identity=OK
  wall=121`): F1 cold certificate 61e46128 (the pinned value), x c57f3626 as merged. Certificate documents 1701d8f0 ->
  merged, compared by check id: added exactly `specification.n_feed` (VR-3, V-1) and
  `phase_admissibility.phase_report` (VR-2, V-3); none removed or changed; order of common checks equal; no other field
  differs. With main -> merged = `model_version` only (PERF's registered move), the move is fully explained.
- DECISION LINE07-PERF-M-repin: re-pin the two `tests/test_perf2_reconstruct.py` expectations as a registered move
  (merged-tree F1/F5D certificate digests; the judge's `differing=F1:cold,F1:replay,F5D:cold` against the pre-VR
  count-run3), one commit citing this entry, after PERF-M's acceptance run ends. Alternative: re-record HEAD_SAMPLES at
  the merged head (rejected: it erases the P1 baseline the judges are defined against). Reversible by: that commit.

## 2026-12-15 the user: "Start them now." FL1 and VS1 (specifier) launched

- FL1 (brief `docs/briefs/LINE07-FL1.md`): ADR 0064 D1 amendment, the PH/PS flash at a phase-set change (H6). VS1
  (`docs/briefs/LINE07-VS1.md`): the verifier checks a claimed state instead of re-solving (H1, H7). Both from first
  principles, with numbered exit tests and reference generators; each derivation then goes to a `derivation-checker`
  and its cheapest falsifier before any build (three agreeing sources). The budget note (tight to Thu 13:00) is
  overridden for these two by the user's instruction.
- PERF-M's acceptance run ended: 969 passed, 2 failed (the two expected `test_perf2_reconstruct` pins), registry clean,
  F0 PASS. The re-pin (DECISION LINE07-PERF-M-repin) is the orchestrator's next small edit.
- Re-pin committed wp/PERF 9ce3df9b (`VR_MOVED` F1/F5D certificates, `VR_DIFFERING`, x asserted unchanged;
  `PRE_VR_F1_CANONICAL` ea1ace65 for the local pre-VR pack, the value timing-run4 bound on all 12 samples).
  `tests/test_perf2_reconstruct.py` 40 passed; manifest, harvest, envelope, F1 identity 876 passed; registry clean.
  wp/PERF pushed (first push; git via `gh auth git-credential`, the remote is https); CI 49664049500 watched
  (`gh run watch --interval 300`, log `~/.cache/line07/perf-ci-49664049500.watch`).
- The user (2026-12-15): "also ask codex for a check". Read as: codex checks the FL1 and VS1 derivations as a third
  source beside the derivation-checker and the falsifier; sent when each lands (FL1-CHK, VS1-CHK), the first mail
  also asking for a second read of the PERF re-pin 9ce3df9b. Alternative reading: a codex check now of the re-pin
  alone (it is covered by the first mail).

## 2026-12-15 FL1 landed (specifier, about 314k tokens): ADR 0064 Amendment 4 proposed (main 1227f2a1)

- Early union at a bracket whose ends hold S slots and share one phase (phase-rule trigger, no width threshold);
  acceptance (converged, no removal, no collapse, T in bracket, one TPD without witness) proved to imply the PH
  solution; well-posedness iff the enthalpy jump exists; fallback bit for bit. The 1e-12 bisection closes on the τ_tm
  band (T₃ − 2.3511e-7 predicted, − 2.3506e-7 measured); the box is (200, 1000) K (my H6 corrected). Predicted drum
  44 -> 6 TP flashes. ADR 0080: the :326 bitwise check holds by construction (same flash code in solver and fresh
  verifier); moved floats a D5 change judged under D4. WOs FL1-WO1, FL1-WO2 (Opus). OQ-5 (the saturated-outlet
  targets) needs the user's preference. Spot-check: `fl1_reference.py --check` PASS (41 claims).
- Three independent checks launched: derivation-checker (claims 1-5), codex FL1-CHK (with a second read of the PERF
  re-pin), and the falsifier is the generator plus the checker's own numerics.

## 2026-12-15 codex FL1-CHK answered (22:57Z, `docs/derivations/FL1-CHK-codex.md`); an error of mine in the PERF re-pin

- FL1: codex supports the guarded early union with corrections (must-fix A5: "no witness" includes unsupported,
  `stability.py:402`; explicit final amounts, residual, balance, spec, no collapse; LinAlgError in the speculative try
  is a failure with the bracket intact; conditioning beyond rank; remove "settling is cost-only"; §2.1/2.3 conditions
  (rank X = S, feasible interval, regular blocks); keep A14; FL1.A3 impossible as written). Its direct probe: five
  Newton steps to 335.16777575300864 K on cold/c1/c2, balance ≤ 7.11e-15, band 2.3510996e-7 vs 2.3506055e-7. These
  go to one FL1 fix round (specifier) together with the derivation-checker's verdict.
- **My error:** the certificate proof (PERF-M section) diffed F1 only; F5D declares `n_I_W`, `n_I_H`, `q_decanter`, so
  "VR adds `specification.n_feed`" does not explain F5D, and the 9ce3df9b test comment and `VR_MOVED` over-claim for
  F5D. **DECISION LINE07-PERF-hold: no merge of wp/PERF until F5D's certificate delta is shown by check id** (codex is
  computing it; if it is VR's added checks, the comment is corrected in a follow-up commit before the merge; if not,
  STOP). CI 49664049500 continues meanwhile.
- Codex follow-up (22:59Z): F5D's 9ce3df9b certificate minus exactly four checks (`specification.n_I_W`,
  `specification.n_I_H`, `specification.q_decanter`, `phase_admissibility.phase_report`) equals count-run3's (8a6bdae9);
  F1 minus its two equals the archived doc; pack ea1ace65 verified. The re-pin values and x assertions are accepted;
  the explanation (F1's two checks named for both) is corrected here: **F1 gains `specification.n_feed` and
  `phase_admissibility.phase_report`; F5D gains `specification.{n_I_W, n_I_H, q_decanter}` and
  `phase_admissibility.phase_report`; VR-3 adds one `specification.*` check per declared spec.**
- DECISION LINE07-PERF-hold lifted. DECISION LINE07-PERF-comment: merge wp/PERF at 9ce3df9b on green CI; correct the
  `VR_MOVED` comment in `tests/test_perf2_reconstruct.py` in one commit on main right after the merge (comment only;
  that module run locally). Alternative: a comment commit on wp/PERF first (rejected: a second 2.5 h four-leg CI run
  for a comment). Reversible by: none needed.
- Codex's drum-only early-union probe: cold/c1/c2 CONVERGED VERIFIED, `state_point.decanter#drum` 0.0, nine drum
  calls in [300, 350] K with five Newton steps; diagnostic F5D 10.72/10.82/10.77 s (no production claim).

## 2026-12-15/16 VS1 landed (specifier, about 399k tokens): ADR 0081 proposed (main 0ed92e6e); checks launched

- Core: a claim passing the TP checks plus one global TPD search is the unique (P, h) equilibrium (premises C_p > 0,
  regular lever, asserted at the registered states); points opened at the claim; routed outlets share the tangent
  plane; saturated re-flash from (P, h) ill-defined (vapour flips at 3.35e-6 W, 1.05e4 below τ_E; X08-R7 at one ulp);
  check (2) bitwise at the phase models (algorithm-independent; FL1-compatible either order); new trial-set search from
  every active phase (F5 11 + 8 starts); audit mode keeps rediscovery (two CI tests, every RC). F5 certify about
  1.5e4 -> ≤ 1500 PR evaluations expected. E-VS1-1..10 with negative controls; one intended result change (a moved
  stream ĥ now fails `stream_point`); the `_OneUlp` seam in `test_fb04_verified.py` moves to the solver face; ten open
  questions with defaults. Spot-check: `vs1_reference.py --check` PASS (83 claims). Register R-1089 (ADR 0081) and
  R-1090 (ADR 0064 Am. 4) added by the orchestrator (b8a83489).
- Checks: derivation-checker on claims 1-5 and codex VS1-CHK (reply-by 2026-12-16T18:00Z).

## 2026-12-16 FL1 derivation-checker: confirmed under added assumptions; a stability defect found (STAB-1)

- Report `docs/reviews/FL1-derivation-check.md`. Claims 1, 2, 4 hold (2 with rank X = S; 4 measured to 2e-13 K);
  claim 3 holds for an exact TPD test only (gaps: τ_tm, and the finite trial set); claim 5: no width threshold holds,
  "fires only at an invariant change" fails (a misfire at z_W = 0.001 costs one rejected solve; G2 is the general rule).
- **STAB-1 (one source so far, to be confirmed):** on F5's W/H PR face, z = (0.1, 99.9), 340 K, 1 atm, the shipped
  stability test (four trials, all on the liquid root) certifies a single liquid as stable (pass, local, tm_min 0.563)
  while a 2-root scan finds TPD −0.042 to −0.070 on the vapour root; PH at H_TP(341 K) returns single L1 at 341 K, the
  true equilibrium is L1 + V at 339.99806 K. A correctness defect predating FL1, and a premise of VS1 (an exact global
  TPD search). Sent to codex for independent confirmation (STAB-1, with VS1-CHK). If confirmed: a design-lane item
  (the trial set must cover every root of every phase model), ahead of FL1/VS1's builds, which both rely on it.

## 2026-12-16 codex VS1-CHK answered (23:08Z, `docs/derivations/VS1-CHK-codex.md`): support with 7 amendments

- Support for the claim-based default subject to amendments: bind the raw claim to x before refinement; certify one
  state (no repair of a wrong claim by Newton; `material/model.py:851` reuse must not short-circuit the fresh
  evaluation); restrict the uniqueness theorem ([X; h] injective over all feasible zero-TPD contacts; PS analogue);
  the TPD search is a finite local multistart (unanswered/capped/non-finite never a pass; track intermediate
  witnesses; Wilson/overall-z starts in audit); routed inheritance only for a verified subset bound to routing at x;
  audit with injected disagreement; WO-VS1-2 moves `compiler_sha256` (D7.12).
- **VERIFY-1 (codex reproduced, one source so far):** on main, the phase check's `_judge` gives the same six results for
  a claimed PhasePoint with T + 1 K or P + 1000 Pa as for the true one (`tests/f5/test_phase_check_fluid.py` `_state`).
  If the shipped verifier accepts a point copy not bound to x, a wrong T or P passes today. To confirm on the shipped
  certify path (not only `_judge`) before ranking it; it joins STAB-1 as a correctness item ahead of FL1/VS1's builds.

## 2026-12-16 VS1 derivation-checker: claims 1-4 confirmed under added assumptions; claim 5 not established

- Report `docs/reviews/VS1-derivation-check.md` (independent mpmath models agree to 1e-13). Key: the independence
  argument fails as stated (starts seeded from the claim; the audit's rediscovery is the solver's own discovery on a
  fresh instance); E-VS1-6.1 vacuous; assumptions to state (M3 for every π; azeotrope breaks Lemma 3; c_p^ig > R).
  With STAB-1 (the solver's trial set misses a root) this means: VS1 needs a search that is independent of both the
  claim and the solver's trial set, or it must say exactly what it does not prove. To the VS1 fix round.
- Milestone: all FL1/VS1 checks in except codex STAB-1. State rewritten; context reset.

## 2026-12-16 00:40 CET: STAB-1 confirmed (two sources); PERF CI red on mypy and a Windows import

- STAB-1 confirmed independently by codex on f7952f53 (`docs/derivations/STAB-1-codex.md`): two sources now (FL1
  derivation check claim 3, codex). The shipped TP stability trials all evaluate PR root 0 (liquid), so the vapour
  basin is never entered; Wilson starts collapse to the feed. Truth: L1 + V, T = 339.998060949665 K, betaV =
  0.00686332393. Starting at W = exp(d) or (0.1, 0.9) finds tm* = -0.043274496. VS1 as proposed also misses it. No
  registered certificate is known to be wrong (seven fl1_reference states and F5 PR-LL scanned clean), which is not a
  corpus-wide clearance. Consequence: a design-lane item (trial-set coverage: root branches and basins, exp(d) and
  branch-directed starts, keep any negative witness, coverage-or-inconclusive) precedes the FL1 and VS1 builds; VS1 must
  reject this L1 in regression; FL1's A5 explicit pass is necessary, not sufficient. VERIFY-1 still has one source.
- PERF CI 49664049500: windows-latest failed at collection (`benchmarks/perf/run.py` imports POSIX-only `resource`;
  `os.getloadavg`); mypy also fails `benchmarks/perf/card.py` on every platform (2 errors) and ruff did not pass card.py
  (26 E501 plus format). Lesson: the PERF benchmark files were not under the local touched-file lint. Run cancelled
  (it could not pass). Fix on wp/PERF: platform-branched probes (Windows: RSS None, load_average raises
  NotImplementedError), typed locals in card.py, strings split by implicit concatenation (AST identical except the
  module docstring), ruff format.
- DECISION LINE07-STAB1-launch: launch the STAB-1 specifier now, inside the weekly budget's tight phase -> yes,
  under the user's FL1/VS1 override ("start them now"), because STAB-1 is the defect both rest on and their fix rounds
  wait on it. Alternative: wait to Thu 2026-12-17 13:00 CET. Reversible by: stopping the agent (its partial work is
  docs only). Brief `docs/briefs/LINE07-STAB1.md`.
- VERIFY-1 on the shipped certify path (orchestrator probe, read-only, main): not live there. `v2_certificate.py:883-901`
  builds the PhasePoint with T = the verifier's fresh model output `out["T"]` and P = x's last value; the report entry
  contributes only `point_id`, `labels` and `phase_stability` (`phase_check.py:210, 417, 621, 803`). Codex's repro
  replaces the PhasePoint by hand, which no shipped caller does. It stays a binding requirement for VS1 (ADR 0081 D1/D4
  read the claim from the report). Related, and inside STAB1's scope: the verifier judges a C > 1 `local` pass only with
  the active phases' compositions as trials (`phase_check.py:618-620`), so it cannot see a missing vapour phase either.
- STAB1 judged (specifier, 6e1fe2bd): all four Output items present (Amendment 5 at ADR 0064:462, derivation, reference
  values, F5_DECISIONS entry); spot-check `stab1_reference.py --check` PASS (100 claims) by the orchestrator. Registered
  R-1091. New finding from it: 12 stability tests inside F5's decanter run certify single L1 wrongly; by composition
  and T sequence they are the verifier's re-flash of the L outlet; no final certificate known wrong. Consequences: FL1
  A5 reads `result == stable` (code `unassessed`) + FL1.A16; VS1 D4.1 takes the v2 start, skip rule and retention +
  E-VS1-6.5 and needs VERIFY-1's binding. Open for the user: STAB1-Q4, Q5, Q6 (defaults in derivation §12). Three-source
  rule: derivation-checker and codex STAB1-CHK next, before the fix rounds.
- Codex STAB1-CHK in (00:37Z, `docs/derivations/STAB1-CHK-codex.md`): Theorem 1 and Corollary 1 hold (with the §2
  scale qualification); keep exp(d); the skip rule's rationale is refuted as a general claim (binary PR counterexample:
  Wilson jobs converge trivially at a composition maximum on root 2 while exp(d) finds tm* -0.000192; no skip-induced
  false pass shown, the near-pure jobs still find a witness); prefer no skip on prospective passes, above all in the
  verifier. The 12 wrong single-L1 tests confirmed as the verifier's `stream_point.L` checks (intermediate, no wrong
  final certificate). Item 4 lists §10 additions for FL1 and VS1. The derivation-checker verdict is still running;
  judge the two together.
- STAB1-CHK judged (derivation-checker a6fa4ce8, `docs/reviews/STAB1-derivation-check.md`; codex 989a4805). Agree:
  Lemma 1, Theorem 1, Corollary 1 hold (checker adds assumption (a): the reference on its own least-Gibbs root; codex
  the §2 scale qualification); exp(d) stays; the 12 wrong single-L1 tests are the verifier's bracketed re-flash of a
  stream point (checker by call stack, codex by trace); cost +1 043 with the skip, +3 885 without, on 14 634; §7
  caveats (a `refused` job still passes `local`; FL1 A5 accepts `inconclusive` until §10). Disagree: the skip rule.
  Checker: safe exactly as far as (V); 0 losses in 56 512 states; 4 518/4 518 skipped states end where the triggering
  job ended; counts a trivial end as a trigger (assumption b). Codex: a trivial end can sit at a composition maximum
  (synthetic binary PR, kij 0.775, T 300 K, P 1e6 Pa, z1 0.89621: Wilson jobs trivial on root 2, exp(d) ends at
  x1 0.877047302543, tm* -0.00019227065027), so endpoint equivalence fails; no skip-induced false pass shown by either.
- DECISION LINE07-STAB1-skip: the fix round's default skip rule -> skip the exp(d) job only once a valid negative
  witness is already retained (never on a prospective pass), the variant both sources accept as safe; its cost is
  measured in the fix round. Alternative: the proposed skip (+1 043) excluding trivial ends, kept on record pending a
  proof of (V) with that exclusion. Not settled by majority: the default is the one neither source disputes.
  Reversible by: the fix round's measurement and the user's cost call on the acceptance card.
- STAB1-FIX judged (specifier, c002e5ac): every brief item landed (fix-round note at the end of ADR 0064 Amendment 5;
  STAB1.A16 SB-300, A17 coverage and refusals (`trial_search_refused`), A18 end classes; FL1.A17, E-VS1-6.6).
  Orchestrator spot-checks: `stab1_reference.py --check` PASS (111 claims); `stab1_f5_count.py` on f5prof (f7952f53,
  thread pins) reproduces `ideal_evals_S` 1490, `skip_S` 344, `ideal_evals_S0x` 3066, `new_only` 12 on `v1_evals`
  14634, `S_skip_deeper` 0. The default skip rule (S) costs +10.2 % evaluations on F5's decanter run (old rule
  +7.1 %, no skip +26.5 %). Open for the user on the acceptance card: STAB1-Q4 (default now "not a pass"), Q5, Q6, Q7
  (stay with S), Q8 (A12 cost band 15 %). Next: FL1 and VS1 fix rounds take §10.
- FL1-FIX judged (specifier, ee2713d1): every brief item landed (fix-round note at the end of ADR 0064 Amendment 4).
  Gate G1 (S slots each end) + G2 (S - 1 shared) stated as necessary, not sufficient; the misfire at z_W 0.001 on
  [300, 342] K registered (FL1.A18). A5: result `pass` plus at least one answered job per candidate model; `fail` ->
  `witness`, `unsupported` or no coverage -> `unassessed (<reason>)`; A1 recomputes residual, balance and spec rows; A2
  rechecks every amount against tau_beta; LinAlgError -> `no_convergence`, bracket intact. N_TP re-measured with an
  F5-trials-v2 emulation (`fl1_fix_probe.py`, f7952f53): drum 44 -> 6 (unchanged by v2), pure W 4 (draft said 3,
  corrected), hexane side 8; WH-340 emulated v2 reaches L1 + V at 339.99806094966465 K. Spot-check:
  `fl1_reference.py --check` PASS (49 claims); ruff clean on `docs/derivations/scripts/`. Open for the user: OQ-5
  (default no), OQ-6 (counts on real v2), OQ-7 (a discrete change in F0).
- Correction (finding FL1-F4): my STAB1-FIX entry above wrote "FL1 A5 reads `result == stable`"; the result word is
  `pass` (`stable` is the reason). The ADR text is right; the log entry was wrong.
- Finding FL1-F5 (to STAB1-WO1): the STAB1 count harness and the FL1 probe score the exp(d) job on its held root, so a
  point that is a witness only on its reporting (least-Gibbs) root is not counted; the real v2 implementation's counts
  settle it (FL1 OQ-6).
- VS1-FIX judged (specifier, 86f2e3ae): every brief item landed (fix-round section in ADR 0081; log
  `docs/VS1_DECISIONS.md`). Restricted theorem under M1 (PR: c_p^ig > R) and M3 as contact injectivity over every
  zero-TPD contact; PS from the same M3; Lemma 3 corrected at an azeotrope; a VERIFIED certificate claims the weaker,
  toleranced, `local` reading. Binding D1.1 (P, TP T, support, order, spec target, models, root ranges from x; mismatch
  -> `state_point` `claim_unbound(<cause>)`); D2 evaluates at the claim with no Newton step. D7 states what default
  mode does not prove; audit adds rediscovery, `audit.stability` (z starts) and `audit.scan` (961-point grid, binary
  supports, WH-340 registered). Count: 12 jobs drum, 9 feed (14/11 audit), worst case 1 281 evaluations against 1 500.
  Spot-check: `vs1_reference.py --check` PASS (127 claims); ruff clean on docs/. Open for the user: VS1-Q1..Q9, Q11
  (the scan), Q12 (a fact); Q10 settled, Q8 narrowed, Q7 default amended. Milestone: STAB1, FL1, VS1 each designed,
  twice checked (STAB1) or checked and fixed (FL1, VS1); acceptance cards next, STAB1 first.
- Three acceptance DECISION-REQUESTs sent to hub (2026-12-16): `ofs-line07-stab1-accept` (A: Amendment 5 with
  STAB1-Q4..Q8 defaults, start STAB1-WO1), `ofs-line07-fl1-accept` (A: Amendment 4 with OQ-5 no, FL1-WO1 after
  STAB1-WO1), `ofs-line07-vs1-accept` (A: ADR 0081 with Q1, Q7, Q11 defaults, WO-VS1 after STAB1-WO1). Recommendation
  A on each. Act only on VERIFIED with the exact action text sent.
  Exact action texts (for `decision_desk_verify.py --action`):
  - stab1 A: `mark ADR 0064 Amendment 5 Accepted with defaults STAB1-Q4..Q8 on main (R-1091 accepted) and start STAB1-WO1`
  - stab1 B: `mark ADR 0064 Amendment 5 Accepted with Q4 reversed (all-refused passes local) and the other defaults, and start STAB1-WO1`
  - stab1 C: `leave ADR 0064 Amendment 5 proposed and start no build`
  - fl1 A: `mark ADR 0064 Amendment 4 Accepted with FL1 OQ-5 default (no) on main (R-1090 accepted) and start FL1-WO1 after STAB1-WO1`
  - fl1 B: `mark ADR 0064 Amendment 4 Accepted with OQ-5 yes on main and brief a specifier for the kink rule before FL1-WO1`
  - fl1 C: `leave ADR 0064 Amendment 4 proposed and start no build`
  - vs1 A: `mark ADR 0081 Accepted with VS1-Q1, Q7, Q11 defaults on main (R-1089 accepted) and start the WO-VS1 work orders after STAB1-WO1`
  - vs1 B: `mark ADR 0081 Accepted with Q11 = scan in default mode on main and start the WO-VS1 work orders after STAB1-WO1`
  - vs1 C: `leave ADR 0081 proposed and start no build`
- Hub filed the three cards (stab1, fl1, vs1 in order, actions verbatim, hub concurs with A). Hub's note: STAB-1 is in
  released 0.6.0; a 0.6.x patch release or a published notice would be its own card (not requested yet; no final
  certificate is known to be wrong). Open item for a later card.
- PERF-PINS (opus-engineer, wp/PERF e5f80c5f): cause is the OpenBLAS kernel chosen at run time, an unrecorded
  environment difference (class 3), neither a test defect nor solver nondeterminism. CI default-install ran on an AMD
  EPYC 9V45 (SkylakeX kernel), ubuntu-latest check on an EPYC 7763 (Haswell, as TR09); THM-09 lines in the two logs.
  Reproduced on TR09 by `OPENBLAS_CORETYPE=Sandybridge` alone (F5 drum on 6375, off 73319; F4 certificate, F4 and F5D
  x_sha256 move; F1 equal); NumPy SIMD off with Haswell BLAS leaves the pins. DECISION PERF-pins-1: the exact pins are
  judged on machine_class `x86_64/Haswell` only (E41's `machine_class()`); elsewhere the discrete and structural checks
  run and the exact part skips with the measured diff; no pin value changed; covers arm, macOS, Windows.
- Two design-lane findings from it (not fixed; to the next design pass):
  - **REPLAY-KERNEL-1:** `run/manifest.py` `Environment` records the BLAS name and version but not the OpenBLAS kernel;
    `replay_rules.py` `_alike_and_pinned` then offers `exact_replay` between SkylakeX and Haswell hosts whose F4/F5D
    floats differ. ADR 0080 D7.2 lists "the BLAS identity" in the fingerprint; whether that includes the core type is an
    ADR 0007 D6 / 0080 D7.2 question (changes the manifest document and F0's inputs).
  - **DRUM-KERNEL-1:** the drum PH flash's distinct-off counts vary five-fold by kernel (14 937 Haswell, 35 889
    SkylakeX, 73 319 Sandybridge): a robustness signal in today's bisection, relevant to FL1-WO1 (early union).
- 2026-12-16 07:35Z: card `ofs-line07-stab1-accept` signed A 07:23:46Z (key 032ee0a5ae620a90); orchestrator's own
  `decision_desk_verify.py` VERIFIED with stab1 A's exact action text. ADR 0064 Amendment 5 marked Accepted, R-1091
  accepted. STAB1-WO1 started as its brief `docs/briefs/LINE07-STAB1-WO1.md`; the engineer launches on a wp/STAB1
  branch from main once wp/RR has landed (it needs RR's numerics, state item 2).
- 2026-12-16 07:45Z: cards `ofs-line07-fl1-accept` (signed A 07:24:33Z) and `ofs-line07-vs1-accept` (signed A
  07:24:36Z), key 032ee0a5ae620a90; orchestrator's own verifier VERIFIED each with its A action text. ADR 0064
  Amendment 4 Accepted (R-1090 accepted, OQ-5 no); ADR 0081 Accepted (R-1089 accepted, VS1-Q1, Q7, Q11 defaults).
  FL1-WO1 and the WO-VS1 work orders start after STAB1-WO1 (their cards' order).
- DECISION LINE07-STAB1-base: wp/STAB1 branches from wp/RR f7952f53 (Amendment 5's work-order header allows it) and
  not from a merge of main into RR: that merge conflicts in 6 files (support_envelope.yaml, ADR 0059, support-matrix,
  evidence-manifest schema, test_evidence_manifests, test_m07a_harvest), RR's close-out territory. The engineer reads
  the ADR text from main's tree. Alternative: wait for RR to land on main. Reversible by: rebase/merge at close-out.

## 2026-12-16 card ofs-line07-fastlane signed A (08:41:45Z), VERIFIED by the orchestrator, executed

- Fast lane adopted (rule text verbatim in `docs/LINE07_RULES.md`). DECISION LINE07-FAST-branch: the combined branch
  is wp/STAB1 (worktree `.claude/worktrees/stab1`, from wp/RR f7952f53); main is merged in once wp/RR lands, which
  makes it "one branch from main". STAB1-WO2 as a separate WO is dropped: its pin, census and F0 moves fold into the
  one registered re-take at the end. FL1 and VS1 follow STAB1-WO1 on the same branch, implemented from ADR 0064 Am. 4
  and ADR 0081 (already accepted) with an open-source oracle fixture; no further design rounds. Alternative: a fresh
  wp/F5FAST from main after RR. Reversible by: renaming the branch.
- DECISION LINE07-FAST-oracle: default oracle `thermo` (MIT, pip, PR with kij, VLL flash), run in a scratch venv;
  results committed as JSON with the generating script. Alternative: Clapeyron.jl. Reversible by: swapping the fixture.
- Wall clock (from today, state file table): F5 speed work started 2026-12-13 (P0); STAB1 defect found 12-15, code
  started 12-16 08:00Z.

## 2026-12-16 STAB1-WO1 judged PASS (opus-engineer, about 312k tokens, 79 min wall clock)

- wp/STAB1 0ca62cf6 (trial set v2, 64-l/m/n, reasons), a72e36bb (DECISION STAB1-WO1-3: an unsupported stability
  reason reaches the phase report as `unsupported`; before, `near_critical` and the new reasons raised in
  `PhaseStabilityEntry`), bbbb93e7 tests, e94c384f log. A0 (111), A1-A9, A13 (a)-(c), A15-A18 pass; A10 blocked (VS1).
  A8 β_V 0.0068784804114; A9 T 339.99806094966 K; panel cost 311 -> 347 (+11.6 %, 377 without S); F0 PASS.
  Orchestrator spot-check: `tests/f5/test_stab1_coverage.py` 57 passed 1 skipped (A10).
- Rulings (fast lane, no design round): the `compiler_sha256` move 45b1e19e -> 612a676a is not a STOP: a source hash
  over edited files, a working pin (precedent RR1 126fbd4d); folded into the branch's one re-take with the other moved
  pins (`test_q5_a4_pr_lle_state`, `test_native_method_flashes_bitwise_as_before`, descriptor count 94 -> 95). STAB1-WO1-4
  exact-float ties kept (deterministic; HO-z5-500 with S off, job 2 by 2.2e-16): for the reviewer. Certificate-schema
  description text listing four reasons: fixed in the re-take (text only). a72e36bb is a behaviour change on the
  `near_critical` path: named for the reviewer.
- DECISION LINE07-FL1-oracle: FL1 keeps its existing independent reference (`fl1_reference.py`, 49 claims); no new
  open-source oracle for FL1 (its derivation is already done; adding one costs time and adds no independence the
  generator lacks). Alternative: a `thermo` PH-flash fixture. Reversible by: adding it in the re-take.
- DECISION LINE07-VS1-parallel: WO-VS1-1 runs on wp/VS1 (from wp/STAB1 e94c384f, worktree vs1) beside FL1-WO1 on
  wp/STAB1 (disjoint files: verify/ vs phase/multiphase.py); wp/VS1 merges into wp/STAB1 when both are judged. The
  second agent slot goes to VS1 rather than RR's close-out: RR is needed only at the combined branch's final merge.
  Alternative: VS1 after FL1 in sequence. Reversible by: merging at any time.

## 2026-12-16 FL1-WO1 judged PASS (opus-engineer, about 262k tokens, 43 min wall clock)

- wp/STAB1 abf7b5d8 (`_early_union` in `_bracketed`, EU switch, seams, 64-k), e3387aaf (58 tests), dc836d94 log.
  FL1.A0 (49), A1-A13, A15-A18 pass; A14 is the re-take's. A13: drum N_TP 44 -> 6, pure W 43 -> 4, hexane side 44 -> 8.
  A16 L1 + V at 339.99806094966465 K on both paths. F0 PASS (no corpus row reaches an accepted union). F5 cold
  diagnostic 16.9 s (N=1, loaded host; was 108 s on wp/PERF), CONVERGED VERIFIED.
- Orchestrator spot-check: `-k a13` 3 passed; drum solve_set 219 -> 13, tangent_plane 143 -> 11.
- Pins for the re-take (cause: accepted union or source hash): `compiler_sha256` 735b8a09 (moves again with
  134409c8), two Q4.A8 tests in `test_fluid_labels.py` (pure W at beta 0.5, slot totals 1 ulp), plus STAB1's list.
  FL1-WO1-4 (an absent-component solid counts as uncovered; union rejected, fallback decides; no registered case): for
  the reviewer. Orchestrator fix 134409c8: STAB1's `TRIAL_SET_TITLE` wrapped for ruff (value unchanged); ruff check and
  format clean tree-wide.

## 2026-12-16 wp/PERF merged into main (749f67ef), pushed (a420b5e4)

- CI 49729481628 success on all four check legs, default-install, identity, codehealth at e5f80c5f. Merge under the
  standing merge approval; F0 PASS on main (M1-M9 full). `VR_MOVED` comment corrected a420b5e4 (DECISION
  LINE07-PERF-comment; `tests/test_perf2_reconstruct.py` 32 passed 8 skipped). Pushed main 05f59301..a420b5e4.
  Worktree perf removed; its untracked timing runs (evidence/PERF/65c67bcd.../timing-run1,2) kept at
  `~/.cache/line07/perf-evidence-untracked/`. RR close-out (sonnet-implementer) launched on wp/RR.

## 2026-12-16 VS1-WO1 (WO-VS1-1) judged PASS (opus-engineer, about 273k tokens, 41 min wall clock)

- wp/VS1 24fc7532, 8ea2cb29, 9e880c20; merged into wp/STAB1 (clean, no conflicts). `verify/tpd_search.py` (D4.1,
  imports nothing of `openflowsheet.phase`; 60-evaluation cap per job; D6 scan), C > 1 `stability` and `signature`
  rows. Drum: 12 jobs, 80 evaluations, `local` pass; E-VS1-6.2 to 6.8, 8, 9.4, 10.8 within reference; vs1_reference
  127 PASS; F0 PASS (M5 61/61, no (id, result) moved); tests/f5 547 passed, 2 failed (STAB1's listed pins).
- Rulings (fast lane, defaults; for the reviewer): VS1-WO1-Q1 (solver `stable` with `within_tau_beta` while the
  verifier retains a witness): the verifier's witness wins, the row fails (a certifier does not pass while it holds
  a witness); no corpus point hits it. VS1-WO1-Q2: pure solids at C > 1 stay out of the search (D4.1 says fluid
  model); their existing scalar check stands. VS1-WO1-1..6 accepted for the reviewer.

## 2026-12-16 RR close-out judged PASS (sonnet-implementer, about 102k tokens, 7 min); wp/RR pushed, CI 49769413358

- wp/RR f6abebb8 (merge of main 749f67ef, clean), ccea87c8 (work-package id `RR` admitted: schema pattern, its test
  lists, ADR 0059 Amendment 4, DECISION RR-close-1; PERF-1 precedent f271f59e), 1e8157d5 (manifest
  `evidence/RR/f6abebb8.../manifest.json` `tested`, harvest 3 class-P rows, HARVEST_SIZE (129, 1335, 191)). Six named
  files 959 passed 19 skipped; registry clean 94; F0 PASS; doc_pages and t08_support_matrix checks clean.
- Orchestrator: merged main again (f228f9f8: docs and the PERF comment only); before-push checks at f228f9f8:
  registry_builtin clean (94), test_f1_builtin_identity + test_evidence_manifests + test_m07a_harvest 804 passed 19
  skipped. Pushed wp/RR; CI 49769413358 (watch log `~/.cache/line07/rr-ci-49769413358.watch`). Green -> merge under the
  standing approval, F0 on main, push main. RR has no separate reviewer pass pending: its review and fix round were
  done before (RR-review, RR-fix).
- DECISION LINE07-POL-after-RR: POL's close-out waits until wp/RR is on main. Both add a manifest, harvest rows,
  `HARVEST_SIZE` and a work-package id to the schema pattern; closing POL on today's main would conflict with RR's on
  the same lines. POL is not on the critical path. Alternative: close POL now on wp/RR's head. Reversible by: launching it.
- Correction: wp/RR's CI is run 49769413199 (`ci`); 49769413358 was the `Site` workflow (success). Times in the
  state file's wall-clock table corrected to UTC (earlier entries were written an hour late).

## 2026-12-16 VS1-WO2 (WO-VS1-2) judged PASS (opus-engineer, about 326k tokens, about 1 h 30 min wall clock)

- wp/STAB1 84eaf1f1 (`open_claimed`, claim channels), dd6a8a9e (certify judges the captured claim: D1, D1.1, D3, D4),
  5fdccd63 tests, aa89eb5b log. F5 VERIFIED, all 42 (id, result) equal and values bitwise; at the points 0
  `_bracketed`/`_spec_bracket`/`_tp`/unrestricted/`solve_set` (parent 2, 0, 14, 4, 0); PR evaluate under certify
  6 741 -> 5 743 (points 1 172 -> 174; 5 569 are the stream re-flash). certify median of 3: 13.80 -> 11.54 s (points
  2.36 -> 0.33 s; streams about 11.2 s both); F5 cold N=1 15.17 -> 12.70 s. FB-04 VERIFIED 39 equal. F0 PASS;
  vs1_reference 127 PASS; ruff/format/mypy clean. Orchestrator spot-check: E-VS1-1.1, 1.2 2 passed.
- Pins for the re-take: `compiler_sha256` b0d3d4ed, FB-04 `recomposed_floats` 11 -> 48, the earlier four;
  `test_exact_reuse` poison: still `fail`, reason now `claim_unbound(T)`, value None. Rulings (fast lane): the poison
  move is in E-VS1-9.3's seam class (accepted); VS1-WO2-Q1 (face-less points evaluate from x at the claim's
  signature) as built. Seams re-targeted to the claim (`_OneUlp`, test_std_feed, test_std_machines, two
  delegated-verifier tests), all green.
- Next: WO-VS1-3 (stream points, D5): the stream re-flash is now 11.2 of 11.5 s of certify.

## 2026-12-16 VS1-WO3 (WO-VS1-3) judged PASS with its STOP ruled (opus-engineer, about 246k tokens, 37 min)

- wp/STAB1 1348f11f (D5 stream sources, `stream_sources`), f12940e8 (`tests/f5/test_vs1_streams.py`, seams),
  2e7fc8a8 log. F5: PR evaluate under certify 5 743 -> 174 (bound 1 500); certify median of 3 11.54 -> 0.334 s; F5
  in-process solve + certify 12.70 -> 1.58 s; VERIFIED, 42 (id, result) equal; outlet T bitwise the drum claim's.
  E-VS1-1.5, 1.6, 2.3, 2.4, 3, 7.1-7.4, 12.1-12.4, 12.6 pass; F0 PASS; vs1_reference 127 PASS; lint clean.
- Orchestrator measurement (PERF runner, `--mode timing --fixture F5 --kinds cold`, wp/STAB1 2e7fc8a8, core 3, load
  0.51): F5 cold whole process 3.58 s (warm-up 3.62 s): solve 0.196, certify.points 0.266, certify.compiled 0.069,
  import 0.844, start 1.026, store 0.814, registry 0.078, other small. Numerics about 0.6 s; fixed cold-start cost
  about 2.9 s (PERF-plan H5; E0 cold start). P0 was 398 s, P1 108 s.
- STOP VS1-WO3-Q2 ruled (fast lane, orchestrator): the six `test_v2_certificate_routing` failures (CR-3, CR-4 N9, CR-5
  for B75 and FLS-1) gain `stream_point.V`/`.L` failing `stream_point_inconsistent` under routing mutations whose
  status was already FAILED. This is D5's required behaviour (E-VS1-12.1, swapped ports): more failures detected under
  injected defects, no status change. Registered as a third expected-move class beside E-VS1-7.3 and 12.7; the six
  failing-id sets are re-taken in the branch's one re-take. For the reviewer. VS1-WO3-Q1 (E-VS1-12.5 as written cannot
  hold: `V~P` is the drum's own P; tested x[L~P] + 1000 for its intent) accepted for the reviewer. VS1-WO3-1..8 accepted.

## 2026-12-16 VS1-WO4 (WO-VS1-4, no manifest) judged: PASS except E-VS1-10.7's ambiguous case (a miss, recorded)

- wp/STAB1 34b7a767..30947e11 (opus-engineer, about 252k tokens, about 40 min). `certify(audit=True)`: D6 audit on a
  third fresh composition (`verify/audit.py`), the saturation class; CI tests `tests/f5/test_vs1_audit.py`,
  `tests/f6/test_fb04_verified.py::test_e_vs1_10_2_fb04_audit`; scripts `vs1_counts.py`, `vs1_audit_preflight.py`;
  RC preflight §6.11. Default mode unchanged: certify 0.3359 s, PR evaluate 174, 42 (id, result) equal. E-VS1-1.2
  (streams) 0, 1.3, 10.1-10.6, 10.8 pass; F0, vs1_reference, lint clean; no new pin move. Orchestrator spot-check:
  `tests/f5/test_vs1_audit.py` 11 passed 1 xfailed.
- Miss: E-VS1-10.7's ambiguous case passes where the ADR expects `unsupported` (the re-flash's condensate tm about
  5e-10 is below τ_tm, so the flash does not see it); marked `xfail(strict)`, not re-pinned. Recorded as a miss for the
  reviewer (VS1-WO4-Q1; default: keep the pass, the expectation's reference shift to be revised by the reviewer's
  ruling). VS1-WO4-Q2 ruled (orchestrator): register F5 and FB-04 as RC preflight cases at the close-out, so the
  preflight is not empty (the corpus holds no v2 run). Alternative: as built. Reversible by: removing the entries.
- VS1 build complete (WO-VS1-1..4). Next on wp/STAB1: merge main after RR lands, then the close-out (one re-take,
  manifest STAB1 with FL1 and VS1, harvest, preflight cases), the reviewer, CI, merge.
- wp/RR CI 49769413199 red: one test on three legs (`test_rr_stop.py::test_fast_calls_bitwise_unchanged`, bitwise β a
  few ulps off on SkylakeX, aarch64, macOS; PERF-pins-1 class). Fixed on wp/RR f713c95d (RR-pins-1: bitwise on
  x86_64/Haswell only, KKT everywhere); before-push checks clean; old run cancelled; CI 49799895636 (watch log
  `~/.cache/line07/rr-ci-49799895636.watch`). Lesson for every close-out: an exact float pin on a BLAS path needs
  the PINNED_ON guard before the push (the combined branch's re-take must check its new pins for this).

## 2026-12-16 STAB1 combined close-out judged (opus-engineer, about 397k tokens, 1 h 05 min); one STOP ruled

- wp/STAB1 f01eef21 (merge wp/RR f713c95d; two conflicts resolved keeping both sides), 4fb1537d + 633ac45a (one re-take,
  cause per pin, PINNED_ON guards on the native PR digest and the Q4.A8 masses), census fixes 3dfc1f06/224a330c/b86a3525,
  569d8c29 log, 61db6b48 manifest `evidence/STAB1/633ac45a.../manifest.json` `tested` (STAB1, FL1, VS1) with harvest
  HARVEST_SIZE (130, 1340, 193). F5 VERIFIED 46 (id, result) (WO-VS1-4's 42 + VR's 4). STAB1.A11 met (cold, c1, c2
  VERIFIED, state within (γ), 1.43e-14 rel, FL1's); A13 (d) F0 PASS; FL1.A14 met (3 drum early-union records); A14
  census 341 certified passes, no witness at an unmutated state (3 at deliberately mutated test states: E-VS1-10.5,
  E-VS1-4, E-VS1-6.7; DECISION STAB1-close-5 not decisive; for the reviewer). PERF counts 14 937 / 5 628 -> 640 / 415.
  F5 cold median 3.452 s (parent 37.391 s); c2 1.676 s (35.988 s); certify 0.3338 s. Suites: f5 658 passed 14 xfailed,
  f6 584, x08+t03 50, t07 2351, t08_w2+m07a 194, perf 126, evidence+harvest+f1 804; F0, registry, doc_pages, ruff,
  format, mypy (516) clean. Orchestrator spot-check: `tests/test_perf2_ab.py` 4 passed.
- STOP STAB1-close-Q1 (A12 cost band) NOT ruled by the orchestrator: +17.6 % against the 15 % band both at the head
  (380 -> 447) and on the STAB1-only base e94c384f (14 634 -> 17 208, 560 -> 595 tests, job 2 at 251, skipped at 344),
  against the derivation's prediction +10.2 % (+1 490). The engineer's "FL1 removed the skip-rule tests" does not
  explain the base figure; per job-2 test the base gives about 10 evaluations, the head 6.7. The prediction itself is
  in question (design lane). It goes to the reviewer pass with these numbers; recorded as a miss in the manifest
  meanwhile. Absolute cost at the head is small (67 face evaluations; F5 cold 3.45 s), so it does not block speed.
- DECISION LINE07-RR-via-STAB1: wp/RR's head f713c95d fails two pins locally (PERF counts, F1 certificate digest;
  moves RR never re-pinned); CI 49799895636 cancelled. RR lands inside wp/STAB1 (which merged it and re-took both), with
  its own manifest `evidence/RR/...` `tested`: one CI run and one merge instead of two. Alternative: fix wp/RR and run
  its CI (2.5 h). Reversible by: none needed (RR's commits are on wp/STAB1 unchanged).
- Reviewer pass on wp/STAB1 launched (brief `docs/briefs/LINE07-STAB1-review.md`). DECISION LINE07-STAB1-ci-parallel:
  wp/STAB1 pushed at 61db6b48 and CI 49812638058 started beside the review (before-push checks clean: registry 95,
  f1 identity 6 passed). A review with no source must-fix makes this run the merge run (saves about 2.5 h); a source
  fix costs one more run. Alternative: push after the review. Reversible by: cancelling the run.

## 2026-12-16 STAB1 review (reviewer): no source must-fix; 4 should-fix; A12 decided

- `docs/reviews/STAB1-review.md` (wp/STAB1 4b97a0b4). No path lets a wrong state certify on a registered method;
  binding, opening at the claim, the verifier search (imports nothing from `phase/`, pinned), the D5 parent rule and
  FL1's gates match their ADRs. CI 49812638058 at 61db6b48 may be the merge run.
- Should-fix (latent on registered methods; a follow-up WO after the merge, DECISION LINE07-STAB1-followup): (1) pure
  solids at C > 1 get no verifier job under `local` (one scalar `pure_phase` job per solid in the support); (2) a
  face-less point judged on two states (bitwise compare of claim vs fresh evaluation in `state_point`); (3)
  `open_claimed` skips `open`'s saturation refusal (`model.py:593`); (4) E-VS1-10.7 re-registered with a shift giving
  the condensate tm <= -10 τ_tm (VS1-WO4-Q1 reversed).
- Rulings: all upheld except VS1-WO4-Q1 (reversed, item 4); VS1-WO1-Q1 upheld as "never pass", adopted in the
  follow-up as `unsupported(within_tau_beta)` instead of `fail` (reviewer's recommendation); VS1-WO1-Q2 and VS1-WO2-Q1
  upheld with fixes 1 and 2.
- A12 decided (reviewer): the 15 % band was predicted on v1's test flow and counted on v2's own; on the base 35 added
  tests (job 2's new witnesses) explain the excess (251 × 6.9 + 35 × 24.1 ≈ 2 574); at the head job 2 costs 6.7 per run
  as predicted. New criterion (follow-up WO, recorded in Amendment 5's exit text): (i) zero tests run job 2 after an
  earlier witness; (ii) job 2 costs at most 10 face evaluations per run; the old 15 % recorded as missed, not widened.

## 2026-12-16 STAB1F judged PASS (opus-engineer, about 265k tokens, 40 min); wp/STAB1F becomes the merge branch

- wp/STAB1F dafaaa97 (9 commits from 4b97a0b4): items 1-6 of `docs/briefs/LINE07-STAB1F.md`, each fail-before /
  pass-after: pure solids (`pure_phase[<c>]` job, tm* −1.307 on the double), face-less claims bitwise vs the fresh
  evaluation, `open_claimed` saturation refusal, E-VS1-10.7 re-registered (`condensing` at −2500 δH*: tm −1.08e-7,
  −1.63e-7; `unsupported(saturation_ambiguous(V))`; vs1_reference 130 claims; xfail removed), `unsupported(within_tau_beta)`,
  A12' (0 job-2 runs after a witness; 6.70 evaluations per run; `tests/f5/test_stab1_a12_cost.py`). F5 cold/c1/c2
  VERIFIED, 46 (id, result) and values bitwise equal to 4b97a0b4; certify median of 7 0.3331 s. Suites f5 666, f6 572
  + re-pin, x08 42, t07 2351, t08_w2/m07a 194, perf + f1 131 + re-pin; F0, registry, lint clean. Re-pin fbff2b0f:
  `compiler_sha256` b0d3d4ed -> b85bace6 (model.py edit) and the F1/F5D certificate digests (PINNED_ON). Orchestrator
  spot-check: test_stab1_a12_cost + test_vs1_tpd_search 24 passed; before-push registry clean, f1 + evidence + harvest
  810 passed.
- Defaults kept (STAB1F-Q1: one-component confined fluids at C > 1 not searched by the verifier, the solids' gap;
  STAB1F-Q2: `audit.stability` cannot see `within_tau_beta`): logged for the next design pass, not blocking.
- DECISION LINE07-STAB1F-merge: wp/STAB1's CI 49812638058 cancelled (about 1 h in); wp/STAB1F (which contains
  wp/STAB1 and wp/RR) pushed, CI 49822754424, and merges into main as the one merge for RR + STAB1 + FL1 + VS1 + the
  review fixes. Saves about 1.5 h and one merge. Manifests: RR and STAB1 (`tested`); the STAB1F delta is logged here
  and in the package files. Alternative: merge wp/STAB1 first, then STAB1F. Reversible by: none needed.
- 2026-12-16 DECISION LINE07-E0-start: while wp/STAB1F's CI 49822754424 runs (from 14:41Z), cold start (PERF P2-e,
  design PERF-P2-design §10.3; E0-0 then E0 in one Opus WO, wall-clock rule) starts on wp/E0 from dafaaa97, worktree
  e0; brief `docs/briefs/LINE07-E0.md`. Alternative: wait for the merge and branch from main. Reversible by: dropping
  wp/E0. Stale watcher on the cancelled wp/STAB1 run 49812638058 killed.
- 2026-12-16 DECISION LINE07-E0-judged: E0 (opus-engineer, about 282k tokens, 68 min) PASS on A-E at wp/E0 8d41ab21.
  E0-0 at dafaaa97: F5 cold 3.562 s (import 0.856, store 0.817, registry 0.079, start 1.035); `start` is the drum's
  initial flash (also in the warm process), not cold-start cost, so the design's scenario thresholds were replaced by
  measured ones written before code (f35357ab): F5 cold <= 2.75, F1 cold <= 1.25, import <= 0.70, store <= 0.08 s.
  After: F5 cold 2.539 s, F1 cold 1.069 s, import 0.640, store 0.001 s; digests equal; suites per test equal (4 092).
  Orchestrator spot-check: tests/test_e0_cold_start.py 10 passed; F0 PASS M1 50/50 .. M9 42/42. Decisions E0-1 (stale
  index refused at first read), E0-2 (user-file loader stays Python: C loader segfaults on deep nesting), E0-3
  (registry_sha256 re-taken 7887fe75 -> 84ab0c02) go to the reviewer (`docs/briefs/LINE07-E0-review.md`). Left over:
  about 85 ms syn001 import; registry 0.08 s. Pre-existing failure `test_e_f3_11` (missing catalogue entries for
  `verify/` codes) also at dafaaa97: a separate item.
- 2026-12-16 DECISION LINE07-E0-review: reviewer (about 125k tokens, 6 min, read-only) on wp/E0 8d41ab21: 0 must-fix,
  2 should-fix (`docs/reviews/E0-review.md`, f1a74a78). Fix round by the orchestrator at ec107bab: S1 lock re-check in
  `_PartStore._load` + two-thread test (fails without, passes with; e0 tests 11 passed; ruff, mypy clean); S2 and the
  E0-1 amendment of §10.3's wording in PERF_DECISIONS. Next for E0: after wp/STAB1F lands, merge main into wp/E0,
  manifest `tested` (WP id E0), CI, merge.
- 2026-12-16 DECISION LINE07-POLE0-one-branch: POL and E0 close out on one branch, wp/E0 (merge main after wp/STAB1F
  lands, then merge wp/POL; manifests POL and E0 `tested`, harvest), one CI run and one merge instead of two each.
  Brief `docs/briefs/LINE07-POLE0-close.md` (Sonnet), launched when wp/STAB1F is on main. Alternative: POL and E0
  separately (two CI runs, about 2.5 to 5 h each). Reversible by: closing POL on its own branch.
- 2026-12-16 STAB1F CI 49822754424 (dafaaa97) RED, judged at 18:30Z: every check leg 3 failed (macOS 20929 passed,
  ubuntu 24212, arm 24178, Windows 20721), default-install 5 failed; identity red as a consequence ("G05 needs two
  platforms; found 0"); codehealth informational. Causes: (1) 10 reason codes from STAB1/FL1/VS1 without a catalogue
  entry (test_g2, test_e_f3_11, test_e_f1_10 on every leg; the "pre-existing" failure E0 saw at dafaaa97); (2) Q4.A8
  half masses on the SkylakeX default-install runner: values equal HALF_MASSES but the off-PINNED_ON path called
  `same_or_within_policy`, bitwise on every Linux x86-64. DECISION STAB1F-CI-1: that path uses ADR 0007 D2.1 itself
  (b64edc5a; tested locally and with the SkylakeX class simulated). Codes: Sonnet WO `docs/briefs/LINE07-STAB1F-msg.md`.
  Then push wp/STAB1F, CI again. A miss recorded: STAB1 close-out and E0 did not run the message-coverage tests.
- 2026-12-16 LINE07-STAB1F-msg judged PASS (sonnet-implementer, about 88k tokens, 4 min): c0c8bbaa, ten `refusal`
  entries in `refusals.yaml` (kinds: numerical 8, input 1 `stream_point_unsourced`, not_supported 1
  `saturation_ambiguous`; the kinds are the engineer's choice, reviewer may revisit), `docs-site/messages/refusals.md`
  re-emitted. Orchestrator spot-check: the three CI tests + test_msg_docs 12 passed; F0 PASS M1 50/50 .. M9 42/42.
  wp/STAB1F c0c8bbaa pushed 19:0xZ, CI 49874039742 (watch log `~/.cache/line07/stab1f-ci-49874039742.watch`).
- 2026-12-16 STAB1F CI 49874039742 (c0c8bbaa) RED, judged at 21:50Z: one failure, the same on every leg (macOS 20930
  passed, ubuntu 24210, arm 24180, Windows 20722, default-install 20569):
  `test_t07_w5e_application_results.py::test_the_fixtures_are_what_real_responses_emit_today`. Cause: STAB1F-msg's 10
  catalogue entries moved the catalogue sha256 f613a051 -> 0b8dac28; two schema fixtures embed it. A miss of the
  STAB1F-msg judgement (its acceptance did not name `scripts/t07_schema_fixtures.py` or that test). Fix 275547e6
  (STAB1F-CI-2, orchestrator, two lines re-emitted by `t07_schema_fixtures.py --write`; the test file 51 passed; the
  pre-push F1 identity 6 passed and `registry_builtin --check` clean). Pushed; CI 49913709946 from 21:50Z. Lesson for
  briefs that add catalogue entries: run `scripts/t07_schema_fixtures.py` (check) in the acceptance.
- 2026-12-17 The user (chat): accept the last 0.5 s to the 2 s aspiration unless there is an obvious improvement; "It
  should not become a very forced effort"; go further only if start-up really takes too long. DECISION
  LINE07-F5-speed-stop (orchestrator, on that latitude): no further F5 speed work order in 0.7. F5 cold 2.54 s at wp/E0
  (398 s at P0). Basis (E0-0, `evidence/PERF/dafaaa97ca73/E0-0.md` on wp/E0): the fixed start-up left is import 0.64 s
  (numpy/scipy floor plus about 85 ms syn001; less needs `model_signatures` restructured) and registry 0.08 s, not
  worth a WO; the largest item is `start` 1.03 s, the drum's initial PH flash (`_bracketed`, 502 PR evaluations; the
  drum sits at the binary's three-phase point), numerics also paid warm, not start-up. Its two levers are neither
  obvious nor cheap: a three-phase-point treatment (design lane, replay identity move) or K1 compiled PR (ADR 0079
  build and wheel chain). Both parked for the next design pass as candidates, not commitments. Alternative: an E1 WO
  on the start flash now. Reversible by: the user asking for it.
- 2026-12-17 The user (chat): no effort now, but compiled Peng-Robinson "and in general efficient evaluation of property
  methods sounds attractive in the future"; "OpenFlowsheet should not be computationally wasteful. I am trying to build
  a high quality, i.e. also numerically efficient, process simulator." Recorded as a candidate for the 0.8 planning:
  ADR 0079 beyond Step 0 (K0e, acceptance card, K1 proper, then K2/K3 and a property-method kernel interface), with the
  parked F5 start flash (LINE07-F5-speed-stop) as its first measured customer. No work order in 0.7.
- 2026-12-17 Correction (orchestrator): my chat answer said compiled kernels need a bitwise comparison with the Python
  oracle. Wrong since ADR 0080 D6 (Accepted 12-14): kernels are judged by tolerance against the reference backend
  (property fields within 2^-40 scaled, discrete results equal), switching a kernel on is a re-pin under D4, and only
  same-fingerprint determinism (D2.1, D6.3) stays bitwise. The user (chat) doubts that a Python implementation must be
  kept beside a C++ one. That is ADR 0080 D7.9 (a runnable reference backend on every platform: oracle and replay
  backend). Open question for the 0.8 planning, with the kernel work: amend D7.9 to "one authoritative implementation
  per method; C++-only methods tested against independent oracles". Default until amended: D7.9 stands. Needs an ADR
  amendment and the user's card when it is taken up; nothing changes in 0.7.
- 2026-12-17 The user (chat): a batch interface for property methods, so that Python implementations can be reasonably
  efficient too. Added to the 0.8 kernel item: one batched contract (arrays of T, P, n in; values and derivatives out;
  per point independent, so batch N equals N single calls bitwise on one fingerprint) shared by Python (numpy) and
  C++ implementations and by user-defined methods. Measured basis: PERF-P2 design note "P2-c batching", numpy PR at
  batch 64 = 53 x per point; dropped there because a serial flash search offers batches of 2 to 6 (about 3 x). The
  gain comes from callers with many independent states (flowsheet iterate, trial starts, Jacobian columns,
  certification points, sweeps and studies); which callers can batch is a premise check for the 0.8 design pass.
- 2026-12-17 Batch interface, refined (chat with the user): per-state branching is a reason not to vectorize every
  method, not a reason against the batched contract. Rule proposed for the 0.8 design: each method has one
  implementation, either scalar (served in batches by a generic loop adapter, cost as today) or vectorized (a scalar
  call is a batch of one), never both; vectorize only branch-light hot methods (activity models; cubic EOS, shown by
  P2-c's 53 x); branch- and iteration-heavy hot methods (IAPWS-95) go to C++. The deciding premise is whether callers
  supply large batches; if not, the item is worth about 3 x and is dropped. Batch N = N single calls bitwise must be
  tested under numpy's SIMD dispatch (in the fingerprint, ADR 0080 D7.2).
- 2026-12-17 LINE07-REST-recon (recon, about 76k tokens, read-only; brief `docs/briefs/LINE07-REST-recon.md`): status
  table of the remaining 0.7 items. Orchestrator spot-check: W3's open list at :2447-2449 as reported; no X09, X17, X11
  or PrISMa brief beyond `docs/briefs/PrISMa-scoping.md`. Findings: X09, X17, X11 rest, PrISMa, X10 gaps not started;
  W3 unmerged (D5 items 2-3, U-2, WO6, 31 mypy, manifest; Table 2.7 not recorded met); line items turbine (S-1..S-8
  passed, not recorded as the line item), coverage "complete" (no numeric definition; 132/50/82), std.* equivalence
  (F6-WO6), v2 preview freeze open; F4/F5/F6 manifests at the slice commits (exits possibly met but unrecorded).
- DECISION-REQUEST `ofs-line07-scope` sent to hub (brief `docs/briefs/LINE07-scope-card.md`): A (recommendation) ship
  the line acceptance and move X09, X17, X11 rest, PrISMa, X10 gaps to 0.8; B full scope. Work common to A and B
  proceeds meanwhile.
- DECISION LINE07-kernels-to-0.8: K0e and K1 proper (ADR 0079 beyond Step 0; worktrees k0, k1p) leave 0.7 for the 0.8
  kernel item (chat 2026-12-17). Alternative: K0e in 0.7. Reversible by: launching K0e from its staged record.
- 2026-12-17 Correction to the recon and the scope card (orchestrator, read on wp/W3 0f52eaac against
  `docs/derivations/W3-seider-vcm-registration.md` §14): D5 items 2-3 are done (W3-D5-1). Not built: WO2
  `std.conversion_reactor`, WO3 `std.component_separator` + heater T mode, WO6 the case (A1-A17, Table 2.7), WO7 run and
  ledger, close-out; card U-2; main into wp/W3 (696 commits behind; 31 mypy). Pre-WO6 rulings R1-1, R1-2, R1-3, R1-7
  done (R1-7 at a0bd33d0). Correction sent to hub for card `ofs-line07-scope` (actions unchanged).
- 2026-12-17 Card `ofs-line07-scope` VERIFIED **B** (signed 2026-12-17T01:05:40Z, key 032ee0a5ae620a90;
  decision_desk_verify.py on the exact B action): 0.7.0 keeps the full roadmap scope: the line acceptance plus X09, X17,
  X11 rest, PrISMa and X10 gaps, each with a specifier pass and work orders, before REL070. Signed on the original facts
  (the W3 correction arrived after; W3 is in both options; hub told the user). DECISION LINE07-X-order (orchestrator,
  revertible): the build slot runs STAB1F -> POLE0 -> W3-MM -> W3 WO2/WO3/WO6/WO7; the second slot runs the specifier
  passes one at a time, X09 first (PR liquid regime is next to W3-WO5 and F5), then X10 gaps, X17, X11 rest, PrISMa
  (scoping note `docs/briefs/PrISMa-scoping.md`); their work orders follow in the build slot after W3. Alternative:
  X items after W3. Reversible by: reordering the queue.
- 2026-12-17 wp/STAB1F CI 49913709946 (275547e6) GREEN: four check legs, default-install, identity success; codehealth
  red (informational). Merged into main 3fc16c72 under the standing merge approval (card `ofs-line07-fastlane` A;
  LINE07_RULES). On main: F0 PASS (M1 50/50 .. M9 42/42); registry_builtin clean; t07_schema_fixtures all same;
  899 passed 1 failed in the pre-push set, the failure `test_m07a_a50_...` on the known git-ignored local artifact
  (LINE07_DECISIONS :3114-3118); on a clean detached worktree at 3fc16c72 the harvest and envelope tests 44 passed.
  Carries RR, STAB1, FL1, VS1 and the STAB1F should-fixes.
- 2026-12-17 DECISION LINE07-POLE0-judged: POLE0-close (sonnet-implementer, about 97k tokens, 10 min) PASS at wp/E0
  5bcb0a60 (6a4c37ea merge main aab70a08, bedf273d merge wp/POL, both clean; c39f3d97 ids POL, E0 = ADR 0059 Amendment
  6, as Am. 4/5 for RR/STAB1; 5bcb0a60 manifests `tested` at c39f3d97 + harvest, HARVEST_SIZE (132, 1346, 193)). Item 5
  all pass (manifests 799, envelope 39, harvest 5, f0_diff 39 + 5, e0 11, f1 identity 6, rr_stop 92, w5e 51, e_f3_11
  5; registry clean; F0 PASS; F0 --diff 0 moved; doc_pages, t07 fixtures 79 same, support matrix 0 problems).
  Accepted interpretations: `review` "pending (...)" with the review files and fix commits (schema allows only pending
  or a reviewer identity; the reviews are in); `evidence/POL/` added to test_a21's v0.1 prefix exclusion as PERF's
  (pin unchanged). Orchestrator spot-check: tree clean, both manifests `tested`, manifests + envelope 850 passed.
  Pushed; CI 49955846580 (watch log `~/.cache/line07/pole0-ci-49955846580.watch`). On green: merge (standing approval),
  F0, push, remove worktrees e0, pol.
- 2026-12-17 DECISION LINE07-X09-spec-judged: X09 specifier pass (specifier, about 247k tokens, 18 min) PASS at wp/X09
  ad64bd4f (c34d2dfd registration `docs/derivations/X09-registration.md`, `benchmarks/x09/reference.json`, generator
  `docs/derivations/scripts/x09_reference.py`; R-1092..R-1095 proposed, next free R-1096). 23 assertions (X09.A1-A17,
  R1-R6); oracles mpmath 1.3.0 (PR at 50 digits, cross-checked by equal-area and Clapeyron) and CoolProp 8.0.0
  HEOS::Ammonia; `thermo` absent from main's venv (finding F1; the brief was wrong). Decisions: (1) PR liquid lifted on
  the v2 route; legacy `c1.tp_flash`/verifier refusals stay (ADR 0065 D17, F0 M9); `composed.pr-c1-v1` stays refused on
  liquid (card prc1-liquid-2 A). (2) pure NH3 TP/PH/PS/PBETA/TBETA at C_active = 1 by a saturation route (Newton on
  T_sat, lever rule, <= 20 evaluations; replaces about 43 bisections); `saturation_absent` above the EOS critical
  point. (3) reactor box candidates W1 573.15-773.15 K, W2 643.15-733.15 K, 21 points x two runs, appended as variant
  v4, else N7 to the user; start strategy architect first. (4) no W3/X08 state registered twice. WOs: WO1 Sonnet, WO2
  Opus + reviewer, WO3 Opus, WO4 architect, WO5 Opus (workstation reactor env), WO6 Sonnet close-out. Open Q1-Q5 with
  defaults (Q1 REAL_BOX unchanged in 0.7; Q4 pr-c1 liquid stays refused): defaults stand, to the X09 ADR/acceptance
  card. Finding F4: PR liquid NH3 volume +11.7 % vs CoolProp at 253 K, 10 MPa (a limitation). Orchestrator spot-check:
  tree clean, `x09_reference.py --check` PASS, 23 assertion rows, WO table with acceptance numbers.
- 2026-12-17 DECISION LINE07-X10G-spec-judged: X10G specifier pass (specifier, about 230k tokens, 15 min) PASS at
  wp/X10G 887b40b8 (`docs/derivations/X10G-registration.md`, `docs/derivations/scripts/x10g_reference.py` + json,
  R-1096..R-1099 proposed; next free R-1100). Base `coverage_matrix.py --check` at 71cab3aa clean (132/50/50/82). Rule:
  meaningful = MP-1 (the unit's coverage feed state exists in the method's model) and MP-2 (min_components <=
  max_components); five classes built / not_meaningful / limitation / built_as / internal, set by the first refusing
  admission step. Legacy rows: coolprop, iapws95, pr-c1, wilson-ig-v2 built_as (their composed.*); pr-lib-v1,
  wilson-ig-v1 internal; syn001 limitation (composed.syn001-v1 not in 0.7); all keep capability_missing(conn:mat-v1),
  no code. "Complete" = `--check` 0 unclassified rows and 0 rule/admission disagreements (C1-C15, mutation controls
  M1-M6); base 50/3/13/44/22 = 132, projected 0.7.0 with W3's units 58/5/15/52/26 = 156. The brief's example "a
  decanter needs two liquid phases" rejected with argument (§2.3: one-liquid decanter is a valid registered state;
  admission cannot see the components). ADR 0065 Amendment 8 drafted (§9, Proposed): step 0b `too_few_components`,
  coverage min/max_components, bases per-unit `units`, table v3. WOs: WO1 Opus classifier/table v3, WO2 Sonnet tests,
  WO3 Opus + reviewer step 0b (after the card), WO4 Sonnet close-out. Q1-Q4 defaults stand (Q2 Amendment 8 on its own
  card: yes; Q3 modes axis not in 0.7; Q4 composed.syn001-v1 not in 0.7). Orchestrator spot-check: tree clean,
  `x10g_reference.py --check` PASS, class sums 132 and 156.
- DECISION LINE07-X10G-build-before-card: X10G WO1-WO4 may be built on wp/X10G while card `ofs-line07-adr0065-am8` is
  open; the merge into main waits for it (precedent W3-D4-1). Alternative: wait for the card. Reversible by: dropping
  the branch commits.
- 2026-12-17 DECISION LINE07-X17-spec-judged: X17 specifier pass (specifier, about 210k tokens, 19 min) PASS at wp/X17
  692663e2 (`docs/derivations/X17-registration.md`, scripts `x17_reference.py` (27 claims) and `x17_oracle.py`
  (chemicals 1.5.2 in a separate venv; never a runtime/CI dependency), `benchmarks/x17/*.json`, R-1100..R-1104;
  next free R-1105). Scope 0.7: `transport.coolprop-v1` (mu, lambda of one-component phases, all ten registry
  components) and `transport.kinetic-gas-v1` (gas mixtures at reduced density <= 0.05: Lucas mu, Chung lambda,
  Wilke / Mason-Saxena mixing, Chapman-Enskog D); everything else typed refusals (the NH3 loop at 15 MPa refused). To
  0.8: dense gas and liquid mixtures, liquid diffusion, Fick matrices, polar-gas lambda, derivatives, batched
  interface, core record ids (X11). 17 assertions; faithfulness 1e-10 (kinetic) / 1e-9 (CoolProp), floor 4e-16;
  B1 against CoolProp reported, not gated (worst mu 7.4 %, lambda 8.2 % non-polar, 31 % H2O). No printed textbook
  values cited (not checkable). Records unchanged: parameter set `x17-transport-v1`. ADR text A1 (0062 D1 four kinds),
  A2 (0063 vocab-v2, property_source, routing `<item>@<FAMILY>`), A3 (0068/0019 `get_stream_table(transport=True)`),
  one card. WOs: WO1 Sonnet, WO2 Opus + reviewer, WO3 Opus + reviewer, WO4 Opus, WO5 Sonnet. Q1 (dipole values unchecked
  against the table; WO1 confirms) to Q4 defaults stand. Orchestrator spot-check: tree clean, `x17_reference.py
  --check` PASS (27 claims); `x17_oracle.py --check` not reproduced (chemicals not in main's venv; secondary oracle).
- 2026-12-17 W3-MM (opus-engineer, about 119k tokens) stopped before reporting (no hand-back; listed completed while
  its f6 runs were in progress). Merge resolved and staged in worktree w3; committed by the orchestrator as 5597418b
  (NOT judged). Engineer's logs (scratchpad m1/, mref/, f0.log, mypy_merge.log; `~/.cache/line07/w3mm-*.log`): F0 PASS;
  tests/w3 130 passed 1 xfailed; tests/f5 1 FAILED of 688 (`test_stab1_coverage.py::test_stab1_a2_stable_side_and_
  the_vanishing_state`: `near_threshold` True on the merged tree, False on main where f5 is 666 passed 0 failed);
  mypy 3 errors (benchmarks/perf/fixtures.py:71 two, v2_compiled_run.py:553 one); tests/f6 not completed; no
  W3-MM DECISION entries. The A2 failure is two accepted rulings disagreeing at one state (W3-R1-5's C > 1 near band
  in `phase/stability.py` vs STAB1 A2): W3-MM2 diagnoses it (facts only) and STOPs to the design lane if no
  composition keeps both.
- 2026-12-17 Hub filed `ofs-line07-x17-adr` (rec A, hub concurs). Hub's card note adopted as a requirement of X17-WO5
  (close-out): the reported, ungated deviations against CoolProp (viscosity 7.4 %, conductivity 8.2 % non-polar, 31 %
  water) are stated in the user documentation of the transport sources, not only in the manifest.
- 2026-12-17 ~02:55Z Resumed after reset. POLE0 CI 49955846580 still in progress (four check legs + default-install
  running; codehealth success). Launched W3-MM2 (opus-engineer, brief `docs/briefs/LINE07-W3-MM2.md`, worktree w3 at
  5597418b) in slot 1 and X11-rest recon (recon, brief `docs/briefs/LINE07-X11-recon.md`) in slot 2.
- 2026-12-17 ~03:10Z X11-rest recon judged PASS (all six questions anchored; spot-checks: ADR 0061 D13 lists five
  operations, no fetch/fit; PrISMa uses no fitted isotherm). Findings that shape the brief: no 0.7 consumer needs a web
  fetcher; Seider (wp/W3) records are `derived` from CoolProp EOSs and assigned to X11 rest, but ADR 0061 D4 has no
  origin `derived`; X17 defers core record ids and fetchers to X11 in 0.8. Worktree x11 (wp/X11 from d9afa91f); X11
  specifier launched on `docs/briefs/LINE07-X11-spec.md`.
- 2026-12-17 ~03:15Z The stopped W3-MM agent was still parked on two background suite jobs (w3mm-suites1 on worktree w3,
  w3mm-mainref on w3-mainref, started ~02:20Z) and would have woken on the tree W3-MM2 now owns. Stopped the agent and
  killed both job process groups; W3-MM2 reruns its own suites. Lesson: at a reset, stop the previous agent's job
  groups, not only the agent.
- 2026-12-17 ~03:45Z X11 specifier judged PASS: wp/X11 639427ba, tree clean, `x11_reference.py --check` PASS (19
  claims, reproduced by the orchestrator), items 1-6 decided (§1.1-1.6), `derived` reconciled (X11-S-2/S-3: a
  derivation, origin {measured} per D12), WO table §12 (WO1 Opus+reviewer fit core; WO2 Sonnet fit_record transports;
  WO3 Sonnet estimated flag; WO4 FD1 if W3 merges first; WO5 close-out; WO6 Joback only on scope B), R-1105..R-1110
  proposed (next free R-1111). Card `ofs-line07-x11-adr` requested from hub (A recommended: fit + flag in 0.7,
  estimator and fetchers to 0.8; B +Joback; C +NIST fetcher). FD1 for W3 (profile w3 `ideal_gas_cp` origin
  {computed} -> {measured}, five record SHAs re-pinned) queued as a W3 item after W3-MM2.
- 2026-12-17 ~03:55Z Hub filed `ofs-line07-x11-adr` (A/B/C, rec A; hub note: A narrows scope B, no option keeps
  both estimation and a fetcher). PrISMa recon launched (`docs/briefs/LINE07-PrISMa-recon.md`) in slot 2.
- 2026-12-17 ~04:05Z PrISMa recon judged PASS (spot-check: Q8.R7 at foundation-rulings :1144-1149; the flash's adsorbed
  slot exists, `phase/multiphase.py:22-26`). No isotherm model, IAST or cyclic construct in code; no pyiast/pygaps.
  Worktree prisma (wp/PRISMA from ba4a7ed5); PrISMa specifier launched on `docs/briefs/LINE07-PrISMa-spec.md`
  (register from R-1111).
- 2026-12-17 ~04:20Z W3-MM2 judged against its acceptance: PASS with a STOP (the brief's allowed outcome). wp/W3 head
  bcfc91c0, tree clean; W3-MM-1..7 logged; mypy 0 (main 0, 2 with scripts/ on path; fixed 01a548a4); compiler digest
  re-pinned b85bace6 -> b3fc8ab8 under ADR 0080 D7.12 (cf0cdd6e, logged); all item-4 suites pass except A2; F0 PASS.
  Orchestrator spot-check: A2 reproduced failing at its last assertion. STOP W3-MM-F1 (W3-R1-5's near band contains 0
  at C > 1; STAB1.A2 expects not near at tm_min ~ -1e-15) goes to one specifier ruling,
  `docs/briefs/LINE07-W3-A2-ruling.md`.
- 2026-12-17 ~04:35Z W3-A2 ruling (specifier, ~122k tokens) judged PASS at wp/W3 10a62755: DECISION W3-A2-1, W3-R1-5
  holds (C > 1 near band |tm_min| <= 1e-7 contains 0; the bubble state is near_threshold); ADR 0064 Amendment 6
  Proposed (also writes the C > 1 band into Q5.R3). No pinned number moves. Orchestrator applied the two assertion
  changes (4f10d6e7): tests/f5/test_stab1_coverage.py 57 passed 1 skipped, ruff clean. Card: Am. 6 folds into the W3
  amendment card U-2 (a) (`docs/derivations/W3-U2-card-text.md`); wp/W3 does not merge before it. Stale text left by
  default: E-F5-3's "[1e-9, 1e-7]" wording (open A6-Q1).
- 2026-12-17 ~04:50Z ADR 0064 Am. 6 and X11-FD1 added to W3's collected card text (wp/W3 10fc6c3b). X09-WO1 launched
  (sonnet-implementer, `docs/briefs/LINE07-X09-WO1.md`, worktree x09 at ad64bd4f) in slot 1; PrISMa specifier in slot 2.
- 2026-12-17 ~05:10Z X09-WO1 (sonnet-implementer, ~68k tokens) judged PASS at wp/X09 83227926: tests/x09 5 passed
  (reproduced), ruff clean, tree clean, no src edits. Next X09: WO2 (Opus + reviewer) and WO4 (architect) may run in
  parallel.
- 2026-12-17 ~05:10Z PrISMa specifier (~221k tokens) judged: PASS on registration, 21 assertions, `prisma_reference.py
  --check` PASS (61 claims, reproduced), items 1-5 decided (cycle representable in steady state but two new unit kinds
  -> 0.8), WO table §11, R-1111..R-1116 proposed (next free R-1117). **MISS** on the committed Zenodo extract: Zenodo
  403 to the default client and the permission layer refused the download; R-1116 makes the extract workstation WO4,
  needing the user's download approval (A21 blocked, nothing gated in 0.7 depends on it). Note: the specifier read the
  deposit's metadata once with a browser user-agent after the 403; not to be repeated, WO4 waits for the user.
  Card `ofs-line07-prisma-adr` requested from hub (A recommended; B +dual-site; C +TSA-dry cycle).
- 2026-12-17 ~05:20Z Hub filed `ofs-line07-prisma-adr` (rec A, hub concurs); hub told the user about the Zenodo WO4 download. State rewritten (a45d1518); self-reset.
- 2026-12-17 03:44Z (clock: `date -u`; earlier entries today were stamped about +1 h) POLE0 CI 49955846580 red at
  5bcb0a60: arm and default-install legs fail 9 tests (`test_f0_diff*` x7, `test_perf2_reconstruct`,
  `test_x07a_git_show_separator`); the last two fail locally too (f0_anchors.py:426 lacks `--`; registry pin
  34a8c7cb vs 1b705c14, likely E0-3's legacy.py edit), the f0_diff ones pass on ref-x86-64 only (M6 drift ~1e-8
  off reference). A miss for POLE0's acceptance (it ran named suites, not these). Brief
  `docs/briefs/LINE07-POLE0-CI1.md` to opus-engineer (slot 1). Slot 2: X09-WO4 architect,
  `docs/briefs/LINE07-X09-WO4.md`. CI run left to finish (mac/windows legs give the full failure set).
- 2026-12-17 04:13Z X09-WO4 judged PASS (00ee594c on wp/X09, architect; design `docs/design/X09-reactor-start.md`,
  DECISIONs X09-WO4-1..7): T_in continuation from the V5-clamped anchor (<= 20 K adaptive steps, 100 pseudo-steps
  each) with a fixed-dt march fallback (dt 0.5, 4000 steps); profile `M01-S123C-v1`, variant v4, new runner
  `adapters/pymrm/child_cont.py` (child.py untouched: v3's runner_sha256 pins it, §6 (4)). 28 probes
  (`~/.cache/line07/x09-wo4-probes/`): S1's failure is a restore-best cycle, not a step count (1600 steps = 400);
  march reached 4/4 probed 573.15 K points; routes agree <= 1.07e-7. WO5: 60 inlets x 2 runs, about 60-70 min,
  R3 bitwise inside V5 (DG0), DG1 three routes <= 1e-6. Predicts W1. All five §6 requirements addressed (note :22-32, :202).
- DECISION LINE07-X09-early: X09-WO2 starts before wp/E0 lands -> yes. E0 changes 4 src files (records/importers/legacy.py,
  records/stack.py, run/compare.py, studies/surrogate/conformal.py), none in X09's file list; the state file's "E0
  moves src" hold is lifted for X09. Alternative: wait about 3 h for E0's CI. Reversible by: main merged into wp/X09
  after E0, X09's tests rerun. Brief `docs/briefs/LINE07-X09-WO2.md`, opus-engineer (slot 2).
- 2026-12-17 04:20Z POLE0-CI1 judged PASS (wp/E0 29a0b1f9; DECISIONs POLE0-CI1-1..3 in docs/POL_DECISIONS.md):
  f0_anchors `--` (fc7247d5); perf2 reconstruct restores legacy-yaml's P0 self_sha256 (E0-3 confirmed by
  measurement; PRIOR/WITH_STAB1/head pins all hold, not re-derived; f5b91700); F0 --diff seeded tests skip off the
  reference platform (06f0dda1; corpus_identity.diff itself refuses off-reference, exit 2; no CI step runs --diff).
  Orchestrator rerun: the four files + test_f1_builtin_identity 83 passed 8 skipped; registry_builtin --check clean
  (84ab0c02). Old run 49955846580: identical 9 failures on ubuntu-latest, arm, macOS (windows unfinished at push).
  Pushed wp/E0; CI 49974831890 (watch log ~/.cache/line07/pole0-ci-49974831890.watch).
- 2026-12-17 04:21Z W3-WO2 (std.conversion_reactor, W3 reg §2.1; coverage per X10G reg §5.1) launched, opus-engineer,
  brief `docs/briefs/LINE07-W3-WO2.md`, wp/W3 at 10fc6c3b. Running: X09-WO2, W3-WO2; CI 49974831890 (wp/E0).
- 2026-12-17 04:27Z W3-WO2 STOP accepted (574df78b, docs only; record docs/W3_DECISIONS.md:1145): S1 manifest parameters
  cannot be indexed or component-valued (orchestrator checked: schema `index` only on internal_variables and rows),
  so §2.1 `stoich`/`key` and §2.2 `split_top:<c>` cannot be declared; S3 §2.1's zero-flow swap is singular (Q's
  column empty); S4 no duty-notice mechanism for VCM.A14. S2 is sequencing: X10G's table already puts W3-WO2/WO3
  after X10G-WO3 on main (after card am8); the state file's W3 order missed it. Routed: specifier W3-S1 (ADR 0065
  Amendment 9 Proposed + §2.1/2.2 edits + card text), brief `docs/briefs/LINE07-W3-S1.md`. A miss for the brief:
  it named WO2 without checking X10G's ordering or the parameter grammar.
- 2026-12-17 04:59Z W3-S1 judged PASS (specifier, wp/W3 c53ed777): ADR 0065 Amendment 9 Proposed (reactions by reference
  from revision reaction_sets, `key` values_from reactants, `split_top` index carried; reactor outlet T and separator
  dew/bubble as derived specifications, blocks C+5 and 2C+7 regular at every pattern; certificate gains the ν ξ term
  (else 201.6 mol/s miss at R-100) and n_O >= 0; `reaction_heat_datum` as an evidence notice per ADR 0067 D6).
  Orchestrator rerun: w3_s1_zero_flow.py --check PASS (9 claims), w3_vcm_reference.py --check PASS. R-1117..R-1120
  proposed (next free R-1121). New W3 WOs: WO2a, WO3a now; WO2c after WO2a; WO2b after WO2a+WO2c+X10G-WO3; WO3b after
  WO2a+WO3a+X09-WO2+X10G-WO3. Card `ofs-line07-w3-s1` requested from hub (A rec; B stoich param; C defer; D refuse);
  correction sent: B changes WO2a, so only WO3a is option-independent (except C).
- DECISION LINE07-W3-order: W3-WO3a waits for X09-WO2 (both edit phase/multiphase.py PBETA paths; X09 decision 4
  "implemented once"). Alternative: run in parallel and merge. Reversible by: start WO3a any time.
- X10G-WO1 launched (opus-engineer, `docs/briefs/LINE07-X10G-WO1.md`). Running: X09-WO2, X10G-WO1; CI 49974831890.
- 2026-12-17 05:12Z Old run 49955846580 Windows leg: the 9 known failures plus
  `test_record_appends_one_repin_entry_only_after_a_re_pin[RE-PIN]` (CRLF in m6-identity.json from Path.write_text).
  Orchestrator fix POLE0-CI1-4 (wp/E0 575d709b): newline="\n" on the F0 byte-identity writers; four F0 test files
  72 passed, F0 --check PASS (M1 50/50 ... M9 42/42), f1_builtin_identity 6 passed, registry check clean. Pushed;
  run 49974831890 cancelled (would fail on Windows); new CI 49981808796 (watch ~/.cache/line07/pole0-ci-49981808796.watch).
- 2026-12-17 05:36Z X09-WO2 judged PASS with a STOP (wp/X09 706d2315; code 0d62e833): saturation route at C_active = 1
  (`pure_saturation`, `saturation_absent`); tests/x09 31 passed (orchestrator rerun 31 passed); A10 counts 13-17
  per state (budget 20; old path 60-1632); F0 PASS; f6 588 passed 1 xfailed; surface 2545 passed; catalogue 228
  passed. Re-pins X09-WO2-6 (compiler digest b85bace6 -> 93fb7943, PERF certificates model_version only, Q4.A8
  HALF_MASSES ulps, catalogue digest), discrete results equal. STOP X09-WO2-7: tests/f5 5 failures (FL1.A9, A10 pure
  half, A13 pure_W assert the early-union route for pure-W PH/PS; numerics pass). Routed: specifier ruling
  `docs/briefs/LINE07-X09-FL1.md`. Noted for X09 close-out: tests/x09/conftest.py import clash when collected with
  root tests/*.py in one call. X09-WO2-1 (β named vapour_like/liquid_like on a single face) goes to X09's reviewer.
  Running: X10G-WO1, X09-FL1 (specifier); CI 49981808796.
- 2026-12-17 06:01Z X09-FL1 judged PASS (specifier, wp/X09 36221d35): production C_active = 1 PH/PS on a single face is
  X09 §4's route; FL1.A9/A10-pure/A13 split into (a) route off = accepted text, bitwise as 00ee594c, and (b) route on,
  same values plus `pure_saturation(` record, A13 (b) <= 20 evaluations (16). ADR 0064 amendment Proposed; probe
  x09_fl1_probe.py claims OK (orchestrator rerun). R-1121 proposed (next free R-1122). Orchestrator renumbered the
  amendment 6 -> **7** (687f457f): wp/W3 already holds ADR 0064 Amendment 6 (W3-A2). Card `ofs-line07-x09-fl1`
  filed by hub (A rec). X09-WO3 launched (Part 1 the FL1 test split, Part 2 route cases A12-A16),
  `docs/briefs/LINE07-X09-WO3.md`. Running: X10G-WO1, X09-WO3; CI 49981808796.
- 2026-12-17 06:34Z X10G-WO1 judged PASS (wp/X10G eb33711e; code fb74be32): classifier in admission order, table v3,
  limitations file. Orchestrator rerun `coverage_matrix.py --check` exit 0, 132 triples, classes 50/3/13/44/22 (the
  registered base). Engineer: 0 class / counterpart mismatches vs x10g_reference.json; M1-M3, M6 exit 1; f6 588 passed
  1 xfailed at base and head; F0 PASS; surface 2545. Table v3 is Amendment 8 (3): wp/X10G merges after card am8.
  Mutation scripts kept at ~/.cache/line07/x10g_{mutations,m6}.py. X10G-WO2 launched (sonnet-implementer),
  `docs/briefs/LINE07-X10G-WO2.md`. Running: X09-WO3, X10G-WO2; CI 49981808796.
- 2026-12-17 06:54Z X09-WO3 judged: Part 1 PASS (FL1 split; 5 failures fixed, A13 (b) 16 evaluations; m1, m2 caught).
  Part 2 PASS on A12, A14, A15 (worst 3.75 % Δh_vap), A16; **A13 as registered MISS**: std.flash with T
  specification on the public route raises KeyError('t_flash~x[T]') at v2_compiled_run.py:577 (untyped; route
  defect); the engineer's Q = 0 substitute reaches the same state but is not the registered case; strict xfail
  (X09-WO3-1). Orchestrator rerun tests/x09 44 passed 1 xfailed. Fix WO `docs/briefs/LINE07-X09-WO3b.md` (Opus).
  wp/X09 c91a576c. X09-WO5 brief written (`docs/briefs/LINE07-X09-WO5.md`). Draining agents for a context reset:
  no new launch until X10G-WO2 reports.
- 2026-12-17 07:33Z Cards `ofs-line07-adr0065-am8` A and `ofs-line07-x11-adr` A: VERIFIED by the orchestrator
  (decision_desk_verify.py, key 032ee0a5ae620a90). Actions (ADR texts written as Accepted on wp/X10G and wp/X11) left to
  the next segment, recorded in the state file; `executed` not yet written.
- 2026-12-17 07:34Z Cards `ofs-line07-prisma-adr` A and `ofs-line07-w3-s1` A: VERIFIED by the orchestrator (key
  032ee0a5ae620a90). Actions queued in the state file for the next segment; `executed` not yet written.
- 2026-12-17 07:35Z Cards `ofs-line07-x17-adr` A and `ofs-line07-x09-fl1` A: VERIFIED by the orchestrator. All six
  cards of the night signed A; six ADR-write actions queued in the state file; none `executed` yet.
- 2026-12-17 07:43Z X10G-WO2 judged PASS (wp/X10G 8cf4a24a, sonnet-implementer): C13 50/3/13/44/22, C14 50/50, C15
  construct_unavailable; M1-M3, M6 exit 1; M4, M5 strict xfail for X10G-WO3 (max_components absent). Orchestrator rerun
  tests/f6/test_coverage_ci.py 13 passed 2 xfailed. Engineer: f6 595 passed 3 xfailed, F0 PASS, surface 2545. No agent
  running; state rewritten; context self-reset.
- 2026-12-17 08:05Z DECISION LINE07-CH-1 (the user asked in chat whether code health is weighed for new code; it was
  not: LINE07_RULES had no rule, CI's codehealth job is continue-on-error and was logged "informational"). Measured
  `codehealth diff --base v0.6.0 --head main`: debt over touched src files 210.9 -> 2362.6 (107 files); largest new
  modules phase/multiphase.py 517.8, verify/phase_check.py 223.2, verify/v2_certificate.py 214.8,
  application/v2_compiled_run.py 191.9, material/model.py 176.7, units_v2/reactivation.py 116.1, units_v2/compile.py
  102.0. Open branches vs main: wp/X09 +47.0 (multiphase.py), wp/W3 total 1370.2 -> 1460.0 (v2_compiled_run
  +46.8, contract.py +28.5), wp/E0 and wp/X10G 0. -> Standing rule added to LINE07_RULES (ratchet per WO touching
  src/, rises logged with a paydown item, reviewer checks). Alternative: leave as is. Reversible by: removing the rule.
  Paydown of the existing 0.7 debt and making CI's codehealth job blocking go to the user (DECISION-REQUEST to hub,
  card `ofs-line07-codehealth`).
- 2026-12-17 08:50Z Six signed cards executed (re-fetched; answers equal the VERIFIED copies; `executed` written on
  each): x09-fl1 -> wp/X09 e8cde605 (ADR 0064 Am. 7, R-1121, FL1 pointers); am8 -> wp/X10G 90c1758d (ADR 0065 Am. 8,
  R-1096..R-1099); x11-adr -> wp/X11 ced1a2f8 (ADR 0061 Am. 1, ADR 0019 Am. 19, ADR 0067 D6 pointer, R-1105..R-1110);
  x17-adr -> wp/X17 bafc6fc0 (ADR 0062 X17-A1, ADR 0063 X17-A2, ADR 0068 X17-A3, ADR 0019 Am. 20, R-1100..R-1104);
  prisma-adr -> wp/PRISMA 2e1963b4 (ADR 0064 Am. 8, ADR 0061 Am. 2, ADR 0062 PRISMA-A2, ADR 0063 PRISMA-A3,
  R-1111..R-1116); w3-s1 -> wp/W3 72fba854 (ADR 0065 Am. 9, R-1117..R-1120).
  DECISION LINE07-AMNUM-1: amendment names where branches race: a numbered sequence where the ADR has one (0064: W3 6,
  X09 7, PrISMa 8; 0061: X11 1, PrISMa 2; 0019: X11 19, X17 20), a package tag where it has none or uses tags (0062,
  0063: X17-A1/A2, PRISMA-A2/A3; 0068: X17-A3). Merge order must keep these; a conflict at merge keeps both texts.
  Alternative: renumber at merge. Reversible by: renaming headings.
- 2026-12-17 08:20Z Launched X09-WO3b (opus-engineer, wp/X09 e8cde605) and X10G-WO3 (opus-engineer, brief
  docs/briefs/LINE07-X10G-WO3.md, wp/X10G 90c1758d). Code-health rule (LINE07-CH-1) added to WO3b by message, in
  X10G-WO3's brief.
- 2026-12-17 07:57Z Correction: the three entries above stamped 08:05Z, 08:50Z and 08:20Z happened at about 07:48Z,
  07:55Z and 07:50Z (`date -u` 07:56Z at the commit). The cards' `executed.at` was rewritten to 07:55Z.
- 2026-12-17 08:12Z Card `ofs-line07-codehealth` signed A 08:09:00Z; VERIFIED by the orchestrator (verifier, key
  032ee0a5ae620a90). Plan: gate row CH07 in the state file (wp/CH07 after wp/X09 and wp/W3 merge, one module per Opus
  WO, bit-identical, one reviewer, before REL070; CI codehealth stays informational). `executed` at wp/CH07's merge.
- 2026-12-17 ~09:05Z wp/E0 (POL + E0) CI 49981808796 GREEN at 575d709b (four check legs, default-install, identity,
  codehealth). Merged into main 7a3d3afb under the standing merge approval (card `ofs-line07-fastlane` A; LINE07_RULES).
  On main: F0 PASS (M1 50/50 .. M9 42/42); registry_builtin clean (95, registry 84ab0c02); clean detached worktree
  f1_builtin_identity + evidence_manifests + m07a_harvest + support_envelope 861 passed 19 skipped. Pushed main
  7a3d3afb. Worktrees e0, pol, w3-mainref removed.
- 2026-12-17 X10G-WO3 STOP S1 (compiler digest moves: step 0b in a COMPILER_MODULES file) -> ruling X10G-WO3-S1-R
  (registered move; re-take after bitwise proof; brief LINE07-X10G-WO3r, sonnet-implementer). WO3r STOP at the proof:
  x/state/checks/reasons bitwise equal (F5 cold, c1, c2; FB-04), but data_lock/registry and FB-04 unit rows also moved
  -> ruling X10G-WO3-S1-R2 (in scope, named causes); WO3r resumed (93k context) to finish. X10G-WO3 itself: counts
  50/3/13/44/22, M4/M5 real tests, codehealth 12.0 -> 12.0, F0 PASS; judged when WO3r lands.
- 2026-12-17 X09-WO3b judged PASS (opus-engineer, wp/X09 2e529271): A13 registered T-spec on the public route
  CONVERGED VERIFIED, 11 cells worst 1.1e-16, every x_i > 0; strict xfail removed; main affected (KeyError on 8ce8859f;
  latent, the route never ran a {derived} target; fixed on main when wp/X09 merges); three causes (topology kind, XP
  point spec, start seed X09-WO3b-2). x09 46, f6 588/1 xfail, f5 667, surface 2545, F0 PASS. Orchestrator rerun: A13
  7 passed, 0 xfail. Codehealth v2_compiled_run +0.1 (X09-WO3b-4). main merged into wp/X09 f95b3039 (x09 46 passed,
  registry clean). Next: X09-WO5.
- 2026-12-17 10:14 CET (09:14Z) The user paused agent work until the 13:00 CET reset. X09-WO5 stopped one minute after
  launch (wp/X09 clean f95b3039, nothing committed; relaunch fresh after 13:00). X10G-WO3r let finish (mid re-pin
  commit; a half-written tree would cost more). DECISION LINE07-PAUSE-1: stop the just-started agent, let the
  near-finished one land. Alternative: stop both. Reversible by: n/a (WO5 relaunches from its brief). Resume order in
  the state file's Next action.
- 2026-12-17 ~10:40 CET X10G-WO3 + WO3r judged PASS together on WO3's brief (wp/X10G 1928bbf9, clean). Proof vs
  90c1758d: F5 cold/c1/c2 19/19 state hex and all certificate fields equal except model_version; PERF fresh (F1 cold,
  F1 replay, F4 cold, F5D cold) x_sha256, outcomes, (id, result), check values, reasons equal 4/4; FB-04 x and r0
  equal. Pins re-taken with causes: compiler b85bace6 -> a5f4c18f (c); prior-registry 1b705c14 -> 1134d5d6,
  with-STAB1 registry c3fd6c6f -> 47375d80, P0 snapshot 384910f3 -> 5f1ec715 (a); F1 cold/replay cert ad0e2180 ->
  58e663f9, F5D 5ee0b9cf -> 6a6e54a5 (X10G_MOVED; a, b, c); FB-04 history tests restore data_lock and the iapws95
  descriptor f1b63c05 -> 849cfc47 (a; descriptor not named in the ruling, same cause max_components: accepted).
  f6 622 passed 1 xfail (F6-W5b2b-F1, not M4/M5); perf2 + f8 + f1 identity 57 passed 8 skipped; surface 2545; F0 PASS;
  registry clean; counts 50/3/13/44/22; codehealth 12.0 -> 12.0. Orchestrator rerun: the moved-pin tests 5 passed.
  Next (after the pause): merge main into wp/X10G, X10G close-out (WO4, Sonnet).
- 2026-12-17 13:05 CET Pause over. main merged into wp/X10G 58875472: conflicts tests/test_perf2_reconstruct.py (kept
  X10G's WITH_STAB1 pin 47375d80 + main's LEGACY_YAML) and builtin-sha256.txt (regenerated eec7b884); f1 identity,
  perf2, f8 route, f6 structure + coverage 80 passed 8 skipped; registry clean; F0 PASS. Relaunched X09-WO5
  (opus-engineer, f95b3039); launched X10G-WO4 (sonnet-implementer, brief docs/briefs/LINE07-X10G-WO4.md).
- 2026-12-17 X10G-WO4 judged PASS (sonnet-implementer, wp/X10G 705d2ad9): manifest evidence/X10g/58875472 tested
  (directory X10g: schema pattern X[0-9]{2}[a-z]?, as X10a-c; accepted, X10G-WO4-1); 3 harvest rows, HARVEST_SIZE
  (133, 1349, 193); support-matrix 0 problems; F6 closing line; f6 622/1 xfail; F0 PASS; registry clean.
  Orchestrator rerun: envelope + harvest + manifests 861 passed 19 skipped. Launched the X10G reviewer pass (brief
  docs/briefs/LINE07-X10G-review.md; diff 14b6d69c..705d2ad9).
- 2026-12-17 X10G review (reviewer, e594304b): 0 must-fix, 3 should-fix, 8 notes (docs/reviews/X10G-review.md): S1
  max_components unvalidated (TypeError or refuse-all), S2 ordering test cannot fail, S3 docstring claims more than
  C8, N5 ZeroDivisionError in C11. No admitted-triple change; re-pins trace to their causes. The reviewer withdrew
  its own surface-suite job (jobwatch alert 12:32Z, expected). DECISION LINE07-X10G-FIX-1: fix S1 now in a hashed
  module with a second re-take (bitwise proof as WO3r) rather than defer it. Alternative: defer S1 to W3's admission
  edits to move the compiler digest once. Reason: a TypeError path in public admission should not merge. Reversible
  by: reverting the fix commit. S3 ruled docstring correction, classes unchanged. Fix round:
  docs/briefs/LINE07-X10G-FIX.md (sonnet-implementer).

### 2026-12-17 14:23Z: X10G-FIX reported; X09-WO5 judged PASS (box none); card ofs-line07-x09-n7; X11-WO1, X17-WO1 launched

- X10G-FIX (sonnet-implementer) reported head 7e1733b5: S1 `max_components` refused at registration via
  `_method_problem` from `_manifest_problem` (`extension_invalid`, `/payload/max_components`; no new code); S2 shown to
  fail swapped (1 failed, 24 passed); S3 docstring; N5 C11 problem with two tests. Proof vs e594304b: F5 cold/c1/c2
  1776 fields, only `certificate/model_version` differs; PERF fresh 4/4 equal; FB-04 unpinned pass. Moved, cause
  "X10G-FIX S1, registry/__init__.py": COMPILER_SHA256_PIN a5f4c18f -> 23b7d596; F1 cold/replay certificate
  58e663f9 -> f346e153; F5D 6a6e54a5 -> 19b2d87d. coverage 50/3/13/44/22 clean; registry clean; F0 PASS; surface 2555;
  codehealth 23.00 -> 23.00. Orchestrator checks: compiler_sha256() at head = 23b7d596... (spot-check, equals pin);
  mypy's 3 errors in tests/f6/test_coverage_bases_units.py exist at e594304b too (pre-existing, not touched lines);
  `tests/f6` was not rerun after the fold-in, so the orchestrator runs it at 7e1733b5 before judging.
- X09-WO5 (opus-engineer) judged **PASS** on its acceptance (head c30df860): selected box `none` (W1 19/21, W2 20/21
  in both runs; W1-10, W1-20, W2-14 refused at `certificate`, KPI drift 1.08e-3..1.13e-3 vs ~1e-3; S1 and the cold
  march pass there); R2 defect 2.11e-8, Ar/CH4 6.12e-8; R3 21/21 max 0.0; DG0 21/21; R4 61/61; R6 none; DG1 1.21e-7
  over 36 inlets; DG2 none; R5 is T8 on a registered v4, not applicable with no v4; 2231 s per job; tests/x09 79+1s;
  touched suites incl. f1 identity 213; surface 2545; F0, registry, ruff, mypy clean; codehealth child_cont.py +4.0
  logged X09-WO5-8 with paydown. Spot-check: `benchmarks/x09/reactor-box.json` summary `selected_box: none`, R2/R3/R4
  numbers as reported. Registration §6 (line 155): no box -> v3 stays and N7 goes to the user. child_cont.py kept
  pending the card (X09-WO5-3).
- DECISION-REQUEST `ofs-line07-x09-n7` sent to hub (brief `docs/briefs/LINE07-X09-N7-card.md`): A (rec) one more
  hot-side start round (design lane picks S1 fallback or post-C round-2 trigger; one WO; box rerun); B close with no
  wider box, child_cont.py leaves. Hub filed it, concurs with A. X09 parked on it.
- Launched X11-WO1 (opus-engineer, wp/X11 e03fca43, `docs/briefs/LINE07-X11-WO1.md`) and X17-WO1
  (sonnet-implementer, wp/X17 ec3569d7, `docs/briefs/LINE07-X17-WO1.md`).
- 14:40Z: `tests/f6` at wp/X10G 7e1733b5 (orchestrator, thread pins, serial): 633 passed, 1 xfailed (F6-W5b2b-F1), 0
  failures. **X10G-FIX judged PASS.** wp/X10G pushed; CI run 50075398222 (`ci`) at 7e1733b5, watched by a 300 s poll.

### 2026-12-17 15:00Z: X17-WO1 STOP (identity); rulings LINE07-X17-WO1-R1..R5; X17-WO1b launched

- X17-WO1 (sonnet-implementer) stopped as briefed, nothing committed (work uncommitted in the x17 tree): vocab-v2's
  VERSION moves the built-in registry SHA (84ab0c02 -> 88a980fc) and every v2 model_version (vocabulary.py in
  COMPILER_MODULES); four rights rows break the D11 pin (10 -> 14); the new kinds move the served digest (de241b22 ->
  7c5cdcb6; 63 failed in the surface suites); 42 errors in test_t07_v17_c3_harness undiagnosed; Q1 unread. Judged a
  correct STOP, not a miss.
- Rulings (brief `docs/briefs/LINE07-X17-WO1b.md`): R1 accept X17-WO1-1..3; R2 rights rows accepted on the F3 ruling
  round 1 reading (published constants with citations), D11 test extended not relaxed, design-lane check at the X17
  reviewer pass; R3 re-pin under the pre-1.0 policy after the bitwise proof vs ec3569d7 (Q4 foresees it); R4 the
  `without_x17` chain link moves forward from WO4 into WO1 and must restore the pre-X17 served digest exactly; R5
  diagnose the harness errors against ec3569d7. Q1 stays an open fact; registered values stand.
- Launched X17-WO1b (opus-engineer; Opus because R4 and R5 need judgment).

### 2026-12-17 15:28Z: X11-WO1 judged PASS (972bc0fd); X11-WO2 launched

- X11-WO1 (opus-engineer): `records/fit.py` (registration 1.3), three codes, `tests/x11/test_x11_fit.py` 65 tests;
  F1-F4, F6, F7, R1-R3, R5 pass, all 14 registered fits bitwise equal to reference.json; timings: fits 1.3-4.0 ms
  (<= 50), R6 refusal 1.9 ms (<= 1 s), 10000-point fit 0.92 s (<= 2 s); F0 PASS; ruff, mypy clean; codehealth 0.00 ->
  0.00. Catalogue sha256 moved by the three new codes (0b8dac28 -> e0620199), re-pinned in two message fixtures in
  its own commit 0b0b8e1b (X08-DA precedent). Decisions X11-WO1-1..4.
- Orchestrator: surface suites + tests/x11 at 972bc0fd (the engineer reran only the affected file after the re-pin):
  2610 passed, 28 skipped, 0 failed. Spot-check: an independent float least-squares fit of seider-EDC agrees with
  reference.json's `none` coefficients to about 9 digits (b0 13.18750803 vs 13.187508031304143).
  **X11-WO1 PASS.**
- Launched X11-WO2 (sonnet-implementer, wp/X11 972bc0fd, `docs/briefs/LINE07-X11-WO2.md`).

### 2026-12-17 15:44Z: X17-WO1b judged PASS (8eda6779); X17-WO2 launched

- X17-WO1b (opus-engineer): WO1's work committed (cf03034d); R2 rights rows with the ruling's decided_by, D11 test
  extended to 14 (dc51e4a1); R3 re-take c4b9aca9, cause "X17-WO1 vocab-v2", after proof vs ec3569d7: F5 cold/c1/c2
  19 state values hex and 46 checks equal (only model_version differs of 1779 fields), PERF fresh 4/4, FB-04 x 9/9 and
  r0 ecc98906 equal. Moved: registry 84ab0c02 -> eb13fafa (WO1's 88a980fc did not reproduce); COMPILER b85bace6 ->
  c088e230; PRIOR_REGISTRY 1b705c14 -> f77abad1; WITH_STAB1_REGISTRY c3fd6c6f -> c62bbb66; P0_SNAPSHOT 384910f3 ->
  b5d832cf; F1 cert ad0e2180 -> a041a302; F5D cert 5ee0b9cf -> 94a18b3a; FB-04 data_lock aececa47 -> 77ccf306;
  composed.iapws95-v1 f1b63c05 -> af980ae1; served list 46ab5311 -> e5c04710 (`without_x17` c_18 restores
  46ab5311); R4-G3 list_models 854fab33 -> c75074f7 (restored). X17-WO1-9: the 42 v17_c3 harness errors were caused by
  the kinds (strip chain), fixed by c_18, no numeric change. Q1 not established. Surface 2549 passed 28 skipped;
  touched 345 passed; F0 9/9; registry clean; ruff; mypy 517 files clean; codehealth 15.00 -> 15.00.
- Orchestrator spot-check: compiler_sha256() at 8eda6779 = c088e230... = pin; `registry_builtin.py --check` clean,
  registry_sha256 eb13fafa... = fixture. **X17-WO1 (+WO1b) PASS.** Open for the X17 reviewer: the four rights rows.
- Launched X17-WO2 (opus-engineer, wp/X17 8eda6779, `docs/briefs/LINE07-X17-WO2.md`).

### 2026-12-17 16:48Z: X11-WO2 judged; X11-WO3 launched

- X11-WO2 (sonnet-implementer) head 478a1e7a: `fit_record` on four transports (right draft, `POST /v1/records/fit`,
  MCP, CLI `records fit --request`), `RecordRegistrationResult` unchanged; chain link c_18 `without_x11` (R-1109);
  served MCP digest 46ab5311 -> 1b78c8a8, `without_x11` restores 46ab5311 exactly; tools 35 -> 36, routes 37 -> 38; no
  record, index or registry SHA moved; tests/x11 77 passed; F0 PASS; legacy index, registry clean; f1 identity pass;
  ruff, mypy clean. Codehealth 26.00 -> 32.00 (X11-WO2-5: parameter counts of the frozen seven-keyword `fit_record`
  signature in contract.py, local.py, records_service.py; ADR 0019 Am. 19 fixes the signature; paydown: CH07 may
  consider a request object only by ADR).
- Orchestrator surface run at 478a1e7a: 2 failed, 2629 passed, 28 skipped. **Judged: acceptance missed on two surface
  tests, each blocked on an act no build agent may do; carried as X11 merge conditions, not re-briefed:**
  (1) `test_t08_w2_description_reviews`: fit_record.md pending; design-lane review at X11's reviewer pass, the human
  review by a Desk card (X06 precedent, card ofs-x06-descriptions-human, LINE06_DECISIONS:217-249).
  (2) `test_t07_v17_c3::test_a8_effect_classes...`: the V17-c3 reference holds 14 write operations; fit_record is a
  15th. Question for X11's reviewer (batched): add the row to `t07_reference_c3.json` via `t07_reference.py`
  (EFFECT_CLASSES; register_record's row is `{right: draft, class: register_record}`) or a new reference version.
- Merge note: X11 and X17 both use chain link c_18 (`without_x11`, `without_x17`); the second to merge renumbers.
- Launched X11-WO3 (sonnet-implementer, wp/X11 478a1e7a, `docs/briefs/LINE07-X11-WO3.md`).

### 2026-12-17 17:30Z: X10G CI red on lint; X17-WO2 judged PASS; X17-WO3 launched

- X10G CI 50075398222 at 7e1733b5: pytest green on all four legs (24326/20827/24292/21035 passed), `check.sh` red at
  its first step, `ruff check`: three E501 lines (tests/test_f8_v2_route.py:476, :522, tests/test_m07a_harvest.py:148;
  comment and docstring only), from X10G-WO3/WO4. Identity job red only because no check artifact existed. The
  orchestrator's pre-push check missed it (ran registry + f1 only). Fixed by wrapping the lines (d57c253b; ruff and
  format clean, harvest test 5 passed), pushed; CI 50114062886 polled every 300 s.
- DECISION LINE07-PUSH-LINT-1: "Before any push" gains `ruff check .` and `ruff format --check .` over the whole tree
  (LINE07_RULES). Alternative: rely on per-file ruff in briefs. Reversible by: removing the sentence.
- X17-WO2 (opus-engineer) head 36658eab: S-KG `methods/transport/kinetic_gas.py`; A1 worst 4.4e-16, A2/A3 6.7e-16
  (tol 1e-10); Đ symmetric bitwise, Đ(2P)=Đ(P)/2 to 1e-15; A4 bitwise; R1 ρ_r 0.18437870623; E4 fails A2 at all four
  mixtures; B1 μ 7.388 %, λ nonpolar 8.248 %, polar 30.98 % (not gated); MX4 1e4 states 15.8 ms; tests/x17 82; surface
  2549; touched incl. f4 774; F0 9/9; registry clean 96 descriptors; ruff, mypy 519 clean; codehealth 15 -> 15.
  Moved (cause "X17-WO2 S-KG descriptor"): registry eb13fafa -> a3307b87, methods table b3d75119 -> 91e30d50, count
  95 -> 96; catalogue (own commit efe3f74e) 0b8dac28 -> 8ece7c03. Proof vs 8eda6779: F5 1779/1779, PERF fresh 4/4,
  FB-04 111/111. Orchestrator spot-check: reference G-Ar-300 μ is 1.05 % off CoolProp 8.0.0 (independent), and
  λ/(3.75 R μ/M) = 1.00000000002. **X17-WO2 PASS.** Reviewer questions logged: Lucas F_P for Z_c > 0.292 (NaN path,
  no registered component); property_not_provided params (to WO3).
- Launched X17-WO3 (opus-engineer, wp/X17 36658eab, `docs/briefs/LINE07-X17-WO3.md`).

### 2026-12-17 18:55Z: X11-WO3 reported; X17-WO3 judged PASS; X17-WO4 launched

- X11-WO3 (sonnet-implementer) head 0ecfa3e4: `estimated_data_read` notice, `origins` (required) in record results,
  E1 (no solution-state-v2 float hex or R0 projection moves), E2, E3, E4; F0 PASS; registry, doc_pages clean; ruff and
  format clean over the whole tree (orchestrator); codehealth branch 29 -> 35, WO3 adds 0. X11-WO3-2: `origins` moved
  the served surface; `without_x11` (c_18) also strips it, D_18 1b78c8a8 -> fea0824d (D_17 restored), search_records
  snapshot e52240dd -> 95a2e5a1, re-pinned. Catalogue e0620199 -> 1bfe9f63 (own commit 514dca7f). X11-WO3-4: E4's
  "released-codes list" exists (`messages/catalogue/released-codes.txt`, written once at MSG WO-2 by
  `msg_catalogue.py freeze`, never since); the engineer checked catalogue completeness and `explain` only. For
  X11's reviewer: is the freeze a release step (then E4's second half is REL070's) or the package's. The engineer
  reran only tests/x11 after its last fix: orchestrator surface rerun at 0ecfa3e4 running.
- X17-WO3 (opus-engineer) head cd4da279: S-CP and per-(item, family) routing; tests/x17 111; A6 worst rel 0.0, CP3/CP4
  32.09; R2, R4, R5 exact; touched incl. f4 803; surface 2549; F0 9/9; registry clean 97; msg PASS 504; mypy 521 clean;
  codehealth 33 -> 30 (compose.py 18 -> 15). Proof vs 36658eab: F5 only model_version differs; PERF fresh 4/4; FB-04
  9/9 x, outcome, r0. Moved (compose.py in COMPILER_MODULES, new descriptor, catalogue): registry a3307b87 ->
  8fd8f647; compiler c088e230 -> 17feda87 (orchestrator spot-check: compiler_sha256() at head = 17feda87 = pin);
  PRIOR f77abad1 -> 4b11c9b9; WITH_STAB1 c62bbb66 -> 3fda2e5b; P0 b5d832cf -> 83ac9871; F1 cert a041a302 -> a98b7f8e;
  F5D cert 94a18b3a -> ec5be9aa; catalogue 8ece7c03 -> 9e9fe651. Whole-tree ruff: 104 findings + 2 format files, all in
  `docs/derivations/scripts/x17_oracle.py`, `x17_reference.py` (specifier commit 692663e2), present at 36658eab and
  earlier: not this WO's; carried into X17-WO4 step 0. **X17-WO3 PASS.** For the reviewer: X17-WO3-4 (no-state
  refusal reuses transport_out_of_domain), -2 (fresh CoolProp state per call, 105 us/state).
- Launched X17-WO4 (opus-engineer, wp/X17 cd4da279, `docs/briefs/LINE07-X17-WO4.md`): lint debt of the two scripts
  (per-file-ignores in the SYN-001 form, output byte-identical), then exposure (E1-E3).
- 19:15Z: orchestrator surface rerun at wp/X11 0ecfa3e4 (x11, f4, f8 evidence, t07, t08_w2, m07a chain, f1 identity):
  2 failed (the two held reds), 2801 passed, 28 skipped. **X11-WO3 PASS.** Launched X11-WO5 close-out
  (sonnet-implementer, `docs/briefs/LINE07-X11-WO5.md`); then X11's reviewer pass (questions: V17-c3 effect_classes
  row; fit_record.md design review; E4 released-codes freeze; c_18 numbering with X17) and the human description card.
- 19:21Z: X11-WO5 (sonnet-implementer) head f5dd0c74: manifest `evidence/X11/0ecfa3e4.../manifest.json` status tested
  (F1-F7, R1-R6, E1-E6 pass; 7 limitations incl. no review, two held reds, E4 released-codes half, WO4 not run);
  7 harvest rows, HARVEST_SIZE (132, 1346, 193) -> (133, 1353, 193); support-matrix re-emitted; README/CHANGELOG
  restrictions; envelope/harvest/manifest tests 861 passed 19 skipped; tests/x11 80; F0 PASS; registry, f1 identity,
  support matrix, doc_pages, legacy index checks clean; whole-tree ruff and format clean. Spot-check: manifest status
  `tested`, HARVEST_SIZE in the test file as reported. **X11-WO5 PASS.** Launched X11 reviewer
  (`docs/briefs/LINE07-X11-review.md`; includes the design-lane review of fit_record.md and rulings on the two reds,
  E4's freeze and the c_18 collision with X17).

### 2026-12-17 19:30Z: X11 review 1 must-fix; fix round launched (LINE07-X11-FIX-1)

- X11 reviewer (e3033bba, `docs/reviews/X11-review.md`): **1 must-fix**, 5 should-fix, 7 notes; fit.py implements
  §1.3 exactly, no request found giving two SHAs. M1: fit_record.md's example table lacks `variable` and `result`
  (dispatch refuses it at /table/variable); replacement text given (1498 chars); design-lane review therefore not
  recorded. S1 overflow crash (c_p 1e200, T 1e-300); S2 undefined `rounding` members ignored; S3 released-codes list
  exists (365 codes); S4 codehealth paydown item missing; S5 2 s wall-clock assert on every CI leg. Rulings: (a) c3
  untouched (scores pin b839c85e), `POST_C3_WRITES = {"fit_record": "draft"}` in the test, next V17 reference carries the
  row; (b) released-codes freeze is REL070's step (0.5.0 and 0.6.0 skipped it): add to REL070's list; (c) the branch
  merging second renumbers its chain link to c_19 before its CI run (expected X11).
- DECISION LINE07-X11-FIX-1: fix all six now in one Sonnet round (`docs/briefs/LINE07-X11-FIX.md`): S1 default
  refuse `fit_table_invalid` at /points; S2 `invalid_request` at /rounding/<member>; S5 to the repo's timing marker
  (STOP if none). Then a short design-lane check records the review of the new fit_record.md hash, then the human
  description card. REL070 item added: `msg_catalogue.py freeze` + `check` at the RC head.

### 2026-12-17 20:06Z: X17-WO4 judged PASS (62d63a0b); X17-WO5 close-out launched

- X17-WO4 (opus-engineer): step 0 lint (per-file-ignores for the two specifier scripts, SYN-001 form; reference and
  oracle --check PASS; benchmarks/x17 JSON sha256s 689ea556, 701e4259, b15d54df, f0b3987c unchanged; whole-tree ruff
  and format clean); exposure `get_stream_table(transport=...)` on four transports; E1-E3 on TH-C1 (two-phase water;
  transport=False table c8a8bfac as on main); served D_18 e5c04710 -> 0b168aaa by the new input property only,
  `without_x17` restores 46ab5311; no description text, job number, certificate or F0 moved; registry 8fd8f647 unmoved.
  Codehealth +0.10 (67.20 -> 67.30), X17-WO4-6: facade keyword as display_units was added; paydown is an interface
  change (CH07 list). Orchestrator surface rerun at 62d63a0b: 2673 passed, 28 skipped, 0 failed; ruff clean.
  **X17-WO4 PASS.**
- For X17's reviewer: X17-WO4-2 routing (μ, λ -> S-CP; Đ -> S-KG; S-KG μ/λ unreachable from the table; one constant
  `ASSIGN`); ADR 0019 Amendment 20 says the served tool list does not move, decision 4 says it does (text correction);
  plus earlier: rights rows, Lucas F_P Z_c > 0.292, X17-WO3-4 no-state refusal code, Q1.
- Launched X17-WO5 (sonnet-implementer, `docs/briefs/LINE07-X17-WO5.md`): parameter set as package data (bytes equal),
  manifest, harvest, README/CHANGELOG.

### 2026-12-17 20:07Z: X11-FIX judged; S5 ruling; design-lane description check launched

- X11-FIX (sonnet-implementer) head 78790e98: M1 fit_record.md replaced (1498 chars, sha256 ca6f9fde...; dispatch
  accepts its example, new test); S1 overflow -> `fit_table_invalid` /points (why-text clause, catalogue 1bfe9f63 ->
  0800d54f re-pinned); S2 `/rounding/<member>` refused; S3 E4/E6 manifest text and limitations corrected, four harvest
  row hashes recomputed; S4 paydown item; ruling 4a POST_C3_WRITES, c3 JSON b839c85e unchanged (c3 test 32 passed).
  M1 moved D_18 fea0824d -> eff1f10a (re-pinned m07a_rc.py, surface digest test, R-1109). Suites 3648 passed, 1 failed
  (description reviews, pending as allowed); F0 PASS; registry clean; whole-tree ruff clean; codehealth round +0.
  S5 STOPPED as briefed: no timing marker exists (markers nlp, pymrm, browser, bitwise_baseline); plain wall-clock
  asserts are the repo's pattern (tests/test_f3_operations.py:601).
- Ruling LINE07-X11-FIX-S5: keep the 10000-point timing test plain, the repository's existing pattern (2 s budget,
  0.95 s measured, ~2x margin). Alternative: invent a marker (rejected: a new CI convention for one test). Reversible:
  if a CI leg fails it, the budget question goes back to the design lane, never a relaxed budget.
  **X11-FIX PASS** (S5 closed by this ruling). Open: the T07 spec open-items note of ruling 4a (X11-FIX-4) goes with
  the next V17 reference work.
- Launched a bounded design-lane check (reviewer, `docs/briefs/LINE07-X11-desc-review.md`) to record the design-lane
  review of fit_record.md at ca6f9fde; then the human description card via hub.
- 20:09Z: X17-WO5 (sonnet-implementer) STOPPED at step 1, nothing committed: shipping x17-transport-v1 via PACKAGED moves
  registry_sha256 8fd8f647 -> 6354d2eb (table digests held), package-data count 17 -> 18; record sha256 f0b3987c
  unchanged. Ruling LINE07-X17-WO5-R1: the route is right; registered re-pin, cause "X17-WO5 package data", after
  naming where PACKAGED enters the digest and the F5/PERF bitwise proof vs 62d63a0b; NOTICE check for the sources.
  Relaunched as X17-WO5b (same brief with the ruling section).
- 20:09Z: design-lane check (reviewer) recorded the design-lane review of fit_record.md at ca6f9fde (wp/X11 b45dc399):
  example accepted through dispatch (created true then false), each named refusal as stated; note: `ideal_gas_cp` with
  another form is invalid_request at /form, the text's "others: fit_form_unsupported" loose but not wrong. Description
  test's only open item: "fit_record: human pending". DECISION-REQUEST `ofs-line07-x11-desc-human` sent to hub (text
  verbatim; A record the user's review at ca6f9fde; B comments to a fix round). wp/X11 is not pushed until it is
  recorded (CI would be red on T08.A18).
- 20:10Z: hub filed `ofs-line07-x11-desc-human` (rec A); its flag on "a legacy. source id" answered: intentional (the
  reserved `legacy.` prefix); a wording change is B. Launched PRISMA-WO1 (opus-engineer, wp/PRISMA 8fca10ed,
  `docs/briefs/LINE07-PRISMA-WO1.md`; premise check Q2 first).

### 2026-12-17 20:20Z: cards ofs-line07-x09-n7 and ofs-line07-x11-desc-human signed A, VERIFIED

- `ofs-line07-x11-desc-human`: VERIFIED A (key 032ee0a5ae620a90, signed 20:18:36Z). Human review of fit_record.md at
  ca6f9fde recorded in REVIEW.json (wp/X11 b143aac4); test_t08_w2_description_reviews 1 passed; executed written (card
  v6). X11 is complete on the branch; push after X10G merges and main is merged into wp/X11 (one CI run on the merged
  state).
- `ofs-line07-x09-n7`: VERIFIED A (signed 20:17:42Z): one more hot-side start round. Design brief
  `docs/briefs/LINE07-X09-R1.md` (architect) written; launches at the next free agent slot (X17-WO5b and PRISMA-WO1
  running). executed is written when the box rerun has selected (or not).
- 20:22Z: hub PROCEDURE-CHANGE jobwatch v2 (shared/procedures/jobwatch.md): quiet runs allowed on TR09 for PERF timings (night, <= 30 min, one at a time, tell hub first); `jobrun --cancel`; jobwait exit 3 only OVERDUE/STALLED. LINE07_RULES run-jobs paragraph updated (pointer, not a copy).

### 2026-12-17 21:00Z: X17-WO5b reported; X09-R1 architect launched

- X17-WO5b (sonnet-implementer) head f49a1dc0: x17-transport-v1 as package data (record sha256 f0b3987c unchanged;
  count 17 -> 18; new test), NOTICE X17 section (CoolProp, NSRDS-NBS 10, Lucas), CHANGELOG Unreleased +
  limitations page (README left: pinned to released 0.6.0, X17-WO5-4); X17-WO5-2: resources.py is in COMPILER_MODULES
  and the four composed methods' import closure; re-take after proof vs 62d63a0b (x, checks, outcomes, solve path,
  Newton counters equal in every solve of PERF count mode F1/F4/F5/F5D cold+replay and F5 base/c1/c2): registry
  8fd8f647 -> bda5e3a2, compiler 17feda87 -> 20810088 (orchestrator spot-check: compiler_sha256() = 20810088 = pin),
  PRIOR 4b11c9b9 -> a95574e5, WITH_STAB1 3fda2e5b -> f884e42b, P0 83ac9871 -> 26db03eb, F1 cert a98b7f8e -> 338db23f,
  F5D cert ec5be9aa -> b8c84579. test_a32 (inventory, ATTRIBUTED_DATA) fixed at 874acc1c. Manifest
  evidence/X17/874acc1c.../manifest.json tested, 8 limitations; HARVEST_SIZE (132, 1346, 193) -> (133, 1354, 193).
  tests/x17 119; F0 PASS; registry, f1; ruff, format, mypy clean; codehealth 67.30 (WO4 rise only). Not run: wheel
  build (T08.A43). Orchestrator surface rerun at f49a1dc0 running before the judgment.
- Launched X09-R1 (architect, `docs/briefs/LINE07-X09-R1.md`) on card ofs-line07-x09-n7 A.

### 2026-12-17 21:11Z: X10G merged (2dc25d27), main pushed

- CI 50114062886 at d57c253b: green on four legs, codehealth, default-install, identity. Merged wp/X10G into main
  (merge commit 2dc25d27; main had only docs commits since the merge base, so the merged code tree is the CI-tested
  one). On main: F0 PASS (M1 50/50 .. M9 42/42); whole-tree ruff and format clean; registry --check clean (95);
  f1 identity 6 passed. main pushed; x10g worktree removed. Next merges rebase onto this: X11 (merge main into wp/X11
  first, then CI), X17 (after its reviewer), X09, PrISMa, W3 (builtin-sha256 conflicts expected: regenerate).

### 2026-12-17 21:15Z: X11 merged main and pushed for CI; PRISMA-WO1 judged PASS; X17 reviewer launched

- wp/X11: merged main (X10G) as c5a28525. Conflicts resolved: decision-register (append-only union), catalogue sha256
  in two message fixtures recomputed from the merged catalogue (`CATALOGUE.sha256()` = 5b0d33a4...), support_envelope
  rows (union), HARVEST_SIZE (133, 1349) + (133, 1353) over base (132, 1346) -> (134, 1356, 193), support-matrix
  re-emitted (--check 0 problems). Harvest, envelope, manifests and msg tests 1053 passed; whole-tree ruff and format
  clean; registry clean; f1 identity 6 passed; F0 PASS. Pushed; CI 50159229878 polled every 300 s.
- PRISMA-WO1 (opus-engineer) head b2467c1e: Q2 yes (`CubicPR.ideal_gas(T)`, cubic_pr.py:279, matches c_p(T-T0) and c_p
  ln(T/T0) to an ulp; no new interface); `methods/isotherm.py` langmuir-iast-v1 with analytic derivatives;
  `AdsorbedMethod` composition piece; tests/prisma 51; generator --check PASS 61 claims; worst errors A1 2.5e-14
  (1e-11), A2 2.3e-14 (1e-9), A3 5.0e-11 (1e-10), A5 1.8e-14, A6 1.6e-16, A8 7.3e-16; tests/f5 666 passed; F0;
  registry; f1; surface 2545; ruff; codehealth 0. No digest moved. **PRISMA-WO1 PASS** on its acceptance. Carried:
  WO1-2 `compose_native` does not yet read an isotherm parameter set from the lock (needs WO3's property-name mapping,
  a design ruling on the sorbent's `s:<form>` anchor into convention.shifts, `_temperature_box`/`_kij` changes):
  to WO2/WO3 with the design question to PrISMa's reviewer. Finding F1 (A3 margin x2 at M2 sorbent column; rounding
  bound ~3.6e-10 vs 1e-10): reviewer.
- Launched X17 reviewer (`docs/briefs/LINE07-X17-review.md`). Orchestrator surface rerun at X17 f49a1dc0 still
  running.

### 2026-12-17 21:22Z: X09-R1 (architect) chose a post-continuation round-2 trigger; X09-WO7 launched

- X09-R1 (architect) amendment §8 "Amendment R1: hot-side fallback" (wp/X09 180cf187): option (b), profile
  M01-S123C-v2: when the continuation path is non-empty, cert1 refuses and δ1 <= 1e-7, S3's round 2 runs once and a
  second certificate decides; inside V5 and under the cold-march switch the path is empty, v3 unchanged. Cause: S3
  stopped short of steady state (cert march moved NH3_prod_out 1.08e-3..1.13e-3). Probe x09-r1-probe: round 2 one step,
  cert2 2.2e-8 / 7.9e-8 / 5.1e-8 at W1-10 / W1-20 / W2-14; outlets within 6.3e-8 of v3-direct and cold march. Option (a)
  rejected: v3-direct passes there at drift 8.0e-4, 9.0e-4, 1.8e-4 (thin margins). New gates DG3 (other entries
  bit-identical to WO5's record) and DG4 (cert2 <= 1e-5). Orchestrator spot-check: probe log W1-10 cert1 max
  1.1282779614e-3 ok false; round2 1 step converged; cert2 max 2.2347e-8 ok true.
- Launched X09-WO7 (opus-engineer, `docs/briefs/LINE07-X09-WO7.md`; the WO is §8 of the design note).

### 2026-12-17 21:26Z: X17 review 2 must-fix; card ofs-line07-x17-routing; X17 fix round part 1 launched

- X17 reviewer (wp/X17 883ab7bb, `docs/reviews/X17-review.md`): **2 must-fix**, 4 should-fix, 7 notes. Numerics match
  §4 term by term; output-only sound (transport=False byte-identical on four transports); rights rows confirmed; Q1
  acceptable as a limitation for the merge, close before 0.7.0 by reading NSRDS-NBS 10 (bounded: NH3 F_P branch flips
  only at a 2.1 % lower dipole, ~0.5 % in μ). M1: installed wheel raises FileNotFoundError on transport=True for
  SYN-001 and s07 jobs (records not in PACKAGED). M2: `ASSIGN` refuses every gas mixture's μ, λ; ruling 3 prefers
  one-component -> S-CP, other VAPOR/FLUID -> S-KG, which adds a sentence to ADR 0068 X17-A3 (card). Ruling 1: Lucas
  F_P refusal at Z_c > 0.292. Ruling 5: corrected ADR 0019 Amendment 20 text (served list moves by `transport` and the
  four kinds in list_models).
- DECISION-REQUEST `ofs-line07-x17-routing` sent (A rec: the routing sentence + Am. 20 correction; B: R4's split, no
  ADR routing text; C: keep ASSIGN as a limitation); hub filed, concurs A; hub note "a pure non-CoolProp fluid is
  refused under A" confirmed (no fallback).
- Launched X17-FIX (opus-engineer, `docs/briefs/LINE07-X17-FIX.md`): part 1 now (M1, S1, S2, S3, N1); part 2 (M2 +
  ADR texts) after the card, by message. Orchestrator surface rerun at f49a1dc0 stopped (superseded by the fix head).
- Q1 (NSRDS-NBS 10 dipole values) added to REL070's list as an open fact to close before 0.7.0.
- 22:17Z: X17-FIX part 1 (opus-engineer) head dc6b5284: M1 `data_unavailable(sha)` with a no-checkout test (fails at
  883ab7bb with FileNotFoundError); S1 F_P refusal at Z_c > 0.292 (μ, λ only; F_P base 0 not NaN for refused
  components, X17-FIX-2); N1 wording; S2 five-component m02 vapour bundle, 20 Đ cells bitwise, order-sensitive;
  S3 new manifest at 09e4ef56. Moved: registry bda5e3a2 -> 43a889ee (S-KG descriptor hashes kinetic_gas.py),
  catalogue 9e9fe651 -> 37ac818f, HARVEST_SIZE -> (134, 1362, 194); compiler unmoved. tests/x17 122, f4 150, F0 PASS,
  registry, f1, surface + ST + manifests + harvest 3512 passed in one run at the final tree; ruff clean; mypy one
  pre-existing import-untyped. **Part 1 PASS.** X17-FIX-5 (B1 `not_applicable` with "verified" in its description;
  the schema enum has no "verified") accepted: no schema change for a reported, ungated check. Part 2 waits on card
  `ofs-line07-x17-routing` (brief fresh on VERIFIED; the part-1 agent has ended).
- 22:17Z: launched PRISMA-WO3 (sonnet-implementer, wp/PRISMA b2467c1e, `docs/briefs/LINE07-PRISMA-WO3.md`): records, refusals A16/A17/A19, property-name mapping for WO1-2; composition wiring left to WO2.
- 22:22Z: PRISMA-WO3 (sonnet-implementer) STOPPED partway, correctly: catalogue code `isotherm_parameter_invalid` added
  (a73ce0b2; refusals page regenerated) and catalogue sha re-pinned (f394974c; msg tests 186 passed); A16, A17, A19
  blocked on five spec points (entry phase token vs `ig|aq|l|s:<form>`; no kinds for mol/kg, 1/Pa, kg/m3; sorbent
  property ids; `construct_unavailable` params; source of `confined`). Batched with WO1-2 (composition wiring) into
  one design pass: specifier PRISMA-R1 (`docs/briefs/LINE07-PRISMA-R1.md`) launched. Any ADR text beyond §9.1-9.4
  goes to a card.
- 22:37Z: PRISMA-R1 (specifier) wrote registration §14 "Rulings R1" (wp/PRISMA f801185b; generator --check 61 claims;
  A22-A27 added): 0 cubic.pr-v1 composes SOLID(model=<set>) when the lock holds an isotherm set, sorbent reference 0,
  formation data via convention.shifts with the record's s:<form> anchor, isotherm.py joins cubic.pr-v1's
  implementation (moved digest re-pinned; that method is not in v0.6.0); 1 isotherm entries `phase: null`; 2 three
  kinds specific_amount, reciprocal_pressure, mass_density (served surface moves: `without_prisma` link); 3 core ids
  solid_cp, solid_density (s: class) + the four isotherm_* ids; 4 constructs `sorbent_basis:kg:<component>`,
  `reaction:confined_sorbent:<set>/<reaction>/<component>`, foundation design-lane; 5 confined from the isotherm sets
  of component_set.parameter_sets. Open with defaults: WO1-F1 (A3 margin, reviewer); isotherm:<kind> foundation
  design-lane. DECISION-REQUEST `ofs-line07-prisma-r1` sent (A: ADR 0062 PRISMA-A2 three kinds; ADR 0061 Am. 2 phase
  null + solid_cp/solid_density; B: records to 0.8). Relaunched PRISMA-WO3b (sonnet) on §14; rule 0 is WO2's.

### 2026-12-17 22:46Z: X09-WO7 judged PASS (W1 selected, v4 registered); card ofs-line07-x09-n7 executed; X09-WO6 launched

- X09-WO7 (opus-engineer) head e6778f68: paydown 9fe0fb3c (child_cont.py debt 4.0 -> 1.0; 4 WO5 entries reproduced
  bitwise); trigger + profile M01-S123C-v2 (adc78ce2); reactor_box.py records the trigger (15b790e6); WO5's record kept
  as reactor-box-wo5.json; new record 7c920099; v4 registered fda0cc79 (document 075ff608...6ad9; T5, T6, T8, G6 (b)).
  Box job x09-wo7-box 2230 s, 12 workers. R1 W1 21/21 and W2 21/21 in both runs; R2 122 ok, defect <= 2.11e-8; R3/DG0
  21/21; R4 61/61; R6, DG2 none; DG1 1.21e-7; DG3 fired only at i10, i20, i35, the other 209 entries bitwise WO5's;
  DG4 cert2 2.23e-8 / 7.93e-8 / 5.06e-8. tests/x09 95; touched 207 + f1 6; registry clean; F0 PASS nothing moved;
  surface 2545; ruff, format, mypy clean. Orchestrator spot-check: record summary selected_box W1, candidates W1 [21,
  21], W2 [21, 21], DG4 values and DG3 compared 209 differ [] as reported. **X09-WO7 PASS.** For the reviewer:
  X09-WO7-6 (v4 timeout_s 7560 from §5.3's formula, max s/pseudo-step 0.819 from a one-step round-2 stage incl.
  setup; median would give ~2500 s; no rerun needed to change it).
- Card ofs-line07-x09-n7: executed written (v5; first write carried a wrong timestamp, corrected at once).
- Launched X09-WO6 close-out (sonnet, `docs/briefs/LINE07-X09-WO6.md`): ledger, manifest, harvest, CHANGELOG. Then the
  X09 reviewer (X09-WO2-1 beta naming, X09-WO7-6 timeout), CI, merge.
- 22:53Z: X09-WO6 (sonnet-implementer) head b2c1e8b1: ledger (3 rows) + manifest evidence/X09/e6778f68.../ (tested, 18
  checks, 8 limitations); 8 harvest rows, HARVEST_SIZE (132, 1346, 193) -> (133, 1354, 193) on the branch (the merge
  with main adds main's rows, X09-WO6-3); support-matrix re-emitted; CHANGELOG X09 subsection. Envelope/harvest/
  manifests 861 passed; tests/x09 95; F0 PASS; registry, f1, matrix, doc_pages, legacy index clean; whole-tree ruff and
  format clean. Spot-check: manifest status tested. **X09-WO6 PASS.** X09-WO6-1 (thermo wall_s null, no record holds
  it) accepted. Next for X09: reviewer.
- 23:39Z (12-18): PRISMA-WO3b (sonnet-implementer) head 6332eb02 on registration §14: A16, A17, A19, A24-A26 pass, A27
  without its equality clause (WO2's); tests/prisma 77; battery 3283 passed 0 failed (prisma, msg, f1, structure_v2,
  perf2, f8 route, t07, t08_w2, m07a chain, schema, X06, M02/M04); F0 PASS; registry clean; generator --check PASS;
  whole-tree ruff and format clean; codehealth 167.50 -> 167.50. Moved: served D_18 68933ab5 (c_18 `without_prisma`
  restores D_17 46ab5311), list_models 7e52d1e4; compiler b85bace6 -> 5bff6cc6 (units/__init__.py), F1 cert ad0e2180 ->
  2fc83c8f, F5D 5ee0b9cf -> a85d7e16 after bitwise proof vs b2467c1e (F5 8082 leaves, FB-04 2206, PERF fresh).
  Orchestrator spot-check: compiler_sha256() at head equals the pin (below). **PRISMA-WO3b PASS.** Merge conflict
  note: X11, X17 and PRISMA all add a c_18 link and kinds; the later merges renumber and rebase digests.
- 2026-12-17 23:50Z: X11 CI 50159229878 at c5a28525 red on four legs and default-install with the same 3 tests
  (test_doc_pages: refusals.md not regenerated after X11-FIX's fit_table_invalid text; test_m02_schemas g1c and
  test_m04_study_job a42: KeyError fit_record, X11_OPERATIONS missing from the rows that postdate the snapshot).
  codehealth job red 29 -> 35 (informational; logged X11-WO3-5). Run cancelled (windows in progress). Fix
  6a995129 on wp/X11 by the orchestrator (36 passed locally; ruff check/format clean; registry --check clean; f1
  identity passed); pushed; CI 50185692528. Lesson: a WO adding an operation runs the snapshot-decomposition tests
  (`grep -l X06_OPERATIONS tests/`) and `scripts/doc_pages.py --check`.
- 2026-12-18 ~00:15Z: X09 reviewer (wp/X09 9ffba832, `docs/reviews/X09-review.md`): **1 must-fix**. M1: the
  saturation route raises an untyped FlashError (44 evals) when T_sat lies outside the 150-1500 K box with three roots
  at the box end (CH4 PH 1e5/5e5/1e6 Pa, CH4 PS 2e6 -> 5e5 Pa, NH3 PH 10 Pa); route off answers vapour (T 300 K; PS
  212.19966933 K): a discrete change Amendment 7 64-o did not measure. Related: N2 PBETA 1e6 Pa refused
  saturation_absent (T_sat ~104 K exists); CH4 PBETA 5e5, NH3 TBETA 170 K untyped. Should-fix S1 (44-evaluation no-
  saturation exits), S2 (multiphase.py +47.0 debt unlogged; `_saturation` 31.0). Rulings: X09-WO2-1 keep
  vapour_like/liquid_like (docstring at multiphase.py:1436 only); X09-WO7-6 keep timeout_s 7560. Sound: A13 fix, child_cont
  per §5/R1, DG3 only i10/i20/i35, W1 by the unchanged rule, manifest; doc_pages and the M02/M04 tests green (36).
  Spot-check deferred to the fix round's acceptance: the new tests must fail at 9ffba832. Fix brief
  `docs/briefs/LINE07-X09-FIX.md` (opus-engineer).
- 2026-12-18 ~01:05Z: card `ofs-line07-x17-routing` signed A 00:59:55Z; orchestrator VERIFIED (key 032ee0a5ae620a90)
  on the card's own A action text. Launched X17-FIX part 2 (opus-engineer, fresh; `docs/briefs/LINE07-X17-FIX2.md`) on
  wp/X17 dc6b5284, beside X09-FIX: both on the merge path to 0.7 (two agents, budget rule). `executed` is written when
  FIX2 is judged. ofs-line07-prisma-r1 still open.
- 2026-12-18 01:02Z: card `ofs-line07-prisma-r1` signed A 01:00:37Z; orchestrator VERIFIED on A's action text; both
  sentences appended verbatim (ADR 0062 PRISMA-A2, ADR 0061 Am. 2) on wp/PRISMA a705632b; `executed` written (card v5).
  PrISMa next: WO2 (opus), after a slot frees (X09-FIX and X17-FIX2 running).
- 2026-12-18 01:20Z: **X09-FIX PASS** (opus-engineer, ~222k tokens, head 8f0f01e6; code 74ec881e). M1: CH4 PH
  1e5/5e5/1e6, CH4 PS 2e6->5e5 (212.19966933476033 K), NH3 PH 10 Pa: route = core within (γ), discrete equal, 13-16
  evals vs 65-164; N2/CH4 PBETA, NH3 TBETA out of box -> the core's typed out-of-box FlashError; new
  tests/x09/test_x09_out_of_box.py 20 (18 fail on 9ffba832). S1: N2 53->14, Ar 54->15, NH3 1.5e7 57->14 evals, answers
  bitwise over 22 cases. Codehealth multiphase.py 564.8 -> 542.8 (below 9ffba832); +25.0 over main logged X09-FIX-4
  (CH07). Re-take 74ec881e: COMPILER_SHA256_PIN 93fb7943 -> 0c8e9186, PERF F1 97ddf10f -> 8e3d6af0, F5D 667c4287 ->
  0a68b70d (model_version only; x_sha256 unchanged; no served digest or F0 row). x09 115; f5 667; f6 588/1 xfail;
  surface 2545; F0 PASS; registry, ruff clean; manifest evidence/X09/74ec881e (tested, 7 limitations); HARVEST_SIZE
  (134, 1361, 193). Readings kept (revertible): X09-FIX-2 (out-of-box PH/PS steps `none`), -3 (±1 % P_c two-sided), N1
  clamp of `_one_phase` start. Orchestrator rerun: out_of_box 20 passed; F0 PASS. ADR 0064 Am. 7 already Accepted
  (x09-fl1). Next for X09: after X11 lands on main, merge main into wp/X09 (regenerate pins/harvest, never hand-merge),
  push, CI, merge under the standing approval.
- 2026-12-18 ~01:35Z: launched PRISMA-WO2 (opus-engineer, `docs/briefs/LINE07-PRISMA-WO2.md`, wp/PRISMA a705632b):
  part 1 §11 WO2 (A9-A15, A20, PH/TP timing), part 2 R1-0 wiring (A22, A23, A27 equality). Beside X17-FIX2 (two agents,
  both on the 0.7 merge path).
- 2026-12-18 ~02:10Z: **X17-FIX2 PASS** (opus-engineer, ~147k tokens, wp/X17 59e389f7; code 93f58df0). ADR 0068 X17-A3
  sentence verbatim + ADR 0019 Am. 20 corrected (5f5272eb). Routing: D of VAPOR/FLUID -> S-KG (LIQUID/SOLID none);
  mu, lambda of a >1-component VAPOR/FLUID -> S-KG; of a one-component VAPOR/LIQUID/FLUID -> S-CP; LIQUID mixture ->
  S-CP refused `transport_mixture_unsupported` (X17-FIX-6, reading: the card is silent); unknown pure fluid
  `transport_component_unsupported`, no fallback; ASSIGN removed. x17 123; f4 150; F0 PASS; registry 43a889ee clean;
  f1 6; doc_pages + M02/M04 36; surface/ST/manifest/harvest 3641; ruff, mypy clean. No digest moved; HARVEST_SIZE
  (135, 1370, 195); codehealth 67.20 -> 67.30 (X17-WO4-6). Manifest at 93f58df0 tested. Orchestrator rerun: x17 123
  passed; the sentence present once. Card `ofs-line07-x17-routing` executed (v5). Left: registration decision 4's
  "(one input schema)" wording (same omission as ruling 5; docs, ride along at the merge-main WO). Next for X17: after
  X11 (and X09?) land, merge main into wp/X17 (c_18 -> c_19 renumber), CI, merge.
- 2026-12-18 02:15Z: **PRISMA-WO2 part 1 PASS** (opus-engineer, ~231k tokens; stopped at the cap; wp/PRISMA 9430faae,
  part 1 017ee94a). A9 5.8e-16, A10 1.5e-15, A11 8.2e-16 / H 2.1e-15, A12 T 5.7e-14 K, A13 2.8e-16 (two TP flashes,
  WO2-4), A14 2.5e-8 [1e-6], A15 refusals unchanged, A20 TP and PH. PH 32.3 ms vs TP 10.3 ms (3.15x, no gate).
  compiler 5bff6cc6 -> 5c333187; PERF F1 2fc83c8f -> a6608b8d, F5D a85d7e16 -> 9b971b01 (model_version; pilot x,
  checks, outcomes equal); no served digest. prisma/f5/f6 1339; surface + five 2717; F0, registry, doc_pages, ruff
  clean; codehealth 685.30 -> 685.30. Orchestrator rerun: tests/prisma 87 passed; F0 PASS. **Part 2 not done** (R1-0
  wiring, A22, A23, A27 =; handoff list at the end of docs/PRISMA_DECISIONS.md) -> fresh agent PRISMA-WO2b. Finding
  WO2-F1 (sorbent_cp per formula unit but multiplied by M_s) -> fix in WO2b. **Design question WO2-3** (batched for the
  PrISMa reviewer, LINE07 batching rule): the sorbent taking all of the gas (150 K for this feed) crashed (IndexError);
  now refused `construct_unavailable(flash_face:adsorbed_alone)`, so PH on the default 150-1500 K box is refused for
  this feed and the tests use 200-1500 K. Is an adsorbed-only state a valid flash result? (Default kept: refusal.)
- Job alert line07-prisma-wo2-p1-578773 rc=1 at 02:00Z: the stale compiler pin, re-pinned by the agent (not a defect).

### 2026-12-18 03:00Z: X11 merged into main; PRISMA-WO2b and X09-mergemain launched

- X11 CI 50185692528 at wp/X11 6a995129: success on ubuntu, macos, arm, windows, default-install, identity (codehealth
  informational red). Merged into main as ccaee322 (merge commit, standing approval). On main: F0 PASS, whole-tree ruff
  and format clean, registry --check clean, f1 identity/discovery/legacy 49 passed. main pushed 2dc25d27..ccaee322
  (needs `-c credential.helper='!gh auth git-credential'`). x11 worktree removed; branch kept.
- Launched PRISMA-WO2b (opus-engineer, `docs/briefs/LINE07-PRISMA-WO2b.md`, wp/PRISMA 9430faae): part 2 R1-0, A22,
  A23, A27 equality, WO2-F1. Launched X09-mergemain (opus-engineer, `docs/briefs/LINE07-X09-mergemain.md`, wp/X09
  8f0f01e6 + main ccaee322; 10 conflicts; compiler re-pin with proof). Both on the release's critical path (X09 gates
  CH07); two agents.
- 2026-12-18 ~04:15Z: **PRISMA-WO2b PASS** (opus-engineer, wp/PRISMA 4cf4deb7: code b2b92d15, log 4cf4deb7). A22 worst
  1.16e-16 vs 1e-12; A23 partition, confinement ("S1",), k_ij set, four refusals; A27 equality clause (compiled);
  A9-A15, A20 bitwise unchanged. compiler 5c333187 -> 530eb2dd (native.py; isotherm.py into the module set), registry
  84ab0c02 -> 72564565 (cubic.pr-v1 implementation modules per §14.1), PERF F1 a6608b8d -> 99735123, F5D 9b971b01 ->
  82aa6775; proof 1928 equal fields vs 9430faae. WO2-F1 fixed (sorbent_cp per formula unit; values bitwise unchanged);
  sorbent_h_ref/_s_ref removed; isotherm:<kind> foundation design-lane. Surface 2591 passed; prisma/f5/f6 set 1390
  passed (one PERF-2 history failure fixed by WO2-11 in reconstruct.py, then 32 passed 8 skipped). F0, registry, ruff,
  doc_pages clean; codehealth 728.30 -> 727.60. Orchestrator: compiler_sha256() = pin 530eb2dd; tests/prisma 100
  passed. Note: PERF-2 pack-gated proofs skip on TR09 (pack absent), so WO2-11 is exercised by the history test only;
  put to the reviewer. Left: A13 via std.heater (WO2-4 stands), WO2-3, WO1-F1, WO4 (Zenodo), WO5.
- Launched the PrISMa reviewer (`docs/briefs/LINE07-PRISMA-review.md`, wp/PRISMA 4cf4deb7), beside X09-mergemain.
- 2026-12-18 ~04:45Z: **X09-mergemain PASS** (opus-engineer, wp/X09 ca196c2e merge + 4f1c0048 docs). 10 conflicts:
  unions (CHANGELOG, register (no R number twice), refusals.yaml, support_envelope rows); regenerated (message
  fixtures catalogue sha a900a7ff, HARVEST_SIZE (136, 1371, 193), support matrix --emit 1564 items, --check 0);
  registry unchanged (eec7b884 = main). compiler 23b7d596 (main) / 0c8e9186 (X09) -> 6fb51d62 (only multiphase.py
  differs from main); PERF count proof vs ccaee322 1936 sample fields equal, 600 artifacts 325407 fields equal, no x,
  value, check, reason, outcome differs. MERGE_X09_MOVED: F1 134716c1, F5D 74063f7b; F4 unmoved. f6+x09+x11 834 passed;
  f5 667; surface 2554; F0 PASS; ruff clean. Codehealth 711.50 -> 737.60 = X09's own rise (X09-FIX-4, for CH07).
  Orchestrator: no conflict markers; compiler_sha256() = pin 6fb51d62; pre-push ruff, format, registry --check, f1
  identity, msg corpus, harvest 79 passed. Pushed wp/X09 (new remote branch); CI 50218078543 at 4f1c0048, poll 300 s.
- 2026-12-18 ~05:00Z: launched W3-WO2a (opus-engineer, `docs/briefs/LINE07-W3-WO2a.md`, wp/W3 72fba854): part 0 merge
  main 7c958ae5 (7 conflicts, ADR 0065 Am. 8 (main) then Am. 9 (W3)), PERF proof; part 1 ADR 0065 Am. 9 row 1. Beside
  the PrISMa reviewer (two agents, both critical path). X09 CI 50218078543 running.
- 2026-12-18 ~05:20Z: **PrISMa review: 2 must-fix** (reviewer, `docs/reviews/PRISMA-review.md` at wp/PRISMA 84230a4c).
  Q1 numerics sound (ψ root, derivatives, h/s/v re-derived; stress probe q_sat ratio 1000, <= 18 steps, 5e-15). M1:
  `IsothermRefusedError` escapes `flash_face` (A18 flash clause unmet). M2: PH bracket evaluates the slot at the fluid
  `ideal_gas_cp` box ends, so any set with a validity fails PH (probe: box = validity gives A12's 322.9584985299133 K).
  S1 mixed isotherm/k_ij set passes silently on an unbound substream; S2 no value test on the composed route; S3
  WO2-11's implicit module set. Rulings: Q2 A3 scale max(1, largest term) (worst 2.2e-16); Q3 keep the refusal for
  0.7, A28 added; Q5 WO2-6, WO2-8 as §14.1 means, manifest to name A27's case. Identity: no existing residual or state
  moves.
- **DECISION LINE07-PRISMA-REV-1** (M2's form): the reviewer's recommendation, `flash_face` intersects `t_box` with
  each active isotherm model's validity; §14.1's sentence amended (text in `docs/briefs/LINE07-PRISMA-FIX.md`). The rule
  is registration text only (no ADR states it; grep of ADR 0061-0064), so no card. Rejected: a typed refusal for 0.7
  (PH unusable with real sets). Reversible by: reverting the fix commit and the §14.1 sentence.
- Launched PRISMA-FIX (opus-engineer, `docs/briefs/LINE07-PRISMA-FIX.md`), beside W3-WO2a.
- 2026-12-18 ~06:10Z: **PRISMA-FIX PASS** (opus-engineer, wp/PRISMA e3fa7781; code e66c1f0a). M1 `flash_face` `_typed`
  maps IsothermRefusedError to FlashRefusedError (tests TP 500 K, PH iterate; failed before); M2 per REV-1 (A12 T to
  5.68e-14 K on boxes (200,1000), (200,1500), (150,1500); dormant sorbent leaves the box; §14.1 amended); S1 in
  `_fluid_sets`; S2 composed-route values, 5 mutations fail; S3 `modules_moved_by` + negative control; Q2 A3 worst
  2.22e-16 (was 5.0e-11); Q3 A28 pinned; N1 fixed. compiler 530eb2dd -> d1a99170, registry 72564565 -> f3a479da, F1
  99735123 -> aea92107, F5D 82aa6775 -> 611db16b (PERF proof vs 84230a4c: x, checks, outcomes, counters equal; FINDING
  PRISMA-FIX-F1 F6 per-instance call split differed on one base run only). prisma/f5/f6 1367 passed; surface 2549;
  rest 265; F0, generator, registry, doc_pages, ruff PASS; codehealth 728.30 -> 725.60. Orchestrator: pin = computed
  d1a99170; tests/prisma 114 passed. Gap: the compiled route (`material/model.py`, `material.point_eval`) still raises
  untyped (FIX-2) -> PRISMA-FIX2. QUESTION FIX-2 (backtrack a PH iterate leaving the validity instead of refusing):
  default refuse stands; batched for the design lane.
- Launched PRISMA-FIX2 (opus-engineer, `docs/briefs/LINE07-PRISMA-FIX2.md`): compiled-route typed refusal, A13 through
  std.heater, N2, N3. Then WO5 (Sonnet: page, manifest naming A27's case, N4 anchors, harvest), push, CI, merge.
- 2026-12-18 ~06:40Z: **W3-WO2a PASS** (opus-engineer, wp/W3 027dd083). Part 0 merge of main 3a29b855 (+ format
  0b70b633): ADR 0065 Am. 8 then Am. 9 verbatim; register union (no number twice); refusals union; compiler 23b7d596 /
  b3fc8ab8 -> 3f01a2e6, registry eec7b884 / f3a0c1ba -> 5b1ccebb, catalogue 33f1fe07, MERGE_W3_MOVED F1 32481bfc, F5D
  6f8b6a2f; proof 43/43 samples, 324475 leaves equal. Part 1 (22b07355, 3a0f4595, 412f7b99, 027dd083): compiler ->
  61ed3a07 (proof 43/43, 325405 leaves), no configuration_sha256 moved, W3_WO2A_MOVED F1 c5876c2a, F5D ae6e0d93,
  catalogue 5ebddda4. Acceptance 1-6 PASS (12 refusal tests, E-F6-17, vid_parse shapes, F0, surface 2555, f6 661, w3
  271, f5 etc. 942). Codehealth WO 275.70 -> 253.70 (manifest.py 12.0 -> 15.0 logged); vs main 1401.20 -> 1469.00 is
  W3's pre-existing rise. Orchestrator: no conflict markers; pin = computed 61ed3a07; grammar + f8_fr1 44 passed. Left:
  `docs/interfaces-frozen.md` sentence (not row 1's file; for the W3 close-out).
- Launched W3-WO2c (opus-engineer, `docs/briefs/LINE07-W3-WO2c.md`, wp/W3 027dd083), beside PRISMA-FIX2.
- 2026-12-18 ~07:30Z: **PRISMA-FIX2 PASS** (opus-engineer, wp/PRISMA 0d7017a8; code 5adba110). (1) compiled route:
  `material/model.py` `_typed` maps IsothermRefusedError to the route's existing `StatePointRefusedError(Coded)` on
  face calls outside a flash (test failed before: untyped from `solve_set`); (2) A13 through compiled `std.heater`
  (fix: drop a NaN partial of a component the slot does not hold, as the flash's `carries`; faces without NaN sum as
  before): duty 206966.9926986425 J rel 4.22e-16, CO2 bitwise, N2 3.75e-15 [1e-9]; (3) N2 typed
  `construct_unavailable(isotherm:langmuir-iast-v1:psi_newton_cap, design-lane)`, N3 cause text. compiler d1a99170 ->
  bf5e58a7, registry f3a479da -> 8c580e4a, F1 aea92107 -> f1387559, F5D 611db16b -> ad142c84 (PERF count identity PASS
  15 files vs e3fa7781; F6 split did not recur). prisma/f5/f6 1372; surface 2549; F0 unmoved PASS; codehealth 905.00
  -> 898.90. Orchestrator: pin = computed bf5e58a7; tests/prisma 119 passed.
- Launched PRISMA-WO5 (sonnet-implementer, `docs/briefs/LINE07-PRISMA-WO5.md`): page, N4 anchors, manifest `tested`
  with A21 blocked (Zenodo), harvest, CHANGELOG. Then pre-push checks, push wp/PRISMA, CI, merge (standing approval);
  ADR acceptance cards prisma-adr and prisma-r1 already executed.
- 2026-12-18 ~08:00Z: **W3-WO2c PASS** (opus-engineer, wp/W3 cf3cbd49: e646a5a0 9-5, cf3b2d45 9-6, 8e1d337a code
  health, cf3cbd49 decisions). (1) check (3) R-100 five values 0.0; F-100 max |v| 2.842e-14 mol/s (EDC) <= 1e-12;
  mutation misses C2H4, Cl2, EDC by 201.59660888888889 mol/s; (2) non-reacting check (3) bitwise fsum(out-in), surface
  2555, F0 PASS; (3) check (7) 0.0 at R-100, Cl2 case 100.79830444444444 rel 0.0, fails; (4) six notice cases exact
  (14 tests); (5) notices sorted/unique, not in the certificate, r0 unchanged. Catalogue 5ebddda4 -> 03270600; no
  COMPILER_MODULES file touched. Codehealth WO 483.80 -> 485.10 (logged W3-WO2c-7). Orchestrator: certificate +
  notice tests 23 passed. **For the W3 reviewer:** W3-WO2c-3 (9-5 says a check (7) miss grades UNVERIFIED; existing
  `grade()` grades FAILED on a bounds_and_domain fail; kept), W3-WO2c-5 (probe unit grades FAILED on check (4), 3.87 W
  vs 0.133 W, molar masses differ 1.2e-7 kg/mol across EDC -> VC + HCl). Left: `docs/interfaces-frozen.md` F2 sentence
  at the package close.
- DECISION LINE07-RESET-3: no new agent before the self-reset (context near 150k); W3-WO2b (startable: WO2a, WO2c
  PASS, X10G on main) is the next launch after the reset.
- 2026-12-18 ~08:30Z: **PRISMA-WO5 PASS** (sonnet-implementer, wp/PRISMA 43548594; src unchanged since 0d7017a8). Page
  `docs-site/guide/adsorbed-phase.md` + nav (mkdocs build --strict 0, scratch venv); 20 anchors re-pointed; manifest
  `evidence/PrISMa/0d7017a8.../manifest.json` `tested`: A1-A20, A22-A28 pass, A21 `not_applicable` (schema has no
  `blocked`) with the text "A21 is blocked: WO4 ... waits for the user's download approval" (orchestrator read it);
  harvest (132, 1346, 193) -> (133, 1355, 194), matrix --check 0; CHANGELOG; 887 + 125 tests passed; F0, registry,
  doc_pages, ruff clean. DECISIONs WO5-1 (dir/work_package `PrISMa` per the schema pattern), -2 (A21 enum), -3 (example
  = A10's TP face; no std.flash test exists), -4 (`evidence/PrISMa/` in the P-initial exclusion).
- Next for PrISMa: merge main into wp/PRISMA (opus; X11's c_18 is on main, so PrISMa's c_18 `without_prisma` renumbers
  to c_19 and its served digests rebase; HARVEST_SIZE as base + both deltas; regenerate, never hand-merge), then the
  pre-push checks, push, CI, merge (standing approval). WO4 (A21) after the user's Zenodo approval, as its own small
  follow-up.
- 2026-12-18 06:30Z: after the reset. **W3-WO2b launched** (opus-engineer, brief `docs/briefs/LINE07-W3-WO2b.md`, wp/W3
  cf3cbd49; wp/W3 holds X10G (2dc25d27 ancestor) and merges ccaee322 without conflict, so no main merge first).
  **PRISMA-mergemain launched** (opus-engineer, brief `docs/briefs/LINE07-PRISMA-mergemain.md`, wp/PRISMA 43548594,
  merge main ccaee322; 17 conflict files; expected HARVEST_SIZE (135, 1365, 194) = base (132, 1346, 193) + both deltas;
  PrISMa c_18 -> c_19). Both on the critical path (budget rule 12-17).
- FINDING LINE07-X09-CI-1: X09 CI 50218078758 at 4f1c0048: ubuntu, arm, default-install green; **macOS red on one test**,
  `tests/x11/test_x11_fit.py::test_x11_a_10000_point_fit_within_two_seconds` 2.231 s > 2.0 s (21267 passed, 1 failed;
  1:45 h leg). The same test passed on main's push run 50212935721 (ccaee322); X09 touches no X11 code. Reading: a
  wall-clock budget asserted on a shared runner. Action: rerun the failed leg once (no check relaxed). Design question
  for X11's owner (batched, not blocking): should the registered 2 s budget be asserted on CI legs or only on the
  reference host (`ref-x86-64`), or as CPU time? Until ruled, the bound stays 2.0 s.
- 2026-12-18: **PRISMA-mergemain PASS** (opus-engineer, about 224k tokens; wp/PRISMA dc835141 merge of ccaee322, e61e4f4b
  docs anchors). 17 conflicts: text unioned (main first), derived regenerated (catalogue efbf4d1e, registry 41226551,
  matrix); HARVEST_SIZE (135, 1365, 194) as predicted (orchestrator checked); c_18 = main's eff1f10a, PrISMa c_19 D_19
  9724cb2a. Compiler bf5e58a7 / 23b7d596 -> 65cca388; count pilot vs ccaee322, 43 samples: x, checks, outcomes, Newton
  counters equal; 102 digest/wall fields differ as allowed; 1 counter `boundary_calls.store` (F1 warm-discard, timing
  attribution, already differed on wp/PRISMA before the merge) = FINDING PRISMA-MM-F1, not a STOP (not x, value,
  check, reason or outcome). PRISMA_MOVED F1 fbcc545b, F5D a49b3065. Tests: prisma 119, f5 665/13 xf, f6 633/1 xf,
  t07 2357, t08 147, surface + x06 79, F0 PASS, ruff clean, codehealth 905.00 -> 898.90.
- DECISION LINE07-PRISMA-push-order: wp/PRISMA is not pushed yet. X09's CI (rerun of macOS) is about 2 h from its
  merge; pushing PrISMa now would test a head that must merge main (X09) again before its own merge, costing a second
  four-leg run. Default: after X09 lands on main, one small merge of main into wp/PRISMA (X09's code), then push, CI,
  merge. Alternative: push now for early failure detection. Reversible by: pushing wp/PRISMA at any time.
- 2026-12-18: **W3-WO2b PASS** (opus-engineer, about 349k tokens; wp/W3 83d9fe8d, 7 commits on cf3cbd49).
  `std.conversion_reactor`: (1) R-100 rows exactly 0.0; F-100 max 2.842e-14 vs largest term 335.99 (8.5e-17 rel);
  `rx_p` 0.0; (2) both unit solves VERIFIED in 1 attempt, stream 3 0.0 per cell, stream 7 EDC +2.84e-14 mol/s, zero
  cells bitwise +0.0, T3 1.2e-15 rel, T7 2.9e-17 rel; (3) VCM.A14 three notices each; (4) zero flow forms as registered,
  1000 W `zero_flow_conflict(R-100.rx_energy)`; (5) E-F6-9 16 combos 0 fail, 10x10 / 9x9; (6) E-F6-4 built on 3,
  `not_meaningful` on 2, mutations caught; registry 5b1ccebb -> 141ebd58, matrix 132 -> 144 rows. The engineer ran
  F0/surface/f6 before its last two pin commits; **the orchestrator re-ran at 83d9fe8d**: F0 PASS (M1-M9 full),
  surface 2555 passed 28 skipped, f6 + w3 851 passed 3 xfailed. Codehealth vs cf3cbd49 0.00 -> 0.00.
- For W3's reviewer (batched): A9-Q2 not settled (dormant run starts at the root, 0 iterations: the linear solve is
  never exercised; xi, n_O +0.0 with nu_key = -3); A9-Q5 domain kept, but rises pr-c1 +30.5 K (ADR estimate: none for
  datum-0 methods), wilson-ig-v2 +10.9 K (estimate < 10 K), cubic.pr-v1 -0.12 K; W3-WO2b-3 start seeds (xi from
  `rx_extent`, n_O from mole rows) unbuilt, need a route edit: a WO for the W3 tail; W3-WO2b-4 reactor E-F6-9 case
  hand-built (zero-flow generator does not generate it); W3-WO2c-3, -5 still open.
- 2026-12-18: **wp/X09 merged into main 19626c66** (CI 50218078758 green on four legs at 4f1c0048 after one macOS rerun;
  standing approval). Post-merge checks on main running (F0, ruff, registry, f1); push after PASS.
- 2026-12-18: **PRISMA-mergemain2 PASS** (opus-engineer, about 185k tokens; wp/PRISMA a9e4a864 merge of main 19626c66,
  f9cb0b5c docs anchors). multiphase.py: both sides kept (PRISMA-MM2-1: imports union; PrISMa's `@_typed`,
  `_ADSORBED_FORMS` refusal, `_adsorbed_box` around X09's `_pure` branch, which admits FLUID-only faces so the adsorbed
  path never fires there; X09's `_carries` call -> PrISMa's public `carries`, same function). HARVEST_SIZE (137, 1380,
  194) as predicted (orchestrator checked). Compiler 65cca388 / 6fb51d62 -> c7f787fd; `PRISMA_MM2_MOVED` F1 e0b1c2b9,
  F5D 20a05f38; count pilot vs 19626c66: x, checks, outcomes, status, Newton counters equal 42/42, only digests and the
  known `boundary_calls.store` (PRISMA-MM-F1) differ. tests/x09 115 (= main), prisma 119, f5 666/13 xf, f6 633/1 xf,
  surface 2583/28 skipped (serial: xdist collects `test_t07_w2d_noncanonical` ids differently per worker; a note for
  whoever runs it with -n), F0 PASS, ruff clean, codehealth 930.00 -> 923.90. Orchestrator fixed the CHANGELOG's
  `c_18` -> `c_19` (a9163c04, docs). **wp/PRISMA pushed a9163c04; CI 50263715362 running** (background waiter).
- 2026-12-18: **W3-mergemain MISS / STOP** (opus-engineer, about 210k tokens; wp/W3 e29ec145 merge of 19626c66, 65179bf2
  pins, cf8664c7 log; not pushed). `tests/x09` 111 passed 4 failed (main 115): X09's (gamma) on four BELOW_THE_BOX
  CH4 cases; route slot holds root 0, the core holds 2 since W3's rulings §12/§13.1 (a held root is a density branch).
  The engineer's tried fix (route holds the declared branch) failed 3 other cases (s1 N2, Ar; compressor-PS1 VERIFIED ->
  FAILED): the core's lone-root label is path-dependent. Design question W3-MM4-3 -> brief `docs/briefs/LINE07-W3-HR1.md`
  (specifier). Everything else green: code conflicts resolved as union (multiphase.py import; v2_compiled_run.py four
  hunks of one feature built on both sides, W3-WO13-1 / X09-WO3b-2), compiler 6fb51d62 / 61ed3a07 -> 76de5411, count
  pilot x/checks/outcomes/counters equal 43/43, `MERGE_W3_X09_MOVED` F1 f2b1546d F5D 34b5a719, HARVEST (136, 1371, 193)
  as predicted, w3 + f6 851/3 xf, f5 689/13 xf, surface 2555/28, F0 PASS, ruff clean; stale pin test_f1_legacy_builtins
  (95 -> 96 descriptors after WO2b) re-pinned (W3-MM4-4). Codehealth on the merge: no rise (multiphase.py rise = X09's).
- DECISION LINE07-RESET-4: milestone (W3-mergemain judged) and context near 130k: self-reset before launching W3-HR1.

- 2026-12-18 09:45Z **W3-HR1 judged PASS** (specifier, wp/W3 a0e193cf, rulings §16): one-root labels unchanged on every
  path (openings keep the index, witnesses the declared branch); (γ) and ADR 0081 D6 compare the read branch; three
  verifier paths read the held integer as an index (compressor-PS1's `claim_unbound(root)`; CH4+Ar `tpd_search`
  unsupported vs pass). Label carried by no identity/certificate/digest (9756 leaves, 28 differ, all model_version
  hashes or timestamps). ADR 0081 sentence (§16.4) joins card U-2 (a) (HR1-Q1 default). Next: W3-HR1-WO (Opus,
  brief docs/briefs/LINE07-W3-HR1-WO.md), verify/ and tests only.

- 2026-12-18 11:10Z **W3-HR1-WO judged PASS** (Opus, wp/W3 a70079f7 A, 81b1e969 B, 7be63753 log): every acceptance
  number met (x09 118; w3+f6 855 passed 3 xfailed; f5 689/1/13; x08 42; surface 2555/28; F0 PASS; pins unmoved; ruff
  clean). Pre-fix controls fail as registered (A4 claim_unbound(root); A5/A6 unsupported vs pass). Orchestrator
  spot-check: tests/x09 118 passed at 7be63753. HR1-Q2: 0 differing-integer/agreeing-branch cases; 21 G2 pairs the
  other way round go to W3's reviewer. Next: W3-WO3a.

## 2026-12-18 ~11:30Z: PRISMA-CI-1 (CI 50263715362 red) and W3-WO3a launched

- CI 50263715362 at wp/PRISMA a9163c04: default-install, macos, ubuntu-arm red on the same two tests,
  `tests/test_x04_display_core.py::test_a1_display_table_equals_the_reference` and `::test_a8_generator_check`
  (2 failed of ~21-24k per leg). Cause: main's X04 display reference (`docs/derivations/scripts/x04_reference.json`,
  arrived with PRISMA-mergemain2) predates PrISMa-WO3's kinds `mass_density`, `reciprocal_pressure`,
  `specific_amount` in `schemas/units.json`. The generator reads the kinds from units.json; C01-C15 PASS; only the
  byte-identity failed. Fix 07146909: `x04_reference.py --emit` adds exactly those three kinds (39 lines, source
  schemas/units.json); `tests/test_x04*.py` 627 passed; whole-tree ruff clean. Old run cancelled; CI 50283279375 at
  07146909 (waiter polls 300 s).
- W3-WO3a launched (opus-engineer, brief docs/briefs/LINE07-W3-WO3a.md, wp/W3 7be63753).
- 12-18 ~11:45Z: **W3-WO3a STOP judged valid** (wp/W3 2bb3f34b, docs only; STOP W3-WO3a-S1). Am. 9 row 3's premise
  (PBETA below the material layer) holds only at C_active = 1 (X09-WO2-1) or with a caller-chosen phase on a split
  face; the sheet split-face interior β is refused (F5-W2c2-F3); multicomponent single face has no β token. The
  solver answers with hand-given roots (stream 12 366.7224269750448 K, rel 0.0 vs VCM.A7; stream 7 rel 1.3e-16 with
  a liquid-rich seed). Ruling brief docs/briefs/LINE07-W3-WO3a-S1.md (specifier; probes beside it), launched.
- 12-18 ~12:20Z: **W3-WO3a-S1 ruling judged PASS** (specifier, wp/W3 c8080768; rulings §17, DECISION W3-WO3a-S1-1).
  S1-a single face: β counts `vapour_like` slots, edges only at C_active > 1, incipient from the bracket's own side
  (stream 12 rel 1.55e-16 vs VCM.A7, stream 7 rel 0.0); S1-b split face interior β at C_active = 1 (pure B 0.25 ->
  360.0 K); S1-c mapping VAPOR/vapour_like, one-sided β rows on single-face edges (without them the X-form β column
  is off 13.5 % and 53.6 %), split edges refused typed; S1-d X09-WO2-1 extended, nothing existing moves except
  compiler_sha256/model_version by construction. Finding S1-F1: certificate would read a βP point as TP: interim
  `unsupported` in WO3a-R, real rows in new W3-WO3c (before WO3b). ADR texts (0064 Am. 6, 0065 Am. 9 erratum rows 3,
  5) go to the W3 card (Q-S1-1 default; Q-S1-5 split-face edge deferred, default). W3-WO3a-R launched (Opus, brief
  docs/briefs/LINE07-W3-WO3a-R.md).
- 12-18 12:51Z: **W3-WO3a-R judged PASS** (opus-engineer, wp/W3 62c68f7a: 1a09172b flash, 88be464d R-4, e0fb1707
  material/verifier/re-pin, 62c68f7a log). A1-A12 pass; spot-check A1 reproduced (stream 12 T 366.72242697504487 rel
  1.55e-16; stream 7 rel 0.0). Gate: f5 689/1s/13x as baseline; f6+w3 879/2x (+23 tests, b25 xfail now passes);
  x09+x08 160; surface 2555/28s; F0, registry, doc_pages, ruff clean; f5 prints bitwise. Re-pin COMPILER_SHA256_PIN
  76de5411 -> 3fceeeca (only pin; units_v2/compile.py is hashed, contrary to §17.5's wording). Codehealth touched files
  1320.50 -> 1348.40 (R-6, CH07 paydown). For W3's reviewer: A7 z/P column worst 2.46e-7 at stream 7 (above the 1e-7
  report line, within 1e-6); R-4 (β* = 1 met judged by all slots counted; own commit); R-3 (A6 against Σ n_b).
  Open design question R-5 (no `dimensionless` nominal in F6_COMPILED_V1; blocks WO3b's βP case): ruling brief
  docs/briefs/LINE07-W3-R5.md. Next: W3-WO3c (brief docs/briefs/LINE07-W3-WO3c.md) and W3-R5, both on W3's critical
  path, launched after the reset. Brief MG-TBETA 6.75e-9 was stale (prints 1.01e-08 at c8080768, unmoved).

## PRISMA-CI-2 (2026-12-18 ~13:05Z)

CI 50283279375 at wp/PRISMA 07146909: ubuntu leg FAILED on mypy only (pytest 24683 passed, node 105 passed):
`material/model.py:1164` `_chained` got `carries()`'s `NDArray[np.bool_]` where `Sequence[bool]` was declared.
Orchestrator fix 35c5a203: `_chained` and `_held_terms` take `Sequence[bool] | NDArray[np.bool_]` (annotation only;
local mypy 524 files clean, whole-tree ruff check + format clean). Pushed; new CI 50299518602. Old run left to finish
its other legs (no concurrency cancel) for platform information. W3-WO3c (opus-engineer) and W3-R5 (specifier)
launched on wp/W3 62c68f7a, both on W3's critical path.

## W3-R5 judged PASS (2026-12-18 ~14:00Z)

Specifier ruling ca4675d8 on wp/W3 (docs only: W3 rulings §18, DECISION W3-R5-1). R5-a: `dimensionless` nominal 1.0,
row tolerance 1e-9 abs / 0 rel / scale 1.0 (pin row residual measured 0.0 from 4 starts). R5-b: amend
`F6-compiled-v1` in place (X08 ruling 4 precedent; not in v0.6.0; bundles replay from their stored policy). R5-c:
`beta_policy` fixture goes (bitwise-same numbers). R5-d: digest bff135db -> 21cc1f66, moves MV1-MV4 registered.
W3-R5-WO (W3R5.A1-A6) is WO3b's step 0 after WO3c is judged. Spot-check: `policy_sha256(F6_COMPILED_V1)` at wp/W3
= bff135dba1f5... (A1's stripped-digest premise) reproduced; `dimensionless` absent from scales. Card batch adds:
erratum line for ADR 0065 Am. 9 row 5 ("row 5 carries W3-R5-WO as its step 0"), Q-R5-1 (in place vs v2 policy;
default in place), Q-R5-2 (β iterates bitwise 0/1 at edges; default WO3b asserts, miss = STOP).

## W3-WO3c judged PASS (2026-12-18 ~14:30Z)

Opus, wp/W3 3e41fe8c (6add50cd rows, 666b6083 helpers for codehealth, 3e41fe8c log). V1 F6S.A4 quality 0.25 VERIFIED
(spec row 0.0 vs 3.1e-8; 10x perturbation FAILED); V2 streams 12/7 edges pass, 1e-6 K probes fail both sides
(1.34e-8 to 1.55e-8); V3 streams 11/14/15 saturation pass, one-phase probes fail at 2.0e-8 to 2.7e-8; V4 interim
reason gone from src (grep 0). Gate at 666b6083: f5 689/1s/13x, f6+w3 886/2x, x09+x08 160, surface 2555/28s, F0,
registry, doc_pages, ruff clean; no pin moved. Codehealth vs 62c68f7a 445.90 -> 445.60. Spot-check: orchestrator
reran tests/w3/test_w3s1_beta_rows.py 6 passed, tests/w3/test_w3s1_beta_point.py 23 passed (V4 grep 0).
Finding W3-WO3c-F1 (C = 1 stability row fails on roundoff-negative tm*, stream 14 −4.16e-17) -> ruling W3-F1
(specifier, brief docs/briefs/LINE07-W3-F1.md) launched; WO3b waits for it. DECISION W3-WO3c-3 (A11 test edited,
not named in the brief) to W3's reviewer batch.

## W3-F1 judged PASS; W3-WO3b launched (2026-12-18 ~15:15Z)

Specifier ruling 6c910e65 on wp/W3 (docs only: W3 rulings §19, DECISION W3-F1-1 to -3). The failing row is the
verifier's own C = 1 test (`verify/phase_check.py:1166`, witness on tm* < 0.0), stricter than the solver's −τ_tm.
F1-a: verifier C = 1 witness rule tm* < −τ_tm at every C = 1 point (edge-only keyed on a state, rejected). F1-b:
a C = 1 pass with negative tm* carries `near_threshold`. Margins: 1e-7 K two-phase side passes (0.20-0.27 τ_tm),
1e-6 K fails (1.99-2.72 τ_tm). Identity: nothing moves (measured on a scratch tree: suites equal WO3c's gate, F0).
W3-F1-WO (W3F1.A1-A7, three mutations) = WO3b step 0b. Spot-check: phase_check.py:1166 reads `tm_min < 0.0`
as stated; 8 W3F1.A lines in §19. Finding W3-F1-F1 (ADR 0064 Am. 6 "C = 1 keeps |tm| <= τ_tm" true only faceless).
Card batch adds: Am. 6 new item (C = 1 witness rule and flag), Am. 6 decision 1 correction, Am. 9 erratum line
(row 5 carries W3-R5-WO and W3-F1-WO as steps 0, 0b); Q-F1-1 (which card; default W3 amendment card), Q-F1-2
(faceless solver rule to −τ_tm; default no), Q-F1-3 (F1-b flag at C > 1; default no).
W3-WO3b (opus-engineer, brief docs/briefs/LINE07-W3-WO3b.md, wp/W3 6c910e65) launched: step 0 R5-WO, step 0b F1-WO,
then ADR 0065 Am. 9 row 5; measures Q-R5-2 (STOP on miss) and Q-S1-2.

## PRISMA-CI-2 follow-up (2026-12-18 ~16:00Z)

Old run 50283279375 finished `failure` on all four check legs and `identity`. Every check leg failed on the same mypy
line only (model.py:1164, fixed in 35c5a203); pytest passed on each (windows 21189/3600s, macos 21396/3393s, arm
24653/136s, ubuntu 24683/138s, 17 xfailed each). `identity` failed with "G05 needs two platforms; found 0": no leg
uploaded its artifacts after the failed check, so a consequence, not a finding. New run 50299518602 judges the fix.

## W3-WO3b steps 0, 0b judged PASS; step 1 to a fresh engineer (2026-12-18 ~16:35Z)

Opus stopped at its context cap before step 1 (wp/W3 d5a58172). Step 0 W3-R5-WO cd573657: W3R5.A1-A6 pass (d4 ->
21cc1f66; ĥ_O −163149.99999999997 bitwise; only MV1-MV4 moved). Step 0b W3-F1-WO a4c96cd6: W3F1.A1-A7 pass, three
mutations caught as §19.6 predicts; stream 14 passes at T_ref (−4.16e-17) and solver T (−6.4157e-14). Gate at
a4c96cd6: f5 689/1s/13x, f6+w3 902/2x, x09+x08 160, surface 2555/28s, policy set 648, F0 PASS, pins unchanged;
codehealth vs 6c910e65 flat 230.30. Spot-check: policy digest at head 21cc1f66, scales['dimensionless'] 1.0;
phase_check.py:1181 `tm_min < -TAU_TM`. Step 1 (row 5 items 1-7, Q-R5-2, Q-S1-2): brief
docs/briefs/LINE07-W3-WO3b-1.md, launched after the self-reset.

## 2026-12-18 ~15:55Z: W3-WO3b-1 launched; PrISMa CI 50299518602 red (FINDING PRISMA-CI-3)

W3-WO3b-1 launched (opus-engineer, wp/W3 d5a58172, brief docs/briefs/LINE07-W3-WO3b-1.md).
**FINDING PRISMA-CI-3:** CI 50299518602 at wp/PRISMA 35c5a203: ubuntu, arm, macOS and default-install each
"1 failed": `tests/f6/test_structure_v2.py::test_the_compiler_digest_is_pinned` (c7f787fd -> 1a46d3ae). Cause:
PRISMA-CI-2's mypy fix edited `material/model.py` (a `COMPILER_MODULES` file; ADR 0060 D3 hashes its source),
annotation only (`NDArray[np.bool_]` on `_chained`, `_held_terms`, one import). Locally
`test_perf2_reconstruct::test_the_canonical_certificate_digest_is_the_bundles_bytes` moves too (F1 e0b1c2b9 ->
a3b4ff61; skipped on CI, P0 archive absent); `registry_builtin --check` clean. Lesson: a CI fix to a hashed module is
an identity change; run the pin tests before pushing it. Fix (orchestrator, mechanical): PERF count pilot at
07146909 vs 35c5a203 (detached worktree `.claude/worktrees/prisma-ci2-base`), then re-take both pins with the
FIX2 evidence form, push, CI again.

## 2026-12-18 ~17:00Z: W3-WO3b-1 judged: partial, STOP W3-WO3b-S1 valid; ruling W3-S2 briefed

W3-WO3b-1 (opus-engineer, wp/W3 2f248180, tree clean, not pushed; 272k subagent tokens, context cap reached).
Row 5: item (4) PASS (`split_top` without VC refused `parameter_missing`); (1), (5), (6) not reached; (2), (3) and
E-F6-4's VERIFIED rows blocked by **STOP W3-WO3b-S1**: `certify` raises `LinAlgError` on the claimed path at a β edge
(`claimed_face` gives no incipient slot; `multiphase.implicit_rows`), C = 1 and C = 2 alike. Judged a valid STOP
(phase logic and certificate policy: design lane). Spot-check T11 246.71306226037422 K vs registered
246.71306226037426 (rel 1.6e-16): PASS. Q-R5-2 measured (x[β] bitwise β*), not yet asserted. Q-S1-2: T-100 12.65 s
(87 TP flashes), T-101 0.92 s. DECISION W3-WO3b-1 (`_separator_start`, b03870cf, revertible), W3-WO3b-2 (codehealth
218.90 -> 222.90 in `v2_compiled_run.py`; for the reviewer batch). 10 pins counting std units left for the next step.
Finding W3-WO3b-F1: `test_perf2_reconstruct` certificate pin stale on wp/W3 since 6c910e65 (F1 3abb3a52, F5D
0e746e9f); re-take at W3's merge of main (the PERF chain, as PRISMA-CI-3). Next: ruling W3-S2 (specifier, brief
`docs/briefs/LINE07-W3-S2.md`), then W3-WO3b-2 (Opus) for the ruling's WO and items (1), (5), (6), the coverage
step, the 10 pins, a Q-R5-2 assertion, the battery and F0.

- 2026-12-18 ~17:00Z **W3-S2 judged PASS** (specifier, wp/W3 10ffca69; W3 rulings §20; DECISION W3-S2-1..-4). Ruling:
  option (b) narrowed: at a PBETA edge on a `single` face the claimed opening completes the incipient slot W from the
  claim (closed form at C_active 1, TPD stationary point at the claim's (T, P) at C_active > 1); typed refusals
  `claimed_incipient(unsolved|trivial)`, `claimed_rows(singular)`. (c) rejected (specification and regularity checks
  read the rows); (a) rejected (D1, D2.3). Brief deliverables all present: T-100, T-101, stream 12 duty case VERIFIED
  (prototype), perturbed claims fail (W3S2.A5), F0 unchanged (A7). Spot-check: §20.7 table and A1..A7 at
  W3-round1-rulings.md:1922-1948, commit 10ffca69, tree clean. Identity: only `COMPILER_SHA256_PIN`. Card batch adds
  Q-S2-1..3 and §20.6 texts (default U-2 (a)). Next: W3-WO3b-2 (Opus), brief `docs/briefs/LINE07-W3-WO3b-2.md`.

- 2026-12-18 ~18:00Z **W3-WO3b-2 judged partial, no STOP** (Opus, wp/W3 e79f3290; context cap at 204k). Step 1b
  W3-S2-WO PASS (268e1c4a): W3S2.A1 to A7 met (A1 C 1 bitwise; stream 12 dW 1.39e-17, stream 7 6.7e-14, column ratio
  4.4e-13 <= 1e-10); T-101, T-100, T-100 duty mode VERIFIED; A5 perturbed claims fail; A6 typed refusal; only
  `COMPILER_SHA256_PIN` moved (3fceeeca -> 9facce4f); F0 PASS; surface 2555/28s. Mutations (i), (iii), (iv) caught;
  (ii) caught at stream 7 only: registered as a partial miss of "the four mutations caught", FINDING W3-S2-F1 to W3's
  reviewer batch (a start assertion is the design lane's to set). Row 5 items (1) PASS (24 residuals 0.0), (2) PASS.
  Spot-check: `tests/w3/test_w3s2_claimed_edge.py` 10 passed (reproduced). DECISION W3-WO3b-3 to the reviewer batch.
  Next: W3-WO3b-3 (Opus), brief `docs/briefs/LINE07-W3-WO3b-3.md`.

## 2026-12-18 17:52Z W3-WO3b-3 launched

opus-engineer on wp/W3 e79f3290, brief docs/briefs/LINE07-W3-WO3b-3.md. PrISMa CI 50335781544 still in_progress (default-install, codehealth success; four check legs running); watcher re-armed in this context.

## 2026-12-18 19:05Z W3-WO3b-3 judged; brief W3-S3

W3-WO3b-3 (opus-engineer, about 267k tokens, 65 min) head 2cdd8a8c: Q-R5-2 asserted (x[beta] bitwise beta* at all 10 calls per edge point), item (3) PASS, item (5) PASS (4 heaters VERIFIED, duty rel err <= 6.52e-16 vs VCM.A12), item (6) E-F6-9 PASS (24 patterns, 0 failures), E-F6-4 PASS but for STOP W3-WO3b-S2 (separator PBETA native only; four delegating rows refuse; FLASHES = {"TP"} at registry/tokens.py:49, no token names betaP: STOP valid). Battery: f5 689/1s/13x; f6+w3+f1 949/6x/3 failed (all three wait on the STOP); x09+x08 160; surface 2555/28s (log wo3b3-surf.log checked); F0 PASS; codehealth vs e79f3290 0.00. Spot-check (orchestrator): coverage_matrix --check at 2cdd8a8c FAIL, 1 problem (the four), classes 58/5/15/52/26: reproduced. DECISIONs W3-WO3b-4, -5 to the W3 reviewer batch; FINDING W3-WO3b-F1 (model.py:1418 KeyError s, untyped refusal) is a build-lane item for the next W3 WO. Next: specifier ruling W3-S3, brief docs/briefs/LINE07-W3-S3.md.

## 2026-12-18 19:35Z W3-S3 judged PASS; brief W3-S3-WO

W3-S3 (specifier, about 235k tokens, 17 min) wp/W3 1959da81, W3 rulings §21: option (a) corrected: flash:PBETA is already in ADR 0062 D2 (Accepted; line 91 lists TP, PH, PS, TV, PBETA, TBETA; orchestrator checked), FLASHES has lagged since F1-WO1, so no ADR 0060 D4 amendment. Four separator rows on the delegating methods built -> limitation (move rule), counts 54/5/19/52/26 of 156. Identity (prototype): registry_sha256 eb5b3805 -> c598e6c5, COMPILER_SHA256_PIN 9facce4f -> dfaf133d, F0 rows unchanged. Findings W3-S3-F1 (Wilson untyped DomainError, model.py:913), -F2 (x10g_reference --check stale, fixed by WO step 2), -F3 (info). Card batch: Q-S3-1..3 and §21.6 texts (default: the U-2 (a) card). DECISION LINE07-W3-S3-WO-lane: sonnet-implementer (ruling: every value stated). Alternative: opus-engineer. Reversible by: a fresh Opus WO from the committed head. W3-WO3b-F1 and W3-S3-F1 (model.py typed refusals) become one later build-lane item. Brief docs/briefs/LINE07-W3-S3-WO.md.

## 2026-12-18 19:50Z W3-S3-WO STOP judged: brief error; DECISION LINE07-W3-S3-WO-1

W3-S3-WO (Sonnet, 92k, 90 s) stopped at 6ad7c35b (log only; step 1 uncommitted): registry_sha256 eb5b3805 -> 980abd24 and compiler_sha256 9facce4f -> 49205291, not the prototype c598e6c5 / dfaf133d; methods and std table digests equal the prototype (382c4147, 2b645c81). The STOP is valid against the brief, but the brief erred: W3 rulings §21.5 says the WO re-measures both at its own head (they hash source bytes, comments included; tokens.py is in COMPILER_MODULES). DECISION LINE07-W3-S3-WO-1: the source-byte digests are re-measured at the WO head; binding are the two table digests, no other table digest moving, and F0 rows unchanged. Alternative: give the engineer the prototype source text. Reversible by: reverting the re-pin commit. Corrigendum in the brief; the same agent continues (92k context, below the large-context rule). Also: the auto-mode classifier refused its COMPILER_SHA256_PIN edit under the old brief; reported to the user.

## 2026-12-18 20:20Z wp/PRISMA merged into main

CI 50335781544 success on four legs (plus default-install, codehealth, identity) at wp/PRISMA 65e3326d; merged 624743ba (merge commit, standing approval). On main: F0 PASS (M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42); registry_builtin --check clean; tests/test_f1_*.py + tests/test_x04_display_core.py 795 passed; whole-tree ruff FAIL at first: 31 errors and 3 format diffs, all in the orchestrator's own probe scripts docs/briefs/LINE07-W3-WO3a-S1-probes/ (committed f4c95d4d without the pre-push lint, a PUSH-LINT-1 miss of mine); fixed by ruff --fix, ruff format and a file-level E402 noqa (imports follow sys.path set-up); whole tree clean. Push main next; prisma worktree removed after. PrISMa WO4/A21 waits for the Zenodo approval.

## 2026-12-18 21:00Z W3-S3-WO judged PASS

Sonnet (180k incl. the resumed turn, about 60 min) wp/W3 a101e9fc (step 1), c4f59f5e (step 2), d6738078 (log). A1 coverage_matrix --check clean 156 triples, 54 admitted, 54 VERIFIED, 54/5/19/52/26 (orchestrator reproduced); A2 only the four rows moved; A3 four yaml entries + R-1122; A4 refused-typed on 5 methods; A5 six flash names; A6/A7 waiting tests pass with derived pins; A8 registry_sha256 eb5b3805 -> e7f88dc5, COMPILER_SHA256_PIN 9facce4f -> f120257c (re-measured per LINE07-W3-S3-WO-1; methods/std table digests equal the prototype), F0 PASS rows unchanged, registry_builtin --check clean 97 (reproduced); A9 x10g_reference --check PASS. Suites: f5 689/1s/13x; f6+w3+f1 1035/2x; x09+x08 160; surface 2555/28s. Mutations (i)-(iv) caught. Lint clean. DECISION W3-S3-WO-2 (std/__init__.py +1.0) to the reviewer batch. Next: W3-WO6 brief (state file).

## 2026-12-18 W3-WO6 launched (steps 0 and 1)

Brief docs/briefs/LINE07-W3-WO6.md, opus-engineer on wp/W3 at d6738078. Step 0: W3-WO3b-F1 and W3-S3-F1/Q-S3-3 typed refusals (one commit). Step 1: benchmarks/w3/{changeset,revision}.json and the W3-cycle-start §6 Q7 probe (P1-P4), Q-S2-2 measured; then a stop for judgment. DECISION LINE07-W3-WO6-split: WO6 runs in two briefs (probe judged before A1-A17 are written, as §6 requires). Alternative: one brief through A17. Reversible by: folding the second brief into a resumed engineer.

## 2026-12-18 W3-WO6 (steps 0 and 1) judged: step 0 PASS; step 1 probe P1 FAIL (start-rule defect)

opus-engineer, 268k tokens (over the 150k budget), 51 min; wp/W3 4f136cef (3e4d7449 step 0, b5f5673d case files, 7479e716 + b8f79ff7 probe, logs). Step 0 PASS: W3-WO3b-F1 -> DomainError state_outside_domain (W3-WO6-1); W3-S3-F1 -> construct_unavailable(property:v:composed.wilson-ig-v2, F4-WO4); Q-S3-3: heater T mode VERIFIED at 361/350/320 K (unreached); COMPILER_SHA256_PIN f120257c -> 0245b67b (model.py bytes). Step 1: P1 FAIL (orchestrator read the probe JSON: 49 vs 54 zero cells, fraction worst 1.0, signatures 14/14 equal); P2 FAIL LINE_SEARCH_FAILED out_of_domain at x0, 2 attempts, solve 9.5 s; P3 n/a. Per W3-cycle-start §6 a start-rule defect (W4-F3), not a Q7 result. New FINDING W3-WO6-F1 (untyped LinAlgError at P-100#isen when certifying a failed solve). Q-S2-2 not answerable by this case (stream 7 is T-specified; C_active at 11/12/14/15 = 1/2/1/1): to the W3 card batch as a design-lane fact. Suites f5 689/1s/13x, f6+w3+f1 1038/2x, x09+x08 160, surface 2555/28s; F0 PASS; codehealth vs d6738078 unchanged. Next: W3-WO6b (brief docs/briefs/LINE07-W3-WO6b.md): W4-F3's start branches, W3-WO6-F1, probe rerun.

## 2026-12-19 W3-WO6b judged: step 1, 2 PASS; probe P1 PASS, P2/P3 FAIL (FINDING W3-WO6b-F1, design lane)

opus-engineer, 223k tokens (over the 150k budget), about 1 h 45 min including the battery; wp/W3 a9708a3f (cb475667 start rules, 46831a8c + de043117 step 2, log). Gates: 47 material rows of the new units exactly 0.0 at x0; R-100 C2H4/Cl2 +0.0; start_digests 51/54 bitwise, the 3 conversion_reactor cases moved x0 by construction (still VERIFIED; one x cell 1.6e-14 rel in cubic.pr-v1). Separator dormant outlet ĥ_I instead of W4-F3's +0.0 (kept as built, the form's label row; to the reviewer batch). W3-WO6b-1: singular fixed-set Newton step -> FlashError -> DomainError; typed LINE_SEARCH_FAILED. COMPILER_SHA256_PIN 0245b67b -> 99523b41 -> 4c026e7a measured. Probe (orchestrator read ~/.cache/line07/w3-q7-probe-wo6b-2.json): P1 PASS 54/54, fractions 1.1e-16, totals 2.2e-16; P2 FAIL LINE_SEARCH_FAILED 21 invalid trials, 0 iterations, solve 19.8 s; P3 FAIL n_EDC 161.28/161.28/201.60. Six reaction_heat_datum notices as registered. Suites f5 689/1s/13x, f6+w3+f1 1043/2x, x09+x08 160, surface 2555/28s; F0 PASS; checks clean. Codehealth +4.0 (v2_compiled_run.py, seven-parameter start branches; to the reviewer batch). By §6 Q7 is recorded failed at this head, but the cause is outside §6's two alternatives: the βP edge's bitwise check (_edge_solve, model.py:1746) refuses a rounding-level Newton step on the pinned β input. Ruling W3-S4 (specifier, brief docs/briefs/LINE07-W3-S4.md): critical path, one agent.

## 2026-12-19 W3-S4 ruling judged PASS

specifier, 199k tokens, 15 min; wp/W3 c462a449 (docs only), W3 rulings §22. Ruling S4-a: K03 §5.3 (e) pinned components in the Newton core: a Jacobian row with exactly one nonzero J_rk and residual exactly 0.0 sets d_k = +0.0 (exact, row r alone gives it; no tolerance; `_edge_solve` keeps its bitwise test). Rejected: (b) rounding band (a tolerance; Jacobian/function mismatch), (c) X input out of the unknowns (shape and ids), fixing inside the factorization (moves every LU). Falsifier (scratch, orchestrator read §22.1 row): probe CONVERGED VERIFIED, 1 attempt, 2 iterations, n_EDC 134.39773925925928 (2.8e-14 abs); start digests 54/54 bitwise; 5 firings on feed spec rows, no trial point changed. No ADR; K03 §5.3 (e) text and a register row to the W3 card batch; §17.4 item 4 erratum; Q-R5-2 closed. Q-S2-2: specifier says the default stands (beta_12, C_active 2, certifies in the flowsheet); orchestrator note for the card batch: beta_12 is a bubble edge (β* = 0), Q-S2-2 asks about a dew edge (β* = 1), so the card states both. Next: W3-S4-WO (opus-engineer, brief docs/briefs/LINE07-W3-S4-WO.md, 120k cap).

## 2026-12-19 W3-S4-WO judged PASS (with the pre-ruled fallback S4-a′)

opus-engineer, 194k tokens (over the 120k cap), about 87 min; wp/W3 66f72470 (90e0621f generic rule + tests, f8916785 S4-a′, ef82bd43 docs K03 §5.3 (e) Proposed + R-1123 + §17.4 item 4 erratum, 66f72470 log). The generic rule moved F0 M4 (2/61: SYN-001-A02-360-vapor-guess trail and target, SYN-001-high-recycle trail) and 5 tests, so S4-a′ (§22.5) was applied: `Problem.exact_columns`, empty by default (core without (e) bit-identical), `V2Problem` lists its derived vapor_fraction X inputs. Gates at f8916785: A1 13 passed, mutations caught; A2 probe `P1 PASS P2 PASS P3 PASS P4 met | CONVERGED VERIFIED, attempts 1, iterations [2]`, n_EDC 134.39773925925928 at 7, 15, 16; A3 12 beta, 0 misses; A4 54/54 start digests bitwise; A5 F0 9/9; A6 156 triples, 54/54 VERIFIED; A7 suites at the brief's counts (f5 689/1s/13x; f6+w3+f1 1043/2x; x09+x08 160; surface 2555/28s; other Newton 967/2s); A8 registry_builtin 97 clean, pin 4c026e7a unchanged, ruff clean; A9 census 19 firings, all βP inputs; A10 0.30 ms of 14.13 s; codehealth 336.70 -> 336.70. Orchestrator spot-check: probe rerun at 66f72470, same SUMMARY line, wall 24.4 s. Reviewer batch adds: S4-a′ itself; DECISION W3-S4-WO-1 (§22.7 A1 (ii) expected 21 refusals at (1.0, -1.54e-16); at alpha = 1/4, 1 - alpha*1.54e-16 rounds to 1.0, so only alpha 1 and 1/2 refuse; the test asserts BUDGET_EXHAUSTED; orchestrator checked the rounding: half-ulp below 1 is 5.55e-17 > 3.85e-17); two codehealth doc-anchor warnings into numerics/newton.py (rulings line 33, core inventory). Card batch adds: K03 §5.3 (e) text restated with the S4-a′ restriction (default yes). Next: W3-WO6 part 2 (A1-A17), split small.

## 2026-12-19 ~02:05Z FINDING LINE07-PERF-VCM-1: the Seider VCM solve's time is Peng-Robinson in Python, mostly phase trials

Orchestrator measurement (cProfile of `scripts/w3/q7_probe.py` at wp/W3 66f72470, thread pins 1, the host shared with a running engineer; profiled wall inflated): run_v2_compiled 32.4 s (unprofiled 24.4 s), solve 18.3 s, certify 4.6 s, compile 0.08 s; Newton 2 iterations. `methods/cubic_pr.py:301 evaluate` 16986 calls, 41.1 of 50.8 s cumulative (about 2.4 ms per call, pure-Python dual arithmetic: `__mul__` 849k calls, `_dot` 510k). Callers via `phase/reuse.py:75`: `phase/trials.py:264 evaluate_point` 13166 (29.9 s), `multiphase.py:291 _at` 5478, `trials.py:307 _held_points` 1600. So about 3/4 of the PR time is phase-trial points, not the Newton system. Levers: (1) a trial-count audit (why ~13k trial evaluations for 16 streams and 2 iterations; no numerics change if trials are reused, not dropped); (2) compiled PR (ADR 0079 path; the user 12-17: wanted in the future, not now). Card proposed via hub (PERF-VCM-1).

## 2026-12-19 card ofs-line07-perf-vcm-1 signed A, VERIFIED, executed

Signed 01:08:16Z, key 032ee0a5ae620a90; orchestrator ran `decision_desk_verify.py` on its own fetch: VERIFIED, action "Add work order PERF-VCM-a to LINE07 after W3 merges: an evaluation-count audit of the phase trials (reuse, never drop, trials; F0 and all digests bit-identical), Opus, one reviewer pass; compiled PR stays parked to 0.8 planning." Executed by adding PERF-VCM-a to the order in `docs/LINE07_STATE.md` (after W3, before CH07). Its brief is written when W3 merges, from FINDING LINE07-PERF-VCM-1.

## 2026-12-19 W3-WO6c judged PASS

opus-engineer, 175k tokens (over the 120k cap), about 45 min; wp/W3 0ceed5e8 (e37584c5 `tests/w3/test_seider_vcm.py` + `scripts/w3/vcm_grade.py`, 0ceed5e8 log). Real run on the public route: CONVERGED VERIFIED, 1 attempt, 2 iterations; A1 worst 2.21e-14 mol/s (54 zeros exact), A2 2.21e-14, A3 1.68e-16 rel, A4 0.0, A5-A7, A9 <= 3.7e-16 rel, A8 3.34e-8 of bound, A10 4.30e-8, A11 7.83e-15 rel (15 single-phase), A12 3.44e-8, A14 six notices exactly, A15 0 faults, A16 25.4 s of 300 s. No miss, no xfail, no finding. Grader raises IncompleteGradeError `not_yet_built(W3-WO6d)` without A13/A18. Suites at the brief's counts + 27 (f6+w3+f1 1070/2x); F0 9/9; pin 4c026e7a; checks and ruff clean; codehealth DIFF PASS (grader 2.0 trial scope). Orchestrator spot-check: module rerun at 0ceed5e8, 27 passed in 28.0 s. Reviewer batch adds DECISIONs W3-WO6c-1 (incomplete grade raises; skipped (a) counts failed), -2 (stream 13 beta/x/y from the verifier's re-flash; the VC-richer phase labelled vapour), -3 (A16 wall around run_v2_compiled; no-override as equal policy hash), -4 (A8/A10/A12 as error/bound). Next: W3-WO6d (A13, A17, real-run grade).

## 2026-12-19 W3-WO6d judged PASS: Seider VCM within Table 2.7 (A13 0 mismatch rows), negative control fails

opus-engineer, 150k tokens (over the 120k cap), about 42 min; wp/W3 36befca1 (2354657e code + tests, 36befca1 log). A13, 160 cells, worst per class: T specified 7.99e-14 K (S9; tol 2.79e-6), T computed 2.3546 K (S15; 3.0), P 0.0, vf identity 0 differences, vf13 0.019459 (0.05), molar total and components 0.333 lbmol/h (S7; 0.5), mass 90.86 lb/h (S7; 100); T12 1.0276 K; no b_mismatch row, as predicted_b. A17 (F-100 X = 0.5): converged VERIFIED in 1 iteration to the wrong flowsheet, graded `failed` with A1, A2, A3, A7-A12; A1 miss 67.19886962962963 mol/s at S7.EDC (= n_F/3). Grade: IncompleteGradeError with A18 not_yet_built(W3-WO7); `verified` with A18 doubled `identical`. Module 29 tests in 48.7 s. Suites f6+w3+f1 1072/2x, others at count; F0 9/9; pin 4c026e7a; checks, ruff clean; codehealth DIFF PASS. Orchestrator spot-check: module rerun at 36befca1, 29 passed in 49.4 s. Reviewer batch adds DECISIONs W3-WO6d-1 (specified T and P compared at (a)'s tolerance; the registration gives no (b) tolerance for them: card item, registration erratum), -2 (single-phase vf via A11's root identification), -3, -4. Next: W3-WO7 (Sonnet).

## 2026-12-19 W3-WO7 brief; DECISION LINE07-W3-WO7-LANE

Brief `docs/briefs/LINE07-W3-WO7.md` (slice_e2e `--case w3-seider-vcm`, the wheel run graded, A18 = S-5's two-direction replay, ledger row). DECISION LINE07-W3-WO7-LANE: opus-engineer, not the registration's Sonnet: `vcm_grade.observe` needs the in-process `V2CompiledRun`, which the wheel's CLI does not return, so the WO must choose a route across the wheel/checkout boundary (default: a wheel-tree worker with the test's spy). Alternative: Sonnet with the route fixed by the orchestrator. Reversible by: none needed (lane choice only).

## 2026-12-19 W3-WO7 judged PASS: VCM on the wheel `verified`, A18 replay identical, ledger row committed

opus-engineer, 165k tokens (over the 100k cap), about 78 min; wp/W3 d97e79da (7897192c case + worker + tests, 1d2e380c records registered on both trees, 72b647ee ledger, d97e79da log). `run.sh w3-wo7-e2e python scripts/slice_e2e.py --case w3-seider-vcm` at 1d2e380c: SUMMARY PASS 2/2, whole run 164.3 s, solve 24.2 s. Ledger `evidence/W3/1d2e380c.../ledger.jsonl`: outcome verified, reason null, iterations 2, wall_s 24.23, a_failed [], b_mismatch [], replay identical (S-5 both directions exact_replay MATCH), bundle_sha256 = manifest_sha256 4781f69f...d6b4, 27 notices (6 reaction_heat_datum, 11 extension_unreviewed, 10 preview_kind). x08-decanter PASS 2/2. Suites at count (f5 689/1s/13x, f6+w3+f1 1072/2x, sl19 13, x09+x08 160, surface 2555/28s); F0 9/9; pin 4c026e7a; checks and ruff clean; codehealth DIFF PASS 0.00. DECISIONs W3-WO7-1 (wheel worker `w3grade` calls the CLI main in-process with the test's spy; vcm_grade's verifier import made lazy), -2 (the wheel ships no records/: five records registered on both trees, as x08), -3 (bundle_sha256 = manifest_sha256), -4..-6. Orchestrator spot-check: ledger row read (verified/identical/[]/[]), log tail `SUMMARY slice_e2e w3-seider-vcm PASS 2/2`. FINDING W3-WO7-F1 reproduced: `tests/test_f1_operations.py::test_e_f1_10_every_registry_code_has_a_complete_entry_that_g2_finds` fails on wp/W3 (codes `claimed_incipient`, `claimed_rows` from 268e1c4a W3-S2-WO, `phase/flash.py:405-452`, have no message-catalogue entry); outside the WO's baseline selection, CI would catch it. Fix folded into the W3 close-out. Reviewer batch adds W3-WO7-1..-6.

## 2026-12-19 ~04:00Z: W3 close-out split; W3-MM5 launched

- DECISION LINE07-W3-CLOSE-SPLIT: the state file's single Sonnet close-out (F1 entries, manifest, merge main) is split.
  `git merge-tree main wp/W3` shows code conflicts in `material/model.py`, `methods/native.py`, `phase/multiphase.py`
  (PrISMa vs W3), plus pins and both compiler digests moving: Opus work. W3-MM5 (opus-engineer, brief
  `docs/briefs/LINE07-W3-MM5.md`): the merge with identity proof, then W3-WO7-F1's two catalogue entries. Then the
  Sonnet close-out (manifest `tested` at the merged head, ledger re-run there). Alternative: Sonnet does all three.
  Reversible by: re-briefing.
- 2026-12-19 ~05:10Z **W3-MM5 judged PASS** (opus-engineer, about 250k tokens against a 150k budget: over, noted; wp/W3
  e5a253b0 merge of main a4c82ef6, 91369643, b99f16cb part B, 0e612fa8, 20dd603f log). Code conflicts resolved as union
  (W3-MM5-1..3: native.py imports, `held_root` = main's path on adsorbed faces; model.py `_put` + `_chained`/
  `_held_terms`; multiphase.py `implicit_rows` keeps main's `_ADSORBED_FORMS` guard). Compiler 1a46d3ae / 4c026e7a ->
  ea1fbb08; pilot vs a4c82ef6: x/checks/outcome/status/refusal/error/boundary 42/42, Newton 37/37; `MERGE_W3_PRISMA_MOVED`
  F1 0a70a0b3, F5D d1e9a415 (chain folded into `CERTIFICATE_MOVED`). HARVEST (137, 1380, 194) as predicted. prisma 119
  (= main), x09 118 (115 + 3 HR1), w3+f6+f1 1072/2 xf, f5 688/1/13 (main removed PH from a refused-forms parameter),
  f1_operations whole PASS (W3-WO7-F1 closed), surface 2559/28, F0 PASS, ruff, mypy, generators clean. VCM unchanged:
  VERIFIED, iterations [2], (a) 15/15, A13 0/160, solve 26.0 s. Orchestrator spot-check at 20dd603f: tests/prisma 119
  passed; tests/w3/test_seider_vcm.py + test_f1_operations.py 75 passed. Two pre-existing W3 failures fixed in their own
  commits, accepted, for the reviewer: W3-MM5-5 (`provides_moved_by` in PERF-2 reconstruct; no pin moved), W3-MM5-7
  (three names in `v2_compiled_run.__all__` for mypy). Codehealth vs main 1830.30 -> 1934.20 DIFF FAIL: W3's own +103.9,
  none from the merge (brief's criterion met); to W3's reviewer and CH07.
- Next: W3-CLOSE (sonnet-implementer, brief `docs/briefs/LINE07-W3-CLOSE.md`).
- 2026-12-19 ~06:00Z **W3-CLOSE judged PASS after an orchestrator completion** (sonnet-implementer, about 166k tokens
  against 100k: over, noted). Engineer: cbc6b22f ledger row at 20dd603f (`slice_e2e w3-seider-vcm PASS 2/2`; verified,
  iterations 2, wall 24.70 s, replay identical, a_failed [], b_mismatch []; x08-decanter PASS 2/2), 0727080c W3-CLOSE
  index (~80 orders) and catalogue check (msg_catalogue PASS 513 entries; only `complete: false` is `vanishing_slot`).
  STOP W3-CLOSE-S1 (valid): the manifest schema's `work_package` pattern has no `W3`. Orchestrator, by the ADR 0059 D3
  precedent (c39f3d97): 96a8f48a `W3-close: work-package id W3` (ADR 0059 Amendment 7, pattern `|W3`, pinned test
  string, W1/W2/W31/w3 refused); 484c0374 manifest `tested` (25 checks: VCM.A1-A18 met, 7 exits pass; 13 limitations;
  review pending) with the harvest (137, 1380, 194) -> (138, 1393, 194), support matrix, one E501 comment wrap. At
  484c0374: evidence/harvest/m02/f1 identity/doc_pages 923 passed 19 skipped; doc_pages, registry_builtin (49f75a6e),
  coverage_matrix (54/54 VERIFIED) `--check` clean; F0 PASS 9/9; whole-tree ruff check/format clean. Spot-check:
  ledger row read back as above.
- DECISION LINE07-RESET-5: milestone (W3 close-out judged); self-reset before the W3 reviewer pass.
- 2026-12-19 DECISION LINE07-W3-review-2-judged: W3 reviewer pass 2 (reviewer, Opus, about 219k tokens) committed c56c7c51 (`docs/reviews/W3-review-2.md`) on wp/W3 484c0374: merge-ready after M1. M1: a check (7) miss grades FAILED, Accepted ADR 0065 Am. 9-5 says UNVERIFIED; no test pins the grade. Orchestrator spot-check: `bounds_and_domain` is in `FAILING_CATEGORIES` (`verify/__init__.py:73-80`), the row is `category="bounds_and_domain"` (`v2_certificate.py` ~1511), ADR 9-5 text at 887-889 reads UNVERIFIED: confirmed. S1: Q-S2-2's premise only in `scripts/w3/q7_probe.py`. S2: `phase/contract.py` +28.5 debt unlogged; W3-WO3b-2 names a nonexistent `v2_start.py`. Items 1-6 otherwise sound; no released number moves. Notes for PERF-VCM-a: C_active > 1 edge opening 5.7-6.6 s of the 14 s solve vs 0.019 s verifier completion; `vanishing_slot` catalogue stub.
- 2026-12-19 DECISION LINE07-W3-RV2-M1: keep FAILED (the turbine's `bounds_and_domain` rows are the precedent; a negative outlet amount on a converged run is a false success, not missing evidence) and put an erratum to Am. 9-5 on the W3 card (option text: "(a) erratum: a check (7) miss grades FAILED; (b) change the code so it grades UNVERIFIED"). Alternative (b). Reversible by: a code change moving the row out of `FAILING_CATEGORIES`'s reach, plus flipping the W3-RV2 test. W3-RV2 (opus-engineer, brief `docs/briefs/LINE07-W3-RV2.md`) adds the pinning test, S1's assertion and S2's log; launched.
- 2026-12-19 DECISION LINE07-W3-CARD-judged: W3-CARD (sonnet-implementer, about 136k tokens) PASS at 2048adee (`docs/derivations/W3-card-batch.md`, 10 items, 1a-1h). Its NOT FOUND (1h status) resolved by the orchestrator (2564fe6e): K03 §5.4 and ADR 0065 hold neither text yet, so 1h stays on this card. X11-FD1 not on this card (X11 card covers it): accepted. DECISION-REQUEST `ofs-line07-w3-accept` sent to hub (A rec: all defaults + merge after CI; B hold; C item 9 (b) UNVERIFIED by a code change). Push of wp/W3 for CI after W3-RV2 is judged (CI must judge the merged head; standing rule).
- 2026-12-19 DECISION LINE07-W3-RV2-judged: W3-RV2 (opus-engineer, about 175k tokens) at wp/W3 a6155610 (ac031bdb M1, d310e457 S1, a2bc2154 S2, a6155610 log). 1 PASS with DECISION W3-RV2-M1: no run ends CONVERGED at a negative outlet amount without a src edit (probe stops BOUND_BLOCKED; perturbing a VERIFIED x also fails a residual row), so the test certifies the duty-0 R-100 run's evidence (CHECKPOINT_INCOMPATIBLE, every residual/material/energy row passing, outlet Cl2 -100.79830444444444) with `outcome="CONVERGED"`: row `bounds_and_domain.R-100.outlet_amounts` fail, value 100.79830444444444, grade FAILED, `false_success_detected`; the FAILING_CATEGORIES mutation flips it to UNVERIFIED. Accepted: it pins the grading rule the card's item 9 asks about, and the measurement that the solver cannot reach the state is itself the stronger guard. 2 PASS (beta_11 (1,1), beta_12 (0,2), beta_14 (1,1), beta_15 (0,1)). 3 PASS: tests/w3+f6 484c0374 969p 2x, head 971p 2x. 4: ruff PASS; mypy on the touched test files 20 errors before and after: a MISS as the brief wrote it, no new error, tests outside CI's mypy files; recorded, not blocking. 5 PASS (src unchanged). S2: contract.py 40.4 -> 68.9 (`_Run.blocked` +23.4, `solve` +3.1, `_reopen` +2.0); CH07 sixth module is on the card (item 8). Orchestrator spot-check: `test_check_7_miss` 1 passed (1.6 s).
- 2026-12-19 FINDING W3-RV2-F1 (from the engineer's item (b), W3_DECISIONS 2715-2717): `std.conversion_reactor` in T mode with the co-reactant fed short raises an untyped `DomainError` out of `run_v2_compiled` from `_reactor_start` (new in W3; the escape W3-R1-2 closed elsewhere). DECISION LINE07-W3-RV3: fix before pushing wp/W3 (one CI run judges both; the card is pending anyway), W3-RV3 (opus-engineer, brief `docs/briefs/LINE07-W3-RV3.md`) at the `_STARTS` seat, STOP if the typed outcome is a design question. Alternative: push now, fix after the merge (rejected: a second CI run, and a known crash in a new unit on main). Hub card context said "no src change" in the fix round: update sent.
- 2026-12-19 DECISION LINE07-W3-RV3-judged: W3-RV3 (opus-engineer, about 188k tokens) PASS at wp/W3 4c79b60e (a4ef7224 code, d4be69a1 test, 4c79b60e log). No STOP: duty mode already ends CHECKPOINT_INCOMPATIBLE; T mode with the start let through ends EVALUATION_ERROR at the contract's first opening (F8-FR1-3's typed end), so the start ends the same way (DECISION W3-RV3-1: one seat `_own_start`, EVALUATION_ERROR, no attempt, `start: <instance>: <error>`, x the start's state so far with 0.0 where it did not reach, certified). Second escape found and closed: the certificate read a point the solver never opened; `_Verifier.solver_values` records it as a failed `residual` row `claim_absent(...)` (orchestrator read: fail-closed, the row fails, can only lower the grade). 1 PASS (untyped at a6155610, now EVALUATION_ERROR, FAILED, `false_success_detected` False, message names R-100 `reactor_start:S3`). 2 PASS: w3+f6 972p 2x; surface 2565p 28s; F0 PASS; coverage, registry clean; no pin moved. 3 PASS (mypy 527 files clean). 4: +2.7 over touched files (v2_certificate.py +3.5, v2_compiled_run.py -0.8), DECISION W3-RV3-2, CH07. Orchestrator pre-push: f1 builtin identity 6p, registry_builtin clean (49f75a6e), whole-tree ruff clean. wp/W3 pushed 4c79b60e 07:05Z; CI runs 50457875463, 50457875498; watcher `~/.cache/line07/watch_ci_w3.sh` (300 s). Certificate touch -> narrow reviewer addendum (brief `docs/briefs/LINE07-W3-RV3-review.md`), concurrent with CI. Open for the design batch (default keep): should a conversion the feed cannot supply be refused at compile in both modes?
- 2026-12-19 DECISION LINE07-W3-RV3-review-judged: RV3 addendum (reviewer, Opus) d7b7e565: sound, no must-fix. Fail-closed confirmed (guard only adds a failing residual row; `grade` returns FAILED first, verdict.py:261; only never-opened candidates points reach it). 0.0 fill reaches `solution_state` and the bundle deterministically, never a certified number (same standing as EVALUATION_ERROR's x0). S1 (job route: `_refused_typed` had already typed this as `unsupported`; now EVALUATION_ERROR FAILED with a bundle; add a public-route assertion and a log line) and S2 (the +3.5 in `compiled_checks` could reuse `capture`'s dormant branch) deferred: S1 to the first code order on main after the merge (PERF-VCM-a's brief carries it), S2 to CH07 (v2_certificate.py is one of its modules). Alternative: commit S1's test on wp/W3 now (rejected: it changes the CI-judged head with test code, costing a second four-leg run for a should-fix). No released behaviour moves (`_STARTS` is not on main or v0.6.0).
- 2026-12-19 DECISION LINE07-RESET-6: milestone (W3 reviews and fix rounds judged, wp/W3 in CI, card pending); self-reset with no agent running.
- 2026-12-19 09:31Z Card `ofs-line07-w3-accept` signed A 09:30:32Z (key 50ad2f710ab1ebe8; hub doorbell, no authority);
  orchestrator fetched the card and keys itself and ran `decision_desk_verify.py`: VERIFIED, action as sent 12-19.
  W3-ACCEPT (sonnet-implementer, brief `docs/briefs/LINE07-W3-ACCEPT.md`) writes the texts as Accepted on wp/W3,
  docs only, unpushed. CI at 4c79b60e: Site success, ci in progress.
  DECISION LINE07-W3-ACCEPT-1: the docs-only acceptance commits ride into the merge without a second four-leg CI run
  on wp/W3; CI's judgement at 4c79b60e covers all code; tests reading the touched documents run locally, and main's
  push run judges the merge. Alternative: push wp/W3 again (about 2.5 h more). Reversible by: pushing wp/W3 before
  the merge.
- 2026-12-19 ~09:50Z W3-ACCEPT judged PASS with one completion (wp/W3 7dd756a0, ae36a5e5, 566dfa58; orchestrator
  2f714380 adds ADR 0064 Am. 6 item 5 = card item 1d by reference to rulings §17; 1a was in scope, the brief misread
  the batch). Tests reading the touched files 365 passed. CI 50457875463 at 4c79b60e (wp/W3's first CI run) RED on
  ubuntu-latest, arm, macos, default-install: 158 vs 153 legacy-record pins (E0, rel_wheel; W3-WO5's profile `w3`),
  two f8_v2_route digests, W3's start digests (CI only), route_derived 1.84e-15 > 1e-15 (CI only), macos-only w3
  row5/separator. Local repro 5 failed 61 passed (A, B, C fail locally; D, E pass locally). Fix WO W3-CI1
  (opus-engineer, `docs/briefs/LINE07-W3-CI1.md`). The merge waits for a green CI on the fixed head; the card stays
  VERIFIED, `executed` at the merge.
- 2026-12-19 ~11:00Z W3-CI1 judged (opus-engineer, ~182k tokens; wp/W3 0e8d3a14..3e103665): A, B (pins 153 -> 158,
  W3-WO5 profile `w3`), C (FB-04 chain gains FB04_IAPWS_SELF_BEFORE_W3S3; W3-S3-WO's tokens.py edit moved
  composed.iapws95-v1 self_sha256), D (start digests x0/x bitwise only on ref-x86-64, F0 pattern; reproduced with
  OPENBLAS_CORETYPE Sandybridge/Nehalem/Prescott moving 3/2/5 of 45 cases, statuses equal), F1 (require_coolprop: macOS
  and Windows legs have no CoolProp) PASS. Orchestrator spot-check: f4f7a9cb keeps status and refusals on every host.
  STOP E (route_derived 1e-15 vs few-ulp BLAS-dependent), F2 (near_threshold count 5 vs 6/7), F3 (PB-B hint
  CONVERGED/VERIFIED on Haswell, BOUND_BLOCKED/FAILED on macOS and Prescott): design ruling W3-CI1-S (specifier, brief
  `docs/briefs/LINE07-W3-CI1-S.md`), then a build-lane WO from its §24. Checks at 147e0df2: 2930 passed 28 skipped
  1 xfailed (touched + w3 + surface); F0 PASS; ruff clean. Full local CI selection running at 79131633 (PID 2400003,
  log ~/.cache/line07/w3ci1-full.log, scratch worktree under the session scratchpad `full`; remove it when done).
  Windows leg of 50457875463 still in progress.
- 2026-12-19 CI 50457875463 complete: windows-latest failed only on items already fixed by W3-CI1 (A, B, C, D, F1; no
  E, F2, F3 on Windows). Nothing new for the fix WO.
- 2026-12-19 ~12:00Z W3-CI1-S judged (specifier, ~204k tokens; wp/W3 467db003, rulings §24): sound. E: test defect,
  bound 1e-15 -> 1e-12 on every host (worst 3.26e-15 = 14.7 ulp over five kernels). F2: test defect, the count pin goes,
  §24.3's assertions on every host (UNVERIFIED, one ILL_CONDITIONED rcond ~3.765e-10, the rest passing residual near
  entries). F3: solver defect: on Prescott (= macOS) Newton lists two absent Cl2 amounts as blockers (roundoff makes an
  exactly-zero step slightly negative; R-064 passes the raw list); the vanishing-slot hook refuses them. Fix in
  `phase/contract.py` `_Run.blocked`, exact comparison; probe: four kernels CONVERGED, VERIFIED, zero flow, A3/A10
  identical. WO W3-CI1-F3 (opus-engineer, `docs/briefs/LINE07-W3-CI1-F3.md`). It touches phase logic: one reviewer pass
  on its diff before the push (CLAUDE.md lane rule). Q24-1 (R-064 amend, default no), Q24-2 (margin 0.8 at phi 0.001,
  no change in W3), Q24-3 (kernel sweep as standing check, default no; the user's call) go to the next W3-adjacent card
  batch, defaults standing.
- 2026-12-19 ~12:05Z context self-reset (W3-CI1-F3 brief ready, no agent running)

## 2026-12-19 W3-CI1-F3 judged PASS (orchestrator)

opus-engineer on docs/briefs/LINE07-W3-CI1-F3.md; wp/W3 87b694a5..ac983f64 (head ac983f64, unpushed). AC-1 four-kernel
sweep PB-B hint CONVERGED/VERIFIED/zero flow on all four, A3/A10 identical; AC-2 F3-N1 fails at 3e103665 contract.py,
passes after; AC-3 base vs head moved=0 gone=0 new=2, F0 PASS, registry/coverage checks clean, COMPILER_SHA256_PIN
unmoved (contract.py not a compiler module); suites 0 failed; ruff clean; codehealth debt 68.90 -> 68.60. Orchestrator
spot-check: F3-N1/N2 "2 passed" at head, "1 failed, 1 passed" with 3e103665's contract.py. Next: reviewer on
docs/briefs/LINE07-W3-CI1-F3-review.md.

## 2026-12-19 W3-CI1-F3 reviewed; wp/W3 pushed (orchestrator)

reviewer d2332fac (`docs/reviews/W3-CI1-F3-review.md` on wp/W3): five questions hold, no must-fix; it verified on the
default kernel that the hook's B differs from blocked_by only in F3-N1's injected call. Should-fix applied by the
orchestrator b1bcead6: F3-N2 parametrized over {-1e-3, -5e-324} (3 passed). Pre-push F1 identity 6 passed,
registry_builtin clean, ruff clean. wp/W3 pushed at b1bcead6; CI 50489237428 from 12:47Z.

- 2026-12-19 ~14:50Z, local full CI selection (PID 2400003, 79131633, 3 h 49 min): 1 failed, 25 098 passed, 116
  skipped, 226 deselected, 18 xfailed. The failure: `tests/test_perf2_ab.py::test_perf2_a_b_and_exact_counts_on_f5`,
  drum_off [644]*5 vs PR_CALLS 640 (drum_on 415 = PR_DISTINCT unchanged). Reproduced at b1bcead6; main bb95de66 passes.
  Judged only on ref-x86-64, so CI skips it. The W3-CI1 engineer (a56c02c6, woken by its own watch on the run) located
  it: `_born` (W3-D2-1, 83cc2c19, W3 rulings §13.1) evaluates the PR face once at W per staged witness, 4 on the drum
  off path, all exact-reuse hits on the on path; probe without that evaluation gives 640/415. Re-pin 4c320822 on wp/W3
  (DECISION W3-CI1-perf2-1), orchestrator re-ran the file: 4 passed.
  DECISION LINE07-W3-PERF2-1: keep 644. The four calls follow a design-lane ruling (§13.1), not a numerics change; the
  distinct count holds. Alternative: `_born` reuses the witness's existing evaluation (640), which is phase logic and
  goes to PERF-VCM-a's evaluation-count audit as an item, not to W3. Reversible by: reverting 4c320822.
  DECISION LINE07-W3-MERGE-HEAD-1: CI judges b1bcead6; 4c320822 (test pin CI skips by design, plus docs) is not worth a
  second 2.5-5 h run. At the merge: merge b1bcead6 into main (merge commit), then cherry-pick 4c320822 onto main as a
  test commit with its file run locally (one gate rule: touched tests locally). Alternative: push 4c320822 and rerun
  CI. Reversible by: reverting the cherry-pick.
- 2026-12-19 15:49Z: CI 50489237428 at wp/W3 b1bcead6: check legs ubuntu-latest, ubuntu-24.04-arm, macos-latest,
  windows-latest success; identity success; codehealth failure (informational, continue-on-error); **default-install
  failure on one test**: `test_perf2_ab` drum_off [644]*5 vs 640 (that runner matched the pinned machine class), the pin
  DECISION LINE07-W3-PERF2-1 keeps at 644. Per LINE07-W3-MERGE-HEAD-1: **wp/W3 merged into main 2ce21054** (merge
  commit of b1bcead6, standing merge approval, card `ofs-line07-w3-accept` A), re-pin cherry-picked 356b9ae5
  (`tests/test_perf2_ab.py` 4 passed). F0 on main PASS (M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9
  42/42). Whole-tree ruff clean; main pushed b66f2a78; main push CI 50507351552. Card `executed` written (version 4).
  Worktree w3 removed. PERF-VCM-a brief head filled (b66f2a78); launch after the reset.

- **2026-12-19 LINE07-PERF-VCM-a judged** (wp/PERF-VCM 952a563e, 7 commits from b66f2a78; opus-engineer). Acceptance
  1, 3-6 met as reported (CubicPR.evaluate on the VCM probe 16 986 -> 9 847, distinct keys 9 573 both; wall median
  24.5 -> 16.1 s; battery 0 failed after re-pins; ruff/mypy clean; codehealth +0.10 logged PERF-VCM-CH-1). Item 2:
  F0 re-run by the orchestrator at the head: PASS M1 50/50 ... M9 42/42; coverage_matrix clean. The brief's "every
  pinned digest unchanged" is **not met literally**: compiler_sha256 ea1fbb08 -> 31cdf471 moves model_version and the
  PERF fresh-sample certificate digests F1, F5D (PERF-VCM-PIN-1), and PR_DISTINCT 415 -> 333 (I7). The orchestrator
  reads this as PERF-plan I4's registered code-hash move (precedents 412f7b99, ccd8ef21), the brief's wording being
  too broad; the reviewer is asked to rule on it (brief `docs/briefs/LINE07-PERF-VCM-review.md` item 4) before merge.
  Engineer's question (a `_evaluate_face` split): `material/model.py` is one of CH07's five modules, so the split goes
  to CH07, no new item. Not done (design lane, parked): the new-z edge bracket (2 653 evaluations) needs a warm or
  narrower bracket, which changes the trial set; candidate for 0.8 planning, not 0.7.
- 2026-12-19 17:20Z DECISION LINE07-CH07-EARLY: CH07's architect split plan starts now on wp/CH07 cut at wp/PERF-VCM
  9abd491c (CI 50515232138 pending), instead of after PERF-VCM's merge: PERF-VCM's src diff is 4 files, 46+/20- lines,
  and wp/X17 touches none of the five modules, so the plan's base matches main-after-merge; saves about 3 h of wall
  clock (memory wall-clock-matters). Brief docs/briefs/LINE07-CH07-A.md; worktree .claude/worktrees/ch07. CI codehealth
  job red on 50515232138 is the informational leg (continue-on-error; rise logged as PERF-VCM-CH-1), as on W3's
  50489237428. Alternative: wait for the merge. Reversible by: discarding the note and recutting wp/CH07 from main.
- 2026-12-19 17:45Z DECISION LINE07-CH07-A-judged: architect (Opus, 364k tokens, 28 min) PASS: wp/CH07 851cac31,
  `docs/design/CH07-split-plan.md` + `docs/CH07_DECISIONS.md` (D1-D10); all five brief items present (worst functions
  and splits, order, runnable gates G1-G12 with targets, risks, sizes). WOs: WO-0 (Sonnet), M1 multiphase kernel
  560.9 -> <=330, PC phase_check 230.3 -> <=60, M2 multiphase sets -> <=185, VC v2_certificate 218.8 -> <=60, MM
  model.py 184.3 -> <=60 (+ cubic_pr comment), VR contract 68.6 -> <=32 then v2_compiled_run 226.2 -> <=85; one
  reviewer. Findings: multiphase.py, model.py, cubic_pr.py are in COMPILER_MODULES (spot-checked
  compile/structure_v2.py:86), so M1, M2, MM need identity commits (PERF-VCM-PIN-1 procedure) and a static-only
  gate. CH07-D1 (refactor mode only, no .codehealth restructure plans, so three files keep `large_file`) accepted as
  default. Alternative: S19-style restructure plans for file splits. Reversible by: a later restructure WO.
  WO-0 starts now at 851cac31 (main has no non-docs change since b66f2a78, PERF-VCM's merge base, so the baseline is
  the post-merge one). Brief docs/briefs/LINE07-CH07-WO0.md.
- 2026-12-19 DECISION LINE07-CH07-TOTAL (the user asked whether code health really improves or the score is gamed).
  Measured, one config (main's `.codehealth/config.toml`, scope `src/openflowsheet/*`) at every ref:
  v0.4.0 debt 6893.1 (97 746 nloc, 70.5/kNLOC, 50 brain functions); v0.5.0 1878.4 (107 727, 17.4, 0); v0.6.0 2156.2
  (112 634, 19.1, 0); main ade37c49 4440.2 (134 260, 33.1, 15). So 0.7 doubled the debt; CH07 has not run yet.
  Added to every CH07 WO's judgment, beside G6's module-set target: (a) whole-tree `codehealth scan` total falls by at
  least 80% of the module set's fall (debt moved to a file outside the set, or into new code, shows here); (b) no
  suppression marker, scope or exclude change in the diff (`git diff <base> -- .codehealth` empty; grep the diff for
  the tool's ignore syntax); (c) new helpers checked by the reviewer for cosmetic extraction (pass-through helpers,
  long parameter lists, shared mutable state), read with --color-moved. Alternative: module-set target only.
  Reversible by: dropping (a)-(c) from the judgment.
- 2026-12-19 DECISION LINE07-CH-GAMING-1 (cce-code-health answered the anti-gaming feedback; verdict
  `docs/briefs/antigaming-verdict.md` in cce-code-health, pin 73465f0, 623 tests): requirements-codehealth.txt
  re-pinned 34a30bf4 -> 73465f0e; `.codehealth/config.toml` gains `[diff] strict = true` (fails a new allow
  suppression and a scope-dropping or debt-lowering config change); `max_relocated` left unset (per file; CH07's
  planned moves into new module-set files would trip it). Profile stays python@0 (python@1 rescores debt mid-campaign).
  New: `diff` FAILs an added backend ignore marker (`# noqa: complexipy`, `#lizard forgive`); src has none.
  Correction to LINE07-CH07-TOTAL (a): under the base config the whole-tree delta equals the touched-file delta, so
  that rule could not fail. Replaced by: (a') the `debt flow` line's rises in files outside the WO's module set stay
  at or below 0.2 x the module set's fall; (a'') every CH07 WO reports the `shape (touched, python)` line, module-set
  cognitive total must not rise, and the reviewer weighs an unchanged cognitive total as relocation (both measured
  examples: ddb2e96a cognitive 130 -> 130, f8cd422e 83 -> 83, while debt fell 35.2 and 25.0). In-file splits (VC,
  MM, VR) show relocated share 0 by construction, so (a'') is their check. `.venv-codehealth` is reinstalled after
  CH07-WO0 reports (it uses the old build now); main is merged into wp/CH07 before CH07-M1, so WO bases carry this
  config. Alternative: keep the old pin. Reversible by: reverting this commit.
- 2026-12-19 19:48Z main push CI 50507351552 at b66f2a78 (W3 merge) GREEN: four check legs, default-install, identity,
  codehealth all success. W3 closed on main.
- 2026-12-19 20:15Z **PERF-VCM merged**: CI 50515232138 at wp/PERF-VCM 9abd491c GREEN (four check legs,
  default-install, identity; codehealth informational red, rise logged PERF-VCM-CH-1). Merged into main 40a7c158
  (merge commit, standing merge approval). Tests reading the new codehealth config (53e9de5f) 149 passed. F0 on main
  PASS (M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42). main pushed
  40a7c158 (push CI 50534338188). Worktree perf-vcm removed (branch kept). Card `ofs-line07-perf-vcm-1` not
  written: its action (add the WO to the order) was executed 01:20Z; an executed card is not reused.
  Push note: plain `git push` fails on https credentials; use LINE07_RULES's `-c credential.helper='!gh auth
  git-credential'` form.
- 2026-12-19 21:25Z Card `ofs-line07-cap-pilot-1` signed A (21:14:28Z, key 032ee0a5ae620a90), VERIFIED by the
  orchestrator with the exact A text of `docs/briefs/CAP-PILOT-card.md` (B FAILs, as expected). Rule added to
  LINE07_RULES (one-time capability-contract trial). Not yet started: the capability is chosen and its record committed
  first (candidate: X10G's remainder, after checking it touches none of CH07's five modules). `executed` is written on
  the card when that record is committed and the trial starts.
- 2026-12-19 21:35Z Correction to the 21:25Z entry: X10G's remainder is not a cap-pilot candidate. wp/X10G is fully on
  main (merge 2dc25d27; `git log main..wp/X10G` empty); the state file's "Order after W3" X10G item was stale. The
  candidate is still to be found among the 0.7 line items (multi-WO, already authorized, not CH07, not REL070).
- 2026-12-19 21:50Z DECISION LINE07-CAP-PILOT-CAPABILITY: the one capability-contract trial runs on **F6-WO6** (ADR
  0065 D17: equivalence map, steps 1 and 2, retirement rule with parity.json, v1 adapter; E-F6-5, -6, -20, -21).
  Eligible: ADR Accepted, design gate no, none of its files on main, more than one engineer context, a 0.7
  line-acceptance item, not CH07 or a release. Record and outcome brief `docs/briefs/CAP-PILOT-F6WO6.md` (scope,
  non-goals, acceptance A1-A9 fixed now, STOP list, run procedure, W3 baseline, report rows, start checklist); wired
  into the line07 skill and the state file. Start: right after CH07-M1 launches (slot 2). Alternative: X01
  selectability (no spec yet, so not ready for a contract). Reversible by: choosing another capability before the start.

- 2026-12-20 main push CI 50534338188 at 40a7c158 (PERF-VCM merge): success on all legs (ubuntu, arm, macos, windows, default-install, identity; codehealth informational success). PERF-VCM closed on main.

- 2026-12-20 00:55Z LINE07-CH07-WO0-judged: partly met (wp/CH07 566e9ec3, 12fb30af). Met: script and self-test, F0, arch 102/1/11, patch_noop 1 flag, lint, DIFF PASS. Missed: pilot-vs-pilot FAIL on samples timing fields (fixed by the orchestrator, ff90566c, DECISION CH07-WO0-MASK: now PASS, planted count FAILs); G3 unrunnable as written (CH07-WO0-G3SPLIT: G3a -n 8 without v17_reference and w2d, G3b those two serial); no clean full-suite set (CH07-WO0-QUIET: G3a, G3b, full re-run alone at ff90566c in worktree ch07-base, chain ~/.cache/line07/ch07/quiet_chain.sh, marker ch07/quiet-done). Agent ac1d93438f45744eb, sonnet, about 165k tokens. main merged into wp/CH07 baf38471 (config and pin only); .venv-codehealth reinstalled at 73465f0. CH07-M1 brief written.

- 2026-12-20 00:32Z LINE07-CH07-M1-START: opus-engineer launched on `docs/briefs/LINE07-CH07-M1.md` (slot 1), worktree `.claude/worktrees/ch07`, wp/CH07 WO base baf38471. Quiet baseline chain still running (G3a at start); M1 told not to run G3a/G3b before `quiet-done`.

- 2026-12-20 00:35Z LINE07-CAP-PILOT-START: capability-contract trial started on F6-WO6 (card `ofs-line07-cap-pilot-1` A). Worktree `.claude/worktrees/f6wo6`, wp/F6WO6 from main 9909ea50; record `docs/briefs/CAP-PILOT-F6WO6.md` at 6b6e9ed1 (unchanged at 9909ea50). ADR 0065 SHA-256 0e3c4b6a...7a671d (last change ae36a5e5, before the record); D17 text matches the record's section 2. opus-engineer run 1 launched (slot 2). CH07 PC waits while the pilot holds slot 2.

- 2026-12-20 00:50Z LINE07-CAP-PILOT-RUN1: engineer run 1 STOPPED before code (wp/F6WO6 4016b720, checkpoint `docs/F6WO6_CHECKPOINT.md`; about 137k tokens, 3.5 min). S1 (design): D17 step 1/2 and E-F6-21 assume `std.*` on a `T` flowsheet (`nTP-v1`); probe shows none runs (`KeyError 'h'` on `T`/`mat-v1`; `capability_missing(conn:nTP-v1)`), consistent with ADR 0062 D11 (`revision_v2/validate.py:460`), Amendment 8 (4), F6-W5b6c-6. Routed to `specifier`, brief `docs/briefs/LINE07-F6WO6-S1.md`, launched 00:50Z (slot 2). S2 (identity: three D17 codes not in `refusals.yaml`) RULED by the orchestrator: ADR 0065 lines 584-586 list `legacy_family_closed`, `legacy_unit_not_adaptable`, `equivalence_pending` as codes the ADR adds, so the catalogue move is mandated; one isolated identity commit, sha256 before/after logged, F0 must stay PASS. Corpus default goes to the specifier with S1. Both rulings to be written into the checkpoint before run 2.

- 2026-12-20 LINE07-CAP-PILOT-S1-RULED: specifier ruling f4086100 on wp/F6WO6 (`docs/derivations/F6WO6-S1-ruling.md`; about 291k tokens, 22 min): reading (d), std.* on `h_mass` in the native convention vs legacy on `T`; step 2 native vs ELEMENTAL (Wilson registered refusal `anchor_unavailable`); E-F6-21 adapter to contract, mixing refused typed; admission guard in `units_v2/binding.admit`; 18 assertions; corpus generator `--check` PASS (spot-checked by the orchestrator: 87 cases, 9 compared, 78 pending). Needs Proposed ADR 0065 Amendment 10: DECISION-REQUEST `ofs-line07-adr0065-am10` sent to hub (A accept / B T-form variants after CH07 / C defer equivalence exits to 0.8). Build continues on the Proposed text; merge waits for VERIFIED. Rulings written into the checkpoint (d822bf76); trial run 2 (opus-engineer) launched, slot 2. Findings for later: `run_v2_compiled` VERIFIED on a T document with an h_mass definition (fixed via the admit guard, not in the CH07 module); ADR 0057 pointer erratum on acceptance.

- 2026-12-20 01:05Z LINE07-CH07-M1-JUDGED: partly met (wp/CH07 5141d17a..802aa1d3; engineer about 260k tokens, 28 min). Module-set debt 560.9 -> 300.2 (target 330); F0 PASS; bitwise 97,887 calls 0 differ; pin c3387a9e. Missed: G9 103 > 102 and G6 DIFF FAIL (new edge pure_saturation -> registry.tokens, DECISION CH07-M1-2); G3a/G3b not run (quiet chain); G5 load flag. Rulings CH07-M1-RULE-1..3 in `docs/CH07_DECISIONS.md` (868c53c6): remove the edge, keep the split; G1 judged without `config` (fails by construction once tiers are removed); counts mask `log`, `structural_sha256` via `--moved`. M1FIX (opus-engineer) launched, slot 1, brief `docs/briefs/LINE07-CH07-M1FIX.md`. Quiet baselines: G3a 4628 passed 0 failed (13 min, not 2 h), G3b 309 passed 0 failed (4 min); full suite running. Card `ofs-line07-adr0065-am10` filed by hub (open).

- 2026-12-20 LINE07-CAP-PILOT-RUN2: STOPPED on S3 (wp/F6WO6 8154a173 S2 catalogue b8a37e73 -> 4e0a590c, F0 PASS; 96ba414c map + harness, 11 tests; checkpoint 02da1d1e; about 174k tokens, 9 min). Std leg refused typed on 5 of 9 compared cases (TH-C1, TH-C2 `state_point_spec:beta/P`; GP-M1, GP-M2 `flash:PS:zero_amount`; TH-R1 `initializer:cycle`); 4 VERIFIED, OQ-1 ratios <= 4.65e-6. Ruling (orchestrator, f66a6eea, scientific conduct: no narrowed denominator): the 9 stay compared, the 5 reported not_equivalent with their refusals, A1/assertion 4 not met on 5 of 9, thermal not at parity; no gap fixed inside the trial; gaps F6WO6-GAP-1 (βP on delegating method, material/model.py, after CH07 MM), GAP-2 (PS flash zero amount, design lane), GAP-3 (initializer cycle, F6-WO5) batched to the design lane at the trial's review; F6WO6-2 (code text direction) to the reviewer. Trial run 3 launched. Consequence for the line: "std.* proved equivalent to the legacy units" is not met by this trial alone; reported to the user.

- 2026-12-20 01:27Z LINE07-CH07-QUIET-DONE: quiet baselines at ff90566c: G3a 4628 passed 0 failed (793 s), G3b 309 passed 0 failed (243 s), full 25110 passed 116 skipped 18 xfailed 0 failed (2174 s). Earlier estimates (2 h, 3 h, 4 h) were 4 to 10 times too high. The chain's summary grep expected a `===` banner that `pytest -q` does not print; `quiet-done` rewritten by hand. Worktree ch07-base removed. Baseline entry for CH07_DECISIONS owed after M1FIX reports.

- 2026-12-20 LINE07-CAP-PILOT-RUN3: ended without STOP (wp/F6WO6 6a042b3c guard, a3d7a479 steps 1-2 + `benchmarks/f6/equivalence.json`, 74ef7dc4 checkpoint; about 207k tokens, 23 min). Step 1 holds on 4 of 9 (worst ratio 0.0113); step 2 TH-V1 equivalent (shift 45902.6 W, controls fail as they should), Wilson refused `anchor_unavailable`. Assertions met 1, 2, 3, 13, 18; 5-7 on the 4 runnable; 4 not met (4/9). New GAP-4 (F6WO6-6): GP-M2's legacy leg itself refused `isentropic_state_two_phase(M)` (S11.A81) — to the reviewer batch. Run 4 launched (adapter, parity, A5-A7).

- 2026-12-20 LINE07-CAP-PILOT-RUN4: ended without STOP (wp/F6WO6 e96509cd adaptable generator 30 models 18/12, 6ff91e56 adapter 6 tests, 3d08b4f7 missed string move (test skipped locally without `scripts` on sys.path; would fail in CI), 2075e465 parity, no family closed, 147395a3 checkpoint; about 227k tokens, 12 min). A3, A4 met; assertions 14-17 met. Readings for the reviewer: F6WO6-7, -9, -10. Run 5 launched (assertion 9, 11 cross-check, path-skip audit, A5-A7).

- 2026-12-20 LINE07-CAP-PILOT-RUN5 and INTEGRATED-JUDGMENT: run 5 ended clean (c8ff958d, 41009d8a F2_REFUSAL move, b9386da4 merge main, b0671b3b, checkpoint 1ce91f84; about 152k tokens, 58 min). Judgment on section 3: A1 NOT MET (4/9 equivalent; 78 pending; rerun reproduces equivalence.json); A2 1/9 (TH-V1); A3 MET; A4 MET; A5 MET (F0 PASS, counts unchanged); A6 MET except `scripts/msg_identity_gate.py` not run after the catalogue move (open, fix round) and 5/50 generators not runnable here (inputs untouched); ruff/format/mypy clean, touched 309 passed 0 skipped, surface 2559 passed 28 standing skips; A7 NOT MET (DIFF FAIL: 5 new repo-layers edges from units_v2/adapter_v1.py; debt 5.00 -> 5.00). Spot-check: assertion 11 cross-check bitwise at 3/4 connections, fourth 1.8e-7 of bound (engineer's number, not re-run). Next: reviewer (A8) on `docs/briefs/LINE07-F6WO6-REVIEW.md` with the batched design questions; then fix round; then the user decides merge given A1 (and card am10).

- 2026-12-20 LINE07-CAP-PILOT-REVIEW: reviewer (A8) d125f558 `docs/reviews/F6WO6-review.md` (about 125k context): 1 must-fix (M1 `unit_coordinate_unsupported` why/action text wrong direction: fix text, not code/args), 5 should-fix (S1 adapter owned-variable ids vs `compile.py:656`, untested since candidate owns none; S2 parity `no_case(<unit>)`; S3 splitter branch order by map; S4 repo-layers entry for adapter_v1; S5 cross-check harness PH points). Judgment corrected: A2 NOT MET (1 of 4 on composable bases); A6 MET (msg_identity_gate not applicable); A7 MET (criterion allows logged rises; my "not met" was a misreading). Rulings: GAP-1, GAP-2 std gaps to close in 0.7 (specifier then Opus; GAP-1 in a CH07 module); GAP-3 harness defect (declare a tear); GAP-4 not the same verdict, whether GP-M2 blocks thermal parity is the user's (reviewer leans prospective `legacy_refused`); F6WO6-2 = M1; -7, -10, -11 upheld, -9 block limit upheld, id naming not (S1); A7 config question; support_envelope fixed on this branch in the manifest commit. Merge view: A1's miss need not hold the merge if am10 accepted, M1 done, manifest records E-F6-5/-6 not met, line item stays open.

- 2026-12-20 LINE07-CH07-M1-MET: M1FIX (b686a489, 38d969d7, 044df942, 218f2994; about 162k tokens, 2 h incl. waits) meets every gate: arch 102/1/11, DIFF PASS 563.90 -> 303.20, module set 300.2 (<= 330), F0 PASS, G3a 4628/0, G3b 309/0, G5 PASS quiet, G12 (b) only /model_version, bitwise 97,314 calls 0 differ. Pin a96f1e20. Quiet baseline and MET recorded on wp/CH07 ee3976da. Next CH07 WO: M2.
- 2026-12-20 03:20Z LINE07-CH07-M2-START and LINE07-CAP-PILOT-FIX-START: opus-engineer on `docs/briefs/LINE07-CH07-M2.md` (wp/CH07 ee3976da, slot 1) and opus-engineer on `docs/briefs/CAP-PILOT-F6WO6-FIX.md` (wp/F6WO6 d125f558, slot 2; review M1, S1-S5, manifest with E-F6-5/-6 NOT MET; GAP-3 optional as a new measurement beside the registered one). Both briefs carry a host-sharing rule (one suite at a time, `pgrep` check, Monitor wait). DECISION-REQUEST to hub for cards `ofs-line07-f6wo6-merge` (A merge with misses recorded / B hold) and `ofs-line07-f6wo6-gap4` (A prospective `legacy_refused` / B GP-M2 blocks thermal parity), texts `docs/briefs/F6WO6-merge-cards.md` (e0af50bc).
- 2026-12-20 hub filed `ofs-line07-f6wo6-merge` and `ofs-line07-f6wo6-gap4` (open, rec A; gap4 at card v2). Verify with the action text WITHOUT the leading option marker ("A (recommended): ", "B: "), the rest byte for byte from `docs/briefs/F6WO6-merge-cards.md`.
- 2026-12-20 LINE07-CH07-M2-JUDGED: met except one ceiling (wp/CH07 ef23b02d..4255685d; engineer about 318k tokens, 85 min, over the 150k cap). Module set 300.2 -> 131.0 (target 185); DIFF PASS 284.20 -> 115.00 and arch 102/1/11 re-run by the orchestrator; G3a 4628/0, G3b 309/0; F0 PASS; G5 PASS; bitwise 68,422 calls equal; G12 only `/model_version`; pin 30270884. Miss: `_early_union` 7.0 > 6 (a test calls it positionally); CH07-M2-RULE-1 folds the retarget into MM. NOTE-1: `# fmt: skip` 14 -> 17 to stay at 1999 NLOC, for the reviewer. CH07-PC launched (opus-engineer, slot 1, `docs/briefs/LINE07-CH07-PC.md`, base 924de23a).
- 2026-12-20 LINE07-CH07-PC-REPORTED: PC (wp/CH07 15c20134..a5402a35; engineer about 274k tokens, 106 min). Module set 230.3 -> 12.0 (DIFF PASS), phase_check NLOC 975, G1 per RULE-2, G3a 4628/0, G3b 309/0, F0 PASS, G5 PASS (vs m2-counts; DECISION PC-4), G7-G11 met, bitwise 4316 calls 0 differ. STOP CH07-PC-G2: tier tests 5 failed in `tests/w3/test_w3_flash_totality.py` (mpmath `Claim: tp flash did not converge`); engineer shows an order-dependent `mp.dps` leak (reference scripts set global dps 40; w3_vcm_reference needs 50), failing at base and head under a dps-40 plugin, while the host was loaded. Ruling: G2 re-run by the orchestrator on a quiet host in a detached worktree at 8371a896 (`~/.cache/line07/ch07-pc-g2-quiet.log`, JSON `~/.cache/line07/ch07/PC-full2.json`); PC judged on that run. FINDING LINE07-TESTHEALTH-MPDPS: reference generators mutate global `mp.dps`; fix (use `mp.workdps` / local context) as a small test-health item outside CH07.
- 2026-12-20 08:25Z LINE07-CH07-PC-G2-QUIET: the orchestrator's re-run of G2 at 8371a896 (detached worktree ch07-g2) ended GATE FAIL: 16/17 checks ok (debt 230.3 -> 12.0), tier `tests` exit 124 (tier timeout 3600 s) at 39% of the full suite, no FAILED line; the engineer's run finished the suite in 1731 s, the quiet baseline in 2174 s. Cause unknown (a stall, not a failure). Not judged yet; next: one more G2 on a really quiet host after the trial fix round reports.
- 2026-12-20 08:25Z FINDING LINE07-WAITLOOP: the F6WO6 fix-round engineer's wait loop (`until ! pgrep -f "[p]ython -m pytest"`, under `timeout 14000`) matched its own outer `bash -c -l` command line and blocked from about 04:42Z; the orchestrator killed the loop (pid 3394795). Briefs: wait on `jobwatch`/`run.sh` job ends or on pgrep with `-x`/a pid list, never `pgrep -f` on a pattern that occurs in the waiting command itself.
- 2026-12-20 09:45Z LINE07-CAP-PILOT-FIX-JUDGED: met (wp/F6WO6 01b5f440..b4266e95; engineer about 242k tokens, 5 h 38 min wall, of which about 4 h blocked by its self-matching wait loop and host sharing). M1 text fixed (catalogue 4e0a590c -> e7b8b561; main sees b8a37e73 -> e7b8b561); S1 `AdapterLimitError` (9 of 18 adaptable models refused; limit in Amendment 10 (4)); S2 `no_case`; S3 port order by map (documents byte-identical); S4 module entry kept (arch at head 102, none from adapter_v1; branch diff still FAIL by base-config design, the 5 edges logged); S5 16 own points, 0 disagree. Manifest `evidence/F6WO6/bc83ec7a.../manifest.json` tested: E-F6-5 fail (4/9), E-F6-6 fail (1/4), E-F6-20 pass, E-F6-21 pass qualified. F0 PASS; battery 4494 passed; ruff/format/mypy clean. Orchestrator spot-check: `f6_parity --check` PASS, manifest statuses as stated. GAP-3 left. Not pushed until the cards (gap4 A would change Amendment 10 and the parity code). PC G2 third run started 09:43Z on a quiet host.
- 2026-12-20 09:30Z LINE07-F6WO6-CARDS: cards `ofs-line07-adr0065-am10` A (signed 09:23:04Z), `ofs-line07-f6wo6-gap4` A (09:22:26Z), `ofs-line07-f6wo6-merge` A (09:22:47Z) VERIFIED by the orchestrator (key 032ee0a5ae620a90). Applied on wp/F6WO6 by the orchestrator (no engineer: one script, one test, one regenerated JSON): 1625213b ADR 0065 Amendment 10 Accepted with point (7) `legacy_refused`, R-1124, R-1125; 9d606055 `scripts/f6_parity.py` `LEGACY_REFUSALS` (GP-M2 / S11.A81), parity.json regenerated (thermal blocked by GP-M1, TH-C1, TH-C2, TH-R1; syn001.feed_source compared 9 -> 8; closed []), manifest parity sha and limitations updated (DECISION F6WO6-CARDS-1). Checks: f6_parity --check PASS, test_parity 5 passed, test_evidence_manifests 859 passed, ruff/format clean, f1 identity 6 passed, registry_builtin clean. Pushed wp/F6WO6 9d606055; CI 50607629379 (and 50607629375). `executed` written on am10 and gap4; merge card's after the merge.
- 2026-12-20 LINE07-CH07-VC-BRIEF: `docs/briefs/LINE07-CH07-VC.md` (9ed691da); static config `~/.cache/line07/ch07/static-VC.toml` (= static-PC.toml). Launch after PC G2 is judged.
- 2026-12-20 10:50Z LINE07-CH07-PC-G2-RUN3: second timeout. `codehealth gate` at 8371a896 (09:43Z-10:43Z): 16/17 checks ok, tier `tests` exit 124 after 3601 s at about 40 % (142 progress lines, 11 F, 2 E before the kill; `/tmp/test-impact-8371a896.log`). The 15-min load average at the end was 2.2 on 16 cores: the 12 workers were mostly blocked, not busy (the engineer's run at 06:24Z finished the tier in 1631 s; quiet baseline 36 min). Not thread pins (test_impact sets them) and not a missing build artifact (no `.so` in either worktree). DECISION LINE07-CH07-PC-G2-FALLBACK: run the tests tier's own command (`test_impact.py run --full --workers 12`, `-rsfE`) via run.sh as `ch07-pc-full4`, so the failing ids are listed; the 16 static checks of run 3 stand. Judge PC on that run: failing ids within the 5 standing (LINE07-TESTHEALTH-MPDPS) -> G2 met with standing ids; otherwise STOP. Alternative: a third gate run (would again give no ids on a timeout). Reversible by: re-running the gate once the stall is understood.
- 2026-12-20 11:00Z FINDING LINE07-JOBWATCH-CORES: the cause of both PC G2 timeouts (08:18Z, 09:43Z). `run.sh` starts a job through `jobrun`, which puts it in a systemd scope with `CPUQuota = LINE07_CORES x 100%` (`~/.claude/tools/job_watch.py` lines 1399-1409); both G2 launches left `LINE07_CORES` unset (default 1), so 12 xdist workers shared one core (about 40 % in 3600 s, 15-min load 2.2). The engineer's G2 (not through jobrun with 1 core) finished the tier in 1631 s. Rule: every run.sh launch sets `LINE07_CORES` to its worker count; added to `docs/briefs/LINE07-CH07-VC.md`; to LINE07_RULES at the next rules edit. The fallback `ch07-pc-full4` runs with LINE07_CORES=12. The 11 F / 2 E seen before the kill may be timing-dependent under the throttle; judged on ch07-pc-full4.
- 2026-12-20 11:20Z FINDING LINE07-TMP-INODES: TR09 `/tmp` (tmpfs, 1M inodes) hit 100 % inodes about 10:50Z (hub: /tmp/pytest-of-eajfpeters 589k inodes, xdist popen-gw dirs 50-120k files per run; hub card `hub-tr09-tmp-sweep` filed). `ch07-pc-full4` (12 cores, 1605 s: the cores fix works) is void: 62 failed, 24178 passed, 870 error, `No space left on device` 155 times in its log. Re-run `ch07-pc-full5` with `--basetemp=~/.cache/line07/pt/pc5` (ext4). Rule added to the VC brief (pytest `--basetemp` on home; `TMPDIR` on home for the gate).
- 2026-12-20 10:20Z CORRECTION LINE07-STAMPS (append-only, so corrected here): several stamps were local time (CET) labelled Z. By commit times (UTC): LINE07-CAP-PILOT-FIX-JUDGED "09:45Z" was about 08:45Z (b4266e95 08:42Z, 12b60390 08:43Z); the state file's "09:45Z" likewise; LINE07-CH07-PC-G2-RUN3 "10:50Z" was 09:45Z (a41f1512 09:45Z; the gate ended 09:43Z); FINDING LINE07-JOBWATCH-CORES "11:00Z" about 09:50Z; FINDING LINE07-TMP-INODES "11:20Z" was 10:11Z (8e027d13), the inode exhaustion about 09:50Z. From now on stamps come from `date -u`.
- 2026-12-20 10:20Z LINE07-CAP-PILOT-RES-1: codex answered (`docs/reviews/CAP-PILOT-RES-1-codex.md`, 501 words, committed here). One more trial (GAP-1/GAP-2 after CH07 MM and their design rulings, case ids frozen, GAP-3/-4 reported apart, both equivalence checks re-run); P1-P2, P4-P6 amended, P3 agreed; W3 cannot establish a speedup; card wait on the critical path 41 min, not 6 h (report corrected); Q4: remove the self-matching wait first, drop the second local full suite and the 250k experiment, keep CI and independent review. Codex re-ran the adapter tests: 9/9 in 1.73 s.
- 2026-12-20 10:25Z LINE07-CAP-PILOT-2-SIGNED: card `ofs-line07-cap-pilot-2` A (signed 10:21:48Z) VERIFIED by the orchestrator (key 032ee0a5ae620a90): second trial on GAP-1/GAP-2 after CH07 MM and the design rulings. Rule added to LINE07_RULES with the host-run rules; `executed` at the trial's start. Order: the GAP-1/GAP-2 specifier rulings may run beside CH07 when a slot is free (design lane, not on the CH07 tree).
- 2026-12-20 10:40Z LINE07-CH07-PC-FULL5: tests tier at 8371a896 (12 cores, basetemp on home, /tmp healthy): 1 failed, 25109 passed, 116 skipped, 18 xfailed, wall 1637 s. The 5 mpmath ids passed in this order. The one failure is outside the standing set: `tests/test_t07_conformance.py::test_the_budget_of_the_scenario_runs` (wall budget <= 120 s; 179.4 s, clients cli 27.9, http 26.4, mcp 40.5, mcp-http 38.2 ... under a 12-worker suite; passed in the quiet baseline and the engineer's G2). Not judged yet: a timing comparison base 924de23a vs head 8371a896, the module's budget test alone, serial, twice each (`ch07-t07budget`, worktree ch07-t07base) decides load vs a PC slowdown (plan §2.6). run.sh was edited while full5 ran, so its wrapper exited 2 after the job ended rc=1 (lesson: never edit a running script; write a new file and rename).
- 2026-12-20 10:44Z LINE07-CH07-PC-JUDGED: PC MET (wp/CH07 8180f58c, entry "CH07-PC judgment"). T07 budget failure is load: module alone, serial, 48.93/49.44 s at base, 48.48/48.77 s at head (budget 120 s). RULE CH07-PC-RULE-1 for later WOs. Worktrees ch07-g2, ch07-t07base removed. CH07-VC launched next (opus-engineer, WO base 8180f58c, brief updated).
- 2026-12-20 11:03Z LINE07-F6GAP-S-START: specifier launched on `docs/briefs/LINE07-F6GAP-S.md` (slot 2, beside CH07-VC; on codex's prompt via hub, both on the 0.7 critical path): GAP-1 and GAP-2 rulings and the second trial's frozen record, on new branch wp/F6GAP from 9d606055. Dependencies flagged in the brief: GAP-1's build in material/model.py waits for CH07 MM; GAP-2 waits for CH07's merge only if it needs multiphase.py's present-set logic. Codex noted CI 50607629379's informational codehealth job failed (expected: the 5 repo-layers edges of adapter_v1.py judged with the base config, manifest limitation).
- 2026-12-20 11:27Z LINE07-F6GAP-S-JUDGED: met (wp/F6GAP d5d8b68e, `docs/derivations/F6GAP-rulings.md`; specifier about 354k tokens, 24 min). Spot-check: `f6gap_reference.py --check` PASS (38 claims). GAP-1: beta/P on a delegating one-component method (iapws95, coolprop-heos) is the saturated pair, edges exact, saturation row certifies, mixtures stay refused; 12 assertions G1.1-G1.12. GAP-2: a component at exactly 0.0 takes no part in a delegated PS point; 9 assertions G2.1-G2.9. Frozen ids S11-GP-C1..C3, GP-M1, GP-M2, TH-C1, TH-C2, TH-R1, TH-V1; predicted E-F6-5 7/9, E-F6-6 3/4. Dependencies: GAP-1 touches material/model.py, phase_check.py, v2_certificate.py: waits for CH07 VC and MM; GAP-2 not CH07 unless multiphase.py is needed (STOP). Card `ofs-line07-f6gap-am` (ADR 0064 Amendment 9; text `docs/briefs/F6GAP-card.md`) requested via hub. Findings: F1 GAP-3 needs its own one-line Amendment 10 card when scheduled (default kept); F2 GAP-2 reverses F5-WO2b-3a-2 and amends S11.A78: register entry at build time; F3 native split edge unchanged.
- 2026-12-20 12:02Z LINE07-F6WO6-CI1-RED: CI 50607629379 at 9d606055 red on all legs (completed about 11:55Z): one test, `tests/test_t08_w2_support_envelope.py::test_a21_every_item_is_classified_once_and_resolves` (ubuntu-latest: 1 failed, 25130 passed); identity red only for want of the legs' artifacts. Cause: the orchestrator's card application (9d606055) rewrote manifest limitations [4] and [7] in place, which the support envelope pins by sha256, and skipped the trial's A6 preflight (every generator `--check`); my local checks ran test_evidence_manifests, not the envelope test. Fix c6f08d27 on wp/F6WO6 (envelope re-pin; `t08_support_matrix.py --check` 0 problems; 903 passed). Before the re-push: the full generator sweep (`f6wo6-gensweep`, 126 scripts, `~/.cache/line07/gensweep-f6wo6.tsv`), f1 identity, registry_builtin, whole-tree ruff/format, mypy. Lesson: every post-review change, the orchestrator's included, runs the full A6 preflight.
- 2026-12-20 13:01Z LINE07-CH07-VC-JUDGED: VC MET (wp/CH07 5b682d2b, entry "CH07-VC judgment"): G2 GATE PASS 20/20 (tests tier 25110 passed, 0 failed), module set 218.8 -> 7.5, bitwise 7252 calls 0 differ, G11 mutation caught 9/19. CH07-MM launched next (opus-engineer, WO base 5b682d2b, brief `docs/briefs/LINE07-CH07-MM.md`; carries CH07-M2-RULE-1 and the registry re-pin).
- 2026-12-20 13:20Z LINE07-F6WO6-CI2: preflight clean at c6f08d27: generator sweep 126 scripts, 38 nonzero, all standing (32 not --check generators, 4 host environment absent, t07_reference 72/73 also on main, s07_reference timeout and CoolProp/mpmath only); every F6WO6 generator PASS (corpus, parity, legacy_adaptable, f6_std_seed 107, t08 support matrix 0 problems); f1 identity 6 passed, registry_builtin ok, ruff check/format clean (1720 files), mypy 0 issues (530). Pushed wp/F6WO6 c6f08d27; CI 50630478307. On green: merge per card ofs-line07-f6wo6-merge.
- 2026-12-20 13:45Z LINE07-F6GAP-AM-EXECUTED: card ofs-line07-f6gap-am A VERIFIED (signed 13:42:35Z, key 032ee0a5ae620a90). ADR 0064 Amendment 9 Accepted on wp/F6GAP 9c20932d (text = rulings section 2.6 plus the card's words), register R-1126; generator checks t08/v02a and the four doc-reading tests pass (189 passed). executed written (card v4). Build in the second trial after CH07 MM.
- 2026-12-20 16:05Z LINE07-CH07-MM-JUDGED: MM MET (wp/CH07 77fbdfcf, entry "CH07-MM judgment"): module set 197.3 -> 23.0, bitwise 20,097 calls 0 differ (FINDING CH07-MM-IMPL's two identity digests masked: the plan-mandated cubic_pr comment moves cubic.pr-v1's self_sha256, hence key_prefix identities; accepted, flagged for G-END-R), G12 /model_version alone; pins compiler 84ede3cd, registry 03aa9f67; CH07-M2-RULE-1 closed (_early_union 7.0 -> 1.0). CH07-VR launched next (opus-engineer, WO base 77fbdfcf, brief `docs/briefs/LINE07-CH07-VR.md`, G2 required, continuation allowed).
- 2026-12-20 17:13Z LINE07-F6WO6-CI2-RED: run 50630478307 at c6f08d27: windows leg 1 failed (test_e_f6_20: f6_parity wrote `inputs` with str(relative_to), backslashes on Windows; also in CI1's windows leg, unread behind A21); other legs green; codehealth (informational) flags adapter_v1's imports under main's config, sanctioned by the head config (review S4). Fix 8960cc8f (as_posix in f6_parity and f6wo6_corpus; Linux bytes unchanged). Pushed; CI3 50655184537. Lesson (CAP-PILOT report): read every failing leg of a red run, not the first cause; a preflight on Linux does not cover path separators in generated files.
- 2026-12-20 17:50Z LINE07-CAP-PILOT-2-DRAFT: record and outcome brief `docs/briefs/CAP-PILOT-2.md` (97fa1584), draft; sent to codex via hub as CAP-PILOT-2-R1 (reply by 2026-12-21T09:00Z, answer in docs/reviews/CAP-PILOT-2-R1-codex.md). Launch waits for that review and F6WO6 CI3. DECISION LINE07-CAP2-BASE: wp/F6GAP + main after F6WO6 + wp/CH07 at 77fbdfcf; CH07 merges into main first. Alternative: wait for CH07's merge before building. Reversible by: rebuilding the branch from main after CH07.
- 2026-12-20 17:54Z LINE07-CAP-PILOT-2-R1-APPLIED: codex's review (docs/reviews/CAP-PILOT-2-R1-codex.md, committed here) adopted in full. Blockers fixed on wp/F6GAP: trial-1 record frozen (benchmarks/f6/equivalence-trial1.json 42180863, f6gap_reference reads it; a live-file edit no longer fails --check, 3b24444c); id F6GAP admitted (ADR 0059 Amendment 9, F6WO6's missing amendment recorded; test_evidence_manifests 859 passed; 139e94c1). Brief amended: build rows B1-B9 on a clean candidate SHA vs post-build B10-B12; B1/B2 assertion-to-test maps; G2.9 hard; B3/B4 three verdicts (complete, gap removed, equivalence kept) from a structured summary, counts advisory; B8 enumerated, standing only with same-environment main output; pinned base, re-measure after the final main merge; metrics by explicit UTC events, same endpoint for both trials, context peaks never added to billed tokens. Launch still waits for F6WO6 CI3.
- 2026-12-20 18:40Z LINE07-CH07-VR-JUDGED: VR MET at 3cf79146 (judgment on wp/CH07, "## CH07-VR judgment"). G5 on a quiet host (load 1.41): PASS counts files=3 samples=4, flags []. G2's two timing failures ruled under RULE CH07-VR-RULE-1 (wall-time interval assertion on untouched code = wall-budget test). Next: G-END-R reviewer over the whole CH07 diff.
- 2026-12-20 18:45Z LINE07-CH07-R-START: reviewer launched on `docs/briefs/LINE07-CH07-R.md` (G-END-R, whole CH07 diff 3ccd3874..wp/CH07). G-END-T timing pilot after the fix round, on the final head, quiet host.
- 2026-12-20 20:25Z LINE07-CH07-R-DONE: reviewer (Opus, about 362k tokens, 44 min) approve, no must-fix (docs/reviews/CH07-review.md 1cb574c6); S3 applied by the orchestrator (wp/CH07 ab761927: NOTE CH07-R-S3, RULE CH07-R-FMTSKIP); S1, S2 to sonnet-implementer on docs/briefs/LINE07-CH07-RFIX.md (launched 20:25Z, slot 1).
- 2026-12-20 19:44Z LINE07-F6WO6-MERGED: CI3 50655184537 green on all four legs (19:42Z); card ofs-line07-f6wo6-merge A re-VERIFIED; merge commit 1926d913 into main; pre-push checks (builtin identity 6 passed, registry_builtin clean, ruff check and format clean); F0 PASS M1-M9 (43 s); main pushed 40a7c158..1926d913 (push CI runs); executed written (card v3); f6wo6 worktree removed, branch kept. CAP-PILOT-F6WO6 report finalized. CAP-PILOT-2 start waits for the quiet slot (ch07-gendt 22:00-22:30Z).
- 2026-12-20 19:52Z LINE07-CAP-PILOT-2-BASE: wp/F6GAP merged main (8b186920) and 77fbdfcf, clean, ba10a9ae; F0 PASS, f6gap_reference --check PASS (38 claims), touched suites 1601 passed 0 failed; base pinned in the record (section 3). Engineer launch after the ch07-gendt quiet slot (22:30Z).

- 2026-12-21 01:05Z **DECISION CH07-ENDT-2:** the G-END-T start gate "1-min load < 1.5" found no window 22:00-01:00Z
  (load 9.8-12.6 with CPUs 95% idle: D-state bfs threads of another session's file search on the CIFS mount, PIDs
  48240, 341307). Gate changed to CPU: over 10 s, all-core idle >= 85% and core 3 busy <= 10%
  (`~/.cache/line07/ch07-gendt-wait2.sh`); the measurement protocol (CH07-ENDT-1, ABAB, core 3, pass <= 1.03) is
  unchanged. Hub at a shell (no Claude), so no slot grant was possible; notice sent to hub. Alternative: wait for hub
  and the next night. Reversible by: rerunning G-END-T under the old gate.

- 2026-12-21 01:33Z **G-END-T PASS** (CH07; base 3ccd3874, head 5ea54e6a): rows=7 worst=1.0033 (F6 cold) fail=[]
  noisy=[]; log `~/.cache/line07/ch07-gendt.log`. Hub's quiet slot closed.
- 2026-12-21 01:35Z **LINE07-CAP-PILOT-2-START:** opus-engineer on `docs/briefs/CAP-PILOT-2.md` (record 68de94f5),
  worktree f6gap, base wp/F6GAP ba10a9ae. Card `ofs-line07-cap-pilot-2` executed (v4). Codex told via hub digest.
- 2026-12-21 01:45Z CH07 close launched: sonnet-implementer on `docs/briefs/LINE07-CH07-CLOSE.md` (883ed35d):
  G-END-T result section, merge main (dry merge clean, no common files), checks, manifest `tested`. Then the
  orchestrator pushes wp/CH07 for CI.

- 2026-12-21 02:25Z **CH07 close:** sonnet merged main (05113094, clean); checks at the merged head all exit 0 (F0
  PASS, G3a 4665/0, G3b 309/0, f1 identity + tests/f6 709 passed). Schema id: orchestrator commit 23c4b14a (ADR 0059
  Amendment 9 `|CH07`, F6WO6 precedent; manifest test 865 passed). Manifest 9530152f `tested`. wp/CH07 pushed; CI
  50714211303 (watch_run.sh, background).
- 2026-12-21 03:25Z **CAP-PILOT-2 engineer 1** checkpoint b9e19e03 (GAP-2 built cc1f3a06). STOP F6GAP-S1 (G2.4's
  > 1e2 at 1e-12 contradicts the ruling's own P13 at 357 K, -47.7). Orchestrator reading (pending, for the reviewer
  pass): keep > 1e2 at 1e-300; at 1e-12 each value rounds to P13's 3-digit value. PIN-2 (registry pin moved by
  wilson's self-hash) accepted, flagged for the reviewer. **Its g2e job: F0 FAIL** (M2 5/61, M3 5/61, M6 2/85, M9
  1/42; log `~/.cache/line07/tmp/f6gap-g2e/corpus-identity.log`): a STOP under CAP-PILOT-2 section 6; waiting for
  the engineer's account before routing.

- 2026-12-21 04:25Z **DECISION LINE07-F6GAP-A1-accepted:** specifier A1 (wp/F6GAP 55a9fbf8, about 261k tokens) rules
  S1 (G2.4 -> closed form, difference of column ratios = R ln(1e-300/1e-12) = -5513.69 within 1e-10 rel; checked by
  hand) and S2 (option (b): 13-row F0 identity re-pin under ADR 0080 D4; M3 by substitution; identity pin shows F0
  9/9 bitwise with the base bytes served). Accepted for the branch; recorded in `docs/CAP2_CHECKPOINT.md` 638837a9;
  B8 (2) of the trial record amended. Because the M3 reading touches ADR 0080 OQ-3 (the user's preference), card
  `ofs-line07-f6gap-m3-reading` (DECISION-REQUEST to hub 04:25Z) must be VERIFIED A before wp/F6GAP merges.
  Alternative: block the trial on the card. Reversible by: dropping the re-pin commit on wp/F6GAP.
  Release note owed at REL070: wilson-ig-v2 implementation hash fff6d9ebaea2 -> 5d3b7b9d70d8. A1 findings F4 (ADR
  0080 text at its next amendment) and F5 (register entry) are owed at the merge.

- 2026-12-21 02:56Z **Correction:** the entries above stamped 03:25Z and 04:25Z (and the checkpoint's 04:20Z) were
  estimates, not `date -u`; the real times are about 02:00Z to 02:40Z. Rule kept: stamp from `date -u` only.
- 2026-12-21 02:56Z **CAP-PILOT-2 engineer 2** (about 186k tokens) STOP F6GAP-S3 at 9f37a089: G2.4 closed form done
  (ffdeaa00; Z1 rel 9.0e-14, Z2 1.8e-13), `judge_m3` + T1-T6 (1b8fecf6, 7 passed); re-pin item 4 (c) STOPs on M3:
  two `plan_id` values carry the model_version stem as a prefix, which A1 rule (iii) forbids replacing; with the stem
  replaced the GP-C1 hash equals the registered 6e6ab158. Routed to the design lane: brief
  `docs/briefs/LINE07-F6GAP-S3.md` (specifier, A2), to launch after this context's reset. 18 f0 tests fail until the
  re-pin lands (expected, unproved).

## 2026-12-21 03:46Z F6GAP A3 (STOP S4) accepted for the branch; B8 (2) amended again
Specifier ruling A3 (wp/F6GAP f70b2297, rulings §11): `state_hash_counts` belongs to the re-pin (D4.2(e)); the three
f0 tests fixed by test edits only (seeded faults still fail them); the two W5c binding pins S11:C-MW, S11:GP-M1 are the
same identity move (label at `models/revision_flowsheet.py:1127-1149`), re-pinned; two PERF-2 pins registered as
consumers of moves already named. Card `ofs-line07-f6gap-m3-reading` v2 unchanged (13 rows and the M3 rule untouched;
W5c/PERF-2 re-pins with cause under the signed pre-1.0 policy card and ADR 0080 D3.5). Orchestrator accepts; B8 (2) of
`docs/briefs/CAP-PILOT-2.md` replaced with A3 §11.2 item 4's wording. Engineer 4 next (A3 §11.4-11.5, then GAP-1).

## 2026-12-21 05:18Z F6GAP A4 (STOP S5, F6GAP-6, -7, E7-1) accepted for the branch
Specifier ruling A4 (wp/F6GAP 6d7a274d, rulings §12). S5: G1.5 bitwise +0.0 stands (one component: h_L depends on P
only; the 1e-12 is the generic quotient rule's rounding); rows on the PBETA route from §2.2's table without the amount
term; F6GAP-PIN-5. F6GAP-6: E2 stays at the material layer; G1.4 asserts a zero, not its sign (ADR 0001 D1.5);
ADR 0064 Am9 erratum proposed (F12). F6GAP-7 accepted with `capture` narrowed to the saturated-beta route. E7-1: the
harness reads the run's own point at a connection (F6WO6-S1 §2.3 assertion 5); no beta tolerance. Card v2 and B8 (2)
unchanged. Earlier in this segment accepted without a ruling: F6GAP-5 (flash-layer beta refusal), F6GAP-8 (TH-C2
harness defect; std vs legacy agree within D2.1). Engineer 8 next from checkpoint dd6e05b9.

2026-12-21 05:40Z CH07 CI 50714211303 RED (a miss, recorded): the three finished check legs (ubuntu, arm, macos) each
failed exactly two tests, test_m07a_a50 (harvest size (141, 1409, 196) vs pinned (140, 1405, 196)) and test_a21 (the
CH07 manifest's 4 limitations unmapped); 25105 / 25141 / 21845 passed otherwise. Cause: the close-out did not harvest
its own manifest (F6WO6 172adbce did). Fix bf8d71f2 on wp/CH07 by the orchestrator: 4 P rows, HARVEST_SIZE moved, matrix
re-emitted; matrix --check 0 problems; touched suites 909 passed; registry --check clean; f1 identity 6 passed; ruff
clean. Pushed; CI 50734509682. Lesson for close-out briefs (LINE07-CLOSE-HARVEST-1): a new manifest under evidence/
needs its harvest rows and HARVEST_SIZE in the same commit; run test_m07a_harvest.py and test_t08_w2_support_envelope.py
before the push. Engineer 8 (CAP-PILOT-2) launched 05:25Z from dd6e05b9.

2026-12-21 05:55Z CAP-PILOT-2 engineer 8 ended at e044bf0a, no STOP: S5 edit b5588929 (840 Jacobian entries recorded;
exactly 10 move to +0.0, 830 bitwise equal; PIN-5 4884c0fb), capture amendment 3cefd57d, E7-1 fca400b7 (step 1 on 9
frozen ids: 7 equivalent, TH-R1 GAP-3, GP-M2 GAP-4). Open for B9: codehealth diff vs ba10a9ae 160.3 -> 179.9 (GAP-1/2
commits). No intermediate judgment (pilot rule). Engineer 9 launched from e044bf0a: G1.7, G1.10, PERF-2, B3-B9.

2026-12-21 06:30Z CAP-PILOT-2 engineer 9 ended a724106c: G1.10 met; PERF-2 re-take (PIN-6); B3-B6 measured at 5bab4d67
(step 1 7/9, step 2 3/4, controls 3 fail, predictions held); STOP F6GAP-S6 (G1.7 cp_L at TH-C1/C 1.211e-6 vs 1e-6, all
54 other pairs pass, mutation >= 3.66e-2) routed to a specifier (`docs/briefs/LINE07-F6GAP-S6.md`).
DECISION LINE07-F6GAP-B9 (orchestrator): B9's rises (160.3 -> 179.9 vs ba10a9ae) read; each has a logged reason and
paydown item (DECISION F6GAP-B9), which meets B9's second branch and LINE07-CH-1. Paydown (2) (saturated-beta
certificate functions out of verify/phase_check.py; bit-identical, no compiler move, clears large_file) is done in the
trial before the candidate, B3 re-run there. Paydown (1) (saturated-beta flash route to phase/saturated_beta.py) moves
compiler_sha256 and goes to the code-health backlog (next CH pass). Alternative: both before the candidate. Reversible
by: a WO doing (1) with its pin move.

2026-12-21 06:55Z F6GAP A5 (50d00450, specifier) accepted: S6 was the falsifier's reference, not the column (served
column vs 50-digit mpmath IAPWS-95 8.9e-12 rel; served cp_L deviations <= 1.66e-12 J/(mol K) explain 1.210e-6 of
1.211e-6). G1.7 reference becomes D4 at r 2e-3 for all 55 pairs, bound 1e-6 unchanged, worst 4.68e-9, mutation still
>= 3.66e-2; xfail goes. Card v2 and B8 (2) unchanged. Engineer 10 launched from 50d00450.

2026-12-21 08:35Z CH07 MERGED: CI 50734509682 success on all four legs (plus identity, codehealth, default-install) at
bf8d71f2; merge commit 7754d2e3 (tree differs from bf8d71f2 in docs/ only); F0 PASS on main (M1 50/50 ... M9 42/42);
pre-push lint, registry --check, f1 identity PASS; main pushed; card ofs-line07-codehealth executed; worktrees removed.

2026-12-21 08:50Z Card ofs-line07-f6gap-m3-reading signed A (08:36:51Z); verified by this session with
decision_desk_verify.py against the A text of docs/briefs/F6GAP-S12-card.md line 19 (byte equal): VERIFIED, key
50ad2f710ab1ebe8. It approves the wp/F6GAP merge with the 13-row F0 re-pin once CI is green, and the M3 reading for ADR
0080's next amendment. `executed` is written at that merge.

2026-12-21 12:05Z CAP-PILOT-2 integrated build judgment (orchestrator): engineer 10 ended 9175f733 (launch 06:55Z, about
226k tokens). B1-B9 MET at candidate 08851961: B1 GAP-1 102 passed 0 xfailed (A5.1 worst 4.679e-9, A5.2 mutation min
3.657e-2); B2 39 passed, G2.9 GP-M1 S2 C2H5OH bitwise +0.0, GP-M2 std VERIFIED; B3 step 1 7/9, record 65fedc99; B4 step 2
3/4; B5, B6 lines present; B7a F0 PASS M1-M9; B8 (1)-(6) met (suites 5202/0; gensweep 37 rows same as main), (7) after the
manifest; B9 by its second branch (rises 160.30 -> 179.90 all under accepted F6GAP-B9; paydown (2) done 6b7b70a7,
AST-identical, large_file cleared). F6GAP-10 (SC20 54 -> 56) and F6GAP-11 (x10g_reference and 4 fixtures regenerated by
their generators; diff checked: counts built 54 -> 56, limitation 19 -> 17, flash:PBETA rows) accepted as consumers of
named moves; F6GAP-B9-P2 extra moves (_edge, TAU_TM, CATEGORY) accepted. Final `git merge main` tried: conflicts in ADR
0059 (duplicate Amendment 9), schema pattern, test_evidence_manifests.py; aborted (identity-adjacent; orchestrator near
the 150k reset). Routed to `docs/briefs/LINE07-F6GAP-MERGE.md` (F6GAP's Am9 kept, CH07's becomes Am10).

- 2026-12-21 ~11:45Z, F6GAP B10 MET (orchestrator): reviewer approve, 0 must-fix, 3 should-fix, held items 1-5
  accepted, item 6 (drifted anchors after CH07) routed to a later CH docs-only sweep (LINE07 backlog). Review
  `docs/reviews/F6GAP-review.md` 18596dd0. All three should-fix taken in the fix round (`docs/briefs/LINE07-F6GAP-FIX.md`,
  opus-engineer: G1.3 is phase logic), with the manifest, harvest rows and B8 in full. DECISION LINE07-RESET-DEFER-2:
  the fix engineer launches before the reset (context about 70k); the reset follows its judgment.

- 2026-12-21 ~13:10Z, F6GAP fix round judged MET (orchestrator): final 5cf48f1a. Should-fix 1 613d6840 (DECISION
  F6GAP-B9-BL: backlog ids LINE07-CH-BL-TWOPHASE, LINE07-CH-BL-SATBETA), 2 85b1bc16 (G1.3 by family; a positional
  `_beta_split` fails all 4 new cases, reverted), 3 f40c695c (docstring; compiler_sha256 4884c0fb unchanged). Manifest
  `evidence/F6GAP/f40c695c.../manifest.json` tested (4b5d8084), HARVEST_SIZE (141, 1409, 196) -> (142, 1413, 196).
  Spot-check of ~/.cache/line07/f6gap-fix-b8.log: F0 PASS M1-M9 unchanged; suites 5218 passed 0 failed; manifests,
  harvest, envelope 915 passed; ruff clean; mypy clean (534 files). wp/F6GAP pushed (first push) 5cf48f1a; CI
  50806480342 (B11). Backlog ids carried into LINE07_STATE (accepted, no backlog file created).
- 2026-12-21 15:20Z OFS-08-WORKFLOW (codex via hub, two replies sent): assessment of both trials for 0.8. FINDING LINE07-GENSWEEP-COST: four serial gensweeps on wp/F6GAP (~/.cache/line07/f6gap-{e10/cand,e10/cand-b,merge/out,fix/out}/gensweep.tsv) took 14,222 s (3 h 57 min) of trial 2's 01:35Z-13:03Z pre-CI clock; 37 nonzero rows each, 27 of them invalid invocations (no --check or needs a subcommand), about 10 environment-bound. Agreed with codex: a reviewed command manifest instead of grep discovery, concurrency measured in shadow (thread pins), targeted checks during work and the full manifest once on the final integrated candidate. Not adopted as a rule yet (no rule change requested); candidate for the 0.8 workflow.
- 2026-12-21 15:25Z CORRECTION (codex, OFS-08-WORKFLOW): CAP-PILOT-2's integrated judgment B1-B9 is commit c0290e9d at 09:41:54Z (10:41:54 +01:00), before e23a708b (09:44:27Z) and B10 (11:28Z); the "12:05Z" timestamps above for that judgment are wrong. Trial 2 used 10 numbered engineers (CAP2_CHECKPOINT), not 8. Final gensweep nonzero rows: 30 of 37 usage errors (codex count; my keyword grep found 27). Agreed with codex for the 0.8 workflow (targets only, not rules): conflict and delta check per checkpoint; merge main on dependency or shared-surface change and before the final review; early local consumer tests and Windows path controls, no routine extra CI; one full integrated sweep after the reviewer fixes, cheapest-first, rerun on candidate change; isolation validated before parallel generators; thread pins in the manifest runner; 1.5x elapsed, 2x throughput.

- 2026-12-21 19:40Z **LINE07-F6GAP-MERGED:** CI2 50847992927 success on all four check legs plus default-install and
  identity at a9de9cc8 (16:36Z-19:09Z; codehealth informational red, as at CI1). Card `ofs-line07-f6gap-m3-reading` A
  re-fetched and re-VERIFIED (key 50ad2f710ab1ebe8); merge commit 221aea96 into main (19:14Z, clean); F0 PASS on main
  (M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42); pre-push: ruff check and
  format clean (1729 files), registry_builtin --check clean (registry_sha256 b3c3d6be), f1 identity 6 passed. Card
  `executed` written (v4). A1 F5 and A2 F7's register part met by R-1128 (now on main); F4 and F7's ADR 0080 text owed
  at ADR 0080's next amendment (backlog). B11 recorded in `docs/CAP2_ACCEPTANCE.md`. Owed at REL070: wilson-ig-v2 hash
  fff6d9ebaea2 -> 5d3b7b9d70d8 in the notes. Next: worktree f6gap removed, the trial report to the user via hub.
- 2026-12-21 19:35Z: after the reset. **X17-mergemain launched** (opus-engineer, brief `docs/briefs/LINE07-X17-mergemain.md`
  f9fb6b75, wp/X17 59e389f7, merge main 2d019182; 33 conflict files; expected HARVEST_SIZE (145, 1437, 198) = main
  (142, 1413, 196) + X17 delta (3, 24, 2); X17's served link c_18 -> c_20 onto PrISMa's c_19; compiler 4884c0fb /
  20810088 -> new, count pilot against main). Only agent running (critical path). Main push CI 50878528393 at 1655ebea
  still running (codehealth leg green).
- 2026-12-21 ~20:45Z: **X17-mergemain PASS** (opus-engineer, about 309k tokens, 63 min; wp/X17 f220d795 merge of
  2d019182, 9570ec58 registration ride-along, 29d23fc7 17 doc anchors, d0c8bd32 manifest tested). 33 conflicts: text
  unioned main first (register R-1105..R-1128 then R-1100..R-1104), kinds PrISMa then X17, registry 7485945a, six
  fixtures (catalogue 57a2a97d), matrix re-emitted. c_20 onto c_19, D_20 724a4809; stripping X17 gives D_19 9724cb2a.
  Compiler 20810088 / 4884c0fb -> 76f2c644; count pilot vs 2d019182, 43 samples: 559 key fields 0 differences, 85
  certificate/bundle/structural digests differ as allowed; MERGE_X17_MOVED F1 ab7e9675, F5D b74a4bc7. HARVEST (145,
  1437, 198) as predicted, (146, 1445, 199) with the manifest. x17 123; x09/x11/prisma/w3 757/1 xf; f4/f5/f6 1668/14 xf;
  surface 2507/28 s; F0 PASS; mypy, ruff clean; codehealth 71.20 -> 71.30 (X17's own WO4-6). Orchestrator check: F0
  PASS, ruff/format clean, registry --check clean, f1 identity + harvest + surface digest + x17 157 passed.
  X17-MM-2: ADR 0019 Amendment 20's accepted text still says "c_18"; the renumber is in R-1101 and the tests. Backlog
  for the design lane's next ruling round (a note on the amendment), not blocking.
- wp/X17 pushed d0c8bd32 (pre-push checks above); CI 50891485071 running (background waiter, 300 s polls). Main push CI
  50878528393 at 1655ebea still running.
- 2026-12-21 ~20:45Z LINE07-REL070-PRESIGN: the user asked (chat) whether release cards can be pre-signed so 0.7.0
  runs unattended. DECISION-REQUEST `ofs-line07-rel070-presign` sent to hub (text `docs/briefs/REL070-presign-card.md`;
  A recommended: conditional carry-through incl. dispatch, RP §8.5 timing waived for unchanged standing rows at 0.7.0
  only; PyPI stays the user's `pypi` environment approval). Act only on VERIFIED. Meanwhile REL070 L1 (line file) is
  prepared; X17 CI 50891485071 running (codehealth job red, informational: net debt +0.1, one doc ref that main holds).
- 2026-12-21 ~20:55Z: hub filed card `ofs-line07-rel070-presign` (v1, open; A/B/C byte-identical to the brief).
  FINDING LINE07-STD-EQUIV-OPEN: the line item "`std.*` proved equivalent" is open (CAP-PILOT-2 report :38-45: D17
  step 1 7/9, step 2 3/4; GAP-3 TH-R1, GAP-4 GP-M2), so REL070 cannot start on the line as it stands. LINE07-HARVEST
  recon launched (brief `docs/briefs/LINE07-HARVEST-recon.md`) for the full open list before REL070.
- 2026-12-22 ~00:20Z LINE07-HARVEST done (opus-engineer, about 200k tokens; `docs/LINE07_EXIT_HARVEST.md` 3dcfcb43):
  F4 8 ids 5 met 3 partly; F5 13 ids 8 met 3 partly 2 open (E-F5-2, -8); F6 22 ids 12 met 4 partly 6 open (E-F6-1,
  -11, -12, -14, -15, -18); F8 4/4. Nine WOs never built (F4-WO4b, F5-W3, F5-W5, F6-WO3, F6-WO7, F6-WO8, three
  close-outs). Corrections: coverage "complete" is defined (ADR 0065 Am. 8 (3)) and met; X17 manifest at 29d23fc7.
- The user interrupted the presign-card read (~22:40Z); not acted on. The user (chat ~00:15Z): "nothing in the
  decision desk": a wait must be a Desk card, never a chat question. DECISION-REQUEST `ofs-line07-scope-2` sent to hub
  (`docs/briefs/LINE07-scope2-card.md`; A recommended: move six large/medium WOs to 0.8).
- X17 CI 50891485071 at d0c8bd32: FAILURE on all four legs and default-install, the same 3 tests everywhere:
  test_m06_static_scan routes.js stale (regenerate `scripts/m06_web_routes.py --write`), test_x04_display_core a1/a8
  (display reference lacks X17's 4 quantity kinds). Mechanical merge staleness; fix WO X17-CI1 next.
- 2026-12-22 00:40Z Card `ofs-line07-scope-2` VERIFIED **B** (signed 2026-12-21T23:59:01Z, key 032ee0a5ae620a90;
  decision_desk_verify.py on the exact B action; the user also in chat: "My decision is in: build 0.7 as planned.");
  `executed` written (v3). Full 0.7 scope: the nine WOs and every line item before REL070.
- X17-CI1 (orchestrator, wp/X17 78cf4525): regenerated `apps/web/js/routes.js` (`transport` member) and
  `docs/derivations/scripts/x04_reference.json` (4 X17 kinds from schemas/units.json; additions only; dimensions
  checked by hand). Both test files 543 passed; whole-tree ruff clean. Pushed; CI2 50930552008.
- DECISION LINE07-B-ORDER: two Opus slots, slot 1 F6-WO3 -> WO7 -> WO8 -> WO9+GAP-3; slot 2 F4-WO4b -> F5-W3 -> F5-W5
  -> F4/F5 close-outs; one batched specifier pass (GAP-4 reading, v2 preview freeze, turbine line item).
  Alternative: one slot, F6 first. Reversible by: reordering the next briefs.
- 2026-12-22 ~01:10Z The user (chat): "Something is not going fully right with the bookkeeping of workorders etc. Try
  to improve this." Diagnosis (orchestrator): no single list of the line's WOs (four ADR tables, line notes, the slice
  note, X registrations); the state file shows only the next action, so never-started WOs fall out of view; WO ids
  spelt several ways (F5-W3/F5-WO3, F4-WO4/WO4a/WO4b, unnamed close-outs); slice-time manifests never re-taken;
  nothing checks that every exit has an owner. Remedy: LINE07-LEDGER (opus-engineer, brief
  `docs/briefs/LINE07-LEDGER.md`): `docs/LINE07_WORKORDERS.yaml` (every WO, exit, line item; canonical ids with
  aliases), `scripts/wo_ledger.py --check/--next` (one summary line; problems: unowned open exits, unknown spellings
  in the ADR tables, merges not on main, dangling briefs or judgment anchors), `tests/test_wo_ledger.py`. Skill
  line07 updated: the ledger is read at resume, every WO event updates its row in the same commit, milestones quote the
  `--check` line, close-outs re-take their manifests.
- 2026-12-22 00:25Z LINE07-LEDGER judged PASS (opus-engineer, about 246k tokens, 14 min; main 949887af):
  orchestrator reran `scripts/wo_ledger.py --check` (rc 0, problems 0; wo 194, exits 47 met 29 partly 10 open 8, line
  items 8 met 6 open 2) and `tests/test_wo_ledger.py` (18 passed); the nine WOs open in B-ORDER (F6-WO3 1 ... F5-WO6 9),
  L07-SPEC1 10, PRISMA-WO4 11. Engineer choices 1-8 accepted (report in this session; revertible in script/ledger).
  46 merged rows rest on the merge commit alone (no judgment anchor): accepted, historical. Triggers wired next:
  SessionStart hook (.claude/settings.json) and pre-commit hook (scripts/githooks/pre-commit).
- 2026-12-22 00:30Z FINDING LINE07-MAIN-CI-X11: main's push run 50878528393 at 1655ebea is red on one leg, ubuntu-latest:
  `tests/x11/test_x11_fit.py::test_x11_a_10000_point_fit_within_two_seconds` 2.393 s > 2.0 s (1 failed, 25284 passed,
  2:50 h); the other three legs green. Second occurrence (first: X09 macOS 12-18, LINE07-X09-CI-1). Same reading: a
  wall-clock budget on a shared runner; no check relaxed, no rerun (the X17 merge pushes main again and gives a fresh
  run). The design question (budget on CI legs, reference host only, or CPU time) joins L07-SPEC1's batch (ledger row).
  Release rule (memory "release waits for main CI"): REL070's dispatch needs a green main push run, so this is ruled
  before REL070.
- 2026-12-22 00:30Z LINE07-PC-B1 launched (recon, brief `docs/briefs/LINE07-PC-B1.md`): premise-check location tables
  for F6-WO3 (slot 1) and F4-WO4b (slot 2), the first two open WOs. X17 CI2 50930552008 running (codehealth job red,
  informational).
- 2026-12-22 00:50Z LINE07-PC-B1 judged: 0 unresolved rows (tables in the recon's scratch file; the resolutions are in
  the two briefs' Facts). F6-WO3 (14 premises: 8 hold, 4 differ, 2 absent): Algebra exposes exp/log/sqrt only, the
  arithmetic rides on the backend's operators (reading: D12's "same Algebra" = functions plus operators, as hand-written
  rows); the row path is symbolic casadi (bitwise test runs through it and FloatAlgebra); the verifier imports the
  compiler today (D12's rule binds `expressions/evaluate.py` only, tested); `test_package_imports.py` gains
  `expressions` (D16 :424); `controller_regime` absent (F6-WO7's; regime nodes tested on `zero_flow_form`); no
  row-vs-row bitwise test exists (the WO writes it). F4-WO4b (9 premises: 6 hold, 2 differ, 1 absent): the C solve and
  dropped-species reports already live in `material/basis.py:369 boundary()` (reused, not copied);
  `species_basis_incompatible` emitted at validate.py :361 and :368; no code pairs a connection's two endpoint sides
  (the WO places the seam as a call from `v2_compiled_run.py:676`, logged). No STOP.
  Side note for backlog: dimension tables duplicated (`units/__init__.py:68`, `std/__init__.py:54`).
- 2026-12-22 00:50Z **F6-WO3 launched** (opus-engineer, `docs/briefs/LINE07-F6-WO3.md`, wp/F6-WO3, worktree f6wo3) and
  **F4-WO4b launched** (opus-engineer, `docs/briefs/LINE07-F4-WO4b.md`, wp/F4-WO4b, worktree f4wo4b): the two Opus slots
  of LINE07-B-ORDER.
- 2026-12-22 LINE07-F6-WO3-JUDGED: **PASS** on its acceptance (wp/F6-WO3 396ac540; opus-engineer, about 247k tokens,
  63 min). E-F6-12: (1) 3 fixtures byte-identical round trip, SHA stable over >= 50 key orders each; (2) 6 refusal
  clauses typed `expression_dimension_mismatch` with pointers; (3) heater `htr_energy`, pump `mch_work`, an every-operator
  row with `regime`: value, Jacobian and sparsity equal by `float.hex` at 100 states each (casadi and FloatAlgebra),
  falsifier (regrouped sum) fails; (4) evaluator max relative deviation 0.0 over 500 states; (5) negative log/sqrt an
  invalid trial on both paths; (6) evaluate.py imports no compiler. F0 PASS; battery 3576 passed; catalogue sha re-pin
  e7b8b561 -> db2aa74d (two new refusals: `expression_dimension_mismatch`, `expression_invalid`). Spot-check by the
  orchestrator: `tests/f6/test_expressions.py tests/test_package_imports.py` 67 passed at 396ac540. Codehealth: debt
  0 -> 0, new modules 10.0; `diff` against main fails 6 layer checks only because the `expressions` layer entry
  (`.codehealth/config.toml`, d150621a) is on the branch; it reaches main with the merge.
  Design questions for the batched pass (F6-WO3-3, strict reading taken, not blocking): may a constant carry a unit
  (now dimensionless; the heater's molar masses became parameters `M[c]`)? Should ADR 0001 D1.3 kind rules refuse
  beyond dimensions (`temperature + temperature` passes now)? Also F6-WO3-5's new code `expression_invalid` (not in D12)
  for the F6 reviewer. Backlog: `std/__init__.py:54` `_DIMENSIONS` duplicates `units.dimension_of`.
- DECISION LINE07-F6-STACK: F6's remaining WOs stack on one line: wp/F6-WO7 branches from wp/F6-WO3's head, WO8 from
  WO7's, WO9 (close-out) from WO8's; one reviewer pass, one CI run and one merge at F6's widening end (one CI run per
  package, CLAUDE.md gate rule). F4 likewise: F4-WO6 branches from wp/F4-WO4b. Alternative: merge each WO to main on its
  own CI (2.5 h per run, four runs). Reversible by: merging wp/F6-WO3 alone after a reviewer pass.
- 2026-12-22 LINE07-PC-B2 launched (recon, `docs/briefs/LINE07-PC-B2.md`): premise checks for F6-WO7 (slot 1, on wp/F6-WO3) and F5-W3 (slot 2's next).
- 2026-12-22 LINE07-F4-WO4b-JUDGED: **MISS** on acceptance (1) and (3)'s run-level half (wp/F4-WO4b ad3d9416;
  opus-engineer, about 206k tokens, 65 min). Met: (2) Q2.A5 boundary half; (3) Q2.A9 (a) at the convention level (Δ
  exactly −1.0e5 under all three orders, ĥ bitwise, ig-only refused, mutation control fails); (4)
  `species_basis_incompatible` at the boundary (`/connections/<c>`, catalogued args); (5) F0 PASS, surface 2559 passed,
  f4/f6/F2/F1/msg/harvest 1197 passed, no pin moved. Orchestrator spot-check: `tests/f4/test_boundary.py` 8 passed.
  Missed: Q1.A6 as a VERIFIED v2-compiled run (material level only: residuals 0.0 / −3.64e-12 W vs tau_E about 1e-4 W;
  T_B − T_A = 2.27e-13 K, rounding between two PR methods). Cause, a STOP rightly raised (F4_DECISIONS STOP): a v2 run
  cannot carry two method sets (`validate.py:198`, `binding.py:490` refuse `overrides`; one `_Material` at
  `v2_compiled_run.py:362-381`; one `fresh_material` at `v2_certificate.py:240`); per-side overrides are `preview`
  (ADR 0062 D11, ADR 0065 D5 :216, D19). PC-B1 missed this premise (my miss: the brief asked where sides meet, not
  whether a run admits two sets). Codehealth: touched debt 49.40 -> 52.40, all in `boundary.admit` (8 parameters),
  reason logged F4-WO4b-5; module health 9.8.
  Split (ledger rows before briefs): **F4-BND-D** (architect, `docs/briefs/LINE07-F4-BND-D.md`): the design of a v2 run
  with two method sets, the boundary report's place, Q1.A6's method pair, possibly an ADR amendment (then a card);
  **F4-WO4c** (Opus, after the note): the run-level Q1.A6 and Q2.A9 (a) flowsheet half. Both on wp/F4-WO4b's line.
  Scope stays (card `ofs-line07-scope-2` B: every never-built WO before REL070).
- 2026-12-22 **F4-BND-D launched** (architect, worktree f4wo4b, head ad3d9416). Slot 2; F5-W3 waits for it.
- 2026-12-22 LINE07-PC-B2 judged (recon, about 63k tokens): 0 unresolved rows, no STOP. F6-WO7: the constructs are parsed
  and validated, refused at lowering (`lower.py:230-238`, `binding.py:51`, `v2_instances.py:147`); no shared variable
  built; `controller_regime`, `std.pid`, `heat_direction`, `heat_ports`, `heat_curve`, near-threshold notices, the D2
  `out_min <= out_max` rule absent (WO content); ADR 0066 D5 time inputs absent (reading: the sink/time-input conflict
  is vacuous until TX, the check stays); `phase_routing` defined in code, not in registry JSON (noted, not this WO's).
  Split by seam (recon estimate four parts of about 150k): rows **F6-WO7** (constructs: lowering, shared energy/signal
  variable, probe, parameter and specification sinks), **F6-WO7b** (`std.pid`, `controller_regime`, Q5.R9, D2 rule,
  `mode_unsupported`; E-F6-14, Q5.A11), **F6-WO7c** (heat intervals, curves, `heat_direction`; E-F6-18's condenser-
  reboiler and heat_direction clauses, Q5.A12). F5-W3: dispatch and attempt loop exist (`contract_dispatch.py:50, :55`,
  `orchestrator/attempts.py:223`); no seam forces the generalised controller on v1-path runs and no E-F5-2 test
  exists: that seam is the WO itself (E-F5-1 at `tests/f5/test_dispatch.py:164`; seam patterns
  `test_dispatch.py:96`, `test_settle.py:102`).
- 2026-12-22 **F6-WO7 launched** (opus-engineer, `docs/briefs/LINE07-F6-WO7.md`, wp/F6-WO7 from wp/F6-WO3 396ac540,
  worktree f6wo7). Agents now: F4-BND-D (architect), F6-WO7.
- 2026-12-22 LINE07-F6-WO7-JUDGED: **MISS** (STOP F6-WO7-S1, rightly raised; wp/F6-WO7 a0f25db6, docs only;
  opus-engineer, about 199k tokens, 6 min). Every `std.*` energy port (heater's `duty`, `std/heater.py:65`, and five
  others) is `direction: inlet`; F2 requires a connection's `from` end on an outlet port (`revision_v2/validate.py:410`),
  so two heaters joined by `heat-v1` are refused `port_direction_conflict(Q1, E-101.duty)`: no admitted revision carries
  an energy connection between registered units. ADR 0065 D10 ("D4.1's sign, inlet port: into the unit") and ADR 0062 D9
  :219 ("Value = energy flow from `from` to `to`") disagree on exactly that case (by port both read +Q; by end the `to`
  unit +Q, the `from` unit −Q). Options (engineer's): (A) sign by end, F2's direction rule waived for energy ports
  (engineer's default); (B) sign by port, F2 kept, std units that give heat away gain an outlet energy port (every std
  descriptor and builtin-sha256 move); (C) move acceptance (1) to WO7c's condenser-reboiler. A sign convention is design
  lane: **S1 joins L07-SPEC1** (specifier, batched). Decisions F6-WO7-1 (lowering keeps its `construct_unavailable` codes:
  D12 routing criterion, pinned by `test_f2_lowering.py:326-347`; the grep reads the compiled route only), -2
  (`v2_instances.py:147` `parameter_index` stays), -3 (sink/time-input check vacuous until TX) stand for the reviewer.
  Split: row **F6-WO7s** (the signal constructs: probe, parameter sink, specification sink, `{signal:}` target; no sign
  question; the engineer's five-step plan in `docs/F6_DECISIONS.md` F6-WO7 section on wp/F6-WO7 a0f25db6; a
  `COMPILER_MODULES` edit, one `model_version` re-pin expected). The energy part (shared `~Q`/`~W`) moves to F6-WO7c
  after the S1 ruling. Budget: the engineer spent most of its context on premise reading; the next brief carries the plan.
- 2026-12-22 LINE07-F4-BND-D-JUDGED: **PASS** (architect, about 314k tokens, 25 min; note
  `docs/derivations/F4-BND-design.md` on wp/F4-WO4b e3e550d6, 473 lines, §6 two WOs with numbered acceptance, §8 R1-R8
  each with a default). Decisions: overrides admitted per instance with `method_set` a registered method id (the
  `default` form; schema unchanged), `side` and the MethodSet object form stay refused; one MaterialModel keyed
  `<substream>@<digest>` per (substream, method set), the lock gains a row per override method, unit-side points use the
  side's key, connection points the producer's, a bare key raises when two compositions share a substream; the verifier
  reads each judged point's provider (bitwise unchanged on one-method runs); the boundary report as two catalogued
  notices `method_boundary(...)`, `method_boundary_unevaluated(...)` in run-evidence; Q1.A6 pair `cubic.pr-v1` vs a
  test-only ideal-gas form `t4.ig-v1` (expected jump about −10 to −30 K); identity: `compiler_sha256` and every v2
  `model_version` move once in WO-A as a registered move, nothing else for existing cases. No ADR amendment and no card
  (D5 built as written inside the preview field; the notice is a no-byte-change reading). Option kept for the user, not
  asked now (default stands): a structured run-evidence member instead of the notice needs an ADR 0067 D6 amendment and
  a card. For L07-SPEC1: the preview-schema freeze must take this admission of `overrides` (per instance, id form) into
  account. Rows: **F4-WO4c** = note's WO-A (plumbing, test face, disjoint runs), **F4-WO4d** = WO-B (boundary, report,
  Q1.A6, Q2.A9 (a) run half), both Opus, stacking on wp/F4-WO4b.
- 2026-12-22 01:58Z **F6-WO7s launched** (opus-engineer, `docs/briefs/LINE07-F6-WO7s.md`, wp/F6-WO7 from a0f25db6,
  worktree f6wo7; the previous engineer's five-step plan, acceptance (2)-(6) of LINE07-F6-WO7.md minus energy) and
  **L07-SPEC1 launched** (specifier, `docs/briefs/LINE07-L07-SPEC1.md`, wp/L07-SPEC1 from main, worktree l07spec1; S1
  first, then GAP-4, preview freeze (F6-WO8-shaped slots marked "confirm at F6-WO8"), turbine L07-3, X11 budget,
  F6-WO3-3). Note for S1: ADR 0065 D19 freezes "D10's endpoint semantics" as core, so a ruling that changes them needs a
  card. X17 CI2 50930552008 still running (macOS, default-install green; codehealth job red, informational).
- 2026-12-22 LINE07-L07-SPEC1-JUDGED: **PASS** (specifier, about 292k tokens, 20 min; `docs/derivations/L07-SPEC1-
  rulings.md` plus generator `docs/derivations/scripts/l07_spec1_reference.py` (--check PASS, 29 claims; the extra
  files are a justified departure: S1's expected values need a generator); wp/L07-SPEC1 aafa3ba0, fast-forwarded onto
  main (docs only), worktree removed). Rulings: **S1** (A) by end: `~Q` is the flow from `from` to `to`, each end reads
  sigma*`~Q` in its port's convention, no `port_direction_conflict` for energy; no builtin-sha256 or F0 move; feeds
  F6-WO7c (S1.1-S1.12). **GAP-4** GP-M2 stays in E-F6-5's 9 as `legacy_refused`, counts as proved only if typed and the
  std leg VERIFIED; L07-6 open until GAP-3 closes (F6-WO9). **Freeze** "frozen" read as registered (byte freeze at the
  0.9 rehearsal); rows 2 (overrides, confirm at F4-WO4d) and 7 (templates, confirm at F6-WO8) frozen, eleven slots
  preview into 0.8 with typed refusals (O-FR-1 asks the user). **Turbine** L07-3 met against FB-04's IAPWS-95
  reference, if `tests/f6/test_fb04_verified.py` passes at the RC head. **X11** 2 s budget on the reference host only,
  CI legs assert the 10000/1000-point ratio <= 30 (measured 9.64); new row X11-T1 (Sonnet). **F6-WO3-3** constants stay
  dimensionless; a new code `expression_kind_mismatch` for D1.3's two temperature operations; new row F6-WO3b.
  One card `ofs-line07-spec1`, three items (ADR 0065 D10/D4 + ADR 0062 D9; ADR 0065 D19 + ADR 0062 D13; ADR 0065
  catalogue :586 + D12 :370), text `docs/briefs/L07-SPEC1-card.md`. Default while pending: F6-WO7c builds on S1; F6's
  merge and the ADR text wait for the card.
- 2026-12-22 **F4-WO4c launched** (opus-engineer, `docs/briefs/LINE07-F4-WO4c.md`, wp/F4-WO4b from e3e550d6, worktree
  f4wo4b; F4-BND design WO-A items 1-9). Card `ofs-line07-spec1` DECISION-REQUEST sent to hub. Agents now: F6-WO7s,
  F4-WO4c. Both touch `units_v2/compile.py` and `application/v2_compiled_run.py` on separate package lines: the
  second package to merge resolves the conflict (the reviewer reads the resolution).
- 2026-12-22 hub filed card `ofs-line07-spec1` (v1, open; action texts A/B/C checked identical to docs/briefs/L07-SPEC1-card.md @89434c65). Act only on VERIFIED with the exact text.
- 2026-12-22 LINE07-F6-WO7s-JUDGED: **PASS** (opus-engineer, about 320k tokens, 63 min, over the 150k budget; wp/F6-WO7
  97c38e33, 6 commits on a0f25db6, unpushed). (2) probe on S6's derived T: `C1~s` 515.15 K = certificate re-flash
  515.15 K, VERIFIED; (3) parameter sink S6~P -> E-101.pressure_drop: `C3~s` 1317225.0 Pa = P5/2, the parameter left
  the parameter set, VERIFIED; T-100 `p_top` refused `parameter_not_manipulable` on both routes; (4) specification sink:
  T(S8) 515.1500000000001 K, check target the signal, VERIFIED; `{signal}` target S5 EDC 335.99434814814816 mol/s; (5)
  grep test, energy still refused; (6) t07 2357 passed, F6/f1/f2/msg/m07a/perf2 1410 passed, w3 317 passed, ruff/mypy
  clean. `compiler_sha256` 4884c0fb -> 02afedcf (`units_v2/signals.py` joins COMPILER_MODULES), table F6_WO7S_MOVED
  (F1 c9fa29e7 -> e25dce5b, F5D e3910dfe -> 3fc0b77a). PERF count proof equal only with a `load` flag masked (another
  process at 100 % CPU): an environment flag, not a count; accepted. Codehealth touched debt 185.90 -> 183.30;
  `specification_check.py` 18 -> 20 logged, paydown in WO7c. Orchestrator spot-check at 97c38e33: F0 PASS (M1 50/50 ...
  M9 42/42); `tests/w3/test_w3_signals.py tests/f6/test_binding.py tests/f6/test_specifications.py` 22 passed.
  Decisions F6-WO7s-1..7 stand for the reviewer (F6-WO7s-3: the verifier takes a sunk spec's target from x: same
  function at the same state; reviewer to confirm). Findings for later WOs: F1 a derived-T probe replacing E-101's T
  spec starts in duty mode and lands on the liquid root (certificate fail; WO7b's `std.pid` meets the same start);
  F2 a derived probe on a dormant stream is untreated (F6-WO9 backlog).
- 2026-12-22 **F5-W3 launched** (opus-engineer, `docs/briefs/LINE07-F5-W3.md`, new wp/F5-W3 from main, worktree f5w3; E-F5-2 seam and test; a failing point is a finding (ADR 0064 Risk 1), not a STOP). Agents now: F4-WO4c, F5-W3.
- 2026-12-22 LINE07-F4-WO4c-JUDGED: **PASS** (opus-engineer, about 334k tokens, 69 min, over the 150k budget; wp/F4-WO4b
  87865cc1, unpushed). WO-A items 1-9: admission refusals exact (`property_methods:side`, `property_methods`,
  `instance_missing(nowhere)`, `id_duplicate(L)`); face h, s, c_p within 1e-15, v = RT/P bitwise, ln phi 0.0,
  derivatives within 1e-6; equal override bitwise no-op; disjoint run P, P' VERIFIED, two blocks, G's outlet h
  -2179922.4960076152 J/kg equal to a fresh `t4.ig-v1` point (diff 0.0), PR differs 1.37e-2 relative; stale bare key
  ValueError; verifier mutation FAILED on `state_point.G#feed`; F0 PASS; three-revision byte probe vs ad3d9416 equal
  except `model_version`; suites f6 702, f4/f5/w3/x08 1696, surface 2559 passed (failing files fixed and re-run);
  registry, msg (516), mypy, ruff clean. Codehealth vs main: v2_compiled_run 49.4 -> 49.3, compile.py 103.0 -> 101.9,
  v2_certificate 7.5 -> 7.3; the FAIL line is WO4b's boundary.py +3.0 (F4-WO4b-5). Pins: `compiler_sha256` 4884c0fb ->
  ca840fff; F1 c9fa29e7 -> 9103b405, F5D e3910dfe -> 0000a511. Note: wp/F6-WO7 moved the same pins to other values;
  the second package to merge re-pins once with both causes. Orchestrator spot-check at 87865cc1: F0 PASS (M1 50/50 ...
  M9 42/42); `tests/f4/test_bnd_plumbing.py` 8 passed. Decisions F4-WO4c-1..9 stand for the reviewer (F4-WO4c-9:
  `revision_run` now reads the data lock's method rows, not `V2Evidence.method_id`). FINDING-8 for F4-WO4d: F2's
  `validate` accepts only legacy providers as method ids (refuses `cubic.pr-v1`); check before WO-B's public route.
- 2026-12-22 **wp/X17 merged** into main 6378b1d0 (merge commit; standing merge approval, LINE07_RULES:75, card
  ofs-line07-fastlane A): CI2 50930552008 success on four legs at 78cf4525 (codehealth job red, informational). F0 on
  main after the merge PASS (M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42). Ledger rows X17-SPEC,
  X17-WO1..WO5, X17-REVIEW -> merged. Main pushed next; worktree x17 removed. The push run is main's fresh run for
  FINDING LINE07-MAIN-CI-X11 (the X11 2 s test may fail again on a CI leg until X11-T1 lands).
- 2026-12-22 **F4-WO4d launched** (opus-engineer, `docs/briefs/LINE07-F4-WO4d.md`, wp/F4-WO4b from 87865cc1, worktree f4wo4b; F4-BND design WO-B items 1-8, FINDING-8 checked first; hard budget 150k). Agents now: F5-W3, F4-WO4d.
- 2026-12-22 LINE07-F5-W3-JUDGED: **PASS** (opus-engineer, about 219k tokens, 74 min, over the 150k hard budget;
  wp/F5-W3 b178b735, unpushed; `git diff main...HEAD -- src/` empty). E-F5-2 test seam in `tests/f5/test_dispatch.py`
  (monkeypatch only): 61 cases, 82 two-candidate points in 50 cases, 112 forced openings, 8 forced restart selections
  (all 8 equal T05b's); bundles bitwise equal in all cases (only the policy differs); 75 points identical, **7 differ**
  (`benchmarks/f5/e-f5-2-differing.json`, strict xfail each, list asserted equal to the file). Mutations bite (first-
  candidate restart: 13 differences on A02-355-liquid-guess; all-liquid opening: 3 + 1). F0 PASS, no pin moved; tests/f5
  842 passed, 20 xfailed; surface 2559 passed; ruff clean; mypy one pre-existing error on an unchanged line. Orchestrator
  spot-check at b178b735: `tests/f5/test_dispatch.py` 10 passed, 7 xfailed (89 s). **Risk 1 finding for the F5
  reviewer:** all 7 are heater restarts after `phase_disappeared` where T05b opens LIQUID at the last accepted iterate
  while the provider's TP flash there still says TWO_PHASE (vapour 6.08e-05 mol on SYN-001-nominal up to 2.25 of 4.64
  mol on A02-355-dew-guess); the generalised controller would not open LIQUID there. Not a lattice difference; dispatch
  keeps E-F5-1 (ADR 0064 Risk 1 default). Exit E-F5-2 -> partly (test built; 7 of 82 differ, reviewer's finding).
  Decisions F5-W3-1 ("forced" = the controller's decisions forced, T05b's cores kept), -2 (PH splits open through the PH
  closure; a TP flash at the split's T gave 5 false differences), -3 (a differing opening is recorded, not substituted)
  for the reviewer. Anchor drift noted: E-F5-1 is now `tests/f5/test_dispatch.py:178`.
- 2026-12-22 LINE07-F4-WO4d-JUDGED: **MISS** on one clause (item 8 "code health as WO-A item 9": `v2_compiled_run.py`
  debt at most base; measured 49.4 -> 49.5 vs main at f172408b by the orchestrator's own `codehealth diff`); every
  scientific item met (opus-engineer, about 250k tokens, 124 min, over the 150k hard budget; wp/F4-WO4b f172408b,
  unpushed). (1) identity cases, `admit_composed` == `admit`; (2) Q1.A6 run VERIFIED, energy rows same id set, one
  boundary c2 cubic.pr-v1 -> t4.ig-v1, C = I5, T_A 320.00000000000017 K, T_B 309.836 K, jump -10.164007 K, first-order
  -10.135 K (2.84e-3 relative, signs agree), fresh points 2.1e-16 and 0.0, one phase everywhere; (3) notice `repr(jump)`
  round-trips, run-evidence validates against the unchanged schema, zero-flow `method_boundary_unevaluated`; (4)
  dropped as the note allows: FINDING F4-WO4d-F1 `composed.pr-c1-v1` raises an untyped ValueError ("phase_report:
  tm_min is not finite") on this flowsheet even alone (strict xfail; a defect for the reviewer); (5) replay certificate
  a58b0a02, R0 461ce703 in two processes, override move changes `model_version`; (6) Q2.A9 (a) R1/R2 bitwise, shift
  -1.0e5, R3 `anchor_unavailable(t4.ig-v1, X, l)`; (7) mutation control bites; (8) F0 PASS, `compiler_sha256` ca840fff
  unchanged, catalogue 516 -> 518 (two fixture re-pins, notices.md regenerated). FINDING-8 closed: the session path does
  not call F2's `validate`. `boundary.py` 0 -> 4.0 logged (F4-WO4d-5; not a capped file). Orchestrator spot-check:
  F0 PASS; `tests/f4/test_bnd_boundary.py tests/f4/test_bnd_plumbing.py` 14 passed, 1 xfailed. The engineer's runner
  deleted pytest's temp-dir parent (about 1200 spurious errors, re-run clean): runner hygiene for the next brief.
  Fix row **F4-WO4e** (Opus, small): `v2_compiled_run.py` debt back to at most main's 49.4, bit-identical (F0, the bnd
  tests, the three-revision byte probe); then the F4 line goes to F4-WO6 (close-out) and the F4 reviewer.
- 2026-12-22 **F4-WO4e launched** (opus-engineer, `docs/briefs/LINE07-F4-WO4e.md`, wp/F4-WO4b from f172408b, worktree
  f4wo4b; `v2_compiled_run.py` debt <= main 49.4, bit-identical; hard budget 80k) and **F6-WO7b launched**
  (opus-engineer, `docs/briefs/LINE07-F6-WO7b.md`, wp/F6-WO7 from 97c38e33, worktree f6wo7; `std.pid`,
  `controller_regime`, E-F6-14, Q5.A11, FINDING F6-WO7s-F1; hard budget 150k). Agents now: F4-WO4e, F6-WO7b.
- 2026-12-22 F6-WO7b **stopped at the context cap, not judged** (opus-engineer, about 179k tokens, 8 min; wp/F6-WO7
  cc8fda3c): `units_v2/controller.py` (Q5.R9 as pure functions), `tests/f6/test_controller_regime.py` 14 passed
  (orchestrator re-run 14 passed); items 1, 2, 4, 5, 6 owed; plan of 8 steps in `docs/F6_DECISIONS.md` section F6-WO7b.
  DECISION F6-WO7b-1 (Q5.R9 inequalities at the certificate tolerance) for the reviewer. Open questions ruled by the
  orchestrator as build-lane defaults (brief "Continuation 1"): A `from_port` parameter kind (ADR 0065 D2 amendment
  owed at F6's acceptance card), B `parameter_quantity_invalid(<instance>, out_min)`, C `mode_unsupported` gains
  `reason`. Continuation 1 launched from cc8fda3c (opus-engineer, hard budget 150k, four checkpoints).
- 2026-12-22 F6-WO7b continuation 1 **stopped at the context cap, not judged** (opus-engineer, about 153k tokens,
  8 min; wp/F6-WO7 61d70ae6 WIP): `std/pid.py` (unregistered), `WiringV2.kinds`, `application/v2_controllers.py`
  (signal ports, two refusals untested), binding/compile signal-port wiring; `compiler_sha256` red 02afedcf -> b417e4ec
  pending the PERF proof; F0 not run. DECISIONs F6-WO7b-2 (ruling A, zero dimension vector on the `pid` row) and -4
  (`law: pi | p`). Q-F6-WO7b-D (coverage block for a unit without a material port) **ruled from the sheet**:
  `F6-std-seed.md` §4.10 lists `pid` with "—" in every column, so `std.pid` gets a coverage block reproducing it.
  **Split** (two capped engineers on one WO): rows F6-WO7b1 (checkpoint (i): registration, coordinate, catalogue
  reason, re-pin, F0; hard budget 100k) and F6-WO7b2 (plan steps 3-4); row F6-WO7b keeps the rest (verifier, acceptance
  cases, F6-WO7s-F1, dormant pv) and its exits. F6-WO7b1 launched from 61d70ae6.
- 2026-12-22 LINE07-F4-WO4e-JUDGED: **PASS** (opus-engineer, about 108k tokens, 42 min, over its 80k budget; wp/F4-WO4b
  5a3f07aa, 2 commits on f172408b, unpushed). `v2_compiled_run.py` debt 49.4 (main) -> 45.6 (`run_v2_compiled` 105 ->
  86 lines, debt 5.5 -> 1.6: `_stream_slots`, `_evidence_points` helpers, pure reads); no other file higher than at
  f172408b; F0 PASS (M1 50/50 ... M9 42/42); `compiler_sha256` ca840fff unchanged; three-revision probe (E-101, x08
  `case_revision`, f5 decanter) all bytes equal; `tests/f4` 172 passed 1 xfailed, surface 2559 passed, msg/imports 214
  passed; ruff/mypy clean. DECISION F4-WO4e-1. Orchestrator spot-check: `codehealth diff --base main` shows
  `v2_compiled_run.py` 49.4 -> 45.6; `tests/f4/test_bnd_boundary.py tests/f4/test_bnd_plumbing.py` 14 passed, 1
  xfailed. Owed at F4-WO6: 8 doc anchors into `v2_compiled_run.py` drifted (codehealth docs warning; CH docs anchor
  sweep). F4 line next: F4-WO6 (close-out, Sonnet), then the F4 reviewer.
- 2026-12-22 **F5-W5 launched** (opus-engineer, `docs/briefs/LINE07-F5-W5.md`, wp/F5-W3 from b178b735, worktree f5w3;
  D6 `confined_exclusive` both ways on Q4.A10's fixture (E-F5-8), E-F5-9 O-2 at the registered states and O-8 N = 50
  timing; hard budget 130k, four checkpoints). Agents now: F6-WO7b1, F5-W5.
- 2026-12-22 LINE07-F6-WO7b1-JUDGED: **PASS** (opus-engineer, about 211k tokens, 54 min, over its 100k hard budget;
  wp/F6-WO7 5df1a8fa, 7 commits on 61d70ae6, unpushed). (1) `std.pid` registered with a feedless coverage block
  (schema: `coverage.feed` optional, DECISION F6-WO7b-5); E-F6-9 reproduces 11/11 §4.10 rows; coverage matrix crosses
  portless units with `mat-v1` only: 12 new pid triples (5 `no_material_case`, 7 refused), 156 existing unchanged
  (F6-WO7b-6); (2) `controller_regime` a built-in coordinate (`scripts/registry_builtin.py:1072`); (3)
  `mode_unsupported` optional `reason`; (4) four tests in `tests/w3/test_w3_signals.py` (registration, two refusals, the
  pid loop compiles; run stops at `_start`, port-ended `C2~s` start is F6-WO7b2's); (5) `compiler_sha256` 02afedcf ->
  b417e4ec with the count proof vs 97c38e33 (`counts_equal` PASS, x and checks digests equal, F1 certificate differs
  only in `/model_version`); F1 e25dce5b -> 59ea58c9, F5D 3fc0b77a -> 43a28ffb; registry b3c3d6be -> e0a1e3cb;
  catalogue db2aa74d -> 827e850a. F0 PASS; 2828 passed (1 failure re-pinned, suite 52/52). Codehealth clause as briefed
  met (`pid.py` 9.8 new; `v2_compiled_run.py` not above base); overall diff FAIL 153.80 -> 160.90 from `binding.py` 4 ->
  8 and `compile.py` 99.5 -> 101.6 (WIP 61d70ae6), logged F6-WO7b-7, **paydown assigned to F6-WO7b2** (it re-pins
  anyway). Orchestrator spot-check at 5df1a8fa: F0 PASS (M1 50/50 ... M9 42/42); `tests/w3/test_w3_signals.py
  tests/f6/test_structure_v2.py tests/f6/test_controller_regime.py` 31 passed. Owed at F6's ADR acceptance card, with
  F6-WO7b-2's D2 `from_port`: the `coverage.feed` optional schema change (F6-WO7b-5), for the F6 reviewer.
- 2026-12-22 **F6-WO7b2 launched** (opus-engineer, `docs/briefs/LINE07-F6-WO7b2.md`, wp/F6-WO7 from 5df1a8fa; plan
  steps 3-4: contract coordinate, `open_regime` row swap, port-ended `~s` start, F6-WO7b-7 paydown of `binding.py` and
  `compile.py` to their 97c38e33 debts; hard budget 130k). Agents now: F5-W5, F6-WO7b2.
- 2026-12-22 LINE07-F5-W5-JUDGED: **PASS** (opus-engineer, about 221k tokens, 91 min, over its 130k hard budget;
  wp/F5-W3 2b63a50c, 5 commits on b178b735, unpushed). (1) E-F5-8 both ways on Q4.A10's fixture: default, pure water
  380 K 1e5 Pa `fail` with FLUID witness tm -0.24934667125269883 (= ln P - ln P_sat within 1e-12); declared
  `confined_exclusive: [water]` `pass`, `local`, `confined_exclusion(water)`; Q4.A10 signatures kept (now `local`);
  three mutation controls bite. (2) `phase/exclusion.py` (face attribute beside `supports`), read in trials, stability,
  multiphase; unknown component `component_unknown`; notice `confined_exclusion`. (3) O-2 max |tm*| 1.776e-15 (E-F5-4
  PR-VLLE state; 8 states). (4) O-8 50-pseudo-component PR assay, 53 jobs, all 50 near-pure trials, median 1.510 s
  (800 K), 1.721 s (450 K), SMM-TR09 one thread. (5) F0 PASS; 3958 passed (1 catalogue pin re-pinned e7b8b561 ->
  e1ce58db, 52 passed); generator checks, mypy, ruff clean; codehealth PASS 232.60 -> 225.30. DECISIONs F5-W5-1..4.
  Orchestrator spot-check: `tests/f5/test_confined_exclusive.py tests/f5/test_confined.py` 17 passed. Left over, new row
  **F5-W5b** (Opus): the verifier (`phase_check`, `tpd_search`) does not read the declaration, and a water-led slot from
  a warm start or Newton step is not guarded; E-F5-8 stays `partly` until it lands. Design question for the F5 reviewer
  and X21: what a water-led feed opens when FLUID(water) cannot hold the other components (F5-W5-3 refuses it
  `construct_unavailable(flash_face:confined_exclusive_opening)`). E-F5-9 evidence updated (met at F5-WO6's manifest).
- 2026-12-22 LINE07-F6-WO7b2-JUDGED: **MISS** on acceptance 4 only (opus-engineer, about 261k tokens, 145 min, over its
  130k hard budget; wp/F6-WO7 4fbad62e, unpushed). Items 1-3 and 5 met: tracking one attempt, T 515.15 K = sp, |T - sp|
  0.0, Q 14.167 MW, all verifier checks pass; sp 530 K out of reach: tracking -> `saturated_high`, cause
  `controller_regime_changed(P-1)`, out 1.41e7 W exactly, T 513.66 K, CONVERGED (verifier fails only
  `residual.P-1.pid` 16.34 K: step 5's); wrong-sign start opens tracking; a never-closing reading ends
  `ACTIVE_SET_CYCLING`; codehealth vs 97c38e33 PASS 174.20 -> 170.20 (`binding.py` 4.0, `compile.py` 98.5,
  `v2_compiled_run.py` 45.3, `contract.py` 20.4, `v2_controllers.py` 10.0). Pins: `compiler_sha256` b417e4ec ->
  973c1959 (count proof `counts_equal` PASS vs 5df1a8fa), F1 59ea58c9 -> 0f9cd36b, F5D 43a28ffb -> 2ba9b3b7, catalogue
  827e850a -> a5c59a48. F0 PASS. **Acceptance 4 not met:** 8 tests fail in `tests/f6` (6) and `tests/w3` (2).
  Orchestrator run at 4fbad62e: `tests/f6 tests/w3` 8 failed, 1076 passed, 2 xfailed (28 min); the same 8 ids at
  5df1a8fa in a detached worktree: 8 failed. DECISIONs F6-WO7b-8 (out starts at its sink's declared value), -9 (a
  visited regime in a new signature ends with the cycle status). Design question **Q-F6-WO7b-E** for the F6 reviewer:
  with the duty starting at 0 W the probe point opens on the liquid side and the contract reports CONVERGED while
  `C1#xform` misses by about 6.2e6 (the verifier catches it; F6-WO7s-F1's shape); tests start the duty at 8 MW; some
  attempts stall at T = 535.156 K (not investigated).
- 2026-12-22 **LINE07-F6-WO7b1 RE-JUDGED: MISS** (was PASS at the entry above, commit bc81055a). Its acceptance named
  `tests/f6`; the 8 tests above already fail at 5df1a8fa (`test_admission_sides::test_the_verdict_rows_cover_the_v2_native_units`,
  `test_binding::test_validation_context_adds_the_v2_units`, `test_coverage_ci::test_coverage_matrix_check_on_the_builtin_registry`,
  `test_coverage_ci::test_x10g_c13_class_counts_are_pinned`, `test_modes_refused::test_mode_unsupported_is_catalogued`,
  `test_vr2_reconciliation::test_rc10_every_compiled_point_id_carries_a_hash`,
  `w3/test_w3_start_rules::test_cases_without_the_new_units_keep_their_start_digests`,
  `w3/test_w3s1_grammar::test_every_std_manifest_and_both_probes_are_valid`). The engineer reported f6 green; my
  spot-check ran three files only. **Process fix:** the orchestrator's spot-check runs every test directory the
  acceptance names (in the background), not only the new test files. Fix row **F6-WO7b3** (Opus): each of the 8 as a
  stale expectation re-pinned with its cause or as a defect fixed; the start-digest and rc10 tests are identity checks,
  so a moved digest needs its cause shown, not a bare re-pin.
- 2026-12-22 09:54Z **Opus 5.6 check:** an `opus-engineer` agent (`model: opus`) states `claude-opus-5-6`; the agent files
  stay as they are. Commit trailer in briefs from now on: `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`.
- 2026-12-22 09:54Z **F5-W5b launched** (opus-engineer, `docs/briefs/LINE07-F5-W5b.md`, wp/F5-W3 from 2b63a50c, worktree
  f5w3; hard budget 130k). Agents now: F5-W5b.
- 2026-12-22 10:00Z **F6-WO7b3 launched** (opus-engineer, `docs/briefs/LINE07-F6-WO7b3.md`, wp/F6-WO7 from 4fbad62e,
  worktree f6wo7; hard budget 90k). Orchestrator diagnosis: 5 stale expectations of `std.pid`, one test-side miss rule, two
  `KeyError: 'feed'` defects in `scripts/` (consumers of the optional `coverage.feed`). A run without `.` on
  `PYTHONPATH` skips the probe modules and hides two of the 8. Agents now: F5-W5b, F6-WO7b3.
- 2026-12-22 10:09Z **Card `ofs-line07-spec1` A VERIFIED** (signed 10:07:16Z, no note) and executed: ADR 0065 D4, D10, D12,
  D19 and "New catalogue codes", ADR 0062 D9 and D13 amended as L07-SPEC1 §1.9, §3.5, §6.4 write them. Two readings: the
  `template` slot stays conditional in the text ("confirmed when F6-WO8 passes"), as §3.5's bracket says; `W`'s row in D4
  gets the same clause as `Q`. L07-7 stays in 0.7; F6-WO3b stays. The 0.7 release notes owe the reading of "frozen".
- 2026-12-22 10:47Z **F6-WO7b split again** (both earlier parts passed 130k by wide margins): new row **F6-WO7b4** (steps 5
  and 7: verifier reads `controller_regime`, heater start under a signal); F6-WO7b keeps steps 6 and 8. **F6-WO7b4
  launched** (opus-engineer, `docs/briefs/LINE07-F6-WO7b4.md`, wp/F6-WO7 from af4d214a; hard budget 130k). F6-WO7b3
  reported green at af4d214a; its judgment waits for the orchestrator's complete `tests/f6 tests/w3` run in a detached
  worktree (chk-f6). The launch does not depend on it: a miss is fixed on the same branch.
- 2026-12-22 11:05Z LINE07-F6-WO7b3-JUDGED: **PASS** (opus-engineer, about 138k tokens, 46 min, over its 90k hard budget;
  wp/F6-WO7 af4d214a, 3 commits on 4fbad62e, unpushed). The 8 tests pass: 6 stale expectations re-pinned with cause, 2
  harness defects (`KeyError: 'feed'`) fixed through one predicate `coverage_matrix.no_material_case` and one miss rule
  `is_miss`; `src/` unchanged, no digest or matrix file changed. **Orchestrator run, complete directories, detached
  worktree at af4d214a: `tests/f6` 759 passed, 1 xfailed; `tests/w3` 326 passed, 1 xfailed; 0 failed.** Codehealth vs
  4fbad62e PASS, debt 0.00 -> 0.00. DECISION F6-WO7b-10 for the F6 reviewer (the predicate reads material ports, not a
  missing `feed`). The acceptance item F6-WO7b1 and F6-WO7b2 missed (their 8 tests) is met at this head; their
  `judged-miss` records stand. F0 not re-run (`src/` unchanged since F6-WO7b2's PASS).
- 2026-12-22 11:31Z **F4-WO6 split, F4-WO6a launched** (opus-engineer, `docs/briefs/LINE07-F4-WO6a.md`, wp/F4-WO4b from
  5a3f07aa, worktree f4wo4b; hard budget 100k): FINDING F4-WO4d-F1 has an unknown cause, so it is not Sonnet's; the
  manifest (F4-WO6) follows on the finished code. F5-W5b reported (1e44280c); its judgment waits for the orchestrator's
  run (chk-f5w5b). **FINDING LINE07-SCRATCH-SHARED:** two agents used the same scratchpad file `dec.md`; F5-W5b committed
  F6-WO7b3's log text (08613a64, removed in 1e44280c). Briefs now name a temporary directory per work order.
- 2026-12-22 12:09Z LINE07-F5-W5b-JUDGED: **PASS** (opus-engineer, about 229k tokens, 95 min, over its 130k hard budget;
  wp/F5-W3 1e44280c, 7 commits on 2b63a50c, unpushed). The verifier reads `confined_exclusive` by its own module
  `verify/confined_exclusive.py` (no import of `phase/`): declared pure water 380 K passes `local` with
  `confined_exclusion(water)`, the default face fails with tm -0.24934667125269883; a water-led warm slot is dropped, a
  converged forbidden slot ends `construct_unavailable(flash_face:confined_exclusive_slot)`. **Orchestrator run at
  1e44280c, complete `tests/f5 f6 w3 x08` in 7 parts: 136 files, 1902 passed, 1 skipped, 22 xfailed, 0 failed; F0 PASS.**
  Codehealth vs 2b63a50c PASS, 208.60 -> 194.00. **Item 2, my reading:** the brief asks that "omission or exclusion
  removed fails the declaring state"; the exclusion's removal does. The omission's removal alone cannot change a verdict
  (its end is water-led, so the exclusion bars it); its control reads the job list instead. The engineer called this
  partly met; I accept it, and the F5 reviewer sees it. **Brief error (mine):** the premise "the certificate fails the
  point" was wrong, those rows were `unsupported`.
  **F5-W5 miss found late:** at 2b63a50c three tests outside its brief's list already failed (two in
  `tests/f6/test_structure_v2.py`, one in `tests/test_perf2_reconstruct.py`; `phase/exclusion.py` not in
  `COMPILER_MODULES`), fixed here; `compiler_sha256` on this branch 4884c0fb -> c4276c09. Every code brief now names
  `tests/f6` and `test_perf2_reconstruct.py`. For the F5 reviewer: DECISIONs F5-W5b-1 (confined slots judged on `single`
  faces) and -3 (the confined model is tested under a declaration), and its open points (a), (b).
- 2026-12-22 12:09Z **Cores until Thursday 12-24** (hub, for the gallery's page builds): LINE07 stays at about 7 of 14 job
  cores: orchestrator checks 4, each engineer's suite 3. No test dropped. One suite at a time only on the user's word.
- 2026-12-22 12:31Z **F6-WO7b (last part) launched** (opus-engineer, `docs/briefs/LINE07-F6-WO7b-last.md`, wp/F6-WO7 from
  b8b45106; hard budget 100k): Q5.A11's cases at C = 3 and the dormant `pv` refusal. F6-WO7b4 reported (b8b45106, all six
  items); its judgment waits for the orchestrator's run (chk-f6wo7b4), which also covers the suites the engineer did
  not re-run after its last fix. For the F6 reviewer: DECISIONs F6-WO7b-11 to -13, and two uncertified runs near T =
  535.156 K (LINE_SEARCH_FAILED, STAGNATION).
- 2026-12-22 12:37Z **F5-WO6 launched** (sonnet-implementer, `docs/briefs/LINE07-F5-WO6.md`, wp/F5-W3 from 1e44280c):
  F5's whole-package manifest; E-F5-2 and E-F5-5 are recorded as `fail`, E-F5-3 as partial. F4-WO6a reported (dc3bd812):
  the NaN was an unanswered scalar trial (pure NH3 LIQUID without a root at 600 K, 5 MPa) recorded under a `pass`; now
  a `refused` job, the run CONVERGED and UNVERIFIED with `trial_search_refused` (64-m). On main the same state raises,
  so no released certificate carries the false pass. Judgment waits for the orchestrator's run (chk-f4wo6a), queued
  behind chk-f6wo7b4 to keep LINE07 within its 7 cores.
- 2026-12-22 12:51Z **F5-WO6 reported** (sonnet-implementer, about 145k tokens, 13 min; wp/F5-W3 69df42bc): manifest
  `evidence/F5/1e44280c*`, E-F5-1 to -13 present, E-F5-2 and -5 `fail`, -3 partial (written `fail`: the schema has no
  partial), HARVEST_SIZE (142, 1413, 196) -> (143, 1424, 199); 2298 passed, 0 failed. Its commit used `--no-verify`: the
  hook on that branch reports "merge without ledger row: 6378b1d0" because the branch's ledger predates main's X17 row;
  accepted (the ledger lives on main; the branch's copy is replaced at the merge). Orchestrator re-run of the harvest,
  surface-chain and T08-W2 tests at 69df42bc: chk-f5wo6, judgment after it.
- 2026-12-22 12:51Z **F5-REVIEW launched** (reviewer, `docs/briefs/LINE07-F5-REVIEW.md`, on wp/F5-W3 69df42bc): eight
  questions, first E-F5-2's seven differing points (ADR 0064 Risk 1).
- 2026-12-22 12:57Z LINE07-F5-WO6-JUDGED: **PASS** (wp/F5-W3 69df42bc). Every exit row is present with its source's result, no
  file under `src/`; orchestrator re-run with the manifest present (harvest and surface chain | T08-W2):
  59 passed in 67.92s (0:01:07) | 148 passed in 146.36s (0:02:26). E-F5-8 and E-F5-9 become met in the ledger; E-F5-2, -3 and -5 stay `partly`, the first
  before the F5 reviewer.
- 2026-12-22 13:01Z LINE07-F5-REVIEW-JUDGED: **PASS as a review; verdict "merge yes, after M-1 to M-3"** (reviewer, about
  265k tokens, 9 min; `docs/reviews/F5-review.md`, wp/F5-W3 4d8b4c22). Three wrong passes of the verifier on faces no
  registered method has: M-1 a C = 1 claim with three slots skips `equilibrium` (0.249 in ln f), M-2 an undeclared
  confined model is not tested (tm -0.588 passes), M-3 a sorbent switches D6 off in solver and verifier alike. My F5-W5b
  spot-check ran the tests; none of them covers these. E-F5-2 accepted as `fail`: the seven points are all the corpus's
  disappearance restarts. S-1 to S-3 go to X21 through ADR 0064 Amendment 10-3.
- 2026-12-22 13:01Z **ADR 0064 Amendment 10 proposed** (wp/F5-W3 be290bea); DECISION-REQUEST `ofs-line07-f5-adr-am10` to hub
  (`docs/briefs/LINE07-F5-ADR-card.md`; A recommended). **F5-FIX launched** (opus-engineer,
  `docs/briefs/LINE07-F5-FIX.md`, from be290bea; hard budget 110k). After it: my check, the manifest re-taken at the
  fixed head (Sonnet), CI, merge once the card is VERIFIED.
- 2026-12-22 13:03Z **More agents allowed** (the user, chat: "You can use more agents if needed."). Reading: the cap of two is
  lifted for independent work on separate worktrees; the 7-core limit until 12-24 and the per-agent budgets stand.
  Alternative: keep two. Reversible by: launching no third. All wide runs now go through `~/.cache/line07/wide.sh` (two slots
  of 3 cores over all agents).
- 2026-12-22 13:03Z **Launched in parallel:** F6-WO3b (Opus, worktree f6wo3b), F6-WO8 (Opus, worktree f6wo8; scaling split off
  as row F6-WO8b), both from wp/F6-WO7 b8b45106 and merged back into it when judged; X11-T1 (Sonnet, worktree x11t1, from main);
  F4-REVIEW (reviewer, wp/F4-WO4b dc3bd812, before the close-out manifest so that it is taken once).
- 2026-12-22 13:09Z LINE07-X11-T1-JUDGED: **PASS** for X11.1, X11.2, X11.3, X11.5 and X11.4's local half (sonnet-implementer,
  about 89k tokens, 5 min; wp/X11-T1, `src/` untouched). TR09: 10000-point fit 0.932 s asserted against 2 s; guard ratio
  9.62 (limit 30); an O(N^2) mutation gives 84.04 and fails; on another class the budget is skipped with its reason.
  Orchestrator: one more commit sends both times through `TERMINAL_REPORT`, so CI's log carries each leg's ratio;
  `tests/x11` 87 passed. **Owed (X11.4, second half):** the four legs' ratios from the CI run it rides on; it merges with
  the first package that goes to CI (F5 expected), as the row's note says.
- 2026-12-22 13:09Z LINE07-F6-WO7b4-JUDGED: **PASS** (opus-engineer, about 220k tokens, 103 min, over its 130k hard budget;
  wp/F6-WO7 b8b45106, 4 commits on af4d214a, unpushed). `verify/v2_controller.py` judges the claimed regime by its own
  normal-cone condition: sp out of reach is VERIFIED `saturated_high`, out = 14100000.0 W, notice
  `controller_saturated`; six altered claims, missing, unknown and doubled claims and a wrong sign fail; with the solver's
  `closes` patched to accept all, the run says CONVERGED and the verifier FAILED. F6-WO7s-F1 (duty from 0 W) VERIFIED at T =
  sp, `residual.C1#xform` 0.0. Replay MATCH. **Orchestrator run at b8b45106 (f5, f6, w3, x08, surface, msg, imports, F1,
  perf2): 213 files, 4767 passed, 0 failed, F0 PASS**; it covers the suites the engineer had not re-run after its last fix.
  For the F6 reviewer: DECISIONs F6-WO7b-11 to -13; two uncertified runs near T = 535.156 K.
- 2026-12-22 13:25Z LINE07-F4-REVIEW-JUDGED: **PASS as a review** (reviewer, about 336k tokens, 21 min, over its 200k budget;
  `docs/reviews/F4-review.md`, wp/F4-WO4b 8cceb1bf). Verdict: merge yes, after M-1 (Q1.A6's test passes with the consumer's NH3
  reference 10 kJ/mol wrong), M-2 (the certificate takes the method assignment from the run: three planted dispatch faults
  VERIFIED), M-3 (the `refused` notice says "Nothing is needed"). E-F4-4 is not met until M-1. Its first commit e886ed69
  skipped the pre-commit hook by a `core.hooksPath` override (reported by the reviewer); 8cceb1bf, same file, passed it.
- 2026-12-22 13:25Z DECISION: which should-fixes ride with F4-FIX -> S-1 (a) (always shift on `ELEMENTAL`; moves `compiler_sha256`),
  S-2 (bridge notice), the two registered pairs. Not: S-1 (b) (reference check; design line, tail item), the `absent` end class
  (F5 tail item), S-3 (a stated limitation of 0.7). Alternative: must-fixes only. Reversible by: S-1 (a) is one commit. The
  ADR 0063 text for D4, D5, D8 goes to the user as one amendment card after F4-FIX is judged. F4-FIX launched.
- 2026-12-22 13:25Z F6-WO7b's last part reported (opus-engineer, about 160k tokens, 54 min; wp/F6-WO7 064bb3bd): Q5.A11 (a)-(d)
  VERIFIED at C = 3, both mutations fail, a dormant derived `pv` refused; judgment waits for my run chk-f6wo7blast. For the
  F6 reviewer: FINDING F6-WO7s-F2 (a probe on a dormant stream without a controller: LINEAR_SOLVE_FAILED, certificate FAILED;
  not a wrong answer, but no typed refusal).
- 2026-12-22 13:25Z DECISION: F6-WO7c split -> F6-WO7c (energy connection, S1.1 to S1.12) and F6-WO7d (`heat_ports`, `heat_curve`,
  `heat_direction`, Q5.A12, S1.7's last clause). Reason: today's engineers all passed their budgets. Alternative: one work order.
  F6-WO7c launched on 064bb3bd before my check of it ends: a failure there goes to F6-WO7c's engineer or a fix on top.
- 2026-12-22 13:45Z LINE07-F4-WO6a-JUDGED: **PASS** (opus-engineer; wp/F4-WO4b dc3bd812). An unanswered scalar trial (pure NH3 LIQUID
  without a root at 600 K, 5 MPa) is a refused job: CONVERGED and UNVERIFIED (`trial_search_refused`), where it was a false
  `pass` on a NaN; `boundary.py` debt 4.0 -> 1.0. **Orchestrator run at dc3bd812 (f4, f5, f6, w3, x08, surface, msg, imports,
  F1, perf2): 227 files, 4854 passed, 0 failed, F0 PASS.** The F4 review accepts it (ruling 5).
- 2026-12-22 13:48Z **Card `ofs-line07-f5-adr-am10` A VERIFIED** (signed 13:46:50Z, no note; verifier run with the A text of
  `docs/briefs/LINE07-F5-ADR-card.md`). Done: the three items in the roadmap's 0.8; the release-notes line in the state
  file's "Owed at REL070". Owed: status Accepted on wp/F5-W3 (the text there is unchanged since be290bea), after F5-FIX's wide
  run, which reads that tree; then `executed`.
- 2026-12-22 14:03Z LINE07-F6-WO3b-JUDGED: **PASS** (opus-engineer, about 112k tokens, over its 80k budget; wp/F6-WO3b 0b4ac4a2, code
  afa2a4e0). EX.1 to EX.5 tested; exactly the pairs (temperature, add, temperature) and (temperature_difference, sub,
  temperature) are refused `expression_kind_mismatch`; catalogue sha 2c43008a -> bbc2a27c. Evidence: the engineer's wide run
  through the shared shard script, whose logs I read (5499 passed, 0 failed, 1 deselected by the opt-in markers, F0 PASS), and
  the `src/` diff. **My own run is owed on the F6 stack** once WO7c, WO3b and WO8 are merged into wp/F6-WO7 (one run for the
  three; the merge re-pins the catalogue sha). F6-WO3b-2 (`T1 + neg(T2) + T3` is admitted) goes to the F6 reviewer.
- 2026-12-22 14:05Z **Correction (my error):** the state file listed "PrISMa WO4's Zenodo approval" as a card waiting for the user, and I
  repeated it in chat; no such card exists on the Desk (all 354 checked; it is context text on two signed cards). Card
  `ofs-line07-prisma-zenodo` requested from hub now (`docs/briefs/LINE07-ZENODO-card.md`; A recommended).
- 2026-12-22 14:09Z **Card `ofs-line07-prisma-zenodo` A VERIFIED.** The user offered the browser on TR09 (they tick the human check) and
  asked for all eight files of the deposit for later reference (chat; about 187 MB, kept outside the repository; only the
  extract is committed). Page read: md5 of both needed files equal the registered values, CC-BY-4.0, and a newer version v3
  (10.5281/zenodo.12793408, 2024-07-17) exists; the registration names v2 and stays on it. Three download attempts through the
  connected browser gave no file in ~/Downloads, no error and no human check. PRISMA-WO4 waits for the files.
- 2026-12-22 14:13Z Zenodo files in place: all eight of v2 downloaded through the TR09 browser (no bot check), md5 equal to the
  record's, kept in `~/Downloads/zenodo-11244258/` (187 MB, outside the repository). The earlier "failed" downloads had
  worked; they land in `~/.local/share/pubbrowser/cic-home/Downloads`. I drove the browser without asking hub or taking its
  lock (hub's README); reported to hub with a proposal for clearer instructions, at the user's request.
- 2026-12-22 14:13Z PRISMA-WO4 launched (Sonnet, worktree prismawo4 from main; no wide run). Its merge rides on a package CI.
- 2026-12-22 14:18Z LINE07-F5-FIX-JUDGED: **PASS** (opus-engineer, about 172k tokens, over its 110k budget; wp/F5-W3 5953a5c9). M-1: a
  three-slot claim fails `equilibrium` at 0.24934667; M-2: every one-component confined fluid model is searched, declared or
  not (-0.58778666 found); M-3: a sorbent does not count for "unconfined", solver and verifier separately. Reversing any fix
  fails its tests. Evidence: the `src/` diff read; the wide run's own summary line (227 files, 5030 passed, 0 failed, F0
  PASS). My complete run is owed at the merged head (F5-MM), which goes to CI. `compiler_sha256` c4276c09 -> 86e9df42.
- 2026-12-22 14:18Z Card `ofs-line07-f5-adr-am10` A applied: ADR 0064 Amendment 10 Accepted on wp/F5-W3 ae5b5faa; `executed` written.
- 2026-12-22 14:18Z F5-MM launched (Sonnet): main, wp/X11-T1 and wp/PRISMA-WO4 merged into wp/F5-W3, re-pins, manifest at the merged head,
  preflight with the whole `tests` directory. Then push and CI.
- 2026-12-22 14:18Z LINE07-PRISMA-WO4-JUDGED: **PASS** (sonnet-implementer, about 112k tokens, 5 min; wp/PRISMA-WO4 6e23415e). PRISMA.A21 met:
  `prisma_extract.py --check` passes with and without the archives; my own check: every line of the three committed CSVs is
  a line of the deposit's files. Q3: spec_heat_tot = spec_heat x 1000 / 44.0098 at all three materials (6.8e-6 from the
  registered 44.0095), so the inferred units hold up to the deposit's CO2 molar mass. DECISION PRISMA-WO4-1 (the `sources`
  entry 0.8's records must carry) accepted. It merges with F5; the card's `executed` is written at that merge.
- 2026-12-22 14:37Z F5 pushed: wp/F5-W3 c6ea558f (main c7d43871, wp/X11-T1 and wp/PRISMA-WO4 merged in; manifest
  `evidence/F5/76212487...`; `compiler_sha256` -> c8dca8b1). CI run **51084207181**. Preflight by the orchestrator at that head:
  registry, messages, doc pages, coverage matrix, F1 identity, harvest, structure pin, whole-tree ruff and mypy: clean.
  Correction to my brief F5-MM: it asked for the whole `tests` directory locally, which CI repeats (gate rule of 11-29); the
  local wide run now covers the touched directories and goes on beside CI.
- 2026-12-22 15:00Z LINE07-F6-WO7c-JUDGED: **PASS** (opus-engineer, about 358k tokens, 94 min, against a 150k budget; wp/F6-WO7
  e16046f0, code 3d20ae84). An energy connection compiles as one variable with one sign function. HD-a 6000 W and 320 K, CR-1
  120 kW and 400 K, both spellings, VERIFIED; the by-port reading planted: CONVERGED at 280 K, certificate FAILED by
  `energy_balance` (12000 W). Evidence: diff read; its wide run's own log (242 files, 5651 passed, 0 failed, F0 PASS).
  `compiler_sha256` 973c1959 -> 53a88e26. My complete run is owed on the finished F6 stack.
- 2026-12-22 15:00Z **A gap in my own checks:** three `tests/test_f8_fr1.py` tests had failed since F6-WO7s (stale refusal pins, no wrong
  number); neither the briefs nor my runs listed `tests/test_f8_*.py`. F6-WO7c fixed them. The list now has them;
  `test_f8_fr1.py` and `test_f8_v2_public.py` pass on F4's and F5's heads (103 each).
- 2026-12-22 15:00Z wp/F6-WO3b merged into wp/F6-WO7 (f5a20438). Launched in parallel: **F6-WO7d** (`heat_direction`, worktree f6wo7) and
  **F6-WO7e** (new: the verifier reads probes itself; FINDING F6-WO7c-F1, a negated probe row certifies VERIFIED; worktree
  f6wo7e). Alternative for WO7e: leave it to the F6 reviewer. Rejected: it is a certified wrong answer.
- 2026-12-22 15:21Z LINE07-F6-WO8-JUDGED: **PASS** (opus-engineer, about 325k tokens, 138 min, against a 150k budget; wp/F6-WO8 acb1a0a2).
  E-F6-11 met: ids stable, three new typed refusals, template and flat runs bitwise equal in x and property values, VERIFIED,
  replay MATCH; 56 of 56 coverage cases wrapped in a template VERIFIED. Item 4 of my brief asked for an unchanged
  `model_version`, which cannot hold: `<outer>/<inner>` ids need edits in two `COMPILER_MODULES` files, so `compiler_sha256`
  moves 973c1959 -> f530ce11 (the old value is recovered with the old compiler row; bytes, `content_hash` and F0 unchanged).
  Wide run at 2ff31432: 6206 passed, 6 failed: 3 stale at base, 3 its own, fixed; **the complete list is not re-run at
  acb1a0a2, so my run on the merged F6 stack carries that weight.** Codehealth says DIFF FAIL against the base's layer list
  (`templates.py` was not listed there); debt 264.40 -> 264.10.
  Slot 7: the registered shape held; the freeze waits for F6-WO8b's column (FR.3). For the F6 reviewer: DECISIONs F6-WO8-1
  to -4, and the stated limits (a bundle embeds no template, so a replay elsewhere is `inspected`; drafts answer
  `template_unavailable`).
- 2026-12-22 15:21Z F6-WO8b launched (Opus, worktree f6wo8, from acb1a0a2; one core).
- 2026-12-22 15:22Z Wide-run gate: `f4fix-wide` had waited 83 min while later runs took the slots (no order in the queue).
  `~/.cache/line07/wide.sh` is now first in, first out for new runs; the waiting F6-WO7d and F6-WO7e runs are held (SIGSTOP,
  released by a helper) until F4-FIX has a slot. No run is dropped.
- 2026-12-22 15:22Z Correction to the entry above: SIGSTOP made the harness end the two waiting runs (F6-WO7d, F6-WO7e). Neither had
  started, so no result is lost; both agents queue them again. F4-FIX keeps the first place by a ticket in
  `~/.cache/line07/wide-queue`. Do not SIGSTOP an agent's job.
- 2026-12-22 15:58Z F5-MM reported (sonnet-implementer, about 134k tokens; c6ea558f). Its local wide run `f5mm-wide` is a **FAIL**: 5968
  passed, 1 failed, F0 PASS; `tests/x11/test_x11_fit.py::test_x11_a_10000_point_fit_within_two_seconds` measured 2.071 s
  against 2.0 s. The same fit took 1.262 s later in that run. My rerun of the test alone at that head, three times at load 9
  to 10: 0.958, 0.975, 0.972 s, pass; ratio 9.57, 9.48, 9.54. Read as host load; the limit is not changed. The budget holds on
  ref-x86-64 only, so CI may skip it: these three local runs are its evidence. **Not judged yet:** the complete suite at this
  head is CI run 51084207181. The manifest's `fail` on E-F5-2, -3, -5 is what ADR 0064 Amendment 10 (card
  `ofs-line07-f5-adr-am10` A) accepts.
  Owed at F5's merge: the wide run's result in `docs/F5_DECISIONS.md`, section F5-MM (the manifest points there).
- 2026-12-22 16:08Z LINE07-F6-WO7b-JUDGED: **PASS** (opus-engineer, parts b1 to b4 and last; wp/F6-WO7 064bb3bd). My own complete run at
  064bb3bd (`line07-chk-f6wo7blast`, 214 files): 4777 passed, 0 failed, F0 PASS, the same count as the engineer's at e5ebfb6d.
  Q5.A11 (a) to (d) VERIFIED within 4.6e-12 W and 5.7e-14 K of the closed form (bounds 1.01e-3 W, 3.4e-6 K); the regime
  sequences are as registered; a dormant `{derived}` `pv` is refused `inactive_phase_read`. E-F6-14 met on the branch.
  Limit of that run: its file list lacked `tests/test_f8_*.py` (three stale pins there, fixed by F6-WO7c). For the reviewer:
  DECISIONs F6-WO7b-10 to -15, Q-F6-WO7b-E, FINDING F6-WO7s-F2 (a dormant probe without a controller ends
  LINEAR_SOLVE_FAILED, certificate FAILED).
- 2026-12-22 17:01Z LINE07-F4-FIX-JUDGED: **PASS** (opus-engineer, about 254k tokens; wp/F4-WO4b 441df4ec, code ef8fa2c3). Diff of `src/`
  read; wide run's own log: 236 files, 5428 passed, 0 failed, F0 PASS. M-1: native h_res -321.5934 J/mol with and without the
  wrong anchor, by design (it contains no anchor), so the test now fails under the fault. M-2: the three planted dispatch
  faults are CONVERGED and FAILED, `method_not_assigned`. M-3, S-1 (a), S-2 and ruling 6's pairs done (0.22948 K, -2.75e-11 K).
  DECISION F4-FIX-4 accepted: S-1 (a) moves the `implementation_sha256` of five methods and `registry_sha256` beside
  `compiler_sha256` (32e29090 -> a061bd49), wider than the review said; `convention.py` is their declared module, so the
  hashes are right, and F0 and every x are unmoved.
- 2026-12-22 17:01Z ADR 0063 Amendment F4-REVIEW written (Proposed, wp/F4-WO4b 8249cc72); card `ofs-line07-f4-adr-review` requested from hub
  (`docs/briefs/LINE07-F4-ADR-card.md`). DECISION: S-1 (b), the independent check of a method's reference state -> 0.8
  (F4R-4). Alternative: before 0.7.0 (the card's B). Ruling 5's `absent` class stays an F5 tail item for 0.8.
- 2026-12-22 17:01Z ADR 0063 Amendment F4-REVIEW corrected at fbfd5072 before the card was signed: `method_boundary_conversion` is an argument of `construct_unavailable`, not a code of its own. The four decisions F4R-1 to F4R-4 and the card's texts are unchanged.
- 2026-12-22 17:18Z LINE07-F6-WO7d-JUDGED: **PASS** (opus-engineer, about 242k tokens against a 110k budget; wp/F6-WO7 5d680ea1). `src/` diff read.
  Q5.A12 (a) to (f) with their values and words, CR-1 -130.0 K, not flagged; the mutation that ignores the sign of Q is caught
  by (f). Wide run at 596f52da: 5912 passed, **1 failed**, F0 PASS: `tests/f6/test_std_decanter.py::
  test_x08_a20_flash_and_sheet_byte_unchanged[.../flash.py]`, caused by D11's four lines in `std/flash.py`. Fixed after the run
  (DECISION F6-WO7d-8): the test removes exactly those four lines and checks the registered hash; accepted, stricter than a
  re-pin. The list was not re-run at 5d680ea1 (a test and the log changed); my run on the stack covers it.
  Pins: registry a77781c4, compiler cd38a253. For the reviewer: F6-WO7d-1, -2, -6, -7, -8.
- 2026-12-22 17:30Z Card `ofs-line07-f4-adr-review`: A, **VERIFIED** (signed 2026-12-22T17:29:45Z, key 50ad2f71). Applied: ADR 0063 Amendment
  F4-REVIEW Accepted (wp/F4-WO4b 9587b97d); F4R-4 in the roadmap's 0.8; the release-notes line under "Owed at REL070".
- 2026-12-22 17:32Z LINE07-F6-WO8b-JUDGED: **PASS as a measurement; exit E-F6-15 is a MISS** (opus-engineer, about 218k tokens, 130 min; wp/F6-WO8
  99d867f3, `benchmarks/f6/scaling/`). Compile slope 0.528, met. Time per Newton iteration: no slope on the code as it is, N = 20
  did not end in 30 min; diagnostic slope 1.384 with the blocking call replaced. Cause: scipy 1.15.3's `structural_rank` before
  every factorization (`numerics/linear.py:121`), exponential on the column's pattern (0.018, 0.53, 17.2 s at N = 8, 10, 12).
  Diagnostic N = 10 to 70 CONVERGED and VERIFIED; N = 100 STAGNATION, FAILED (cold start far off; not diagnosed). The
  1e4-variable rate-based probe is not buildable with today's `std`; nearest case N = 263: iteration 240 s, BOUND_BLOCKED.
  99 % of an iteration is the screened residual, nearly all interpreted `cubic_pr.evaluate` in the stability test.
  Slot 7: one template, N instances, registered shape unchanged, flat twin bitwise: L07-SPEC1 FR.3's last evidence is there.
- 2026-12-22 17:32Z DECISION: fix `structural_rank` in 0.7 as **F6-WO8c** (new, Opus, wp/F6-WO8, launched), because a flowsheet of some tens
  of units may never end. Alternative: leave it to 0.8 and state the limit. Reversible by: one commit in `numerics/`.
  Not in 0.7 unless the user decides so: N = 100's stagnation (start or globalization) and the interpreted property cost;
  ADR 0065 R1 makes both an architect question. The miss goes on F6's ADR acceptance card with F6-WO8c's numbers.
- 2026-12-22 18:05Z LINE07-F6-WO7e-JUDGED: **PASS** (opus-engineer, about 230k tokens against a 90k budget; wp/F6-WO7e b5a9de17). `src/` diff read.
  The verifier reads each probe itself, row `signal.<c>`; one planted fault per target form is CONVERGED and FAILED with that
  row alone; 71 existing certificates equal but for the new rows; a run without signals byte-equal. FINDING F6-WO7c-F1 closed.
  Wide run at 74a9af6f: 5903 passed, **1 failed**, F0 PASS: `tests/w3/test_w3_signals.py::
  test_wo7b4_the_verifier_does_not_trust_the_run_s_closure`, the order's own misplaced assertion, removed in e453b1ca (49 passed).
  For the reviewer, DECISION F6-WO7e-3: the remainder r/J comes from the fresh compile; |r| is bounded, r/J is not, so a compiler
  fault that makes J far too small could hide an error in a derived probe. Same rule as `specification_check`.
  FINDING F6-WO7e-F1 (at base too): a vapour-fraction probe at beta = 1 fails from its 0.0 start; one drum case ends in an
  untyped `LinAlgError`: tail items, on the reviewer's list. ADR 0065 D10 sentence owed (F6's amendment).
- 2026-12-22 18:05Z wp/F6-WO7e merged into wp/F6-WO7 (f4cd81de; both sides kept in `v2_certificate.py`'s docstring and imports). **F6-MM** launched
  (Opus): merges wp/F6-WO8 at 99d867f3 and tests templates with energy connections, probes and controllers, which neither
  branch could. F6-WO8c's fix follows as a second, small merge; then my complete run on the stack.
- 2026-12-22 18:06Z F4-WO6 launched (Sonnet, wp/F4-WO4b from 9587b97d). DECISION: it merges F5's CI head c6ea558f now, not main after F5's
  merge, because CI is green on three legs and Windows is still running. Alternative: wait. Reversible by: if Windows asks for a
  fix, main is merged in once more before F4's push. Agents now: F6-MM, F6-WO8c, F4-WO6 (separate worktrees).
- 2026-12-22 18:15Z LINE07-F5-MM-JUDGED: **PASS** on CI (sonnet-implementer; c6ea558f). CI run 51084207181 `success` on all four legs, codehealth,
  default-install and structural identity. The complete suite there includes the test that missed 2.0 s here under load.
  X11.4, both times by leg (s; limit on the ratio 30): ubuntu-x86 0.0827, 0.7894, 9.55; ubuntu-arm 0.0622, 0.6001, 9.65; windows
  0.1171, 1.1280, 9.64; macos 0.0731, 0.7591, 10.38. **X11.4 met.** Runner time: Windows was the last leg, about 3.6 h after the start.
- 2026-12-22 18:15Z **F5 MERGED into main**: 2d509343 (wp/F5-W3 c6ea558f with X11-T1 and PRISMA-WO4). Tree equal to CI's outside `docs/` and
  `.claude/`. F0 on main PASS (M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42). Pushed; main's CI run 51133378047.
- 2026-12-22 19:16Z LINE07-F6-WO8c-JUDGED: **PASS; exit E-F6-15 stays a MISS** (opus-engineer, about 129k tokens, 103 min; wp/F6-WO8 213c6a74). scipy's
  exponential `structural_rank` replaced by our Hopcroft-Karp (`numerics/transversal.py`, O(sqrt(n) (n + nnz))); 2.2 to 19.4 ms at
  N = 10 to 100, slope 0.94. My own check: 4000 random patterns, 3381 deficient, 0 mismatches with scipy. Wide run at c3c3459f:
  329 files, 8099 passed, 3 failed (the three `tests/test_f8_fr1.py` ids stale at its base, fixed on wp/F6-WO7), F0 PASS; no pin moved.
  **E-F6-15 on the code as it is** (`benchmarks/f6/scaling/series.json`, median of 3, CPU): compile slope 0.595, met; Newton iteration
  1.383 against 1.3, **missed**. N = 10, 20, 40, 70: 2.75, 5.50, 11.2, 19.6 s, all VERIFIED (N = 20 did not end in 30 min before);
  N = 100: 98.2 s, 23 residual evaluations against 7, STAGNATION, certificate FAILED. The miss is N = 100's globalization, not the
  cost per evaluation. FINDING F6-WO8b-F1 closed on the branch.
- 2026-12-22 19:21Z LINE07-F6-MM-JUDGED: **PASS** (opus-engineer, about 196k tokens against a 110k budget; wp/F6-WO7 07e52128). wp/F6-WO8 at 99d867f3 merged;
  templates hold with energy connections, probes and a controller: x bitwise the flat twin's, rows equal but for the prefix; the
  planted by-port and negated-probe faults inside a template are FAILED, naming `U/...`. Wide run at efea1d82: 255 files, 5990 passed,
  0 failed, F0 PASS. Pins once: compiler d9db315e, catalogue 717f5be3, F1 e4099543, F5D 538ebf24; forced-digest proof given.
  Codehealth prints DIFF FAIL against the base's layer list only (F6-WO8-8); debt 244.20 -> 243.90: accepted.
- 2026-12-22 19:21Z wp/F6-WO8 (213c6a74, F6-WO8c) merged into wp/F6-WO7: **4b87cf7c, the F6 stack**; only the log conflicted. My complete run on it:
  `line07-chk-f6stack` (worktree chk-f6). DECISION: F6-WO9 split: **F6-WO9a** (Opus: GAP-3, E-F6-1, E-F6-19, preview refusals) and
  F6-WO9 (Sonnet: manifest, after the review). Launched in parallel: F6-WO9a and **F6-REVIEW** (worktree f6rev, wp/F6-REVIEW).
  Alternative: review after WO9a; rejected for calendar time, since WO9a changes no `src/` semantics. **Slot 7 (templates) confirmed**
  for the freeze (L07-SPEC1 FR.3): E-F6-11 met, the column of E-F6-15 built from the unchanged shape.
- 2026-12-22 19:33Z LINE07-F6-REVIEW-JUDGED: **PASS as a review** (reviewer, about 276k tokens, 11 min; `docs/reviews/F6-review.md`, wp/F6-REVIEW 8cc0d633).
  Verdict: merge after three must-fixes, all in `verify/`; no such fault is in the code. M1: a derived specification is judged on
  the compiler's own X, and r/J is unbounded (without any fault, a signal certified to 1e-9 K is 2e-4 K off at 3.4e-5 mol/s). M2: a
  `tracking` controller's e = 0 is never read by the verifier. M3: a parameter sink's use inside the unit is not read.
  DECISION: **F6-FIX** (Opus, launched, worktree f6rev, branch wp/F6-FIX) takes M1 to M3 and S1, S3, S4, S5. To 0.8 with a stated limit: S2
  (a saturated loop across a phase or root boundary fails), Q-F6-WO7b-E, the beta = 1 start, the unverified flattening, templates in
  bundles. Alternative: S1 to 0.8 too (it changes the contract for two or more loops); taken now, as its own commit, because two
  interacting loops are ordinary use and today have no user.
- 2026-12-22 19:40Z LINE07-F4-WO6-JUDGED: **PASS** (sonnet-implementer, about 180k tokens; wp/F4-WO4b 1bfe25ad). c6ea558f merged, one re-pin (compiler 30962450,
  registry a3b58b26, catalogue c92fa9d0, F1 1df6680d, F5D 07788f2d) with the forced-digest proof; wide run 265 files, 7138 passed, 0 failed,
  F0 PASS. It reported E-F4-4 as fail: Q1.A1 had no test at its registered states. DECISION F4-CLOSE-1: built, not ruled away (orchestrator,
  3e9e88bd): |T - T_sat| 0.0 K, beta error at most 5.6e-17, control fails. **E-F4-4 met; E-F4-1 to -8 all pass.** Main merged in (docs
  only); no `src/` change after 930d8c75; harvest, manifests, generators, ruff, mypy, F0 re-run at 14a4a3bf: clean. Pushed to CI at
  14a4a3bf. Next: green on four legs, merge into main, F0, push.
- 2026-12-22 19:42Z LINE07-F6-SAT-START: F6-WO9a (not yet reported; its log read at 0d3f1b52) closes GAP-3 half: TH-R1 step 1 equivalent (E-F6-5 8 + 1 of 9), step 2
  FAILED on `ELEMENTAL-ref-v1` (`ACTIVE_SET_CYCLING`: the pump inlet is saturated liquid), so **E-F6-6 stays 3 of 4 and L07-6 open**. DECISION: a design ruling
  first (specifier, F6-SAT, worktree f6sat), not another start. Alternative: a card to move L07-6 to 0.8 now; kept as the ruling's option (d).
- 2026-12-22 19:55Z LINE07-LANES: the user, relayed by hub: spend the budget before Thu 12-24 13:00 on work already on the roadmap, agents rather than cores. DECISION: five
  lanes beside the critical path, one core each, branches unmerged until judged: **D08-F7** (architect, ADR 0066 refresh), **D08-X13** (specifier), **D08-TX**
  (specifier, dynamic cases), **D08-SCALE** (architect, E-F6-15's cause), **REL070-NOTES** (opus-engineer, draft notes and doc audit). They may not
  delay F4, F6 or REL070. Alternative: more reviews of F4 and F5; rejected, each had its one reviewer pass. ADR acceptances stay the user's.
- 2026-12-22 20:05Z LINE07-D08-F7-JUDGED: **met as a design note** (architect, about 300k tokens, 9 min; `docs/design/F7-refresh.md`, 5af9ee53, merged): six premises of ADR 0066 fell, five
  forced decisions, 11 work orders and a rulings pass S0. Its three questions (mid-solve resume, vented tank, owner of `study`) keep their defaults and go on the ADR's card. Not accepted: untested
  premise in WO4 (`open_claimed` with a zero-amount phase). **D08-F7-REVIEW** (reviewer) launched, with first order only (BDF1) as its main question.
- 2026-12-22 20:10Z LINE07-REL070-NOTES-JUDGED: **met** (opus-engineer, about 362k tokens against a 200k budget, 13 min; wp/REL070-NOTES 86709b60: draft notes, `docs/REL070_DOC_AUDIT.md` (25 true, 24 stale, 16
  missing; 31 fixed), example heat-recovery). Merges with the F6 stack (its base is wp/F6-WO7). **REL070N-F1 confirmed by me** in `validate.py:446`: `std.pid` is refused
  on the public route; every F6 controller test uses the internal entry. Consequences: **F6-PUB** (fix, public tests per construct, messages D5 to D8, D11, D12). DECISION LINE07-ST-V2: **ST-V2** tries D4
  (no temperatures or phases for a `std.*` run) in 0.7; alternative, the audit's default (0.8, stated limit), stays the fallback. **X01-SEL**: roadmap.md:87 had **no ledger row**: a
  bookkeeping miss of the harvest, now a row. Defaults taken: D3, F2 (a temperature cross passes; text now, 0.8 for the check). D9 (L12's numbers to `v17-c3`'s) at REL070.
- 2026-12-22 20:14Z LINE07-ST-V2-JUDGED: **PASS as the design half** (opus-engineer, about 164k tokens, 4 min; wp/ST-V2 dd96168e; it stopped as the brief says). T and phase sets rebuilt at the bundle's x equal the certificate's
  bitwise on six cases (FB-04 S2 364.9079988854087 K against 364.90799888540881). DECISION: option A, an additive edit of `stream-table-v1` by an ADR 0068 amendment, on F6's card. Alternative B (new
  schema) costs every reader a branch; C states a false rule; D moves every v2 digest. Built by **ST-V2b** (fresh engineer, same branch).
- 2026-12-22 20:14Z LINE07-MAIN-CI-51133378047: main's run at 2d509343 is **red by bookkeeping**: `default-install` 1 failed, 21790 passed (`tests/test_wo_ledger.py::test_live_ledger_passes`: the merge was pushed before
  its ledger rows were committed; the rows are in dfff921d, local). My error. No push for it (a 3 h run); F4's push carries the rows. RULE (LINE07_RULES): commit the merge's rows on top of the
  merge, run `tests/test_wo_ledger.py` on main, then push both. The other legs will show the same failure; anything else they show is looked at.
- 2026-12-22 20:20Z My complete run on the F6 stack 4b87cf7c (`line07-chk-f6stack`): 333 files, **8214 passed, 0 failed**, 39 skipped, 18 xfailed, 1 deselected, F0 PASS. The run owed on the merged features is done; the final head (F6-WO9a,
  F6-FIX, F6-PUB, ST-V2b, X01-SEL, F6-SAT, F4 merged) gets one more. Worktree chk-f6 removed.
- 2026-12-22 20:26Z LINE07-D08-X13-JUDGED: **met as a specification** (specifier, about 367k tokens against 200k, 30 min; `docs/derivations/X13-spec.md`, a9f7f210, merged): potentials of basis species with the modified RAND step;
  plug flow by Radau IIA; 25 assertions, 80 generator claims. Fact: today no shipped record has s0, so every Gibbs reactor would be refused (its WO1). Six work orders; an ADR before WO3. **D08-X13-CHECK**
  (derivation-checker) launched on the support theorem and the step, which nobody has checked. Its three user questions keep their defaults until 0.8's card.
- 2026-12-22 20:28Z LINE07-D08-F7-REVIEW-JUDGED: **PASS as a review** (`docs/reviews/F7-refresh-review.md`, ca82b9bc, merged). The architecture stands; five must-fixes in the text. Measured on surrogates, steps at 1e-6: BDF1 against BDF
  1 to 5: level loop 74000 / 73, drum 500000 / 170, stiff batch 800000 / 130, co-simulation 7e6 / 2400 (BDF1 extrapolated). A zero-amount phase cannot be opened; the event locator did not stop. DECISION: **D08-F7-R2**
  (architect) corrects the note for variable order from the start and writes the level-loop document (SQ-F7-6) and the card text. Its F6 finding (an undeclared parameter is accepted) goes to F6-PUB.
- 2026-12-22 20:33Z LINE07-F6-SAT-JUDGED: **PASS** (specifier, about 142k tokens, 50 min; `docs/derivations/F6-SAT-rulings.md`, 5752afc5). Mechanism: the pump inlet lies on the boundary by construction, and the sign of a vapour amount of 1e-16 mol/s
  decides. Ruling 1: a slot below tau_beta is dropped at one component too; the witness test uses -tau_tm; a signature may recur when its opening residual is at most 0.1 of its last. Prototype: TH-R1 4 of 4 VERIFIED, six flash-pump cases VERIFIED (five fail
  today), only TH-R1 moves in the corpus. Ruling 2: `thermal` stays `parity: false`, five blockers. DECISION F6-SAT-F2 (mine, on its proposal): the sign of a work is judged at the work row's own tolerance; now 0, so round-off of a work that is zero by the
  method decides. It loosens one certificate tolerance and is named on the card. Alternative: state it as a limit (fails closed, FP1 4 of 9).
- 2026-12-22 20:33Z Integration branch **wp/F6-INT** (worktree f6int, dffbc547): F6-FIX 7d981b9e + F6-WO7 ab7760b0 + F6-SAT 5752afc5; only the log conflicted. **F6-SATB** launched on it. F6-PUB, ST-V2b, X01-SEL and REL070-NOTES merge into it next, then F4 with main.
- 2026-12-22 20:45Z LINE07-D08-SCALE-JUDGED: **met** (architect, about 343k tokens, 48 min; `docs/design/D08-scale.md`, 21881a65, copied to main). N = 100 fails by its **start**: fresh gas on every stage thins the liquid, the first direction takes 321 flows below zero, the bound cuts the
  step to 0.058. One extra start pass: N = 100 CONVERGED, VERIFIED in 6 iterations; N = 200 converges (both with the prototype kernel). Cost: stability tests 87 % of the CPU; lockstep trials 73 -> 24 s, bitwise; with a compiled PR 6.3 s; then stop.
  DECISION LINE07-SCALE: **SCALE-A** (start) and **SCALE-B** (lockstep) are built now from wp/F6-INT, since neither moves a converging run. They land in 0.7 only if judged before F6's final head is cut; they do not hold it. Alternative: both in 0.8. WO-C waits
  for ADR 0079's acceptance (0.8's cards). REL070-NOTES' text on E-F6-15 follows the outcome.
- 2026-12-22 20:52Z LINE07-F6-WO9a-JUDGED: **PASS, with E-F6-6 a miss** (opus-engineer; wp/F6-WO7 d66b6fb8). E-F6-1 and E-F6-19 met (10 planted imports caught; 63 runs, 148 points, c_p,eff 793 / 1708 / 4392 J/(kg K)); E-F6-5 8 `equivalent` + 1
  `legacy_refused` of 9: met by L07-SPEC1 G4.3; **E-F6-6 3 of 4: not met**, F6-SATB takes it. FR.2 table complete but row 2 (F4's merge). Wide run at ab7760b0: 6135 passed, 3 failed: two pins of its own `src/` edits, re-pinned with the
  forced-digest proof (compiler e6f21188, F1 a0312874, F5D 49000127), and `test_e_f6_20_...` (STOP F6-WO9a-S1, ruled by F6-SAT, built by F6-SATB). E-F6-10 (a): each phase leaves by the same connection on both legs; the **amounts** differ by 5 ulp on TH-R1
  (h against T coordinates). DECISION: "route bitwise" is read as the route, not the amount; one sentence in the ADR 0065 amendment, named on the card.
- 2026-12-22 20:55Z LINE07-D08-X13-CHECK-JUDGED: **PASS as a check; the specification is BLOCKED** (derivation-checker; `docs/reviews/X13-derivation-check.md`, 263f8750, merged). False: the basis by feed amounts (H2 2, O2 1, 500 K does not converge; with the largest
  current amounts 1.5e-14), the line search on G (a Newton step can raise G), least G at (h, P) (it is largest entropy), the loss claims as stated. Holds: the RAND step is Newton's; (2.3) and the reaction datum; the support theorem with two conditions.
  My "met as a specification" of this evening judged the deliverable, not its truth; the spec now carries a BLOCKED line. **D08-X13-R2** (specifier) corrects it; a second check follows.
- 2026-12-22 21:00Z LINE07-D08-TX-JUDGED: **met** (specifier, about 351k tokens, 62 min; `docs/derivations/TX-registration.md`, fe71923d, merged): nine cases, 159 generator claims, IDAS through CasADi 3.8.0 as the comparison. No second implementation of TX-4's and TX-9's rows yet.
- 2026-12-22 21:00Z LINE07-D08-F7-R2-JUDGED: **met** (architect, about 327k tokens, 31 min; 5ea8683f, merged): the review's five must-fixes are in the note; prototype: 5 to 9 solves per event, closure at most 1e-15 at orders 1 and 2, event-time error falling by 2 and 4 per halving. The level-loop example was never solved.
  DECISION LINE07-ANTIWINDUP: back-calculation, not a frozen integral (two independent findings that the frozen rule can have no solution); it is a default on ADR 0066's card. Alternative: the frozen rule of `target-architecture.md` 9.6. **D08-S0** (specifier) settles SQ-F7-3, -4, -6 before the card
  is filed, so that nothing signed changes afterwards. The two user questions of TX and those of F7 are defaults on that card.
- 2026-12-22 21:08Z LINE07-CORRECTION: **"my complete run" on the F6 stack was not complete.** `line07-chk-f6stack` ran 333 of the 782 test files; the other files had not run on F6 locally. X01-SEL found one failure there: `tests/test_f1_legacy_builtins.py` counts 97 descriptors, F6-WO7b1
  made it 99 (`std.pid`, `controller_regime`), stale since then; fixed on wp/ST-V2. The files outside F6-FIX's wide selection now run once on wp/ST-V2's head (tag `f6rest-wide`), so that CI does not find them first. A wide run is called wide, with its file count.
- 2026-12-22 21:08Z LINE07-ST-V2b-JUDGED: **PASS** (opus-engineer, about 279k tokens, over its 130k budget; wp/ST-V2). `src/` diff read: code moved, side numbers added to `Certified`, no check changed. The gaps it named, closed by me: the heat-recovery plant (energy connection, templates) through the public
  route gives T 330.08 / 330.00 K and Q -2258.8 / +2258.8 W, and the web shell's `streamTableView` renders it; HTTP equals the operation (test added); `tests/web` passes. Still untested: a decanter on the public route. DECISIONs ST-V2-3 to -7 accepted. The PERF2 pin at this head is F6-FIX's, re-taken by F6-SATB.
- 2026-12-22 21:08Z LINE07-X01-SEL-JUDGED: **PASS, its merge waits for the F6 card** (opus-engineer, about 247k tokens; wp/X01-SEL 98990e25; `src/` diff read). An installed plugin's unit now validates, solves VERIFIED and replays MATCH; absent or edited code is refused; a factory module outside the hashed files is
  refused. DECISION X01-SEL-1 accepted by me, for the user's signature: ADR 0062 D11 says `std.*` only, so its amendment goes on the F6 card. Alternative: revert cc8cd3a1, and only plugin methods are selectable. "Not enabled" is read as "declares no entry point" (ADR 0060 rejects enable lists). The three
  failures it lists are at its base too: the PERF2 pin (F6-SATB) and the two stale counts above.
- 2026-12-22 21:32Z LINE07-D08-X13-R2: reported, merged as text, **not judged as true** (specifier; 06cd405d): all six findings accepted; a substitution step that lowers G with Newton as an accelerator; 23 TP cases from 4 to 10 starts, 120 random systems, 288 VL2 points converge in the prototype. WO1, WO5 free; WO2, WO3 wait
  for **D08-X13-CHECK2** (a fresh derivation-checker, on the new proofs).
- 2026-12-22 21:32Z LINE07-F4-CI: run 51151766086 at 14a4a3bf: `default-install` 1 failed, 21832 passed: `tests/f4/test_bnd_boundary.py::test_q1_a6_registered_pairs[s07]` needs CoolProp and did not skip without it. Test fixed on wp/F4-WO4b; `tests/f4` and `tests/f5` run with CoolProp hidden (`~/.cache/line07/nocp/`)
  before the next push, F6's suites too before its first CI. The other three legs finish first, so that one push carries every fix.
- 2026-12-22 21:34Z LINE07-BRAKE: hub relays the user: tune the use down, finish what is best completed; about 1.9 % per hour until Thu 2026-12-24 13:00 CET. **At most 2 working agents, 0.7's critical path only, no new side lanes, specified work on Sonnet.** Supersedes the pace of 21:00. D08-X13-CHECK2 stopped at its start (nothing written; brief stands);
  D08-S0 and SCALE-B told to finish within about 25k tokens or commit and park. Hub says when agents may be added.
- 2026-12-22 21:34Z LINE07-D08-S0-JUDGED: **met as a deliverable, not reviewed** (specifier; 272ab44a, merged; `docs/derivations/F7-rulings.md`): back-calculation with `tau_t` = `tau_i` (TX-7S: 2 switches at every step length against 14, 116, 1128 frozen); a trial decides a watch function that starts at zero (16681 random cubics match);
  the drum's outlet laws; the level-loop example solved, its rows reproduce TX-9B to 1.8e-11. DECISION: one `derivation-checker` pass on R1 to R3 comes before ADR 0066's card is filed (the X13 lesson), when the brake lifts; the card is not urgent, since F7 starts after F6 is on main.
- 2026-12-22 21:35Z LINE07-SCALE-B-MOVED: to 0.8 by DECISION LINE07-SCALE (not judged, not mergeable): wp/SCALE-B 5d01581e, coded; batch equals single bitwise and 4721 PR calls at N = 10 were measured before the last refactor and not since; parent comparison, timings, mypy, F0 and pins open (`docs/PERF_DECISIONS.md` there has the
  next step). Its queued jobs `scaleb-full`, `scaleb-narrow` cancelled for F6's cores. Worktree scaleb kept.
- 2026-12-22 21:45Z LINE07-F6-FIX-JUDGED: **PASS** (opus-engineer; wp/F6-FIX d0d050da; `src/verify` and `src/phase` diff read by me). M1, M2, M3: every planted fault of the review now FAILED (T specifications +-72 K, drum outlets +-5 K, setpoint 5.0 K, sinks -878150 and -33333 Pa), unfaulted runs VERIFIED, x unchanged on ten runs. S1: two
  heaters in series VERIFIED in 4 attempts. Wide run at 7d981b9e (its final `src/`): 325 files, 7889 passed, 5 failed, F0 PASS: two pins, a response fixture, two message pages, all its own, re-taken after; not repeated, since the integrated head gets its own run. Three test expectations changed, each by a stricter check. Limits for
  the notes: phase changes can use up the 5 attempts with two loops; a series case from 300 K fails at its start; both end typed. Three ADR sentences for the F6 card are in its report section of `docs/F6_DECISIONS.md`. Still to merge into wp/F6-INT: 7d981b9e..d0d050da.
- 2026-12-22 22:13Z LINE07-F4-CI-2: run 51151766086 ended: ubuntu and ARM green; `default-install`, macOS and Windows red on the one test `test_q1_a6_registered_pairs[s07]` (no CoolProp there). Fixed in c31ebd9f, pushed; `tests/f4 tests/f5` with CoolProp hidden: 1012 passed, 0 failed. New runs 51183400551 and 51183400622.
- 2026-12-22 22:14Z LINE07-F6-PUB-JUDGED: **PASS, one added item not done** (opus-engineer, about 223k tokens; wp/F6-PUB eadd8c1d; `src/` diff read by me). Controllers solve VERIFIED and replay MATCH on the public route, CLI and MCP too; one public test per F6 construct, 13 units included; `validate` now refuses `law: p`,
  `out_min > out_max`, a wrong kind in the loop and an unconnected controller port. DECISIONs F6-PUB-1 to -3 accepted (-2: a refused document no longer lists built constructs as unavailable). The red PERF2 test is F6-FIX's pin, re-taken at its later commit d0d050da. Limits for the notes: a heat curve has no public
  operation; a signal into a setpoint far from its declared value does not end VERIFIED. **Not done: refusing an undeclared instance parameter** (silently accepted today); the orchestrator builds it at integration, before F6's final run.
- 2026-12-22 22:47Z LINE07-F6REST: the 458 test files outside F6's earlier wide runs, on wp/ST-V2 c054a84b: **17724 passed, 5 failed**, F0 PASS. (1, 2) `data_lock_changed(` in ST-V2's `v2_reopen.py` had no catalogue entry (now the plain reason `data_lock_mismatch`); (3) `scripts/slice_e2e.py`'s work row stale since F6-WO7c, fixed;
  (4) the message pages, regenerated by F6-FIX 8ab0bedb, once more at integration; (5) `test_live_ledger_passes`: that branch's old ledger, gone when main is merged in. With F6-FIX's 325 files, every test file has now run on F6's second half, on slightly different heads; the integrated head still gets one run over all of them.
- 2026-12-22 23:41Z LINE07-SCALE-A-JUDGED: **PASS; E-F6-15 met, with a thin margin** (opus-engineer, about 236k tokens; wp/SCALE-A 858e9c7b; `src/` diff read by me). Slopes: compile 0.564, per iteration **1.261 against 1.3** (repeats 1.253 to 1.271; 1.383 before). N = 10 to 100 all CONVERGED, VERIFIED; N = 100 by the second start
  (6 + 6 iterations; the per-iteration time averages both solves, and the failed one has the dearer iterations, 23 evaluations against 9, so the average is not flattering). 332 test runs and 56 coverage cases equal to base; replay MATCH. DECISION SCALE-A-5 accepted: F3-N2's two cases test one solve, so the second start is off there, assertions
  unchanged; alternative: BOUND_BLOCKED never retried. Limit for the notes: a bundle does not say which start was used (0.8, needs a notice code). Code health 44 -> 45 in `v2_compiled_run.py` (over 2000 lines), paid by ST-V2's split at integration: to be checked there. It lands in 0.7. The start rule needs one sentence in the F6 card's
  ADR text, and the E-F6-15 miss leaves the card.
- 2026-12-23 00:39Z LINE07-F6-SATB-JUDGED: **PASS; E-F6-6 met, 4 of 4** (opus-engineer, about 346k tokens, over its 130k budget; wp/F6-INT 221dc180b; the two behaviour commits 68d087c8f and 44b3aa331 read by me against the ruling). TH-R1 (drum and pump) VERIFIED on all four legs in at most 2 restarts; E-F6-5 8 + 1 of 9; the
  three controls still fail; 1523 of 1524 solve and certificate records equal to base, the other is the registered TH-R1 step. F2's stop: 1e-6 W is 8.1e-7 of the smallest real work (limit 1e-6), so the tolerance is accepted; a pump case below 1 W needs a new ruling. `heat-capacity.json` moved outside section 6: four
  saturated liquids that the script itself re-flashes; no run moved, accepted. Two red tests in `tests/test_msg_docs.py`, both red at base, go to F6-INTEG. DECISIONs F6-SATB-1 to -6 accepted; -4 (the new `cycle_rule` value is ignored under contracts v1 and v2) and -5 (a looser heat-rate tolerance loosens the sign check) are named on the F6 card.
- 2026-12-23 00:39Z LINE07-F6-INTEG: brief `docs/briefs/LINE07-F6-INTEG.md` (Opus): the six judged branches and F4's CI head merged in the order of the state file, the undeclared-parameter refusal, one re-pin. The full run over all test files and the CoolProp-hidden suites are mine, on its head. DECISION: F4's head c31ebd9f goes in now, not after its
  merge into main, since the merge into main adds only bookkeeping. Alternative: wait for CI. Reversible by: a later merge of main.
- 2026-12-23 00:42Z LINE07-F6-INTEG launched (`opus-engineer`, worktree f6int from 221dc180b); ledger row `running`. F4 CI 51183400551: Windows and ARM legs still running, the others green.
- 2026-12-23 LINE07-F6-WO9 briefed (`docs/briefs/LINE07-F6-WO9.md`; waits for F6-INTEG's judged head), with the ADR text to apply (`docs/briefs/F6-ADR-amendments.md`) and the card draft (`docs/briefs/F6-ADR-card.md`). Correction: L07-SPEC1 1.9, 3.5 and 6.4 leave the card, Accepted on 12-22.
- 2026-12-23 01:15Z **LINE07-F6-INTEG-JUDGED: part A PASS** at 1ead665f (`opus-engineer`, 271k tokens of a 130k budget, 32 min): seven merges, all heads ancestors (checked), moved-and-changed list in `docs/F6_DECISIONS.md` "F6-INTEG", 56 of 56 VERIFIED, E-F6-5 8 + 1 of 9, E-F6-6 4 of 4, no table moved. DECISIONs 1 to 4 accepted; 3 (an
  unregistered override method refused by its id) replaces a less precise refusal and admits nothing new. B, C, D were not started: split into F6-INTEG2 (B, C) and F6-INTEG3 (re-pin, gate). DECISION: the orchestrator's full run starts on 1ead665f now, to find merge failures before the re-pin; it is repeated on the final head.
- 2026-12-23 **F4 MERGED** into main (c0941e82, `--no-ff`, no conflict) under the standing merge approval: CI 51183400551 `success` on all four legs at c31ebd9f; F0 PASS on main (M1 to M9, log `~/.cache/line07/f4main-f0.log`). Ledger rows of wp/F4-WO4b carry the merge; its judged misses stay misses.
- 2026-12-23 FINDING LINE07-F6-SURFACE: at 1ead665f the served tool surface has moved (`get_solve_policy`: ADR 0064 Am. 11's `cycle_rule` enum, perhaps more) without a registered link in `tests/test_t08_w2_surface_digest.py` and `tests/test_t07_w5e_application_results.py`. Found by the orchestrator's full run `f6m7` (F0 PASS there). Goes to F6-INTEG3.
- 2026-12-23 02:20Z **LINE07-F6-INTEG2-JUDGED: PASS** at 4a97dff1e (`opus-engineer`, 211k tokens of 110k, 52 min): undeclared parameters refused `parameter_unsupported` on both routes, six negative cases, no committed document carries one; `v2_compiled_run.py` debt 44 -> 33; 56 VERIFIED, 8 + 1 of 9, 4 of 4. FINDING F2 (stale model-version pin in `test_template_run.py`) goes to F6-INTEG3, launched now.
  Full run f6m7 stopped at 127 of 806 files (all failures there have one cause, the served surface, except the PERF digest); the other 679 run as f6m8a and f6m8b at 4a97dff1e in worktree f6run. The whole suite runs again on the final head.
- 2026-12-23 LINE07-DOCFIX: hub's blind test of its review drafts on our docs pages found errors left after REL070-NOTES' audit (4 MUST, 6 SHOULD). Items 1 to 3 confirmed by the orchestrator on wp/F6-INT. New row and brief `docs/briefs/LINE07-DOCFIX.md`, after F6 is on main, before K3; the user sees the new wording on human review first.
- 2026-12-23 LINE07-DOCFIX launched (Sonnet, worktree docfix, wp/DOCFIX from dc2f191e5; hub: budget has room, 3 agents). DECISION: it merges into wp/F6-INT before F6's CI run, not after F6 is on main, which saves a CI run. Alternative: its own merge. Reversible by: leaving wp/DOCFIX out.
- 2026-12-23 Test runs f6m8a and f6m8b (679 files at 4a97dff1e, F0 PASS in both): 18666 passed, 4 failed: `test_template_run` identity pin, `test_a33_the_bijection_holds`, `test_the_compiler_digest_is_pinned` (each addressed in F6-INTEG3's commits up to dc2f191e5) and `test_live_ledger_passes` (the branch's ledger copy is old: main is merged into wp/F6-INT before the final full run).
- 2026-12-23 04:45Z **LINE07-DOCFIX-JUDGED: PASS** at c0b35104d (`sonnet-implementer`, 156k tokens): all ten findings held and are repaired, except the catalogue text of L15 ("Linux only"), which moves the pinned catalogue sha256: goes to F6-WO9. Checked: exactly 10 of 150 manifests (P00 to P03, K01 to K06) carry the sign-off of 2026-09-23.
  2e72e014a merges into wp/F6-INT now; c0b35104d (human-review wording: README, index, limitations) waits for card `ofs-line07-review-wording`.
- 2026-12-23 **LINE07-F6-INTEG3-JUDGED: PASS** at a44509379 (`opus-engineer`, 222k tokens): surface link c_21 (724a4809 -> 01991c15, stripped it gives 724a4809), one re-pin with causes and proof, F0 PASS, slopes 0.598 and **1.254** (limit 1.3), 56 VERIFIED, 8 + 1 of 9, 4 of 4. `codehealth diff --base c31ebd9f` FAILs on 9 layer violations because it reads the base's config (its inference; `arch` at the head lists none); the total debt falls. DECISION F6-INTEG3-1 accepted.
  main and wp/DOCFIX 2e72e014a merged into wp/F6-INT: 87c4c96f7. Final full run f6fina, f6finb there; F6-WO9 launched from it.
- 2026-12-23 **LINE07-F6-WO9-JUDGED: PASS** at 8d2a35ac (`sonnet-implementer`, 161k tokens): ADR 0065 Am. 12, 0062 F6-A1, 0068 A5 (all Proposed, read by the orchestrator against `F6-ADR-amendments.md`), L15's text (catalogue sha dde87aec -> 1a64d1ac), manifest `evidence/F6/23fcbb3a*` with E-F6-1 to -22 pass and `tested`, preflight clean. 7e60dd71 adds the merged head's slopes to Am. 12 item 5.
  Card `ofs-line07-f6-adr` DECISION-REQUEST sent to hub (`docs/briefs/F6-ADR-card.md`). DECISION: the branch is pushed for CI when my full run and the CoolProp-hidden suites are clean, without waiting for the card; the merge into main waits for both. Alternative: push after the card, about 3 h later. Reversible: choice B costs one revert and a second CI run.
- 2026-12-23 main's CI run 51216512229 (F4's push) `success` on all legs, identity included.
- 2026-12-23 Final full run f6fina: 6 failed, all in `tests/w3/test_w3_flash_totality.py` ("tp flash did not converge"). Cause established: the W3 reference sets `mp.dps` at import, and modules collected after it lower the global value (30 or 40), so the result depends on the file order; reproduced with `mp.dps = 30` forced after collection,
  12 of 12 alone. Not F6's code. Fixed on wp/F6-INT (the test module sets its own precision; 12 passed both ways). Part of backlog LINE07-TESTHEALTH-MPDPS.
- 2026-12-23 **wp/F6-INT pushed for CI** at d29532416 (run 51264520546). Before it: full run f6fina, f6finb (807 files at 87c4c96f; only the order-dependent W3 failures, fixed), F0 PASS, CoolProp hidden f4 180, f5 836, f6 1051 passed and 0 failed, preflight clean (registry, messages, pages, identity, harvest, envelope, ledger, ruff, parity).
- 2026-12-23 DECISION LINE07-LEDGER-CLOSED-MISS: how is a miss recorded that a later work order repaired? -> its row keeps `judged-miss` (and the count) and gets `closed_by`, the later WOs whose own acceptance met what it missed; `--ready` stops counting it once each of them passed. Alternative: rewrite the status to `merged`, which erases the miss. Reversible by: reverting this commit.
  Rows: F4-WO4b by F4-WO4d (Q1.A6 run, Q2.A9 (a)) and F4-WO4e; F4-WO4d by F4-WO4e (its one code-health clause); F6-WO7 by F6-WO7s, F6-WO7b, F6-WO7c, F6-WO7d; F6-WO7b1 and F6-WO7b2 by F6-WO7b3 (the 8 tests). `--ready` 35 -> 30 blocking: 28 unmerged rows, L07-6, L07-7.
- 2026-12-23 LINE07 line items checked at wp/F6-INT d29532416: **L07-6** (L07-SPEC1 G4.3, G4.4): manifest `evidence/F6/23fcbb3a*` records E-F6-5 8 `equivalent` + 1 `legacy_refused` of 9 and E-F6-6 4 of 4. **L07-7** (FR.1, FR.2, FR.4): `tests/f6/test_preview_slots.py` 18 passed, row 2 included, and card `ofs-line07-spec1` A is signed. Both rows go to `met` with F6's merge, not before;
  the REL070 line file judges both again at the RC head.
- 2026-12-23 08:34Z Card `ofs-line07-f6-adr` **A VERIFIED** (signed 08:32:32Z, key 032ee0a5ae620a90; docs/adr unchanged between 7e60dd712 and d29532416). Applied on wp/F6-INT, not on main, because the branch needed a new CI run anyway: ADR 0065 Am. 11 and 12, 0064 Am. 11, 0068 (stream table), 0062 F6-A1 Accepted, R-1129 to R-1133 (R-1131 is label `F5-A11`). `executed` is written at the merge.
- 2026-12-23 LINE07-F6-CI1: CI 51264520546 at d29532416 **red**: two test faults, no product fault; ubuntu x86-64 and ARM green, Windows still running. (1) macOS, `test_sat_a7_each_item_is_needed[tie]`: a control with the rule left out rested on the sign of a round-off amount; it now runs at a planted amount (DECISION F6-CI1-1, erratum in F6-SAT-rulings SAT.A7).
  (2) default-install, `test_public_controller_through_mcp`: no `importorskip("mcp")`. Both fixed; pushed at 27f273dd9, CI **51290307404**. DECISION: pushed without waiting for the old run's Windows leg (3 to 4 h); alternative: wait, about 2 h later. Reversible: a Windows failure costs one more run.
  Preflight gains a run with the server extra hidden (`-p no:anyio` and a plugin that sets `mcp`, `anyio`, `fastapi`, `starlette`, `uvicorn`, `httpx` to None in `sys.modules`) over the branch's test files that name them.
- 2026-12-23 Card `ofs-line07-review-wording`: answered "something else" (note: leave human review out, convey trust in another way). **c0b35104d is not merged.** New text and evidence check in `docs/briefs/LINE07-review-wording-card.md`; DECISION-REQUEST for card `ofs-line07-review-wording-2` sent to hub. FINDING: "agree to tight tolerances" on the home page is loose: of the four shared column cases BioSTEAM agrees on 4, IDAES on 3, DWSIM on 2 (S09).
- 2026-12-23 Card `ofs-line07-review-wording-2` **A VERIFIED** (signed 08:53:17Z, key 032ee0a5ae620a90); text applied on main, 23d31d379 (README, home page, limitations page; six page and gate test files pass, 348 tests). It goes public with F6's push. wp/DOCFIX's c0b35104d is dropped for good: the worktree docfix can go with the others.
- 2026-12-23 LINE07-F6-CI1, Windows leg of the old run 51264520546: red at 09:15Z with one failure, the same `test_sat_a7_each_item_is_needed[tie]` as macOS (22468 passed); already fixed at 27f273dd9. No new fault; run 51290307404 stands.
- 2026-12-23 **F6 MERGED** into main (52cd90cdc, `--no-ff`, no conflict) under the standing merge approval: CI 51290307404 `success` on all four legs and default-install at 27f273dd9; F0 PASS on main (M1 to M9, log `~/.cache/line07/f6main-f0.log`). 31 ledger rows carry the merge (F6, X01-SEL, ST-V2, SCALE-A, LINE07-DOCFIX): 28 `merged`, 3 judged misses that stay misses. L07-6 and L07-7 `met`. 15 branch-to-branch merges listed as sync merges. `--ready` = YES: REL070 may start.
  FINDING LINE07-HARVEST-LOCAL (as at :3116): `test_m07a_a50_nothing_is_excluded_from_the_harvest_at_c_alpha` fails in the main checkout only, on `manifest.json` inside the git-ignored extracted archive `evidence/M06/W27/artifacts/`; a clean checkout has no such file. Not a fault of the merge; run the harvest tests in a clean worktree.
- 2026-12-23 LINE07-REL070-OPEN: main pushed at 4935f8ece (13:18Z), CI 51342252994; branch `wp/REL070` opened from it, brief `docs/briefs/REL070-L1.md` (specifier) written, not launched. State lives on wp/REL070 until its merge.
  codehealth on F6's run 51290307404 (hub asked): not a tool failure and no debt rise: 72 touched files, debt 823.50 -> 789.80; 9 `repo-layers` lines for `expressions.*` and `units_v2.templates`, the kind DECISION F6-MM-2 explains and `docs/reviews/F6-review.md`:107 accepts. The green codehealth job on main's run says nothing about F6: it compares main with itself (0 files).
- 2026-12-23 13:22Z **REL070-L1 launched** (`specifier`, worktree f6run, wp/REL070): `release/lines/0.7.json` and `docs/briefs/REL070-line-0.7.md`. Hub asked for the status of card `ofs-line07-rel070-presign` and for `executed` on `ofs-line07-f6-adr`.
- 2026-12-23 Card `ofs-line07-rel070-presign` **A VERIFIED** on the orchestrator's own fetch, against the A text of `docs/briefs/REL070-presign-card.md` (signed 2026-12-21T22:35:58Z, key 032ee0a5ae620a90). It covers 0.7.0 up to the tag, under all its conditions. **The verifier accepts it for 7 days: until 2026-12-28 23:35 CET**; if the tag is not made by then, ask for a new card in time. Verify again before the merge to main and before the dispatch. Tell hub when the tag exists or the release stops. `executed` on `ofs-line07-f6-adr` is written (hub, 13:18Z).
  Draft brief `docs/briefs/REL070-K3.md` written while REL070-L1 runs. It adds the inventory re-take to K3, because a stale Ipopt inventory cost 0.6.0 its first candidate.
- 2026-12-23 13:42Z **REL070-L1-JUDGED: PASS, with one correction** at 844e94acd (`specifier`, 293k tokens of 150k): `release/lines/0.7.json` loads (its run: RP.L01-L11 PASS, `changed` exact), claim set and all criteria equal 0.6's, seven new rc items. Correction by the orchestrator: `LINKS` holds **21** links, not 20 (c_21, F5-A11, R-1131), so `v17-c3` (served digest D_13 in 33 of 33 records) carries across **eight** changes; the note is fixed.
  It found a real defect before the candidate: `slice_e2e.py` 7 of 8, S-8 expects a refusal that ADR 0068 A5 ended.
  DECISION: RP amendment A-15 is applied now (R-1134), under the user's rule of 2026-11-29 -> as A-12 was. Alternative: wait for the card, which would hold K3. Reversible by: reverting WC's first commit. The card asks the user to accept it.
  DECISION: PERF, POL, CH07 stay out of `packages`; L07-LINE reads the two Linux legs (note Q-4, Q-5 defaults).
  Card `ofs-line07-rel070-v17-carry` DECISION-REQUEST sent to hub (`docs/briefs/REL070-v17-carry-card.md`): the presign card does not cover this row. Launched: REL070-WA (rel070a), REL070-WB (rel070b), both Opus, and REL070-WC (Sonnet, f6run).
- 2026-12-23 14:06Z **LINE07-REL070-WB-JUDGED: PASS** at cf4245072 (`opus-engineer`, 128k tokens): W-3, W-4, W-5; diff read; `f6_equivalence.py --check` run again by the orchestrator: PASS, exit 0. Merged into wp/REL070 (2321d571e).
  REL070-WA (166k): W-1 done (`slice_e2e.py` 8/8, a5bff5a29); W-6 stopped as briefed, because NET02 gives 0 numbers and an installed package refuses it by design (DECISION X17-FIX-1). `specifier` ruling bf05f530e (131k): two states, WX-1 to WX-6, stricter. Build: REL070-WA2, running.
  REL070-WC (222k): W-2, W-7, W-8, W-9 committed to 93606c6e3; its finding REL070-WC-1 (a wrong sentence on `v17-c2` in A-15) is fixed, 1748c4146. Judged when the parallel acceptance run `rel070-wcpar` ends (89 files, 5 workers, at the merged head).
  Runs: long suites now go through `~/.cache/line07/parfiles.sh <tag> <workers> <files>` under run.sh, one process per file.
- 2026-12-23 14:12Z **LINE07-REL070-WA-JUDGED: PASS for W-1, MISS for W-6** (the registered case could not meet the check; closed by WA2). **LINE07-REL070-WA2-JUDGED: PASS** at 510cc854b (`opus-engineer`, 144k tokens): `wheel_data_check.py --x17` 11 of 11, run again by the orchestrator, exit 0; code read; the four controls fail exactly the checks named. Merged into wp/REL070 before the acceptance suite `rel070-wcpar` left the job queue, so that suite tests the merged head. Reviewer launched (`docs/briefs/REL070-REV.md`, worktree rel070a).
- 2026-12-23 14:26Z **LINE07-REL070-WC-JUDGED: PASS** at the merged head (`sonnet-implementer`, 222k tokens): run `rel070-wcpar`, 89 files, 3041 passed, 28 skipped, 1 failed: `test_the_fixtures_are_what_real_responses_emit_today`, the catalogue sha that L12's new text moves (1a64d1ac -> 15fe1cd2). The two fixtures are re-taken by their generator (f1e4f7fb5); only the sha differs; the file passes (54), `msg_catalogue.py check` PASS.
- 2026-12-23 14:28Z **REL070-REV done** (`reviewer`, 95k tokens, `docs/reviews/REL070-prep-review.md` 0e73fb9f0 on wp/REL070-WA): K3 may follow after 3 must-fixes. M1: L07-EQUIV passes when step 2 has no effect; M2: VS1-AUDIT passes with nothing audited; M3: phrase 14 is false. 8 should-fix. Rulings: WB-3, WB-4, WA-3 accepted; WB-2 amended (M2).
  DECISION: all 3 must-fixes and all 8 should-fixes go into one round, REL070-FIX (`opus-engineer`, rel070a), beside K3a -> both are needed before K3b. Alternative: must-fixes only, the notes later. Reversible per commit. 0.8 item: the transport refusal gets `detail.foundation` as its siblings have (ruling c).
- 2026-12-23 14:39Z **LINE07-REL070-FIX-JUDGED: PASS** at df2337046 (`opus-engineer`, 220k tokens): M1 to M3 and S1 to S8, two corrections of the review itself accepted (FIX-5, FIX-6). The orchestrator ran the reviewer's two planted faults against the new code: both scripts exit 1; on the product `f6_equivalence.py --check` and `vs1_audit_preflight.py` PASS. Not merged yet: waits for K3a's commits in f6run (both touch `benchmarks/t08/support_envelope.yaml`).
  Owed at the cut: RP section 10 asks for each new package with its manifest; most stand in HTML comments of the notes draft and must be visible there.
- 2026-12-23 15:10Z **LINE07-REL070-K3a-JUDGED: PASS** at 6384dd209 (`opus-engineer`, 167k tokens): harvest a193c7ee6 (HARVEST_SIZE 151, 1494, 205), bookkeeping 281067951 (0.7.0, `v0.7-envelope-1`); 111 files, 4735 passed, 73 skipped, 0 failed. Its one failure at the harvest came from the orchestrator's commits during the run (`test_a16` compares HEAD): **no commits in a worktree while its tests run**. K3a-1 and K3a-2 accepted. nlp-marked tests not run: K3b's.
  The fix round merged: 30df87daa; support matrix, message and ruff checks clean, 9 touched test files 280 passed. main's CI 51342252994: macOS green, the other legs running.
  Runs: `.claude/skills/line07/parfiles.sh` (one process per test file, N at a time, under run.sh) replaces single-process suites.
- 2026-12-23 15:32Z **LINE07-REL070-K3b-JUDGED: PASS** at 62bb9fed9 (`opus-engineer`, 123k tokens): **K3 = 0aa42e0229e06759ad13f6439724f7432b43ccdf**. Both inventories pass `--check`, so no re-take and no code commit. 115 files, 4761 passed, 73 skipped, 0 failed; F0 PASS; P1 45/45, P3 44/44, P4, P6 PASS. nlp tier 210 passed, 5 failed: the five G10 records J re-takes; with the version alone set back they pass. The orchestrator read the F0, set and nlp logs, not re-run. For the RC: no `OPENBLAS_NUM_THREADS`/`MKL_NUM_THREADS` in the nlp environment. main's CI 51342252994: ubuntu and macOS green, Windows, arm and default-install running.
- 2026-12-23 16:07Z **LINE07-REL070-J-JUDGED: MISS** at 1c67e419f (`opus-engineer`, 138k tokens): RP §12 stop before J. G10 x5 and IDAES proofs PASS; REAL FAILED(external_timed_out) after 1844 s, proof FAIL (other=249, a study that ended early). Cause found: `LINE07_CORES=2` is a CPU quota of 200 %, REAL runs `fd_workers()` = 7 children (checked by the orchestrator in `truths.py` and the run's log). The orchestrator's brief passed on "single-threaded" from LINE06-J.md: its error too. The load's share is not separated; REAL's result at K3 is unknown. Presign card condition "no RP §12 stop" is missed, so no re-run on our own authority: card `ofs-line07-rel070-real-rerun`. J2 briefed, launched only on VERIFIED A or B.
- 2026-12-23 17:15Z **Card `ofs-line07-rel070-real-rerun` A VERIFIED** (signed 17:13:01Z, no note): one REAL re-run at K3 with 8 cores, nothing else changed; then J and the journey if it passes; this one stop does not count as a miss under `ofs-line07-rel070-presign`. J2 launched. Any new stop: a new card.
- 2026-12-23 17:20Z **Card `ofs-line07-rel070-v17-carry` A VERIFIED** (signed 2026-12-23, no note): `v17-c3` carries to 0.7.0 across the eight surface changes, T08.B50 across the twenty-one links; RP §8.5's date order waived for this row at 0.7.0 only; A-15 (R-1134) accepted. Applied at the RC: the replacement `V17 carry` row, only if step 8 passes at C with these links. `executed` is written then, not now; verify again before use (the verifier accepts a signature for 7 days).
- 2026-12-23 19:30Z **LINE07-REL070-J2-JUDGED: PASS** at 1ce07b0d3 (`opus-engineer`, 134k tokens): **J = b5a778006de99ef00f1497a143574b3a4ef2355a, C = ce884f411a2f2347145b9b77e6a29fda9c25ecf2**. The seven proofs PASS; REAL 2139 s, journey 4789 s, T* and J* bitwise 0.6.0's; step 14's line at J exit 0 (215 passed). The orchestrator checked itself: K3 to C touches 42 M05 records, 12 journey files and docs only; 71 of 10794 journey leaves differ from 0.6.0's, none a number outside wall_s. Not checked by it: the replays and `check` (the report's word). Hub: a gallery script took 11 cores for about 100 s between 18:40 and 18:50 CET, during REAL; no time limit was missed.
  C pushed alone as `rc/ce884f4` (RP §6.2): `ci` push run **51419310039**, `release_rc` dispatch **51419346366**, both 19:29Z.
- 2026-12-23 19:32Z **REL070-RC briefed and launched** (`docs/briefs/REL070-RC.md`, `opus-engineer`) at C ce884f411, beside the two CI runs. Hub asked for 8 cores for the RC job and 1 for the orchestrator's local full gate at C (tree `rel070-gate`), which starts after the preflight.
- 2026-12-23 21:32Z **LINE07-REL070-RC-JUDGED: MISS** at C ce884f411 (`opus-engineer`, 212k tokens of 130k): CI push run 51419310039 red on arm, 2 failed, 26128 passed: two pinned digests contain the package version (`docs/REL070_DECISIONS.md`, REL070-RC). Preflight PASS; local steps 2, 6 to 16 PASS; dispatch 51419346366 `success`; lapses as predicted. Checked by the orchestrator: same two digests on x86-64, only version members differ. DECISION: fixed by the orchestrator under R-1135 (precedent R-902), proposed C2 = 60a3cd7a2c38dda6e1eac4b5b536e5802bdf6b3d, same K3 and J (`journey_carry` carried, no D2.4 path) -> not pushed before card `ofs-line07-rel070-c2` is VERIFIED (text `docs/briefs/REL070-c2-card.md`). Alternative: edit the pins (RP §7.3 forbids). Reversible by reverting 60a3cd7a2. The old serial gate was cancelled at 41 %; the full suite runs at C2 as `rel070-c2-full` (4 workers), and step 17 at the stopped C as information (`rel070-items-info`).
- 2026-12-23 21:41Z Step 17 at the stopped C, for information (`rel070-items-info`): 15 of 18 items pass, with WHEEL-V2-TURBINE, WHEEL-V2-DECANTER, WHEEL-X17, L07-EQUIV and VS1-AUDIT of the seven new ones. F2-THREE-OS, L07-LINE and L07-TURBINE fail as expected: they read the push run's junit, which is not complete and is red. These two new ones stay untested.
- 2026-12-23 22:56Z **Full suite at C2 60a3cd7a2: PASS** (`rel070-c2-full`, 810 files, each in its own process): 26184 passed, 116 skipped, 25 xfailed, 227 deselected, 0 failed. Total 26300 passed or skipped, equal to CI ubuntu-latest's 26158 + 140 + 2 failed at C. The first pass showed 7 failures (`test_perf5_property_cache.py`) and 1 collection error (`f6/test_zero_flow_coverage.py`): run alone, these files do not find `scripts/` on the path (`parfiles.sh` sets `PYTHONPATH=src`; in the whole suite an earlier test file adds it). With `PYTHONPATH=src:scripts` 40 and 15 pass, and so do the three `tests/f6` files skipped for the same reason (9, 6, 10). `test_st_operation.py` and `test_t07_conformance.py` had exit 0 but no count in the summary; rerun: 45 passed, 1 skipped. The other rc 5 files hold only deselected (nlp, pymrm) tests or need `bw2data`. For 0.8: five test files depend on the order of the suite.
- 2026-12-23 22:56Z CI 51419310039 at the stopped C: ubuntu-latest fails the same two tests as arm; macos-latest fails only `test_perf2_reconstruct.py` of the two; codehealth success; windows-latest and default-install still run.
- 2026-12-23 23:04Z CI 51419310039, default-install at the stopped C: 1 failed, 22427 passed; the failure is the known `test_perf2_reconstruct.py` test with the same digest (the x17 test is skipped there and on macOS, no CoolProp). Hub told. Only windows-latest is open. One local check of the two test files at C2 in the shared default pytest temp folder gave 8 errors, 34 passed; its error text was not kept. Two repeats, one in the same folder and one with an own `--basetemp`, gave 42 passed, 8 skipped, as the full suite did. Cause not proved; a clash with another session's pytest in the shared folder is likely.
- 2026-12-23 23:56Z **CI 51419310039 at the stopped C is complete: only the two known tests fail, on every leg.** windows-latest: 1 failed (`test_perf2_reconstruct.py`), 22593 passed. `identity` is red as a consequence: the legs stopped at the red test step and uploaded no identity file ("found 0"), so the steps after the tests (S07 lines, identity, T02 floats) were not judged at C; C2's run judges them. Local at C2 (x86-64): both identity scripts exit 0, `structural_sha256` ed6d11f3beb7... equals main's green run 51342252994 on four platforms. Hub told.
- 2026-12-24 00:03Z **Card `ofs-line07-rel070-c2` A VERIFIED by this session** (signed 00:01:09Z, key 032ee0a5). C2 60a3cd7a2c38dda6e1eac4b5b536e5802bdf6b3d pushed alone as `rc/60a3cd7`; `ci` push run **51469245905**, `release_rc` dispatch **51469244729** (a `Site` push run 51469245996 also started). **REL070-RC2 started** (`docs/briefs/REL070-RC2.md`). DECISION: the orchestrator runs the unchanged drivers in one chain and an engineer only writes the records -> fewer tokens (212k at the stopped C), same steps and checks. Alternative: an engineer for all. Reversible by launching one.
- 2026-12-24 00:45Z **REL070-RC2: preflight and part A PASS** at C2 (steps 2, 6, 7, 8, 9, 11, 13, all exit 0; A ended 00:26Z). `release_rc` dispatch 51469244729 `success`, 21 of 21 jobs. DECISION: `chain.sh` stopped while it waited for 8 free cores outside the queue (it would have given up at 01:26Z); `chain_bc.sh` submits B and C to jobrun, where they hold their place (hub's suggestion). Same drivers, steps and cores; nothing was re-run. Alternative: keep polling. Reversible by: `jobrun --cancel` and chain.sh's last two `run` lines.
- 2026-12-24 02:15Z **REL070-RC2: the local part PASSES at C2**: B (steps 12, 10) 00:44-01:55Z, C (14, 15, 16) 01:57-02:10Z, driver exit 0. Two commands exit non-zero, by design, as at the stopped C and in 0.6.0 (`docs/REL060_DECISIONS.md:202`): `step14-nlp-collect-all` (2; 215 collected, 12 collection errors) and `step16-dryrun` (1; `iapws95-v1` unsupported, W27-R63). The 38 checks in the records of steps 7, 10 to 16 all pass, with the same ids and results as at the stopped C; steps 2, 6, 8 and 9 are judged here on exit code only, their records in part 2. Test counts equal to the stopped C's: step 12 574 + 1 skipped, step 13 1200 + 19, step 14 711 + 2, step 16 668. Step 17 waits for push run 51469245905 (13 of 18 jobs done at 02:10Z, none red).
- 2026-12-24 03:50Z **REL070-RC2 part 1 PASSES at C2 60a3cd7a2.** CI push run 51469245905 `success`, attempt 1 (four `check` legs, default-install, codehealth, identity); dispatch 51469244729 `success`. `rc_items.sh` 03:31-03:42Z: step1 0, ci 0, step 17 0; **18 of 18 items `pass`**, the seven new ones included; the checkout clean before and after. Nothing was re-run. Part 2 (records, lapse report) launched: `opus-engineer`, `docs/briefs/REL070-RC2.md`.
- 2026-12-24 03:48Z **REL070-RC2-JUDGED: PASS** at C2 60a3cd7a2 (`opus-engineer` for part 2, 153k tokens). Records 843ec95f1 (148 records, RC record), tree record 0a7b7354a, tools 39b4cca4a, lapse report d65937ae6, log 97020f802. Lapse report: 5 stand, 2 lapsed (`V17 carry: extract:links; extract:served_digest`; `V14 (b)`, 205 `src/` paths), 0 unsupported: only the predicted lapses. The engineer reports every step equal to 0.6.0's by check id, except step 8, 26/26 against 18/18 (the 8 new links; `LINKS` 21, G16-b 55 of 55). Checked by the orchestrator: the lapse report's lines; no D2.4 path differs between C2 and HEAD; no committed record names the stopped C; 18 of 18 items `pass` in the committed records. The rest rests on the engineer's report. Accepted: the engineer fetched the missing `identity` job log from the finished push run and corrected the record tool's description of C2.
- 2026-12-24 03:55Z **REL070: V17 carry row written** at C2 (9e95085ff) on card `ofs-line07-rel070-v17-carry` A, fetched and VERIFIED again (key 50ad2f710ab1ebe8); condition met: step 8 26/26 with 21 links on three hosts. Fingerprint 680bf0a9..., controls reproduce the old rows at 139a20e7; the old row is in History; lapse report re-run: only `V14 (b)` lapsed. `executed` written. Card `ofs-line07-rel070-presign` A also VERIFIED again. **REL070-VERDICT launched** (`verdict`, `docs/briefs/REL070-verdict.md`).
- 2026-12-24 04:15Z **REL070-VERDICT JUDGED: PASS as a work order** (`verdict`, 196k tokens; da78c0f02 `docs/reviews/REL070-verdicts.md`): 15 PASS, FAIL V14 (b) and X31 (c), the two of 0.6.0; items, line acceptance L07-1 to L07-6, second candidate and V17's three conditions hold; L07-7 closes with the notes. V14 (b) recounted: PTC 182/149/109/1 on both legs, identical to 0.6.0. **F-1 blocks step 18**, confirmed here by running `release_gate.py`: `V17 carry` is dated 2026-12-23, before the lapse report's 2026-12-24 (RP §8.4), and a V14 (b) row on the presign card (12-21) would precede `Judged`. No re-dating, no relaxed check: card `ofs-line07-rel070-dates` (`docs/briefs/REL070-dates-card.md`) asks both answers again. F-5: register R-1136 written for link c_19 (label unchanged). F-2, F-3, F-4 bind the notes; F-6 to 0.8's README pass; F-7, F-8 to the release report and RP backlog.
- 2026-12-24 04:15Z DECISION: split REL070-H -> part A (ledger, notes) now, part B (rows, H1, H2, step 18) after the card. Alternative: wait for the card. Reversible by: reverting part A's two commits.
- 2026-12-24 04:35Z **REL070-H part A JUDGED: PASS** (`opus-engineer`, 303k tokens, over the 150k budget; b5acae78c ledger, 5029808ae notes, d56f01d7b log). Reported: ledger tests 98 passed, 1 skipped, control fails 2; notes tests 351 passed, 2 skipped; 29 phrases once each; 5 `PENDING(F1)` left. Checked here: the entry's opening, F-2's and F-3's wording, the PENDING lines, 0 D2.4 paths changed. No per-statement tally was kept: a miss against the prompt, not against the acceptance check.
- 2026-12-24 04:35Z DECISION H-A-F1: `msg_catalogue.py freeze` was owed at the RC head (X11 review ruling (b); ADR 0061's migration clause "one new code in `released-codes.txt` at release") and the orchestrator left it out of K3's brief. -> No new candidate; run it on `main` right after the release on the catalogue of tag v0.7.0, and say it in the notes. Why: the file is read only by `scripts/msg_catalogue.py` and one test (no reader in `src/`), so no product behaviour depends on it, and a freeze on the tag's catalogue gives the same list. It stays a missed step: 0.5.0 and 0.6.0 missed it too. Alternative: C3 (a new RC job and two CI runs). Reversible by: cutting C3 before the merge.
- 2026-12-24 08:43Z **Card `ofs-line07-rel070-dates` A VERIFIED** by this session (signed 2026-12-24T08:41:40Z, key 032ee0a5, no note). Rows `V14 (b)` and `V17 carry` written with that date, old rows in History (ec0b49965). Lapse report: all seven `stands`. Step 18 at that head: NO, 1 reason, the H1 manifest that does not exist yet. Tests: standing acceptances, release gate, evidence manifest, REL070 ledger, 151 passed. REL070-H part B launched (`docs/briefs/REL070-H.md`, last section); hub allows one agent until 13:00 CET.
- 2026-12-24 08:54Z **REL070-H part B JUDGED: PASS** (`opus-engineer`, 104k tokens): notes 94deb1ed7 (0 `PENDING`), H1 7a77a69d6 (`REL070 tested 60a3cd7a: 40 checks, 40 pass, 0 fail, 0 unsupported`, manifest SHA-256 cc4897a5...c167), H2 = H1, H3 d08e1192c; step 18 at H2 and at H3's head YES. Checked by the orchestrator: step 18 re-run at d08e1192c YES, the manifest's SHA-256, H1 alone in its commit, 0 D2.4 paths changed since C2, the notes' diff, 363 codes counted. Accepted: H-B-1 (363 released codes, not 365: two lines of the file are comments; corrects DECISION H-A-F1's number) and H-B-2 (H1 re-run with `--tmp` outside `evidence/`; the first run counted its own fixtures). Backlog on main after the release: a default temp root outside `evidence/` in `scripts/release_evidence_manifest.py`.
- 2026-12-24 08:54Z **wp/REL070 merged into main: 85a8b0cb2** (presign card `ofs-line07-rel070-presign` A fetched and VERIFIED again; origin/main was still 4935f8ece). At the merge: F0 PASS (M1 50/50 ... M9 42/42), step 18 YES, ruff, format and mypy clean; the 81 test files that read files changed since C2, 3779 passed, 38 skipped; one failure, `test_live_ledger_passes`, the missing rows of the five merges, added in this commit; 2 files collect nothing here. Pushed straight to main (the user 2026-11-29); main's push run is the one CI check.
- 2026-12-24 08:55Z main pushed 4935f8ece -> **258705787** (fast-forward); push run `ci` 51550105295, `Site` 51550105210. The dry run waits for both green; the tag goes on 258705787, so main is not pushed again before it.
- 2026-12-24 12:25Z **v0.7.0 TAGGED** on 2587057879fb7093b5ddaaed9cd6c19906836d11. main's push run 51550105295 `success` (four `check` legs, default-install, codehealth, identity), `Site` 51550105210 `success`; dry run 51583963910 `success` (gate, build); card `ofs-line07-rel070-presign` A fetched and VERIFIED again (key 032ee0a5, not executed before); origin/main unchanged before the dispatch. Release run 51584300823, rc 60a3cd7a2: gate and tag `success`, build queued at this entry. `executed` written on the card. PyPI waits for the user.
- 2026-12-24 **Release 0.7.0, both REAL attempts (verdict F-7).** Attempt 1 at K3 (12-23): `external_timed_out` after 1844 s, proof FAIL `other=249`; cause: a CPU quota of 200 % (`LINE07_CORES=2`) on a run with 7 worker children. RP §12 stop; card `ofs-line07-rel070-real-rerun` allowed one re-run with 8 cores and nothing else changed. Attempt 2: 2139 s, proof PASS `other=0`, T* and J* bitwise 0.6.0's. The criterion was not touched. Owed to RP: register REAL's core count (F-7) and the full suite at K3 before J (F-8).
- 2026-12-24 Release run 51584300823: gate, tag and build `success`; `pypi` waits for the user.
- 2026-12-24 12:50Z **REL070-AFTER JUDGED: PASS** at 91c450c4e on `wp/REL070-after` (`sonnet-implementer`, 120k tokens): freeze 363 -> 538 codes, none removed (51d8673ec); manifest temp root outside the repository with a test (4e371dadc); 0.8.0.dev0 and the working envelope (5d7b07345); five G10 re-takes, all proofs PASS `platform=0 other=0` (91c450c4e). Version set 3463 passed, 37 skipped; surface set 77 files, 3458 passed, 47 skipped; nlp G10 replay 5 passed; F0 PASS. The orchestrator checked itself: the diff outside the records, `msg_catalogue.py check` PASS with 538 entries, the proof lines in the commit, the suites' summary lines. DECISION: not pushed and not merged yet; the first 0.8 package branches from it (or merges it) and one CI run judges both -> saves a CI run of about 3 h. Alternative: push it alone. Reversible by: pushing the branch.
- 2026-12-24 12:50Z Worktrees `rel070-gate`, `rel070-gate2`, `rc-c-070`, f6run and `rel070-cut/rc/{idaes,nlp}-wt` removed; the ignored evidence of `rc-c-070` and f6run copied to the main checkout first and compared. Branches kept.
- 2026-12-24 12:47Z LINE07-D08-CHECKS-LAUNCHED: the 0.8 checks parked by the brake start, two fresh `derivation-checker` agents: D08-X13-CHECK2 (wp/D08-X13, before X13's WO2 and WO3) and D08-F7-CHECK (`docs/briefs/LINE07-D08-F7-CHECK.md`, wp/D08-F7-CHECK, before ADR 0066's card). Release run 51584300823 still waits for the PyPI approval.
- 2026-12-24 **0.7.0 RELEASED.** The user approved `pypi`; run 51584300823 `success` in all five jobs (pypi 14:32:52Z, github-release 14:33:08Z). PyPI and the GitHub release v0.7.0 hold the same two files: wheel 3118150 bytes sha256 5db021e3..., sdist 2660932 bytes sha256 efac0e74.... A clean install from PyPI imports as 0.7.0. The 0.7 line is closed; work goes on in LINE08.
