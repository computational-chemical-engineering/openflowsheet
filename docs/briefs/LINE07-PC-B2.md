# LINE07-PC-B2: premise-check location tables for F6-WO7 and F5-W3 (recon)

Rules: `docs/LINE07_RULES.md`. Read-only work. Do not spawn sub-agents yourself. Read F6 code on branch `wp/F6-WO3`
(worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6wo3`; it is main plus `src/openflowsheet/expressions/`)
and F5 code on `main` (`/home/eajfpeters/Code/OpenFlowsheet`). Edit and commit nothing. Write your two tables to
`/tmp/claude-1000/-home-eajfpeters-Code-OpenFlowsheet/3c0ddde4-bb03-4fb8-8865-67e4758c08ec/scratchpad/PC-B2.md` and
return a report of at most 300 words (the tables stay in the file).

## Task

For each work order, one row per premise the ADR text makes about code, columns `premise | where (file:line) | holds /
differs / absent | one-line note`. You locate; you do not judge design or numerics. "Absent" is expected for the new
pieces; what matters is the seams they plug into.

### A. F6-WO7 Constructs and controller (ADR 0065 D10 lines 320-340, D11 lines 342-355; exits E-F6-14 line 551,
E-F6-18 line 567; WO table line 602; Q5.R9, Q5.A11, Q5.A12 in `docs/roadmap/foundation-rulings.md` lines 882, 976,
987; the sheet method `docs/derivations/F6-std-seed.md` §2)

1. ADR 0062 D9's constructs (energy connection `~Q`/`~W`, signal `~s`, probe `{probe: target}`, parameter sink,
   specification sink): where they are parsed and validated in revision v2 (`revision_v2/`), and every place that
   raises `construct_unavailable(..., F6)` today (file:line each).
2. How the v2 compile path (`units_v2/compile.py`, `compile/structure_v2.py`, `application/v2_compiled_run.py`) binds
   connections, so an energy or signal connection can become one shared variable; ADR 0001 D4.1's sign convention in
   code if any.
3. `manipulable` parameters: where a parameter is declared manipulable (manifest / unit declaration schema) and read.
4. Specification v2 targets and their rows: where a Specification's pinned value enters a row, so a sink can replace it
   with `~s`; `parameter_binding_conflict` and ADR 0066 D5 time inputs (exists or absent).
5. F1 discrete coordinates: how `zero_flow_form` and `phase_routing` are registered as discrete coordinates (file:line),
   and the attempt loop that opens a coordinate value and transitions between values (the phase-attempt controller for
   v2 runs, F5-S2b), so `controller_regime` can follow the same pattern; how adjacency between coordinate values is
   declared; how near-threshold flags and notices are emitted.
6. `mode_unsupported` and its existing variants; D2 validation rules for unit parameters (where `out_min <= out_max`
   would go).
7. Existing `std.*` units with ports of kind signal or energy, if any; `std/heater.py` duty specification and its
   outlet-T derived target; how a `std.*` unit is registered (`registry/builtin/std.json`).
8. Verifier: where checks are registered (`verify/checks.py`, the certificate), the pattern for a judged check outside
   the residual with `not_applicable(...)` reasons; whether `heat_direction`, `heat_ports`, `heat_curve`, `heat-v1`
   exist anywhere; the policy's `temperature` tolerance and tau_Q (`solve-policy`).
9. The `stream_point` check (D11 last paragraph) exists already (S3): file:line.
10. `MaterialModel` PH point evaluation usable for a post-solve heat curve (function name).
11. Any `pid` or `controller` code anywhere in `src/` (legacy v1 included).

### B. F5-W3 Generalised controller forced (ADR 0064 D3 and the line note line 143; exit E-F5-2 line 119; "Alternatives
rejected" line 107)

1. The v2 attempt loop (F5-S2b) and the dispatch rule of D3 (two-candidate points take their openings from the
   provider's TP flash): files and functions.
2. The "generalised controller" in code: does a code path exist that runs the general controller instead of dispatch
   (a flag, a policy member, a function), or only dispatch? `tests/f5/test_stab1_coverage.py:518` mentions it: quote.
3. E-F5-1's decision-equivalence test (dispatch path over the corpus): file, how it compares R0 sequences and bitwise
   floats, its runtime class (how many cases, slow marker?).
4. What "every two-candidate point" means in the code: how a point is classified as two-candidate.
5. The F5 manifest `evidence/F5/bc6bbfc5*/manifest.json` (full path) limitations[4] verbatim and the E-F5-2 entry.
6. Any existing test seam pattern in the repo for forcing an internal path (monkeypatch fixture, env var, private
   argument): two examples with file:line.

## Report

Per work order: counts of hold / differ / absent, each "differs" in one line, and anything that would stop a brief.
For F6-WO7 also: your estimate of how the WO splits into parts of about 150k context each (by seam, not by guess of
difficulty). At most 300 words.
