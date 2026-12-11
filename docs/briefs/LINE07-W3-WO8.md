# LINE07-W3-WO8: the row-5 phase-boundary case (PB), R5.A1 to A10 (Opus)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context (W3 agents have run 235-275k: keep reading narrow, `grep -n` and `sed -n` ranges). At the
cap commit what is complete, write where you stopped in `docs/W3_DECISIONS.md`, end. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, base 0a27a1fb (W3-WO5 judged).
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. Do not push. Long runs through
`/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh`, logs under `~/.cache/line07/`.

## Task

W3.1b panel §9 row 9 (`docs/derivations/W3-row5-panel.md`): the PB case. Read §2 (lines 30-38), §3 (lines 40-80),
§6's rows R5.A1 to A10 (lines 139-160), §10 F5, F6 and §11 Q3. Reference values: `benchmarks/w3/panel/reference.json`
(`phase_boundary.states[*]`, `P_star_Pa`, `T_star_K`); do not regenerate it.

1. **Revisions.** `benchmarks/w3/panel/pb/changeset.json` and `revision.json`: one public-route v2 revision per state
   PB-A..PB-E (feed F9 -> valve V -> `std.flash` D (pressure_drop 0, Q = 0) -> two sinks), on the five W3 records with
   `cubic.pr-v1` exactly as W3-WO5 made them selectable (profile `w3`; follow `tests/w3/test_w3_pr_states.py`'s
   revision builder rather than re-deriving it). The hint (§3 "Starts": `initialization_hint` on `s10`, amounts = F9's,
   T 277.27 K, P 1013250 Pa) is a second change set (W3-WO4's reader, `docs/derivations/W3-cycle-start.md` W4-D1).
2. **Tests** `tests/w3/test_row5_pb.py`: one test per assertion R5.A1 to A10 with the registered tolerance, the
   measured difference printed in the assertion message. Classes per §2's last paragraph (X08-WO4's map). NC-PB (A9):
   iteration cap 1 via the test double used in `tests/f5/test_boundary_diagnostics.py` (X08-WO4-B).
3. **Q3 / F5 fact.** Report whether PB-C's drum point carries `near_threshold` on the C > 1 path. If it does not, R5.A4
   is a strict xfail `not_yet_built(X08 carrier)` with a finding, **never** a pass (F5's default).

Facts established: W3-WO5 (0a27a1fb) runs mixer, valve and feeds VERIFIED on the five-component definition with exact
zeros; a point whose outputs include S at an exact-zero composition is refused (`non-finite Jacobian entry`,
finding W3-WO5-F1, design lane). The flash point is PH and does not output S; if any PB run nevertheless hits
W3-WO5-F1, that is a STOP (report the point and the refusal, do not work around it). `cubic.pr-v1` labels every phase
FLUID (W3-WO5-F2): read "signature LIQUID / VAPOR+LIQUID" in A1, A5 as the drum's phase count and the outlets' amounts
by the reading of DECISION W3-WO5-4 (state it in a DECISION if you need more than that).

## Acceptance (the orchestrator judges on these alone)

- C1 `pytest -q tests/w3`: 0 failed; R5.A1 to A10 each a named test that passes at the registered tolerance, or a
  strict xfail carrying a logged finding id (only for A4 under F5, or a predicted class the route does not give: a
  class mismatch is a finding, never a loosened assertion). List each with its measured difference or the finding.
- C2 Each run within 60 s wall (§3 Budget); iterations, attempts, wall per run in `docs/W3_DECISIONS.md`.
- C3 `tests/f6`, `tests/x08`, `tests/test_t08_w2_*.py`: 0 failed. `scripts/coverage_matrix.py --check` and
  `scripts/corpus_identity.py --check` PASS (no F0 move).
- C4 `ruff check`/`ruff format --check` clean on touched Python. Commits prefix `W3-WO8:`, named paths, trailers
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
  `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Decisions as `W3-WO8-<n>`, findings as
  `W3-WO8-F<n>` in `docs/W3_DECISIONS.md`.

Stops: a refusal in the method or admission layer; a test that passes only with a looser tolerance or a changed
expected class; any F0 move; any change to `src/` beyond what a test fixture needs (WO8 builds cases, not the solver:
a route defect is a finding with the failing run, not a fix).

## Report (200-300 words)

C1-C4 with counts; per assertion the measured difference or the finding; Q3's answer; commit shas; decisions; stops.
