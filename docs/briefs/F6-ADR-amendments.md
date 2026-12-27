# F6: the ADR text to apply (input to LINE07-F6-WO9 part 1; judged by the orchestrator, accepted only by the card)

Sources: `docs/reviews/F6-review.md` "ADR text owed", `docs/F6_DECISIONS.md` (F6-WO7e, F6-FIX, SCALE-A), `docs/X01_DECISIONS.md` X01-SEL-1.
**Not here, because already Accepted** (card `ofs-line07-spec1` A, 2026-12-22): L07-SPEC1 1.9, 3.5, 6.4 (ADR 0065 D4, D10, D12, D19; ADR 0062 D9, D13).
Already written on the branch as Proposed: ADR 0065 Amendment 11, ADR 0064 Amendment 11, ADR 0068 "Amendment (Proposed)".

## ADR 0065 Amendment 12 (Proposed): the build's rulings of F6's second half

1. **D2, D10, D11, D13 and the codes and check ids:** the bullets of the review's section "ADR text owed", verbatim, except: the D4/D10/ADR 0062 D9
   bullet, the D12 bullet's "L07-SPEC1 section 6.4 as written" and the D19 bullet (already Accepted); in "D2, validation", "(Energy ports today; every port
   with S3.)" becomes "This holds for every port whose manifest says multiplicity 1, of any kind." (F6-FIX S3 is built); in "D10, controller",
   "(With S1: ...)" becomes plain text (S1 is built). "The sentence of section F6-WO7e" is the one under "ADR sentence owed" there, written out.
2. **D10, dormant probes** (F6-FIX S4): "A derived probe that reads a dormant stream is refused `inactive_phase_read`, whether it serves a `pv` or a
   parameter."
3. **D10, sinks** (F6-FIX-4): "The rows compared for a connection are those of the unit it sinks into and of the units without a parameter sink."
4. **The second start** (SCALE-A): "When the first solve of a v2-compiled run ends `STAGNATION`, `LINE_SEARCH_FAILED`, `BOUND_BLOCKED` or
   `BUDGET_EXHAUSTED` and its start discarded an outlet state for a declared tear, the route makes one more pass of the same propagation, each tear at
   that discarded state, on a fresh compile, and solves once with its own attempt budget. The second result is used only when it converged; otherwise,
   also when the pass moves nothing or is refused, the run reports the first, unchanged. A run whose first solve converges is never touched. Phase
   decisions (`ACTIVE_SET_CYCLING`, `ATTEMPTS_EXHAUSTED`) and refused evaluations get no second start. Limit in 0.7: no bundle, certificate or state
   member says which start was used."
5. **E-F6-15:** met at slopes 0.564 (compile) and 1.261 (iteration) against 1.3; the margin is thin and rests on N = 100.

Item 4 is written from the module docstring of `application/v2_repropagation.py` and `RETRY` at 858e9c7b: check it against that file at your head.

## ADR 0062 (Proposed amendment): plugin units on `h_mass`

D11: "`h_mass` admits `std.*` units only" becomes "`h_mass` admits `std.*` units and every unit whose registered payload is a v2 manifest that solves
in `h_mass` (`ModelFacts.h_mass`)". Every built-in v2 manifest is `std.*`, so no built-in changes side.

## The note beside Q5.R9

"The attempt count holds for one loop. With several, a move of one controller clears the others' visited regimes, and a repeated joint regime ends the
search `ACTIVE_SET_CYCLING`; each phase-set change also costs an attempt of the policy's budget (5)."

## ADR 0068 "Amendment (Proposed)", two clauses to add (F6-INTEG)

"`transport=True` on a v2 bundle is refused, `construct_unavailable(stream_table:transport, unassigned)`." and "Each stream is evaluated by the property
method of its producer; `property_method` and `convention` are that method's."
