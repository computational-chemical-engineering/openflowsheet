# LINE07-PERF-5a: P1-6's precondition probe (no code) and the identity cost of the wrap (opus-engineer)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 100k context: read by `sed -n` range and `grep -n`; never read a log, a sample file or a bundle whole.
Report 200-300 words. **This WO writes no production code**: a probe, a DECISION record, a recommendation, then stop.

Authority: card `ofs-line07-perf-gate` VERIFIED A. Design: `docs/derivations/PERF-plan.md` §5 "P1-6" (:347-365), §2
(I1-I8), §8 row PERF-5 (:422), OQ-6 (CoolProp-HEOS excluded).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/perf`, branch `wp/PERF` (head a7a3501f, local). Run
with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts:tests OPENBLAS_NUM_THREADS=1
MKL_NUM_THREADS=1 OMP_NUM_THREADS=1`. Probe scripts live in your scratchpad, not the repo. One commit only: the
DECISION section `## PERF-5a` appended at the end of `docs/PERF_DECISIONS.md` (one `Edit`), prefix `PERF-5a:`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Do not push. No timing-mode run. Long runs through
`.claude/skills/line07/run.sh <name> <cmd>` in the background. K0d/K0e work in `.claude/worktrees/k0`: do not touch it.

## Facts

- P1-6 (plan §5): wrap the delegated legacy provider that `methods/compose.py` `compose` (:171) builds, per call, in
  `thermo/cache.py` `ExactPropertyCache` (:146; `evaluate_phase` :167, `flash` :183; key `_property_key` :216,
  `_flash_key` :228; `tests/test_k02_cache.py` proves a one-ulp miss). Evidence: FB-04 warm, IAPWS-95
  `evaluate_phase` 135 of 167 ms, 260 calls, at most 143 distinct per provider instance (plan §4).
- **Identity cost (new, not in the plan):** `openflowsheet/methods/compose.py` is in `COMPILER_MODULES`
  (`compile/structure_v2.py:84`, 55 modules; it is the 19th entry printed by `sed -n 84,140p ... | grep -n compose`).
  A wrap there moves `compiler_sha256`, hence `model_version`, hence the certificate and structural digests of every
  v2 row, as PERF-2 did (I4, DECISION PERF-2-3), and the PERF-2b reconstruction (`benchmarks/perf/reconstruct.py`:
  registered moves :19-23, `compiler_sha256` reversal :170, :251, :668, :703; `without_PERF2` :937) would need a second
  registered move. Whether `thermo/cache.py` is in `COMPILER_MODULES` you check.
- Dispatch on the wrapped type exists at least at `methods/delegated_face.py:287` (`isinstance(method,
  ComposedProvider)`) and `methods/legacy_adapters/coolprop_heos.py:35`; search for more along the v2 route and the
  verifier.

## Task (probe, then stop)

1. **Preconditions (plan §5 P1-6 (i)-(iii)).** (i) Every `isinstance`/type dispatch on the delegated provider object
   along the v2 route, the verifier (`verify/`), `delegated_face`, the adapters and `compose` itself, with `file:line`
   and whether a wrap breaks it. (ii) Per class purity: for IAPWS-95, SYN-001, PR-C1 and Wilson, a scratch script
   that calls `evaluate_phase` (and `flash` where the class has it) twice at the same request and context, in one
   instance, and compares result bytes (state the comparison: every float by bit pattern, arrays by dtype, shape and
   bytes); CoolProp-HEOS stays out (OQ-6), say why in one line. (iii) Which of `evaluate_phase`/`flash`
   `ExactPropertyCache` can serve for each class, and whether its key covers every input each class reads (I1:
   implementation and data hashes, components, convention, state, phase/branch policy, derivative order, accuracy).
   (iv) On F1 (FB-04) warm, the IAPWS calls per provider instance and the distinct count (count mode or a counter in
   the scratch script), to confirm or update 260/143.
2. **Placement and identity cost.** List the placements that satisfy (i)-(iii): at minimum (a) inside `compose`
   (moves `compiler_sha256`; say which digests move and what the reconstruction would need: a second registered
   move, a `without_PERF5` registry check); (b) any placement outside `COMPILER_MODULES` that still wraps per
   composition (for example where the composed provider is consumed, if that module is not listed), with the
   module's `COMPILER_MODULES` status. For each: the digests that move, the I2 scope (one composition; solver's and
   each verifier fresh composition separate), and the expected saving on FB-04 warm.
3. **DECISION record** in `## PERF-5a`: the findings with numbers, a recommended placement with its reason, and the
   alternative. No code change.

## Rejected (do not reopen)

A cache shared across compositions or across the solver/verifier boundary (I2); a quantized or toleranced key (I1);
CoolProp-HEOS in scope (OQ-6); writing the wrap in this WO.

## Acceptance

The four preconditions answered with `file:line` anchors and measured bytes-equality results per class; the IAPWS
call and distinct counts on F1 warm; the placement table with digests moved per option; one commit, docs only.

Stops (report, do not choose): a class whose repeated answers are not bit-equal (record which, keep it out); a type
dispatch that no placement survives; no placement outside `COMPILER_MODULES` exists (then say so: the orchestrator
decides with codex whether the compiler move is worth it).

## Report (200-300 words)

The commit; the dispatch sites; purity per class; the counts; the placement table and the recommendation; the open
point for codex.
