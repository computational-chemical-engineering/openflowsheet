# LINE07-CH07-A: split plan for the CH07 code-health paydown (architect, once)

Standing rules: `docs/LINE07_RULES.md` (read "Code health" and the git rules). Do not spawn sub-agents yourself.

## Task

Write the split plan for CH07, the 0.7 code-health paydown the user approved (card `ofs-line07-codehealth`, answer A,
VERIFIED 2026-12-17; LINE07_DECISIONS 2026-12-17 08:12Z): restructure five modules, **one module per Opus work order**,
each bit-identical, one reviewer pass at the end, before the 0.7.0 release. CI's codehealth job stays informational.
The plan is a design note; you write no production code.

Work in worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/ch07`, branch `wp/CH07`, created at
`9abd491c` (wp/PERF-VCM's head, which is CI-pending and will be merged into main unchanged; main will be merged into
wp/CH07 after that). Commit the note as `docs/design/CH07-split-plan.md` plus a `docs/CH07_DECISIONS.md` with your
DECISION entries (DECISION id: question -> choice. Alternative. Reversible by.). Commit named paths; do not push.

## The modules (debt measured 2026-12-17 against v0.6.0; re-measure at 9abd491c)

| Module | debt at 12-17 |
| --- | --- |
| `src/openflowsheet/phase/multiphase.py` | 517.8 (1326 nloc; X09 added +47.0 since) |
| `src/openflowsheet/verify/phase_check.py` | 223.2 |
| `src/openflowsheet/verify/v2_certificate.py` | 214.8 |
| `src/openflowsheet/application/v2_compiled_run.py` | 191.9 (W3 added +46.8) |
| `src/openflowsheet/material/model.py` | 176.7 |

Items that ride with CH07 (already assigned to it): `phase/contract.py` (+28.5 from W3); W3's rises R-3, R-4, R-6
(W3 total about +27.9; LINE07_DECISIONS, grep "R-6"); the `_evaluate_face` split in `material/model.py`
(DECISION PERF-VCM-CH-1 in `docs/PERF-VCM_DECISIONS.md` on this branch); the stale comment at
`src/openflowsheet/methods/cubic_pr.py:240-242` (PERF-VCM-RV-N2; a comment fix, assign it to the nearest WO).

Measure with `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth scan` and `hotspots`, and per file
`diff --base v0.6.0 --head HEAD`. Tool and gate tiers: `docs/code-health.md` (the `gate` command and its frozen set:
F0's M9 modules may not change by a byte; check whether any of the five are in it with
`scripts/codehealth_frozen.py`). Precedent campaigns: the `s17-refactor` and `s19-refactor` skills
(`.claude/skills/*/SKILL.md`) and `docs/S17_DECISIONS.md`; reuse their work-order shape and gate procedure rather than
inventing one.

## What the note must give, per module

1. The worst functions (name, debt, which rule fires) and the target split: new helpers or submodules, by name, with
   which code moves where. Public names and every import site outside the module stay valid (re-export only where an
   outside caller exists; no shims for internal names: memory "interfaces not locked in" lets internal layout change).
2. Order of the five work orders and why (dependencies between them; `contract.py` and the riders assigned to one).
3. Each work order's acceptance check, runnable: F0 (`scripts/corpus_identity.py --check`) PASS; the touched tests and
   the surface suites unchanged (name the test paths); `codehealth gate --base <WO base>` PASS if the tiers apply;
   `codehealth diff --base <WO base>` debt over the module falls and **no other file rises**; whole-tree `ruff check .`
   and `ruff format --check .` (DECISION LINE07-PUSH-LINT-1); local test runs with
   `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`. A target debt number per module.
4. Risks: anything bit-identity could catch late (evaluation order of floating-point sums, dict iteration order,
   cached state, exceptions changing type), and how the WO guards it.
5. Size: each WO should fit about 150k context for an Opus engineer; split a module into two WOs if it does not.

Rules: moving or restructuring code never changes numerics. No behaviour change, no new features, no renamed public
API without an ADR. Do not touch `.codehealth/*`.

## Report (200-300 words)

The note's commit, the five WOs in order with their target debt, any module you would split into two WOs, any risk
that needs the user or the design lane, and context used.
