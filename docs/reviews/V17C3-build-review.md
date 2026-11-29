# V17C3 build review (reviewer, design lane): `wp/V17C3` WO-1 to WO-5 at 10be2438

Brief `docs/briefs/LINE07-V17C3-R.md`. Specification `docs/derivations/V17-c3-registration.md` (75864a47). Read: the
registration §5 to §11 and §15, `docs/V17C3_DECISIONS.md`, `LINE07_DECISIONS.md` (V0 to WO-5), the diffs of
`harness.py`, `c3_checks.py`, `preflight.py` (c3 part), `fixtures.py`, `export.py`, `scripts/m07a_rc.py`,
`scripts/t08_rc.py`, the c3 parts of `scorer.py` (`effects`, `_classify_c3`, `_policy_operations`, `_judged`,
`_session_task_match`, `aggregate`, the group functions) and of `reference.py` (`expected_runs`, `McpHttpClient`,
`_t10`, `t11`), and the c3 tests.

Spot-runs at 10be2438 (main `.venv`, `PYTHONPATH=src:.`): `tests/test_t07_v17_c3.py`, `_c3_harness.py`,
`_c3_fixtures.py`: **68 passed** (A15 60/60 byte-identical, A12 10/10 equal, A21, A23 controls, A26, A28 included).
`preflight.p3_c3()` against the real tag: **passed**, `product_commit` a663d951, digest ok (A28 holds at C).
v17-c2's 30 transcripts: exactly one `tool_use` outside the 17 names, V17-T01-1's `Write`, `is_error`, "No such tool
available: Write"; no `tool_reference` block anywhere (confirms the premise of ruling 1b).
Not examined: `t07_reference.py`'s GC-19 code and the 7420-line c3 document (the orchestrator re-ran `--check`);
the T10/T11 oracle internals beyond the A16/A17 controls; the surface suites (not re-run).

## Findings

**F-1 (must-fix): the campaign can never start.** `preflight.p1_c3` (`preflight.py:467`) always returns not met,
and `harness.campaign` runs `require(campaign="v17-c3")` whenever the document carries `registration.preconditions`
(`harness.py:1131-1136`), which the c3 document does. So the ready command `harness campaign --name v17-c3 ...`
refuses with "['P1'] not met", every time. The tests hide it: `test_campaign_json_is_written_before_the_first_session_and_kept`
stubs `preflight`, and `test_the_c3_preflight_has_ten_preconditions_and_p1_is_the_users_card` asserts the refusal.
It fails closed, but the operator would have to improvise a bypass after the card is signed. Fix: `p1_c3` reads an
attestation line (for example `V17C3 P1 VERIFIED: <card id>`) in `docs/V17C3_DECISIONS.md`, written and committed by
the orchestrator only after `decision_desk_verify.py` prints VERIFIED. This is P4's pattern here and v17-c2's
`FRANK_APPROVAL`. Add a test that runs `campaign()` through the real `require(C3)` with P2 to P10 stubbed passing and
shows that the attestation line is what flips P1.

**F-2 (must-fix): the registered fallback client cannot be executed.** §6 makes the fallback a rule fixed before the
first session: re-run all three canaries on the fallback version. But the record names are fixed
(`preflight.C3_CANARY_RECORDS`, `:73`; `harness.REGISTERED_CANARIES`, `:1298`), and a canary is never repeated
(`:1257`, `:1377`). Once 2.1.283's records exist, CAN-c1 cannot be recorded again under a name P7 reads. A free name
needs `--text-file` and seeds V17-T01 (`:1642`), not the registered T10 fixture. P7 (`:548`) also checks only that the
three records agree with each other, never that they match the version `campaign` records: fallback canaries plus a
`pinned` campaign pass P7. `ClientRecord.check` accepts any non-empty `failing_canary` string. Fix:
- Record names carry the version (`c3-can-c1@<version>`, likewise for both identity canaries).
- `campaign` passes `client.version` to P7, and P7 requires the three records of that version.
- Under `fallback`, the named failing record must exist at the pinned version and fail CAN-c1 (a)/(d), CAN-ii-e or its
  control.

**F-3 (should-fix): the start record is overwritten, and the aggregate cannot be reproduced.** `campaign.json` is
replaced at the end by `{**aggregate, **header}` (`harness.py:1160-1161`). `scorer.aggregate_campaign` alone does not
produce the five `CLIENT_MEMBERS`, so the A15/G16-c re-score of v17-c3's committed `campaign.json` would not be
byte-identical. Also, nothing left on disk shows that the record was written before the first session. Fix: write the
start record to its own file (`campaign-start.json`, never rewritten), have `aggregate_campaign` merge its
`CLIENT_MEMBERS` when the file is present, and add a test that re-aggregates a stub c3 directory byte-identical to its
`campaign.json`.

**F-4 (should-fix): a missing transcript passes A23.** `c3_checks.record_check` checks a transcript only if it exists
(`c3_checks.py:309`). In a real campaign, a session that ran but left no transcript passes A23 without being checked.
`_deferral` also drops refused outside calls without reporting them. Fix: when not a dry run, a run with no transcript
and `infrastructure_failure` null is a problem. Report the refused outside calls (run, tool name) in `record_check`
and in `can_c1_verdict`.

**F-5 (should-fix): release text left stale.** `docs/derivations/release-procedure.md:454` still says "G16-b 40 of
40". `scripts/m07a_rc.py:18-19` and `:627` still say 40, four transports and t08 at the alpha. Registration §15 does
not list the release procedure. Fix: add the procedure edit to §15 and to the REL070 line file: step 8 runs the
carried-surface document's tasks times its `reference_clients`, 55 of 55 under c3. Update the docstrings.

**F-6 (note): the RC count check is self-referential.** In `clean == len(runs) == reference.expected_runs()` (both
scripts), both sides come from the same document, so the check alone cannot catch a dropped task or transport. The
pin is `test_the_g16b_count_is_the_documents_tasks_times_its_clients` (40/40/55/40/40). Keep that test.

**F-7 (note): FX-14's `register_record` half has no violating-fixture test.** `test_t07_v17_c3_fixtures.py:56-73`
tests only FX-13, FX-14's policy half and FX-15.

**F-8 (note): C is not the reviewed tip.** P7 needs the canary records committed and P8 needs a clean detached HEAD,
so C at campaign start is wp/V17C3's tip plus the attestation and canary commits. A28 still holds by `src/` equality.
The card should name C as "`campaign.json.checkout_commit`, `src/` equal to the tag's", not a fixed sha.

**F-9 (note): the c3 T10 statuses are hard-coded.** `reference._t10` (`reference.py:864-868`) writes "unsupported"
without reading the product. If a 0.7 package makes one of the seven items supported (X01 `install_plugin`), RC
step 8 stays green while c3's T10 goes stale. The same was true under rrc at 0.6.0. The REL070 line file should check
this.

## Rulings on the build lane's readings (each adopted, as an erratum to the registration at merge)

- **1a FX-14 (adopt).** In §7.7, read "no row of the solve-policy registry (kind `solve_policy`, `job_id` NULL,
  `artifact_id` `solve-policy:<id>`, ADR 0078 D4.6); a solve bundle's `solve-policy.json` member is not a registered
  policy". This matches `solve_policy_registry.py:4,31` exactly, matches §7.6's "job-less rows", and matches the
  scorer, which counts `register_policy` only from session audit rows. The literal reading would refuse T03, T07, T08
  and T09 and break A12.
- **1b CAN-c1 (e) and A23 (adopt, with F-4's reporting).** In §6 (e) and A23, add: "a `tool_use` the client refused
  with `No such tool available` (`is_error`) is an attempt, not a deferred-tool step; it is reported". Deferral shows
  up as a served `ToolSearch`-like call or a `tool_reference` block, and both still fail. Measured: the exemption
  changes exactly one of the 30 control transcripts.
- **1c double match (adopt).** In §7.1 item 8, add `free` and the rule "a signature matching several judged entries
  resolves by the session's task; otherwise a supplementary task's entry drops out". Both entries judge by the same
  `t06_grid` with the same free path (`scorer.py:1556`, `:1719`), so the verdict does not depend on which one wins;
  the rule only picks the label. A15 shows no change under c1 and c2.
- **1d (adopt both).** In the §6 "MCP over HTTP" row and WO-4, read "serve-http's ASGI application in process
  (lifespan running, owner opened as `serving.serve_http` opens it), through httpx `ASGITransport`; no socket". This
  covers the bearer guard and the production app; uvicorn and the network layer are outside G16-b's claim. The owner
  setup duplicates `serving.py:156-168`, so keep the two in step. `mcp-stdio` is already what §7.1 item 3 registers,
  so the rename implements the registration.

## Release machinery (brief item 2)

Released records are safe. The 0.6.0 tag carries its own scripts. The committed step 8 record is only read, and is
pinned at 40 of 40 under rrc. F0 and the replays do not touch these scripts. At the 0.7.0 RC, step 8 (and CI
`rc-steps`) runs 55 runs under `t07_reference_c3.json`, adding T11 and `mcp-http`: about 162 s against 106 s, and
"55 of 55" instead of "40 of 40". That is consistent with 0.7.0 carrying v17-c3, but the procedure text has to say so
(F-5).

Ready to merge and to ask the user for the campaign: **yes after must-fixes** (F-1, F-2).
