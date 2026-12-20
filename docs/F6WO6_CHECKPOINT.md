# F6WO6 checkpoint (capability-contract trial; brief `docs/briefs/CAP-PILOT-F6WO6.md`)

**Position: fix round done; next: merge card.** Fix engineer (brief `docs/briefs/CAP-PILOT-F6WO6-FIX.md`) ended
2026-12-20 on `wp/F6WO6`, no open STOP. Review `docs/reviews/F6WO6-review.md`; decisions `docs/F6WO6_DECISIONS.md`
(F6WO6-13 to -18 this round). History: git log.

## Fix-round commits
01b5f440 M1 (catalogue sha256 4e0a590c... -> e7b8b561...); 5cbcfef6 S1; d93e69f5 S2; 46d2e96d S3; 625006b4 S4;
bc83ec7a S5 (tested commit); 172adbce manifest `evidence/F6WO6/bc83ec7a.../manifest.json`, harvest
(140, 1405, 196), envelope notes (ruling 5).

## Numbers at bc83ec7a (thread pins 1, PYTHONPATH=src:scripts)
- A1 unchanged: 9 compared, 4 equivalent, 5 not_equivalent (typed refusals); A2 1 of 4 composable. `equivalence.json`
  rerun: equal to the old record apart from the new `own_points` key (S5: 12 + 4 points checked, 0 disagree).
- F0 PASS M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42. ruff, format (1720), mypy (530) clean.
- Battery (tests/f6 + touched suites): 4494 passed, 47 skipped (R-150), 4 xfailed. After the manifest: t07, t08_w2,
  m07a, evidence, f1 identity, doc pages, msg docs 3636 passed, 47 skipped. No served digest moved.
- codehealth diff --base 9909ea50 (73465f0e): DIFF FAIL, same 5 adapter edges (the tool ratchets with the base
  config; F6WO6-17); debt 5.00 -> 5.00; shape functions 20 -> 29, cognitive 145 -> 184, params 40 -> 56, nloc
  331 -> 457. `codehealth arch` at head: 102 violations, none from adapter_v1.

## Next (orchestrator)
Merge card: Amendment 10 accepted on a signed card; manifest at 172adbce (delta from tested bc83ec7a: manifest,
harvest, schema id, two tests, this file); then push (A9 CI), merge, F0 on main. Report
`docs/briefs/CAP-PILOT-F6WO6-report.md`.

## Open, not done here
GAP-3 (harness tear, build lane) left for later. GAP-1, GAP-2 design lane for 0.7; GAP-4 waits for the user.
Review notes N1-N5 not acted on (optional).
