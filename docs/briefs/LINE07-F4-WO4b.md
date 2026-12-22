# LINE07-F4-WO4b: the method boundary (ADR 0063 D5; Q1.A6, Q2.A5 boundary, Q2.A9 (a), `species_basis_incompatible`)

Build lane, `opus-engineer` (design-adjacent: energy at a boundary between two property methods; a reviewer reads it
at F4's widening end). **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first: Pre-1.0 policy, Code health, Before any
push). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f4wo4b`, branch `wp/F4-WO4b`, head = main
110e71a8 (or the commit that added this brief). No push. **Never use `git stash`.** Commit named paths only, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log choices as `DECISION F4-WO4b-n` in `docs/F4_DECISIONS.md`.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`,
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no xdist above `-n 3` (another engineer runs on
wp/F6-WO3). Budget about 150k context: at 130k commit what is complete, write where you stopped, end.

**Authority:** ADR 0063 D5 (`docs/adr/0063-F4-property-methods.md` lines 116-124), exits E-F4-2, E-F4-4, E-F4-6
(lines 182-187), the line note (line 202: WO4b = `material/boundary.py`; Q1.A6, `species_basis_incompatible`).
Assertions verbatim in `docs/roadmap/foundation-rulings.md`: Q1.A6 (line 182), Q2.A5 (line 391), Q2.A9 (line 400),
Q3.R5 (line 504). The harvest's item: `docs/LINE07_EXIT_HARVEST.md` lines 21, 23, 111. F4 manifest
`evidence/F4/cc827962ec9ac1314be37bc9f3e53c49575cf5e7/manifest.json` limitations[2], [3] name what is missing.

**Facts (premise check LINE07-PC-B1, judged in `docs/LINE07_DECISIONS.md`):**
- Method set per unit side: `units_v2/types.py:111` `UnitBinding.method_sets`; built at
  `application/v2_compiled_run.py:352`; connections bound as `BoundConnection` (`units_v2/types.py:72`) at
  `application/v2_compiled_run.py:676`. **No code today pairs the two endpoint sides of a connection and compares their
  method sets**: this WO places that seam. Keep the change in `v2_compiled_run.py` to a call into
  `material/boundary.py` (that file was just paid down by CH07); log the placement as a DECISION.
- Consumer anchors and bridges: `methods/convention.py` (:138 `native_shifts`, :149 `shifts`, :223 `shift_flow`,
  :241 `bridge_delta`, :74 `ConventionRefusedError`; `anchor_unavailable` :280-284, `convention_mismatch` :159).
- Q3.R5's integer C (C A = A'Pi) and the dropped-species reports already exist in `material/basis.py:369`
  `boundary()` (C solve :406-421, `solid_candidate_dropped`/`species_dropped` as `Limitation` :425, :427;
  `former_boundary_rule` :435). **Reuse it; do not copy the C solve.** The new module `material/boundary.py` composes
  D5 (i) from convention.py with (ii), (iii) from `basis.boundary()`.
- `species_basis_incompatible` is emitted today only by F2's revision check (`revision_v2/validate.py:361` and :368);
  catalogue `messages/catalogue/refusals.yaml:1914`. The material boundary does not emit it yet.
- Tested already: Q2.A5's convention half (`tests/f4/test_convention.py:399-415`). Untested: Q2.A9 (a) entirely
  (no test names it), Q1.A6, Q2.A5's boundary half.
- `cubic.pr-v1` exists (F4-WO5). For the ideal-gas side of Q1.A6 use a registered ideal-gas method on
  `ELEMENTAL-ref-v1` (name the one you use).

**Task:** `src/openflowsheet/material/boundary.py`: admission of a method boundary iff D5 (i) every component anchored
or bridged in the consumer, (ii) the integer C exists and the consumer evaluates `b' = C b` in fixed order, (iii) each
dropped species reported; refusals `anchor_unavailable`, `species_basis_incompatible`, `convention_mismatch` typed.
The boundary report carries `T_B(ĥ) − T_A(ĥ)` as a non-R0 float; **no boundary energy term** in any row. Where the
report lands (run evidence) follows the existing evidence pattern; an additive member that a frozen schema refuses is a
STOP. Tests `tests/f4/test_boundary.py`. Synthetic methods m1, m2 of Q2.A9 (a) are test-only. Where D5 is silent, take
the reading that changes no existing byte, log it, carry on; a scientific ambiguity (a sign, which side's T, an energy
term): STOP and report.

**Acceptance (judged on this alone):** (1) Q1.A6: a VERIFIED v2-compiled run with one connection between `cubic.pr-v1`
and an ideal-gas method on `ELEMENTAL-ref-v1`; the overall energy balance closes within K04's tau_E with no boundary
term; the report's `T_B(ĥ) − T_A(ĥ)` is non-R0 and non-zero (quote it); (2) Q2.A5 boundary half: a pseudo-component
without formation data across a non-reacting boundary is admitted (and record whether the reacting-unit refusal clause
is already tested, file:line); (3) Q2.A9 (a) in full: anchor `l` and Δ_{m1,X} = −1.0e5 J/mol exactly under {m1},
{m1, m2}, {m2, m1}; a converged {m1} flowsheet keeps every stored `ĥ` bitwise when m2 joins on a disjoint unit; a pure
ideal-gas method refused `anchor_unavailable(<method>, X, l)`; the mutation control (the former method-set clause)
re-anchors X to `ig` and refuses m1, so the test fails under it; (4) `species_basis_incompatible` at the material
boundary: a boundary with no integer C is refused with the typed code and pointer; (5) F0 (`python
scripts/corpus_identity.py --check`) PASS (no existing case moves: every existing run has one method set per
connection or equal sets; a moved case is a STOP), surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py
tests/test_m07a_surface_chain.py`), `tests/f4`, `tests/f6`, `tests/test_f2_revision_v2.py`,
`tests/test_f1_builtin_identity.py`, `tests/test_msg_*.py`, `tests/test_m07a_harvest.py`, `scripts/msg_catalogue.py
check`, `scripts/doc_pages.py --check`, mypy on the new module, whole-tree `ruff check .` and `ruff format --check .`.
A `COMPILER_MODULES` edit: PERF count proof vs main and one re-pin with cause. Every pin re-pinned once with its cause.
Codehealth: `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main --head HEAD` line;
new module health >= 9.0 or a logged reason; no rise in `v2_compiled_run.py` without one.

**Report (200-300 words):** head SHA; each acceptance item with its number (energy closure vs tau_E, the T_B − T_A
value, the Δ value bits); where the seam sits; pins moved (old -> new, cause); test counts; codehealth line; DECISIONs;
what is left for F4-WO6.
