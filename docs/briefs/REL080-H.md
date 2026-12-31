# REL080-H: ledger, release notes, manifest and step 18 for 0.8.0 (RP §9.2 steps 3 to 7)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE08_RULES.md`. Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rel080`, branch `wp/REL080` (head 19205e3a2). This brief lies in the worktree `d08f7c`, read-only for you.
No tag, release, publish, push, merge or workflow dispatch; no edit of `release/acceptances.md`, of D2.4 paths, of the verdict document or of records. Commit named paths, messages prefixed `REL080`, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. **Budget 130k tokens per part, hard stop 200k:** near it, commit what is complete, say what remains, stop.

**Procedure and precedent:** `docs/briefs/REL070-H.md` items 1 to 6 (read REL070 as REL080, the values below) and what the engineers of 0.7.0 and 0.7.1 did: `docs/REL070_DECISIONS.md`, `docs/REL071_DECISIONS.md` (grep `H1`, `notes`, `ledger`) with their commits.
C = `98d31112676514219dce7cabbb192b019e14a1b2`, K3 = `614eecf6fb3da96cb621540f7c6e3b764af61797`, J = `f09ced914c11f995ac44e52634a6bc2205a12a36`; push run 53012390204, dispatch 53012389189; verdicts `docs/reviews/REL080-verdicts.md` (19205e3a2). Log: `docs/REL080_DECISIONS.md`.

## Part A, now (items 1 and 2)

1. **Ledger:** `docs/requirements.yaml` from the verdicts, with `tests/test_rel080_ledger.py` modelled on `tests/test_rel071_ledger.py` (baseline: v0.7.1's released ledger). The control (V14 to PASS) must fail.
2. **Notes:** the `## v0.8.0` section of `CHANGELOG.md`. It exists and is long; change only what is needed:
   - every item of the list "The notes must say" (items 1 to 8, "Question 5" of the verdict document). Check each against the section, and add only what is missing. The 34 phrases stay word for word, each exactly once in the section.
   - Item 5: the later sentence "The environments (L08-6) are met" names the half that was judged at C (optimisation); the reactor half was measured at `0ae5aefe8` and `af57e4089`, not at C.
   - Item 7 (F-6): read `docs/adr/0025-cross-platform-replay-comparison.md` from line 440 to its end first. Say in one or two sentences what changed for a user who replays, and that the policy id is the same.
   - L-X13-4's case (a cooled reactor near ignition, reported with the wrong steady profile) must be said in plain words where the section describes the reactors, not only as an id.
   - `PENDING(V17)` becomes the verdict (V17 PASS, 27 of 30 on 0.6.0's product, T09 1 of 3, T10 2 of 3). The gate table and the acceptance lines as `scripts/release_gate.py --line 0.8 --rc <C> --markdown` prints them now. Where only the date of the user's answer is missing, write `PENDING(F1)` and nothing else.
   Every number from the records at C. No em dashes in new prose but in the house heading form.
3. Run every test that names CHANGELOG, README, the line file or the ledger, in parallel parts through `~/.cache/line07/light.sh`.

**Then stop and report.** Name the tests that fail only for the missing answer.

## Part B, after the orchestrator has written the row `V14 (b)` and the four dates (a fresh engineer; items 3 to 6)

Fill `PENDING(F1)`; print the gate table again; the heading gets its date. H1 with `scripts/release_evidence_manifest.py --line 0.8 --commit <C> --k3 <K3> --ci-run 53012390204 --ci-run 53012389189 --tmp <a folder outside the repository>`; H2; step 18 must end `v0.8.0 tag may be proposed: YES`; H3; step 18 again at H3.

**Stops:** as in REL070-H.md; also a claim in the notes that no record at C shows.
**Environment:** `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src:.:scripts`, OPENBLAS, OMP and MKL threads at 1.
**Report (20 lines):** commits, test counts, what is pending, which of the 8 items were missing, any claim you could not find in a record.
