# F6/F8 slice review (reviewer, LINE07-SL-20), 2026-11-30

Design lane, `reviewer`. Brief `docs/briefs/LINE07-SL-20.md` (main 452e3320); rules `docs/LINE07_RULES.md`. Worktree
`.claude/worktrees/f8`, `wp/F8` at 1e34b7b1 (contains `wp/F6` ab11af66). Ranges: F6 `64fa9c19..wp/F6` first-parent
without the wp/F4 and wp/F5 merges; F8 `wp/F6..wp/F8` first-parent without 17e314ae and 6a0c587b. Specification: ADR
0065 (D3, D5, D6, D15, D16, D17, Amendments 6 and 10), the slice note (D-S4 to D-S8, S-1 to S-8 with errata), the
route ruling (§0, §8.3, §9, §12).

**Run by the reviewer** (main `.venv`, `PYTHONPATH=src:.:scripts[:tests]`, scratch scripts outside the tree, nothing
committed but this file): `tests/test_v03_semantic_roles.py` (1 failed, 21 passed: A31 (a) only); `v2_admission` on
FB-04 variants; `run_v2_compiled` and `run_v2_compiled_session` on five off-nominal FB-04 variants; public
`LocalApplication.solve` on three variants; public `get_artifact` (bundle, certificate, state, evidence),
`get_job_result`, `inspect_structure`, `get_revision` on a public FB-04 job (all typed or OK); `configuration_sha256` of
FB-04 with one descriptive member changed. Not rerun: the slice harness, F0, the surface suites (the brief's facts:
`slice_e2e` PASS 8/8, F0 9/9, no served digest moved since c_17).

## Verdict

The slice's main path is faithful: the public `v2_compiled` dispatch opens only on the solve path, its request
members the route does not apply are refused at step 3a, its policy pairing is closed both ways, the bundle is v2 with
derived `extensions_used`, legacy routes and R0 are untouched (v1 bundles carry none of `R0_EXCLUDED`'s names), and
every served-digest move decomposes onto its base. Four defects let a v2-compiled run either certify something it did
not check or end `internal_error`, and the semantic-role conflict fails CI. They are small and local; none moves a
released byte.

## Findings (most severe first)

**F-1 must-fix (ruling 1).** `tests/test_v03_semantic_roles.py:325-334`: V03.A31 (a) fails on wp/F6 and wp/F8, so CI
fails. ADR 0065 D15's check is right; the registered assertion is restated (text under Ruling 1), and the test pins
each new site by AST as it pins `_unclassified`.

**F-2 must-fix.** `src/openflowsheet/units_v2/binding.py:119-131` (`_unbuilt`), consequence of D-S5 dropping the
lowering's list (`application/validation.py:537`): the compiler admits constructs the lowering refused and nothing on
the v2 route reads. Measured: FB-04 with `connections[S2].phase_assertion = {"phases": ["LIQUID"]}` (the outlet is
two-phase) is `compiled`, and public `solve` ends `completed`, `VERIFIED`. ADR 0064 D4 says a v2 `phase_assertion` is
checked at closure (`phase_regime_mismatch`); no v2 code implements it (`grep`), so the certificate vouches for an
assertion it never tested. Same for instance `references` and for `sections` (with any `schema`/`body`): both
`compiled`, both ignored. Fix: `_unbuilt` refuses `construct_unavailable(phase_assertion:<connection>, F5)` (the
lowering's own code), and `references:<instance>` and `section:<namespace>` the same way unless the design lane
rules them descriptive (then a test pins them inert, as A31 (b) pins roles). Test: FB-04 plus each construct is
refused at step 2, 0 jobs. Add a parity test so this cannot recur: every construct kind `lower._unclassified` and
`lower._structure` refuse is either refused by `admit` or listed as honoured by the route.

**F-3 must-fix.** `src/openflowsheet/std/machines.py:156-159` and `verify/v2_certificate.py:420-468`: `std.turbine`
accepts any `eta`, and the certificate does not check it. Measured: `eta = 1.5` (actual work 1.5 times the
isentropic, so s_out < s_in in an adiabatic expander) gives public `solve` `completed`, `VERIFIED`. The legacy unit
refuses it at build (`models/thermal/machines.py:282-287`, `efficiency_outside_interval`) and its verifier checks it
(`verify/thermal.py:596-615`, `bounds_and_domain.<unit>.efficiency`). ADR 0065 D17 requires `std.*` to be equivalent
to the legacy units, and D-S6 (7)'s list missed this check. Minimal fix: add `bounds_and_domain.<unit>.efficiency`
(value as v1's `outside`, tolerance 0) to `unit_checks`, which moves no std byte. The build-time refusal follows in
the next work order that moves std bytes (F6-WO5), with the registry move registered. Test: `eta` 1.5 and 0.0 give
`FAILED` at that check.

**F-4 must-fix.** Untyped ends on the public route, against §5.4 G-2 and S-8's addition ("no operation on a
v2-compiled job ends `internal_error`"). Measured: (a) a feed at `t_spec = 200 K` makes public `solve` end
`internal_error` ("the job runner raised DomainError"). `_start`'s `model.open` (`application/v2_compiled_run.py:483`)
raises `DomainError`, which `_refused_typed` (`application/revision_run.py:1040-1067`) does not map. (b) The turbine at
`p_spec = 1 Pa`: the solve fails to open `turbine#isen`, and then `render_phase_set(())`
(`v2_compiled_run.py:675`) raises `ValueError` ("a phase set holds at least one phase"). The run should have written
its bundle with outcome and grade, or ended typed. Fix: map `DomainError` in `_refused_typed` to its message's code,
as v1 reports a domain refusal. Write an unopened point's phase set as absent (or refuse typed) instead of
rendering `()`. Test: both variants through public `solve`, a typed end, no `internal_error`. The other probes ended
correctly: `p_spec` 4 MPa gave `CONVERGED`, `FAILED` (`p_out`), and a 400 K feed gave `CONVERGED`, `FAILED` (inlet
LIQUID).

**F-5 must-fix (card item; ruling 3).** SL-19b F-1 ships a second IAPWS-derived file (`PACKAGED`, `resources.py:67-70`).
S05 §16.2 A26 (a) (`docs/derivations/S05-IAPWS95-spec.md:775-778`) exists so that "nothing placed beside F later"
ships without a decision, and shipping F itself was the user's ship decision (R-616). The merge card must carry the
user's sign-off for distributing `benchmarks/s05/components.yaml`, and the assertion is restated by the design lane
(text under Ruling 3).

**F-6 should-fix, needs a decision.** `src/openflowsheet/compile/structure_v2.py:126-162`: the v2 `configuration`
source keeps every member that ADR 0065 D3 does not list as dropped. So descriptive members enter `model_version`.
Measured on FB-04: `configuration_sha256` prefix 31a6aa2ba65f; with the turbine's `semantic_role` set to `other` it is
56fd3ea8abec, and with one connection `notes` 9e13009c04fd. The ADR's own principle is v1's rule ("what selects rows
or ids"), and v1's `configuration_sha256` (`models/revision_flowsheet.py:1042-1066`) is a whitelist without roles.
ADR 0054's identity line ("no ... ProblemSpec ... moves") does not hold on v2. I would amend D3 (Proposed) to drop
`semantic_role`, `notes`, `description` of instances and connections, and `sections` bodies, before 0.7.0 makes v2
identity released (one FB-04 `model_version` move, registered). The alternative is to restate ADR 0054's identity
line for v2.

**F-7 should-fix, needs a decision.** `src/openflowsheet/orchestrator/policies.py:201-202`: on `v2_compiled`,
`route_admits` asks only for contract v3 and `energy_check`. A project policy that sets `initializer_chain`,
`max_property_calls`, `recycle`, `derivative_path` or `linear_solver` is admitted, and the route reads none of them
(`grep` over `phase/`, `orchestrator/phase_contract.py`, `region.py`, `v2_compiled_run.py`). Step 3a refuses the body's
`max_property_calls` ("it meters no property calls"), but it admits the same budget inside the policy, and the bundle
records it as applied. I would refuse at step 4 any such member that differs from `F6_COMPILED_V1`'s value
(`policy_unsupported_on_route`, detail naming the member).

**F-8 should-fix.** `application/v2_compiled_run.py:233-236` (DECISION F8-SL18e-7): `flash:multicomponent, F5-WO2` is
true by §12.1 only if `std/machines.py:193-196`'s `ValueError` is lifted together with the guard; otherwise F5-WO2
turns this typed refusal into `internal_error`. Register the coupling in F5-WO2's brief, and add a test that fails if
the guard goes while the turbine still raises. Ruling S2-4's row id belongs in that same work order.

**F-9 note.** `application/revision_run.py:989, 1026`: D8's write-side cross-checks are `assert`s. They vanish under
`python -O`, and when they fire they end `internal_error`. A named exception would keep the check under `-O`.

**F-10 note (verification quality).** On FB-04, D-S6 (4)'s turbine residual is row `mch_energy`
(`std/machines.py:180-181`) with its sign flipped. Its only independent content is τ_E. Mutation 4
(`tests/f6/test_fb04_verified.py:270`) moves W in x, so checks (1) and (4) fail together, and nothing shows (4) is
independent. The `energy_check.py` docstring ("Ḣ evaluated on the verifier's fresh composition") is not what an
`h_mass` run does (Ḣ = ṁ·x[h]). The overall balance will carry content once there are two units. Fix the docstring.

**F-11 note.** S-4's validation-entry clause is vacuous on FB-04: `entries_read` and the evidence entries are both
empty (SL19-6). Record it as a limitation; its real-run form needs a record with a validity box (F4-WO5's
`cubic.pr-v1`).

**F-12 note (widening).** `_start` (`v2_compiled_run.py:477-495`) and `unit_checks` (`v2_certificate.py:423`) dispatch
on model-id strings. A non-cyclic flowsheet with any other unit would refuse `initializer:cycle`, a false code.
`material_checks` (`v2_certificate.py:258-276`) aligns components by the index of `inlets[0]`. F6-WO5 should replace
all three with manifest-driven code.

**F-13 note.** The verifier's own labels (check 5) and the fresh signature (check 2) come from `MaterialModel.open`, so
from `phase.flash`, the same code the solver used. Check (2)'s signature equality cannot catch a flash defect; check
(5)'s fugacity test is the independent part.

**F-14 note.** `resources.py` lies in `COMPILER_MODULES` and in the composed methods' implementation sets, so adding a
packaged file moves every v2 `model_version` (SL-19b's F-1). Needs a decision before 0.7.0: keep it, or hash
`PACKAGED` out of the closure.

**F-15 note.** L40's tail ("every ComponentRecord is synthetic (SYN-001) or one of M01's five real C1 records",
`messages/catalogue/limitations.yaml:348-349`) has been false since 0.3.0 (Wilson's `s10/records.yaml`,
`synthetic: false`), and it is now false for the water record too. Correct it in the same re-sync as SL19b-2.

## The brief's specific questions

- **Public dispatch and typed ends.** `select_solve_route` is called only by admission step 3, the runner's
  `resolve` and `job_service._resolution`. `bind_route("v2_compiled")` re-judges the document. G13 is plausible by
  construction. The exception map covers four types, and F-4 lists two more types that reach `internal_error`. Public
  `get_artifact` (four kinds), `get_job_result`, `inspect_structure` and `get_revision` on a v2 job: typed or OK.
- **`_dormant_refusal` against D6.** Correct for the slice. Before `model.open`, it applies D7's exact,
  signed-zero-normalised dormancy test (`units_v2/forms.py:49`) to the feed's declared forms, and §12.2's argument
  that the feed branch is enough holds for the slice's three units. `phase/contract.py:520` stays as the backstop.
  W4b should move the dormancy test into the point-evaluation layer, so that no caller can evaluate a dormant point.
- **Energy check and certificate.** τ_E is ADR 0063 D6's formula, from the policy's `energy_check`, never defaulted
  (S3-4). The overall boundary cancels internal connections correctly. A check that cannot run grades `UNVERIFIED`.
  Gaps: F-3 and F-10.
- **Wheel step (D-S8), S-4, S-6.** Sound: the wheel is built from a `git archive` with `pip wheel --no-deps`,
  installed with `--target <work>/site`, checked by the `__file__` assertion, run from `<work>/cwd`, with S-5 in both
  directions. It caught the F-1 packaging defect it was built to catch. SL19-3 (T and beta from a bitwise-checked
  worker re-solve), SL19-4, SL19-6 to -9: accepted. SL19-5: ruling 2.
- **Served-digest and pin registrations.** D_15 to D_16 to D_17 decompose through `without_f6` and `without_f8_route`,
  with tool-level assertions (`tests/test_t08_w2_surface_digest.py`). The catalogue re-pins (WO2-4, S3-2, SL19b-2),
  the registry moves (WO2-1, S18a, SL-18c, SL-19b) and G3's structure pin (740fca01) are each registered with old and
  new values. FB-04's `artifact_r0_sha256` is pinned (`tests/test_f8_v2_route.py:363`). Its `model_version` and
  `structural_sha256` are not, so a move of the unit rows is caught only by a work order's hand measurement (note).

## Rulings

1. **A31 (a) against ADR 0065 D15: D15 is right; restate the assertion and change the test.** The rule is ADR 0054
   D2's descriptiveness (no solver or verifier code reads the role), not literal absence. Add one line to ADR 0065
   D15 (Proposed), as F2-R1 did through ADR 0062 D12 (c): "V03.A31 is restated (SL-20): (a) under
   `src/openflowsheet/` the text `semantic_role` occurs only in `revision_v2/lower.py` inside `_unclassified` (F2-R1);
   in `units_v2/admission.py`, whose one read of an instance's role is `role_refusal`'s test
   `role == OTHER_ROLE or role in manifest["semantic_roles"]`, returning `semantic_role_mismatch(<instance>)` or
   `None`; in `units_v2/binding.py`, one call of `role_refusal` in `admit`; and as a declared name never read from an
   instance (the manifest member `semantic_roles` in `units_v2/manifest.py` and `std/*.py`, the F1 kind in
   `registry/descriptor.py` and `units_v2/manifest.py`). No file under `compile/`, `numerics/`, `phase/`, `material/`,
   `orchestrator/`, `verify/` or `run/` contains it. (b) unchanged. (c) FB-04 with every role set to `other`:
   `v2_admission` is `compiled`, and the run's `artifact_r0_sha256` and every `state_sha256` equal the original's
   (and `model_version` once F-6 is decided that way)." This must be closed before any push.
2. **SL19-5: acceptable for the slice exit, with an erratum and a limitation; the owner is F4.** S-2 needs a public
   run, and S-6's criterion is about replay, so S-6 may drive its write half through `run_v2_compiled_session`.
   S-6 gets the erratum line "the write half runs on the route's own function; a project-registered record does not
   validate on the public route in the slice (SL19-5)", and the F8 manifest lists it under `limitations`. Owner: F4,
   the alternative F2 WO6b-4 recorded: `units_v2.binding.validation_context(revision, records=<project stack>)`,
   passed from admission and the runner. Default: in 0.7 (F4 is a 0.7 package), before REL070, because a public v2
   route that runs only installation records is a stated limitation, not a feature.
3. **SL19b-3: confirmed.** Attributed data by R-617, its rights carrying IAPWS's condition. **SL19b-4: the content is
   confirmed** (an exact set, one file entry, not a relaxation), but a build-lane edit of a registered assertion is
   not valid on its own. Restated text, for S05 §16.2's A26 row: "(a) F and `benchmarks/s05/components.yaml` (the
   basis's water record, LINE07-SL-19b) are entries of `PACKAGED`, each a file entry; no other path below
   `benchmarks/s05` is an entry or in `DIRECTORIES`." The rationale line gains "each further file needs a ship
   decision", and the user's sign-off goes on the merge card (F-5).
4. **SL19b-2: adopted** (L40 must not be false, R-617). Correct its tail in the same re-sync (F-15). **F-3 (`inspect`
   guarded, not refused): adopted.** `inspect` already read v2 bundles. A missing optional member is not an unbuilt
   construct, so §12.1 does not apply, and refusing a working read would be the regression.
5. **F8-SL18e-4 adopted** (one accessor; v1 bundles never read the stack). **-5 adopted** (a material-model refusal is
   typed and carries its own code). **-6 adopted**: the kinds depend on the compiled revision, so the refusal belongs
   at run time, with what is missing in `detail`. **-7 adopted for the slice** (it moves no std byte), with F-8's
   coupling registered.
6. **Items batched to SL-20** (`docs/LINE07_DECISIONS.md`):
   - :342 WO1-1 to WO1-7: adopted. WO1-4 is superseded by SL-18a's switch (acf63f3b). WO1-7's m05 addenda pin is
     amended as recorded.
   - :347 the 18 role descriptions: adopted as written (neutral, from ADR 0054 and ADR 0062 D11; no code reads them).
   - :479 WO2-1 to WO2-4: adopted (`units.json` as a fifth table; `params.side` only with declared `sides`; the
     additive `side` param).
   - :527 the reading of Amendment 10 (a third `oneOf` member, no `unit_version`, first failing side,
     `params.side`): adopted.
   - :600 S15a-4: adopted, catalogue unchanged until a caller needs `args`. S15a-5: adopted; add a line note to
     Amendment 6's D4 row. S15a-6: the default stands for the slice, and F6-WO5 admits the scale-only rows (`mol/h`,
     `kmol/h`, which need no molar mass) on `{variable}` amounts.
   - :649 S2-1: done in SL-18a/a2, adopted. S2-3: adopted for the slice; F6-WO7 derives Q or W from a declared
     energy kind, not from the port name. S2-4: use D4's index rendering, `mole[<component>]`, for C = 1 too, in
     F-8's work order and before 0.7.0, so released v2 identity never moves for it.
   - :664 WO4-4's E-F8-7 reading: adopted. The evidence is outside R0 by ADR 0067 D6; a rewritten bundle replaying
     `MATCH` is the stated limitation.
   - :686 S3-5 to S3-10: adopted. For S3-5, see F-14's coupling.
   - :729 A10-1 and A10-3: adopted (D11's member-per-form pattern; D5's first failing side).
   - :745 ruling S18a-Q1 (composed methods provide `conn:mat-v1`): adopted. ADR 0060 D5 :197-200 demands it, and it
     moves no released byte.
   - :761 the 120 rows now refused at D5 step 2 instead of step 1: adopted (no verdict flips; it follows from D5's
     step order).
   - :842 the specifier question (molar mass as a validation entry): no change. A validation entry is a validity box,
     and a constant has none; see F-11.
   - :880 c1's witness and `on_usage`: adopted. SL18c-2's widened branch (an unregistered model mapped to
     `v2_unit:<model>, F6-WO5`) is false by §12.1 but unreachable on the public route, because F2 refuses first.
     Make it an assertion when convenient.

Not examined: `units_v2/compile.py`, `points.py`, `manifest.py`'s rule set and E-F6-2/E-F6-3's fixtures in depth;
`run/evidence.py` beyond R0 exclusion; the coverage-matrix script; F4's and F5's merged work (their own reviews).

F6 and F8 slice parts ready for the milestone: yes after must-fixes
