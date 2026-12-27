# LINE08-X07B-8: the reactor environment on every platform

Build lane, `opus-engineer`. Worktree `.claude/worktrees/x07bwin`, branch `wp/X07b-WIN` (094a6263e). Do not spawn sub-agents, do not push, do not dispatch: the orchestrator does both. **Budget: 120k tokens planned, 200k hard stop** (then commit what is complete, write where you stopped, end). Read by `grep` and ranges. Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`, newest text in worktree d08f7c. Authority: `docs/design/X07b-c1-windows.md`, sections 2, 4 and 7 (row X07B-8); card `ofs-08-c1-windows` A is signed. X07B-7 (the kill chain) is built and passed on Windows: `docs/X07b_DECISIONS.md`, part X07B-7.

**Why.** `openflowsheet env build` for `c1.reactor` works on Linux only, and on no platform without a checkout. X07B-9 then runs the reactor on Windows; each Windows dispatch is scarce, so what can be found on Linux is found here.

**Do,** by the table of section 4:
1. **Paths:** `adapters/pymrm/env.py` and `pinned_program` in `adapters/experiments/backends.py` take the interpreter and `site-packages` from the existing `environments.layout` helper. The staging directory is `.partial-<random>`, without the environment's id.
2. **Export:** `-c core.autocrlf=false` on each git command that the table names. A test with a repository of its own shows that the exported bytes keep LF when the user's git configuration says `autocrlf=true`; show that it fails without the option.
3. **Bytecode:** `-B` wherever the built environment's Python is started on Windows (find each start, the handshake and `env verify` among them, and list them in the log). On Linux the command line stays as it is, byte for byte. A test shows that an import from a writable export leaves the tree hash unchanged with `-B`.
4. **Install:** `--only-binary=:all:`. A pin without a wheel for Windows, macOS arm64 or Linux aarch64 is a finding: check all 85 against the lock's hashes and the index, and list any.
5. **Rename:** `stage.rename` becomes `_platform.replace_file`.
6. **Overlay:** a byte-equal copy of `benchmarks/m01/reactor-overlay.json` ships in `adapters/pymrm/`, with its row in `SHIPPED_DATA` and in the package data; `env build` without `--overlay` works from an installed wheel, outside a checkout; the variant's `overlay_sha256` guards it, and a test keeps the two copies equal.
7. Section 4, "The child's variables on Windows" and "Identity": state whether X07B-7 built all of it; build what is missing. The refusal on Windows stays (X07B-9 lifts it).

**Unchanged, and proved:** `child.py`, `child_cont.py`, `reactor-env.lock`, the variants, stored results; on Linux x86-64 the child's command line, its variables and one fingerprint equal to those before (state the comparison); no experiment key moves on Linux.
**Acceptance, fixed now (Linux x86-64):** a fresh build into a new root of your own under `~/.cache/line07/x07b8/` gives the four hashes of section 2; `env verify` exit 0; `pytest -m pymrm tests/test_m02_pymrm_env.py` green; the tests you touch, `tests/test_x07a_platform.py`, `tests/test_t08_w2_inventory.py` and the other suites that name a file you change; ruff; mypy, also for `win32` and `darwin`; `codehealth diff` without an unexplained rise; `python scripts/corpus_identity.py --check` PASS. Whether it builds on Windows is not known after this order: say so, and name what X07B-9's first dispatch must print to judge it.
**Stop:** a hash of section 2 that differs; a child, lock or variant that would have to change; a new dependency.

**Do not touch** the user's existing environment under `~/.cache/openflowsheet/external` (reading is allowed): build in your own root.
**Speed.** Split slow test lists into independent parts, side by side within two processes; a script of yours ends in about a minute unless its answer needs more (the build is such a case; run it in the background).
**Runs.** `.venv/bin` of the root checkout first on PATH, `PYTHONPATH=src`, OPENBLAS, OMP and MKL threads 1, at most 2 processes, each through `~/.cache/line07/light.sh`. DECISION, FINDING and MEASURED lines in `docs/X07b_DECISIONS.md`, a new part X07B-8 at its end. Register numbers, if needed: R-1371, R-1372. Commits prefixed `X07B-8`, named paths, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes.
**Report (at most 250 words):** items 1 to 7; the acceptance with numbers; findings; what the first dispatch must answer; not verified.
