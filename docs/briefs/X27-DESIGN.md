# X27-DESIGN: connecting detailed external models (design pass, `architect`)

Worktree `.claude/worktrees/x27`, branch `wp/X27`. Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`. Lane: design. No production code.
Context: 250k tokens, hard stop. Do not spawn sub-agents yourself. Do not push. Run prototypes through `~/.cache/line07/light.sh`.

## Task

Design how a detailed model from any tool (a reactor model in Python, a program in another language, an FMU) becomes a unit of a version 2 steady flowsheet, is solved inside recycles, verified,
recorded and replayed. The user's direction (`docs/HANDOVER_2027-01.md`, section 6, "Decided"): a small neutral contract with CAPE-OPEN's concepts; FMI import as the first standard format; tool-specific
models only through adapters outside the core; attractive to people who use no particular tool; derivatives from a converged model; a specification that a coding agent can follow, with a test kit;
acceptance on at least two models, one of them outside the first adapter's tool.

## Facts (checked at f1b962733)

- A plugin's unit can be selected, solved, verified and replayed: `docs-site/guide/plugins.md`, `examples/plugins/units`.
- ADR 0065 D14 names `opaque_block` and `external_process`; nothing in `src/` handles either name. `ContributionV2.blocks` (`units_v2/types.py:419`) is declared but not used: `units_v2/compile.py:1310` passes
  `material.blocks()` only, and a contribution has no block inputs (`units_v2/adapter_v1.py:166`).
- The opaque block with a declared Jacobian pattern, and `DomainError` for a trial state outside the range, work for property methods: `compile/spec.py:69-109`, `compile/casadi_backend.py`.
- Process isolation exists on four platforms, but one child per evaluation: `adapters/external/protocol.py`, `launcher.py`. A model of 0.015 s per solve would pay the start-up at every call.
- The present reactor route (ADR 0034, M02 note section 4) has one inlet, one outlet, one extent, no derivatives, and an outer Broyden iteration. Its results and replays keep their identity.
- Optimisation refuses a unit without exact derivatives (ADR 0071 D1). A co-simulated unit is never `VERIFIED` (ADR 0083 D8).
- Typical external reactor model: 0.015 to 1 s per solve, 10 s at most; outlets repeatable to about 1e-6 relative; element defect at most 1e-6; some models start from their previous solution, which has to go.

## Proposal to attack, not to adopt

Unit rows n_out - f_n(u) = 0, T_out - f_T(u) = 0, P_out - f_P(u) = 0 per outlet, u = (inlet states, parameters), all outlets in one vector, solved by the flowsheet's Newton. The flowsheet computes enthalpies and the duty
with its own property method, so no reference state crosses the border. Derivatives: from the model; else finite differences (C + 2 extra calls per inlet); else an outer iteration. An element defect below the bound is projected out and recorded; above it, refused.

## Questions to settle

1. The contract: description, call, status, units, ranges, zero flow, absent streams, pressure at a named end, parameters that a specification or an optimisation may move.
2. The path into the compiler: how a unit's block and its inputs reach `ProblemSpec`, and the h_mass coordinate when the model speaks T. Released results must stay bit-equal.
3. The balances: is the projection sound (nonnegative flows, trace components, recycles), or is a better form at hand, such as extents or element balances as rows?
4. A model with a fixed duty or an adiabatic model: its T_out rests on its own enthalpy. What does the flowsheet do with the difference?
5. Derivatives: accuracy needed for Newton; the finite-difference step against a repeatability of 1e-6; when to fall back to the outer iteration; what optimisation may accept.
6. In-process or a process that stays alive; time limits; what is recorded, and what a replay does without the model.
7. What the certificate may say about a flowsheet with such a unit.
8. FMI: does a steady, algebraic model fit FMI 2 and 3 (call order, derivative functions, units), and which tools export such models? Answer from the specification's text, and say what you could not verify. If the fit is poor, say so plainly and name the better first format.

## Deliverables (commit them on wp/X27, named paths)

1. `docs/design/X27-external-models.md`, at most 350 lines: decisions with the rejected alternative and the reason; the contract in full; numbered gates with numbers; work orders in dependency order, each with its lane, files and
   acceptance check; risks; questions only the user can answer, each with a default.
2. A draft ADR, Proposed, short, which points to the note.
3. One cheap prototype, outside `src/` (`docs/design/prototypes/x27/` or a scratch path named in the note), for the claim that carries the most risk: a reactor with a known exact solution and two outlets inside a recycle, solved with exact
   derivatives and with finite differences. Report iterations, calls and errors as measured. A failure is a result: report it.

## Report

200 to 300 words: the main decisions, the prototype's numbers, what you could not settle, and which derivation an independent checker should look at first.
