# LINE06-verdict: 0.6.0, the verdicts at C' (RP §4, §4.7, §9.2 step 3)

Design lane, `verdict` agent. **Do not spawn sub-agents yourself.** Rules: `docs/LINE06_RULES.md` (read it first).
Write one document and commit it; no code, test, tool, record or D2.4 edit (`src/ schemas/ benchmarks/
requirements*.lock pyproject.toml MANIFEST.in README.md LICENSE NOTICE`). No tag, release, merge or push. Budget about
150k context: if you near it, commit what is judged, write which gates remain, and stop. Report at most 25 lines.

## The question

0.6.0 is the first release of the 0.6 line. For each of the 17 gates line 0.6 claims, in `claimed` order (V11-V20,
W21-W26, X31): PASS, FAIL on which clauses, or BLOCKED on what, judged only on evidence at C' or carried to C' by a
registered carry (RP §4.1 item 3). **0.5.1's verdict document `docs/reviews/REL051-verdicts.md` (judged 2026-11-23 at
C' = ee934680) is your baseline**: the claim set and clause grammar are unchanged (check `release/lines/0.6.json`
`changed` for what is not), so start from each of its rows and judge at C' what changed. Carry no verdict without
checking its evidence at C'.

Three further questions, each answered in its own short section:
1. **The new RC items** WHEEL-F2 (`scripts/wheel_data_check.py --f2`, D-5 WV-1 to WV-6) and F2-THREE-OS
   (`scripts/release_rc.py junit-cases`, pins 56 and 1): does each record at C' establish its line-file assertion,
   and is the line clause (a v2 revision with store-pinned records solves on the legacy route on all three OSes,
   ADR 0062 D8, E-F2-3) met by what they record? The machinery had one `reviewer` pass
   (`docs/reviews/REL060-machinery.md`); judge the evidence, not the code again.
2. **The second cut.** The first C (c9380cac) stopped at step 14 (stale m03 inventory). The orchestrator cut K3' =
   8583730c: a full re-take of the m03 and trsp inventories on the RC host, and `tests/test_m03_inventory_host_state.py`
   `test_hm22` changed to set both sides of the host-state member (commit message of 8583730c;
   `docs/LINE06_DECISIONS.md` and `docs/REL060_DECISIONS.md`, entries of 2026-11-28/29). Is that sound against RP §5.1,
   §7.1, §12, the HOSTMOVE ruling (`docs/reviews/HOSTMOVE-ruling.md` §6, R-1020) and the test's purpose? Does any
   record or step at C' still depend on the first cut?
3. **What 0.6.0 changes for users**: F2 (ADR 0062), F8 WO1-WO3 and WO5 (ADR 0067), X06 (ADR 0078, ADR 0019 Amendment 18).
   Do the README's Status claims ("New in 0.6.0", K3 DECISION K3-README in `docs/REL060_DECISIONS.md`) match the
   CHANGELOG `## Unreleased` section and the claimed gates, with nothing claimed that 0.6.0 does not ship? Did K3's
   README pass act on 0.5.1's F-10 (`docs/reviews/REL051-verdicts.md` F-10)? List findings as F-n with "needs a new C'"
   yes/no (anything in `README.md` is a D2.4 path).

## Facts

- Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rel060`, branch `wp/REL060`. Logs:
  `docs/REL060_DECISIONS.md` (build lane; every number), `docs/LINE06_DECISIONS.md` (orchestrator).
- **C' = `139a20e774ee45c506a7577414f01231e12b5b42`** (journey record), **K3' = `8583730c`** (K3 92e1b20b: version 0.6.0,
  envelope `v0.6-envelope-1`, plus the inventories), **J' = `412dd30b41bcacb1b90b7fa7294b32cff0347d2f`**. Host SMM-TR09
  (`ref-x86-64`). Evidence package REL060: records under `evidence/REL060/<C'>/`, RC record `docs/REL060-rc-record.md`.
- Before K3: F2 (f1fdda2b), X06 (9532829b), F8 (2aa6fcc6) merged into main; REL060's machinery and the F8 import-cycle
  fix merged as 46da5cac. REL051's manifest harvested (edbfde65).
- Full local gate at C': `GATE PASS 139a20e7: 22116 passed, 107 skipped, 226 deselected, 3 xfailed`.
- Re-takes at K3' and the journey at J': see the J2 entry of `docs/REL060_DECISIONS.md` (all proofs PASS; journey
  T* 653.1500351610193, every number bitwise equal to 0.5.1's; check ACCEPT; replay bitwise; carried).
- RC job at C' (`docs/REL060_DECISIONS.md` entry `## 2026-11-29: the RC job at C'`; RC record `docs/REL060-rc-record.md`, 71 rows;
  131 records, 6 gzipped, commit 7ac3de31; tree record 9a01c49e): every step passes: 1 4/4; 2 3/3; 6 7/7; 7 12/12; 8 18/18
  (G16-b 40/40); 9 A30 PASS (381 objects, closure 150); 10 2/2 (77 certificates, 0 violations); 11 3/3; 12 6/6 plus r375
  1/1; 13 3/3 (11943 claims); 14 5/5 (215 passed, both inventory checks); 15 3/3 (journey at J', ACCEPT, bitwise); 16 4/4;
  host platform = record platform at 14 and 15. Items all PASS: WHEEL-F2 6/6, F2-THREE-OS (56 and 1 cases on all four
  legs, same set), E01-A48, S07-F8, MR12-coolprop, MR12-lca, E01-G5-lca, E01-G6-nlp (27 passed), WHEEL-DATA, WHEEL-F1-F3,
  PTC-R1. CI: push run 46203913060 `success`, dispatch 46203912943 `success`, both attempt 1. Against the first attempt
  at C: step 14 4/5 -> 5/5 and E01-G6-nlp fail -> pass; all else equal.
- Acceptances: lapse report `evidence/REL060/<C'>/acceptance-lapses.txt` (c9e35754): 4 stand, 3 lapsed (`V14 (b)`, `V17
  carry`, `M03 N1`). M03 N1 (not predicted: K3' re-took the m03 inventory) re-accepted on Decision Desk card
  `ofs-rel060-m03n1` (choice A, VERIFIED, signed 2026-11-29T09:00:19Z); V17 carry accepted by the user's chat answer below;
  both rows renewed at C' in `release/acceptances.md` (wp/REL060 commit 921e8126, the worktree HEAD); re-run lapse report: only V14 (b)
  lapsed (a failure clause, message 2 after `Judged`, as at 0.5.1). The user's answer for 0.6.0 (chat, 2026-11-29 01:40, `docs/LINE06_DECISIONS.md`): "if all
  CI is green, you can proceed with the 0.6 release"; the orchestrator reads it as accepting the predicted lapses
  V14 (b) and V17 carry. Judge V14 on the evidence; if (b) fails, list it as failing.
- No release manifest exists yet (§9.2 step 4 comes after you).

## Authority (sections only)

RP `docs/derivations/release-procedure.md` §4 (§4.1-§4.7), §5.1, §7.1, §8.3, §12, §3.4, §17 (amendments); the clause
criteria §4.2 names. `docs/reviews/REL051-verdicts.md` is the baseline; `docs/reviews/REL050-verdicts.md` for form.

## Deliverable

`docs/reviews/REL060-verdicts.md` (= `gate_set.verdict_document`), in REL051-verdicts' form: header naming C' once
(`**Release candidate:** \`139a20e7…\``), one `**Judged:** <UTC date>` line, `**By:**` the `verdict` agent; one row
per claimed gate in `claimed` order; every clause parses under the line's grammar (check with the engine's reader,
`v0_2_gate.verdict_document(text, gate_set, rc)` as `tests/test_rel050_ledger.py` uses it, with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:scripts` in the worktree). Then per gate the
evidence, the step-1 skip audit, "What this does not establish", the three sections above, and the answers any row
waits on.

Commit only that file, message `REL060: verdicts at C' = 139a20e7 (RP §4, §9.2 step 3)`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Do not push.

## Stops (report rather than choose)

A record contradicts its RC-record summary line; a criterion needs evidence no record at C' holds and no registered
carry brings; a pre-registered reading (§4.3, §4.4) would need to be departed from; the second cut unsound in a way
that changes a step-18 input.

Never read or touch `~/.config/procsim/`.

## Report (at most 25 lines)

Verdict and failing clauses per gate (one line for all PASS gates); the RC-item and line-clause judgment; the
second-cut judgment; README findings F-n with "needs a new C'" yes/no; anything that changes a step-18 input; the
commit sha.
