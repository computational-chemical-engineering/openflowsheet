# LINE08-D08-TX-R8: how a user gives a scenario, and where the route and the certificate stand

Design lane, `architect`. Worktree `.claude/worktrees/d08tx`, branch `wp/D08-TX8` (from `wp/TX-WO6` 1eca90be6). Documents only, no production code; trial scripts in `~/.cache/line07/d08tx8/`. Do not spawn sub-agents, do not push. **Budget: 180k tokens planned, 250k hard stop.** Read by `grep` and ranges. Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`, newest text in worktree d08f7c. Registers: R-1419, R-1420, R-1421.

**Why.** TX-WO6 built the run kind `transient` from the request to the result, and its certificate works (TX-4 and TX-9B through `submit_run`: `VERIFIED`). Two things stop TX-WO9 from offering it to users, and one makes the code worse than it was. TX-WO7 (checkpoints, resume, `forced_replay`) runs beside you in worktree tx.

**Question A (finding TX-WO6-A).** `submit_run` takes a document as `{revision_id}` or `{artifact_id}` (ADR 0066 D11, B-5). None of the 41 operations makes an artifact of kind `dynamic_scenario`, so no user can give a scenario. The engineer proposes a third form, `{"document": {...}}`, stored by the job as its artifact; the alternative is an operation that stores a document. Rule on it. Look at: how `optimization` gets its request document; how an idempotency key, the request's hash, the replay bundle and the size limit of a request see an inline document; that a second run with the same scenario, or a resume, can name what the first one stored; what a read-only or restricted capability may do. State the exact schema change (`job.schema.json`, `submit_run`), the refusals with codes and pointers, and which surface pins move.

**Question B (finding TX-WO6-B, from the code, not run).** A scenario event names its functional program by SHA-256 and `bind_dynamic` takes the programs beside the scenario; the kind has no document role for them. **First show by a run that it is so.** Then rule: where the programs come from in a request (a role of the kind, inside the scenario document, or the revision's own functional records), or that 0.8 refuses such an event with a typed code and words, and what that leaves a user without. Prefer the least new surface.

**Question C (layers).** `.codehealth/config.toml`, contract `repo-layers`: `application` above `runs` above `dynamic` above `verify`. `runs/transient.py` imports `application/` (six edges); `validation.validate` imports `v2_dynamic`, which imports `validation` (a cycle, seven edges); `verify/trajectory*.py` imports `dynamic/` (three edges). Debt: 18.70 to 26.90 in TX-WO6, 2.00 to 24.00 in TX-WO6A (`codehealth diff`). The user wants the code health above 9.0 for 0.8, by better structure and not by a changed contract alone. Give the target place of each module, with the moves as one mechanical order for a Sonnet or Opus engineer: which file goes where, which names move, what must stay bit-equal, the check. A changed contract is allowed only where the order of the layers is truly wrong, with the reason. Item 4 of the certificate must keep its independence from the integrator (`TX-design.md` section 7: nothing from `formula.py`), wherever it stands.

**Authority.** ADR 0066 with its amendments (D10 to D13, B-5), ADR 0067 (bundle), ADR 0019 and 0020 (operations, refusals), `docs/design/TX-design.md` section 7, `docs/TX_DECISIONS.md` parts TX-WO6 and TX-WO6A, `docs/design/TX-WO9-submit_run.md` (the proposed text of `submit_run.md`). The user on 2026-11: outward interfaces may be redesigned now, through an ADR, without shims.

**Deliver, in this order, each committed.**
1. `docs/design/TX-design.md`, a new section 14 with the rulings, each with the rejected alternative and its reason.
2. An amendment of ADR 0066 for A (and B if it moves a schema), status Proposed; no accepted sentence is edited.
3. The text of `submit_run.md` for TX-WO9 as it reads with A and B, in `docs/design/TX-WO9-submit_run.md`. It is limited by the size rule that the served descriptions have; name the test.
4. A draft of the Desk card (question, options, action text per option; "the user", no first names) that asks for the amendment and the text of `submit_run.md` together: `docs/briefs/TX-R8-card.md`.
5. Work orders as rows for section 9: TX-WO6B (A and B, with tests and a control that must fail) and TX-WO6C (the moves of C), each with its size and what it may run beside.
Register entries for each ruling.

**Stop:** an accepted text contradicts another in a way the amendment cannot repair.

**Runs.** `.venv/bin` of the root checkout first on PATH, `PYTHONPATH=src:.:scripts:tests:tests/f7:tests/tx`, OPENBLAS, OMP and MKL threads 1, one process, through `~/.cache/line07/light.sh`.
Commits by named path, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes.
**Report (at most 220 words):** the three rulings in one or two lines each; the run that shows B; which pins move; what the user must sign; head; not verified.
