# LINE07-X08-WO5 (W2): the X08 review's fix round (F-1 must-fix; F-2, F-3, F-5, F-6, F-7)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it
first). **Never use `git stash`.** Cap about 150k context: at the cap commit what is complete, log where you stopped,
report.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, base 39955c3f (tree clean).
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, cwd the worktree.
Commits `X08-WO5: ...`, named paths only, no push. Log each step and any DECISION in `docs/F6_DECISIONS.md` under a
new section `## X08-WO5 (the X08 review's fix round), 2026-12-11 (base 39955c3f)`.

## Binding (read these lines only)

The review `docs/reviews/X08-review.md` lines 23-84 (F-1 to F-9; you do F-1, F-2, F-3, F-5, F-6, F-7; not F-4, F-8,
F-9). Batch ruling 12: `/home/eajfpeters/Code/OpenFlowsheet/docs/derivations/F6-X08-batch-rulings.md` §12 (`grep -n
'^## 12'`). The sheet `docs/derivations/F6-std-seed.md` lines 200-203 (§4.8, "under `single` no character test").

## Task

1. **F-1.** `src/openflowsheet/verify/v2_certificate.py:890-951`: when the method's `description.fluid_model` is
   `single`, the row `phase_admissibility.<unit>.inlet` is `not_applicable` with a reason naming sheet §4.8; `split`
   keeps today's test. Tests (one per branch, in `tests/f6/`, a new file or the file that tests this row today): `split`
   LIQUID at a turbine inlet fails; `single` gives `not_applicable`; `split` without the phase passes. Report the
   inlet character (labels and the root character if the run records it) of the three `cubic.pr-v1` machine cases
   (turbine, compressor, pump), which is sheet open question F6S-Q4's fact. **Any coverage case whose status changes
   from VERIFIED is a STOP.**
2. **F-2.** `tests/f6/test_reactivation.py:374`: replace the strict xfail by assertions of the measured path (released
   by the turbine's `t_seed` at attempt 1's restart, CONVERGED in 3 attempts, count 0; X08-R1's numbers in
   `docs/F6_DECISIONS.md`, `grep -n 'X08-R1'`); a comment cites `tests/f6/test_reactivation_probes.py` C2 for the
   refusal. Remove the manifest's limitations[11] entry from `evidence/X08/829d1741.../manifest.json` and change
   "Strict xfail k of 7" to "of 6" in the others; edit nothing else in the manifest.
3. **F-3.** `tests/f4/test_q9_route.py`: delete the two `isinstance(..., Coded)` -> `pytest.xfail(...)` escapes and the
   `TODAY` / `CLOSES` constants they use (only if nothing else uses them).
4. **F-5.** `src/openflowsheet/phase/multiphase.py:384-386` docstring: "within 2τ r_p" instead of "≤ τ r_p", and one
   sentence that the gate 3(π+S)εr is empirical (X08-WO2c2: max 2.26, 0 exceptions in 62412 calls). No code change.
5. **F-6.** `tests/x08/test_decanter.py:219-221`: also assert τ_E against an independent value: compute it from the case data by the
   ADR 0007 D2.4 formula if a helper outside the certificate exists, else pin the measured double (X08-WO2b logged
   0.03513 W; read the exact double from one run, rel 1e-12) with a comment naming its source.
6. **F-7.** One docstring sentence each in `methods/delegated_face.py` (`DelegatedFace.refusals`) and the module
   holding `MaterialModel._tracked`: mutable per-run state on a cached object, sound single-threaded, not safe for
   concurrent solves.

## Acceptance (judged on these alone)

- **C1.** F-1's three tests pass; `python scripts/coverage_matrix.py --check` gives the same counts as at 359cccf6
  (admitted 53, VERIFIED 50, exactly the three pr-c1 misses, exit 1 for those alone) and no case changes status;
  `compiler_sha256` unchanged (cfbfa5a5).
- **C2.** `pytest -q tests/f6 tests/f4/test_q9_route.py tests/x08 tests/f5` : 0 failed; xfailed count one less than
  at base in the files touched (F-2).
- **C3.** Surface and identity: `pytest -q tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py
  tests/test_evidence_manifests.py` 0 failed; `python scripts/corpus_identity.py --check` PASS; ruff clean on the
  touched files. Long pytest runs go through
  `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-wo5-<k> <command>` (log in a file).
- A miss is a STOP: commit what is complete, log where you stopped, report.

## Report (150 to 250 words)

Commits; C1-C3 with numbers; the three inlet characters (F-1); anything kept or dropped; tokens used.
