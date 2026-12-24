# Card ofs-line07-rel070-dates (DECISION-REQUEST to hub 2026-12-24; acting session OpenFlowsheet-TR09)

Verify with `python3 ~/.claude/tools/decision_desk_verify.py D ofs-line07-rel070-dates --action "<text>"`, text
exactly as below (without the "A (recommended): " marker).

Context: the release verdict for 0.7.0 is in: 15 of 17 gates pass; the two failures (V14 (b), X31 (c)) are the same two as in 0.6.0, and
no new candidate is needed. One formality blocks the tag. The release check accepts an answer on these two rows only if
it is dated on or after 2026-12-24, the day of the verdict and of the lapse report. The user answered both earlier (the V17 carry on
2026-12-23, the pre-signed release card on 2026-12-21). Those cards waived the date rule in words, but the check reads
no waiver, and the orchestrator does not re-date an answer or loosen the check. So the same two answers are asked once more, now
with the verdict known. V14 (b), recounted from the raw records: the PTC method ends at the saddle from 149 of 441 starts on
both platforms, identical to 0.6.0, with the same outcome class for all 882 runs. The V17 carry is as signed on 2026-12-23: `v17-c3`, 27 of 30,
and the notes say that no agent has used the operations 0.7 adds. Facts: `docs/reviews/REL070-verdicts.md`, F-1.

A (recommended): Accept V14 (b) for 0.7.0 at the release candidate 60a3cd7a2, as for 0.6.0 (PTC ends at the saddle from 149 of 441 starts on both CI platforms, identical to 0.6.0), and confirm the V17 carry for 0.7.0 as signed on card `ofs-line07-rel070-v17-carry` A (`v17-c3`'s agent evidence, 27 of 30 on 0.6.0's product, across the eight surface changes since, with no new agent run). The orchestrator writes both rows in `release/acceptances.md` with the date of this signature, and the release continues under card `ofs-line07-rel070-presign` A, whose other conditions stay in force.

B: Do not accept. The release of 0.7.0 stops before the tag, and the orchestrator files a card with the options.
