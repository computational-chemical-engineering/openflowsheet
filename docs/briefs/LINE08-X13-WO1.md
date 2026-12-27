# LINE08-X13-WO1: the records of the reactor cases, with absolute entropy

Build lane, `sonnet-implementer`. Rules: `docs/LINE08_RULES.md` sections on stops, git and runs only. Worktree `.claude/worktrees/x13`, branch `wp/X13`. Do not spawn sub-agents, do not push. **Budget:** 200k tokens of context.

**Task.** ADR 0082 D7 (`docs/adr/0082-X13-reactors.md`) and `docs/derivations/X13-spec.md` 6.1 and the first three rows of 6.2.
1. `benchmarks/x13/components.yaml`, source id `legacy.x13`, 9 records, in the form of `benchmarks/m01` and `benchmarks/l01`. The numbers are those of `records` in the spec's JSON (`docs/derivations/`, the JSON that `docs/derivations/scripts/x13_kernel.py` and `tests/x13/x13_support.py` read), digit for digit, by a committed generator with `--check`, not by hand. Say in the file where each number comes from (6.1). Do not look for or fill in other numbers.
2. The importer (`src/openflowsheet/records/importers/legacy.py`): the parameter `standard_entropy` (`J/(mol K)`, `molar_entropy`, 298.15 K, 1 bar, ideal gas) goes into `formation[].s`, for the profile `x13` only. Every other profile with that parameter is refused as an unmapped parameter, as today, and writes `s: null`.
3. The rights row for NASA TM-4513, in the place where the repository keeps the rights of its sources; follow the row of `benchmarks/s10/nasa7-low.json`. If the rights are not clear from what the repository already holds, stop with what is missing; do not decide it.
4. Pins, last, in their own commit: `registry_sha256`, and the served surface if it lists the profile.

**Acceptance.**
- The imported records give back the JSON's `records` exactly: every number, and h, s and c_p at 298.15 K, 700 K and 1000 K against the values the tests of `tests/x13` use, to 1e-12 relative.
- `cubic.pr-v1` built from these records through the public path (not the test helper `provided`) solves case EQ2 of `x13_support.py` to the tolerance of its existing test, and `reacting_system` accepts it.
- X13.A15, the JANAF part: log10 K of the three reactions at 700 K and 1000 K within 0.03 of the published values of 6.2.
- No existing record file, record SHA or lock changes: hashes of all record files before and after, 0 differ. Control: `standard_entropy` in a copy of `m01` is refused.
- The record, registry, schema, catalogue and surface tests, `tests/x13`, all generator `--check`s that read the registry, F0, whole-tree ruff and mypy, `codehealth diff` (`/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base <your base> --head HEAD`).
- No module of `COMPILER_MODULES` changes; `compiler_sha256` stays a77655f2. If it moves, stop.

When an interface changes, search every caller in `src/`, `scripts/`, `docs/derivations/scripts/` and `tests/` first.
Environment: `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src`, `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS` = 1; runs through `~/.cache/line07/light.sh`, tests split by file. Temporary files in a folder of your own (`mktemp -d -p ~/.cache/line07`), delete only there.
Decisions go into `docs/X13_DECISIONS.md`; register numbers from R-1159. **Report (200 words):** each number, pins old and new, DECISIONs, what was not run, what WO4 needs to know.
