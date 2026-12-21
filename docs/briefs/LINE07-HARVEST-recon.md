# LINE07-HARVEST-recon: what still stands between main and REL070 (read-only location table)

Role: `recon`. Read-only: no edits, no commits, no builds, no test runs. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (skim the git section only). Budget about 80k context.
Read narrowly (`grep -n`, `sed -n` ranges, `git log --oneline`); never read `docs/LINE07_DECISIONS.md` whole (5 500
lines): grep it, newest matches first.

## Question

The 0.7 release (REL070) may start only when every 0.7 line-acceptance item and every in-scope exit is recorded met
(or explicitly moved by a recorded decision). Report, for each item below, its status on `main`
(`/home/eajfpeters/Code/OpenFlowsheet`) and on `wp/X17` (head d0c8bd32, worktree `.claude/worktrees/x17`, CI running,
about to merge), with the evidence anchor (`file:line` or commit). Status words: `met on main`, `met on wp/X17`,
`open` (say what is missing), `moved` (the decision that moved it, with its anchor), `unclear` (say what conflicts).
Locate and quote; do not judge quality.

Known since 2026-12-17 (`docs/LINE07_DECISIONS.md` ~4026, LINE07-REST-recon): then open were the turbine line item
(S-1..S-8 passed but not recorded as the line item), coverage "complete" (no numeric definition; 132/50/82), `std.*`
equivalence, v2 preview freeze, and F4/F5/F6 manifests at the slice commits. Since then merged: W3, X09, X10G, X11,
PrISMa (WO4/A21 waits for the user's Zenodo approval), F6WO6 (E-F6-5/-6 NOT MET), CH07, F6GAP (CAP-PILOT-2: D17 step 1
7 of 9, step 2 3 of 4; GAP-3 TH-R1 and GAP-4 GP-M2 open; `docs/briefs/CAP-PILOT-2-report.md` :38-45). Confirm or
correct each of these with the current anchor.

Items (roadmap `docs/roadmap/roadmap.md` "### 0.7", the "Line acceptance" bullet):

1. Seider's vinyl chloride process against its Table 2.7 (W3): recorded met where?
2. The textbook turbine with no declared phases: recorded as the line item where, or still only as S-1..S-8?
3. A VLLE decanter (X08/W2): recorded met where?
4. A complete coverage matrix: what "complete" is registered as (X10 / X10G registration), and the latest counts.
5. `std.*` proved equivalent to the legacy units (ADR 0065 D17, E-F6-5, E-F6-6): current counts, which cases are open,
   whether any decision moved GAP-3/GAP-4 or the line item; whether a brief or ruling for GAP-3/GAP-4 exists.
6. The preview parts of the v2 schema frozen: where registered, recorded met or not.
7. Exit tests of ADR 0063 (E-F4-*), 0064 (E-F5-*), 0065 (E-F6-*), 0067 WO4/WO6 (E-F8-*) and the X items (X08, X09,
   X10G, X11, X17, PrISMa registrations' exit ids): count recorded met, list open ids, per package; manifest status per
   `evidence/<pkg>/*/manifest.json` (latest commit dir).
8. PrISMa WO4/A21: what exactly waits for the user, and whether 0.7.0 can ship without it (registration text).
9. Items already on REL070's own list (grep LINE07_DECISIONS for "REL070"): list them with anchors.

## Output

One table, one row per item (item, status, anchor, one-line note), then at most 10 lines on anything inconsistent.
200 to 300 words plus the table.
