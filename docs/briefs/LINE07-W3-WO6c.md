# LINE07-W3-WO6c: the Seider VCM case test, part 1 (the (a) assertions on the public route, and the grader)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head **66f72470**. Environment, parallelism,
`run.sh`, trailers exactly as `/home/eajfpeters/Code/OpenFlowsheet/docs/briefs/LINE07-W3-WO3b.md` paragraph 1 (read that
paragraph only). No push. **Never use `git stash`.** Budget **120k context, strictly** (the last three W3 engineers ran
to 194k-268k): at 90k commit what is complete, write where you stopped under `## W3-WO6c` in `docs/W3_DECISIONS.md`,
end. Do not read solve traces, whole source files or whole logs (`grep -n`, `sed -n` ranges only).

**The task.** Registration `docs/derivations/W3-seider-vcm-registration.md` §14 row 6 (W3-WO6), part 1 of 2. Read
§5, §6, §7, §8, §10 (lines 234-346) and nothing else of it. Write `tests/w3/test_seider_vcm.py` with:
1. A module-scoped fixture that runs the committed case (`benchmarks/w3/changeset.json`, revision `revision.json`,
   built by `scripts/w3/vcm_case.py`) on the **public route** as `tests/x08/test_decanter.py` does (its `public_case`
   fixture, lines 165-218, and its spy on `run_v2_compiled`; read that range only): change set into an empty project,
   the CLI `api` operations, the registered default policy, the bundle written. One solve for the module.
2. One test per (a) assertion on **that run's** state and certificate: VCM.A1 to A12, A14, A15, A16 (A13, A17 are
   part 2; A18 is W3-WO7). Expectations from `benchmarks/w3/reference.json` (`streams`, `duties_W`, `stream13`,
   `margins`), tolerances from §6/§7 exactly. The unit-level tests that already cite VCM ids
   (`test_conversion_reactor.py` A1/A14, `test_w3_heaters.py` A5/A12, `test_w3s1_beta_point.py` A6/A7,
   `test_w3_pr_states.py` A9-A11, `test_w3_records.py` A15) check pieces at the case's states; they are not the case
   run and are not replaced. A15 may call the records check rather than repeat it. A16 records iterations and the
   solve's wall time against §8's budget (300 s; policy caps unchanged, no case override).
3. A grader `scripts/w3/vcm_grade.py` (importable; W3-WO7's ledger will use it): from a run (or a typed refusal) and
   `reference.json`, the §8 outcome `refused | failed | mismatch | verified`, the reason code, `a_failed` and
   `b_mismatch` in §9's ledger-row form. In this part `b_mismatch` and A18 are inputs the grader takes (part 2 fills
   A13; until then the test of the real run asserts the (a) half only, and says so in the module docstring as
   `not_yet_built(W3-WO6d)` per §10). Unit tests of the grader on hand-made inputs, one per outcome, including: a
   typed refusal gives `refused` with its code and no comparison; an (a) miss gives `failed` listing it; no outcome
   is `verified` with an assertion skipped.

**Facts (regression expectations, not gates).** At 66f72470 `scripts/w3/q7_probe.py` gives `P1 PASS P2 PASS P3 PASS P4
met | CONVERGED VERIFIED, attempts 1, iterations [2], wall 24.4 s` (orchestrator rerun); the solve is about 14 s;
n_EDC 134.39773925925928 at streams 7, 15, 16 (A2 expects 134.39773925925926 within 2.016e-7). The probe calls
`route.run_v2_compiled(document, cm._store(), F6_COMPILED_V1)` directly, not the public route: the public route is
this work order's to establish. K03 §5.3 (e) under S4-a′ (`Problem.exact_columns`) is what lets P2/P3 pass; do not
touch `numerics/newton.py`.

**If a (a) assertion misses on the real run:** that is a measured result, not something to fix by loosening. Record
the number, mark the test strict-xfail with reason `W3-WO6c-<n>` naming the cell and the miss, log a FINDING, and
continue with the rest. A miss caused by the route (public vs direct) rather than the physics is a STOP: log it and end.

**Acceptance (judged on this alone):** the new module and the grader tests pass (or strict-xfail as above, each with its
number); the module's wall time stated; suites at 66f72470's counts plus the new tests (f5 689/1s/13x; f6+w3+f1
1043/2x; x09+x08 160; surface 2555/28s); F0 PASS 9/9; `COMPILER_SHA256_PIN` unchanged at 4c026e7a; `registry_builtin`,
`coverage_matrix`, `doc_pages` `--check` clean; whole-tree `ruff check .` and `ruff format --check .`; codehealth
against 66f72470 (no rise outside the two new files; their debt stated). Commit named paths only; DECISIONs in
`docs/W3_DECISIONS.md` under `## W3-WO6c`.

**Report (200-300 words):** head and commits; one line per assertion (A1-A12, A14-A16) with the measured worst value
against its tolerance; the grader's outcome on the real run; module wall time; test counts; codehealth; findings; what
part 2 needs.
