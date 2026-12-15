# LINE07-VR-2: the verifier reconciles the phase report with the compiled points (V-3) (opus-engineer)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context: read by `sed -n` range and `grep -n`, never whole files or logs. Report 200-300 words.

Authority: card `ofs-line07-vr-amendments` VERIFIED A: the amendment text of
`docs/derivations/VR-verification-repairs.md` §5.3 (ADR 0064 D7) is accepted. A certificate that is `VERIFIED`
while carrying an unaccounted phase-report entry is a 0.7 release blocker (the user, Codex review 2026-12-12 V-3).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/vr` on branch `wp/VR` (head 6348203b, VR-1 done:
`fa672935`, `6348203b`). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts:tests OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1`. Commit named paths only,
prefix `VR-2:`, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log DECISIONs in a new section `## VR-2`
of `docs/VR_DECISIONS.md`. Do not push. Do not touch other worktrees (PERF-1 runs measurements in
`.claude/worktrees/perf`; keep your long test runs to one at a time).

## Task

Implement the ruling of the VR note §3.2 and make RC-1 to RC-10 of §3.3 pass in the new file
`tests/f6/test_vr2_reconciliation.py`. Files as §7's VR-2 row: `verify/v2_certificate.py` (`point_checks`; the
note's anchors `:769-866`, `:1033` were taken at wp/X08, recheck on this head), the new test file, and the R0
constants in `tests/test_f8_v2_route.py`. Read §1 (M6, M9), §3 and §5.3 and §8 of the note; nothing else of it.

## Facts established

- Reproduced (triage `docs/reviews/EXT-codex-2026-12-12-triage.md` §1): a phase report with an extra entry
  carrying a witness (`W = (1.0,)`, `tm = -1.0`, trial `LIQUID`) still grades `VERIFIED` and is copied into the
  certificate.
- FB-04 compiles three points `feed#feed`, `turbine#in`, `turbine#isen`, all `stable`; FB-04 at feed amount 0.0
  has all three dormant and an empty report, `VERIFIED` (M6).
- No module VR-2 edits is in `compile/structure_v2.py` `COMPILER_MODULES` (M9): `compiler_sha256` and every
  `model_version` must not move.
- Expected: every v2 certificate gains the row `phase_admissibility.phase_report`, so FB-04's and X08's R0 and
  structural digests move by registration (§8); the v2 route is not in v0.6.0, so no released hash moves.

## Acceptance

1. RC-1 to RC-10 pass, each with its control, verdicts, ids, results and reasons compared exactly.
2. `scripts/coverage_matrix.py --check` PASS, 50 `VERIFIED`, table bytes unchanged.
3. FB-04's (and X08's, if pinned) R0 move registered with the removal proof (SC-21's pattern in the note: remove
   the new row and show the old digest returns), the one row only.
4. `scripts/corpus_identity.py --check` PASS (F0 unchanged on every measure).
5. Surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`) pass; a
   changed served digest is registered in this WO (the `without_<pkg>` pattern of
   `tests/test_t08_w2_surface_digest.py`). Known: `test_t08_w2_support_envelope.py::test_a21...` fails at b0ededd3
   for a reason outside VR (X08's harvest rows, fixed on main c422d2c7); report it, do not fix it here.
6. `tests/test_vr1_replay_manifest.py` still passes; `tests/test_f1_builtin_identity.py` and
   `scripts/registry_builtin.py --check` pass; ruff, format, mypy clean on touched files.

Stops (report, do not choose): F0 moves; a coverage row changes from `VERIFIED`; a test passes only by widening a
tolerance; `compiler_sha256` or a `model_version` moves; a producer report does not reconcile on a registered case.

## Report (200-300 words)

Commits; RC counts; coverage matrix line; the R0 moves registered (old -> new, which pins); F0; DECISIONs taken;
anything for the reviewer.
