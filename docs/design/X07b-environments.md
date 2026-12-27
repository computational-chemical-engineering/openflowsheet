# X07b: the optimisation and reactor environments on Linux, Windows and macOS
Design note, 2026-12-26, branch `wp/X07b` from `main` 75d96e9a9. Line 0.8. Status: proposed; section 9 lists what the user decides. Grades used below: **run** (executed for this
note on Linux x86-64), **index** (read from PyPI's JSON or conda-forge's repodata on 2026-12-26), **read** (in this repository), **estimate**. Nothing was run on Windows or
macOS.

## 1. Problem and scope
The base install and the `server` extra run on Linux x86-64 and aarch64, Windows x86-64 and macOS arm64 since X07a. The optional environments do not: optimisation is Linux x86-64
only, and the CoolProp and LCA extras are checked on Linux only.

| Environment | What it is (read) | Answer without it (read) |
| --- | --- | --- |
| `nlp` | Ipopt for the `optimize` job; 41 conda-forge packages, a pip lock and a self-compiled `libpynumero_ASL.so`; `scripts/build-m03-ipopt-env.sh`, audit `docs/m03-ipopt-audit.md` | `UNSUPPORTED(NLP_SOLVER_UNAVAILABLE)`, `studies/nlp/closure.py` `audited_solver`, `AUDITED_PLATFORMS = ("linux-x86_64",)` |
| `nlp`, trust-region part | M05's study: Pyomo's TRF and the Ipopt executable, pinned by SHA-256 | `TRUST_REGION_FRAMEWORK_UNAVAILABLE`, `TRSP_SOLVER_UNAUDITED` (`trust_region/trf_state.py`) |
| reactor | the pinned PyMRM ammonia reactor `c1.reactor`; 85 pins in `adapters/pymrm/reactor-env.lock`, built by `python -m openflowsheet.adapters.pymrm.env build` | `environment_unavailable`; on Windows `external_execution_unsupported_platform` before any spawn (ADR 0033 D2) |
| `coolprop` | one PyPI wheel, `requirements-coolprop.lock` with the two Linux hashes | typed refusal `coolprop_unavailable` (`thermo/coolprop_heos.py`) |
| `lca` | the offline Brightway table builder, `benchmarks/e01/brightway/lca-pip.lock` | `UNSUPPORTED(LCA_ENGINE_UNAVAILABLE)` |

**Cantera is no user's environment.** No module in `src/` imports it, on `main` or on `wp/X13`; `reactor-env.lock` does not contain it. It is a source of published constants, an
oracle of the release cross-check (`release_rc_local.py` `XCHECK_PINS`) and an input of two generator checks. There is nothing to port. The older reactor unit uses PyMRM, not
Cantera. X13's `std.gibbs_reactor`, `std.equilibrium_reactor`, `std.cstr` and `std.pfr` need the base install only, so 0.8 has reactors on every OS without an environment.

**In scope:** `nlp`, `coolprop` and `lca` on four platforms; one builder; locks; the licence record; one CI job. **Out of scope:** a second optimiser; the trust-region study
off Linux x86-64; Windows external execution (section 3.4); Intel Macs and Windows on ARM; Python other than 3.13; the browser smoke test's Windows driver (stays with M06).
**Left over from X07a:** the CoolProp wheel audit (its D-9), the `nlp` and `pymrm` marked tests, the Windows launcher refusal, the kill-chain test off Linux. **From F8 (ADR
0067):** nothing chooses an environment; D7 gives the per-platform reference record and `run/platform_refs.py` the platform ids. This note uses both and changes neither.

## 2. Constraints and invariants
- A result is judged by the re-solved, certified simulation (V1 to V7), never by Ipopt's status (ADR 0032 D3).
- No object of CasADi's METIS 4.0 closure is loaded: its notice restricts use (ADR 0006 D1.5, D2). `linear_solver = mumps`; no HSL.
- The default install imports neither cyipopt nor Pyomo (gate G6).
- No steady `model_version`, digest or F0 row moves. Optimisation reports may move within section 6's tolerances (ADR 0080).
- Exact replay holds on any platform with one platform identity on both sides (ADR 0007 Amendment 3). The registered pair for cross-platform replay stays the two Linux platforms.
  This package registers no other.
- Every artifact is pinned by SHA-256. No compiler, administrator right or system package on the user's machine.

## 3. Decisions
### 3.1 Support per environment and platform
| Environment | Linux x86-64 | Linux aarch64 | Windows x86-64 | macOS arm64 |
| --- | --- | --- | --- | --- |
| base, `server`, X13 reactors | supported | supported | supported | supported |
| `nlp` (the `optimize` job) | supported | supported (*) | supported (*) | supported (*) |
| `nlp`, trust-region study | supported | refused, `TRSP_SOLVER_UNAUDITED` | refused, same | refused, same |
| `coolprop` | supported | supported | supported (*) | supported (*) |
| `lca` | supported | supported (*) | supported (*) | supported (*) |
| reactor `c1.reactor` | supported (measured) | best effort | refused, `external_execution_unsupported_platform` | best effort |

(*) **Admission rule.** The platform is supported only when, at the merge head, its leg of the `environments` CI job is green and its licence record (section 4.5) passes. For
`nlp` that adds the platform to `AUDITED_PLATFORMS`. A platform that misses the rule is refused in 0.8 with today's typed answer, and the release does not wait for it.

**Availability at the source (index, 2026-12-26).**

| Package | Linux x86-64 | Linux aarch64 | Windows x86-64 | macOS arm64 |
| --- | --- | --- | --- | --- |
| conda-forge ipopt 3.14.20 (2026-08-27), cyipopt 1.7.0 for CPython 3.13 (2026-11-10; 1.8.0 of 2026-12-12 too) | yes | yes | yes | yes |
| conda-forge pynumero_libraries (last 2020) | CPython 3.8 or older | absent | CPython 3.8 or older | absent |
| PyPI cyipopt 1.8.0 (2026-12-12) | source only | source only | source only | source only |
| PyPI CoolProp 8.0.0 (abi3) | in lock | in lock | wheel, hash not in lock | wheel, hash not in lock |
| `lca-pip.lock` (32 pins), `reactor-env.lock` (85 pins) | all in lock | all in lock | all in lock | all in lock |

A solve of the `nlp` set succeeds for all four platforms (run, micromamba 2.9.0 `--dry-run --platform`): 42, 42, 28 and 34 packages, 91, 89, 55 and 45 MB, numpy included.

**There is no pip-only route to Ipopt.** Searched on PyPI by name: cyipopt (source only, needs a compiler and Ipopt), ipyopt 0.12.10 (CPython 3.13 wheel for Linux x86-64 only),
ipopt 1.0.3 (source, 2021), coinor-ipopt, ampl-asl and pynumero (no such project), casadi 3.8.0 (bundles Ipopt on every OS, excluded by the METIS 4.0 notice). This was a search
by name, not of all of PyPI. unopy 0.5.0 (2026-12-17, MIT, CPython 3.13 wheels for all four; macOS 15 or newer) is a pip-only optimiser but another one, Uno: ADR 0032 D5 asks a
new ADR for that. It is a candidate for 0.9 (X24), not a fallback here.

### 3.2 The adapter calls cyipopt directly; PyNumero is removed
Today `studies/nlp/greybox.py` wraps the problem in Pyomo's PyNumero, which needs `libpynumero_ASL`. No index has a binary of it for CPython 3.13, so each platform would need a
compiler: the MSVC Build Tools on Windows, Xcode's tools on macOS, a conda toolchain on Linux. Pyomo carries only the objective and the inequalities, linear or quadratic, whose
values and gradients `QuadraticExpression` already has.

**Measured** (run, `.venv-nlp`, one thread, a probe of about 60 lines around `cyipopt.Problem` and `FullSpaceNlp`): on NLP-1 the direct route returns the same status and the same
iteration counts (21, 16, 17) as PyNumero from the three starts; the decisions differ by at most 2.2e-16 and the scaled primal by at most 9.5e-15; the solve takes 10 to 20 % less
time. On the infeasible NLP-INF all starts keep status 2 with other iteration counts (132, 326, 106 against 167, 317, 113), as a change of thread count already gives (audit
section 9, item 5). Rejected: **compile the library on each OS** (a compiler on the user's machine, three toolchain locks, a hash per platform); **PyNumero on Linux and direct
elsewhere** (two numerical paths for one claim); **ship our own compiled library** (redistribution, ADR 0006 mode B, and a build matrix for 44 KB that evaluates quadratics).
Pyomo stays for the trust-region study only, on Linux x86-64.

### 3.3 One builder in the wheel, in Python
`python -m openflowsheet.environments build nlp --prefix <dir>`, standard library only, on every platform. It replaces `scripts/build-m03-ipopt-env.sh` and
`scripts/build-lca-env.sh`. A user needs no checkout. Rejected: **pixi or conda-lock** (a second tool with its own lock format and its own closure to pin, where micromamba is one
static binary already in use); **porting the bash scripts to PowerShell** (two scripts to keep equal); **a container** (no native Windows or macOS); **documentation only, `conda
create ...`** (nothing pinned, so nothing audited). `build-reference-envs.sh` and `build-backend-envs.sh` stay: they serve the workstation, not users.

### 3.4 The reactor environment stays as it is
`reactor-env.lock` installs on all four platforms by its hashes (index), but the unit runs through `external-subprocess-v1`, whose kill chain is registered on Linux and refused
on Windows (ADR 0033 D2). Opening Windows needs an ADR 0033 amendment, a Windows kill-chain test set, a new environment scrub and a measured run, for one research reactor whose
results are measured on one machine. The user's need, a reactor on every OS, is met by X13. Default: refused on Windows in 0.8, reopened when a second external model needs it.
**This narrows the roadmap's wording, so the user decides (U2).**

## 4. The design
### 4.1 Platform ids
One table: `PLATFORM_IDS` moves from `run/platform_refs.py` to `openflowsheet/_platform.py` with `platform_id() -> str | None`, and `platform_refs` imports it. Ids:
`linux-x86_64`, `linux-aarch64`, `windows-x86_64`, `macos-arm64`. `closure.running_platform()` returns that id, else `<sys.platform>-<machine>`. The Linux x86-64 string does not
change.

### 4.2 Files
```
src/openflowsheet/environments/__init__.py     the record: read, compare with the packaged locks (standard library only)
src/openflowsheet/environments/__main__.py     build | verify | lock
src/openflowsheet/environments/locks/nlp-<platform id>.conda.txt    four files, "@EXPLICIT", <url>#sha256:<hash> per line
src/openflowsheet/environments/locks/nlp.pip.lock                   one file, every platform's wheel hashes per pin
src/openflowsheet/environments/locks/trust-region.pip.lock          pyomo, packaging; linux-x86_64 only
src/openflowsheet/environments/locks/lca.pip.lock                   today's lca-pip.lock, moved
src/openflowsheet/environments/locks/micromamba.json                {platform id: {url, sha256}}, version 2.9.0
```

All are package data. micromamba checks `#sha256:` in an explicit file and refuses a wrong one (run). The layer is directly above `_platform` and `_files`; `studies` may import
`openflowsheet.environments`, never the reverse.

**Lock contents.** `lock nlp --platform <id>` (build lane, by hand, never in CI) solves with `--override-channels -c conda-forge` for `python=3.13.5 ipopt=3.14.20 cyipopt=1.7.0
libblas=*=*openblas pip`, on Windows also `mumps-seq=5.8.2=flang*`, for macOS with `CONDA_OVERRIDE_OSX=14.0`; it drops the `numpy` row (numpy is the pip lock's) and writes the
lines sorted by name. For Linux x86-64 the file is **not** solved again: it is `benchmarks/m03/nlp-conda-explicit.txt`'s 41 packages with the SHA-256 values of
`ipopt-inventory-x86_64.json`, so that environment keeps its bytes. `nlp.pip.lock` keeps the versions of `benchmarks/m03/nlp-pip.lock` less pyomo and packaging, with the hash of
every platform's wheel (all exist, index). **Windows must not solve freely.** The newest Windows MUMPS build (`ifx`, 2026-12-11) requires Intel MKL, under Intel's simplified
licence. The `flang` build with the OpenBLAS variant has no MKL (run: the solve above), and no METIS or Scotch.

### 4.3 `build`, `verify`, the record
`build <nlp|lca> --prefix <dir> [--cache <dir>] [--project pypi|<wheel>|none]`. For `nlp`, in this order:

1. `platform_id()` has a lock, else exit 2 with `environment_unsupported_platform: <id>`. An existing prefix is refused, never overwritten.
2. Fetch micromamba by URL, check SHA-256, extract the one member (`bin/micromamba`; `Library/bin/micromamba.exe`) with `tarfile`.
3. `micromamba create -y -p <prefix>.partial -f <lock>` with `MAMBA_ROOT_PREFIX=<cache>/root`.
4. The environment's Python (`bin/python`; `python.exe` on Windows) with `-I -m pip install --no-deps --require-hashes --only-binary=:all: --no-cache-dir -r nlp.pip.lock`, then
   `trust-region.pip.lock` on Linux x86-64.
5. `--project`: `pypi` (default) installs `openflowsheet==<running version>` with `--no-deps`; a wheel path installs that file; `none` installs nothing (a checkout sets
   `PYTHONPATH=src`, as `m03_nlp_check.sh` does). A `.dev` version needs a wheel or `none`.
6. Write `<prefix>/share/openflowsheet/environment.json`, then rename `.partial` to the prefix. conda rewrites the prefix into some files, so step 3 is given the final path
   through micromamba's `--relocate-prefix <prefix>`. If that option fails on Windows (check first in WO-2): create in the final path and delete it on any failure.

The record holds no clock value: `{"format": "openflowsheet-environment-v1", "environment": "nlp", "platform": "<id>", "locks": {"<file name>": "<sha256>"}, "project":
"<mode>"}`. For `lca` it makes a venv of the running interpreter, installs `requirements.lock`'s packaged copy with `--no-deps`, then `lca.pip.lock` with hashes, and writes the
same record. `verify <prefix>` recomputes: the record's lock hashes equal the packaged ones; the set of `conda-meta/*.json` SHA-256 equals the lock's; the pip versions equal the
pip locks'. Exit 0 or 1.

### 4.4 The direct adapter
Module `studies/nlp/greybox.py` keeps its name, its `optimize` and `solve_start` signatures and its records. `FullSpaceGreyBox`, `build_model` and the Pyomo imports go; a class
around `cyipopt.Problem` replaces them.

- **Variables:** `nlp.primal_ids`, then `nlp.output_ids` (y, only with an assessment). Start `initial_point()`, `y0 = output_values(z0)`. Bounds `bound_arrays()`; y is free; an
  infinite bound is passed as ±2e19.
- **Rows:** `equality_residual(z) = 0` in `equality_ids` order; `output_values(z) − y = 0`; the declared inequalities in `formulation.constraints` order with their bounds; each
  output block's admissibility rows `y_j ≥ 0` in block order.
- **Scaling:** `set_problem_scaling(1.0, [primal_scaling, output_scaling], [equality_scaling, output_scaling, 1, 1])`.
- **Jacobian:** coordinate structure taken once at the start: the twin's equality entries, then `output_jacobian`'s entries and −1 on y, then the declared gradients over
  `expression.variables`, then 1 on y_j. `_same_pattern` guards the two twin parts.
- **Expressions:** `QuadraticExpression.value` and `.gradient` at the current point; a name `assessment:<id>` reads y.
- **Errors:** `TwinEvaluationError` in any callback is counted, then raised as `cyipopt.CyIpoptEvaluationError`; nothing else is caught.
- No Hessian method is defined; `hessian_approximation = limited-memory` stays explicit. `intermediate` keeps `_Iterations`' body: rows, `get_current_violations(scaled=False)`,
  the job's interrupt.

**Availability.** `audited_solver()` keeps its order of problems. `NLP_LIBRARIES` becomes `("cyipopt",)`, and one problem is added last: the record is absent or its lock hashes
are not the packaged ones, with `python -m openflowsheet.environments build nlp` in the text. `AUDITED_PYNUMERO_ASL_SHA256` goes. In a default install the detail text changes
from `pyomo, cyipopt absent` to `cyipopt absent`; the documents that carry it are re-taken in that commit. `environment_problems()` (before a solve, in the adapter) refuses when
a loaded library is under CasADi's directory and matches `ipopt|mumps|metis`, or is named `*hsl*` or `mkl_*`, or when `cyipopt`, `numpy`, `scipy` or `casadi` was loaded from
outside `sys.prefix` (conda's Python enables the user site). It and `openmp_runtimes()` read `_platform.loaded_libraries()`, not `/proc/self/maps`; the OpenMP name pattern gains
`vcomp140`, `libomp` and `libiomp5md` as DLL names. **Schema.** `optimization-report.schema.json` requires `solver.environment.pynumero_asl` with nullable members: write nulls,
and add the optional member `environment_record` (the record of 4.3). Old reports stay valid. The `nlp` extra becomes `["cyipopt==1.7.0"]`.

### 4.5 Licences
`t07_licence_inventory.py` judges PyPI closures from installed metadata, against a closed list. `--extra coolprop` gives the same verdict on each OS; its table of wheel hashes
gains the Windows and macOS keys. The LCA record is per package and does not depend on the platform; its script runs with `--check` on each leg.

For `nlp`, `m03_ipopt_inventory.py` (1172 lines, ELF and dpkg) stays the Linux x86-64 audit and is re-taken once. The other three platforms get
`scripts/environment_inventory.py`: per conda package the name, version, build, SHA-256, declared licence and the hashes of its `info/licenses` files; per pip distribution T07's
fields; and, after NLP-1 is solved, each library of `_platform.loaded_libraries()` with its owning package. It **fails** on: a loaded library without an owner outside the
operating system's directories; GPL without the GCC exception, or an unresolved licence, on a loaded library; any package named `mkl` or `intel*`; a loaded METIS other than
conda-forge `metis` 5.1.0; any HSL name. Known notices to substitute are audit section 6.5's three.

What is new against the accepted list (N1, R-450), from the solves (run): Windows adds the Microsoft C++ runtime (`vc14_runtime`, `vcomp14`) and `ucrt`, under Microsoft's
redistributable terms, and drops METIS, Scotch, SPRAL and the GCC runtime; macOS adds `libcxx` (Apache-2.0 with LLVM exception), a class already accepted; aarch64 adds nothing.

## 5. What a result may claim
- **On one platform identity:** exact replay, as everywhere: with `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS` and `MKL_NUM_THREADS` all set (ADR 0007 F4, Amendment 3). With one unset a Linux platform
  reports `compatible_reproduction`, and Windows and macOS `inspected_archived_results`, `NOT_RUN`. An optimisation record replays without Ipopt (`studies/nlp/replay.py` imports neither library), so a base install on
  the same platform replays it, exactly when its CPython is the environment's 3.13.5 and its lock is the same.
- **Between platforms:** `inspected_archived_results`, except between the two Linux platforms.
- **Optimality:** `KKT_POINT_VERIFIED` means the same on every platform: the verifier is the base install's.
- **Never claimed:** equal iteration counts, equal evaluation counts, or equal last digits of an unverified start. Nor, for a problem without a feasible point, whether a start ends by Ipopt's infeasibility verdict
  or at its iteration limit, or where its last iterate lies. Nor which of several verified starts is the candidate when their objectives agree within rounding. This holds between two processors of one platform as it
  does between platforms (`docs/derivations/X07b-ruling-1.md`; R-1375, R-1376).
- **Reproduction run to run** is claimed with `OMP_NUM_THREADS=1`, measured on all four platforms (four runs of NLP-1 on each).

**Tests.** Nine modules outside `tests/test_m05_*` hold 46 `nlp`-marked tests; they run on every leg, M05's 169 only on Linux x86-64.

| Test | What it compares | On another platform |
| --- | --- | --- |
| `test_m03_nlp_greybox` A35, A36; `test_opt_benchmarks_nlp` | analytic references, scaled 1e-6 and 1e-5 | unchanged, must pass |
| `test_the_nlp_fixtures_are_what_the_adapter_emits_today`, `test_the_q_f2_and_q_f4_measurements_...` | recorded documents under `m03_fixture_compare.py` (1e-9 relative, floors 1e-8), and closed forms (ruling 1, B1 to B11) | on the recorded class (Linux x86-64, OpenBLAS kernels `Haswell` and `Zen` only): the whole record. On any other platform or processor: same bands, less the paths ruling 1 names in its sections 3 and 4; B1 to B11 hold on every machine |
| `test_f2_amendment9` | R0 hash against F0; state bytes of two runs | must pass (R0 is structural) |

A breach on a new leg is handled by the X07a ruling: `bitwise_baseline` for a bitwise expectation, a platform-difference row for a float beyond policy. No band is widened. A path that also moves on Linux x86-64 under
another OpenBLAS kernel (`OPENBLAS_CORETYPE` at `Nehalem` and `Sandybridge`) gets no such row: the comparison itself is wrong there (P3b).

A changed status, classification or active set is a stop, not a band. **One exception, for the starts of NLP-INF alone**, which is proved infeasible without the program (claim C14): such a start may end as
(`INFEASIBLE_REPORTED`, Ipopt 2) or as (`SOLVER_FAILED`, Ipopt -1 with exactly `max_iter` iterations). The report's status stays `INFEASIBLE_REPORTED`, no start is verified, there is no candidate, and each start's active set,
`recovery_A`, objective and V5 residual are the closed forms at its own decisions. Any other ending, and three starts at the limit, is a stop.

## 6. Verification gates
| Gate | Criterion | Where |
| --- | --- | --- |
| G1 | direct against PyNumero in one environment, for every start of NLP-1 and the OPT and E01 benchmark requests: equal report status and equal classification per start; for `KKT_POINT_VERIFIED` starts decisions within 1e-9 scaled and objective within 1e-9 relative; iterations reported | WO-1, Linux x86-64 |
| G2 | `m03_nlp_check.sh` green (0.7.1's RC: 215 passed in 189 s); default suite, F0 and gate G6 green | WO-1 |
| G3 | two builds at two prefixes: `verify` 0 for both and equal conda and pip sets; one flipped lock byte, or one removed package, gives 1 | WO-2 |
| G4 | the three audited refusals: no extra, no record, wrong lock hash; each `NLP_SOLVER_UNAVAILABLE` and zero Ipopt calls | WO-3, default suite |
| G5 | per leg: A35 on NLP-1 and every OPT benchmark `KKT_POINT_VERIFIED`; four one-thread runs of NLP-1 bitwise equal but for wall time | WO-4 |
| G6 | per leg: `environment_inventory.py --check` 0; no `mkl` package or library on Windows | WO-4 |
| G7 | per leg: CoolProp modules and `test_e01_b_brightway.py`, 0 skipped, 0 failed | WO-5 |

## 7. CI
Today a push costs 831 runner minutes (run 51849464563, 2026-12-25): Windows 187, x86-64 126, macOS 149, aarch64 167, `default-install` 201, `codehealth` 1. No job builds an
environment. **The push jobs do not change.**

New job `environments` in `ci.yml`, on dispatch only, `if: inputs.environments || inputs.release_rc`, with a new boolean input; `check`, `default-install` and `identity` skip when
that input is set. It is not a workflow file of its own: GitHub dispatches a new file only once it is on the default branch, and WO-4 must run it on `wp/X07b`. Three legs
(`ubuntu-24.04-arm`, `windows-latest`, `macos-latest`), timeout 45 min each: build `nlp` with `--project none`, the nine modules, the inventory; install CoolProp and run its modules; build `lca` and run its test. Linux x86-64 has the same checks in the RC's local steps.
It is dispatched by WO-4 and WO-5 and once per release candidate, as a row of the release procedure's CI steps. **Estimate:** 15 to 20 min a leg, 45 to 60 runner minutes per
dispatch, 0 per push. The repository is public, so standard runners are not billed.

**What is lost:** a change that breaks optimisation on Windows or macOS is seen at the release candidate, not at the push; the RC then waits for the fix or the platform is
withdrawn by the admission rule. Rejected: a job at every push (at least 45 min more on each push); a weekly schedule (52 runs a year of a frozen lock and a slowly changing
module).
## 8. Work orders
Order (WO-n is X07B-n): WO-1 and WO-2 in parallel, then WO-3, WO-4, WO-5, WO-6, one `reviewer` pass, merge. Decisions go to `docs/X07b_DECISIONS.md`.

| WO | Work | Engineer, size | Pass when |
| --- | --- | --- | --- |
| X07B-1 | The direct adapter (4.4 without the record). Commit 1 adds it beside PyNumero with the G1 comparison; commit 2 removes PyNumero, `libpynumero_ASL` and its hash; commit 3 re-takes the optimisation fixtures with the reason | Opus, 150k | G1, G2 |
| X07B-2 | `openflowsheet.environments`: ids, locks, `build`, `verify`, `lock`; the two bash scripts removed and their callers (`m03_nlp_check.sh`, `release_rc_local.py`, `generator_checks.yaml`, docs) moved | Opus, 150k | G3 on Linux x86-64; unit tests of lock parsing and platform choice in the default suite, no network |
| X07B-3 | The record in `audited_solver`, `environment_problems` over `loaded_libraries`, schema member, `environment_inventory.py` | Opus, 150k | G4; inventory passes on Linux x86-64 beside the old audit, with the same package set |
| X07B-4 | the `environments` job; the three legs to green; `AUDITED_PLATFORMS`; three licence records | Opus, 200k, and 2 to 5 CI rounds | G5, G6 per admitted platform |
| X07B-5 | CoolProp's Windows and macOS hashes in lock, `test_s07_packaging.py` and `docs/s07-coolprop-licences.json`; `lca` on the legs | Sonnet, 100k | G7; the push jobs still install the Linux wheel only |
| X07B-6 | Install page, optimisation and limitations pages, message `nlp_solver_unavailable`, support envelope with harvest, release-procedure row, manifest `evidence/X07b/` | Sonnet, 120k | generators' `--check`; `tests/test_t08_w2_*.py`, `tests/test_m07a_harvest.py` |

New modules land at code health 9.0 or higher. `main` takes the branch after CI is green on four legs and F0 passes.

**An ADR is needed: ADR 0032 Amendment 2**, written before X07B-1 merges. It holds: (a) D1, the direct cyipopt adapter in place of PyNumero, a departure from blueprint A06; (b)
D5, four locks, the admission rule and MKL excluded; (c) section 5's claims. ADR 0033 and ADR 0007 do not change. CoolProp's hashes need a register entry only.

## 9. For the user
| Id | Question | Needs | Default |
| --- | --- | --- | --- |
| U1 | Accept, for the optional `nlp` environment on Windows, Microsoft's C++ runtime and `ucrt` under Microsoft's terms (downloaded by the user from conda-forge, not distributed by the project) | preference (licence) | accept; Intel MKL stays excluded. Until then Windows stays refused, the rest proceeds |
| U2 | `c1.reactor` stays refused on Windows in 0.8, X13's units being the reactors there; the roadmap line is reworded | preference (scope) | yes |
| U3 | Accept ADR 0032 Amendment 2 when it is written | signature | X07B-1 to X07B-5 are built on it as Proposed; no merge before the card |

**U1 and U2 answered (2026-12-26, card `ofs-08-x07b-platforms`, signed, choice C; R-1343).** U1: accepted, for the optional `nlp` environment on Windows; Intel MKL stays excluded. U2: **no**. A design for running `c1.reactor` on Windows in 0.8 is written (order X07B-D2); building it is not decided by this card.
The user's note: "In general I want all features available everywhere". Until that design is built the table of 3.1 stands, and the refusal on Windows with it.

## 10. Risks and open facts
| Fact | Settled by | Meanwhile |
| --- | --- | --- |
| cyipopt with PyPI's numpy and CasADi in conda's Python on Windows and macOS; two OpenBLAS copies in one process works on Linux only so far | X07B-4's first dispatch | platform refused |
| the Windows MUMPS (`flang`, own ordering only) verifies every benchmark | G5 | platform refused |
| conda-forge withdraws a pinned file | the next `build` | the lock is re-made for that platform and its inventory re-taken |
| the trust-region study runs without `libpynumero_ASL` (read: it uses the NL writer and the executable) | G2, `tests/test_m05_*` | if not, WO-1 stops and reports |

Not checked: the licence files inside the Windows and macOS packages (declared licences only); CI minutes of the new job; the exact list of digit comparisons in the nine
modules beyond section 5's table.
