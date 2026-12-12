# LINE07-W3-R1-5b: carry the stability near-threshold flag to the certificate (Opus)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context: read narrow (`grep -n`, `sed -n`). At the cap commit what is complete, write where you
stopped in `docs/W3_DECISIONS.md`, end. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3-r15b`, branch `wp/W3-R1-5b`, head 44c9057c (wp/W3
8f0224d9, which has W3-R1-2, plus W3-R1-5's log commit). The tree holds W3-R1-5's **uncommitted** steps 1-3
(`phase/stability.py:399` band now contains 0; `tests/w3/test_row5_pb.py` R5.A4 unmarked): keep them, commit them
first as `W3-R1-5: ...` (they are judged with your work). The old worktree `w3-r15` is running W3-R1-5's suites:
never touch it. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. Do not push.
Long runs through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh`, logs under `~/.cache/line07/`.

## Task

Rulings `docs/derivations/W3-round1-rulings.md` §4 and §9 row W3-R1-5 name this case: "If `StabilityReport` is true
but the verdict is not: STOP (carrier gap, hand to Opus)". It happened (W3-R1-5-F1 in `docs/W3_DECISIONS.md`
`## W3-R1-5`). ADR 0007 D2.4: a near-threshold quantity sets `near_threshold = true` **on that check** and the
certificate **lists it under `limitations`**; a verdict is promised only when nothing it depends on is near threshold.
Make the phase-stability near flag reach the certificate the same way the routing check's flag does: the stability
check that `verify/` builds for a point whose phase report has `phase_stability.near_threshold` true carries
`near_threshold` and the certificate lists a `near_threshold` limitation (kind and floor as D2.2/D2.4 already define
for the existing routing flag). Decide the source: the solver's `StabilityReport` via the phase report, or the
verifier's independent re-check (`verify/phase_check.py`, ADR 0064 lines 92-97: no import of `phase/`). Prefer the
verifier's own re-check if it computes tm_min; log the choice as a decision.

## Facts established (W3-R1-5, sonnet, at fe7695c1 plus the uncommitted steps)

- PB-C prop: tm_min 4.5166315132405543e-11 (τ_tm 1e-8); phase report drum `near_threshold` True; verdict VERIFIED;
  certificate limitations carry no `near_threshold`; R5.A4 fails on its last assert (`flagged or not _verified`).
  `ContractResult.near_threshold` is `{'D': ()}`. PB-A, PB-B prop flag false.
- Seats: the phase report's flag is built at `application/v2_compiled_run.py:1515-1527` from
  `StabilityReport.near_threshold`. The certificate's `near_threshold` limitation comes only from the routing check
  (`verify/v2_certificate.py:607, 679`, the verifier's `route` answer; `verify/verdict.py:240`). The contract's
  per-routing flags (`phase/contract.py:637, 822`) are order flags only.
- `NEAR_BAND` stays (1e-9, 1e-7): `tests/f5/test_stability_cgt1.py:190, 231, 357` read it.
- W3-R1-2 is in (wp/W3 8f0224d9): it changed `application/v2_compiled_run.py` (`V2Problem.pattern`) and
  `phase/contract.py` (restart reopen refusal); you may edit those files, no one else is working on wp/W3.
- Baseline at 8f0224d9 (W3-R1-2's run): surface 2546 passed, 28 skipped; `tests/f5` 371 passed, 13 xfailed;
  `tests/f6` 555 passed, 2 skipped, 2 xfailed; `tests/x08` 18 passed; `tests/w3` 89 passed, 16 xfailed; F0 PASS;
  coverage 50 VERIFIED. W3-R1-5's run with the band change at fe7695c1 (`~/.cache/line07/r15.log`): tests/w3 86
  passed, 15 xfailed, 1 failed (R5.A4); tests/f5 371 passed, 13 xfailed (unchanged).

## Acceptance (the orchestrator judges on these alone)

- C1 R5.A4 passes (PB-C: drum flag true and the certificate lists `near_threshold`, or the verdict is not VERIFIED).
  PB-A and PB-B prop: no `near_threshold` limitation, verdicts unchanged. Report PB-C's limitation entry verbatim.
- C2 surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`),
  `tests/f5`, `tests/f6`, `tests/x08`, `tests/w3`: 0 failed, counts against the baseline, each difference named.
  `scripts/corpus_identity.py --check` PASS (F0). `scripts/coverage_matrix.py --check` PASS (VERIFIED >= 50).
- C3 `ruff check`/`ruff format --check` clean on touched Python. Commits prefix `W3-R1-5:`, named paths, trailers
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
  `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log in `docs/W3_DECISIONS.md` under
  `## W3-R1-5b` (decisions `W3-R1-5b-<n>`, findings `W3-R1-5b-F<n>`).

**Stops:** F0 fails, or a registered or released run gains a `near_threshold` limitation or changes verdict (rulings
§11 U-1: report each run, its tm_min and the field; never re-pin; this becomes a card for the user). A schema change
to the certificate (a new field rather than a new limitation entry or a check's existing flag): stop and report, it
needs an ADR. A loosened tolerance or removed case is never allowed.

## Report (200-300 words)

The source chosen and why, C1-C3 with numbers, commit shas, decisions, findings, stops.
