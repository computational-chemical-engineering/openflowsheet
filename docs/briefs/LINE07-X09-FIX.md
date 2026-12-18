# LINE07-X09-FIX: the reviewer's fix round on wp/X09 (M1 out-of-box saturation exit; S1, S2; notes)

Build lane, `opus-engineer` (phase logic, compiler digest). **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first; the code-health rule and the pre-push lint
rule apply). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x09`, head 9ffba832. No push. **Never use
`git stash`.** Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log each choice as `DECISION X09-FIX-n` in
`docs/X09_DECISIONS.md`. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`,
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`. Budget about 150k context: if you pass 130k, commit what
is complete, write where you stopped in `docs/X09_DECISIONS.md`, and end.

**Read first:** `docs/reviews/X09-review.md` (the whole file, 154 lines: M1, S1, S2, rulings Q2 and Q4, notes N1-N5);
`docs/derivations/X09-registration.md` §4 (the saturation route) and §7 (tolerances, (γ)); ADR 0064 Amendment 7
(64-o: "Discrete results are equal at every measured state"); `src/openflowsheet/phase/multiphase.py:1430-1440`,
`:1790-1940` (`_saturation`, `_one_phase`, `_pure_spec`, `_pure_beta`).

**Task.**
1. **M1 (must-fix).** First write the failing tests in `tests/x09/test_x09_pure.py` (or a new `tests/x09/` file) and
   show they fail at 9ffba832: CH4 PH at 1e5, 5e5 and 1e6 Pa and CH4 PS 2e6 -> 5e5 Pa (inlet vapour at 300 K), route on
   equal to route off within (γ) with every discrete field equal (the reviewer measured route off: vapour, T = 300.0 K;
   PS T = 212.19966933 K); NH3 PH at 10 Pa the same; N2 PBETA at 1e6 Pa is not `saturation_absent`; CH4 PBETA 5e5 Pa
   and NH3 TBETA 170 K end in the core's typed out-of-box `FlashError`, not an untyped "no convergence". Then fix as the
   review states: a collapse strictly inside the box stays `saturation_absent`; a collapse at an untouched box end with
   P < the record's P_c (T < T_c for TBETA) means the saturation lies outside the box: `_pure_spec` takes the one-phase
   leg on the root stable at that end (largest root when T_sat is below the box, smallest when above); `_pure_beta`
   raises `_spec_bracket`'s out-of-box `FlashError`. `docs/derivations/scripts/x09_fl1_probe.py` must still print
   `claims OK`. If the review's prescription contradicts §4 or Amendment 7, STOP and report; do not choose.
2. **S1.** Exit early on a no-saturation case once the box end is classified (one root on the side that rules out
   saturation, or P > P_c(record)·(1 + 1e-2)); inside that margin the bisection stays. Answers unchanged; report the
   evaluation counts before/after for N2 PH 1e6 Pa, Ar PH 4e6 Pa, NH3 PH 1.5e7 Pa.
3. **S2.** Split `_saturation` (three-root step, one-root step) so `multiphase.py`'s debt falls; no numbers move from
   the split itself. Report `codehealth diff --base main --head HEAD` (binary
   `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth`); any remaining rise gets a DECISION with
   the file, the rise, the reason and CH07 as paydown.
4. Ruling Q2: keep `vapour_like`/`liquid_like`; fix only the `flash_face` docstring at `multiphase.py:1436`. Ruling Q4:
   keep `timeout_s` 7560; log the reviewer's note for the next variant (rate over stages of at least 10 pseudo-steps).
5. Notes: N2 (assert the `pure_saturation` record in `tests/x09/test_x09_route.py`), N4
   (`adapters/experiments/backends.py:89` profile name -> `M01-S123C-v2`, only if no digest or record depends on the
   string; else log and leave), N5 (`docs/X09_DECISIONS.md:398` path). N1, N3: answer in the DECISIONs, change only if
   a test shows a wrong result.
6. **Re-pin once**, as one registered re-take in one commit: `COMPILER_SHA256_PIN` (`tests/f6/test_structure_v2.py:210`)
   and the PERF `model_version` pins, with the reason; discrete results equal. A moved served digest or F0 row is a STOP.
7. **Manifest re-take** at the fix head (evidence/X09/<fix sha>/manifest.json, `tested`) with the harvest step of the
   rules file (support_envelope rows, `HARVEST_SIZE`, `docs/support-matrix.md`, the two harvest tests).

**Acceptance (the orchestrator judges on this alone):** the new tests fail at 9ffba832 and pass at the head; `pytest
tests/x09` (was 95 passed) all pass; `tests/f5` (667), `tests/f6` (588 + 1 xfail), the surface suites
(`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`, 2545), `tests/test_f1_builtin_identity.py`,
`tests/test_doc_pages.py tests/test_m02_schemas.py tests/test_m04_study_job.py`; `python scripts/corpus_identity.py
--check` PASS; `python scripts/registry_builtin.py --check` clean; whole-tree `ruff check .` and `ruff format --check .`
clean; `x09_fl1_probe.py` `claims OK`; codehealth summary line with `multiphase.py` below its 9ffba832 debt.

**Report (200-300 words):** head SHA; the M1 table route on/off after the fix; S1 counts; codehealth line; pins moved
(old -> new); the test counts; DECISIONs logged; anything left over.
