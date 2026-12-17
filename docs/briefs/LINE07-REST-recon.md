# LINE07-REST-recon: where each remaining 0.7 item stands (read-only location table)

Role: `recon`. Read-only: no edits, no commits, no builds, no test runs. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (skim the git section only). Budget about 80k context.
Read narrowly (`grep -n`, `sed -n` ranges, `git log --oneline`); never read `docs/LINE07_DECISIONS.md` whole (4 000
lines): grep it.

## Question

For each item below, report its status on `main` (`/home/eajfpeters/Code/OpenFlowsheet`, branch main) and on any
unmerged branch or worktree (`git worktree list`; worktrees under `.claude/worktrees/`), with the evidence anchor
(`file:line` or commit). Status words: `done on main`, `done on branch <b> (not merged)`, `in progress on <b>`,
`designed, not started` (a spec, ADR or brief exists), `not started` (nothing found), `unclear` (say what conflicts).
Do not judge quality; locate and quote.

Items (roadmap `docs/roadmap/roadmap.md` "### 0.7"):

1. ADR 0063, 0064, 0065: status line of each (Accepted or Proposed; amendments proposed but not accepted).
2. Remaining exit tests of F4, F5, F6 (ADR 0063/0064/0065 "## Exit tests"): which E-F4-*, E-F5-*, E-F6-* ids are
   recorded met, and which are not (grep the package files `docs/F4_DECISIONS.md`, `docs/F5_DECISIONS.md`,
   `docs/F6_DECISIONS.md` and `evidence/F4|F5|F6/*/manifest.json`). A count plus the list of open ids is enough.
3. F8 WO4 and WO6 (ADR 0067): done or not.
4. X01 selectability, X10 gaps, X09, X17, X11 rest, PrISMa: any spec, ADR, brief, branch or code.
5. W3, Seider's vinyl chloride process against its Table 2.7: branch `wp/W3` head, its manifest status, its review
   (`docs/reviews/W3-review.md` on that branch) and whether Table 2.7 is recorded met (grep `docs/W3_DECISIONS.md` on
   wp/W3 for "Table 2.7", "C1", "tolerance"); what blocks its merge (grep LINE07_DECISIONS for "W3" in its last 40
   matches).
6. Line acceptance items: "the textbook turbine with no declared phases"; "a complete coverage matrix" (latest
   admitted/VERIFIED counts, e.g. "132/50/82", and what "complete" was registered as); "`std.*` proved equivalent to
   the legacy units"; "the preview parts of the v2 schema frozen". For each: where it is registered and whether it is
   recorded met.
7. Any other open 0.7 package named in `docs/LINE07_STATE.md` "Order and gates" (rows WT, Xs, R) with its state.

## Output

One table, one row per item (item, status, anchor, one-line note), then at most 10 lines on anything that looked
inconsistent. 200 to 300 words plus the table.
