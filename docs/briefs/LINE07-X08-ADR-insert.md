# LINE07-X08-ADR-insert: insert the accepted X08 amendments into ADR 0064 and 0065 (Sonnet)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Budget about
100k context. Report 150-250 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, head 158c1dc6. Docs only. Do not
push (the orchestrator pushes). Commit message prefix `X08:`, named paths only, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.

## Authority

Card `ofs-line07-x08-adr-amend`, option A, VERIFIED 2026-12-12 (signed by the user 2026-12-11T15:17Z): "Accept the X08
amendments to ADR 0065 (Amendment 7: 7-1 to 7-12, D1 carried index, R2, X08-F3, sheet S-1 to S-3) and ADR 0064 (64-a to
64-h, R8) as listed in docs/reviews/X08-review.md, with the seven notes on the card; insert them into the two ADRs on
wp/X08 (docs-only commit)". The seven notes are items 1-7 of `docs/briefs/LINE07-X08-ADR-card.md` on main
(`/home/eajfpeters/Code/OpenFlowsheet/docs/briefs/LINE07-X08-ADR-card.md`, lines 18-36).

## Task

1. Read `docs/reviews/X08-review.md` lines 274-320 ("ADR card texts") on wp/X08: two tables of ids, each pointing to
   a source `file:line` (in `docs/derivations/`) or giving its text inline ("see below").
2. ADR 0065 (`docs/adr/0065-*.md`): append a section `## Amendment 7 (2026-12-12, X08; card ofs-line07-x08-adr-amend A)`
   after `## Amendment 6`, following Amendment 6's layout. One entry per id (7-1 to 7-12, D1 carried index, R2, X08-F3,
   sheet S-1 to S-3), each naming its section (D1, D6, D9, D16, sheet) and quoting the source text **verbatim** (the
   cited lines; where a cited line starts mid-ruling, quote the whole sentence or bullet it belongs to, no rewording).
   7-5 and 7-11 use the replacement sources the table names (the batch text at line 217 is superseded). Add the
   Amendment 7 row to the amendment index table (the one with the `Amendment 6 (2026-11-30)` row, near line 648).
3. ADR 0064 (`docs/adr/0064-*.md`): append `## Amendment N (2026-12-12, X08; card ofs-line07-x08-adr-amend A)`, N
   the next free amendment number in that file, with 64-a to 64-h and R8 the same way. 64-h: the exit-test sentence
   edit is recorded as an amendment entry quoting the old phrase "1e-8 absolute" and the added text; also apply the
   edit in place in the E-F5-4 line under "## Exit tests", with a pointer "(Amendment N, 64-h)".
4. In each new section add a short "Notes accepted with this amendment" list: card items 3-7 verbatim (the
   diagnostics choices, the named 0.7 limitations, the 0.8 defaults, the two reader notes, E-F6-4 met in full).
   Item 7 supersedes the review's last line ("E-F6-4's case half not met").
5. Change nothing else. No `src/`, tests, manifests or other docs.

## Acceptance (the orchestrator judges on these alone)

- C1 `git diff --stat 158c1dc6..HEAD` lists exactly `docs/adr/0064-*.md` and `docs/adr/0065-*.md`; one or two commits.
- C2 every id of the two tables appears once in its ADR's new section (list them with `grep -c` in the report).
- C3 a script (keep it in `~/.cache/line07/x08-adr-insert/check.py`) that, for each id with a `file:line` source,
  asserts the source line's text (stripped of leading list markers) occurs verbatim in the new section; print
  `SUMMARY adr-insert PASS n/n` or the failing ids. Run and report it.
- C4 any docs generator `--check` covering the ADRs still passes (search `scripts/` for one that reads `docs/adr`; if
  none, say so).

Report: commits, C1-C4 with numbers, any source line you could not place verbatim and why.
