# LINE07-F6-S3b (SL-17, continuation): the v2-compiled run route and its certificate (FB-04 VERIFIED)

Build lane, `opus-engineer` (numerics, identity, certificate). **Do not spawn sub-agents yourself.** Rules:
`docs/LINE07_RULES.md` (read it first; it binds you). No push, no LLM session or billed call. **Never use
`git stash`.** Budget about 150k context: at the cap commit what is complete, log where you stopped in
`docs/F6_DECISIONS.md`, and end. Commit named paths only, messages prefixed `F6-S3`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Continuation (read this first)

This is the second half of SL-17. The first engineer stopped at its context cap at e261cf27 after R2 (16a5485b, gate
G2 passed, F0 9/9) and `verify/energy_check.py` (check 4, with E-F4-5 at the check). **Do not redo those.** Read
`docs/F6_DECISIONS.md` from "### Where S3 stopped" (line ~427) to the end: the step plan with `file:line` anchors for
every D-S6 check, and the orchestrator's rulings S3-1 to S3-3 (99bd363f). **First commit: S3-3 as ruled**
(`SolvePolicy.energy_check`, optional, omitted when `None`; v1 bytes unchanged, proved by F0 and the policy
round-trip tests). Then `application/v2_compiled_run.py`, `verify/v2_certificate.py`, `verify/stream_point.py`,
`tests/f6/test_fb04_verified.py`, then the full acceptance battery. Commit messages prefixed `F6-S3`. HEAD is 99bd363f
(replaces the HEAD named below).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6`, branch `wp/F6`, HEAD 99bd363f (F6-WO1, WO2, S1,
S15a, S2 = SL-15; wp/F5 merged through F5-FR1, incl. ADR 0064 Amendment 1). Read `docs/F6_DECISIONS.md` first
(sections "F6-S2" and "Merge of wp/F5"). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`. Another agent may work in other worktrees: do not touch them.

## Task

Build the internal v2-compiled run route: `application/v2_compiled_run.py` compiles a revision (SL-11's
`units_v2.compile`), solves it as one EO block through `phase/contract.py` (slice D-S2), and grades it with the
existing `SolutionCertificate` and `grade()` carrying D-S6's eight checks, writing `solution-state-v2` and the R0
parts that `run/identity.py`'s v2 projection reads. New verifier modules `verify/{v2_certificate,energy_check,
stream_point}.py`. The route is internal (tests call it); SL-18 opens it publicly. **First commit: ruling R2**
(`structure_sources` on `ProblemSpec`).

## Specification (read by section)

- **R2 first:** `docs/derivations/F6-S1-rulings.md` §3 R2 (lines 81-106) and gate G2 (§8). `ProblemSpec`
  (`compile/spec.py`) gains `structure_sources`; one helper in `compile/structure_v2.py` used by both
  `CasadiCompiledProblem` and the parametric twin (`casadi_backend.py` ~:347, ~:741); `validate` refusals;
  `CompiledUnitsV2.sources` removed. v1 specs: `structure_sources is None`, bytes unchanged.
- Slice note `docs/derivations/LINE07-slice.md`: D-S2 (line 72), **D-S6 (line 111; the eight checks, each required;
  a required check that cannot run grades `UNVERIFIED`; no notice in the certificate)**, §4 rows SL-17 and the SL-17
  paragraph (line ~205), §5 S-2 (line 217) for the numbers the run must reach.
- Energy tolerance: tau_E = 1e-5 W + 1e-8 E, E as ADR 0063 D6 (`verify/energy_check.py`).
- Phase check: ADR 0064 D7 and **Amendment 1 D7 (Ruling 5)**: at a PH or PS point the independent check re-evaluates
  D1's spec residual on the fresh composition within tau_E of the point's unit (H-dot), tau_E/T (S-dot); without a
  stated tolerance the row is `unsupported`. The route must pass that tolerance, so FB-04's points are not
  `unsupported`.
- Fresh composition: ADR 0063 D8 (rows rebuilt by a fresh compile on a fresh composition from the data lock) and
  E-F4-8 (ADR 0063 line 189: state points bitwise equal to the solver-side values).
- E-F4-5 (ADR 0063 line 183): a test record whose formation enthalpy is +1e6 J/mol on a non-reacting component leaves
  every scale, step bound and the verdict unchanged.
- `stream_point`: ADR 0065 D11 and sheet C7 (`docs/derivations/F6-std-seed.md`); E-F6-22 (ADR 0065 line 522).
- E-F6-16 (ADR 0065 line 502). The turbine's one-sided checks (D-S6 (7)): P_spec <= P_I, W <= 0, inlet LIQUID active
  under `split` closes `inadmissible_phase(inlet, LIQUID)`.
- `SolutionCertificate.phase_report` exists (F5-S3); its R0 omission rule when `None` holds.

## Acceptance (judged on this alone)

1. G2 (R2): FB-04 `compile_problem(c.spec).metadata.model_version == c.model_version`; twin equals base; swapped ids
   give another version; label `"x"` with sources refused; every v1 spec has `structure_sources is None`.
2. `tests/f6/test_fb04_verified.py` through `application/v2_compiled_run.py`: `VERIFIED`, every D-S6 check `pass`
   (print each with its number: max row residual, energy residual vs tau_E, |ln f_V - ln f_L|, bitwise count of
   recomposed points); outlet beta, h, T, W within S-2's tolerances of `benchmarks/f5/fb04/reference.json`;
   `phase_report` feed and `in` {VAPOR}, `isen` {VAPOR, LIQUID}, claim `exact`.
3. E-F4-5: the +1e6 J/mol formation-enthalpy record: scales, step bounds and verdict unchanged (numbers printed).
4. E-F6-22: a probe whose outlet h lies outside the method's domain fails `stream_point_refused(<connection>)`, not
   `VERIFIED`. Plus one mutation per D-S6 check that fails it (at least checks 1, 2, 4, 5, 7).
5. F0 PASS (nine checks); surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`,
   `tests/test_m07a_surface_chain.py`), `tests/f4`, `tests/f5`, `tests/f6`, `tests/test_t05b_literal.py` (S2-6) pass once in full after the last change;
   registry/catalogue moves registered (I8). ruff, ruff format --check, mypy clean on touched files. Tree clean.

## Not here

The public route, `revision_run.py`, `bundle_v2.py`, replay (SL-18); Amendment 10's `check_admission` sides form
(separate WO, R-1079); SL-12's `run/evidence.py`.

## Stops

As the rules; plus: an F0 move; a **served-digest move** (stop and ask); a reference number missed (report it; do not
loosen a tolerance); a D-S6 check that cannot be made to pass on FB-04 (report which, with the number); a need to
edit `phase/`, `material/`, `methods/` or `orchestrator/` beyond a call (report: those are F5's and F4's). Log each
open choice as `DECISION S3-<n>` in `docs/F6_DECISIONS.md`, isolated in one commit.
