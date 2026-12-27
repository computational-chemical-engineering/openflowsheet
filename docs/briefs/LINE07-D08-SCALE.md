# LINE07-D08-SCALE: why a 100-stage column stagnates and one iteration costs 20 s

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`. Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/d08scale`, branch `wp/D08-SCALE` (base wp/F6-WO7). Work
only there; commit named paths; do not push; never set `reviewed`. Trailers: `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`.

**Cores are scarce:** one core, short probes (about a minute), no wide suite, thread pins 1; scripts and temporary files in `~/.cache/line07/d08scale/`; environment
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. Read by section (`grep -n '^#'` first). Budget 200k context: commit what is complete before it ends.
No em dashes. State what you established, what you assumed, and what is open, each open question with a default. A question only the user can
answer is listed as such; nothing waits for it.

E-F6-15 is a recorded miss (`docs/F6_DECISIONS.md`, sections F6-WO8b and F6-WO8c; data in `benchmarks/f6/scaling/`). The user has said solver speed is essential, and to stop
at diminishing returns. Two separate facts: (a) one Newton iteration at N = 70 stages (2686 variables) takes 20 s, 99 % of it in the interpreted
property evaluation: at N = 100, 87 % of the time is the stability test of the screened residual (`phase/stability.py` `tangent_plane`, 2200 calls of 13 trials), 89 %
`methods/cubic_pr.py` `evaluate` (229747 calls of 3 ms). (b) N = 100 does not converge: first step 0.058, then 0.002 to 0.0002; the largest rows are the drums' `fls_h_vapor`,
3e10 times their tolerance; a cold start that is far off, or globalization.

**Read:** those sections; ADR 0065 R1; ADR 0079 (compiled kernels); ADR 0080 (numerics policy); ADR 0070 (warm starts); in `docs/LINE07_STATE.md` "Parked to 0.8" (compiled PR, K0e, K1,
batch interface) and the branches wp/K0 and pilot/K1P with their records. What was tried there is not to be proposed again without new evidence.

**Task.** (1) For (a): what can be saved, by measured share: fewer stability tests (when is a test needed inside a residual evaluation at all?), batching over stages, a
compiled PR kernel, reuse within one evaluation. An estimate of the gain per option from a profile at N = 10 or 20 (about a minute), the identity consequences (does x move?), the order.
(2) For (b): the mechanism from the trace at the smallest N that shows it (an existing trace where there is one; do not rerun N = 100, it takes a quarter of an hour), then the
remedy: start (stage-to-stage propagation, a coarse column first), a scaled merit, or a homotopy that exists already. (3) The recommendation: at most three work orders,
each with files, an acceptance number on the reference host, what must stay bit-identical and what may move, and where returns diminish.
You may prototype outside `src/` as a monkeypatch.

**Deliverable:** `docs/design/D08-scale.md`.

**Report (at most 250 words):** the measured shares; the mechanism of (b) or what is missing to know it; the work orders with expected gain; what you advise against.
