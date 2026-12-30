# TX-FIX-T: the words of the text review (Sonnet)

Planned 90k tokens, hard stop 150k. Do not spawn sub-agents. Do not push. Worktree `txrevt`, branch wp/TX-FIX-T (41a76f556 and the
review). Rules: `docs/LINE08_RULES.md`, `docs/LINE07_RULES.md` in worktree d08f7c (edit nothing there). Logs `~/.cache/line07/txfixt/`; copy
`env.sh`, `one.sh`, `bat.sh` from `~/.cache/line07/txjoin/` and change the paths.

Specification: `docs/reviews/LINE08-TX-review-T.md`; its words are given and binding. No code changes but docstrings and the text files.

1. **`get_trajectory.md`** (served, new, not signed): the text of T-1 to T-3 as the review gives it; the last two paragraphs stay.
   At most 1500 characters. Its hash and count in `descriptions/REVIEW.json`; its two reviews stay pending.
2. **`docs/design/TX-WO17-submit_run.md`** (proposed): T-1's and T-5's words. **`docs/design/TX-WO17-get_artifact.md`** (proposed): T-4's
   sentence. The SERVED `submit_run.md` and `get_artifact.md` are signed texts: do not touch them.
3. **ADR 0066 Amendment 5** (Proposed): the three corrections of question 4, and one sentence more: "`rows` holds numbers only; a
   quantity without a meaning at a time (the enthalpy of a stream without flow) is its stored number." It stays Proposed.
   E-3's correction is a small change of `artifact_service.py`: a `schema:` id that is not one of the five is looked up in the
   store first. This is the one code change; with a test that a stored `schema:model_replacement:<instance>` is served and an
   unknown `schema:` id is refused as now.
4. The same words elsewhere: the guide (`docs-site/guide/runs-in-time.md`, lines about 63 and 92), docstrings in `contract.py` and
   `local.py`, `docs/interfaces-frozen.md` about 155, the title of R-1458 in `docs/decision-register.md`, and the card
   `docs/design/TX-WO17-card.md` (the three full texts there, the counts of characters, and the served list's total).
   In the card's part for the user, plain words; no em dashes; "the user", no names.
5. `docs/TX_DECISIONS.md`: a part TX-FIX-T (at most 15 lines): what changed; the debt of `get_trajectory`'s parameters is accepted by the
   review with its reason (as `get_stream_table`).

Generated files and pins only by their generators (`scripts/generator_checks.py --affected 41a76f556` names those that are out of
date). Acceptance: that check passes; ruff, format, mypy; the test files that read the descriptions, the served list, the interfaces, the
artifact service, the schemas and `tests/tx/test_tools_only.py`, run in parallel within the shared slots;
`test_t08_w2_description_reviews.py` stays red for `submit_run` and `get_trajectory` only.

Report at most 150 words: commits, character counts, pins that moved, misses as misses.
