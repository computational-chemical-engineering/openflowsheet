# LINE08-D08-TX: the transient integrator and its work orders

Design lane, `architect`. New worktree `.claude/worktrees/d08tx`, branch `wp/D08-TX2` (the old `wp/D08-TX` holds the registration and is merged) from `wp/F7` (4d70df1fa). Rules: `docs/LINE08_RULES.md`. No production code. Do not spawn sub-agents, do not push. **Budget 170k tokens, hard stop 250k:** the parts are in order of weight; commit each when it stands; at the stop, say which are open.

**The task.** F7 has built the equation form for dynamics, the events, the ledger and a step loop of fixed order 1 to 3 without error control (`bdf.fixed1` and its test orders; `src/openflowsheet/dynamic/`, 3478 lines). TX makes it a product: an integrator of order 1 to 5 with error control, the dynamic units and the PI controller in `std/`, a co-simulated unit, and `transient` as a run kind that users call. Design it so that an Opus engineer can build it in work orders of at most 300k tokens each, without a new design question.

**Settled, do not reopen.** `docs/derivations/TX-registration.md`: the nine cases, references, criteria TX-A1 to A18, C = 100. ADR 0066 (D4 to D7, D14 to D17, Amendments 1 and 2), ADR 0065 D10, ADR 0067 D8; `docs/design/F7-refresh.md` (section 3.6 and "Then TX", about line 668); `F7-rulings.md` R1 to R3; `F7-rulings-R3.md`. The integrator is owned; IDAS only checks it.
Defaults taken by the orchestrator: O-TX5 yes (TX-9B also runs as a flowsheet of `std.*` units: a problem-level run is not enough for the line's acceptance); variable-step BDF with fixed leading coefficient, as the registration's order table demands. A textbook method (Brenan, Campbell, Petzold 1996; Hindmarsh and others 2005) is cited, not derived again.

**Deliverable 1: `docs/design/TX-design.md`, at most 350 lines.**
1. The integrator: predictor, corrector, iteration matrix (when kept; TX-A12 asks a bitwise restart), error test and norm with algebraic columns, order and step choice, start and restart after an event, first step after an empty volume (TXR-F4). What of `stepper.py`, `corrector.py`, `search.py`, `regroup.py`, `location.py` stays, changes or goes, by module; how the phase-event cost limits of `F7-rulings-R3.md` fare when the order changes.
2. The ledger under a variable step and order (TX-A7: closure to roundoff).
3. Tolerances and options: per-column absolute tolerances (TXR-F3), names, defaults, refusals.
4. The dynamic `std.*` units (drum, tank, valve, `std.pid` with back-calculation): which rows, which parameters are new, what a version 2 document says; what the two probe units of the tests become.
5. Co-simulation (TX-8, A14, A15; ADR 0008 Amendment 1): exchange step, interface energy, certificate words, the code of TXR-F5, state export.
6. The run kind `transient`: operation, scenario document, result, certificate, checkpoint and resume; what F7-WO7b and WO8 will have built (they are not built yet: name the interface you need from each).
7. The reactor (X13, on `wp/X13`): not in 0.8 as a dynamic unit; say in five lines what of its design TX must not block.
**Deliverable 2: TX's ADR** (number 0083, Proposed): the decisions of the note that bind users or interfaces, alternatives rejected, exit tests, migration. At most 150 lines.
**Deliverable 3: the work orders:** a table with id, content, files, exit ids, tests with a control, size in tokens, dependencies on F7-WO7b, WO8 and each other, and which may run side by side. First the smallest piece that can fail: which one is that, and what number decides?

**Judge the premises:** where the registration, the ADR and the built code disagree, say so with `file:line`; a premise that fails is a stop. You may run small probes in your own folder (`mktemp -d -p ~/.cache/line07`; `light.sh`, one core).
**Reading, narrow:** the registration (363 lines) whole; ADR 0066 and F7-refresh by section; module texts and signatures of `src/openflowsheet/dynamic/`, bodies only where the design depends on them.
Register R-1297 to R-1309. **Environment.** `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src:tests/f7:tests`, threads at 1. Text: plain English, no em dashes.
**Report (250 words):** the design in five sentences, the work orders with sizes, the riskiest one and its deciding number, premises that failed, what waits for the user.
