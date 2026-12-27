# LINE08-X07B-D2: a design for running `c1.reactor` on Windows

Design lane, `architect`. Worktree `.claude/worktrees/x07b`, branch `wp/X07b` (its head). A build order may work on the same branch: write only the files named here. No production code. Do not spawn sub-agents, do not push.
**Budget: 80k tokens planned, 140k hard stop** (then commit what is complete and end). Read by `grep` and ranges. Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`.

**Why.** The user signed choice C of card `ofs-08-x07b-platforms`: have a design written for running `c1.reactor` on Windows in 0.8 (R-1343), and noted: "In general I want all features available everywhere". Building it is a separate decision, so the design must let the user choose.

**Known.** ADR 0033 D1 and D2: a child process per attempt, SIGTERM, 2.0 s, SIGKILL, the worker as a process-group leader, the child's stdin as a lifeline; profile `external-subprocess-v1`; Windows refused before spawn (`src/openflowsheet/adapters/external/launcher.py`, `src/openflowsheet/_platform.py`, `adapters/pymrm/{env,child}.py`, `tests/test_m02_kill_chain.py`).
`reactor-env.lock` installs on all four platforms by its hashes (index, not run). The child imports numba, numpy, scipy and pymrm. No Windows machine is here: only GitHub's runners, on dispatch.

**Decide and write** `docs/design/X07b-c1-windows.md` (at most 200 lines), and ADR 0033 **Proposed** Amendment text in it:
1. Each link of the kill chain on Windows: what takes its place (Job Objects with kill on close, `CTRL_BREAK_EVENT`, `TerminateProcess`, the lifeline), through ctypes or an existing dependency, and what X07a's job worker already has. What stays weaker than on Linux, said plainly.
2. The environment: `env build`, paths, the scrubbed environment variables Windows needs, numba's cache, the `git archive` export and line ends in hashed files.
3. What a result on Windows may claim: the reactor is measured on one x86-64 machine only (limitations L44). Which checks admit the platform, with their numbers written now; whether the stored results stay the reference; what macOS and Linux ARM ("best effort" today) get from the same work.
4. Work orders with files, gates and token estimates, each at most 150k; what the CI job must build and how many runner minutes per dispatch.
5. For the user: build in 0.8, build in 0.9, or not, with cost and what each gives; your recommendation and what would refute it.
6. One table: every feature of the program that is missing, refused or unmeasured on one of the four platforms, with the reason and the order that would close it (from `docs/design/X07b-environments.md` 3.1, `docs-site/messages/limitations.md` and `sys.platform` in `src/`). State what you searched.
Say of each statement whether it was run, read or taken from an index. Commits prefixed `X07B-D2`, named paths, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes. Register numbers R-1344, R-1345.
**Report (at most 200 words):** feasible or not, the weakest link, the orders and their cost, your recommendation, not verified.
