# Card ofs-line07-cap-pilot-2 (DECISION-REQUEST to hub 2026-12-20; acting session OpenFlowsheet-TR09)

Verify with `python3 ~/.claude/tools/decision_desk_verify.py D ofs-line07-cap-pilot-2 --action "<text>"`, text exactly
as below (without the "A (recommended): " marker).

Context: the first capability-contract trial (F6-WO6) ran from launch to CI in about 9 h with about 1.55M agent tokens.
The handoffs worked; its premise probe caught an impossible formulation before any code. Two of its four exits missed
(std.* equivalence 4 of 9, 1 of 4) because of real std.* gaps. Codex and the orchestrator agree
(`docs/reviews/CAP-PILOT-RES-1-codex.md`): a speedup is not proven by one trial against W3; run one more, on a
similarly scoped settled build, before making the procedure a default.

A (recommended): Run a second capability-contract trial on closing F6WO6 GAP-1 (beta/P spec on a delegating method) and GAP-2 (PS flash at zero amount), after CH07's MM work order merges and after the design lane's rulings on both gaps. Before start, freeze the corpus case ids; report GAP-3 and GAP-4 separately; re-run both equivalence checks (E-F6-5, E-F6-6) at the end. Same rules as the first trial plus codex's amendments: an acceptance record per criterion (candidate SHA, case ids expected and observed, exclusions, counts, verdict), waits by job id only, engineers checkpoint by 120k context, metrics recorded from the start (critical path, unique blocked minutes, handovers, total tokens including orchestration and review). Per-work-order rules stay the default meanwhile.

B: No second trial: close GAP-1 and GAP-2 under the per-work-order rules and evaluate the procedure on the first trial alone.

C: Adopt the capability contract now as the default for build work whose design is accepted (not CH07, not releases), with codex's amendments.
