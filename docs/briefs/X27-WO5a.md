# X27-WO5a: the external unit in a flowsheet, the ordinary run (`opus-engineer`)

Worktree `.claude/worktrees/x27w5`, branch `wp/X27-WO5` (from wp/X27-WO4 with FIX5). Rules: `docs/LINE08_RULES.md`. Do not spawn sub-agents. Do not push. Context 250k planned, 350k hard stop: commit what is complete, write in the log where you stopped, end.

**Read:** `docs/design/X27-external-models.md` sections 3, 4.1, 5, 6, 12 and 13 (WO5 in both tables); `docs/reviews/X27-review2.md` rulings (a), (c), S8, N5 and section 6; `docs/X27_DECISIONS.md`, "WO5 takes from review 2" and the lists "What WO5 finds" of WO2, WO3 and WO4. Do not read the prototype's whole directory; the design note names the functions.

## WO5 is split (orchestrator, 2027-01-02)

WO5b, later and not here: the opening rule, the closing rule, flow order and `external_ring`, reactivation, G17, G18, G21, "feed back to 1" of G5, and a hard limit on the error output. They change `_solved_from` and the later starts, where wp/X28F is now changing the same lines. **So keep your change of `application/v2_compiled_run.py` small and in functions of its own**, called from one line each; note each such line for the later merge.

## Task

1. `units_v2/external_unit.py`: declaration, rows, forms and start from the description, for the modes of section 6. Dispatch on the class `external_process`, never on a model id or a tool's name (G11).
2. The ordinary run through the public route with its default policy: sessions opened after `compile_v2`, one `ExternalCalls` per unit for all starts, ruling (a) as written, ruling (c), the verifier's own session and budget, S8.
3. Refusals: a required port without a connection, typed, at validation; opening a bundle that holds an external unit, typed, until WO6 (section 6, item 5); N5.
4. Identity, acceptance lines (a) to (e) of section 13, each with a test.
5. Messages give the unit's names back from the model's (section 6, item 4); each new code in the catalogue.
6. What the certificate says: `row_tolerance_raised` appears for every external unit. Say in the log, with the numbers of a real run, whether it still tells a user something, and propose a rule if not. Do not remove it.
7. One example flowsheet that a user can run with the shift reactor of `examples/external/`, from a checkout.

## Gates

G1, G2, G3, G6, G16, and G5 without "feed back to 1". Criteria as in section 12, unchanged; a miss is reported as a miss with its numbers, never repaired by a wider tolerance. G3 and G16 are 240 runs each: through `~/.cache/line07/light.sh` in the background. Mutants: at least 12 of your own on the new code.

## Checks

`tests/x27`, the routes, certificate, admission, message, schema and generator-check tests, F0, ruff, mypy, codehealth against wp/X27-WO4. Every pin that moves: own commit, with its control. Root `.venv/bin` first on PATH, `PYTHONPATH=src`, `--basetemp` below `~/.cache/line07/pt/` (nothing large in `/tmp`, and no test program that writes without end), at most 3 cores. The tests must hold on macOS and Windows. Stop only processes that you started. No absolute local path in committed text.

**Open choices:** choose, own commit, log as `X27-WO5-n`, go on. Stop early only for a choice that changes steady results, identity of `std.*` units, or a frozen schema.

**Report:** at most 200 words: commits, each gate with its number, pins, mutants, what WO5b finds.
