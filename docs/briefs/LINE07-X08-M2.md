# LINE07-X08-M2: X08 manifest refresh at the final head ff2b9b3a

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`
(read it first). No push, no billed call. **Never use `git stash`.** Budget about 80k context; read by line range.
Commit named paths only, message `X08: manifest at ff2b9b3a`, trailers `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 150 to 250 words.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, head ff2b9b3a (clean). Nobody
else works in the tree. Previous manifest (template, copy its shape and keys exactly):
`evidence/X08/829d1741af12396371bf05d6f8dcb897f7b9d1c7/manifest.json` (status `tested`, 15 limitations). Keep it;
add the new one beside it.

## Facts (do not re-run the battery)

The orchestrator judged the battery at ff2b9b3a: script `~/.cache/line07/x08-wo6.sh`, log `~/.cache/line07/x08-wo6.log`:
GATE all 0 but `matrix=1`; pytest `5867 passed, 47 skipped, 1 deselected, 16 xfailed` (log line 25); slice 8/8;
x08-decanter 2/2; F0 9/9 (line 29); compiler_sha256 a9e7a8a6... (line 39, full value there); registry_sha256 26ea37e9...
Matrix 50/53 VERIFIED (pr-c1 pump, flash, decanter admitted misses). Judged since 829d1741 (all in
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_DECISIONS.md`, grep the ids): LINE07-X08-R-judged (review
`docs/reviews/X08-review.md`), LINE07-X08-WO5-judged, LINE07-X08-WO4B-judged, LINE07-X08-WO4-Q4, LINE07-X08-WO4C-judged,
LINE07-X08-WO6-judged.

## Task

1. Write `evidence/X08/ff2b9b3af9175130dfc318880f57aea42b9a6960/manifest.json` from the previous one:
   - `commit` the full sha above; `commands` cite the x08-wo6 log and its counts (above), the compiler and registry
     hashes; recompute every `artifacts` sha256 at ff2b9b3a.
   - `checks`: keep each X08.A and E-* row; where a DECISION since 829d1741 changed a row's state, update its value
     with that DECISION id. Add rows for review findings closed on the branch: F-1 (by X08-WO5 or WO4: read the
     DECISION), F-4 (X08-WO6), X08-WO4 (Codex R6 diagnostics, X08-WO4-B Part A + X08-WO4-C).
   - `limitations`: the xfail list from `grep XFAIL ~/.cache/line07/x08-wo6.log`: 16 in total (the 6 named before plus
     the 10 in `tests/f5/test_boundary_diagnostics.py`, which may share one line naming the 10 ids and their reason).
     Replace limitations[4] (X08-WO4 parked) with "X08-WO4 done: X08-WO4-B Part A, X08-WO4-C (LINE07-X08-WO4C-judged)".
     Update [5] per the review's ruling (X08-R11-Q1 closed by round 3 §3 + X08-R11b; text 7-11 to the ADR card).
     Add: finding X08-WO6-F1 (RR bound 20 + 2 Lambda holds for pi <= S only; design batch); the hash moves since
     829d1741 (compiler cfbfa5a5 -> a9e7a8a6 through the judged orders, registry -> 26ea37e9), each with the DECISION
     that registered it (grep `compiler_sha256` in the DECISIONs above); the three 0.8 defaults from LINE07-X08-R-judged.
   - `status` stays `tested`. `review`: both keys say "X08 reviewer pass at 39955c3f (docs/reviews/X08-review.md):
     ready for the merge, yes after must-fixes; must-fixes closed by X08-WO5, X08-WO4-B/C, X08-WO6 (orchestrator-judged);
     no reviewed status claimed". Never write `reviewed` as a status.
2. Append one line per new order (X08-R, X08-WO5, X08-WO4-B, X08-WO4-C, X08-WO6) to `docs/X08_DECISIONS.md` in its
   existing format.
3. Run `python -m pytest -q -p no:cacheprovider tests/test_evidence_manifests.py` and `python scripts/doc_pages.py --check`.

## Acceptance (judged on this alone)

- `tests/test_evidence_manifests.py` 0 failed; no angle-bracket value; 16 xfails accounted for in `limitations`;
  manifest pytest and F0 counts equal the log's.
- `git diff ff2b9b3a --stat` touches only `evidence/X08/ff2b9b3a.../manifest.json` and `docs/X08_DECISIONS.md`; tree clean.
- Report: new head, checks count, limitations count, anything stopped on.
