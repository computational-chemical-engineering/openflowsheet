# LINE08-TX-WO8a: co-simulation in the step loop

Build lane, `opus-engineer`. Worktree `.claude/worktrees/txwo8`, branch `wp/TX-WO8a` from 5cf7b2c4e. Do not spawn sub-agents, do not push. **Budget: 220k tokens planned, 300k hard stop** (then commit what is complete, write where you stopped, end). Read by `grep` and ranges. Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`, newest text in worktree d08f7c. Registers: R-1426, R-1427.

**Why it matters.** The line's acceptance asks for a co-simulated unit: a part of the plant that integrates itself (a Python object now) and meets the flowsheet at fixed exchange times. This order builds the exchange in the loop; TX-WO8b makes a unit of it.

**Authority.** `docs/design/TX-design.md` section 6 whole, section 9's row WO8a (files, exit ids, tests with their controls); TX-A1, A5, A6, A14 and case TX-8 in `docs/derivations/TX-registration.md` (3.8 and section 8); `docs/TX_DECISIONS.md`, part TX-WO7: "For TX-WO8b" and the shape of checkpoints and decision records, which you must not make harder.

**Build.** As the row says: `dynamic/exchange.py` (the generated restarting event `exchange:<instance>`, times by multiplication, the order of the two groups at one instant, a breakpoint within 1e-9 H, the child's protocol), the ledger's member `interfaces`, `tests/tx/test_exchange.py` with TX-8 on the problem level (no unit, no scenario member, no certificate word: TX-WO8b's). The hook in the loop as small as it can be. **Beyond the row, one thing:** the place where a checkpoint at an exchange is taken, before group (1), so that TX-WO8b fills it only; the loop writes none today at a step that ends in a group.

**Beside you** TX-WO6B works in `application/`, `schemas/{dynamic-scenario,functional-program}`, `dynamic/functional.py` and the certificate's document (worktree txwo4): touch none of these.

**Acceptance.** TX-8 at H, H/2 and H/4: 1.396e-3, 6.917e-4 and 3.442e-4 (the registered digits); A14 at most 1e-12 relative; A1 and A6 on TX-8; every control of the row fails as the row says, with its number; the child is called N times, not more, with rejected steps and an event inside an interval. Runs without an exchange keep every bit (the hash plugin `~/.cache/line07/txwo4/plug/hashruns.py`, `tests/f7` and `tests/tx`). ruff; mypy; `generator_checks.py --affected 5cf7b2c4e`; F0; `codehealth diff` against 5cf7b2c4e without a new failure (`stepper.py` rose in TX-WO7: do not add to it). A miss is reported as a miss.
**Stop:** an accepted text contradicts another or the code; a registered number is not met and the cause is not yours.

**Runs.** `.venv/bin` of the root checkout first on PATH, `PYTHONPATH=src:.:scripts:tests:tests/f7:tests/tx`, OPENBLAS, OMP and MKL threads 1, at most 2 processes, each through `~/.cache/line07/light.sh` (never nested; the slots are shared with other agents, so gather small runs into one). Logs by `grep` and `tail`. Scripts and logs in `~/.cache/line07/txwo8a/`.
**Log:** part TX-WO8a in `docs/TX_DECISIONS.md`, committed before the last long run. Commits by named path, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes. The ledger hook refuses for merges of other branches only: then `--no-verify`, with the reason in the log.
**Report (at most 220 words):** the three errors against their registered values; A14; the controls; what TX-WO8b must build and where; findings; head; not verified.
