# X07b decisions, measurements and findings (append-only)

Design: `docs/design/X07b-environments.md`. Numbers come from `.venv-nlp` on SMM-TR09 (linux x86-64), one thread, unless a line says otherwise.

## X07B-1: the direct cyipopt adapter in place of PyNumero

**MEASURED X07B-1-1 (gate G1, 2026-12-26).** `scripts/x07b_g1_compare.py` at the commit that adds it (the next one removes it with PyNumero), both problem classes in one process, every direct
solve first, 33 starts of 16 cases (NLP-1,
NLP-INF, the eight OPT requests and the three performance requests, three E01 assessment objectives). Every report status, start classification, Ipopt status and active set is
equal: **PASS**. "it" is direct/PyNumero; "d" the worst decision difference, scaled; "f" the worst relative objective difference on the re-solved simulation; "y" and "adm" the
outputs and their admissibility rows.

| Case | Status | y, adm | it, per start | d | f |
| --- | --- | --- | --- | --- | --- |
| NLP-1 | KKT_POINT_VERIFIED | 0, 0 | 21/21 16/16 17/17 | 1.1e-16 | 8.9e-16 |
| NLP-INF | INFEASIBLE_REPORTED | 0, 0 | 181/167 239/317 104/113 | 6.3e-3 (not a solution) | 0.33 (not a solution) |
| OPT-A1 | KKT_POINT_VERIFIED | 1, 1 | 8/8 | 0 | 0 |
| OPT-A2 | KKT_POINT_VERIFIED | 1, 1 | 11/11 12/12 14/14 | 5.6e-17 | 1.1e-16 |
| OPT-A2b | KKT_POINT_VERIFIED | 1, 1 | 13/13 14/14 13/13 | 5.6e-17 | 5.6e-17 |
| OPT-A3 | KKT_POINT_VERIFIED | 1, 1 | 7/7 | 0 | 0 |
| OPT-C0 | KKT_POINT_VERIFIED | 4, 3 | 8/8 | 0 | 0 |
| OPT-N1 | INFEASIBLE_REPORTED | 1, 1 | 28/28 | 0 | 0 |
| OPT-C | KKT_POINT_VERIFIED | 14, 13 | 11/11 11/11 | 4.4e-16 | 3.8e-16 |
| OPT-L | KKT_POINT_VERIFIED | 11, 10 | 500/500 (SOLVER_FAILED, Ipopt -1, on both) 181/181 | 0 | 0 |
| perf TH-R1 | KKT_POINT_VERIFIED | 4, 4 | 10/10 10/11 | 7.4e-10 | 1.6e-20 |
| perf M1 | KKT_POINT_VERIFIED | 0, 0 | 8/8 8/8 | 1.4e-14 | 2.8e-14 |
| perf C-MW | KKT_POINT_VERIFIED | 0, 0 | 10/10 8/9 | 5.5e-13 | 2.3e-13 |
| E01-B tac | KKT_POINT_VERIFIED | 3, 2 | 24/24 28/28 15/15 | 0 | 0 |
| E01-B ncac (a declared row on an output) | KKT_POINT_VERIFIED | 5, 3 | 14/14 | 0 | 0 |
| E01-P2 tac | KKT_POINT_VERIFIED | 5, 4 | 15/15 14/14 16/16 | 2.6e-14 | 1.5e-15 |

The closest to the 1e-9 band is TH-R1's start 1: 7.4e-10 scaled, with one iteration less; its objective is a flat quadratic there (difference 1.6e-20). What each class hands
Ipopt (bounds, scaling, objective, gradient, rows, Jacobian, matched by name, at the start and at a moved point) differs by at most 2.8e-14, and is bitwise equal in 12 cases.

**MEASURED X07B-1-2 (the trust-region study without `libpynumero_ASL`).** On the tree of 71d242a8b with `PYOMO_CONFIG_DIR` an empty directory, where
`AmplInterface.available()` is `False`: the 169 `nlp` tests of `tests/test_m05_*.py` pass (164 in one run, and the 5 replay tests that need a git repository in a second). The
study does not need the library.

**FINDING X07B-1-3: PyNumero changed the arithmetic of the whole process.** Building a `PyomoNLP` calls the AMPL library's `fpinit`, which sets the x87 control word from 0x37f (64-bit
precision) to 0x27f (53-bit) and leaves it. OpenBLAS's `dnrm2` uses the x87 unit: 35 of 100 norms of a random vector change in the last digit. So an NLP-INF solve took another path
depending on whether PyNumero had been used before it in that process. Direct route: 132, 326, 106 iterations after PyNumero (the design's probe, and a first run of G1 that interleaved
the two), 181, 239, 104 alone; setting 0x27f by hand gives the first set bit for bit. The direct adapter alone runs at the default 0x37f, and G1 above judges it there. All verified starts
pass in both states: the first, interleaved run also passed on all 16 cases. Eleven runs at 0x37f under other thread
variables, imports and heap layouts gave the same NLP-INF counts.

**DECISION X07B-1-4: what leaves with PyNumero, besides the two classes and the hash.** The build of `libpynumero_ASL` in `scripts/build-m03-ipopt-env.sh`, its toolchain lock
`benchmarks/m03/nlp-build-conda-explicit.txt`, the inventory's `stand-in` workload (a PyNumero gray box) and its three PyNumero members, and `OutputBlock.constraint` with
`PHASE_COMPONENT` (names of Pyomo components). Alternative: leave the toolchain lock to X07B-2, which would leave a lock nobody reads. Both inventories were re-taken in the
existing `.venv-nlp`: `locks.build` gone, the NLP-1 workload maps 179 objects, not 181 (`libpynumero_ASL.so` and the `libasl.so` it needs), G1 to G6 PASS, and the host's
`libc6` moved from deb13u5 to deb13u6 (compared by package name only). The file still lies in `.venv-nlp`, unused. Reversible by: reverting the commit.

**DECISION X07B-1-5: `PYOMO_CONFIG_DIR` stays set** in `m03_nlp_check.sh` and the inventory: the trust-region study's Pyomo reads the account's `~/.pyomo` otherwise.

**FINDING X07B-1-6: the `nlp` extra still names pyomo and packaging.** Section 4.4 makes it `["cyipopt==1.7.0"]` under "Availability", with the record. The trust-region study
needs Pyomo from it until X07B-2's `trust-region.pip.lock` exists, so it is left to X07B-3.

**FINDING X07B-1-7: public text that still says "through Pyomo and cyipopt".** `messages/catalogue/refusals.yaml` (`nlp_solver_unavailable`), `docs-site` install, optimisation,
studies and index pages. X07B-6 owns them; not touched here.

**MEASURED X07B-1-8: evaluation counts.** Per start of NLP-1 the adapter makes one Jacobian call less than the PyNumero route (iterations + 2, not + 3), which test A40 now
asserts. PyNumero skipped an evaluation at an unchanged point and the adapter does not: one residual call more on OPT-N1 (45 against 44).

**DECISION X07B-1-9: `libasl.so` is now pinned as the Ipopt executable's own object.** The test on the trust-region inventory asserted two objects beyond NLP-1's; it now asserts three,
each with its package. NLP-1 shared `libasl.so` only through `libpynumero_ASL`. The file and its SHA-256 are unchanged.

**MEASURED X07B-1-10: the re-taken NLP records.** `nlp_1_solved.json`, `nlp_inf_solved.json`, the three start fixtures cut from their start 0, and `nlp-measurements.json`. No status,
classification, check outcome or active-set member moved. Reason: the direct route adds the rows in another order and runs at the default x87 precision (X07B-1-3), so Ipopt stops at
points that differ in the last digits on NLP-1, and takes another path on the infeasible NLP-INF, whose end points are not solutions.

- **NLP-1's `candidate` is now start 0's point, not start 1's**, and its `state_sha256` moved with it. The three objectives tie to 1e-15 (old 0.6139625070047441, ...436, ...443; new
  ...440, ...445, ...448) and the lowest is taken. Which start wins that tie is not a claim.
- `closest.ratio`, the measurement record's margin, went from 105.7 to 85.9. Q-F2 asks at least 10. It is Ipopt's own primal infeasibility at start 1.
- The two `pynumero_asl` members went from a path and a hash to null. `tests/fixtures/opt/replay/OPT-A2`, a record written through PyNumero, is not re-taken: it shows that old records
  stay valid.

Not in the tables: counts, wall times, each measurement's `ratio` (its tolerance over its value), and 29 values that moved by at most 1e-12 relative.

`nlp_1_solved.json`:

| Field | Old | New |
| --- | --- | --- |
| `candidate.active_set[0].slack` | 2.68008e-12 | 2.68069e-12 |
| `candidate.checks[1].scaled_difference_inf` | 2.47383e-15 | 1.65793e-14 |
| `candidate.checks[1].worst_variable` | U-FLASH.Q | S5.N |
| `candidate.checks[3].splits[1].margin` | 0.0816052726677 | 0.0816052726676 |
| `candidate.checks[4].stationarity_residual_inf` | 1.31601e-09 | 1.43166e-09 |
| `candidate.checks[5].constraint_values.recovery_A` | 2.68008e-12 | 2.68069e-12 |
| `candidate.constraint_values.recovery_A` | 2.68008e-12 | 2.68069e-12 |
| `candidate.kkt.constraint_gradients_scaled.recovery_A[0]` | 3.33067e-16 | -8.88178e-16 |
| `candidate.kkt.multipliers.recovery_A` | 3.39115487872 | 3.39115487874 |
| `candidate.kkt.objective_gradient_scaled[0]` | 1.31601e-09 | 1.43166e-09 |
| `candidate.kkt.objective_gradient_scaled[1]` | 3.40264048528 | 3.4026404853 |
| `candidate.kkt.stationarity_residual_inf` | 1.31601e-09 | 1.43166e-09 |
| `candidate.slacks.recovery_A.lower` | 2.68008e-12 | 2.68069e-12 |
| `candidate.state_sha256` | 8e24866e364e | 431c20fd00dc |
| `starts[0].checks[1].scaled_difference_inf` | 2.54611e-14 | 1.65793e-14 |
| `starts[0].checks[4].stationarity_residual_inf` | 1.43171e-09 | 1.43166e-09 |
| `starts[0].checks[5].constraint_values.recovery_A` | 2.68052e-12 | 2.68069e-12 |
| `starts[0].ipopt_final.dual_infeasibility` | 1.98444e-13 | 1.98244e-13 |
| `starts[0].ipopt_final.primal_infeasibility` | 3.63798e-11 | 5.82077e-11 |
| `starts[1].checks[1].scaled_difference_inf` | 2.47383e-15 | 1.36187e-14 |
| `starts[1].checks[1].worst_variable` | U-FLASH.Q | S5.N |
| `starts[1].checks[4].stationarity_residual_inf` | 1.31601e-09 | 1.31606e-09 |
| `starts[1].checks[5].constraint_values.recovery_A` | 2.68008e-12 | 2.68041e-12 |
| `starts[1].ipopt_final.dual_infeasibility` | 3.42371e-13 | 3.42447e-13 |
| `starts[1].ipopt_final.primal_infeasibility` | 9.45874e-11 | 1.16415e-10 |
| `starts[2].checks[1].scaled_difference_inf` | 1.06581e-14 | 1.53951e-14 |
| `starts[2].checks[4].stationarity_residual_inf` | 8.21679e-10 | 8.21682e-10 |
| `starts[2].checks[5].constraint_values.recovery_A` | 2.68063e-12 | 2.68074e-12 |
| `starts[2].ipopt_final.dual_infeasibility` | 2.50343e-12 | 2.50353e-12 |
| `starts[2].ipopt_final.primal_infeasibility` | 4.36557e-11 | 5.09317e-11 |

`nlp_inf_solved.json`:

| Field | Old | New |
| --- | --- | --- |
| `starts[0].checks[1].scaled_difference_inf` | 0.826156 | 0.911663 |
| `starts[0].checks[3].splits[0].margin` | 0.276749 | 0.28297 |
| `starts[0].checks[3].splits[1].margin` | 0.106514 | 0.0975939 |
| `starts[0].checks[4].stationarity_residual_inf` | 53.0496 | 86.253 |
| `starts[0].checks[5].objective` | 1.32376 | 1.75505 |
| `starts[0].final_decisions.U-SPLIT.split_fraction` | 0.932725 | 0.939035 |
| `starts[0].ipopt_final.complementarity` | 14.9307 | 15.6938 |
| `starts[0].ipopt_final.dual_infeasibility` | 5.67403e-05 | 9.90217e-05 |
| `starts[0].ipopt_final.primal_infeasibility` | 0.044792 | 0.0470813 |
| `starts[1].checks[1].scaled_difference_inf` | 0.828482 | 0.826279 |
| `starts[1].checks[3].splits[0].margin` | 0.276933 | 0.276758 |
| `starts[1].checks[3].splits[1].margin` | 0.10625 | 0.1065 |
| `starts[1].checks[4].stationarity_residual_inf` | 53.8351 | 53.0911 |
| `starts[1].checks[5].objective` | 1.33385 | 1.32429 |
| `starts[1].final_decisions.U-SPLIT.split_fraction` | 0.932914 | 0.932735 |
| `starts[1].ipopt_final.complementarity` | 14.7489 | 14.4585 |
| `starts[1].ipopt_final.dual_infeasibility` | 5.86677e-05 | 5.77654e-05 |
| `starts[1].ipopt_final.primal_infeasibility` | 0.0442467 | 0.0433755 |
| `starts[2].checks[1].scaled_difference_inf` | 0.830461 | 0.830473 |
| `starts[2].checks[3].splits[0].margin` | 0.277089 | 0.27709 |
| `starts[2].checks[3].splits[1].margin` | 0.106026 | 0.106025 |
| `starts[2].checks[4].stationarity_residual_inf` | 54.5084 | 54.5126 |
| `starts[2].checks[5].objective` | 1.34251 | 1.34256 |
| `starts[2].final_decisions.U-SPLIT.split_fraction` | 0.933074 | 0.933075 |
| `starts[2].ipopt_final.complementarity` | 16.4085 | 16.413 |
| `starts[2].ipopt_final.dual_infeasibility` | 6.00598e-05 | 6.00633e-05 |
| `starts[2].ipopt_final.primal_infeasibility` | 0.0492256 | 0.049239 |

`nlp-measurements.json`:

| Field | Old | New |
| --- | --- | --- |
| `q_f2.closest.ratio` | 105.722 | 85.8993 |
| `q_f2.starts[0].measured.constraint_abs.value` | 2.68052e-12 | 2.68069e-12 |
| `q_f2.starts[0].measured.ipopt_dual_infeasibility.value` | 1.98444e-13 | 1.98244e-13 |
| `q_f2.starts[0].measured.ipopt_primal_infeasibility.value` | 3.63798e-11 | 5.82077e-11 |
| `q_f2.starts[0].measured.multiplier_relative_error.value` | 9.10263e-11 | 9.10248e-11 |
| `q_f2.starts[0].measured.objective_error.value` | 9.08962e-12 | 9.08951e-12 |
| `q_f2.starts[0].measured.stationarity_residual.value` | 1.43171e-09 | 1.43166e-09 |
| `q_f2.starts[0].measured.v2_scaled_difference.value` | 2.54611e-14 | 1.65793e-14 |
| `q_f2.starts[1].measured.constraint_abs.value` | 2.68008e-12 | 2.68041e-12 |
| `q_f2.starts[1].measured.ipopt_dual_infeasibility.value` | 3.42371e-13 | 3.42447e-13 |
| `q_f2.starts[1].measured.ipopt_primal_infeasibility.value` | 9.45874e-11 | 1.16415e-10 |
| `q_f2.starts[1].measured.multiplier_relative_error.value` | 8.55639e-11 | 8.55668e-11 |
| `q_f2.starts[1].measured.objective_error.value` | 9.08917e-12 | 9.09006e-12 |
| `q_f2.starts[1].measured.stationarity_residual.value` | 1.31601e-09 | 1.31606e-09 |
| `q_f2.starts[1].measured.v2_scaled_difference.value` | 2.47383e-15 | 1.36187e-14 |
| `q_f2.starts[2].measured.constraint_abs.value` | 2.68063e-12 | 2.68074e-12 |
| `q_f2.starts[2].measured.ipopt_dual_infeasibility.value` | 2.50343e-12 | 2.50353e-12 |
| `q_f2.starts[2].measured.ipopt_primal_infeasibility.value` | 4.36557e-11 | 5.09317e-11 |
| `q_f2.starts[2].measured.multiplier_relative_error.value` | 6.22254e-11 | 6.22248e-11 |
| `q_f2.starts[2].measured.objective_error.value` | 9.08984e-12 | 9.09028e-12 |
| `q_f2.starts[2].measured.stationarity_residual.value` | 8.21679e-10 | 8.21682e-10 |
| `q_f2.starts[2].measured.v2_scaled_difference.value` | 1.06581e-14 | 1.53951e-14 |

## X07B-2: `openflowsheet.environments`, the locks and the callers

**DECISION X07B-2-1: the environment is made in its final place and deleted on any failure, on every platform** (the fallback of design section 4.3, step 6). Measured on Linux x86-64
with micromamba 2.9.0: `--relocate-prefix` itself works (the 41 packages carry the final path, only `conda-meta/history` names the other), but pip then writes the `.partial` interpreter
into the console scripts of its wheels (`f2py`, `numpy-config`, `jsonschema`, `pyomo`), and `venv` into `pyvenv.cfg`, so the renamed prefix holds broken scripts. A build that is killed
leaves a prefix without a record: `verify` gives 1, and the next `build` refuses the prefix. Alternative: rename, then rewrite the scripts by hand. Reversible by: `build.py` alone.

**DECISION X07B-2-2: the three recipe-named notices are committed, `benchmarks/m03/notices/`** (seven files, 4.4 KB, copied from the root checkout's `.venv-nlp`), and the inventory reads them there. The old script
fetched them from sqlite.org, GitHub and mumps-solver.org into each environment; section 4.3 has no such step, and the environment then holds its locks and its record only.
Alternative: fetch them in `build`. Reversible by: `RECIPE_NOTICES` in `scripts/m03_ipopt_inventory.py`.

**DECISION X07B-2-3: `nlp.pip.lock` names one wheel per platform**, the one pip takes there (computed with `packaging.tags`: glibc platforms, `win_amd64`, macOS 14 arm64, as the conda solve's
`CONDA_OVERRIDE_OSX=14.0`). So on macOS numpy and scipy are the `macosx_14_0` wheels, which the default install takes too, and macOS 13 is not served. Alternative: every wheel's hash,
which leaves the choice to pip. Reversible by: adding hashes.

**DECISION X07B-2-4: small choices.** `lock` prints the new lock and overwrites nothing. Without `--cache` the downloads are removed at the end; the inventory needs the cache kept
(it reads the packages' own notices there). `build lca` runs no `pip check` (on Windows `requirements.lock` lacks the Windows-only dependencies); `verify` compares every version. The
`.pth` line to the checkout is gone: `release_rc.py` sets `PYTHONPATH=src` for its items. pip's own version is not compared in `lca`: `venv` brings it.

**MEASURED X07B-2-5 (gate G3, Linux x86-64, 2026-12-26).**

| Check | Result |
| --- | --- |
| two builds of `nlp`, two prefixes, one cache | exit 0, 0; `verify` 0, 0; records byte-equal |
| conda sets (name, SHA-256) | 41 = 41, equal, and equal to the root checkout's `.venv-nlp` |
| pip sets (name, version) | 12 = 12, equal, and equal to `.venv-nlp` |
| one byte flipped in `nlp.pip.lock`; one in the conda lock (a scratch copy of the package) | `verify` 1; 1 |
| `build` with the flipped conda lock | exit 1 (micromamba: incorrect downloads), no prefix left |
| scipy uninstalled; then conda's tzdata removed too | `verify` 1; 1, each package named |
| `build lca` from `/usr/bin/python3`, then `verify` | 0; 0 |
| both Ipopt inventories re-taken in the first build | only `locks` and the notices' paths move; G1 to G6 PASS |

**MEASURED X07B-2-6 (the three other platforms: solved, not built).** `lock nlp` on this machine, conda-forge of 2026-12-26: Linux aarch64 41 packages, Windows 27, macOS arm64 33 (numpy left out). Every one
of the 142 conda lines of the four locks is in conda-forge's index with that SHA-256 and answers HEAD with 200; all 521 pip hashes of `nlp`, `trust-region` and `lca` are on PyPI and not
yanked. Windows: `mumps-seq` 5.8.2 `flang`, no MKL and no Intel package. Declared licences that Linux x86-64 does not have: Windows `ucrt`, `vc14_runtime`, `vcomp14` (Microsoft's terms, the open card), `vc` (BSD-3-Clause);
macOS `libcxx` (Apache-2.0 with LLVM exception); aarch64 none (its `ld_impl_linux-aarch64` is GPL-3.0-only, as `ld_impl_linux-64` is here; a linker, not loaded). Section 4.5 covers all of them. **No environment was
built from these three locks.** They are newer than the x86-64 one, which keeps the packages of October (a new solve there would move 23 of them).

**FINDING X07B-2-7: `urllib` needs the system's certificates.** python.org's macOS Python has none until its `Install Certificates` command is run; the fetch of micromamba then ends as
`environment_download_failed`. conda's, Homebrew's and the runners' Pythons have them. For X07B-6's install page.

**FINDING X07B-2-8: what `codehealth diff` says about this work.** It judges the head with the base's layer table, which does not know `openflowsheet.environments`, so it reports the package's imports of
`_platform` and `_files` as violations; `codehealth arch` on the head has none for the package. It also names three paths in `docs/derivations/S07-spec.md` and `V03-release-spec.md`, specifications of past
packages that say where a lock or a script was then; not edited.

**DECISION X07B-2-9: `scripts/build-lca-env.sh` stays, as a call of the builder.** The release gate (RP.L08, `tests/test_rel_release_gate.py`) checks at the current commit that the script each committed line file names
exists, and 0.4's to 0.7's name this one for item `E01-G5-lca`. The line files are history and are not edited. Unlike the old script it refuses an existing prefix. The 0.8 line can name
`src/openflowsheet/environments/build.py`; then the file goes only if the gate stops reading the old lines at HEAD.

**DECISION X07B-2-10: two closed lists of the default suite name the new package.** `test_package_imports.LAYERS` gains `environments`; `test_t08_w2_inventory.SHIPPED_DATA` (T08.A32) gains the eight files of
`locks/`, under the reason it gives for `reactor-env.lock`: pin files of the project, no third-party content. For the reviewer.

**MEASURED X07B-2-11 (Linux x86-64, 2026-12-26).** `m03_nlp_check.sh` with the nlp modules in the new build: 217 passed, both inventories reproduced, exit 0 (a first run with `MKL_NUM_THREADS` and
`OPENBLAS_NUM_THREADS` set gave 1 failure: the fixture records them as unset). In the new `lca`: `test_e01_b_brightway.py` 4 passed, the three others of item `E01-G5-lca` 40 passed.
`t08_dist.py`: PASS, eight lock files in the wheel. The wheel in a bare venv outside the checkout: `build nlp --project <wheel>` 0, `verify` 0, also from the built environment itself, where
`audited_solver()` is available. Not run: `release_rc_local.py` step 17.

## X07B-3a: the environment record decides whether the optimiser is available

**DECISION X07B-3a-1: the record's problem is named whenever there is one, also where the extra is absent.** So a default install's detail text now ends with the command that builds the environment, and the five fixtures
that carry the text are re-taken. The record is compared with the machine's own platform id, not with the one a test gives `audited_solver`. Alternative: only where the extra is present, as the platform's
clause (OPT review M6); then the text a user without the environment reads has no command. The text names no platform, so it is the same on the four. Reversible by: one condition in `audited_solver`.

**DECISION X07B-3a-2: the judgement of the loaded libraries is a module of its own, `studies/nlp/loaded_stack.py`.** `greybox` imports cyipopt, so nothing in it can be tested in the default suite; the new module
imports neither cyipopt nor CasADi, and its functions take lists of paths, so all four legs test all three systems' file names. `greybox` keeps `environment_problems` and `openmp_runtimes` as imported names.
Reversible by: moving the functions back.

**DECISION X07B-3a-3: small readings of section 4.4.** `mkl_*` includes `libmkl_*`, its name on Linux and macOS. Library names are matched without regard to case. Loaded paths are resolved first: a loader reports
the path it was asked for, with `..` in it. `m03_nlp_check.sh` runs `verify` on its prefix first and exits 2 when that fails; it took the prefix as an argument already.

**FINDING X07B-3a-4: `.venv-nlp` of the root checkout is refused once this lands on `main`** (it has no record; tried: exit 2, nothing written to it). Whoever holds it then removes it and builds it again, from `main`:
`PYTHONPATH=src .venv/bin/python -m openflowsheet.environments build nlp --prefix .venv-nlp --cache .reference-downloads/m03-ipopt --project none`. Branches without this change can use the new one too: its
packages are the same (X07B-2-5). `scripts/generator_checks.yaml` keeps that path; its `common_inputs` has `pyproject.toml`, so both inventories were due by themselves.

**FINDING X07B-3a-5: the standing acceptance M03 N1 lapses at the next release candidate.** Its scope includes `extract:pyproject_extra:nlp`, which is now `["cyipopt==1.7.0"]`, and the audit document and inventory.
No package was added. `release/acceptances.md` is not edited: the user accepts again at the release.

**FINDING X07B-3a-6: a changed `nlp` lock now needs the two solved fixtures re-taken**, because they carry the lock hashes. Public text on Pyomo in `docs-site` and the message catalogue stays with X07B-6 (X07B-1-7).

**DECISION X07B-3a-7: the served surface moves, `01991c15` to `123fb2a8`, link c_22 (R-1349).** A job's result embeds the report, so the optional member shows in `get_job_result`'s output schema and in the six
responses that embed a job; without the member all are the earlier digests exactly. `wp/F7` and the branches from it have a c_22 of their own (F7-A1): whichever merges second renumbers its link and re-takes
its digest. Alternative: serve the job schema without the member, which would make a result differ from its schema. Reversible by: the schema and the link's commit together.

**MEASURED X07B-3a-8 (Linux x86-64, 2026-12-26; an environment built for this order, `verify` 0).**

| Check | Result |
| --- | --- |
| G4: no extra, no record, another lock hash | each `NLP_SOLVER_UNAVAILABLE` with its own text; neither the adapter nor cyipopt imported, so no Ipopt call; `tests/test_x07b_availability.py`, default suite |
| `m03_nlp_check.sh` on the `mark.nlp` modules | 217 passed, 225 deselected in 208.93s (0:03:28), both inventories reproduced, exit 0 |
| reports before and after, one environment, wall times blanked, floats by `repr` | `opt_m03_dump.py --nlp` 4651 values, the eight requests of `benchmarks/opt/requests` 2445: ten differences, each the new `environment_record` (NLP-1, NLP-INF, E01-TAC, seven OPT reports; OPT-C0 is `UNSUPPORTED` before and after, without a solve) |
| default suite, 157 files | 4325 passed; the four files that failed failed on the served digest (X07B-3a-7) and pass with the link: 207 passed with `test_x06_mcp_http.py` |
| `corpus_identity.py --check`; mypy; ruff | PASS; 583 files, no issue; clean |
| `codehealth diff` against 4fea93fd3 | PASS, debt 30.20 to 30.20 |

Run without a module list, `m03_nlp_check.sh` stops at collection: twelve modules import mpmath, which that environment does not have. The release procedure gives it the `mark.nlp` modules, as here.
Not run: Windows, macOS and aarch64 (their file names are tested on lists only); `release_rc_local.py`. `codehealth diff` names line references into `pyproject.toml`, the envelope and `greybox.py` in past specifications that moved by a few lines; not edited.

Re-taken documents: the five fixtures with the refusal text; `nlp_1_solved.json` and `nlp_inf_solved.json` (the new member, and wall times); both Ipopt inventories (gate G6 lists the shorter extra);
`docs/support-matrix.md` (U05 names an environment without the record).

## X07B-7: the kill chain of `c1.reactor` on Windows

Card `ofs-08-c1-windows` A; `docs/design/X07b-c1-windows.md` sections 3, 5 and 7; ADR 0033 Amendment 1; R-1344, R-1345. **Nothing here has run on Windows, macOS or aarch64:** gates K1 to K5 there are open until the
orchestrator's dispatch. The refusal on Windows stays.

**DECISION X07B-7-1: the started child is a class of its own, `adapters/external/child_process.py`.** With the job inside `launcher.py` that file's code-health debt rose from 9.2 to 14.0; split, it is 8.0. The POSIX calls, their
arguments and their order are the earlier ones (`creationflags=0` is `Popen`'s default). Reversible by: moving the class back.

**FINDING X07B-7-2: two gaps for an orphaned worker on Windows, both older than this order.** (a) `t07_process_support.gone` reads `/proc`, so off Linux it always says "gone", and
`test_a_killed_server_leaves_owner_lost_and_its_worker_exits` proves nothing about the worker there. (b) A worker finds out that its server died by a change of `os.getppid()` (`application/jobs/worker.py`); on Windows that number is expected
not to change (from memory, not run), so the worker would run on to its own end. Not changed here: outside the order. The probe's step `orphan_getppid` measures it. The kill-chain module uses `m02_child_support.ended`, which judges on every platform.

**DECISION X07B-7-3: K1's 20 attempts, K2 and K4 start the child from a venv,** because the reactor's environment is one and its `python.exe` on Windows is a redirector. K3 runs the worker's own interpreter, as the test hook does.

**DECISION X07B-7-4: the fallbacks are measured in every dispatch, not only after a failure** (`tests/support/reactor_probe.py`, `judged: false`): K1 without the bootstrap (once, for the record), the `PeekNamedPipe` bootstrap (20 attempts, up to
the first failure), the `__PYVENV_LAUNCHER__` route, a kill of the redirector alone, and the ends by our job. So one run gives the next step whatever fails. A child whose import hangs writes every thread's stack after 20 s, and the record keeps it.

**DECISION X07B-7-5: a `reactor` dispatch runs that job alone;** `check`, `default-install` and `identity` skip as they do for `release_rc`. Other dispatches and pushes run what they ran. On a push, the kill-chain module now also runs in the Windows and macOS legs of `check`.

**MEASURED X07B-7-6 (Linux x86-64, 2026-12-26).**

| Check | Result |
| --- | --- |
| kill-chain module, three runs in a row | 23 passed each, 26.4 to 27.0 s; no child alive after it |
| K numbers there | K1 20 of 20, slowest 0.368 s; K2 1.004 s; K3 both gone 0.533 s after the cancel (grace 0.5 s), child gone 0.005 s after the worker; K4 0.029 s and, by the lifeline, 0.003 s |
| before and after (448e7a326), command, variables in their order, and fingerprint, dumped and hashed | equal bytes, synthetic child and the real reactor's handshake (`child_cont.py`, v4's profile, fingerprint `00c7ca35...`): both dumps `7072d877...` |
| `child.py`, `child_cont.py`, `reactor-env.lock`, variants | no diff |
| touched tests with the workflow tests; the other `test_m02_*` and `test_x02_wo4_external.py` | 115 passed, 1 skipped (the Job Object test); 573 passed |
| mypy for linux, win32 and darwin; ruff | 585 files, no issue each; clean |
| `corpus_identity.py --check` | PASS, M1 to M9 |
| `codehealth diff` against `wp/X07b` | PASS, debt 12.20 to 11.00 |

**Stopped here, at the order's hard stop, with one check open:** `tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`, `tests/test_f1_builtin_identity.py` and `tests/test_wo_ledger.py` had not finished on one core
when this was committed. They have to be run at the head before a merge.

Line references to `ci.yml` in `docs/NEW_HOST_SETUP.md` moved by 7 lines. M07's specification names a line of `launcher.py` that moved; a past document, not edited.

**DECISION X07B-7-7 (the orchestrator, after the report): `scripts/t08_support_matrix.py` compares Python series.** The job `reactor` names `3.13.5`, the exact version of the reactor's environment, and T08.A20 failed: envelope `3.13`, code
`3.13` and `3.13.5`. The envelope states a series, so a patch counts as its series; a job on another series still fails, with a test for both. Alternative: `3.13` in the job, which would then test another patch than the design names.
Reversible by: reverting the commit.

**DECISION X07B-7-8 (the orchestrator, after the report): the test of R-1063 names two jobs.** `test_ci_installs_the_windows_lock_on_the_windows_leg_only` allowed one installing step in the whole workflow; the job `reactor` has a Windows
leg and needs the lock too. The test now asks it of `check` and `reactor`, each with the same guard, options and order. Reversible by: reverting the commit.

**X07B-7, run 1 of 3 on Windows** (the orchestrator, 2026-12-26 12:54Z): dispatched at the commit of this line, `reactor=windows`. The push itself is marked to skip the full CI, which this branch does not need yet. Results follow here.

**MEASURED X07B-7-9: run 1 of 3 on Windows, 51950670749 at c17178dfa, K1 to K5 PASS** (Windows Server 2025, Python 3.13.5). The module three times: 19 passed and 4 skipped each (the four that imitate Windows on POSIX), 0 failed.

| Gate | Bound | First run of the module |
| --- | --- | --- |
| K1 | 20 of 20 in 30 s | 20 of 20, slowest 0.453 s; without the bootstrap it hangs (stopped at 30 s) |
| K2 | 1.0 to 3.5 s | 1.009 s |
| K3 | 1.0 s after the grace of 0.5 s; 2.0 s | both gone 0.539 s after the cancel; child gone 0.005 s after the worker |
| K4 | 2.0 s; exit 70 in 2.0 s | both gone 0.005 s after the launcher; exit 70 after 0.011 s; two processes, the redirector and its interpreter |
| K5 | none alive; three green runs | none alive; three of three |

Beside the gates: the polling fallback answers 20 of 20 and is not needed; the `__PYVENV_LAUNCHER__` route works and is not needed; numpy with scipy 3 of 3.

**FINDING X07B-7-10 (confirms X07B-7-2 (b)): on Windows a process does not see its parent end.** `os.getppid()` was 5640 before and after. It is the only sign by which a worker learns that its server died (`application/jobs/worker.py:148`), so an
orphaned worker runs on to the end of its job there. Work order X07B-11.

## X07B-8: the reactor environment on every platform

Design section 4. **Nothing of this order has run on Windows, macOS or aarch64.** The command is `python -m openflowsheet.adapters.pymrm.env build --variant <id>`; there is no `openflowsheet env build`.

| Item | Built |
| --- | --- |
| 1 Paths | `backends.environment_python` (used by `pinned_program` and `env.py`) and `env._site_packages` ask `environments.layout`; the stage is `.partial-<random>` |
| 2 Export | `git -c core.autocrlf=false` on `clone`, `checkout`, `status`, `archive`, and also on `rev-parse`, where it changes nothing |
| 3 Bytecode | `-B` on Windows at each start of the environment's Python, listed below; Linux's command lines are unchanged |
| 4 Install | `--only-binary=:all:` |
| 5 Rename | `_platform.replace_file` |
| 6 Overlay | `adapters/pymrm/reactor-overlay.json`, in the package data and `SHIPPED_DATA`; it is the default of `build` and `verify` |
| 7 Variables, identity | X07B-7 built all of section 4's two paragraphs (`child_process.windows_variables`, `launcher.scrubbed_environment`, `_platform.cpu_features`, macOS included); nothing was missing. The refusal stays |

**Where the environment's Python is started:** the child, handshake and evaluation (`launcher.child_command`, `-B` since X07B-7); `env._python_version`, `env._freeze` (both in `build` and in `verify`) and `pip install`, all three through
`env._run_python`. Not among them: `python -m venv` is the caller's interpreter, and its `ensurepip` runs inside the new venv before anything is hashed or read-only. `pip install` under `-B` still compiles what it installs (attrs: 19 `.pyc`, run on
Linux), so the children do not compile the libraries at each start.

**DECISION X07B-8-1: the caller's `PYTHON*` variables stay out of `env build` and `env verify`** (commit 1c6f1a6a8, alone in it). FINDING: with a wheel's directory on `PYTHONPATH`, the first build listed `openflowsheet` among the environment's packages, and
`verify` from another caller then failed (`packages`). pip takes a distribution on that path for an installed one, so a pin of the same version there could also be skipped by the install (inferred, not run). Older than this order, on every platform. The command lines do not
change; the children were never affected (`-I`). Alternative: `-I`, which changes the command lines on Linux. Reversible by: reverting the commit.

**DECISION X07B-8-2: `environments/layout.py` is not edited.** The reactor passes its own name, and every name but `nlp` gets `venv`'s layout. Its docstring still says "`venv`'s for `lca`"; X07B-4 owns that package at the moment.

**MEASURED X07B-8-3: the 85 pins against the lock's hashes and PyPI (2026-12-26).** Each pin has a wheel whose hash is in the lock, for CPython 3.13 on Linux x86-64, Windows x86-64, macOS arm64 (judged for macOS 14) and Linux aarch64 (manylinux up to 2.39).
None missing, none yanked. Metadata only: no wheel was installed for another platform.

**FINDING X07B-8-4: on Windows the lock lacks two declared requirements,** `tzdata` (pandas) and `colorama` (ipython, pytest, sphinx); on macOS `appnope` (ipykernel). `--no-deps` installs without them and does not complain. Run on Linux with these three blocked and no
time-zone files: pandas 3.0.6, numba, pymrm, `reactor` and the five `reactor.paper` modules the child uses import; `colorama` is asked for and its absence tolerated; ipython, pytest, sphinx and ipykernel are not loaded. So the imports are not expected to stop X07B-9
on these; `vcomp140.dll` stays open.

**MEASURED X07B-8-5: acceptance, Linux x86-64, 2026-12-26.**

| Check | Result |
| --- | --- |
| fresh build from an unpacked wheel, outside a checkout, without `--overlay`, cloned from the public repository | exit 0, 29 s with pip's cache |
| the four hashes of section 2 | equal: `c51b4734`, `74cb058c`, `795d48d7`, `032a050c` |
| `env verify` before and after the runs | exit 0, exit 0 |
| `pytest -m pymrm tests/test_m02_pymrm_env.py` in that environment | 1 passed, 1 skipped. The skip is the bitwise nominal point: the record's platform string is not this host's; it is skipped in the user's environment too |
| the skipped comparison made by a script, v3, in the new environment | the five flows and T_out equal the record bitwise |
| before (094a6263e) and after, in the user's environment: command, variables in their order, fingerprint of v4's handshake | the two dumps are the same bytes; fingerprint `00c7ca35...` |
| the new environment's fingerprint against the user's | equal but for `env_allowlist` (`NUMBA_CACHE_DIR` holds the external root) |
| `child.py`, `child_cont.py`, `reactor-env.lock`, variants, stored results | no diff |
| the surface suites (`test_t07_*`, `test_t08_w2_*`, `test_m07a_surface_chain`, `test_m07a_harvest`), the touched tests and the suites that name a changed file, at 1c6f1a6a8 | 93 files, 3908 passed, 30 skipped, none failed; `test_m03_nlp_greybox.py` has only deselected `nlp` tests |
| `test_m02_*`, `test_x07*` (with `test_x07a_platform.py`), the wheel, `test_f1_*` and ledger tests, at 4655b8b56 | 48 files, 1270 passed; one failure, `test_wo_ledger.py::test_live_ledger_passes`: merges of other branches without a row in this branch's older ledger |
| `corpus_identity.py --check` | PASS, M1 to M9 |
| ruff; mypy for linux, win32 and darwin | clean; 585 files, no issue each |
| `codehealth diff --base 094a6263e` | PASS, debt 7.10 -> 6.90, 0 failure(s) |

The tests of `tests/test_x07b_reactor_env.py` run on every CI leg. One builds a small environment with real git under `autocrlf=true`, a real venv, the read-only bits and the rename, with only pip's commands replaced; the export test has its control
(without the option LF becomes CRLF), and so has the bytecode test (without `-B` the tree hash moves).

**Not known after this order: whether it builds on Windows.** X07B-9's first dispatch must print: the exit code and the whole error of `env build`; the four hashes; the longest path under the stage; `env verify` before and after the handshakes, with its
differences; the handshake's status, its message and the child's stderr (a missing module or DLL shows there); the fingerprints of two handshakes; the time of the build and of each handshake.
