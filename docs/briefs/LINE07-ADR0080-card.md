# LINE07 ADR 0080 acceptance card (DECISION-REQUEST to hub, 2026-12-14)

Card id: `ofs-line07-adr0080`. ADR `docs/adr/0080-pre-1.0-numerics-policy.md` (main d611b805, specifier draft,
status proposed; register R-1088) records card `ofs-line07-pre10-policy` A and the threads directive.

## Facts for the card

- Decisions: D1 three classes (kept exact / relaxed with re-pin / deferred to 0.9), never a tolerance on a hash;
  D2 kept exact (determinism, replay M7, verifier and refusals M5, hash validation M1, cache keys M6, round trips M8,
  X08 discrete identity, same-algorithm bitwise, intended no-ops bitwise, honest provenance); D3 relaxed (M2, M4, M9,
  numeric working pins); D4 the re-pin rule (fresh-process rerun bitwise, independent anchors per run set where they
  exist, drift against a fixed snapshot A0, verdict PASS / RE-PIN / INVESTIGATE / STOP); D5 one small P2 suite
  replaces E1; D6 kernels by tolerance, deterministic; D7 twelve design rules, threads allowed; D8 the 1.0 equality
  scope; D9 the 0.9 rehearsal; D10 the 0.6 commitments and 0.7 release-note text; D11 seven work orders.
- 36 amendment rows (ADR 0079: 9; ADR 0057: 3; others 1 each; LINE07 rules 8; CLAUDE.md 4). Relaxing M9 lifts the
  legacy byte freeze of ADR 0057 D3 and ADR 0065 D17 (by the signed policy).
- The orchestrator's concern: D11 is heavier than the user's "move forward efficiently" asks. Seven work orders, of
  which only an F0 diff mode is needed now.

## Action texts (verbatim)

A: "Accept ADR 0080 with D11 trimmed: now only WO-POL-1 in a lean form (corpus_identity.py --diff: moved values with
their largest relative difference against A0 and against the existing reference files where a run has one,
discrete results compared, verdict PASS, RE-PIN, INVESTIGATE or STOP, --record with a reason), folding WO-POL-2's
anchors into it; WO-POL-3 deferred to the 0.9 rehearsal; WO-POL-4a and 4 at P2's start; WO-POL-5 with K1's merge;
WO-POL-6 with the first threaded kernel. Codex reviews afterwards; a must-fix comes back as an amendment."

B: "Accept ADR 0080 as drafted, all seven work orders as written."

C: "Do not accept yet; codex reviews ADR 0080 first."
