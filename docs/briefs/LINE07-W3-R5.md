# LINE07-W3-R5: ruling, a `dimensionless` nominal and row tolerance in `F6_COMPILED_V1` (DECISION W3-WO3a-R-5)

Design lane, `specifier` (scaling policy; a ruling with a work order). **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`. Write no production code. Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3` (head 62c68f7a or later; W3-WO3c may be
committing code beside you: touch only your ruling section and log lines). Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. No push. **Never use `git stash`.** Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`; at most 3 parallel pytest processes. Budget about 150k context: at 130k commit what is
complete, write where you stopped, end.

**The question.** `F6_COMPILED_V1` (`src/openflowsheet/orchestrator/compiled_policy.py:46`) has no nominal or row
tolerance for kind `dimensionless`, so any `{derived: vapor_fraction}` target on the compiled route raises
`PolicyScalesError` (raised from `application/revision_run.py` / `application/v2_compiled_run.py`). W3-WO3a-R's two
heater quality tests (`tests/f6/test_std_heater_modes.py`) patch the policy locally (DECISION W3-WO3a-R-5,
`docs/W3_DECISIONS.md` ~1707, read it whole). W3-WO3b (ADR 0065 Am. 9 row 5, `grep -n W3-WO3b
docs/adr/0065-F6-unit-model-framework.md`) needs `{derived: vapor_fraction}` 1 on T-100/T-101's tops and 0 on their
bottoms on the route, so it cannot run without this. Changing the policy moves its identity (policy digest; say which
pins, served digests or F0 items move, measured on the tree, not assumed).

**Rule on:** (1) the nominal and the row tolerance for `dimensionless` (β is a molar vapour fraction in [0, 1]; the
residual form is §17 Q-S1-3's: n_V − β n in mol at an interior β, Σ W − 1 at an edge), with the reason from the
policy's existing kinds and their registration (find where F6_COMPILED_V1's values were registered: ADR 0065, PERF or
F6 decisions; `grep`); (2) a new policy version or an amendment of v1, and what that does to identity and replay of
existing bundles; (3) whether the local patches in the two heater tests are then removed. If this changes numerics or a
frozen interface, name the ADR amendment (0065 Am. 9 or a new one) and put its text on W3's card batch.

**Output:** a section §18 in `docs/derivations/W3-round1-rulings.md` (rulings, reasons, measured identity effect); a
work order W3-R5-WO (files, exact acceptance: which tests, which pins re-pinned with cause, F0) small enough to fold
into W3-WO3b if you judge so (say which); a DECISION line in `docs/W3_DECISIONS.md`. Report 200-300 words.
