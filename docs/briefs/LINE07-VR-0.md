# LINE07-VR-0: rulings for three verification and replay defects (V-1, V-2, V-3) (specifier)

Design lane, `specifier`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Budget about 150k
context: read by `sed -n` range, never whole files. Writes no production code (probes under `~/.cache/line07/vr0/`
are welcome). Report 200-300 words.

## Where

Read from `main` (`/home/eajfpeters/Code/OpenFlowsheet`, read-only for code) and wp/X08 by
`git show wp/X08:<path> | sed -n ...` (X08 rewrote `verify/v2_certificate.py`; the repairs land after X08 merges, so
rule against wp/X08's code). Do not touch `.claude/worktrees/x08` or `.claude/worktrees/w3` (engineers work there).
Output: `docs/derivations/VR-verification-repairs.md` on main, committed alone (prefix `VR-0:`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`). Do not push. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts:tests OPENBLAS_NUM_THREADS=1`.

## Task

The Codex review `docs/reviews/EXT-codex-2026-12-12.md` §1.1-§1.3 and the triage
`docs/reviews/EXT-codex-2026-12-12-triage.md` §1. The three defects are reproduced (probe
`~/.cache/line07/cdx/repro.py`, output in the triage) and are 0.7 release blockers (the user). Rule each, with the
amendment text and numbered falsifiable tests:

- **V-1** (ADR 0065 D3 lines 145-150, F6-S1 rulings R1 lines 57-71; code `units_v2/binding.py` `_specification`,
  `application/v2_compiled_run.py` row tolerances by kind, `verify/v2_certificate.py` spec rows). A declared
  specification tolerance must be checked by the verifier. Rule: what the check reconstructs independently (actual,
  target, error, applied tolerance) and how it combines with the policy row check (the review proposes both
  required); absolute tolerance via ADR 0016 D1's difference conversion including offset units; relative with and
  without `scale`; derived targets; dormant specifications; what is refused explicitly. Identity: the tolerance stays
  out of `model_version` and scales (F6-S1 R1 stands); say which certificate rows are new and how R0 / certificate
  digests move under the existing procedure.
- **V-2** (ADR 0067 D5 step 7, ADR 0007 D2.4 and D4; code `application/revision_replay.py`, `run/replay_v2.py`,
  `run/replay_rules.py`, `run/manifest.py:318-329`). The outcome must reach the comparison. Rule which manifest fields
  besides the outcome must be compared, keeping the environment and registered near-threshold allowances (a
  whole-hash comparison is wrong). Say whether the v1 replay path has the same gap (audit, with file:line).
- **V-3** (ADR 0064 D7; code `verify/phase_report.py:176-188`, `verify/v2_certificate.py` point loop). Reconcile
  expected active ids with reported ids before grading: unknown and dormant entries fail a named check; missing
  required points and failed runs without closure keep today's treatment.

For each: the ruling in a few sentences, the ADR amendment text (ready for one card), tests with expected values
(the review's controls plus boundary equality, a unit conversion and a derived target for V-1; both directions and a
compatible environment for V-2; extra stable, extra witness, dormant, missing for V-3), and one work order each
(VR-1 = V-2, VR-2 = V-3, VR-3 = V-1; lane, files, acceptance with numbers; each about 150k context). State the
expected effect on F0 and the coverage matrix (a VERIFIED row that changes is reported and judged, never re-pinned).
Open questions each with a default.

## Out of scope

The review's §1.4 (WO8), §2, §3 (triaged elsewhere); any tolerance or policy change outside V-1's check.

## Report (200-300 words)

Per defect: ruling, the tests' count, the WO and its lane; the expected F0 / matrix effect; what the user's card
must decide.
