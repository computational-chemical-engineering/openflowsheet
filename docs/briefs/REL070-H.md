# REL070-H: ledger, release notes, H1, H2 and step 18 at H2 for 0.7.0 (RP §9.2 steps 3-7)

Build lane, opus-engineer. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first; it
binds you). No tag, release, publish, push, merge or workflow dispatch. Budget about 150k context: if you near it,
commit what is complete, log where you stopped, and end. Read narrowly. Commit named paths only, messages prefixed
`REL070`, trailers on every commit:
`Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Report at most 25 lines.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6run`, branch `wp/REL070`. Line 0.7, package REL070,
**C = C2 = `60a3cd7a2c38dda6e1eac4b5b536e5802bdf6b3d`**, K3 = `0aa42e0229e06759ad13f6439724f7432b43ccdf`, J =
`b5a778006de99ef00f1497a143574b3a4ef2355a`. CI at C2: push run 51469245905, dispatch 51469244729, both `success`.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src` (add `:scripts` where a test needs
it) and `OPENBLAS_NUM_THREADS=OMP_NUM_THREADS=MKL_NUM_THREADS=1` for tests; no `-n`; long or wide runs through
`~/.cache/line07/light.sh` or `wide.sh <tag> <paths>`. No D2.4 path may change after C2 (`src/ schemas/ benchmarks/
requirements*.lock pyproject.toml MANIFEST.in README.md LICENSE NOTICE`): check `git diff --name-only <C2> HEAD`
before every commit.

## Facts established

- Verdicts: `docs/reviews/REL070-verdicts.md`; read its table, its findings list and its answer on the notes. Its findings on the notes
  bind you; README findings are deferred (do not touch README.md).
- Standing acceptances at HEAD (`release/acceptances.md`): the orchestrator wrote the `V17 carry` row (9e95085ff, card
  `ofs-line07-rel070-v17-carry` A) and, after the verdicts, the `V14 (b)` row (card `ofs-line07-rel070-presign` A).
  `scripts/release_gate.py --line 0.7 --rc <C2> --lapses` must show all seven `stands`; if not, stop.
- RC record `docs/REL070-rc-record.md` (78 rows); records under `evidence/REL070/<C2>/rc/`, generator
  `evidence/REL070/<C2>/tools/make_record.py.txt`, tree record `release/rc-trees/<C2>.json`.
- Precedent, step by step: `docs/REL060_DECISIONS.md` entry `## 2026-11-29: ledger, notes, H1, H2, step 18 at H2`, commits
  9735c5fa (ledger), a29df9a1 (notes), 775bca32 (H1).
- Notes text: `docs/briefs/REL070-notes-draft.md` ("The entry"); what must stand in it: `docs/briefs/REL070-line-0.7.md`
  section 5 and phrases D-7; the state file's "Owed at REL070" paragraph (`docs/LINE07_STATE.md`).

## Two parts (2026-12-24)

The verdict's F-1: the `V17 carry` and `V14 (b)` answers must be dated on or after 2026-12-24; card `ofs-line07-rel070-dates` asks
the user. **Part A, now:** items 1 and 2, with `PENDING(F1)` in the notes only where the text quotes the date or the row of `V14 (b)` or
`V17 carry`; tests that need those rows may fail, name them; then stop and report. Do not edit `release/acceptances.md`.
**Part B, after the rows are in:** a separate engineer fills `PENDING(F1)` and does items 3 to 6.
Findings F-2, F-3 and F-4 of the verdict document bind the notes, with F-2's replacement sentence. F-7: both REAL attempts
go in the release log, not in the notes. F-5 is closed by R-1136.

## Do

1. **Ledger** (RP §9.2 step 3, RP.S17): `docs/requirements.yaml` from the verdicts at C2, with
   `tests/test_rel070_ledger.py` modelled on `tests/test_rel060_ledger.py` (baseline: the v0.6.0 released ledger). Run it;
   the control (V14 to PASS) must fail. One commit.
2. **Notes** (RP §10, RP.S10): `CHANGELOG.md` `## v0.7.0` in the house heading form (0.6.0's commit), from the draft's entry and
   what `## Unreleased` holds (nothing lost, nothing twice). Fill every `PENDING` from the records at C2, not from memory:
   the served digest, the catalogue and registry digests, `compiler_sha256`, the coverage-matrix counts, the G17 text, the
   `--markdown` table, the RP.S10 lines (V14 (b), X31 (c)), the seven standing rows, travelling limitations, and each of the
   29 "what it is not" phrases exactly once. The entry must say in plain words that no agent has used the operations 0.7
   adds, that the agent results are `v17-c3`'s on 0.6.0's product, and must show each new package's manifest visibly (not in an HTML
   comment). Remove the draft's HTML evidence comments from the published entry if 0.6.0's entry has none. Claim nothing 0.7.0 does not
   ship. No em dashes in new prose, except the house heading form. Run every `tests/*.py` that names CHANGELOG. One commit.
3. **H1** (RP §11): the release manifest `evidence/REL070/<C2>/manifest.json`, generated `tested` at a clean commit G with
   `scripts/release_evidence_manifest.py --line 0.7 --commit <C2> --k3 <K3> --ci-run 51469245905 --ci-run 51469244729`
   (PYTHONPATH=src:.), every check passing; committed alone. If a check fails on a wording or record cell, fix the source cell from the committed
   generator, log a DECISION and re-run; a failure of substance is a stop.
4. **H2** (RP §6.8, §9.1, RP.S16): mark any manifest-conditioned ADR on its stated condition; if none, H2 = H1.
5. **Step 18 at H2** (clean tree): `scripts/release_gate.py --line 0.7 --rc <C2>`; the last line must be
   **`v0.7.0 tag may be proposed: YES`**. Save the log as `evidence/REL070/<C2>/artifacts/step18-H2.log` (git-ignored), record its SHA-256.
6. **H3**: one dated entry in `docs/REL070_DECISIONS.md` with commits, test counts, the manifest's summary line and SHA-256,
   and step 18's last line. Then run step 18 again at that head and say whether its last line is the same.

## Stops (RP §12; report, do not choose)

Step 18 not YES; an H1 check failing on substance; anything needing a D2.4 change, a test or tool edit beyond the new
ledger test, or a record re-take; a verdict row the ledger cannot express; a notes claim you cannot find in a record.
Never read or touch `~/.config/procsim/`; never copy the V17 login token (R-116).

## Report (at most 25 lines)

Commit shas per step; ledger test counts and control; notes test counts, phrases counted, PENDING left (0); H1 summary line and
SHA-256; H2; step 18's last line and log SHA-256; D2.4 check; any DECISION or stop.

## Part B: the state it starts from (2026-12-24)

Part A is done: ledger b5acae78c, notes 5029808ae, log d56f01d7b (read its entry in `docs/REL070_DECISIONS.md`). Start only when the
orchestrator has committed the `V14 (b)` and `V17 carry` rows of card `ofs-line07-rel070-dates`.

1. Notes: fill the five `PENDING(F1)` in `CHANGELOG.md` (`grep -n PENDING`) from `release/acceptances.md`; print the `--markdown`
   table again and replace the table by it; quote the new card's answer for `V17 carry`, not the old label. 0 `PENDING` may remain.
2. Notes, one added sentence under the message catalogue's digest row or beside it (ruling on H-A-F1, `docs/LINE07_DECISIONS.md`): the list of
   released message codes (`released-codes.txt`) was not extended at 0.7.0, so the test that no released code is ever
   removed covers the 365 codes listed since 0.4.0's line and not yet the codes new since; it is extended on `main` after the
   release. Check the version named there against `git log` of that file before you write it. One commit with item 1.
3. Items 3 to 6 above (H1 alone in its commit; H2; step 18; H3). X11's manifest already names the freeze as open: do not edit it.
Test files may run side by side in independent groups, at most 6 processes; every test of the brief still runs.
