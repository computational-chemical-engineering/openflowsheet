# LINE07-X08-WO4-B (W2): native phase-boundary failures made diagnostic, Parts A and B (Codex R6, LINE07-CR-1)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` on main (read it
first). **Never use `git stash`.** **Hard budget 150k context**: read by line range, never whole files. Two parts with
commit points; if you reach about 110k after Part A, commit, write where you stopped in `docs/F6_DECISIONS.md`
`## X08-WO4-B`, and end. No push. Report 200-300 words.

This order continues X08-WO4, which stopped after step 0 (its class table is committed in `docs/F6_DECISIONS.md` on
wp/X08, section `## X08-WO4`, lines about 3416-3476; read it first). The design questions Q0-Q3 it raised are ruled
in the X08 review (`docs/reviews/X08-review.md` on wp/X08, **§ Rulings 1, lines 87-141: binding, read it whole**).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, base **X08-WO5's head**
(`git log -1`; name it in your log). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`. Scratch `~/.cache/line07/x08-wo4b-scratch/`. Nobody else works in the tree.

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

- The class table (X08-WO4 step 0) stands: no native point reaches the legacy region carriers; the route is
  `run_v2_compiled` -> `phase/contract.solve` (`application/v2_compiled_run.py:1290`). Verify any line before relying
  on it.
- Ruling 1 (review §1) fixes: carrier `ContractResult` (`phase/contract.py:311`) and `AttemptRecord` (:293), read off
  `V2CompiledRun.result`; three new fields `AttemptRecord.observations` (keys `iota:<point>:<label>`,
  `tm_min:<point>`, `swapped_row:<row>`, `amount:<point>:<label>`, `residual_norm`), `ContractResult.nearest`
  (`NearestResult | None`: `attempt`, `kind` in {`converged_attempt`, `accepted_step`}, `x`, `signature`,
  `residual_norm`), `AttemptRecord.notes` (rendered catalogued codes, incl. the new notice `root_absent(<point>,
  <label>, <root>)`, ADR card text 64-e in the review's "ADR card texts" section); the uncoded `FlashError` at
  `phase/multiphase.py:222` takes the code as its message prefix; the class map (wrong regime / zero flow / ambiguous
  / numerical) as in ruling 1. All three fields are excluded from `render()`, every hash, certificate, R0
  projection and bundle. Bundle v2 gains nothing (a 0.7 limitation; 0.8 by default).
- wp/X08 at 359cccf6 (battery `x08-close`, `~/.cache/line07/x08-close.sh`): 5765 passed, 7 xfailed, 0 failed; slice
  8/8; F0 9/9; matrix 50/53 (GATE `matrix=1` for exactly the three pr-c1 misses, pending a card); `compiler_sha256`
  cfbfa5a5; `registry_sha256` 26ea37e9. X08-WO5 does not move either hash (check `git log` and its log section).

## Rejected (do not reopen)

`FailureBundle`, `RegionAttempt.observations`, the region partial checkpoint or `merge_best_iterate` as carriers
(ruling 1 Q0, Q2); a bundle v2 artifact for a native failure; a new cause word to tell wrong regime from zero flow
(the coordinate kind does it); `root_switch` for an absent root; changing a solver, the stability layer, the RR or any
unit's equations; editing a tolerance or a registered value; computing a new number in the solver for `observations`.

## Task (commits `X08-WO4-B: ...`)

**Part A.** `tests/f5/test_boundary_diagnostics.py`: one parametrized, replayable test (deterministic inputs, no
wall-clock, no randomness) over the step-0 table's producible cells (both paths MG-VB, PR-LB, both perturbations,
four classes), reading `ContractResult` only. It asserts (1) the four classes are told apart by the carrier alone,
through ruling 1's class map, and (2) each diagnostic item (decisive value, signature, attempted restart, nearest
valid result) with its value. Items Part B fills are strict xfails at this commit. Commit.

**Part B.** Add the three fields and fill them per ruling 1; add `root_absent` to
`src/openflowsheet/messages/catalogue/notices.yaml` (complete, with prose) and to the released-codes list if notices
are listed there; prefix the `multiphase.py:222` message; convert every Part A xfail. A strict xfail remains only for
a cell the table marks not producible (MG root ambiguity), naming its reason. Commit.

## Acceptance (judged on these alone)

- **C1.** The test separates the four classes on both paths and both perturbations for every producible cell (count
  of cells, count of classes told apart, reported).
- **C2.** Every item asserted with its value and passing; every remaining xfail strict with its reason.
- **C3.** A mutation per class (relabel one class's code in the test's class map, or drop one item from the
  carrier) fails the test; reported.
- **C4.** `compiler_sha256` moves (`phase/` is in COMPILER_MODULES): register it with its cause as a DECISION; the
  message-catalogue sha moves: registered likewise; `msg_catalogue.py check` PASS. **No certificate, R0, bundle,
  replay or served-digest byte moves; any such move is a STOP.** F0 PASS; `scripts/slice_e2e.py` 8/8;
  `scripts/slice_e2e.py --case x08-decanter` 2/2.
- **C5.** The battery: copy `~/.cache/line07/x08-close.sh` to `~/.cache/line07/x08-wo4b.sh` (tag `x08-wo4b`; add
  `tests/f5/test_boundary_diagnostics.py` only if `tests/f5` is not already in it), run
  `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-wo4b bash ~/.cache/line07/x08-wo4b.sh` in the
  background (about 2 h) and wait for its one completion notice, no polling: GATE all 0 but `matrix=1`; pytest 0
  failed; matrix 50/53 with exactly the three pr-c1 misses.
- A miss is a STOP: commit what is complete, log where you stopped, report.

## Report (200 to 300 words)

Commits; C1-C5 each met or missed with its numbers; hash moves old -> new; DECISIONs; findings; tokens used.
