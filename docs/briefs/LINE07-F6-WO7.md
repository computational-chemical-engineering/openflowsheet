# LINE07-F6-WO7: energy and signal constructs in the v2 compile path (ADR 0065 D10, first part)

Build lane, `opus-engineer` (new compile path for shared variables and sinks; rows and certificate, so a reviewer
reads it at F6's widening end). **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first: Pre-1.0 policy, Code health, Before any
push). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6wo7`, branch `wp/F6-WO7`, branched from
wp/F6-WO3 396ac540 (DECISION LINE07-F6-STACK: F6's WOs stack; `expressions/` is present). No push. **Never use `git
stash`.** Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log choices as `DECISION F6-WO7-n` in
`docs/F6_DECISIONS.md`. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`,
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no xdist above `-n 3`. Budget about 150k context: at
130k commit what is complete, write in `docs/F6_DECISIONS.md` where you stopped, end.

**Scope.** F6-WO7 is split in three (ledger rows F6-WO7, F6-WO7b, F6-WO7c). This WO is the constructs only: ADR 0065
D10's first paragraph (energy connection `~Q`/`~W`, signal `~s`, probe, parameter sink, specification sink). Not here:
`std.pid` and `controller_regime` (WO7b), heat intervals, heat curves and `heat_direction` (WO7c).

**Authority:** ADR 0065 D10 (`docs/adr/0065-F6-unit-model-framework.md` lines 320-327), E-F6-18's last clause (line
567-569: "a probe and a parameter sink compile; no `construct_unavailable(…, F6)` remains for them"), ADR 0062 D9 (the
constructs) and ADR 0001 D4.1 (sign: on an inlet port, into the unit) by section only.

**Facts (premise check LINE07-PC-B2, judged in `docs/LINE07_DECISIONS.md`):**
- Parsed and validated already: `revision_v2/parse.py:60-62`; `revision_v2/validate.py:25, 544, 583-632`
  (parameter sink refused `parameter_not_manipulable` :600-619, :613; specification sink :620-629;
  `parameter_binding_conflict` :632).
- Refused today: `revision_v2/lower.py:230-238` (energy/signal, probe, parameter sink: `construct_unavailable(…, F6)`),
  `application/v2_instances.py:147` (`parameter_index`, F6), `units_v2/binding.py:51` (energy/signal, F6-WO7).
- Wiring described but no shared variable built: `units_v2/binding.py:303-326`, `units_v2/types.py:211`,
  `compile/structure_v2.py:37`. ADR 0001 D4.1's sign is not located in code.
- `manipulable`: declared `units_v2/manifest.py:334, 354`, read `units_v2/binding.py:150-153`,
  `application/v2_compiled_run.py:404-408`.
- The heater's duty: energy port and spec row `Q − Q_spec = 0` (`std/heater.py:5-6, 13, 61-63, 104`). No derived
  outlet-T target exists in std; a probe target is a Specification v2 target (a derived quantity through its state
  point).
- ADR 0066 D5 time inputs do not exist; **reading (no STOP):** the specification-sink / time-input conflict cannot
  arise yet; keep the validate.py:632 check as is and log that it is vacuous until TX.

**Task:** lower and compile the constructs: one variable per energy connection (`~Q` or `~W`) that both endpoint units
read with D4.1's sign; a probe adds `~s` and the row `s − target = 0`; a parameter sink makes `p[name]` a column equal
to `~s` (the unit's rows read the signal symbol in place of the pinned value); a specification sink makes that
specification's row read `~s` in place of its pinned value. The certificate's verifier checks the same rows (same
function at the same state). Remove the `construct_unavailable` raises for these constructs only. Where D10 is silent,
take the reading that changes no existing byte, log it, carry on; a scientific ambiguity (a sign, which variable is
owned by which unit): STOP and report.

**Acceptance (judged on this alone):** (1) two `std.heater`s joined by an energy connection (`heat-v1`): the run is
`VERIFIED`, there is exactly one `~Q` column, the two units' duties are `+Q` and `−Q` by D4.1 (quote both, bitwise
negatives), the overall energy balance closes within tau_E; (2) a probe on a derived quantity (an outlet T through its
state point): `~s` equals the target within the certificate tolerance, `VERIFIED`; (3) a parameter sink on a
`manipulable` parameter driven by a probe's signal: the parameter is a column, the run `VERIFIED`; a non-manipulable
one still refused `parameter_not_manipulable`; (4) a specification sink: a specification's row reads `~s`, the run
`VERIFIED`, the specified quantity equals the probed value within tolerance; (5) a test greps `src/` for
`construct_unavailable` with these constructs and finds none (energy/signal, probe, parameter sink, specification
sink); (6) F0 (`python scripts/corpus_identity.py --check`) PASS: no existing case moves (a moved case is a STOP);
surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`), `tests/f6`,
`tests/f2`-revision tests (`tests/test_f2_revision_v2.py`), `tests/test_f1_builtin_identity.py`, `tests/test_msg_*.py`,
`tests/test_m07a_harvest.py`, `tests/test_package_imports.py`, `scripts/msg_catalogue.py check`,
`scripts/registry_builtin.py --check`, `scripts/doc_pages.py --check`, mypy on touched modules, whole-tree `ruff check
.` and `ruff format --check .`. A `COMPILER_MODULES` edit: PERF count proof vs 396ac540 and one re-pin with cause.
Every pin re-pinned once with its cause. Codehealth `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth
diff --base main --head HEAD` line (the 6 `expressions` layer failures from F6-WO3's config are known; report others),
rises logged with reasons; `v2_compiled_run.py` and `v2_certificate.py` (paid down in CH07) do not regrow without one.

**Report (200-300 words):** head SHA; each acceptance item with its numbers; where the shared variable is built;
pins moved (old -> new, cause); test counts; codehealth line; DECISIONs; what is left for WO7b and WO7c.
