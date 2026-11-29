# LINE06 decisions log (append-only; grep it, never read it whole)

Each entry: date, what, the evidence or numbers, and for a choice `DECISION: <question> -> <choice>. Alternative: <x>.
Reversible by: <how>.` Package build decisions go in the package's own file (`docs/F2_DECISIONS.md`,
`docs/F8_DECISIONS.md`, `docs/X06_DECISIONS.md`).

## 2026-11-26, planning (orchestrator, OpenFlowsheet-TR09)

- The user asked how big 0.6 is. Answer given: about 80 work orders, 6 to 9 weeks, 25 to 45M tokens (extrapolated from
  F1 7 WOs in 14 h and F3 6 WOs in 2.5 days); the cut 0.6 = F2 + F8 + X06 offered. The user: "Clean up before you
  start. Remove worktrees that are not more needed anymore and stale background tasks. Then let's go for 0.6 = F2 + F8
  + X06. Update plans for this, create release/lines/0.6.json, prepare the campaign. Post decisions you need on the
  Decision Desk."
- Cleanup: 20 secondary worktrees removed (12 under `.claude/worktrees/`, the codehealth base `799f81c9`, 7 detached
  scratchpad checkouts), each clean (`git status --porcelain` empty) and its HEAD in `main` or on a kept branch
  (wp/REL050 6 commits, wp/S19 4, wp/S19-g1o8 3, wp/S19-g3 1, wp/SP 4 ahead of main; branches kept). No process had its
  cwd in one except the S19 gate queue. Stopped: shells bl74emye7, b38vr9tj3, b5mg2pgtc, b2l7k77a7 (S19 waits, 5 days
  old) and the gate-queue runner PID 4039086 (queue idle since job 702, 2026-11-21; runner.log "RUNNER stop").
- Merged into main (docs only, no conflict by `git merge-tree`): wp/REL050 (754cd194: REL050_DECISIONS, REL050_STATE)
  and wp/S19 (e85424c1: S19 close note, log, state, rules).
- DECISION: campaign name -> LINE06. Alternative: V06 or L06 (both already used as labels in the repo). Reversible by:
  renaming the files.
- DECISION: F8's 0.6 share -> WO1 to WO3 and WO5. Reason: ADR 0067's table, WO4 after F4-WO4, WO6 after F6-WO4, WO7 in
  TX. Alternative: F8 whole (needs F4 and F6). Reversible by: an R-1070 amendment.
- DECISION: X06's ADR number -> 0078 (next free after 0077). Reversible by: renumbering before it is written.
- DECISION: the packages that leave 0.6 -> a heading "After 0.6" with their numbers unchanged until card
  `ofs-line06-rest`. Alternative: apply default A (renumber 0.7 to 0.9) now. Reversible by: one roadmap edit.
- Line file: `release/lines/0.6.json` generated from 0.5's; `changed` = 9 fields; `load_line` + `line_problems`: no
  problems; `line_release('0.6', covers)` = 0.6.0. Tests: test_rel_release_gate, test_rel_evidence_manifest,
  test_rel050_ledger, test_rel051_ledger, test_v02_main_version, test_readme_current 135 passed; test_m07a_rc_records,
  test_m07a_v0_2_gate, test_msg_docs, test_rel_standing_acceptances, test_m03_schemas 271 passed.
- F0 on main d00f659a (after the two log merges and the planning commit): PASS, M1 50/50, M2 61/61, M3 61/61, M4
  61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42 (`~/.cache/line06/f0-main.log`).
- hub filed the three cards (ofs-line06-rest, ofs-line06-adr-clause, ofs-line06-x06-scope), open; hub agrees with A
  on each. A correction sent first: x06-scope B no longer claims a work-order count (X06 has no ADR).
- P1 (F2 premise check) PASS: every existing file and symbol ADR 0062's work orders name resolves on main after S19
  and F3: `schemas/units.json`, `thermo/__init__.py` (`Phase` :58, `StreamState` :105, `PropertyRequest` :133),
  `thermo/cache.py`, `registry/builtin/`, `scripts/registry_builtin.py`, `run/solution_state.py`, `run/identity.py`
  (`r0_projection` :65), `application/revisions.py` (`content_hash` :51), `models/revision_flowsheet.py`
  (`ComponentBasis` :104), `docs/interfaces-frozen.md`, `records/model.py:30` and `records/validate.py:135` (the `kg`
  gate). New modules (`material/`, `revision_v2/`, `tests/f2/`) do not exist yet, as expected. Open for WO6's brief:
  "dispatch in the application layer" names no file; locate it then (recon).
- Worktree `.claude/worktrees/f2`, branch wp/F2 at d00f659a. Brief `docs/briefs/LINE06-F2-WO1.md`.
- 2026-11-26: the user: "go". opus-engineer launched on F2-WO1 (background, worktree f2).
- 2026-11-26 ~20:50Z: hub's doorbell; the three cards fetched (decisions/<id>, keys) and verified with
  `decision_desk_verify.py` against the exact action texts sent: ofs-line06-rest VERIFIED A (signed 20:39:40Z),
  ofs-line06-adr-clause VERIFIED A (20:39:05Z), ofs-line06-x06-scope VERIFIED A (20:39:22Z), key 032ee0a5ae620a90.
  Applied: roadmap.md (0.7 multiphase core, 0.8 dynamics with ADR 0066, 0.9 toolkit, 0.10 batch; 0.7 acceptance ADR
  0063-0065; freeze point end of 0.7; "Swap 0.8 and 0.9"), ADR 0057 D6 note and Amendment 3 "Settled", R-1070
  "Settled", ADR 0062/0067 line notes "0.7". `executed` written on the three cards (versions 3, 3, 4).
- D1 brief `docs/briefs/LINE06-X06-architect.md`; worktree `.claude/worktrees/x06`, branch wp/X06 at aa5822ac;
  `architect` launched (background). Facts given: R-110, C1/C6/C7, the note's "resume of long jobs through F7" (F7 now
  0.8, so resume is the expected deferral argument), F0 counts, no record or identity change.
- D1 judged PASS (2026-11-26): `architect` committed ADR 0078 Proposed alone on wp/X06 (`dcbab9b7`, 436 lines),
  worktree clean; 244,895 tokens, 88 tool uses, 18 min. All five parts designed; resume deferral to F7 D14 (0.8)
  argued (D3); 5 WOs (4 Opus, 1 Sonnet), 24 exits. Spot-checks: `refs` table exists (`application/store.py:90`);
  `mcp==1.30.0` in requirements.lock:21. Open: Q1-Q6 (user), Q4 fact (MCP clients), Q7-Q9 facts measured by WOs.
  Applied: R-1071 (Proposed), roadmap X06 row. Held until Q1 is answered: R-110 status line, roadmap resume move,
  target-architecture X06 row.
- X06-WO1 brief `docs/briefs/LINE06-X06-WO1.md`; opus-engineer launched (background, worktree x06). Cards requested: ofs-x06-accept-adr0078 (A: accept with Q1-Q3, Q5, Q6 defaults), ofs-x06-mcp-clients (A: static bearer, OAuth later).
- hub filed ofs-x06-accept-adr0078 and ofs-x06-mcp-clients (open; hub agrees with A). Card 1 A's action text is pinned
  to the commit; verify with exactly: "Accept ADR 0078 as written at dcbab9b7 with its defaults: Q1 job resume deferred
  to F7 D14 (0.8); Q2 in-band administration off by default behind a per-project operator switch; Q3 administration
  writes refused on a server bound beyond loopback, no override in 0.6; Q5 registering a solve policy needs the draft
  right; Q6 the seven benchmark-registered policies stay unsupported." If ADR 0078 changes after dcbab9b7 (an X06 WO
  must not edit it), tell hub before it is signed.
- F2-WO1 judged PASS (2026-11-26): 7 commits on wp/F2 (9431853b..ed5fb6c0), worktree clean; 238,800 tokens, 31 min.
  E-F2-1: 99,538 StreamStates from F0's 61 corpus runs (21,903 distinct) round-trip bitwise; phase-id E-F2-5: 10^4
  generated, 7,169 distinct renderings, render/parse inverse; kg branches flipped; battery 2440 passed, 1 skipped, 3
  xfailed; ruff, mypy src clean. Orchestrator re-runs: tests/test_f2_material_types.py 44 passed; F0 on wp/F2 PASS,
  M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42 (unchanged from main).
- STOP WO1-4 accepted as correct: widening `PropertyRequest.state`/`.phase` (ADR 0062 D2) gives 51 mypy errors in 7
  M9-frozen legacy providers; not applied. Batched for F2's ruling round with the engineer's flags WO1-1 (only
  `segment_molar_mass` bounded > 0), WO1-9 (formation kinds per amount basis) and "M = 1 for kg records in reaction
  checks". Defaults: (a) a v2 request type in F4; the rest as built.
- F2-WO2 brief `docs/briefs/LINE06-F2-WO2.md`; opus-engineer launched (background, worktree f2).
- **MISS, F2-WO1 (found by WO2's engineer, 2026-11-26):** WO1's 14 quantity kinds moved the served interface; 16 tests
  fail at ed5fb6c0 (5 test_t07_w5e: list_models 854fab33 vs snapshot 12d88245; 11 test_t08_w2_surface_digest: served
  9a4b4eb3 vs registered f7ec3c94). Confirmed by the orchestrator: 16 failed, 33 passed. Cause: the WO1 brief's
  acceptance named no surface suite and the orchestrator's judgment did not run one; F0 does not read the served
  digest. WO1's verdict stands corrected: PASS on its five items, FAIL on "existing suites green". Fix: F2-WO2b
  (register the move, F3 pattern). Rule added to LINE06_RULES: every WO runs tests/test_t07_*.py and
  tests/test_t08_w2_*.py and registers any served-digest move itself.
- F2-WO2 judged PASS on its four items (2026-11-26): commits 1529859b, 88cc22b8, worktree clean; 276,450 tokens, 28
  min. E-F2-7: tests/test_f2_basis.py 41 tests against an independent generator
  (docs/derivations/scripts/f2_basis_reference.py, 67 claims; Q3.R7 worst 0.43 eps, margin 9.2x); 9 template/family
  SHA pins (nTP-v1 d0a6d025 unchanged); registry_builtin --check clean, 57 descriptors in 4 tables, registry_sha256
  6a7550d4 -> 844d9ba7 (by design; legacy/core/records tables byte-identical); 938 passed; F0 unchanged. Orchestrator
  re-runs: tests/test_f2_*.py 186 passed; registry_builtin --check clean. Design-lane flags batched for F2's ruling
  round: WO2-1 (Q3.R1 (iii) rational lambda per group row), WO2-7 (templates in a new table material.json, payload
  {instance_schema}); WO2-8 kinds not marked core while ADR 0062 is Proposed.
- F2-WO2b brief docs/briefs/LINE06-F2-WO2b.md; opus-engineer launched (background, worktree f2).
- X06-WO1 judged PASS (2026-11-26): 7 commits on wp/X06 (ce0efbdd..203f7e97), worktree clean; 276,592 tokens, 62 min.
  E-X06-1 (six-client conformance, 36 passed, McpHttpClient 80 steps 11.3 s), E-X06-2..5 (test_x06_mcp_http 25
  passed); battery 2501 passed, 28 skipped, 3 xfailed (incl. t07, mcp/http, MSG, surface digest); catalogue sha
  re-taken 9ac09855 -> a767cab0 for origin_refused (F3 precedent). Q9 on mcp 1.30.0: batch 400/-32602; wrong Accept
  406/-32600; text/plain 400; bad protocol version 400/-32600; non-JSON 400/-32700; notification 202; tools/call
  without initialize 200 and runs (stateless, authenticated). Orchestrator: ADR 0078 unchanged since dcbab9b7 (card
  pin holds); test_x06_mcp_http + t08_w2_surface_digest + t07_w5e 74 passed; F0 on wp/X06 PASS, counts as main.
  For the X06 reviewer: WO1-1 (http.serve and web.serve no longer used by the CLI: remove?), the uninitialized
  tools/call in stateless mode.
- X06-WO2 brief docs/briefs/LINE06-X06-WO2.md; opus-engineer launched (background, worktree x06).
- F2-WO2b judged PASS on its brief (2026-11-26): 7b2a995c; 132,096 tokens, 31 min; the 16 tests green
  (test_t07_w5e + test_t08_w2_surface_digest 51/51 with two decomposition tests); families 4017 passed, 0 failed; F0
  unchanged. Pins: F2_SERVED_SHA256 9a4b4eb3 (without_f2 -> F3's f7ec3c94), SNAPSHOT_F2 list_models 854fab33 (-> 12d88245).
  Found: tests/test_m07a_surface_chain.py 18 failed (confirmed: 18 failed, 65 passed across the three files), a
  third surface suite the WO1 rule did not name.
- DECISION: chain links -> F2 c_11 (R-1072), X06 c_12 (R-1073), reserved now in the register; renumbered in the
  second merge if X06 merges first. Alternative: allocate at merge time. Reversible by: renumbering in m07a_rc.py.
  Rule widened to tests/test_m07a_surface_chain.py. X06-WO2's engineer told by message to add c_12 in WO2.
- F2-WO3 brief docs/briefs/LINE06-F2-WO3.md (first commit c_11, then D7/D8); opus-engineer launched (background).
- F2-WO3 report (2026-11-27): commits ee0e145d, 70c1aaec, baf4bd11, 41177bcf; 221,708 tokens, 55 min. Chain suite 34
  passed (18 failed before); E-F2-5 ids 10^4 structures, 8,756 distinct, none equal to 37,457 legacy ids; E-F2-6 3,514
  states / 59,935 slots bitwise, three planted orderings caught; WO2b residue fixed in test_m02_schemas g1c and
  test_m04_study_job a42. The engineer did not rerun the whole named set after that fix: the orchestrator runs it
  (battery-f2-wo3, with F0). DECISION WO3-1 (R-1072 copied onto wp/F2 with evidence, ee0e145d): accepted; at F2's
  merge the register block is resolved to main's R-1071..R-1073 plus wp/F2's evidence row. WO3-6 joins the ruling
  batch. F2-WO4 brief written (docs/briefs/LINE06-F2-WO4.md), launch after the battery.
- 2026-11-27: hub's doorbell; cards verified: ofs-x06-accept-adr0078 VERIFIED A (signed 2026-11-26T23:14:33Z, the
  pinned text "at dcbab9b7"; ADR 0078 unchanged at wp/X06 head, `git diff dcbab9b7 HEAD` empty), ofs-x06-mcp-clients
  VERIFIED A (23:15:29Z). Applied on main: R-1071 Accepted with both action texts, R-110 status line, roadmap X06 row
  (resume removed) and F7 row (resume from X06), target-architecture X06 row. `executed` written (versions 3, 3).
  Pending: ADR 0078's status line on wp/X06 after X06-WO2 ends (no commit into a worktree an engineer is using).
- X06-WO2 judged PASS (2026-11-27): commits 30f3aac2, 8e7b818d, 2213296b, 46001a81; worktree clean; 393,571 tokens,
  80 min. test_x06_branches 22 passed (E-X06-6, 8 with 20 trials x 3 races in threads and two processes, falsifier
  shown, 9, 10); test_x06_change_set_golden 3 passed over 303 recorded ChangeSet requests (WO2-1: from benchmarks/
  transcripts at aa5822ac, no tests/fixtures file validates as a ChangeSet); E-X06-22 X06_SERVED_SHA256 7e8393a5 ->
  without_x06 = F3's f7ec3c94; chain c_12 (R-1073) 37 passed; battery 3321 passed, 1 failed = the description-review
  gate test_t08_w2_description_reviews (T08.A18: design-lane AND human review of every MCP text, red until recorded):
  five texts (commit_change, preview_change, list_branches, create_branch, delete_branch). Orchestrator re-run:
  test_x06_branches + golden + chain + t08_w2_surface_digest 73 passed; F0 on wp/X06 at 7ca42a0e running
  (f0-x06-wo2). For the X06 reviewer (ruling): WO2-4 (commit_change re-prepares when a commit on another ref took its
  auto-assigned id; a commit-path behaviour change), WO2-7 (commit_change.md tightened to fit 1500 chars).
- DECISION: description reviews -> batched once at X06 close-out (design lane in X06's reviewer pass; the user's
  review by one card listing every new or changed text with its hash). Alternative: per WO. Reversible: anytime.
- ADR 0078 status line set Accepted on wp/X06 (7ca42a0e, status line only). R-1073 evidence row filled on main.
- X06-WO3 brief docs/briefs/LINE06-X06-WO3.md written.
- 2026-11-27: f0-x06-wo2 PASS on wp/X06 7ca42a0e (F0 PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61,
  M6 85/85, M7 52/52, M8 105/105, M9 42/42). X06-WO3 launched (opus-engineer, brief docs/briefs/LINE06-X06-WO3.md).
- 2026-11-27: F2-WO3 judged PASS at wp/F2 41177bcf: battery 5070 passed, 28 skipped, 3 xfailed, 0 failed; F0 PASS
  (M1 50/50 ... M9 42/42, unchanged). F2-WO4 launched (opus-engineer, docs/briefs/LINE06-F2-WO4.md).
- 2026-11-27: X06-WO3 judged MISS on two acceptance items, both correctly stopped (no check relaxed): E-X06-13
  (xfail strict: `run.bundle._cross_check_solve_path` resolves `policy_requested` by name, Q7) and
  `test_t07_q26_no_external_state` (`register_solve_policy` `policy/scales` numeric map, no R-088 Q26 exception).
  Rest: E-X06-11, -12, -14, -15, -22 pass (17 passed, 1 xfailed); surface battery 2696 passed / 5 failed at 7dd78915,
  3 fixed in 6562cc1a; description-review gate red by design (7 texts); ruff, mypy clean; F0 PASS at 7dd78915.
  Head wp/X06 c526de6a. Both touch replay identity / an R-088 exception, so not batched:
  DECISION: one fresh `architect` pass for both rulings now (brief docs/briefs/LINE06-X06-R1.md), then a small fix
  WO; X06-WO4 waits for it. Alternative: batch into X06's reviewer pass. Reversible by: none needed (advice only).
- 2026-11-27: X06-R1 (architect) ruled, wp/X06 313907cd: Q7 -> a `user.` bundle judged on its own
  solve-policy.json, store never consulted (R-1074); Q26 -> `policy/scales` admitted by full path, 39 scalars pinned
  (R-1075). Both clarify Accepted ADR 0078; no user card (F3's R-1058 form). New find: `is_project_policy_id` needs
  fullmatch. X06-WO3b brief written (docs/briefs/LINE06-X06-WO3b.md), launched on opus-engineer.
- 2026-11-27: X06-WO3b judged PASS at wp/X06 4ca7ce3c: test_x06_solve_policies 22 passed 0 xfailed; test_t07_q26
  6 passed (spot-check rerun of both files: 28 passed); bundle gate 63/60/b42b1ec439d1683c unchanged; surface 2619
  passed, 1 failed (description-review gate, by design), 3 xfailed (pre-existing); ruff, mypy clean; F0 PASS.
  WO3b-1 (40th scalar `policy/admissibility_epsilon`, the ruling counted 39) goes to X06's reviewer batch; R-1075 text
  amended to say so. For WO5: E-X06-13 optimize half `not run` (no nlp extra). Code-health item S2: an
  AttributeError escapes `reproduce` on a named bundle (to file with code_health). X06-WO4 brief written, launched.
- 2026-11-27: X06-WO4 stopped at the context cap (not a miss; incomplete): wp/X06 ac15a44a, code in a84e9b14, CLI
  audit fixture a9038f7b, DECISIONs WO4-1..7, handoff "Where WO4 stopped". Q26 STOP (batched to X06 reviewer):
  grant_capability limits/{default_wall_time_s,max_wall_time_s,max_active_jobs}, set_ambient_pressure value. Found:
  render_error prints explain's "no message code" text when a message lacks its code prefix (WO2-WO4 carry it; check
  in review). X06-WO4b (continuation) brief written, launched.
- 2026-11-27: F2-WO4 judged PASS with one recorded exception, wp/F2 d14e7ce7: E-F2-2 pass; E-F2-8 pass; E-F2-9
  19 of 20 codes (`state_degenerate_in_definition` needs F5/F6 property evaluation, WO4-9; named in the coverage
  test) -> recorded as a partial miss, to F2's ruling batch; battery 5596 passed, 0 failed; F0 PASS. Orchestrator
  spot-check: test_f2_revision_v2 107 passed, F0 PASS (same counts). Design-lane items for F2's batch: WO4-7 (D10 vs
  Q7.R5, mass input on a mol amount refused), WO4-8 (Q8.A6's code), WO4-9, WO4-15 (which substream fixes T).
  WO4-16: 18 minimal catalogue entries added ahead of WO7 (doc pages and two message_entry digests re-pinned).
  Incident: F2-WO4 and X06-WO4b shared the prior session's scratchpad; X06-WO4b warned to re-run any result from
  battery.sh/pytest.log/f0.log there. Rule for briefs from now: logs under ~/.cache/line06/<wo>/.
  F2-WO5 brief written (docs/briefs/LINE06-F2-WO5.md), launched.
- 2026-11-27: F2-WO5 judged PASS, wp/F2 f4c5cd7a (no src change): E-F2-4 13 tests (worst conservation 3.39e-16;
  Q6.A5 worst deficit 6.27e-16; O-9 worst moment deficit 4.86e-14, margin 20.6x to tau_mono 1e-12, above 10x);
  Q7.A2 and E-F2-6 on 300+ probe states bitwise; battery 5609 passed 0 failed; F0 PASS. Spot-check:
  test_f2_probes 13 passed. To F2's ruling batch: Q-WO5-a (Q6.A2 registration half untestable: no lambda1 field,
  no F1 check) -> recorded partial; Q-WO5-b (`validate.py` one_definition_rules compares definition ids, refuses
  equal-bodied distinct ids as attribute_grid_mismatch; possible src defect); Q-WO5-c (underflowed flowing stream,
  for ADR-F6); WO5-1 (probe kind scopes swapped in WO3/WO4 test data). Process: run.sh PIDs are invisible to kill -0
  from another shell; wait on the log line.
- DECISION: F2-WO6 split into WO6a (lower/raise, solution-state-v2 writer, r0_projection for v2, E-F2-3 library half,
  E-F2-10, a dispatch map for WO6b) and WO6b (Amendment 9 application dispatch, run submission, E-F2-3 run half, ADR
  0019 pointer, interfaces-frozen). Alternative: one WO (would exceed the 150k cap). Reversible by: merging briefs.
  F2-WO6a brief written; launched once F2-WO5's own background run in the f2 worktree has ended.
- 2026-11-27: X06-WO4b judged PASS, wp/X06 af8a6c32: test_x06_administration 15 passed (E-X06-16..21; spot-check
  rerun 15 passed); E-X06-22 X06_SERVED_SHA256 = D_12 = d0f0c8b7..., without_x06 = f7ec3c94...; surface 2375 passed,
  2 failed (Q26 STOP: set_ambient_pressure value, grant_capability limits/{max_wall_time_s,max_active_jobs,
  default_wall_time_s}; description-review gate: 11 texts, 22 open reviews), x06/MSG/doc pages 276 passed 3 xfailed;
  ruff, mypy clean; bundle gate 63/60/b42b1ec439d1683c; F0 PASS. For the reviewer: WO4b-1 removed
  test_u08_no_operation_administers_policies (D5 reverses it; WO2-9 precedent); WO4b-2 E-X06-16 on operator-written
  policy files. Test isolation defect (_pin_threads leaks env) -> X06-WO5 item 7. X06-WO5 brief written (Sonnet).
- 2026-11-27: X06-WO5 judged PASS, wp/X06 020b7b72 (manifest at a657d29d, status tested): surface one process 3318
  passed, 2 failed (exactly Q26 and the description-review gate), 3 xfailed; F0 PASS; ruff clean; E-X06-23 store id
  t07-store-v1, three schemas changed, each justified; E-X06-24 12 codes catalogued. WO5-1 fixed _pin_threads in
  three tests. All X06 WOs done. X06 reviewer brief written (docs/briefs/X06-reviewer.md) with the ruling batch;
  reviewer launched.
- 2026-11-27: X06 reviewer pass (docs/reviews/X06-review.md, main 3f457172): not ready; M1 remote-refusal bypass
  (unused `bindings.http.serve` / `bindings.web.serve` serve in-band writes without `serving_remote`; confirmed
  http.py:456 exists), M2 envelope still says MCP over HTTP unsupported; S1 TOCTOU in in-band writes, S2 token-leak
  test REST only, S3 E-X06-13 optimize half has no test. Rulings: Q26 four scalars admitted by full path; 8 texts
  approved, 3 with exact edits; WO3b-1 keep; WO4b-1 change (restore U08 test re-scoped); WO4b-2, WO1 stateless,
  WO2-4, WO5-1 keep; serve functions removed; render_error -> code health. No Accepted ADR decision changed.
  X06-fix1 brief written (S3 to run in .venv-nlp), launched.
- 2026-11-27: X06-fix1 judged (wp/X06 487609e7), pending the orchestrator's battery rerun: items 1-7 done (M1 serve
  functions deleted; M2 envelope/U08 re-scoped, ruling 4 test restored; Q26 6 passed; three text edits at the
  review's hashes, design-lane reviews recorded, human pending; S1 caller re-resolved in the transaction, 8 hook
  cases; S2 per-carrier grant; S3 optimize half run in .venv-nlp: 1 passed, KKT_POINT_VERIFIED, MATCH). New served
  digest 7792576e...; without_x06 f7ec3c94...; bundle gate unchanged; F0 PASS. Engineer's battery at 1a2782d1 had
  two extra failures (A21, A50, from WO5's manifest lacking harvest rows), fixed in 487609e7 but not re-run in full:
  orchestrator reruns surface suites + F0 at 487609e7 (log ~/.cache/line06/x06-fix1-battery.log).
- DECISION-REQUEST to hub: card for the user's review of the 11 X06 description texts at their hashes
  (docs/reviews/X06-descriptions-for-user.md). CI and the merge card follow it (the review gate is red until then).
- 2026-11-27: X06-fix1 judged PASS on the orchestrator's rerun at wp/X06 487609e7: surface suites + doc pages +
  evidence manifests in one process 3333 passed, 47 skipped, 1 deselected (nlp-marked), 3 xfailed, 1 failed (only
  the description-review gate, the user's 11 items); F0 PASS (M1 50/50 ... M9 42/42). Card
  ofs-x06-descriptions-human filed by hub (open). Next for X06: on VERIFIED A, record the human reviews in REVIEW.json,
  rerun that test, push wp/X06 for CI, merge card.
- 2026-11-27: F2-WO6a judged PASS, wp/F2 f9a415f1: E-F2-3 library half 59/59 (M1's 50 + F0's 9 basis cases),
  construct refusals 93 tests; E-F2-10 35 tests; battery 5737 passed 0 failed; F0 PASS. Spot-check: both new files
  128 passed. WO6a-2 (D12 component-order reading; literal reading refuses STA04 and every CoolProp revision) and
  WO6a-3 (unclassified D11 fields refused) touch D12, frozen core (D13): not batched.
  DECISION: one fresh architect ruling pass F2-R1 now (brief docs/briefs/LINE06-F2-R1.md) beside F2-WO6b (brief
  docs/briefs/LINE06-F2-WO6b.md), which builds on the current reading. Alternative: hold WO6b. Reversible by: a fix
  WO after the ruling.

- 2026-11-27: resumed after self-reset; launched architect F2-R1 (D12 rulings) and opus-engineer F2-WO6b in .claude/worktrees/f2 (logs ~/.cache/line06/f2-r1, f2-wo6b). Card ofs-x06-descriptions-human still open.
- 2026-11-27: F2-R1 judged PASS (2781db50 touches only docs/F2_DECISIONS.md; rulings WO6a-2 keep, WO6a-3 keep + parameter_sets/thermal_coordinate amendments, WO6a-4 confirmed). Fix WO F2-WO6c briefed (docs/briefs/LINE06-F2-WO6c.md), launches after WO6b. D12 text to apply to ADR 0062 after WO6b (F2_DECISIONS.md "D12 text to apply"). ADR 0062 card gets the R1 line (open item 2); validate/h_mass to the F2 reviewer (item 1).
- 2026-11-27: F2-WO6b judged PASS at b417eae3 (orchestrator rerun: tests/test_f2_amendment9.py + test_f1_draft_admission.py 249 passed; F0 PASS M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42). For WO7: check_admission description re-pin (WO6b-6), an optimization-job-on-v2 test. ADR 0062 D12 replaced per F2-R1 (wp/F2 df796cc2). F2-WO6c launched (opus-engineer, log ~/.cache/line06/f2-wo6c).
- 2026-11-27: P8, F8 premise check on wp/F2 at df796cc2 (ADR 0067 D1-D7, WO1-WO3, WO5):

  | Named | Status |
  | --- | --- |
  | `run/bundle.py`, `run/replay.py`, `run/identity.py`, `run/manifest.py` (`NON_STRUCTURAL` l.65, `verify_bundle`) | exist |
  | `run/{manifest_v2,bundle_v2,replay_v2,platform_refs}.py`; schemas `records-index`, `run-evidence` | absent, to be created by WO1-WO3, WO5 (as designed) |
  | schemas `run-manifest`, `replay-report`, `data-lock`, `registry-snapshot` | exist |
  | ADR 0060 D10 snapshot: `registry/snapshot.py` `snapshot_document`, `registry_sha256`; `Registry.snapshot`, `extensions_used` (l.681), `usage()` (l.824) | exist |
  | ADR 0061 D11 embedding: `records/rights.py` `embeddable` (l.215); `RecordStore.object_bytes/record/add` | exist |
  | catalogue `data_unavailable`, `store_object_corrupt` | exist; F8 codes (`bundle_format_unsupported`, `extension_*`, `platform_reference_used`, `record_referenced`, ...) absent, WO1-WO3 add them |
  | `MaterialModel.entries_read`, `EntryRead` (D6) | absent: F4-WO4 builds it; consumer F8-WO4 is out of 0.6. Not needed |
  | `job_operation: run`, `run_kind`, `documents` (ADR 0066 D10/D11) | absent: ADR 0066 is 0.8. WO1 defines the manifest members as optional schema members only; no 0.6 run fills them |

  Resolved: 0 open rows. Note for the F8 briefs: in 0.6 no production run writes a v2 bundle (v2-compiled runs come with F6/WO6, 0.7); WO2's test-only factory is the only writer, so E-F8-2..6 run on factory bundles.
- 2026-11-27: F2-WO6c judged PASS at 2d19b5f8 (orchestrator rerun: test_f2_lowering + test_f2_amendment9 220 passed, test_t07_global_state 3 passed; F0 PASS all nine). Raised s10 v2 content_hash moves logged by the engineer (unpinned). F2-WO7 briefed (Sonnet; check_admission.md re-pin kept out, goes with the reviewer pass).
- 2026-11-27: F2-WO7 judged PASS at 9d2fbe6c (orchestrator: test_msg_* + test_t07_w5e 224 passed, 3 xfailed; manifest evidence/F2/a3081770.../manifest.json `tested`). Its finding WO7-3 (optimize_revision did not lower: run ids and revision.json differ, D8) fixed by the orchestrator, wp/F2 39244e80 (WO7-4; nlp 7 passed). Known red on wp/F2: test_v03_semantic_roles a29, a31_a, a31_b (V03 A29/A31 vs D12) -> F2 reviewer batch item 1.
- 2026-11-27: F8-WO1 judged: committed part PASS (wp/F8 6209110b..1b7e1b51; test_f8_manifest_v2 34/34; F0 PASS; 2936 passed, 3 failed = the v03 reds, F2's), STOPs 8 and 9 correct (served digests move). R-1076 registers F8's surface link c_13 (main 2e74d07f). F8-WO1b briefed. F2 reviewer briefed (docs/briefs/F2-reviewer.md). F8-WO1-1 (schema structure via bundle-v2 $ref) is for the F8 reviewer.
- 2026-11-27: F2 review (05dd3392): not ready, one fix round; 2 M (M1 find_source does not lower the ancestor: D8 broken on continuation; M2 V03 red), 9 S, 7 N. Rulings: V03 tests change (code kept); h_mass revision-wide; check_admission.md approved (human review back to pending); 7 catalogue entries corrected; WO2-7, WO4-15, Q-WO5-b changed; WO1-4 kept with D2 amended. F2-WO8 (12 items) briefed. ADR 0062 card line in the review, section "What needs the user".
- 2026-11-27: F8-WO1b judged PASS at ddac950f (orchestrator: surface chain + w5e + surface digest + f8 manifest 123 passed; F0 PASS). D_13 `c11d3877…` decomposes onto F2's `9a4b4eb3…`; 9 R4-G3 snapshots re-pinned with `without_f8`. R-1076 evidence mirrored to main. Note: F2-WO8 item 9 moves F2's c_11 digest, so wp/F8 re-decomposes onto F2's new D_11 when it merges wp/F2's head. Left: ADR 0019 Amendment 12 pointer (F8 close-out).
- 2026-11-27: card ofs-x06-descriptions-human VERIFIED A (key 032ee0a5ae620a90); human review recorded for the 11 texts in REVIEW.json (wp/X06 1b9561a3; test_t08_w2_description_reviews 1 passed); executed written (card v3). wp/X06 pushed for CI (runs ci 45962988409, Site 45962988390; waiter ~/.cache/line06/ci/wait_runs.sh, log ~/.cache/line06/ci/x06-1b9561a3.log). On green on all legs: X06 merge card via hub.
- 2026-11-27: F8-WO2 judged PASS at 886113ea (orchestrator: test_f8_bundle_v2 + manifest_v2 55 passed; F0 PASS). Factory cases GP-C1, TH-C1; E-F8-3 referenced records via the test-only project rights rows (WO2-4). F8-WO3 briefed (step-7 premise check: rerun of a v1 document does not read the store).
- 2026-11-27: F2-WO8 judged PASS at 2bba85c3 (orchestrator: test_f2_* + V03 + surface chain 622 passed; F0 PASS). D_11 moved 9a4b4eb3 -> 8eee5313 (item 9; strip_f2 -> D_10 f7ec3c94). ADR 0062 D2 and D11 edited per the review (wp/F2 a64f93fb). DECISION-REQUESTs to hub: ofs-f2-accept-adr0062 (A: accept as corrected, push wp/F2) and ofs-f2-check-admission-human (A: record human review at f111234f).
- 2026-11-27: F8-WO3 judged PASS at 25e5ed36 (orchestrator: test_f8_replay_v2 + k05_replay + t07_w5e 107 passed; F0 PASS). E-F8-1: 52 bundles byte-identical vs pre-F8 reports at ddac950f (tests/fixtures/f8/v1-replay-reports.json). Step-7 premise DECISION F8-WO3-1 (not STOP): a v1 rerun reads packaged YAML; served_stack serves embedded records first but has no v1 consumer; flagged for the F8 reviewer. Catalogue digest on wp/F8 2b227092 -> 4ca46ea4 (wp/F2 moved it to 3af0a794: conflict at the F2 merge into wp/F8; re-pin then). Ruling batch for the F8 reviewer: WO1-1, WO3-1 to WO3-10.

- 2026-11-27 **F8-WO5 judged PASS** (wp/F8 `dcf4b89f`, `sonnet-implementer`): `tests/test_f8_platform_refs.py` 19
  passed (rerun by the orchestrator), battery 2674 passed / 28 skipped / 3 xfailed, F0 PASS (50/50, 61/61, 85/85,
  52/52, 105/105, 42/42), lint clean; catalogue digest `4ca46ea4...` -> `bbdcfb51...` (t07 w5e + doc pages 42 passed on
  rerun); invariant sweep finds 0 per-platform records in the repository (vacuous; synthetic cases carry it). Four
  mutation controls fail as intended. Before it: DECISION F8-WO5-0 (X07a errata E-D7-1..5 folded into ADR 0067 D7,
  `369150d3`). Open for the Opus review: F8-WO5-4 says a solver-counter change did not move R0 for GP-C1.
- 2026-11-27 **F8-WO5 Opus review judged PASS** (wp/F8 `a4b0ede1`, `opus-engineer`): no must-fix; three should-fix
  fixed (selection test exact, loader refuses misnamed/malformed records, invariant reports a missing reference);
  `tests/test_f8_platform_refs.py` 29 passed (rerun by the orchestrator); 178 passed on the F8/X07a/t07_w5e set; F0
  PASS. R3: `r0_projection` is correct (last-event `residual_calls`, `jacobian_calls`, `factorizations` +1 each move
  R0 on GP-C1; event 0 and property counters do not); no finding. R4: a v2-policy selection test added. For the F8
  reviewer: selection does not re-check `reference_sha256`; departures' values are not checked against the records.
- 2026-11-27 **F8 close-out judged PASS after an orchestrator fix** (wp/F8 `5406f812`): Amendment 12 pointer
  (`32981fb3`), manifest `evidence/F8/32981fb3.../manifest.json` tested (`2c0aed2e`); F0 PASS; f8 122, k05 30, x07a
  18, t07_w5e 39, msg 186 + 3 xfailed. STOP F8-CO-3 (harvest pin; brief forbade tests/) resolved by the orchestrator:
  7 P rows, `HARVEST_SIZE` (109, 1180, 150), DECISION F8-CO-4 (717 passed, 19 skipped). Found: `test_j16` red on
  wp/F2 (green on main): F2-WO4's flow-style fixtures; fixed on wp/F2 `6913c4a0` (DECISION F2-J16; F0 PASS). Hub
  amended card `ofs-f2-accept-adr0062` (v2): push wp/F2 at 6913c4a0 only if the local gate on it passes. Full local
  gate on 6913c4a0 started (log `~/.cache/line06/f2-j16/gate-6913c4a0.log`). F8 reviewer brief `docs/briefs/F8-reviewer.md`.
- 2026-11-27 **X06 CI failed** (run 45962988409 at `1b9561a3`, every check leg, default-install, codehealth, identity;
  Site green): 11 tests (sha256 partition names, literal guards, M02/M04 decompositions vs `list_branches`, q7 replay
  mode) and the codehealth diff (debt 59.30 -> 99.20, six smells). Fix order `docs/briefs/LINE06-X06-CI1.md`
  (opus-engineer). **DECISION (orchestrator): before any further push of a package branch, the full local gate
  (`scripts/gate.sh`) and `codehealth diff --base origin/main` pass on its head.** Reason: gate-by-risk let 11 reds
  through to a 2.5 h four-leg CI run. Alternative: per-risk only (the rule as written). Reversible by: dropping the
  step; it costs compute, not tokens.
- 2026-11-27 Card `ofs-f2-accept-adr0062` (v2, choice A) **VERIFIED** (signed 11:12:54Z, key 032ee0a5ae620a90). Plan:
  when the local gate on 6913c4a0 ends PASS, push wp/F2 at exactly 6913c4a0, start the CI waiter, then commit ADR 0062
  Status Accepted on wp/F2 (local, docs only, after the pushed head), then write `executed`. If the gate fails: no
  push; report to hub; `executed` records the partial result.
- 2026-11-27 **Rule amended (orchestrator): the codehealth diff does not gate a push.** CI's `codehealth` job is
  `continue-on-error: true` (informational, `.github/workflows/ci.yml:385-408`) and reads origin/main's
  `.codehealth/config.toml`, so a package that adds packages to the layer contract shows them as violations until it
  merges (F2: 11 `repo-layers` violations for `material`/`revision_v2`, which F2's own config places). The full local
  gate still gates every push. Codehealth findings are recorded and go to `code_health`: F2 `application/validation.py`
  large_file (nloc 1003); debt 171 -> 422 over F2's touched files. X06-CI1's refactors already made stay if its gate passes.
- 2026-11-27 Card `ofs-f2-check-admission-human` VERIFIED (A) and executed: review recorded on wp/F2 `8edbbaee`.
  Card `ofs-f2-accept-adr0062` executed PARTIAL: ADR 0062 Accepted on wp/F2 `831d6f26`; push withheld (gate on
  6913c4a0: 2 failed). F2 fixes since: `8edbbaee` (description review), `4b820b97` (w5_identity S2, DECISION F2-S2).
  Full gate on `4b820b97` running (log `~/.cache/line06/f2-j16/gate-4b820b97.log`, summary `.summary`).
- 2026-11-27 Card `ofs-f2-push-ci` (A) **VERIFIED** (signed 11:40:07Z, key 032ee0a5ae620a90): "Push wp/F2 at 4b820b97
  for CI, only if the local full gate on 4b820b97 passes." Waiting for the gate (summary
  `~/.cache/line06/f2-j16/gate-4b820b97.summary`); on PASS push exactly 4b820b97 (`git push origin 4b820b97:refs/heads/wp/F2`
  even if wp/F2 has moved), CI waiter, then `executed`.
- 2026-11-27 **F8-FR0 judged PASS** (wp/F8 merge `b3d73fce` of wp/F2 4b820b97, `00d094c0`; opus-engineer): 8 conflicts
  kept both sides; D_13 `c11d3877...` -> `3571c5c3f57abe2a...` (strip_f8 = F2's `8eee5313...`, strip_f2 of that =
  `f7ec3c94...`; only `get_job_result` moves); catalogue `3af0a794`/`bbdcfb51` -> `43687c797072dc45...`;
  HARVEST_SIZE (110, 1184, 154) measured; F0 PASS; all listed suites 0 failed; v03 reds gone. Orchestrator rerun:
  surface chain + digest + harvest 57 passed. Leftover (F2 docs, after F2's gate): ADR 0019 Amendment 9 (l.307) and
  `docs/interfaces-frozen.md:114` still name the old D_11 `9a4b4eb3...`.
- 2026-11-27 **F8-FR judged PASS** (wp/F8 `0c995c97..14409696`, opus-engineer, 9 commits): M1 and M2 fixed with
  tests (8 and 12; controls killed), S1-S6, Amendment 12 text, WO6 row (F8-FR-1), manifest re-taken at `18676313`
  (tested), HARVEST_SIZE (110, 1184, 153) measured; battery 13/13 steps exit 0; F0 PASS; no served digest moved.
  Orchestrator rerun: `test_f8_*` + harvest 165 passed. Not re-reviewed (the review's work order was followed as
  written). Full gate on 14409696 started in a detached worktree `.claude/worktrees/f8-gate` (summary
  `~/.cache/line06/f8-gate/gate-14409696.summary`). ADR 0067 acceptance + push card requested from hub.
- 2026-11-27 **F2 gate PASS on 4b820b97** (21725 passed, 107 skipped, 3 xfailed, 1:31:05). Card `ofs-f2-push-ci`
  executed: pushed origin wp/F2 = 4b820b97 (new branch). CI waiter: `~/.cache/line06/ci/f2-4b820b97.log`. Then on
  wp/F2 (local, docs only, after the pushed head): stale D_11 in ADR 0019 Amendment 9 and `docs/interfaces-frozen.md`
  corrected to `8eee5313...`, ADR 0062 Accepted there; tests reading them 522 passed. wp/F8 picks this up at its merge.
- 2026-11-27 Card `ofs-f8-accept-adr0067` (A) **VERIFIED** (signed 12:53:40Z, key 032ee0a5ae620a90). ADR 0067 and ADR
  0019 Amendment 12 marked Accepted on wp/F8 `4daff37f` (local, after 14409696). Push of exactly 14409696 waits for
  the F8 gate (summary `~/.cache/line06/f8-gate/gate-14409696.summary`; background waiter prints it); then
  `executed`.
- 2026-11-27 **X06-CI1 judged PASS** (wp/X06 `f294bb4e..a514896c`, 13 commits, opus-engineer, about 311k tokens,
  twice the budget): full gate `GATE PASS a514896c: 21303 passed, 107 skipped, 3 xfailed`; codehealth diff PASS
  (debt 61.30 -> 59.40); F0 PASS; `X06_SERVED_SHA256` `7792576e...` unchanged (no digest pin changed in the diff;
  the brief's `d0f0c8b7` was a stale WO4 value). Causes: (1) new `*_sha256` names, classified exact in a new addendum
  `benchmarks/x06/numerical_policy_external.yaml` with the two `$defs` moved to `schemas/solve-policy-results.schema.json`
  (R-1032 / F3 precedent; FOR DESIGN-LANE NOTICE at the merge card); (2) fixtures copied a guarded policy; (3)
  decompositions lacked `without_x06`; (4) CI pins threads to 1 -> `exact_replay` (Amendment 3), the test now follows
  `decide_mode`; (5) refactors, no behaviour change; (6) identity job downstream of the check legs. Pushed origin
  wp/X06 = a514896c (orchestrator lane, as the first X06 push); CI waiter `~/.cache/line06/ci/x06-a514896c.log`.
- 2026-11-27 15:45 **F8 gate PASS** at `14409696`: `GATE PASS 14409696: 21895 passed, 107 skipped, 224 deselected,
  3 xfailed` (1:39:56; log `~/.cache/line06/f8-gate/gate-14409696.log`). Pushed exactly `14409696` to origin wp/F8
  (card `ofs-f8-accept-adr0067`); `executed` written (card version 3). Worktree `.claude/worktrees/f8-gate` removed.
  F8 CI waiter: log `~/.cache/line06/ci/f8-14409696.log`.
- 2026-11-27 16:05 **F2 CI FAILED** at `4b820b97` (run 46003226499): Windows 6 of 18278 (WinError 123, ":" in a
  test scratch path), `identity` (ModuleNotFoundError jsonschema), codehealth (informational). Fix F2-CI1 by the
  orchestrator on wp/F2 `80cdcfb3` (DECISIONS F2-CI1-1/2 in `docs/F2_DECISIONS.md`); touched test file 128 passed;
  full gate on 80cdcfb3 running before the push. wp/F8 CI at 14409696 carries the same two F2 causes.
- 2026-11-27 16:30 **X06 CI FAILED** at `a514896c` (run 46014554722): only `default-install` (mcp_http imported
  without the server extra in the isolation test). Fix X06-CI2 on wp/X06 `73b3a83d` (DECISION X06-CI2-1); checked in
  a default-install venv (1 passed) and the main venv (12 passed); full gate on 73b3a83d running before the push.
- 2026-11-27 17:40 **F8 CI FAILED** at `14409696` (run 46014961220): Windows 47 + 10 errors (6 F2-inherited; the rest
  v2 bundle integrity: present files listed with "\" against a "/" index), macOS 2 (D5 other-platform test on an
  unregistered host), identity (F2-inherited). Fix F8-CI1 on wp/F8 `9ba3c5fa` (DECISIONS F8-CI1-1/2) and merge of wp/F2
  `80cdcfb3` -> `d0bc2996`; touched tests (f8 replay/bundle v2, f2 amendment9) 219 passed; full gate running.
  Noted: ADR 0019 Amendment 9 heading "Proposed" on wp/F2 although ADR 0062 Accepted; to ask on the F2 merge card.
- 2026-11-27 F2 gate PASS at `80cdcfb3` (21725 passed, 107 skipped, 3 xfailed, 1:31:27); pushed `4b820b97..80cdcfb3`
  to origin wp/F2; CI waiter log `~/.cache/line06/ci/f2-80cdcfb3.log`.
- 2026-11-27 X06 gate PASS at `73b3a83d` (21303 passed, 107 skipped, 3 xfailed, 1:31:00); pushed `a514896c..73b3a83d`
  to origin wp/X06; CI waiter log `~/.cache/line06/ci/x06-73b3a83d.log`.
- 2026-11-27 F8 gate PASS at `d0bc2996` (21895 passed, 107 skipped, 3 xfailed, 1:31:28); pushed `14409696..d0bc2996`
  to origin wp/F8; CI waiter log `~/.cache/line06/ci/f8-d0bc2996.log`.
- 2026-11-27 **F2 CI green at 80cdcfb3** (run 46041020889: four check legs, default-install, identity `success`;
  codehealth red, informational). DECISION-REQUEST `ofs-f2-merge` sent to hub (A: merge + ADR 0019 Amendment 9
  Accepted; B: merge, Amendment 9 Proposed; C: do not merge). main..80cdcfb3: main's 82 commits since the merge base
  touch no src, tests or schemas.
- 2026-11-27 **X06 CI green at 73b3a83d** (run 46044426797: four check legs, default-install, identity, codehealth
  `success`). DECISION: X06's re-chain onto F2 starts now, before `ofs-f2-merge` is signed: X06-FR0 merges wp/F2
  `80cdcfb3` into wp/X06 (trial merge: 17 conflicted files, incl. jobs/runner.py, refusals catalogue, chain tests).
  Alternative: wait for the sign-off. Reversible by: `git -C .claude/worktrees/x06 reset --hard 73b3a83d` (local only).
  Brief `docs/briefs/LINE06-X06-FR0.md`; opus-engineer. Chain order note: c_13 (F8) decomposes onto c_12 (X06) only
  if X06 merges before F8; otherwise renumber at the later merge.
- 2026-11-27 **X06-FR0 judged PASS** (wp/X06 merge `1e340ac4` of wp/F2 80cdcfb3, + `9f020edd` decisions; opus-engineer,
  ~187k tokens, 28 min): 17 conflicts kept both sides; D_12 `7792576e...` -> `ba4b5ce59af4ac4c...` (strip_x06 = F2's
  `8eee5313...`, strip_f2 of that = `f7ec3c94...`); catalogue fixtures (X06 `0be6166f`, F2 `3af0a794`) -> `41dc5421...`
  (464 entries); HARVEST_SIZE (110, 1184, 152) measured; runner.py: F2's `lowered_document` line moved into X06's
  `_Body._resolve`; F0 PASS; all listed groups 0 failed. Orchestrator rerun: surface chain + surface digest 53 passed.
  Full gate on 9f020edd started in detached worktree `.claude/worktrees/x06-gate` (PID 512899, summary
  `~/.cache/line06/x06-gate/gate-9f020edd.summary`).
- 2026-11-27 **F8 CI FAILED** at `d0bc2996` (run 46047518103): only Windows, 4 of 18445 (test-side `str(relative_to)`
  artifact names). Fix F8-CI2 by the orchestrator on wp/F8 `50b3af17` (DECISION F8-CI2-1; two files 91 passed).
  Not pushed: F8 next merges main after F2 and X06 (chain c_13 onto X06's c_12), then gate, push, CI.
- 2026-11-27 Card `ofs-f2-merge` (A) **VERIFIED** (signed 21:19:04Z, key 032ee0a5ae620a90). **F2 merged into main**:
  merge commit `f1fdda2b` (register conflict: main's R-1071, R-1073..R-1076 kept, wp/F2's R-1072 evidence row
  taken; ADR 0019 Amendment 9 heading Accepted with ADR 0062). Precondition: `git diff --name-only d00f659a main --
  src tests schemas` = 0 files. F0 PASS on f1fdda2b (all nine). Pushed main `4c7d3d6a..f1fdda2b`. `executed` written
  (card version 3). Worktree `.claude/worktrees/f2` removed (clean at 80cdcfb3); origin wp/F2 left in place.
- 2026-11-27 wp/X06 merged main f1fdda2b -> `7a4dcde7` (50 files, all under docs/). DECISION: the full gate on
  `9f020edd` (running) stands for the push of 7a4dcde7, since the diff 9f020edd..7a4dcde7 is docs only; the tests that
  read the changed docs ran: 371 passed, 1 skipped (7 files). Alternative: a second 1.5 h gate on 7a4dcde7.
  Reversible by: running it before the push.

## 2026-11-27 23:20 X06 gate PASS, pushed

- X06 full gate at `9f020edd`: GATE PASS, 21886 passed, 107 skipped, 225 deselected, 3 xfailed (1:29:47). wp/X06
  `7a4dcde7` pushed for CI. F8-FR1 brief written (`3a371a10`), trial merge of wp/X06 into wp/F8: 15 conflicts, base
  `80cdcfb3`. The F2 merge card's open item (ADR 0019 Amendment 9 status) closed by merge `f1fdda2b`.
- 2026-11-28 01:30 **X06 CI green at 7a4dcde7** (run 46075265235: four check legs, default-install, identity,
  codehealth `success`; Site 46075265291 success). DECISION-REQUEST `ofs-x06-merge` sent to hub (A: merge + ADR 0019
  Amendment 18 Accepted; B: merge, Amendment 18 Proposed; C: do not merge). DECISION: F8-FR1 starts now, before the
  card is signed: it merges wp/X06 `7a4dcde7` into wp/F8 (main on top later, docs only). Alternative: wait for the
  sign-off. Reversible by: `git -C .claude/worktrees/f8 reset --hard 50b3af17` (local only). opus-engineer.
- 2026-11-28 Card `ofs-x06-merge` filed by hub (open). Verbatim action texts for the verifier:
  A: "Merge wp/X06 at 7a4dcde7 into main with a merge commit that also marks ADR 0019 Amendment 18 Accepted with ADR 0078; run F0 on the merge commit and push main only if F0 passes and main's commits since the merge base still touch no src, tests or schemas; otherwise push nothing."
  B: "Merge wp/X06 at 7a4dcde7 into main with a merge commit, leaving ADR 0019 Amendment 18 Proposed; run F0 on the merge commit and push main only if F0 passes and main's commits since the merge base still touch no src, tests or schemas; otherwise push nothing."
  C: "Do not merge wp/X06 now; nothing is pushed."
- 2026-11-28 **F8-FR1 judged PASS** (opus-engineer, ~172k tokens, 29 min): wp/F8 merge `448be495` of wp/X06 7a4dcde7
  (15 conflicts, both sides kept) + `b7f99d18` gate numbers. D_13 `3571c5c3...` -> `de241b22b436...`; strip_f8 =
  X06's D_12 `ba4b5ce5...` exactly, then F2's `8eee5313...`, then `f7ec3c94...`. SNAPSHOT_F8's six job rows re-pinned
  (both packages move them; each returns exactly to X06's pin under without_f8; DECISION F8-FR1-2, accepted as a
  snapshot decomposition). Catalogue -> `430780d5...` (469 entries). HARVEST_SIZE (111, 1188, 154) measured; the
  brief's (110, 1184, 155) was the orchestrator's arithmetic error (F8 adds (1, 4, 2), not (0, 0, 3)).
  test_x06_mcp_http E-X06-2 adapted to pin F8_SERVED and decompose to X06_SERVED. F0 PASS; all groups 0 failed.
  Orchestrator spot check: chain + t07 w5e + t08 surface digest + harvest + x06_mcp_http 134 passed.
  Full gate on b7f99d18 in detached worktree `.claude/worktrees/f8-gate`, PID 790054 (790030 was pgrep itself), summary
  `~/.cache/line06/f8-gate/gate-b7f99d18.summary`.
- 2026-11-28 Card `ofs-x06-merge` (A) **VERIFIED** (signed 00:59:02Z, key 032ee0a5ae620a90). **X06 merged into main**:
  merge commit `9532829b` (no conflicts; ADR 0019 Amendment 18 heading and pointer paragraph Accepted with ADR 0078).
  Precondition: main's commits since the merge base touch 0 files under src, tests, schemas. F0 PASS on 9532829b
  (all nine). Pushed main `f1fdda2b..9532829b`. `executed` written (card version 3). Worktree `.claude/worktrees/x06`
  removed (clean at 7a4dcde7); origin wp/X06 left in place.
- 2026-11-28 03:30 **F8 gate PASS at b7f99d18** (22056 passed, 107 skipped, 225 deselected, 3 xfailed, 1:30:12; log
  `~/.cache/line06/f8-gate/gate-b7f99d18.log`). wp/F8 merged main `9532829b` -> `d3846b8d` (4 files, docs only; the
  gate stands for it). Pushed `d0bc2996..d3846b8d`; CI waiter log `~/.cache/line06/ci/f8-d3846b8d.log`.
- 2026-11-28 03:45 DECISION: start LINE06-L1 (specifier) while F8's CI runs -> yes, in worktree `rel060` on
  `wp/REL060` (from main 259bda86 + brief `docs/briefs/LINE06-L1.md`). Alternative: wait for the F8 merge (~2.5 h).
  Reversible by: rerunning the F8-dependent part of the note if CI changes what F8 ships.
- 2026-11-28 ~04:10 **LINE06-L1 PASS** (specifier, ~304k; wp/REL060 `8046530e`): 0.6.json finalised, note
  `docs/briefs/REL060-line-0.6.md`. Orchestrator spot-check: `load_line('0.6')` raises nothing, `tree_problems` = []
  at 8046530e. New rc items WHEEL-F2 (`wheel_data_check.py --f2`, WV-1..6) and F2-THREE-OS (`release_rc.py
  junit-cases`, TO-1..6; this is L3, no CI job needed). required_adrs gains 0019. No claim-set change. Q-L1, Q-B1..B2,
  Q-D1..D3 defaults stand. Work orders R-WV (opus-engineer, rel060) and R-TO (sonnet-implementer, rel060-to on
  wp/REL060-to) launched.
- 2026-11-28 ~04:20 **LINE06-R-TO PASS** (sonnet-implementer, ~76k; wp/REL060-to `22febee4`): `release_rc.py
  junit-cases`, 12 tests, six controls each failing its named check; orchestrator re-run 113 passed. Live read of F2's
  run 46041020889 through the pure function: 57 cases per leg on all four legs, all passed, set digest `0afd81d3...`
  equal everywhere. Strict readings: TO-1 needs `completed` (spec); TO-2's hash vs step 1 only on legs step 1 recorded
  (Linux). Merge into wp/REL060 after R-WV ends.
- 2026-11-28 ~05:00 **LINE06-R-WV PASS** (opus-engineer, ~133k; wp/REL060 `3d658b91`, `bb4ee987`): `wheel_data_check.py
  --f2`, real run `wheel data check (F2): PASS`; r0 equal to F0's M3 `414fba51...` and `6e6ab158...` (orchestrator
  checked in corpus.json); 127 passed; F0 PASS. Readings R-WV-1..4 in `docs/REL060_DECISIONS.md`. wp/REL060-to merged
  into wp/REL060 (`2b42556e`), worktree removed; `tests/test_rel*.py` 332 passed. R-REV (reviewer, RP 13(3)) launched,
  brief `docs/briefs/LINE06-R-REV.md` on wp/REL060.
- 2026-11-28 ~05:20 **LINE06-R-REV** (reviewer, ~135k; `docs/reviews/REL060-machinery.md`, wp/REL060 `995ebf74`):
  merge after F-1 (WV-5's "base v2 admitted" unchecked: `_admission` records the class name only). F-2 (TO-2 step-1
  comparison skips silently on key mismatch), F-3 (run-case count not pinned), N-1..N-5. DECISION: F-3 -> pin exact
  counts in the F2-THREE-OS argv (`=56`, `=1`, measured on all four legs of 46041020889). Alternative: accept D-3 as
  written, relying on four-leg equality. Reversible by: dropping the `=N` suffixes from the line file. Fix round R-FIX
  (sonnet-implementer, F-1, F-2, F-3, N-1) launched.
- 2026-11-28 ~05:35 **LINE06-R-FIX PASS** (sonnet-implementer, ~81k; wp/REL060 `ddf883ed` F-1, `d8e9fcab` F-2,
  `8cfe1e61` F-3 + N-1): orchestrator re-run `tests/test_rel*.py` 338 passed; line file F2-THREE-OS `--case ...=56`,
  `=1`; loader `[]` (engineer). Real `--f2` re-run after F-1 started (log `~/.cache/line06/rel060/wv-<sha>.log`).
  F8 CI 46098069377: `codehealth` failed (informational, as at F2's 46041020889), four check legs still running.
- 2026-11-28 06:12 **F8 CI green at d3846b8d** (run 46098069377: check on ubuntu-latest, ubuntu-24.04-arm,
  macos-latest, windows-latest, default-install, identity `success`; Site 46098069407 success). codehealth (informational)
  failed: NEW import cycle run.replay <-> run.replay_v2 (replay.py:248 lazy v2 dispatch; replay_v2.py:65), debt over
  touched files 19.30 -> 54.60 (platform_refs.py 23, bundle_v2.py 9, replay.py 7.3 -> 8.6, replay_v2.py 2). The F8
  review did not name the cycle. DECISION-REQUEST `ofs-f8-merge` to hub; card filed (open). Verbatim action texts:
  A: "Merge wp/F8 at d3846b8d into main with a merge commit; run F0 on the merge commit and push main only if F0 passes and main's commits since the merge base still touch no src, tests or schemas; otherwise push nothing. The import cycle run.replay <-> run.replay_v2 is then removed in a follow-up commit, which reaches main only after REL060's full gate and CI pass on it and before the 0.6.0 release."
  B: "Do not merge wp/F8 now; first remove the import cycle run.replay <-> run.replay_v2 on wp/F8, run the full local gate and CI on the new head, then file a new merge card; nothing is pushed to main."
  C: "Do not merge wp/F8 now; nothing is pushed."
  Orchestrator recommends A (saves a gate + CI round); hub's view on the card: B (0-cycles rule).
- 2026-11-28 Code-health items sent to session code_health: it takes none (no tool defect; the cycle and large_file are
  real findings; items S2 reproduce AttributeError, render_error without code prefix, REL060 N-2..N-5 belong in
  OpenFlowsheet's own backlog).
- 2026-11-28 DECISION: the cycle fix starts now, before the card is signed, on local branch `wp/F8-cycle` (worktree
  `.claude/worktrees/f8cyc`, from d3846b8d), brief `docs/briefs/LINE06-F8-CYC.md`, opus-engineer. Under A it merges into
  wp/REL060 after the F8 merge; under B wp/F8 fast-forwards to it. Alternative: wait for the card. Reversible by:
  `git worktree remove .claude/worktrees/f8cyc && git branch -D wp/F8-cycle` (local only).
- 2026-11-28 **F8-CYC judged PASS** (opus-engineer, ~144k tokens, 85 min): wp/F8-cycle `befa9e60` (F8-CYC-1: new leaf
  `run/replay_rules.py`; `replay.py` keeps `replay()` and re-exports the 7 public names via `__all__`) and `d04439c6`
  (F8-CYC-2: the artifact-comparison loop F8-WO3 copied into `replay_v2._compared` lives once as
  `replay_rules._compare_artifacts(..., *, as_recorded)`; each caller passes its own `_as_recorded` so the R-148
  monkeypatch seam `tests/t08_v2_substitution.py:81` keeps working). F0 PASS (nine); surface suites 2387 passed 0
  failed; replay tests 355 passed; ruff/mypy clean; `codehealth arch` 0 cycles 0 violations. Orchestrator spot check:
  `codehealth diff --base 9532829b --head d04439c6` = only `FAIL debt 19.30 -> 48.00` (F8's own: platform_refs 23,
  bundle_v2 9); no cycle edge, no smell; tree clean, stash list empty (the engineer's brief `git stash` left nothing).
  `__module__` of ReplayReport/Rerun now `run.replay_rules`; no digest, fixture or message moved. Local mkdocs strict
  fails at the notebook step on both heads (CI Site judges).
  DECISION: keep F8-CYC-2 (brief asked one commit; the split alone created a duplication smell, nloc 113, 14% > 10%).
  Alternative: revert d04439c6 and carry the smell. Reversible by: `git revert d04439c6`.

## 2026-11-28 09:10, F8-CYC gate

- Full gate on d04439c6 (wp/F8-cycle, detached worktree f8cyc-gate): **GATE PASS**, 22056 passed, 107 skipped,
  225 deselected, 3 xfailed in 1:29:13 (log `~/.cache/line06/f8cyc/gate-d04439c6.full.log`). Option B of
  `ofs-f8-merge` is now ready to push without another gate. Card still open (unanswered at 09:10).

## 2026-11-28 ~10:35, F8 merged; REL060 integrates main and the cycle fix

- Card `ofs-f8-merge` choice A **VERIFIED** (signed 2026-11-28T09:30:54Z, key 50ad2f710ab1ebe8). main's commits since
  merge base a54dff43 touch 0 files under src/tests/schemas. wp/F8 d3846b8d merged into main as **2aa6fcc6** (merge
  commit); F0 PASS (M1 50/50 ... M9 42/42); main pushed 9532829b..2aa6fcc6; `executed` written (card v4). Worktree f8
  removed, branch wp/F8 deleted.
- wp/REL060: merged main (889a0834) and wp/F8-cycle (**f3e28f1b**), no conflicts. Loader check `line_problems` on
  0.6 = `[]`; `tests/test_rel*.py tests/test_f8_*.py` 498 passed. Full gate on f3e28f1b started 10:37 in detached
  worktree `rel060-gate`, PID 1371687, summary `~/.cache/line06/rel060/gate-f3e28f1b.log`.
- 2026-11-28 12:10, full gate on f3e28f1b: **FAIL** (miss recorded): 1 failed, 22098 passed, 107 skipped, 3 xfailed
  (1:32:36). Both defects in `scripts/wheel_data_check.py` (R-WV machinery): ruff E501 at :554 (docstring) and
  `test_x07a_git_show_separator` at :926 (`git show <rev>:<path>` without the final `--`). The commit-time checks
  of R-WV/R-FIX ran the named tests, not ruff over the repo nor the X07a scan. Fixed by the orchestrator in
  **02f7b92b** (two lines, one file; ruff clean; the X07a test plus 5 test_rel files naming the script: 152 passed).
  Full gate re-run on 02f7b92b from 12:15, worktree `rel060-gate`, summary `~/.cache/line06/rel060/gate-02f7b92b.log`.
- K3 brief `docs/briefs/LINE06-K3.md` written (1ecc56de): REL051 harvest, 0.6.0, v0.6-envelope-1, RELEASE_PINS
  pre-ruled as 0.5.1's K3'. Dispatch after the REL060 merge into main.
- 2026-11-28 13:43 full gate on **02f7b92b PASS**: 22099 passed, 107 skipped, 3 xfailed (1:31:14). Worktree rel060-gate
  removed. wp/REL060 pushed at 02f7b92b (first push of the branch); CI run 46146105239, Site 46146105242.
- 2026-11-28 15:19 **REL060 CI green at 02f7b92b** (run 46146105239: check on ubuntu-latest, ubuntu-24.04-arm,
  macos-latest, windows-latest, default-install, identity, codehealth `success`; Site 46146105242 success).
  DECISION-REQUEST `ofs-rel060-merge` sent to hub with the A/B texts of LINE06_STATE (A recommended).
- 2026-11-28 ~16:05 Card `ofs-rel060-merge` choice A **VERIFIED** (signed 2026-11-28T15:53:36Z, key 032ee0a5ae620a90).
  main's commits since the merge base 2aa6fcc6: docs only (LINE06 state, log, K3 brief). Merged wp/REL060 at 02f7b92b
  as **46da5cac** (merge commit); F0 PASS (M1 50/50 ... M9 42/42); main pushed 2aa6fcc6..46da5cac; `executed`
  written (card v3). Worktree f8cyc removed, wp/F8-cycle deleted (local only, never pushed). wp/REL060 fast-forwarded
  to 46da5cac. K3 dispatched (opus-engineer, brief `docs/briefs/LINE06-K3.md`, HEAD 46da5cac).
- 2026-11-28 ~17:10 **LINE06-K3 PASS** (opus-engineer, Opus, ~131k): harvest edbfde65 (REL051 manifest: 3 limitations,
  all P; HARVEST_SIZE (111,1188,154) -> (112,1191,154); matrix 1342 -> 1345; --check 0), **K3 = 92e1b20b43a011b5961b135d2b7c1ebfc80fd5d0**
  (0.6.0, v0.6-envelope-1, A10_PINS_0_6_0, RELEASE_PINS with a pre_0_6_0 control), log f1d3e40f. Tests 4284 passed
  0 failed at both commits (serial); F0 PASS at K3; P1 28/28 tested at ancestors; P3 36/36 Accepted; P4 RP.L01-L11
  PASS; P6 ref-x86-64. Engineer's DECISION K3-README accepted: "New in 0.6.0" says bundle v2 "no solve writes it
  yet" (orchestrator check: solve paths call run.bundle.write_bundle (v1) only; ADR 0067 puts WO6 wiring in 0.7).
  Not pushed (CI judges C). J brief `docs/briefs/LINE06-J.md` written; J dispatched (opus-engineer).
- 2026-11-28 ~19:55 **LINE06-J PASS** (opus-engineer, Opus, ~103k): **J = 2eef9bafe986d10f21e4da61fb3ba266c4c614a0** (42
  m05 record files), **C = c9380cacf9e44f5ccb97688d7bd3a3d24473dd0f** (journey record, 12 files), log 02239230. Proofs
  all PASS with counts equal to 0.5.1's (five G10 platform=0 other=0 environment=equal; REAL version=0 other=0
  environment=equal, 2011 s; IDAES byte-identical). REPLAY PASS; journey 4557 s, refined, T* 653.1500351610193; 71/10794
  leaves differ from 0.5.1's record, allowed classes only, every number bitwise; check ACCEPT; replay bitwise both
  PYTHONPATH forms; journey_carry carried. Orchestrator spot-check: `git diff --name-only K3 C` = 42 m05 records, 12
  journey files, 1 docs file; the record's decision values equal 0.5.1's (653.15, 653.1500351610193, 673.15).
- C pushed alone as `rc/c9380ca` (RP §6.2, A-4): push run 46178787013; `release_rc` dispatch
  (`gh workflow run ci.yml --ref rc/c9380ca -f release_rc=true`) run 46178795650. wp/REL060 pushed at 02239230.
  Local full gate at C in detached worktree `rel060-gate` (0 lines clean), summary
  `~/.cache/line06/rel060/gate-c9380cac.log`. RC work order `docs/briefs/LINE06-RC.md` to opus-engineer (RC tree rc-c-060).
- 2026-11-28 21:36 local full gate at **C c9380cac PASS**: 22116 passed, 107 skipped, 226 deselected, 3 xfailed
  (1:35:24); tree clean after; worktree rel060-gate removed. RC job (opus-engineer) still running.
- 2026-11-28 ~22:40 **LINE06-RC at C c9380cac: STOP (RP §12)**, miss recorded (opus-engineer, Opus, ~176k). Step 14
  (4/5) and item E01-G6-nlp FAIL, one cause: `m03_ipopt_inventory.py --check` "differs in workload": the committed
  m03 inventory (2026-10-17, 33b03b63) predates X06-WO1's `bindings.mcp_http` (4e1116eb), which the nlp env skips as a
  server-extra binding. All other steps PASS (1-13, 15 carried/ACCEPT/bitwise, 16, 17); items WHEEL-F2 PASS (6/6),
  F2-THREE-OS PASS (56 run + 1 count cases on all four legs), the other eight PASS. CI at C: push 46178787013 success,
  dispatch 46178795650 success. Lapse report: 5 stand, 2 lapsed (V14 (b): 93 src paths; V17 carry: extract:links,
  extract:served_digest), 0 unsupported. Records committed as they are (74e4bf96, 0d01e5d6, 7ae666b6, log e00848ea).
  Gap: the nlp inventory check runs in no CI leg and not in gate.sh, so X06's merge could not see it.
- DECISION (orchestrator): new cut from K3. RP §5.1 admits only J's records and the journey between K3 and C, so the
  fix goes into **K3' = 8583730cc6797db29ff6bea35f682953595da242** (K3 + log f1d3e40f + full re-take of the m03 and
  trsp inventories in a clean tree at f1d3e40f, the practice of b074d57e/33b03b63; host state moved, not compared:
  libc6 deb13u4 -> u5, pynumero lookup '~/.pyomo/...' (TRS2) -> '(none)'; test_hm22 now sets both sides of that member
  instead of reading the file). Tests touching the inventories 141 passed; both `--check` passed; F0 PASS at K3'.
  The failed line is kept as local branch `wp/REL060-c1` (e00848ea, records of C c9380cac; not pushed, to spare a
  CI run); `wp/REL060` is the new line (f1d3e40f + K3' + the J and RC log entries cherry-picked, HEAD e38542ce);
  remote wp/REL060 (02239230) is stale and is not force-pushed. Alternatives: a hand-edited inventory keeping the old
  host state (rejected: a constructed fixture); a commit after C (refused by RP §5.1). Reversible by: dropping K3'
  and the new line. J' dispatched (opus-engineer, `docs/briefs/LINE06-J2.md`).
- 2026-11-29 ~01:20 **LINE06-J2 PASS** (opus-engineer, Opus, ~127k): **J' = 412dd30b41bcacb1b90b7fa7294b32cff0347d2f**,
  **C' = 139a20e774ee45c506a7577414f01231e12b5b42**, log a157ef5d. At K3': P1 28/28, P3 36/36, P4 RP.L01-L11 PASS, P6
  ref-x86-64. Proofs PASS, counts equal to J's (G10 version 4/7/4/3/4 against 0.6.0.dev0; REAL version=0; IDAES
  byte-identical); cross-check against J's records PASS x6 with version=0. REPLAY PASS. Journey 4562 s, refined,
  T* 653.1500351610193, J* 0.4524965242483627; 71/10794 leaves differ from J's and 0.5.1's, allowed classes, every
  number bitwise. check ACCEPT, replay bitwise both forms, journey_carry carried. Orchestrator: `git diff --name-only
  K3' C'` = 42 records, 12 journey, 1 docs.
  Brief errors (the orchestrator's, recorded): J2 said the K3' records were J's (they are K3's, 0.6.0.dev0; the
  engineer read the files) and required the step-14 nlp line to exit 0 at K3' (it cannot before the G10 re-takes: 5
  G10-replay failures, both inventory checks PASS there; at J' it exits 0, 215 passed). The stop's cure is the
  inventory checks; RC step 14 runs at C' = J' + journey. Judged met on that reading.
- C' pushed alone as `rc/139a20e`: push run 46203913060, `release_rc` dispatch 46203912943. Full gate at C' in
  detached `rel060-gate`, summary `~/.cache/line06/rel060/gate-139a20e7.log`. RC' work order `docs/briefs/LINE06-RC2.md`.
- 2026-11-29 ~01:40 **The user (chat, verbatim):** "I am going to bed now, but if all CI is green, you can proceed with
  the 0.6 release." Orchestrator's reading: authority to carry the release through (verdict, ledger/H, step 18,
  merge of the release line into main, the tag/dispatch per RELEASING), on these conditions: every CI run green
  (C' push run and dispatch, main's push run after the merge, the release run); step 18 YES; the lapse report shows
  only the predicted V14 (b) and V17 carry (anything else, any RP §12 stop, or a verdict not met: stop and leave it
  for the user). This authorization replaces the Decision Desk cards for message 1, the merge and the dispatch for
  0.6.0 only; it is recorded here as the approval. PyPI: if the publish job waits on an environment approval that
  only the user can give, it waits.
- 2026-11-29 02:32 local full gate at **C' 139a20e7 PASS**: 22116 passed, 107 skipped, 226 deselected, 3 xfailed
  (1:35:37); tree clean; worktree rel060-gate removed.

## 2026-11-29 ~04:50: RC' at C' 139a20e7 judged; STOP on the user's condition (unpredicted lapse M03 N1)

- RC' job (opus-engineer, brief LINE06-RC2): steps 1-17 all pass (step 14 5/5, 215 passed, both inventory checks; step
  15 3/3, ACCEPT, bitwise); items all 11 PASS (WHEEL-F2 6/6, F2-THREE-OS 56 and 1 on four legs). CI push run
  46203913060 `success`, dispatch 46203912943 `success`, attempt 1. Commits on wp/REL060 (local): 7ac3de31 records + RC
  record, 9a01c49e tree record, c9e35754 `acceptance-lapses.txt`, 18e33ddb log. No D2.4 path after C'.
- Lapse report (checked by the orchestrator in the file): 4 stand, 3 lapsed, 0 unsupported. Lapsed: `V14 (b)` and
  `V17 carry` (predicted) and **`M03 N1: lapsed (benchmarks/m03/ipopt-inventory-x86_64.json)`** (not predicted).
- Cause: K3' re-took `benchmarks/m03/ipopt-inventory-x86_64.json` (the cure of the first cut's stop), and that file is
  in M03 N1's `paths:` scope (`release/acceptances.md` row M03 N1, accepted 2026-10-30). The diff 92e1b20b..8583730c:
  libc6 2.41-12+deb13u4 -> u5 (origins, two library sha256), `pynumero_asl_lookup_without_pyomo_config_dir`
  `~/.pyomo/...` -> `(none)`, `openflowsheet.application.bindings.mcp_http` added to two workload lists. The nlp extra's
  pins are unchanged (`cyipopt==1.7.0, packaging==26.3, pyomo==6.10.1`); no licence-bearing package changed.
- Orchestrator's miss: this lapse was predictable when K3' was cut; the J2/RC2 briefs and the authorization's
  conditions named only V14 (b) and V17 carry.
- Judgement: the user's condition "the lapse report shows only the predicted V14 (b) and V17 carry" is NOT met. STOP:
  no verdict pass, no message-1 rows, no merge, no dispatch. M03 N1 is a decision item in `frank_items`; W24's
  re-judgement waits on it; RP §8.5 asks it in message 1, before the verdict; a new row dated on or after 2026-11-29
  with the fingerprint at C' (§8.4).
- DECISION-REQUEST `ofs-rel060-m03n1` to hub: A re-accept M03 N1 at C' and resume the release under the 01:40
  authorization's other conditions; B do not re-accept, leave the release stopped.
- 2026-11-29 ~05:00: hub filed card `ofs-rel060-m03n1` (A and B word for word; hub agrees with A; context note: the 01:40 authorization is chat-only, the card covers only the re-acceptance and the resume). Open; act only on VERIFIED.
- 2026-11-29 ~09:20: card `ofs-rel060-m03n1` **VERIFIED** (choice A, signed 2026-11-29T09:00:19.076Z, key
  032ee0a5ae620a90; the user also said in chat "I approved the card"). M03 N1 and V17 carry rows renewed at C' in
  `release/acceptances.md` (wp/REL060 921e8126; fingerprints e7a21cfb... and f35ce5d5..., controls reproduce the committed
  rows' 8eafbfef... and 9f4fb274...). V17 carry's answer is the 01:40 chat answer (message 1 for 0.6.0, as logged),
  confirmed by the card's resume clause; no v17-c3 campaign at 0.6.0 (the 2026-11-22 answer had planned one "in 0.6":
  flagged to the user). Re-run lapse report: only V14 (b) lapsed. `executed` written (card v3). Verdict brief filled;
  `verdict` agent dispatched.

## 2026-11-29 ~10:00: verdicts at C' 139a20e7 (verdict agent, Opus, ~277k)

- `docs/reviews/REL060-verdicts.md`, wp/REL060 a00b64a7, Judged 2026-11-29; parses with the engine's reader.
  15 PASS, V14 FAIL (b) (PTC MID 149/441 both legs, unchanged), X31 FAIL (c) (standing row; releasable). Same shape as
  0.5.1 (REL051-verdicts "The seventeen"). RC items and line clause met; second cut sound, nothing at C' depends on the
  first cut. Fingerprints recomputed independently: match.
- F-1: V14 (b) needs the user's answer dated on or after Judged (RP §8.5 message 2); the 01:40 answer precedes Judged,
  so it is not used. F-2: V17 carry row's answer is general; one plain-words confirmation recommended before the tag.
  Both asked in chat 2026-11-29. F-4: the `## v0.6.0` notes must add F2 and F8 and the 26 "what it is not" phrases.
  F-5, F-6, F-7: README wording (needs a new C'; not required): backlog for 0.6.1.
- 2026-11-29 ~10:40 **The user (chat, verbatim):** "Accept V14 (b) for 0.6. Carrying v17-c2 for 0.6.0, with v17-c3 the
  first item for 0.7. Make sure it is done then." V14 (b) row at C' (fingerprint 6d092ba6..., control 5718167d... at
  ee934680) and the V17 carry answer cell replaced by these words (scope and fingerprint unchanged), wp/REL060
  44d3874f; lapse report re-run: all seven stand. `v17-c3` written into docs/roadmap/roadmap.md as the first 0.7 item.

## 2026-11-29 ~11:30: H job judged; merge commit built; CI to judge it

- LINE06-H (opus-engineer, ~149k): ledger 9735c5fa (test_rel060_ledger 7 passed, control 2 failed), notes a29df9a1
  (`## v0.6.0`, F2 and F8 entries per F-4, 26 phrases once each; notes tests 350 passed), H1 = 775bca32 (`REL060 tested
  139a20e7: 33 checks, 33 pass, 0 fail, 0 unsupported`, manifest SHA-256 c45b5c9f...6c14), H2 = H1, step 18 at H2 YES
  (log SHA-256 d3a95eed...04b8), log ae05b512. Orchestrator re-ran step 18 at ae05b512: exit 0, YES; D2.4 diff C'..HEAD
  empty.
- DECISION: the remote `wp/REL060` (02239230) is the first cut's line and must not be force-pushed -> merge wp/REL060
  (ae05b512) into local main as **03e338ea** (merge commit; main was 17 docs-only commits ahead of origin/main
  46da5cac), F0 PASS on it (M1 50/50 ... M9 42/42), step 18 at 03e338ea YES, and push 03e338ea as branch
  `rel/v0.6.0-merge` so CI judges exactly the commit main will become. Alternative: push wp/REL060 under a new name
  and merge after. Reversible by: `git reset --hard 46da5cac`-free; main is not pushed until CI is green.
- CI at 03e338ea: ci 46254413208, Site 46254413170. On green: push main (fast-forward origin/main 46da5cac ->
  03e338ea), wait for main's push run, then the dry run.

## 2026-11-29: CI at the merge commit green; main pushed

CI at 03e338ea (branch `rel/v0.6.0-merge`): ci 46254413208 `success` (check on ubuntu-latest, ubuntu-24.04-arm,
macos-latest, windows-latest, codehealth, default-install, identity all `success`; the dispatch-only RC jobs `skipped`
as on every push), Site 46254413170 `success`. The 01:40 condition holds for this run. main pushed 46da5cac ->
a663d951 (fast-forward; after 03e338ea only docs files: LINE06_DECISIONS, LINE06_STATE, roadmap). Main's push run:
ci 46263771366, Site 46263771354. The release dry run waits for both green (memory: release waits for main CI).

## 2026-11-29: the user, on release merge pushes

The user, in chat: "Yes, for next releases push the merge commit straight to main." From 0.6.1 on, the release merge
commit goes straight to main and main's push run is its one CI check (no `rel/` branch run first). Why: at 0.6.0 the
merge commit 03e338ea ran on `rel/v0.6.0-merge` and main's run tests the same code again. Recorded in session memory
`release-merge-straight-to-main`; the rel050/line skills' merge order should say so when next edited.

## 2026-11-29: main's push run green; release dry run dispatched

Main's push run at a663d951: ci 46263771366 `success` (check on all four legs, codehealth, default-install, identity
`success`; dispatch-only jobs `skipped`), Site 46263771354 `success`. Release dry run dispatched:
`gh workflow run release.yml --ref main -f version=0.6.0 -f rc=139a20e774ee45c506a7577414f01231e12b5b42 -f
dry_run=true` -> run 46274175828 (head a663d951). On success: the same with `dry_run=false` (the user's 2026-11-29
01:40 authorization, all CI green so far).
- Dry run 46274175828 `success` (gate `success`, log line `v0.6.0 tag may be proposed: YES`; build `success`; tag,
  github-release, pypi `skipped` as a dry run). Real release dispatched (`dry_run=false`, same version and rc, origin/main
  still a663d951): run 46274734253. PyPI waits for the user's approval in the GitHub `pypi` environment.
- Release run 46274734253: gate, tag, build `success`; tag `v0.6.0` (tag object bdbbadbd) points at a663d951 (main's
  head). PyPI job `waiting` for the user's approval in the GitHub `pypi` environment; the GitHub release follows it
  (`needs: [build, pypi]`).

## 2026-11-29 0.6.0 released

- Release run 46274734253 completed success on every job (gate, tag, build, pypi after the user's approval in the
  `pypi` environment, github-release). PyPI lists 0.6.0; GitHub release v0.6.0 published (not draft, not prerelease)
  with `openflowsheet-0.6.0-py3-none-any.whl` and `openflowsheet-0.6.0.tar.gz`. `v0.6.0^{}` = a663d951.
- `rel/v0.6.0-merge` (03e338ea, an ancestor of origin/main) deleted on the remote and locally.
- RP §7.4 (0.7.0.dev0, working envelope, five G10 re-takes) runs as LINE07-REL060-after on `wp/REL060-after`; it is
  pushed with the next main push that CI must judge (the V17C3 merge), not on its own.
