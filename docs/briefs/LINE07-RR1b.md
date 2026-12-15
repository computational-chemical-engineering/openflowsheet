# LINE07-RR1b: the RR π > S fix and stop rule, tests, proof (opus-engineer; continues RR1)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Base brief
`docs/briefs/LINE07-RR1.md` ("Where", "Facts", tasks 2 to 4, "Rejected") binds except where this file says otherwise.
Budget about 150k context; read by `sed -n` and `grep -n`. Report 200-300 words.

## Where

Worktree `.claude/worktrees/rr`, branch `wp/RR`, head 139960ba (RR1's diagnosis). Read `docs/RR_DECISIONS.md` there
first (sections "RR1-Q1", "Questions for codex", "Not done"); its tools are `scripts/rr1/` and the 52 capped operands
`tests/f5/data/rr1_f5_capped_operands.json`. Scratch:
`/tmp/claude-1000/-home-eajfpeters-Code-OpenFlowsheet/12d87324-fb3c-4a10-ad44-8481dc312f8f/scratchpad/rr1b/`.

## Ruling (binding): codex RR1-Q, verbatim `docs/derivations/RR1-Q-codex.md` on main

- **Q-a:** V2 for π > S, then RR-1's projected KKT test (base brief task 2) at every exit. The rank is the one the
  final post-hold scaled lstsq returns (no second SVD). The flat pass goes first only when rank < len(on) and some
  |ρ| > τr. Require a feasible nonzero descent after clipping, keep the safeguarded search, else the original
  direction logic. No hard S-slot pruning, no tolerance increase. The π ≤ S pass order is unchanged.
- **Q-b:** a dedicated nonconvergence error, routed as a failed substitution through the existing FlashError handling
  at both callers (initial SS and fallback), carrying reason and residual. Never consume an unconverged β, never infer
  a phase removal from the failure.
- **Q-c:** a numerical defect, not only speed. Permanent regression: the 52 cases at high-precision KKT and the vertex
  minimiser. Add: near the rank cutoff on both sides; a nonunique minimiser; slot permutations; forced failure at both
  callers. Rerun F5 capturing newly reached operands **on both backends** (Python, and native from pilot/K1P 8d15e63c's
  wheel or build if available; if not runnable, say so and stop that item). Check intermediate SS removals separately
  from the final stable three-phase set, closure outcomes, balances and the fresh verifier. **A changed discrete
  closure result is a STOP: report it to the design lane before any re-pin.** Correct the docstring that calls π > S
  unreachable.

## Acceptance (judged on this alone)

Base brief tasks 2 to 4 with the ruling above: the rule's commit; the tests listed there and in Q-c, all passing, with
the off-KKT negative control refused; F5 cold RR calls and capped calls before/after (before: 2738 / 903); F5 and F1
outcome, phase sets, VERIFIED equal, x within (γ); the suites the base brief names; F0 (a move: ADR 0080 D4.7's
report by hand in `docs/RR_DECISIONS.md`, never a re-pin past a STOP); ruff and mypy clean on touched files. F5 wall:
one sample only if no timing job runs (`~/.cache/line07/*.pid` with `ps`).
