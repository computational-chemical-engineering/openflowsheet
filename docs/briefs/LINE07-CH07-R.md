# Reviewer brief: CH07 (0.7 code-health paydown), G-END-R, the single review pass

Status: brief, 2026-12-20. Standing rules: `docs/LINE07_RULES.md` (read it). Branch `wp/CH07`, worktree
`.claude/worktrees/ch07`, head `12317999` (last src commit 3cf79146). Diff base for the whole package: `3ccd3874`
(merge-base with main; main was merged into wp/CH07 at baf38471, config and pin only). Design note
`docs/design/CH07-split-plan.md` (read sections 2 and 4 in full; 5 and 6 by grep). Build log `docs/CH07_DECISIONS.md`
(every `DECISION`, `RULE`, `FINDING`, `NOTE` CH07-*; the judgments by the orchestrator per WO are in it). Do not spawn
sub-agents yourself.

## The question

CH07 restructured five modules one at a time, each claimed behaviour-identical: `phase/multiphase.py` (M1, M2; with
new `phase/rachford_rice.py`, `phase/pure_saturation.py`), `verify/phase_check.py` (PC; new
`verify/phase_check_reads.py`), `verify/v2_certificate.py` (VC), `material/model.py` (MM, plus the `cubic_pr.py`
comment), `phase/contract.py` and `application/v2_compiled_run.py` (VR). Is the restructuring faithful (no
behaviour change the tests would miss) and is the result better code, not just lower scores?

## Established (orchestrator-judged, per WO; do not re-run them)

Every WO MET: F0 PASS M1-M9 at each head; PERF count pilot equal to the base counts (only the identity digests of
the hashed WOs moved, as planned); bitwise call comparisons with 0 differences (VR: 8534 calls; MM: 20,097); CH07 suite
(G3a 4628 passed, G3b 309 passed, 0 failed) at each head; full suite 25110 passed at the quiet base. Debt over the
five: VR alone 294.8 -> 69.8; see each judgment for the others. Static and full gate JSONs:
`~/.cache/line07/ch07/{M1,M1FIX,M2,PC,VC,MM,VR}-static.json`, `{PC,VC,VR}-full.json`. Timing failures in the full
suite were ruled under RULE CH07-PC-RULE-1 and CH07-VR-RULE-1 (load-sensitive wall assertions on untouched code).

## What tests cannot catch, so the review must

1. **Plan 2.5 hazards** on paths the tests do not exercise: error and refusal branches, exception messages (`!r` of
   numpy scalars), `try`/`with np.errstate` extents, order of appends, cache writes and counters relative to
   `raise`/`return`, `for ... else` reproductions, set/dict iteration order, in-place numpy writes kept in place, lazy
   imports kept function-level. Read with `git diff --color-moved=zebra 3ccd3874..wp/CH07 -- src`; moved blocks should
   be verbatim, so focus on the non-moved lines. Name any hazard with `file:line` and the input that would expose it.
2. **Plan 2.4 seams**: every name a test, script or the PERF harness patches, wraps or reads still resolves to the
   object that does the work (a monkeypatch on an old name that no longer is called would pass silently).
3. **Limiting cases** (plan end of section 6): confirm each is still exercised after the moves: C = 1
   (`tests/f5/test_phase_check_c1.py`), incipient slot (`tests/w3/test_w3s1_beta_rows.py`), RR stop rule and pass
   order with pi > S (`tests/f5/test_rr_stop.py`), TV/TBETA rows, X09 pure route on and off (`tests/x09`), early union
   on and off (`tests/f5/test_fl1_early_union.py`). Coverage of the new helpers by targeted runs is allowed.
4. **Quality, not only scores**: helpers that exist only to lower a metric (parameter bundles, packed signatures,
   one-call wrappers), names, module boundaries, and whether the new modules are cohesive. Weigh in particular
   CH07-M2-NOTE-1 (`# fmt: skip` in multiphase.py 14 -> 17 to stay under the 2000-NLOC ceiling: packing or fine?),
   DECISION CH07-VR-1 `_attempt_record` with 8 parameters, and FINDING CH07-MM-IMPL (a comment-only edit in
   `cubic_pr.py` moved the method's `implementation_sha256`; is that identity move acceptable or a defect in the
   identity scheme to log for later?).
5. **Anti-gaming** (DECISION LINE07-CH-GAMING-1 in `docs/LINE07_DECISIONS.md`; wording in `docs/briefs/LINE07-CH07-M1.md` line 29): no debt suppressed by markers,
   config edits, or moving code to files outside the scored set.

## Machine-load rule

`uptime` first. Targeted pytest only (`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=src`,
`-n 4` at most); no full suite, no PERF runs (a timing pilot follows the review on a quiet host).

## Deliverable

`docs/reviews/CH07-review.md` on **main** (docs-only, named path, message `docs: CH07 review`, ending with the
Co-Authored-By / Claude-Session lines from your prompt): verdict; must-fix (behaviour or identity risk) and should-fix
(quality), each with `file:line`, the reason and a concrete fix small enough for one engineer; a ruling on items 4's
three named questions; what the review did not establish. Do not edit `wp/CH07`. Never set `reviewed`. Report to me in
200-300 words.
