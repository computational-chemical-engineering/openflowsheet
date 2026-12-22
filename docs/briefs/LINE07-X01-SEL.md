# LINE07-X01-SEL: a unit and a property method of an installed plugin, selected by a user

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first:
Pre-1.0 policy, Code health, Before any push, Host runs). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x01sel`, branch `wp/X01-SEL`, from 7d981b9e (wp/F6-FIX, code complete). No push. **Never use `git stash`.**
Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log choices as `DECISION X01-SEL-n` in `docs/X01_DECISIONS.md` (new section at the end). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`. Temporary files only in `~/.cache/line07/x01sel/`. Several agents work at the same time, each in its own
worktree: touch no other worktree.

**Hard budget 110k context.** Read by function or section with `sed -n`/`grep -n`, never a whole large file or log. Commit at
each step. **Wide run:** once, at the final code head, only through `~/.cache/line07/wide.sh <tag> <test dirs and files>`, started
in the background from your worktree: it waits for one of two shared slots, runs two parallel parts plus F0 and prints one line
(details in `~/.cache/line07/<tag>/`). Before it, run only the test files you touch, one process.


**Why.** `docs/roadmap/roadmap.md:87` puts **X01 selectability** in 0.7 ("library-only providers and units become selectable"; from 0.5, R-1065) and no work order ever carried it (found by the release-notes audit, D10). Nobody has shown that a plugin's unit
runs through the application on the v2 route.

**Read:** R-1065 in `docs/decision-register.md`; `docs/X01_DECISIONS.md`; `docs-site/guide/plugins.md`; `examples/plugins`; `tests/test_x01_example_plugin.py`; ADR 0060 on packages, trust and quarantine; ADR 0065 D2 and D4 for a unit package.

**Task.** (1) **Measure first:** install the example plugin in a temporary environment or on the path as its test does, and use from it a unit and a property method in a v2 revision through `LocalApplication` (validate, solve, replay). Record what works and the
first refusal. (2) If the gap is small (lookup, listing, a lock entry, identity of plugin code in the data lock and `model_version`), close it, with a minimal plugin unit on the F6 framework as example and test. If it is large, stop with the
measured gap, a size estimate and what 0.7 can truthfully say; do not half-build it. (3) The guide page says what works.
**Trust stays:** nothing in a project or a revision may cause code to be loaded that the user has not installed and enabled; no weaker quarantine. State the test that shows it.

**Acceptance (judged on this alone):**
1. The measured table: step, plugin unit, plugin method, outcome and code.
2. If built: a plugin unit in a v2 flowsheet beside `std.*` units, VERIFIED through the public contract, replay MATCH with the plugin and a typed refusal without it or with a changed one; its code digest moves the run's identity.
3. A plugin that is installed but not enabled, and one with a duplicate id: typed refusals.
4. Built-in registry digests and all identities without a plugin unchanged; F0 PASS.
5. **Narrow tests only** (cores are scarce): the files you touch and their neighbours, `tests/f6 -k "public or signal or template or energy"`, `tests/test_f2*.py tests/test_f8_*.py
tests/test_msg_*.py tests/test_package_imports.py tests/test_f1_builtin_identity.py tests/test_perf2_reconstruct.py`, and `python scripts/corpus_identity.py --check`. No wide run: the orchestrator runs one on
the merged stack. Every file under 100 lines wide, whole-tree `ruff check .`, `ruff format --check .`, `mypy`.

**Report (at most 250 words):** head SHA; the table; what was built or the gap with its size; the trust test; what the notes may claim.
