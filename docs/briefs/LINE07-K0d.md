# LINE07-K0d: the native extra's licence follow-ups (codex K0c-RES points 1-3) (opus-engineer)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context (K0c used 246k: read by `sed -n` range and `grep -n`; one summary line per run, the log in
a file). Report 200-300 words.

Authority: card `ofs-line07-adr0079-step0` VERIFIED A (K0 on wp/K0, Step 0 only). No merge into main, no PyPI
upload, no publish; ADR 0079 stays `proposed`; R-1087 stays `proposed` (the user rules on the ADR 0079 card).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/k0`, branch `wp/K0` (head 4efce718, pushed; CI run on
it may still be in progress: do not cancel or rerun it). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts:tests OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1`; k0 venv
`~/.cache/line07/k0-venv` for native builds. Commit named paths only, prefix `K0d:`, trailers `Co-Authored-By: Claude
Opus 5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.
DECISIONs in `docs/K0_DECISIONS.md`, new section `## K0d`. Do not push. Another engineer (PERF-2b) works in
`.claude/worktrees/perf`: do not touch it.

## The ruling you implement (binding; verbatim in `docs/derivations/K0c-RES-codex.md`)

K0c's audit (`docs/derivations/K0-native-licences.md`, `docs/k0-native-licences.json`,
`scripts/k0_native_licences.py`, DECISION K0-23) stopped on two rows: the GCC runtime code compiled into the
manylinux wheels (GPL-3.0-or-later WITH GCC-exception-3.1) and `msvcp140.dll` bundled by delvewheel into win_amd64.

1. **GCC:** accepted for MR-12 as exception-covered compiled output, **not relabelled permissive**: keep the SPDX
   expression. Document, for the actual toolchain (GCC 14.2.1 in the manylinux image CI uses), the covered files
   including non-shared objects, and why the compilation is eligible (independent modules; build and link inputs,
   flags, no plugins, the exception notices). Scope it to these wheels; do not generalize.
2. **Windows default:** exclude `msvcp140.dll` from the wheel (the repair step in `.github/workflows/ci.yml` around
   :1217 and `[tool.cibuildwheel]` in `native/pyproject.toml:36`); `[native]` on Windows requires the system VC++ x64
   Redistributable. `OFS_KERNEL=auto` (`src/openflowsheet/kernels.py`) falls back to the reference path with a reason
   when the module cannot load for a missing runtime; `OFS_KERNEL=native` raises an actionable `KernelError` naming
   the Redistributable. Tests for the missing and present cases (a simulated load failure locally; on the Windows CI
   leg the present case is the runner's own runtime). Verify and record the terms of the MSVC code compiled in (STL,
   startup) separately. **Not /MT.** The app-local DLL is recorded only as a possible later convenience option with
   codex's conditions (distributor rights, exact REDIST source and version, unmodified bytes vs delvewheel's rename
   or patch, downstream terms, security-update owner); not built.
3. **Notices shipped:** each wheel and the sdist carry the actual third-party notices (nanobind's BSD-3 LICENSE,
   robin-map's MIT, delvewheel's patch notice if a patch remains, any other the audit lists), with a check that the
   files are present and byte-equal to their sources in the built artifacts. **The script:** `k0_native_licences.py`
   (:415) accepts any truthy ruling; require an affirmative scoped status with an evidence pointer, and tests that a
   pending and a rejected ruling both fail. `--check` without `--wheels` (:450) checks recorded facts only: say so
   in its output, and keep a separate check mode for actual repaired artifacts. Record the GCC and MSVC rulings as
   **scoped, accepted for MR-12 at K0, distribution not cleared** (the ADR 0079 card decides distribution).
4. Rebuild the inventory from a local Linux wheel (k0 venv) with the new layout; the other platforms' inventory is
   refreshed from the next CI run's artifacts (write the exact command into the DECISION; the orchestrator runs it).
5. Before you report: the K0c subset (`tests/test_m07_mr12_extras_v02.py`, `tests/test_v03_rc.py`,
   `tests/test_t08_w4_changelog.py`, `tests/test_t08_w2_support_envelope.py`, `tests/test_m07a_harvest.py`,
   `tests/test_evidence_manifests.py`, `tests/test_f1_builtin_identity.py`, `scripts/registry_builtin.py --check`,
   `native/tests`, `tests/test_k0_kernels.py`) and a full `scripts/check.sh` through
   `.claude/skills/line07/run.sh k0d-check <cmd>`. Manifest `evidence/K0/<sha>/manifest.json` at your head per the
   harvest rule in `docs/LINE07_RULES.md`, status `implemented`.

## Not in scope

The Q4 fingerprint registration and `native/qualified.toml` (the user's card); the ARM NaN split (read from CI by the
orchestrator); any kernel or judge change; K1.

## Acceptance

`k0_native_licences.py --check` passes with the GCC and MSVC rows carrying affirmative scoped rulings, and fails on
a pending and on a rejected ruling (tests); the local Linux wheel and sdist carry the notices (check passes); the
Windows repair no longer bundles `msvcp140.dll` (config, plus the DECISION's CI expectation); auto-fallback and
forced-native error tests pass; `scripts/check.sh` PASS; harvest tests pass; ruff, format, mypy clean on touched files.

Stops (report, do not choose): a component whose terms are unclear after reading them; a notice that cannot be
shipped; any change to an OFS `x`, certificate or registry digest; F0 moves; a kernel or judge change.

## Report (200-300 words)

Commits; the GCC and MSVC records (scope, evidence); the Windows layout and the fallback behaviour; the notices and
their check; the script's ruling rule and tests; the local gate counts; the CI expectation; the manifest path;
anything for codex.
