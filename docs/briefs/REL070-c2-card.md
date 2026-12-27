# Card ofs-line07-rel070-c2 (DECISION-REQUEST to hub 2026-12-23; acting session OpenFlowsheet-TR09)

Verify with `python3 ~/.claude/tools/decision_desk_verify.py D ofs-line07-rel070-c2 --action "<text>"`, text exactly as below
(without the "A (recommended): " marker).

Context: the 0.7.0 release candidate `ce884f411` stopped. One CI leg (Linux ARM) is red: 2 failed, 26128 passed. Both tests
compare a checksum of a document that contains the package version, and the version changed from 0.7.0.dev0 to 0.7.0. A
leaf-by-leaf comparison shows that only the version fields differ; no computed number moved. All release steps that had run
locally passed. The fix changes two test files and no product file: each test checks that the version is the live one, then
compares everything else with the unchanged checksum (register entry R-1135, on the precedent R-902 of 0.3.0). The signed
release card (`ofs-line07-rel070-presign` A) allows no red CI leg and no stop, so this needs the user's word. The new
candidate is `60a3cd7a2`; it needs a new CI run and a new release-candidate job, about 3 hours.

A (recommended): Accept the ruling R-1135 (the package version is build provenance in the two pinned digests) and the new 0.7.0 candidate 60a3cd7a2c38dda6e1eac4b5b536e5802bdf6b3d, which differs from the stopped candidate ce884f411 in two test files and docs only, with the same K3 and J. The orchestrator pushes it as an rc/ branch, starts its CI run and the release_rc dispatch, and runs the full RC job on it. The stop at ce884f411 (its red CI run 51419310039 and the RP §12 stop) does not count as a miss under ofs-line07-rel070-presign, whose conditions then apply unchanged to the new candidate; any new stop is a new card.

B: As A, but only through the RC job: the release verdict, the merge to main and the dispatch of 0.7.0 each wait for a separate card.

C: Do not continue with this candidate. The 0.7.0 release waits; the orchestrator changes nothing further on it until the user has said how the two tests should be handled.
