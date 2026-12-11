# LINE07-X08-M3: X08 manifest at the X08-DA head 95dcdb7d, plus harvest rows for both new manifests

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`
(read it first). No push, no billed call. **Never use `git stash`.** Budget about 100k context; read by line range.
Commit named paths only, messages `X08: <what>`, trailers `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 150 to 250 words.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, cwd the worktree.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, head 95dcdb7d (clean). Nobody
else works in the tree. Template: `evidence/X08/ff2b9b3af9175130dfc318880f57aea42b9a6960/manifest.json` (X08-M2,
42 checks, 19 limitations). Keep both earlier manifests.

## Why this order exists

X08-M2 added the ff2b9b3a manifest without its T08 harvest rows, so `tests/test_t08_w2_support_envelope.py::
test_a21_every_item_is_classified_once_and_resolves` fails with `A21 evidence/X08/ff2b9b3a.../manifest.json
checks[i] / limitations[i]: unmapped` (every item). A new manifest must add its rows to
`benchmarks/t08/support_envelope.yaml`, regenerate `docs/support-matrix.md` and move `HARVEST_SIZE` in
`tests/test_m07a_harvest.py:132` (now `(118, 1246, 176)`). Templates: commit 359cccf6 (rows for the 829d1741 manifest,
`git show 359cccf6`, read by hunk) and b37c085e (a limitation removed). Copy each row's class and note from the row of
the same item in the 829d1741 rows where the item carries over; new items take the class of their kind there
(process notes `P`, as the 829d1741 rows do). The generator for `docs/support-matrix.md` and the expected
HARVEST_SIZE come from `scripts/t08_support_matrix.py` (grep `def main`, `--write`, `HARVEST`).

## Facts (do not re-run the battery)

- X08-DA judged (LINE07-X08-DA-judged in `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_DECISIONS.md`): battery
  `~/.cache/line07/x08-da.sh`, log `~/.cache/line07/x08-da.log`: GATE all 0 but pytest=1; pytest `2 failed, 5884
  passed, 47 skipped, 1 deselected, 14 xfailed`; of the 2, the catalogue-digest fixtures were re-pinned in 520efe81
  (orchestrator spot run `~/.cache/line07/x08-da-spot.log`: 116 passed) and A21 is this order's. Matrix 132 triples,
  50 admitted, 50 VERIFIED, `--check` exit 0. registry_sha256 26ea37e9 -> 1f5d1fe6..., compiler_sha256 a9e7a8a6 ->
  c90e4c92... (full values in the log or `docs/X08_DECISIONS.md` X08-DA rows). DECISIONs X08-DA-1..3 in
  `docs/X08_DECISIONS.md`.

## Task

1. Harvest rows for the ff2b9b3a manifest (commit 1).
2. Write `evidence/X08/95dcdb7d<full sha>/manifest.json` from the ff2b9b3a one: `commit`; `commands` cite the x08-da
   log, its counts, the spot log, the hashes; recompute every `artifacts` sha256 at 95dcdb7d. `checks`: E-F6-4's
   case half now met (50/50, DECISION X08-DA-3); add a row X08.DA (card ofs-line07-prc1-liquid-2 A, code
   `liquid_components_excluded`, `tests/x08/test_liquid_admission.py` 11 passed). `limitations`: xfails now 14
   (`grep XFAIL ~/.cache/line07/x08-da.log`), drop the E-F6-4 xfail entries, add the hash moves with DECISION ids, add
   X08-DA-1 (admission reads the D16 `coverage.feed` block) and X08-DA-2 (code catalogued in refusals.yaml, not
   registry.yaml) for the reviewer. `status` `tested`; `review` keys as in the template. Never `reviewed`.
3. Harvest rows for the 95dcdb7d manifest, `docs/support-matrix.md`, `HARVEST_SIZE` (commit 2, with the manifest
   or after it).
4. Append one line per order (X08-DA, X08-M3) to `docs/X08_DECISIONS.md` only if not already there.

## Acceptance (judged on this alone)

- `python -m pytest -q -p no:cacheprovider tests/test_t08_w2_support_envelope.py tests/test_m07a_harvest.py
  tests/test_evidence_manifests.py`: 0 failed. `python scripts/doc_pages.py --check` exit 0. No angle-bracket value.
- The xfails in the manifest's `limitations` equal the log's XFAIL lines; pytest counts equal the log's.
- `git diff 95dcdb7d --stat` lists only the new manifest, `benchmarks/t08/support_envelope.yaml`,
  `docs/support-matrix.md`, `tests/test_m07a_harvest.py`, `docs/X08_DECISIONS.md`; tree clean.
- Report: head, checks and limitations counts, HARVEST_SIZE old -> new, the test command's line, anything stopped on.
