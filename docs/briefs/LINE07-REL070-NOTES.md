# LINE07-REL070-NOTES: draft release notes for 0.7.0 and an audit of the user documentation against the code

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`. Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rel070n`, branch `wp/REL070-NOTES` (base wp/F6-WO7). Work
only there; commit named paths; do not push; never set `reviewed`. Trailers: `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`.

**Cores are scarce:** one core, short probes (about a minute), no wide suite, thread pins 1; scripts and temporary files in `~/.cache/line07/rel070n/`; environment
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. Read by section (`grep -n '^#'` first). Budget 200k context: commit what is complete before it ends.
No em dashes. State what you established, what you assumed, and what is open, each open question with a default. A question only the user can
answer is listed as such; nothing waits for it.

0.7.0 is cut when F4 and F6 have merged. Prepare its text now, so that it does not lie on the critical path. This tree has F5 and F6 but not F4's last part: read that
with `git show wp/F4-WO4b:<path>`.

**Part A, the draft notes.** Same form as 0.6.0's entry in `CHANGELOG.md`. Sources: `docs/roadmap/roadmap.md` 0.7 (line items and acceptance), the exits and line items in
`docs/LINE07_WORKORDERS.yaml` in the main checkout, "Owed at REL070" in `docs/LINE07_STATE.md` (every point there must appear), the manifests' limitations of F4, F5, F6, F8,
the X items (X08, X09, X10G, X11, X17, PrISMa), STAB-1, FL-1, `docs/derivations/L07-SPEC1-rulings.md` 2.4 (what may and may not be claimed) and 3.3 (the frozen and the preview slots), the
reviews in `docs/reviews/`. Every claim carries its evidence (path) in an HTML comment. What is open (E-F6-6 and L07-6, F6-FIX, E-F6-15, V17's result) is marked
`PENDING(<id>)`, never guessed. Write for a chemical engineer who uses the simulator: what is new, what it is good for, what it does not do, what
changes for an existing user, which digests moved.

**Part B, the audit.** Go through the user-facing pages (README, `docs/` pages that `scripts/doc_pages.py` and the site build from, the example notebooks, the messages' `action` texts of the codes 0.7
added). For each statement about 0.7's subjects (property methods and overrides, phase equilibrium, `std.*` units, controllers, energy connections, expressions, templates,
replay): is it true of the code? A table: page and line, statement, true / stale / missing, `file:line`, fix. Fix what is plainly stale (generated pages through their
generator); list what needs a decision. Run the commands a page tells the user to run, where they take under a minute.

**Part C.** One example a new user is missing most: a small v2 flowsheet with a controller, an energy connection and a template, as a tested file in the form of the existing
examples (its result VERIFIED, run in under a minute). Skip it if A and B use up the budget, and say so.

**Acceptance:** every "Owed at REL070" point present; no claim without a path; `doc_pages.py --check`, the site or link tests that exist, `ruff check .` and the example's test pass.
No edit under `src/` (a wrong message text is listed, not changed). No version bump.

**Deliverable:** `docs/briefs/REL070-notes-draft.md` (not `CHANGELOG.md` itself), `docs/REL070_DOC_AUDIT.md`, the fixes, one commit per part.

**Report (at most 250 words):** counts of true, stale and missing; what you fixed; the claims still PENDING; what needs a decision.
