# LINE07-K0c: wp/K0's CI fix round, the `native` extra's MR-12 audit and the v0.1 changelog filter (opus-engineer)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 100k context: read by `sed -n` range and `grep -n`. Report 200-300 words.

Authority: card `ofs-line07-adr0079-step0` VERIFIED A (K0 on wp/K0, Step 0 only). Still no merge into main, no PyPI
upload, ADR 0079 stays `proposed`.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/k0`, branch `wp/K0` (head d7e13960). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts:tests OPENBLAS_NUM_THREADS=1
MKL_NUM_THREADS=1 OMP_NUM_THREADS=1`. Commit named paths only, prefix `K0c:`, trailers `Co-Authored-By: Claude Opus
5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.
DECISIONs in `docs/K0_DECISIONS.md`, new section `## K0c`. Do not push. Do not touch the `vr` or `perf` worktrees.

## The finding (CI 49153390444 at d7e13960)

Every kernel job is green on all four legs (kernel-wheels, kernel-installs, kernel-differential, kernel-dist), and so is
codehealth. Every check leg and default-install fail the same 4 tests (identity fails downstream):

1. `tests/test_m07_mr12_extras_v02.py::test_the_git_backed_measure_at_head`: `{'native': {'audit': None, 'reason':
   'no MR12_AUDITS_V03 entry'}}`, `new_since_v0_2_0: ['coolprop', 'lca', 'native']`.
2. `tests/test_v03_rc.py::test_step17c_record_round_trips_through_the_measure` (assert 1 == 0) and
   `::test_a_missing_17c_record_fails_the_measure` (KeyError 'check_result'): the same cause, via step 17c.
3. `tests/test_t08_w4_changelog.py::test_the_review_table_is_every_manifests_status`: the glob
   `evidence/[PKT]*/*/manifest.json` (:141) picks up `K0` (and would pick up `PERF`). The same bug K0b fixed in
   `tests/test_t08_w2_support_envelope.py` (`V0_1_PACKAGES`, :206).

## Task

1. **MR-12 audit of the `native` extra** (`pyproject.toml:85`, `native = ["openflowsheet-native==0.7.0.dev0"]`).
   Follow the `lca` precedent exactly: `scripts/m07a_evidence_manifest.py:429` (`MR12_AUDITS_V03`), its audit
   (`docs/derivations/E01-design.md` §4.8.4), inventory (`docs/e01-lca-licences.json`), check
   (`scripts/e01_d04_inventory.py --check`) and register entry (`docs/decision-register.md`, R-900 at :17736).
   - The audit: what an install of `[native]` brings in, per platform wheel. Our own code (`native/LICENSE`); nanobind
     (headers compiled in); anything the wheel repair step (auditwheel, delocate, delvewheel) bundles, such as
     libstdc++/libgcc or the MSVC runtime. Establish the bundling from the built wheels' contents (build one locally
     with the k0 venv `~/.cache/line07/k0-venv`; for the other platforms read the CI config and say what it implies,
     or download the `kernel-wheel-*` artifacts of run 49153390444 with `gh run download`), not from assumption.
     Build tools (scikit-build-core, cmake, cibuildwheel) are not installed by `[native]`; say so.
   - Put the audit in a new section of `docs/K0_DECISIONS.md` or a short `docs/derivations/K0-native-licences.md`
     (your choice, one DECISION); an inventory `docs/k0-native-licences.json`; a check script with `--check`
     (regenerates the inventory from its declared sources and compares bytes).
   - A register entry with the next free R number: take the maximum over `main`, `wp/VR` and `wp/PERF` too
     (`git show <ref>:docs/decision-register.md | grep -o 'R-[0-9]*'`), so a later merge does not collide. Its status
     is **proposed**: it goes to the user on the ADR 0079 acceptance card, not accepted by you.
   - Then the `native` entry in `MR12_AUDITS_V03`, and the tests that pin `["coolprop", "lca"]` (the three above and
     `test_the_17c_verdict_needs_both_extras_and_their_checks` in `tests/test_v03_rc.py:111`) extended to the three
     extras, each still failing for an extra without an entry. A tripwire that is relaxed instead of extended is a
     stop.
2. **The changelog filter**: replace the `[PKT]*` glob with the explicit v0.1 set. One definition, shared by both tests
   (move `V0_1_PACKAGES` to a support module both import, or import it from one); not a second copy.
3. **Before you report**, run the CI-equivalent subset locally and quote the counts: the four failing tests' files;
   `tests/test_t08_w2_support_envelope.py`, `tests/test_m07a_harvest.py`, `tests/test_evidence_manifests.py`;
   `tests/test_f1_builtin_identity.py`, `scripts/registry_builtin.py --check`; `native/tests` and
   `tests/test_k0_kernels.py`; then a full `scripts/check.sh` through `.claude/skills/line07/run.sh k0c-check <cmd>`
   (one summary line; the log in `~/.cache/line07/`). The last CI run failed on tests nobody ran locally; this round
   does not.
4. **Manifest**: rewrite `evidence/K0/<sha>/manifest.json` at your head per the harvest rule in
   `docs/LINE07_RULES.md` ("Evidence manifest and the harvest"): manifest, `benchmarks/t08/support_envelope.yaml` rows,
   `HARVEST_SIZE` with its comment line, and `docs/support-matrix.md` in the same commit. Status `implemented`.

## Not in scope (recorded, not done)

- The ARM NaN finding: on linux-aarch64 and darwin-arm64 the differential reports about 1.9 M of 3 M raw bit
  differences (126,100 of 300,150 near coalescence) with `max_scaled_difference` 0.0 and 0 failures under judge 6b, so
  NaN-pattern or signed-zero differences only; 0 raw differences on both x86-64 legs. It goes to codex. You may add
  a count of how many raw differences are NaN-vs-NaN and how many are signed zero to the differential's output if it is
  a few lines, with no change to any judge; say so in the report.
- Q4 (register ubuntu-latest's fingerprint; it is `unqualified`, glibc 2.43 vs TR09-manylinux_2_28): the user's card.
- codehealth on wp/VR; anything on `main`.

## Acceptance

The 4 failing tests pass; the tripwire still fails for an unaudited extra (show it: a scratch extra without an entry,
then remove it); `scripts/check.sh` PASS locally; the harvest tests pass; ruff, format, mypy clean on touched files;
manifest per the harvest rule.

Stops (report, do not choose): a licence that is not permissive (anything copyleft, or unclear) in what `[native]`
installs; any change to an OFS `x`, certificate or registry digest; F0 moves; a change to the kernels or a judge.

## Report (200-300 words)

Commits; what each platform wheel bundles and under which licence; the R number; the local gate counts; the manifest
path; anything for codex.
