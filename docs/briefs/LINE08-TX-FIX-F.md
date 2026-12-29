# TX-FIX-F: what the join of the three fix orders shows (Opus)

Planned 120k tokens, hard stop 200k (commit what is complete, write where you stopped, end). Rules: `docs/LINE08_RULES.md` and
`docs/LINE07_RULES.md` of worktree d08f7c (read them there; edit nothing there). Do not spawn sub-agents. Do not push.
Worktree `txfixf`, branch wp/TX-FIX-F from 6cd244f80 (TX-FIX-C, D and E joined). Logs in `~/.cache/line07/txfixf/`.
Read of `docs/TX_DECISIONS.md` only the parts TX-FIX-C, TX-FIX-D (S1, S2, "What moved") and TX-FIX-E.

## Measured on the join (battery of 304 items, `~/.cache/line07/txjoin/out/bat/`)

Everything passes but these, and only the nine runs that TX-FIX-D named moved.

1. `tests/tx/test_submit_run_reversal.py::test_a_vessel_comes_to_rest`: no feed, no duty, 20000 s. The run reaches its horizon
   with `end` null, but the certificate is `FAILED`: `algebraic_rows`, `drum.route_vapor_0`, 1.9645 times its tolerance at
   t = 3508.970383 s; all other checks pass. D had `VERIFIED`: before C the certificate read these rows at a few instants only, now
   at every accepted step.
2. `tests/f7/test_dynamic_document.py`: `test_each_refusal_has_its_code_and_pointer[a time input on what a signal binds]` (two
   refusals in place of one) and `test_one_event_sets_one_target_once[parameter]` (`parameter_quantity_invalid` in place of
   `event_target_duplicate`): their values (a duty for an opening; 5.0 for an opening) are out of the domain since R-1457.

## Do, one commit each

1. **The vessel at rest.** First measure: the steps around 3508.97 s (flow, `held_back`, `unclosed`, `open_part`, what the law asks
   for, which path accepted the step). Reading, not measured: `RunState.leaves` asks for an amount above 0 at the present state, so
   from a state already on the bound `StepSearch._opens` is not asked, and a step whose flow is below 0 by less than counts as
   turned (`_still`) but by more than the row's tolerance is taken. Then repair the RUN so that every stored row holds within its
   own tolerance. **The certificate, its limits and the tolerances stay as they are.** If a run at rest cannot meet the row by a
   change of the run (for example since the pressure itself is only known to rtol), do not build a rule: write the
   measured case and at most two proposals in `docs/TX_DECISIONS.md`, leave the test red, and report it. Vary: rtol 1e-4 and
   1e-8, a second back pressure, a small duty that starts the flow again after the rest.
2. **The two tests.** Give them values inside the parameters' domains; no assertion changes. Say in the log why.
3. **The texts of L-TX-6 and the guide**, now that C and D are together: L-TX-6 says that the cause is unknown and that neither
   case has a test. State what C and D measured, name the two strict `xfail` tests (S7's end reason; TX-WO14-A). Generated pages
   by their generators only.

## Acceptance

- The two test files pass; `tests/tx` files that end in a reversal, a rest or a shut valve, `test_location.py`,
  `tests/f7/test_stepper.py`, `tests/f7/test_separated_contents.py`, and every file that imports what you changed.
- Hashes against `~/.cache/line07/txjoin/out/hash` with `~/.cache/line07/txwo14/cmp.py`: name each run that moves and why; none
  that ends as it should and holds its rows.
- `python benchmarks/tx/certificate_faults.py --check`: 0 of 18 wrong. ruff, format, mypy; `scripts/corpus_identity.py --check`;
  `scripts/generator_checks.py --affected wp/TX-FIX-C`; `codehealth diff --base wp/TX-FIX-C`: debt does not rise.
- Not the whole battery: the orchestrator runs it once more, with TX-WO17 on top.

Environment, slots and scripts: copy `env.sh`, `one.sh`, `bat.sh` from `~/.cache/line07/txjoin/` and change the paths; make the
folder `pt` first (its absence cost the join four failed items). Another engineer works in `txwo17`: leave their files and processes.

Report at most 200 words: what was measured, what changed, what moved, misses as misses, commits.
