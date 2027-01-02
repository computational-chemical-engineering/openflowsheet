# X27-REVIEW2: review of WO3 and WO4, and the rulings that WO5 needs

Agent: `reviewer`, worktree `.claude/worktrees/x27w4`, branch `wp/X27-WO4`. Do not spawn sub-agents. Context: 200k planned, 250k hard stop. You change no code. You write `docs/reviews/X27-review2.md` (at most 130 lines), commit it, no push.

**Object:** `git diff wp/X27...HEAD -- src tests examples schemas` without what came from main: `units_v2/external_block.py` (WO3, with the rule of DC3), `adapters/external/session.py`, the typed way out of `compile/casadi_backend.py`, the template and the example (WO4).
**Judged by** `docs/design/X27-external-models.md` (4.2 to 4.5, 5.2, 7, 9, 11, gates G4, G8, G9, G19, G20), `docs/X27_DECISIONS.md` (sections X27-WO3, X27-DC3, X27-WO4). The algebra of the projection is checked three times (`X27-DC1` to `-DC3`): do not derive it again; check that the code is what DC3 says.

## Questions

1. **The process.** Can a model hang, crash, flood its output, or answer wrongly in a way that hangs the run, leaves a child, gives a wrong number, or reaches a shell, a path or an unescaped message? Is a time limit ever able to steer the path of a solve? Race conditions between the limit and an answer that is just in time.
2. **The cache and the two sessions** (solver and verifier): can an answer of the one reach the other?
3. **Rulings**, each at most eight lines, exact enough to build: (a) where the route catches `BlockFailedError`, which outcome and message the run gets, what the certificate says when the block is dead, and the test; (b) members of an answer that the protocol does not know: fault or ignored, seen from a model written for a later version; (c) whether the verifier's calls count in the budget; (d) a process that the model itself starts is not ended on POSIX: accept and say so, or end it (process group), and the risk of each.
4. **The template:** read `examples/external/template/` as someone who knows only Python and has never seen this repository. Where would you have to guess?
5. Six to ten mutants of your own, other than those in the log: which survive?
6. What must WO5 (`units_v2/external_unit.py`: declaration, rows, forms, start, closing rule) know that the note does not say?

**Output:** sound or not; findings as must fix, should fix, note, with `file:line` and evidence; the rulings. Say what you did not check, and how many of about how many statements you checked. 'Not found' is not 'absent'.

Runs: `~/.cache/line07/light.sh`, at most 2 cores, `PYTHONPATH=src` (the root environment imports the main checkout's `src`). Stop only processes that you started, by id. Report in chat: at most 200 words.
