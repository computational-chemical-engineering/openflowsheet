# LINE08-TX-WO4: std.flash.dynamic and std.pid.dynamic

Build lane, `opus-engineer`. Worktree `.claude/worktrees/txwo4`, branch `wp/TX-WO4` (a36d3565c, = `wp/TX`: F7, X13 and TX to WO2d together). The worktree `tx` runs a wide run: do not touch it. Do not spawn sub-agents, do not push. **Budget: 170k tokens planned, 280k hard stop** (then commit what is complete, write where you stopped, end). Read by `grep` and ranges. Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`, newest text in worktree d08f7c. Registers: R-1389, R-1390.

**Authority.** `docs/design/TX-design.md` section 5 and section 9, row WO4; `docs/design/F7-refresh.md` 3.3 (the controller's rows) and 3.7 (the drum's rows, the parameters, the complete example document); ADR 0066 with Amendments 1 and 2 (Accepted). The controller's law R1 is accepted with A-11, so no signature is missing for `std.pid.dynamic`. Then `docs/TX_DECISIONS.md`, part TX-MRG, for the loop as it is now.

**What it is.** The two units exist as test probes in `tests/f7/drum_units.py` (428 lines: `Drum`, `Controller`, their manifests, `entries()`, `registry()`); `test_reactor_in_time.py`, `document_support.py` and `test_dynamic_document.py` use them. They become built-in units, version 1.0.0. TX adds no row and no parameter.

**Commits, in this order:**
1. **The move.** `src/openflowsheet/std/flash_dynamic.py` and `pid_dynamic.py`; `tests/f7/drum_units.py` only re-exports them. Every number of the F7 and TX suites stays: hash the runs of `tests/f7` and `tests/tx` before and after with TX-MRG's tools (`~/.cache/line07/txmrg/plug/hashruns.py`, `hash.sh`, `cmp.py`; copy them, write into your own folder): all bit-equal. A difference is a stop. `std.flash` and `std.pid` keep their bytes.
2. **The registry:** both units in the built-in registry, manifests under the same checks as every built-in unit (descriptor, holdups, energy, routing, documents of parameters and units). What F7's probes left open because they were tests (texts, bounds, units, a parameter without a domain) is made complete; a change of a row or a default is a stop.
3. **The pins** of the registry digest and the served surface, re-taken in a commit of their own by their generators, each named with its cause. Steady documents stay byte-equal: say how you showed it.
4. **The documents:** the units' reference pages through their generator, the example of 3.7 as a committed document that validates and runs, and what `messages/catalogue/refusals.yaml` and `application/v2_controllers.py` say of the two names now that they exist (a refusal that says "not available yet" is no longer true: say what stands and what TX-WO6 must still lift; do not open the run kind).
5. **The module `tests/f7/drum_units.py` is deleted at the end of this order** if its three users can import from `std` without an edited number; else it stays as the re-export and you say why.

**Acceptance, fixed now:**
- The example of 3.7 with the built-in units and `bdf.fixed1`: 9.81284 bar, 0.679875 and 0.493377 at 1800 s, each to its last printed digit.
- A version 2 revision that names the units directly and one that selects them through `variants` and `variant_parameters` give the same run, bit for bit.
- A steady solve of a document with the dynamic units: what the accepted texts say, tested; if they do not say it, a finding, no choice of your own.
- Faults that must fail: the frozen integral (the integral kept while the output is at its limit) against TX-A10's case as F7's and TX's tests judge it; a closed drum whose energy balance holds H in place of U; a manifest without the drum's holdup declaration.
- `tests/f7`, `tests/tx`, the registry, schema, message, page and surface tests that name what you touch; the same new tests once in `~/.cache/line07/default-venv` (no CoolProp, no server extra); ruff, mypy; `generator_checks.py --affected <your start>` (all pass at the start); F0. New modules at code health 9.0 or higher.

**Stop:** a row, a default or a parameter would have to change; a run of the F7 or TX suite moves; an accepted text contradicts another. Then the smallest case, both texts, your proposal; the independent rest first.

**Runs.** `.venv/bin` of the root checkout first on PATH, `PYTHONPATH=src:scripts`, OPENBLAS/OMP/MKL threads 1, at most 2 processes, each through `~/.cache/line07/light.sh`; both slots are shared with two other agents, so start long runs early and do other parts meanwhile. Logs by `grep` and `tail` only.
**Log:** a part TX-WO4 in `docs/TX_DECISIONS.md`, committed before the last long run. Commit trailers as in the rules. No em dashes.
**Report (at most 220 words):** the hash comparison; the pins that moved and why; the example's three numbers; the steady solve; faults refused; what TX-WO5 and TX-WO6 must know; findings; head; not verified.
