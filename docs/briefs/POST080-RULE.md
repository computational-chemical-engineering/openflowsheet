# POST080-RULE: three short rulings after 0.8.0's verdicts (F-2, F-4, F-7)

Design lane, `specifier`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE08_RULES.md`. Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/post080r`, branch `wp/POST080-RULE`, from fb2aa630f. You write one document, `docs/derivations/POST080-rulings.md`, at most 120 lines, and commit it
(prefix `POST080`, trailers as in `docs/briefs/POST080-BUILD.md`). No code, no test, no edit of the release procedure or of M02's note: the document gives the exact text of each amendment, as Proposed. No push. Budget 120k tokens, hard stop 250k.
Originals: `docs/reviews/REL080-verdicts.md`, findings F-2, F-4 and F-7. A statement about a source must be what that source says; say what you searched when you did not find something.

1. **F-2, the kill chain's two bounds.** Registered (`docs/design/M02-pymrm-adapter.md:731-737`): G3 (c) the child gone at most 2.5 s after the TERM; (f) exit 71 at most 3 s after the spawn. The tests allow 3.5 s and 7.0 s since d89f0fabb (`tests/test_m02_kill_chain.py:88`, its comment and its review), on every platform, because a slow shared runner fails them for time alone.
   Measured at the candidate, whole test included: (c) at most 2.007 s, (f) at most 2.128 s on both Linux legs and the workstation. What does each bound protect (one grace period of 2 s told from two; the child's own limit of 30 s)? Rule: restore, amend, or separate what is measured from the start-up time of a slow host (the test already writes `MEASURED`). No bound may be weakened only because it is missed: say what the chosen number still proves.
   Give the exact assertions per platform, one control that must fail, and the text of the amendment to the note if one is needed.
2. **F-4, the four long drum tests** (`OPENFLOWSHEET_F7_LONG=1`, 166 s and 4 s): no record at a candidate runs them. Rule where they run from 0.9 on (a CI leg, the RC job, or both) and which record holds them; give the amendment's text. CI time and the release job's 8 cores are the cost.
3. **F-7, one CI run at K3 before J.** At 0.8.0 a new test first met Windows and the job without extras at the candidate; it cost two cuts of about 2.5 h each. Rule whether the release procedure asks one green CI run at K3 before J, and what it does not replace; give the text. The user's gate rule (`CLAUDE.md`, "One gate rule") stays as it is.

Say for each ruling whether the user must accept it (a change of the release procedure, of a registered criterion) and, if so, one plain sentence for a card.
**Report, 15 lines:** commit, each ruling in one line with its reason, what needs the user, what you could not decide.
