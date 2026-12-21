# Card ofs-line07-rel070-presign (DECISION-REQUEST to hub 2026-12-21; acting session OpenFlowsheet-TR09)

Verify with `python3 ~/.claude/tools/decision_desk_verify.py D ofs-line07-rel070-presign --action "<text>"`, text
exactly as below (without the "A (recommended): " marker).

Context: the user asked (chat 2026-12-21 ~20:40Z) whether release cards can be pre-signed so the 0.7.0 release runs
without waiting. The release order needs about five sequential four-leg CI runs (2.5 to 3 h each), so the earliest
unattended finish is about 12-22 afternoon or evening. 0.6.0 used a chat-only authorization (2026-11-29 01:40, logged in
LINE06_DECISIONS:553). Two things stay outside any card: the PyPI publish waits for the user's approval in the GitHub
`pypi` environment; and RP §8.5 requires a re-acceptance of a lapsed standing row (expected: V14 (b), PTC MID 149/441
both legs at 0.6.0) to be dated on or after the verdict, so option A waives that timing for 0.7.0 only, for rows whose
numbers are unchanged.

A (recommended): For 0.7.0 only, carry the release through unattended on these conditions: every CI run green on all four legs (release branch, RC push run and release_rc dispatch, the release merge commit, main's push run), step 18 prints `v0.7.0 tag may be proposed: YES`, the release verdict is met with no failure beyond standing rows, the lapse report shows only predicted lapses, no RP §12 stop, and the dry run at main's head succeeds. Under them the orchestrator may: re-accept each lapsed standing row whose numbers are identical to 0.6.0's (this waives RP §8.5's "dated on or after Judged" for those rows at 0.7.0 only); publish the release notes as the line file and the verdict fix them; push the release merge commit to main; dispatch release.yml with dry_run=false for 0.7.0 (which creates tag v0.7.0). Any miss: stop and file a card. PyPI stays the user's approval in the GitHub pypi environment.

B: As A, but stop before the release dispatch: the dispatch and tag v0.7.0 go on a separate card after the user has read the release verdict; standing-row re-acceptances stay the user's answer after the verdict, as RP §8.5 says.

C: No pre-signing: every 0.7.0 release step that waits for the user gets its own card, as the line07 skill lists.
