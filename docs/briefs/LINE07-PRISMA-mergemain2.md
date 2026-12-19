# LINE07-PRISMA-mergemain2: merge main (X09) into wp/PRISMA, including a code conflict in multiphase.py

Build lane, `opus-engineer` (phase logic, compiler digest, PERF identity). **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/prisma`, branch `wp/PRISMA`, head **e61e4f4b** (merge base with
main: ccaee322). Merge `main` at **19626c66** (wp/X09 merged; it is the only change since ccaee322 apart from docs
logs). No push. **Never use `git stash`.** Commit named paths only (a merge commit, every resolved path staged by
name), trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log choices as `DECISION PRISMA-MM2-n` in
`docs/PRISMA_DECISIONS.md`. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; `-n` up to 6 (pytest-xdist is
not in `.venv`; use a scratch venv as in PRISMA-mergemain if you need it, or run serially). Budget about 150k context.

**Conflicts (`git merge-tree`, 11 files):** CHANGELOG.md, benchmarks/t08/support_envelope.yaml,
docs/adr/0064-F5-phase-equilibrium.md, docs/decision-register.md, docs/support-matrix.md,
**src/openflowsheet/phase/multiphase.py**, tests/f6/test_structure_v2.py, the two message fixtures under
tests/fixtures/schemas/application_results/message_entry/, tests/test_m07a_harvest.py,
tests/test_perf2_reconstruct.py.

**multiphase.py is a code conflict, not text.** Since ccaee322 X09 changed it by +397/-8 (the saturation route,
PBETA at C_active = 1; ADR 0064 Amendment 7, design `docs/design/X09-reactor-start.md`, `docs/X09_DECISIONS.md` on main)
and PrISMa by +93/-29 (the adsorbed phase; PrISMa's ADR 0061 Amendment 2 and `docs/PRISMA_DECISIONS.md`). Resolve so
that each side's behaviour is kept exactly: read both diffs against ccaee322 (`git diff ccaee322 19626c66 --
src/openflowsheet/phase/multiphase.py`, `git diff ccaee322 e61e4f4b -- ...`), take both, and log every hunk where the
two touch the same function as a DECISION with the reason. If the two sides cannot both hold (one changes a branch the
other depends on, a different value or order on a shared path), STOP and report the hunk: that is a design-lane
question, not a choice for this WO.

**Rule: never hand-merge a generated or pinned value.** Text (CHANGELOG, ADR 0064 (X09's Amendment 7 and anything
PrISMa added: keep both, in amendment order), register, support_envelope rows): union, main first. Register: main holds
R-1092..R-1095, R-1121 (X09) besides the earlier ones; PrISMa R-1111..R-1116; no duplicates (grep). Derived: catalogue
sha256 in the two message fixtures from `CATALOGUE.sha256()`; support matrix re-emitted; registry
`scripts/registry_builtin.py` if it moves. **HARVEST_SIZE** = base ccaee322 (134, 1356, 193) + main's delta (+2, +15,
0) + PrISMa's (+1, +9, +1) = expected **(137, 1380, 194)**; confirm by the harvest test, explain any difference before
pinning.

**Identity.** Main's chain now has `X09_MOVED` and `MERGE_X09_MOVED`; PrISMa's has `PRISMA_MOVED` (F1 fbcc545b, F5D
a49b3065, compiler 65cca388). Compute the merged compiler digest, then the PERF count pilot (method as in
PRISMA-mergemain, `docs/PRISMA_DECISIONS.md` PRISMA-MM-n) against **main 19626c66**: every x, value, check, reason,
outcome and Newton counter equal; only wall times, `structural_sha256` and `model_version` digests may differ (the
known `boundary_calls.store` counter of FINDING PRISMA-MM-F1 is reported, not a STOP). Re-pin once with the cause,
both parents' history kept, the chain folded so each key resolves to the merged value.

**Acceptance (judged on this alone):** merge commit with no conflict markers; `tests/prisma` 119 passed (as at
e61e4f4b); **`tests/x09` all pass with the count of main 19626c66** (run it on main's tree first to get the number);
`tests/f5`, `tests/f6` 0 failures (xfails as before); surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py
tests/test_m07a_surface_chain.py tests/test_x06_mcp_http.py`); `tests/test_m07a_harvest.py tests/test_doc_pages.py
tests/test_m02_schemas.py tests/test_m04_study_job.py tests/test_perf2_reconstruct.py tests/test_f1_*.py tests/x11
tests/test_msg_*.py`; `python scripts/corpus_identity.py --check` PASS; `scripts/registry_builtin.py --check` clean;
`scripts/doc_pages.py --check`; support-matrix `--check` 0 problems; whole-tree `ruff check .` and `ruff format
--check .`; codehealth `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main --head
HEAD` line (multiphase.py is a CH07 target: report its score before and after).

**Report (200-300 words):** merge SHA; the multiphase.py resolution hunk by hunk (one line each); other conflicts and
how resolved; compiler digest old -> new with the proof's field counts; MOVED values; HARVEST_SIZE; test counts
(x09 vs main's, prisma); F0; codehealth line; DECISIONs; anything left.
