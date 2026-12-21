# LINE07-W3-CLOSE: W3 close-out (ledger at the head, manifest `tested`, harvest, decisions, catalogue check)

Build lane, `sonnet-implementer` (registration §14 row 8). **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first; it binds you, in particular "Evidence
manifest and the harvest"). No push, no LLM session or billed call. **Never use `git stash`.** Budget **100k context,
strictly**: at 80k commit what is complete, write where you stopped under `## W3-CLOSE` in `docs/W3_DECISIONS.md`, end.
Commit named paths only, trailers `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n`; long runs through
`.claude/skills/line07/run.sh` (as `docs/briefs/LINE07-W3-WO7.md` paragraph 1 says). Never read whole logs or whole
source files (`grep -n`, `sed -n`, `tail`).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head **20dd603f** (clean; the
merge of main a4c82ef6 is e5a253b0). Registration `docs/derivations/W3-seider-vcm-registration.md`: §7 Assertions
(lines 283-311, ids `VCM.A1`..`VCM.A18`), §9 the ledger row (329-336), §14 the WO table (394-413). Build decisions:
`docs/W3_DECISIONS.md` (51 sections, 2610 lines: `grep -n '^## '` then `grep -n 'DECISION\|FINDING\|STOP'` within a
section; never read it whole). Judged history: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_DECISIONS.md` on main
(`grep -n 'W3-'`). Manifest precedent (keys and shape):
`evidence/X09/e6778f689f142a854dfb229dad9eb3f0eacb661f/manifest.json` and its rows in
`benchmarks/t08/support_envelope.yaml` (grep `evidence/X09/`); schema test `tests/test_evidence_manifests.py`.

## Facts already established (do not re-run)

W3-MM5's acceptance battery at 20dd603f's code (`docs/W3_DECISIONS.md` `## W3-MM5`, the acceptance paragraph): cite
those counts and F0 line in the manifest's `commands`. Code health `diff --base main`: 1830.30 -> 1934.20, DIFF FAIL,
W3's own rise (+103.9), none from the merge: a limitation line naming CH07 and the W3 reviewer, never a `met`.

## Task

1. **Ledger at the head.** `run.sh w3-close-e2e python scripts/slice_e2e.py --case w3-seider-vcm` (wheel built from
   HEAD; about 3 min). Expect `SUMMARY slice_e2e w3-seider-vcm PASS 2/2` and a row in
   `evidence/W3/<HEAD full sha>/ledger.jsonl` with `outcome: verified`, `replay: identical`, `a_failed: []`,
   `b_mismatch: []`. Anything else: stop and report the row; do not re-run, do not fix. Also `--case x08-decanter`
   (PASS 2/2 expected). Commit the ledger file alone.
2. **Manifest.** `evidence/W3/<20dd603f full sha>/manifest.json`, keys exactly as the precedent, `work_package: "W3"`,
   `status: "tested"` (never `reviewed`). `checks`: one entry per VCM.A1..A18, each `met` / `not met` / `moved` with the
   judging DECISION id (LINE07_DECISIONS) and the test file(s) carrying it; A18 cites the new ledger row; then the ADR
   exits W3 closed (E-F6-*, E-F5-*, Amendment 9 rows, named in the DECISIONs), same form. Ambiguous history: the
   DECISION's words in short, marked `see limitations`. `limitations`, one line each, at least: the codehealth DIFF
   FAIL above; every strict xfail in the battery (grep the tests for `xfail(` with `strict=True` in the touched suites,
   with each `reason=`'s finding id); the reviewer batch items listed under "W3 reviewer batch" in
   `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_STATE.md` (one line naming them as open for the reviewer); any
   catalogue entry with `complete: false` (step 4). `review`: `{"numerical": "pending", "process_model": "pending"}` as
   the precedent, plus a note that W3's reviewer pass follows. Hashes as the precedent computes them (find the method
   with `grep -rn environment_lock_hash scripts/ tests/test_evidence_manifests.py`).
3. **Harvest, same commit as the manifest** (RULES "Evidence manifest and the harvest"): rows in
   `benchmarks/t08/support_envelope.yaml`, `HARVEST_SIZE` in `tests/test_m07a_harvest.py` with its comment line,
   `docs/support-matrix.md` re-emitted; then `tests/test_t08_w2_support_envelope.py tests/test_m07a_harvest.py
   tests/test_evidence_manifests.py` pass. Quote old and new HARVEST_SIZE (old (137, 1380, 194)).
4. **Catalogue check.** Every refusal/notice/message code wp/W3 adds against main (`git diff main...HEAD --
   src/openflowsheet/messages/catalogue/`; and `python scripts/msg_catalogue.py` check as CI runs it) has an entry; list
   any `complete: false` in `limitations`. No catalogue prose.
5. **Decisions file.** Append `## W3-CLOSE` to `docs/W3_DECISIONS.md`: an index, one line per W3 work order in §14 and
   every split, ruling or fix order on wp/W3 (W3-S1..S4, R1..R5, HR1, F1, WO3a-R, WO3b-1..3, WO6b..d, MM..MM5, ...):
   order id, judged DECISION id in LINE07_DECISIONS, wp/W3 commit, section heading where its build DECISIONs are. Data
   only, no new rulings.

## Acceptance (judged on this alone)

- SUMMARY lines PASS 2/2 for both cases; the ledger row as in step 1, committed.
- `tests/test_evidence_manifests.py tests/test_t08_w2_support_envelope.py tests/test_m07a_harvest.py` 0 failed at the new
  head; `scripts/doc_pages.py --check`, `scripts/registry_builtin.py --check`, `tests/test_f1_builtin_identity.py`
  clean; whole-tree `ruff check .` and `ruff format --check .` clean; `python scripts/corpus_identity.py --check` PASS.
- No angle-bracket value in the manifest; VCM.A1..A18 all in `checks`; manifest counts equal W3-MM5's log.
- `git diff 20dd603f --stat` touches only `evidence/W3/`, `benchmarks/t08/support_envelope.yaml`,
  `tests/test_m07a_harvest.py`, `docs/support-matrix.md`, `docs/W3_DECISIONS.md`; tree clean.

**Report (200-300 words):** new head and commits; both SUMMARY lines; the ledger row (outcome, replay, iterations,
wall); the VCM.A tally (met / not met / moved); exits listed; limitations count; HARVEST_SIZE old -> new; anything
stopped on.
