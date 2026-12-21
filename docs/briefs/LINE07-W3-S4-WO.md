# LINE07-W3-S4-WO: K03 §5.3 (e) pinned components in the Newton core (W3 rulings §22), then the Q7 probe

Build lane, `opus-engineer` (Newton core, numerics-adjacent). **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head **c462a449**. Environment, parallelism,
`run.sh`, trailers exactly as `docs/briefs/LINE07-W3-WO3b.md` paragraph 1 (read that paragraph only). No push. **Never use
`git stash`.** Budget **120k context, strictly** (the last two W3 engineers ran to 223k and 268k): at 100k commit what is
complete, write where you stopped under `## W3-S4-WO` in `docs/W3_DECISIONS.md`, end. Do not read the solve trace or
whole files; read W3 rulings §22 (`docs/derivations/W3-round1-rulings.md` line 2215 to ~2400) and the anchors it names.

**The task.** W3 rulings §22.7, work order W3-S4-WO, exactly as written: the `_pinned_components` helper in
`numerics/newton.py` (§22.2 S4-a), its tests (W3S4.A1), K03 §5.3 (e) as Proposed plus the register row (§22.3), the
§17.4 item 4 erratum, then the gates W3S4.A2 to A10 in §22.7's order, ending with the Q7 probe rerun
(`scripts/w3/q7_probe.py` via `run.sh`, its code unchanged). If a gate shows the rule moved something, apply §22.5's
fallback S4-a′ as written and say so; never relax a gate.

**Facts.** At a9708a3f the probe gives P1 PASS, P2/P3 FAIL (LINE_SEARCH_FAILED, 21 `invalid_trial`, rounding steps
|dβ| ≈ 1e-16 at beta_11 and 7.8e-19 at beta_12 refused by `_edge_solve`, `material/model.py:1746`). The specifier's
scratch patch gave `P1 PASS P2 PASS P3 PASS P4 met | CONVERGED VERIFIED, attempts 1, iterations [2]`, n_EDC
134.39773925925928 at 7, 15, 16; start digests 54/54 bitwise; 5 firings on feed-amount spec rows changing no trial
point. These are regression expectations only (W3S4.A2's text), not gates.

**Acceptance (judged on this alone):** W3S4.A1 to A10 each with its number; suites at a9708a3f's counts plus A1's tests
(f5 689/1s/13x; f6+w3+f1 1043/2x; x09+x08 160; surface 2555/28s); F0 PASS 9/9; `COMPILER_SHA256_PIN` unchanged at
4c026e7a; `registry_builtin`, `coverage_matrix`, `doc_pages` `--check` clean; whole-tree `ruff check .` and
`ruff format --check .`; codehealth against c462a449. A moved number, digest or outcome of an existing case is a STOP.

**Report (200-300 words):** head and commits; A1 to A10 with numbers; the census (A9); whether S4-a′ was needed; the
probe summary line; test counts; codehealth; what is left.
