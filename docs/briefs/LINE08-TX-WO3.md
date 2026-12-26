# LINE08-TX-WO3: the options, the policy `TX-dynamic-v1`, the codes

Build lane, `opus-engineer`. Worktree `.claude/worktrees/txwo3`, branch `wp/TX-WO3` (from `wp/TX`, 0a0444f50). Other engineers work in other worktrees; touch none. Do not spawn sub-agents, do not push.
**Budget: 150k tokens planned, 250k hard stop** (then commit what is complete, write where you stopped, end). Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`.

**Task.** Row WO3 of `docs/design/TX-design.md` section 9 (`:343`): section 4 as code. The numbers that TX-WO1a to WO2 pass as settings come from a registered policy document and a run's options.
**Read:** the note's section 4, 2.2, 2.4, 2.5, "Band" in 2.6; TXR-F3 in `docs/derivations/TX-registration.md`; in `docs/TX_DECISIONS.md` the lines that name WO3 (`:37`, `:93`, `:114`, `:157`); `src/openflowsheet/orchestrator/dynamic_policy.py`; `src/openflowsheet/dynamic/{weights,control,row_corrector,stepper,index}.py`; how a coded refusal enters the catalogue (last commit that added one).

**Beside you, a design round (D08-TX-R3) rules on:** the scale over which the error is judged, `event_noise` with a property kernel, a floor for the closure of a column that holds rounding only, the restart where an algebraic column jumps, a limit for a singular block. So:
- build the default `atol` as section 4 says (rtol times the kind's nominal), **in one function**, and `event_noise` and the certificate's number each as **one policy member**, so that a ruling changes one place;
- do not touch the restart, `regroup.py`, the ledger's closure or the limit of the singular block;
- register no hash of `TX-dynamic-v1` outside its own test, as a ruling may still move it.

**Work, one commit each.**
1. `TX-dynamic-v1`: `F7-dynamic-v1` plus `integrator`, `event_noise` and `certificate`, holding every number section 4 lists as no option. The settings classes take them from it; no number stays in two places. `F7-dynamic-v1`'s bytes and hash do not move.
2. `schemas/transient-options.schema.json` (closed, preview) and `dynamic/options.py`: section 4's table, defaults and ranges; the options with a problem's columns and kinds make the weights, by `blocks_of` and `owner_of`, `atol_columns` before `atol` before the default; `integral(<kind>)` for a rate state.
3. The codes: `tolerance_target_unknown(<name>)`, and the variants for the two reasons at `TX_DECISIONS.md:93`, with catalogue texts that say what the user can do. Then the pins that carry the catalogue, by their generators, in a commit of their own.

**Acceptance.**
- TXR-F3: on TX-4 a scalar atol of 1e-6 (mol, J, Pa alike) changes the step count by more than 2 or misses A1, while the options' own weights pass A1.
- Every refusal has a test: each value out of range, an unknown member, an `atol` kind that no column has, an unknown column.
- The registered cases of `tests/tx` give the same bits through the options and policy as through the settings they pass today; `tests/f7` passes unedited and `F7-dynamic-v1`'s bytes are equal.
- Each new test fails under a planted fault in a scratch copy: a range left open, the order of precedence turned round, a policy number changed.

**Stops.** A number or rule of the note's sections 2 to 4 that must change; two sources of one number that differ; a steady `model_version`, digest or pin that moves other than by the catalogue or `compiler_sha256`.

**Checks.** `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH`, `PYTHONPATH=src:tests/tx:tests/f7:tests`, OPENBLAS, OMP and MKL threads 1; runs through `~/.cache/line07/light.sh`; at the end `ruff check .`, `ruff format --check .`, `mypy`, `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base 0a0444f50 --head HEAD`, `python scripts/doc_pages.py --check`, then once on the clean tree `tests/tx`, `tests/f7`, `tests/test_msg_*.py` and the schema and surface suites. **The orchestrator does the wide run and the prepush.** Known red: `t07_reference`, `test_t08_w2_description_reviews`, and 2 strict xfails in `test_cubic_drum.py`.
Faults only in scratch copies (own folder by `mktemp -d -p ~/.cache/line07`); no commits while tests run; stop only your own processes, by id; no waiting loop in a second shell. New files at code health 9.0 or higher. DECISION, MEASURED and FINDING lines in `docs/TX_DECISIONS.md` as TX-WO3-n. Register numbers R-1327 to R-1330.
Commits prefixed `TX-WO3`, named paths, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes.
**Report (200 to 300 words):** TX-4's numbers first; the bit comparison; refusals; where a ruling of D08-TX-R3 would be entered (`file:line` each); decisions; not verified.
