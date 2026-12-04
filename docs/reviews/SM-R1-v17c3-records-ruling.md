# SM-R1: the v17-c3 campaign records against the policy-literal guards and E-X06-7 (ruling)

| | |
| --- | --- |
| Date | 2026-12-04 |
| Lane | design lane (`specifier`), LINE07 SM milestone |
| Brief | `docs/briefs/LINE07-SM-R1.md` |
| Tree judged | local `main` at `ec45a027` (gate run at `f9a5dfff`, `GATE FAIL f9a5dfff: 5 failed, 22902 passed`) |
| Status | ruling; the build lane applies it (test and test-helper edits only) and records it in the register |

## 1. Authority and scope

This ruling decides, for each of the five tests the v17-c3 records turn red and for the orchestrator's change
`f9a5dfff`, whether making it pass is a **restatement** of the check's scope or a **relaxation** (LINE07_RULES
"Stops"). It is bound by, and changes none of: ruling D15 / **R-939** and its OPT addendum
(`docs/reviews/F0-review.md`, `docs/decision-register.md`), **ADR 0078** D2.4 and **E-X06-7**, X06 decision
**WO2-1** (`docs/X06_DECISIONS.md:59`), V17C3's dry-run decision (`docs/V17C3_DECISIONS.md:92`), and F0
(`benchmarks/f0/corpus.json` is not edited). No record under `benchmarks/t07/v17/runs/` moves. No ADR or frozen
interface changes. Nothing here needs the user.

## 2. Measured facts (2026-12-04, this tree)

Every count below becomes an executable assertion in section 4.

**The literal guards.**
- Each of the three literals (`T05b-phase-contract-v2`, `homotopy_or_sequential_restart`, `newton_refined`) is carried
  by exactly 72 files under `tests/fixtures` and `benchmarks` (`*.json`, `*.yaml`): the 42 R-939 archived outputs and
  30 files `benchmarks/t07/v17/runs/v17-c3/V17-T??-?/store-export.json`. Nothing else. The other 3 c3 store exports
  (V17-T10-1..3) carry none; no other c3 file (`result.json`, `run.json`, `scores.json`, `mcp.json`, `campaign*.json`)
  carries any. `v17-c1`, `v17-c2` and `canary` carry none.
- Inside those 30 files, every occurrence of every literal (66 per literal, one in each of 66 documents) sits in an
  `artifact_documents` entry whose key matches `^(job|import)-[0-9]{6}:(bundle|rerun)/solve-policy\.json$`
  (58 `job…:bundle`, 5 `job…:rerun`, 3 `import…:bundle`). With those 66 entries removed, no literal remains.
- All 66 entries are one document, `policy_id` `T06-revision-v2`, equal as parsed JSON to the content of every one
  of the 42 R-939 archived outputs (which are themselves one distinct document). They are the same archived output of
  the same code-built policy that R-939 already exempts, embedded in a store export instead of standing alone.
- `runs/v17-c3.SHA256SUMS` lists 266 files (33 `store-export.json`); `sha256sum -c` in `runs/v17-c3/` passes, and
  the directory holds exactly 266 files.
- The restated predicate of section 3.1, simulated on this tree: per guard, 42 R-939 + 30 SM-R1 exempt, 0 offenders.

**The E-X06-7 golden.**
- `tests/fixtures/x06/change_set_golden.json`: SHA-256
  `6cdd663c15c5f1fb408f6da84c131e35e472ff9d0269c19e363a6b19c6410cc9`, written once at `30f3aac2`, 303 entries
  (78 `commit_change`, 225 `preview_change`), sources only in `runs/v17-c1` (232), `runs/v17-c2` (64) and
  `benchmarks/m06/openidaes450/runs/w27-m07-83f825d` (7).
- Reproduced independently: the test module's source scan, run with the `aa5822ac` tree's `src/` and `schemas/`
  (extracted by `git archive aa5822ac src schemas requirements.lock`, imported first on `PYTHONPATH`), yields for the
  non-c3 transcripts a list equal to the golden. Current `main` yields the same 303 for them.
- The only transcripts added since `aa5822ac` are the 33 of `runs/v17-c3`: 68 `commit_change`/`preview_change`
  inputs, 67 valid now (44 commits, 23 previews; one preview with an empty edit path is invalid now and was then).
  At `aa5822ac`, 44 of them validate and all 44 normalize to the same bytes and `request_sha256` as on `main`. The
  other 23 are commits that carry a named `branch` (`sweep` 7, `what-if-r80` 3, `sf-*` 11, `diag-*` 2): X06's own
  member, refused at `aa5822ac` (`'branch' was unexpected`). They have no pre-X06 form.
- D2.4's rule (with `d0` the request without `branch`: `head` gives `d0`'s bytes, `what-if` adds exactly
  `branch: what-if`, a recorded named branch adds exactly that branch) holds on all 370 current sources (303 + 67),
  including the 23 named-branch requests.

**The dry run.**
- `dry_run_campaign` writes under the `runs_root` argument, which the fixture sets to a temporary directory
  (`tests/test_t07_v17_c3_harness.py:268-277`); it refuses when `runs_root/<name>` exists (`harness.py:1196-1198`).
- A SHA-256 digest of every file under `benchmarks/t07/v17/runs` (799 files, 39 MB) is identical before and after
  `pytest tests/test_t07_v17_c3_harness.py -k "dry_run or a23"` (6 passed):
  `8d5b659ca9da7ec748029462ef96480d0e30b9e4afdb1ed79d909ee52ade65d8` both times.

## 3. Rulings

### 3.1 Tests 1, 2, 3 (`test_b06_no_registered_policy_names_v2`, `test_wo1_no_committed_document_names_the_new_policy_value`, `test_w18_no_committed_fixture_names_the_new_value`): **restatement**, registration-scoped, R-939's mechanism

**Reason.** R-939 settled what these guards protect: registered *input* documents; archived *outputs* of a policy built
in code are outside their scope, provided the exemption is by registration (path and SHA-256) and pinned by count. A
store export is a campaign record, an output in its entirety, and every literal in it is inside an archived
`solve-policy.json` byte-equal in content to R-939's registered ones. Exempting these 30 files by path and SHA-256,
pinned at 30 per guard, with the confinement fact asserted, is the same scope correction; exempting by location
(the `runs/` directory, a file name pattern alone, or moving the records) is D15's rejected option (2) and a relaxation.

**Exact change.**
1. `tests/f0_support.py` gains a second registration beside `is_archived_output` (module docstring: one paragraph
   citing SM-R1). Normative behaviour: `is_v17_archived_record(path)` is true iff `path` lies under
   `benchmarks/t07/v17/runs/<campaign>/` for a campaign in the tuple `V17_ARCHIVED_RECORDS = (("v17-c3", 30),)`, its
   path relative to that directory fully matches `V17-T[0-9]{2}-[0-9]/store-export\.json`, that relative path is
   listed in `runs/<campaign>.SHA256SUMS` (line format `<64 hex>  ./<relpath>`), and the file's SHA-256 equals the
   listed one. `N_V17_ARCHIVED_RECORDS = 30` (the sum of the tuple's counts). Any other file is not exempt, even if
   listed in the sums file.
2. In each of the three guards, the final two lines become:
   ```python
   # F0's registered archived outputs (R-939) and the v17 store exports of SM-R1, each by path and SHA-256.
   exempt = [path for path in carrying if is_archived_output(path) or is_v17_archived_record(path)]
   assert [path for path in carrying if path not in exempt] == []   # each guard keeps its own report form
   assert sum(map(is_archived_output, carrying)) == N_ARCHIVED_OUTPUTS
   assert sum(map(is_v17_archived_record, carrying)) == N_V17_ARCHIVED_RECORDS
   ```
   The comment "nothing else is exempt" stays true and stays. Docstrings unchanged except the comment line.
3. A new module `tests/test_sm_r1_archived_records.py` holds assertions SM-R1-A2 to A5 (section 4).

**Acceptance (build lane).** SM-R1-A1 to A5 pass; `benchmarks/f0/corpus.json` and everything under
`benchmarks/t07/v17/runs/` byte-unchanged (`git diff --quiet -- benchmarks/f0 benchmarks/t07/v17/runs`);
`scripts/corpus_identity.py --check` PASS.

### 3.2 Tests 4 and 5 (`test_every_recorded_request_normalizes_as_before`, `test_branch_head_and_an_absent_branch_give_the_same_bytes`): **restatement of scope** (test 4), **restatement plus a strengthening** (test 5)

**Reason.** E-X06-7 is defined on a golden list "generated at `main` `aa5822ac` before WO2 and committed" and asks that
it be "reproduced exactly"; WO2-1 widened its sources to the transcripts committed *then*. A request recorded after
X06 has no "before": 23 of the 67 c3 requests carry X06's own `branch` member and cannot be expressed at `aa5822ac`.
The test's "sources as they stand" therefore asserted more than E-X06-7 (that no request may ever be recorded again),
a scope defect that every future campaign would trip; scoping it to the golden's own sources is the ADR's text. D2.4
(head equals absent, a named branch is written) is a property of the current code, not of the golden, so for
requests outside the golden it is checked metamorphically against the same request without `branch`; this keeps all
67 real c3 requests, and the only recorded named-branch requests, under test.

**Exact change** (`tests/test_x06_change_set_golden.py`).
1. Module constants: `GOLDEN_SHA256 = "6cdd663c15c5f1fb408f6da84c131e35e472ff9d0269c19e363a6b19c6410cc9"`,
   `N_GOLDEN = 303`, `GOLDEN_OPERATIONS = {"commit_change": 78, "preview_change": 225}`.
2. Test 4 body:
   ```python
   assert hashlib.sha256(GOLDEN.read_bytes()).hexdigest() == GOLDEN_SHA256
   golden = _golden()
   assert len(golden) == N_GOLDEN
   assert Counter(entry["operation"] for entry in golden) == GOLDEN_OPERATIONS
   found = {entry["source"]: entry for entry in entries()}
   assert [found.get(entry["source"]) for entry in golden] == golden
   ```
3. Test 5 loop (the final three assertions on `Change(...)` stay as they are):
   ```python
   golden = {entry["source"]: entry for entry in _golden()}
   sources = [*_fixture_requests(), *_transcript_requests()]
   assert set(golden) <= {source for source, _, _ in sources}
   named = 0
   for source, _, document in sources:
       bare = {key: value for key, value in document.items() if key != "branch"}
       expected = (golden[source]["normalized"] if source in golden
                   else canonical_json(normalized(bare)).decode("utf-8"))
       assert canonical_json(normalized({**bare, "branch": "head"})).decode("utf-8") == expected
       assert normalized({**bare, "branch": "what-if"}) == {**json.loads(expected), "branch": "what-if"}
       if document.get("branch", "head") != "head":
           named += 1
           assert normalized(document) == {**json.loads(expected), "branch": document["branch"]}
   assert named > 0
   ```
4. Module docstring: the sources sentence reads "… recorded in the agent transcripts committed under `benchmarks/` at
   `aa5822ac` (303 requests). Records committed later are outside E-X06-7 (ruling SM-R1) and are checked only for
   D2.4's rule." The regeneration note adds: "Never at a later commit: the golden's SHA-256 is pinned."

**Acceptance (build lane).** SM-R1-A6 to A8 pass; the golden file is byte-unchanged (A6 pins it).

### 3.3 `f9a5dfff` (`test_a_dry_run_writes_the_33_registered_prompts`, `tests/test_t07_v17_c3_harness.py:293`): **restatement, insufficient as written; amend**

**Reason.** The old assertion (`runs/v17-c3` does not exist) was a temporal precondition, true only before the
campaign; its intent, recorded at `V17C3_DECISIONS.md:92`, is that a dry run never writes under the committed `runs/`.
Replacing a precondition by a property of the dry run is a restatement. But `f9a5dfff`'s form checks only the
location of the returned path, which the test itself chose (`runs_root=root / "dry-run"`): it cannot see a side write
into the committed tree. The faithful form compares the committed tree before and after the dry run.

**Exact change.** Keep the `f9a5dfff` line. Add a module constant `COMMITTED_RUNS: Final = harness.RUNS_ROOT`
(captured at import, before any monkeypatch), a helper `_tree_sha256(root) -> dict[str, str]` (every file under
`root`: POSIX path relative to `root` to SHA-256), a module-scoped fixture `committed_runs_before` returning
`_tree_sha256(COMMITTED_RUNS)`, request it from the `dry_run` fixture (so it is taken before the call), and add to the
test: `assert _tree_sha256(COMMITTED_RUNS) == committed_runs_before`. Update the comment to say so.

**Acceptance (build lane).** SM-R1-A9 and A10 pass.

## 4. Numbered assertions

All checks are exact: byte equality, SHA-256 equality, integer counts. No floating-point quantity enters, so there is
no roundoff floor and no tolerance; any difference is a failure. If an implementation measures a count different from
this table, stop and report: the count is not adjusted to fit (section 7).

| # | Where | Assertion | Expected | Why it is not vacuous |
| --- | --- | --- | --- | --- |
| SM-R1-A1 | each of tests 1-3 | non-exempt carrying files; R-939 exempt count; SM-R1 exempt count | `[]`; 42; 30 | without the SM-R1 term the guards fail with 30 items (measured); the pin catches an edited record (hash), a new campaign or a lost record |
| SM-R1-A2 | new module | every `runs/v17-c3/*/store-export.json` (33) satisfies `is_v17_archived_record` | 33 of 33 | the registration is live for every listed export, not only the carrying ones |
| SM-R1-A3 | new module | over the 33 exports: files with entries matching the archived-policy key pattern; total entries; split `job…:bundle` / `job…:rerun` / `import…:bundle`; each entry equals (parsed) the content of every R-939 archived output; each export with those entries removed and re-serialized contains none of the 3 literals; per literal, occurrences of `"<literal>"` in the raw bytes summed over the 33 | 30; 66; 58 / 5 / 3; true; true; 66 each | makes section 2's confinement fact executable: the exemption covers only archived outputs of the code-built policy, and the other 3 exports (T10) are present with 0 entries |
| SM-R1-A4 | new module | negative controls (copies under `tmp_path`, module paths monkeypatched as in `test_an_archived_output_with_one_changed_byte_is_not_exempt`): a copy of a carrying export is exempt; the same with one byte flipped is not; `V17-T08-1/result.json` (listed in the sums) is not; a `store-export.json` placed under `runs/v17-c2/` is not | true, false, false, false | each clause of the predicate (hash, file name, campaign) is shown to bite |
| SM-R1-A5 | new module | `V17_ARCHIVED_RECORDS == (("v17-c3", 30),)` and `N_V17_ARCHIVED_RECORDS == 30` | as stated | a later campaign enters only by a ruling that edits this line |
| SM-R1-A6 | test 4 | golden SHA-256; length; operation split | `6cdd663c…10cc9`; 303; 78 / 225 | a regeneration at any later commit (self-generated rows) fails here |
| SM-R1-A7 | test 4 | each golden entry is found now with equal `normalized` and `request_sha256` | 303 of 303 | a lost source or a moved normalization fails; c3 requests are normalized (an exception fails) but not compared to the golden |
| SM-R1-A8 | test 5 | for every current source: head equals the expectation (golden bytes for golden sources, the branch-less request's bytes otherwise); `what-if` adds exactly `branch`; a recorded named branch adds exactly that branch; golden sources are a subset of current sources; `named > 0` | holds for all (370 today); `named` is 23 today | `named > 0` guarantees the written-branch clause runs on real requests; a dropped or always-written `branch` fails |
| SM-R1-A9 | c3 harness | the committed runs tree's file-to-SHA-256 map before and after the dry run | equal (799 files today) | a dry run that writes, rewrites or deletes anything under the committed `runs/` fails, whatever path it returns |
| SM-R1-A10 | c3 harness | `_tree_sha256` on a `tmp_path` tree of two files changes when a file is added and when one byte of a file is flipped | changes both times | the A9 comparison is shown to see both kinds of write |

## 5. Alternatives considered and rejected

- **Exempt by path set and count alone** (no SHA-256): an edited record would stay exempt. Rejected for R-939 parity.
- **Register the c3 exports in `benchmarks/f0/corpus.json` `archived_outputs`**: that file is F0's registry, written by
  `corpus_identity.py --record` from the M7 index; adding campaign records would change F0's inputs and mix two
  registrations. Rejected (LINE07 "a change that would move F0").
- **Scan the stripped document instead of exempting the file**: equivalent today because the bytes are hash-pinned; the
  confinement is asserted once (A3) instead of in three guards. Rejected as more code for the same protection.
- **Move the records** (out of `benchmarks/`, or to a non-scanned extension): hiding by location, D15's rejected
  option (2); the T07 spec, the harness and `record_check` fix `runs/<campaign>/`. Rejected; no user decision needed.
- **Extend the golden at `aa5822ac` with the c3 requests**: possible for 44 of 67 (measured: they agree with `main`),
  impossible for the 23 named-branch commits, and every later campaign would need another re-take at old code. Not
  required by E-X06-7; rejected as standing practice. The 44-request agreement is recorded here as evidence only.
- **Register the c3 rows from the current code**: self-generated output presented as "as before"; a relaxation.
  Rejected.
- **Accept `f9a5dfff` as it stands**: its assertion follows from the test's own argument. Rejected in favour of A9.

## 6. What this ruling does not establish

- Nothing about the v17-c3 campaign's results, scores, P-checks or acceptance; nothing about the records' content
  beyond the literal confinement of A3 and the SHA-256 pins.
- No exemption for any later campaign (`v17-c4` or a re-take): each needs its own ruling adding one tuple entry with
  its count, as the OPT addendum did for R-939.
- No claim that the c3 requests' `request_sha256` equals what the 0.6 server stored for them at campaign time (the
  store export's `ledger` rows were not compared). A7 and A8 compare the current code with `aa5822ac`'s golden and with
  itself only.
- No claim about the command-line `--dry-run`'s default location (`<work>/dry-run`, `harness.py:1648`): only its
  refusal path is tested (`test_a21_the_command_line_refuses_with_a_nonzero_exit`). A9 covers the function the
  fixture calls.
- No change to ADR 0078's text, to R-939's 42 registered outputs, or to the golden file.

## 7. Open questions (none blocks the build lane)

1. **Standing rule for later campaigns** (*design-lane preference*, not the user's). Default: per-campaign
   registration by ruling (one tuple entry plus count). Alternative: a standing rule "every store export listed in a
   committed `runs/<c>.SHA256SUMS` whose literals are confined to R-939-equal policy documents". Revisit when the next
   campaign's records are committed.
2. **Where the record goes** (*needs nothing*). Default: one decision-register entry (next free R number) as an
   addendum to R-939 for 3.1 and a scope note on E-X06-7 for 3.2, plus one line in `docs/LINE07_DECISIONS.md`; the
   ruling file is the normative text.
3. **A measured count differs at implementation** (*needs a fact*). Default: stop, report the measured value with the
   command, and this ruling is amended by the design lane; the test is never fitted to the count.

## 8. Build-lane checklist

1. Apply 3.1, 3.2 and 3.3 as three separate commits (test and test-helper files only), each message citing SM-R1.
2. Run: `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src python -m pytest -q tests/test_t05b_literal.py
   tests/test_t06_f4_literals.py tests/test_t06_w18_literal.py tests/test_sm_r1_archived_records.py
   tests/test_f0_corpus_identity.py tests/test_x06_change_set_golden.py tests/test_t07_v17_c3_harness.py`, then the
   LINE07 surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`) and
   `scripts/corpus_identity.py --check`. All pass; F0 9/9.
3. `git diff --quiet f9a5dfff -- benchmarks/f0 benchmarks/t07/v17/runs tests/fixtures/x06` exits 0.
4. Write the register entry (section 7.2); then the held push proceeds under the existing card.
