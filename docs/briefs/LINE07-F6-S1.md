# LINE07-F6-S1 (SL-11): the v2 unit compiler (split of ADR 0065 WO4; E-F6-17, E-F6-8)

Build lane, `opus-engineer` (identity: structure v2; numerics: compiled rows and Jacobians). **Do not spawn
sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first; it binds you). No push, merge, tag or dispatch,
no LLM session or billed call. **Never use `git stash`.** Budget about 150k context: at the cap commit what is
complete, log where you stopped in `docs/F6_DECISIONS.md`, and end. Commit named paths only, messages prefixed
`F6-S1`, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6`, branch `wp/F6`, HEAD 73538cb8 (F6-WO1, WO2;
merged wp/F5 670b2cfd: F4 through F4-FR1, F5-S2a, chain links c_14, c_15; served digest D_15). Read
`docs/F6_DECISIONS.md` first. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`. Another agent works in the f5 worktree: do not touch it.

## Specification

- The slice note `docs/derivations/LINE07-slice.md`: §4 row SL-11 and its detail bullet (`units_v2/{binding,compile,
  points,forms}.py`, `compile/structure_v2.py`; `points.py` the D6 handle; `forms.py` only the trigger,
  exact-dormancy test and coordinate values (D-S4); the `configuration` source applies v1's constants rule to v2:
  locate it first, P6 open row 4: `application/coupled_run.py:187`, `:195`, `:571`; `binding.py` provides
  `validation_context(revision)` and `admit(revision)`, used only from tests until SL-18; constructs not built are
  refused per I4: `expression:<id>` (F6-WO3), `template:<i>` (F6-WO8), `energy:<c>`, `signal:<c>` (F6-WO7),
  `legacy_unit:<model>` (F6-WO6)); decisions D-S4 (§3, line ~94: register `zero_flow_form` here) and D-S5 (no public
  operation runs a v2-compiled document until SL-18); §2 invariants.
- ADR `docs/adr/0065-F6-unit-model-framework.md`: D5 (sides, :160-176), D6 (state points, raw reads, the no-read
  rule), Work orders row 4 (:502), Exit tests E-F6-8 (:440, Q5.A8 with its mutation control) and E-F6-17 (:469).
- **The F4 review's F-5** (`git show wp/F4:docs/reviews/F4-slice-review.md`, lines 58-63): assert that the v2
  compiler's self-hash closure holds `material/{model,point_solve,scales}.py`.
- I8: registering `zero_flow_form` (F1 built-in) moves `registry_sha256`: register it here. A served-digest move:
  **stop and ask** (next free: R-1080; c_16 is reserved for Amendment 10's form, not built yet). An F0 move is a stop.

## Acceptance (judged on this alone)

1. `tests/f6/test_compile.py`: probe rows bitwise equal to hand-written rows, value and Jacobian (count printed).
2. `tests/f6/test_structure_v2.py`: E-F6-17 (`model_version` moves on each listed change and not on a numeric
   parameter value, which moves `constants_sha256`); F-5's closure assertion.
3. `tests/f6/test_no_read.py`: E-F6-8 (Q5.A8) with its mutation control failing.
4. The I4 refusals typed and catalogued; `zero_flow_form` registered, move logged.
5. F0 PASS (nine checks); surface suites, `tests/f4`, `tests/f5`, `tests/f6` pass (run once in full after the last
   change); ruff, ruff format --check and mypy clean on touched files. Tree clean.

## Stops

As the rules; plus: an F0 move; a served-digest move (ask); a need to edit `material/point_solve.py` or
`orchestrator/region.py`.
