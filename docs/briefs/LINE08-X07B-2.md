# LINE08-X07B-2: `openflowsheet.environments`: locks, build, verify

Build lane, `opus-engineer`. Worktree `.claude/worktrees/x07b`, branch `wp/X07b` (head dfc868260). Other engineers work in other worktrees; touch none. Do not spawn sub-agents, do not push.
**Budget: 170k tokens planned, 250k hard stop** (then commit what is complete, write where you stopped, end). Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`.

**Task.** Row X07B-2 of `docs/design/X07b-environments.md` section 8: sections 4.1 to 4.3 as code and locks, and the callers of the two bash scripts moved.
**Read:** the note's sections 2, 3.1, 3.3, 4.1 to 4.3, 4.5, 6 (G3) and 10; `docs/X07b_DECISIONS.md` X07B-1-4, -5, -6 (not its tables); `scripts/build-m03-ipopt-env.sh`, `scripts/build-lca-env.sh`, `scripts/m03_nlp_check.sh`; `src/openflowsheet/run/platform_refs.py`.

**Work, one commit each.**
1. `openflowsheet/_platform.py`: `PLATFORM_IDS`, `platform_id()`; `platform_refs` and `closure.running_platform()` use it. The Linux x86-64 string does not change.
2. The locks as package data. Linux x86-64 is **not solved again**: today's 41 packages with the SHA-256 values of `ipopt-inventory-x86_64.json`. The other three are solved as 4.2 says; Windows takes the `flang` MUMPS build and must hold no MKL. `nlp.pip.lock` with every platform's wheel hashes; `trust-region.pip.lock`; `lca.pip.lock` moved; `micromamba.json`.
3. `build`, `verify`, `lock` as 4.3 says, standard library only.
4. The callers moved (`m03_nlp_check.sh`, `release_rc_local.py`, `generator_checks.yaml`, the inventories, tests, `docs/reference-environments.md` and the other pages that give the commands), the two scripts and the superseded lock files removed. Records of past releases and evidence (`release/lines/`, `release/rc-trees/`, `release/acceptances.md`, `evidence/`) are history: not edited. If a test reads a removed file through such a record, say so and keep that file.

**Not here:** the check of the record in `audited_solver`, `environment_problems`, the schema member, the `nlp` extra (X07B-3); the CI job (X07B-4); CoolProp's hashes (X07B-5); the public texts "through Pyomo" (X07B-6).

**Acceptance.**
- G3 on Linux x86-64, as written: two builds at two prefixes, `verify` 0 for both, equal conda and pip sets; one flipped lock byte, and one removed package, each give 1.
- The nine modules of `m03_nlp_check.sh` pass in a newly built environment (217 passed in the old one on 12-26), and `test_e01_b_brightway.py` in a newly built `lca`.
- A built wheel holds the locks, and `build --project <wheel>` works from it outside the checkout.
- Unit tests in the default suite, without network: lock parsing, a missing hash refused, platform choice, `environment_unsupported_platform`, an existing prefix refused, a failed build leaves no prefix, `verify`'s refusals.
- For the three other platforms: the solve's result and a check that every URL and hash in the lock answers (HEAD or index), no more. **State them as not built.**

**Known facts.** `.venv-nlp` and `.venv-lca` of the root checkout are in use by other work: read and run them, never change or replace them; the scripts keep their default paths. Build only in your own folder (`mktemp -d -p ~/.cache/line07`) and remove it at the end. Network is allowed for conda-forge, PyPI and the micromamba release, nothing else. The card on Microsoft's runtime terms is open: the Windows lock may be made, no Windows support is claimed.

**Stops.** A Linux x86-64 package set that differs from today's; a Windows solve that needs MKL; `--relocate-prefix` that does not work on Linux (try the note's fallback, then report); a licence that section 4.5 does not cover.

**Checks.** `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH`, `PYTHONPATH=src:tests`, OPENBLAS, OMP and MKL threads 1; runs through `~/.cache/line07/light.sh`; at the end `ruff check .`, `ruff format --check .`, `mypy`, `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base dfc868260 --head HEAD`, `python scripts/doc_pages.py --check`, then once on the clean tree the packaging, release, generator and import-boundary tests, those that name `nlp`, `platform` or `environment`, and the surface suites. **The orchestrator does the wide run, F0 and the prepush.** Known red on `main`: `t07_reference`.
Faults only in scratch copies; no commits while tests run; stop only your own processes, by id; no waiting loop in a second shell. New files at code health 9.0 or higher. DECISION, MEASURED and FINDING lines in `docs/X07b_DECISIONS.md` as X07B-2-n. No register entries (say if one is needed).
Commits prefixed `X07B-2`, named paths, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes.
**Report (200 to 300 words):** G3 first; the two test counts; the wheel; the three other locks (packages, any licence question, not built); what was removed and what had to stay; decisions; not verified.
