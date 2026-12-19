# LINE07-W3-WO3a-S1: ruling, what β names at a βP point (single face, split face, the β = 0/1 edge)

Design lane, `specifier` (phase-attempt contract and derivative policy; a ruling with a work order). **Do not spawn
sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`. Write no production code.
Work in the worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head **2bb3f34b**.
Commit only your ruling section and log lines, named paths, trailers `Co-Authored-By: Claude Opus 5.5
<noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. No push.
Never use `git stash`. You may run tests and probes (`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; run from the worktree root).
Budget about 150k context.

**The question.** W3-WO3a (ADR 0065 Am. 9 "Work orders" row 3, `grep -n 'W3-WO3a' docs/adr/0065-F6-unit-model-framework.md`,
and the paragraph at line ~908) adds a βP state point: `material/model.py` `SPECS` {beta, P} -> PBETA and
`units_v2` `_XP_SPECS["vapor_fraction"]`. The engineer stopped before any code (STOP W3-WO3a-S1,
`docs/W3_DECISIONS.md` line ~1602, read it whole) because Am. 9's premise, that PBETA exists below the material
layer, holds only at C_active = 1 or with a caller-chosen phase on a split face. Measured at 7be63753 with
`flash_face` directly (probes in `/home/eajfpeters/Code/OpenFlowsheet/docs/briefs/LINE07-W3-WO3a-S1-probes/`):
- Acceptance (1), sheet method, pure B, β = 0.25: split face (VAPOR, LIQUID); PBETA `phase="VAPOR"` refused
  `construct_unavailable(flash_face:PBETA:set_change, design-lane)` (finding F5-W2c2-F3, `docs/F5_DECISIONS.md:937`);
  X09's saturation route runs only on single-model faces. β = 0 and β = 1 both answer 360.0 K.
- Acceptance (2), `cubic.pr-v1`, streams 12 and 7 (multicomponent): single face (FLUID). `phase="FLUID"` gives β = 1
  always ("spec is outside the box ... r = 1.0, 1.0"); `phase="vapour_like"` refused because DECISION X09-WO2-1
  builds that character token only at C_active = 1. So (2), (3), (4) have no point.
- The solver below works when handed roots: `solve_set(PBETA, incipient=seed)` gives stream 12 T = 366.7224269750448 K
  (relative error 0.0 vs VCM.A7; W_VC 0.936698 = `stream12_incipient_y_VC`); stream 7 T = 428.83926215174364 K
  (1.3e-16) only with a liquid-rich seed (seed W = z returns the trivial solution); pure B on the sheet face from two
  slots T = 360.0 K, n_V = 0.25.

**Rule on** (the engineer's default in brackets; accept, amend or reject each with the reason):
(a) on a single face with C_active > 1: which slots β counts, the incipient phase's root and seed, how the bracket
evaluates β [count slots whose closure character is `vapour_like`; incipient vapour on root 2, incipient liquid on
root 0; Wilson-K seed]; (b) an interior β at C_active = 1 on a split face [two-slot `solve_set` from the two sides of
the collapsed bracket]; (c) at β = 0/1 what the material layer reports for the incipient phase, given that
`implicit_rows` (`phase/multiphase.py:977`) gives its amount a β column ±nW and the X-form row's β derivative is wrong
without it [map `vapor_fraction` to VAPOR on split faces, `vapour_like` on single faces; report the one-sided column];
(d) whether X09-WO2-1 (β named `vapour_like`/`liquid_like` on a single face, C_active = 1 only) is extended or
superseded, and whether any of this changes a replay identity, certificate field, served digest or frozen interface,
measured on the tree (then name the ADR amendment: 0064 Am. 6/7 or 0065 Am. 9). Authorities: ADR 0065 Am. 9, ADR
0064 Am. 6 (W3) and Am. 7 (X09) by section, `docs/derivations/W3-round1-rulings.md` §12, §13, §16,
`docs/derivations/X09-registration.md` decision 4, `docs/F5_DECISIONS.md` F5-W2c2 entries (lines ~900-950), the
existing test `tests/f5/test_implicit_rows_w2c2.py::test_incipient_beta_column_one_sided` (line ~223).
Three tests pin today's refusal: `tests/f6/test_std_heater_modes.py` (refusal test and strict xfail at :237),
`tests/f6/test_specifications.py:316`, `tests/w3/test_row5_hr.py:533`.

**Not wanted:** a redesign of the phase-attempt controller, or a scope larger than row 3 needs for VCM.A7 and the
`saturation_K.Tdew_z7_26atm` point plus sheet F6S.A4. If the smallest correct answer is to narrow row 3 (for example
defer the split-face interior β), say so and give the reason.

**Output:** a section §17 in `docs/derivations/W3-round1-rulings.md` (rulings (a)-(d), reasons, (d)'s measurement); a
revised work order W3-WO3a-R (files, exact acceptance in Am. 9 row 3's form, with the numbers above where they still
apply; what may move, what may not; the three pinned tests' fate); a DECISION line in `docs/W3_DECISIONS.md`.
Report 200-300 words: each ruling in one sentence, (d)'s answer with evidence, the WO's acceptance, any ADR
amendment needed.
