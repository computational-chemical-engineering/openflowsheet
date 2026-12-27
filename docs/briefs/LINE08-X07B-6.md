# LINE08-X07B-6: what users and the evidence say of the optional environments on four platforms

Build lane, `sonnet-implementer`. Worktree `.claude/worktrees/x07b`, branch `wp/X07b` from a5958441e. No other agent works there. Do not spawn sub-agents, do not push. **Budget: 120k tokens planned, 190k hard stop** (then commit what is complete, write where you stopped, end). Rules: `docs/LINE08_RULES.md` (worktree d08f7c). Registers: R-1401, R-1402.

**What is true now** (sources: `docs/X07b_DECISIONS.md`; runs 52013540335 and 52048769117):
- The optimisation environment (`nlp`) builds, passes its tests and has a committed inventory record on Linux x86-64, Linux aarch64, macOS arm64 and Windows x86-64: `AUDITED_PLATFORMS`. No other platform is admitted (macOS x86-64 is refused, by name).
- Life-cycle assessment (`lca`): its four Brightway tests pass on the four.
- CoolProp: tested on Linux x86-64, Linux aarch64 and macOS arm64 (there but for one bitwise test, row X07a-L14, repaired after the run and not run there again). **On Windows it installs from PyPI and is not tested by us**: card `ofs-08-coolprop-windows` is open. Write the default (not tested on Windows), and put that statement in as few places as you can; list them in the log, so that a signed card changes them in one commit.
- Replay of an optimisation record is claimed on one platform identity; two amendments that carry it (ADR 0032 Amendment 2, ADR 0025 Amendment 1) are **Proposed**. No text says that they are accepted, and none promises replay between platforms.
- The C1 reactor environment on Windows is another branch (wp/X07b-WIN) and not part of this: its texts stay as they are.

**Do** (design section 8, row X07B-6):
1. The texts that still say Linux only: the list is under DECISION X07B-12-8 in `docs/X07b_DECISIONS.md`; check it with your own search (`grep -rniE 'linux[ -]only|only on linux|linux x86-64'` over `docs-site/`, `README.md`, `docs/support-matrix.md`, `src/openflowsheet/messages/`, `examples/`). The install page (how to build the environment per platform, with the commands as `openflowsheet.environments` really takes them: run them with `--help`, and the build itself once on Linux), the optimisation and limitations pages, the message `nlp_solver_unavailable`.
2. The support envelope and matrix through their generators (`scripts/t08_support_matrix.py` and what `generator_checks.yaml` names), the harvest rows, the release procedure's row for the job `environments`.
3. The evidence manifest under `evidence/X07b/<commit>/`, as `evidence/X07a` has it, `status: tested` and never `reviewed`: gates G1 to G7 each with its run and number; G7 for Windows as **not met, open card**; what was not run is said. Numbers are copied from logs and artifacts (`~/.cache/line07/x07b-env5/art/`, `~/.cache/line07/x07b4-env4/`), not from memory.
4. CHANGELOG, "Unreleased".

**Acceptance.** Every generator's `--check`; `tests/test_t08_w2_*.py`, `tests/test_m07a_harvest.py`, `tests/test_evidence_manifests.py`, the tests that read the pages you touch and the message catalogue; `generator_checks.py --affected a5958441e`; F0; ruff, mypy. In the log: each statement you changed with its source (file:line or run id), and how many statements about platforms you checked.

**Do not:** change code in `src/` except message texts; change an ADR; describe a platform as "supported" where the record says "tested" (use the words of `docs/support-matrix.md`).

**Runs.** `.venv/bin` of the root checkout first on PATH, `PYTHONPATH=src:scripts`, OPENBLAS/OMP/MKL threads 1, through `~/.cache/line07/light.sh` (never nested; put related tests in one call). Logs in `~/.cache/line07/x07b6/`. No em dashes. Plain words in the user pages: no work-order names.
**Log:** a part X07B-6 in `docs/X07b_DECISIONS.md`. Commit trailers as in the rules.
**Report (at most 200 words):** pages and generated files changed; where the Windows CoolProp statement stands; the manifest; tests; findings; head; not verified.
