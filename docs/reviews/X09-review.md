# X09 review (design lane, `reviewer`, once for the package)

Brief `docs/briefs/LINE07-X09-review.md`; diff `df7879d6..b2c1e8b1` on `wp/X09`. Run here, serial, thread pins 1,
`PYTHONPATH=src:.:scripts`: `scripts/doc_pages.py --check` (up to date); `tests/test_doc_pages.py
tests/test_m02_schemas.py tests/test_m04_study_job.py` 36 passed; whole-tree `pytest --collect-only tests` 24529
collected, rc 0; `ruff check .` and `ruff format --check .` clean; `codehealth diff --base main` 711.50 -> 759.60
(multiphase.py 517.8 -> 564.8, v2_compiled_run.py 191.9 -> 192.0, child_cont.py 0.0 -> 1.0). Two probe scripts
(route on vs `_PURE_SATURATION = False`, five-component C1 face on `cubic.pr-v1`, one component fed); not committed.
The reactor box was not rerun; it is judged from `benchmarks/x09/reactor-box.json`.

**Verdict: one must-fix (M1). Fix it, then merge after the usual CI run. The other findings can ride in the same round.**

## Must-fix

**M1. The saturation route fails on pure-component PH/PS flashes that the core answers when T_sat(P) lies outside the
T box.** Location: `src/openflowsheet/phase/multiphase.py:1864-1872` (`_saturation`'s exit) and `:1931`
(`_pure_spec` falls back only on `saturation_absent`). The bracket starts at `t_box` = (150, 1500) K. If three roots
exist at 150 K but T_sat < 150 K, f > 0 at every evaluation, so the bracket shrinks onto 150 K and
collapses. Because `three` is True, the route raises an untyped `FlashError` ("no convergence in 44 steps on [150.0,
150.00000000007674]"). `_pure_spec` does not catch that error. Measured with z = e_CH4 and the inlet vapour at 300 K:

| Case | route (default) | core (route off) |
| --- | --- | --- |
| CH4 PH, 1e5 / 5e5 / 1e6 Pa | FlashError, 44 evals | vapour, T = 300.0 K, 137-138 evals |
| CH4 PS 2e6 -> 5e5 Pa | FlashError | vapour, T = 212.19966933 K, 164 evals |
| NH3 PH 10 Pa | FlashError | vapour, T = 300.0 K |

So a pure-methane valve or compressor at 1 to 10 bar, an everyday stream, now gets an error where it used to get an
answer. This is a change in a discrete result that §8 and Amendment 7 (64-o: "Discrete results are equal at every
measured state") never measured. Related defects in the same exit:
- (b) When saturation exists but lies outside the box and the box holds no three-root point, the request is refused
  `saturation_absent`. That claims no saturation exists, which is false. Example: N2 PBETA at 1e6 Pa, where
  T_sat ≈ 104 K is subcritical. For PH/PS this case happens to answer correctly through the fallback.
- (c) PBETA/TBETA with the saturation just outside the box end in an untyped "no convergence" error (CH4 PBETA 5e5 Pa,
  NH3 TBETA 170 K with P_sat < 1e3 Pa).

Minimal correction: classify the collapse. A collapse strictly inside the box (the supercritical character boundary)
stays `saturation_absent`. A collapse at an untouched box end, with P < the record's P_c (T < T_c for TBETA), means
the saturation lies outside the box:
- `_pure_spec` then takes the one-phase leg over the box on the root that is stable at that end: the largest root
  when T_sat is below the box, the smallest when it is above.
- `_pure_beta` raises the core's out-of-box `FlashError` (`_spec_bracket`'s "the spec is outside the box").

Tests to add:
- CH4 PH at 1e5, 5e5 and 1e6 Pa, and CH4 PS 2e6 -> 5e5 Pa, with the route on equal to the route off within (γ),
  every discrete field equal.
- N2 PBETA at 1e6 Pa is not `saturation_absent`.
- `x09_fl1_probe.py` still prints `claims OK`.

The fix edits a compiler module, so `COMPILER_SHA256_PIN` and the PERF `model_version` re-pins move again. Do it as one
registered re-take.

## Should-fix

**S1. Speed: no-saturation exits cost about 44 evaluations** (`multiphase.py:1799-1872`). A supercritical feed or one
with T_sat below the box bisects down to 1e-12 relative before it falls back. Measured: N2 PH at 1e6 Pa took 53
evaluations with the route against 58 for the core; Ar at 4e6 and 4.6e6 Pa took 54 and 55; NH3 PH at 1.5e7 Pa took 57.
Pure H2 and N2 streams are common in the loop. Once M1 classifies the box end, it can also exit as soon as an
evaluation at a box end shows one root on the side that rules out saturation, or when P > P_c(record)·(1 + 1e-2).
Inside that margin the bisection stays as it is. The answer does not change; only the evaluation count does.

**S2. Code health:** multiphase.py rises by 47.0 with no logged reason (rule LINE07-CH-1). X09-WO5-8 and X09-WO7-8 only
say the rise belongs to earlier WOs, and the manifest points to CH07. Breakdown: `_saturation` 31.0 (cognitive 42,
nesting 4), `_pure_spec` 5.0, `_pure_beta` 5.0, `_one_phase` 3.0, plus the rest in `_spec_flash`. Splitting
`_saturation` changes no numbers. Pull out the three-root step (f, slope, side) and the one-root step (side by
character), and do it in M1's fix round, because that round re-pins the compiler digest anyway. Otherwise log a
DECISION giving the file, the +47.0, the reason and CH07 as the paydown item.

## Rulings

**Q2 (X09-WO2-1), `vapour_like` / `liquid_like`: keep. Not a must-fix.**
- The tokens are the existing character vocabulary: `FaceFlash.characters` and `units_v2/routing.py:136` (`Phase.character`,
  Q4.R9).
- They cannot collide with phase-model names, which are upper case (`FLUID`, `VAPOR`, `LIQUID`).
- On a `single` face β by model name cannot be posed.
- The British "vapour" follows the character axis. The family `VAPOR` is a separate, older axis.

Exact change: update the `flash_face` docstring (`multiphase.py:1436`, "β is the amount fraction of the slots of the
phase model `phase`") to add: on a `single` face at C_active = 1, `phase` may also be `vapour_like` or `liquid_like`,
and β is then the amount fraction on the roots of that character. Anywhere else such a token is refused
`construct_unavailable`.

**Q4 (X09-WO7-6), `timeout_s` 7560: keep. Not a must-fix.**
- §5.3's formula was fixed before the run, and 7560 is what it gives as written.
- Choosing another rate estimator after seeing the number would change the rule after the data.
- A longer timeout never turns a refusal into a transient failure (D4). Its only cost is wall time on a hung
  evaluation.

Record in the decisions file for the next variant: take the rate term over stages of at least 10 pseudo-steps, since
the 0.819 s comes from a one-step round 2 whose time includes setup. With that rule the timeout would be about 2500 s.

## Answers to the brief's questions

1. **The saturation route.**
   - Matches §4 and 64-o: when it fires (`_pure`), Edmister's seed, the safeguarded Newton (signs checked: f' > 0 in T,
     Z^L − Z^V < 0 in ln P), the 1e-12 target, the lever rule, β = 0 and β = 1 giving the same T, and the record.
   - Residual and Jacobian: the closure and the implicit rows run at the returned state with the core's slot set, so
     they describe the same function.
   - Differences from the core: M1.
   - Notes N1-N3 below.
2. Ruling above.
3. **The A13 fix (`v2_compiled_run.py`)** is correct. For a revision without a derived specification,
   `_derived_kinds` and `_derived_values` are empty and `_declared_spec` only short-circuits ids in `compiled.derived`,
   so nothing else on main changes. The compiler refuses an instance that owns `<S>~x[X]`, so `kinds.update` cannot
   overwrite an entry.
4. **The reactor start and box.**
   - `child_cont.py` follows §5.1-5.2 and R1:
     - path and count;
     - `step_tube` at k = n;
     - the C solve with 100 steps from `dt_init`;
     - the march from the last accepted fields, dt 0.5 and 4000 steps;
     - at n = 0 the base's calls.
   - `_round2_after_c` tests "round 2 did not run", which matches δ₁ ≤ threshold because `child.py:572` sends a NaN to
     round 2.
   - The record agrees. Across 215 entries `round2_trigger == "certificate"` appears only at run1/run2 i10, i20 and
     i35. DG3 compared 209 entries with no differences, and T_out equals the probe's.
   - W1 was selected by §6's rule, unchanged. The user signed the rerun (card `ofs-line07-x09-n7` A), and R1 restates
     the rule.
   - Caveat for the record: the trigger was designed on the three failing inlets. Their pass rests on DG4 (cert₂
     ≤ 7.93e-8, outlet within 6.29e-8 of two independent routes), not on the 21/21 count.
   - Timeout ruling above.
5. **Catalogue and docs:** all green (see the header).
   - The conftest clash was fixed by `tests/x09/__init__.py` (X09-WO3-2). The conftest is now `x09.conftest`, and the
     whole-tree collection that `scripts/check.sh` runs collects cleanly, so CI is not affected.
   - Without `PYTHONPATH=src`, `test_x09_v4_variant.py` fails at collection because main's installed package lacks
     v4. That comes from the local venv, not from CI.
6. Code health: S2.
7. **The manifest** claims no more than the evidence. Status is `tested`, not reviewed. I spot-checked R1-R4, DG0 and
   DG3 against the box record's summary, and they agree. The 8 limitations disclose the timeout, the naming, the debt
   and the main-side KeyError. After M1 the manifest needs a re-take at the fix head, with the harvest step.

## Notes

- **N1.** `multiphase.py:1901`: `_one_phase` returns `t − delta` with the root index found at `t`. The index can
  only be wrong if a root count changes within 1e-13·T. Separately, the first evaluation at `start` is not clamped to
  the bracket: a subcooled target below 150 K, or a vapour target above 1500 K, can be returned outside `t_box`,
  where the core reports "outside the T box". Clamp `start` into the bracket.
- **N2.** `tests/x09/test_x09_route.py` never asserts the `pure_saturation` record. Nothing proves that the v2 route
  takes the saturation path; `ExactEvaluate.__getattr__` forwards `critical_constants`, so it should. Add the
  assertion to A12.
- **N3.** At P just below P_c,EOS the three-root interval narrows towards the bracket's 1e-12 collapse width. No state
  is registered there (NH3 PH at 1.13e7 Pa converged in 17 evaluations).
- **N4.** `adapters/experiments/backends.py:89` still names the profile `M01-S123C-v1`; it is `M01-S123C-v2` since
  R1.
- **N5.** `docs/X09_DECISIONS.md:398` cites an abbreviated ledger path that does not resolve.
  `docs/design/X09-reactor-start.md:292` cites `docs/briefs/LINE07-X09-R1.md`, which exists on main only and resolves
  after the merge.

## Not examined

- The 50-digit reference generator (`x09_reference.py`) and A15's HEOS comparison.
- `reactor_box.py`'s judging code beyond the summary it wrote.
- The FL1 (a)/(b) split, beyond the try/finally restore of the switches.
- The route cases' std-unit wiring (A12) beyond their results.
