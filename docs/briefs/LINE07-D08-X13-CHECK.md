# LINE07-D08-X13-CHECK: independent check of X13's load-bearing derivations

`derivation-checker`. **Do not spawn sub-agents yourself.** Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/d08x13`, branch `wp/D08-X13`. Every script through
`~/.cache/line07/light.sh` (one core), environment `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH`; scratch in `~/.cache/line07/d08x13c/`. Object: `docs/derivations/X13-spec.md`. Re-derive on
your own before you read its proof; do not use its scripts as evidence.

**Claims, in order of weight:**
1. **2.3, the support theorem.** At equilibrium n_i > 0 for every i in S+ and n_i = 0 exactly for every other species: S+ from the element (conserved-basis) balance and the feed, as the text defines it.
   Hunt for counterexamples: a species whose element is only present through another absent species, a degenerate element matrix (rank below the number of elements), stoichiometric feeds where a
   constraint pins a species at zero, reactions given as a restricted set (fewer than the null space allows), a pure condensed phase, two phases with a species absent from one.
2. **2.4, the modified RAND step** on potentials of the basis species: is it Newton's step for the stated equations; when is its matrix regular; is the choice of basis species safe when a basis species is itself at
   trace level; does the line search named there guarantee descent of G for a non-ideal (`cubic`) phase as well as an ideal one? The text says the line search is not in the prototype: say what may fail without it.
3. **2.4 and 2.7, the loss claims:** extents lose traces and element sums in binary64 lose a 1e-20 excess; the chosen form does not. Give the cheapest falsifier and run it.
4. **2.5, implicit derivatives** of the outlet enthalpy and amounts in the adiabatic case, including the reaction datum (ADR 0065 Amendment 9: formation reference in both streams).
5. **3.1, reverse rate from the equilibrium constant** (thermodynamic consistency at orders different from the stoichiometric ones), and **3.3, order 5** of the Radau IIA plug flow with the stated error estimate.

**Deliverable:** `docs/reviews/X13-derivation-check.md`, committed on the branch (named path; trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`; no push): per claim holds, holds with a condition (state it), or false (the counterexample with numbers), your own derivation in short, the falsifier run. No em dashes.
Budget 150k context. **Report (at most 200 words):** the verdict per claim, and any correction the specification needs.
