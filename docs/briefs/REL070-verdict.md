# REL070-verdict: 0.7.0, the verdicts at C2 (RP §4, §4.7, §9.2 step 3)

Design lane, `verdict` agent. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Write one document and commit it; no code, test, tool, record or D2.4 edit (`src/ schemas/ benchmarks/
requirements*.lock pyproject.toml MANIFEST.in README.md LICENSE NOTICE`), and no edit of `release/acceptances.md`. No
tag, release, merge or push. Budget about 150k context: if you near it, commit what is judged, write which gates
remain, and stop. Read narrowly (`grep -n`, `sed -n`); never print a whole record or log.

## The question

0.7.0 is the first release of the 0.7 line. For each of the 17 gates the line claims, in `claimed` order (V11-V20,
W21-W26, X31): PASS, FAIL on which clauses, or BLOCKED on what, judged only on evidence at C2 or carried to C2 by a
registered carry (RP §4.1 item 3). **0.6.0's verdict document `docs/reviews/REL060-verdicts.md` (judged 2026-11-29 at
`139a20e7`) is your baseline**: claim set, clause grammar and criteria lists are 0.6's; `release/lines/0.7.json`
`changed` names what is not (`gates` for `V17.documents` alone, `rc_items`, `changelog_what_it_is_not`, eight
`gate_set` fields). Start from each of its rows and judge at C2 what changed. Carry no verdict without checking its
evidence at C2.

Four further questions, each answered in its own short section:

1. **The seven new RC items** (WHEEL-V2-TURBINE, WHEEL-V2-DECANTER, WHEEL-X17, L07-TURBINE, L07-LINE, L07-EQUIV,
   VS1-AUDIT): does each record at C2 establish its line-file assertion, and is the 0.7 line acceptance (L07-1 to
   L07-7, table D-5 of `docs/briefs/REL070-line-0.7.md`) met by what they record? The machinery had one `reviewer`
   pass (`docs/reviews/REL070-prep-review.md`); judge the evidence, not the code again.
2. **The second candidate.** The first C (`ce884f41`) stopped at step 1: two tests pinned digests that contain the
   package version. C2 keeps K3 and J and adds tests only (R-1135). Is that sound against RP §5.1, §7.1, §7.3 and §12,
   and does any record or step at C2 depend on the first cut?
3. **V17 on `v17-c3`.** RP §4.4 as amended by A-15 (R-1134): conditions (i) G17 MET in its verdict document, (ii) step
   8 passes at C2 with `LINKS` unchanged, (iii) every judged run recorded D_13. Is each met, and does the `V17 carry`
   row at C2 say what A-15 asks (every link's register entry, the campaign, the links no agent has seen)?
4. **What 0.7.0 changes for users.** Do the README's Status claims and the CHANGELOG match what the line claims and
   what the records show, with nothing claimed that 0.7.0 does not ship? Then check the draft notes
   `docs/briefs/REL070-notes-draft.md` against note section 5 (`docs/briefs/REL070-line-0.7.md`) and the 29 phrases.
   Did K3 act on 0.6.0's F-5, F-6 and F-7? List findings as F-n with "needs a new C" yes/no (a README edit does).

**Also state, as measured numbers side by side, whether V14 (b)'s numbers at C2 are identical to 0.6.0's**: PTC ended
`MID` from 149 of 441 starts on ci-x86-64 and on ci-aarch64 at `139a20e7`. Recount from the raw PTC-R1 records of
dispatch 51469244729 (`step17/PTC-R1/`), do not quote a summary; say whether the set of starts is the same, or that
you could not compare it. The pre-signed release card permits the orchestrator to re-accept the row only if they are
identical, so this statement decides an action.

## Facts

- Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6run`, branch `wp/REL070`. Logs:
  `docs/REL070_DECISIONS.md` (release log; every number), `docs/LINE07_DECISIONS.md` (orchestrator; `grep REL070-`).
- **C2 = `60a3cd7a2c38dda6e1eac4b5b536e5802bdf6b3d`**, **K3 = `0aa42e0229e06759ad13f6439724f7432b43ccdf`**, **J =
  `b5a778006de99ef00f1497a143574b3a4ef2355a`**. Host SMM-TR09 (`ref-x86-64`). Evidence package REL070: records under
  `evidence/REL070/<C2>/rc/` (148 cited, 6 gzipped; index `rc/records.json`), uncommitted artifacts under
  `artifacts/rc/` beside it, RC record `docs/REL070-rc-record.md` (78 rows), tree record `release/rc-trees/<C2>.json`.
- CI at C2, both `success` at attempt 1: push run 51469245905, dispatch 51469244729. Nothing was re-run.
- Reported by the engineer, compared with 0.6.0's C' by check id and result: every step equal, except step 8, 26/26
  against 18/18 (8 new links; `LINKS` 21; G16-b 55 of 55), and step 10 audits 100 certificates against 77 (0
  violations). 18 of 18 items `pass`. The orchestrator checked only the lapse report, the D2.4 path difference
  after C2 (none), and the items' `pass`. Treat the rest as a claim to check where a verdict rests on it.
- Two commands exit non-zero by design, as in 0.6.0: `step14-nlp-collect-all` (2), `step16-dryrun` (1).
- **Acceptances at HEAD:** `V17 carry` was replaced today (commit 9e95085ff) on Decision Desk card
  `ofs-line07-rel070-v17-carry`, choice A, VERIFIED, signed 2026-12-23T17:18:46Z; fingerprint `680bf0a9…3f26`; the
  card waives RP §8.5's dating for this row at 0.7.0 only and accepts A-15. The lapse report re-run at HEAD: only
  `V14 (b)` lapsed (205 `src/` paths). The committed report `acceptance-lapses.txt` predates the row and shows both.
- `V14 (b)`: Judge V14 on the evidence; if (b) fails, list it as failing. Its re-acceptance comes after you, under card
  `ofs-line07-rel070-presign` A (VERIFIED), whose conditions include "the release verdict is met with no failure
  beyond standing rows", "the lapse report shows only predicted lapses" and "no RP §12 stop".
- The line's exits are not all met, by design and with signed cards: E-F5-2 (75 of 82), E-F5-3 and -5 partly. The notes
  must say so (note section 5).
- No release manifest exists yet (§9.2 step 4 comes after you).

## Authority (sections only)

RP `docs/derivations/release-procedure.md` §4 (§4.1-§4.7), §5.1, §6.11, §7.1, §7.3, §8.3, §12, §3.4, §17 (amendments,
A-15 included); the clause criteria §4.2 names; `docs/reviews/V17C3-G17-verdict.md`;
`docs/derivations/L07-SPEC1-rulings.md` for the line items. Form: `docs/reviews/REL060-verdicts.md`.

## Deliverable

`docs/reviews/REL070-verdicts.md` (= `gate_set.verdict_document`), in REL060-verdicts' form: header naming C2 once
(`**Release candidate:** \`60a3cd7a…\`` with the full id), one `**Judged:** <UTC date>` line, `**By:**` the `verdict`
agent; one row per claimed gate in `claimed` order; every clause parses under the line's grammar (check with the
engine's reader, `v0_2_gate.verdict_document(text, gate_set, rc)` as `tests/test_rel060_ledger.py` or
`tests/test_rel050_ledger.py` uses it, with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:scripts` in the worktree). Then per gate the evidence, the step-1 skip audit, "What this does not
establish", the sections above, and the answers any row waits on. No em dashes in new prose, except where the
engine's grammar needs one in a table cell.

Commit only that file, message `REL070: verdicts at C2 = 60a3cd7a2 (RP §4, §9.2 step 3)`, trailers
`Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Do not push.

## Stops (report rather than choose)

A record contradicts its RC-record summary line; a criterion needs evidence no record at C2 holds and no registered
carry brings; a pre-registered reading (§4.3, §4.4) would need to be departed from; the second candidate unsound in a
way that changes a step-18 input.

Never read or touch `~/.config/procsim/`.

## Report (at most 25 lines)

Verdict and failing clauses per gate (one line for all PASS gates); the item and line-acceptance judgment; the
second-candidate judgment; V17's three conditions; V14 (b)'s numbers against 0.6.0's; findings F-n with "needs a new C"
yes/no; anything that changes a step-18 input; how many statements of the RC record you checked against the records
themselves; the commit sha.
