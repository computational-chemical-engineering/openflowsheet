# X09-WO4: the reactor start for X09's wider box (design note)

Design lane (`architect`), 2026-12-17, branch `wp/X09` at 83227926. Brief `docs/briefs/LINE07-X09-WO4.md`. Authority:
registration `docs/derivations/X09-registration.md` §6 (the five requirements), §8 (X09.R1-R6), §9, §15 rows 4-5;
M02 design note §14.5 D4 (timeout rule), §14.7 (V5); ADR 0070 D4, D8 (a runner is selected by `runner_sha256`; a further
runner loads the hash-pinned `child.py` and never edits it); X02 note §5.6 (that loading pattern). Decisions: X09-WO4-1
to -7 in `docs/X09_DECISIONS.md`. No production code here; X09-WO5 builds and runs it (section 6).

## 1. Problem and scope

v3 (`pymrm-6089593-g2-nz800-s123-v3`, rung V5) accepts T_in ∈ [653.15, 693.15] K. X09 measures W1 = [573.15, 773.15] K,
then W2 = [643.15, 733.15] K (V5's P, H2/N2, inert and flow bounds unchanged), and appends the widest box whose 21
registered points all end `ok` in two full runs as variant v4. This note fixes the start strategy (a new profile), its
runner, v4's document, and X09-WO5's runs, tests and acceptance numbers.

Out of scope: the selection rule, the 21 points and the candidates (§6); P or H2/N2 widening (Q2); M05's `REAL_BOX` and
`c1-loop-real.json` (stay on v3, Q1); the group's model and solver (pinned at 6089593, never patched); warm starts from
another request (X02; forbidden by §6 (1)).

## 2. Constraints and invariants

- **(1) Purity, N6.** The answer is a function of the tube inlet and the variant: no cache, neighbour or clock.
  `execution.timeout_s` stays a kill guard that ends an attempt as a transient failure, never a result; it is sized
  never to bind (5.3).
- **(2) Counts.** Every limit is a number of pseudo-time steps or continuation steps.
- **(3) Identity.** `experiment_key` covers the variant id and its document SHA-256 (`adapters/experiments/request.py`),
  and the document holds `evaluation.profile`; a new profile id keys every v4 request apart from v3's.
- **(4) v3 byte-unchanged and runnable.** v3's `runner_sha256` (0d2c345f…) pins `child.py`'s bytes and `pinned_program`
  selects the packaged script by that hash (ADR 0070 D8). An edited `child.py` leaves `v3.json` byte-equal but makes every
  v3 request fail its handshake (`environment_mismatch`), as v1 and v2 do today. M05 and the real loop run on v3, so
  **`child.py` stays byte-identical** and the new profile gets its own script.
- **(5) R3.** At v3's 21 registered points v4's outlet (five flows, T_out) equals v3's within 1e-6 relative.
- **R4** two full runs bitwise equal. **F0** passes; no M9 file (`models/c1/*.py`, `thermo/pr_c1.py`) is touched.
  **Speed** is a requirement, never bought with a looser check.

## 3. What the probes measured

28 single-point evaluations in the pinned environment (`pymrm-6089593-032a050c6cf3`), quiet host, one thread each, num_z
800, flow 0.0089337 mol/s (the boxes' flow midpoint), y_NH3 0.03, Ar:CH4 3:4. Harness: a scratch script (sha256
ab3a1686ff10d4c9…) that loads `child.py` by path and calls its own `config`, `model_class`, `_accepted`, `_stage`,
`after_s3`, `_round2`, `_defect` and `outlet`, so every stage is the child's code and only the sequence differs.
Script, argument lists, raw JSON and logs: `~/.cache/line07/x09-wo4-probes/` (jobs `x09-wo4-probe1` to `-probe6`
through `.claude/skills/line07/run.sh`). "C" is the continuation of section 5 (steps ≤ 20 K, each an adaptive group
solve warm from the last); "march" is the group's solve with a fixed dt of 0.5 (`solve(dt=0.5)`, which bypasses the
adaptive block and its restore-best rule); "M" is the march as the continuation's fallback at the request. Numbers are
pseudo-time steps; X = refused; walls with the 400-step C count.

| Point (T K, P MPa, H2/N2, y_inert) | Route | Stages | End | T_out (K) | Wall s |
| --- | --- | --- | --- | --- | --- |
| 573.15, 9, 2.5, 0.035 | S1 cold, 400 / **1600** | S1 400X ‖g‖ 1.7e-1 / 1600X ‖g‖ 1.67e-1 | `S1` / `S1` | | 58 / 208 |
| 573.15, 11, 3.5, 0.2 | S1 cold | S1 400X ‖g‖ 1.3e-1 | `S1` | | 82 |
| 573.15, 9, 2.5, 0.035 | C 20 K / C 10 K / C, dt_init 1e-2 | 400X at 593.15 / at 603.15 / at 593.15 (‖g‖ 3e-2 to 6e-2) | `continuation` ×3 | | 104-119 |
| 573.15, 11, 3.5, 0.2 | C 20 K | C 27, 36; 400X at 593.15 | `continuation` | | 108 |
| 593.15, 9, 2.5, 0.035 | C to 613.15, then march at 593.15 | march 978 | `ok` | 730.2773270600263 | 176 |
| 573.15, 9, 2.5, 0.035 | cold march | march 1019 | `ok` | 723.5289966288757 | 135 |
| same | **C + M** | C 26, 29, 400X at 593.15; M 1260 | `ok` | 723.5289967781908 | 317 |
| 573.15, 11, 3.5, 0.2 | **C + M** | C 27, 36, 400X; M 1553 | `ok` | 707.0831581829138 | 362 |
| 573.15, 11, 2.5, 0.035 | **C + M** | C 27, 32, 400X; M 1577 | `ok` | 734.5253428157438 | 373 |
| 573.15, 10, 3.0, 0.1 (T face) | **C + M** | C 27, 29, 39, 400X at 573.15; M 1327 | `ok` | 719.3208176417479 | 330 |
| 643.15, 11, 2.5, 0.035 | S1 cold | S1 400X ‖g‖ 3.0 | `S1` | | 54 |
| same | **C** / C dt_init 1e-2 / cold march (dt 0.5; dt 0.1) | C 25 / C 14 / march 959 (dt 0.1: 3000X) | `ok` ×3; dt 0.1 refused | 759.0396193028673 / …028698 / …0550017 | 70 / 126 / 129 |
| 643.15, 9, 3.5, 0.2 | S1 cold / C | S1 36 / C 26 | `ok` / `ok` | 725.7501285270282 / …293182 | 41 / 57 |
| 733.15, 11, 3.5, 0.035 | S1 cold / C / C dt_init 1e-2 | S1 29 / C 25, 26 / C 13, 13 | `ok` ×3 | 783.2220810373927 / …04147003 / …791217404 | 15 / 129 / 73 |
| 773.15, 9, 2.5, 0.035 | S1 cold / C / C 10 K / C dt_init 1e-2 | S1 31 / C 25-32 ×4 / C 24-28 ×8 / C 12-17 ×4 | `ok` ×4 | 795.2580772759783 / …59819185 / …6262128 / …50903904 | 59 / 50 / 152 / 80 |

**Readings.**
1. **S1's failures are a cycle of the group's solver, not slowness.** 1600 steps reach the ‖g‖ of 400. The verbose log
   of a refused C step at 593.15 K: ‖g‖ falls from 165 to 6.4e-2 in about 50 steps, then grows 0-2 % per step at a frozen
   dt of 0.524 (a ratio below 1.05 neither shrinks dt nor resets the counter); after 10 growing steps the solver
   restores its best state, and that 10-step cycle repeats to step 400. M02 §14.7's bimodal record (31-47 steps or all
   400) is the same mechanism. No count fixes it.
2. **The steady states exist; the transient to them is non-monotone in ‖g‖.** A fixed-dt march, which has no
   restore-best, converges wherever the adaptive solver cycles: 959-1577 steps at every probed point. All states found
   are ignited (T_out 707-760 K for T_in 573.15-643.15 K).
3. **The answer does not depend on the route.** Wherever two routes converge at one inlet, the largest relative
   difference over the five flows and T_out is 1.07e-7 (773.15 K, S1 against C at dt_init 1e-2); cold march against C + M
   at W1's cold corner 2.6e-8; cold march against C at W2's 5.1e-8. The bound is structural: each accepted answer has an
   element defect ≤ 1e-7 (else round 2 polishes it to about 1e-9), and the flows of two answers differ by about the sum
   of their defects, so route differences stay below about 2.2e-7, a factor 4.5 inside R3's 1e-6.
4. **Cost.** A C step: 12-39 pseudo-steps (44 accepted steps), 3-9 s. A march: 125-265 s. The certificate (1-53 s) and
   round 2 are v3's tail, unchanged.

## 4. The decision (X09-WO4-1 to -3)

**Chosen: continuation in T_in from the request's projection onto V5's T interval, with one fixed-dt march at the
request as the fallback** (profile `M01-S123C-v1`, runner `adapters/pymrm/child_cont.py`). S1 and S2 run unchanged at
the anchor inlet (in V5, where v3 is measured); T_in, with the coolant's inlet temperature that the configuration ties
to it, then moves to the request's value in equal adaptive steps of at most 20 K, each warm from the last; if a step is
refused, the rest of the path is skipped and one fixed-dt march runs at the request from the last accepted fields;
S3, round 2, the certificate and every acceptance criterion then run at the request's inlet exactly as in v3.

Why:
1. It reaches every probed point of both cold faces (4 of W1's 9, 2 of W2's 9), where S1 cycles at any count.
2. Inside V5 the path is empty and the calls are v3's, in v3's order: **v4's outlet equals v3's bitwise wherever
   T_in ∈ [653.15, 693.15] K**. R3 holds with zero difference; M05 and M07 numbers are reproducible under either variant.
3. Its semantics are stated: v4's answer is the steady state reached from v3's answer at the projected inlet by
   continuation in T_in and, where a step is refused, by a physical-time march. Where the model has one stable state
   (every probe) that is the state; if it had two, v4 would return the one connected to V5's operating state,
   deterministically.
4. The fallback costs nothing where it is not needed (W2 and the hot face needed none) and is the cheapest route below
   about 605 K that was measured: one march of 1260-1577 steps after a refused C step.

**Rejected.**
- *S1 with a larger step count* (§6's first candidate): refuted, 1600 steps change ‖g‖ by 2 %; it also keeps v3's
  low-inert cycles.
- *The continuation without the fallback*: refused at 593-613 K at all four probed W1 cold points; W1 could not qualify.
- *A cold fixed-dt march everywhere*: 125-135 s per point (v3's S1 takes 8 s) and not v3 inside V5. It stays as WO5's
  independent route for DG1 (section 6).
- *Editing `child.py`* (the literal reading of §15 row 5's file column): supersedes v3, constraint (4). The separate
  script is forced by §6 (4); it places a file, it does not change the registration (X09-WO4-2).
- *S1 on the hot side, continuation on the cold side*: saves one or two C steps (about 10 % of a hot point) for two
  rules and twice the cases. One rule.
- *C steps with dt_init 1e-2*: 12-17 instead of 24-32 pseudo-steps, about 2 s per step, 3-5 % of a point, same answers
  within 7.3e-8. Kept at S2's 1e-6 (X09-WO4-3; Q-B).

**What would falsify it.** A registered point of the selected box refused at `continuation` (both C and M fail); a route
difference above 1e-6 at one inlet (DG1, a branch jump); R3 not bitwise (DG0); an `S1` or `S2` refusal at a W point's
anchor (DG2).

## 5. The design

### 5.1 Profile `M01-S123C-v1` (v4's `evaluation.profile` equals the runner's `PROFILE_C`)

```
{"id": "M01-S123C-v1",
 "anchor": {"T_K": [653.15, 693.15],
            "rule": "T_a = min(max(T_in, 653.15), 693.15); S1 and S2 at the request's inlet with temperature and coolant_temperature set to T_a; at the request's own inlet when n = 0"},
 "S1": <v3's S1, verbatim>,
 "S2": <v3's S2, verbatim>,
 "C": {"parameter": "temperature and coolant_temperature together (the configuration's T_perm_in = T_in)",
       "max_step_K": 20.0,
       "count": "d = |T_in - T_a|; n = 0 if d == 0 else max(1, ceil((d - 1e-6) / max_step_K))",
       "path": "T_k = T_a + ((T_in - T_a) * k) / n for k = 1..n-1, binary64, in this order; step n at the request's own inlet",
       "from": "the previous accepted fields (c, p, T); step 1 from S2's",
       "solver": "group SOLVER_1D with num_timesteps 100", "dt_init": 1e-06,
       "acceptance": "group solver_acceptance, STEADY_STATE_ACCEPT_FACTOR",
       "fallback": {"when": "the first refused step k; steps k+1..n are skipped",
                    "at": "the request's own inlet",
                    "from": "the last accepted fields (S2's when k = 1); the refused step's state is discarded",
                    "solver": "group solve with a fixed dt (solve(dt=...)), no adaptive dt",
                    "dt": 0.5, "max_steps": 4000,
                    "acceptance": "group solver_acceptance, STEADY_STATE_ACCEPT_FACTOR"},
       "refusal_stage": "continuation (the fallback refused)"},
 "S3": <v3's S3 with its round2, verbatim>,
 "acceptance": ["the continuation accepted (every step, or the fallback)", <v3's four criteria, verbatim, in order>]}
```

No top-level `start` member (ADR 0070 D4: v4 is not start-capable). Paths: 573.15 K → T_a 653.15, 633.15, 613.15, 593.15,
573.15 (n = 4); 773.15 → 713.15, 733.15, 753.15, 773.15; 643.15 → 643.15 (n = 1); 733.15 → 713.15, 733.15. The 1e-6 K in
`count` absorbs the representation error of decimal kelvins (an 80 K span is 4 steps however 573.15 rounds; a span of one
ulp is one step). C's count of 100 is 2.6 × the largest accepted step (39) and makes a refused step cost about 20 s, not
80; the march's 4000 is 2.5 × the largest (1577) at dt 0.5 (dt 0.1 did not converge in 3000). Worst case:
400 + 400 + 4 × 100 + 4000 + 400 + 400 = 6000 pseudo-steps.

### 5.2 The runner `adapters/pymrm/child_cont.py`

- Loads `Path(__file__).with_name("child.py")`; checks its SHA-256 against the literal `BASE_CHILD_SHA256 =
  "0d2c345f1d414c457e047f698b9e6a3235701b91c4990ef2300d4375f753d893"` first (mismatch: one stderr line, `os._exit(72)`);
  executes it with `importlib.util.spec_from_file_location("ofs_pymrm_child_base", …)` (its `__main__` block does not run).
  Its own `runner_sha256` pins the literal, so v4 pins `child.py` transitively. Standard library only besides that load.
- Module level: `PROFILE_C`; `continuation_path(t_in) -> (t_a, path)` (5.1, pure); `at_temperature(tube, t) = {**tube,
  "temperature": t, "coolant_temperature": t}`; `_configuration_c` (the base's with `PROFILE_C`); `main_c` (the base
  `main` with its own file hash, `_configuration_c`, `ContReactor`, and one more evidence switch,
  `OFS_EVIDENCE_COLD_MARCH = "1"`, read like the base's two and keyed by the fingerprint's `env_allowlist` as they are).
- `ContReactor(base.Reactor)`. `__init__` adds `PROFILE_C["C"]["dt_init"] == settings.DT_INIT_1D`, else `MismatchError`.
  `_window` replaces the base's:
  1. `t_a, path = continuation_path(float(tube["temperature"]))`; `diagnostics["continuation"] = {"anchor_T_K": t_a,
     "path_T_K": path, "fallback_from_T_K": None}`; `anchor = tube if not path else at_temperature(tube, t_a)`.
  2. S1, S2: the base `_window`'s code with `anchor` for `tube`.
  3. `stages["C"] = []`, `stages["M"] = None`; for k = 1..n: `step_tube = tube if k == n else at_temperature(tube, T_k)`;
     `config, meta = self.config(step_tube, y_in)`; `model(config=config, c=prev.cpT[..., :5].copy(),
     p=prev.cpT[..., -2].copy(), T=prev.cpT[..., -1].copy())`; `solve(num_timesteps=100, dt_init=1e-6, return_status=True,
     verbose=0)`; append `self._stage(…)` plus `"T_K"`. Accepted: `prev` is this model. Refused: set
     `fallback_from_T_K = T_k`; build the model at `tube` (y_in) from `prev`'s fields; `solve(dt=0.5, num_timesteps=4000,
     return_status=True, verbose=0)`; `stages["M"] = self._stage(…)` plus `"T_K"`; refused → return `"continuation"`;
     accepted → `prev` is the march's model; leave the loop.
  4. S3, `after_s3`, `outlet`: the base `_window`'s tail verbatim on `prev` with the last `meta`; the outlet at
     `float(tube["temperature"])`, `float(tube["coolant_temperature"])`.
  With `OFS_EVIDENCE_COLD_MARCH = "1"` (evidence only): steps 1-3 are replaced by the march of step 3 built at `tube` with
  no fields (the inlet state), recorded as `stages["M"]`; then step 4.
  The base `evaluate` (acceptance order, `model_exception` window, `nonfinite` screen) is inherited; C and M lie inside
  the window. With n = 0 the calls, arguments and inlet dictionaries are the base's, so the outlet is bitwise v3's.
- `adapters/experiments/backends.py`: `CHILD_SCRIPTS = ("child.py", "child_cont.py")`. Nothing else in the package.

### 5.3 v4's document: v3's, with exactly these members changed

| Member | v3 | v4 |
| --- | --- | --- |
| `variant_id` | `pymrm-6089593-g2-nz800-s123-v3` | `pymrm-6089593-g2-nz800-s123-v4` |
| `boundary.hard_domain.T_K` | [653.15, 693.15] | the selected box: [573.15, 773.15] (W1) or [643.15, 733.15] (W2) |
| `evaluation.runner_sha256` | 0d2c345f… (`child.py`) | sha256 of `child_cont.py` |
| `evaluation.profile` | `M01-S123-v2` | `PROFILE_C` (`M01-S123C-v1`) |
| `execution.timeout_s` | 450 | ceil to 10 s of max(120, 3 × the slowest `wall_s` of any v4 evaluation inside the selected box (both runs, any outcome), 1.5 × (6000 × the largest measured seconds per pseudo-step + 2 × the slowest certificate)) |
| `accuracy.measured_path_independence_rel` | 1.56e-8 | max(1.56e-8, DG1's largest difference), 3 significant digits, rounded up |

Everything else is byte-equal (`data_domain`, `coupling`, environment, overlay, configuration, `precision_floor_rel`
1e-6, the discretization estimate). The timeout's last term keeps D4's reason (a timeout never turns a deterministic
refusal into a transient failure) for a refused march at an unmeasured inlet; expected 2000-3000 s. The provisional
document `benchmarks/x09/variant-v4-provisional.json` (never registered; M02 §14.5 D4 precedent) is v4 with `variant_id`
`…-v4-provisional`, `hard_domain.T_K` [573.15, 773.15] and `timeout_s` 3600. The registry gains the v4 row only.

**§6 (1)-(5).** (1) `continuation_path` reads only T_in and constants; every model is built in the attempt from the
request. (2) Steps and pseudo-steps are counts (5.1). (3) `M01-S123C-v1` is in v4's document, whose hash is in every key
and whose profile id is in `provenance()["profile"]`. (4) `child.py`, `v3.json` and v3's registry row are untouched; v3
still selects `child.py`. (5) R3 is bitwise by the n = 0 identity (DG0).

## 6. X09-WO5's work order (Opus, workstation; one `reviewer` pass after)

**Files.** `src/openflowsheet/adapters/pymrm/child_cont.py` (new); `adapters/experiments/backends.py` (`CHILD_SCRIPTS`);
`benchmarks/x09/variant-v4-provisional.json`; `benchmarks/x09/reactor_box.py` (modelled on
`benchmarks/m02/g11_coverage_v3.py`: process pool, fresh store per point, boundary and direct paths); record
`benchmarks/x09/reactor-box.json`; after selection `adapters/variants/pymrm-6089593-g2-nz800-s123-v4.json` and its
`registry.json` row; the tests below; ledger rows (registration §11); `docs/X09_DECISIONS.md`.

**Tests (default gate, no environment).**
- T1 `BASE_CHILD_SHA256` == sha256(`child.py`) == v3's `runner_sha256`; a copy beside an edited `child.py` exits 72.
- T2 `PROFILE_C` == the provisional's and v4's `evaluation.profile`; its S1, S2, S3 == `child.PROFILE`'s; no top-level
  `start` (`start_capable` False); C's `dt_init` == 1e-6.
- T3 `continuation_path`: the four paths of 5.1 (values as the formula computes them; the last is the request's float);
  653.15, 673.15, 693.15 → n = 0; `nextafter(653.15, 0)` → n = 1; spans of 80 K ± 1 ulp → 4.
- T4 the window with the stub reactor of `tests/test_m02_pymrm_child.py` (`_stub_reactor`): call order and the T and
  start fields of every solve; step n uses the request's tube; refused step k → one march at the request from step
  k−1's fields, then S3 on the march's model; refused march → `not_accepted(continuation)`; n = 0 → the base's calls
  exactly; an exception in C or M → `model_exception`; the cold-march switch → one march from no fields.
- T5 `pinned_program`: v3 → `child.py`; v4 and the provisional → `child_cont.py`.
- T6 `test_m02_variants.py` G6 (b) with "current" = "holds a packaged script's hash", CURRENT_IDS = (v3, v4); v4 = v3
  with exactly 5.3's six members changed (the `test_d4` pattern).
- T7 the child AST test accepts the one by-path load in `child_cont.py`; the protocol-literal test covers it; no module
  of the package imports either script; `tests/data/t07_global_state_allowlist.json`'s `_packaged_child_sha256` entry
  names both scripts.
- T8 R5 on the registered v4, boundary only: T_lo − 1 K and T_hi + 1 K → `out_of_domain` naming `T_K`; y_inert 0.034 →
  naming `inert_min`; no outlet.
- T9 `tests/x09/test_x09_reactor_box_record.py` (the `test_m02_g10_record.py` pattern): judges R1-R4, R6, DG0-DG2 and the
  selection from the record; the record names the runner's, the provisional's and v4's hashes.

**Runs.** A smoke run first (minutes): the V5 centre under the provisional v4 and under v3, outlets bitwise equal. Then
one job: `LINE07_EXPECT=5400 LINE07_CORES=12 .claude/skills/line07/run.sh x09-wo5-box <venv>/python
benchmarks/x09/reactor_box.py --variant-file benchmarks/x09/variant-v4-provisional.json --runs 2 --workers 12 --out
benchmarks/x09/reactor-box.json`, holding
- per full run (×2), boundary path, provisional v4: the 60 distinct inlets, W1's 21, W2's 18 not shared with W1 (the
  centre and its flow edges are common), and V5's 21 from `g11-coverage-v3.json` (8 V5 floor corners, 8 V3 0.2-inert
  corners, `B3-centre` at three flows, `m05-T653.15`, `m05-T693.15`), each inlet as recorded there;
- once: V5's 21 under v3 (boundary; R3's reference); the 36 W inlets with T_in outside V5 under v3 by the direct path
  (domain check bypassed, as G11v3's direct points: the S1 candidate's record and a DG1 route); the same 36 under the
  provisional v4 with `OFS_EVIDENCE_COLD_MARCH=1` (direct path; the second DG1 route).

Expected wall time on this host (probes × 1.4 for 12 workers; W1's nine cold-face points about 300 s each with C's
count of 100): 20-25 min per full run, 15-20 min for the single runs, about 60-70 min in all. One summary line: the
selected box, R1-R6, DG0-DG2, the largest DG1 difference, the largest C and M step counts.

**Assertions and acceptance numbers.**
- R1: per candidate, its 21 points `ok` in run 1 and in run 2; §6's rule unchanged, applied to the record in the order
  W1, W2. R2: at every `ok` point, the boundary's `defect_rel` ≤ 1e-6 and |n_out/n_in − 1| ≤ 1e-6 for Ar and CH4.
- R3: 21/21 V5 points within 1e-6 relative of v3; **DG0: 21/21 bitwise**.
- R4: run 1 = run 2 bitwise at all 60 inlets (outcome, stage, `tube_outlet`, envelope values; never wall times).
- R5: T8. R6: no `nonfinite`, no `error`, every `not_accepted` stage in {S1, S2, continuation, S3, certificate, backflow,
  nonpositive_flow, model_exception}.
- **DG1**: at each of the 36 inlets, every pair of accepted outlets among {v4, v3-direct, cold march} differs by ≤ 1e-6
  relative over five flows and T_out (expected ≤ 2.2e-7; probes 1.07e-7). **DG2**: no W point ends `S1` or `S2`.
- Margins, reported, not gated: the largest accepted C step (probes 39 of 100) and march (1577 of 4000).
- A DG miss stops WO5 before registration and goes back to the design lane; it never changes the selection.
- Expected, not assumed: W1 selected if its five unprobed cold corners and its hot face behave as the probed ones.
- Then register v4 (5.3); run T5-T8 on it, the touched suites (`test_m02_variants`, `test_m02_pymrm_child`,
  `test_m02_wo12b_v3`, `test_m02_experiments`, `test_x02_wo4_external`, `test_t07_global_state`), the LINE07 surface
  suites and F0. No box: no v4; `child_cont.py` and its `CHILD_SCRIPTS` entry leave the package (X02 WO-6 precedent),
  the record and the provisional stay as evidence, N7 to the user.

**F0.** No measure reads `child*.py`, `backends.py`, variant files or `registry.json` (`benchmarks/f0/corpus.json` pins
none; M9's files are `models/c1/*.py`, `thermo/pr_c1.py` and the like, untouched). Expected `--check` PASS with nothing
moved; a moved item is a WO5 bug. M05, M07 and the real loop stay on v3: no study or served number moves.

## 7. Risks, open questions (each with a default), and what does not follow

- **Q-A** (*needs a fact*) Uniqueness of the steady state: three probed inlets, two independent routes each (2.6e-8,
  5.1e-8, 1.07e-7). *Default:* DG1 measures it at all 36 new inlets; nothing more.
- **Q-B** (*the user's preference, speed*) dt_init 1e-2 for C steps saves 3-5 % of a point. *Default:* 1e-6.
- **Q-C** (*needs a fact*) A larger march dt (1.0 or 2.0) might halve the march's 125-265 s; only 0.5 (converges) and
  0.1 (does not in 3000) are measured. *Default:* 0.5. Changing it is a new profile id and new runs.
- **Q-D** (*needs a fact*) The march count 4000 is 2.5 × the largest seen at five W1 cold points; an unprobed corner may
  need more. *Default:* 4000; WO5 reports the margin; a refusal there is a typed `continuation`, and W2 follows by rule.
- **Q-E** (*the user's preference*) v4 as M05/M07's reactor (registration Q1). *Default:* no.
- **Risk** The bitwise R3 proves the n = 0 identity, not start independence; that rests on DG1. **Not established:** the
  reactor's correctness at the new faces (outside [643.15, 733.15] K results are `extrapolated`); the discretization
  estimate there (v3's, measured at the nominal state, carried unchanged); behaviour between registered points; why the
  ignited state persists to 573.15 K (a property of the group's model, not checked against data).
- **STOP points:** none. The registration is executable as written; the one departure is the runner's file
  (X09-WO4-2), forced by its own §6 (4).

## 8. Amendment R1: hot-side fallback

Design lane (`architect`), 2026-12-17, at c30df860. Card `ofs-line07-x09-n7` (A, VERIFIED); brief
`docs/briefs/LINE07-X09-R1.md`; evidence X09-WO5-1..9 and job `x09-r1-probe` (log and script, sha256 731de3104eb43b10…,
under `~/.cache/line07/`). §6's selection rule, the certificate (20 steps, 1e-3) and §6's acceptance numbers stand.

### 8.1 The cause (measured)

The certificate marches 20 implicit steps at `dt_max` from S3's state and compares the KPIs; the outlet is read after
that march. At the three refusals the march moved `NH3_prod_out` by 1.08e-3 to 1.13e-3 (X_H2 by 2.5e-4): S3 stopped
short of the steady state, δ₁ (9.3e-8 to 9.6e-8) kept round 2 off, and certificate₁ decided. The probe ran
`child_cont.py`'s window at the exact inlets (certificate₁ bitwise WO5's), then the sequence of 8.3:

| Inlet | cert₁ | round 2 | cert₂ | cert repeated, no round 2 | outlet vs v3-direct / cold march | T_out (K) |
| --- | --- | --- | --- | --- | --- | --- |
| W1-10 | 1.128e-3 | 1 step | 2.235e-8 | 1.03e-6 | 4.72e-8 / 2.84e-8 | 795.6860266427276 |
| W1-20 | 1.099e-3 | 1 step | 7.927e-8 | 9.96e-7 | 6.29e-8 / 2.80e-8 | 794.4600668233126 |
| W2-14 | 1.075e-3 | 1 step | 5.064e-8 | 7.22e-7 | 1.61e-8 / 1.61e-8 | 783.2220804146035 |

Round 2 addresses the drift, though certificate₁'s march does most of it (1.1e-3 to about 1e-6); round 2 lowers it 10
to 50 times more and moves the outlet toward both independent routes (1.2e-7 to 1.6e-7 from v3-direct after
certificate₁ alone). In WO5's record, wherever round 2 ran on any route, the deciding drift is 6.4e-10 to 2.2e-4 (77 entries).

### 8.2 Decision (X09-R1-1)

**Chosen: (b), a round-2 trigger after the continuation start.** When the C path is not empty, certificate₁ refuses
and δ₁ ≤ 1e-7 (v3's trigger did not fire), S3's round 2 runs verbatim on the same object; S3's acceptance becomes its
convergence and the repeated certificate decides. This is v3's round-2 sequence (§14.6 E1) with one more trigger; at
most one round 2 per evaluation.

Rejected: *(a) S1 fallback*: v3-direct passes at the three at drift 8.02e-4, 9.02e-4, 1.79e-4, the margins that just
failed, adds a second full route, and DG1 there would compare v3-direct with itself. *Round 2 after every C start*: a
second certificate (up to 53 s) at all 36 outside inlets, every outside outlet moves; the refusal trigger costs about
45 s only where it fires. *Certificate repeated without round 2*: not the card's option; 10-50 times the drift.

### 8.3 The change

- `PROFILE_C`: `id` `M01-S123C-v2`; all members verbatim plus `"round2_after_C": {"when": "the C path is not empty,
  certificate₁ refused and δ₁ <= S3.round2.defect_threshold", "polish": "S3.round2 verbatim on the same object",
  "accepted": "S3 is accepted iff round 2 converged; the repeated certificate decides", "at_most": 1}`.
- `ContReactor._polish`: when `base.after_s3` returns `"certificate"` with `stages["S3"]["round2"]` None and
  `diagnostics["continuation"]["path_T_K"]` not empty, a new method runs `after_s3`'s tail (child.py 575-584) on
  `second`, adding `record["trigger"] = "certificate"`. `child.py` is untouched; inside V5 and under the cold-march
  switch the path is empty, so only v3's trigger applies.
- v4's document and the provisional: `evaluation.profile` and `runner_sha256` follow. The worst case (6000
  pseudo-steps, two certificates) and §5.3's timeout formula are unchanged.

### 8.4 What stays bitwise

`child.py`, v3, R3/DG0 and R4 as before. **DG3**: against WO5's record (copied unchanged to
`benchmarks/x09/reactor-box-wo5.json`), the 93 single-run entries and the run-1/run-2 entries at the 58 other inlets
are bitwise equal (outcome, stage, step counts, certificate values, `tube_outlet`; never wall times): the trigger fires
only where certificate₁ refused with δ₁ ≤ 1e-7, in WO5 exactly the three. There the entries are expected bitwise equal
to the table; a difference is investigated before registration.

### 8.5 Risk: a second certificate hiding a wrong answer

The deciding certificate is measured on the reported state with v3's march and threshold; a state still moving, or
on another branch, fails it or DG1. Only the claim that S3 alone converged is given up. **DG4**: wherever the trigger
fires, cert₂ ≤ 1e-5 (probes ≤ 7.9e-8) and DG1 ≤ 1e-6 against both independent routes (probes ≤ 6.3e-8), so a pass is
convergence, not a second draw.

### 8.6 Work order X09-WO7 (Opus, workstation; the package's one `reviewer` pass after)

1. X09-WO5-8's paydown in `child_cont.py`, structure only (T1-T5 pass unchanged).
2. The trigger with tests: T2 (id, new member); T4 stub cases: certificate₁ refused at n ≥ 1 (S3, certificate, round2
   on the same model, certificate, outlet; trigger recorded), then cert₂ refused (`certificate`), round 2 unconverged
   (`S3`); at n = 0 or cold march no round 2; δ₁ > 1e-7 with cert₂ refused: no second round 2. Provisional updated.
3. `reactor_box.py`: `round2_trigger` and certificate₁'s drift recorded; DG3, DG4 summarised, judged by T9. §6's job
   unchanged (about 40 min).
4. Acceptance: R1 W1 and W2 21/21 in both runs (W1 selected by the unchanged rule); R2 as §6; R3 and DG0 21/21
   bitwise; R4 61/61; R6, DG2 none; DG1 ≤ 1e-6; DG3; DG4. A DG miss stops before registration. Then §6's registration,
   T6, T8, suites, F0, pre-push checks; `child_cont.py` debt at most 4.0; decisions X09-WO7-n.
