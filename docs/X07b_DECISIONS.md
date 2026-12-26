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

## X07B-3b: `scripts/environment_inventory.py`

**DECISION X07B-3b-1: the record holds facts, and the rules read only the record.** `judged` gives each loaded library its licence class and the list of failures from the record's own rows. So the refusals are tested on given data in the
default suite, and `--check --recorded <platform>` judges a committed record again without the environment, with its packages and lock hashes compared with the packaged locks. That is its row in
`generator_checks.yaml`; the full `--check` runs in `m03_nlp_check.sh`. X07B-4 adds a row per platform.

**DECISION X07B-3b-2: the accepted licences are closed lists of declared terms.** Conda packages: N1's terms (R-450). Libraries in wheels: the terms the Linux wheels declare, by distribution. Every other term on a loaded library is
`unresolved` and fails, also when a notice was read. Ipopt's stale `EPL-1.0` passes only with a notice that reads as EPL-2.0 (audit 6.4). Alternative: the old audit's rule, which passes any identified licence.

**DECISION X07B-3b-3: Microsoft's runtime, on Windows only (R-1343).** `ucrt`, `vc14_runtime` and `vcomp14` by package and declared term, and `numpy.libs/msvcp140-<hash>.dll`, which numpy's Windows wheel ships and declares nothing
for, by file name. The second is my reading of "Microsoft's C++ runtime" in R-1343. Reversible by: removing `MICROSOFT_RUNTIME`; numpy's copy is then unresolved.

**DECISION X07B-3b-4: METIS, MKL and HSL are known by file and package names, not by symbols.** `nm` is not on every platform. Any loaded file with `metis` in its name must be conda-forge `metis` 5.1.0's. A METIS linked into another library is not seen;
on Linux x86-64 the old audit reads the symbols. HSL names are looked for in loaded files and package names, not in files that nothing loads.

**DECISION X07B-3b-5: libraries of the operating system.** `/lib*`, `/usr/lib*`; `/usr/lib`, `/System`; `<drive>:\Windows`. Not `/usr/local`, Homebrew or `Program Files`. They need no owner and no licence, but the names above fail there too. On Linux they are
compared (7, the C library's); on Windows and macOS they change with the system's updates, so a difference is printed only. A library outside both places is recorded by file name; its folder is printed.

**DECISION X07B-3b-6: helpers.** The NLP-1 workload and the substituted notices of `m03_ipopt_inventory.py`, the licence of one object in `p03_binary_inventory.py` and the fields of one distribution in `t07_licence_inventory.py` are functions now, used by both sides. `wheels` in a pip row holds
the hashes the packaged lock allows. T07's verdict is left out: its list is the `server` extra's. A wheel's `Files:` line is also read with `\`, with two patterns in one line, and with `.so` for a `.dylib`: so numpy and scipy write it for Windows and macOS. `benchmarks/m03/notices/**` is checked out with LF.

**FINDING X07B-3b-7: CasADi's wheel will fail on Windows and macOS.** Read from the locked wheels, not run. `_casadi.pyd` and `libcasadi.dll` import `libstdc++-6.dll`, `libgcc_s_seh-1.dll` and `libwinpthread-1.dll`; on macOS both libraries need `libc++.1.0.dylib`. All
four are in the wheel, and none of its notice files (81 on Windows, 143 on macOS) holds the GCC exception, the LLVM exception or winpthread's terms, so they are `unresolved`. On Linux x86-64 `libcasadi` takes the environment's `libstdc++`.
My proposal: R-450 accepts the classes of the GCC runtime and of `libc++`, but the text must come from outside the wheel, and winpthread is new. The brief allows the three substitutions of section 6.5 and no others, so none is added. It needs a ruling before X07B-4 can commit these two records.

**FINDING X07B-3b-8: the substituted SQLite notice is 3.53.4's; the three other locks have `libsqlite` 3.55.0,** which ships no notice either. The inventory substitutes it whatever the version, and the record names the source. X07B-4 should read the header of 3.55.0 and say that it is the same dedication.

**MEASURED X07B-3b-9 (the three other platforms' packages, downloaded by their locks' hashes and read, not installed).** With the rules above every conda package that has a library passes, except `tk` (Windows, macOS, aarch64), `ncurses` and `readline` (macOS, aarch64),
which NLP-1 does not load on Linux x86-64. Wheels: numpy, scipy, PyYAML and rpds-py pass on all three; CasADi as in X07B-3b-7.

**MEASURED X07B-3b-10 (Linux x86-64, 2026-12-26; X07B-3a's environment, `verify` 0 before and after).**

| Check | Result |
| --- | --- |
| the inventory | exit 0; 41 conda packages, 12 pip distributions, 179 loaded libraries, no failure; two runs byte-equal; no path, time or user name of the machine |
| against `benchmarks/m03/ipopt-inventory-x86_64.json` | the same 179 libraries; the same owner for 171 of the 172 outside the system, the other being `pyyaml`, which the old audit spells `PyYAML` (names are normalized here) |
| other differences | the 7 libraries of the C library are "operating system" here and `libc6` there (dpkg is not on every platform); numpy's and scipy's `libgfortran` are `gpl-with-gcc-runtime-exception` here, `gpl-family` with ADR 0006 Amendment 1's disposition there |
| helpers, before and after | 60 distributions, 973 objects, and both G19 closures (29 and 1 distributions) equal as JSON; both old inventories reproduced |
| `m03_nlp_check.sh` on the `mark.nlp` modules | 217 passed, 225 deselected; three inventories reproduced; exit 0 |
| `tests/test_x07b_inventory.py`; with the files touched | 103 passed; 394 passed |
| F0; mypy; ruff | PASS; 583 files, and the two new files on `linux`, `win32` and `darwin`, no issue; clean |
| code health (`scripts` and `tests` are outside the configured scope; scanned with a trial configuration) | the script 10.0, its tests 9.2; `p03` 5.2 and `m03` 5.7 as before, `t07` 9.0 to 9.5 |

Not run: Windows, macOS and aarch64. The child's PATH on Windows is tested as text only.

## X07B-11: a worker on Windows ends when its server dies

**DECISION X07B-11-1: on Windows the worker asks `multiprocessing.parent_process()`; POSIX keeps `os.getppid()`** (`jobs/worker.py`, `_owner_watch`). Read in CPython 3.13.5's source: on Windows `spawn_main` opens a handle on the parent
(`OpenProcess(SYNCHRONIZE | PROCESS_DUP_HANDLE)`, by its number), copies the worker's pipe out of that same handle, and keeps it as the parent's sentinel; `is_alive()` waits on it with timeout 0. If the server dies before the open, there is
no such process, or another one with its number that does not hold the pipe: the worker then fails before `main` and touches no job. If it dies after the open, the handle still names it, so the first check sees the death, however late.
A later reuse of the number changes nothing. No Windows call of our own. Alternative: `OpenProcess` in `_platform`, which has the same race without the pipe as its proof. Reversible by: the code commit.

**DECISION X07B-11-2: no watching thread; the check stays where the worker asks for a cancel.** These points are the same on every platform: each trace record, each stage boundary, each Ipopt iteration, and every 0.2 s while an external child
runs. An orphan can write nothing into the store after recovery (§9.3's fence), so what a late check costs is processor time. There is no fixed bound: one linear solve or one stage without a trace record runs through, on POSIX as well.

**MEASURED X07B-11-3 (Linux x86-64, one thread, inline, 47 corpus solves; the job body only, without a worker's start).** Longest time between two checks: 0.30 s (`SYN-001-T06-NET03`, between two stage boundaries), median over the jobs 0.12 s.
Not measured: large flowsheets, studies, optimisation, and any of it on Windows.

**DECISION X07B-11-4: `gone` calls `m02_child_support.ended`; that file is wp/X07b-WIN's, byte for byte** (at 094a6263e), so the two additions merge without a conflict. One conflict is left for that merge, in `t07_process_support.gone`: that
branch notes in the docstring that `gone` judges on Linux only, which is no longer so. Resolution: this branch's text. Alternative: a second copy of the method in `t07_process_support`.

**DECISION X07B-11-5: the killed-server test first sees its worker alive.** With a `gone` that is always true the old test passed. Now that fails at the first assertion, and a test shows it. No step needs a signal that Windows lacks:
`Process.kill()` is `TerminateProcess` there. Nothing is skipped. The test ends a leftover worker on every path; before that, a worker that never exits kept pytest itself from ending (seen in the "no exit" row below).

**FINDING X07B-11-6 (POSIX, not changed: the order keeps its behaviour).** The worker reads `os.getppid()` in `main`, after its imports. A server that dies between the worker's start and that line is not noticed: the number is the new
parent's from the first read. `multiprocessing.parent_process()` would close it there too. From reading, not reproduced.

**MEASURED X07B-11-7 (Linux).**

| Check | Result |
| --- | --- |
| the seven files that import `t07_process_support`, with `test_x07a_platform.py` and the new `test_x07b_orphaned_worker.py` | 143 passed in 197.05 s |
| old check in place of the Windows one | `test_the_windows_watch_follows_the_parents_sentinel` fails |
| Windows watch in the real worker, on Linux (its sentinel is there a pipe) | the killed-server test passes; only the POSIX unit test fails, as it must |
| no exit at all | the killed-server test and both watch tests fail |
| mypy | 583 files, no issue; `--platform win32` and `darwin` on `worker.py` and `m02_child_support.py`: no issue. mypy's configured files exclude the tests: the touched older test files have errors of their own, none on a changed line; the new test file has none |
| `corpus_identity.py --check` | PASS, M1 to M9 |
| `codehealth diff` against 448e7a326 | PASS, debt 3.00 to 3.00 |
| surface suites | 66 files, 2536 passed, 28 skipped, none failed |

**What CI judges.** On the Windows leg of `check`: `test_t07_w4c_process_executor.py::test_a_killed_server_leaves_owner_lost_and_its_worker_exits` (a real server, a real worker, the real handle), and
`test_x07b_orphaned_worker.py::test_gone_for_a_live_an_unreaped_and_a_reaped_process` for its judge. On the macOS leg the same two. Not run on either here.

## X07B-4a: the CI job `environments`

**DECISION X07B-4a-1: how Ipopt runs on a platform that is not admitted.** Looked for first: the audit of Linux x86-64 was done before the platform check existed (`dbed6c58d` added it with that platform in it), wp/X07a ran no solve
elsewhere, and the tests patch the constant in their own process (`test_x07b_availability.py`). So nothing existed that reaches a job's worker process or the inventory's `-I` interpreters. Now `scripts/unadmitted/sitecustomize.py`
adds the running platform to `closure.AUDITED_PLATFORMS` once that module is executed. Python imports a module of this name in each interpreter that has its folder on `PYTHONPATH`; only `scripts/environments_leg.py` puts it there, and for
the inventory its text goes before the solve. There is no variable, option or setting; the wheel does not hold the folder; a test holds that `src/` and the other workflows do not name it. The extra, the licences and the environment
record are still asked for. The trace: each report's `solver.detail` reads `audited by docs/m03-ipopt-audit.md (G-A10; NOT ADMITTED: <platform>, solved by the CI job ... for its audit)`. On an admitted platform it changes nothing.
Alternative: an environment variable read in `src/`, which a user can set. Reversible by: deleting the folder.

**DECISION X07B-4a-2: one script, `scripts/environments_leg.py`, one call per step** (`build`, `verify`, `probe`, `tests`, `runs`, `inventory`; `all` on any machine). Each step of the workflow has `!cancelled()` and a time limit, and
the script's own limits are shorter, so one hang costs one step and its log is kept. `tests` gives each module a process and a JUnit file: a crash costs one module. `probe` is added to the order's list: which modules import, with
the traceback, `loaded_libraries()`, the OpenMP runtimes and `audited_solver()`; on Windows also without conda's folders on PATH, which is how a user who does not activate the environment runs it (recorded, not judged), and
an import that fails is tried again with `Library\bin` added. Alternative: the steps as shell in the workflow, which cannot be run here.

**DECISION X07B-4a-3: what is compared on another platform** (`of_this_platform` in `tests/m03_fixture_compare.py`; design section 5). Left out: `iterations` and `evaluations` of a start that is unverified in both documents.
Not in section 5's table, and needed because the solver block names the machine's environment: the record is expected to be that of the platform's own locks, `pyomo` null (its lock is Linux x86-64's only), `detail` with the gate as
`closure` has it, and of the OpenMP runtimes the thread counts, not the names. The final decisions, measures and checks of the unverified starts of NLP-INF are still compared at the same bands. I expect them to
differ: that is a ruling for the run's numbers, not a band to widen now. On Linux x86-64 both documents go through untouched. Alternative: leave the solver block, and both tests can only fail.

**DECISION X07B-4a-4: three tests asked for Linux x86-64 without need.** A39 read `/proc/self/maps` and wanted the CasADi closure's size of the x86-64 wheel: it now reads `loaded_paths()`, keeps the size for x86-64 (55; the aarch64
wheel gives 19) and off Linux, where the wheel has no ELF, takes the files named after Ipopt, MUMPS and METIS. E-X06-13 skipped without Pyomo, which the adapter no longer needs. On Linux x86-64 all compare what they compared.

**DECISION X07B-4a-5: the job installs `requirements.lock` too,** for the hand models of `test_opt_cost_lca_nlp` (mpmath and the project, `OPENFLOWSHEET_HAND_PYTHON`), so on Windows `requirements-windows.lock` goes first (R-1063). The Python is `3.13`, the
envelope's series, so T08.A20 is not touched.

**For the merge with wp/X07b-WIN** (`git merge-tree`). The input and the job stand away from that branch's. In the workflow the three conditions conflict and become
`(inputs.release_rc || inputs.environments || inputs.reactor != 'none')`; in the tests `CHECK_IF`, the same, and in `test_t07_server_extra.py` the docstring and the list of jobs, which becomes `["check", "environments", "reactor"]`.
Without a conflict but red until edited: `OTHER_INPUTS` in `test_rel_ci_release_rc.py` has no `reactor`, whose dispatch runs its job alone.

**Windows: what differs, and how each is handled.**

| What | How |
| --- | --- |
| shell | every step is Git Bash (`shell: bash`), one Python call without a pipe |
| the environment's interpreter | `layout.interpreter`: `python.exe` in the prefix, `bin/python` elsewhere |
| the packages' DLLs | conda's activation folders on PATH, one function for the leg and the inventory (`activated_path`) |
| path length | the work folder is `$RUNNER_TEMP/e`, a module's test folder `t/<n>` in it |
| text | `PYTHONUTF8=1` for every interpreter that reads variables; the inventory's `-I` solves do not, and read and write ASCII or name UTF-8; written files name `utf-8` and LF |
| line ends | `core.autocrlf false` before the checkout |
| process list, `/proc` | `_platform.loaded_libraries()`; no `/proc` read is left in the nine modules |
| a job's worker | `spawn` starts a new interpreter; it gets `PYTHONPATH`, so the admission reaches it |

**FINDING X07B-4a-6: until the records are committed, a `release_rc` dispatch is red.** Section 7 adds this job to `release_rc`, and its inventory step fails where no record is committed. A platform that is withdrawn has to leave the matrix.

**FINDING X07B-4a-7: what I expect to fail first (from reading; nothing was run on the three platforms).** All: `inventory`, no committed record; `test_the_nlp_fixtures_are_what_the_adapter_emits_today`, on the last iterates of NLP-INF's
unverified starts or a count of a verified one. Windows and macOS: `inventory` also on CasADi's runtime (X07B-3b-7). Windows: the import of cyipopt, if conda's Python does not look in `Library\bin`; and
`test_the_report_records_the_thread_configuration_...`, which wants an OpenMP runtime loaded, if that MUMPS and OpenBLAS have none. macOS: two OpenMP or two OpenBLAS copies in one process.

**MEASURED X07B-4a-8 (Linux x86-64, 2026-12-26; an environment built for this order by the leg's own `build`).**

| Check | Result |
| --- | --- |
| `environments_leg.py all` | exit 0, about 135 s with a warm package cache; report 0.7 MB. `build` 109 s with an empty one |
| `verify`; `probe` | 0; 5 of 5 modules import, one OpenMP runtime on one thread |
| `tests` | nine modules, 48 tests, 0 failed, 0 skipped; 81 s by two processes |
| `runs` | four runs of NLP-1 bitwise equal but for wall times; each 21, 16, 17 iterations, all `KKT_POINT_VERIFIED`; NLP-INF 181, 239, 104, all `INFEASIBLE_REPORTED` |
| `inventory` | exit 0, 179 loaded libraries, the committed record reproduced |
| injected: prefix exists, a changed lock hash in the record, cyipopt moved away | the six steps all ran and all failed; exit 1. Undone, `verify` is 0 |
| injected in each step alone, as a problem and as an exception | exit 1, the later steps ran (`tests/test_x07b_environments_leg.py`) |
| a copy of the tree with `AUDITED_PLATFORMS = ("none",)` | `runs` and `inventory` 0, `test_opt_job_nlp` passes with its worker process; the reports carry the trace; the one failure is the fixture test, on that trace, as it must be on x86-64 |
| job sets of every event and input, against f2b042ec1's workflow | equal, but `release_rc` gains `environments` |
| touched and consuming default tests | 565 passed |
| F0; mypy; ruff | PASS, M1 to M9; 583 files, and the new files on `linux`, `win32` and `darwin`, no issue; clean |
| code health (trial configuration, as X07B-3b) | the leg 9.6; the child, the admission and the tests 10.0; `m03_fixture_compare.py` 2.8 as before (debt 182 to 183) |

Not run: `actionlint` (not on this machine); Windows, macOS and aarch64; `m03_nlp_check.sh` as a whole (M05's modules are not touched).

**RULED X07B-4a-3 (the orchestrator, 2026-12-26): accepted.** The environment block says which environment made a document, so on another platform it is compared with what that platform's locks must give. No value, status, classification or band is touched. X07B-4a-1, -2, -4 and -5 are accepted too.
