# VR: rulings for three verification and replay defects (V-1, V-2, V-3)

**Authority and status.** Design lane (`specifier`), LINE07 work order VR-0, 2026-12-13, brief
`docs/briefs/LINE07-VR-0.md`, standing rules `docs/LINE07_RULES.md`. Ruled against `wp/X08` at `7b11ec48`
(X08 rewrote `verify/v2_certificate.py`, `application/v2_compiled_run.py` and `units_v2/binding.py`; the
repairs land after X08 merges) and `main` at `7913ba69` for the files X08 does not touch (`run/`,
`application/revision_replay.py`). Inputs: the Codex review `docs/reviews/EXT-codex-2026-12-12.md` §1.1 to
§1.3 and its triage `docs/reviews/EXT-codex-2026-12-12-triage.md` §1. This document is **Proposed**: ADRs
0007, 0064, 0065 and 0067 are Accepted, so the amendment texts in §5 take effect only on a signed Decision Desk
card (§6). Until then this document is the specification VR-1 to VR-3 build against; the merge of `wp/VR` waits
for the card.

**Scope.** V-1 (a declared specification tolerance never reaches the v2 verifier), V-2 (replay compares
artifacts but not the run's outcome), V-3 (the v2 verifier never accounts for surplus phase-report entries).
Out of scope: the review's §1.4, §2, §3; any tolerance or policy change outside V-1's check.

**What it establishes.** For each defect: the ruling, the amendment text, numbered assertions with expected
values and tolerances (§2 to §4), one work order (§7), the expected effect on F0 and the coverage matrix (§8),
and the open questions with defaults (§9).

**What it does not establish** is §10. Read it before citing anything here as evidence.

## 0. Summary

| Defect | Ruling in one line | Assertions | Work order, lane |
| --- | --- | --- | --- |
| V-2 | The rerun's manifest reaches the comparison: every structural manifest field is compared exactly, except a registered exclusion list whose members an earlier step decides, and `verification_status`, which keeps D2.4's allowance. The v1 path has the same gap (probe) and gets the same comparison for the result words. | RP-1 to RP-14 | VR-1, Opus, reviewer |
| V-3 | Before grading, the verifier reconciles the report's ids with the compiled points: unknown entries and entries for dormant points fail one named check `phase_admissibility.phase_report`; missing entries and runs without closure keep today's treatment. | RC-1 to RC-10 | VR-2, Opus, reviewer |
| V-1 | A new required check `specification.<S>` per declared specification, reconstructed from the revision's declaration and the state, judged at the declared tolerance converted as a difference; the policy row `residual.<S>#spec` stays. Both are required, so a declared tolerance can only tighten. | SC-1 to SC-21 | VR-3, Opus, reviewer |

## 1. Measured facts this document rests on

All probes ran on this host (Linux x86-64, `OPENBLAS_NUM_THREADS=1`), scripts and logs under
`~/.cache/line07/vr0/probes/`, the X08 tree extracted by `git archive wp/X08` (no worktree touched).

| # | Fact | Source |
| --- | --- | --- |
| M1 | The triage's reproduction (V-1 at 1e-9 and 1e-12 both `VERIFIED`, V-3 `VERIFIED` with the witness copied, V-2 `exact_replay MATCH` on `CONVERGED / EVALUATION_ERROR`) | `~/.cache/line07/cdx-repro-x08.log`, quoted in the triage §1 |
| M2 | The review's perturbed value `100.0 + 1e-10` is the double `100.0000000001`; its error against 100 is `1.000017846308765e-10 = 7037·2^-46` exactly (Sterbenz: the subtraction is exact) | `closed_forms.py` |
| M3 | Every registered v2 specification pin converges bitwise: FB-04 `n_feed`; X08 `n_I_W`, `n_I_H`, `q_decanter`; the 13 coverage cases whose unit declares coverage specifications (`std.decanter`, `std.flash`, `std.heater` over their methods: 13 `q_unit` pins and 29 feed-amount pins). In every one `x[target] - SI(value) = 0.0` and equals the residual row's value bitwise | `spec_margin_base.log`, `spec_margin_cov.log` |
| M4 | Declared tolerances in the corpus: absolute only, no `relative`, no `scale`. Equal to the policy's by-kind tolerance for `molar_flow` (1e-9); tighter for `heat_rate` (declared 1e-9 W, policy 1e-6 W): the 3 coverage `q_unit` pins and X08's `q_decanter` | `specs.py`, `cov.py` |
| M5 | X08's `q_decanter` is 1155601.09751954 W at a declared 1e-9 W: one ulp there is 2.3283064365386963e-10 W, so the tolerance is 4.29 ulps. Coverage `q_unit` (1e3, 1e4 W) has 550 ulps or more | `closed_forms.py` |
| M6 | FB-04 compiles three points `feed#feed`, `turbine#in`, `turbine#isen`, all reported `stable`; FB-04 at feed amount 0.0 has all three dormant, an empty report and grades `VERIFIED` under `F6-compiled-v1` (28 checks against FB-04's 39) | `points.py` |
| M7 | v1 audit: `SYN-001-T06-REF01` (`revision_eo`, default policy) rerun with `RouteRun.coupled_outcome := "EVALUATION_ERROR"` (the manifest's outcome alone) replays `MATCH` with no difference; its `solve-events.json` still carries `attempt_closed`, `region_closed`, `solve_closed` with outcome `CONVERGED` | `v1_outcome.py` (on `main`) |
| M8 | A derived T target on `wp/W3` (FLS-1 T mode, `tests/f6/test_route_derived.py`): `x[fls_t~x[T]] = 350.0`, `residual.fls_t#xform = 0.0`, Jacobian entry `d(fls_t#xform)/d(fls_t~x[T]) = -3424.207765847702` W/K. On `wp/X08` the route does not run a `{derived}` target (finding F6-W5b2b-F2, fixed on `wp/W3` by W3-WO13); only hand-assembled sheet cases reach the verifier | `derived_margin.py` on a `git archive wp/W3` tree |
| M9 | No module VR-3 edits is in `compile/structure_v2.py` `COMPILER_MODULES`; `openflowsheet/units/__init__.py` **is** in it, so editing it would move every v2 `model_version` | X08 `compile/structure_v2.py:84-140` |

## 2. V-2: the outcome must reach the replay comparison

### 2.1 Cause, confirmed

The v2 manifest records the outcome (`application/revision_run.py:1009`, X08) but `replay_v2._compared`
(`run/replay_v2.py:357-386`) compares only the run's artifacts through `replay_rules._compare_artifacts`
(`run/replay_rules.py:215-261`); `revision_replay._reproduce_v2` hands a `RerunV2` of artifacts, kinds and usage
(`application/revision_replay.py:387-392`) and drops the rerun's manifest it holds (`fresh`, line 363). A v2
bundle has no `solve-events.json` and the v2 certificate does not carry the outcome (only
`false_success_detected`, `verify/v2_certificate.py:1022`), so in v2 **no compared artifact carries the outcome**.

### 2.2 Ruling

1. `RerunV2` gains `manifest: RunManifestV2 | None`; `_reproduce_v2` passes the rerun's manifest. A rerun
   without one adds the difference `NO_MANIFEST` = `"run-manifest.json: the rerun supplied no manifest, so its
   outcome cannot be compared (ADR 0067 D5 step 7)"` and the verdict is `MISMATCH` (the `NO_USAGE` pattern,
   `run/replay_v2.py:82-85`).
2. The comparison covers the manifest's **structural document** (`RunManifest.structural_document`, the
   document minus `NON_STRUCTURAL`, `run/manifest.py:69-80, 306-315`), so a field added later is compared by
   default. Each member is in exactly one class:

| Class | Members | Rule and reason |
| --- | --- | --- |
| **compared, R0 exact** | `outcome`, `model_version`, `constants_sha256`, `policy_id`, `plan_id`, `policy_sha256`, `check_policy_sha256`, `seeds`, `reproducibility_class`, `data_lock_sha256`, `run_kind`, `documents` | ADR 0007 D1: identity words and the event `outcome` are R0, and `outcome` is **not** among D1's conditional words (D1 attaches "conditionally, D2.4" to the regularity status, `verification_status` and the check results). A difference is `MISMATCH` whatever else agrees |
| **compared, conditional** | `verification_status` | ADR 0007 D2.4 and D4: forgiven exactly when the certificate artifact's drift rule fired (`_verdict_drift` on `solution-certificate.json`, `run/replay_rules.py:303-317`); otherwise `MISMATCH`. The entry is listed in `differences` in both cases, as the certificate's is |
| **excluded** | `artifact_r0_sha256` | a digest of the R0 projection of the compared artifacts; its preimage is compared artifact by artifact. Comparing the digest would bypass D2.4 (the projection holds result words and `near_threshold` flags) |
| **excluded** | `numerical_policy_id` | decided by step 3 and `_as_recorded` (ADR 0025: a rerun records the current policy id) |
| **excluded** | `extensions_used` | decided by step 5 (each row resolves with equal SHAs) and step 7's usage subset rule; comparing it would make step 5's changed-built-in reproduction a mismatch by bookkeeping rather than by result |
| **not structural** | `run_id`, `parent_run_id`, `started_at`, `elapsed_seconds`, `hostname`, `environment` (with `environment.registry`), `artifacts`, `bundle_format` | telemetry and provenance (ADR 0007 D1 "Excluded from identity"), the environment decided by step 4 (and the registry by step 5), the integrity index of step 1, the reader of step 2 |

3. Each difference is one entry `run-manifest.json<root>.<field>: <rerun value!r> against <archived value!r>`,
   fields in code-point order, values the manifests' `as_document()` JSON values (`None` for an absent member).
   This is `run/compare.py`'s `"{emitted!r} against {committed!r}"` convention with the rerun as emitted.
4. Nothing else changes: integrity, mode, policy, extension and data steps run first and decide as today; an
   inspected bundle is not compared (no manifest difference, verdict `NOT_RUN`).

### 2.3 The v1 path: same gap, narrower exposure (audit)

`run/replay.py:127-128` compares `sorted(manifest.artifacts)` only, and both v1 production callers drop the
rerun manifest they hold: `application/revision_replay.py:101` (`rerun_registered`, the SYN-001 shape) and
`:309-310` (the revision route, `rerun_manifest` at `:280`). M7 shows a manifest-only outcome change replaying
`MATCH`. Exposure is narrower than v2 because the outcome has carriers among the compared artifacts: the
`outcome` member of `attempt_closed` / `region_closed` / `solve_closed` events in `solve-events.json`
(`numerics/solve_record.py:228-229`, R0 projection `run/identity.py:179`), `failure-bundle.json`'s `outcome`
(`verify/failure.py:164`, `run/identity.py:318`), and the certificate-or-failure-bundle switch
(`application/revision_run.py:1178-1200`, X08; `application/run_session.py:66-71`). So in v1 only a manifest that
disagrees with its own artifacts escapes; a real change of termination does not.

**Ruling for v1:** `Rerun` gains `manifest: RunManifest | None = None`. When present, `run.replay.replay` applies
§2.2's comparison restricted to the **result words** `outcome` (R0 exact) and `verification_status`
(conditional); the configuration members are not compared on v1 in 0.7 (§9 Q4; for revision bundles the
policy hashes are already enforced before the rerun, `application/revision_replay.py:190-206`). Both production
callers pass the rerun manifest. A caller without one (the K05 scripts, the fixture generators, tests that build
`Rerun(fresh)`) keeps today's artifact-only comparison, so v1 reports stay byte-identical for them (ADR 0067 D5's
"v1 bundles, whose reports stay byte-identical"); RP-13 makes the production path's non-silence executable.

**Docstring defect.** `run/manifest.py:321-329` says `outcome` is conditional under D2.4. ADR 0007 D1 makes it
unconditional R0. VR-1 corrects the docstring (no code reads it).

### 2.4 Assertions (VR-1; `tests/test_vr1_replay_manifest.py`)

All on FB-04 through `run_v2_compiled_session` under `F6-compiled-v1` inside `gate.pinned_threads()`, rerun by
`reproduce_bundle(..., rerun=True)` with `vr.run_v2_compiled` patched as in the review's appendix, unless stated.
Verdicts, modes and difference strings are R0 words: compared exactly, no tolerance.

| # | State and mutation | Expected | Why this state |
| --- | --- | --- | --- |
| RP-1 | control: real rerun | `exact_replay`, `MATCH`, `differences == ()` | the baseline the mutations are read against |
| RP-2 | rerun outcome `EVALUATION_ERROR`, archive `CONVERGED`, state and certificate unchanged | `exact_replay`, `MISMATCH`, `differences == ("run-manifest.json<root>.outcome: 'EVALUATION_ERROR' against 'CONVERGED'",)` | the review's control; the outcome alone moves |
| RP-3 | reverse: archive written with the mutant, real rerun | `MISMATCH`, `differences == ("run-manifest.json<root>.outcome: 'CONVERGED' against 'EVALUATION_ERROR'",)` | both directions; catches a rule keyed on one word |
| RP-4 | RP-1's and RP-2's bundles replayed by `replay_v2(directory, RerunV2(..., manifest=...), current=E)` with `E` the recorded environment moved to `("aarch64", "Linux")` | control: `compatible_reproduction`, `MATCH`; mutant: `compatible_reproduction`, `MISMATCH`, the one RP-2 entry | a compatible environment differs in `environment` only, which is not compared |
| RP-5 | rerun certificate `verification_status := "FAILED"` with one check `near_threshold = True`, and the manifest's accordingly | `MATCH`; `verdict_changed_near_threshold == ("solution-certificate.json: VERIFIED -> FAILED",)`; `differences` holds the certificate's and `run-manifest.json<root>.verification_status: 'FAILED' against 'VERIFIED'` | D2.4's registered allowance, kept |
| RP-6 | RP-5 without the flag | `MISMATCH`, both `verification_status` entries listed | the allowance is conditional |
| RP-7 | RP-2 with RP-5's flag present | `MISMATCH` (the outcome entry is real) | `outcome` is unconditional R0 |
| RP-8 | `RerunV2` without `manifest` | `MISMATCH`, `NO_MANIFEST` in `differences` | no silent path |
| RP-9 | the rerun manifest changed only in `run_id`, `parent_run_id`, `started_at`, `elapsed_seconds`, `hostname`, `environment` (and its `registry`), `artifacts`, `artifact_r0_sha256`, `numerical_policy_id` (to the other known policy id), `extensions_used` | `MATCH`, `differences == ()` | each excluded member, one at a time (11 cases) |
| RP-10 | the rerun manifest changed in one compared member: `model_version`, `constants_sha256`, `policy_id`, `plan_id`, `policy_sha256`, `check_policy_sha256`, `seeds`, `reproducibility_class`, `data_lock_sha256`, `outcome`, `run_kind` (absent to present), `documents` (absent to present) | `MISMATCH`, exactly one entry, at that member's path | each compared member, one at a time (12 cases); a dropped field fails its own case |
| RP-11 | the partition | every key of `RunManifestV2(...).structural_document` and of `RunManifest(...).structural_document` lies in exactly one of `COMPARED`, `CONDITIONAL`, `EXCLUDED` (constants in `run/replay_rules.py`), and every member of `NON_STRUCTURAL` in none | rule 4: the table in §2.2 is executable; a new manifest member fails until classed |
| RP-12 | v1: M7's probe pair (`SYN-001-T06-REF01`, default policy, `coupled_outcome` mutation) | control `MATCH`; mutant `MISMATCH`, `differences == ("run-manifest.json<root>.outcome: 'EVALUATION_ERROR' against 'CONVERGED'",)` | the v1 gap of §2.3, closed |
| RP-13 | v1 production callers | a spy on `run.replay.replay` sees `rerun.manifest is not None` from both `_reproduce_registered` (a registered SYN-001 case) and the revision path | the v1 non-silence claim is executable |
| RP-14 | inspection | `reproduce_bundle(rerun=False)` on RP-1's bundle: `NOT_RUN`, no `run-manifest.json` entry; `replay_v2(directory, None)`: `NOT_RUN` | inspection preserved when nothing reruns |

Acceptance also: `tests/test_f8_replay_v2.py`, `tests/test_k05_replay.py`, `tests/test_t08_adr0025.py` and the
surface suites pass with the `RerunV2` builders (`tests/f8_bundle_v2_support.py:291`) given a manifest; F0
`--check` PASS (M7 replays the 0.3.0 bundles through `reproduce_bundle`, so the v1 change is under F0: an M7 move is
a STOP, never a re-pin).

## 3. V-3: reconcile the phase report with the compiled points

### 3.1 Cause, confirmed

`PhaseReport.__post_init__` rejects repeated ids (`verify/phase_report.py:183-186`). The verifier's point loop
(`verify/v2_certificate.py:769-866`, X08) looks up each compiled point's entry, writes `not_applicable(ZERO_FLOW)`
at a dormant point and `unsupported("no phase_report entry")` at a missing one, and never looks at the entries
left over; `certify` then copies the whole report into the certificate (`:1033`). The producer omits dormant
points (`application/v2_compiled_run.py:1271-1303`) and returns `None` without closure (`:1272`).

### 3.2 Ruling

With `P` the compiled points of the evidence (`V2Evidence.points`, the loop's own set), `D ⊆ P` those whose
amounts in `x` are dormant (`_dormant`, the loop's own test), `A = P \ D`, and `R` the report's ids:

- **unknown** `U = R \ P` and **dormant entries** `Z = R ∩ D` are unaccounted for. One check
  `phase_admissibility.phase_report` (category `phase_admissibility`, subject `phase_report`) is
  `evaluated(value = |U| + |Z|, tolerance = 0.0)`: it passes iff both are empty. On failure its `reason` is
  `unreconciled phase_report entries: unknown [<U>], dormant [<Z>]`, each list sorted by UTF-8 bytes and joined
  by `", "`. `phase_admissibility` is a failing category, so the run grades `FAILED`.
- **missing** `A \ R`: unchanged, each point `unsupported("no phase_report entry")` (`UNVERIFIED`).
- **no closure** (`phase_report is None`): unchanged, and no reconciliation row is written, so failed runs'
  certificates are byte-identical to today's.
- The check is written once, after the per-point phase checks and before the stream-point checks. The report is
  still copied as handed: the certificate shows what the producer said, and the failing check says it was not
  accounted for. Unknown and dormant entries are not evaluated (there is no point to evaluate them at).
- The id cannot collide with a per-point id: every compiled point id is `<instance>#<point>`
  (`units_v2/compile.py:238-239`), and `phase_report` contains no `#`. RC-10 asserts it on the corpus.

### 3.3 Assertions (VR-2; `tests/f6/test_vr2_reconciliation.py`)

States: FB-04 and FB-04 at feed amount 0.0 (`test_v2_certificate_forms._fb04_zero_revision`) through
`run_v2_compiled` under `F6-compiled-v1`, re-certified by `certify(replace(evidence, phase_report=...))`.
Verdicts, ids, results and reasons compare exactly; values are small integers stored as floats, compared
exactly.

| # | State and mutation | Expected | Why this state |
| --- | --- | --- | --- |
| RC-1 | FB-04, unmodified | `VERIFIED`; `phase_admissibility.phase_report` pass, value 0.0, tolerance 0.0, reason `""` | control, three active points, three entries |
| RC-2 | FB-04 + entry `extraneous` (copy of `feed#feed`, result `stable`) | `FAILED`; failing ids `== {"phase_admissibility.phase_report"}`; value 1.0; reason `unreconciled phase_report entries: unknown [extraneous], dormant []` | an extra stable entry: harmless content, still unaccounted |
| RC-3 | FB-04 + the review's entry `extraneous` (witness `W = (1.0,)`, `tm = -1.0`, trial `LIQUID`) | as RC-2; and `certificate.phase_report` equals the handed four-entry report | the review's control: the certificate is no longer `VERIFIED` while it carries the witness |
| RC-4 | FB-04 zero + an entry `turbine#in` (FB-04's entry, copied) | `FAILED`; failing ids `== {"phase_admissibility.phase_report"}`; value 1.0; reason `... unknown [], dormant [turbine#in]`; `phase_admissibility.turbine#in` stays `not_applicable(ZERO_FLOW)` | a dormant entry: registered because the point vanishes here |
| RC-5 | FB-04 without the `turbine#isen` entry | `UNVERIFIED`; `phase_admissibility.turbine#isen` `unsupported`, reason `no phase_report entry`; reconciliation pass, value 0.0 | missing keeps today's treatment, and is not counted |
| RC-6 | FB-04 zero, unmodified | `VERIFIED`; reconciliation pass, value 0.0 | the valid zero-flow control: all points dormant, report empty |
| RC-7 | FB-04 evidence with `phase_report = None` | `UNVERIFIED`; no check id `phase_admissibility.phase_report`; the three points `unsupported("no phase_report entry")` | a run without closure, unchanged |
| RC-8 | FB-04 zero + `extraneous` + `turbine#in` | `FAILED`; value 2.0; reason `... unknown [extraneous], dormant [turbine#in]` | both sets at once; the count is a sum, not a flag |
| RC-9 | RC-5's state + `extraneous` | `FAILED` (not `UNVERIFIED`): value 1.0 | `FAILED` beats `UNVERIFIED`; missing does not mask unknown |
| RC-10 | every compiled point id of FB-04, X08 and the coverage cases | contains `#` | the non-collision claim of §3.2 |

The coverage matrix (`scripts/coverage_matrix.py --check`) is VR-2's producer control: every producer report
reconciles, so the table is unchanged (§8).

## 4. V-1: the declared specification tolerance is checked

### 4.1 Cause, confirmed

`units_v2/binding.py:221-262` (X08) builds `SpecificationRow(id, target, kind, value, dimension, derived)` and
drops the tolerance; `application/v2_compiled_run.py:500` gives every row the policy's by-kind tolerance
(`_tolerance`, `:984-988`); `verify/v2_certificate.py:383-404` judges `residual.<S>#spec` at it. ADR 0065 D3
(Amendment 6) and F6-S1-rulings R1 say the tolerance "is read only by the verifier"; nothing reads it.

### 4.2 Ruling

**The check.** For each specification of the revision, in document order, one row `specification.<S>`
(category `specification`: required and failing), written after check (1)'s residual rows. The verifier
receives the declarations as written: `V2Evidence.specifications`, the revision document's `specifications`
list (a required field; the route passes `parsed.document["specifications"]`; nothing from the compiled problem).
The row reconstructs, independently of the compiled parameter `<S>~p`:

- **target** `t`: `unit-conversion-v2` of (`value`, `unit`, `kind`), the binding's call (ADR 0016 D2, D5:
  `convert_input_value(S, value, unit, kind, kind, "", None, {})`), so the verifier is a reader of D5's kind;
- **actual** `y`: for `{variable: v}`, `x[v]`. For `{derived: X, stream: S'}` (the X input `<S>~x[X]` and the
  X-form row `<S>#xform`), the stream's own X reconstructed at first order from the verifier's fresh compile:
  `y = x[<S>~x[X]] - r/J` with `r` the fresh residual of `<S>#xform` and `J` its fresh Jacobian entry in column
  `<S>~x[X]`. `x[<S>~x[X]]` alone is the solver's variable, which the X-form row ties to the stream only to the
  policy's `heat_rate` tolerance; one Newton correction gives the X at which the stream's `ṁ ĥ` is reproduced
  (§9 Q2);
- **error** `e = (x[target] - t)` for a variable target; `e = fl(fl(x[<S>~x[X]] - t) - fl(r/J))` for a derived
  one, in that order, signed zero normalised to `+0.0`;
- **applied tolerance** `τ`: the declared tolerance converted **as a difference** (ADR 0016 D1.3: the linear part
  `a` only, no offset), with one rounding, in exact rationals:
  `τ = RN(a·D(absolute) + D(relative)·s)`, `s = a·D(scale)` when `scale` is given, else `s = |t|` (the target in
  SI, a registered value, not an iterate: ADR 0001 D3.5); `relative` absent counts as 0. `a = 1` when `unit` is
  the kind's SI unit, else `CONVERSION_ROWS[(kind, unit)].a`;
- **judged** `|e| <= τ` (`verify.evaluated`, with its near-threshold flag). The row's `value` is `e`,
  `tolerance` is `τ`, `reference` is `s` (blueprint §8.1's `s_i`, as `CheckResult`'s contract says), `subject`
  the target's variable id (derived: `<S>~x[X]`), `reason` `target <repr(t)> <SI unit>`. `t` is platform
  independent (exact arithmetic, one rounding), so it is R0-safe inside a string; `y` is not, so it is not
  written there: `y = t + e`, and `x` is in the bundle's `solution-state.json`.

**Combination.** `residual.<S>#spec` stays exactly as it is (the policy's row tolerance, the solver's
acceptance). Both rows are required: a declared tolerance tighter than the policy's binds through
`specification.<S>`; a looser one changes nothing, the policy row still binds. For a variable target the two
rows judge the same number: `specification.<S>.value` equals `residual.<S>#spec.value` bitwise (SC-16), which is
the cross-check that the compiled parameter is the declared target.

**Dormant specifications.** `not_applicable(ZERO_FLOW)` when (a) a form the verifier itself selects swaps the
specification's row (`<S>#spec` or `<S>#xform`; sheet C5, `units_v2/forms.py:19-24`; the verifier's `swaps` of
check (1), never the run's claim), or (b) for a derived target, its point `<S>#xp` is dormant in `x` (`_dormant`):
the X of an empty stream is not a quantity. A variable target pinned to `0.0` is **not** dormant: it is
evaluated (SC-7, SC-13).

**Refused explicitly** (each `unsupported`, so the run grades `UNVERIFIED`; the reason names the specification):

| Condition | Reason | Reachable today? |
| --- | --- | --- |
| `role` other than `fixed`, `bounds`, or a target other than `{variable}` and `{derived}` | `specification_form_unsupported(<S>)` | no, admission refuses first (`binding.py:221-245`); defence in depth |
| `unit-conversion-v2` refuses the unit or kind / the value | `specification_unit_unsupported(<S>)` / `specification_value_unsupported(<S>)` | no, the binding refuses first |
| a `mass_to_molar` row (the difference needs `D(M_c)`), or `τ` not finite | `specification_tolerance_unsupported(<S>)` | no / only by an overflowing declaration |
| derived: `J == 0`, `J` or `r` not finite, or `<S>#xform` or `<S>~x[X]` absent from the fresh compile | `specification_derived_degenerate(<S>)` / `specification_derived_unavailable(<S>)` | `J == 0` at a degenerate opening, which the run refuses first (`specification_degenerate`) |
| a target variable absent from the state | `specification_target_absent(<S>)` | no, the compiler refuses first |
| a compiled `<S>#spec` row with no declaration in `V2Evidence.specifications` | `specification_declaration_missing(<S>)` | hand-assembled evidence only |

**Where the code goes.** A pure function in a new module `verify/specification_check.py` (inputs: the
declarations, the state by id, the verifier's swapped row ids, the dormant XP points, and the fresh residual and
Jacobian accessors for derived targets), called from `_Verifier.compiled_checks` after the swaps are known.
**Not** in `units/__init__.py` or any other `COMPILER_MODULES` member (M9): the difference factor is read from the
public `CONVERSION_ROWS`, so no v2 `model_version` moves.

**Identity (F6-S1 R1 stands).** The tolerance stays out of the configuration source, `model_version`,
`constants_sha256` and every row and column scale; it is identified by the revision's `content_hash`, and
`revision.json` is in the bundle and compared in replay. A tolerance-only edit moves the revision, the
certificate's `specification.<S>` row and nothing upstream (SC-15).

### 4.3 Assertions (VR-3)

Pure-function assertions (SC-1 to SC-8) use synthetic states and are exact closed forms: `τ` and `t` come from
exact rational arithmetic with one rounding, so they are compared **bitwise**; a one-ulp miss is the naive
binary64 chain the assertion exists to catch (ADR 0016 D2). Errors `e` are exact by Sterbenz's lemma (actual and
target within a factor 2) and compared bitwise. VR-3 ships every expected number in `benchmarks/vr/reference.json`,
written by `scripts/vr_reference.py` (Fraction arithmetic, canonical JSON, `--check` regenerates and compares
byte for byte) whose self-assertions are the claims marked (g) below and M2 and M5; it refuses to emit when
one fails.

| # | Input | Expected | Why |
| --- | --- | --- | --- |
| SC-1 (g) | `τ` of absolute-only declarations: (W, 1e-9); (kW, 7e-13); (degF, 1.8e-9); (degC, 1e-9); (psi, 1e-13); (`%` on `mole_fraction`, 1e-7) | 1e-09; **7e-10** (naive `7e-13*1000` = 7.000000000000001e-10); **1e-09** (naive `1.8e-9*5/9` = 9.999999999999999e-10); **1e-09** (the full map would give 273.150000001); 6.894757293168362e-10; 1e-09 | linear part only, one rounding; kW and degF discriminate the naive chain, degC the offset |
| SC-2 | `{variable: v}`, `temperature`, `degC`, 25.0, absolute 1e-9; `x[v]` = 298.15, then 298.150001 | `t` = 298.15; pass, value 0.0; then fail, value 9.999999974752427e-07, tolerance 1e-09 | an offset unit: a tolerance converted with the offset would pass the second state |
| SC-3 (g) | the same target as (`degF`, 77.0) and (`K`, 298.15), tolerances (degF 1.8e-9), (K 1e-9) | `t` = 298.15 and `τ` = 1e-09 in all three spellings | unit invariance of target and tolerance |
| SC-4 (g) | relative: `t` = 100.0 mol/s, absolute 0, relative 1e-12, no scale; with scale 101; with scale 100; and `t` = 298.15 K (degC 25), relative 1e-12, no scale | `τ` = 1e-10 (reference 100.0); 1.01e-10 (reference 101.0); 1e-10 (reference 100.0); 2.9815e-10 (naive 2.9814999999999995e-10) | omitted scale is `|t|` in SI; given scale converts as a difference |
| SC-5 (g) | derived, synthetic: `x[X]` = 350.0, `t` = 350.0, `r` = 2^-20, `J` = -2^10; `J` = 0.0; `J` = NaN | value **2^-30** = 9.313225746154785e-10: pass at `τ` = 1e-9, fail at `τ` = 2^-31 = 4.656612873077393e-10; `unsupported(specification_derived_degenerate(S))` twice | the correction term enters with its sign and is the whole error here |
| SC-6 | refusals: role `free`; `bounds`; legacy target; `{energy}` target; `kPa` on `molar_flow`; `kmol/s` on a `{variable}` molar flow (no component); value 1e308 `kPa`; absolute 1e308 `kW` | the §4.2 table's reasons, in that order, each `unsupported` | each refusal is a result |
| SC-7 | `t` = 0.0 mol/s, absolute 1e-9; `x[v]` = 0.0, then 2e-9 | pass value 0.0; fail value 2e-09 | a zero target is evaluated, not dormant |
| SC-8 | `t` = 100.0; `x[v]` = 100 + 2^-40, then 100 - 2^-40 | value +2^-40, then -2^-40 (9.094947017729282e-13) | the sign convention `actual - target` |

Route assertions (SC-9 to SC-21). FB-04 under `F6-compiled-v1` inside `gate.pinned_threads()`. "The perturbed
state" is the review's: `x` of a second solve at `value = 100.0 + 1e-10` handed to the verifier of the original
revision (`certify(replace(r.evidence, x=other.evidence.x))`), whose error is M2's closed form
`e* = 1.000017846308765e-10 = 7037·2^-46` (it relies on M3: the pin converges bitwise, which SC-16 re-asserts).

| # | State | Expected | Why |
| --- | --- | --- | --- |
| SC-9 | perturbed, declared absolute 1e-12 | `FAILED`; failing ids `== {"specification.n_feed"}`; value `e*` bitwise; tolerance 1e-12; `residual.n_feed#spec` pass at 1e-09 | the review's tight control: fails on the named spec alone |
| SC-10 | perturbed, declared 1e-9 | `VERIFIED`; `specification.n_feed` pass, `near_threshold` true (`e*` is in (1e-10, 1e-8]), a `near_threshold` limitation | the review's loose control |
| SC-11 (g) | perturbed, declared `e*` exactly; then `nextafter(e*, 0)` = 1.0000178463087649e-10 | pass (`|e| == τ`); then `FAILED` on `specification.n_feed` alone | boundary equality, both sides |
| SC-12 | perturbed, absolute 0 and relative 1e-12; then with scale 101 | `FAILED` alone (`τ` = 1e-10 < `e*`); then `VERIFIED` (`τ` = 1.01e-10) | relative with and without scale on a real run |
| SC-13 | FB-04 at feed amount 0.0, declared 1e-9 | `VERIFIED`; `specification.n_feed` pass, value 0.0, tolerance 1e-09 | the zero target; the relative part vanishes there |
| SC-14 | the coverage case `std.heater` x `composed.iapws95-v1` with `q_unit` written `1.0 kW`, absolute `7e-13 kW` | `model_version`, `constants_sha256` and `x` bitwise those of the `1000.0 W` twin; `specification.q_unit` tolerance 7e-10 bitwise, value 0.0; `VERIFIED` | a unit conversion on a real run (ADR 0016 D7: the twin binds identically) |
| SC-15 | FB-04 unperturbed at declared 1e-9 and 1e-12 | `model_version`, `constants_sha256`, `compiler_sha256()`, row and column nominals, row tolerances, `result.attempts` and `x` bitwise equal; `content_hash` differs; the two certificates differ only in `specification.n_feed`'s `tolerance`; both `VERIFIED` | a tolerance-only edit moves the revision and nothing upstream |
| SC-16 | FB-04 and the 13 coverage cases of M3 | for every unswapped variable target, `specification.<S>.value` bits == `residual.<S>#spec.value` bits, and both are 0.0 | the compiled parameter is the declared target; M3 re-measured |
| SC-17 | CF-6's dormant T-mode heater (`test_v2_certificate_forms._t_mode_dormant`, hand-assembled) | `specification.htr_out` `not_applicable`, reason `ZERO_FLOW`; grade `VERIFIED` as today | a dormant specification (C5) |
| SC-18 | a flowing T-mode heater (`test_std_heater_modes.run_t_mode`, hand-assembled); then `x[htr_out~x[T]]` raised by 1e-6 K | pass, value bits == `fl(fl(x[X] - t) - fl(r/J))` with `r` = `residual.htr_out#xform`'s value and `J` the fresh Jacobian entry; then `residual.htr_out#spec` fails (value about 1e-6) while `specification.htr_out` passes with `|value| <= 1e-11` K | moving the solver variable alone does not move the stream's T: the correction cancels it to second order |
| SC-19 | FB-04 evidence with `specifications = ()` | `specification.n_feed` `unsupported`, reason `specification_declaration_missing(n_feed)`; `UNVERIFIED` | no silent path for a forgotten declaration |
| SC-20 | the corpus | `scripts/coverage_matrix.py --check` PASS (50 `VERIFIED`, table bytes unchanged); F0 `--check` PASS | §8's expected effect, executed |
| SC-21 | FB-04's bundle | the new `artifact_r0_sha256` registered (a constant `FB04_R0_VR` in `tests/test_f8_v2_route.py`), and with every `specification.*` row and the `phase_admissibility.phase_report` row removed from the written certificate the projection is the constant at X08's head exactly; `model_version` equals its current pin | the existing identity procedure (the FR2 / F5-WO2a pattern, `tests/test_f8_v2_route.py:377-387`) |

**SC-18's bound.** With the stream untouched and `δ` = 1e-6 K, `e = δ - r(x+δ)/J(x+δ)`; `r(x+δ) = Jδ + r''δ²/2`
gives `e ≈ (r''/J)δ²/2`, about 5e-16 K for `(dc_p/dT)/c_p` of order 1e-3 per K. The roundoff floor is
`ε·|h|/c_p` (the rounding of `ṁ ĥ - Σ n h` over `ṁ c_p`), about 2.2e-16 x 5e4 / 30 = 4e-13 K, independent of the
flow. 1e-11 K sits 25 times above that floor and 100 times below the 1e-9 K tolerance it must not mask. VR-3 prints
the measured value into the decisions file; a measured value above 1e-11 K amends this document (rule 6), it does
not widen the test.

**SC-16's and SC-9's reliance on M3.** If a CI leg's pin does not converge bitwise, SC-16 fails there and names
the case; SC-9 to SC-12 then use the measured `x[n_feed] - 100` of that leg's second solve in place of `e*` only
after this document is amended to say so.

## 5. Amendment texts (for one card)

### 5.1 ADR 0067 Amendment VR (V-2): D5 step 7

> **Amendment VR (2026-12-13, `docs/derivations/VR-verification-repairs.md` §2).** Step 7 also compares the
> recorded manifest with the rerun's. The rerun hands its manifest (`RerunV2.manifest`); a rerun without one is
> the difference `NO_MANIFEST` and `MISMATCH`. Every member of the manifest's structural document is compared:
> `outcome`, `model_version`, `constants_sha256`, `policy_id`, `plan_id`, `policy_sha256`,
> `check_policy_sha256`, `seeds`, `reproducibility_class`, `data_lock_sha256`, `run_kind` and `documents` exactly
> (R0, ADR 0007 D1; `outcome` is not one of D1's conditional words), `verification_status` under D2.4 (forgiven
> exactly when the certificate's drift rule fires), except `artifact_r0_sha256` (its preimage is compared),
> `numerical_policy_id` (step 3, ADR 0025) and `extensions_used` (steps 5 and 7). Non-structural members are never
> compared. A difference is reported as `run-manifest.json<root>.<field>: <rerun> against <archive>`. The
> partition is a constant of `run/replay_rules.py`, and a member outside it fails a test. A report differs from
> today's only when a manifest member differs.

### 5.2 ADR 0007 Amendment VR (V-2, the v1 path): D4

> **Amendment VR (2026-12-13).** D4's comparison of a v1 rerun includes the result words of the manifest the
> rerun produced, when the caller hands it (`Rerun.manifest`): `outcome` exactly and `verification_status` under
> D2.4, reported as in ADR 0067 Amendment VR. `reproduce_bundle` always hands it; a caller that holds no rerun
> manifest compares artifacts only, as before, and its report is byte-identical to today's. The v1 configuration
> members of the manifest are not compared (revision bundles enforce their policy hashes before the rerun).

### 5.3 ADR 0064 Amendment VR (V-3): D7

> **Amendment VR (2026-12-13, §3).** Before grading, the verifier reconciles the report's point ids with the
> compiled points. An entry for a point the problem does not compile, or for a point dormant in `x`, fails the one
> check `phase_admissibility.phase_report` (value: their count; tolerance 0; the reason lists both sets). A
> compiled active point without an entry stays `unsupported("no phase_report entry")`, and a run without closure
> (`phase_report` absent) writes no reconciliation check. The report is copied into the certificate as handed.

### 5.4 ADR 0065 Amendment VR (V-1): D3 and D4 (as amended by Amendment 6)

> **Amendment VR (2026-12-13, §4).** "The tolerance is the verifier's input" is implemented as the required check
> `specification.<S>` (category `specification`), one per declared specification, written after check (1)'s
> residual rows. The verifier reads the revision's declarations as written (`V2Evidence.specifications`) and
> reconstructs the target by `unit-conversion-v2`, the actual from the state (a derived target: the X input less
> the X-form row's residual over its X derivative, from the verifier's fresh compile), the error `actual - target`
> and the tolerance `RN(a·D(absolute) + D(relative)·s)` with `a` the unit row's linear part (ADR 0016 D1.3, no
> offset), `s` the scale converted as a difference or, when no scale is declared, the target's magnitude in SI.
> It is judged `|e| <= τ`. `residual.<S>#spec` keeps the policy's tolerance; both are required. A specification
> whose row a selected form swaps (C5), or whose derived point is dormant, is `not_applicable(ZERO_FLOW)`; the
> forms and conditions of §4.2's table are `unsupported` with their named reasons. The tolerance stays out of
> `model_version`, `constants_sha256` and every scale (F6-S1 R1).

ADR 0016 D5 gains a note, no decision: "(R7) the v2 verifier's specification check
(`verify/specification_check.py`) reads `value` through `convert_input_value` and is the reader D1.3 names for a
tolerance; VR-3 registers its test (SC-1 to SC-4)."

## 6. What the user's card must decide

One card, three amendment items plus two choices of semantics:

1. Accept §5.1 and §5.2 (V-2, with the v1 result words; §9 Q4's default).
2. Accept §5.3 (V-3).
3. Accept §5.4 (V-1), with §9 Q1 (relative tolerance without a scale means relative to the target in SI; option:
   refuse it) and §9 Q2 (a derived target's actual is the first-order corrected X; options: the X input alone, or
   refuse derived targets in the check).
4. Note §9 Q7: the v1 route does not read a declared tolerance either (ADR 0016 D1.3); default: a recorded
   limitation in 0.7, the same check for v1 in 0.8.

The blocker status is the user's instruction and needs no card (triage §1). The merge of `wp/VR` waits for the
card, as every ADR acceptance does.

## 7. Work orders (branch `wp/VR` from `main` after X08 merges; order VR-1, VR-2, VR-3)

Each about 150k context; each runs the surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`,
`tests/test_m07a_surface_chain.py`), F0 `--check`, and before any push `tests/test_f1_builtin_identity.py` and
`scripts/registry_builtin.py --check`. A changed served digest is registered in the same work order (the
`without_<pkg>` pattern of `tests/test_t08_w2_surface_digest.py`). One `reviewer` pass over the three before the
merge; one CI run at the merge.

| WO | Defect, lane | Files | Acceptance with numbers |
| --- | --- | --- | --- |
| **VR-1** | V-2; Opus (replay identity: design-lane review) | `run/replay_rules.py` (`Rerun.manifest`, the partition constants, the manifest comparison), `run/replay_v2.py` (`RerunV2.manifest`, `NO_MANIFEST`, `_compared`), `run/replay.py` (v1 result words), `application/revision_replay.py` (`:101`, `:309`, `:387`: pass the rerun manifest), `run/manifest.py:321-329` (docstring), `tests/f8_bundle_v2_support.py`, new `tests/test_vr1_replay_manifest.py` | RP-1 to RP-14 pass (RP-9: 11 cases, RP-10: 12 cases); `tests/test_f8_replay_v2.py`, `tests/test_k05_replay.py`, `tests/test_t08_adr0025.py` pass; F0 PASS with M7 unchanged |
| **VR-2** | V-3; Opus (verifier: design-lane review) | `verify/v2_certificate.py` (`point_checks`), new `tests/f6/test_vr2_reconciliation.py`; R0 constants in `tests/test_f8_v2_route.py` | RC-1 to RC-10 pass; coverage matrix `--check` PASS, 50 `VERIFIED`; FB-04's R0 move registered with the removal proof (SC-21's pattern, the one row) |
| **VR-3** | V-1; Opus (verifier: design-lane review) | new `verify/specification_check.py`; `verify/v2_certificate.py` (`V2Evidence.specifications`, the call after check (1)); `application/v2_compiled_run.py` (pass the declarations); `tests/f6/sheet_method.py` (`evidence()` declares each sheet `SpecificationRow` with the kind's SI unit and the run policy's by-kind tolerance, so hand cases grade as today); new `scripts/vr_reference.py`, `benchmarks/vr/reference.json`, `tests/f6/test_vr3_specification_check.py` | SC-1 to SC-21 pass; `scripts/vr_reference.py --check` PASS; `compiler_sha256()` and every `model_version` pin unchanged; matrix 50 `VERIFIED`; F0 PASS; SC-18's measured value in the decisions file |

Stops (report, do not choose): F0 moves; a coverage row changes from `VERIFIED`; a test can pass only by widening
a tolerance; RP-11 finds a manifest member §2.2 does not class.

## 8. Expected effect on F0 and the coverage matrix

- **F0: unchanged on every measure.** The RC bundle set is v1-route; VR-2 and VR-3 touch only the v2 verifier; no
  M9 module is edited (M9). VR-1's v1 comparison runs inside M7's replays: the 0.3.0 bundles' result words equal
  their reruns' wherever the artifacts already match, so M7's verdicts, modes and integrity are expected unchanged.
  A move is a STOP.
- **Coverage matrix: the table bytes unchanged, 50 `VERIFIED`.** Measured (M3): every coverage pin's error is
  0.0, so each new `specification.<S>` row passes without a near-threshold flag; feed-amount pins are judged at
  the same 1e-9 mol/s as their policy row. Every producer report reconciles (the producer emits exactly the
  active points). A row that changes is reported and judged, never re-pinned.
- **v2 identities move by registration.** Every v2 certificate gains rows (`specification.*` per declared
  specification, `phase_admissibility.phase_report` per converged run), and the certificate is inside R0, so each
  v2 bundle's `artifact_r0_sha256` and `structural_sha256` move. The v2 route is not in v0.6.0 (triage §1), so no
  released hash moves; FB-04's and X08's pins are re-registered by SC-21's removal proof. `model_version` does
  not move.
- **The one case at risk is X08's `q_decanter`** (M5): its declared 1e-9 W is 4.29 ulps of the value. This host
  measures 0.0; any nonzero rounding of the pin on another leg is flagged near threshold, and 5 ulps or more fail.
  That would be a finding for the X08 registration, judged, not a re-pin (§9 Q3).

## 9. Open questions (each with a default; work proceeds on the default)

| # | Question | Kind | Default | Revisit cost |
| --- | --- | --- | --- | --- |
| Q1 | A `relative` tolerance without `scale`: relative to what? | needs the user's preference (scientific semantics) | the target's magnitude in SI, `|t|` (registered, not an iterate; unit-invariant, so `25 degC` and `298.15 K` give one tolerance). Option: refuse `specification_tolerance_unsupported`. No corpus revision declares `relative` (M4), so either changes no registered number | one branch in `specification_check.py`, SC-4 and SC-12 |
| Q2 | A derived target's actual | needs the user's preference | first order, `x[X] - r/J` (§4.2). Options: `x[X]` alone (leaves the X-form row's policy tolerance between the stream and the declared tolerance: about 3e-5 K at `ṁ c_p` = 0.03 W/K and 1e-6 W, the same false-verification class as V-1); refuse derived targets in the check (every derived case `UNVERIFIED`) | one function; SC-5, SC-18 |
| Q3 | Does X08's `q_decanter` pin converge bitwise on the other CI legs? | needs a fact: the merge's CI run (all four legs) | keep the declared 1e-9 W; a failing or flagged leg is reported to X08's owner | none in VR |
| Q4 | Compare the v1 manifest's configuration members too? | needs the user's preference | no in 0.7: the result words only (§2.3); their exposure is a producer inconsistency, and revision bundles already enforce the policy hashes | a list constant |
| Q5 | Report actual and target as certificate fields? | needs the user's preference | no: `value` = `e`, `reference` = `s`, the target in `reason`, the actual through the bundle. A new float field needs an ADR 0007 D2.3 floor, which changes the numerical policy table and so its id (D2.6) | an ADR, not VR |
| Q6 | A near-threshold allowance for `outcome`? | needs a fact: a registered case whose outcome flips across platforms | none: `outcome` is unconditional R0 (ADR 0007 D1), as v1's events already are | one class move in the partition |
| Q7 | The v1 route reads no declared tolerance (ADR 0016 D1.3; `verify/checks.py:443-482` judges kind tolerances) | needs the user's preference | a recorded limitation in 0.7; the same check on v1 in 0.8 | a v1 work order |

## 10. What this document does not establish

- It does not show that any published result (0.6 or earlier) is wrong: the v2 route is not in v0.6.0, and every
  registered v2 pin measures an error of exactly 0.0 (M3).
- M3 and M8 are measurements on one host (Linux x86-64). They are not cross-platform evidence and are not
  validation; the route assertions re-measure them, and SC-16 fails where they stop holding.
- The mutation controls (RP-2, RC-2 to RC-4, SC-9 to SC-12) are verifier and replay mutation tests. They do not
  show a producer emitting such a state.
- The derived-target error is first order. It is not a rigorous bound: near a phase boundary within the
  correction, or at a degenerate opening, it is not the stream's X (degenerate openings are refused).
- `specification.<S>` judges a declared criterion; it does not make the declared tolerance physically meaningful,
  and it does not touch the policy's row tolerances or scales.
- V-3's reconciliation accounts for report ids; it adds nothing to what the per-point phase checks establish about
  stability at the expected points.
- The v1 path keeps artifact-only comparison for callers without a rerun manifest, and its declared tolerances
  stay unread (Q7). The review's §1.4 (verifier scaling) is not addressed.
- No synthetic number here (SC-1 to SC-8) is a reference value for any benchmark; they are closed-form checks of
  the conversion and judging arithmetic only.
