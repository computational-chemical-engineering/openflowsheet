# X28F-WO3: the last start with held blockers (Newton core)

Agent: `opus-engineer`, worktree `.claude/worktrees/x28fc`, branch `wp/X28F-WO3` (from wp/X28F at 8cf95ba8a). Do not spawn sub-agents. Context: 250k planned, 350k hard stop (commit, write where you stopped, end).

**Approval.** Card `ofs-09-solver-core`, choice A, VERIFIED 2027-01-01 (log: `docs/LINE08_DECISIONS.md` on main). It covers WO3 and WO4 of `docs/design/X28F-bound.md` Revision 3 as written. A change of the rule itself is not covered: if the built core needs one, stop and report.

**Specification:** `docs/design/X28F-bound.md`: 4.1 (step 5), 4.2 with all [R3] marks, section 8 item 1 (the text of K03 5.3 (f) and (g)), item 2 (Amendment 15, its WO3 part), the row WO3 of the work orders, and the gates G1 to G4. Findings behind it: `docs/derivations/X28F-check.md`. Prototypes, to be read and not copied in: `docs/design/prototypes/x28f/hold.py`, `last.py` (mode `after` is the rule).

## Order of work, one commit or more each

1. `numerics/newton.py`: (f) and (g), behind `hold_blocked`. With it unset the core is bit for bit today's: show that first (the core's tests, and the ledger of step 4 on a small directory).
2. 4.1 step 5: the last start in the v2 route, and the one line in `phase/contract.py`. Not `V2Problem.phase_routing` and not the caught refusal (`reactivation_seed_unavailable`): those are WO4.
3. The notice `last_start_used`, by the path of `empty_start_used` (2fd97f2e3, already in this branch; its own gates still run, and a later repair of it comes from wp/X28F by a merge).
4. Tests of the WO3 row, the added [R3] ones included: each of the four wrong versions of (g) in section 4 of the check must fail a test. Then G1 to G4.
5. K03's text, Amendment 15's WO3 part (Proposed stays; the merge sets Accepted), register entries, `docs/X28F_DECISIONS.md`.

## Acceptance (conditions of the signed card are marked C)

- C: the 3 reactant cases and 400 of 400 random steps converge with the built core. X27's harness is in `.claude/worktrees/x27/docs/design/prototypes/x27`; read only, another suite runs in that worktree.
- C: the ledger (`docs/design/prototypes/x28f/ledger.sh`, tests/f4 f5 f6 w3 x08 x09 x13 tx) against `~/.cache/line07/tmp/x28fb-ledger-head` (that is wp/X28F after WO2, before WO2b: the runs with the notice `empty_start_used` differ by that notice only): 0 converged runs moved, iterations included. List each run that newly converges, with its independent answer (G2). A moved digit is a stop, not a re-pin.
- F0 PASS; `tests/test_generator_checks.py`; ruff; mypy; `codehealth diff` PASS (`/home/eajfpeters/Code/cce-code-health/.venv/bin/codehealth`).
- The wide run last (`~/.cache/line07/wide.sh`, selection of WO12 in `docs/X28F_DECISIONS.md` "Gates"). Start it, and wait for its one notice only if nothing else is left.

**Running.** Root `.venv/bin` first on PATH and `PYTHONPATH=src`: the root environment imports the main checkout's `src`. Short runs through `~/.cache/line07/light.sh`, long ones through `.claude/skills/line07/run.sh`; at most 3 cores. Paths staged by name. Do not push.

**Report:** at most 250 words: commits, each acceptance with its numbers, the newly converged runs, choices, what is open.
