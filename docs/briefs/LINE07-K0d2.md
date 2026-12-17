# LINE07-K0d2: codex K0d-RES applied (glibc-crt scoped, MSVC held with its release list, wheel licence expression) (opus-engineer)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 100k context: read by `sed -n` range and `grep -n`; never read a log or a wheel listing whole.
Report 150-250 words.

Authority: card `ofs-line07-adr0079-step0` VERIFIED A (K0 on wp/K0, Step 0 only; no merge, no PyPI upload, no publish;
ADR 0079 and R-1087 stay `proposed`). **Binding ruling:** codex K0d-RES, verbatim
in `docs/derivations/K0d-RES-codex.md` (on main). It authorizes no push, publication or distribution.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/k0`, branch `wp/K0` (head 3f1a5a6f, local). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts:tests OPENBLAS_NUM_THREADS=1
MKL_NUM_THREADS=1 OMP_NUM_THREADS=1`. Commit named paths only, prefix `K0d2:`, trailers `Co-Authored-By: Claude Opus
5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. DECISIONs
appended to `docs/K0_DECISIONS.md` as K0-30 onward. Do not push. Scratch files only under
`/tmp/claude-1000/-home-eajfpeters-Code-OpenFlowsheet/3f5e3a8f-1ec9-4f3c-a407-36446c8bad27/scratchpad/k0d2/` (a
directory of your own: K0d's and PERF's scratch files collided once). The PERF reviewer works in
`.claude/worktrees/perf`: do not touch it.

## Facts

- `docs/k0-native-licences.json:98` row `glibc-crt`, `verdict: ruling-required` (no `ruling`), so
  `scripts/k0_native_licences.py --check` fails on that row alone; the `msvc-runtime` row (:104) shows the
  `accepted-scoped` ruling shape (`status`, `scope`, `distribution`, `evidence`). K0-27, K0-28, K0-29 in
  `docs/K0_DECISIONS.md` (:216 onward); the refresh commands at :236-245.
- `native/pyproject.toml:15` `license = "Apache-2.0"`, `:19` `license-files` (LICENSE, nanobind, robin-map);
  build backend scikit-build-core 1.2.0 (:6). Root `pyproject.toml:16` `license = "Apache-2.0"`.

## Task (each a commit)

1. **K0-27, glibc-crt accepted-scoped.** Copy `docs/derivations/K0d-RES-codex.md` verbatim from main into wp/K0
   (same path) as the ruling's evidence file. Write the row's `ruling`: `status: accepted-scoped`; scope: MR-12 K0
   inventory, the traced x86_64 manylinux_2_28 image only (glibc-devel 2.28-251.el8_10.53, `crti.o`/`crtn.o`), no
   aarch64, no other object; distribution: held. Record in the row (or its `read`) the object/package pin, the link
   trace reference, both source headers (crti.S, crtn.S at glibc-2.28) and the exception (`GCC-exception-2.0` as
   codex cites). Checker tests: the row passes only with that scoped evidence (a test that drops the evidence file or
   the scope fails); `--check --release` still fails (distribution held), with a test.
2. **K0-28, MSVC held with its release list.** No status change. Record in K0-28 and the `msvc-runtime` row's
   `distribution` the list codex requires before any Windows release: the runner's actual Visual Studio edition and
   toolset with the matching licence terms; a link map separating included archive members from imports; the STL
   header terms; the redistribution grant and conditions for compiled startup objects (the DLL list alone is
   insufficient); unresolved rights escalate to the owner or legal.
3. **K0-29, the wheel's licence expression.** Wheels embedding nanobind and robin-map: `License-Expression:
   Apache-2.0 AND BSD-3-Clause AND MIT`; the sdist (notices only, no third-party code, if that is what it holds:
   check) keeps `Apache-2.0`, with dynamic licence metadata where wheel and sdist differ, as the core-metadata
   specification allows (codex's link). If scikit-build-core 1.2.0 cannot do it without a non-pinned plugin, stop and
   report the options. A test that builds (or reads a built) wheel and sdist and checks `METADATA` / `PKG-INFO`
   `License-Expression` and the shipped notices. The root `openflowsheet` package stays `Apache-2.0`.
4. **Checks.** `scripts/k0_native_licences.py --check` PASS (glibc-crt now scoped); `--check --release` FAIL as
   expected; `tests/test_k0_native_licences.py` and `native/tests` green; the K0c subset and the surface suites as
   K0d ran them (find the commands in `docs/K0_DECISIONS.md` K0d) through `.claude/skills/line07/run.sh`; F0;
   ruff, format, mypy on touched files. Refresh the manifest only if a recorded check changes (then the harvest step
   of `docs/LINE07_RULES.md` in the same commit).

## Rejected (do not reopen)

Generalizing the glibc or GCC ruling to aarch64 or other objects; clearing any distribution; changing the root
package's licence; bundling `msvcp140.dll`.

## Acceptance

glibc-crt scoped with its evidence and tests; `--check` passes and `--check --release` fails, both tested; the MSVC
release list recorded; wheel and sdist licence metadata as ruled and tested; tests, F0 and lint green.

Stops (report, do not choose): the build backend cannot carry differing wheel and sdist licence metadata; the sdist
contains third-party code; any check that passed at 3f1a5a6f fails.

## Report (150-250 words)

Commits; the glibc-crt row; the licence metadata mechanism and the built METADATA/PKG-INFO values; checks.
