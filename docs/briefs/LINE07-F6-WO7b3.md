# LINE07-F6-WO7b3: the 8 tests F6-WO7b1 left failing (fix row)

Build lane, `opus-engineer` (two of the eight are identity checks). **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first: Pre-1.0 policy, Code health, Before any push,
Host runs). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6wo7`, branch `wp/F6-WO7`, continue from its
head 4fbad62e. No push. **Never use `git stash`.** Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.6
<noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log choices as
`DECISION F6-WO7b-n` (next free n, from 10) in `docs/F6_DECISIONS.md`. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` (**without `.` the probe modules are
skipped and two of the failures disappear**), `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no xdist
above `-n 3`.

**Hard budget 90k context.** Small job: read by function, never whole files; never `cat` a log. Run the wide suites once
at the end through one script (log file, one summary line; it must not delete pytest's temp directory or its parent).

**Task.** Each of the 8 tests below is either a stale expectation (re-pin it, with its cause in the test's comment, in
the style of the neighbouring lines) or a defect (fix the code). Diagnosis so far, measured at 4fbad62e; the causes are
F6-WO7b1's (`docs/F6_DECISIONS.md` :4561-4572, DECISIONs F6-WO7b-5 and -6):

| Test | Seen | Reading |
| --- | --- | --- |
| `tests/f6/test_admission_sides.py::test_the_verdict_rows_cover_the_v2_native_units` (:258) | set and `13 * methods` lack `std.pid` | stale |
| `tests/f6/test_binding.py::test_validation_context_adds_the_v2_units` (:110) | set lacks `("std.pid", "1.0.0")` | stale |
| `tests/w3/test_w3s1_grammar.py::test_every_std_manifest_and_both_probes_are_valid` (:192) | 14 == 13 | stale |
| `tests/f6/test_modes_refused.py::test_mode_unsupported_is_catalogued` (:85) | args `(mode, reason)` | stale (ruling Q-F6-WO7b-C; `reason` is optional: assert that too) |
| `tests/f6/test_coverage_ci.py::test_x10g_c13_class_counts_are_pinned` (:295) | built 56 -> 61, built_as 52 -> 56, internal 26 -> 28, limitation 17 -> 18 | stale: exactly F6-WO7b-6's 12 new triples (5 + 4 + 2 + 1); show that the other rows are unchanged |
| `tests/f6/test_coverage_ci.py::test_coverage_matrix_check_on_the_builtin_registry` (:172) | the test's `MISSES` holds the 5 `std.pid@...` triples, while the script's `--check` passes | the test's own miss rule does not know `no_material_case`; make it read the script's rule, not a list of exceptions, and keep it able to find a real miss |
| `tests/f6/test_vr2_reconciliation.py::test_rc10_every_compiled_point_id_carries_a_hash` (:375) | `KeyError: 'feed'` at `scripts/coverage_matrix.py:553` via `_coverage_points` (:356) | **defect**: a consumer of the now-optional `coverage.feed` |
| `tests/w3/test_w3_start_rules.py::test_cases_without_the_new_units_keep_their_start_digests` (:180) | `KeyError: 'feed'` at `scripts/w3/start_digests.py:49` | **defect**, same cause |

For the two defects: a unit without a material port has no case, so the consumer skips it through one shared predicate
(reuse `coverage_matrix`'s `NO_FEED`/`no_material_case` branch; no copies). Then check every other reader of
`coverage["feed"]`: `scripts/coverage_matrix.py` :553, :669, :984; `scripts/zero_flow_coverage.py` :731-738; and any
other found by grep in `src`, `scripts`, `tests`. **Identity:** the start digests of every existing case and the hashes
of every existing point id are unchanged; no digest file is re-taken. If one moves, STOP and report its cause.

**Acceptance (judged on this alone):**
1. The 8 tests pass; for each, one line in `docs/F6_DECISIONS.md` (new section "F6-WO7b3"): stale or defect, cause.
2. No existing start digest, point hash or coverage row changed (`git diff 4fbad62e` on the digest and matrix files:
   empty, or additions for `std.pid` alone); `src/` unchanged unless a defect needs it (then say why).
3. A mutation control for the coverage test: a real miss (for instance a deleted bases entry) still fails it.
4. `tests/f6` and `tests/w3` **complete, 0 failed**; the surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py
   tests/test_m07a_surface_chain.py`), `tests/test_msg_*.py`, `tests/test_package_imports.py`,
   `tests/test_f1_builtin_identity.py`; `scripts/coverage_matrix.py --check`, `scripts/zero_flow_coverage.py --check` (if
   it has one), `scripts/registry_builtin.py --check`, `scripts/doc_pages.py --check`; F0 (`python
   scripts/corpus_identity.py --check`) if any file under `src/` changed; whole-tree `ruff check .` and `ruff format
   --check .`. **Name every failing test id**, also one you believe is inherited.

**Report (at most 200 words):** head SHA; items 1-4 with counts; anything found among the other readers of
`coverage["feed"]`; DECISIONs.
