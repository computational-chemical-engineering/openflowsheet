# LINE07-PERF-2c: PERF-2b's manifest, the harvest rows and the lint pass (sonnet-implementer)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first,
especially "Evidence manifest and the harvest"). Budget about 80k context: read by `sed -n` range and `grep -n`; never
read a bundle, a log or `benchmarks/t08/support_envelope.yaml` whole. Report 150-250 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/perf`, branch `wp/PERF` (head 6c093f2b, local). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts:tests OPENBLAS_NUM_THREADS=1
MKL_NUM_THREADS=1 OMP_NUM_THREADS=1`. Commit named paths only, prefix `PERF-2c:`, trailers `Co-Authored-By: Claude
Opus 5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Do not
push. No `src/` change. No change to `benchmarks/perf/reconstruct.py`, `regenerate.py` or `run.py` beyond what
`ruff format` or a lint fix that cannot change behaviour does (an unused import, an annotation); anything else is a stop.

## Facts (all measured; source `docs/PERF_DECISIONS.md` "## PERF-2b", "PERF-2b resume results")

- Commits: a628a193 (strict judge), bea1f160 (the proof: `benchmarks/perf/regenerate.py`, `benchmarks/perf/reconstruct.py`,
  `tests/test_perf2_reconstruct.py`), 6c093f2b (resume results).
- Strict judge: P0 sets `PASS rows=31 expected=31`; P0 plus count-run3 `FAIL` on 17 pairs (22 certificate, 20
  structural differences): the raw drift, kept.
- Proof: `p0 integrity: bundles=348 failing=0`; pack `keys=22 listing_sha256=ad2d52d8bf66ccb35535844e0a1066cd7916600dab2092605c21c8e43266c316`
  (ignored, `evidence/PERF/3e5620f198fc/reconstruct/artifacts/pack`); `PASS reconstruction affected=22 F1=7 F5=6 F5D=1
  S1=5 X2=3 reversed_leaves=362 failures=0`; `PASS controls caught=5/5`; without_PERF2 registry_sha256 498ce425 ->
  1b705c14, snapshot 384910f3.
- Tests: `pytest tests/test_perf2_reconstruct.py tests/test_perf2_ab.py tests/test_f1_builtin_identity.py` 22 passed;
  `scripts/registry_builtin.py --check` clean, 94 descriptors.
- Open for codex (record as limitations, not as failures): PERF-2b-1 (the sample's certificate digest hashes
  `json.dumps(as_document(), sort_keys=True, default=str)`, not the canonical bundle bytes, so preimages are
  regenerated); PERF-2b-2 (the registered derived-leaf list, including `sides[].method_set_sha256`).

## Task

1. Lint on the touched files: `ruff check`, `ruff format --check` and `mypy` (the repo's config) on
   `benchmarks/perf/reconstruct.py benchmarks/perf/regenerate.py benchmarks/perf/run.py tests/test_perf2_reconstruct.py`.
   Fix only formatting and behaviour-free lint; if anything is changed, rerun `pytest tests/test_perf2_reconstruct.py`
   (the pack is present; it takes about 10 min, run it through
   `.claude/skills/line07/run.sh perf2c-tests <cmd>` in the background) and require all passed. One commit if anything
   changed.
2. The manifest `evidence/PERF/bea1f160feaf/manifest.json`, status
   `implemented`, modelled on `evidence/PERF/3e5620f198fc/manifest.json` (same keys; read it by `python -c` printing
   its keys and one check). Commit = bea1f160's full SHA. Commands: the three of "PERF-2b resume results" plus
   `run.py --identity` strict. Checks with ids (for example PERF2B-STRICT, PERF2B-INTEGRITY, PERF2B-RECON,
   PERF2B-CONTROLS, PERF2B-WITHOUT, PERF2B-TESTS) and the numbers above; artifacts: the pack listing SHA and the
   check log path; limitations: the two codex points and "the strict cross-revision judge still fails on the raw
   drift by design". `review` as in the PERF-2 manifest (not reviewed). No angle-bracket values.
3. The harvest step of `docs/LINE07_RULES.md`, in the same commit as the manifest, following the precedent commit
   65d52f34 (`git show 65d52f34 -- benchmarks/t08/support_envelope.yaml tests/test_m07a_harvest.py
   tests/test_t08_w2_support_envelope.py docs/support-matrix.md | head -120`): the rows in
   `benchmarks/t08/support_envelope.yaml` (sha256 of each item's UTF-8 text, class and note in the same style),
   `HARVEST_SIZE` with its comment line, `python scripts/t08_support_matrix.py --emit`, then
   `pytest tests/test_t08_w2_support_envelope.py tests/test_m07a_harvest.py` passing.

## Acceptance

Lint clean on the four files; the manifest exists with status `implemented` and no angle-bracket values; the two
harvest tests pass; `git status` clean except ignored files. Stops (report, do not choose): a lint fix that would change
behaviour; a mypy error you cannot fix without a behaviour change; a harvest test that fails for a manifest other than
this one.

## Report (150-250 words)

Commits; lint result; the manifest path and its check ids; the harvest numbers (old and new `HARVEST_SIZE`); test
counts.
