# Design ruling W3-CI1-S: three test outcomes that depend on the BLAS kernel (specifier)

Design lane, `specifier`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Report 200-300 words.
Context cap about 150k. Write the ruling as a new section `## 24. W3-CI1-S` at the end of
`docs/derivations/W3-round1-rulings.md` on wp/W3 (worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`,
head 3e103665, clean), one commit, named paths; do not push; change no code or test (that is the build lane's WO,
which your section specifies).

## Question

wp/W3's first CI run (50457875463) is red; the build lane (W3-CI1, log `docs/W3_DECISIONS.md` from line 2851) fixed
A, B, C, D, F1 and stopped on three items whose outcome depends on the OpenBLAS kernel. Reproduction: on this host
(ref-x86-64, OpenBLAS core Haswell) all three pass; with `OPENBLAS_CORETYPE=Sandybridge` or `Prescott` (and on the
macOS CI leg) they fail. Rule on each: what the test must assert on every host, what only on the reference platform
(the F0 pattern: `tests/test_f0_corpus_identity.py`, `reference_platform`; applied to x0/x digests by DECISION
W3-CI1-D, f4f7a9cb), and whether any item shows a solver defect that needs a code work order rather than a test change.
No relaxed check without a stated reason tied to what the assertion is meant to catch.

| Item | Test | Measured |
| --- | --- | --- |
| E | `tests/f6/test_route_derived.py::test_c1_fls_1_t_route_against_run_t` (line 178, tolerance 1e-15) | two routes to one root: 8.88e-16 here, 1.843e-15 on CI ubuntu-latest and default-install, 3.26e-15 with Sandybridge or Prescott |
| F2 | `tests/w3/test_row5_hr.py::test_d4_2_phi_0001_is_unverified_by_conditioning_only` (count of `near_threshold` flags pinned 5) | macOS 6 (extra: `residual.D.fls_energy` = -1.19e-07, 2^-23, inside the near band of threshold 1e-06); Prescott 6; Sandybridge 7 |
| F3 | `tests/w3/test_row5_pb.py::test_r5_a3_pb_b_hint` and `::test_r5_a10_duty_and_valve_enthalpy[PB-B-hint]` | here: CONVERGED in 2 attempts (iterations [1, 2]), VERIFIED; macOS and Prescott: BOUND_BLOCKED after 1 attempt, 1 iteration, FAILED; A10's 2.87e-07 > 1e-12 follows from it |

F3 is the one that matters: a registered row-5 hard case (W3.1b §3 hint start, a two-phase TP state on `s10`) whose
run outcome flips with roundoff. Find the row-5 panel's registered criterion for PB-B hint (rulings sections on row 5,
§18 R5 and the W3.1b spec the test docstring names) and say whether the registration requires this outcome on every
host. If it does, state what the build lane must find (where the first attempt's step meets the bound, why the retry
differs) and the acceptance for a fix; if it does not, state the registered alternative assertion.

## Output

Section 24 with, per item: the ruling, the reason, the exact assertion(s) per host class, and the build-lane work
order (files, acceptance check). One "What this does not establish" paragraph. Report: the three rulings in one line
each, the WO size, the commit.
