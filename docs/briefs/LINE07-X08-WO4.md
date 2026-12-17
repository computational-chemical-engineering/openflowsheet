# LINE07-X08-WO4 (W2): native phase-boundary failures made diagnostic (Codex R6, DECISION LINE07-CR-1)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` on main (read it
first). **Hard budget 150k context**: read by line range, never whole files. Three parts with commit points; if you
reach about 110k after a part, commit, write where you stopped in `docs/F6_DECISIONS.md` `## X08-WO4`, and end; the
rest runs from this brief as X08-WO4-B. No push. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, base **X08-WO3's head**
(964e4e6b or later; `git log -1` and name it in step 0). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. Scratch
`~/.cache/line07/x08-wo4-scratch/`. Nobody else works in the tree.

## Binding (read these lines only)

- `docs/LINE07_DECISIONS.md` (main) lines 1565-1572: DECISION LINE07-CR-1, the acceptance this WO implements.
- `docs/reviews/EXT-codex-project-review.md` (main) line 112: review item 6, the success line.
- `docs/adr/0064-F5-phase-equilibrium.md` (main) D4 lines 69-73, D5 75-79, D7 90-98, new codes 135-139.
- `docs/derivations/X08-decanter-registration.md` (worktree) line 95 (MG-VB), line 111 (PR-LB), line 200 (X08.A9).
- `tests/f5/test_indicators_cgt1.py:223` `test_e_f5_7_boundary_paths` (both paths; VALUES keys
  `MG_VLE_BOUNDARY_PATH`, `PR_LLE_BOUNDARY_PATH`): reuse its methods and states, do not restate the numbers.
- Records that already carry diagnostics: `src/openflowsheet/orchestrator/region_result.py:25` (`RegionAttempt`:
  signature, outcome, reason, observations at :37 "the admissibility value, the offending value of a refused
  opening"), `:42-44` (partial checkpoint), `:57` (`RegionResult`); `src/openflowsheet/verify/failure.py:129`
  (`FailureBundle`: attempt_tree, observations, best_checkpoint, suggested_actions), `region_bundle` :284,
  `refusal_bundle` :420; `src/openflowsheet/orchestrator/region.py:1041-1042`, `:304-306` (kernel refusal to
  EVALUATION_ERROR), `:1067` (`_append_attempt`), `:1091`.
- Emitters a boundary path reaches (recon at 964e4e6b; verify each line before relying on it):
  `models/thermal/kernel.py:552` `phase_regime_mismatch` (code and stream only);
  `orchestrator/region_screen.py:154-156`, `:243-246` (screen: `invalid_trial_state`, flash status);
  `phase/indicators.py:25, :73-78, :284` `indicator_untracked` (point, phase only);
  `phase/multiphase.py:222, :320` (root absent), `:486`, `:498`; `phase/flash.py:127-197` (`flash:zero_flow`,
  non-finite amounts), `:329`, `:348`, `:368`, `:381`, `:401`; `phase/contract.py:141, :768` (zero-flow contract
  refusal); `numerics/newton.py:314`, `:733-737` (LINE_SEARCH_FAILED, EVALUATION_ERROR, LINEAR_SOLVE_FAILED).
- Catalogue: `src/openflowsheet/messages/catalogue/refusals.yaml` (`phase_regime_mismatch` :18,
  `inadmissible_phase` :661, `zero_flow_*` :1695-1713) and `released-codes.txt` in that directory.

## Facts

- No existing test distinguishes the four classes (recon). `test_e_f5_7_boundary_paths` asserts only ι's sign change
  and the located T (1e-8).
- The phase service's refusals (`FlashError`, `FlashRefusedError`) carry a message only. The decisive value exists in
  `RegionAttempt.observations` for a refused opening, and the signature and `tm_min` exist in `phase_report`, which
  is built for the certificate only.
- "Nearest valid result" exists under other names: the partial checkpoint (`region_result.py:42-44`, K03 §12.5),
  `FailureBundle.best_checkpoint`, `merge_best_iterate` (`orchestrator/merge.py:225`). Use these; do not invent a
  new notion.
- X08-WO3's battery at 964e4e6b: 5014 passed, 7 xfailed, 0 failed; slice 8/8; case 2/2; matrix 26/55 (`matrix=1` is
  E-F6-4's standing miss); `compiler_sha256` 276e03ae; `registry_sha256` 04e2648c.

## Rejected (do not reopen)

A new refusal code or a new field meaning without the design lane (DECISION LINE07-CR-1: such a part becomes a design
question for the X08 reviewer pass, written in the log, with the test for it a strict xfail naming the question);
changing a solver, the stability layer, the RR or any unit's equations; editing a tolerance or a registered value.

## Task (commits `X08-WO4: ...`)

**Step 0 (no code).** A table in `docs/F6_DECISIONS.md` `## X08-WO4`: rows = the four classes (wrong regime, zero
flow, ambiguous phase or root, numerical failure) x the two paths (MG-VB, PR-LB) plus one perturbation of each path
(your choice, stated: e.g. z or P moved so the boundary T shifts); columns = how the class is produced at that path
(state, spec or mutation), the emitter `file:line` it reaches, the code it surfaces with, the public carrier
(`FailureBundle` field or `phase_report`), and for each of the four diagnostic items (decisive stability or
admissibility value; phase signature; attempted restart; nearest valid result) "carried", "absent, fillable in an
existing field" or "needs a new semantic". A class that cannot be produced at a path without a new code: that cell
says so and its row becomes a design question. Commit the table.

**Part A.** `tests/f5/test_boundary_diagnostics.py`: one parametrized, replayable test (deterministic inputs, no
wall-clock, no randomness) that runs each producible cell of the table and asserts (1) the four classes are told
apart by the surfaced code/carrier alone (a class map in the test, from the catalogue codes), and (2) each diagnostic
item the table marks "carried" is present with its value. Items marked "absent, fillable" are strict xfails in Part A.
Commit.

**Part B.** Fill each "absent, fillable" item in the existing field the table names (for example the admissibility
value or `tm_min` into `RegionAttempt.observations`; the signature from the attempt; the restart from the attempt
tree; the nearest valid result from the partial checkpoint), and convert those xfails. Every change keeps serialized
certificates, R0 projections and replay identities of currently passing cases byte-identical; any digest that moves
is a STOP (write it and end). "Needs a new semantic" items stay strict xfails naming design question
`X08-WO4-Q<n>`, logged for the reviewer pass. Commit.

## Acceptance (judged on these alone)

- **C0.** Step 0's table committed; every cell filled; base head named.
- **C1.** The test separates the four classes on both paths and both perturbations, for every producible cell
  (count of cells, count of classes told apart, reported).
- **C2.** Every "carried" or "absent, fillable" item asserted with its value and passing; every remaining xfail is
  strict and names a logged design question.
- **C3.** A mutation per class (relabel one class's code in the test's class map, or drop one item from the
  carrier) fails the test; reported.
- **C4.** `compiler_sha256` 276e03ae and `registry_sha256` 04e2648c unmoved, or each move named with its cause and
  logged as a DECISION; F0 PASS; `scripts/slice_e2e.py` 8/8; `scripts/slice_e2e.py --case x08-decanter` 2/2.
- **C5.** The battery `.claude/skills/line07/run.sh x08-wo4 bash ~/.cache/line07/x08-wo4.sh` (copy
  `~/.cache/line07/x08-wo3.sh`, replacing `x08-wo3` by `x08-wo4`; add `tests/f5/test_boundary_diagnostics.py` only if
  `tests/f5` is not already in it): GATE all 0 but `matrix=1`; pytest 0 failed; matrix 26/55. Run it in the
  background (about 2 h) and wait for its one completion notice; no polling.

## Report (200 to 300 words)

Commits; C0-C5 each met or missed with its numbers; DECISIONs; design questions `X08-WO4-Q<n>` (one line each);
findings.
