# CH07 review: the 0.7 code-health paydown (G-END-R)

**Reviewed:** `git diff 3ccd3874..12317999` on `wp/CH07` (last src commit 3cf79146), the five restructured modules
and the three new ones, against `docs/design/CH07-split-plan.md` sections 2 and 4 (5 and 6 by grep) and the
DECISION/RULE/FINDING/NOTE entries of `docs/CH07_DECISIONS.md`. **Reviewer:** design lane (`reviewer`), 2026-12-20.
Brief: `docs/briefs/LINE07-CH07-R.md`.

**Method.** `git diff --color-moved=zebra --color-moved-ws=allow-indentation-change` over the whole `src` diff,
filtered to the lines git does not mark as moved (about 3,200 of 6,700 changed lines), then read. Where a hazard
of plan 2.5 could hide, base and head were read side by side: `_newton` and its line search, `implicit_rows`,
`_rachford_rice` and its four exits, `solve_set`, `_tp`, `_bracketed`, `_spec_flash`/`_spec_bracket`, `_merge` and
`_collapsed` against `_near`, the union join against `_joined`/`_matched`, the saturation refusal, `phase_check`
and `_many` against `_framed`/`_claimed`, `compiled_checks` (the `self.*` writes and early returns),
`_evaluate_face`, `_evaluate_native`, `open_claimed`, `_Run.screen`, `_Run.blocked`, `solve`'s record and result,
`_topology`, `_start`, `_unit_code_start`. Seams: every `setattr`/attribute patch in `tests`, `scripts`,
`benchmarks` and `docs/derivations/scripts` on a moved or re-signed name. **Run:** targeted pytest runs on the head
worktree (thread pins, `PYTHONPATH=src`, serial: the main `.venv` has no xdist), with a 40-line
`sys.monitoring` line recorder as a `-p` plugin (no coverage package is installed), and an AST report of the
statements of every function new at head that no test reached. Runs: the limiting-case set of item 3 plus
`tests/f5/test_rachford_rice.py`, 321 passed; then `tests/f5` 688 passed (1 skipped, 13 xfailed), `tests/w3`,
`tests/x08`, `tests/prisma` 472 passed (1 xfailed), `tests/f6` in two shards 250 + 401 passed (2 skipped, 1
xfailed), `tests/f4` 149 passed; 2281 passed, 0 failed. Logs `~/.cache/line07/ch07r-c{1..5}.log`; the plugin and
report script were scratch files, not committed. Results under "Limiting cases".

## Verdict

**Approve; no must-fix.** I found no behaviour or identity change that the tests would miss. Every non-moved line I
read is a call-site rewrite, a context-object read of the same object, or a helper boundary that keeps the order of
effects, the `try`/`with` extents, the `for ... else` exits and the raise forms of the base. The one deviation from
plan 2.1's letter (an exception's suppressed `__context__`, N1) has no reader. Three should-fix items, all small,
none in a hashed module: S1 a module boundary, S2 a stale script, S3 a log line. The three questions of item 4 are ruled below.

## Must-fix

None.

## Should-fix

**S1. `verify/phase_check_reads.py` depends on its parent's private type.** `phase_check_reads.py:22` imports
`_Frame` from `verify.phase_check` under `TYPE_CHECKING`, and `_active_reads` (:180) and `_worst` (:205) take a
`_Frame`. The three helpers DECISION CH07-PC-1 moved there (`_active_reads`, `_worst`, `_normalised`) went to bring
`phase_check.py` from 1020 to 975 NLOC; `_worst` is the C > 1 equilibrium criterion, not a read. The leaf module
now has a type-level edge back to its parent, so the boundary is "what does not import phase_check at run time"
rather than a responsibility. Fix: move the `_Frame` dataclass (`phase_check.py:646`, data only, no strings) into
`phase_check_reads.py` and import it back into `phase_check.py` beside the helpers; drop `_Frame` from the
`TYPE_CHECKING` import. `_framed` stays. `phase_check.py` is not hashed: no pin moves; `test_phase_check_c1` covers
the import rule. One commit.

**S2. `scripts/rr1/probe.py` was left on the old names.** Lines 61, 65 (`mp._rr_newton`) and 87, 96
(`mp._rr_direction`, read and then patched) raise `AttributeError` since the RR move (multiphase binds only
`_rachford_rice` and `_RRNotConvergedError` now). DECISION CH07-M1-3 left it because no test runs it. It fails
loudly, not silently, so this is hygiene: retarget the four lines to `rachford_rice` as `record.py` and
`record_b.py` were, or delete the one-off probe. (`capture_fix.py:45`, `table.py:30` and `record*.py` patch or call
`mp._rachford_rice`, which multiphase still binds and `_substitution` still looks up: correct.)

**S3. Record the margin multiphase's `large_file` rests on** (ruling (a) below): one line in
`docs/CH07_DECISIONS.md`, and the standing rule that a threshold is not met by adding `# fmt: skip` to a hashed
module.

## Notes (no action needed for the merge)

- **N1. `_pure_beta`'s refusal chain** (`phase/multiphase.py:2352-2353`). The base raised the `saturation_absent`
  `FlashRefusedError` from `_sat_start`/`_unsaturated`, outside any handler, so its `__context__` was `None`. Head
  raises it inside `except _SaturationRefusedError` with `from None`: `__cause__` is `None` and the printed
  traceback is the same, but `__context__` now holds the suppressed kernel exception. Plan 2.1 lists "chaining";
  nothing in `src` reads `__context__` (the one chain reader, `studies/nlp/verification.py:283`, reads
  `__cause__`). Leave it; if exactness is wanted, bind the refusal in the handler and raise after it.
- **N2.** `_saturation_or_none` (`multiphase.py:2333`) keeps the base's `code != "saturation_absent"` re-raise, now
  unreachable (the kernel's exception carries only that code). Harmless.
- **N3.** `_line_search` returns the 7-tuple `_Trial` (`multiphase.py:971`), unpacked positionally at :1064; `r`/`jac`
  (both arrays) and `gibbs`/`norm2` (both floats) could be swapped without mypy noticing. A private `NamedTuple`, as
  VC's `_OpenedRows`, at the next hashed touch of multiphase.
- **N4.** `_final` (`phase/contract.py:1108`, :1129) reads `result.counters` where `solve` returned its own
  `counters`. Equal by the invariant DECISION CH07-VR-1 states (`counters = result.counters`; the settle `replace`
  copies the field). A later edit that rebinds `counters` in `solve` would diverge silently; passing `counters`
  explicitly would make the invariant unnecessary.
- **N5. Bundles that exist for the parameter count.** Most context objects are real: `_Layout` (D10) removes the
  duplicated layout of `_newton` and `implicit_rows`; `_FixedSet`/`_Implicit` hold one call's invariants; `_Frame`
  removes `_many`/`_claimed`'s duplicated checks (dup lines 40 -> 16); `_SpecCase`/`_TCase` replace the `tp`/`at`
  closures as plan 4.2 asked. Pure parameter bundles: `_Closing` (`multiphase.py:2638`, five unrelated fields built
  right before each of three `_closure` calls), `_Sourcing` (`verify/v2_certificate.py:346`), `_TwoPhase`
  (`material/model.py:444`, frozen but carrying the call's output containers), `_Building`
  (`application/v2_compiled_run.py:550`, unpacked into the old local names so the body moves verbatim). Acceptable
  under the verbatim and ceiling rules; none worth a hashed re-pin on its own.
- **N6.** `_point_row` (`v2_certificate.py:654`) returns a tagged `int | None` (`None` refused, `0` signatures
  differ). Correct (a real zero-float comparison adds 0 either way), documented in VC-1.
- **N7. Names reused across modules:** `_face_fields` (multiphase's implicit rows; model.py's `phase_outputs`),
  `_route_energy` (a module function of `v2_compiled_run.py` assigned to `V2Problem._route_energy`, and a
  `_Verifier` method), `_near` (multiphase; phase_check). Readable in place; worth avoiding in new code.

## Rulings on the three named questions (item 4)

**(a) CH07-M2-NOTE-1, `# fmt: skip` 14 -> 17 (16 after MM): packing, tolerated.** It is line-count packing: the six
signatures and the `FaceFlash(...)` call CH07 packed (`multiphase.py:1841, 1996, 2166, 2468, 2652, 2678`) save
41 physical lines (measured: ruff-formatting those six alone takes the file from 2729 to 2770 lines), and
multiphase's 1981 NLOC is under the 2000 `huge_file` ceiling only by them. So the `huge_file -> large_file` result
is a formatting effect, not structure. I tolerate it: it is not a debt marker and `strict` does not bar it, the
idiom predates CH07 (18 markers in multiphase at base; 16 there and 4 moved into `pure_saturation.py` at head), the
cognitive total of the module set fell (931 -> 837 at M1, 676 -> 632 at M2), and unpacking now would cost a hashed
re-pin for no change in code. Conditions (S3): log the 41-line margin; no further `# fmt: skip` in a hashed module
to meet a threshold. The next multiphase growth either takes `huge_file` or pays it with a real split, and a real
split needs seam retargets first (`_tp`, `_union_solve`, `_union_test`, `_one_phase`, `_closure_within_tau_beta`
are looked up in multiphase's namespace, so their callers cannot leave it without retargeting the tests and the
PERF harness).

**(b) DECISION CH07-VR-1, `_attempt_record` with 8 parameters: fine.** Each parameter is a distinct field source of
`AttemptRecord` (`contract.py:1079`), there is one call site, and the function has one job (the record of one
attempt). A bundle would rename the same eight values and add a type; the rejected tuple would hide them. It is
not a one-call wrapper written for the metric: it moves a 15-line constructor out of a 115-line loop. Keep it. (Its
sibling `_final` is N4.)

**(c) FINDING CH07-MM-IMPL, a comment edit moved `implementation_sha256`: acceptable; not a defect.** The identity
scheme hashes source bytes by design (`COMPILER_MODULES`, `self_sha256`). That is conservative: a comment edit
moves pins, but no semantic change can be missed. One consistent old -> new pair, exact keys stay exact within a
run, no numerics, F0 unmoved, precedent PRISMA-FIX2. A comment-insensitive hash (for example `tokenize` with
`COMMENT` tokens dropped) would remove this class of move, but the normaliser would itself become an identity input,
and switching schemes moves every pin once; that belongs to the 0.9 identity rehearsal, if anywhere. Log it there as
an idea, not as a defect. The process lesson stands as CH07 applied it: a comment edit to a hashed file rides with
a work order that re-pins anyway.

## Seams (item 2)

Every patched or wrapped name still resolves to the object that does the work: `_bracketed` keeps its signature
and positional call (`stab1_census.py` reads `arguments[6]`, `[8]`); `_tp`, `solve_set`, `_closure_within_tau_beta`,
`_at`, `_union_solve`, `_union_test`, `_one_phase`, `_pure_spec`, `_EARLY_UNION`, `_PURE_SATURATION` are still
looked up as multiphase globals by every caller (the moved callers are in multiphase); `_rr_direction` is patched
on `rachford_rice` (`test_rr_stop.py:136,146,155`, `record*.py`), where `_rachford_rice` looks it up;
`mp._rachford_rice` patches (`test_rr_stop.py:422,438,487`, `record*.py`) still reach `_substitution`;
`MaterialModel._flash` is still called directly by `open`, `settle`, `discover` only (the PERF `via`);
`_incipient_rows` (patched with `*a, **k`) and `implicit_rows` (indexed positionally by
`test_w3s1_beta_point.py`) are called as before; `phase_check._many` keeps its signature for `stab1_census.py`;
`vs1_counts.py` only counts `_spec_bracket` calls, which are unchanged in number. The one stale seam is S2.
`_early_union`'s test caller was retargeted under CH07-M2-RULE-1 (`test_fl1_early_union.py`, call form only; the
`"point"` placeholder is not read by `_early_union`, `_early_code`, `_extra_slot` or `_union_amounts`).

## Limiting cases (item 3)

All confirmed exercised after the moves (runs as listed under Method):

- **C = 1** (`test_phase_check_c1.py`): `phase_check`'s C = 1 path runs through `_one_rows`, `_askers` (root and
  protocol routes; the `_models` route at `phase_check.py:332` only in the broad run), `_ask_active`, `_one_refused`
  (every statement), `_one_equality_row` and `_one_spec_row`; the import rule now runs over both modules and its
  subprocess check imports both.
- **Incipient slot**: the verifier's β-edge rows (`test_w3s1_beta_rows.py`) reach `_many_stability` and
  `_saturation_many`; `_newton`'s Σ W = 1 row (`_spec_row`, `multiphase.py:898-901`) runs in the limiting set;
  `implicit_rows`' incipient columns (`_implicit_balance` :1213-1216, `_implicit_spec` :1235-1238) run in the
  broad set only (f6, w3).
- **RR stop rule and pass order with π > S** (`test_rr_stop.py`): `_rr_final`'s return and refusal, `_rr_refused`,
  `_rr_objective`; the three `_rr_direction` patches reach the name `_rachford_rice` looks up. Not reached by any
  run: `_rr_search`'s `return None` (`rachford_rice.py:124`, the former `for ... else`, "line search exhausted")
  and `_rr_limit`'s `limit = 1.0` for a flat step with no negative component (:98). Both read equal to the base
  text (above).
- **TV/TBETA rows**: `_tv_row` and `_beta_row` (`multiphase.py:910`, :923) are not reached by the limiting set;
  every statement of both runs in the broad set (f5, w3). `_spec_attempt` 16 of 23 statements.
- **X09 pure route on and off**: `_PURE_SATURATION` is patched off in `test_x09_out_of_box.py` and
  `test_x09_pure.py` and patched by `_one_phase` in `test_x09_route.py:520`; both branches of `_pure`'s gate
  (:2260-2261) run; `saturation_absent` is translated on both routes (`_saturation_or_none` :2335 sets `None`;
  `_pure_beta`'s raise :2353 runs; `_sat_start`'s `_absent` at `pure_saturation.py:136` runs, `_unsaturated`'s
  at :174 does not).
- **Early union on and off**: `_EARLY_UNION` is patched in `test_fl1_early_union.py:845,899`; `_t_early` runs
  every statement; `_early_union` is reached through the retargeted `_attempt`.

New helpers overall: 152 functions are new at head; 99 have every statement reached, 53 have at least one that no
run reached. Of those, the branches that matter are refusals or rare exits: the two RR lines above; `_Run.blocked`'s
steps (`_leaving`, `_outlet`, `_restart_point`, `_drops_only`) on their `None`/`False` returns only (the conversion
path runs); `_Verifier._selected`'s `phase_inactive` branch (`v2_certificate.py:929-936`); the native T Newton's
box and convergence refusals (`model.py:2025-2035`); `state_point`'s malformed-request raises (`_point_form`,
`_point_families`, `_point_outputs`); `_many_stability`'s no-reference refusal (`phase_check.py:896-900`). I read
each against its base text: equal, in the same order.

## Anti-gaming (item 5)

No added suppression: the added `# type: ignore` lines are moved base lines; no `noqa`, `pragma` or backend marker
added; no `.codehealth/*` or packaging config edit in the range. The three new modules are under
`src/openflowsheet/*` (scored, `[scope] include`), and their debt is reported as relocated (M1 16.0, PC 4.0,
within (a')). Cognitive totals fell at every reported WO (M1 931 -> 837, M2 676 -> 632, PC 387 -> 321, VC 415 ->
386, MM 1169 -> 1116, VR 929 -> 865), so the debt falls are not pure relocation. Test edits are retargets and pin
tables only (`test_phase_check_c1` now asserts the import rule over both modules, a widening). The one metric-shaped
choice is the packing of ruling (a).

## What this review did not establish

- Timing: no PERF run (the quiet-host pilot follows). By reading, no helper call landed in an innermost
  per-component loop (plan 2.6); context objects are built once per public call.
- I did not re-run G1/G2, F0, the full suite, the PERF count pilots or the bitwise recorders; I rely on the
  orchestrator's judgments for those numbers.
- Moved blocks were taken as verbatim where git's move detection marked them; a moved line edited in place shows
  as non-moved and was read. Not every helper of VC, MM and VR was compared line by line with its base; those I did
  not compare rest on the bitwise call comparisons (VR 8534 calls, MM 20,097, M2 68,422, M1FIX 97,314).
- The new modules' docstrings and the 13 drifted `docs/derivations` line anchors (FINDING CH07-M2-DOCS) were not
  reviewed.
