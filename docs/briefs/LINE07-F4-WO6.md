# LINE07-F4-WO6: F4's close-out: merge F5's head in, re-pin, take F4's manifest, preflight

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first:
Pre-1.0 policy, Code health, Before any push, Host runs, "Evidence manifest and the harvest"). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f4wo4b`, branch `wp/F4-WO4b`, from 9587b97d (the branch's head). No push. **Never use `git stash`.**
Commit named paths only, trailers `Co-Authored-By: Claude Sonnet 5.6 (your own model's name if it differs) <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log in `docs/F4_DECISIONS.md` (new section "F4-WO6" at the end). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`. Temporary files only in `~/.cache/line07/f4wo6/`. Several agents work at the same time, each in its own
worktree: touch no other worktree.

**Hard budget 110k context.** Read by function or section with `sed -n`/`grep -n`, never a whole large file or log. Commit at each step.
Before the wide run, run only the test files you touch, one process.

**The model is F5's close-out:** `docs/briefs/LINE07-F5-MM.md` (main checkout) and section "F5-MM" of `docs/F5_DECISIONS.md`, which the merge brings in.

**Part 1, the merge.** `git merge --no-ff c6ea558f` (F5's head, main c7d43871 included; it is in CI and becomes main; merge exactly this commit).
Conflicts: `docs/adr/0063-F4-property-methods.md` (keep every amendment of both sides), `tests/f6/test_structure_v2.py`,
`tests/fixtures/registry/builtin-sha256.txt` (re-emitted by its generator, never by hand), the two T07 `message_entry` fixtures (merged catalogue's
sha), `tests/test_perf2_reconstruct.py` (both `*_MOVED` tables kept, plus one for this merge). **Every re-pin once, with both causes and the proof
that only the digest moved** (old digest forced, the old pins pass; F0 has no moved case). A value, x, check or outcome that moves is a STOP.
Check too that every place which builds a `V2Evidence` (F5's tests included) hands over F4-FIX's `property_methods` and `connections`.

**Part 2, the manifest** `evidence/F4/<full SHA of the merged code head>/manifest.json`, `status: tested`, exits E-F4-1 to E-F4-8, each with its own
evidence (test path or an earlier manifest by path); cc827962's manifest is the start and stays in place as it is.
- E-F4-1, -3: slice and X08 manifests; E-F4-2: met with limitations; E-F4-4: Q1.A1's evidence named by test path (the review did not find it by
  name in `tests/f5` or F5's manifests: search `Q1.A1`, `q1_a1`, IAPWS-95 through the thermo face; if there is none, E-F4-4 is `fail` and you
  report it, you do not build a test), Q1.A2, Q1.A6 by `tests/f4/test_bnd_boundary.py` (M-1's native h_res, the mutation control, the
  pairs `m01` 0.22948 K and `s07` -2.75e-11 K); E-F4-5: slice and F6 manifests; E-F4-6: `species_basis_incompatible` at module level only;
  E-F4-7: X08 manifest; E-F4-8: name the run-level test in `tests/f6`.
- Limitations, one line each: every one in ruling 7 of `docs/reviews/F4-review.md`, corrected for F4-FIX (the registered pairs are added; a wrong
  assignment now fails the certificate); a wrong reference state of a method is not detected by a run (ADR 0063 F4R-4, 0.8).
- `review`: reviewer ran, M-1 to M-3 fixed in F4-FIX; pending the human sign-off, never `reviewed`. Runs: F4-FIX's wide run at ef8fa2c3 (236
  files, 5428 passed, 37 skipped, 18 xfailed, 0 failed, F0 PASS) and yours. No CI yet. Harvest rows, `HARVEST_SIZE` and the support matrix in the
  same commit, by their generators.

**Part 3, preflight:** `scripts/registry_builtin.py --check`, `scripts/msg_catalogue.py check`, `scripts/doc_pages.py --check`,
`scripts/coverage_matrix.py --check`, `tests/test_f1_builtin_identity.py`, whole-tree `ruff check .` and `ruff format --check .`, mypy as
`scripts/check.sh` calls it, `scripts/corpus_identity.py --check`. Then one wide run at the final code head, in the background:
`~/.cache/line07/wide.sh f4wo6-wide tests/f4 tests/f5 tests/f6 tests/w3 tests/x08 tests/x11 tests/x17` (each that exists) with
`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_*.py tests/test_f2*.py tests/test_f8_*.py tests/test_msg_*.py
tests/test_package_imports.py tests/test_f1_builtin_identity.py tests/test_perf2_reconstruct.py` and the evidence-manifest tests. Do not poll it.
`tests/x11/test_x11_fit.py::test_x11_a_10000_point_fit_within_two_seconds` can miss its 2.0 s under load: if it alone fails, run it 3 times alone
and report all times.

**Acceptance (judged on this alone):** (1) the merge in; `git diff c6ea558f...HEAD --stat -- src` lists F4's files only; (2) every pin moved, old ->
new, both causes, proof; (3) the manifest validates, E-F4-1 to -8 present, with the evidence above; (4) preflight clean, wide run with 0 failed, F0
PASS. Name every failing test id.

**Report (at most 250 words):** head SHA; items 1-4; Q1.A1's evidence; HARVEST_SIZE old -> new.
