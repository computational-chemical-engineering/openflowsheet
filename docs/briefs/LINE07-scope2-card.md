# Card ofs-line07-scope-2 (DECISION-REQUEST to hub 2026-12-22; acting session OpenFlowsheet-TR09)

Verify with `python3 ~/.claude/tools/decision_desk_verify.py D ofs-line07-scope-2 --action "<text>"`, text exactly as
below (without the "A (recommended): " marker).

Context: the exit harvest (`docs/LINE07_EXIT_HARVEST.md`, main 3dcfcb43) shows what stands between main and the 0.7.0
release. Met: ADR 0063/0064/0065 Accepted, Seider VCM against Table 2.7, the VLLE decanter, the coverage matrix (ADR
0065 Am. 8 definition), G17 on v17-c3, F8 WO4/WO6, X08-X11, PrISMa (except WO4, which waits for the user's Zenodo
approval). Exits: F4 5 met, 3 partly; F5 8 met, 3 partly, 2 open; F6 12 met, 4 partly, 6 open. Nine work orders were
never built: F4-WO4b (medium), F5-W3 (small to medium), F5-W5 (medium), F6-WO3 expressions (large), F6-WO7 std.pid and
constructs (large), F6-WO8 templates and scaling (large), and the F4, F5, F6 close-outs (small). Line items still open:
`std.*` equivalence (GAP-3 TH-R1 open; GAP-4 needs a design-lane reading of "proved"), the v2 preview freeze (never
registered; two preview parts, templates and expressions, are not built), the turbine judged as the line item. On
2026-12-17 (card `ofs-line07-scope`, B) the user kept the full X-item scope; this card is about the unbuilt ADR work
orders, which that card did not weigh. Estimate (not measured): A about 1 to 2 days of work before the release, then the
release itself about 15 h of CI; B about 5 to 8 days before the release; C about 2 to 3 days. The pre-sign card
`ofs-line07-rel070-presign` (A) stays valid under every option.

A (recommended): Release 0.7.0 without the unbuilt large and medium work orders: move F4-WO4b, F5-W3, F5-W5, F6-WO3, F6-WO7 and F6-WO8 with their open exits to 0.8 by a recorded roadmap amendment, each named in the 0.7.0 notes as not built; register the v2 preview freeze over the preview parts that exist and leave templates and expression uses unfrozen; before REL070 build only GAP-3, the design-lane reading of GAP-4, the F4, F5 and F6 close-outs, the turbine line-item judgment, the X17 merge and X17 Q1.

B: Keep the full 0.7 scope: build all nine work orders and close every line item before REL070.

C: Middle: also build F4-WO4b and F5-W3 before REL070; move only F5-W5, F6-WO3, F6-WO7 and F6-WO8 (with their open exits) to 0.8 as in A.
