# LINE07-W3-WO2a: merge main into wp/W3, then the reaction path and parameter grammar (ADR 0065 Am. 9, row 1)

Build lane, `opus-engineer` (schemas, compiler digest, identity). **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first: Pre-1.0 policy, Code health, Before any
push, the harvest rule). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head
**72fba854**. No push. **Never use `git stash`.** Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5
<noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log choices as
`DECISION W3-WO2a-n` (and `W3-MM3-n` for the merge) in `docs/W3_DECISIONS.md`. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1
MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no xdist in `.venv` (run suites as parallel pytest processes, at most 4;
a reviewer runs on wp/PRISMA). Budget about 150k context: at 130k commit what is complete, write where you stopped in
`docs/W3_DECISIONS.md`, and end (a fresh agent continues).

**Part 0: merge main (local `main`, 7c958ae5 = pushed ccaee322 + docs) into wp/W3, by regeneration, own commit.**
`git merge-tree` shows 7 conflicts: `docs/adr/0065-F6-unit-model-framework.md` (main adds Am. 8 (X10G) at its
line 795, W3 adds Am. 9 at its line 795: keep Am. 8 then Am. 9, texts verbatim; W3 also holds ADR 0064 Am. 6), `docs/decision-register.md`
(union; W3 holds R-1117..R-1120; no number twice), `messages/catalogue/refusals.yaml` (union),
`tests/f6/test_structure_v2.py` (compiler pin: compute from the merged tree, re-pin with cause comment and both
parents' history), `tests/fixtures/registry/builtin-sha256.txt` (regenerate with `scripts/registry_builtin.py`), the two
message fixtures under `tests/fixtures/schemas/application_results/message_entry/` (catalogue sha from
`CATALOGUE.sha256()` of the merged catalogue). Never hand-merge a generated or pinned value. Precedent: X09's merge
(`docs/X09_DECISIONS.md` on wp/X09, X09-MM-1..5; LINE07_DECISIONS "X09-mergemain PASS"). Also check HARVEST_SIZE and
the PERF MOVED chain in `tests/test_perf2_reconstruct.py` (auto-merged lines may still need a re-take). Identity proof
for the merge: PERF count pilot (`benchmarks.perf.run --mode count --pilot`, thread pins 1) on a detached main 7c958ae5
and the merged tree; every field equal except wall times, paths, caller lines, `model_version`, `structural_sha256` and
digests carrying them. A differing x, value, check, reason or outcome is a STOP. Then F0, f6, w3, surface suites green
before part 1. (X09 is not on main yet; W3-WO3a will merge main again after it lands. Not yours.)

**Part 1: W3-WO2a.** Authority: ADR 0065 **Amendment 9** (line 795 on wp/W3; read by section: decisions 9-1 to 9-4,
the grammar, the refusals, and the "Work orders" table row 1 at line 990, which is binding for files and acceptance),
`docs/derivations/W3-seider-vcm-registration.md` §2.1, §2.2, §14 as amended by W3-S1 (`docs/W3_DECISIONS.md` "W3-S1",
line 1183 on: decisions W3-S1-1..7). Files (row 1): the two schemas; `units_v2/manifest.py`, `units_v2/types.py`,
`units_v2/binding.py`; `application/v2_compiled_run.py` (`_parameter_refusals`, `_parameter`, the binding's reactions,
`_owned_variables`' binding); `compile/structure_v2.py`; the parameter-id renderer; `messages/catalogue/refusals.yaml`;
`tests/f2/vid_parse.py`; 4 fixtures under `tests/f6/fixtures/manifest-v2/invalid/`; a test-only probe unit and
`tests/w3/test_w3s1_grammar.py`. Where Am. 9 is silent, take the reading that changes no existing byte, log it, carry on.
A scientific ambiguity or a premise the code contradicts: STOP and report.

**Acceptance (row 1, judged on this alone):** (1) the four fixtures refused at their pointers, every `std.*` manifest
valid; (2) one test per refusal with exact code and params: `references_invalid` x 5 reasons,
`parameter_quantity_invalid` x 4, `parameter_missing` x 2 (`split_top[VC]`; a scalar),
`construct_unavailable(parameter_index:..., F6)` (two substreams); (3) `tests/test_f8_fr1.py` passes unchanged; (4)
E-F6-17: coefficient [-1, 1] -> [-2, 1] moves `configuration_sha256` and `model_version`; split 1 -> 0.5 moves only
`constants_sha256`; a renamed map key and a changed `key` each move `configuration_sha256`; (5) the two new id shapes
round-trip in `vid_parse`; (6) F0 PASS, surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py
tests/test_m07a_surface_chain.py`), `tests/f6`, `tests/w3` no new failures, `tests/test_f1_builtin_identity.py`,
`scripts/registry_builtin.py --check` (re-pins logged with a proof as in part 0), `tests/test_msg_*.py`,
`tests/test_m07a_harvest.py`, `scripts/doc_pages.py --check`; whole-tree `ruff check .` and `ruff format --check .`;
codehealth `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main --head HEAD` line,
every rise logged (`v2_compiled_run.py` is a CH07 target: do not grow it without need).

**Report (200-300 words):** merge SHA, each conflict and how resolved, compiler digests (both parents -> merged ->
after part 1) with the proof's field counts; part 1 head SHA; each acceptance item's status; moved digests with cause;
test counts; codehealth line; DECISIONs; what is left (or where you stopped).
