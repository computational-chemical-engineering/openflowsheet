# LINE07: ADR 0063 Amendment F4-REVIEW, card `ofs-line07-f4-adr-review` (DECISION-REQUEST to hub 2026-12-22)

Text: `docs/adr/0063-F4-property-methods.md` "## Amendment F4-REVIEW" on wp/F4-WO4b (local); source `docs/reviews/F4-review.md`.

A (recommendation): "Accept ADR 0063 Amendment F4-REVIEW as written on wp/F4-WO4b (F4R-1: reference-state shifts are always computed on the elemental convention; F4R-2: one property method per unit in 0.7, no choice per side; F4R-3: the verifier reads each unit's method from the flowsheet document; F4R-4: the check of a method's own reference state moves to 0.8). The orchestrator sets its status to Accepted, adds F4R-4 to the roadmap's 0.8, and names it in the 0.7 release notes."

B: "Accept F4R-1, F4R-2 and F4R-3 of ADR 0063 Amendment F4-REVIEW, not F4R-4. The reference-state check must be designed and built before 0.7.0; the orchestrator plans a work order for it and F4 waits."
