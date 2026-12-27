# Card ofs-line07-rel070-v17-carry (DECISION-REQUEST to hub 2026-12-23; acting session OpenFlowsheet-TR09)

Verify with `python3 ~/.claude/tools/decision_desk_verify.py D ofs-line07-rel070-v17-carry --action "<text>"`, text
exactly as below (without the "A (recommended): " marker).

Context: the agent campaign `v17-c3` met G17 (27 of 30 runs, one-sided 95 % lower bound 0.761) on the 0.6.0 product. Since
then 0.7 changed the tool interface that agents see eight times. The release procedure therefore needs the user's
word: do those agent results count for 0.7.0, or is a new campaign run? The signed release card
(`ofs-line07-rel070-presign` A) does not cover this: it re-accepts rows whose numbers are unchanged from 0.6.0, and this
row now names another campaign. The user's rule that 0.7.0 never carries `v17-c2` is kept. The notes will say that no
agent has used the operations 0.7 adds. Facts: `docs/briefs/REL070-line-0.7.md` sections 3 (D-3), 4 and 10.

A (recommended): For 0.7.0, carry `v17-c3`'s agent evidence (G17 met, 27 of 30, on 0.6.0's product) across the eight served-surface changes since (R-1077, R-1078, R-1079, R-1081, R-1109, PRISMA-A2, R-1101, F5-A11 which is R-1131), with no new agent run, and T08.B50's surface across all twenty-one links. The orchestrator writes this as the replacement `V17 carry` row at the release candidate, on condition that step 8 (the surface chain) passes there with these links; this waives RP §8.5's "dated on or after Judged" for this row at 0.7.0 only. RP amendment A-15 (R-1134), which names `v17-c3` as the 0.7 line's agent record, is accepted.

B: No carry. The orchestrator prepares a new campaign `v17-c4` on the 0.7.0 candidate, with tasks for the operations 0.7 adds, and files its own card with the session count and spend before any session runs. The release waits for its verdict. (`v17-c3` cost about USD 14 for 33 sessions.)
