# LINE07-F5-W2a (W2): the N-phase flash at C > 1, order and labels (TP, PH, PS); E-F5-3 (Q4), E-F5-4

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context**: at the cap commit what is complete, write in `docs/F5_DECISIONS.md` where you stopped,
end. No push. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head 047bcf78: F4-WO5,
F4-WO5b, F5-W1 merged). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`.
Another engineer works at the same time in `.claude/worktrees/x08-f4c` on `methods/`, the records importer and the
run route; do not edit `methods/`, `material/` or `application/`, and do not touch that tree. Your files: `phase/`,
`tests/f5/`, `docs/F5_DECISIONS.md`.

## Facts (all judged PASS 2026-12-04)

- Face `methods/phase_model.py` (F4-WO5-1); `cubic.pr-v1` in `methods/cubic_pr.py`; composed into `MaterialModel`
  through `methods/native.py` (F4-WO5b-1), which refuses a solved point with more than one real root `root_ambiguous`
  because root choice is F5's (F4-WO5b-2).
- F5-W1 (`docs/F5_DECISIONS.md` § F5-W1): `phase/trials.py`, `F5-trials-v1`, `phase/stability.py::tangent_plane`
  (C > 1), `verify/tangent_plane.py`; test-only MG, SL, SYN-001 methods `tests/f5/x08_methods.py`; Q5.A1-A7, A10
  service half, X08.A1 MG part, X08.A8 pass. Inherited: lift the flash's C > 1 refusal (`phase/flash.py:5`) and wire it
  to `tangent_plane`; Q5.A10 (a)'s attempt half (`root_switch`, reopening).
- `phase/labels.py:36-45` refuses discovery for a non-`split` method `construct_unavailable(fluid_model:single,
  F5-WO1)`; F4-WO5b pinned that refusal in a test. Lift it here (D4: candidates = the method's phase models, FLUID
  slots), and update that test to the new behaviour.
- Registration `docs/derivations/X08-decanter-registration.md`: states §3 (:75-121), assertions §6 (:173 on).
  Orchestrator rulings: finding F7 adopted (E-F5-4 also needs |Δ ln x| ≤ 1e-8 for every x < 1e-2); Q-F5-W1-1 and
  F5-W1-7 go to the reviewer pass, code unchanged.

## Task (ADR 0064 `docs/adr/0064-F5-phase-equilibrium.md` D1 :15-47, D3 :58-68, D4 :69-74; Amendment 1 :191 on)

The unrestricted and fixed-set flash at C > 1 for TP, PH and PS (Michelsen stage-wise; fixed-set Newton on ln n;
removal at τ_β = 1e-12; merging within τ_comp; slot limits), `phase/order.py` and `phase/labels.py` at C > 1 (Q4's
order, prefix, relabel, lattice), FLUID root selection and `root_switch`. C = 1 behaviour bitwise unchanged (FB-04,
slice_e2e).

## Acceptance (judged on these alone)

X08.A2 to A7 (MG LLE, MG VLLE, PR LLE, PR VLLE, order, relabel; with F7's |Δ ln x| clause), Q4.A1 to A11
(`docs/roadmap/foundation-rulings.md:720-764`; any that needs a spec outside TP/PH/PS logged for F5-W2b), Q5.A10 (a)
attempt half; `tests/f5`, `tests/f4`, the surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`,
`tests/test_m07a_surface_chain.py`), `python scripts/slice_e2e.py` SUMMARY PASS 8/8, `scripts/registry_builtin.py
--check`, F0 `scripts/corpus_identity.py --check` PASS, ruff clean. Commits `F5-W2a: ...`, named paths.

## Report (200 to 300 words)

Commits; per assertion pass or the logged reason with the worst number against Ref; refusals lifted; F0; slice_e2e;
what F5-W2b (TV, PBETA, TBETA, π = C + 1 PH, sweep, near-pure, Q8) inherits.
