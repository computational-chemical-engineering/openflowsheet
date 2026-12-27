# LINE07-D08-F7-R2: the F7 refresh corrected after its review, and the level-loop drum as a document

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (cores: every script through `~/.cache/line07/light.sh`). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/d08f7`, branch `wp/D08-F7`. No change under `src/`; scratch in `~/.cache/line07/d08f7b/`; environment `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`; the built F6 is wp/F6-WO7 (worktree f6wo7, read-only).

**Read:** `docs/design/F7-refresh.md`; `docs/reviews/F7-refresh-review.md` (the specification of this work order); ADR 0066 by section. If `docs/derivations/TX-registration.md` exists on wp/D08-TX, read its case table: the design must
be able to state every case in it.

**Task.** Edit `docs/design/F7-refresh.md` in place (it stays one document; a short "Changes after review" list at the end):
1. **M1 to M4** as the review rules them. The step operator, the locator, the ledger and the checkpoint body are written **for variable order 1 to 5** from the start, though F7 ships order 1 as a harness;
   `transient` stays `declared` until TX's integrator. State what F7 must freeze and what it must leave open so that order 1 to 5 adds no schema change.
2. **M5 / SQ-F7-6: the input document of a drum with a level loop.** What a user writes: vessel volume and shape, initial holdup, the level as a derived quantity, valve or outlet rows, the controller, the
   horizon and output grid. Give the complete example document, the variant parameters and kinds it needs, which are new, and the refusals. Prefer the smallest set that also
   carries the heated drum, the draining vessel and the two-tank case.
3. **Prototype the corrected event rule** outside `src/`: one run across a phase appearance and back on a surrogate or on `std.flash`'s own point; show that the event is located in a bounded number of trials, that the new phase
   is seeded, and mass and energy close over the event at order 1 and at order 2.
4. Work orders revised (order, size, acceptance numbers). The review's two questions: take both of its recommendations as defaults (dormancy and wall or rotor holdups to X26; `optimization` resume
   stays in F7), marked as the user's to change at the card.
5. **The card text** for ADR 0066's acceptance, one screen, neutral wording ("the user"), options A (accept with the amendment) and B (not now), and each default listed in one line.

**Deliverable:** the edited note, `docs/briefs/F7-ADR-card.md`, committed on the branch (named paths; trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`). No push. No em dashes. Budget 200k. **Report (at most 250 words):** how each must-fix is closed; the example document's size and its new kinds; the
prototype's numbers; the work-order list; what is still untested.
