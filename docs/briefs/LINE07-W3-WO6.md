# LINE07-W3-WO6: the Seider VCM case, steps 0 and 1 (typed refusals; the case files and the Q7 probe)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`
(read it first). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head **d6738078**.
Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. No push. **Never use `git stash`.** Environment,
parallelism, `run.sh` and the 150k budget exactly as `docs/briefs/LINE07-W3-WO3b.md` (paragraph 1; read that paragraph
only). At 130k: commit what is complete, write where you stopped under `## W3-WO6` in `docs/W3_DECISIONS.md`, end. Log
choices as `DECISION W3-WO6-n` there.

**The task.** W3 registration (`docs/derivations/W3-seider-vcm-registration.md`) §14 row 6: the case. This work order
covers step 0 and step 1 only, then **stops for the orchestrator's judgment** (W3-cycle-start §6: "the orchestrator judges
it before WO6 continues"). A1 to A17 in `tests/w3/test_seider_vcm.py` are a later brief.

**Step 0 (one isolated commit, "W3-WO6 step 0: typed refusals", before any case file):**
- FINDING W3-WO3b-F1 (`docs/W3_DECISIONS.md` ~line 1992): at an X-form βP point with tiny negative dormant amounts
  (±1e-13 after a `np.linalg.solve` step), `S_top#xp` raises `KeyError: 's'` at `material/model.py:1418`
  (`spec_target(dict(p.spec)[name] ...)`). Make it a typed `DomainError` (an existing catalogued code; name the one
  you choose as DECISION W3-WO6-1) with a test that reproduces the state (the all-dormant top+bottom pattern of
  `tests/w3/test_component_separator.py` item (2), or a direct construction).
- FINDING W3-S3-F1 / Q-S3-3 (W3 rulings `docs/derivations/W3-round1-rulings.md` §21.10 and row Q-S3-3, ~line 2199):
  `composed.wilson-ig-v2` TP X-form point with a LIQUID candidate raises untyped `DomainError ... unknown_property: ['v']`
  at `material/model.py:913`. Measure Q-S3-3 first (the `std.heater` coverage case with `{derived: T}` on that method
  through `run_case`; quote the status), then make the failure the typed
  `construct_unavailable(property:v:composed.wilson-ig-v2, F4-WO4)` that X10G.C15 already pins for the pump, with a test.
- `material/model.py` is a CH07 target: grow it only as needed; log the codehealth delta. If either fix moves
  `COMPILER_SHA256_PIN` (`tests/f6/test_structure_v2.py:236`, f120257c), re-take it by measurement at the commit's own
  head (DECISION LINE07-W3-S3-WO-1's form) and quote old -> new; no other table digest, registry digest or F0 row may move.

**Step 1 (W3-cycle-start `docs/derivations/W3-cycle-start.md` §6; read §6 and §4 only):**
- Write `benchmarks/w3/changeset.json` and `benchmarks/w3/revision.json`: the case as registration §2 states it (units,
  connections, stream numbering 1-16, mixer inlet order 3 then 16 (F3), the tear hint at stream 16 with §8's seed: pure
  EDC 201.59660888888889 mol/s, 363.15 K, 4.8 atm, liquid; method `cubic.pr-v1`; records `benchmarks/w3/components.yaml`).
  Follow how `scripts/slice_e2e.py` builds `x08-decanter` (:1066) for the change-set form. The book's values are never a seed.
- Write `scripts/w3/q7_probe.py` (one summary line; log in a file; run through `.claude/skills/line07/run.sh`) and run it.
  Gates P1 to P4 exactly as §6's table; the decision rule as §6 states it. A typed refusal is not a Q7 result: report it
  with the construct and stop. **Do not change the registered start, a tolerance or a budget to make a gate pass.**
- Measure and quote **Q-S2-2** (W3 rulings ~line 1975): does the C_active > 1 dew edge at stream 7 certify in the
  flowsheet? A refusal or FAILED there is a finding, not a re-pin.
- Also quote: iterations, contract attempts, wall (compile, solve, certify), and the six `reaction_heat_datum` notices
  as the run emits them (VCM.A14's set; a difference is a fact, not a fix).

**Acceptance (judged on this alone):** step 0: both refusals typed, each with a passing test, Q-S3-3 quoted; step 1: the
two case files committed, P1 to P4 each with its number (or the typed refusal and its construct), Q-S2-2 quoted;
`tests/w3`, `tests/f6`, `tests/f5`, `tests/x09`, `tests/x08` no new failures against d6738078's baseline (f5 689/1s/13x;
f6+w3+f1 1035/2x; x09+x08 160); surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`)
2555/28s or more; F0 (`scripts/corpus_identity.py --check`) PASS; `scripts/registry_builtin.py --check`,
`scripts/coverage_matrix.py --check`, `scripts/doc_pages.py --check` clean; whole-tree `ruff check .` and
`ruff format --check .` (DECISION LINE07-PUSH-LINT-1); codehealth line
(`/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main --head HEAD`, and against d6738078).
A moved number, digest or outcome of an existing case is a STOP.

**Report (200-300 words):** head SHA and commits; step 0 (codes chosen, Q-S3-3, pin moves); P1 to P4 with numbers and
the decision-rule outcome; Q-S2-2; iterations/attempts/wall; notices; test counts; codehealth lines; DECISIONs; what is left.
