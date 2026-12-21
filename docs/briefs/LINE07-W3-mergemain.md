# LINE07-W3-mergemain: merge main (X11, X09) into wp/W3, including code conflicts, with identity proof

Build lane, `opus-engineer` (phase logic, compiled run, compiler digest, PERF identity). **Do not spawn sub-agents
yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head **83d9fe8d** (merge base with main:
7e5b0e0b). Merge `main` at **19626c66** (wp/X11 and wp/X09 merged since the base). No push. **Never use `git stash`.**
Commit named paths only (a merge commit, every resolved path staged by name), trailers `Co-Authored-By: Claude Opus
5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log choices
as `DECISION W3-MM4-n` (or the next free W3-MM number) in `docs/W3_DECISIONS.md`. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1
MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; at most 3 parallel pytest processes (another engineer runs on wp/PRISMA).
Budget about 150k context.

**Conflicts (`git merge-tree`, 10 files):** docs/adr/0064-F5-phase-equilibrium.md, docs/decision-register.md,
**src/openflowsheet/application/v2_compiled_run.py**, src/openflowsheet/messages/catalogue/notices.yaml,
src/openflowsheet/messages/catalogue/refusals.yaml, **src/openflowsheet/phase/multiphase.py**,
tests/f6/test_structure_v2.py, the two message fixtures under tests/fixtures/schemas/application_results/message_entry/,
tests/test_perf2_reconstruct.py.

**Two code conflicts.** Since 7e5b0e0b: `phase/multiphase.py` main +397/-8 (X09: saturation route, PBETA at
C_active = 1; ADR 0064 Amendment 7, `docs/design/X09-reactor-start.md`, `docs/X09_DECISIONS.md` on main), W3 +93/-58;
`application/v2_compiled_run.py` main +21/-4 (X09, X11), W3 +543/-77 (W3-WO2a, WO2c, WO2b: reactions by reference,
parameter grammar, notices; ADR 0065 Amendment 9 and `docs/W3_DECISIONS.md`). Resolve so each side's behaviour is
kept exactly: read both diffs against 7e5b0e0b, take both, log every hunk where the two touch the same function as a
DECISION with the reason. Note: W3 holds ADR 0064 **Amendment 6** and X09 brought **Amendment 7**; keep both, in
number order. If the sides cannot both hold (one changes a branch the other depends on, a different value or order on
a shared path), STOP and report the hunk: a design-lane question.

**Rule: never hand-merge a generated or pinned value.** Text (ADR 0064, register, catalogue entries): union, main
first. Register: main adds R-1092..R-1095, R-1121 (X09), R-1105..R-1110 (X11); W3 R-1117..R-1120; no duplicates (grep).
Derived: catalogue sha256 in the two message fixtures from `CATALOGUE.sha256()`; `docs-site/messages/*.md`
regenerated if the catalogue moved; registry `scripts/registry_builtin.py` regenerated (W3's registry 141ebd58 will
move); coverage matrix and support matrix re-emitted if they move. **HARVEST_SIZE**: base (134, 1356, 193), W3
unchanged, main (136, 1371, 193), so expected **(136, 1371, 193)**; confirm by the harvest test, explain any
difference before pinning. X11 added the served link c_18 on main; W3 adds no link, so served digests should equal
main's: check, and if they differ find why before pinning.

**Identity.** Main's chain has `X09_MOVED`, `MERGE_X09_MOVED` (and X11's entries); W3's has `MERGE_W3_MOVED`,
`W3_WO2A_MOVED`. Compute the merged compiler digest, then the PERF count pilot (`benchmarks.perf.run --mode count
--pilot`, thread pins 1, method of `docs/PRISMA_DECISIONS.md` "PRISMA-WO2 identity") against **main 19626c66**: every
x, value, check, reason, outcome and Newton counter equal; only wall times, `structural_sha256` and `model_version`
digests may differ (a timing-attribution counter such as `boundary_calls.store` is reported, not a STOP). Re-pin once
with the cause, both parents' history kept, the chain folded so each key resolves to the merged value. A differing
x, value, check, reason or outcome is a STOP.

**Acceptance (judged on this alone):** merge commit with no conflict markers; **`tests/x09` all pass with main
19626c66's count** (run it on main's tree first) ; `tests/w3` 0 failures (counts as at 83d9fe8d: with `tests/f6`, 851
passed 3 xfailed); `tests/f5`, `tests/f6` 0 failures; surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py
tests/test_m07a_surface_chain.py`); `tests/test_m07a_harvest.py tests/test_doc_pages.py tests/test_m02_schemas.py
tests/test_perf2_reconstruct.py tests/test_f1_*.py tests/x11 tests/test_msg_*.py`; `python
scripts/corpus_identity.py --check` PASS; `scripts/registry_builtin.py --check` clean; `scripts/doc_pages.py --check`;
whole-tree `ruff check .` and `ruff format --check .`; codehealth
`/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main --head HEAD` line
(multiphase.py and v2_compiled_run.py are CH07 targets: report their scores).

**Report (200-300 words):** merge SHA; the two code resolutions hunk by hunk (one line each); other conflicts; compiler
digest old -> new with the proof's field counts; MOVED values; HARVEST_SIZE; test counts (x09 vs main's, w3); F0;
codehealth line; DECISIONs; anything left.
