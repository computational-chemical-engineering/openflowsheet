# LINE07-VR-1: the run manifest's outcome reaches the replay comparison (V-2) (opus-engineer)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context: read by `sed -n` range and `grep -n`, never whole files or logs. Report 200-300 words.

Authority: card `ofs-line07-vr-amendments` VERIFIED A (defaults Q1, Q2, Q4, Q7 of the ruling note): the amendment
texts of `docs/derivations/VR-verification-repairs.md` §5.1 (ADR 0067 D5 step 7) and §5.2 (ADR 0007 D4) are
accepted. A false `MATCH` is a 0.7 release blocker (the user, Codex review 2026-12-12 V-2).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/vr` on branch `wp/VR` (from `main` after X08's
merge). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts:tests
OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1`. Commit named paths only, prefix `VR-1:`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log DECISIONs in a new section
`## VR-1` of `docs/VR_DECISIONS.md` (create it). Do not push. Do not touch other worktrees.

## Task

Implement the ruling `docs/derivations/VR-verification-repairs.md` §2.2 (v2 path, items 1-4) and §2.3 (v1 path,
result words only: Q4's default) and make RP-1 to RP-14 of §2.4 pass in the new file
`tests/test_vr1_replay_manifest.py`. Files as §7's VR-1 row: `run/replay_rules.py` (`Rerun.manifest`, the
partition constants, the manifest comparison), `run/replay_v2.py` (`RerunV2.manifest`, `NO_MANIFEST`,
`_compared`), `run/replay.py` (v1 result words), `application/revision_replay.py` (pass the rerun manifest; the
note names `:101`, `:309`, `:387` at wp/X08, recheck on main), `run/manifest.py:321-329` (docstring),
`tests/f8_bundle_v2_support.py`. Read §1 (measured facts), §2 and §5.1-§5.2 of the note; nothing else of it.

## Facts established

- Reproduced (triage `docs/reviews/EXT-codex-2026-12-12-triage.md` §1, probe `~/.cache/line07/cdx/repro.py`): a
  rerun ending `EVALUATION_ERROR` against an archive `CONVERGED` gives `exact_replay MATCH ()`. The control gives
  `MATCH` with equal outcomes.
- The v1 route has the same gap (probe `~/.cache/line07/vr0/probes/v1_outcome.py`; a manifest-only outcome change
  gives MATCH).
- The partition table of §2.2 is the rule: every structural member is in exactly one class; a member the table
  does not class is a STOP (RP-11), not a choice.

## Acceptance

1. RP-1 to RP-14 pass (RP-9: 11 cases, RP-10: 12 cases), each with its control.
2. `tests/test_f8_replay_v2.py`, `tests/test_k05_replay.py`, `tests/test_t08_adr0025.py` pass; the surface suites
   (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`) pass; a changed served
   digest is registered in this WO (the `without_<pkg>` pattern of `tests/test_t08_w2_surface_digest.py`).
3. `scripts/corpus_identity.py --check` PASS with M7 (replay verdicts, modes, integrity) unchanged.
4. The Codex probe rerun at your head prints `mutant ... MISMATCH` with the outcome difference, the control `MATCH`.
5. `tests/test_f1_builtin_identity.py` and `scripts/registry_builtin.py --check` pass; ruff, format, mypy clean on
   touched files.

Stops (report, do not choose): F0 moves; a test passes only by widening a tolerance; RP-11 finds an unclassed
manifest member; a released (v0.6.0) bundle's replay verdict changes.

## Report (200-300 words)

Commits; RP counts; the probe's two lines; F0; any digest registered; DECISIONs taken; anything for the reviewer.
