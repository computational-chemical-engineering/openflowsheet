# LINE07-VR-3: the verifier checks each declared specification at its declared tolerance (V-1) (opus-engineer)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context: read by `sed -n` range and `grep -n`, never whole files or logs. Report 200-300 words.

Authority: card `ofs-line07-vr-amendments` VERIFIED A: the amendment text of
`docs/derivations/VR-verification-repairs.md` §5.4 (ADR 0065 D3, D4 as amended by Amendment 6) is accepted, with the
note's defaults Q1 (an omitted `scale` is `|t|` in SI), Q2 (a derived target's actual is first order, `x[X] - r/J`)
and Q7 (the v1 route reads no declared tolerance: a recorded 0.7 limitation). Q5 (no new certificate fields: `value`
= `e`, `reference` = `s`, the target in `reason`) is the note's default, on which work proceeds (§9). A certificate that is `VERIFIED` while a declared specification
tolerance is not met is a 0.7 release blocker (the user, Codex review 2026-12-12 V-1).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/vr` on branch `wp/VR` (head 1e8ab620; VR-1 done
`fa672935`, `6348203b`; VR-2 done `b9ea5815`, `1e8ab620`). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts:tests OPENBLAS_NUM_THREADS=1
MKL_NUM_THREADS=1 OMP_NUM_THREADS=1`. Commit named paths only, prefix `VR-3:`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log DECISIONs in a new section `## VR-3`
of `docs/VR_DECISIONS.md`. Do not push. Do not touch other worktrees (PERF-1 runs measurements in
`.claude/worktrees/perf`; keep your long test runs to one at a time, through
`.claude/skills/line07/run.sh <name> <command>`).

## Read (by section only)

The VR note: §1 (M2 to M5, M8, M9), §4 (cause, ruling with its refusal table, assertions SC-1 to SC-21 and the two
paragraphs after them), §5.4, §7's VR-3 row, §8, §9 Q1, Q2, Q5, Q7. Nothing else of the note. ADR 0016 D2 and D7 by
`grep -n` only where §4.2 cites them.

## Task

Implement the §4.2 ruling: a new required check `specification.<S>` per declared specification, judged at the
declared tolerance converted as a difference (linear part only, one rounding), after check (1); the policy row
`residual.<S>#spec` stays, so a declared tolerance can only tighten. Files exactly as §7's VR-3 row: new
`verify/specification_check.py`; `verify/v2_certificate.py` (`V2Evidence.specifications`, the call after check
(1)); `application/v2_compiled_run.py` (pass the declarations); `tests/f6/sheet_method.py` (`evidence()` declares
each sheet `SpecificationRow` with the kind's SI unit and the run policy's by-kind tolerance, so hand cases grade as
today); new `scripts/vr_reference.py` (Fraction arithmetic, canonical JSON, `--check` regenerates byte for byte,
refuses to emit when a (g) claim, M2 or M5 fails), `benchmarks/vr/reference.json`,
`tests/f6/test_vr3_specification_check.py`; the R0 constant in `tests/test_f8_v2_route.py`. Do not edit
`openflowsheet/units/__init__.py` or any module in `compile/structure_v2.py` `COMPILER_MODULES` (M9).

## Facts established

- M3: every registered v2 specification pin converges bitwise on TR09 (FB-04 `n_feed`; X08 `n_I_W`, `n_I_H`,
  `q_decanter`; 13 coverage `q_unit` and 29 feed-amount pins): `x[target] - SI(value) = 0.0`.
- M5: X08's `q_decanter` 1155601.09751954 W at declared 1e-9 W is 4.29 ulps; expected 0.0 here.
- M8: on this branch the route runs no `{derived}` target; SC-17 and SC-18 are hand-assembled sheet cases.
- VR-2 registered FB-04's R0 as `FB04_R0_VR2` (`2ba4f91f...`); with the phase-report row removed it is
  `FB04_R0_F5WO2A`. SC-21 for VR-3: the new constant `FB04_R0_VR`; with every `specification.*` row and the
  `phase_admissibility.phase_report` row removed the projection is `FB04_R0_F5WO2A` exactly.
- A full X08 solve takes about 450 s; VR-2's RC-10 compiled without solving (DECISION VR-2-1). Do the same where an
  assertion needs only compiled structure; SC-16 needs converged pins, so it solves (FB-04 and the 13 coverage cases;
  X08's pins are covered by its own `VERIFIED` tests, which now include the new rows).
- Known: `tests/test_t08_w2_support_envelope.py::test_a21` fails on this branch for a reason outside VR (X08's
  harvest rows, fixed on main c422d2c7); report it, do not fix it.

## Acceptance (judged on these alone)

1. SC-1 to SC-21 pass in `tests/f6/test_vr3_specification_check.py`, each value compared bitwise where §4.3 says so.
2. `scripts/vr_reference.py --check` PASS.
3. `compiler_sha256()` and every `model_version` pin unchanged (`tests/test_fr2_f6_*` unchanged and passing).
4. `scripts/coverage_matrix.py --check` PASS, 50 `VERIFIED`, table bytes unchanged.
5. `scripts/corpus_identity.py --check` PASS (F0 unchanged on every measure).
6. SC-18's measured value written into the `## VR-3` decisions section.
7. VR-1's and VR-2's tests still pass (`tests/test_vr1_replay_manifest.py`, `tests/f6/test_vr2_reconciliation.py`);
   surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`) pass except
   the known test_a21, a changed served digest registered (the `without_<pkg>` pattern of
   `tests/test_t08_w2_surface_digest.py`); `tests/test_f1_builtin_identity.py` and `scripts/registry_builtin.py
   --check` pass; ruff, format, mypy clean on touched files.

Stops (report, do not choose): F0 moves; a coverage row changes from `VERIFIED`; a test passes only by widening a
tolerance; SC-18's value exceeds 1e-11 K (amends the note, never widens the test); a pin does not converge bitwise
(SC-16); `compiler_sha256` or a `model_version` moves.

## Report (200-300 words)

Commits; SC counts; `vr_reference --check`; coverage matrix line; R0 moves registered (old -> new, which pins); F0;
SC-18's value; DECISIONs taken; anything for the reviewer (the reviewer pass covers VR-1 to VR-3 together next).
