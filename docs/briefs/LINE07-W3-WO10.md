# LINE07-W3-WO10: T08.A32 vetting for the W3 records and the elemental bar (Sonnet)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it
first). Budget about 120k context. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3` (head 811a1601 or later). Run
with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. An `opus-engineer` (W3-WO4:
`application/v2_compiled_run.py`, `tests/f6/test_cycle_start.py`, `scripts/w3/`, `evidence/W3/wo4/`, the refusal
catalogue) commits on the same branch meanwhile: touch none of its files; commit only your named paths; on
`index.lock` wait and retry. Do not push.

## Task

Apply `docs/derivations/W3-row5-panel.md` §7 exactly: (a) items 1 to 7 (the A32 amendment for
`benchmarks/w3/components.yaml`: `VETTED_RECORD_FILES` entry, `W3_VETTING_EQUALITIES`, `_w3_vetted`, the generator
`docs/derivations/scripts/w3_records_vetting.py` with `--check` writing `benchmarks/w3/records-vetting.json`, the
records' `identifiers.inchi`, `_vetted_conventions` reading a missing `reference_convention`, the three mutation
checks) and (b) the elemental bar (IUPAC interval, Meija et al. 2016, replacing `WEIGHTS` and 1e-6 in
`tests/w3/test_w3_records.py::test_the_elemental_composition_matches_the_molar_mass`; R5.A18). Facts on the open items
are in `docs/W3_DECISIONS.md` (W3-WO1-4, -5). Adding `inchi` changes the records file: regenerate nothing else that
reads it except the vetting JSON (its `records_sha256`). Log choices as `W3-WO10-<n>` in `docs/W3_DECISIONS.md` and
close W3-WO1-4 and -5 there with a pointer to this order.

## Acceptance (the orchestrator judges on these alone)

- C1 `pytest -q tests/w3 tests/test_t08_w2_inventory.py`: 0 failed (both A32 tests pass; report counts).
- C2 The three mutations of §7 (a) item 7 each fail their named clause (show how you ran them: a test or a scripted
  temporary edit reverted after; the tree ends clean).
- C3 `python docs/derivations/scripts/w3_records_vetting.py --check`, `w3_vcm_reference.py --check`,
  `w3_panel_reference.py --check` PASS; `python scripts/corpus_identity.py --check` PASS.
- C4 Surface suites `tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py` and
  `tests/f4/test_x08_lock.py tests/f6/test_record_admission.py tests/test_f3_legacy.py`: 0 failed.
- C5 `ruff check` and `ruff format --check` clean on touched Python. Commits with prefix `W3-WO10:`, named paths,
  trailers `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and
  `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.

## Report

C1-C5 with counts; commit shas; decisions; anything §7 did not pin down.
