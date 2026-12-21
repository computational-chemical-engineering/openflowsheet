# LINE07-PRISMA-mergemain: merge main (X11, X10G, E0 ...) into wp/PRISMA by regeneration, with identity proof

Build lane, `opus-engineer` (compiler digest, PERF identity, harvest, served digests). **Do not spawn sub-agents
yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first: Pre-1.0 policy, Code
health, Before any push, the harvest rule). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/prisma`,
branch `wp/PRISMA`, head **43548594** (merge base with main: 1698d8b9). Merge `main` at **ccaee322** (X11 merged,
pushed; do not merge the later local docs commits). No push (the orchestrator pushes). **Never use `git stash`.**
Commit named paths only (a merge commit with every resolved path staged by name), trailers `Co-Authored-By: Claude
Opus 5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log
choices as `DECISION PRISMA-MM-n` in `docs/PRISMA_DECISIONS.md`. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1
MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; `-n` up to 6 (another engineer runs on wp/W3). Budget about 150k context.

**Conflicts (`git merge-tree`, 17 files):** CHANGELOG.md, benchmarks/t08/support_envelope.yaml,
docs/adr/0061-F3-component-data.md, docs/decision-register.md, docs/support-matrix.md, scripts/m07a_rc.py,
src/openflowsheet/registry/builtin/tables.sha256, tests/f6/test_structure_v2.py,
tests/fixtures/registry/builtin-sha256.txt, two message fixtures under
tests/fixtures/schemas/application_results/message_entry/{invalid/missing_code.json,valid/phase_regime_mismatch.json},
tests/test_m07a_harvest.py, tests/test_m07a_surface_chain.py, tests/test_perf2_reconstruct.py,
tests/test_t07_w5e_application_results.py, tests/test_t08_w2_surface_digest.py, tests/test_x06_mcp_http.py.

**Rule: never hand-merge a generated or pinned value.** Text (CHANGELOG, decision register, ADR 0061, catalogue
entries, support_envelope rows): union, both sides kept, append-only order. Register: PrISMa holds R-1111..R-1116; main
holds R-1089..R-1091, R-1096..R-1099 (X10G), R-1105..R-1110 (X11); no number may appear twice (check with grep).
Derived values: regenerate. Precedents: X11's merge of main (`docs/LINE07_DECISIONS.md` "2026-12-17 21:15Z") and
X09's (`docs/briefs/LINE07-X09-mergemain.md`, its DECISIONs X09-MM-n in `docs/X09_DECISIONS.md` on wp/X09):
message-fixture catalogue sha256 recomputed from the merged catalogue (`CATALOGUE.sha256()`); registry
`scripts/registry_builtin.py` regenerated (tables.sha256 and builtin-sha256.txt are its outputs); support-matrix
re-emitted (`--check` 0 problems). **HARVEST_SIZE** = base + both deltas: base 1698d8b9 (132, 1346, 193), main
(134, 1356, 193), PrISMa (133, 1355, 194), so expected **(135, 1365, 194)**; confirm by running the harvest test, and
if it differs, find why before pinning.

**Surface chain renumber.** X11 put a c_18 link on main; PrISMa's c_18 `without_prisma` becomes **c_19** and every
served digest after it rebases (surface chain, T07 w5e, T08 w2 surface digest, x06 mcp/http). Regenerate each with the
generator the test names; keep main's c_18 exactly as on main (its values must equal ccaee322's).

**Identity.** Both sides moved `COMPILER_SHA256_PIN` from the base value (main by X10G, X11 with `X10G_MOVED`,
`X10GF_MOVED`; PrISMa with `PRISMA_MOVED`). Compute the merged tree's digest, then prove with the PERF count pilot
(`benchmarks.perf.run --mode count --pilot`, thread pins 1, method of `docs/PRISMA_DECISIONS.md` "PRISMA-WO2
identity") that against **main ccaee322** every field is equal except wall times, `structural_sha256` and digests
carrying `model_version`; and that PrISMa's own answers are unchanged (tests/prisma counts as at 43548594). Re-pin
once with the cause comment (both parents' history kept), fold PRISMA_MOVED into the merged chain so each key
resolves to the merged-tree value. A differing x, value, check, reason or outcome is a STOP: report, do not pin.

**Acceptance (judged on this alone):** merge commit on wp/PRISMA with no conflict markers (`git grep -n '^<<<<<<<'`
empty); PrISMa's tests (tests/prisma or as named in the manifest) all pass; `tests/f5`, `tests/f6` 0 failures (xfails
as before); the surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py
tests/test_x06_mcp_http.py`); `tests/test_m07a_harvest.py tests/test_doc_pages.py tests/test_m02_schemas.py
tests/test_m04_study_job.py tests/test_perf2_reconstruct.py tests/test_f1_builtin_identity.py tests/x11
tests/test_msg_*.py`; `python scripts/corpus_identity.py --check` PASS; `scripts/registry_builtin.py --check` clean;
`scripts/doc_pages.py --check`; support-matrix `--check` 0 problems; `mkdocs build --strict` if docs-site changed in
the merge; whole-tree `ruff check .` and `ruff format --check .`; codehealth
`/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main --head HEAD` line.

**Report (200-300 words):** merge SHA; each conflict and how it was resolved (union or regenerated, by which
command); compiler digest old (both parents) -> new with the proof's field count; MOVED values; HARVEST_SIZE; c_19
digests; test counts; F0; codehealth line; DECISIONs; anything left.
