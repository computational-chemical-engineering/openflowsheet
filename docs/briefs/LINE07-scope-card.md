# LINE07: 0.7.0 scope card (sent to hub as DECISION-REQUEST 2026-12-17)

Card id: `ofs-line07-scope`. Trigger: the user (chat, 2026-12-17): "let's get 0.7 done. What are the next steps?"
Facts from `docs/briefs/LINE07-REST-recon.md` (recon report, spot-checked by the orchestrator: LINE07_DECISIONS:2447-2449
for W3's open list; `docs/briefs/` for X-item briefs).

## Facts for the card

- Done on main: v17-c3 (G17 MET 11-30); the slice F4, F5, F6, F8 (12-04; ADR 0063/0064/0065 Accepted 12-03);
  F8 WO4 and WO6; X08 decanter and extraction (12-13; the VLLE decanter line item); VR (12-14); PERF (12-16).
- In flight: wp/STAB1F (RR, STAB1, FL1, VS1; CI running), then POL+E0 (one close-out, one CI run).
- W3 (Seider vinyl chloride) on wp/W3, unmerged: left a D5 work order (items 2-3), card U-2, WO6, 31 mypy errors, the
  manifest, Table 2.7 not yet recorded met.
- Line acceptance still open: Table 2.7 (W3); the turbine with no declared phases (slice S-1..S-8 passed, not yet
  recorded as the line item); "a complete coverage matrix" (now 132 triples / 50 admitted / 82; "complete" has no
  numeric definition yet); `std.*` equivalent to the legacy units (F6-WO6); the preview parts of the v2 schema frozen.
- Exit tests open per manifest (manifests are at the slice commits, so some may be met but unrecorded): F4 1 of 8,
  F5 about 9, F6 16 of 22.
- Not started (no spec, ADR or brief beyond a PrISMa scoping note): X09 (PR liquid regime, pure-ammonia flash, wider
  reactor box), X17 (viscosity, conductivity, diffusivity), X11 rest (data fetchers, regression, estimation), PrISMa
  (adsorption isotherms as an equilibrium phase), X10 gaps (every unit x basis pair built or refused). Each needs a
  specifier pass and work orders: about 15 to 20 work orders together (estimate, not measured).
- X01 closed as record-only (wp/X01 merged).
- The 0.7 scope was set by card `ofs-line06-rest` (A, 2026-11-26).

## Action texts (verbatim)

A (recommendation): "0.7.0 ships the line acceptance without the five unstarted X items: finish W3 (Seider against
Table 2.7), the turbine record, the coverage matrix (complete defined by the design lane, then met), std.* equivalence
(F6-WO6), the v2 schema preview freeze, and the F4/F5/F6 exits these need; move X09, X17, X11 rest, PrISMa and X10 gaps
to the 0.8 line, recorded in the roadmap by a register entry; then REL070."

B: "0.7.0 keeps the full roadmap scope set by card ofs-line06-rest: everything in A plus X09, X17, X11 rest, PrISMa and
X10 gaps, each with a specifier pass and work orders, before REL070."

Reason for A: the user's "let's get 0.7 done" and the wall-clock rule (memory 2026-12-16); A keeps every line acceptance
item; the five items are additions, not acceptance conditions. Against A: the roadmap entry made them 0.7 scope.
