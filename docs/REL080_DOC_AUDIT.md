# REL080-WD: audit of the user documentation of 0.8's subjects

The question for each statement: is it what the original itself says? The originals are the code, schemas, tests and
evidence manifests at `537364b16`; the line numbers of the pages are those of that commit. Paths without a first folder
are under `src/openflowsheet/`.

A **statement** is one row of a table, one item, or one claim of a sentence; a row below can hold several, and says how
many (n). **true**: the original says it. **stale**: it does not, or no longer. **missing**: something a user needs is
not said (in brackets). **undecided**: not settled here. A row that says "run" was seen in a run of 31 December 2026 on
Linux x86-64; a row that names only a test was judged by that test's subject and its result, not by a run of the page.

## Counts

| Page | Checked, true | Stale | Missing | Undecided | All |
| --- | --- | --- | --- | --- | --- |
| `docs-site/guide/runs-in-time.md` | 50 | 0 | 5 | 0 | 55 |
| `docs-site/guide/events.md` | 27 | 0 | 0 | 0 | 27 |
| `docs-site/guide/generic-units.md` | 108 | 4 | 1 | 0 | 113 |
| `docs-site/guide/interfaces.md` | 62 | 0 | 2 | 0 | 64 |
| `docs-site/guide/limitations.md` | 40 | 0 | 4 | 0 | 44 |
| `docs-site/guide/optimisation.md` | 57 | 1 | 1 | 4 | 63 |
| `docs-site/getting-started/install.md` | 49 | 1 | 1 | 2 | 53 |
| `README.md` | 40 | 1 | 0 | 0 | 41 |
| `examples/README.md` | 27 | 0 | 2 | 0 | 29 |
| docs-site/guide/concepts.md, index.md, agents.md, stream-table.md, api/replay.md | 9 | 1 | 5 | 0 | 15 |
| `src/openflowsheet/messages/catalogue/ (codes added or changed since v0.7.1)` | 86 | 1 | 3 | 0 | 90 |
| **All** | **555** | **9** | **24** | **6** | **594** |

The division into statements is mine, so "all" is a count of this table and not a property of the pages. Of the last
group of pages only the parts on 0.8's subjects were read.

## Statements

### docs-site/guide/runs-in-time.md

| Lines | Statement | n | Verdict | Original | Fix |
| --- | --- | --- | --- | --- | --- |
| 8-19 | `submit_run` on four transports; the request's form | 2 | true | `docs-site/api/operations.md`; run (level loop) |  |
| 21-22 | `policy_id` can be left out; the job's request names the scenario by `artifact_id` | 2 | true | `runs/submit.py`; run |  |
| 22-23 | `validate` with `transient` needs no scenario | 1 | true | run: `READY_FOR_TRANSIENT` |  |
| 21-23 | (nothing on a version 1 revision) | 1 | **missing** | `application/validation_service.py:355`; `tests/tx/test_transient_version_1.py` | refused before a job, `mode_unsupported` |
| 25-26 | the five options, `rtol` 1e-6 | 2 | true | `schemas/transient-options.schema.json` |  |
| 30-36 | hash in the scenario; times and `record`; the start; `inputs`; `events` | 5 | true | `schemas/dynamic-scenario.schema.json`; run |  |
| 37 | `quasi_steady`, `variants`, `variant_parameters` are only named | 1 | **missing** | `application/v2_scenario.py:6-12` | says what each does |
| 39-44 | the example pair; five served schemas; the example at `/examples/0` | 3 | true | run: `get_artifact`; hash equal to that of `level-loop-revision.json` |  |
| 46-47 | refused at once, or the job `failed` | 2 | true | runs: `t_end` before `t0`; wrong hash; unknown target |  |
| 46-47 | (an option outside its range) | 1 | **missing** | run: `rtol` 1.0 gives a `failed` job, pointer `/options/rtol` | one sentence |
| 51-54 | what `completed` means; the members of `result.json` | 2 | true | run; `schemas/transient-result.schema.json` |  |
| 56-59 | the certificate; `UNVERIFIED` with an interval; the limits of `VERIFIED` | 3 | true | run with `interval_s` 60; `verify/trajectory.py` |  |
| 63-78 | `get_trajectory`: stored rows, SI, listing, interpolation; three commands | 5 | true | runs of the three commands; `application/trajectory_service.py` |  |
| 80-92 | the Python text | 1 | true | run |  |
| 94-103 | summary, `max_rows` 200/2000, `thinned`, `every`, restarts, `t_from`, running jobs | 7 | true | `application/trajectory_service.py`; `dynamic/thinning.py`; `tests/tx/test_get_trajectory.py` |  |
| 105 | (no stream table of a run in time) | 1 | **missing** | run: `streams` answers `not_found` | one sentence, link |
| 109-116 | cancel, checkpoints, `resume_from`, `checkpoint_incompatible` | 5 | true | runs: resume to the same chunks; other options refused; `dynamic/resume.py:80` |  |
| 118 | same request, machine and version give the same result | 1 | true | run: `result.json` byte-equal under a new key |  |
| 122-126 | co-simulation: never `VERIFIED`, the two event cases, checkpoints at exchanges | 4 | true | `verify/trajectory_exchanges.py:105`; `tests/tx/test_exchange.py`, `test_resumed_cosimulation.py` |  |
| 130-132 | no replay bundle; how to repeat a run | 2 | true | run: no `replay_bundle` output; the same key returns the same job |  |
| 133-140 | the slow gas; `step_too_short` in two cases | 3 | true | L-TX-5, L-TX-6; expected failures in `tests/tx/test_submit_run_fill.py:147`, `test_short_steps.py:125` |  |
| 128-140 | (the units there are; an emptied vessel) | 1 | **missing** | L-TX-4; ADR 0083 `:140`; `dynamic/stepper.py:14` | two items |

### docs-site/guide/events.md

| Lines | Statement | n | Verdict | Original | Fix |
| --- | --- | --- | --- | --- | --- |
| 3-7 | what an event and its condition are; role `event`; another role refused | 3 | true | `dynamic/functional.py`; `tests/f7/test_dynamic_document.py` |  |
| 11-15 | what counts as linear | 2 | true | `tests/tx/test_event_band.py`; ADR 0083 A1 |  |
| 17-22 | 1e-10, 6e-10 and 6e-8; size is value plus nominal; 2e-8 bar; at zero | 4 | true | `dynamic/` band rule; nominal 1e5 Pa; ADR 0083 A1 |  |
| 24-28 | other conditions; 5 to 10 bar; five firings end the run | 3 | true | `orchestrator/dynamic_policy.py:91`; ADR 0083 A1-2 |  |
| 32-36 | 1e-8 for a pure number and for mol/s; a level multiple; a small factor | 4 | true | `orchestrator/dynamic_policy.py:102` floors |  |
| 40-46 | at the start; two events close together; 2e-8 s and 2e-4 s | 3 | true | ADR 0083 A1; recomputed |  |
| 50-54 | `event_in_band`; a touch earlier is not reported | 2 | true | `verify/trajectory.py:103`; `tests/tx/test_event_band.py` |  |
| 56-62 | two cases counted on rounding; 3e-5; the default is tested | 3 | true | ADR 0083 A1-2 |  |
| 66-68 | one more round per step; not digit for digit; up to a quarter more time | 3 | true | `docs/TX_DECISIONS.md:423-433` (+24 %) |  |

### docs-site/guide/generic-units.md

| Lines | Statement | n | Verdict | Original | Fix |
| --- | --- | --- | --- | --- | --- |
| 3-17 | the table of version 1 against version 2 | 7 | true | `schemas/process-revision-v2.schema.json`; `orchestrator/policies.py`; run of `capabilities` |  |
| 19-20 | the operations that take both; one check `SCHEMA-01` | 2 | true | run of `validate` |  |
| 24-42 | the table of the steady units: ports and parameters | 17 | true | `registry/builtin/std.json` |  |
| 44-49 | the two units in time | 3 | true | `registry/builtin/std.json`; run of a steady solve |  |
| 51-58 | the equilibrium reactors: forms, reactions, `cubic.pr-v1`, records, `trace_underflow`, examples | 7 | true | `units_v2/reacting.py:6-14`; `reaction/equilibrium.py:59`; four example runs |  |
| 60-65 | `std.cstr`: rates, `reversible`, one phase, several states, hint | 5 | true | `application/v2_kinetics.py:7-10`; `std/cstr.py`; `tests/x13/test_x13_cstr.py` |  |
| 67-75 | `std.pfr`: `thermal`, `elements`, the two checks, the jump, the refusal | 7 | true | `verify/plug_flow_check.py:444,483`; `tests/x13/test_x13_jump_rule.py` |  |
| 77-85 | `list_models` lacks them; two commands; `liquid_components_excluded` | 3 | true | both commands run |  |
| 89-98 | the five methods, and the bases they compute | 6 | true | `registry/builtin/`; `docs-site/guide/property-bases.md` |  |
| 99-100 | `search_records` with `H2O` "finds four records" | 1 | **stale** | run in a source checkout: five (`legacy.l01`, `s05`, `s07`, `s10`, `x13`) | "several" |
| 100-101 | the one of `legacy.s05`; `records_not_delegable` | 2 | true | `methods/compose.py`; run |  |
| 105-109 | energy connections, sign, target, `heat_direction`, what it does not see | 5 | true | `verify/v2_heat.py`; ADR 0065 D11 |  |
| 110-116 | signals; `std.pid`; `parameter_quantity_invalid`; only `pi` | 4 | true | `std/pid.py`; runs of the ranges; `mode_unsupported(proportional_only)` |  |
| 120-129 | two models; `mode_unsupported`; `READY_FOR_TRANSIENT`; the pair; where ranges are judged; a program's value is not | 6 | true | runs; `application/v2_scenario.py:386-420` |  |
| 131-142 | the drum and the table of its parameters | 9 | true | `registry/builtin/std.json`; runs of each range |  |
| 144-147 | the laws of the outlets; exactly zero; the two variables | 4 | true | `std/flash_dynamic.py`; run |  |
| 149-154 | the law of the controller, its limits and ranges | 4 | true | `std/pid_dynamic.py`; runs of the ranges |  |
| 156-158 | the example pair | 1 | true | run |  |
| 162-165 | templates: hash, `hot/hx`, replay needs the revision | 3 | true | `tests/f6/test_template_run.py`; `examples/heat-recovery.ipynb` |  |
| 169-176 | recycles: hint, second start, the mixed feed, the notice | 6 | true | `application/v2_repropagation.py:3-14`; `tests/x13/test_x13_recycle.py` |  |
| 180 | no column | 1 | true | `registry/builtin/std.json` |  |
| 181 | "the energy summary" is not available | 1 | **stale** | `application/stream_table_v2.py:263-300`; run | only optimisation is unavailable |
| 181-182 | no optimisation; temperatures and phases in the stream table | 2 | true | `studies/nlp/request.py:625`; run |  |
| 183 | "expressions" are refused | 1 | **stale** | `units_v2/binding.py:310`; `schemas/dynamic-scenario.schema.json` | refused in the flowsheet, taken by events |
| 183-184 | assertions, other kinetics, sections refused | 3 | true | `units_v2/binding.py:340-357` |  |
| 186 | "each run says so with the notice `preview_kind`" | 1 | **stale** | `run/evidence.py:246`; run in time: `notices` is empty | each steady run |
| 187-188 | what `VERIFIED` is | 1 | true | certificate text |  |
| 178-188 | (`warm_start`, `check_tolerances`, `max_property_calls` refused) | 1 | **missing** | `application/admission.py:234-268` | one item |

### docs-site/guide/interfaces.md

| Lines | Statement | n | Verdict | Original | Fix |
| --- | --- | --- | --- | --- | --- |
| 3-5 | one table, four transports, same documents, rights and refusals | 2 | true | `application/operations.py` |  |
| 9-13 | the table of the transports | 5 | true | `docs-site/api/operations.md`; `--help` of each |  |
| 10 | (five commands of the command line not named) | 1 | **missing** | `openflowsheet --help` | named |
| 15-18 | `solve`, `reproduce`, jobs, what is not an MCP tool | 3 | true | `docs-site/api/operations.md` |  |
| 15-16 | (`submit_run` and the run kinds) | 1 | **missing** | `application/local.py:517`; `docs-site/api/operations.md` | new section "Submitting a run" |
| 22-27 | capabilities, rights, revocation, audit | 5 | true | `application/authz.py`; `tests/test_x06_administration.py` |  |
| 31-34 | MCP on `/mcp`, no session, `405` | 4 | true | `application/bindings/http.py`; `tests/test_x06_mcp_http.py` |  |
| 36-51 | the token on each request; the configuration | 3 | true | `tests/test_x06_mcp_http.py` |  |
| 53-60 | no OAuth, `401`, `403`, `413`, `--allow-remote`, no TLS | 6 | true | `application/bindings/http.py:80`; `tests/test_x06_mcp_http.py` |  |
| 64-79 | branches | 8 | true | `tests/test_x06_branches.py` |  |
| 83-96 | a project's own solve policies | 8 | true | `tests/test_x06_solve_policies.py`; ADR 0078 `:47` |  |
| 100-121 | administration | 9 | true | `application/cli.py:501`; `tests/test_x06_administration.py` |  |
| 125-133 | what resumes, how, `checkpoint_unsupported`, reuse of experiments | 5 | true | runs; `docs-site/messages/limitations.md` L-F7-2; the two tests exist |  |
| 137-147 | the web shell: only two actions; the streams screen | 4 | true | `docs/web-shell.md:7`; `apps/web/js/routes.js` |  |

### docs-site/guide/limitations.md

| Lines | Statement | n | Verdict | Original | Fix |
| --- | --- | --- | --- | --- | --- |
| 3-9 | the matrix is generated; each row has a section | 2 | true | `scripts/t08_support_matrix.py`; `docs-site/messages/limitations.md` |  |
| 13-16 | bases and units | 2 | true | `docs/support-matrix.md:11-14` |  |
| 17-21 | topologies; Anderson only in the library | 3 | true | `docs/support-matrix.md:15,154` |  |
| 22-25 | solve policies | 2 | true | `orchestrator/policies.py`; ADR 0078 `:47` |  |
| 26-29 | interfaces, platforms | 2 | true | `docs/support-matrix.md:22`; `.github/workflows/ci.yml:90` |  |
| 11-29 | (runs in time and their policy; the reactors) | 1 | **missing** | `docs/support-matrix.md` rows of X13 and TX | two items |
| 35-46 | the table of what is refused | 12 | true | `docs/support-matrix.md`; the codes' raise sites; run of `nlp_solver_unavailable` |  |
| 50-64 | the known limitations | 9 | true | `docs/support-matrix.md` rows; L11 for cancelling; `CHANGELOG.md:277` |  |
| 48-65 | (L-TX-1 to L-TX-8, L-X13-1 to L-X13-4, L-F7-2) | 1 | **missing** | `messages/catalogue/limitations.yaml` | three items |
| 65 | agent evidence: one model, MCP only | 1 | true | `docs/support-matrix.md` |  |
| 65 | (none for the operations of 0.7 and 0.8) | 1 | **missing** | `docs/support-matrix.md` | added |
| 71 | verification: blind comparison, about 1e-6, four, three and two cases | 1 | true | `evidence/S09/4d4df0875557cb53bcb0c267ad3a82de38c7d694/manifest.json`, X31: BioSTEAM RC1 to RC4, IDAES RC1 to RC3, DWSIM RC1 and RC2 |  |
| 72 | validation: Wilson, IAPWS-95, CoolProp; what is not validated | 3 | true | `README.md:26`; `docs/support-matrix.md` |  |
| 72 | (the `std.*` reactors and the units in time are not named) | 1 | **missing** | no evidence manifest of X13 or TX claims validation | named |
| 73-78 | optimality; who wrote the checks; the manifests | 3 | true | `evidence/` |  |

### docs-site/guide/optimisation.md

| Lines | Statement | n | Verdict | Original | Fix |
| --- | --- | --- | --- | --- | --- |
| 3-9 | what it does; the normative texts | 2 | true | `studies/nlp/revision.py:1-60` |  |
| 13-21 | environment, platforms, refusals, route | 5 | true | `studies/nlp/closure.py:97`; runs in both environments |  |
| 25-46 | the request | 1 | true | run of a request of this form; `schemas/optimization-request.schema.json` |  |
| 48-60 | decisions, expressions, starts (1 to 32), options (500, 120 s) | 7 | true | `studies/nlp/request.py:75`; the schema |  |
| 62-67 | `validate` with `optimization`; the `WARN` codes | 3 | true | run: `READY_FOR_OPTIMIZATION`; `application/validation.py:233` |  |
| 73-80 | three commands and their exit codes | 4 | true | runs of the three; `application/cli.py:216` |  |
| 85-90 | the Python text imports `openflowsheet.application.policies` | 1 | **stale** | run: `ModuleNotFoundError`; the names are in `orchestrator/policies.py:162,191` | the import; the text then runs |
| 92-101 | the call and the report | 1 | true | run in the `nlp` environment |  |
| 105-110 | the table of the steps | 4 | true | `docs-site/api/operations.md`; run of `submit_job` |  |
| 112-114 | stages, budget, a cancelled job | 3 | true | `application/jobs/runner.py`; `application/jobs/start_checkpoints.py` |  |
| 112-114 | (how to go on from a stopped job: point of REL080-WC) | 1 | **missing** | `studies/nlp/resume.py`; run of a resumed job; `tests/test_f7_optimize_resume_nlp.py`, 1 passed in the `nlp` environment | new section "Stop and go on" |
| 118-126 | the five statuses | 5 | true | `studies/nlp/verification.py`; `schemas/optimization-report.schema.json` |  |
| 128-140 | V1 to V7 | 7 | true | `studies/nlp/verification.py:8-30` |  |
| 142-151 | what is verified; the change set; replay; 1e-9 | 5 | true | `studies/nlp/replay.py:73`; run of `replay --rerun` |  |
| 155-171 | platform, held regimes, which splits can start | 6 | true | `studies/nlp/phase.py:7-31`; `verify/certificate.py:598` |  |
| 172-178 | thermal ports; dormant splits, "a fix is queued" | 2 | **undecided** | no test of either found by `grep -rn ZERO_FLOW src/openflowsheet/studies/nlp`; no run made |  |
| 179-183 | 1e-6, N0 = 3 mol/s, 1e-4, 3e-4 mol/s | 2 | true | `studies/nlp/tolerances.py:16`; `numerics/scaling.py:42`; `studies/nlp/revision_host.py:342` |  |
| 184-188 | zero flows; assessment regimes | 2 | **undecided** | read against docstrings only |  |
| 189-194 | Ipopt's fixed options; wall-clock members | 2 | true | `studies/nlp/formulation.py:70,84` |  |

### docs-site/getting-started/install.md

| Lines | Statement | n | Verdict | Original | Fix |
| --- | --- | --- | --- | --- | --- |
| 3-12 | Python 3.13; platforms; the base dependencies pinned | 4 | true | `pyproject.toml:18-29`; `.github/workflows/ci.yml:90` |  |
| 14-26 | installing at the lock; what a bundle records | 3 | true | `requirements.lock`; run of `replay` without the lock |  |
| 28-31 | CasADi's licence | 1 | true | `docs/p03-binary-audit.md:152` |  |
| 37-41 | the table of the extras | 5 | true | `pyproject.toml:41-61`; the licence files exist; 123 fluids: ADR 0046 `:44` |  |
| 43-51 | the audited environment; two commands on four platforms | 3 | true | built and verified here in 29 s; `environments/locks/` (four conda locks) |  |
| 53-58 | prefix, cache, `--project`, the interpreter | 4 | true | `environments/build.py:59-96`; run |  |
| 48-58 | (packages of the user's folder take the place of the audited ones) | 1 | **missing** | run: numpy 2.4.6 from `~/.local`, `NLP_SOLVER_UNAVAILABLE`, `verify` as locked; right with `PYTHONNOUSERSITE=1` | one item |
| 59-61 | macOS certificates; other platforms | 2 | true | `environments/micromamba.py:29`; `docs/X07b_DECISIONS.md:210` |  |
| 65-75 | the C1 environment and its two commands | 4 | true | `adapters/pymrm/env.py`; `adapters/variants/`; `--help` run, not built |  |
| 77-81 | the root, 234 characters, the variant | 3 | true | `adapters/pymrm/env.py:7`; `docs/reviews/LINE08-X07b-win-review.md:76` |  |
| 82-87 | Windows libraries; 1e-6 at ten points; L44 | 3 | true | `docs/X07b_DECISIONS.md:1136`; `docs/support-matrix.md:159` |  |
| 94 | `make venv` installs "from the pinned lock", "its dev extra" | 1 | **stale** | `Makefile:8-11`: `pip install -e '.[dev,server]'`, no lock | "its dev and server extras" |
| 95 | `make check` | 1 | true | `scripts/check.sh:23-27` |  |
| 98 | a checkout has the benchmark cases | 1 | true | `benchmarks/` |  |
| 102-131 | Windows | 7 | true | `.github/workflows/ci.yml:90,121`; `adapters/external/launcher.py:107`; `requirements-windows.lock` |  |
| 118-121 | Windows: job objects, long paths, not run on Windows | 2 | **undecided** | no Windows machine here |  |
| 135-153 | macOS | 6 | true | `.github/workflows/ci.yml:90`; ADR 0007 Amendment 3; ADR 0033 Amendment 1 |  |
| 157-163 | two commands | 2 | true | run |  |

### README.md

| Lines | Statement | n | Verdict | Original | Fix |
| --- | --- | --- | --- | --- | --- |
| 3-11 | what it is; certificate; four transports | 3 | true | runs of the quickstart |  |
| 17-20 | the versions and their dates | 7 | true | `git tag` dates; `CHANGELOG.md` |  |
| 24-27 | the status table, for 0.7.1 | 4 | true | `tests/test_readme_current.py`; `docs/progress-archive.md:238` |  |
| 29-33 | what 0.7.1 does not claim | 1 | true | `CHANGELOG.md`; true of 0.7.1, changes at the cut |  |
| 37-50 | install and extras | 6 | true | `pyproject.toml` |  |
| 56-58 | the download | 1 | true | answers 200; file equal to that of `v0.7.1` |  |
| 60-81 | the Python text and its results | 2 | true | run |  |
| 85-89 | three commands | 1 | true | run |  |
| 91-104 | links | 3 | true | the pages exist in `docs-site/` |  |
| 108-127 | third-party notices | 4 | true | `docs/p03-binary-audit.md`; ADR 0006 |  |
| 131-137 | the licence | 2 | true | `LICENSE`; `docs/t08-gate-ledger.md:6` |  |
| 144 | `make venv` "from the pinned lock", "its dev extra" | 1 | **stale** | `Makefile:8-11` | as in install.md |
| 145 | `make check` | 1 | true | `scripts/check.sh:23-27` |  |
| 148-163 | where the authorities are | 5 | true | the files exist |  |

### examples/README.md

| Lines | Statement | n | Verdict | Original | Fix |
| --- | --- | --- | --- | --- | --- |
| 3-7 | only the public contract; no transport offers the assessment | 2 | true | `application/operations.py`: no assessment operation |  |
| 9-21 | six notebooks | 8 | true | six files; `tests/test_doc_examples.py` |  |
| 23-32 | the reactor documents and the records | 5 | true | `tests/x13/test_x13_examples.py`; four runs |  |
| 34-58 | the Python text | 1 | true | run for each of the four |  |
| 60-62 | the records are test data | 2 | true | `examples/reactor-records.json` |  |
| 64-71 | the level loop and its commands | 3 | true | run |  |
| 73-74 | "one `set` edit", without its form | 1 | **missing** | run: other spellings are refused | the edit is shown |
| 74-77 | `run.json`; 1800 s, `VERIFIED`; `UNVERIFIED` with an interval | 3 | true | run |  |
| 77 | (how to read the values) | 1 | **missing** | run of `trajectory` | one command |
| 79-91 | the plugin; the reference journey | 3 | true | `tests/test_x01_example_plugin.py`; `scripts/m07_journey.py` |  |

### docs-site/guide/concepts.md, index.md, agents.md, stream-table.md, api/replay.md

| Lines | Statement | n | Verdict | Original | Fix |
| --- | --- | --- | --- | --- | --- |
| concepts, status table | (`READY_FOR_TRANSIENT`) | 1 | **missing** | `application/validation_report.py`; run | a row |
| concepts 86-91 | (a 0.7.1 bundle with `std.*` units can replay as `MISMATCH`: point of REL080-WC) | 1 | **missing** | ADR 0067 D5; run: `benchmarks/f5/fb04` solved with 0.7.1, `replay --rerun` on 0.8 gives `MISMATCH`, only `model_version` and `data_lock_sha256` differ, `solution-state.json` byte-equal | new paragraph; linked from `api/replay.md` |
| concepts 86-91 | replay: modes, verdicts, platforms | 3 | true | run; ADR 0067 |  |
| index, table | (reactors with equilibrium and rates; runs in time) | 1 | **missing** | `registry/builtin/std.json` | two rows |
| agents | every result "points at a certificate and a replay bundle" | 1 | **stale** | run in time: no replay bundle | for a steady solve |
| agents | (`submit_run`, `get_trajectory`) | 1 | **missing** | `docs-site/api/operations.md` | one sentence |
| stream-table | (not for a run in time) | 1 | **missing** | run: `not_found` | one sentence |
| stream-table | the table, its sources and its reasons | 6 | true | runs of `streams`; `application/stream_table_v2.py` |  |

### src/openflowsheet/messages/catalogue/ (codes added or changed since v0.7.1)

| Lines | Statement | n | Verdict | Original | Fix |
| --- | --- | --- | --- | --- | --- |
| refusals.yaml | 43 codes added, 7 changed; one statement each: the text against the place that gives it | 46 | true | the raise site of each found by `grep` over `src/openflowsheet`; its test where there is one |  |
| refusals.yaml `time_step_refused` | a refused step "is tried again at half its length" | 1 | **stale** | `orchestrator/dynamic_policy.py:157` (0.25); `dynamic/control.py:355-373` | "at a shorter length", own commit |
| refusals.yaml `event_location_failed` | "Make the time step smaller" names no option | 1 | **missing** | `schemas/transient-options.schema.json`: `h_max` | listed only |
| refusals.yaml `reinitialisation_failed` | (the slow gas in a full liquid) | 1 | **missing** | L-TX-5 | listed only |
| refusals.yaml `checkpoint_incompatible` | the fields it lists are those of a run in time; an optimisation answers `request_sha256` | 1 | **missing** | run; `studies/nlp/resume.py:55` | listed only |
| notices.yaml | 15 codes | 15 | true | raise sites; `application/v2_run_report.py:137` (a fifth); `reaction/equilibrium.py:59` |  |
| statuses, registry, records | 4, 1 and 1 codes | 6 | true | `application/validation_report.py`; `registry/__init__.py:222`; `records/fit.py` |  |
| limitations.yaml | 19 rows, equal to the support matrix | 19 | true | `scripts/msg_catalogue.py sync-limitations --check` |  |

## Commands run

- The level loop: `project init`, `api commit_change`, `api submit_run`, `trajectory` in three forms, the Python text;
  again with `record` as an interval, with a bad schema, times, hash, target and option, with a new key, resumed with
  the same and with other options.
- The quickstart of `README.md` in Python and on the command line; the reactor text of `examples/README.md` for its
  four documents; `capabilities` and `admission` as `generic-units.md` has them.
- `environments build nlp --project none` and `verify` (29 s); in it `validate`, `optimize`, `replay --rerun`, the
  Python text of `optimisation.md`, and an `optimize` job resumed from its first checkpoint. The optimisations were small
  requests that ended `SOLVER_FAILED`; no `KKT_POINT_VERIFIED` was reached here, so that status is read from code.
- `benchmarks/f5/fb04` solved with 0.7.1 and replayed on 0.8, with and without `--rerun`, and with 0.7.1.

Not run: the C1 environment's `build`, the `lca` and `coolprop` installs, `make venv` and `make check`, anything on
Windows, macOS or aarch64.

## Listed, not changed

| Where | What | Default |
| --- | --- | --- |
| `docs/support-matrix.md:94` (row U08; source `benchmarks/t08/support_envelope.yaml`) | "the one resume is `resume_from` of an `optimization`": a run in time resumes too (L-F7-2) | correct the envelope at the release candidate, with its re-take |
| `refusals.yaml`, `event_location_failed` | "Make the time step smaller" does not name the option `h_max` | 0.9 |
| `refusals.yaml`, `reinitialisation_failed` | no hint for a gas that enters a full liquid too slowly (L-TX-5) | 0.9 |
| `refusals.yaml`, `checkpoint_incompatible` | the fields of an optimisation (`request_sha256`, `bundle_sha256`) are not explained | 0.9 |
| `bindings/descriptions/` `cancel_job.md` | stays until 0.9 (served description) | 0.9 |
| `docs/m03-ipopt-audit.md` section 12 | in a scope of A-18 part (3) | 0.9 |
| `README.md:17-33,57` | the version, what 0.7.1 claims, the quickstart's tag: true today | change at the cut |
| `std/pid_dynamic.py:15` | the comment says the integral goes to the value that gives the limit; that holds at e = 0 only | next change of that file |
| `optimize` in an environment with user packages | ends `NLP_SOLVER_UNAVAILABLE` although `verify` says "as locked"; `install.md` now says to set `PYTHONNOUSERSITE=1` | keep the text; `verify` could test it in 0.9 |

## Results

`scripts/doc_pages.py --check`, `scripts/msg_catalogue.py check`, `sync-limitations --check` and the generator checks due
since `537364b16` pass. Tests on the pages' subjects (27 files, before the message text):
696 passed, 1 skipped, 3 expected failures, F0 PASS. Tests of messages, pages, examples, README and the served surface
(after it): 505 passed, 3 expected failures.
