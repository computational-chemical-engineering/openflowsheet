# LINE08-X13-WO10: the second index of `x` and `xi` is a node number, and the closing run of the reactor units

Build lane, `sonnet-implementer`. Worktree `.claude/worktrees/x13`, branch `wp/X13` (engineer's head 5b072e51d, records merged on top). Rules: `docs/LINE08_RULES.md` sections on stops, git and runs. Do not spawn sub-agents, do not push. **Budget:** 100k tokens planned, 200k hard stop.

**The defect (X13-WO9-VID).** ADR 0082 D3: `x` and `xi` take a second index, the node k, "a decimal from 1 to K without leading zeros". `src/openflowsheet/material/vid.py` checks the number of indices (`_NODE_SHAPE`), not what the second is, so `U1~x[a][b]` is accepted. `tests/f6/test_vid_unit_fields.py::test_d4_text_no_variable_renders_as_does_not_parse[U1~x[a][b]]` fails since e9b7f174e. The test is right and stays as it is.

**Work.**
1. `material/vid.py`: for an `x` or `xi` with two indices, the second must match `[1-9][0-9]*`; else `ValueError` in the style of its neighbours. K is not known here; do not check the upper bound. State it in the module's text. No other field changes. Search every caller that renders `x` or `xi` with two indices (`units_v2/`, `application/v2_instances.py`, `std/`, `verify/`, tests).
2. Tests beside the existing ones: refused `U1~x[a][0]`, `U1~x[a][01]`, `U1~xi[r][b]`; accepted and round-tripped `U1~x[a][1]`, `U1~xi[r1][12]`. They fail without item 1.
3. Pins: `compiler_sha256` and PERF-2's certificates, as in commit 76d05d48e; the method is in `docs/X13_UNITS_CHECKPOINT.md` ("A change of `src/` after this point needs"): the certificates are taken under the base's source hashes first and must be equal, so that only the hash moved. `registry_builtin.py --check` must stay green. U1 again (17 of 17, 14 of 14). Own commit with the cause.
4. The generator checks that ended UNMET in X13-WO9 (nine): name each in `docs/X13_DECISIONS.md` with its reason (which environment or archive is missing), so that the reviewer can see that no check of this package is among them. Do not install anything.

**The closing run (U9 of `docs/briefs/LINE08-X13-UNITS.md`).** After the last commit of `src/` or `tests/`, once, on a clean tree: the wide run with the file list of `x13units-e5` (`~/.cache/line07/x13units-e5/`, its log beside it) under the tag `x13units-e6`: 0 failures, F0 PASS. Then `scripts/prepush.py --base origin/main` in a clean worktree at that commit (expected red: `t07_reference` alone); do not move that worktree while it runs. ruff check, ruff format, mypy; `codehealth diff --base 170e08a4a --head HEAD`. Then the checkpoint: U9 with its numbers, one docs-only commit.

**Stop and write it in the checkpoint** when a certificate differs under the base's hashes, or another test fails for a reason that is not this change.
**Runs.** `light.sh` for one core, `wide.sh` for the wide run (at most two 3-core runs at once on the machine: look at `jobq`); own temporary folder; a process stopped only by its own id; no commits while tests run; read a background job's result file yourself. Threads at 1; tests that import from `scripts/` need `PYTHONPATH=src:.:scripts`.

Register number R-1259. **Report (150 words):** the numbers of U1 and U9, the pins, the nine UNMET in one line.
