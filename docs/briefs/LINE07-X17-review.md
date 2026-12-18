# LINE07-X17-review: reviewer pass on wp/X17 (transport properties)

Lane: design (`reviewer`), once for the package. Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`.
**Do not spawn sub-agents yourself.** Do not edit source. Write `docs/reviews/X17-review.md` in the worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x17` and commit that one path (trailers `Co-Authored-By:
Claude Opus 5.5 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`).
No push. Never use `git stash`. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts` and `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; serial.

**What to review:** `git diff ec3569d7..f49a1dc0` on wp/X17 (ec3569d7 = main merged into the branch). Code:
`methods/vocabulary.py` (vocab-v2), `schemas/units.json` and the kinds, `methods/transport/{kinetic_gas,coolprop,
results}.py`, `methods/compose.py` (per-(item, family) routing), `application/stream_table_format.py`,
`cli_streams.py`, `bindings/mcp.py`, `resources.py` (package data), `benchmarks/x17/x17-transport-v1.json`,
`records/rights-register.json`, `tests/x17/`, the chain link c_18 `without_x17`, the re-pinned tests. Authority:
`docs/derivations/X17-registration.md` (decisions 1-4, §4 forms, §6 tolerances, §7 codes, §8 assertions, §12), the X17
amendments of ADR 0062/0063/0068 and ADR 0019 Amendment 20. Decisions: `docs/X17_DECISIONS.md` (X17-WO1-1..9,
WO2-1..7, WO3-1..10, WO4-1..6, WO5-*). Evidence: `evidence/X17/874acc1c.../manifest.json`.

**Facts (engineers; orchestrator spot-checked):** A1-A3 worst 6.7e-16 vs 1e-10; A6 exact; E4 negative control fails A2
at all mixtures; B1 μ 7.388 %, λ nonpolar 8.248 %, polar 30.98 % (not gated); orchestrator: reference G-Ar-300 μ 1.05 %
off CoolProp, Eucken identity 1.00000000002; every re-pin preceded by a bitwise proof (F5, PERF fresh, FB-04) and named
cause (vocab-v2; S-KG descriptor; compose.py; resources.py PACKAGED); served list 46ab5311 -> 0b168aaa,
`without_x17` restores 46ab5311; surface suites green at each WO head.

**Questions, in this order:**
1. Numerics: do `kinetic_gas.py` and `coolprop.py` implement §4 and decision 1 exactly (Chung/Lucas/Wilke/Mason-Saxena
   forms, Neufeld Ω, units, branch fixing in S-CP)? X17-WO2 question 1: Lucas F_P for a polar component with Z_c >
   0.292 is undefined and S-KG would serve NaN; no registered component reaches it: rule (a refusal code, or a
   documented limit).
2. Output-only (decision 2 (e)): can any residual, Jacobian, certificate or stored state read a transport item? Is the
   `transport=False` document byte-identical to main's for every route?
3. Routing (decision 2 (d), X17-WO3-1/6, X17-WO4-2): μ and λ go to S-CP and Đ to S-KG by the constant `ASSIGN`, so
   S-KG's μ and λ are unreachable from the stream table and TH-C1's steam under R4's assignment is refused (s05 water
   lacks critical constants). Is that what decision 2 and decision 4 mean for 0.7? State the exact change if not.
   X17-WO3-4: no-state refusal reuses `transport_out_of_domain(..., state, ...)`: acceptable or a new code?
4. Records and rights: the four rights rows (coolprop, nsrdsnbs10, symmetry, lucas1981) on the F3 ruling round 1
   reading: confirm or correct (the design-lane rights check owed by ruling LINE07-X17-WO1-R2); NOTICE's X17 section.
   Q1 (dipole table unread): acceptable as a stated limitation?
5. ADR 0019 Amendment 20 says the served tool list does not move; decision 4 says it does: give the corrected text.
6. The manifest: does it claim more than the evidence?

**Output:** must-fix / should-fix / note, each with `file:line` and a failing scenario; rulings for 1, 3, 4, 5 with
exact changes; a verdict line "X17 review: N must-fix". 200-300 words in your reply; detail in the file.
