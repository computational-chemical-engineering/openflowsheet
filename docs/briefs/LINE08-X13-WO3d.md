# LINE08-X13-WO3d: finish X13-WO3b (callers, pins, comparisons)

Build lane, `sonnet-implementer`. Rules: `docs/LINE08_RULES.md` sections on stops, git and runs only. Worktree `.claude/worktrees/x13`, branch `wp/X13`, base 1dde9a355. Do not spawn sub-agents, do not push. **Budget:** 200k tokens of context. A result that does not fit the lines below is a stop: write the numbers down and end.

**Known.** The orchestrator's wide run at 1dde9a355 (`~/.cache/line07/x13w3bown/s*.log`): 16 failures, F0 PASS. Causes found:
- `StateInputs.n` became `StateInputs.inlets`, one tuple of ids per connection. Four scripts still pass the flat tuple or read `.inputs.n`: `scripts/f6_heat_capacity.py:62`, `scripts/f6_equivalence.py:550, 582, 607, 664, 671`, `scripts/zero_flow_coverage.py:580` (check: its `probe["n"]` may be a tuple already), `scripts/coverage_matrix.py:795`.
- `tests/f5/test_delegated_route.py` hashes `repr(result)`; the new field `EquilibriumResult.reaction` adds `reaction=None` to it. Its pins must not change.
- `tests/f6/test_structure_v2.py::test_the_compiler_digest_is_pinned` and `tests/test_perf2_reconstruct.py` follow `compiler_sha256`.

**Do, one commit per item:**
1. The four scripts on the new member. A point with several inlets in a script that means one stream: take its single inlet and fail loudly if there are more. Search `scripts/`, `docs/derivations/scripts/`, `tests/`, `docs-site/` for further users of the old form.
2. `reaction: ReactionRecord | None = field(default=None, repr=False)` in `phase/types.py`. The three tests pass with their old pins.
3. Run the failed tests again, then `tests/x13`, `tests/f6/test_equivalence_run.py`, `tests/f6/test_coverage_ci.py`, `tests/f6/test_coverage_cases.py`. Every one passes except the two of the compiler digest.
4. The message page and the document tests (`tests/test_x01_example_plugin.py`, the tests that read `docs-site/messages`): regenerate `docs-site/messages/refusals.md` by its generator if its `--check` asks for it.
5. E-X13-2 and acceptance 7 of X13-WO3b: the metadata documents of all v2 cases equal the base's (6f8c59985) in every member, under the base's source hashes and module set, by the method of F7-WO2a (`docs/F7_DECISIONS.md`, grep `F7-WO2a`); the manifest documents and descriptor SHAs of all shipped `std.*` units byte-identical. Quote the counts.
   The base's source is in `/home/eajfpeters/.cache/line07/x13wo3b.BEmE/base` (read only).
6. H1 and H2 whole through the service: `x13_sweeps.py --check --solver flash_support:sweep_solver --sets H1,H2` (`tests/x13` on `PYTHONPATH`): 0 failures, 0 witnesses.
7. `codehealth diff` against 6f8c59985: quote it; an unexplained rise is a stop.
8. Register entries from R-1150 for what WO3b decided and the ADR does not say: X13-WO3b-FIXED, -UNOPENED, -WILSON. Text from `docs/X13_DECISIONS.md`. In that file: the list "Where this order stopped" gets the outcome of each item, and FINDING X13-WO3b-ULP the line "closed, see `docs/LINE08_DECISIONS.md` (2026-12-25)".
9. Last, on a clean tree: the pins of `compiler_sha256` (PERF-2 F1 cold and replay, F5D certificates, the digest test), each by its documented re-take, one commit with the cause and old and new value. Nothing else may move. A pin that is not a carrier of `compiler_sha256` is a stop.

**Not yours.** The exact comparison of all flash answers with `reacting=None` (the orchestrator runs it), the wide run, F0 on the end state.

Environment: `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src:.:scripts`, `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS` = 1; every run through `~/.cache/line07/light.sh` with its own `--basetemp` under `~/.cache/line07/pt/`, split by file so that each part is short. Temporary files in a folder of your own (`mktemp -d -p ~/.cache/line07`), delete only there. Never two runs of the same tests at once.
**Report (at most 250 words):** each item's result with its number, the pins old and new, what was not done.
