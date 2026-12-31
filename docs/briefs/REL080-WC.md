# REL080-WC: draft release notes for 0.8.0 (opus-engineer)

Do not spawn sub-agents yourself. Planned 180k context, hard stop 250k: commit what is complete, write where you stopped, end. Read `docs/LINE08_RULES.md` and through it `docs/LINE07_RULES.md`.
Worktree and branch: given at launch. Work only there, commit named paths, prefix `REL080`, no push, no edit under `src/`, no version bump. No em dashes. Read large files by section or `grep`.

**Deliverable.** `docs/briefs/REL080-notes-draft.md`, the working text of the 0.8.0 entry of `CHANGELOG.md` in the form of `docs/briefs/REL070-notes-draft.md` (its opening, "In short", then by subject, then
"what changes for an existing user", limits, the list of what is `PENDING`). Not `CHANGELOG.md` itself; its "Unreleased" section is a source and every point of it must reappear or be dropped with a reason.
Write for a chemical engineer who uses the simulator: what is new, what it is good for, what it does not do, what to do differently. Short: a reader finds the answer in the first screen.

**It must contain** (tick each one off in a table at the end of the draft, with the line where it stands):
1. The 34 phrases of `release/lines/0.8.json`, each exactly once and word for word.
2. Every item of section 6 of `docs/briefs/REL080-line-0.8.md`.
3. From the log `docs/LINE08_DECISIONS.md`: the entries of 12-30 12:49Z and 13:22Z (the refusal `carried_components_mismatch` with the review's case N1; the five W3 digests, old and new; vinyl chloride's InChIKey; a
   parameter set that names an old one no longer matches, without a message of its own); 12-30 20:47Z Q-3 (`cancel_job`'s description is not right for what can be gone on from: the correct words, and that it is
   corrected in 0.9); 12-31 on `docs/m03-ipopt-audit.md` section 12 (its status line is old; ADR 0032 Amendment 2 is Accepted).
4. Agent evidence as the card `ofs-08-rel080-v17-carry` asks (`docs/briefs/REL080-CARDS.md`): the 27 of 30 are of 0.6.0's product, and no agent has used the operations that 0.7 and 0.8 add.
5. What REL080-WA changed: the refusal of a run in time on a version 1 revision; the reactor records file, that these data are not in the package (X13-Q9), and how to register them.
6. What went to 0.9 or later (`docs/roadmap/roadmap.md`, sections 0.9 and "Later, no line yet"), in a few lines.
7. Each exit and line item of `docs/LINE08_WORKORDERS.yaml` that is not plainly met, as it is.

**Evidence.** Every claim carries its evidence (path and line, or commit) in an HTML comment. The originals are the code, schemas, tests and manifests at your head; an ADR, a log entry or this brief is a pointer to
them, not proof of what the code does. A statement about a source must be what that source says, not an abstract or a summary of it. "Not found" is not "absent": say what you searched. A number is
quoted from its record, never from memory. Where the log and the code disagree, write what the code does and list the difference. What is open is `PENDING(<id>)`, never guessed: date, candidate, gate table, verdicts, reactor job.

**Checks you add nothing to but run:** each phrase counted once (a short script, its output in the draft's table); the paths in the HTML comments exist; `tests/test_rel_*.py` that read notes or phrases; ruff over
the tree. Commands shown to the user in the notes are run once each if they take under a minute.

**Report, 200 to 300 words:** how many claims you checked against their original, of about how many; which you could not decide; differences between log and code; what is PENDING; statements in user pages that you
found wrong in passing (not repaired: they are REL080-WD's).
