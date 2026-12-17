# LINE07-W3-WO9: the row-5 hard recycle (HR), R5.A11 to A17 (Opus)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context (W3 agents have run 235-275k: keep reading narrow, `grep -n` and `sed -n` ranges). At the
cap commit what is complete, write where you stopped in `docs/W3_DECISIONS.md`, end. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, base 0a27a1fb (W3-WO5 judged).
W3-WO8 (PB case) runs beside you on the same branch: touch only `benchmarks/w3/panel/hr/`, `tests/w3/test_row5_hr.py`
and appended entries in `docs/W3_DECISIONS.md`; commit named paths only. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. Do not push. Long runs through
`/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh`, logs under `~/.cache/line07/`.

## Task

W3.1b panel §9 row 10 (`docs/derivations/W3-row5-panel.md`): the HR case. Read §2 (lines 30-38), §4 (lines 81-125),
§6's rows R5.A11 to A17 (lines 139-170), §10 F3, F4, F7 and §11 Q2. Reference values:
`benchmarks/w3/panel/reference.json` (`hard_recycle.states[*]`, `once_through`, `drum_duty_W`, `purge_mol_s`,
`vapor_mol_s`, `drum_beta`); do not regenerate it.

1. **Revisions.** `benchmarks/w3/panel/hr/changeset.json` and `revision.json`, φ as one parameter (the splitter's
   `split_fraction` = 1 − φ to `h5`), feed -> mixer (inlets `h1`, `h5`) -> `std.flash` D (T 330 K, pressure_drop 0) ->
   splitter (`h5` recycle first, `h6` purge) and two sinks; the tear hint on `h5` (pure EDC 30 mol/s, 325 K,
   486360 Pa, other amounts omitted), read by W3-WO4's reader (`docs/derivations/W3-cycle-start.md` W4-D1). Five W3
   records with `cubic.pr-v1` exactly as W3-WO5 made them selectable (follow `tests/w3/test_w3_pr_states.py`'s
   revision builder).
2. **Run φ = 0.1 first** and report its iterations, attempts, wall and the row residuals (Q2's fact) before the other
   two. Then φ = 0.01 and 0.001.
3. **Tests** `tests/w3/test_row5_hr.py`: one test per assertion R5.A11 to A17 at the registered tolerance, measured
   difference in the assertion message. A17's negative control: φ = 0.01 with the splitter's outlets in the order
   `h6`, `h5`.

Facts established: W3-WO5 (0a27a1fb) runs mixer, valve and feeds VERIFIED on the five-component definition with
exact zeros (C2H4, Cl2 here); a point that outputs S at an exact-zero composition is refused (`non-finite Jacobian
entry`, finding W3-WO5-F1, design lane). HR uses no pump; if a run still hits W3-WO5-F1 it is a STOP (report the point).
`cubic.pr-v1` labels every phase FLUID (W3-WO5-F2): A15's "first opening VAPOR+LIQUID" reads as two phases opened at
the drum. W3-WO4's hint seeds are byte-identical starts (C1 50/50 at 00a38fb0); its finding W3-WO4-F1 (a dormant
seed's `h` id) does not apply to a hint with a non-zero amount.

**A16 is a measurement, not a target.** If a φ fails to converge within the caps or 60 s with every unit built and no
refusal, that is the registered Q7 result (§4 "Expected", W3-cycle-start §6 decision rule): record it `failed`, keep
the assertion as a strict xfail citing a finding `W3-WO9-F<n>` with the trace (iterations, attempts, final residual
norm per row block), and do **not** change the start, the caps, the tolerances or the policy. Log iterations, attempts
and wall per φ beside the predictions (4; 218/2290/23014) in `docs/W3_DECISIONS.md`.

## Acceptance (the orchestrator judges on these alone)

- C1 `pytest -q tests/w3/test_row5_hr.py`: 0 failed; R5.A11 to A17 each a named test that passes at the registered
  tolerance, or (A16 and the assertions that read a non-converged φ only) a strict xfail carrying a logged finding.
  List each with its measured difference or the finding.
- C2 Q2's fact reported: the largest molar-flow row residual and its tolerance per φ.
- C3 `tests/f6`, `tests/x08`, `tests/test_t08_w2_*.py`: 0 failed. `scripts/coverage_matrix.py --check` and
  `scripts/corpus_identity.py --check` PASS (no F0 move).
- C4 `ruff check`/`ruff format --check` clean on touched Python. Commits prefix `W3-WO9:`, named paths, trailers
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
  `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Decisions as `W3-WO9-<n>`, findings as
  `W3-WO9-F<n>` in `docs/W3_DECISIONS.md`.

Stops: a refusal in the method or admission layer; a test that passes only with a looser tolerance; any F0 move; any
change to `src/` (WO9 builds a case, not the solver: a route defect is a finding with the failing run, not a fix).

## Report (200-300 words)

C1-C4 with counts; per φ: outcome, iterations, attempts, wall, largest row residual; per assertion the measured
difference or the finding; commit shas; decisions; stops.
