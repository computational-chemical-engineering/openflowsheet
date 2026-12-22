# LINE07-F6-WO7b: steady controller `std.pid` and `controller_regime` (ADR 0065 D10, controller part; E-F6-14)

Build lane, `opus-engineer` (a unit with a discrete coordinate, phase-attempt-like regime logic, certificate rows; the
reviewer reads it at F6's widening end). **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first: Pre-1.0 policy, Code health, Before any push).
Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6wo7`, branch `wp/F6-WO7`, continue from its head
97c38e33 (F6-WO7s, judged PASS). No push. **Never use `git stash`.** Commit named paths only, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log choices as `DECISION F6-WO7b-n` in `docs/F6_DECISIONS.md`.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`,
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no xdist above `-n 3`. **Hard budget 150k context**
(F6-WO7s ran to 320k): read by section with `sed -n` and `grep -n`, never whole files; do not re-read the premise the
WO7 sections of `docs/F6_DECISIONS.md` already record; run the wide suites once at the end through one script that
writes a log and prints one summary line, and never let it delete pytest's temp directory or its parent. At 130k commit
what is complete, write in `docs/F6_DECISIONS.md` where you stopped, end.

**Authority (by section only):** ADR 0065 D10's `std.pid` paragraph (`docs/adr/0065-F6-unit-model-framework.md`
lines 330-340), D2's `out_min <= out_max` rule (line 122), E-F6-14 (lines 551-554), SQ-F6-3 / Q5.R9 (line 634 and the
ruling it points to; `grep -n 'Q5.R9' docs/roadmap/decisions.md`), the equation sheet
`docs/derivations/F6-std-seed.md` §4.9 (lines 225-229; F6S.A12 = Q5.A11 on F6S.A4's HTR-L cases, line 151). Where the
ADR is silent, take the reading that changes no existing byte, log it, carry on; a scientific ambiguity (for example
the sign σ for `direct`/`reverse` if Q5.R9 does not fix it): STOP and report.

**Facts established (F6-WO7s, `docs/F6_DECISIONS.md` sections F6-WO7 and F6-WO7s):** signal connections `~s`, probes,
parameter sinks and specification sinks compile and verify (`units_v2/signals.py`, in COMPILER_MODULES;
`compiler_sha256` 02afedcf on this branch). A unit signal-port end is refused
`construct_unavailable(signal_port:<c>, F6-WO7b)` (DECISION F6-WO7s-2): this WO lifts it for `std.pid`'s `pv`/`out`.
**FINDING F6-WO7s-F1** (line 4423): a heater whose T specification is replaced by a signal-driven target starts in duty
mode (`_heater_start`), opens at 364 K and Newton stays on the liquid root (CONVERGED but FAILED, `C1#xform` -6.2e6).
A PI loop on the heater's outlet T has this shape: its start needs a T-mode reseed keyed on the probe/sink; fix it
here, as the smallest change that moves no existing case. FINDING F6-WO7s-F2 (dormant probe) is not in scope.

**Scope.** `std/pid.py` (ports `pv` in, `out` out; `sp`, `out_min`, `out_max`, structural `action`, gains unused in
steady mode); the owned variable (the `out` connection's `~s`) and one row per `controller_regime` in {`tracking`,
`saturated_low`, `saturated_high`}; registration of `controller_regime` as an F1 discrete coordinate, adjacency
tracking <-> each saturated value; closure and transitions per Q5.R9 (normal cone σe ∈ N(out); wrong-sign saturated
regime opens `tracking` unless visited, else the other saturated regime; near-threshold flags; notice
`controller_saturated`); D2 validation `out_min <= out_max`; `mode_unsupported(steady, proportional_only)` without
integral action; the `pv` probe on a dormant stream refused `inactive_phase_read(<probe row>, <point>)` (sheet §4.9).
Not here: energy connection, heat intervals, `heat_direction` (F6-WO7c); ratio, lead-lag, selector, split range (TX).

**Acceptance (judged on this alone):**
1. E-F6-14 / Q5.A11 tracking: a heater's duty driven by `std.pid` through a specification sink on the outlet T (the
   HTR-L cases of sheet line 151), run `VERIFIED`, outlet T = sp within the certificate tolerance (quote both).
2. E-F6-14 saturated: sp out of reach, attempt sequence tracking -> `saturated_high`, `out = out_max` (quote),
   `VERIFIED`, the regime sequence recorded in the run evidence; notice `controller_saturated`.
3. Q5.R9 transitions: a test where a saturated start with the wrong sign opens `tracking` (and the visited case goes to
   the other saturated regime); a near-threshold case flagged.
4. Refusals: `out_min > out_max` refused at validation; no integral action `mode_unsupported(steady,
   proportional_only)`; dormant `pv` stream `inactive_phase_read(...)`. Each a test with the exact code.
5. F6-WO7s-F1: the probe-driven heater case of the finding now VERIFIED (quote T and the certificate residual), or a
   logged reason why it needs a design ruling (then STOP on that item only).
6. F0 (`python scripts/corpus_identity.py --check`) PASS: no existing case moves (a moved case is a STOP); surface
   suites (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`), `tests/f6`, `tests/w3`,
   `tests/test_f2_revision_v2.py`, `tests/test_f2_lowering.py`, `tests/test_f1_builtin_identity.py`,
   `tests/test_msg_*.py`, `tests/test_m07a_harvest.py`, `tests/test_package_imports.py`, `scripts/msg_catalogue.py
   check`, `scripts/registry_builtin.py --check`, `scripts/doc_pages.py --check`, `scripts/coverage_matrix.py --check`
   if the coverage table moves (E-F6-9), mypy on touched modules, whole-tree `ruff check .` and `ruff format --check .`.
   A COMPILER_MODULES edit: PERF count proof vs 97c38e33 and one `model_version` re-pin with cause (pattern
   `tests/test_perf2_reconstruct.py:444-539`). Every pin re-pinned once with its cause.
7. Codehealth `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main --head HEAD`:
   new files at health >= 9.0 or a logged reason; `v2_compiled_run.py`, `v2_certificate.py`, `phase/multiphase.py`
   do not regrow; `specification_check.py` (20, paydown owed in WO7c) not above 20.

**Report (200-300 words):** head SHA; items 1-7 with numbers; where the regime coordinate and its transitions live;
pins moved (old -> new, cause); test counts; codehealth line; DECISIONs; what is left for F6-WO7c.
