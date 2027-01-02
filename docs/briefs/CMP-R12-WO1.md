# CMP-R12-WO1: run the registered comparisons of rows 1 and 2

Lane: build (Opus engineer). Branch `wp/CMP-R12`. **Authority: `docs/derivations/CMP-R12-registration.md`** (below: R) and `benchmarks/cmp/r12_registration.json`.
Read R in full first; S03 section 7 and S09 section 10 for the evidence layout; `scripts/s10_idaes_comparison.py` as the pattern. Where this brief and R differ, R holds.
Do not choose a tolerance, a setting, a state or a model: those are R's. Something R gets wrong is reported, not worked around. Do not spawn sub-agents.

## Rules that decide whether the result counts

1. **Order of commits** (R 7): the registration is committed; then part C, the tool-only run; then an amendment of R if the floor asks for it (design lane); then part D. Until part C is committed, compute, print or look at no difference between a tool's number
   for a registered state and an expectation or a value of ours. Look only at convergence, rules 0 to 2d and |A − B|.
2. A tool script reads `benchmarks/cmp/r12_inputs.json` and `r12_probes.json`, never `r12_registration.json`. `r12_inputs.json` has no expectation.
3. A pair that does not converge or cannot be stated is a result with its rule and its number. Try only the starts that R 7 lists.
4. One script at a time through the machine's light queue, thread pins at 1. No test runs a tool. Nothing of a tool's environment is committed.

## Part A: EQ4 as a unit (R 8)

- `tests/x13/test_x13_units.py`: one test, `test_eq4_ammonia_with_an_inert`, after the pattern of `test_duty_at_a_given_temperature`; feed 600 K, outlet 700 K, 15 198 750 Pa, `std.gibbs_reactor`. Expected Q from `r12_registration.json`, amounts from `x13_reference.json`.
- `benchmarks/case-census.yaml`, row EQ4: `status: counted`, `route: 'revision'`, and the note and any derived file as `scripts/case_census.py` wants them.
- `scripts/generator_checks.yaml`: an entry for `scripts/case_census.py`, whose absence fails `tests/test_generator_checks.py` on this branch today (R 14, F4).
- **Accept:** the test passes with R 8's bounds and fails with Q displaced by 5e-3 W; the census tests pass. No file under `src/` changes.

## Part B: TESPy's environment (R 9)

- `spikes/references/tespy-requirements.in` (`tespy==0.12.4`, `coolprop==8.0.0`) and `.lock`, compiled with `uv pip compile --generate-hashes --python-version 3.13 --python-platform x86_64-manylinux_2_28`; a target `tespy` in `scripts/build-reference-envs.sh`; `.venv-tespy` in `.gitignore`;
  section 10 in `docs/reference-environments.md` after the pattern of section 9 (versions, fingerprint, licence of every package from its own metadata).
- **Accept:** two builds from nothing give the same sha256 of `pip freeze`; the lock has the wheel hash `711a100cb48e5aba05f632dc16a0859191a766250760c22b452c4f4bca716cca` for TESPy; no package of it enters `requirements*.lock` or `pyproject.toml`.

## Part C: the tool-only run

- `scripts/cmp_r12_idaes.py`: runs in `.venv-idaes`. Take the models from `docs/derivations/scripts/cmp_r12_probe_idaes.py`, which ran on the probes; give it the case file as an argument and add the raw numbers that rules 2c and 2d need.
- `scripts/cmp_r12_tespy.py`: runs in `.venv-tespy`. `Source`, `Pump`, `SimpleHeatExchanger` (`pr=1`), `Turbine`, `SimpleHeatExchanger` (`pr=1`, outlet `x=0`), `Sink`; no `CycleCloser`. Mass flow from `mass_flow_kg_per_s`; read `.val_SI`; `x` is a mass fraction and equals β for one component.
  The fluid is `water`; the control C-IF97 uses `IF97::water`.
- Each script first solves the probes and stops with exit 1 if one is off by more than 0.1 τ (CMP.A3). Then the registered cases and controls at `A` and `B`.
- Records `evidence/CMP-R12/tool/idaes/TH-C1.json`, one per tool and per case or control, named after them: fingerprint, tool version, setting, start used, converged, the message or status, degrees of freedom, every compared quantity in `repr` precision, and the raw numbers: flow, P, T, h and s at each stream, h_s of each machine, h of saturated liquid at the
  condenser, amounts in and out, and for the reactors each species' g_i, so that the classifier recomputes the rules. Use the evidence location that the package's manifest needs; if it must carry a commit in its path, keep the tool records where part D can name them.
- **Accept:** CMP.A2 to A6. Report to the orchestrator: convergence, the rules, and |A − B|/τ. **Stop here and wait** if any |A − B| is above 0.1 τ, a control is not solved, or a pair is `NOT_COMPARABLE`.

## Part D: our values and the comparison

- `scripts/cmp_r12_comparison.py`, with `--check`: `--ours` solves the six cases by the routes that their tests use (TH-C1 `tests/test_s11_thermal_solve.py`, FB-04 `tests/f6/test_std_turbine.py`, reactors `tests/x13/test_x13_units.py`) and writes `ours.json`; the classifier applies R 7's rules in their order to the raw numbers and writes `comparison.json`:
  per pair and control the class, the rule, and per quantity ours, tool, expectation, τ, |Δ|/τ. Beside every row 1 TESPy pair it writes the sentence of R 13 Q4.
- `tests/test_cmp_r12.py`: CMP.A1's entry exists in `scripts/generator_checks.yaml`; A2, A5, A6 to A11, each test naming its assertion.
- Census and its derived files: one comparison per `AGREE`; EQ4's pair too, since part A is in. Nothing is counted for a pair that is not `AGREE`.
- **Accept:** CMP.A7 to A13. A `DISAGREE` on a pair or an `AGREE` on a control: commit the record, change nothing, and report; the `verdict` agent decides.

## Report

At most 200 words: the class and largest |Δ|/τ of each pair and control, |A − B|/τ per tool, what was not done, the commits. Details go to `docs/CMP_R12_DECISIONS.md`.
