# LINE07-X08-close: X08 close-out (manifest `tested`, decisions index, catalogue check)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`
(read it first; it binds you). No push, no LLM session or billed call. **Never use `git stash`.** Budget about 100k
context. Commit named paths only, trailers `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n`.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, head **829d1741** (clean).
Registration: `docs/derivations/X08-decanter-registration.md` (assertions X08.A1 to X08.A26; §12 is the WO table, row
10 is this order: "manifest, decisions file, catalogue | all X08.A"). The judged history of every X08 work order is in
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_DECISIONS.md` on main (2026-12-04 to 2026-12-10 entries; `grep -n
'X08\|F5-W\|F6-W\|F4-WO5\|F5-WO2'`, never read it whole). Build DECISIONs live in `docs/F4_DECISIONS.md`,
`docs/F5_DECISIONS.md`, `docs/F6_DECISIONS.md` on wp/X08. Manifest precedent (keys and shape):
`evidence/F6/ab11af662b1da4a821b2edb804070a8f2fa23bcd/manifest.json`; schema test `tests/test_evidence_manifests.py`.

## Facts already established (do not re-run)

The orchestrator ran the full battery at 829d1741: script `~/.cache/line07/x08-close.sh`, log
`~/.cache/line07/x08-close.log` (one `GATE x08-close ...` line at the end; the pytest counts, slice SUMMARY, F0 line,
compiler_sha256, registry_sha256 and msg_catalogue line are in it). Use those counts in the manifest's `commands`,
citing that log. `matrix=1` is expected while admitted misses exist (pr-c1 pump, flash, decanter; LINE07-F5-WO2b5-judged).
If the log shows any other non-zero GATE field, stop and report; do not fix.

## Task

1. **Manifest.** Write `evidence/X08/FULLSHA/manifest.json`, FULLSHA = `git rev-parse HEAD` at 829d1741,
   keys exactly as the precedent: `work_package: "X08"`, `commit`, `requirements`, `status: "tested"` (never
   `reviewed`), `inputs`, `commands`, `checks`, `artifacts`, `limitations`, `review`.
   - `checks`: one entry per assertion X08.A1 to X08.A26, each `met`, `not met` or `moved` with the judging DECISION id
     from LINE07_DECISIONS and the test file(s) that carry it; then the ADR exits closed on wp/X08 (E-F4-*, E-F5-*,
     E-F6-* named in those DECISIONs, for example E-F6-7, E-F6-9, E-F6-13, E-F5-7, E-F6-4 mutation half), same form.
     Where the history is ambiguous, write what the DECISION says verbatim in short and mark it `see limitations`.
   - `limitations`, one line each, at least: the coverage matrix 50/53 VERIFIED with pr-c1 pump, flash, decanter as
     admitted misses pending card `ofs-line07-prc1-liquid-2`; X08-WO4 (Codex R6 diagnostics) parked after step 0
     (LINE07-X08-WO4-park, Q0-Q3 to the reviewer's ruling round; X08-WO4-B runs after); ESCALATION X08-R11-Q1 and
     finding LINE07-F5-WO2b3b-F1 open for the design batch; E-F6-4 case half (state the count the latest DECISION gives);
     every strict xfail in the battery log (`grep XFAIL ~/.cache/line07/x08-close.log`) with its finding id from the
     test's `reason=`.
   - `review`: `"not yet reviewed; X08 reviewer pass follows this close-out"`.
   - `inputs.case_id`: the registration path and the §12 WO list. Hashes: compute `case_hash` as the sha256 of
     `docs/derivations/X08-decanter-registration.md` and `environment_lock_hash` as in the precedent (find how the
     precedent's was computed with `grep -rn environment_lock_hash scripts/ tests/test_evidence_manifests.py`; if
     unclear, reuse the precedent's method and say so in the report).
2. **Decisions index.** Create `docs/X08_DECISIONS.md`: a short header (purpose: index; append-only from now on) and
   one line per X08 work order in §12 plus every split/ruling order on wp/X08 (X08-R1..R13, X08-WO2b..d, X08-WO3a..a3,
   F5-WO2a/b-1..5, and so on): order id, judged DECISION id in LINE07_DECISIONS, wp/X08 commit, where its build
   DECISIONs live (file and section heading). Data only, no new rulings.
3. **Catalogue.** List every refusal or message code that wp/X08 adds against main (`git diff main...HEAD --
   src/openflowsheet/**/refusals.yaml` and the message catalogue sources that `scripts/msg_catalogue.py` reads). For
   each, confirm a catalogue entry exists; list entries with `complete: false` (for example `not_v2_compiled`) under
   the manifest's `limitations`. Do not write catalogue prose.
4. Run `python -m pytest -q -p no:cacheprovider tests/test_evidence_manifests.py` and `python scripts/doc_pages.py
   --check`; commit the three files (manifest, `docs/X08_DECISIONS.md`, any catalogue-limitation edits: none expected
   outside the manifest) in one or two commits naming X08.

## Acceptance (judged on this alone)

- `tests/test_evidence_manifests.py` 0 failed at the new head; no angle-bracket value in the manifest; every
  X08.A1-A26 present in `checks`; every strict xfail in the battery log present in `limitations`.
- The manifest's counts equal the battery log's (the orchestrator compares the pytest line and F0 line).
- `git diff 829d1741 --stat` touches only `evidence/X08/`, `docs/X08_DECISIONS.md`; tree clean.
- Report: new head, the X08.A tally (met / not met / moved), the limitations count, anything stopped on.
