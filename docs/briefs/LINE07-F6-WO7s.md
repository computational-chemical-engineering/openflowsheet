# LINE07-F6-WO7s: signal constructs in the v2 compile path (ADR 0065 D10, signal part)

Build lane, `opus-engineer` (compile path, rows and certificate; the reviewer reads it at F6's widening end). **Do not
spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first: Pre-1.0
policy, Code health, Before any push). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6wo7`, branch
`wp/F6-WO7`, continue from its head a0f25db6 (docs only on top of wp/F6-WO3 396ac540; DECISION LINE07-F6-STACK). No
push. **Never use `git stash`.** Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5
<noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log choices as
`DECISION F6-WO7s-n` in `docs/F6_DECISIONS.md`. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no xdist above `-n 3`.
Budget about 150k context: at 130k commit what is complete, write in `docs/F6_DECISIONS.md` where you stopped, end.

**Do not re-read the premise.** The previous engineer (F6-WO7, about 199k tokens) spent its context on premise reading
and left a five-step plan: `docs/F6_DECISIONS.md`, section "## F6-WO7", paragraph "Where this WO stopped" (read that
section, about 90 lines, and nothing wider before you start). Follow the plan; its anchors are at 396ac540.

**Scope.** The signal constructs only: signal connection `~s`, probe, parameter sink, specification sink, the
`{signal: c}` specification target. **Not here:** the energy connection (shared `~Q`/`~W`, `{energy: c}` targets, the
heater's duty on a connected port): it waits on the design ruling S1 (sign by end vs by port, F2's port-direction
rule) and moves to F6-WO7c; `std.pid`, `controller_regime` (F6-WO7b); heat intervals and `heat_direction` (F6-WO7c).
A unit signal-port end stays refused (no std unit has one).

**Standing decisions (keep; the reviewer reads them):** F6-WO7-1 (lowering keeps its `construct_unavailable` codes,
ADR 0062 D12's v1-expressibility criterion; the grep in (5) reads the compiled route only: `units_v2/`,
`application/v2_*`, `verify/v2_*`), F6-WO7-2 (`v2_instances.py:147` `parameter_index` stays), F6-WO7-3 (sink /
time-input check vacuous until TX).

**Authority:** ADR 0065 D10 (`docs/adr/0065-F6-unit-model-framework.md` lines 320-327), E-F6-18's last clause (lines
567-569), ADR 0062 D9, by section only. Same function at the same state: the certificate's verifier
(`verify/v2_certificate.py:1711, :1732`) reads the sunk parameter from x, not the instance value. Where D10 is silent,
take the reading that changes no existing byte, log it, carry on; a scientific ambiguity: STOP and report.

**Acceptance (judged on this alone; numbering kept from LINE07-F6-WO7.md):**
(2) a probe on a derived quantity (an outlet T through its state point): `~s` equals the target within the certificate
tolerance, run `VERIFIED` (quote both values);
(3) a parameter sink on a `manipulable` parameter (`std.heater.pressure_drop`) driven by a probe's signal: the
parameter is a column, the run `VERIFIED`; a non-manipulable parameter still refused `parameter_not_manipulable`;
(4) a specification sink: a specification's row reads `~s`, the run `VERIFIED`, the specified quantity equals the
probed value within tolerance;
(5) a test greps the compiled route (F6-WO7-1's scope) for `construct_unavailable` with signal, probe, parameter sink,
specification sink and finds none; energy stays (WO7c);
(6) F0 (`python scripts/corpus_identity.py --check`) PASS: no existing case moves (a moved case is a STOP); surface
suites (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`), `tests/f6`,
`tests/test_f2_revision_v2.py`, `tests/test_f2_lowering.py`, `tests/test_f1_builtin_identity.py`, `tests/test_msg_*.py`,
`tests/test_m07a_harvest.py`, `tests/test_package_imports.py`, `scripts/msg_catalogue.py check`,
`scripts/registry_builtin.py --check`, `scripts/doc_pages.py --check`, mypy on touched modules, whole-tree `ruff check
.` and `ruff format --check .`. The `COMPILER_MODULES` edit: PERF count proof vs 396ac540 and one `model_version`
re-pin with cause (pattern `tests/test_perf2_reconstruct.py:444-539`). Every pin re-pinned once with its cause.
Codehealth `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main --head HEAD` line (the
6 `expressions` layer failures from F6-WO3's config are known; report others); rises logged with reasons;
`v2_compiled_run.py` and `v2_certificate.py` (paid down in CH07) do not regrow without one.

**Report (200-300 words):** head SHA; each acceptance item with its numbers; where `~s` and the sink views are built;
pins moved (old -> new, cause); test counts; codehealth line; DECISIONs; what is left for WO7c's energy part.
