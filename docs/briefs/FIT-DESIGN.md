# FIT-DESIGN: review of FIT-1, two crashes, and the four rulings

Agent: `reviewer`, worktree `.claude/worktrees/fit`, branch `wp/FIT`. Do not spawn sub-agents. Context: 180k planned, 250k hard stop. You change no code. You write `docs/reviews/FIT-review.md` (at most 130 lines), commit it, no push. This is the package's one design-lane pass.

**Read:** `docs/roadmap/1.0-format-fit.md` (what the format must carry for the special fields, and its open items R1 to R4), `docs/FIT_DECISIONS.md` (what FIT-1 built and left open), the diff `git diff main...HEAD -- src schemas tests`, the prototypes `docs/design/prototypes/fit/`.

## Questions

1. **FIT-1's diff.** Does each construct that the program cannot compute end in a typed refusal at admission, and only those? Look for a valid document of today that is now refused, and for an unsupported one that still gets through. The corpus did not move (F0); is that enough evidence? A29 of `tests/test_v03_semantic_roles.py` now demands exactly two errors: is that a stricter test or a looser one than before?
2. **Crash 1:** a run with an adsorbed phase ends in an untyped `ValueError`. **Crash 2:** an unused definition with a second substream crashes the compile. For each: what should happen (refuse, or ignore with a notice), where, with which code; exact enough for a Sonnet agent, with the test that proves it. Is either a reason not to merge?
3. **R1 to R4:** write the rulings, each at most ten lines: what the format says, what stays out of 1.0, whether it can be added later without a breaking change, and the falsifier.
4. Two or three mutants of the admission check: does a test fail?

**Output:** merge as it is, merge after the named repairs, or do not merge; findings as must fix, should fix, note, with `file:line` and evidence; the two specifications; the four rulings. Say what you did not check and how many of about how many statements you checked. 'Not found' is not 'absent'.

Runs: `~/.cache/line07/light.sh`, at most 2 cores, `PYTHONPATH=src` (the root environment imports the main checkout's `src`). Report in chat: at most 200 words.
