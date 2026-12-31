# REL080 decisions and findings (append-only; grep it)

Release 0.8.0. Branch `wp/REL080`. Line file `release/lines/0.8.json`, its note `docs/briefs/REL080-line-0.8.md`.

## REL080-K3 (2026-12-31): K3 = `614eecf6fb3da96cb621540f7c6e3b764af61797`

- **Steps** (brief `docs/briefs/REL080-K3.md`, from 0c5755d22): `bb334fc31` harvest; `c213ee8a7` released message codes; `cf2091d45`
  CHANGELOG; `614eecf6f` version and envelope. Item 4 has no commit, because no inventory is stale. So K3 is `614eecf6f`.
- **Harvest.** REL071's manifest has 3 limitations and 0 non-pass checks, all classed P in the form of REL070's rows. `HARVEST_SIZE`
  (161, 1556, 212) -> (162, 1559, 212), measured; matrix 1768 -> 1771 items, 105 -> 106 manifests, P 1253 -> 1256; `--check` 0 problems.
- **DECISION K3-1 (`c213ee8a7`).** The brief does not name the freeze of the released message codes; the notes draft lists it as open. ->
  `msg_catalogue.py freeze` run before K3: 77 codes added, 615 of 615. The file is under `src/`, so after K3 it would need a new candidate; at 0.7.0
  it was forgotten (REL070 H-A-F1). A listed code is only deprecated, not removed or renamed. Alternative: leave it at 538 and say so in the
  notes. Reversible by that commit, which needs a new K3.
- **DECISION K3-2.** The CHANGELOG entry is the draft without its evidence comments, which stay in the draft (no earlier entry has any). The points of
  "Unreleased" are in the entry, so that section is now empty. Alternative: keep the comments. Reversible by one file outside D2.4.
- **DECISION K3-3.** Three `PENDING` stay in the entry for what only the candidate decides: release candidate, verdicts and date; V17; the gate
  table. The other five are filled: the reactor job (run 52908924634 at `af57e4089`, three legs `success`) and four digests, equal before and after the
  version: served `f47762139e9d…` (c_33 the last of 33 links, 35 chain rows hold), catalogue `cb38f58dbbfa…`, registry `749e29c1c4b4…`,
  compiler `70343f4aaf71…`.
- **DECISION K3-4 (README).** The claims paragraph now names what is judged on Windows and macOS and the limits of the 0.8 phrases; the row gains
  "New in 0.8.0" from the notes. Alternative: change the numbers only, which leaves "no kinetic reactor", now false.
- `RELEASED` is unchanged: it already holds 0.7.1, and 0.8.0 enters after the tag. The two digests of R-1135 pass with their pins unchanged.
  `tests/test_x07b_environments.py:406` keeps `0.8.0.dev0`: it sets a development version on purpose.
- **Inventories, in a clean detached worktree at K3.** `m03_ipopt_inventory.py --check` (NLP-1 and trsp-exe, G1 to G6 PASS each) and
  `environment_inventory.py --env --check` (179 loaded libraries) reproduce the committed records; `environments verify` says "as locked". No
  re-take. The records of Linux aarch64, macOS arm64 and Windows x86-64 pass `--check --recorded`, which judges the record against the packaged locks and does not
  build the environment. The CI job `environments` (item `X07B-ENV`) makes them again at C; until then a stale loaded library there is not excluded.
- **A-18 part (3).** Files of the scopes M02 N1 (`adapters/`, all of it), M03 N1 and the licences that differ from `a572b1d0e`: none.
- **Preconditions at K3.** P1 49 of 49 packages; P2 holds since 0.4.0 (not measured again); P3 49 of 49 ADRs, `adr_problems` empty (control: without
  ADR 0066 it reports it); P4 `RP.L01-L11: PASS`; P5 the defaults of RP 15 stand (not measured); P6 `ref-x86-64`. `evidence/REL080/` has no file.
- **Lapses at K3 against the line note, section 5.** As predicted: Claim set and X31 (c) stand; V14 (b) and M02 N1 lapse; M03 N1 and the licences
  cannot be evaluated (`scripts/build-m03-ipopt-env.sh`, `lca-pip.lock` gone). One differs in form: `V17 carry` reads "unsupported", because
  `rc/records.json` exists only after the RC job; the predicted lapse (21 links to 33) shows at C.
- **Static.** ruff check and format clean, mypy clean (718 files), node 105 pass, 0 fail; registry 129 descriptors, catalogue 615 entries,
  `doc_pages`, `coverage_matrix` (240 triples), support matrix: all clean.
- **Wheel at K3:** `wheel_data_check.py` PASS in its five modes: plain, `--f1-f3`, `--f2`, `--x17`, `--l08` with its controls.
- **`prepush.py` at K3:** 15 PASS, 0 FAIL, 1 UNMET of 16. In the UNMET step 115 generator checks pass, 0 fail, 9 had no prerequisite: the two inventories run
  above by hand, and seven **not checked here**: `c2_openidaes450_facts_v2`, `m06_w27_facts`, `m06_w27_acquire` (archive), `s05_crosscheck` (iapws),
  `s10_records_vetting`, `x13_records_vetting` (Cantera), `x17_oracle` (chemicals).
- **nlp tier at K3** (step 14's commands of `release_rc_local.py`, `env -i`): 221 passed, 5 failed; the M05 and M03 modules with every mark: 714 passed, 5
  failed (the same), 2 skipped; the trust-region study's REAL record `REPLAY PASS REAL differences=0`; the fixtures' comparison `recorded class`.
  The 5 are `test_m05_g10_replay.py::test_g10_in_process_replay`, first error lines "G10 TR-E2: 107 differences", "TR-E2-FAR: 185", "TR-E2-FD: 107",
  "LOOP-R: 147", "LOOP-S: 105": records at `0.8.0.dev0` that J re-takes. Control: with only `openflowsheet.__version__` set to `0.8.0.dev0` by a scratch
  plugin, 5 passed.
- **Tests per commit.** At `bb334fc31` the K3 set, 112 files: 4937 passed, 73 skipped, 0 failed. At `614eecf6f` before the commit, eight files on the version and the pins:
  520 passed, 10 skipped. `c213ee8a7` and `cf2091d45` had no test run of their own; the full suite at K3 covers them.
- **Full suite at K3, once**, clean detached worktree (clean and unmoved after), `wide.sh rel080-full tests`, 943 files, 2 parts: **1 failed, 29624 passed, 123
  skipped, 239 deselected, 30 xfailed**, 9671 s and 11948 s. F0 PASS beside it (M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42).
- **STOP, for the orchestrator (RP 12; the brief: a failure that is not a record J re-takes).** `tests/test_t07_conformance.py::test_the_budget_of_the_scenario_runs`:
  "assert 200.16 <= 120.0" s wall for the six scenario runs (cli 46.4, http 23.7, mcp 19.4, mcp-http 18.4, the other two cut off in the message). No other test of the file failed. Expectation not edited.
  - It is no slowdown of the code: the file alone, alternating, K3 50.3 and 56.9 s, base 0c5755d22 52.9 and 56.4 s. It passed at `bb334fc31` in the K3 set.
  - **The cause is not established.** Two guesses were tried and neither gave the slow run: K3 in a 3-core job beside F0 and a second test process, 55.3 s
    (6 throttled periods); the first eight files of its shard in the same process and order, 50.1 s (680 passed). In the failing run it ran 07:12 to 07:16
    CET, after F0 (ended 06:53), beside the other shard, `prepush.py` and until 07:13 a one-core job of another session. The load then was not recorded.
  - Precedent: RULE CH07-VR-RULE-1 (`docs/CH07_DECISIONS.md`) takes this test as a wall-budget test when a comparison of base and head shows no slowdown. **Proposed:** apply it and
    keep K3; CI judges the test again at C. Alternative: one more full suite at K3 on a quiet host (about 3.3 h). Not chosen here.
- No G10 record fails in the default suite; the five fail in the nlp tier only (above).
- Not done: J, C, the RC job, any push, merge, tag or dispatch. The run worktrees are removed.
