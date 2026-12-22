# LINE07-F4-REVIEW: independent review of F4's last part (`wp/F4-WO4b`)

Design lane, `reviewer`. The package's one pass before its merge; the slice was reviewed in `docs/reviews/F4-slice-review.md` (do
not repeat it). **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`. You read and
probe; you change no code.

**Object:** branch `wp/F4-WO4b`, worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f4wo4b`, `git diff
6f732a43..dc3bd812` (19 commits, about 900 added lines under `src/`): method boundaries between units with different property
methods (`material/boundary.py`, `application/v2_method_sets.py`, `units_v2/binding.py`, `compile.py`, `v2_compiled_run.py`), the
verifier's part (`verify/v2_certificate.py`), and F4-WO6a's refused scalar trial (`phase/stability.py`). Design:
`docs/derivations/F4-BND-design.md`. Record: `docs/F4_DECISIONS.md` from section F4-WO4b (:520) on.

**Authority:** ADR 0063 (`docs/adr/0063-F4-property-methods.md`) by section, its exit tests E-F4-1 to -8; Q1.A6, Q2.A5, Q2.A9 (a) in
`docs/roadmap/foundation-rulings.md`; ADR 0064 Amendment 5 (64-m) for F4-WO6a.

**Status of the tests:** the engineer reports 4854 passed, 0 failed, F0 PASS at 2106d864; the orchestrator's own complete run at
dc3bd812 is queued. Do not run a wide suite.

**Questions, in this order. Rule on each: accept, must-fix (what, where, the probe that shows it), or question for the user.**
1. **Conservation across a method boundary.** What is conserved on the connection (component amounts, P, enthalpy at the common
   reference), what jumps (T), and is it stated to the user? Can a wrong reference state (anchor, record, basis) pass as `VERIFIED`?
   Probe one case where two methods hold different formation data. This is the most valuable part of the review.
2. **The verifier:** does it recompute the boundary from its own reading, or trust the run's `BoundaryReport`?
3. **Refusals:** `species_basis_incompatible`, `anchor_unavailable`, `method_boundary_conversion`, `convention_mismatch`: typed,
   reachable, and none missing (phase regime, zero flow, a recycle through a boundary, a tear on a boundary connection).
4. **Identity:** the data lock and `model_version` with overrides; a revision without overrides unchanged; replay.
5. **F4-WO6a:** an unanswered scalar trial makes the point UNVERIFIED (64-m). Right as the default? The engineer notes that this
   keeps `composed.pr-c1-v1` UNVERIFIED wherever NH3 has no liquid root. Is reading that as "no such phase" a sound later
   amendment, or a trap?
6. DECISIONs F4-WO4b-*, F4-WO4c-1 to -9, F4-WO4d-1 to -5, F4-WO4e-1, F4-WO6a-1 and -2: list only those you do not accept.
7. Which exits of E-F4-1 to -8 does the evidence meet now; what must the close-out manifest say as a limitation?
8. Tests that would pass with the feature broken; needless complexity.

**How to test:** small probes, scripts and temporary files only in `~/.cache/line07/f4review/`,
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`, one core. Budget 200k context.

**Deliverable:** `docs/reviews/F4-review.md` in the worktree, committed there (named path; trailers `Co-Authored-By: Claude Opus 5.6
<noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`). Verdict first (merge yes, yes after
must-fixes, no), findings by severity with `file:line` and evidence, rulings 1 to 8, any ADR text owed, what the review did not
establish. Not a sign-off: never set `reviewed`.

**Report (at most 250 words):** verdict; must-fixes; rulings in one line each; ADR text owed.
