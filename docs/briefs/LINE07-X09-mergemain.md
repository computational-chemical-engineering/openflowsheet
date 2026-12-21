# LINE07-X09-mergemain: merge main (X11, X10G, E0 ...) into wp/X09 by regeneration, with identity proof

Build lane, `opus-engineer` (compiler digest, PERF identity, harvest). **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first: Pre-1.0 policy, Code health, Before any
push, the harvest rule). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x09`, branch `wp/X09`, head
**8f0f01e6**. Merge `main` at **ccaee322** (X11 merged, pushed). No push (the orchestrator pushes). **Never use
`git stash`.** Commit named paths only (a merge commit with every resolved path staged by name), trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log choices as `DECISION X09-MM-n` in `docs/X09_DECISIONS.md`.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1
MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; `-n` up to 6 (another engineer runs on wp/PRISMA). Budget about 150k context.

**Conflicts (`git merge-tree`, 10 files):** CHANGELOG.md, benchmarks/t08/support_envelope.yaml,
docs/decision-register.md, docs/support-matrix.md, src/openflowsheet/messages/catalogue/refusals.yaml,
tests/f6/test_structure_v2.py, two message fixtures under
tests/fixtures/schemas/application_results/message_entry/{invalid/missing_code.json,valid/phase_regime_mismatch.json},
tests/test_m07a_harvest.py; test_perf2_reconstruct.py auto-merges but its MOVED tables need re-taking.

**Rule: never hand-merge a generated or pinned value.** Text (CHANGELOG, decision register, catalogue entries,
support_envelope rows): union, both sides kept, append-only order. Register: X09 holds R-1092..R-1095 and R-1121, main
holds R-1089..R-1091, R-1096..R-1099 (X10G), R-1105..R-1110 (X11); no number may appear twice (check with grep). Derived
values: regenerate. Precedent (X11's merge of main, `docs/LINE07_DECISIONS.md` "2026-12-17 21:15Z"): message-fixture
catalogue sha256 recomputed from the merged catalogue (`CATALOGUE.sha256()`), HARVEST_SIZE as base + both deltas
(X09's own (134, 1361, 193) vs its base; check by running the harvest test), support-matrix re-emitted (`--check` 0
problems), registry `scripts/registry_builtin.py` regenerated if it moves.

**Identity.** Main moved `COMPILER_SHA256_PIN` b85bace6 -> 23b7d596 (X10G, X11) and added `X10G_MOVED`,
`X10GF_MOVED` in `tests/test_perf2_reconstruct.py`; X09 moved it b85bace6 -> 93fb7943 -> 0c8e9186 with `X09_MOVED`
(F1 8e3d6af0, F5D 0a68b70d). The merged tree has a new compiler digest: compute it, then prove with the PERF count pilot
(`benchmarks.perf.run --mode count --pilot`, thread pins 1, method of `docs/PRISMA_DECISIONS.md` "PRISMA-WO2 identity")
that against **main ccaee322** every field is equal except wall times, `structural_sha256` and digests carrying
`model_version`; and that X09's route answers are unchanged (tests/x09 115 passed as at 74ec881e). Re-pin once with
the cause comment (both parents' history kept in the comment block), fold X09_MOVED into the merged chain so each key
resolves to the merged-tree value. A differing x, value, check, reason or outcome is a STOP: report, do not pin.

**Acceptance (judged on this alone):** merge commit on wp/X09 with no conflict markers (`git grep -n '^<<<<<<<'`
empty); `tests/x09` all pass; `tests/f5`, `tests/f6` 0 failures (xfails as before); the surface suites
(`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`); `tests/test_m07a_harvest.py
tests/test_doc_pages.py tests/test_m02_schemas.py tests/test_m04_study_job.py tests/test_perf2_reconstruct.py
tests/test_f1_builtin_identity.py tests/x11 tests/test_msg_*.py`; `python
scripts/corpus_identity.py --check` PASS; `scripts/registry_builtin.py --check` clean; `scripts/doc_pages.py --check`;
support-matrix `--check` 0 problems; whole-tree `ruff check .` and `ruff format --check .`; codehealth
`/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main --head HEAD` line.

**Report (200-300 words):** merge SHA; each conflict and how it was resolved (union or regenerated, by which command);
compiler digest old (both parents) -> new with the proof's field count; MOVED values; test counts; F0; codehealth line;
DECISIONs; anything left.
