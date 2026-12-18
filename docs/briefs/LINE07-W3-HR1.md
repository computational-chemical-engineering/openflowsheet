# LINE07-W3-HR1: ruling, which label a one-root slot holds (core opening, core witness, X09's route)

Design lane, `specifier` (phase-attempt contract; a ruling with a work order). **Do not spawn sub-agents yourself.**
Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`. Write no production code. Work in the worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head **cf8664c7** (merge of main 19626c66
at e29ec145; pins 65179bf2). Commit only your ruling file and log lines, named paths, trailers `Co-Authored-By: Claude
Opus 5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. No
push. You may run tests and probes (`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`, thread pins 1).

**The question (W3-MM4-3, `docs/W3_DECISIONS.md` line ~1489, read it whole).** After merging X09 into wp/W3,
`tests/x09/test_x09_out_of_box.py::test_x09_m1_saturation_below_the_box_answers_as_the_core` (line 96) fails on four
`BELOW_THE_BOX` cases (CH4 PH at 1e5, 5e5, 1e6 Pa; CH4 PS 2e6 -> 5e5 Pa); main 19626c66 passes all 115 of
`tests/x09`. X09's check (gamma) asserts every discrete field equal between the saturation route and the core. At these
single-vapour-root states T, signature and stability agree, but the route's slot holds root **0** (`_one_phase` in
`src/openflowsheet/phase/multiphase.py`: the present-root index) while the core (bracket, "one set") holds **2**:
W3's rulings `docs/derivations/W3-round1-rulings.md` §12 (line 250, "a held root is a density branch") and §13.1 make
a held root a density branch, and a witness's slot is born on its declared branch (a lone vapour root declares 2;
`held_root(values, 0)` and `held_root(values, 2)` in `src/openflowsheet/methods/phase_model.py:154` read the same index
there). On main (without W3) the core held 0.

**Tried and rejected (measured, not committed):** the route holding the solved root's declared branch (`_one_phase`
returning `_born`'s mapping) fixes those four and fails three others: `test_x09_s1_no_saturation_exits_early` N2 1e6 Pa
and Ar 4e6 Pa (there the core holds 0 by the opening's convention, rule 5) and
`test_x09_a12_valve_and_compressor[compressor-PS1]` (VERIFIED -> FAILED). So the core's label for a lone root depends
on its path (opening 0, witness 2), and no route label matches it everywhere.

**Rule on:** (1) which label a one-root slot holds, index or declared branch, on the core's opening path, its witness
path and X09's route; (2) whether (gamma)'s root equality reads the stored label or `held_root`'s read index; (3)
whether any replay identity, certificate field or served digest carries the label (so the choice moves F0 or pins),
measured on the tree, not assumed. The engineer's default: the declared branch everywhere, the core's `_opening`
included, with the verifier checked for compressor-PS1. Accept it, amend it or reject it with the reason. Authorities:
ADR 0064 Amendments 6 (W3) and 7 (X09) by section, `docs/design/X09-reactor-start.md`, the X09 registration's (gamma)
assertion, W3 rulings §12 and §13. If the answer changes numerics or a frozen interface, say so and name the ADR
amendment it needs.

**Output:** a section §14 in `docs/derivations/W3-round1-rulings.md` (ruling, reasons, the measurement for (3)), a
work order W3-HR1-WO (files, exact acceptance: `tests/x09` 115 passed as main, `tests/w3` + `tests/f6` 851 passed 3
xfailed, F0, surface suites, the compressor-PS1 case VERIFIED; what may move and what may not), a DECISION line in
`docs/W3_DECISIONS.md`. Report 200-300 words: the ruling in two sentences, (3)'s answer with evidence, the WO's
acceptance, any ADR amendment needed.
