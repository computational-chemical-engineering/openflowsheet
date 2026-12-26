# LINE08-X07B-SPEC: the optimisation and reactor environments on Linux, Windows and macOS

Design lane, `architect`. Worktree: make `.claude/worktrees/x07b`, branch `wp/X07b`, from `main`. You write one design note, no production code. Do not spawn sub-agents, do not push. **Budget: 120k tokens planned, 200k hard stop.** Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`.

**Task.** The roadmap's 0.8 has "X07b: optimisation and reactor environments on three OSes, after X07a and F8". There is no specification. Write `docs/design/X07b-environments.md` (at most 250 lines): what a user on each OS can install and run in 0.8, what stays refused and with which typed answer, how it is built and pinned, and which CI job proves it. The work orders after it must be small enough for one engineer each, with a check that decides pass or fail.

**Establish first, from the files, not from memory:** which environments exist today and on which OS (the extras in `pyproject.toml`: `nlp`, `lca`, `coolprop`, `server`; `scripts/build-*-env.sh`; `docs/m03-ipopt-audit.md`; ADR 0032 and its amendments; the reactor environment with Cantera and its lock; whatever `src/` asks of each and how it answers without it); what X07a decided and left over (`docs/X07a_DECISIONS.md`, `docs/X07a-review.md`, `docs/X07a-platform-ruling.md`, `grep`); which F8 parts (ADR 0067) choose or detect an environment; what CI runs per leg (`.github/workflows/ci.yml`).
**What X13 changes:** the reactor units of 0.8 (`std` Gibbs and kinetic units, wp/X13) run in the base install. Say from the code whether Cantera is still needed by a user at all, or only as an oracle and by the older reactor unit.

**Questions to decide, each with the rejected alternative:**
1. Per environment and OS: supported, best effort, or refused. A package's existence on conda-forge or PyPI for our Python version and OS is checked at the source now and quoted with version and date ("not found" is not "absent": say what you searched). The optimiser Ipopt has a pip-only route or not: the roadmap names that as the fallback.
2. One way to build an environment on three OSes in place of bash scripts, with locks per platform.
3. What a result may claim on each OS (ADR 0007 Amendment 3: exact replay on any platform); which optimisation tests compare digits and need bands on another platform.
4. The CI cost: runner minutes per leg, before and after. The user wants less CI, so prefer one scheduled or release-only job over a job at every push, and say what is lost by it.
5. Licences: what `scripts/t07_licence_inventory.py` and the Ipopt audit (linear solvers) ask on the new platforms.

**What needs the user** (a licence, a scope cut, a cost) is listed apart, with your default. No ADR is written; say whether one is needed and which decisions it would hold.
You may do small trial installs in your own folder under `~/.cache/line07` (`mktemp -d -p`), never in the project's environments; Linux only, so say what about Windows and macOS is read from package indexes and what is run. Send no project or user details to any outside service.
Commit prefixed `X07B-SPEC`, named paths, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes.
**Report (at most 300 words):** the table environment by OS; the work orders with sizes; what needs the user; not verified.
