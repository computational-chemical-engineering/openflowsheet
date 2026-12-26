# LINE08-F7-FIX-B: three rulings on F7's loop

Build lane, `opus-engineer`. Worktree `.claude/worktrees/f7`, branch `wp/F7` (head 8f8f7bf05). Other engineers work in other worktrees; touch none. Do not spawn sub-agents, do not push.
**Budget: 120k tokens planned, 200k hard stop** (then commit what is complete, write where you stopped, end). Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`.

**Task.** Row F7-FIX-B of section 9 of the TX design, by the text "Rulings on F7's loop" at the end of its section 7: `git show wp/D08-TX3:docs/design/TX-design.md`. The findings are F7-FIX-A-4, -5 and -8 in `docs/F7_DECISIONS.md`.
1. **Singular algebraic block:** `check_algebraic` refuses `dae_index_unsupported` at an estimate of `None` or below 1e-15; between that and 1e-8 the notice stays. The limit stands in one named place with the reason (singular blocks at most 3.1e-17 over 1200, sound ones at least 1.0e-10).
2. **The exact zero passed on:** at the end of every converged step and held solve, before anything reads the state, each unit whose zero form is present and whose inlet amounts are all exactly 0 gets +0.0 in all its outlet amounts, in plan order. A unit whose inlet has an amount, however small, is not touched.
3. **Two attributes exchanged:** refused `differential_map_invalid(column_index, <instance>, <row>)` when the index of the column's variable id is not the text in the brackets of its row's id.

**Acceptance.**
- A block with a dependent row (rounded) is refused; the registered vessel at 1.0e-10 keeps its notice; no sound start of `tests/f7` is refused.
- Feed, `std.heater`, drum with ramps of 100 and 0.01 mol/s to 0 at 5 s: one change of form each, 20 solves for 20 steps (81 and 111 today); a chain of two heaters; a feed that comes back wakes them as today. Both orders.
- Two attributes exchanged are refused; every built-in unit and every valid fixture binds.
- Without each repair its test fails, shown in a scratch copy. **All other numbers of `tests/f7` bit-equal**, the resume tests of F7-WO8 included (a checkpoint is written after the zeros are set: say where).
**Stops.** A steady `model_version`, digest or state that moves other than by `compiler_sha256` (then its pins in one commit with a proof, as F7-FIX-A-PIN); a rule of the text that must change.

**Checks.** `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH`, `PYTHONPATH=src:tests/f7:tests`, OPENBLAS, OMP and MKL threads 1; runs through `~/.cache/line07/light.sh`, independent files side by side; at the end `ruff check .`, `ruff format --check .`, `mypy`, `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base 8f8f7bf05 --head HEAD`, `python scripts/doc_pages.py --check`, then `tests/f7`, `tests/test_f7_*.py`, `tests/test_msg_*.py`, `tests/f6/test_structure_v2.py`, `tests/test_perf2_reconstruct.py`, `tests/test_t07_global_state.py` and `tests/f5/test_phase_report.py` on the clean tree. **The orchestrator does the wide run, F0 and the prepush.** Known red: `t07_reference`, `test_t08_w2_description_reviews`.
Faults only in scratch copies (own folder by `mktemp -d -p ~/.cache/line07`); no commits while tests run; stop only your own processes, by their own id, never by pattern or parent; no waiting loop in a second shell. DECISION, MEASURED and FINDING lines in `docs/F7_DECISIONS.md`, part F7-FIX-B. Register numbers R-1339 to R-1341.
Commits prefixed `F7-FIX-B`, named paths, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes.
**Report (at most 250 words):** per item the number; bit equality; what moved; decisions; not verified.
