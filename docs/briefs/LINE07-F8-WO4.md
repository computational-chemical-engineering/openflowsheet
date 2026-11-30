# LINE07-F8-WO4 (SL-12): the evidence report `run-evidence.json` (ADR 0067 D6, exit E-F8-7)

Build lane, `opus-engineer` (identity: R0 exclusion, bundle bytes). **Do not spawn sub-agents yourself.** Rules:
`docs/LINE07_RULES.md` (read it first; it binds you). No push, no LLM session or billed call. **Never use
`git stash`.** Budget about 100k context: at the cap commit what is complete, log where you stopped in
`docs/F8_DECISIONS.md`, and end. Commit named paths only, messages prefixed `F8-WO4`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f8`, branch `wp/F8`, created from `wp/F4` at
c4b42cb6 (F4 through FR2: `MaterialModel.entries_read` exists; F8-WO1 to WO3 and WO5 are on `main` from 0.6). Read
`docs/F8_DECISIONS.md` sections "F8-WO2" (lines ~156-212: `run-evidence.json` was left to WO4) and the F4 hook in
`docs/F4_DECISIONS.md` (grep `entries_read`). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`. Another agent works in the f6 worktree: do not touch it or any other worktree.

## Task

Build `run/evidence.py`: the writer of `run-evidence.json` (`schemas/run-evidence.schema.json`, which exists; check it
against D6 and report a mismatch rather than editing it silently) for every v2 run the bundle writer v2 writes. The
validation class reads `MaterialModel.entries_read(point_id)` (ADR 0063 D7; ADR 0067 D6 "F4 hook") at the converged
state only, lists each (component, entry) once, and judges `extrapolated` and `near_threshold` (within 1e-9 relative
of a bound) from each entry's `validity`. The file is outside every identity: on `r0_projection`'s explicit
exclusion list, never in `structural_sha256`, never a certificate check; no data origin changes a verdict.

## Specification (by section)

- ADR 0067 D6 (`docs/adr/0067*.md` line 130 to ~155): the document's exact form, the notices
  `extension_unreviewed(<id>, <origin>)` and `preview_kind(<kind>, <id>)`, the exclusion rule, the departure that the
  certificate carries no notices. Exit E-F8-7 (line 281): Q9.A4 to A7 (find them in the blueprint/plan by grep);
  changing an extension's review status or attestation changes no structural or R0 value; mutating
  `run-evidence.json` changes no `r0_sha256`.
- ADR 0067 WO table row 4 (line 306). ADR 0063 D7 "Record entries read" (line 146).
- Until SL-17/18 there is no real v2-compiled run on any branch: exercise the writer with the test-only bundle factory
  of F8-WO2 and with a `MaterialModel` built as `tests/f4/test_entries_read.py` builds one (an extrapolated and a
  near-threshold case constructed explicitly). SL-18 wires it into real runs; give it a call signature that SL-18 can
  call with (bundle, material model, converged point ids, registry snapshot).

## Acceptance (judged on this alone)

1. `tests/test_f8_run_evidence.py` (beside `tests/test_f8_bundle_v2.py`): schema-valid document; each (component, entry)
   once; an extrapolated entry and a near-threshold entry (1e-9 relative) judged; trial states never counted; Q9.A4
   to A7 each as a named test.
2. E-F8-7: toggling an extension's review status or attestation leaves `structural_sha256` and `r0_sha256` bitwise
   unchanged; mutating `run-evidence.json` in a bundle leaves `r0_sha256` unchanged and the replay verdict unchanged.
3. E-F8-10 holds: v1-path manifests and artifacts byte-identical (F0).
4. F0 PASS (nine checks); surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`,
   `tests/test_m07a_surface_chain.py`), the F8 tests, `tests/f4` pass once in full after the last change; catalogue
   or registry moves registered (I8). ruff, ruff format --check, mypy clean on touched files; codehealth import-cycle
   check if the repo has one for `run/` (F8-CYC precedent). Tree clean.

## Stops

As the rules; plus: an F0 move; a served-digest move (stop and ask); a need to change `entries_read` or anything in
`material/` (report: F4's); an ambiguity in Q9.A4 to A7's reading that changes bytes (log the reading that changes no
existing byte as `DECISION WO4-<n>` in `docs/F8_DECISIONS.md`, isolated in one commit, and carry on).
