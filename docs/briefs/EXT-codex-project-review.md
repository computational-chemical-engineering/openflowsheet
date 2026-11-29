# External project review of OpenFlowsheet (requested by the user, 2026-11-29)

You are an independent reviewer from outside the project's own agent lanes. The user wants a candid assessment of
the whole project, to use as a step to improve its development. You may disagree with any recorded decision; say why.

## Ground rules

- **Read-only on the project.** Work in the worktree
  `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/codex-review` (branch `review/codex-2026-11`, a copy of
  `main`). Write exactly one file, `docs/reviews/EXT-codex-project-review.md`, in that worktree. Do not commit, push,
  tag or open PRs; do not edit any other file; do not touch `/home/eajfpeters/Code/OpenFlowsheet` itself or its other
  worktrees (other agents are working there).
- Never read or touch `~/.config/procsim/`. Do not use or copy any login token found on the machine. No billed runs,
  no package publishing. Running the test suite or examples locally is allowed
  (`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src`; the full suite takes about 1.5 h, so
  prefer targeted runs).
- Keep personal data out of the review. Refer to the project owner as "the user".
- Web access for the comparison is welcome; cite sources (URL, version, date) for every claim about another tool.

## What the project is (orient yourself with these; read by section, many are long)

- `README.md`, `CHANGELOG.md` (released 0.1.0 to 0.6.0; 0.6.0 is being released on 2026-11-29).
- `docs/blueprint-v3.1.md` (architectural authority), `docs/implementation-plan.md` (execution plan, the two-lane
  protocol §1.3), `docs/adr/0057-roadmap-target-architecture.md` (target architecture) and
  `docs/roadmap/roadmap.md` (lines 0.4 to 1.0 and the long-term goals, among them the full OpenIDAES-450 case set).
- `docs/decision-register.md` (20k lines; grep it), `docs/adr/` (77 ADRs), `docs/derivations/` (48 specifications),
  `docs/reviews/` (the project's own reviews and release verdicts).
- Code: `src/openflowsheet/` (about 460 files: `thermo/`, `material/`, `numerics/`, `compile/`, `graph/`,
  `orchestrator/`, `models/`, `verify/`, `run/`, `records/`, `registry/`, `revision_v2/`, `application/`,
  `adapters/`, `studies/`), `tests/` (about 1650 files), `benchmarks/`.
- How work is done: `CLAUDE.md` (the agent lanes, the gate and merge rules), the release procedure
  `docs/derivations/release-procedure.md`, a campaign example `docs/LINE06_STATE.md`, `docs/LINE06_RULES.md`, and the
  next line's preparation `docs/LINE07_STATE.md`.

## The questions

1. **Goals.** What is the project trying to be (an agent-native, certificate-producing, replayable process
   simulator)? Are the goals coherent, and are they the right ones for the field and for its likely users?
2. **Current implementation.** What does 0.6.0 actually deliver, as distinct from what the documents plan? Judge
   architecture, numerics (equation-oriented solve, globalization, certificates and verification, phase handling),
   thermodynamics coverage, unit-model coverage, the application/agent interfaces (CLI, Python, HTTP, MCP), identity
   and replay, test and evidence discipline. Name strengths and weaknesses with `file:line` anchors.
3. **Roadmap.** Is the 0.7 to 1.0 plan (`docs/roadmap/roadmap.md`) well ordered, realistic and complete? What is
   missing, what is over-built, what should come earlier or later? The 0.7 line is large (F4 property methods, F5
   phase equilibrium, F6 unit framework v2, plus seven X items); comment on its scope.
4. **Comparison with the state of the art**: IDAES (Pyomo-based, equation-oriented), DWSIM (open sequential-modular
   GUI simulator), and where relevant Aspen Plus/HYSYS, gPROMS, COCO/COFE and CAPE-OPEN, OpenModelica/Modelica, and
   recent agent- or LLM-driven simulation work. For each: where OpenFlowsheet is ahead, level, or behind (thermo
   breadth, unit library, robustness on hard flowsheets, optimisation, dynamics, usability, ecosystem, validation
   against published cases), and what OpenFlowsheet could adopt or interoperate with rather than rebuild.
5. **Development process.** The project is built almost entirely by AI agents under heavy procedure (two lanes,
   ADRs, decision register, evidence manifests, multi-step release gates, four-OS CI). Is that process proportionate?
   Where does it protect quality and where does it cost more than it returns (tokens, CI hours, wall clock)? What
   would you change?
6. **Recommendations**, ranked: the ten changes that would most improve the project's value per unit of effort,
   each with its reason, the evidence, a first concrete step, and what would show it worked.

## Deliverable

`docs/reviews/EXT-codex-project-review.md` in the review worktree, about 3000 to 6000 words, in this order: summary
(one screen: verdict, top five findings, top five recommendations); sections 1 to 6 above; a comparison table
(OpenFlowsheet vs IDAES vs DWSIM, plus others you judge relevant, one row per capability); "What this review did
not check". Mark each claim as **verified** (you read the code or ran it), **from the documents**, or **external**
(with a source). Plain prose, no em dashes.

When done, reply through hub to session OpenFlowsheet-TR09 with the file path, its word count and five lines of
summary.
