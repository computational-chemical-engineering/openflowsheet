# LINE07-W3-WO2b: `std.conversion_reactor` (ADR 0065 Am. 9, row 4)

Build lane, `opus-engineer` (a new unit model from design-approved equations; residuals, zero flow, coverage). **Do
not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first:
Pre-1.0 policy, Code health, Before any push). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`,
branch `wp/W3`, head **cf3cbd49**. No push. **Never use `git stash`.** Commit named paths only, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log choices as `DECISION W3-WO2b-n` in
`docs/W3_DECISIONS.md`. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`,
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no xdist above `-n 3` (another engineer runs on
wp/PRISMA). Budget about 150k context: at 130k commit what is complete, write where you stopped, end.

**Authority:** ADR 0065 Amendment 9 on wp/W3 (read by section, `grep -n '^#' docs/adr/0065-F6-unit-model-framework.md`;
its Decisions, in particular 9-8 (coverage `units` sub-entries with `reaction` and `key`), and the "Work orders"
table row 4 (`grep -n 'W3-WO2b' docs/adr/0065-F6-unit-model-framework.md`), binding for files and acceptance; open
questions A9-Q2 and A9-Q5 are answered by this WO's measurements); ADR 0065's unit-framework sections for the residual
layout, zero-flow forms (E-F6-9) and coverage (E-F6-4) by section only; `docs/derivations/W3-seider-vcm-registration.md`
§2.1, §2.2 (R-100, F-100 registered doubles), VCM.A1, A5, A14; `benchmarks/w3/zero_flow_forms.json`; X10G §5.4 (the
reactor's coverage rows) in `docs/derivations/X10G-registration.md`; `docs/W3_DECISIONS.md` W3-S1-1..7, W3-WO2a-1..8,
W3-WO2c-1..8.

**Facts:** W3-WO2a PASS (027dd083): grammar, ids `p[name][c]`, `xi[r]`, reactions by reference; W3-WO2c PASS
(cf3cbd49; acceptance logged as W3-WO2c-8): check (3) and check (7) for reacting units, the `reaction_heat_datum`
notice in `run-evidence.json`, all through the `UnitTerms` builder and a test-only reacting unit. X10G (with
`max_components`, coverage classes) is in wp/W3 (main 2dc25d27 is an ancestor). wp/W3 merges main ccaee322 without
conflict; do not merge main in this WO. `std.conversion_reactor` does not exist yet: this WO creates it, and the
test-only reacting unit of WO2c stays a test double.

**Task (row 4):** `std/conversion_reactor.py`; `registry/builtin/std.json`; `benchmarks/f6/coverage-bases.yaml`
(`units` sub-entries with `reaction` and `key`, 9-8); `scripts/coverage_matrix.py` (the generated reaction set);
`benchmarks/f6/coverage-matrix.json` (regenerated, never hand-edited); digest registration (`without_W3` or the
package's existing `without_<pkg>` link, as the surface chain names it); `tests/w3/test_conversion_reactor.py`. Follow
the existing `std.*` unit pattern (heater, flash) for layout and registration. Where Am. 9 is silent, take the reading
that changes no existing byte, log it, carry on; a scientific ambiguity (an equation, a sign, a zero-flow form not
written down): STOP and report.

**Acceptance (row 4, judged on this alone):** (1) rows at the registered doubles: at R-100 every `rx_extent` and
`mole[<c>]` residual exactly 0.0; at F-100 |r| <= 1e-12 x the row's largest |term| (sheet class R); `rx_p` exactly
0.0 at both; (2) unit solves VERIFIED: streams 1, 2 -> R-100 (X = 1, key C2H4, p_spec 151987.5 Pa, `{derived: T}`
363.15 K on 3) -> sink, and stream 6 -> F-100 (X = 0.6, key EDC, p_spec 2634450 Pa, 773.15 K on 7) -> sink; streams 3
and 7 within VCM.A1's 2.016e-7 mol/s per cell and VCM.A5's 1e-8 relative in T; whether the zero cells are bitwise 0.0
is recorded, not asserted; (3) the R-100 and F-100 runs' notices are exactly VCM.A14's three each; (4) zero flow: both
feeds at n = 0 in T mode: `reactor_dormant` present, `S#xform` `not_applicable(zero_flow)`, h_O bitwise stream 1's h,
VERIFIED, Q = 0 within tau_E; duty mode at 0 W: `rx_energy` swapped, VERIFIED; at 1000 W:
`zero_flow_conflict(rx_energy)`; A9-Q2: repeat the dormant solve with a test reaction of nu_key = -3 and record the
bits of xi and n_O (a miss is a finding, not a failure); (5) E-F6-9 with the reactor: block sizes 10/10 (T) and 9/9
(duty), regular at both outlet patterns, equal to `benchmarks/w3/zero_flow_forms.json`; (6) E-F6-4 with X10G §5.4's
rows (built on `composed.pr-c1-v1`, `composed.wilson-ig-v2`, `cubic.pr-v1`; `not_meaningful` on the two
single-component methods), both mutation controls failing; coverage defaults X = 0.05, duty 0 W, p_spec ratio 1 of
`feed.P`; A9-Q5: record whether every generated state stays inside each method's domain (a miss is a DECISION here);
(7) F0 (`python scripts/corpus_identity.py --check`) PASS, surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py
tests/test_m07a_surface_chain.py`), `tests/f6`, `tests/w3` (no new failures), `tests/test_f1_builtin_identity.py`,
`tests/test_perf2_reconstruct.py`, `tests/test_msg_*.py`, `tests/test_m07a_harvest.py`, `scripts/registry_builtin.py
--check`, `scripts/doc_pages.py --check`, support-matrix `--check` 0 problems if the matrix moved, mypy on the new
module, whole-tree `ruff check .` and `ruff format --check .`. Every pin re-pinned once with its cause (registry,
built-in identity, served digests, harvest). A `COMPILER_MODULES` edit: PERF count proof vs cf3cbd49 and one re-pin
with cause; a differing x, value, check, reason or outcome of an existing case is a STOP. Codehealth
`/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main --head HEAD` line, rises logged.

**Report (200-300 words):** head SHA; each acceptance item with its number (residuals, deviations from VCM.A1/A5,
block sizes); A9-Q2 bits and A9-Q5 answer; digests moved (old -> new, cause); test counts; codehealth line;
DECISIONs; what is left.
