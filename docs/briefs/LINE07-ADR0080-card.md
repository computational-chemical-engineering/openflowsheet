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

## Signed 2026-12-14T19:54:14Z: A on the ORIGINAL text (git show f534d2fc:docs/briefs/LINE07-ADR0080-card.md)

The re-worded texts below never reached the card; they are kept only as the source of card `ofs-line07-adr0080-am1`.

## Re-worded texts (not on the card)

Codex's must-fix review (`docs/derivations/ADR0080-REV-codex.md`: signed zero, replay fingerprint, A16, sequencing)
is recorded as the ADR's Amendment 1 (main, this commit).

A: "Accept ADR 0080 with its Amendment 1 (codex ADR0080-REV) and D11 trimmed: now only the combined WO-POL-1
(corpus_identity.py --diff with WO-POL-2's anchors: scaled drift against A0 and the independent anchor limits,
discrete results and raw zero and sign masks compared, verdict PASS, RE-PIN, INVESTIGATE or STOP, --record with a
reason); WO-POL-3 a 0.9 rehearsal task; WO-POL-4a and 4 at P2's start; WO-POL-5 with K1's merge; WO-POL-6 only with
the first threaded path."

B: "Accept ADR 0080 with its Amendment 1, all work orders as drafted."

C: "Do not accept yet."

## Card ofs-line07-adr0080-am1 (DECISION-REQUEST, 2026-12-14)

A: "Accept ADR 0080 Amendment 1 (codex ADR0080-REV) as written in the ADR: the signed-zero mask check and a seeded
sign-only STOP, full numerical fingerprint agreement before any exact_replay, A16 corrected, WO-POL-3 a 0.9 rehearsal
task, WO-POL-6 only with the first threaded path, lean WO-POL-1 keeping the scaled drift check and the independent
anchor limits, and ADR 0025's molar_flow_squared floor added."

B: "Do not accept Amendment 1; ADR 0080 stands as signed."
