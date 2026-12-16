# LINE07 fast lane for textbook numerics: card (DECISION-REQUEST to hub, 2026-12-16)

Card id: `ofs-line07-fastlane`. Asked by the user in chat (2026-12-16): why fixing the algorithms takes so long; these
problems are solved elsewhere; look at open-source code for the method (never copy code), but only if it saves time;
"with every addition you drag along lots of weight of existing code, or test for a very long time until doing
something"; maybe the orchestrator does not perceive time as the user does.

## Facts for the card

- Decanter (F5) cold: 398 s at 0.6.0; 108 s on wp/PERF (P1 exact reuse, CI running, not on main). Nothing of the
  F5 speed work is on main after 3.5 days (P0 measured 2026-12-13).
- Where the days went, per fix (STAB1 as the example; FL1 and VS1 the same shape): defect found 12-15; specifier
  derivation with a 50-digit reference generator (111 claims); two independent derivation checks (derivation-checker,
  codex); a fix round; an acceptance card; only then the first code (12-16 08:00). Then per package: WO1, WO2 (re-pins,
  census, manifest), reviewer, fix round, a 2.5 h four-leg CI run, merge. RR (a stop rule) took 12-14 to 12-15 to
  code-complete and is still not on main.
- The methods are textbook: Michelsen's tangent-plane stability test with several trial phases including a vapour-like
  one (STAB1), the direct PH/PS flash with T as an unknown and phase-set changes found by stability tests rather than
  T-bisection (FL1; Michelsen 1987, Michelsen & Mollerup ch. 11-12), Rachford-Rice with a robust bracket and stop rule
  (RR; Leibovici-Neoschil, Okuno), checking a claimed equilibrium instead of re-solving it (VS1). Knowledge is not the
  bottleneck; process is. Open-source packages (thermo, Clapeyron.jl, NeqSim, teqp; licences MIT/Apache) are most
  useful as independent numerical oracles (results only, no code), replacing the hand-built 50-digit generators.
- The orchestrator does not experience waiting: a 2.5 h CI run, a 1 h engineer or a day of design rounds cost it
  nothing, so it has not weighed them against the user's calendar.

## Action texts (verbatim)

A: "Adopt a fast lane for numerics with a literature method: (1) the engineer implements from the cited method
(Michelsen and Mollerup or the paper), with tolerance tests against an independent open-source oracle (results only,
no code copied) in place of a specifier derivation and two derivation checks; one reviewer pass after the code. (2)
Build STAB1, FL1 and VS1 together on one branch from main once wp/RR lands: one review, one CI run, one merge; the
pin and F0 moves as one registered re-take in that branch. (3) Report wall-clock time per package in the state file.
Specifier derivations stay for new science and semantics; ADRs, CI green before a merge, and F0 on main stay."

B: "Adopt items (1) and (3) of A only; STAB1, FL1 and VS1 stay separate packages in sequence."

C: "Keep the current process."

Recommendation: A. STAB1-WO1 (already running) is kept and becomes the first commit of the combined branch.
