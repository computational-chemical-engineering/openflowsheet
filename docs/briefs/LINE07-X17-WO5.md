# LINE07-X17-WO5 (relaunch as WO5b after STOP, ruling LINE07-X17-WO5-R1): X17 close-out (X17 registration §13 row 5) and the parameter set as package data

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first, especially "Evidence manifest and the
harvest" and "Before any push"). No push. **Never use `git stash`.** Budget about 100k context. Commit named paths
only, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 150 to 250 words. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and `OMP_NUM_THREADS=1
MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n` (another engineer runs on wp/X11).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x17`, branch `wp/X17`, head **62d63a0b**. Judged
PASS: X17-WO1 + WO1b (8eda6779), WO2 (36658eab), WO3 (cd4da279), WO4 (62d63a0b; orchestrator surface rerun 2673
passed, 0 failed). Read `docs/X17_DECISIONS.md` and `docs/LINE07_DECISIONS.md` entries for X17. Registration
`docs/derivations/X17-registration.md` §8, §12 (what this does not establish), §13.

## Ruling after the first attempt's STOP (LINE07-X17-WO5-R1, orchestrator)

The first attempt (nothing committed) shipped the record as the Wilson and S05 sets ship: a symlink
`src/openflowsheet/_data/benchmarks/x17/x17-transport-v1.json` -> `benchmarks/x17/x17-transport-v1.json`, an entry in
`PACKAGED` (`src/openflowsheet/resources.py`), a `_data/...` line in `pyproject.toml` package-data; record sha256
f0b3987c... unchanged through the symlink. It stopped because `registry_sha256` moved 8fd8f647... -> 6354d2eb...
(the eight table digests held), and `tests/test_t08_w4_package_data.py::test_every_packaged_file_reads_the_repository_bytes`
counts 17 -> 18. **Ruling:** that route is right; the registry move is a registered re-pin under the pre-1.0 policy,
cause "X17-WO5 package data, resources.py PACKAGED". Before re-pinning, find and state (DECISION) where `PACKAGED`
enters `registry_sha256`, and show F5 cold/c1/c2 and PERF fresh (4) x, state values, checks, reasons and outcomes
bitwise equal to 62d63a0b (form of commit c4b9aca9); then re-take `tests/fixtures/registry/builtin-sha256.txt` and
every pin that carries the registry digest, in one commit naming each old -> new. The package-data count goes
17 -> 18 with its comment. Check `NOTICE`/the inventory for the record's third-party sources (rights row conditions:
CoolProp's MIT notice, R-715): add what is missing. **STOP** only if a numeric field, reason or outcome differs, or a
certificate moves for a cause you cannot name.

## Task

1. **Package data (X17-WO4 open item):** the `x17-transport-v1` parameter set lives in `benchmarks/x17/` and is not in
   the wheel, so an installed package refuses S-KG's cells. Make the record package data in the way the repository
   already ships record data (find how the built-in records / Wilson set reach the wheel: `pyproject.toml` package-data
   or a path under `src/openflowsheet/`), read it through that path, and keep `tests/x17/conftest.py` reading the same
   bytes. The record bytes and its SHA must not change (show the sha256 before and after). Add a test that the record
   is reachable through the package's resource path. **STOP** if this would move a registry, record or certificate
   digest.
2. `evidence/X17/<head commit>/manifest.json`, status `tested` (never `reviewed`), in the form of the X10G and X11
   manifests: exit ids of §8 that passed (A1-A6, R1-R5, E1-E4, B1 reported), the commands actually run with their
   summary lines, the WO list with SHAs, the moved pins with causes (from `docs/X17_DECISIONS.md`), and what is not
   established: no reviewer pass; Q1 (dipole table not read); the rights rows' design-lane check; the routing choice
   X17-WO4-2; ADR 0019 Amendment 20's sentence on the served list (X17-WO4 open item); §12's list; the code-health
   +0.10 (X17-WO4-6). No angle-bracket values.
3. In the same commit, the harvest step: rows in `benchmarks/t08/support_envelope.yaml`, `HARVEST_SIZE` in
   `tests/test_m07a_harvest.py` with its comment line (lines <= 100 characters), `docs/support-matrix.md` re-emitted.
4. README and CHANGELOG "current restrictions": transport properties available (μ, λ, gas Đ; sources and limits per
   registration decision 1); dense-gas and liquid mixtures, liquid diffusivity in 0.8.
5. DECISION X17-WO5-<n> entries in `docs/X17_DECISIONS.md`.

## Acceptance (judged on this alone)

Step 1's sha256 equal and the new test passes; `tests/x17` pass; `tests/test_t08_w2_support_envelope.py
tests/test_m07a_harvest.py tests/test_evidence_manifests.py` pass after the manifest exists (counts); F0 `python
scripts/corpus_identity.py --check` PASS; `scripts/registry_builtin.py --check` and `tests/test_f1_builtin_identity.py`
pass; generator `--check`s for re-emitted files; whole-tree `ruff check .` and `ruff format --check .` clean; mypy and
codehealth diff if `src/` changed. Report the head SHA and counts.
