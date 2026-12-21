# CH07 split plan: the 0.7 code-health paydown

Design note, architect pass CH07-A (2026-12-19). Branch `wp/CH07`, measured at `9abd491c` (wp/PERF-VCM's head).
Authority: card `ofs-line07-codehealth` (answer A, VERIFIED 2026-12-17; `docs/LINE07_DECISIONS.md` 08:12Z): restructure
five modules, one Opus work order per module, each bit-identical, one reviewer pass at the end, before 0.7.0; CI's
codehealth job stays informational. Standing rules: `docs/LINE07_RULES.md` ("Code health", "Git", "Runs",
"Identity", pre-1.0 policy). Tool and tiers: `docs/code-health.md`. Decisions: `docs/CH07_DECISIONS.md` (D1 to D10,
cited below as D-n). This note writes no production code; it fixes what moves where and how each step is judged.

## 1. Problem and scope

The five modules are hotspots 1 to 5 of `codehealth hotspots` (commits x debt); the rider `phase/contract.py` is
number 7. Measured with `.venv-codehealth/bin/codehealth scan` at 9abd491c (repo: 454 files, debt 4440.3):

| module | debt | NLOC | file smell | brain functions | hashed (`COMPILER_MODULES`) |
| --- | --- | --- | --- | --- | --- |
| `src/openflowsheet/phase/multiphase.py` | 560.9 | 2023 | `huge_file` | `_newton`, `implicit_rows`, `_spec_bracket`, `_bracketed` | yes |
| `src/openflowsheet/verify/phase_check.py` | 230.3 | 984 | none | `_many`, `phase_check` | no |
| `src/openflowsheet/application/v2_compiled_run.py` | 226.2 | 1659 | `large_file` | `_topology` | no |
| `src/openflowsheet/verify/v2_certificate.py` | 218.8 | 1299 | `large_file` | `compiled_checks`, `route`, `point_checks` | no |
| `src/openflowsheet/material/model.py` | 184.3 | 1479 | `large_file` | `_evaluate_face`, `_evaluate_native` | yes |
| `src/openflowsheet/phase/contract.py` (rider) | 68.6 | 833 | none | none | no |

Debt per function (profile `python@0`) is `max(0, cog-15) + 0.1 max(0, nloc-70) + 3 max(0, nest-3)
+ 2 max(0, bumps-2) + max(0, params-5) + max(0, boolops-2)`; brain = cognitive >= 40 and NLOC >= 70. File debt is the
sum of its functions' debt. Two consequences drive the design: splitting a brain function into pieces of cognitive
<= 15 removes almost all of its debt, and every extracted helper with more than five parameters pays one point per
extra parameter (hence the context objects below).

**In scope.** Structure of the six modules; three new modules split off them (D2); the riders: W3's rises R-3, R-4, R-6
and X09's +47.0 where they sit in these modules, `_Run.blocked`'s conversion (W3-RV2-S2), the `_evaluate_face` split
(PERF-VCM-CH-1), the stale comment at `methods/cubic_pr.py:240-242` (PERF-VCM-RV-N2); test and script retargets that a
move forces; the registered identity re-pins that the hashed modules force.

**Out of scope.** Any change of a number, message, digest (beyond section 2.3's registered code-hash moves), exception
type, public name or signature; `.codehealth/*`; any assertion or expected value in tests; `phase/flash.py` and
`units_v2/compile.py` (D8); file splits that need a public name to move (D1: `v2_compiled_run.py`,
`v2_certificate.py`, `model.py` stay one file each); performance work beyond "no slowdown".

## 2. Constraints and invariants

### 2.1 Bitwise behaviour

Every returned value, raised exception (type, message, chaining), log record, certificate document, digest and
counter is bitwise equal at every WO head to the WO base, except the registered code-hash moves of 2.3. A changed digit
is a bug in the change until shown otherwise (LINE07 "Identity"); a STOP, never a re-pin.

### 2.2 The gate's static rules (refactor mode, `.codehealth/config.toml`, checked by the static trial of D5)

- Scope `src/openflowsheet/*`; forbidden in a gated range: `tests/*`, `benchmarks/*`, `scripts/*` (out of scope),
  `.codehealth/*`, schemas, frozen files (the list `scripts/codehealth_frozen.py` prints, 42 lines at 9abd491c: none
  of the six modules, `cubic_pr.py` or `compile/structure_v2.py` is in it).
- String literals over the touched files are an unchanged multiset (docstrings exempt). A helper may carry a new
  docstring; it may not add a new non-docstring string (no new dict key, message or f-string part). Consolidating a
  literal into one shared helper passes only if every scope that reached it still does.
- Public API unchanged: a module-level function, class, constant, `__all__`, public method or public class field
  without a leading underscore may not move, disappear or change signature. New module-level names are private
  (`_name`). Public classes may gain private methods.
- Debt over the touched files may not rise; a file crossing 1000 NLOC (`large_file`) or 2000 (`huge_file`), or a new
  duplication smell, fails the gate and `codehealth diff`; a new brain function fails `codehealth diff`.
- Architecture: no new layer violation or cycle edge. Baseline `codehealth arch`: 102 violations, 1 cycle at depth 4
  (6 nodes, 11 edges; `v2_compiled_run.py` is on it). Lazy (function-level) imports count as edges; `if
  TYPE_CHECKING:` imports do not. The verifier rule R-016 (`verifier-not-through-the-solver`) binds every new
  `verify/` module, and `tests/f5/test_phase_check_c1.py::test_the_check_does_not_import_phase` forbids
  `openflowsheet.phase`, `material.point_eval` and `material.model` in the phase check's source.

### 2.3 Identity mechanics

- `compile/structure_v2.py::COMPILER_MODULES` is the import closure of `units_v2/compile.py`, hashed byte for byte into
  `compiler_sha256` and from there into every v2 `model_version`. `multiphase.py`, `model.py` and `cubic_pr.py` are in
  it; `phase_check.py`, `v2_certificate.py`, `v2_compiled_run.py` and `contract.py` are not. Any byte change to a hashed
  file (comments included) moves `tests/f6/test_structure_v2.py::COMPILER_SHA256_PIN` and the PERF fresh-sample
  certificate digests (`tests/test_perf2_reconstruct.py`, F1 cold/replay and F5D; F4 legacy unmoved). A new module
  imported by a hashed module enters the closure and must be added to `COMPILER_MODULES` in UTF-8 byte order
  (`test_f5_the_compiler_closure_holds_the_material_face`).
- `methods/cubic_pr.py` is also in `cubic.pr-v1`'s implementation set: editing it moves `registry_sha256`
  (`tests/fixtures/registry/builtin-sha256.txt`; tables unchanged, as PRISMA-FIX2's re-take 0d7017a8 showed).
  Multiphase and model edits do not move `registry_sha256`.
- F0 (`scripts/corpus_identity.py --check`) covers the legacy corpus and moves for none of this (PERF-VCM-PIN-1:
  "F0 PASS (M1-M9 all)" after the same kind of move). A WO that moves F0 STOPs.
- These moves are registered code-hash moves under the pre-1.0 policy, re-pinned in the WO's identity commit with
  PERF-VCM-PIN-1's evidence (D6). No other pin may move.

### 2.4 Seams: names that tests, scripts or the PERF harness patch, wrap or read

A seam keeps its name, module, signature and, where a wrapper indexes positional arguments, the call site's argument
form. Every call that a patch must reach stays a lookup in the patched namespace: a module global of the patched module
(a moved callee imported back into it is fine; a moved caller is not), or `self.<name>` for methods.
`python3 .claude/skills/s19-refactor/patch_noop.py .` must report exactly its baseline single flag
(`tests/test_f8_platform_refs.py:245`, unrelated).

| module | seams |
| --- | --- |
| multiphase | `_at`, `_one_phase`, `_pure_spec`, `_PURE_SATURATION`, `_EARLY_UNION`, `_union_solve`, `_union_test`, `_tp` (PERF `counted`), `_bracketed` (`scripts/stab1_census.py` reads `arguments[6]` = point, `arguments[8]` = records), `_rachford_rice`, `_substitution`, `_closure_within_tau_beta` (`scripts/rr1/record*.py`), `_rr_direction`, `_rr_kkt`, `_rr_newton` (`tests/f5/test_rr_stop.py`; move with RR, retargeted in M1) |
| phase_check | `_many` (stab1_census wrapper), `tpd_search` (imported, patched x6), `_claimed` |
| v2_certificate | `stream_point_checks`, `route` (imported, patched), `_opened`, `_label_entries`, `_dormant`, `_Verifier`, `_Verifier.select`, `_Verifier.capture`, `_Verifier.mass_flow`, `.energy_units`, `.unit_tolerance` (PERF `counted`) |
| v2_compiled_run | `run_v2_compiled`, `_start`, `certify`, `compile_problem` (PERF `counted`), `_cyclic`, `_compile`, `_topology`, `_material`, `_mass`, `_carried`, `_builder`, `_parameter`, `_parameter_refusals`, `_Topology`, `_claimed`, `_routed_enthalpy`, `_label_scales`, `_declared_spec`, `_phase_report` (read by `binding.py`, `tests/f6/sheet_method.py`, probes) |
| model | `MaterialModel.__init__`, `._flash` (PERF: `via` is the direct caller's `co_name`), `._count_label_input`, `.state_point`, `.open`, `._evaluate_face`, `.evaluate`, `.discover`, `.detached`, `track`, `INACTIVE_LABEL` |
| contract | `_reopen`, `_open_routing`, `_open`, `select_restart`, `adjacent`, `_Run`, `_Run.blocked`, `_Run._kernel`, `_Run.__init__`, `_signatures`, `_coupled_r`, `_without_policy` |

Additionally: the functions that call `MaterialModel._flash` directly keep calling it directly (the PERF count
records `via`), and no new direct caller of `_flash` or of `MaterialModel(...)` appears.

### 2.5 Numerical hazards (what bit identity catches late) and the rule for each

1. **Summation form.** Never turn a `for ...: total += x` loop into `sum()`, `np.sum`, `math.fsum` or a comprehension,
   nor the reverse. CPython >= 3.12 `sum()` of exact `float`s is compensated (Neumaier), of `np.float64` (a float
   subclass) or arrays it is plain left-to-right: the result depends on the item type. The verifier's sequential sums
   (`phase_check` 271-276, 712-723; `_evaluate_face`'s `total[0] += y`) are deliberate.
2. **Types.** No added or removed `float()`, `int()`, `np.asarray`, `tuple()`, `list()` at a helper boundary: numpy 2
   prints `np.float64(1.0)` where Python prints `1.0`, so `!r` in a message changes, and `sum()` changes (1).
3. **Expression text.** Arithmetic moves verbatim: no reassociation (`a + b + c`), no `x / a / b` to `x / (a * b)`, no
   hoisting a common factor, no `**2` for `*`.
4. **Order of effects.** Appends to `records`/`notes`, cache writes (`self._solved`, `self._faces`, `_cache`,
   `exact_store`), counters (`iterations`, `self.flags`), `model.open`/`evaluate` calls, and dict insertions keep their
   order relative to each other and to every `raise`, `return`, `break` and `continue`. Dict insertion order is
   output order (`PointEvaluation.values`, certificate rows).
5. **Containers.** No set to list, list to tuple, dict to comprehension over another source, no added `sorted()`. Set
   iteration of `str` depends on the hash seed: never introduce or remove one in a path that feeds an ordered result.
6. **Aliasing.** In-place numpy writes (`x[i] = ...`, `+=`, `np.maximum(..., out=)`) stay in place on the same object;
   no copy is introduced at a boundary (identity checks such as `part is self.routing[name].rows` in
   `compiled_checks` depend on it).
7. **Control flow.** `try`/`except`/`else`/`finally` and `with np.errstate(...)` extents unchanged: a statement neither
   leaves nor enters one. `for ... else` and early returns are reproduced exactly (a helper returns a sentinel or
   raises; the caller re-dispatches). `raise ... from` clauses unchanged. No new generator around code that calls
   `next()` (PEP 479 turns `StopIteration` into `RuntimeError`).
8. **Evaluation set.** No property evaluation, flash, `solve_set`, `_tp` or `_at` call is added, removed or repeated
   (the PERF counts falsify this, D6). Values computed once are passed, never recomputed. The single permitted change
   of evaluated expressions is D10's unused `x`.
9. **Closures to functions.** A closure becomes a module function or a method of a context object reading the same
   objects; a closure that rebinds a captured name (`nonlocal`) is not extracted.
10. **Lazy imports** stay function-level where they are (moving one to module level can add a cycle edge).

### 2.6 Performance rules (solver speed is a first-class requirement; D9)

Extract at block or loop level: a helper call per Newton iteration, per line-search trial or per slot is fine (each
such iteration already pays property evaluations costing tens of microseconds); no helper call inside the innermost
per-component loops of `_newton`/`implicit_rows`/`_evaluate_face` unless the loop body already evaluates a property.
Context objects are frozen `@dataclass(frozen=True, slots=True)` instances built once per public call, never per
iteration. Index structures that do not depend on the iterate (M1's `pairs`) may be built once per call instead of per
system evaluation; floating-point work stays identical.

## 3. Decisions (summary; full entries in `docs/CH07_DECISIONS.md`)

- **D1 Refactor mode, no plans.** Public names never move; new modules hold only private names and only code without
  a runtime reference to what stays behind. Rejected: restructure mode with plans, because the brief forbids
  `.codehealth/*` edits and because moving public names (with re-exports) is an interface decision this package does
  not need to reach its debt target. Its cost: `v2_compiled_run.py`, `v2_certificate.py` and `model.py` keep
  `large_file` (their debt still falls by 60 to 75 %).
- **D2 Three new modules, all verbatim moves of leaf groups.** Each has no runtime import of its parent (no cycle) and
  is cohesive: the Rachford-Rice solver (its own tests already exist), the X09 saturation kernel, and the phase
  check's label and face reads. Rejected: a split of multiphase's types (`Slot`, `TAU_BETA` are public), of the
  start family of `v2_compiled_run.py` (needs `V2RunRefusedError`, `TearSeed`, `carried_index`), of `_Verifier` into
  mixins in other files (breaks the `v2_certificate.route` and `stream_point_checks` seams).
- **D3 Six WOs.** Multiphase is two (M1, M2). Contract rides with VR, done first inside VR so the rider is paid even
  if VR hits the context cap. The cubic_pr comment rides with MM.
- **D4 Order** WO-0, M1, PC, M2, VC, MM, VR, reviewer; pairs allowed (section 5).
- **D5 Acceptance** static trial gate for every WO, full gate where tiers apply, CH07 suite and identity evidence.
- **D6 Identity** PERF-VCM-PIN-1, with masked count comparison.
- **D7 Metric** per module set, `codehealth diff` PASS, numeric targets (section 6).
- **D8** `phase/flash.py`, `units_v2/compile.py` untouched. **D9** speed by rules plus one end-of-campaign timing.
  **D10** shared `_layout`/`_local_block` in M1.

## 4. The design per module

Line numbers are at 9abd491c. "Moves to H" names the helper that receives the lines; helper names are binding unless
one collides (then log a `DECISION CH07-<WO>-n`). Each table lists the functions with debt >= 5; the rule that fires
is the largest `debt_parts` term.

### 4.1 M1: `phase/multiphase.py`, the fixed-set kernel (with `phase/rachford_rice.py`, `phase/pure_saturation.py`)

| function | debt | fires | target split |
| --- | --- | --- | --- |
| `_newton` 792-1015 | 151.7 | cognitive 149, nloc 207, params 9 | context `_FixedSet`, helpers below; ceiling 15 |
| `implicit_rows` 1018-1184 (public, p10) | 72.0 | cognitive 65, bumps 5, nesting 4 | context `_Implicit`, helpers below; ceiling 10 (5 is its fixed parameter count) |
| `_rachford_rice` 456-543 | 48.0 | cognitive 57, nesting 5 | helpers below; ceiling 6 |
| `solve_set` 662-730 (public, p11) | 26.0 | cognitive 33, bumps 3 | three helpers; ceiling 10 |

Shared layout (D10). `_Layout` (frozen dataclass, slots): `carry, flat, size_u, columns, position, first, held, pairs`,
built by `_layout(carry)` from `_newton` 831-838 and `implicit_rows` 1067-1074 (identical statements; `pi`/`size_p` and
`cs` are `carry.shape`). `pairs` is the tuple of `(p, r, j, a, b)` produced by the double loop `for p in range(1, P):
for j in held[p]: r = int(first[j]); if r == p: continue; a, b = int(position[p, j]), int(position[r, j])` (899-903,
1099-1105), in loop order; the equilibrium row index is the tuple index. `_local_block(dn, own, keep, incipient) ->
Array` is 885-892 and 1090-1097: `np.eye(cs) + dn * own[None, :]` for the incipient slot, else
`np.eye(cs) - (own / own.sum())[None, :] + dn * own[None, :]`, then `[np.ix_(keep, keep)]`; the caller passes `own =
n[on]` and its own `dn` (`at.d_n[np.ix_(idx, idx)]` in `_newton`, `ln_phi.d_n[0, 0][np.ix_(index, index)]` in
`implicit_rows`). The `_newton` raise at 829-830 stays before `_layout`.

`_newton`. `_FixedSet` holds the call's invariants (`face, slots, z, on, cs, pi, layout, selects, last, incipient,
form, target, model, scale, n_total, free_t, free_p, free, ln_z, t0, pressure`), built by `_fixed_set(...)` from
813-843. Then: `_start_u(fs)` 844-851 (seed of bare components, `u`); `_grid(fs, u)` 854-858; `_feasible(fs, u)`
860-867; `_system(fs, u, free_value)` 872-951 composed of `_slot_states(fs, u, free_value)` 873-880 (amounts and
`_at` reads; `_at` stays a multiphase global, a seam), the local blocks, `ln_f` and `gibbs` 893-896 (stay in
`_system`), `_equilibrium_rows(fs, ats, ln_f, local, rows, jac)` 897-911 over `fs.layout.pairs`,
`_balance_rows(fs, amounts, rows, jac, row)` 912-918 (keep `sum(a[on] for ...) - zs` verbatim), and
`_spec_row(fs, ats, amounts, rows, jac, row)` 919-950 dispatching to `_tv_row`, `_beta_row`, `_extensive_row` (one per
existing branch, verbatim; `jac[row, -1] +=` accumulates in slot order). Newton loop 953-1010 stays in `_newton` with
`_vanished(fs, amounts)` 957-964 (raises `_VanishedError`), `_step_length(fs, du, dt, t)` 969-974,
`_line_search(fs, u, t, du, dt, lam, norm, gibbs)` 975-994 returning the accepted trial or `None` plus the last
`absent` text, and `_unaccepted(fs, eq, norm, absent)` 996-1004 (returns to `break` or raises exactly as now). Tail
1011-1015 unchanged.

`implicit_rows` (signature fixed). `_Implicit` context (`on, index, cs, count, width, layout, last, free_t, free_p,
free, form, target, n_total, every, amounts, name`) from 1054-1078; `_face_fields(ctx, face, temperature, pressure)`
1079-1088; local blocks via `_local_block`; `_implicit_equilibrium(ctx, fields, local, j_u, j_theta) -> row` 1098-1120;
`_implicit_balance(ctx, j_u, j_theta, row) -> row` 1121-1129; `_implicit_spec(ctx, slots, j_u, j_theta, row) ->
residual` 1130-1163; `_implicit_out(ctx, du) -> FaceRows` 1164-1184. The `FlashRefusedError` at 1047-1053 stays first.

Rachford-Rice, decomposed in place, then moved. Closures `objective`, `refused` become `_rr_objective(beta, a, z)` and
`_rr_refused(reason, beta, a, z, tau)`; the four "KKT or refuse" tails (503-505, 532-534, 537-539, 541-543) become
`_rr_final(beta, a, z, tau, reason) -> Array` (returns `beta` if `_rr_kkt(...)[0]`, else raises); the KKT-only return
at 497-499 stays inline (it falls through when KKT fails); step limit 507-519 becomes `_rr_limit(beta, step, free,
flat) -> (limit, blocking)`; line search 520-534 becomes `_rr_search(beta, step, limit, blocking, a, z, value) ->
Array | None` (`None` replaces the `for ... else`). `_rr_direction` is untouched (a seam). Then the group
`_rachford_rice`, the new `_rr_*` helpers, `_rr_kkt`, `_RRNotConvergedError`, `_rr_direction`, `_rr_newton` (456-655)
moves verbatim to `phase/rachford_rice.py` (numpy and math only; no import of multiphase). Multiphase imports
`_rachford_rice` (called by `_substitution`) and `_RRNotConvergedError` (caught in `solve_set`) back.

X09 saturation kernel, moved verbatim to `phase/pure_saturation.py`: `_Saturation`, `_Beyond`, `_saturation`,
`_sat_start`, `_absent`, `_unsaturated`, `_three_root_step`, `_one_root_below`, `_one_phase`, `_edmister_t` and the
constants `_SAT_TARGET`, `_SAT_STEPS`, `_SAT_MARGIN`, `_EDMISTER` (218-224 with their comments). None references a name
that stays. `_pure`, `_PURE_SATURATION`, `_pure_spec`, `_pure_beta`, `_two_branches` stay; multiphase imports
`_Saturation, _Beyond, _saturation, _one_phase, _edmister_t` back, so `_pure_spec`'s call to `_one_phase` remains a
multiphase global (the x09 route test patches it there). Module docstrings of the two new modules point to
multiphase's docstring sections; multiphase's own docstring is not edited.

`solve_set` (signature fixed): 692-696 becomes `_successive(...)`, 697-704 `_incipient_solve(...)`, 706-730
`_fallbacks(...)`; the stray `float(z.sum())` statement at 691 stays where it is (it evaluates nothing observable, but
removing it is not CH07's call).

Order inside M1: `_layout`/`_local_block`, `_newton`, `implicit_rows`, RR decomposition, `solve_set` (the first to drop
if the context cap nears), saturation move, RR move (the last src commit). Each move commit adds its file to
`COMPILER_MODULES`; the UTF-8 byte order there is `phase/order.py`, `phase/pure_saturation.py`,
`phase/rachford_rice.py`, `phase/reuse.py`. Then the retarget commit, then the identity commit (section 5).

Retarget (tests and scripts only; changes where a name points, never an assertion): `tests/f5/test_rachford_rice.py:48`
imports `_rachford_rice, _rr_direction` from `openflowsheet.phase.rachford_rice` (keeps `flash_face` from
multiphase); `tests/f5/test_rr_stop.py` uses `rr` (`from openflowsheet.phase import rachford_rice as rr`) for every
`mp._rr_direction`, `mp._rr_kkt`, `mp._rr_newton` and for the three `monkeypatch.setattr(mp, "_rr_direction", ...)`;
`mp._rachford_rice`, `mp._RRNotConvergedError`, `mp._NotDescentError` stay (multiphase still binds them);
`scripts/rr1/record.py:28,61-62` and `scripts/rr1/record_b.py:38,126` patch `_rr_direction` on `rachford_rice`.
Docstring mentions in those files may follow. Commit message names the test ids that fail between the RR move and the
retarget (the three patching tests of test_rr_stop and test_rachford_rice's import).

Target, module set (`multiphase.py` + `rachford_rice.py` + `pure_saturation.py`): 560.9 -> <= 330; `multiphase.py`
NLOC < 2000 (`huge_file` -> `large_file`); every new helper <= 6.

### 4.2 M2: `phase/multiphase.py`, set logic and spec flashes

| function | debt | fires | target split (ceiling) |
| --- | --- | --- | --- |
| `_spec_bracket` 1709-1808 | 57.4 | cognitive 60, nesting 5, params 10 | `_SpecCase`; closures `tp`, `at` -> `_spec_tp(case, x)`, `_spec_at(case, x)`; 1764-1789 -> `_spec_attempt(case, lo, hi, s_lo, s_hi, g_lo, g_hi)` returning the found result or `None`; bisection stays (8) |
| `_bracketed` 1911-2003 (seam: signature and positional call fixed) | 56.5 | cognitive 59, nesting 5 | `_TCase` built inside from its arguments; closure `at` -> `_t_at(case, t)`; 1944-1965 -> `_t_attempt(case, lo, hi, s_lo, s_hi, f_lo, f_hi)`; 1981-2003 -> `_t_union(case, lo, hi, s_lo, s_hi)` (12) |
| `_early_union` 2349-2433 | 22.3 | cognitive 28, params 12 | takes `_TCase`; 2378-2394 -> `_extra_slot(s_lo, s_hi)`; 2405-2417 -> `_union_amounts(case, union, rows, t0)` (6) |
| `_tp` 1378-1451 (seam: signature fixed) | 20.0 | cognitive 32 | 1394-1408 -> `_tp_start(...)`; 1419-1426 -> `_switch_roots(...)`; 1427-1450 -> `_tp_stage(...)` returning stop/continue (8) |
| `_closure` 2590-2647 | 13.0 | params 13 | split the relabel/report halves; group `keys, molar_masses, warm, added, point` (6) |
| `_spec_flash` 1620-1679 | 12.0 | params 14 | receives `_SpecCase` built by `flash_face` (6) |
| `_spec_union`, `_spec_edge` | 8.0, 5.0 | params | take `_SpecCase` (`_spec_edge` drops its `tp` parameter for `_spec_tp`) (6) |
| `_merge`, `_collapsed` | 7.0, 6.0 | nesting 4 | inner loop to a helper (6) |
| `_pure_spec` (seam), `_pure_beta` | 7.0, 5.0 | params 9-10 | internal extraction only for `_pure_spec`; `_pure_beta` may take `_SpecCase` (6) |
| `_early_code` | 6.0 | params 11 | takes `_TCase` (6) |

`_SpecCase(face, z, form, model, target, fixed, point, reverse, records, free_p, n_total)` and `_TCase(face, z, p,
form, target, name, point, reverse, records, opening)`: frozen, slots; `records` is the caller's list object,
appended in place. `flash_face` keeps its public signature and its positional call to `_bracketed`. `_tp`, `_at`,
`_union_solve`, `_union_test`, `_pure_spec`, `_one_phase` stay called as multiphase globals.

Target, module set: <= 185 (from M1's result); every new helper <= 6; no brain function left in the module set.

### 4.3 PC: `verify/phase_check.py` (with `verify/phase_check_reads.py`)

First commit: move verbatim the eight leaf helpers with no runtime reference to a name of `phase_check.py` to
`verify/phase_check_reads.py`: `_family` 200-202, `_character` 427-429, `_counted_many` 458-469, `_attaining` 585-596,
`_slot_family` 599-606, `_closed_forms` 876-902, `_models` 1103-1147, `_read_index` 1253-1264 (`PhasePoint` appears
only in their annotations: import it under `if TYPE_CHECKING:`). It imports nothing of `openflowsheet.phase`,
`material.point_eval` or `material.model`. This makes room under the 1000-NLOC threshold (984 now) for the extraction.

| function | debt | fires | target split (ceiling) |
| --- | --- | --- | --- |
| `_many` 609-835 | 96.3 | cognitive 89, nloc 203 | closure `refused` -> `_refused_rows(prefix, count, fluid_model, labels, point, why)`; 634-647 -> `_many_refusal(...) -> str or None`; 663-677 -> `_active_reads(...) -> (active, absent)`; 680-711 -> `_report_rows(...)`; 712-733 -> `_balance_row(point, prefix)` (sequential sums verbatim); 745-776 -> `_equality_row(...)`; 778-810 -> `_many_spec_row(...)`; 814-835 -> `_many_stability(...)` (12) |
| `phase_check` 211-394 (public) | 50.9 | cognitive 56, nloc 169 | 239-244 -> `_one_refusal(...)`; 250-285 -> `_one_rows(...)` (sums verbatim); closures `answer`, `candidates_answered` -> `_answer(method, ...)`, `_candidates(...)`; 306-311 -> `_askers(...)`; 313-339 -> `_ask_active(...)`; 343-390 -> `_one_equality_row`, `_one_spec_row` (10) |
| `_not_canonical` 838-873 | 26.0 | cognitive 38, nesting 4 | per-slot test to `_slot_not_canonical(...)` (5) |
| `_stability_many` 931-1022 | 19.1 | params 10 | group the read state; per-trial body to a helper (8) |
| `_claimed` 1201-1250, `_roots` 1050-1100 | 15.0, 11.0 | cognitive | loop bodies to helpers (5) |
| `_models` (moved) | 10.0 | cognitive | after the move, loop body to a helper (5) |

The spec rows of `phase_check` (358-390) and `_many` (778-810) are consolidated into one helper only if the two blocks
are token-identical up to local names (diff them first; the literal rule allows it); otherwise they stay two.

Retarget (after the last src commit and after the full gate): `tests/f5/test_phase_check_c1.py` reads
`MODULE = .../phase_check.py`; it becomes the pair `(phase_check.py, phase_check_reads.py)` with the same assertion over
each. Falsifier, quoted in the commit message: appending `import openflowsheet.phase.types` to
`phase_check_reads.py` makes `test_the_check_does_not_import_phase` fail; reverted before commit.

Target, module set: 230.3 -> <= 60; `phase_check.py` NLOC <= 1000.

### 4.4 VC: `verify/v2_certificate.py` (in-module)

| method of `_Verifier` | debt | fires | target split (ceiling) |
| --- | --- | --- | --- |
| `compiled_checks` 532-752 | 83.6 | cognitive 84, nloc 216 | 541-605 -> `_point_rows(model, provider, fresh)` with per-point body `_point_row(...)` (its four `continue` become returns of one tagged result); 635-710 -> `_opened_rows(residual, swaps, routes) -> (rows, opened, nominal, routed, energy, unscaled)`; 712-752 -> `_regularity(...)`. Assignments to `self.*` (606-617, 711, 727) keep their order relative to the early returns at 623-633 and 728-733 (12) |
| `route` 825-927 | 33.4 | cognitive 44 | 852-875 -> `_route_assignment(...)`; 886-894 -> `_route_values(...)`; 899-919 -> `_route_energy(...)` (6) |
| `point_checks` 1118-1233 | 30.4 | cognitive 42 | 1126-1208 body -> `_phase_point(point, spec, variables, entries, context, provider, found, asleep)`; 1211-1231 -> `_stream_sources(found, provider)`; `phase_check` and `stream_point_checks` stay called here (seams) (6) |
| `bind` 438-490, `audit` 1348-1427, `form_checks` 929-1017 | 19.0, 18.5, 14.4 | cognitive, bumps | loop bodies to helpers (6 each) |
| `sourced` 1263-1321 | 10.0 | boolops 7, params 7 | the compound condition to a named predicate; group parameters (6) |
| `select` 792-821 (seam: signature fixed) | 9.0 | cognitive | inner loop to a helper (6) |

All helpers are private methods of `_Verifier` (they read `self.e`, `self.at`), so no seam moves and the PERF
`counted` wrappers keep wrapping `mass_flow`, `energy_units`, `unit_tolerance`. Target: 218.8 -> <= 60.

### 4.5 MM: `material/model.py` (in-module) and the cubic_pr comment

| function | debt | fires | target split (ceiling) |
| --- | --- | --- | --- |
| `MaterialModel._evaluate_face` 1154-1268 (seam) | 49.2 | cognitive 60, nloc 112 | 1159-1182 -> `_face_solved(point, inputs, by_name, ...)` (reuse or `_face_solve`, `implicit_rows`; the `self._solved` write stays after the `try`, before any later raise); 1195-1234 -> `_slot_outputs(read, k, slot, acc)` with a frozen `_FaceRead` (provider, point, t, pressure, rows, order, d_t, is_p, width, members) and a mutable `_FaceAcc` (values, sums, pooled, phase_amounts, phase_rows, enthalpies); the innermost output loop 1215-1234 -> `_add_output(...)` (once per output, not per column); 1247-1253 -> `_scaled_residual(...)`. `provider_face(provider)` stays here (PERF-VCM-3) (8) |
| `MaterialModel._evaluate_native` 1414-1528 | 41.8 | cognitive 51, bumps 3 | 1446-1460 -> `_native_targets(...)`; 1465-1488 -> `_native_temperatures(...)` (mutates `temperature` and `iterations` in place, as now); 1501-1527 body -> `_native_result(...)` (8) |
| `MaterialModel._evaluate_two_phase` 1067-1151 | 30.4 | nesting 5 | the two innermost loops to helpers (6) |
| `MaterialModel.state_point` 454-546 (public, p8) | 27.9 | cognitive 36, bumps 3 | refusal checks and the per-slot loop to helpers; signature fixed (8) |
| `open_claimed`, `_incipient_rows`, `phase_outputs`, `entries_read` | 9, 8, 7, 6 | cognitive | loop bodies to helpers (5 each) |

Direct callers of `self._flash` (`open`, `settle`, `discover`) keep the call (2.4). `methods/cubic_pr.py:240-242`
becomes, as a comment edit only:

```
#: `evaluate` reads only its arguments and the constructor's read-only arrays, writes nothing
#: outside its locals and calls no BLAS (`_dot`): a native flash may reuse its answers at
#: exact keys for the provider's lifetime (`phase.reuse.provider_face`, the provider's
#: `exact_store`, DECISION PERF-VCM-2), or within one call where the provider has no store.
```

Target: 184.3 -> <= 60.

### 4.6 VR: `phase/contract.py` first, then `application/v2_compiled_run.py` (in-module)

`contract.py` (W3-RV2-S2's paydown):

| function | debt | fires | target split (ceiling) |
| --- | --- | --- | --- |
| `_Run.blocked` 689-774 (seam) | 23.1 | cognitive 38 | 705-726 -> `self._leaving(result) -> (point, label, frozen, leaving) or None`; 727-734 -> `self._outlet(amounts, result, point, label) -> list or None`; 735-754 -> `self._restart_point(result, direction, outlet) -> x_hat or None` (trial map included); 755-762 -> `self._drops_only(point, x_hat, frozen, leaving)` (calls `self._kernel`, a seam); 764-767 -> `_observed(blockers, amounts, result)` (5) |
| `_Run.screen` 517-573 | 22.0 | cognitive 37 | 520-529 -> `self._zero_flow_report(x)`; 530-572 body -> `self._screen_slot(index, slot, x, reported, refused) -> refused` (`reported` mutated in place; `self.flags` incremented in the same place) (5) |
| `solve` 1069-1185 (public) | 13.5 | cognitive 24, nloc 115 | the restart record 1143-1161 and the final result 1162-1178 to helpers beside `_reopen` (8) |

`v2_compiled_run.py`:

| function | debt | fires | target split (ceiling) |
| --- | --- | --- | --- |
| `_topology` 528-624 (seam) | 46.0 | cognitive 56, nesting 4 | 532-547 -> `_layouts(document, registry, facts)`; 557-614 body -> `_instance_terms(...)` returning refusals or appending to the accumulators in the same order (8) |
| `_start` 1364-1432 (seam) | 45.0 | cognitive 54, nesting 5 | 1391-1424 -> `_outlet_states(problem, item, inlets, states, fixed, values) -> new` with the `std.feed` branch as `_feed_start(problem, terms, fixed)` and the copies branch as `_copied_states(unit, copies, states)`; branch order unchanged (8) |
| `V2Problem.__init__` 813-912 | 26.8 | cognitive 40 | the comprehensions 831-840, 850-860, 863-875, 878-889, 892-902 to private builders called in the same order; `compile_problem` stays called here (PERF seam) (5) |
| `V2Problem._routed` 1136-1188, `_carriers` 1937-1962 | 21.0, 21.0 | cognitive | loop bodies to helpers (6) |
| `_unit_code_start`, `_flash_start` | 15.0, 14.0 | cognitive, params 7 | loop bodies to helpers; the `_STARTS` dispatch signature stays (6) |

Target: contract 68.6 -> <= 32; `v2_compiled_run.py` 226.2 -> <= 85; NLOC of each below 2000 and contract below 1000.

## 5. Work orders (dependency order)

Each WO is one brief file `docs/briefs/LINE07-CH07-<WO>.md` written by the orchestrator, naming this note, the rules
file and `docs/CH07_DECISIONS.md`; "Do not spawn sub-agents yourself". The engineer (Opus) works in a worktree of
`wp/CH07` (pairs: its own branch `wp/CH07-<WO>` from the wp/CH07 tip, merged back with a merge commit by the
orchestrator). Commits: `CH07-<WO>: <what>` with a trailer `Codehealth-Debt: <before> -> <after>` (module set).
Sequence inside every WO: src-only commits (refactor steps; moves; `COMPILER_MODULES`), then the static trial gate
and, for PC/VC/VR, the full gate at that commit, then (if any) one retarget commit, then (hashed WOs) one identity
commit, then a docs commit (decisions entries; any `codehealth docs` warning the WO introduced). At about 150k
context: commit what is complete, write the stop point in `docs/CH07_DECISIONS.md`, end; a fresh engineer continues.

| WO | content | lane | depends on | may run beside | size |
| --- | --- | --- | --- | --- | --- |
| WO-0 | baseline and tooling (below) | Sonnet | main merged into wp/CH07 (or 9abd491c, re-baselined after) | none | small |
| M1 | 4.1 | Opus | WO-0 | PC | about 140k |
| PC | 4.3 | Opus | WO-0 | M1 or M2 or MM | about 110k |
| M2 | 4.2 | Opus | M1 merged | VC | about 130k |
| VC | 4.4 | Opus | WO-0 | M2 or MM | about 120k |
| MM | 4.5 | Opus | M2 merged (identity chain) | VR | about 120k |
| VR | 4.6 (contract first) | Opus | WO-0 | MM | about 150k; continuation allowed |
| R | one `reviewer` over the whole branch | design | all six | none | |
| close | manifest, harvest, merge main, CI, merge | orchestrator, Sonnet | R | none | |

Why this order: M1 first because it holds a third of the debt and the most delicate numerics (Newton, line search,
Rachford-Rice) and it establishes the identity re-take; PC early because its full gate validates the non-hashed path;
M2 needs M1's file; MM after M2 because the hashed WOs re-pin the same two test files and must not overlap; VR last
because its end-to-end tests run every earlier restructure through the run route.

**WO-0 (baseline and tooling).** (1) `scripts/ch07/counts_equal.py DIR_BASE DIR_HEAD`: compares two
`benchmarks.perf.run --mode count` output directories: every `counts/**/*.json` equal after dropping keys ending in
`wall_s`, the keys `via` and `caller`, and rewriting `model` values `M<n>:<name>` to `M<n>`; every `samples.jsonl`
record equal field by field except the certificate digest fields named on the command line (`--moved
certificate_sha256,...`); prints one line `PASS counts files=<n> samples=<n>` or `FAIL <first differing path>`;
self-test in the commit message: base against itself PASS, a planted edit FAIL. (2) Run at the CH07 base and record in
`docs/CH07_DECISIONS.md`: the CH07 suite (pass/fail/skip counts and the failing node ids, the "standing failures");
the full suite as the gate's tests tier runs it (`S19_GATE_FULL=1` form of the tier command) with its failing ids; F0;
`codehealth arch` counts; patch_noop's line; the PERF count pilot output directory kept under
`~/.cache/line07/ch07/base-counts` with its commit. Re-run (2) after every merge of main into wp/CH07.

**Every WO's acceptance** (numbers in section 6): G1 static trial gate; G2 full gate (PC, VC, VR); G3 CH07 suite; G4
F0; G5 counts; G6 debt; G7 lint and types; G8 patch_noop; G9 arch; G10 registry; plus the WO's own (G11 for PC, G12
for M1, M2, MM). Report: 200-300 words, numbers in `docs/CH07_DECISIONS.md`.

**Identity commit (M1, M2, MM).** After G3 passes except the pin tests: (a) PERF count pilot at the WO head;
`scripts/ch07/counts_equal.py <base-counts> <head> --moved certificate_sha256,certificate_canonical_sha256,
bundle_certificate_sha256` PASS; (b) F1 cold's certificate document and state document (located with
`benchmarks.perf.reconstruct.bundle_of`) differ from the base run's in the JSON pointer `/model_version` alone, in each
document; any other differing leaf is a STOP; (c) `COMPILER_SHA256_PIN` re-pinned, with a comment line `-> <new8>
(wp/CH07 <WO>: <files>)` appended to its log (test_structure_v2.py 191-200 pattern); (d) `CH07_<WO>_MOVED` with the
three keys F1-cold-1, F1-replay-1, F5D-cold-1 and a comment in PERF_VCM_MOVED's form, first in `CERTIFICATE_MOVED`;
(e) MM only: `tests/fixtures/registry/builtin-sha256.txt` re-pinned (cubic.pr-v1's `self_sha256`), `scripts/
registry_builtin.py --check` PASS; (f) `DECISION CH07-<WO>-PIN` with old and new values and (a), (b) quoted. Then G3
again: all pass.

## 6. Verification gates (pass criteria fixed before any run)

Environment for every local run: `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`, `PYTHONPATH=src` (the
`.venv` holds an editable install of the main checkout; without it a worktree tests main's code). Tools by absolute
path from the main checkout `R=/home/eajfpeters/Code/OpenFlowsheet`: `$R/.venv-codehealth/bin/codehealth`,
`$R/.venv-testmap/bin/python` (pytest with xdist and timeout), `$R/.venv/bin/{python,ruff,mypy}`. Long runs through
`.claude/skills/line07/run.sh <name> ...` started with `run_in_background`; read the log only by `grep`/`tail`.

| gate | measured by | pass |
| --- | --- | --- |
| G1 static | `git show <WO base>:.codehealth/config.toml` with every `[[gate.tier]]` block removed, written to `~/.cache/line07/ch07/static-<WO>.toml`; `codehealth config --check --config <it>` OK; `codehealth gate --mode refactor --base <WO base> --config <it> --require-gain --json ~/.cache/line07/ch07/<WO>-static.json` at the last src commit | exit 3, every check ok (frozen, forbid, scope, literals, public_api, debt with gain, architecture) |
| G2 full (PC, VC, VR) | `codehealth gate --mode refactor --base <WO base> --require-gain --json ...` at the last src commit (no map: the tests tier runs the full suite) | exit 0; if WO-0 recorded standing failures in the full suite, the tier's failing ids equal that set (then the WO reports "G2 blocked by standing failures", not a pass) |
| G3 CH07 suite | `.venv-testmap/bin/python -m pytest -n 8 -q --timeout=900 -rfE tests/f4 tests/f5 tests/f6 tests/w3 tests/x08 tests/x09 tests/prisma tests/test_perf2_reconstruct.py tests/test_perf2_ab.py tests/test_perf3_verifier_bookkeeping.py tests/test_perf5_property_cache.py tests/test_f8_fr1.py tests/test_f8_v2_public.py tests/test_f8_v2_route.py tests/test_f8_run_evidence.py tests/test_vr1_replay_manifest.py tests/test_k03_pinned_step.py tests/test_t05b_literal.py tests/test_f1_builtin_identity.py tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py` at the WO head | passed count equal to WO-0's; failing ids equal to WO-0's standing set (none new, none fixed silently) |
| G4 F0 | `scripts/corpus_identity.py --check` | PASS, M1-M9 |
| G5 counts | PERF count pilot (`benchmarks.perf.run --mode count --pilot --fixture F1 F4 F5D --kinds cold replay --core 3`) at the WO head against WO-0's base counts, `scripts/ch07/counts_equal.py` | PASS; non-hashed WOs with no `--moved` field; hashed WOs as in the identity commit |
| G6 debt | `codehealth diff --base <WO base> --head HEAD` and `codehealth scan` | DIFF PASS; module-set debt at or below target (M1 <= 330, M2 <= 185, PC <= 60, VC <= 60, MM <= 60, VR: contract <= 32 and v2_compiled_run <= 85); each listed function at or below its ceiling; every new helper <= 6; no brain function in the module set; NLOC: multiphase < 2000, phase_check <= 1000, contract < 1000, new modules < 1000; every pre-existing file outside the module set unchanged |
| G7 lint, types | `ruff check .`, `ruff format --check .` (whole tree), `mypy` (main `.venv`) | 0 findings, 0 errors |
| G8 patches | `python3 .claude/skills/s19-refactor/patch_noop.py .` | exactly 1 flag, the baseline `tests/test_f8_platform_refs.py:245` |
| G9 architecture | `codehealth arch` | violations and cycle edges equal to WO-0's (102; 1 cycle, 11 edges at 9abd491c) or fewer |
| G10 registry | `scripts/registry_builtin.py --check`, `tests/test_f1_builtin_identity.py` | PASS (MM after its re-pin; no other WO moves `registry_sha256`) |
| G11 (PC) | the source-reading falsifier of 4.3 | the appended import fails the test; reverted |
| G12 (M1, M2, MM) | identity commit (a), (b) | counts PASS; only `/model_version` differs; only the three named pins move |
| G-END-R | one `reviewer` over `git diff <CH07 base>..wp/CH07` read with `--color-moved=zebra`, the G1/G2 JSONs, every `DECISION CH07-*` | no must-fix open; should-fix items fixed by a fresh engineer, then G3, G4, G7 again |
| G-END-T | PERF timing pilot, CH07 base against CH07 head, quiet slot (LINE07 "Runs") | no fixture's median wall above 1.03 x base; not measured = recorded as not measured, not as a pass |
| G-END-M | merge: manifest `evidence/CH07/<commit>/manifest.json` with its harvest rows (LINE07 rules), main merged in, CI green on all four legs, F0 on main after the merge | as LINE07 standing merge approval |

Limiting cases the suite already covers and the reviewer should confirm are exercised after the moves: C = 1 (PC's
`phase_check` path, `tests/f5/test_phase_check_c1.py`), an incipient slot (`implicit_rows`, `_local_block`,
`tests/w3/test_w3s1_beta_rows.py`), the Rachford-Rice stop rule and pass order with pi > S (`tests/f5/test_rr_stop.py`),
TV/TBETA free variables (`_tv_row`, `_beta_row`), the X09 pure route on and off (`tests/x09`), the early union on and
off (`tests/f5/test_fl1_early_union.py`).

## 7. Risks and open questions (each with a default)

1. **Concurrent edits to the six modules** (fact). A restructure conflicts with any branch that edits the same file;
   on 2026-12-19 only wp/PERF-VCM (this branch's base) touches `model.py`. Default: before briefing a WO the
   orchestrator runs `git log --oneline <WO base>..main -- <module set>` and lists open `wp/*` branches touching it;
   a WO starts only on a module no open branch edits, and main is merged into wp/CH07 only between WOs (then WO-0's
   step (2) is re-run and a hashed merge gets a `MERGE_CH07_<n>_MOVED` re-take).
2. **Full suite not green at base** (fact, settled by WO-0). Default: G2 judged against WO-0's standing set as stated;
   the orchestrator decides whether a standing failure needs its own item.
3. **Targets too ambitious for the context cap** (fact). The ceilings assume every brain function is split to
   cognitive <= 15 pieces. Default: a WO that hits the cap commits complete steps and a continuation WO finishes;
   a target missed at the continuation's end is recorded as a miss with the measured number, never relaxed.
4. **Restructure mode for the three `large_file` modules** (user's preference). Splitting `v2_compiled_run.py` (start
   family to `v2_start.py`), `v2_certificate.py` and `model.py` by file needs public names to move with re-exports,
   that is, restructure plans in `.codehealth/`. Default: not in CH07 (D1); a later code-health item if the user
   wants the file smells gone.
5. **PERF timing slot** (fact or preference). Default: G-END-T runs once in a quiet slot before the reviewer; if none
   is available within one day, the reviewer judges section 2.6 by reading and G-END-T is recorded "not measured"
   for REL070's PERF check.
6. **`codehealth docs` references to moved private names** (fact). Docs outside the records list that name
   `multiphase._rachford_rice` or the moved saturation helpers will warn. Default: fixed in each WO's docs commit;
   records (ADRs, decisions, design history, briefs) are never edited.
7. **Count harness fields** (fact). If `counts_equal.py` finds a difference outside `via`, `caller`, `model` and the
   named digests, it is a real change of the evaluation sequence: STOP and bisect the WO's src commits with the
   count pilot; never widen the mask. The PERF audit script `scripts/perf_vcm/count_evaluate.py` names sites by
   frame; its site table will show the new helper names (an instrument, not a gate).
8. **A seam not in 2.4** (fact). Default: G8 and G3 catch a patch that became a no-op or a wrapper that broke; the
   engineer then restores the call site in the patched namespace, never edits the test's assertion.
