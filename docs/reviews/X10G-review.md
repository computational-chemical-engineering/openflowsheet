# X10G review (design lane, `reviewer`, one pass)

Scope: `git diff 14b6d69c..705d2ad9` on wp/X10G. Authority: ADR 0065 Amendment 8, `docs/derivations/X10G-registration.md`
sections 2, 5.3, 6, 7, 9, 13; `docs/X10G_DECISIONS.md`. Date 2026-12-17.

**X10G review: 0 must-fix** (3 should-fix, 8 notes).

## What I ran (at 705d2ad9, TR09, thread pins set)

- `tests/test_perf2_reconstruct.py tests/test_f8_v2_route.py tests/f6/test_too_few_components.py tests/f6/test_structure_v2.py
  tests/test_f1_builtin_identity.py`: 80 passed, 8 skipped (all 8 "pack absent: proof not reproduced here"; the
  `X10G_MOVED`, `PRIOR_REGISTRY_PIN`/`P0_SNAPSHOT_SHA256` and compiler-pin tests ran and passed after the E0 merge).
- Surface suites: not run. The job was queued behind X09-WO5's 12-core job (host full), and I withdrew it. See N7.
- Committed table, base 14b6d69c vs head: 132 = 132 keys, 0 rows differ in (`admitted`, `refusal`, `case`).
  **Admitted-triple delta: none.** No built-in unit declares `min_components`, so step 0b is inert on every
  built-in pair today; it first bites when W3's `std.conversion_reactor` (min 2) lands (2 rows, section 5.4).
- `codehealth diff --base 14b6d69c --head HEAD`: DIFF PASS, 2 touched files, 12.00 -> 12.00.

## Answers to the brief

1. **Admission.** `capability.py:75-87`: step 0b runs inside `_coverage_refusal` after 0a, after step 0 and before
   step 1, as Amendment 8 (1) says. It refuses only on `coverage` a mapping, `max_components` not `None`, and
   `min_components` (default 1) > `max_components`; nothing else changes. Defaults are as amended (min 1,
   max unbounded); neither refuses a valid built-in pair. The gap is on the method side (S1, N2).
2. **Classifier.** `predict` (`coverage_matrix.py:228-295`) derives each class from descriptor facts in admission's
   order and is compared with `admit_sides` at every row (C4). It encodes no counts; counts are pinned only in C13's
   test, and C14 reads the independent `x10g_reference.py`, which never calls `admit`. M1, M2, M4, M5, M6 test what
   section 7 says they test. M3 is right in effect, but its docstring is stale (N3).
3. **Re-pins.** Each move traces to its named cause: (a) `max_components` gives registry, `tables.sha256` methods,
   two descriptors, `data_lock`, the perf2 registry/P0 pins and the fixtures; (c) `capability.py` in
   `COMPILER_MODULES` gives the compiler pin; (a+b+c) through `model_version` give the certificate digests. The
   catalogue digest moves by the new code (Amendment 8 (4)). No number or reason is re-pinned: `HARVEST_SIZE` is a
   count from the new manifest, and `distribution_version` is a masked volatile member (WO3-3). Cause (b) is
   avoidable (N1).
4. **Manifest.** Status `tested` at 58875472 is supported. `X10g` is correct: the pattern at
   `schemas/evidence-manifest.schema.json:23` admits only a lower-case suffix, as X10a to X10c use. Small
   overstatements: N7.

## Should-fix

**S1. `max_components` is unvalidated on a v2 method payload; a bad value crashes `admit` or refuses everything.**
`src/openflowsheet/registry/capability.py:84-85`. The v2 property-method payload is `{"type": "object"}`
(`extension-descriptor.schema.json:246`); only legacy payloads are closed. So a plugin method declaring
`max_components: "1"` makes `admit` raise `TypeError` (`int > str`) for every unit with a `coverage` block. That is
an untyped exception from public admission, where a typed refusal belongs. Declaring `0` gives every such unit
`too_few_components`, and `true` behaves as 1. Minimal fix: validate `max_components` as an integer >= 1 at
registration (refuse `extension_invalid(<entry point>, /payload/max_components)`), the same way the manifest schema
does for `min_components`. No built-in byte moves.

**S2. The ordering test cannot fail.** `tests/f6/test_too_few_components.py:77-83`. `std.pump` with
`min_components: 2` on `composed.pr-c1-v1` is refused `liquid_components_excluded`. pr-c1 declares no
`max_components`, though, so step 0b could never refuse there, and swapping 0a and 0b still passes. This is the only
test that claims the ordering the brief asks about. Minimal fix: give the test method `max_components: 1` (a
`replace` of pr-c1's descriptor) so both steps would refuse, then assert the 0a code.

**S3. "built_as ... counterpart built" claims more than C8 checks** (needs a decision). `scripts/coverage_matrix.py:50-51`
docstring against `:347-355`. C8 checks only that M' provides `conn:mat-v1` and that the row (U, M', D) exists,
which is section 7's letter. Five `built_as` rows point at a counterpart row that is not built:

| unit | legacy method | counterpart row (`composed.pr-c1-v1`) |
| --- | --- | --- |
| `std.pump`, `std.flash`, `std.decanter` | `pr-c1-v1` | `not_meaningful` |
| `std.compressor`, `std.turbine` | `pr-c1-v1` | `limitation` (`vocab:s:1`) |

At 0.7.0, `iapws95-v1` and `coolprop-heos-v1` at the conversion reactor join them. Nothing is hidden: the
counterpart's refusal is stated or physical. But a reader of the table takes `built_as` to mean "this pair runs under
M'". I would keep the classes and counts, and change the docstring to "counterpart registered with `conn:mat-v1`,
its row present". I would also add a line to registration section 12: `built_as` says nothing about the
counterpart row's class. The alternative, a legacy row taking its counterpart's class, moves the C13 counts and
needs a design-lane ruling.

## Notes

- **N1.** Cause (b) is a docstring-only edit in a hashed module. `src/openflowsheet/units_v2/manifest.py:25-28` adds
  5 docstring lines. That moves the unit source rows (feed, sink, turbine) and, through them, `model_version` and the
  certificate digests. Ruling S1-R2 attributes this to "Amendment 8 (2), `min_components`", but WO3-1 itself says
  `manifest.py` needs no rule (the schema carries it). The move is legal under the pre-1.0 policy and correctly
  registered. Keep prose out of hashed modules next time.
- **N2.** C10 forbids correct future declarations. `scripts/coverage_matrix.py:212-224` holds C10's "no other method
  declares it", and the max default is unbounded. Together they mean a future native (non-`Delegate`)
  single-substance method cannot declare `max_components: 1` without failing C10. It would be admitted for the
  conversion reactor and fail at case time, a C6 miss instead of `not_meaningful`. Needs a decision when such a
  method is registered. I would loosen C10 to "single-record delegates declare 1; any other declaration is an
  integer >= 1".
- **N3.** M3's docstring is stale. `tests/f6/test_coverage_ci.py:337` says the `coverage` block is one "which only
  step 0a reads". Since WO3, step 0b reads it too, so M3 now drops both steps (equivalent at the base). No mutation
  targets step 0b in the matrix: it is inert at the base. C4 starts guarding it when the reactor lands;
  `test_too_few_components.py` covers it directly.
- **N4.** C1 is consistent by construction. `scripts/coverage_matrix.py:324-330` computes `expected` from the same
  `_v2_native`/`accepted_definitions` as `verdict_rows`. The 132 is pinned only by C13's test, which is adequate.
- **N5.** A `ZeroDivisionError` escapes the C11 handler. `scripts/coverage_matrix.py:877`: a sub-entry reaction
  with `q = 0` or all-zero coefficients raises `ZeroDivisionError` at `:917`. That is not in the caught
  `(KeyError, TypeError, ValueError)`, so `--check` crashes instead of naming a C11 problem. Add it to the tuple.
- **N6.** Sided units. `units_v2/admission.py:79-88` applies the unit-level `coverage.min_components` to every
  side's method, and only `capability_missing` gains `params.side`, so a `too_few_components` on a side does not name
  it. No sided unit declares `coverage` today. This matters for a reactor with a pure-water utility side.
- **N7.** Small manifest overstatements. The `--check` command's text says "X10G.C1-C15 judged by it", but C13-C15
  are tests, judged by the `tests/f6` command that is also listed. `requirements` is `[]` although R-1096..R-1099
  exist (E0 precedent; harmless). The surface suites are not listed at the manifest commit (2545 ran at e0509e0f,
  before WO3r and the E0 merge). The pins that WO3r moved do hold at the head (my run above). A surface run at 705d2ad9
  belongs in the merge CI anyway.
- **N8.** Size outside codehealth. codehealth covers `src/` only. `scripts/coverage_matrix.py` grew from 633 to
  1041 lines, unmeasured; its longest function is `case_revision`, 83 lines. Not a rise under DECISION LINE07-CH-1.

## Not examined

The internals of `x10g_reference.py` (I checked only its independence from `admit` and the generator);
`tests/f6/test_coverage_bases_units.py`; the docs-site refusals page; the `support_envelope.yaml` rows; WO3r's
bitwise proof itself (taken from the decisions log; my pin run confirms only that the re-pinned values hold at the
head).
