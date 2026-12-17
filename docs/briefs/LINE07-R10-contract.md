# LINE07-R10: the 1.0 product-contract draft (Codex review row 10; card `ofs-line07-codex-row10`, choice A)

Design lane, `specifier`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first). Docs
only; no code, no push, no web access needed. Budget about 80k context. Report at most 20 lines.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/r10`, branch `wp/R10` (base = main). Another
specifier works on `wp/X08` at the same time; do not touch that worktree.

## Why

The user signed card `ofs-line07-codex-row10` choice A (2026-11-30): "after SM, one specifier pass writes
`docs/roadmap/1.0-contract-draft.md`; the user reviews it before anything binds" (`docs/LINE07_DECISIONS.md:813`).
The external review's recommendation 10 (branch `review/codex-2026-11`, read it with
`git show review/codex-2026-11:docs/reviews/EXT-codex-project-review.md`, lines 67-75 and 116; the triage row is in
`...-triage.md` row 10): "Define the 1.0 product contract before scheduling the last feature families. ... a short 1.0
acceptance draft for supported migrations, reproducible installs, evidence and user workflows, with scientific
envelope and deployment tiers. Success is an independent user completing a supported study from install through
replay and understanding the limits, with each optional specialist package reporting its own evidence."

## Read by section

- `docs/roadmap/roadmap.md`: "### 1.0" (:135-140), "## Long-term goals" (:142 on), the line acceptances of 0.7 to 0.10
  (grep `Line acceptance`).
- `docs/blueprint-v3.1.md` "### 14.6 v1 acceptance" (:604-606): the architectural authority's v1 criteria
  (100 distinct benchmark cases, 25 cross-implementation comparisons, 95 % verified success, ...). The draft must
  state, row by row, how it relates to 14.6 (restates, refines, or would need an ADR to change); it may not silently
  drop a 14.6 criterion.
- `docs/support-matrix.md` (headings), `docs/derivations/release-procedure.md` (headings), and what CLAUDE.md says
  about `implemented`, `tested`, `reviewed`, `released`.

## Deliverable

1. `docs/roadmap/1.0-contract-draft.md`, status line "Draft for the user's review; binds nothing", at most about 200
   lines: (a) the contract's scope (what "1.0" promises a user, what it does not); (b) acceptance rows, each with a
   measurable criterion and the evidence that would show it: supported migrations (schema versions, project records,
   replay bundles), reproducible installs (platforms, wheels, pinned environments), evidence (verification grades,
   certificates, benchmark and cross-implementation counts), user workflows (the independent-user study from install
   through replay), scientific envelope tiers and deployment tiers, how a specialist package (solids, polymers, DEXPI,
   ...) reports its own evidence; (c) a table mapping each row to blueprint 14.6 and to today's state (met / partly /
   not, with a file anchor); (d) what would change in the roadmap if the user adopts it (for example whether 1.0's
   feature families move); (e) open questions for the user, each with a default.
2. One commit on `wp/R10`, message `R10: 1.0 product-contract draft (specifier)`, named paths only, trailers
   `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
   `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.

## Report (at most 20 lines)

The commit sha; the acceptance rows in one line each; the 14.6 rows the draft would change; the open questions.
