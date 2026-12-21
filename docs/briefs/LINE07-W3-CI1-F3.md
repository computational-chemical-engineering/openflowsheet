# Work order W3-CI1-F3: the PB-B hint blocker fix and E's, F2's test edits (Opus)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first;
scientific conduct, code-health and pre-push lint rules apply). Report 200-300 words. Context cap about 150k.

## Task

Implement the work order the design lane wrote: `docs/derivations/W3-round1-rulings.md` §24.5 on wp/W3 (commit
467db003; read §24.1 to §24.7 by section, `grep -n '^### 24'`). In short: in `phase/contract.py` `_Run.blocked`
(about 10 lines), the vanishing-slot hook counts only blockers whose recorded direction is still negative after the
exactly-zero-step entries are cleared (exact comparison, no tolerance; §24.4, the amended §8 step 1); two new tests
F3-N1 (injects the Prescott blocker set on any host; must fail at 3e103665) and F3-N2 (control); E: the bound in
`tests/f6/test_route_derived.py:178` 1e-15 -> 1e-12 on every host (§24.2); F2: the count pin in
`tests/w3/test_row5_hr.py::test_d4_2_phi_0001_is_unverified_by_conditioning_only` replaced by §24.3's assertions.
The specifier's probes and logs: `~/.cache/line07/w3ci1s-probes/` (reuse its kernel sweep, `OPENBLAS_CORETYPE`).

Work in `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3` (wp/W3, head 467db003, clean). Commit named paths;
log under `## W3-CI1-F3 (opus-engineer; brief docs/briefs/LINE07-W3-CI1-F3.md), 2026-12-19` at the end of
`docs/W3_DECISIONS.md`. Do not push.

## Acceptance (the orchestrator judges on this alone): §24.5's acceptance list, verbatim, plus

1. F3-N1 fails at 3e103665 and passes after (quote both); the four-kernel sweep: PB-B hint CONVERGED, VERIFIED, zero
   flow on every kernel, A3 and A10 values identical across kernels.
2. No existing test outcome changes on the reference host (any change: STOP); F0 `scripts/corpus_identity.py --check`
   PASS; `coverage_matrix --check` and `registry_builtin --check` clean (a `COMPILER_SHA256_PIN` move from
   `phase/contract.py` being in `COMPILER_MODULES`, if any, is re-pinned with its cause per corrigendum
   LINE07-W3-S3-WO-1 and logged).
3. `tests/w3`, `tests/f6`, `tests/test_e0_cold_start.py`, `tests/test_f8_v2_route.py`, `tests/test_rel_wheel_f1_f3.py`
   and the surface suites with thread pins: 0 failed; summary lines quoted.
4. Whole-tree `ruff check .`, `ruff format --check .`; mypy on touched files no new error; `codehealth diff --base
   3e103665 --head HEAD` no unlogged rise.
