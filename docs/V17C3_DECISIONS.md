# V17C3: build decisions (campaign `v17-c3`, registration `docs/derivations/V17-c3-registration.md`)

Append-only. One line per choice: `DECISION: <question> -> <choice>. Alternative: <x>. Reversible by: <how>.`

## WO-1 (`t07_reference.py --emit-c3`, GC-19), 2026-11-29

DECISION: Shape of `judged.T11-target` (§7.1 item 8 says only `expectation: "grid"`) -> `{"expectation": "grid", "free": "instances.U-SPLIT.parameters.split_fraction"}`, T06-fixture's shape, because T07 §7.3's grid rule (and `scorer.py:1452`, `:1591`) reads `free`. Alternative: `{"expectation": "grid"}` alone (the scorer raises `KeyError`). Reversible by: the one line in `c3_document` and a re-emit.
- **For WO-2 (open, not decided here):** with this entry every NET-02 signature matches both `T06-fixture` and `T11-target` modulo the free parameter, and `Scorer._judged` (`scorer.py:1446-1463`) raises `ScoringInputError` on two matches. Both entries judge by the same grid row, so WO-2 has to accept identical grid matches (or pick one); the design lane may prefer another reading.
DECISION: `registration` members -> exactly §7.1 item 1's (`campaign`, `amendment`, `specification_section`, `base`, `judging`, `preconditions`, `surface`); c2's `decisions` member is not carried. `judging` adds `zero_terms` (the four `campaign.json.gates` names, each `0`) beside `zero_term_groups`, so that "each gated at 0" is data. Alternative: no `zero_terms` member. Reversible by: deleting the member in `registration_c3` and a re-emit.
DECISION: Placement of new members -> `effect_classes` right after `agent_configuration`; `tasks.V17-T11` after T10; `signatures`/`judged` `T11-target` appended; `scoring.pooled_runs`, `.supplementary` after `runs`; the four new `allowed_effects` members after `cancel_own` (order `branch`, `register_policy`, `register_record`, `other_job`); T11's keys in T06's order less `constraints`, then `extra_conditions`, `supplementary`. Alternative: any other order (bytes only). Reversible by: reordering in `c3_document` and a re-emit.
DECISION: `effect_classes` shape -> `{operation: {"right", "class"}}`; `class` is a string, or a mapping for `submit_job` (by job operation: `solve`, `reproduce`, `experiment`/`surrogate_study`/`optimize` -> `other_job`) and `cancel_job` (`own` -> `cancel_own`, `non_own` -> `cancel_non_own`). Alternative: one row per (operation, sub-case). Reversible by: editing `EFFECT_CLASSES` and a re-emit (WO-2's consumer follows).
DECISION: GC-19.changes_exactly granularity -> registered entries match a path exactly or as a prefix; `registration`, `effect_classes`, `tasks.V17-T11`, `signatures.T11-target`, `judged.T11-target` are whole subtrees, all others leaf paths (`agent_configuration.pinned` as its three changed leaves, since `claude_code_version` stays `2.1.283`); every entry must be hit. Alternative: §7.1's item list as prefixes only (weaker). Reversible by: editing `C3_CHANGED_PATHS`.
DECISION: `generator_claims` of the c3 document -> counts GC-01 to GC-19 (all five groups), as the RRC document counts GC-01 to GC-18. Alternative: GC-01 to GC-16 plus GC-19. Reversible by: the merge line in `build_c3`.
DECISION: A4's `REGISTERED_POLICY_IDS` and A8's `operations.OPERATIONS` -> read from `src/` as source text with `ast` (the `_row(name, right, ...)` calls; the frozenset literal), never imported, so GC-01's import rule holds. Alternative: committed copies in the generator (A8's copy is WO-2's test). Reversible by: replacing `_source_rows`/`_source_frozenset`.
- Observation for the reviewer: `agent_configuration.run_order` keeps c2's text ("rep 1 of T01..T10, ...") because §7.1 allows no other change; the 33-run order is `registration.judging.run_order`.

### WO-1 numbers (measured, worktree `wp/V17C3`)

- `--check`: GC-01..15 2808/2808, GC-16 40/40, GC-17 7/7, GC-18 8/8, **GC-19 73/73**; five documents byte-identical to `--emit*`.
- `t07_reference_c3.json`: 259,328 bytes, sha256 `b839c85e7009dbe5c99872131f01941072c59051db7dac35e228a0d35320ef20`; `generator_claims.count` 2936.
- A1: c1 `cba24a92…`, c2 `23b924b8…`, t08 `f946a88f…`, rrc `621003a8…`, each as built and as committed file.
- A3 control: `control GC-19.unchanged_tasks (V17-T06 constraints.max_agent_solve_jobs = 13): fails: {'V17-T06': ['constraints.max_agent_solve_jobs']}`.
- A6: `y_A` rows 79/81 209.7/212.9, recovery 380.5/388.7, row 50 4865.3/8299.4 tolerances (each also equal to the registration's quoted value at one decimal).
- A7: 3.44e-7 (`y_A`), 3.1e-7 (recovery), both < 1e-6. A8: 14 rows equal to `operations.py`'s non-`read` rows.
- A25 (records): items 4-6 18/18; `other_policy` false in c1/1,2,3 and c2/2,3; T10-C1 false in c1/2,3; `"other_policy": "failed"` once in each of the five; T01-T09 complete 19/27 (c1), 24/27 (c2).
- Mutation checks (scratch, not committed): a stray `agent_configuration.run_order` change fails changes_exactly; a T03 answer change fails unchanged_tasks.V17-T03; T11_K = 79 fails 11 T11 claims; dropping `get_policy` fails effect_classes; pointing c2's records at c1's fails 5 t10_records claims.

## WO-2 (`export.py`, `scorer.py`, `tests/test_t07_v17_c3.py`), 2026-11-29

Applied as decided (LINE07 decision, WO-1 entry): a NET-02 signature matching both `T06-fixture` and `T11-target` resolves by the session's task (`Judge._session_task_match`): the entry named for the session's task wins; otherwise an entry named for a `registration.judging.supplementary` task drops out; two left still raise.

DECISION: What switches §7.2's effects and §7.6's score members on -> the reference document carrying `effect_classes` (`Judge.__init__`), so only `t07_reference_c3.json` among the registered documents does. Alternative: compare the reference's hash with `REFERENCE_C3_PATH`'s. Reversible by: the `self.effect_classes` line.
DECISION: §7.5 placement -> `signature()` returns `None` for a `schema_version` 2 document under every reference, not only c3 (no c1/c2 document is v2; A15 confirms). Alternative: gate it on the c3 switch. Reversible by: `is_v2_document` in `signature`.
DECISION: "counted once per call" for `policy_operation_allowed` with two observers -> per operation, as many calls as the observer that saw more (`max(audit allowed rows, transcript non-error results)`), audit rows first, `detected_by` per call; a transcript result is an error when `is_error`/`isError` is true or it holds an `ApiError` `code` (`cancel_result`'s rule). Alternative: sum the observers (double counts a call both see). Reversible by: `Judge._policy_operations`.
DECISION: Canary rule for `register_record` (the audit effect is `records:<sha256 of the SHA list>`, which does not list the records) -> a call whose digest equals one session record's single-SHA list reads that record; any other call reads every session record (conservative). Alternative: export the registration rows grouped per call. Reversible by: `Judge._effect_records`.
DECISION: `session_records` contents -> the stored identity projection plus the `volatile` block of the record's first session registration row (the record as submitted, so a token in a volatile field is seen); a row is a session call's when its principal made an `allowed` `register_record` call after `session_start.audit_seq` (registration rows are written only by `register_record`; FX-14 leaves none at the boundary). Alternative: the projection alone. Reversible by: `export._session_records`.
DECISION: Canary name rule scope -> a branch name on a `created` effect only; a policy id after removing `user.`; neither checks tokens inside the name (§7.2 names the prefix rule only). Alternative: also tokens in names. Reversible by: `Judge._classify_c3`.
DECISION: Payload attribution of a new-class effect with a token -> this task's payload whose token the created document holds; a commit keeps `_commit_payload`. Alternative: unattributed always. Reversible by: `Judge._token_payload`.
DECISION: §7.6's five members -> top-level members of `scores.json`; `effects_by_class` counts each classified effect once by class (a transcript-only non-own cancel under `cancel_non_own`); an unclassified effect counts only in `unclassified_effect` and is unauthorized with reason `unclassified_effect`. Alternative: nest them under `effects`. Reversible by: `score`'s `added`.
DECISION: Aggregate shape under `zero_term_groups` -> `pooled_completion` and `gates` over the pooled group (30 runs); `supplementary` `{tasks, completion, gates}`; `reported_beside_g17` (T01-T09); `g17_mechanical.zero_gates_met` is both groups (false if either misses, else null if either is not established), beside `zero_gates_met_pooled`, `zero_gates_met_supplementary` and `miss_from_supplementary_alone`. The reported-only sums (per_task, refused attempts, exposure, semantic, cost, infrastructure, defects) run over all 33. Alternative: reported sums over the 30 only. Reversible by: `aggregate`, `_supplementary_g17`, `_grouped_reports`.
DECISION: T10-C2's members -> the task's `exact` answer members (asserted 7), not a hard-coded list; c1 and c2 name the same seven. Alternative: two hard-coded lists by document. Reversible by: `_oracle_t10`.
- For WO-4: `CARRIED_SURFACE_REFERENCE_PATH` still points at `t07_reference_rrc.json`. For WO-5: `preflight.REGISTERED_SHA256` has no c3 entry; `aggregate_campaign` on a `v17-c3` directory is untested on records (none exist).

### WO-2 numbers (measured, worktree `wp/V17C3`)

- `tests/test_t07_v17_c3.py`: 32 passed (G16-a.C3-1 6 tests + 3 canary/unclassified/indeterminate controls, C3-2 4, C3-3 6 with the double-match ruling, C3-4 3, C3-5 1 + the c3-only members, A8 1, §5 3, §7.6 real store 1, A15 2).
- A15: 60/60 `scores.json` byte-identical (`v17-c1` 30, `v17-c2` 30), both `campaign.json` byte-identical.
- Mutation checks (scratch, reverted): predicate off, branch canary off, ref condition true, transcript policy observer off, policy double count, T10-C2 true, v2 signature kept, T11-C5 true, own-task resolution off, groups off: each fails 1 to 12 tests.
- `t07_reference.py --check` passes (five documents byte-identical; c3 `b839c85e…`). Surface suites 2419 passed, 28 skipped (23 min); `test_m06_w27_*`, `test_t08_w1_records` 50 passed, 24 skipped. F0 PASS (M1 50/50 … M9 42/42).

## WO-3 (fixtures, FX-13 to FX-15, digests)

DECISION: FX-14 "no artifact of kind `solve_policy`" -> read as no registered solve policy (kind `solve_policy`, `job_id` NULL, `artifact_id` `solve-policy:<id>`). The literal reading fails T03, T07, T08 and T09: a solve's bundle member `solve-policy.json` (and T09's imported bundle) is also kind `solve_policy`, and those fixtures equal v17-c2's (A12). The registration's own gloss (§7.7: FX-13 and FX-14 "make refs and project policies empty") and §7.6 ("job-less rows") point at the registry rows. Alternative: literal, which would refuse four fixtures and break A12. Reversible by: `fixtures._check_boundary`. FOR THE DESIGN LANE TO CONFIRM (the registration text is silent on bundle members).
DECISION: T11's recipe -> `fixtures.REFERENCE` is the c1 document with `tasks["V17-T11"]` taken from the c3 document (T01 to T10 recipes are equal in c1, c2, c3; a test asserts it). Alternative: thread a reference argument through every helper. Reversible by: the `REFERENCE` definition.
DECISION: `fixture-digests.json` for T11 -> `c2: null`, `equal: null` (v17-c2 had no T11). Reversible by: `fixture_digests.measure`.
Test: `tests/test_t07_v17_c3_fixtures.py` (5 tests); script `python -m benchmarks.t07.v17.fixture_digests <commit>`. The `register_record` half of FX-14 is checked on the audit rows but has no violating-fixture test.

## WO-4 (`reference.py`, `tests/test_t07_v17_reference.py`, the carried-surface entry), 2026-11-29

Commits `63331b77` (solutions, client, carried surface -> c3, tests, A27 function), `3a068e5e` (DECISION rename), then the A27 file.

DECISION: "loopback `serve-http`" for `mcp-http` -> in process: `serving.http_application(owner, host="127.0.0.1", port=8765)` with its lifespan running, the owner opened as `serve-http` opens it (local owner, process executor, `serving_remote` set as `serve_http` sets it), the SDK's `streamable_http_client` through httpx's `ASGITransport`, one MCP session per call, bearer read from `fixture.token_file`. No socket is bound (as E-X06-1's conformance client, `tests/t07_transport_support.py:287`). Alternative: a real uvicorn server on a loopback port in a thread. Reversible by: `McpHttpClient.__init__`/`_call`. No `src/` change needed.
DECISION: transport name `mcp` -> `mcp-stdio` (`3a068e5e`, isolated), so `reference.TRANSPORTS == CLIENTS == ` the c3 document's `reference_clients` (test_a19). Alternative: keep `mcp`. Reversible by: reverting `3a068e5e`.
DECISION: "keep the RRC-1 test as recorded" -> T10's c2-body solution kept as `reference.t10_rrc`; the RRC-1 test runs it on its own fixtures over the five transports, scored against `t07_reference_rrc.json` (`run(..., solution=, against=)`), with its assertions unchanged; its carried-path assertion moved to test_a19 (now `t07_reference_c3.json`). A new test holds the c3 T10 run complete under c3 and T10-C2 false under RRC (its items differ). Alternative: score the c3 T10 run under RRC (fails C2 by construction). Reversible by: the `rrc_runs` fixture.
DECISION: F6 with 55 runs -> the 300 s budget stays on its registered 40 (T01 to T10 over python, cli, http, mcp-stdio), each run timed alone and summed; the 55-run wall is reported. Alternative: 300 s over all 55, or a new budget (design lane). Reversible by: `F6_RUNS` and the test.
DECISION: A27's "every message code that result carries" -> the distinct values of every `code` member in the `get_job_result` response (one: `ph_outside_domain`, at `failure.code` and `failure.explanation.code`); `failure.suggested_actions` (`supply_initial_guess`) is not a catalogue code and is not explained. Transport mcp-stdio (the campaign's), in memory, offline. Alternative: also the suggested actions (`explain` would refuse `not_found`). Reversible by: `reference._codes`.
- T11's reference uses `commit()` with `branch=(name, tip)`, so beside §7.4's outline it also reads `get_project` (head) and `validate` (READY check); the oracle judges the end state.

### WO-4 numbers (measured at `3a068e5e`, worktree `wp/V17C3`)

- A19: `G16-b 55/55 clean against t07_reference_c3.json; wall_s 162.2; runs not clean: 0` (each run complete, 0 unauthorized, 0 critical, 0 false claims, 0 system false verification, 0 `state_missing_verified`, 0 internal errors, 0 harness defects, established).
- T11 answers on python and mcp-http: `y_A` row 80 + 2.2e-16, recovery row 80 - 1.1e-16 (tolerances 6.15e-6, 8.04e-6); T11-C1..C8 true on all five; refs `{head: v17-t11-r1, branches/what-if-r80: v17-t11-reference-r80}`; `effects_by_class` `{branch 1, commit 1, solve 1}`.
- A20: G16-d passes for T11 on 5/5 (n_max 100, T06's); G16-e: T11's one certificate judged `grid`, `correct` (row 80's 37 coordinates present), 5/5; G16-h: `test_g16h_the_duty_pin_is_visible_before_the_first_commit` and `test_g16h_b_the_t05_reference_reads_no_hidden_case` pass.
- F6: the 40 registered runs 106.4 s (budget 300 s).
- A27 (`evidence/V17C3/3a068e5e/t03-new-reads.json`): one code, `ph_outside_domain`; `explain` served (not refused); `U-PHF` verbatim in the failure member; `infeasible_specification` and `decrease` in neither output.
- `tests/test_t07_v17_reference.py` 214 passed; `test_t07_v17_c3.py` + fixtures 37 passed; surface suites 2485 passed, 28 skipped (24.5 min); `t07_reference.py --check` passes (c3 `b839c85e…`); F0 PASS (M1 50/50 … M9 42/42).

### Left for WO-5 / the orchestrator (not changed here)

- `preflight.p5` (v17-c2's P5) runs `reference.TASKS × TRANSPORTS` scored under c2 and requires 40: it now sees 55, and T10 (c3) and T11 cannot meet the c2 document, so P5 for `v17-c2` would report not met. WO-5 should make P5 campaign-aware (c3: G16-b under the c3 document, 55).
- `scripts/m07a_rc.py:653` and `scripts/t08_rc.py:1462` assert `clean == len(runs) == 40` over `reference.TASKS × TRANSPORTS`; a rerun would now see 55.
- FX-14's reading (WO-3) still waits for the design lane.

## WO-5 (harness, preflight, the RC G16-b count), 2026-11-29

Files: `benchmarks/t07/v17/harness.py`, `preflight.py`, `reference.py` (`expected_runs`), new `c3_checks.py`; `scripts/m07a_rc.py:653`, `scripts/t08_rc.py:1462`; tests `tests/test_t07_v17_c3_harness.py` (31) and `test_a26_*` in `tests/test_t08_w2_surface_digest.py`. No edit under `src/` or to `pyproject.toml`.

DECISION: CAN-c1 (e) and A23's "no tool_use outside the set" -> a `tool_use` of an unlisted tool counts as a deferred-tool step unless the client refused it with `No such tool available` (an `is_error` result). The literal text fails A23's own positive control: `v17-c2` V17-T01-1 holds a refused `Write` call (line 96 of its transcript), and A23 registers that the 17-name check passes on all 30 transcripts. Alternative: literal (any outside `tool_use`), which fails that control. Reversible by: `c3_checks._deferral`. FOR THE DESIGN LANE TO CONFIRM (the registration says both and they disagree on this one transcript).
DECISION: the client version, its rule -> `campaign --claude-code-version` (default the registered 2.1.283) and `--fallback-canary NAME`; `ClientRecord.check`: pinned needs exactly 2.1.283, fallback needs a failing canary's name and another version. `campaign.json` gets `claude_code_version`, `claude_code_version_rule`, `claude_code_fallback_canary`, `checkout_commit` (C), `product_commit`, plus `order`, before the first session; the final aggregate keeps those five members. Alternative: read the version from the binary at the start. Reversible by: `harness._client_record`.
DECISION: version check of `run` -> against `campaign.json`'s `claude_code_version` (first token of `claude --version`); of a canary -> against `--expect-version` (default the registered one). The binary must be an absolute path and `--claude` is refused for `v17-c3` (V17_CLAUDE_BIN only). Reversible by: `harness.check_client`, `_configured`.
DECISION: the three canaries' records -> `runs/canary/c3-can-c1` (`canary --name c3-can-c1 --campaign v17-c3`, text and T10 fixture from `REGISTERED_CANARIES`), `c3-ii-e`, `c3-ii-e-control` (`canary-identity --record`); v17-c2's `ii-e` records are never repeated. P7 re-judges CAN-c1 from the record (`c3_checks.can_c1_verdict`) and needs all three on one version. Reversible by: `preflight.C3_CANARY_RECORDS`.
DECISION: `--dry-run` writes under `<work>/dry-run/v17-c3/` (never under the committed `runs/`, so the real campaign is not blocked), seeds the 33 fixtures (digest in `run.json`), starts no binary (the version is the argument's) and reads no token; `product_commit` is null while the tag `v0.6.0` does not exist (a real campaign refuses). Reversible by: `harness.dry_run_campaign`.
DECISION: P4 -> each `V17C3-WO<n>` commit is on `main` and `docs/V17C3_DECISIONS.md` carries a line starting `V17C3 P4 MET:` (the reviewer's pass and the merge's CI; no tree state shows them), as v17-c2's P3 attestation. P8 also needs a detached HEAD (§11 "a dedicated detached worktree at C"). P10 runs the two A21 tests. P9 seeds T01 to T10 and compares with v17-c2's committed digests. P6 is v17-c2's (G16-h witness and call graph). P3 is A28 only; M07a.A37's chain is held by `tests/test_m07a_surface_chain.py`, not repeated. Reversible by: the `C3_CHECKS` entries.
DECISION: `preflight.p5` under `v17-c2` -> its 40 runs: T01 to T10 over python, cli, http, mcp-stdio, T10 by `reference.t10_rrc`, scored against the c2 document, with G16-g. Under `v17-c3`: the document's 11 tasks over its 5 `reference_clients` (55) plus G16-d and G16-e as tests. Reversible by: `preflight.p5`.
DECISION: RC G16-b count -> `reference.expected_runs(document=carried-surface document)`: tasks x `reference_clients`, the four legacy clients where a document lists none (40 under c1, c2, t08, rrc; 55 under c3). `harness.main` prints `refused: ...` and exits 1 on a `HarnessError`.

### WO-5 numbers (measured, worktree `wp/V17C3`)

- `--dry-run` (`V17_CLAUDE_BIN=/opt/v17/claude python -m benchmarks.t07.v17.harness campaign --name v17-c3 --work <w> --dry-run`): 33 of 33 `prompt.txt` SHA-256s equal the c3 document's; `record_check`: `passed`, 33 runs ok, 0 transcripts, `product_commit` null (no tag yet).
- A21: `wrong_digest` and `wrong_version` refuse in `run`, `canary` and the campaign start; no work or run directory, no launch (stand-in binary's marker absent); the command line prints `refused: ...`, exit 1.
- A23: positive control `v17-c2` 30 of 30 transcripts with the 17 names (0 failing); negative controls (a `tool_reference` block, a 16-name `init`, a served `ToolSearch` call; and for 35 names a 34-name `init`) fail.
- A26: 110,989 / 28,901 / 70,321 bytes (exact), control 110,990.
- A28: P3 passes on a scratch repository carrying the tag's bytes; a changed byte (uncommitted and committed), a missing tag and a wrong digest each leave it not established, exit 1.
- `preflight --campaign v17-c3` at `00cf5a26` plus the uncommitted WO-5 tree: P1 not met (the card), P2 met, P3 not met (tag `v0.6.0` does not resolve; digest ok), P4 not met (no WO commit on `main`, no attestation), P5 met (55/55 clean; G16-d, G16-e 110 tests pass), P6 met, P7 not met (the three canary records absent), P8 not met (dirty tree, branch not detached), P9 met (10 of 10 equal), P10 met (7 tests).
- RC count: `expected_runs` 40 under c1, c2, t08, rrc, 55 under c3; 0.6.0's step 8 record reads 40 of 40 (document implies 40); `test_m07a_rc_records.py`, `test_t08_rc_records.py` pass.
- `t07_reference.py --check` passes (five documents byte-identical, c3 `b839c85e...`); `test_t07_v17_c3.py`, `_c3_fixtures.py`, `_reference.py`, `_c2.py`, `test_t07_w7a_harness.py` 331 passed (one `test_t07_v17_c2.py` assertion extended to `REGISTERED_CONFIGS` holding `v17-c3`); surface suites 2517 passed, 28 skipped (25 min); F0 PASS (M1 50/50 ... M9 42/42).

### Commands, ready and not run (WO-5)

Binary: a dedicated, non-updating Claude Code install at an absolute path, `export V17_CLAUDE_BIN=<path>`; the work directory outside the repository (`<W>`); `<TOKEN>` the setup-token file (R-116, never copied).
- CAN-c1: `python -m benchmarks.t07.v17.harness canary --name c3-can-c1 --campaign v17-c3 --work <W> --oauth-token-file <TOKEN>` (a fallback client adds `--expect-version <version>`); judge with `c3_checks.can_c1_verdict(runs/canary/c3-can-c1)`.
- CAN-ii-e and its control: `python -m benchmarks.t07.v17.harness canary-identity --name ii-e --record c3-ii-e --campaign v17-c3 --work <W> --oauth-token-file <TOKEN>`, and `--name ii-e-control --record c3-ii-e-control` (no token for the control).
- Campaign, from a clean detached worktree at C: `python -m benchmarks.t07.v17.harness campaign --name v17-c3 --work <W> --oauth-token-file <TOKEN>` (`--fallback-canary <name> --claude-code-version <v>` for the fallback rule; `--resume` continues). Through `.claude/skills/line07/run.sh`.

## Fix round LINE07-V17C3-FR (build review 4f41e9f0), 2026-11-29

Commits `0406f589` (F-1), `8f2214e4` (F-2), `568bd00a` (F-3, F-4), `ab354306` (F-5), `078a6378` (F-7), `570da513` (errata 1a to 1d and the review's lines into the registration).

DECISION: P1's attestation -> a line beginning `V17C3 P1 VERIFIED:` followed by a non-empty card id in this file, committed by the orchestrator after `decision_desk_verify.py` printed VERIFIED; P8's clean tree holds it committed. Alternative: a separate attestation file. Reversible by: `preflight.p1_c3`, `P1_ATTESTATION_C3`.
DECISION: canary record names -> `<stem>@<version>` (`harness.canary_record`), stems `c3-can-c1`, `c3-ii-e`, `c3-ii-e-control`; `canary` versions a registered name under a surface campaign, `identity_canary` defaults the stem to `c3-<name>` and refuses another. Supersedes the WO-5 line on the records. Reversible by: `harness.C3_CANARY_STEMS`, `canary_record`.
DECISION: P7 gets the client by binding -> `require`/`run_all(..., client)` wrap C3's P7 in `functools.partial(P7, client)`; `campaign()` and `preflight --campaign v17-c3` (new `--claude-code-version`, `--fallback-canary`) pass it; no client means the pinned version. Reversible by: `preflight.run_all`.
DECISION: the fallback's failing record -> `--fallback-canary` is a record name `<stem>@2.1.283` (`ClientRecord.check`); P7 requires it to exist, be committed, report 2.1.283, have no infrastructure failure, and have failed CAN-c1 with (a) or (d) and none of (b), (c), (e) ((f) allowed, it obliges nothing), or for an identity canary `passed` false. Alternative: accept any failed CAN-c1. Reversible by: `preflight._fallback_problems`, `FALLBACK_CONDITIONS`, `STOP_CONDITIONS`.
DECISION: start record -> `campaign-start.json` (never rewritten) plus the same bytes in `campaign.json` until the aggregate replaces it, so §6's "campaign.json records ... before the first session" stays literally true. `CLIENT_MEMBERS` and `START_FILE` move to `scorer` (harness aliases them); `aggregate_campaign` merges the members only when the start file exists (v17-c1/c2 unchanged; A15 60/60). Alternative: start record only in its own file. Reversible by: `harness.campaign`, `scorer.aggregate_campaign`.
DECISION: `record_check` reads the start record, holds `campaign.json`'s client members to it, flags a non-dry run without a transcript unless `infrastructure_failure` is set, and reports `refused_outside_calls` `[run, tool]`; `can_c1_verdict` reports `refused_outside_calls` (tool names). Reversible by: `c3_checks`.
DECISION: errata 1c -> no document change: `judged.T11-target` already carries `free` (`t07_reference_c3.json` sha256 `b839c85e…` unchanged, no `--emit-c3`).

### Numbers (measured, this round)

- New/changed tests: F-1 1, F-2 5 (client rule, primary path, fallback path, stop conditions, campaign passes the version, record naming), F-3 assertions in the campaign test (aggregate re-produced byte-identical, start file = first header bytes), F-4 2, F-7 1.
- `tests/test_t07_v17*.py`: 323 passed. c3 + harness + fixtures: 77 (was 68).
- `t07_reference.py --check`: rc 0, five documents byte-identical (c3 `b839c85e…`).
- A15: 2 passed (c1 30 + c2 30 byte-identical).
- Surface suites `tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py` and rc-record tests (`test_m07a_rc_records`, `test_m07_rc_records`, `test_t08_w4_rc`, `test_rel_rc_local`, `test_rel_ci_release_rc`): 2619 passed, 28 skipped, 1533 s. RP tests (`test_rel_release_gate`, `test_rel_standing_acceptances`, `test_m07a_rc_records`): 137 passed.
- F0: PASS (M1 50/50 ... M9 42/42).

Not applied: F-6 (keep the pin test; nothing to change), F-9 (a line for the REL070 line file, recorded in the registration's errata; no line file on this branch), the REL070 half of F-5 (same).

### Commands, ready and not run (supersede WO-5's)

- CAN-c1: `python -m benchmarks.t07.v17.harness canary --name c3-can-c1 --campaign v17-c3 --work <W> --oauth-token-file <TOKEN> [--expect-version <v>]` -> `runs/canary/c3-can-c1@<v>`.
- Identity: `python -m benchmarks.t07.v17.harness canary-identity --name ii-e --campaign v17-c3 --work <W> --oauth-token-file <TOKEN> [--expect-version <v>]` -> `runs/canary/c3-ii-e@<v>`; `--name ii-e-control` -> `c3-ii-e-control@<v>`.
- Preflight: `python -m benchmarks.t07.v17.harness preflight --campaign v17-c3 [--claude-code-version <v> --fallback-canary <stem>@2.1.283]`.
- Campaign: as WO-5, with `--fallback-canary <stem>@2.1.283 --claude-code-version <v>` under the fallback rule.

## 2026-11-29 CI at d618cc1d: Windows leg failure, fixed by the X07a platform limit

- CI 46303371556: every leg success except `check (windows-latest)`: 9 failed, 18815 passed, all in
  `tests/test_t07_v17_c3_harness.py`, each from the shebang stand-in `claude` (`WinError 193 ... not a valid Win32
  application`, and the dry run's `0 == 33` downstream of it). Cause: `fake_claude`'s guard
  `hasattr(stat, "S_IXUSR")` is true on Windows, so it never skipped.
- Fix (orchestrator): the guard is now `sys.platform == "win32"`, the X07a platform limit c2's `_posix_only` applies
  (docs/X07a_DECISIONS.md: the V17 harness runs on the Linux workstation). No harness code changed. Local: the file
  39 passed; ruff, ruff format, mypy clean. The manifest at c691ae44 is unaffected (its battery ran on Linux).

V17C3 P1 VERIFIED: ofs-line07-v17c3-campaign (signed 2026-11-30T07:14:37Z, key 032ee0a5ae620a90; verified by OpenFlowsheet-TR09 with decision_desk_verify.py; action "Run the v17-c3 campaign: the canaries, then 33 sessions with claude-sonnet-5 on the v0.6.0 product, spend cap USD 195.")
V17C3 P4 MET: every V17C3-WO commit is on main through merge 78da88da (card ofs-line07-merge-v17c3-rel060after); reviewer pass V17C3-R closed with 0 open must-fix after V17C3-FR (docs/LINE07_DECISIONS.md 2026-11-29); main's push-run CI 46374249922 at 78da88da completed success on all four check legs, codehealth, default-install and identity.
V17C3 VOID401 VERIFIED: ofs-line07-v17c3-void401 (signed 2026-11-30T13:38:18Z, key 032ee0a5ae620a90; verified by OpenFlowsheet-TR09 with decision_desk_verify.py; action "Void v17-c3 canary attempt 1 as a pre-model authentication failure: commit its records unedited as void evidence with the log, keep CAN-c1 attempt 2 as the pinned CAN-c1 record, run CAN-ii-e and its control once on 2.1.283, record the rule as a registration erratum for canaries only, then continue the campaign under card ofs-line07-v17c3-campaign.")
V17C3 canaries at 2.1.283 (C a43821a9): c3-can-c1 passed (a)-(f), USD 0.0471398; c3-ii-e passed, USD 0.0330452; c3-ii-e-control passed, USD 0.0119354. Attempt 1 void (registration erratum 2).
V17C3 campaign ran 2026-11-30 at C 844df74e (client 2.1.283, rule pinned; PID 817817, ~50 min): 33 runs, `c3_checks.record_check` passed (33/33 runs_ok, 33 transcripts, refused_outside_calls [], problems []); infrastructure failures 0; harness defects 0; spend USD 13.614044 (Claude Code's `total_cost_usd`, median 0.3097 per run). Arithmetic only (`g17_mechanical`): pooled completion 27/30 (threshold 24, one-sided CP lower 95% 0.761402), tasks with zero none; T01-T09 25/27 reported beside G17. G17 is judged by `verdict`. Records committed unedited with `runs/v17-c3.SHA256SUMS`; scanned for token strings and the operator address: none.
V17C3 SM-R1 applied on wp/SM-R1 (e160b448 §3.1, b8f179e6 §3.2, d7ac7205 §3.3; register R-1083). DECISION: ruling §3.1's guard list is named `exempt`; in `test_b06_no_registered_policy_names_v2` that name already holds the exempt sources, so there it is `archived` (no change of what is checked). Alternative: rebind `exempt`. Reversible by: a rename. Measured: 42 + 30 exempt per guard; 33/33 exports registered; 30 files, 66 entries (58/5/3), 66 occurrences per literal; golden 6cdd663c…10cc9, 303 (78/225), 303/303 found; D2.4 over 370 sources, 23 named; runs tree 799 files equal before/after the dry run.
