# LINE07-HARVEST: exit-by-exit table for 0.7 (gate WT), committed as a docs file

Role: `opus-engineer`, documentation only (no production code, no tests changed). **Do not spawn sub-agents
yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`. Budget about 150k context. Work on
`main` in `/home/eajfpeters/Code/OpenFlowsheet` (a docs-only commit; no gate needed); commit only
`docs/LINE07_EXIT_HARVEST.md` by named path; do not push. Read narrowly (`grep -n`, `sed -n`, `python3 -c` over JSON);
never read `docs/LINE07_DECISIONS.md` (5 500 lines) whole.

## Task

Write `docs/LINE07_EXIT_HARVEST.md`: one row per exit id of ADR 0063 (E-F4-*), 0064 (E-F5-*), 0065 (E-F6-*), and
ADR 0067 WO4/WO6's E-F8 ids, plus one row per 0.7 line-acceptance item (roadmap `docs/roadmap/roadmap.md` "### 0.7",
"Line acceptance") and the X items' registered exits in summary (X08, X09, X10G, X11, X17, PrISMa: met/open count and
open ids). Columns: id; status (`met`, `partly met` with what is missing, `open`, `moved` with the deciding anchor,
`refused-by-design` with the anchor); evidence (manifest path and check id, or `file:line` of the judgment); the work
order that would close it (ADR "## Work orders" name) if open. End with: a list of open work orders (not built at all)
with a one-line size guess each, and the line items open.

## Facts (2026-12-21)

- The latest F4/F5/F6/F8 manifests are slice-time: `evidence/F4/cc827962.../manifest.json`, `evidence/F5/bc6bbfc5...`,
  `evidence/F6/ab11af66...`, `evidence/F8/eca9f965...`. Their `limitations` list what the slice did not build:
  F4-WO5 (E-F4-7, E-F4-1 (iii)), F4-WO4 rest (E-F4-2, E-F4-6 parts); F5-W1..W5 (E-F5-2, -3, -4, -5, -7, -8, -9 O-8,
  -10); F6-WO3 (E-F6-12), WO4/WO5 rest (E-F6-4, -7, -9, -10, -13), WO6 (E-F6-5, -6, -20, -21), WO7 (E-F6-14, -18),
  WO8 (E-F6-11, -15), WO9 (E-F6-1, -19). Later packages built some of these: X08 and its sub-branches (merges
  047bcf78 F5-W1, 75dd6206 F4-WO5c, b0ededd3 X08), W3 (2ce21054), X10G (2dc25d27), F6WO6 (1926d913, E-F6-5/-6 NOT
  MET), F6GAP (221aea96; D17 step 1 7/9, step 2 3/4, GAP-3 TH-R1 and GAP-4 GP-M2 open, report
  `docs/briefs/CAP-PILOT-2-report.md` :38-45), X09, X11, PrISMa, VR, STAB1F, CH07. Find each exit's latest evidence
  in `evidence/*/*/manifest.json` (grep the id across all of them) and in the package decision files
  (`docs/{F4,F5,F6,F8,X08,X09,X10G,X11,X17,W3,PRISMA,F6WO6}_DECISIONS.md`, whichever exist).
- A grep of `docs/LINE07_DECISIONS.md` finds no entry for F5-W3, F5-W5, F6-WO3, F4-WO6, F5-WO6, F6-WO9; confirm
  against the package files (WO names may be spelt differently, e.g. "WO3", "W3").
- LINE07-slice (`docs/derivations/LINE07-slice.md` :270-281) lists what remains after step 3: F5-W3 (E-F5-2), F5-W5;
  F6-WO3; F6-WO6; F6-WO7; F6-WO8 (E-F6-15); close-outs F4-WO6, F5-WO6, F6-WO9; X17, PrISMa; the coverage matrix
  complete; the preview parts of the v2 schema frozen.
- Recon 2026-12-21 found: turbine line item recorded only as slice S-1..S-8 (LINE07_DECISIONS :2167); "complete"
  coverage has no numeric definition; no registration of the v2 preview freeze found; PrISMa WO4/A21 waits for the
  user's Zenodo approval (merge 624743ba); X17 is on wp/X17 (manifest tested at 29d23fc7), merging after CI.

## Acceptance

The file exists, every E-F4/E-F5/E-F6 id in the three ADRs' "## Exit tests" sections has exactly one row (state the
counts per ADR in the file's header and in the report), every row has an anchor, and the open-WO list is at the end.
Report 200 to 300 words: counts met/partly/open/moved per ADR, the open WOs, the open line items, and anything that
contradicts the state file.
