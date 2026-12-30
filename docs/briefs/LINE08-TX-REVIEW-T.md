# TX-REVIEW-T: the design review of three tool texts (reviewer)

Planned 90k tokens, hard stop 150k. Do not spawn sub-agents. Do not push. Worktree `txrevt`, branch wp/TX-REVT at 41a76f556
(all of TX but TX-FIX-F, which touches no text of a tool). Rules: `docs/LINE08_RULES.md`, `docs/LINE07_RULES.md` in worktree d08f7c (edit
nothing there). Logs in `~/.cache/line07/txrevt/`; the environment as in `~/.cache/line07/txjoin/env.sh`.

**The texts.** `src/openflowsheet/application/bindings/descriptions/get_trajectory.md` (new), `docs/design/TX-WO17-submit_run.md`
and `docs/design/TX-WO17-get_artifact.md` (proposed in place of the signed ones). The user signs them on a card; before that the
design lane says whether they are right. This is the `design-lane` review that `descriptions/REVIEW.json` asks for.

**The originals.** The code: `application/trajectory_service.py`, `dynamic/thinning.py`, `application/artifact_service.py`,
`application/run_documents.py`, `application/operations.py`, `application/contract.py`, `dynamic/options.py`,
`dynamic/schema_findings.py`; ADR 0066 Amendment 5 (Proposed); the review `docs/reviews/LINE08-TX-review-C2.md`, question 0 and its
part on `submit_run`; the trial `docs/reviews/LINE08-TX-client.md` in worktree d08f7c.

**Questions.**
1. Is each statement of the three texts what the code does? Try each that a call can decide. A statement about a source must be
   what that source says, not an abstract or a summary of it. "Not found" is not "absent": say what you searched. Say how many
   statements you checked, of about how many, and which you could not decide.
2. Over **MCP**, as a client that knows only the served list: submit the served example's run, wait, list the variables, read two of them at
   the end, their extremes, and a page with `every`; one refused request each for an unknown variable, a job without a
   trajectory, and `t_to` before `t_from`. TX-WO17 tried this through `dispatch` only. Local server or stdio; stop it afterwards.
3. What would mislead a user who knows only the text? At most five points, each with the replacement words, inside the limit
   of 1500 characters.
4. Does Amendment 5 say what was built? Is a contract of `get_trajectory` one that 0.9 would have to break?
5. The debt: `get_trajectory` has eight parameters in the protocol and the facade (4.0 points). Accept or name the change.

**Write** `docs/reviews/LINE08-TX-review-T.md` (at most 90 lines): per text `approve`, `approve with changes` (the words given) or
`do not approve`; then the answers. Commit it. Change no code, no served text, no REVIEW.json.

Report at most 200 words: the three verdicts, must-fixes, the MCP result, what was not decided.
