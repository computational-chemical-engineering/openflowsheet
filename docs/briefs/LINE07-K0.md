# LINE07-K0: ADR 0079 Step 0, the packaging and call-boundary trial of the compiled kernels (opus-engineer)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first; "The
user on solver speed" binds). Budget about 150k context: read by `sed -n` range and `grep -n`. Report 200-300 words.

Authority: card `ofs-line07-adr0079-step0` VERIFIED A (the user, signed 2026-12-13T16:31:56Z): "write and launch WO K0
(opus-engineer) on branch wp/K0 per PERF-P2-design §6.6 and §9 row K0, push wp/K0 for CI, report K0's evidence on a
new card". Step 0 only: **no merge into main, no PyPI upload, ADR 0079 stays `proposed`**. The package name
`openflowsheet-native`, the default install, E1 and budgets are later cards; use the name as the working name.

## Where

New worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/k0` on a new branch `wp/K0` from `main` (head
at launch; `git worktree add -b wp/K0 .claude/worktrees/k0 main`). Python env: the main `.venv` for OFS; build
tools (scikit-build-core >= 0.8, nanobind >= 2.0, cmake, cibuildwheel) in a separate venv under
`~/.cache/line07/k0-venv` (never install into the main `.venv`). Run with `OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
OMP_NUM_THREADS=1`. Commit named paths only, prefix `K0:`, trailers `Co-Authored-By: Claude Opus 5.5
<noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. DECISIONs in a
new file `docs/K0_DECISIONS.md`. **Do not push**: the orchestrator pushes wp/K0 when you report it ready (one CI run;
each four-leg run costs about 2.5 h, so get it right locally first). Do not touch other worktrees (`vr`, `perf`).
Keep local builds to `-j4` at most; a timing baseline may start on this host later and the orchestrator will tell
you before it does.

## Read (by section only)

- `docs/derivations/PERF-P2-design.md`: the top amendments table, §6.1-§6.6 (decision, kernels and boundary, data
  layout, FP contract, K4 trigger, packaging), §7 (identity; only what K0 needs: §7.6, §7.8 the qualification table),
  §9 row K0 (acceptance), §14 OQ-4, OQ-5, OQ-13.
- `docs/adr/0079-compiled-solver-kernels.md`: Decisions (D1-D...), Acceptance evidence.
- `docs/derivations/PERF-P2D-2-codex.md`: the "K0 nonblocking test point" paragraph.
- `docs/derivations/PERF-REV-2-codex.md` §PEC-1 (Peclet's packaging facts; Peclet's repo is on another host: if you
  need the text of `flow/pyproject.toml:83-94` or `release.yml:73-98`, say so in your report; the orchestrator asks
  hub for it).
- `pyproject.toml` (build backend; `_data` symlink :86), `scripts/t08_dist.py:128,217,243`,
  `.github/workflows/ci.yml` (legs, `:684` cross-architecture wheel reuse), `.github/workflows/release.yml:181`.
- Seed sources: `src/openflowsheet/methods/cubic_pr.py` `cubic_roots` (:195) and `_dot` (:433).

## Task (design §6.6 and §9 row K0; ADR 0079 Step 0)

1. `native/`: its own `pyproject.toml` (scikit-build-core), `CMakeLists.txt`, `src/*.cpp`, Python package
   `openflowsheet_native`; C++17, nanobind, stable ABI if it builds (OQ-13); FP contract per design §6.4 (no
   fast-math; `-ffp-contract=off` on GNU/Clang; an explicit MSVC `/fp:precise` or `/fp:strict` per §6.4, contraction
   verified off; arm64 included).
2. `fp_selftest` (the §6.4 checks the design names) and the K1 seed: `cubic_roots` and `_dot` as faithful ports,
   **bitwise** equal to the interpreted functions on the reference fingerprint (Linux x86-64, this host), with the
   design's differential battery for the seed.
3. OFS side: the backend switch `OFS_KERNEL` = auto | native | reference (native unavailable or mismatched: an
   error, never a silent fallback), `KERNEL_SOURCE_SHA256` with a generator and `--check`, provenance of backend and
   kernel hash (OQ-5: locate where the run records its numerical environment; an additive member). The OFS wheel
   stays pure `py3-none-any`; `t08_dist.py`, the `_data` symlink and the CI and release wheel reuse stay untouched.
4. CI on wp/K0 (`ci.yml`, a new job set): the kernel wheel per leg (cibuildwheel, four platforms), the self-test,
   the seed bitwise differential (OQ-4: `NPY_DISABLE_CPU_FEATURES` in the differential job; a runner whose libm or
   numpy dispatch differs is recorded as a non-reference leg), reference-only install, install from the unpacked
   sdist, `t08_dist.py` and resource byte parity unchanged, and a release dry run of both distributions (no upload).
5. **Codex's test point:** a clean install of OFS with the native wheel unavailable and no compiler present must
   resolve and run on the reference path; prove it with normal dependency resolution (not `--no-deps` only). If the
   conditional exact dependency (ADR D2) blocks it on a matched platform, document the narrower fallback scope or
   propose the dependency revision as a DECISION, and stop for the design lane if neither works.
6. Measurements (into `evidence/K0/<sha>/`): no-op call median over 10^6 calls; a structured return (3 slots of
   C = 2, 4 removal records) median; zero-copy asserted; wheel size; module import time; the local CI-equivalent
   wall time.

## Acceptance (design §9 row K0; judged on these alone)

- Locally on TR09: the self-test passes; the seed is bitwise equal to the interpreted functions over the design's
  battery; reference-only install, sdist install and the clean no-compiler install pass; `t08_dist.py` and resource
  byte parity unchanged; `scripts/corpus_identity.py --check` PASS; `tests/test_f1_builtin_identity.py` and
  `scripts/registry_builtin.py --check` pass; ruff, format, mypy clean on touched Python.
- Numbers: no-op call <= 1 µs median; structured return <= 5 µs median expected (a miss goes to the design lane, not a
  re-target); wheel <= 2 MB; module import <= 10 ms.
- Ready for the orchestrator's push: the CI job set written and dry-run where possible (`act` is not available; check
  the YAML with the repo's existing workflow checks if any).
- `evidence/K0/<sha>/manifest.json`, status `implemented` (CI on four legs makes it `tested` later).

Stops (report, do not choose): any change to an OFS `x`, certificate or registry digest; F0 moves; the OFS wheel stops
being pure; a needed change to `t08_dist.py`, the `_data` symlink or the wheel reuse; a structured-return median above
5 µs; a bitwise difference on this host.

## Report (200-300 words)

Commits; the measurements; the install proofs (which, how); OQ-4/OQ-5/OQ-13 answers; DECISIONs; what the CI run must
show; anything for the design lane.
