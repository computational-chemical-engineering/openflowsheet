# REL080-WD: audit of the user documentation of 0.8's subjects against the code (opus-engineer)

Do not spawn sub-agents yourself. Planned 200k context, hard stop 300k: commit what is complete, write where you stopped, end. Read `docs/LINE08_RULES.md` and through it `docs/LINE07_RULES.md`.
Worktree and branch: given at launch. Work only there, commit named paths, prefix `REL080`, no push, no version bump. No em dashes.

**Question: is each statement what the original itself says?** The originals are the code, schemas, tests and evidence manifests at your head. Pages: `README.md`, `docs-site/guide/` (runs in time, interfaces, generic units,
limitations, environments and installation), `examples/README.md` and the example documents of 0.8, the descriptions and `action` texts of the message codes that 0.8 added (`git diff v0.7.1 HEAD` over
`src/openflowsheet/messages/catalogue/`), and any point listed by REL080-WC's report. Subjects: `submit_run` and its run kinds, scenarios, events, checkpoints and `resume_from`, `get_trajectory`, `std.flash.dynamic`, `std.pid.dynamic`,
the four reactors and their records, co-simulated units, the optional environments on four platforms.
A statement about a source must be what that source says, not an abstract or a summary of it. "Not found" is not "absent": say what you searched. Say how many statements you checked, of about how many, and which you could not decide.
Run the commands that a page tells the user to run, once each, where they take under a minute.

**Points from REL080-WC (the draft `docs/briefs/REL080-notes-draft.md`; check each against the code first):**
- `docs-site/guide/optimisation.md` says nothing on resuming.
- `docs-site/guide/generic-units.md`, "What is not available", says that expressions are refused, but events of a run in time take them.
- No guide page was found that says a 0.7.1 bundle with `std.*` units may replay as `MISMATCH` on 0.8. This is decided behaviour, not a defect (ADR 0067 D5 step 5: a changed built-in reruns as `compatible_reproduction`, its differences listed). Put it on the replay page, with what a user does.
- `cancel_job.md` stays as it is until 0.9.

**Deliverable:** `docs/REL080_DOC_AUDIT.md`, a table (page and line, statement, true / stale / missing, `file:line`, fix), and the fixes of what is plainly stale, generated pages through their generator. **Not changed, only listed:**
served descriptions and schemas (they would add link c_34), files in the scopes of A-18 part (3) (`docs/m03-ipopt-audit.md` among them), anything under `src/` other than a message text that is plainly wrong, and what needs a decision.
A changed message text moves the catalogue's fixtures: taken again by their generator in their own commit.

**Acceptance:** `scripts/doc_pages.py --check` and the `--check` of every generator over a file you moved; the tests of messages, doc pages, examples and README; `tests/test_t08_w2_surface_digest.py`; ruff over the tree.
**Report, 200 to 300 words:** counts of true, stale and missing; what you fixed; what needs a decision, each with a default.
