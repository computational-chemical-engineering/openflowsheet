# LINE07-D08-F7-REVIEW: independent review of the F7 refresh, before ADR 0066 goes to its acceptance card

Design lane, `reviewer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`. Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/d08f7`, branch `wp/D08-F7`. You read and probe; no change under `src/`. One core, short probes, no wide suite;
scripts in `~/.cache/line07/d08f7r/`; environment `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, thread pins 1. The built F6 is on
wp/F6-WO7 (use its worktree f6wo7 as PYTHONPATH read-only, or `git archive` it into your cache directory).

**Object:** `docs/design/F7-refresh.md` (5af9ee53) with ADR 0066 and its Amendments; `foundation-rulings.md` Q1.R7 to R10, Q1.A10 to A13, Q5.R11, Q5.A13, O-10; roadmap 0.8.

**Questions, in this order; rule accept, must-fix (what, where, the probe), or question for the user.**
1. **WO4's untested premise:** `open_claimed` must accept a claimed state with a phase of zero amount (a located appearance), and one with a phase just
   removed. Probe it on a flash drum of wp/F6-WO7 at its bubble point, both ways. If it refuses, is the fallback enough, or does the design change?
2. **BDF1 only.** Accuracy per step against the cases 0.8 must run (a flash drum with a phase event, a level loop, a stiff kinetic batch, co-simulation) and "the integrator agrees with
   IDAS on the registered set". What step count does first order need for the likely tolerances (1e-3 to 1e-6 relative on states)? The user calls solver speed
   essential, and one residual of a real flowsheet costs 0.1 to 3 s. Must the frozen core leave room for a variable-order method or a second-order one, and does it?
   This is the most valuable part.
3. **Holdups as a separate dynamic unit:** consistent with `std.*` units, templates (D13), energy and signal connections, zero flow, an emptying vessel? What does a user write
   for the drum with a level loop?
4. **Events and the active set:** one signature per step, change as a located event. Chattering, two events in one step, an event at t = 0, grazing.
5. **PI state and back-calculation:** correct at a saturation in either direction and a setpoint step; the steady limit of the dynamic loop equals F6's regimes.
6. **Conservation:** the ledger and O-10's tolerances over an event; what the certificate says of a transient run (which claims, at which instants).
7. **Identity:** the claim that only one registered re-pin is needed and steady x stays bit-identical; checkpoint and resume bit-equality.
8. The work orders: order, size, the first one executable as written; needless complexity; what can leave 0.8.

**Deliverable:** `docs/reviews/F7-refresh-review.md`, committed on the branch (named path; trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`). Verdict first (ready for the card; after must-fixes; no). Never set `reviewed`. Budget 200k. No em dashes.

**Report (at most 250 words):** verdict; the probe of 1; the ruling on 2 with step counts; must-fixes; questions for the user.
