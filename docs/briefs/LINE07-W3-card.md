# Work order W3-CARD: collect the W3 acceptance card's texts (Sonnet, docs only)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Report 200
words at most. Docs only; no code, no test runs.

## Task

Write `docs/derivations/W3-card-batch.md` on **main** (`/home/eajfpeters/Code/OpenFlowsheet`) collecting, verbatim,
every text the user is asked to accept before wp/W3 merges, so one Decision Desk card can name it. Read the sources in
the w3 worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3` (read-only; another engineer is committing
there, do not touch it). Primary source: `docs/derivations/W3-round1-rulings.md` there (sections by `grep -n '^## \|^### '`;
§13 at 388, §14 575, §15 812, §16 980, §17 1205, §18 1453, §19 1621, §20 1807, §21 1980, §22 2217). Also
`docs/derivations/W3-U2-card-text.md` and `W3-S1-card-text.md` there (earlier collections; reuse, check against the
rulings), ADR 0064 Amendment 6 and ADR 0065 Amendments 8 and 9 in `docs/adr/`, the K03 spec's §5.3 (e)
(grep `5.3 (e)` under `docs/`), `docs/decision-register.md` rows R-1122, R-1123.

Items (one numbered section each; for each: id, the source `file:line`, the text to accept verbatim, the default, and
the action text of the default and of the one alternative, as `accept: ...` / `alternative: ...`):

1. §13.1, §14.3, §16.4 (the ADR 0081 sentence), §17.5, §19.5, §20.6, §21.6 texts (§21.6: the ADR 0062 D2 sentence and
   the errata to ADR 0060 D4, Am. 9 row 5, Am. 8 / X10G §6).
2. The open questions with their recorded defaults: Q-R5-1, Q-R5-2, Q-F1-1..3, Q-S1-1, Q-S1-5, Q-S2-1..3, Q-S3-1..3
   (grep each id; quote the question and the default).
3. The R5 erratum line (§18).
4. ADR 0064 Amendment 6 (Proposed; action text in W3-U2-card-text.md).
5. K03 §5.3 (e) and register row R-1123 (§22.3), restated with the S4-a′ restriction; R-1122.
6. Q-S2-2's fact (β₁₂ is a bubble edge; no dew edge with C_active > 1 in the case; pinned by W3-RV2's S1 test).
7. The separator's dormant ĥ_I vs W4-F3's +0.0 (grep `W4-F3` in `docs/W3_DECISIONS.md` there).
8. Code health: wp/W3 +103.9 over main (1830.30 -> 1934.20), `v2_compiled_run.py` +4.0 in W3-WO7, `phase/contract.py`
   +28.5 (W3 review 2 S2); paydown by CH07.
9. **New:** erratum to ADR 0065 Am. 9-5 (`docs/adr/0065-F6-unit-model-framework.md` 887-889): "A miss grades the run
   UNVERIFIED" becomes "A miss grades the run FAILED (`bounds_and_domain`, as the turbine's rows)". Default (a) this
   erratum; alternative (b) change the code to grade UNVERIFIED. Source: main `docs/LINE07_DECISIONS.md`
   `LINE07-W3-RV2-M1`, `docs/reviews/W3-review-2.md` M1.
10. X11-FD1 (pending; grep it in main `docs/LINE07_DECISIONS.md` and `docs/`), state only whether it belongs on this card.

End with a summary table (item, default, one-line consequence) and the two card-level options:
A) accept every item at its default and merge wp/W3 into main after CI is green on all four legs;
B) hold the W3 merge and send items back to the design lane. Mark anything you could not find as `NOT FOUND`
rather than guessing.

Commit on main: the one named path, message `LINE07: W3 card batch text`, trailers
`Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report the commit and any NOT FOUND.
