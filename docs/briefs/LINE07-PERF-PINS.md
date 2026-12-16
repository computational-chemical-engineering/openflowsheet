# LINE07-PERF-PINS: why PERF's exact pins differ on CI's default-install (opus-engineer)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Work in the worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/perf` (branch wp/PERF, head d9952e27); commit named paths
there; log DECISIONs in `docs/PERF_DECISIONS.md`; do not push. Budget about 150k context. Report 200-300 words.
Local runs: export `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`; interpreter
`/home/eajfpeters/Code/OpenFlowsheet/.venv/bin/python` with `PYTHONPATH=src`. Long runs: write the log to a file,
read only its summary.

## The question

wp/PERF's exact pins hold on TR09 and on CI's `check (ubuntu-latest)` leg but not on CI's `default-install` job, which
is the same platform (x86-64 Linux, ubuntu-latest), the same `requirements.lock` versions (as constraints, `pip install
-c requirements.lock -e '.[dev]'`, no `server` or `coolprop` extra) and the same thread pins, running the whole suite
in one process (`python -m pytest -q -rs`; `check` runs `scripts/check.sh` -> `pytest -q -rsfE`). Find the cause, and
fix it at the cause. Two classes are possible, and they lead to opposite actions:

1. A test defect: a pin that depends on test order or process state (a module-level cache, a counter, a context
   variable left set by an earlier test, an exact-reuse store not reset). Fix: isolate the test, not re-pin it.
2. A solver or harness defect: the same inputs giving different floats or a different evaluation sequence in the same
   environment. That is a STOP: report it with the evidence; do not fix numerics.

An environment difference that legitimately changes the numbers (an installed distribution recorded in the bundle,
for example) is a third possibility; if so, show exactly which recorded field differs and why.

## Facts (CI run 49675451620 at 7147af24; logs `~/.cache/line07/perf-ci-*.log`, grep them)

- `tests/test_perf2_ab.py::test_perf2_a_b_and_exact_counts_on_f5` (:199): `drum_on == [PR_DISTINCT] * 3` with
  PR_DISTINCT 5628 (:45). Measured: default-install [6691]*3; ubuntu-latest check passes; arm 5140, macOS 5169,
  Windows 5654 (other platforms: platform differences are allowed by ADR 0080 :35/:38; not your question).
- `tests/test_perf2_reconstruct.py::test_the_canonical_certificate_digest_is_the_bundles_bytes` (:361): default-install
  certificate_sha256 8d62724d51d47d3b8e83a1e1ae14421968b3ed34da283c630559d478777d9006 against de76bd5186d9...c41c7
  (`VR_MOVED` or the head samples). Its samples come from a fresh child process (`fresh` fixture, the PERF runner
  under `taskset`), so in-process order cannot explain this one by itself. Unknown: whether x_sha256 also differs
  (the certificate assertion fires first).
- `test_a_new_sample_set_meets_the_presence_rules`: default-install `differing=F1:cold,F1:replay,F4:cold,F5D:cold`
  against the expected `F1:cold,F1:replay,F5D:cold` (F4:cold also differs there).
- Rejected: CoolProp's absence. Locally, `test_perf2_ab.py -k exact_counts_on_f5` with `sys.modules["CoolProp"] = None`
  (a `-p` plugin) passes with 5628.
- Locally the five PERF modules pass at 7147af24 (92 passed) with the thread pins; without them the `fresh` fixture's
  F1 replay is `compatible_reproduction` (an environment fact, already known).

## Suggested first probes (cheapest first; your judgment)

- Reproduce default-install locally: a fresh venv in your scratch dir with `pip install -c requirements.lock -e '.[dev]'`
  (no extras), then the three tests alone, then the three tests after the full suite's earlier modules (or with
  `-p no:randomly` and the CI order). This separates environment from order.
- For the certificate: diff the two certificates' canonical documents by check id and field (the PERF-M method,
  `docs/LINE07_DECISIONS.md` grep "PERF-M").

## Acceptance

The cause named with the evidence (which field or which state, and why); if a test defect, the fix committed and the
three tests passing both alone and in the default-install environment you built; the touched modules passing; ruff and
mypy clean. No pin value changed unless you show the old pin was itself wrong. If class 2: STOP with the evidence.
