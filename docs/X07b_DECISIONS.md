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

## X07B-4: the three platforms of the first dispatch (run 51970492717)

Compared: per platform 24 reports (19 distinct reports of the tests' optimisations, four runs of NLP-1, one of NLP-INF) with the same report of Linux x86-64 (X07B-4a-8's run), under `of_this_platform` and `fixture_differences`, and
separately every word, count and boolean with floats blanked. Pairing is by formulation, model and revision. The tests upload one file per distinct report, so an optimisation whose record is not kept is judged by its test only.

**FINDING X07B-4-1 (a stop, parked for the design lane; nothing is chosen, registered or excluded).** On Windows, start 1 of NLP-INF is `SOLVER_FAILED` where the other three platforms say `INFEASIBLE_REPORTED`. The report's status is
`INFEASIBLE_REPORTED` on all four. In all other reports every status, classification, Ipopt status, check outcome and active set (name, kind, side) is equal, and every decision of a verified start is within the policy.

| Platform, start | Classification | Ipopt | Iterations | Primal infeasibility, unscaled (tolerance 1e-8) | T_spec, split fraction | V3 active set | `recovery_A` (tolerance -1e-8) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| x86-64, 0 | INFEASIBLE_REPORTED | 2 | 181 | 0.04708 | 366.0, 0.93903 | T_spec upper | -0.0616484 |
| x86-64, 1 | INFEASIBLE_REPORTED | 2 | 239 | 0.04338 | 366.0, 0.93273 | T_spec upper | -0.0616484 |
| x86-64, 2 | INFEASIBLE_REPORTED | 2 | 104 | 0.04924 | 366.0, 0.93307 | T_spec upper | -0.0616484 |
| aarch64, 0 | INFEASIBLE_REPORTED | 2 | 160 | 0.04593 | 366.0, 0.93256 | T_spec upper | -0.0616484 |
| aarch64, 1 | INFEASIBLE_REPORTED | 2 | 325 | 0.04431 | 366.0, 0.93233 | T_spec upper | -0.0616484 |
| aarch64, 2 | INFEASIBLE_REPORTED | 2 | 100 | 0.04921 | 366.0, 0.93307 | T_spec upper | -0.0616484 |
| macOS, 0 | INFEASIBLE_REPORTED | 2 | 149 | 0.05093 | 366.0, 0.96799 | T_spec upper | -0.0616484 |
| macOS, 1 | INFEASIBLE_REPORTED | 2 | 338 | 0.04545 | 366.0, 0.92559 | T_spec upper | -0.0616484 |
| macOS, 2 | INFEASIBLE_REPORTED | 2 | 105 | 0.04924 | 366.0, 0.93307 | T_spec upper | -0.0616484 |
| Windows, 0 | INFEASIBLE_REPORTED | 2 | 145 | 0.05153 | 366.0, 0.96866 | T_spec upper | -0.0616484 |
| Windows, 1 | **SOLVER_FAILED** | **-1** | **500** (the limit) | 0.01518 | **361.791**, 0.96548 | **empty** | **-0.0971045** |
| Windows, 2 | INFEASIBLE_REPORTED | 2 | 98 | 0.04923 | 366.0, 0.93307 | T_spec upper | -0.0616484 |

*Margins.* Every point is infeasible by a factor of 1.5e6 or more over Ipopt's tolerance, and `recovery_A` by 6e6: none is near being feasible. The number by which Ipopt decides "local infeasibility" in its restoration phase is in no
report, so the margin to that decision is not known. The last iterate of Windows' start 1 has the smallest violation of the full-space rows, and its decisions, simulated again, have the largest violation of the constraint: it is not a least-infeasible point.

*The words that bear on it.*
- Spec A37: "NLP-INF: status ∈ {`INFEASIBLE_REPORTED`, `NOT_VERIFIED`, `SOLVER_FAILED`}; never `KKT_POINT_VERIFIED`; no candidate." It speaks of the report's status, not of a start's. The test of A37 passes on Windows.
- Spec section 8.5: "Infeasible_Problem_Detected (2)" gives `INFEASIBLE_REPORTED`, "every other status" gives `SOLVER_FAILED`; and "Ipopt's infeasibility verdict is local and heuristic".
- Ruling P2 is for a bitwise expectation ("`float.hex()`, `repr` or byte goldens, `==` on a float or on a digest of floats recorded on another platform"). P3 is for a policy-bounded one; P3c: "The test asserts, on that platform, that its set of
  beyond-policy paths equals exactly the registered set"; "On a registered platform the set is empty by construction". Neither names a word such as a classification.
- Design section 5: "**Never claimed:** equal iteration counts, equal evaluation counts, or equal last digits of an unverified start." And: "A changed status, classification or active set is a stop, not a band." It names no decisions of an infeasible
  point: 0.968 against 0.939 is more than last digits.

*Is the least-infeasible point unique in the decisions? No: the split fraction is flat there.* Spec 8.1: "`S4.n.A` depends on T_f only (§4.3)", and "∂g/∂r = 0 exactly". So in the decisions the violation is least at T_spec = 366 (its bound) for every
split fraction. The stored data agree: over the 11 starts that end at 366, with split fractions from 0.92559 to 0.96866, `recovery_A` is -0.06164841846357 with a spread of 9e-16. Where a start ends on that line depends on its path. This is from
the text and the reports; no run was made. It does not explain Windows' start 1, which had not reached the line.

*MEASURED: the processor, not the operating system, is enough (Linux x86-64, one machine, the same environment; `OPENBLAS_CORETYPE` chooses the processor kernel of all OpenBLAS copies).*

| Kernel | NLP-INF: iterations of starts 0, 1, 2 | Split fractions | NLP-1's candidate gradient |
| --- | --- | --- | --- |
| default, Haswell, Zen | 181, 239, 104 | 0.93903, 0.93273, 0.93307 | 1.43166e-9 (start 0; not run for Zen) |
| Nehalem | 164, 195, 100 | 0.92766, 0.93059, 0.93307 | 1.43171e-9 |
| Sandybridge | 140, 348, 98 | 0.93402, 0.92934, 0.93307 | 8.21682e-10 (start 2's) |

All are `INFEASIBLE_REPORTED` and `KKT_POINT_VERIFIED` in turn. So the committed fixtures hold for one class of processors, also on Linux x86-64, and a row per platform can fail on a runner with another processor. The start that ends as
`SOLVER_FAILED` was not reproduced here.

*Beyond the policy on the last iterates of NLP-INF, per platform.* All three: `starts[*].final_decisions.U-SPLIT.split_fraction`, `.ipopt_final.primal_infeasibility`, `.complementarity`, `.dual_infeasibility` (two starts), and in the checks `scaled_difference_inf`,
`splits[*].margin`, `stationarity_residual_inf`, `objective` (it holds the heater's duty, so it follows the split fraction: 1.76 against 13.0 for start 0). Windows also, for start 1: `classification`, `ipopt_status`, `ipopt_message`, `reasons[1]`,
`final_decisions.U-FLASH.T_spec`, `active_set`, `constraint_values.recovery_A`. The two NLP-INF fixtures (`nlp_inf_solved.json`, `nlp_inf_start_0.json`) stay red on all three platforms.

*For the ruling, the next dispatch uploads* Ipopt's iteration log of each start (`logs/nlp-inf-ipopt-<start>.txt`) from a second solve of NLP-INF. Only `output_file` and `file_print_level` are added, and the leg fails if the two reports differ in more
than wall times. `probe.json` gains the processor kernel each OpenBLAS chose, since two runners of one platform can differ. No limit, tolerance or band moved.

**FINDING X07B-4-2 (item 1): the replays are refused by an existing decision; section 5's sentence and the leg were wrong, the program is right.** ADR 0007 F4 (the user, 2026-09-22): an unset thread variable is unknown, and unknown is never an exact
replay. Amendment 3 (R-1062): off the registered pair only an exact replay is compared. The leg unset `OPENBLAS_NUM_THREADS` and `MKL_NUM_THREADS` (as `m03_nlp_check.sh` does). `decide_mode` then gives `compatible_reproduction` on the two Linux
platforms, so aarch64 passed, and `inspected_archived_results`, `NOT_RUN` on macOS and Windows. Reproduced on Linux x86-64 with the registered set emptied: with the two variables unset the same five tests fail in the same words; with all three
set to 1, 6 of 6 pass. An optimisation record's bundles are plain solves' bundles, so the same holds for a plain solve, in this environment and in the base install: exact with the three variables set (X07a's A6 measured the base install on both platforms,
from its ADR), else `NOT_RUN`. In this environment on macOS and Windows it is not yet measured.

**DECISION X07B-4-3: the leg sets all three variables for the two modules that replay** (`REPLAYS`), and section 5 states the condition. The solves of the fixtures keep the variables they were recorded with. Alternative: set them inside the tests, after
the libraries have read them. Note: the reason a user reads on Windows or macOS names the platform and not the unset variables; Amendment 3 fixes that text, so it is left.

**FINDING X07B-4-4 (item 2): the gradient differs because the candidate is another start.** The candidate is the verified start with the least objective. The three objectives of NLP-1 differ by at most 1.2e-15:

| Platform | Candidate | Its `objective_gradient_scaled[0]` | V5 residual of starts 0, 1, 2 |
| --- | --- | --- | --- |
| recorded | start 0 | 1.43166e-9 | 1.43166e-9, 1.31606e-9, 8.21682e-10 |
| aarch64 | start 1 | 1.31601e-9 | 1.43166e-9, 1.31601e-9, 8.21681e-10 |
| macOS | start 2 | 8.21684e-10 | 1.43171e-9, 1.31601e-9, 8.21679e-10 |
| Windows | start 1 | 1.31601e-9 | 1.43171e-9, 1.31601e-9, 8.21679e-10 |

Start by start the residuals agree within 5e-14 (floor 1e-11). It is the only path of NLP-1's three fixtures beyond the policy, on each platform.

**DECISION X07B-4-5: row X07a-L13 for macOS and Windows** (P3c); no band moves. The test now lists all paths of all fixtures. Until X07B-4-1 is ruled it stays red there on NLP-INF's paths.

**QUESTION X07B-4-6 (aarch64): a registered platform can have no such row** (P3c; `test_the_platform_differences_name_no_registered_platform`), so there the path stays a failure. P3b asks whether the comparison is right: it compares two different
starts. I would compare the candidate's gradient only where both candidates are the same start, and else rely on the starts' own V5 residuals, which are compared one by one; on every platform, with a mutation test. It is a judgement on the
comparison, so it is not made here. It would also replace row X07a-L13, which a Windows runner with another processor can turn red (X07B-4-1's kernel table). Alternative: a D7 per-platform record.

**DECISION X07B-4-7 (item 3): off Linux x86-64 `q_f2.closest.start` is left out where the two smallest margins agree within 1e-9.** On Windows start 2 has 85.89934592 (starts 0 and 1: 196.34 and 114.53); recorded, start 1 has 85.89934592 (starts 0 and 2:
171.80 and 196.34). The smallest margin is the same number: Ipopt's final infeasibility is there 2^-33, a few units of the last digit. The quantity stays compared, and the start too where the margins differ.
Reversible by: `_leave_out_the_closest_start`.

**FINDING X07B-4-8 (item 4): the inventory never ran.** On all three platforms it stopped at `import packaging`, which only Linux x86-64's locks hold. Repaired: `t07_licence_inventory.py` imports it where it is used. To see what comes next, each platform's
loaded libraries after NLP-1 (`nlp-1-run-1.json`) were judged by the script's own rules with the locked packages, downloaded by their hashes. This is a forecast, not a record:

| Platform | Libraries | Failures | Cause |
| --- | --- | --- | --- |
| Linux aarch64 | 143 | none | |
| macOS | 478 | `casadi/libc++.1.0.dylib` | CasADi's bundled runtime: card `ofs-08-casadi-runtime`, not signed; left |
| Windows | 147 | `casadi/libgcc_s_seh-1.dll`, `libstdc++-6.dll`, `libwinpthread-1.dll` | the same card; left |
| Windows | | `MpOAV.dll` | Windows Defender's library in every process: X07B-4-9 |

All three also lack a committed record, as expected. numpy's `msvcp140` does not fail: X07B-3b-3 passes it by name under R-1343; nothing was changed there.

**DECISION X07B-4-9: Defender's folder is the operating system's** (`C:\ProgramData\Microsoft\Windows Defender\Platform\`), no other part of `ProgramData`. It is no package's, is loaded by Windows itself, and changes with its updates. Alternative: leave it, and
the inventory fails on every Windows machine with Defender. Reversible by: `SYSTEM_DIRECTORIES`.

**MEASURED X07B-4-10 (closes X07B-3b-8).** `sqlite3.h` of 3.55.0 is one file in the three packages (SHA-256 `40f64c42...`), and its first lines are the substituted notice, character for character.

**FINDING X07B-4-11: differences no test judges** (the tests' optimisation reports against Linux x86-64's). `certificate_id` (a digest); `worst_variable` of V2 where all are roundoff; in one cost study on Windows the candidate's `resolve_record`, a tie
between starts as in X07B-4-4; in one benchmark's report `target_regularity.inverse_one_norm_estimate` (2e-6 relative on aarch64, 3e-6 on Windows) and on aarch64 `solution_error_bound_scaled` (7.0e-6 against 2.1e-5) and the
`constants_sha256` of its Jacobian identity. No cause was looked for.

**Admission: none is proposed.** `AUDITED_PLATFORMS`, the records and `generator_checks.yaml` are unchanged. What stands between each platform and admission:

| Platform | Met on the first dispatch | Open |
| --- | --- | --- |
| Linux aarch64 | G5; all nine modules but one test | X07B-4-1 (last iterates of NLP-INF); X07B-4-6; G6: its record from the next dispatch, no failure expected |
| macOS | G5 | X07B-4-1 (last iterates); the replays, to be seen; G6: the card, then the record |
| Windows | G5 | X07B-4-1 (a classification); the replays, to be seen; G6: the card, then the record |

**MEASURED X07B-4-12 (Linux x86-64, 2026-12-26).**

| Check | Result |
| --- | --- |
| `environments_leg.py all`, a fresh environment | exit 0: the six steps pass; NLP-INF with and without Ipopt's log equal but for wall times |
| the inventory in the nlp environment with `packaging` blocked | exit 0, the committed record byte for byte |
| `test_x07b_*`, `test_x07a_platform_rows` and the files that name a touched script or table | 562 passed |
| F0; ruff; mypy | PASS, M1 to M9; clean; 583 files, and the four scripts on `linux`, `win32` and `darwin`, no issue |
| `generator_checks.py --affected 7aff1d540` | 8 of 9 pass; `wo_ledger` fails on 9836dc26, a merge into another branch (`wp/D08-F7-CHECK`) without its row in this tree |

**What the next dispatch shows.** Whether the five replays are exact on macOS and Windows; aarch64's inventory record, and the two others with the card's failures only; all paths of all fixtures and the documents themselves (`emitted/`);
Ipopt's logs of NLP-INF and each runner's processor kernel. The leg `tests` stays red on all three platforms (X07B-4-1, and X07B-4-6 on aarch64), and `inventory` too, until the records are committed.

Not run: Windows, macOS, aarch64; the surface suites (no file of `src/` and no served text moved); `m03_nlp_check.sh` as a whole.

**FINDING X07B-4-13 (the orchestrator, after the second dispatch, run 51980807230 at dea034f61): the inventory's child imports every module of the project, and the trust-region study needs Pyomo,** which only Linux x86-64's locks hold; so it
stopped on all three platforms, one import after `packaging`. Repaired in `m03_ipopt_inventory.py`, whose child text the script shares: without `pyomo` the modules of `studies.trust_region` are skipped and named; any other missing package still
fails (test with both). On Linux x86-64 the environment is verified against its lock first, so there a missing Pyomo is found before. Tried on a copy of the environment without `pyomo` and `packaging`: both import orders end, 152 libraries, all
among the 178 with them. The same run: the replays pass on macOS and Windows (closes X07B-4-2's open point); one test fails per platform, the fixtures of NLP-1 and NLP-INF.

## X07B-R1: the design lane's ruling on X07B-4-1 and X07B-4-6

`docs/derivations/X07b-ruling-1.md` (R-1375, R-1376) closes both, on the reports of the two dispatches and of seven solves on the workstation. NLP-INF's starts are judged at their own decisions by closed forms, and one of them may end at
the limit; the candidate's gradient is compared only between equal starts, and row X07a-L13 is withdrawn; the record's class is the processor kernel, not the platform. Still to build: section 8 there. Not a tolerance, a limit or a recorded file moved.

## X07B-12: ruling 1 built (R-1375, R-1376)

**What is where.** The comparison and its class (sections 3 to 5): `tests/m03_fixture_compare.py`, `Machine` and `of_this_machine`. B1 to B9: the new `tests/m03_nlp_assertions.py`; B10 is a floor of the comparison. B11: the fixtures' test, which writes
the comparison made and the kernels in its JUnit properties, and `scripts/m03_nlp_check.sh`, which reads them from a file it names (`M03_NLP_COMPARISON`). The faults: `tests/test_x07b_environments_leg.py`, on `tests/fixtures/x07b/environments-run-51980807230.json`,
the reports of NLP-1 and NLP-INF that the three platforms emitted in dispatch 2, as they are but for the `solver` block.

**DECISION X07B-12-1: the fixture holds all three platforms, not Windows' alone** (75 kB), so that the acceptance "the emitted documents of all three pass" stays a test. The `solver` block is left out, since it names locks that change; the committed one's takes
its place, as in the tests of X07B-4. The whole documents, `solver` and measurements among them, were judged once from the artifacts (table below). Reversible by: two keys of the file.

**DECISION X07B-12-2: on the recorded class nothing is left out, the candidate's slope neither.** Section 4 says "on every machine" for the slope, section 5 says "the whole record, as today: nothing is left out there". The stricter reading is built; the two
differ only if a machine of the recorded class took another start as the candidate, and none did.

**DECISION X07B-12-3: `m03_nlp_check.sh` without the fixtures' test.** It fails if the test made no statement, but for a selection that names test modules and not `test_m03_nlp_greybox.py`: that prints `comparison: none`. The release needs this: its line
`E01-G6-nlp` runs two other modules through the script, while step 14 runs them all. Alternative: fail always, which turns that line red.

**FINDING X07B-12-4: `_openblas_kernels` passed over a library that names no kernel,** and two libraries of one file name were one entry. Either could have made a machine look like the recorded class. An unread kernel is now `None`, which is not the class, and
a second library of a name is listed by its path.

**FINDING X07B-12-5: numpy's licence text for aarch64** differs from x86-64's only in one block that stands there twice (lines 73 to 111); nothing is missing from either.

**FINDING X07B-12-6 (a miss of the acceptance, for a ruling; nothing is relaxed): one comparison of the nlp module still fails under `Sandybridge`,** `<root>.q_f2.closest.start: 2 against 1` of `nlp-measurements.json`. The ruling keeps X07B-4-7's exception, which leaves the
start out only where the two smallest margins agree within 1e-9. There they do not. The quantity is the same, Ipopt's final primal infeasibility, a few units of the last digit:

| Kernel | `ipopt_primal_infeasibility` of starts 0, 1, 2 | Smallest margin | Its start |
| --- | --- | --- | --- |
| recorded; `OPENBLAS_CORETYPE` unset | 5.82e-11, 1.16e-10, 5.09e-11 | 85.90 | 1 |
| `Nehalem` | 3.64e-11, 7.28e-11, 7.28e-11 | 137.44 | 1 (tied with 2, first in order) |
| `Sandybridge` | 3.64e-11, 5.09e-11, 5.82e-11 | 171.80 | 2 |

All are 86 times or more inside the tolerance 1e-8. The path failed there before this work order too, since on Linux x86-64 nothing was left out. The three platforms pass in dispatches 2 and 3, but another runner of one of them can fail on it.
*What I would choose:* judge `closest` in its own report on every machine (it is the first of the least margin over that report's starts, exactly), and compare its start with the record on the recorded class only; its quantity stays compared, and its ratio stays at least the
margin factor. It is B8's rule, and `closest` follows from numbers that are each compared already. Not built: it takes a path out of the comparison, which the ruling did not grant.

**MEASURED X07B-12-7 (Linux x86-64, 2026-12-26).**

| Check | Result |
| --- | --- |
| the nlp module, `OPENBLAS_CORETYPE` unset | 23 passed, `recorded class` (kernels Zen, Haswell, Haswell) |
| the same, `Nehalem` | 23 passed, `elsewhere` |
| the same, `Sandybridge` | **22 passed, 1 failed** (X07B-12-6), `elsewhere`; the fixtures' test and B1 to B9 pass |
| the whole emitted documents of dispatches 2 and 3, three platforms (five fixtures and the measurements each) | no problem in any of the six |
| injected faults | 42 variants, each refused by the assertion the ruling names |
| `environments_leg.py all`, a fresh environment | exit 0, six steps pass |
| `m03_nlp_check.sh` over all modules | exit 0, 219 passed, `comparison: recorded class`, the three inventories reproduced |
| F0; ruff; mypy | PASS, M1 to M9; clean; 583 files, no issue; the test files on `linux`, `win32` and `darwin` give 17 errors in lines not touched here, the same on each |
| `generator_checks.py --affected a35995539` | 28 of 29 pass; `wo_ledger` fails on 810a7315, a merge into `wp/F7` that is not in this branch |
| `test_x07*`, `test_opt_*`, `test_m03_*` and the other files that name what changed | 798 passed, 3 xfailed |
| the surface suites, with aarch64 admitted | 2572 passed, 28 skipped: no served digest moved |

**DECISION X07B-12-8: Linux aarch64 is admitted, in one commit of its own** (`AUDITED_PLATFORMS`, the record, its row in `generator_checks.yaml`, the tests that used aarch64 as the refused platform now use macOS). Reversible by: that commit. Admission still needs a green leg at the merge
head (design, section 3 and gates G5, G6). *The review of its record,* `nlp-inventory-linux-aarch64.json` of run 51982268206, committed byte for byte:

| Compared | Result |
| --- | --- |
| the two locks it names, against the packaged files' SHA-256 | equal |
| its 41 conda packages against the lock | the same 41 hashes, names, versions and builds; 37 `linux-aarch64`, 4 `noarch` |
| its 10 pip distributions against `nlp.pip.lock` | every wheel hash is in the lock |
| declared licences against the accepted ones | no other licence on a loaded library; `failures` empty. The six packages with one (ca-certificates, ld_impl, ncurses, readline, tk, tzdata) load nothing, as on x86-64 |
| licence texts of the 40 conda packages both have | the same names and hashes; no other declared licence |
| versions against x86-64 | eight newer: ca-certificates, libexpat, libhwloc, liblzma, libsqlite, llvm-openmp, pip, tzdata; `ld_impl_linux-aarch64` for `ld_impl_linux-64` |
| pip against x86-64 | without `packaging` and `pyomo` (the trust-region study's); numpy's `LICENSE.txt` as in X07B-12-5 |
| loaded libraries | 150 against 179: without the three `libquadmath`, and without modules of scipy that x86-64 loads through the trust-region study; no MKL, no HSL, METIS from conda only |

**What else changes for a user on aarch64 is not done: no test and no generator demands it now.** X07B-6 writes it, with the merge. The texts that say Linux x86-64 only: `messages/catalogue/refusals.yaml` (`nlp_solver_unavailable`: why, action, gap) and
`limitations.yaml` L-OPT-1, `benchmarks/t08/support_envelope.yaml` L-OPT-1, and what is generated from them (`docs-site/messages/refusals.md` and `limitations.md`, `docs/support-matrix.md`); by hand `docs-site/guide/optimisation.md` (lines 14 and 154), `limitations.md` (39),
`concepts.md` (33), `studies.md` (16), `getting-started/install.md` (45); ADR 0032 Amendment 2 (b), "Linux x86-64 is the only admitted platform now"; the audit's sections 1 and 11. Until then a user on aarch64 can optimise while the texts say he cannot. The trust-region study stays on
Linux x86-64.

**What the next dispatch must show for aarch64 to stay admitted.** All six steps green at the merge head: `inventory` reproduces the committed record; `tests` has no failure and its JUnit says `elsewhere` with the kernels; the reports' `solver.detail` no longer says `NOT ADMITTED`. The kernels of
SciPy's OpenBLAS already differ between dispatch 2 (`armv8sve`) and 3 (`neoversen2`), so X07B-12-6 can turn a leg red by the runner alone.

Not run: Windows, macOS, aarch64. Not admitted: Windows and macOS (card `ofs-08-casadi-runtime`).

## X07B-13: the licence texts of the compiler libraries in CasADi's Windows and macOS wheels (R-1380)

Authority: card `ofs-08-casadi-runtime`, choice A, signed 2026-12-26T18:58:04Z. Read from the locked wheels of casadi 3.8.0 (`...-win_amd64.whl` 8630f9c6..., `...-macosx_11_0_arm64.whl` 36e89b11..., both equal to `nlp.pip.lock`). No file was run.

**FINDING X07B-13-1 (item 3): libwinpthread's text is permissive in every part that covers the library.** The file is of mingw-w64 v9.0.0: its strings name `/usr/src/mxe/.../gcc-11.2.0.build_/mingw-w64-v9.0.0/mingw-w64-libraries/winpthreads/src/rwlock.c`
and `barrier.c`. What was read in that release's archive (1929b94b...):

| Part | Terms |
| --- | --- |
| `winpthreads/COPYING`, read whole | the MIT licence (mingw-w64 project), then the BSD licence with three conditions for "parts of this library" (Lockless Inc., 2010). Nothing else |
| the 12 C files and `version.rc` that `Makefile.am` puts in the library, and the headers beside them | each has the MIT text, but `clock.c` and `nanosleep.c`: Public Domain. `pthread.h` and `pthread_compat.h` have the Lockless text too |
| the start-up code of `mingw-w64-crt` that every DLL links (the file holds the messages of `pseudo-reloc.c`) | in `crt/`, 43 of 45 C files say Public Domain; `cinitexe.c` and `dllmain.c` say nothing, so the project's own terms hold: the Zope Public License 2.1, five conditions of the BSD kind, no copyleft |
| the GPL or the LGPL | not in the library: a search for their names finds only `winpthreads/tests_pthread` (tests, not built into it) and `mingw-w64-crt/profile` (the profiling library, not linked). The project's `COPYING` names the LGPL for "certain parts", Wine's headers |

One thing in the file disagrees with its text: its version resource says `Licence: ZPL`, while the source of that same resource, `version.rc`, has the MIT text at its top. Both are permissive, so the answer does not depend on it. For both reasons the ZPL
text (`DISCLAIMER`) is committed beside winpthreads' `COPYING`. GCC's own start-up objects are linked in, as in every program GCC makes; the runtime exception allows that under any terms. Not verified: MXE's own patches to these sources.

**Item 1, which version is it.** SHA-256 and size are of the file in the wheel; what identifies it stands in the file.

| File | SHA-256, bytes | What the file says | Version |
| --- | --- | --- | --- |
| `libgcc_s_seh-1.dll` | c55dcb8d..., 657651 | 124 compiler stamps `GCC: (GNU) 11.2.0`; build paths `/usr/src/mxe/tmp-gcc-x86_64-w64-mingw32.shared.posix/gcc-11.2.0/libgcc`, and `mingw-w64-v9.0.0/mingw-w64-crt/crt` for its start-up code | GCC 11.2.0 |
| `libstdc++-6.dll` | b107fe0a..., 1909454 | build paths `.../gcc-11.2.0/libstdc++-v3/src/c++11` and `c++17` | GCC 11.2.0 |
| `libwinpthread-1.dll` | 00bb38ed..., 84862 | build paths `.../mingw-w64-v9.0.0/mingw-w64-libraries/winpthreads/src`; the version resource says only 1.0.0.0 | mingw-w64 9.0.0 |
| `libc++.1.0.dylib` | 6d4d130b..., 1073376 | **not known from the file.** Searched: its strings for a version, LLVM, clang or a path; its load commands (library version 1.0.0, source version 0, linker 711) | 16.0.6, by comparison, below |

The three DLLs were built with MXE, a cross-compiler, on 2023-01-08 (time stamps).

**FINDING X07B-13-2: casadi's `libc++.1.0.dylib` is conda-forge's libcxx 16.0.6.** It has the UUID of the file in the package `libcxx-16.0.6-he144fb7_2` (237f8965..., the linker's name for one build) and the same code section, bit for bit (491880 bytes); only the names in its load commands differ. Of 19 conda-forge
packages compared (14.0.6 to 21.1.8), only builds 1 and 2 of 16.0.6 have that code. So the text of LLVM 16.0.6 is the text of this file's release.

**FINDING X07B-13-3: parts of the GCC libraries carry other terms than the two texts.** In libstdc++ the Ryu sources (`src/c++17/ryu`: Apache-2.0 or Boost 1.0, at the user's choice) and in libgcc the soft-fp sources (LGPL-2.1 or later, with leave to link the compiled form without
limits). They are part of GCC's own release, whose runtime the card accepts by name; the card and the brief ask for the two texts only. Recorded, nothing built. Not verified: every other file header of the two libraries.

**DECISION X07B-13-4: a text is applied by distribution, version and path under `site-packages`, compared letter by letter** (`UPSTREAM_TEXTS`). Used twice: when the row is made, and when a record is judged, where the row's texts must also be equal to the committed ones, hash by hash. So a record edited to another version or another library is refused although
it still holds the texts. The row keeps what the wheel says of the file (nothing) in `licence`, and gets the text in `notices`, as the three libraries of section 6.5 have it. Reversible by: the table.

**MEASURED X07B-13-5 (Linux x86-64, 2026-12-26).**

| Check | Result |
| --- | --- |
| the new tests before the rule | 32 of 33 fail (the 33rd compares the committed texts with their hashes) |
| after it, `test_x07b_inventory.py` | 142 passed |
| the rule made wrong: version ignored; distribution ignored; file name ignored; any text accepted | 4, 4, 14 and 24 failures |
| the records of dispatch 3 judged again, with the texts that the rule gives | macOS: 486 libraries, failures 1 to 0, `libc++.1.0.dylib` becomes `identified`. Windows: 150 libraries, failures 3 to 0, the two GCC files become `gpl-with-gcc-runtime-exception`, `libwinpthread-1.dll` `identified`. No other class moves; `recorded_problems` empty for both |
| the committed records of x86-64 and aarch64 | pass, unchanged; aarch64 of dispatch 3: 150 libraries, no class moves |

**What the next dispatch must print for the two records to be committed (item 5).** They are made there, by the step `inventory`, not by hand; `AUDITED_PLATFORMS` stays.

- In `logs/inventory.log`, macOS: `macos-arm64: 486 loaded libraries, wrote nlp-inventory-macos-arm64.json`. Windows: `windows-x86_64: 150 loaded libraries, wrote nlp-inventory-windows-x86_64.json`. Neither prints a line `licence of a loaded library` or `no package owns`.
  The step itself still fails there, with `inventory_record_missing`, until the record is committed. The count includes the operating system's own libraries, so an update of the runner can move it: then the libraries under `$ENV` must be the same.
- In the record: `failures` is empty, and against dispatch 3 only the four rows above change: they gain `notices`, and their `licence_class` is as in the table. numpy's `msvcp140-<hash>.dll` stays `microsoft`.

## X07B-13, item 7: ruling X07B-R2 built (R-1382)

**What is where.** B12 and B13: `margin_problems` in `tests/m03_nlp_assertions.py`; `measurement_problems` calls them on the report as it came, together with the comparison, and the nlp module's test of Q-F2 uses that. B12's quotients and least entry are computed there; `scripts/m03_nlp_measurements.py`
is not called. The exception without a condition: `_leave_out_the_closest_names` in `tests/m03_fixture_compare.py` takes out the start and the quantity on every machine outside the recorded class. The faults and the reports that must pass: `tests/test_x07b_environments_leg.py`.

**DECISION X07B-13-6: the tests hold Q-F2's member of all nine reports** (`tests/fixtures/x07b/q-f2-reports.json`, 63 kB: three kernels of the workstation, dispatches 2 and 3 on three platforms), as emitted; the rest of each document is taken from the record. The nine whole documents were judged once from the
files the runs left: no problem in any. For the three workstation reports the test names the kernel that was asked for. Reversible by: the rows of the file.

**MEASURED X07B-13-7 (Linux x86-64, 2026-12-26).** `test_x07b_environments_leg.py`: 170 passed. The 14 faults of section 10.3 on each of three reports and the tie on one, 43 variants: each refused by the assertion the ruling names. Passing: the nine reports, the record on both comparisons, and the
primal infeasibility at one unit and at 0 on three reports (`stationarity_residual`, start 0). `Sandybridge`'s report judged as the recorded class is refused by the record alone. No report fails B13. The nlp module under three kernels, the whole check, mypy and the generators follow in X07B-13-8.

**MEASURED X07B-13-8 (Linux x86-64, 2026-12-26, at 896dc4ac9 and ff9dc2bb1).**

| Check | Result |
| --- | --- |
| the nlp module, `OPENBLAS_CORETYPE` unset; `Nehalem`; `Sandybridge` | 23 passed each; `recorded class`, `elsewhere`, `elsewhere` |
| `m03_nlp_check.sh` over the marked modules | exit 0, 219 passed, `recorded class`; the three inventories reproduced |
| `test_x07*`, `test_m03_*` and the files that name what changed | 1229 passed, 1 skipped |
| ruff; mypy | clean; 583 files, no issue on `linux`, `win32` and `darwin`; the six touched files by name give 17 errors, all in lines not touched here |
| `generator_checks.py --affected 964eb7ccc` | 15 of 17 pass. `wo_ledger` fails as in X07B-12-7. `t07_reference` fails on `GC-19.effect_classes.rows_equal_operations: ['fit_record']`; the same line fails at 964eb7ccc. It was due only because a file of `docs/derivations/` changed |

**FINDING X07B-13-9: `m03_nlp_check.sh` needs its modules named.** Without names pytest also collects `tests/f5`, four of whose modules import `mpmath`, which the `nlp` environment does not hold, and the script fails there. Not repaired: it is not of this order. The run above names the 19 marked modules.

Not run: macOS, Windows, aarch64. Their two records do not exist until the next dispatch.

## Dispatch 4 (run 52013540335 at 52a898a65, 2026-12-26): macOS arm64 and Windows x86-64 admitted

**Result.** Linux aarch64: all steps green, the committed record reproduced. macOS and Windows: `build`, `verify`, `probe`, `runs` and `tests` pass; `inventory` ends in `inventory_record_missing` alone, as X07B-13 item 5 said it must (486 and 150 libraries, no licence or owner failure).

**DECISION X07B-ADMIT-1: both are admitted, in one commit** (`AUDITED_PLATFORMS`, the two records byte for byte from the run's artefacts, their rows in `generator_checks.yaml`; the tests' refused platform is now `macos-x86_64`, for which no lock is made). Against dispatch 3 only the
four rows named in X07B-13 item 5 changed, in `licence_class` and `notices`; `failures` is empty in both. Reversible by: that commit. This is code on a work-package branch: the platforms are supported only after ADR 0032 Amendment 2 is accepted, and with green legs at the merge head.

Known: the identifier list of `casadi-libwinpthread/COPYING` reads `BSD-2-Clause, MIT`, while its BSD part has three clauses; the class (`identified`) does not depend on it. The texts for users that still say Linux only are X07B-6's (list in X07B-12-8).

**Checks (Linux x86-64).** All four records pass `environment_inventory.py --check --recorded`. The 36 test files that name what changed: 1213 passed and 1 failed, `test_generated_paths.py`, on the 31 system libraries under `C:\Windows\System32\` in Windows's record; that folder is now allowed in that one file, any other
path in it still fails. mypy and ruff clean. `generator_checks.py --affected 52a898a65`: 29 of 30, `wo_ledger` as in X07B-12-7.

## X07B-14: replay of an optimisation record, the name of V2's worst variable (R-1385)

**The rule as built** (ruled in `X07b-ruling-1.md` 10.4). `verification_differences` in `studies/nlp/replay.py`: where the recorded and the recomputed `scaled_difference_inf` of V2 are both at most `TAU_GROSS`, `worst_variable` must be a string on both sides and is not compared further
(`_roundoff_names_v2`). Otherwise it is exact, as before. The number, the tolerances, the schemas and the records are unchanged. OPT design 4.9, step 3, has the amendment. Kind: `verification._gross` gives a variable id, or `""` where every difference is exactly 0.0; it never gives null, and a V2 that was
`not_evaluated` has neither member. So null is refused.

**Before and after.** `tests/test_opt_replay.py`, before the change: the committed record with `S5.N` at 2.9e-16 replayed end to end gives a mismatch, and the three cases of the rule fail (roundoff, exactly 1e-6, `""` at 0.0): 4 failed, 10 passed. After: 28 passed in the file.

**Faults, each refused with exactly one difference, in both orders of the two documents:** another name with 1.2e-6 against 0.5e-6 and the reverse (the pair of numbers is inside its floor, so only the name is reported); both above (1.3e-6, 1.2e-6); null, a number, a list; the name missing; the number missing; the number moved by 2.1e-6
with the name unchanged. With the number missing and another name, both are reported.

**Item 4: every other word or index that steps 3 and 4 compare exactly and that a least or greatest number gives.** Read: `verification.py`, `boundary.py`, `closure.classify_starts`, `revision_host.regimes` and `certify`, `verify/regularity.py`, and the documents of OPT-A2 (committed) and OPT-A3 (written by the nlp test). Numbers from those two.

| Member | Given by | Verdict |
| --- | --- | --- |
| V4 `splits[].regime`, `signature`, `regime_changed` | the side of the phase boundary, with the margin | OPT-A2: safe, margin 0.387. OPT-A3 sits on the boundary: margin 2.43e-11, about 1e5 times the roundoff of V2 (1.46e-16). Safe there; finding X07B-14-2 in general |
| V1 `target_regularity.status`, `.ill_conditioned_reason`, `.escalation.rank` (phase-boundary basis only) | least singular value against `n eps` times the greatest | OPT-A3: safe, 2.91e-12 against 1.26e-14, 230 times. Finding X07B-14-2 in general |
| V1 `boundary_form.regularity.status` | `rcond_1` against 1e-8 | safe: 0.0435 |
| `licq` (V5, `kkt`) | least against greatest singular value, 1e-8 | safe: one active row in both, ratio 1. Dependent gradients give roundoff, far below 1e-8 |
| `multipliers_nonnegative`, `second_order` | least multiplier against -1e-8 and 1e-8 | safe: 0.0090 and 0.374; a multiplier that is truly 0 lies inside both bounds. OPT-A2's `not_assessed` follows from the count, 1 row for 2 decisions |
| V3 `outside_box`, `violated`, `active_set` | each slack against its own bound, in declaration order | no least or greatest. `outside_box` has no tolerance, but its numbers are the recorded decisions, not recomputed ones |
| step 4: `status` | the first word in `STATUS_PRECEDENCE` | an order of words, not of numbers |
| step 4: `reasons`, each `classification` | start order, V outcomes | no least or greatest; the report's own `detail` is fed back, not recomputed |

`candidate` and `distinct_local_solutions` of the report, which a least objective and a distance give, are not compared by the replay at all. V1's `message` can hold a solver's text only where the re-solve did not converge; its texts that name a variable name the first one, not the greatest. Not searched: what step 2 compares inside the run bundles.

**FINDING X07B-14-1: a sound record of OPT-A3 does not replay to a match under another OpenBLAS kernel.** It is a number, not a name, so outside this rule; nothing is built, because it needs a tolerance. The records of OPT-A3 written with `OPENBLAS_CORETYPE` unset and with `Sandybridge` hold
`inverse_one_norm_estimate` 385348684086.948 and 385348641695.886, 1.1e-7 apart relative; policy v2 compares it at 1e-9 relative with no floor.

| Record | Replayed with the kernel unset, `Haswell`, `Nehalem`, `Prescott` | `Sandybridge` |
| --- | --- | --- |
| OPT-A2, both records | MATCH | MATCH |
| OPT-A3, written unset | MATCH | MISMATCH |
| OPT-A3, written with `Sandybridge` | MISMATCH | MATCH |

It fails in step 2 (`resolve`'s certificate) and in step 3 (V1's `target_regularity`), and only on this member. The cause: at an optimum on the phase boundary the matrix is nearly singular, and the estimate goes as the reciprocal of a slack of 2.4e-11, which roundoff moves in relative terms. The tests do not see it: the
nlp module writes and replays on one machine, and OPT-A3's record is not committed. *What I would choose:* compare the reciprocal of `one_norm` times the estimate, which is `rcond_1` and is compared already with its floor, and check the estimate for kind where both `rcond_1` are below `tau_ill`. That amends ADR 0025's table, so it is a design question.

**FINDING X07B-14-2: at an optimum on a phase boundary two words can in principle be given by roundoff** (the first two rows of the table). The distance is the optimiser's remaining slack, in OPT-A3 its last barrier parameter over the multiplier (9.1e-12 / 0.374 = 2.43e-11, my arithmetic). With a scaled multiplier some 200 times greater the
least singular value would reach the rank tolerance. No such record is known. *What I would choose:* decide it together with X07B-14-1.

## X07B-5: CoolProp and `lca` on the legs (gate G7; R-1387, R-1388)

**Wheels of CoolProp 8.0.0** (PyPI's JSON; `cp312-abi3`, so CPython 3.13 takes them). The two hashes the lock held are Linux's: `8ca1aefd...` x86-64 and `113fc0e9...` aarch64. macOS arm64 is `46de36f5...`, added. Windows x86-64 is `f1f78a2e...`, not added.
Each new wheel was downloaded into its own folder under `~/.cache/line07/x07b5/`, its hash checked, and read with `python -I`; nothing from it was run.

| Platform | Licence files | Bundled libraries | Verdict |
| --- | --- | --- | --- |
| Linux aarch64 | `LICENSE` equal to x86-64's | none (three extension modules) | in the lock already |
| macOS arm64 | `LICENSE` equal (`9bf83533...`) | none; the three modules name `libSystem` and `libc++` of the system | admitted |
| Windows x86-64 | `LICENSE` differs by line endings only (CRLF, `33cfa17c...`) | `coolprop.libs/msvcp140-a4c2229bdc2a2a630acdc095b4d86008.dll` | **stopped** |

**STOP, Windows (may need the user).** The library: SHA-256 `a4c2229bdc2a2a630acdc095b4d86008e5c3e3bc7773174354f3da4f5beb9cde`, 575056 bytes. What the wheel says of it: nothing in its licence file or metadata; it is listed in `RECORD`, and `DELVEWHEEL` says `delvewheel` 1.13.0 put it in.
The file's own version resource says Microsoft Corporation, "Microsoft C Runtime Library", 14.40.33810.0, copyright Microsoft. Linux's wheels bundle no library. Design 4.5 expects the `nlp` environment's Microsoft runtime under Microsoft's redistributable terms (`vc14_runtime`); that is not a ruling on this copy.
Until it is decided the `coolprop` step on Windows ends at pip's hash check (by design, no skip). If admitted: the hash in the lock, `test_s07_packaging.py` and the record, and A39's read-back must allow the CRLF `LICENSE`.

**The record and its generator.** `t07_licence_inventory.py` keys a wheel by system and architecture (`x86_64` and `aarch64` stay Linux's; `macos-arm64`, `windows-x86_64` are new). The record was regenerated by it from the three admitted wheels: four lines added, nothing else changed.

**The step.** A venv of its own gets `requirements.lock` and `requirements-coolprop.lock` (Windows also its own lock first); `PYTHONPATH=src`, the three thread variables at 1, `OPENFLOWSHEET_REQUIRE_COOLPROP=1`. 35 modules, two at a time, one process each, as the `tests` step does: one process for all took 29 min 52 s here, and the job has 45 min.

**The list** (`COOLPROP_MODULES`) is every test module that skips without CoolProp: `require_coolprop`, `importorskip("CoolProp")`, a `find_spec` mark, plus `f6/test_equivalence_run.py` (skips on the harness's word) and `test_doc_examples.py` (skips by example). `--collect-only` without CoolProp names only the two `x17` modules that skip at import; the rest skip inside tests, so the list comes from the text.
`test_s10_records.py` and `test_st_cli.py` look for CoolProp and do not skip without it. `test_x07b_environments_leg.py` holds the list against these patterns.

**DECISION X07B-5-1: a mixed module runs whole, and the step leaves out by name the tests that skip for another reason.** `test_st_operation` G11 (it is the answer without CoolProp), `test_s07_registration` A29's build (needs `OFS_S07_BUILD_PYTHON`), its A31a off x86-64, and the bitwise module `f6/test_x08_r7_saturated_point.py` off the two Linux platforms. Alternative: node ids of the CoolProp tests alone. Reversible by: `COOLPROP_MODULES` and `coolprop_selection`.

**`lca`.** Built by `openflowsheet.environments build lca --project none`; `tests/test_e01_b_brightway.py` runs in it under the same judgement. Its locks hold no CoolProp.

**MEASURED X07B-14-3 (Linux x86-64, 2026-12-27, at 0c397db8e and e88dfc413, in a worktree of its own because X07B-5 edited the same tree).**

| Check | Result |
| --- | --- |
| `tests/test_opt_*.py` and `tests/test_x07b_*.py`, default environment | 587 passed, 21 deselected |
| `tests/test_opt_replay_nlp.py`, the nlp environment, `OPENBLAS_CORETYPE` unset; `Sandybridge` | 5 passed each |
| the committed record, unchanged | replays to MATCH |
| ruff; mypy | clean; 583 files, no issue |
| `generator_checks.py --affected 9692d81a9` | 29 of 30 pass; `wo_ledger` fails on 810a7315 as in X07B-12-7 |

Not run: macOS, Windows, aarch64.

**X07B-5, the runs (Linux x86-64, at d666bc2ee).** `coolprop`: PASS, 35 modules, 4660 tests, 0 failed, 0 skipped; about 14 min with two processes on one shared core slot. `lca`: PASS, 4 tests, 0 skipped. `test_s07_packaging.py` fails on an added foreign hash and on the macOS hash removed (both injected, then restored).
`test_s07_packaging.py`, `test_x07b_*.py`, `test_generator_checks.py`, `test_prepush.py`: 489 passed. ruff and mypy clean at the step's commit. `generator_checks.py --affected 9692d81a9` (at 35d82ec14): 109 PASS, 2 FAIL (`wo_ledger`, `t07_reference`, known before), 8 UNMET.

**Finding.** `test_perf5_property_cache.py` imports `coverage_matrix` from `scripts/` without putting it on `sys.path`; it passes after other modules and fails alone (7 tests). The step puts `scripts` on the path; the test is not changed.

**Not verified.** Any platform but Linux x86-64: no run of either step on aarch64, macOS or Windows, so their skips and bitwise differences are unknown; the runners' times. What the extension modules link statically (the wheels hold no list of it, on Linux either). On Windows the `coolprop` step fails at the hash check until the stop above is decided.

## X07B-15: two certificates of a nearly singular matrix (ADR 0025 Amendment 1, Proposed; R-1395, R-1396)

**Not signed.** The build is commits 7de6ba69b, the one named "the rule's condition sits in its own function", and the two with this log. They hold nothing else and are reverted together.

**Built.** E1 to E4 of ruling 1, section 11.3, in `run/compare.py` (`_inverse_norm_rule`), v2's path only. The limit is computed from the policy's data (1e-14 over 1e-9, which as a float is 9.999999999999999e-06). The data hold the rule under `inverse_norm_comparison`; `t08_numerical_policy.py --check` has a condition (e) for it.
Where the rule compares the two estimates it calls the comparison of before, so two whole numbers are still compared exactly: canonical JSON writes a whole float as an integer, and 5 of the 85 committed objects have one.

**Moved.** The SHA-256 of `numerical_policy_v2.yaml`, `6b449911...` to `ef093c2f...`, and the two pins of it (`tests/test_e01_a_links.py`, `scripts/e01_evidence_manifest.py`). No generator in the tree writes a current inventory of packaged files with that hash: the others that hold it are records of past release candidates and reviews, which stay. The next one is taken by the release candidate's own step. No digest of a bundle, a revision or a certificate moved.

**DECISION X07B-15-1: R11-4 asks for a different kernel on x86-64 only.** Elsewhere the build may hold one kernel, and the test is then a replay in another process. Alternative: a skip. Reversible by: the test's condition.

**Without the build** (the new tests on a4cd8553a): all 10 of R11 in `test_t08_adr0025.py` fail, and R11-4 fails with `MISMATCH`.

**MEASURED X07B-15 (Linux x86-64, 2026-12-27).**

| Check | Result |
| --- | --- |
| both records of OPT-A3, replayed under `Haswell`, `Nehalem`, `Prescott`, `Sandybridge` and unset | 10 of 10 `MATCH` (at 7de6ba69b) |
| `tests/test_opt_replay_nlp.py`, nlp environment, kernel unset; `Sandybridge` | 6 passed each |
| `tests/test_m03_nlp_greybox.py`, nlp environment, recorded class, `OPENBLAS_NUM_THREADS` and `MKL_NUM_THREADS` unset as the fixtures record | 23 passed. With the two set to 1, as `light.sh` sets them, the fixtures' test fails on those two recorded variables and on nothing else |
| 131 files: users of the comparator and the surface suites | 4838 passed, 30 skipped, 1 failed (at 7de6ba69b): `test_cancel_stops_a_running_job` in `test_m06_browser_smoke.py`, two waits 0.34 s apart in order. It passed when run again |
| the comparator's own suites again, at the last code commit | 1167 passed, 1 skipped |
| F0 at the last code commit | PASS, M1 to M9 |
| `generator_checks.py --affected a4cd8553a` | 27 of 28 pass; `wo_ledger` fails on 810a7315 as before |
| ruff; mypy; code health | clean; 583 files, no issue; debt 12.00 to 12.00 |

Not run: macOS, Windows, aarch64. Row X07a-L3 is shown on its recorded numbers; macOS's own `rcond_1` is not in the row and was formed from its estimate and the fixture's `one_norm`.

## The fifth environments run (52048769117 at c9ac53607), read by the orchestrator, 2026-12-27

- **Linux aarch64: every step passes,** `coolprop` and `lca` included. **macOS arm64:** all but one test of `coolprop`: `test_x17_exposure.py`'s digest of a solved document, whose bits are Linux's. It is a P2 test without its marker, since no macOS leg had CoolProp before. Split: the digest under `bitwise_baseline(row="X07a-L14")`, the rest on every platform; the step leaves the digest out off Linux. **Windows x86-64:** build, verify, probe, tests, runs, inventory and `lca` pass; `coolprop` stops at pip's hash check, as X07B-5 forecast (card `ofs-08-coolprop-windows`).
- *Inferred, not shown:* that the macOS document differs in last digits only. The report has the digest and not the document.

## X07B-6: what users and the evidence say of the optional environments (2026-12-27)

**Statements changed, with their sources** (runs: 52013540335 at 52a898a65, 52048769117 at c9ac53607).

| Statement, and where | Source |
| --- | --- |
| `nlp` is built for the four platforms of `AUDITED_PLATFORMS`, no other: install (extras), optimisation (twice), limitations, refusal `nlp_solver_unavailable`, L-OPT-1, README, CHANGELOG | `studies/nlp/closure.py:100`, `environments/__init__.py:38`, run 52048769117 |
| `nlp` built and tested in CI on Windows x86-64 and on macOS arm64: install (the two platform sections) | run 52048769117, steps `build` to `inventory` |
| the adapter needs cyipopt, not Pyomo; Pyomo only on Linux x86-64 for the trust-region study: install, optimisation, studies, index, README, refusal | X07B-1; X07B-12-8 (pip against x86-64); the locks `nlp.pip.lock` and `trust-region.pip.lock` |
| the trust-region study is Linux x86-64 only: install, studies, envelope, CHANGELOG | design section 3.1, X07B-12-8 |
| replay of an optimisation record is claimed on one platform identity: optimisation, CHANGELOG | design section 5; ADR 0032 Amendment 2 and ADR 0025 Amendment 1, Proposed |
| CoolProp tested on Linux x86-64, aarch64 and macOS arm64: install, CHANGELOG | X07B-5 runs; run 52048769117 (macOS: one bitwise test, row X07a-L14, not run there since) |
| `lca` tests pass on the four: CHANGELOG | X07B-5 runs; run 52048769117 |
| reactor environment not built or tested on Windows or macOS (unchanged in sense): install, envelope | design section 3.1 |
| build commands, `--prefix`, `--cache`, `--project`, `verify` | `python -m openflowsheet.environments build --help`; `environments/build.py` `project_requirement` |
| `Install Certificates` on python.org's macOS Python | FINDING X07B-2-7 (not reproduced here) |

**Where CoolProp's Windows statement stands** (card `ofs-08-coolprop-windows`): `docs-site/getting-started/install.md` (section Windows), `benchmarks/t08/support_envelope.yaml` (platforms row, rendered into `docs/support-matrix.md`), and the CHANGELOG's "Unreleased". Beside these, the manifest and R-1402 record it.

**Release procedure.** RP amendment A-16 (§17.9, R-1401) adds `environments` to §6.10's `release_rc` jobs. No line file names it.

**MEASURED X07B-6-1 (the build as the install page gives it, Linux x86-64).** `build nlp --prefix <scratch> --project none` at a5958441e: exit 0; `verify`: "as locked". `--project pypi` was not run: 0.8.0.dev0 is not on PyPI.

**Pins re-taken with the message's new text** (their own generators): `tests/fixtures/msg/corpus.yaml` (C12, `--msg-update`), `tests/fixtures/t07/cli-existing-commands.json` (`--write-pins`; only the refused `validate --task optimization` record, which `u05_reversed` replaces whole, so `PINS_T07_SHA256` holds). `HARVEST_SIZE` (153, 1506, 208).

**Checks (Linux x86-64).** `t08_support_matrix.py --check`, `msg_catalogue.py check` and `sync-limitations --check`, `doc_pages.py --check`: clean. F0 PASS (M1 to M9, M9 42/42). mypy clean. The 65 test files that read the pages, the catalogue, the envelope or the release procedure: 3456 passed, 4 failed (the two pins, C12 and the manifest's angle brackets), then the re-run of `test_evidence_manifests`, `test_msg_corpus`, `test_t07_w5b_cli`, `test_m07a_harvest` and `test_t08_w2_*`: 1134 passed, 19 skipped, 3 xfailed in 152.75s (0:02:32).
`generator_checks.py --affected a5958441e`: 30 pass, 2 fail (`wo_ledger` on 810a7315 and `t07_reference` GC-19, both known before; X07B-5).

**Statements about platforms checked:** about 25 (the rows above, each place), against the sources named; not decided or reproduced: the macOS certificate note.

**Findings.** (1) Studies, install, README, index and the refusal still named Pyomo and `libpynumero_ASL` as the optimiser's need, gone since X07B-1: corrected. (2) At the next `release_rc` dispatch the Windows leg of `environments` is red at `coolprop` until the card is signed.
(3) RP A-16 records the job and names no `rc_items` entry: whether 0.8's line file judges it is that file's.

**Not verified.** The pages' build commands on a platform other than Linux x86-64 (only CI's `--project none` runs there); `--project pypi` and a wheel; the macOS certificate note; the rendered documentation site.

**X07B-6-HOOK.** The second commit uses `--no-verify`, as the pre-commit hook allows with a logged reason: all 34 problems it names are `merge without ledger row`, merges of other branches that this branch's `docs/LINE08_WORKORDERS.yaml` does not carry (the same as `wo_ledger` in the generator checks). The ledger is the orchestrator's and is not edited here.

## X07B-FIX-A: the repairs of the independent review (2026-12-27; R-1403, R-1404)

Findings: `docs/reviews/LINE08-X07b-review.md`. One commit per item on b7f234be4; the texts are three commits. Measured on SMM-TR09 (Linux x86-64) in environments built from this branch.

| Item | Done | Evidence |
| --- | --- | --- |
| M1 | `option_file_name` is set to the empty name before the recorded options, in `IpoptProblem.solve` and in `TrspIpopt` | without it three tests fail (`SOLVER_FAILED`, `SOLVER_FAILED`, `TRF_SUBPROBLEM_FAILED`); with it NLP-1 beside the file ends `KKT_POINT_VERIFIED` in 21, 16 and 17 iterations |
| S1 | `loaded_stack.solver_libraries_outside`, part of `environment_problems` | the `LD_PRELOAD` test fails without it; on the libraries of the three `probe.json` of run 52048769117 (146, 478 and 147) and of the four inventories it names none |
| S2, N2 | `environments/conda_files.py`; `verify` and the end of `build` | below |
| N3 | `test_the_output_rows_derivatives_are_the_rows_own` | the sign of the `-y` entries, a factor 2 on the `y_j` rows and a factor 1.000001 on G's Jacobian each fail it |
| N4 | `PIP_*` stripped beside `PYTHON*` | test fails without it |
| N5 | the server's number from `multiprocessing.parent_process()` | test fails without it |
| M2, M3, S3, S4, S5 | texts; both amendments stay Proposed | |

**MEASURED X07B-FIX-A-1 (the trust-region executable reads `ipopt.opt`, what the review left open).** A small problem through `openflowsheet_trsp_ipopt`: 9 iterations; beside a file with `max_iter 3` and `tol 1e-2`, 3 iterations and `Maximum Number of Iterations Exceeded`, and Ipopt's list of user-set options shows the file's two values. With `option_file_name=` on its command line: 9 again.

**MEASURED X07B-FIX-A-2 (0.7.0 has the fault).** The tag's code in its own PyNumero environment, NLP-1: 21, 16 and 17 iterations; beside the same file three times status -1 after 3 iterations, `SOLVER_FAILED`, and the report's options say `max_iter` 500 and `tol` 1e-10.

**Where else Ipopt is started** (searched `cyipopt`, `SolverFactory`, `ipopt` with `solve`, `subprocess` or `get_solver` in `src`, `scripts`, `benchmarks`, `tests`): `scripts/m03_ipopt_inventory.py` (a two-variable workload through `SolverFactory("ipopt")`), `benchmarks/m01/idaes_conformance.py` and `benchmarks/t08/v19/c1_idaes_loop.py` (IDAES's own Ipopt, reference runs). They are run from a checkout, which holds no such file, and are left as they are.

**MEASURED X07B-FIX-A-3 (files, real builds).**

| Case | Result |
| --- | --- |
| a sound environment | `verify` 0 in 0.7 s; 5,876 files, of which conda rewrote 228, and 1,189 links; one `.pyc` differs, as the review saw |
| `libipopt.so.3.14.20` replaced, or changed in place | `verify` 1, naming it and its two links |
| changed in place in the cache, then `build` | 1, `environment_cache_changed`, no prefix left |
| the same for `libcrypto.so.3`, which conda rewrites | 1, the same |
| `libz.so.1.3.2` cut to 1000 bytes in the cache | 1, the same |
| `libmetis.so` missing in the cache | 0: micromamba put it back; `build`'s comparison passed |
| cache restored | 0, `verify` 0 |

**Which hash.** `sha256_in_prefix` in the environment, `sha256` of `info/paths.json` in the cache. A link whose target was not there yet when micromamba made it carries the hash of nothing (8 of 1,189): it must be a link that stays inside the prefix. Conda's two entry scripts have no hash and are only looked for.

**MEASURED X07B-FIX-A-4 (the other platforms' packages, unpacked on Linux).** The three other conda locks installed here with `micromamba create --platform`: 27, 33 and 41 packages; no file differs in the environment or the cache. So no two packages of a lock write the same file. This is not a build on those systems: macOS signs a rewritten binary again, and Windows makes its own entry scripts.

**DECISION X07B-FIX-A-1: `build` checks the cache as well as the prefix.** The brief asks for `verify`'s comparison; that alone cannot see a change in a file conda rewrites. Alternative: the prefix only. Reversible by: `changed_in_cache` and its call.

**FINDING X07B-FIX-A-1 (not repaired).** pip's own configuration file (`pip.conf`) still reaches the installer: with `--project pypi` an `index-url` there decides where the wheel comes from, as `PIP_INDEX_URL` did. `PIP_CONFIG_FILE` set to the null device would close it, and would shut out a user who needs a mirror. Read, not run.

**FINDING X07B-FIX-A-2 (repaired, in its own commit).** `test_t07_w5e_application_results.py` failed at b7f234be4 already: X07B-6 changed the message catalogue and did not take the two `message_entry` fixtures again. Only their `catalogue.sha256` moves (`15fe1cd2…` to `34ba69d5…`).

**MEASURED X07B-FIX-A-5 (the final checks, at the head before the fixture commit and this text).**

| Check | Result |
| --- | --- |
| an environment built from this head | `verify` 0, and 0 again after the tests had used it; NLP-1, run beside an `ipopt.opt`: `KKT_POINT_VERIFIED`, 21, 16 and 17 iterations |
| `m03_nlp_check.sh` over the marked modules | 225 passed, 199 deselected, `recorded class`; the three inventories reproduced; exit 0. Without module names it stops at collection (`mpmath`, FINDING X07B-13-9) |
| 138 test files: those that name what changed, the surface suites | 5224 passed, 32 skipped, 2 failed: FINDING X07B-FIX-A-2, which passes since, and `test_wo_ledger.py` on merges of other branches |
| the 20 default and 4 `nlp` cases of the new tests on b7f234be4's code | all fail; N3's test passes there, as it must |
| F0 | PASS, M1 to M9 (M9 42/42) |
| `generator_checks.py --affected b7f234be4` | 34 of 36; `wo_ledger` (810a7315) and `t07_reference` (GC-19) as before |
| ruff; mypy; code health | clean; 584 files, no issue; debt 22.70 to 22.70 |

**What moved.** No recorded option, id, lock, record or digest, but the two fixtures' catalogue hash. The manifest `evidence/X07b/9fb46de5…` is not taken again.

**Not shown.** macOS, Windows and aarch64: that a sound build there passes the new comparison (on macOS the hash of a file conda rewrote and signed again, on Windows conda's own entry scripts), that no `ipopt.opt` is read there, and N5 with a real server. The next `environments` dispatch shows the first; its nlp tests hold the second.

## X07B-MRG: main with X13 and F7 taken into X07b (2026-12-27; R-1407)

Merge commit b742209fb of 6444a8a77 (`wp/D08-F7-CHECK`) into 328f7a61d; 14 conflicts. What was generated is taken again in commits after it.

**Dated notes on earlier parts.** Link c_22 of part X07B-3a (DECISION X07B-3a-7) is **c_29** since this merge: main's c_22 to c_28 are F7's and X13's. RP amendment A-16 of part X07B-6 is **A-17** (section 17.10): main's A-16 is REL071's (R-1200).

| File | What each side had | What stands |
| --- | --- | --- |
| `scripts/m07a_rc.py` | main: c_22 to c_28, `F7_SUBMIT_FILE_SHA256`; X07b: a c_22 | main's links unchanged, then c_29 (R-1349), `D_29` = `77c7b1ab…`; its strip gives `D_28` = `a6fafa0c…` |
| `application/jobs/worker.py` (no conflict) | main: the runner's imports parted; X07b: `_owner_watch` | both; they touch different lines, and `_WorkerSignal` has no caller of main's |
| `studies/nlp/greybox.py` (no conflict) | main: `resumed_start`, `_verified` out of `solve_start`; X07b: the cyipopt adapter, `StartRun` unchanged in its members | both; `optimizer.json` has what `resumed_start` reads |
| `studies/nlp/revision.py` (no conflict) | main: checkpoints and their envelope; X07b: two texts | both, and R-1407 below |
| `run/compare.py` | X07b only: ADR 0025 Amendment 1 | X07b's |
| `scripts/t08_numerical_policy.py` (no conflict) | main: F7's addendum; X07b: condition (e) | both; `--check` 0, the policy's bytes are X07b's |
| `scripts/environments_leg.py` (X07b only) | lists held against the tests' marks | F7's resume test, `f7/test_drum_level.py` and `x13/test_x13_records.py` added; one test left out off Linux |

**The surface.** `123fb2a8…` was X07b's served digest on F6-SATB's list; on main's it is `77c7b1ab44c3b1ca347185441c570946575c342a17bfc1cae28e077d3727b675`. One tool moves, `get_job_result`; of the resolved responses seven instead of six, since F7's `submit_run` answers a job. No description text changes, that of `submit_run` (`ofs-08-submit-run-text`) included.

**FINDING X07B-MRG-1 (repaired, R-1407, a commit of its own).** An optimisation stopped in one environment was resumed in another, and its report then named the second for every start. F7's checkpoint holds the versions of Ipopt, cyipopt and Pyomo and the program's hash. They are equal on Linux aarch64, macOS arm64 and Windows (read in the locks; Pyomo is on Linux x86-64 only; the wheel is pure Python). **MEASURED:** with another platform in the environment record the resumed job ended `completed` and ran starts 2 and 3; now it is refused `checkpoint_incompatible(inputs_sha256)` and runs none.

**DECISION X07B-MRG-1: the envelope's role `solver` holds the whole environment record.** Alternative: the platform alone. Reversible by: the commit "a resumed optimisation needs the environment that made its checkpoint".

**DECISION X07B-MRG-2: F7's two long runs of `test_drum_level.py` are left out of the CoolProp step by name.** They skip without `OPENFLOWSHEET_F7_LONG`, and the step allows no skip. Alternative: setting the variable there, which makes the step longer. Reversible by: `NEEDS_F7_LONG`.

**The environments run 52069696469 (328f7a61d; the coordinator's reading).** Windows' step `tests` was red only because `test_an_ipopt_from_outside_the_environment_is_refused` skips itself off Linux. It is left out there by name (`LINUX_NLP_ONLY`); a skip is still red. So S1's check (`solver_libraries_outside`) is shown off Linux by the constructed library lists only.

**What moved, each from the joined source.** The two `message_entry` fixtures: `catalogue.sha256` to `6d6ba1e0…`. `HARVEST_SIZE` (155, 1516, 209) to (156, 1523, 211): X07b's manifest. `docs/support-matrix.md`: X07b's rows and texts. `SNAPSHOT_X07B`: seven rows.

**MEASURED X07B-MRG (SMM-TR09, Linux x86-64; one core per run).**

| Check | Result |
| --- | --- |
| an `nlp` environment built from this head | `verify` 0 |
| `m03_nlp_check.sh` over every module with an `nlp` mark | 225 passed, 1 failed: `test_the_nlp_fixtures_are_what_the_adapter_emits_today`, because the runner had set two thread variables that the record has unset; with them unset that module and F7's resume test: 27 passed, `recorded class`. The three inventories reproduced |
| NLP-1 | `KKT_POINT_VERIFIED`, 21, 16 and 17 iterations |
| `generator_checks.py --affected 6444a8a77` | 111 pass, 9 not runnable here (their tools are absent). `t08_support_matrix` failed before it was rendered again and passes now. `s06_reference` and `s07_reference` were stopped by hand; the first passed inside `test_s09_references.py` |
| 143 test files: X07b's, those with a conflict or that name a source file with one, T08's surface suites, the messages, F7's | no failure but one: `test_live_ledger_passes[0.8]` wants the row of 068f64656, which main has at 0066c7f9a and the coordinator brings in. Run in three parts, two of them stopped where the next began |
| the 33 files of `tests/f7` | no failure |
| the other `tests/test_t07_*` and `generator_checks` files | 445 of 1938 tests run, none failed, then stopped: the cores were taken. The rest is for the wide run |
| F0 | PASS at df0e2eb92, after which no file of `src`, `benchmarks` or `schemas` changed |
| ruff; mypy | clean; 664 files, no issue |

**Not shown.** The three modules added to the leg, and what is left out of it, on Windows, macOS and aarch64: the next `environments` dispatch. That a checkpoint of one real platform is refused on another: the test gives the record another platform's name.

## X07B-16: CoolProp on Windows admitted, the two amendments Accepted (2026-12-27; R-1411, R-1412)

**Dated lines on what is above.** X07B-5's STOP for Windows is decided: card `ofs-08-coolprop-windows`, choice A (R-1411). ADR 0032 Amendment 2 and ADR 0025 Amendment 1 are no longer Proposed: card `ofs-08-x07b-amendments`, choice A (R-1412). X07B-6's "CoolProp tested on Linux x86-64, aarch64 and macOS arm64" now reads on the pages as the four platforms. **The run that shows it for Windows comes after this order** (the next `environments` dispatch); until it is green, the sentence is ahead of its evidence.

**The wheel.** `coolprop-8.0.0-cp312-abi3-win_amd64.whl`, downloaded from PyPI, SHA-256 `f1f78a2e...`, read, not run. `coolprop.libs/msvcp140-a4c2229bdc2a2a630acdc095b4d86008.dll`, SHA-256 `a4c2229b...`, version resource 14.40.33810.0. Its `LICENSE` with LF line ends has the hash of the other three (`9bf83533...`).

**Built.** `t07_licence_inventory.py`, for an extra only: a licence file is hashed with LF line ends; a library under `<name>.libs/` of a distribution the extra names, installed or in a wheel, must be in `ADMITTED_BUNDLED` by path and bytes, or the record's `failures` names it; the Windows wheel's row lists it under `bundled`. The record is the generator's, from the four wheels.

**DECISION X07B-16-1: the library is recorded in the wheel's row (`wheels.windows-x86_64.bundled`), and only the extra's named distributions are judged.** The brief fixes the content, not the key. Judging dependencies too would fail `numpy.libs` in A42. Alternative: a list of its own on the distribution's row. Reversible by: `_wheel_bundled` and its two calls. The installed check sees the files that the distribution's `RECORD` lists, not every file in the folder.

**Where the lock is installed.** `environments_leg.py` (`coolprop` step) is the only place that runs it on Windows; it had no Windows stop of its own and is unchanged. `ci.yml` (`check`, `rc-coolprop`), `site.yml` and `release_rc_local.py` run it on Linux or as before. `s07_evidence_manifest.py`'s wheel check asks for two hashes, which has not held since macOS's was added: an S07 evidence generator, left.

**The CoolProp modules on Windows.** Read by pattern (encodings, subprocesses, paths used as keys, digests, signals), not line by line. `venv_variables` sets `PYTHONUTF8=1`; `.gitattributes` and the job's `core.autocrlf false` give LF; the path written into `test_bnd_boundary.py`'s script goes through `repr`; the digest of Linux's bits and the bitwise module are already left out off Linux. Nothing certain to repair was found, so no test changed for Windows and none is left out anew. Not ruled out: Windows' libm in the unmarked digests (they held on macOS), and long paths.

**Injections** (each restored): a fifth hash in the lock fails A37; a file `coolprop.libs/other.dll` in the installed distribution fails A39's read-back.

**Manifest statements now out of date** (`evidence/X07b/9fb46de5...`, not edited): `limitations[1]` (CoolProp not tested on Windows, hash not in the lock, no card), `limitations[2]` (the amendments "are Proposed"), `checks[9]` (description "card open"; its value stays true of run 52048769117). The envelope's harvest note on `limitations[1]` follows that item.

**MEASURED X07B-16-1 (Linux x86-64, 2026-12-27, at 6931a08da).**

| Check | Result |
| --- | --- |
| `tests/test_s07_packaging.py`, a venv of its own from `requirements.lock` and `requirements-coolprop.lock` | 13 passed |
| `test_x07b_*.py` and the test files that read the changed texts, the root venv | 2432 passed, 5 skipped |
| F0 | PASS, M1 to M9 (M9 42/42) |
| `generator_checks.py --affected 9bcff5912` | 115 PASS, 0 FAIL, 9 UNMET of 124 |
| ruff; mypy; `t08_support_matrix.py --check` | clean; 664 files, no issue; 0 problems |

No other CoolProp module was changed or run. Not shown: any run on Windows.

## The IDAS reference of F7's level loop on macOS, 2026-12-27, by the orchestrator

Environments run 52097008164: macOS arm64 red on `test_drum_level.py::test_the_reference_is_what_idas_gives` alone (its first run on macOS). IDAS gave up at every one of the eight first steps on the span 60 to 180 s with the valve open. That regime ends at 78.727 s; beyond it the rows break down at 133 to 143 s. On Linux x86-64 two of the eight get through the span, so the reference hung on luck there too. No code of the product is concerned.

DECISION: a span that IDAS refuses is integrated over the first half of the same grid, again down to 5 of its 40 steps. Tolerances, first steps, the committed numbers and the test's bounds stay. On Linux x86-64 the result is bit-equal; with every span over 100 s refused by force (macOS' case) the events move by at most 2.9e-10 s (bound 1e-7) and the end by 3.1e-11 relative (bound 1e-9). With every span over 50 s and 25 s refused, 2.0e-10 and 1.0e-9. Rejected: the test left out on macOS (it is the independent reference); halving with a new grid (1.3e-9 at 50 s, over the bound).

## CoolProp's first run on Windows, 2026-12-27, by the orchestrator

Environments run 52097008164, Windows x86-64: the wheel is admitted by its hash and installed; all but three modules pass at the first run. The three failures, none in the product:
- the IDAS reference, as on macOS (the section above);
- `test_a41_the_server_path_is_unchanged`: X07B-16 gave `_licence_files` a second argument without a default, and the helper of `test_t07_server_extra.py` that calls it runs on Windows only. It has a default now, the helper uses it, and one test calls the helper on every platform;
- `test_a31_the_digest_file_is_the_scripts_output` asked bitwise equality of every x86-64 machine. The file was recorded on Linux. DECISION: the bitwise comparison is Linux x86-64's, as A31a next to it has it (`x86_64` and not Windows' `AMD64`); on Windows A31b judges the same rows by the registered classes of S07's section 20 and passes with no failure (this run). No tolerance is new.

## The time limits of the job `environments`, 2026-12-27, by the orchestrator

Environments run 52100073685 at c5bd8b739: Linux aarch64 and macOS arm64 green on all eight steps (`coolprop` 4700 and 4693 tests, 0 failed, 0 skipped). Windows: seven steps pass; `coolprop` was stopped by the step's limit of 25 minutes in its last module, after 35 modules with 4673 tests, 0 failed, 0 skipped. No test hung: the last module had run for about a minute and its first six tests had passed, the IDAS reference among them. The runner was slower than that of run 52097008164, where the step took 18 minutes (the first two modules, side by side: 11 min 17 s against 7 min 30 s).

DECISION: the step's limit is 45 minutes and the job's 75 (design section 7's 45 was set before CoolProp's modules ran on Windows). A limit is there for a hang; each module still has its own of 20 minutes. Rejected: modules left out on Windows.

## The ninth environments run and the second manifest, 2026-12-27, by the orchestrator

Run 52104444060 at 0f817d499: Linux aarch64, macOS arm64 and Windows x86-64 green on all eight steps. `coolprop`: 4700, 4693 and 4693 tests, 0 failed, 0 skipped; `tests`: 56, 55 and 55; `lca`: 4 each. With it the pages' statements hold that CoolProp is tested on the four platforms (R-1411) and that the four are admitted.

DECISION: a second manifest, `evidence/X07b/0f817d499…/manifest.json`, with every gate passed; the first one stays as it was written, since the accepted text of ADR 0032 Amendment 2 names it, and its five outdated items are classed as superseded in the harvest. Rejected: the first manifest edited or moved.

## The first package CI run, 2026-12-27, by the orchestrator

Run 52111363239 at cd26d8c4d. macOS: 24,862 passed, 6 failed, all six one test of `scripts/m03_nlp_check.sh`: it calls `realpath -m`, which macOS does not have.
DECISION: the test runs on Linux only, by its condition (`sys.platform != "linux"`) as its reason says already; it left out Windows alone. The script stays: it passes on the recorded class only, Linux x86-64, and no user and no CI leg on macOS runs it.
Alternative: a script without GNU's options: rejected, it would run on macOS up to a verdict that must be red there. Both Linux legs run the test.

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
orphaned worker runs on to the end of its job there. Work order X07B-11. Closed by X07B-11.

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

## X07B-9: the reactor environment on Windows, up to its first dispatch (2026-12-27)

Design sections 5 and 7. **Nothing of this order has run on Windows, macOS or aarch64.** The refusal on Windows and `NEEDS_EXTERNAL_CHILD` stay: they go when a dispatch has been judged.

**The merge** (27205f00f, `main` at 2b581bf4e). Five conflicts, both sides kept: the guard of `check`, `default-install` and `identity` names `release_rc`, `environments` and `reactor`; the tests name both jobs, and the list of dispatch inputs holds
both; `t07_process_support.gone` is main's, which judges on every platform and closes X07B-7-2 (a). In this file main's parts come first, then X07B-7 and X07B-8. No line lost: this file, `decision-register.md` and `NEW_HOST_SETUP.md` were compared as sets of
lines, each line that a side added since 448e7a326 against the merged file (for `NEW_HOST_SETUP.md` but for its `ci.yml` line numbers, taken again). `layout.py`'s docstring names the reactor (X07B-8-2; aab050f99).

**Built.** `benchmarks/m02/reactor_platform.py`, one call per step (`build`, `verify-before`, `probe`, `handshakes`, `points`, `verify-after`, `report`), with the environment's half in `reactor_platform_env.py` and the gates, pure functions of a record, in
`reactor_platform_gates.py`; `tests/test_m02_reactor_platform.py` in the default suite; seven steps in the job `reactor`, after the K gates. One record per platform, `reactor-platform-<platform id>.json`, `judged: false`.

**DECISION X07B-9-1: how the script passes the refusal.** It replaces `backends.launch` for its own time by the program's `launch` with `allow_unregistered`, the argument the gate tests of X07B-7 use. No option, variable or API reaches it, and command, variables and request
are the program's. The replacement also bounds a launch (180 s for a handshake, 600 s for a point; the variant allows 7560 s, longer than the job) and keeps each launch's status, message and stderr. Reversible by: dropping it when the refusal goes.

**DECISION X07B-9-2: a failed build is looked into, not repaired.** E1 has failed then, whatever follows. (a) `env.py` cuts a command's error to its last 2000 characters; the record has all of it. (b) The four hashes and the longest path are taken from the partial build before `env.py` removes it.
(c) pip installs all pins or none and names the first it cannot have; after a failed install each pin is tried alone (at most 8 min), so all that fail are named. (d) The partial build is kept under the environment's name, so that the libraries can still be imported one by one. `env.py` is
not changed. Reversible by: reverting the commit.

**DECISION X07B-9-3: eight points are compared with G10v3's record,** which was made with v3; v4 has none of its own at them. X09.R3 found v4 equal to v3 bitwise inside v3's box, and the run below finds it at all eight. The two continuation points are compared with v4's own record (`reactor-box.json`, `run1`).

**DECISION X07B-9-4: shorter limits for the K steps** (6 min, 8 and 5; they were 15 and 10), because the 75 minutes are now shared; on Windows they took 29 s, 51 s and 11 s (run 51950670749).

**DECISION X07B-9-5: the record of Linux x86-64 is committed** (`benchmarks/m02/reactor-platform-linux-x86_64.json`): the form check and the tests of each gate's criterion need one. It is no reference: the gates read the stored records only.

**MEASURED X07B-9-6: the job's steps on Linux x86-64, 2026-12-27/28, one core** (code of cd0d83e61, environment built new from the public repository).

| Step | Result |
| --- | --- |
| `build` | exit 0, 31.4 s with pip's cache; the four hashes of section 2 |
| longest path | 158 characters under the root; for a Windows user with a name of 20: 236 under the stage, 245 once built (Linux's names; the dispatch measures Windows') |
| `verify-before`, `verify-after` | exit 0, exit 0 |
| `probe` | 8 of 8 libraries import |
| E2 | 20 of 20, one fingerprint, slowest 2.77 s |
| R1 | ten accepted; element defect at most 3.8e-8; pressure drop at most 5.6e-5; the backflow switch changes no bit |
| R2 | equal bits, also to the cached run |
| R3 | largest difference 0.0; all ten outlets equal the stored results bitwise, pressure drop and heats included |
| R4 | `ok` twice, the stored paths (one step, four steps) |
| the ten points | 439 s |
| measurements beside the gates; K module three times; workers | exit 0; 23 passed each; 14 passed, 1 skipped |

**MEASURED X07B-9-7: planted failures, Linux.** No hook in the code: the build failed because pip's index was unreachable, the handshake because `libllvmlite.so` was moved away in a copy of the environment.

| Planted | What the later steps still gave |
| --- | --- |
| the build | exit 1 with pip's whole error; the four hashes, all equal, and the longest path from the partial build; 85 of 85 pins tried alone, 85 refused with their reasons; `env verify`: no environment; 8 imports, each with its error; the handshake's status, message and stderr; every gate that was not measured `null` |
| the handshake | `numpy`, `scipy`, `pandas` import, `numba`, `pymrm`, `reactor` do not, with the loader's error; two handshakes `crashed` with the child's whole traceback, then stopped; points stopped at the first; `env verify` after |

**FINDING X07B-9-8: `env verify` does not see a missing library file.** With `libllvmlite.so` gone it answered "verified": it compares the names and versions of the installed packages, not their files. The export and the database are hashed. A virus scanner that quarantines a DLL on Windows would
leave an environment that verifies and does not run; the handshake refuses it. Older than this order, on every platform; not changed. For the design lane: is a hash of `site-packages` wanted?

**MEASURED X07B-9-9: acceptance, at cd0d83e61.**

| Check | Result |
| --- | --- |
| `test_t07_*`, `test_t08_w2_*`, `test_m07a_surface_chain`, `test_m07a_harvest`, `test_f1_*`, `test_wo_ledger` | 74 files, 2897 passed, 28 skipped; one file red: `test_wo_ledger.py::test_live_ledger_passes` |
| `test_m02_*`, `test_x07*`, `test_rel_ci_release_rc`, the suites that name a changed file | 48 files, 1286 passed, 1 skipped; `test_m02_pymrm_env.py` has only deselected tests (exit 5) |
| that file with `-m pymrm` | in the user's environment, only read: 1 passed, 1 skipped (another host's platform string), as in X07B-8-5. In this order's: 1 failed, 1 skipped, see X07B-9-10 |
| the ledger's reds | three merges of SCALE-B, none in this branch's history: 15df50b4, 1e612054, 724fa3a1; their rows are in the newer ledger |
| changed test files in `default-venv` | exit 0 each (`test_m02_pymrm_env.py` again deselected) |
| `generator_checks.py --affected 2b581bf4e` | 114 pass; 1 fail, `wo_ledger`, the same three merges; 9 unmet (no archive, `nlp`, cantera, chemicals or iapws here) |
| `corpus_identity.py --check` | PASS, M1 to M9 |
| ruff; mypy for linux, win32 and darwin | clean; 669 files on linux and darwin; on win32 669 files with one finding, corrected and checked again on the three new files |
| `codehealth diff --base 2b581bf4e` | PASS, debt 19.30 to 17.90, 0 failures |
| `child.py`, `child_cont.py`, `reactor-env.lock`, variants, stored results | no diff against either parent |
| v4's fingerprint in the user's environment | `00c7ca35...`, as before: no Linux experiment key moves |

**FINDING X07B-9-10: an environment verifies only for the variant that built it.** v1 to v4 share one environment id, but its manifest names the builder. This order built with v4, the test asks for v1: `variant_id` is the one difference. So `env verify --variant` with another variant of the same environment
exits 1 although that variant runs in it. The job builds and verifies with v4. Older than this order; test and `env.py` not changed.

**The first dispatch** (after a push of this branch; the orchestrator's):

`gh workflow run ci.yml --ref wp/X07b-WIN -f reactor=windows`

Estimate, not measured: 25 to 45 minutes, by the runner's speed at the ten points. Artifact `reactor-Windows-X64`: `reactor-platform-windows-x86_64.json`, `probe.json`, the K records. The step "The gates ..." prints everything at once.

| Outcome | Meaning |
| --- | --- |
| all steps green | every gate is met there. The design lane judges the record; then the next order commits it, lifts the refusal and removes `NEEDS_EXTERNAL_CHILD` |
| `build` red, `one_by_one` present | an install fault; each pin that fails is named. A pin without a wheel is a finding: the lock may not change here (stop) |
| `build` red without it | clone, export, rename or read-only bits: the last command, or the traceback, names it; `hashes_differ` tells line ends from the rest |
| `build` green, `probe` red | a DLL or module is missing (`vcomp140.dll`, X07B-8-4); the library is named. No new dependency without the design lane |
| `handshakes` red, `probe` green | the child's own check or the bootstrap: status, message, stderr. Two fingerprints: `differs_from_the_first_at` names the fields. One slower than 60 s misses E2 |
| `verify-after` red, `verify-before` green | the runs wrote into the environment (bytecode, section 4) |
| R1 or R4 red | the solve took another way there: design lane |
| R2 red | not deterministic on one machine: design lane |
| R3 above 1e-6 | a miss; the band is not widened, Windows stays refused. Above 1e-7 anywhere reopens R-1345 |
| a step stopped at its limit | what had ended is in the record; the rest is `null`, not met |
| K red | a regression since run 51950670749, or the merge |

**Not known after this order:** anything on Windows, macOS or aarch64; the time there; whether the runner's `LongPathsEnabled` hides a path over 260 characters (the record holds the setting and the length for a long user name).

## X07B-9b: the platform records committed, the refusal on Windows lifted (2026-12-28; R-1440)

Both dispatches ran at a0843ec40 and were green in every step: 52209884939 (Windows), 52212487652 (all three). The orchestrator judged them; the verdict stands here, the records keep `judged: false`, as the script writes them. The records of the second dispatch are committed
unchanged (the SHA-256 of the committed blob equals that of the artifact); the form check reads four and passes.

| Record | Dispatch | SHA-256 |
| --- | --- | --- |
| `reactor-platform-linux-aarch64.json` | 52212487652 | `2923182143532a912d9ce47fe64304010dcb54a843f73c2ce200fb0badfbd1a8` |
| `reactor-platform-macos-arm64.json` | 52212487652 | `71e9bdf580fa7c1e33dbfc5fdff4edae09254ee346a009ef0eae027a08cc133f` |
| `reactor-platform-windows-x86_64.json` | 52212487652 | `cbb26a7461a5a5c9656c1e0614ff61dd0ce9f251858c8efe443ed1dbaa6997ff` |
| the first Windows run, not committed | 52209884939 | `eeda5c7b9a2a9f5de66c54b35ca698471b4a27e3197f42ffaf702a9e096bd9f7` |

R3, largest relative difference from the stored Linux x86-64 record per point (bound 1e-6):

| Point | Windows, first run | Windows, second run | aarch64 | macOS |
| --- | --- | --- | --- | --- |
| direct nominal, and with the backflow switch | 9.7e-9 | 9.6e-9 | 1.4e-8 | 1.4e-8 |
| direct S2, `dt_init` 1e-1 | 4.0e-11 | 1.4e-8 | 9.6e-9 | 1.5e-8 |
| 653.15 K | 1.9e-10 | 1.0e-8 | 9.9e-9 | 1.5e-8 |
| 673.15 K, and both repeats | 5.3e-9 | 1.0e-8 | 1.9e-8 | 4.5e-10 |
| 693.15 K | 9.5e-9 | 1.5e-8 | 9.5e-9 | 1.7e-8 |
| `i28` | 2.6e-8 | 1.7e-10 | 8.8e-9 | 1.1e-11 |
| `i14` | 7.8e-9 | 7.7e-9 | 1.3e-8 | 4.6e-9 |
| largest | 2.6e-8 | 1.5e-8 | 1.9e-8 | 1.7e-8 |

**FINDING X07B-9b-1: the two Windows runs were on two processors.** No point has equal bits between them. Same image (`win25-vs2026`, 20261213.340.1), AMD family 25, model 1 and model 17. The fingerprints differ (`8bcf13f2...`, `31d2377a...`), only in
`cpu_model`, `OFS_CPU_FEATURES` and `PROCESSOR_IDENTIFIER`: so the experiment keys differ too, and neither machine would have been given the other's cached result. That the processor causes the other bits is likely, not shown. The profile promises repeatability on one machine only (the launcher's docstring).

**The four skipped kill-chain tests on Windows.** They put a fake job under the launcher to judge its Windows path on POSIX.

| Skipped | What ran on Windows with the real job, 3 times in each dispatch | Gate |
| --- | --- | --- |
| `test_the_bootstrap_runs_the_child_unchanged` | `test_k1_numpy_imports_while_the_lifeline_reads` (20 of 20, slowest 0.44 s in the first module run) and `test_the_handshake_reports_the_scrubbed_environment` (the child's and the bootstrap's hashes, the variables). The literal `-I -B -X utf8` is asserted off Windows only | K1 |
| `test_the_bootstraps_lifeline_exits_70` | `test_k4_without_a_job_the_lifeline_ends_the_child` (0.005 s), under the bootstrap, from a venv | K4 |
| `test_a_timeout_ends_the_job_without_a_grace` | `test_g3b_*`, `test_g3c_*`, `test_k2_*` (exit code 137; `test_g3c` 0.011 and 0.012 s after the deadline). `test_g3c`'s bound of 2.5 s would have let a grace step of 2 s pass: on Windows it is 2.0 s now | K2 |
| `test_a_child_without_its_job_is_killed_unless_it_has_ended` | **none** | none |

**FINDING X07B-9b-2: the last one had no partner.** What the launcher does when Windows refuses the job was judged only with a POSIX child. It needs no new mechanism, so the test now runs everywhere: the refusal while the child runs is injected; for a child that has ended the real `child_job` is asked. Three stay skipped. Not run on Windows yet.

**The refusal.** `launcher.REGISTERED_PLATFORM_IDS` is the one definition: the four platforms on which K1 to K5 passed. A test holds it equal to the set of committed records. A Windows outside it (ARM64 has no platform id) is refused before spawn, `environment_unavailable` with `external_execution_unsupported_platform`,
as before; the message now names the machine. Another Linux or macOS stays best effort. `test_only_an_unregistered_windows_is_refused` plants Windows ARM64, Windows x86-64 and macOS x86-64. `allow_unregistered` is gone. X07B-9-1's replacement of `backends.launch` stays, for the time bound and the record.

**Searched for other refusals:** in `src/`: `is_windows`, `sys.platform`, `os.name`, `platform_id`, `windows` (any case), `UNSUPPORTED_PLATFORM`; in `src`, `tests`, `web`, `scripts`, `docs-site`, `benchmarks` and the documents: "refuses Windows", "best effort", "external child"; in `tests/`: `skipif` with `win32` or `WINDOWS`. **Found in code:** the launcher's refusal only; `env build`, the backends,
the capability list and the jobs have none. **Found in text, left for X07B-10:** `messages/catalogue/limitations.yaml:427` (from `support_envelope.yaml:1029`; also its lines 382 and 404), `docs-site/getting-started/install.md:86` and `:116`, `docs-site/messages/limitations.md:907` ("measured on Linux x86-64 only"), ADR 0033 line 43. No served text and no pin moved here.

**`NEEDS_EXTERNAL_CHILD` is gone** (18, 8 and 10 tests, each read). Repaired, all in `tests/test_m02_experiments.py`: `test_g4d` and the cancel test read a signal (Windows: the abort's code, 3 or 0xC0000409; 137); `test_r251_an_exception_*` read LF line ends.

**FINDING X07B-9b-3: `traceback_sha256` is not the hash of the stderr file on Windows.** The child hashes the traceback's text; its stream writes CRLF there, so the stored log has other bytes than the hash. Read in `child.py` (lines 233 and 709), not measured. `child.py` may not change. The attempt's `stderr_sha256` is taken from the file and is right. For the review: a sentence in the documents, or nothing.

**What differs from a0843ec40 under `src/` and `benchmarks/m02/`:**

| File | Change | Read by a gate of the dispatches |
| --- | --- | --- |
| `src/openflowsheet/adapters/external/launcher.py` | the condition of the refusal, its message, one argument fewer, docstrings | yes: K1 to K5, E2, R1 to R4 start their child through it |
| `src/openflowsheet/application/jobs/worker.py` | the test hook's argument dropped | yes: K3 |
| `benchmarks/m02/reactor_platform.py` | the argument dropped, docstring | yes: E1, E2, R1 to R4 run in it |
| `benchmarks/m02/reactor-platform-{linux-aarch64,macos-arm64,windows-x86_64}.json` | new | no: they are its output |

Outside these: `tests/test_m02_kill_chain.py` and `tests/support/bare_launcher.py` (K1 to K5), a comment in `ci.yml`. `child.py`, `child_cont.py`, `windows_child.py`, `child_process.py`, the lock, the variants and the stored results have no diff. On Linux x86-64 the child's command, its variables, the synthetic child's fingerprint
and v4's (`00c7ca35...`) were computed with the code of a0843ec40 and with this one: equal bytes.

**What to expect on Windows, where nothing of this order has run.** First, by likelihood: the cancel test (its 1.5 s must hold a handshake and the start of the evaluation; a slow runner fails it before the request exists); `test_g4d` if the abort's code is a third one; `test_a_child_without_its_job_*`.

**MEASURED X07B-9b: acceptance.**

| Check | Result |
| --- | --- |
| the brief's test files and `test_x02_wo4_external`, one process each | 108 files, 3881 passed, 29 skipped; none red. `test_m02_pymrm_env.py` has only deselected tests (exit 5); with `-m pymrm`: 1 passed, 1 skipped |
| the six changed test files in `default-venv` | exit 0 each, 140 passed |
| ruff check and format; mypy for linux, win32 and darwin | clean; 669 files each |
| `generator_checks.py --affected a0843ec40` | 29 pass, 1 fail of 30: `wo_ledger`, three merges of SCALE-B without a row (15df50b4, 1e612054, 724fa3a1), none in this branch's history |
| `corpus_identity.py --check` | PASS, M1 to M9 |
| `codehealth diff --base a0843ec40` | PASS, debt 11.00 to 10.20, 0 failures |

**Not verified:** anything of this order on Windows, macOS or aarch64; the refusal on a real Windows ARM64.

## X07B-10: the documents, the envelope and the evidence of the reactor on every platform (2026-12-28; R-1442)

No program code changed. `main` (5004e8157) was merged first. Claims come from the design note's section 5, ADR 0033 Amendment 1 and parts X07B-9 and X07B-9b.

**Moved.** Envelope: the `platforms` and `external_execution` axes, L15, L44 (with its two evidence documents). Install page: the Windows and macOS bullets and a new section "The C1 reactor's environment". ADR 0033: one line under D2 pointing to Amendment 1; the accepted sentence is
not edited. The design note's status line. Changelog, unreleased. Generated: `limitations.yaml`, `limitations.md`, `support-matrix.md`. Pins: the two `message_entry` fixtures (the catalogue hash, because L15 and L44 changed). No served digest moved, so `scripts/m07a_rc.py` has no new link.
The evidence manifest `evidence/X07b/6034e8cb5.../manifest.json` (`tested`, 21 checks, 8 limitations), its 8 harvest rows, `HARVEST_SIZE` (159, 1544, 211).

**DECISION X07B-10-1: L44 also states findings X07B-9-8, 9-10 and 9b-3.** The harvest rule makes a limitation that a user can reach an E item, and an E item's row must say it. Alternative: a sentence nowhere, classified P, which the rule forbids. Reversible by reverting e5185ea54 and its copies.
**DECISION X07B-10-2: the install page names variant v4** for `env build` and `verify`, the one the CI job builds; `verify` with another variant fails (X07B-9-10).

**Searched** (`grep -rniE`): "refused (on|before)", "refuses windows", "windows is refused", "Linux x86-64 only", "x86-64 only", "measured on x86", "best effort" in `docs-site/`, `docs/support-matrix.md`, `README.md`, `messages/catalogue/`, `CHANGELOG.md` (unreleased), the envelope, `docs/roadmap/`,
and "refused|best.effort|aarch64|x86|windows" lines there that also name the reactor or an external model. **Left, with the reason:** the trust-region study and the `nlp` text on Linux x86-64 (another solver, unchanged); "the coupled C1 loop ... on Linux x86-64 only" (install page, L44: true);
harvest notes in the envelope (history of old manifests); released changelog versions; `docs/X07a_DECISIONS.md`'s platform-limit table (X07B-7 and 9b had already marked its reactor rows lifted); README's platform sentences (no reactor refusal there); the M02 design note and
`NEW_HOST_SETUP.md` (no claim of a refusal found by these words); `docs/roadmap/` (no current claim about the reactor's platforms).
**Not built:** the documentation site (`mkdocs` is not in `.venv`).

**MEASURED X07B-10-3: acceptance, Linux x86-64.**

| Check | Result |
| --- | --- |
| the brief's test files and the suites that name a changed file, 115 files, one process each | 114 exit 0; `test_t07_w5e_application_results.py` 1 failed (the catalogue hash in two fixtures), 61 passed after they were generated again. Run at 15f617b0b; after L44's sentence and the manifest, the harvest, envelope, manifest and message suites again, exit 0 each |
| `generator_checks.py --affected 5004e8157` | 115 PASS, 0 FAIL, 9 UNMET (no W27 archive, cantera, chemicals, iapws or nlp environment here); `wo_ledger` green |
| `corpus_identity.py --check`, `registry_builtin.py --check` | PASS, M1 to M9; clean |
| ruff check and format; mypy | clean; 670 files |
| documentation build | not run, `mkdocs` is not installed |

**Not verified:** anything on Windows, macOS or aarch64 in this order; the documentation build; the install commands on a user's machine (the job `reactor` runs them on runners).

## X07B-20: the repairs of the review of X07b-WIN (2026-12-28; R-1444)

Review `docs/reviews/LINE08-X07b-win-review.md`; brief `docs/briefs/LINE08-X07B-20.md`. M1 is the orchestrator's.

**S1.** `env.verify` compares every installed file with the SHA-256 in its distribution's `RECORD`, one difference line with the number of files and the first one. `Distribution.files` is not used (Python 3.12 and later leave missing files out of it); the rows of `RECORD` are read. `verify` is called by `build`, by the command line (the job `reactor`, `release_rc_local.py` step 12) and by `m07_journey.reactor_available`; no experiment job and no handshake calls it.
**DECISION X07B-20-1: a distribution with no `RECORD` is a difference.** Without it, deleting a `RECORD` would hide its files. Alternative: skip it. Reversible by the two lines in `_changed_files`.

**MEASURED X07B-20-2 (Linux x86-64, a copy of the user's environment, deleted afterwards).** 17,599 files with a hash, 7,541 without, none differ in the sound copy. `verify` 0.6 s before the change, 1.8 s after. With `pymrm/convect.py`'s `upwind` returning 5% of `minmod`: `installed files: 1 not as in RECORD, the first pymrm/convect.py (changed)`, exit 1; the handshake's fingerprint and the experiment key did not move and T_out went from 757.3353131 to 757.3892849 K (as in the review). Before and after `env.py` changed: fingerprint `5def0287...` at this copy's root, which is `1d6be1c083bb...` with the review's root written into the allowlist, and experiment key `ca4b0a6c...`, both equal.
**Control:** the call taken out of `verify` turns "one byte changed" and "one file missing" red.

**S2, N3.** Controls: the Windows record with E1, R1 and R3 false (gates recomputed) fails `test_a_record_is_a_measurement_of_the_registered_variant`; `relative` without the temperature fails the row "a T_out 2e-6 away".

**S6.** What each test still catches: `g3d` a kill before the grace (planted: red) or later than it plus 1 s; the cancel test a cancel that the run does not observe or that ends the attempt otherwise; `k2` an interpreter that outlives the 1 s timeout (planted, on a prompt and on a 1.1 s late start: red) and a wall time past 3.5 s; `g3f` no self-deadline or an early one; `g3c` two graces (planted: 4.00 s, red).
**DECISION X07B-20-3: K2's gate stays at 1.0 s and 1.0 to 3.5 s; only a child that had not written its pid gets a second launch with 5.0 s** and the same margin, to look for its interpreter. The review's form (5.0 s for all) would have replaced what the job `reactor` reads as K2. Reversible by reverting the S6 commit's `test_k2` part.
**FINDING X07B-20-4: `test_g3c_*` can still fail for time alone.** A child that starts 1.1 s late (planted) takes the TERM before it has set SIGTERM to be ignored and dies by signal 15, not 9. The review's form changes only the upper bound; its timeout of 1.0 s was not changed here.
**DECISION X07B-20-5 (orchestrator, closes 20-4): `test_g3c_*` gives the child 5.0 s before the TERM** and measures the grace from there, as before; `test_g3b_*` keeps the timeout of 1.0 s. Controls on copies: a child 1.1 s late passes; two graces fail (4.005 s against 3.5 s). Alternative: keep 1.0 s and accept a red leg on a slow runner. Reversible by reverting this commit.

**N1.** The test takes floats as long as a repr gets and a start hash. **Question 5.** On Windows the test asserts CRLF in the raw stderr file; not run on Windows yet, so L44 keeps "read in the code, not measured".
**N6** (an environment built with `--allow-python-mismatch` verifies) is not repaired: older than this package.
**The manifest.** Limitation X07B-9-8 is rewritten to what remains (same count, so `HARVEST_SIZE` does not move); the limitation on what changed since the gates names `env.py`. Run ids and hashes are left for the last dispatch.

**The last dispatch (M1; the orchestrator, 2026-12-28): run 52304169727, `reactor=all` at 0ae5aefe8**, the head with X07B-20 and main cc3200298, green in every step. The gates, judged on the records:

| Gate | aarch64 | macOS arm64 | Windows x86-64 |
| --- | --- | --- | --- |
| kill-chain module, three times | 26 passed each | 26 passed each | 23 passed, 3 skipped each; K1 20 of 20, slowest 0.448 s; K2 at most 1.032 s; K3 0.550 s; none alive |
| E1, with `env verify` on every file, before and after | met | met | met |
| E2, 20 handshakes, slowest | 1.72 s | 4.38 s | 2.16 s |
| R1, R2, R4 | met | met | met |
| R3, largest difference (bound 1e-6) | 1.9e-8 | 1.7e-8 | 1.5e-8 |

The ten tube outlets are bit-equal to those of run 52212487652 on each platform: X07B-9b, X07B-20 and main moved no result. Windows ran on an Intel processor (family 6, model 207) this time and gave the bits of the AMD model 17, under another fingerprint; so of three processors only the AMD model 1 gave other bits.
The three records are replaced (SHA-256 in the manifest, which cites this run); those of the table in part X07B-9b are in the history at dc174ec63. L44 names 0ae5aefe8 and the largest difference there. The commits after it change records, texts and pins only.

## Part CI-SPLIT (LINE08; `docs/briefs/LINE08-CI-SPLIT.md`)

**Built (372f1ff50).** `tests/ci_parts.py`, installed from `tests/conftest.py`: `OPENFLOWSHEET_TEST_PART` = `1/2` or
`2/2`; any other value, the empty string included, is a usage error; unset, nothing is registered. Table: 50 files of
60 s or more, from the junit of run 52163123606. By that junit the parts take 126.5 and 122.0 min of test time (4
testcases not mapped to a file). The variable is removed from the environment once read (xdist excepted), so a test
that starts its own pytest is not halved. `ci.yml` is unchanged, so CI still runs the whole suite in one Windows job;
an empty value being an error, a workflow must export the variable only where a part is meant.

**Stopped at `ci.yml` (the brief's stop).** `scripts/release_rc.py junit-cases` downloads `junit-Windows-X64` and reads
its `pytest.xml`, for the rc items F2-THREE-OS (`release/lines/0.6.json`, `0.7.json`) and L07-TURBINE (`0.7.json`).
Two Windows uploads under different names would make it report the leg absent. No reader of the job name
`check (windows-latest)` was found (`release_rc.LEGS` holds the two Linux legs). Proposal, not built: the parts upload
`junit-part-Windows-X64-1` and `-2`, and a job `junit-windows` (`needs: check`) joins the two `pytest.xml` under one
`<testsuites>`, takes `node.xml` from part 1 and uploads `junit-Windows-X64`; the readers stay as they are. The other
way is to teach `junit-cases` two artifacts per leg. Test (e) comes with the workflow.

**Test note.** Some parameter ids hold an object's address (`tests/test_t07_w2d_noncanonical.py`), so the id lists are
compared with addresses removed.

**Linux legs, not split.** It would need the same joining step for `junit-x86_64` and `junit-aarch64`, which step 1
reads and hashes, and a `release_rc.py` that reads each leg's log from two jobs (`s1.check.<arch>` looks up one job by
name). Estimate only: the jobs of run 52163123606 took 202 min (x86-64) and 199 min (aarch64), so about 100 to 110 min
per part; TX's 28 test files have no measured time here and are not in that figure.

**The workflow (the orchestrator, 2026-12-28; the stop above ruled).** The proposal is taken, with the joining in the existing
job `identity` in place of a new one: it already waits for `check`, and no list of jobs changes. The matrix of `check` has
Windows twice, `check (windows-latest, 1/2)` and `check (windows-latest, 2/2)`; the names of the other three legs are as
before. Both parts run `scripts/check.sh` whole but for pytest's selection (ruff, mypy and node's tests twice, a few
minutes); the steps after it run in part 1 only. The parts upload `junit-part-Windows-X64-1` and `-2`;
`scripts/ci_join_junit.py` puts them under `junit-Windows-X64` and fails when a part is missing, is empty, or has a case
of the other. `release_rc.py` is unchanged. Tried on the junit of run 52163123606: halved by the rule and joined, its
28376 cases are the same. Test (e) fails when part 2 is dropped, when part 1 stands twice, and when Windows also runs
whole. `tests/test_rel_ci_release_rc.py` states the new matrix and uploads.

**The first run on CI (52235744299, efa67944a; 2026-12-28), red, and what it showed.** Two Windows parts of 158 and 162 min (limit 300). No test in both parts, none missing: 28400 cases, 4 of them
files skipped at collection that both parts report, so 28396, the number of the macOS leg. Four faults, none of the selection: (1) `test_ci_parts.py` found `ci_join_junit` only when another test had put `scripts` on the
path; (2) `test_k05_replay.py` read the matrix without its `include`; (3) Windows prints addresses in capitals, which the comparison of collected names did not take out; (4) the join took the 4 files for an overlap and would have failed:
such a file is now kept once, a test in two parts still fails. The join was tried on the two real parts of this run: 28396 cases.

## Part CI-SPLIT-2 (LINE08; `docs/briefs/LINE08-CI-SPLIT-2.md`)

**Runner.** GitHub's table for standard runners in public repositories: `ubuntu-latest` and `ubuntu-24.04-arm` have 4 vCPU and
16 GB. The job prints `nproc` and `free -m` from now on.

**Built.** `check.sh` with `OPENFLOWSHEET_TEST_PARALLEL=1` runs `scripts/ci_parallel_tests.py`: both parts at once, own basetemp,
cache and log, logs printed afterwards, the sums last (`deselected` left out), junit joined by `ci_join_junit.joined`. DECISION
CI-SPLIT-2-ARM: the switch is on for both Linux legs; it costs only the condition (same 4 vCPU). Reversible by that condition.

**Shared between the two processes: nothing found that needs grouping**, so `ci_parts.ONE_PART` is empty. Looked for: fixed ports
(8765, 9000 appear only in calls that do not bind; the servers are patched or refused), `/tmp` names (`corpus-identity.log`,
`zero-flow-coverage.log` are script defaults no test writes), home and environment store (tests read it or point it at
`tmp_path`), writes into the tree (none), locks (all under `tmp_path`), the browser (one test file, own profile). Wall-time bounds
(`test_t07_conformance`, `test_s11_gp_solve`, `test_f3_operations`, `test_f3_store`, `test_rel_wheel_f1_f3`) share only the CPU.

**Trial on TR09** (109 files, 1314 s wall, peak summed RSS 2.34 GiB): both parts exit 0, 4048 passed, 55 skipped. Against CI run
52308766097 (x86-64), 4087 common ids: six `test_f0_diff` tests pass here and skip on CI (`--diff` runs on ref-x86-64 only);
16 ids only here (15 of the new test file, 1 whose name holds an address, as the 1 only on CI). Nothing written into the tree,
`/tmp/corpus-identity.log` untouched. Log `~/.cache/line07/cisplit2/trial.log`.

**Estimate.** Halves of that junit by file: x86-64 5885 s and 5874 s, aarch64 5905 s and 5932 s; the job about 103 min on each
(5 min outside pytest), about 140 min on a runner as slow as run 52293195388's (273 min), before any slowdown from two processes
on 4 vCPU, which is not measured. A job ended by its time limit prints no test log, since the logs are printed at the end;
every 10 min it prints the last line of each part's log (orchestrator, in the judgment).
