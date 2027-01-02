# X28F-WO2b: a result found from empty recycles says so

Agent: `opus-engineer`, worktree `.claude/worktrees/x28f`, branch `wp/X28F`. Do not spawn sub-agents. Context: 150k planned, 220k hard stop.

**Why.** The third start (WO2, `docs/design/X28F-bound.md` 4.3) drops the user's hint. With several steady states it may find another one than the hint meant. The user must be able to see that.

**What.** A notice `empty_start_used` (no parameter, or the recycle streams if that costs nothing) on a run whose reported, converged result came from the third start **and** whose flowsheet has no `std.cstr`. No other run has it: not the second start, not a failed run, not a flowsheet with a tank (these converge like this in 0.8.0 and keep their bytes).
- The catalogue entry says in plain words: the calculation did not succeed from the given starting values; it was solved from empty recycle streams; the starting values of the recycles were not used; if the flowsheet can have several steady states, compare with a start nearer to the one you want. Follow the neighbours in `messages/catalogue/notices.yaml` and the rules of the MSG package; regenerate the message pages and whatever pins them.
- `v2_repropagation.start_source` tells the starts of a result today; extend it or the record next to it in the smallest way. WO3 (not yours, not approved yet) will add `last_start_used` by the same path, so leave the path open for a second code, and build nothing for it.
- ADR 0065 Amendment 15 (Proposed) gets one sentence; correct there and in section 5 of the note that F4 can also move the certificate of a converged solve whose certificate is `FAILED` (finding of WO1). Log in `docs/X28F_DECISIONS.md`. A register entry if the package's other entries do that.

**Acceptance.**
1. 340 to 500 kW (six duties) and the vapour recycled at -350 and -400 kW have the notice; 320, 520 and 700 kW do not; the `std.cstr` flowsheets of `tests/x13` that use the third start do not; a run that fails from all starts does not.
2. Ledger (`docs/design/prototypes/x28f/ledger.sh`) over tests/f4 f5 f6 w3 x08 x09 x13 tx against `~/.cache/line07/tmp/x28fb-ledger-head`: no run moved but those that have the notice.
3. F0 (`scripts/corpus_identity.py --check`) PASS; the message tests, `tests/test_generator_checks.py`, `tests/f6/test_cold_recycle.py`, `tests/f6/test_repropagated_start.py`; ruff, mypy; `codehealth diff` PASS.

No change of `numerics/newton.py`, `phase/contract.py` or `V2Problem.phase_routing`. Set `PYTHONPATH=src`: the root environment imports the main checkout's `src`. Runs: short ones through `~/.cache/line07/light.sh`, long ones through `.claude/skills/line07/run.sh`, at most 3 cores. Paths staged by name. Do not push.

Report: at most 200 words: commits, acceptance 1 to 3 with numbers, choices, what is open.
