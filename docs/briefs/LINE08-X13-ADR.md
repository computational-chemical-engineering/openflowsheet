# LINE08-X13-ADR: the interface additions of the reactors, and two amendments of the specification

Design lane, `specifier`. Rules: `docs/LINE08_RULES.md`. Worktree `.claude/worktrees/x13`, branch `wp/X13`. Do not spawn sub-agents yourself. No production code.
**Budget.** 200k tokens of context, at most 60k of it for reading before the first text. Read ranges, not whole files.

**Task.**
1. **ADR 0082** (`docs/adr/0082-X13-reactors.md`, status Proposed): the interface additions F1 to F8 of `docs/derivations/X13-spec.md` section 8 (lines 675 to 688), each as a decision with the exact member,
   type, id form and refusal code, the ADR clause it amends (0061 D12; 0062 D1, D5, D13; 0064 D1, D8; 0065 D2, D4, D6, D7), what moves (digests, schemas, served surface), what does not (steady results of
   every existing unit), rejected alternatives, and numbered exit tests taken from the spec's assertions. X13-WO3 to WO6 build on it.
2. **Section 2.4 of the spec**: write in the rule X13-WO2-SHRINK, and check it. `docs/X13_DECISIONS.md` has the argument, `src/openflowsheet/reaction/descent.py` (`contracted`) the code. Say where the constant 0.9
   may fail, and derive or bound it if that is short. If the rule is wrong, say so with a state that shows it: that is a stop.
3. **Section 2.4 or 5: `near_threshold`.** The spec has no such term. State when a returned state is marked and what a reader may conclude. As built it is set when the last removal of a slot left G within
   ε_G; a resolved two-phase state is not marked.
4. **A decision request** `docs/briefs/LINE08-X13-CARD.md`, at most one page, for the user's card: accept ADR 0082, with X13-Q1 (`std.equilibrium_reactor` in 0.8), Q2 (c_p above 1000 K), Q3 (fractional
   orders) as questions with the spec's defaults, each option with its consequence in plain words. Write "the user", no names.

**Facts.**
- The kernel is built and judged PASS (`docs/LINE08_DECISIONS.md`, "X13-WO2 JUDGED" and the correction after it): S1 to S6 with 0 failures and at most 45 steps; 13 459 hold-out states with 0 failures.
  Production code: `src/openflowsheet/reaction/`; it is wired to nothing.
- **F5 overlaps with F7.** On `wp/F7` the quantity kinds `volume`, `time`, `amount`, `energy` exist (F7-WO1; `git show wp/F7:src/openflowsheet/units/__init__.py`). X13 adds only `volumetric_reaction_rate`. State the merge order that follows.
- F7-WO2a added members to `ContributionV2` and to the v2 manifest (`git show wp/F7:src/openflowsheet/units_v2/types.py`). F3's index kind `node` must fit beside them; TX and X22 will need it too.
- `COMPILER_MODULES` and the methods' module sets: an edit of a listed module moves `compiler_sha256`, `BASE_MODEL_VERSION` and the PERF-2 F1 and F5D certificates. Name the pins each work order will move.
- Register numbers: next free R-1144. Write proposed entries into the ADR, not into the register.

**What not to do.** No change of a registered value, a sweep state or an assertion's tolerance. No new scope: section 10 of the spec stays out of 0.8.

**Acceptance.** Every F has a decision with a clause and a test; every member name is checked against the code at `file:line`; `x13_reference.py --check` and `x13_sweeps.py --check` still pass; no Accepted
ADR's text is edited (amendments are proposed inside 0082). **Report (200 to 300 words):** the decisions in one line each, the verdict on SHRINK, the pins per work order, open questions.
