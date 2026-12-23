# LINE07-D08-F7: ADR 0066 (F7, dynamics) brought up to what 0.7 built, with work orders

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`. Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/d08f7`, branch `wp/D08-F7` (base main). Work
only there; commit named paths; do not push; never set `reviewed`. Trailers: `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`.

**Cores are scarce:** one core, short probes (about a minute), no wide suite, thread pins 1; scripts and temporary files in `~/.cache/line07/d08f7/`; environment
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. Read by section (`grep -n '^#'` first). Budget 200k context: commit what is complete before it ends.
No em dashes. State what you established, what you assumed, and what is open, each open question with a default. A question only the user can
answer is listed as such; nothing waits for it.

ADR 0066 is *Proposed* since 2026-11-05, written before F4, F5 and F6 were built. 0.8 opens with F7 (problem layer v2: `DynamicSpec`, holdups, events, run
kinds, `submit_run`, job resume from checkpoints), and TX builds on it. It must be right before its acceptance card.

**Read:** ADR 0066; `docs/roadmap/roadmap.md` 0.8; `target-architecture.md` 2.5, 2.6 C6, 3 F7, 8; `foundation-rulings.md` Q1.R7 to R10, Q5.R11; ADR 0065 D10, D11, D16, D19
and ADR 0078 (Q1, checkpoints). F6 as built is on branch wp/F6-WO7 (read with `git show wp/F6-WO7:<path>`): `units_v2/{types,manifest,compile,controller,signals,energy,
templates}.py`, `std/pid.py`, `phase/contract.py`.

**Task.** (1) A table: every premise of ADR 0066 about F4, F5, F6 and F8, what was built instead (`file:line`), and whether the ADR stands, needs an edit, or a new
decision. (2) The amendment text. (3) The decisions the code now forces: where a holdup's state lives beside the compiled steady unit, how the phase-attempt
contract meets a time step (an event against an active-set change), what a PI controller's integral state is (today `law: pi` is structural), what a
checkpoint holds. For each: options, a recommendation, what it can break, how it stays bit-identical for steady runs. (4) Work orders in order, each at most
150k context, with named files, acceptance numbers and lane; the first one ready to run. (5) What to buy and what to build for the integrator
(licences; what is importable today): a recommendation, not a survey.

**Deliverable:** `docs/design/F7-refresh.md` with the amendment text in it (do not edit the ADR itself).

**Report (at most 250 words):** the premises that no longer hold; the decisions with your recommendation; the list of work orders with sizes; questions for the user.
