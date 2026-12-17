# LINE07-POLE0-close: one branch for POL and E0 (merge main and wp/POL into wp/E0, two manifests `tested`, harvest)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first; it binds you; note the "Evidence manifest
and the harvest" and "Fast lane" rules). No push. **Never use `git stash`.** Budget about 120k context. Commit named
paths only, trailers `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n`. Long runs: log to a file, read the summary.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/e0`, branch `wp/E0`, head ec107bab (clean). wp/E0
was built on wp/STAB1F dafaaa97; the orchestrator launches you only after wp/STAB1F (RR + STAB1 + FL1 + VS1) is merged
into `main`. wp/POL (worktree `.claude/worktrees/pol`, head 428acc01, built on wp/PERF before PERF's merge) is the
second package carried on this branch (DECISION LINE07-POLE0-one-branch: one CI run instead of two).

Judged history on main (grep, never read whole): `grep -n 'POL\|E0' /home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_DECISIONS.md`
(entries "POL-1 judged", "POL-1b judged", "POL-fix judged", "LINE07-E0-judged", "LINE07-E0-review"). Package logs:
`docs/POL_DECISIONS.md` (on wp/POL), E0's decisions in `docs/PERF_DECISIONS.md` (E0-1..E0-3). Reviews:
`docs/reviews/POL-review.md` and `docs/reviews/E0-review.md` (find them with `git log --all --oneline -- <path>`).
Work-package ids `POL` and `E0` per ADR 0059 D3 (`docs/adr/0059-evidence-work-package-ids.md`). Manifest precedent
(keys and shape): `evidence/RR/` and `evidence/STAB1/` on main; schema test `tests/test_evidence_manifests.py`.

## Task

1. **Merge main** into wp/E0 (`git merge main`, merge commit). Expect a clean or near-clean merge (wp/E0 descends from
   wp/STAB1F).
2. **Merge wp/POL** into wp/E0 (`git merge wp/POL`, merge commit). Conflicts expected only in evidence, harvest,
   changelog and support-matrix files (`benchmarks/t08/support_envelope.yaml`, `docs/support-matrix.md`,
   `tests/test_m07a_harvest.py`, `tests/test_evidence_manifests.py`, `schemas/evidence-manifest.schema.json`, ADR
   0059, `CHANGELOG*`). Resolve by keeping both sides' rows and entries and re-emitting generated files with their
   generators. **A conflict in `src/`, in `scripts/corpus_identity.py` or its F0 support files, or in a numeric pin is a
   STOP: `git merge --abort` and report.**
3. **Manifests**, one commit each or one commit for both, at the head after item 2:
   `evidence/POL/<FULLSHA>/manifest.json` and `evidence/E0/<FULLSHA>/manifest.json`, keys as the precedent,
   `status: "tested"` (never `reviewed`). `checks` from the judged entries: POL: seeded faults (RE-PIN at drift 0.01,
   INVESTIGATE at 100, STOP on flipped check, unexplained M9 move, non-reproduced value, sign-only zero), 15 new tests
   fail on 1f474f62 and pass at the head, F0 `--check` and `--diff` PASS. E0: F5 cold 3.562 -> 2.539 s, F1 cold 1.069 s,
   import 0.640 s, store 0.001 s against the thresholds written before code (f35357ab: F5 <= 2.75, F1 <= 1.25, import
   <= 0.70, store <= 0.08 s), digests equal, registry_sha256 re-taken 7887fe75 -> 84ab0c02 (E0-3). `review`: each
   package's review file, its finding counts and its fix commits (POL: 582d6951, 0e507cd6, 39e5d714, b2553c8b,
   4cb5b2f8, 2fcd1708, 428acc01; E0: ec107bab). Commands: only those you actually run plus the cited proof commits.
4. **Harvest** in the same commit as the manifests (rule in LINE07_RULES): rows in `support_envelope.yaml`,
   `HARVEST_SIZE` with its comment, `docs/support-matrix.md` re-emitted, the work-package ids in the schema pattern.
5. Run: `tests/test_evidence_manifests.py tests/test_t08_w2_support_envelope.py tests/test_m07a_harvest.py
   tests/test_f0_diff.py tests/test_f0_diff_amendment1.py tests/test_e0_cold_start.py tests/test_f1_builtin_identity.py
   tests/f5/test_rr_stop.py`, `scripts/registry_builtin.py --check`, `scripts/corpus_identity.py --check` (F0),
   `scripts/corpus_identity.py --diff` (POL's D4 diff, against main), `scripts/doc_pages.py --check`,
   `scripts/t07_schema_fixtures.py` (check mode; exits 0 when every fixture is `same`), and
   `tests/test_t07_w5e_application_results.py` and `tests/test_f3_operations.py -k e_f3_11` (wp/STAB1F fixed the catalogue entries and the
   catalogue-digest fixtures, CI 49822754424 and 49874039742; these must pass after the merge of main; a failure is
   yours to report, not to re-pin by hand: re-emit with `t07_schema_fixtures.py --write` only if the catalogue changed
   in this branch, and say so).

## Acceptance (judged on this alone)

Two merge commits with no STOP conflict; both manifests `tested` with the harvest in the same commit; every command in
item 5 passes (state counts per file); F0 `--check` and `--diff` PASS. Report the head, the commits, the counts, and
any STOP.
