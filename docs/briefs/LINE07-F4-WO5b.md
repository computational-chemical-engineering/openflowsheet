# LINE07-F4-WO5b (W2): `cubic.pr-v1` composed into `MaterialModel` (Q-WO5-1), E-F4-7's callback half, Q9.A4/A7

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context** (the last two agents ran to 260k): at the cap commit what is complete, write in
`docs/F4_DECISIONS.md` where you stopped, end. No push. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head 3f2d9f8a). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. Another engineer works at the same
time in `.claude/worktrees/x08-f5w1` on `src/openflowsheet/phase/` (stability, trials); do not edit `phase/` and do not
touch that worktree.

## Facts (F4-WO5, judged PASS 2026-12-04; `docs/F4_DECISIONS.md` § F4-WO5)

- The face `src/openflowsheet/methods/phase_model.py` (7fc2e877); `methods/cubic_pr.py` as a `NativeMethod`
  (a3783b9a); X08 records `benchmarks/x08/components.yaml` with `pr_kij` rows; E-F4-1 (iii) 77-row difference record;
  E-F4-7 measured on vectorised evaluation only: 75.7 vs 8364 µs/point, ratio 0.0090 (bar 0.1), **the CasADi callback
  not in the loop**.
- `compose` accepts delegating methods only (F4-WO5-2); no native convention, ELEMENTAL-ref-v1 only (F4-WO5-3);
  Q9.A4/A7 moved because no C = 1 v2-compiled run on `cubic.pr-v1` is admitted (F4-WO5-7, `docs/F4_DECISIONS.md:382`);
  Q-WO5-1 at :396.
- `compose.py` is not in v0.6.0 (checked: `git show v0.6.0:src/openflowsheet/methods/compose.py` fails), so moving
  the four composed methods' `self_sha256` touches no released identity. It does move values recorded in 0.7's dev
  line: the FB-04 G17 strings (`docs/F8_DECISIONS.md` FR2: model_version, structural, R0, state) and the slice's
  packaged water record (`scripts/slice_e2e.py`).

## Task

1. A `NativeMethod` dispatch so a lock composes `cubic.pr-v1` into `MaterialModel` (ADR 0063 D7,
   `docs/adr/0063-F4-property-methods.md:136-148`: one CasADi callback per method over N stacked points, block-diagonal
   Jacobian; procedural points solve inside the callback). **Prefer a route that leaves the four existing composed
   methods' `self_sha256` unchanged** (e.g. the dispatch outside the hashed bytes). If none exists, move them once,
   register every moved value in the same commit (registry pins, `tests/test_t08_w2_surface_digest.py`'s
   `without_<pkg>` pattern, the FB-04 strings), and log a DECISION naming each old and new value.
2. A records profile so a lock can hold the X08 records (W, H, HO and the `pr_kij` set).
3. **E-F4-7 in full** (:189-190): N = 300 PH points, values plus Jacobian, **through the callback**; batched per point
   ≤ 0.1 × unbatched; delegating methods ≤ 1.05 ×; median of 5; numbers in `docs/F4_DECISIONS.md`. Risk 4 (:233): a
   miss is a STOP and an architect question, never a tuned bar.
4. **Q9.A4 and Q9.A7** (:213-221) on a C = 1 v2-compiled run on `cubic.pr-v1` (pure W), or a logged reason why still
   not admitted.

## Acceptance (judged on these alone)

E-F4-7 through the callback as above; Q9.A4, A7 or the logged reason; `tests/f4`, `tests/test_f1_*`, the surface suites
(`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`); `scripts/registry_builtin.py
--check`; `python scripts/slice_e2e.py` SUMMARY PASS 8/8 (moved values registered, not relaxed); F0
`scripts/corpus_identity.py --check` PASS; ruff clean. Commits `F4-WO5b: ...`, named paths.

## Report (200 to 300 words)

Commits; the route and whether any `self_sha256` moved (old -> new); E-F4-7 ratios; Q9 outcome; slice_e2e; F0.
