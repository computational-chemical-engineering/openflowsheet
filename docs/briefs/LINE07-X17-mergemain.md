# LINE07-X17-mergemain: merge main (X11, PrISMa, X09, W3, CH07, F6GAP ...) into wp/X17 by regeneration, with identity proof

Build lane, `opus-engineer` (compiler digest, PERF identity, harvest, served surface digest). **Do not spawn sub-agents
yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first: Pre-1.0 policy, Code
health, Before any push, the harvest rule). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x17`, branch
`wp/X17`, head **59e389f7** (manifest tested at 93f58df0; merge base 1698d8b9, 832 commits behind). Merge `main` at
**2d019182** (F6GAP merged, pushed 1655ebea). No push (the orchestrator pushes). **Never use `git stash`.** Commit named
paths only (a merge commit with every resolved path staged by name), trailers `Co-Authored-By: Claude Opus 5.5
<noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log choices as
`DECISION X17-MM-n` in `docs/X17_DECISIONS.md`. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; `-n` up to 10 (no other agent
runs). Budget about 150k context: if you reach it, commit what is complete, write where you stopped in
`docs/X17_DECISIONS.md`, and end.

**Conflicts (`git merge-tree --name-only wp/X17 main`, 33 files):** CHANGELOG.md, benchmarks/t08/support_envelope.yaml,
docs/adr/0019, 0062, 0063, docs/decision-register.md, docs/support-matrix.md, pyproject.toml, schemas/quantity.schema.json,
schemas/units.json, scripts/m07a_rc.py, messages/catalogue/refusals.yaml, registry/builtin/tables.sha256,
src/openflowsheet/units/__init__.py, tests/f6/test_structure_v2.py, tests/fixtures/registry/builtin-sha256.txt, six
schema fixtures under tests/fixtures/schemas/application_results/{capability_descriptor,capability_page,message_entry},
tests/test_f1_legacy_builtins.py, test_f3_lock_rights.py, test_f8_v2_route.py, test_m02_schemas.py,
test_m04_study_job.py, test_m07a_harvest.py, test_m07a_surface_chain.py, test_perf2_reconstruct.py,
test_t07_w5e_application_results.py, test_t08_w2_surface_digest.py, test_x06_mcp_http.py.

**Rule: never hand-merge a generated or pinned value.** Text (CHANGELOG, decision register, ADR amendments, catalogue
entries, support_envelope rows, units/quantity kinds): union, both sides kept, main first, append-only order. ADR 0019:
main's Amendment 19 (X11) then X17's Amendment 20 (no renumber). ADR 0062: PRISMA-A2 then X17-A1; ADR 0063: PRISMA-A3
then X17-A2. Register: X17 holds R-1100..R-1104; main holds up to R-1128 without them; no number may appear twice (grep).
`src/openflowsheet/units/__init__.py` and `schemas/units.json`/`quantity.schema.json`: both sides add kinds (PrISMa
sorbent, X17 transport); union, then regenerate whatever a generator covers and run its `--check`. Derived values:
regenerate (message-fixture catalogue sha256 from `CATALOGUE.sha256()`; `scripts/registry_builtin.py`; support-matrix
re-emitted, `--check` 0 problems; `scripts/doc_pages.py`). Precedent: `docs/LINE07_DECISIONS.md` "PRISMA-mergemain PASS"
(2026-12-18) and "X09-mergemain PASS", same method.

**Served surface.** Main holds c_18 = X11 (`without_x11`, D_18) and c_19 = PrISMa (`without_prisma`, D_19). X17's link,
`c_18` on the branch, **renumbers to c_20 / `D_20`** onto PrISMa's c_19, with its served digests re-measured on the merged
tree (`tests/test_t08_w2_surface_digest.py` comment block and the `without_<pkg>` chain; `scripts/m07a_rc.py`). Ride
along (docs): registration decision 4's "(one input schema)" wording in `docs/derivations/X17-registration.md:74`, the
omission named in `docs/reviews/X17-review.md:114` and `docs/X17_DECISIONS.md:377`; correct it the way ruling 5 corrected
ADR 0019 Amendment 20's sentence.

**Harvest.** Expected `HARVEST_SIZE` = main's (142, 1413, 196) + X17's delta (135, 1370, 195) - base (132, 1346, 193) =
**(145, 1437, 198)**. Check by running the harvest test; a different number is explained or is a STOP.

**Identity.** Main's `COMPILER_SHA256_PIN` is 4884c0fb (many MOVED tables, last `F6GAP_MOVED`); X17's is 20810088
(base b85bace6) with `X17_MOVED` (F1 338db23f, F5D b8c84579; `model_version` moves only, X17-WO3-10, X17-WO5-2). The
merged tree has a new compiler digest: compute it, then prove with the PERF count pilot (`benchmarks.perf.run --mode
count --pilot`, thread pins 1, method of `docs/PRISMA_DECISIONS.md` "PRISMA-WO2 identity") that against **main 2d019182**
every field is equal except wall times, `structural_sha256` and digests carrying `model_version`. Re-pin once with the
cause comment (both parents' history kept), add a `MERGE_X17_MOVED` table folded into the chain so each key resolves to
the merged-tree value. **A differing x, value, check, reason or outcome is a STOP: report, do not pin.** Known trap
(W3-mergemain STOP, 12-18): a merge can change a route's answer through a held-root/branch label; if tests/x09, tests/w3
or F0 rows change, stop and report the case, do not patch the core. CH07 restructured multiphase.py, phase_check.py,
v2_certificate.py, v2_compiled_run.py, material/model.py; X17 touches none of them, so their code should auto-merge.

**Acceptance (judged on this alone):** merge commit on wp/X17 with no conflict markers (`git grep -n '^<<<<<<<'` empty);
`tests/x17` all pass (123 before); `tests/x09`, `tests/x11`, `tests/prisma`, `tests/w3`,
`tests/f4`, `tests/f5`, `tests/f6` 0 failures (xfails as on main); the surface suites (`tests/test_t07_*.py
tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`); every conflicted test file above plus `tests/test_doc_pages.py
tests/test_msg_*.py tests/test_x06_*.py`; `python scripts/corpus_identity.py --check` PASS; `scripts/registry_builtin.py
--check` clean; `tests/test_f1_builtin_identity.py`; `scripts/doc_pages.py --check`; support-matrix `--check` 0
problems; whole-tree `ruff check .` and `ruff format --check .`; `mypy` as the branch ran it; codehealth
`/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main --head HEAD` line (no file rises
except by X17's own code). Then a manifest at the merge head (status `tested`, actual commands), superseding 93f58df0's.

**Report (200-300 words):** merge SHA; each conflict and how it was resolved (union or regenerated, by which command);
compiler digest old (both parents) -> new with the proof's field count; MOVED values; HARVEST_SIZE; c_20/D_20 digest;
test counts; F0; codehealth line; DECISIONs; anything left.
