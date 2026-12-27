# LINE07-D08-TX: registration of the 0.8 dynamic cases (TX) and the integrator criteria

Design lane, `specifier`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`. Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/d08tx`, branch `wp/D08-TX` (base main). Work
only there; commit named paths; do not push; never set `reviewed`. Trailers: `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`.

**Cores are scarce:** one core, short probes (about a minute), no wide suite, thread pins 1; scripts and temporary files in `~/.cache/line07/d08tx/`; environment
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. Read by section (`grep -n '^#'` first). Budget 200k context: commit what is complete before it ends.
No em dashes. State what you established, what you assumed, and what is open, each open question with a default. A question only the user can
answer is listed as such; nothing waits for it.

0.8's line acceptance names a flash drum with a phase-change event and a PI level loop, a co-simulated unit, and an integrator that agrees with IDAS on "the
registered set". That set is not registered. Another agent (D08-F7) refreshes the design of the problem layer at the same time: **you fix what is computed and how
it is judged, not how the software is built.**

**Read:** `docs/roadmap/roadmap.md` 0.8; ADR 0066 by section (holdups, events, exit tests); `foundation-rulings.md` Q1.R7 to R10, Q1.A10 to A13, Q5.R11, Q5.A13, O-10; ADR 0065 D12, D16.

**Task.** (1) The registered set, small and complete: at least a linear tank with an analytic solution, a two-tank with PI level control (analytic or 50-digit), an index-1
DAE with an algebraic loop, a flash drum heated through the bubble point (phase appearance as an event) and cooled back, a drain to an empty vessel, one stiff kinetic
batch case (Robertson or similar, cited), a controller that saturates and recovers (anti-windup), and a co-simulated unit with a stated exchange step. For each: equations,
data, initial state **and its consistency conditions**, event times, output grid. (2) Reference values from a generator you commit (mpmath or an independent
high-order method with its own error bound; say which) and the tolerance each quantity is judged by, with the margin. (3) Order and error tests an integrator
must pass; mass and energy defect over the horizon (O-10); event location accuracy; restart from a checkpoint gives the same trajectory, and within what.
(4) What "agrees with IDAS" means numerically, and how IDAS is run (package, version, licence; whether it is importable in the environment today). (5) Assertions, numbered, with mutation controls.

**Deliverable:** `docs/derivations/TX-registration.md`, its generator with `--check`, reference values as JSON.

**Report (at most 250 words):** the registered set in one table with the key numbers; how each reference was made; the IDAS criterion; open questions.
