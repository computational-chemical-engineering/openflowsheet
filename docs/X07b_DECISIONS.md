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
