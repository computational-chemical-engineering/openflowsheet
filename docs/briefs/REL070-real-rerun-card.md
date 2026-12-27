# Card ofs-line07-rel070-real-rerun (DECISION-REQUEST to hub 2026-12-23; acting session OpenFlowsheet-TR09)

Verify with `python3 ~/.claude/tools/decision_desk_verify.py D ofs-line07-rel070-real-rerun --action "<text>"`, text
exactly as below (without the "A (recommended): " marker).

Context: the 0.7.0 release stopped at one step. Before the release candidate, seven stored reference results are computed again
and must come out the same. Six did. The seventh, the reactor optimisation study "REAL", ended on a time limit after 31 minutes,
so it gave no result to compare. The cause found is our launch: the study runs up to 7 reactor calculations at once, and
the job was limited to 2 processor cores. The orchestrator's brief wrongly passed on that it needs one core. Seven
calculations that normally take about 2 minutes reached the 7.5 minute limit. The 28 calculations that did finish are
identical to the stored ones, apart from timings and one log digest. Other jobs also loaded the machine; that share was not
measured. Whether the study's final result is unchanged is therefore not known yet. The release procedure (section 12) forbids
re-running to pass, and the signed card `ofs-line07-rel070-presign` says any such stop needs a new card. Evidence:
`docs/REL070_DECISIONS.md`, "REL070-J, first attempt".

A (recommended): For 0.7.0 only, run the REAL re-take once more at K3 0aa42e0229e06759ad13f6439724f7432b43ccdf with 8 cores and nothing else changed: no code, test, tolerance, time limit or budget edited. The failed run stays on record. If its proof prints PASS, the cut goes on (J from it and the six proved re-takes, then the journey with 8 cores), and this one stop does not count as a miss under the card ofs-line07-rel070-presign, whose other conditions and end date stay as signed. If the proof does not print PASS, or the journey stops, the release stops again and a new card is filed.

B: As A for the re-run, J and the journey, but the card ofs-line07-rel070-presign no longer applies: every later release step that waits for the user gets its own card.

C: No re-run now. First an independent reviewer checks the cause, including the effect of the other jobs on the machine, and reports; the release waits and a new card follows.
