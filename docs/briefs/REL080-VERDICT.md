# REL080-VERDICT: 0.8.0, the verdicts at C (RP §4, §4.7, §9.2 step 3)

Design lane, `verdict` agent. **Do not spawn sub-agents yourself.** Rules: `docs/LINE08_RULES.md`. Work in `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rel080`,
branch `wp/REL080`; this brief and the orchestrator's log lie in the worktree `d08f7c` beside it (read-only for you). Write one document and commit it. No edit of code, tests,
tools, records, D2.4 paths or `release/acceptances.md`; no tag, release, merge or push. **Budget 200k tokens, hard stop 250k:** near it, commit what is judged, write which gates
remain, and stop. Read narrowly; never print a whole record or log.

## The question

0.8.0 is the first release of the 0.8 line (dynamics, reactors, environments on four platforms). For each of the 17 claimed gates (V11-V20, W21-W26, X31): PASS, FAIL on which
clauses, or BLOCKED on what, judged only on evidence at C or carried to C by a registered carry (RP §4.1 item 3). **Baselines: `docs/reviews/REL071-verdicts.md` (at `2944a87e0`)
and, for a line's first release, `docs/reviews/REL070-verdicts.md`.** Start from each of their rows and judge at C what changed; `release/lines/0.8.json` `changed` names what the
line file changes. Between 0.7.1 and C 387 files of `src/`, `schemas/` and `benchmarks/` differ, so carry no verdict without checking its evidence at C.

Further questions, each in its own short section:
1. **The three new items and the line acceptance.** Do the records of `L08-LINE`, `X07B-ENV` and `WHEEL-L08` establish their assertions in the line file, and is L08-1 to L08-6
   (table D-3 and D-4 of `docs/briefs/REL080-line-0.8.md`) met by what they record? Judge the evidence, not the code again. Two exits of the line are met in part (`docs/LINE08_WORKORDERS.yaml`, `exits`): does any text claim more?
2. **The third candidate.** `a354224b3` stopped at CI and `a977d5f2b` was never pushed; both faults were in the setup of one test, `tests/test_rel_wheel_l08.py` (`docs/REL080_DECISIONS.md` REL080-C2, REL080-C3). C keeps K3 and J. Is that sound
   against RP §5.1, §7.1, §7.3 and §12; do the two changes weaken what the test shows; does any record at C depend on a stopped cut?
3. **V17 on `v17-c3`, RP §4.4 as amended by A-15 and A-18.** Conditions (i) to (iv), each met or not. Condition (iv): this document must **record the run at C** of the seven "unsupported" answers of T10 (`t10.json`, step 8 supplement in the RC
   record; driver `~/.cache/line07/rel080-rc2/bin/t10.py`). Say for each of the seven whether the evidence shows the capability absent. Does the row `V17 carry` say what A-15 and A-18 ask?
4. **K3's recorded miss.** `tests/test_t07_conformance.py::test_the_budget_of_the_scenario_runs` took 200.2 s against 120 s at K3; cause unknown. At C it passed by name on the four legs of the push run and in the full suite; no record holds its wall time. Does any claimed gate or requirement
   need more than that?
5. **What users read.** README status, CHANGELOG 0.8.0, the envelope and limits (L12 above all) against the records: nothing claimed that they do not show. The notes are not written yet; list what they must say, with the registered phrases (RP and line file) and `docs/briefs/REL080-line-0.8.md` section 6.
Findings as F-n with "needs a new C" yes or no.

**V14 (b), measured numbers side by side:** recount from the raw PTC-R1 records of dispatch 53012389189 (`artifacts/rc/step17/PTC-R1/`); 0.7.1: class counts 182/149/109/1, PTC `MID` from 149 of 441 starts on ci-x86-64 and ci-aarch64. Same counts, same set of starts?

## Facts

- **C = `98d31112676514219dce7cabbb192b019e14a1b2`**, K3 = `614eecf6fb3da96cb621540f7c6e3b764af61797`, J = `f09ced914c11f995ac44e52634a6bc2205a12a36`. Host SMM-TR09 (`ref-x86-64`).
- Records under `evidence/REL080/<C>/rc/` (179 cited, `rc/records.json`), uncommitted artifacts in `artifacts/rc/` beside it, RC record `docs/REL080-rc-record.md`, tree record `release/rc-trees/<C>.json`, lapse report `evidence/REL080/<C>/acceptance-lapses.txt`.
- CI at C, attempt 1, `success` on every job: push run 53012390204, dispatch 53012389189.
- **Checked by the orchestrator:** the sha256 of all 179 cited records against the job's own tree; every record of checks `pass`; steps 11 to 16 25 of 25; surface 38 of 38 with 33 links; 21 of 21 items; no D2.4 path after C. Full suite at C 29642 passed, 123 skipped, 0 failed.
- **Reported by the engineer, a claim to check where a verdict rests on it** (`docs/REL080_DECISIONS.md` "REL080-RC"): the comparison with 0.7.1 by check id and the causes of the differences. It could not attribute the changed test counts file by file. `E01-G6-nlp`'s log makes no comparison of recorded nlp fixtures; step 14 makes it, class `recorded class`.
- Non-zero by design: `step14-nlp-collect-all` (2; 15 errors, all "No module named 'mpmath'"), `step16-dryrun` (1; `iapws95-v1`, W27-R63).
- **Acceptances at HEAD (commit 520883021):** `V17 carry`, `M02 N1`, `M03 N1` and the licences are written on the cards `ofs-08-rel080-v17-carry` A and `ofs-08-rel080-standing` A, both VERIFIED again; fingerprints stand. The answers are dated 2026-12-30, one day before the lapse report, so the gate refuses their
  date (RP §8.4), as at 0.7.0 (REL070-verdicts F-1). **Known and settled:** the user confirms the four answers on the card that asks `V14 (b)`, after your `Judged` date. Say what each gate waits on; do not treat it as a new finding.
- If V14 (b) fails, list it as failing; the user is asked after your `Judged` date.
- No release manifest exists yet (§9.2 step 4 comes after you).

## Deliverable

`docs/reviews/REL080-verdicts.md` in the form of REL071-verdicts: header naming C once (`**Release candidate:**` with the full id), one `**Judged:** <UTC date>`, `**By:**` the `verdict` agent; one row per claimed gate in `claimed` order; check it with the engine's reader
(`v0_2_gate.verdict_document(text, gate_set, rc)`, as `tests/test_rel070_ledger.py` uses it; `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src:scripts`, threads at 1). Then the evidence per gate (short where nothing moved: say what you compared), the step-1 skip audit,
the sections above, "What this does not establish". At most 300 lines. No em dashes in new prose, except where the engine's grammar needs one in a table cell.
A statement about a source must be what that source says, not an abstract or a summary of it. "Not found" is not "absent": say what you searched. Say how many statements of the RC record you checked, of about how many, and which you could not decide.
Commit only that file: `REL080: verdicts at C = 98d311126 (RP §4, §9.2 step 3)`, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No push.

**Stops (report, do not choose):** a record contradicts its summary line; a criterion needs evidence that nothing at C holds; a registered reading (§4.3, §4.4) would have to be departed from; the third candidate unsound in a way that changes C. Never read or touch `~/.config/procsim/`.
**Report (25 lines):** verdict and failing clauses; the answers to 1 to 5; V14 (b)'s numbers; findings with "needs a new C"; statements checked; the commit.
