# X27-WO5b: openings, the closing rule, rings, reactivation (`opus-engineer`)

Worktree `.claude/worktrees/x27w5`, branch `wp/X27-WO5` from 4a1c2522c (WO5a joined with wp/X28F and `main`). Rules: `docs/LINE08_RULES.md`. Do not spawn sub-agents. Do not push. Context 250k planned, 350k hard stop: commit what is complete, write in the log where you stopped, end.

**Read:** `docs/design/X27-external-models.md` 5.2, 5.3, 6, 8 and 9 (only where they name the opening and the closing rule), 12 (G5, G17, G18, G21); `docs/X27_DECISIONS.md`, section X27-WO5a and the lists "WO5b" in it; `docs/design/X28F-bound.md` section 4.1 (the order of the starts). The prototype's functions are named in the note; do not read its whole directory.

## Task

1. **Opening rule** (5.3): the last act of every start, cold, stored, and each later start, in flow order. **The last start of X28F too:** it starts from the first start's state, so say in the log what the opening does there.
2. **Flow order and `external_ring`**: the refusal at the check of the revision, with the connections and the note's sentence; message page.
3. **Closing rule** (5.3): |B|_e > 3.1e-8 mol/s: the opening once at the end state and one more solve; a second miss stays a miss, without a certificate.
4. **Reactivation:** an outlet or a feed that starts to flow again, T_in as well as h; with it "feed back to 1" of G5.
5. **A hard limit on the error output** of a model (X27-FIX5 looks five times a second and can be passed by about 0.5 GB): a pipe that the session drains, keeps to the limit and throws the rest away, or ends the child. It must work on Windows and macOS, and a child that writes much must never block the run. **The test's writer stops by itself after at most 200 MB, mutants included;** a mutant without an end filled 48 GB of this machine.
6. **The state's name in the certificate** when the external model fails in the verifier's fresh residual (`verify/v2_certificate.py`, `_asked`): X28F-F4 gives every other refused state its name; without it the bundle of such a run is reported as tampered. Repair it, or show by a test that it cannot occur.
7. `row_tolerance_raised`: WO5a's finding and proposal stand in the log. Do not change the rule; the design review rules it.

## Limits

- **No change of the solver core** (`solve/newton.py`, `phase/`) and none of X28F's starts or their order: the card does not allow it. If a gate needs one, stop that part and report.
- A flowsheet without an external unit: no byte moves. F0, and 30 ledger files of your choice before and after.
- wp/X28F is not on `main` yet. Do not change its tests or texts; a small merge can follow.

## Gates (section 12, unchanged; a miss is reported as a miss with its numbers)

G5 whole, G17, G18, and G21 as a known failure, marked as such: run it, now that X28F's repair is in, and report what it gives. G2, G3, g3start and G16 again (`tests/x27/external_gates.py`). **Before, at 4a1c2522c:** all 741 runs `VERIFIED`; G2 misses its limit of 8 iterations at purge 0.005 from starts of 2, 3 and 5 passes (10, 13, 11; 8 from 1 pass), at 0.5 and 0.05 it is met; g3start at most 11. Give the same table after. Mutants: at least 12 of your own.

## Checks

`tests/x27`, the routes, certificate, admission, message, schema and generator-check tests, `tests/x13/test_x28f_last_start.py`, `tests/f6`, F0, ruff, mypy (no path argument), codehealth against 4a1c2522c. Every pin that moves: own commit, with its control. **No test may depend on the last digit:** no literal digest of computed floats, no exact iteration count, no fixed winner among the starts; CI runs on four processors. Root `.venv/bin` first on PATH, `PYTHONPATH=src`, `~/.cache/line07/light.sh`, `--basetemp` below `~/.cache/line07/pt/`, at most 3 cores. Stop only processes that you started. No absolute local path in committed text.

**Open choices:** choose, own commit, log as `X27-WO5b-n`, go on. Stop early only for a choice that changes steady results, identity of `std.*` units, or a frozen schema.

**Report:** at most 200 words: commits, each gate with its number, G2's table, pins, mutants, what the design review must rule, what WO6 finds.
