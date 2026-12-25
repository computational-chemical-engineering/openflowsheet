# LINE08-REL071-VERDICT: 0.7.1, the verdicts at C (RP §4, §4.7, §9.2 step 3)

Design lane, `verdict` agent. **Do not spawn sub-agents yourself.** Rules: `docs/LINE08_RULES.md`. Worktree `.claude/worktrees/rel071`, branch `wp/REL071`.
Write one document and commit it. No edit of code, tests, tools, records, D2.4 paths or `release/acceptances.md`; no tag, release, merge or push. **Budget 150k tokens, hard stop 250k:** near it, commit what is judged, write which gates remain, and stop. Read narrowly; never print a whole record or log.

## The question

0.7.1 is a patch of 0.7.0: two commits that refuse a parameter value of the wrong kind or dimension (`docs/REL071_DECISIONS.md`, `docs/briefs/LINE08-071-CARD.md`), the version, and re-taken records. For each of the 17 claimed gates (V11-V20, W21-W26, X31): PASS, FAIL on which clauses, or BLOCKED on what, judged only on evidence at C or carried to C by a registered carry (RP §4.1 item 3).
**`docs/reviews/REL070-verdicts.md` (at `60a3cd7a`) is your baseline.** Start from each of its rows; judge at C what the difference `git diff 60a3cd7a 2944a87e0 -- src schemas benchmarks` can touch, and check that the evidence of the other rows exists at C and says the same. Carry no verdict without that check.

Further questions, each in its own short section:
1. **The patch.** Does the evidence at C show that the wrong result is gone (0.7.0: `p_spec` 2634450 K on `std.heater` ran to VERIFIED; here refused `parameter_quantity_invalid`) and that no valid document is refused or changed by it? Say what covers this (step 1 nodes, `tests/f6/test_line08_kind.py`, F0, step 10) and what does not.
2. **RP amendment A-16** (§17.9; R-1200): a patch release cut from its own branch after `main` moved on. Is it sound against §5.1, §7.4, §9.2; were its conditions (a) and (b) kept so far; is a control missing? It has had no other review.
3. **`V17 carry`.** The lapse report says it stands (row of 2026-12-24, card `ofs-line07-rel070-dates`). Is that right for 0.7.1: the served surface at C equal to 0.7.0's (26 of 26, 21 links, digest `01991c15…`), and does the row's wording ("to 0.7.0") cover 0.7.1, or must the user answer again? This decides what the release card asks: give a plain yes or no.
4. **What users read.** README status, CHANGELOG 0.7.1 and the line file: nothing claimed that the records do not show. The notes are not written yet; list what they must say, with the registered phrases (RP and line file; "no W27 claim in 0.7.0" word for word, DECISION K3-2), the release that has the error (0.7.0 only) and what a user should do.
Findings as F-n with "needs a new C" yes or no.

**V14 (b), measured numbers side by side:** recount from the raw PTC-R1 records of dispatch 51787649989 (`step17/PTC-R1/`); 0.7.0: class counts 182/149/109/1, PTC `MID` from 149 of 441 starts on ci-x86-64 and ci-aarch64. Same counts, same set of starts?

## Facts

- **C = `2944a87e01bf57dda23bac44a46f7e89058be474`**, K3 = `ea2eab989b695a7b81a351503e7991c8261778cf`, J = `905fdb06db1ed7da29df373cbb9966ac3cc93579`. Host SMM-TR09 (`ref-x86-64`).
- Records under `evidence/REL071/<C>/rc/` (148 cited, `rc/records.json`), uncommitted artifacts in `artifacts/rc/` beside it, RC record `docs/REL071-rc-record.md`, tree record `release/rc-trees/<C>.json`, lapse report `evidence/REL071/<C>/acceptance-lapses.txt`: only `V14 (b)` lapsed.
- CI at C, attempt 1, `success`: push run 51787632555, dispatch 51787649989. The informational job `codehealth` of the push run is red (debt over touched files 38.00 to 41.00); it is no step and never blocks.
- Reported by the engineer: all 70 records with checks have the ids and results of 0.7.0's; 18 of 18 items pass. A claim to check where a verdict rests on it.
- **Settled by the orchestrator:** the 37 more collected tests per leg are `test_m07_journey_record.py` 17 (the new journey), `test_rel070_ledger.py` 7, `test_evidence_manifests.py` 6, `test_line08_kind.py` 6, `test_wo_ledger.py` 1; no test of 0.7.0's C is missing (collected at both commits).
- Full suite at K3, local: 1 failed (`test_wo_ledger.py`, the ledger against the merges into `main`), 26202 passed; repaired after K3 without a D2.4 path (K3-4).
- `scripts/release_gate.py --line 0.7 --rc <C>`, run read-only at 8d5f266e2: missing are the verdict document, the manifest and `V14 (b)`; nothing else. No date reason at V17.
- Two commands exit non-zero by design: `step14-nlp-collect-all` (2), `step16-dryrun` (1).
- If V14 (b) fails, list it as failing; the user is asked after your `Judged` date.

## Deliverable

`docs/reviews/REL071-verdicts.md` in the form of REL070-verdicts: header naming C once (`**Release candidate:**` with the full id), one `**Judged:** <UTC date>`, `**By:**` the `verdict` agent; one row per claimed gate in `claimed` order; check it with the engine's reader (`v0_2_gate.verdict_document(text, gate_set, rc)`, as `tests/test_rel070_ledger.py` or `tests/test_rel060_ledger.py` uses it; `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src:scripts`, threads at 1). Then the evidence per gate (short where nothing moved: say what you compared), the sections above, "What this does not establish". At most 200 lines. No em dashes in new prose, except where the engine's grammar needs one in a table cell.
A statement about a source must be what that source says, not a summary of it. "Not found" is not "absent": say what you searched. Say how many statements of the RC record you checked, of about how many.
Commit only that file: `REL071: verdicts at C = 2944a87e0 (RP §4, §9.2 step 3)`, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No push.

**Stops (report, do not choose):** a record contradicts its summary line; a criterion needs evidence that nothing at C holds; A-16 unsound in a way that changes C. Never read or touch `~/.config/procsim/`.
**Report (25 lines):** verdict and failing clauses; the answers to 1 to 4 (question 3 as yes or no); V14 (b)'s numbers; findings with "needs a new C"; the commit.
