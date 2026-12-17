# LINE07-STAB1F-msg: catalogue entries for the 10 reason codes STAB1, FL1 and VS1 added

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first; it binds you). No push. **Never use
`git stash`.** Budget about 100k context. Commit named paths only, trailers
`Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n`.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/stab1f`, branch `wp/STAB1F`, head b64edc5a (clean).
CI 49822754424 at dafaaa97 failed on all four legs with the same three tests:
`tests/test_msg_coverage.py::test_g2_every_scanned_code_has_an_entry_or_a_reason`,
`tests/test_f3_operations.py::test_e_f3_11_every_code_of_the_records_paths_has_a_complete_entry`,
`tests/test_f1_operations.py::test_e_f1_10_every_registry_code_has_a_complete_entry_that_g2_finds`. MSG-G2's scan
finds 10 codes with no catalogue entry (all new in STAB1 / FL1 / VS1, ADR 0064 Amendments 4 and 5, ADR 0081):

| code | emitted at |
| --- | --- |
| claim_absent | src/openflowsheet/verify/v2_certificate.py:516 (also 387, 1094, 1319) |
| claim_unbound | src/openflowsheet/verify/v2_certificate.py:539 |
| claim_not_canonical | src/openflowsheet/verify/phase_check.py:457 |
| saturation_ambiguous | src/openflowsheet/verify/audit.py:192 |
| stream_point_inconsistent | src/openflowsheet/verify/stream_point.py:178, 193 |
| stream_point_unsourced | src/openflowsheet/verify/stream_point.py:161, src/openflowsheet/verify/v2_certificate.py:1339 |
| tpd_unconverged | src/openflowsheet/verify/tpd_search.py:719 |
| tpd_unanswered | src/openflowsheet/verify/tpd_search.py:725 |
| trial_search_incomplete | src/openflowsheet/phase/stability.py:558-560 |
| trial_search_refused | src/openflowsheet/phase/stability.py:564 |

Catalogue: `src/openflowsheet/messages/catalogue/*.yaml` (schema `schemas/message-catalogue.schema.json`; loader
`src/openflowsheet/messages/catalogue.py`). Precedent for shape and tone: `stream_point_refused` in
`refusals.yaml` (line 2449: family, kind, `complete: true`, title, args, params, summary, why, action, examples, and
a provenance comment naming the ADR). Read each emission site (about 30 lines around it) and the ADR section it
cites to get the meaning and the argument list; the args must match what the code puts in the parentheses. Choose
the family file by what the code is (a `reason` on a failed check or refusal); follow the precedent of the sibling
codes in the same source file (`grep` the catalogue for other reasons emitted from the same module). Also update
`released-codes.txt` or `scan-allow.yaml` only if the tests or the schema require it for a new code.

## Rules for the text

Describe what the code means as the source and the ADR state it; do not invent physics. If a site's meaning is
unclear, write the entry from the ADR text and log a line `STAB1F-msg-<n>` in `docs/F5_DECISIONS.md` with the doubt
(append-only). Plain words, no em dashes. Change no file under `src/openflowsheet/` other than the catalogue YAML.

## Acceptance (judged on this alone)

1. The three tests above pass.
2. `tests/test_msg_*.py` and `tests/test_f1_operations.py tests/test_f3_operations.py` pass (state counts).
3. `scripts/doc_pages.py --check` passes (re-emit generated pages with their generator if it asks; commit them).
4. `ruff check` and `ruff format --check` on any Python touched.

Report: the commit(s), which file each code went into, its family and kind, the counts, and any logged doubt.
