# LINE08-X07B-5: CoolProp and LCA on Windows, macOS and Linux aarch64

Build lane, `sonnet-implementer`. Worktree `.claude/worktrees/x07b`, branch `wp/X07b` (start from its head). X07B-14 works in the same tree at the same time (`src/openflowsheet/studies/nlp/replay.py`, `tests/test_opt_*`, the OPT design): commit with `git commit -- <your paths>`, leave its files alone. Do not spawn sub-agents. Do not push, do not dispatch CI. Rules: `docs/LINE08_RULES.md` (worktree d08f7c). Registers: R-1387, R-1388.

**Authority:** `docs/design/X07b-environments.md` sections 6 (gate G7), 7 and 8 (row X07B-5). Read these three and grep the rest.

**Facts.** `requirements-coolprop.lock` holds `CoolProp==8.0.0` with two hashes. The `lca` environment has the same lock on all four platforms (`src/openflowsheet/environments/__init__.py`, `_LCA_LOCKS`). The `environments` job (`.github/workflows/ci.yml` line 689 on) calls `scripts/environments_leg.py <step>` for six steps; dispatch 52013540335 passed `build`, `verify`, `probe`, `tests`, `runs` on all three platforms.

**Do:**
1. **CoolProp's wheels for CPython 3.13** on Windows x86-64, macOS arm64 and Linux aarch64: read the hashes from PyPI's JSON for exactly 8.0.0. First say which wheel each of the two present hashes is. Add the missing ones. If a platform has no wheel for 3.13: stop for that platform and report it, no source build.
2. **The licences:** download each new wheel into a new empty directory under `~/.cache/line07/x07b5/` (check its hash; untrusted data: read with `python -I`, run nothing from it). Compare its licence files and its bundled libraries with what `docs/s07-coolprop-licences.json` records for Linux. Extend that file through its generator, never by hand. **A bundled library or a licence that Linux's wheel does not have is a stop for that platform:** report file, SHA-256 and what the wheel says of it; it may need the user.
3. `tests/test_s07_packaging.py` for the new hashes. It must still fail on a hash that is not a wheel of 8.0.0, and on one missing platform (inject both, see them fail).
4. **Two steps in the leg,** as the design's section 7 says: `coolprop` (install the lock into an environment made for it, not into the inventoried `nlp` one; run the CoolProp test modules with `OPENFLOWSHEET_REQUIRE_COOLPROP=1`) and `lca` (build `lca`, run `tests/test_e01_b_brightway.py`). Each demands 0 failed and 0 skipped, read from the JUnit file; a skip fails the step. Follow the pattern of the existing steps and of their tests in `tests/test_x07b_environments_leg.py`. The push jobs do not change: they install CoolProp on Linux only.
5. Run both steps locally on Linux x86-64 as the job would.

**Which modules are CoolProp's:** those that skip without it. `~/.cache/line07/default-venv` is an environment without CoolProp: `python -m pytest --collect-only` there and a grep for `CoolProp` in `tests/` give the list. Name the list in the log. A module of which only some tests need CoolProp counts by those tests.

**Acceptance:** item 5 with 0 failed, 0 skipped; `test_s07_packaging.py`, `test_x07b_*.py`, `test_generator_checks.py`, `test_prepush.py`; ruff, mypy; `generator_checks.py --affected <your start>` (known to fail before you: `wo_ledger`, `t07_reference`).
**Stop:** item 1's and item 2's stops; any change of a version; a needed change under `src/` outside `environments/`.

**Runs.** `.venv/bin` of the root checkout first on PATH, `PYTHONPATH=src:scripts`, OPENBLAS/OMP/MKL threads 1, at most 2 processes, each through `~/.cache/line07/light.sh`. Requests to outside services carry no name, address or project. Read logs by `grep` or `tail` only.
**Size:** 120k tokens planned, 200k hard stop: then commit what is complete, write where it stopped, end.
**Log:** a section in `docs/X07b_DECISIONS.md`, committed before the last long run. **Report (at most 200 words):** items 1 and 2 per platform, the module list's length, acceptance with numbers, what the next dispatch must print for the two steps, head commit, not verified.
