# LINE07-PRISMA-WO5: PrISMa close-out (registration §11 WO5): user page, manifest, harvest, doc anchors

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first, especially "Evidence manifest and the
harvest" and "Before any push"). No push. **Never use `git stash`.** Budget about 100k context. Commit named paths
only, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 150 to 250 words. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and `OMP_NUM_THREADS=1
MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no xdist (at most 2 parallel pytest processes; another engineer runs on wp/W3).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/prisma`, branch `wp/PRISMA`, head **0d7017a8**. Judged
PASS: WO1 (b2467c1e), WO3/WO3b (6332eb02), WO2 part 1 (017ee94a), WO2b (4cf4deb7), review (84230a4c,
`docs/reviews/PRISMA-review.md`), FIX (e3fa7781), FIX2 (0d7017a8). Read `docs/PRISMA_DECISIONS.md` (the handoff list at
its end) and registration `docs/derivations/PrISMa-registration.md` §7 (assertions A1-A28), §10 (what this does not
establish), §11 (WO5's row), §14.7.

## Task

1. User page "Adsorbed phase" under `docs-site/guide/` (follow a sibling guide page's form; add it to the site's nav
   where siblings are listed): what the phase model `langmuir-iast-v1` is, the records it needs (isotherm set, sorbent,
   validity), units (sorbent amount basis per formula unit), what is refused (out of validity, adsorbed-only state
   A28, PH box clipped to validity), and one example: F2 as a `std.flash` (take the flowsheet from
   `tests/prisma/`'s F2 case; show only inputs and outputs that a test asserts). No claim beyond §10.
2. Note N4 of the review (13 drifted `file:line` anchors in docs, plus new drift in `material/model.py` and
   `phase/multiphase.py` after FIX2): re-point each anchor to the current line; list them in the report.
3. `evidence/PRISMA/<head commit>/manifest.json`, status `tested` (never `reviewed`), in the form of
   `evidence/X11/*/manifest.json` and the X17 manifest on wp/X17: assertions that passed (A1-A20, A22-A28 with worst
   errors from `docs/PRISMA_DECISIONS.md`), **A21 `blocked`: WO4 (Zenodo extract) waits for the user's download
   approval**; A27's equality clause ran on WO3's X08 decanter case with S1 added to the decanter's substream
   (DECISION PRISMA-WO2-8), not on the registered {CO2, N2} `std.flash` (review Q5): say so; A13 through
   `std.heater` (FIX2) with no certificate formed for that heater (say so); the WOs with SHAs; the moved pins with
   causes (compiler 5bff6cc6 -> 5c333187 -> 530eb2dd -> d1a99170 -> bf5e58a7, registry, PERF F1/F5D, served D_18 per
   `docs/PRISMA_DECISIONS.md`); the commands run with their summary lines; limitations: §10, FIX-2's open QUESTION
   (backtrack vs refuse), FINDING PRISMA-FIX-F1, notes N2 resolution, PERF-2 pack-gated proofs skip on TR09.
4. The harvest step (rules, same commit as the manifest): rows in `benchmarks/t08/support_envelope.yaml`,
   `HARVEST_SIZE` in `tests/test_m07a_harvest.py` with its comment, re-emit `docs/support-matrix.md`
   (`scripts/t08_support_matrix.py --emit`, then `--check` 0 problems).
5. CHANGELOG entry for PrISMa under the unreleased 0.7 section (form of the X11/X17 entries).

## Acceptance (judged on this alone)

`scripts/doc_pages.py --check` up to date and the docs build the repository uses (find the command in CI or
`scripts/check.sh`; run it); `tests/test_doc_pages.py tests/test_t08_w2_support_envelope.py tests/test_m07a_harvest.py
tests/test_m02_schemas.py` pass; `tests/prisma` pass; `python scripts/corpus_identity.py --check` PASS;
`scripts/registry_builtin.py --check` clean; `tests/test_f1_builtin_identity.py` pass; whole-tree `ruff check .` and
`ruff format --check .`; no `src/` file changed (`git diff --stat 0d7017a8 -- src` empty). Report: head SHA, page path,
anchors fixed (count), manifest path and status, harvest numbers (old -> new), test counts.
