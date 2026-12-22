# LINE07-F6-WO8: templates and flattening (ADR 0065 D13, E-F6-11)

Build lane, `opus-engineer` (identity: ids, hashes, `sources`; the F6 reviewer reads it). **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first:
Pre-1.0 policy, Code health, Before any push, Host runs). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6wo8`, branch `wp/F6-WO8`, from b8b45106 (wp/F6-WO7's head). No push. **Never use `git stash`.**
Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log choices as `DECISION F6-WO8-n` in `docs/F6_DECISIONS.md` (new section at the end). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`. Temporary files only in `~/.cache/line07/f6wo8/`. Several agents work at the same time, each in its own
worktree: touch no other worktree.

**Hard budget 150k context.** Read by function or section with `sed -n`/`grep -n`, never a whole large file or log. Commit at
each step. **Wide run:** once, at the final code head, only through `~/.cache/line07/wide.sh <tag> <test dirs and files>`, started
in the background from your worktree: it waits for one of two shared slots, runs two parallel parts plus F0 and prints one line
(details in `~/.cache/line07/<tag>/`). Before it, run only the test files you touch, one process.

**Authority:** ADR 0065 D13 (`docs/adr/0065-F6-unit-model-framework.md` :384-392), E-F6-11 (:554), "New catalogue codes"; ADR
0062 D11's `template` slot; the frozen shape in `/home/eajfpeters/Code/OpenFlowsheet/docs/derivations/L07-SPEC1-rulings.md` §3.3
row 7. The scaling measurement (E-F6-15, `scripts/f6_scaling.py`) is the next work order, not this one. A question D13 does not
settle: take the reading that moves no existing byte, log it, carry on; a scientific or identity ambiguity: STOP and report.

**Facts established.** Nothing of D13 is built: no code for `template_unavailable`, `template_cycle` or `template_port_unknown`
under `src/`; today an instance with `template` is refused `construct_unavailable(template:<i>, F6-WO8)` (find where).

**Task.** `units_v2/templates.py`: the closed shape `{revision: <content_hash>, ports: {<exposed>: "<inner>.<port>"}, parameters:
{<exposed>: "<inner>.<parameter>"}}` in the v2 schema; at bind time the template revision is read from the project store and
flattened: ids `<outer>/<inner>`, recursively, depth <= 8; exposed ports replaced by the inner endpoints; inner specifications
kept with prefixed targets; exposed parameters override the inner values; each flattened instance's template hash enters
`sources`. The flattened revision is derived, never stored: a run's record, replay and certificate name the authored revision.
Checkpoints: (i) schema and pure flattening, (ii) binding, store lookup, refusals, (iii) a run end to end, (iv) gates.

**Acceptance (judged on this alone):**
1. E-F6-11: a two-level template flattens to stable ids; permuting inner arrays or flattening again changes no id; renaming the
   outer instance changes only prefixes.
2. Refusals with exact codes and arguments, one test each: `template_cycle(<hash>)` (direct and through a second template), depth
   above 8, `template_unavailable(<hash>)`, `template_port_unknown`, an unknown exposed parameter, a specification target or
   connection that names an inner id not exposed.
3. A flowsheet with a template instance and the same flowsheet written flat, with the flattened ids by hand, give the same solved
   x and property values bitwise; where identity differs (`sources`, revision hash), name the fields. The template run is
   `VERIFIED` and replays `MATCH`.
4. A revision without a template: canonical bytes, `content_hash` and `model_version` unchanged (F0, and one test).
5. complete `tests/f4`, `tests/f5`, `tests/f6`, `tests/w3`, `tests/x08`, the surface suites (`tests/test_t07_*.py
   tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`), `tests/test_f2*.py`, `tests/test_msg_*.py`,
   `tests/test_package_imports.py`, `tests/test_f1_builtin_identity.py`, `tests/test_perf2_reconstruct.py`, F0;
   `scripts/msg_catalogue.py check`, `scripts/registry_builtin.py --check`, `scripts/doc_pages.py --check`,
   `scripts/coverage_matrix.py --check`; mypy on touched modules; whole-tree `ruff check .` and `ruff format --check .`. **Name
   every failing test id**, also one you believe is inherited, and show that it fails at your base.
   A schema or catalogue digest that moves is registered in the same commit with its cause. No existing case moves.
6. `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base b8b45106 --head HEAD`: `templates.py` at health >= 9.0, no other file rises without a logged reason.

**Report (at most 300 words):** head SHA; items 1-6 with numbers; pins (old -> new, cause); test counts and failing ids; DECISIONs;
whether the registered shape held unchanged (it decides the freeze of slot 7); what the scaling work order can build on.
