# X28F-WO4: the routing of the held set (phase controller, ADR 0065 D9)

Agent: `opus-engineer`, worktree `.claude/worktrees/x28f`, branch `wp/X28F` (WO1, WO2, WO2b, WO3 and main are in). Do not spawn sub-agents. Context: 200k planned, 350k hard stop (commit, write where you stopped, end).

**Approval.** Card `ofs-09-solver-core`, choice A, VERIFIED 2027-01-01. It covers WO4 of `docs/design/X28F-bound.md` Revision 3 (commit 071756096) as written. A change of the rule itself is not covered: if the built code needs one, stop and report.

**Specification:** that note: 4.4 with all [R2] and [R3] marks, 4.1 step 5 for the caught refusal (`reactivation_seed_unavailable`), section 8 items 2 and 6 (Amendment 15's D9 text, the guide's sentence), the row WO4 of section 9 with every acceptance case, gates G1 to G4. Findings behind it: `docs/derivations/X28F-check.md`. What WO3 left: `docs/X28F_DECISIONS.md`, section WO3.

## Work, one commit or more each

1. `V2Problem.phase_routing`, `within`, `_phase_report`. With `last_start` unset every byte is today's: show that first.
2. The caught refusal: a last start that fails raises the first refusal, same text.
3. Tests: the row's duties and bytes; the rule by itself (the flash's set larger, different, tm >= -1e-12: today's answer); wrong versions of the rule, at least six, each failing a test.
4. Texts: Amendment 15 (stays Proposed; the merge sets Accepted), guide, register entry R-1476, the log. R-1471 and R-1472 belong to other branches.
5. **G4,** not measured by WO3: the time of failed runs with and without the last start, as the note asks.
6. **The public known limitation** that the card asks for: trace flows in recycles with very little purge, naming 0.8.0. Take the facts from the note (section 7) and `docs/derivations/X28F-check.md` and say no more than they show. In `CHANGELOG.md` under "Unreleased" and in `docs-site/guide/limitations.md`, in plain words: when it happens, how large the error can be, how a user sees it, what to do. In the same place of the changelog: what this package repairs for a user (WO1 to WO4), with "in 0.8.0".

## Acceptance (C: a condition of the signed card)

- C: 35554.6637, 35554.664 W and the third duty of the note give a result, with the numbers of the row.
- C: the 3 reactant cases and 400 of 400 random steps still converge with the joined code (WO3's harness).
- C: the ledger (`docs/design/prototypes/x28f/ledger.sh`) at your last commit in `src`, against WO3's (`~/.cache/line07/x28fc-ledger2.d`): 0 converged runs moved, iterations included. A moved digit is a stop, not a re-pin. Main came in between: a row that main changes is explained by its commit.
- F0 PASS; generator checks; message fixtures; ruff; mypy; codehealth against main PASS. The wide run last, with WO3's selection.

**Running.** Root `.venv/bin` first on PATH and `PYTHONPATH=src`. Short runs through `~/.cache/line07/light.sh`, long ones through `.claude/skills/line07/run.sh`, at most 3 cores, job names with the prefix `x28fd-`, test folders below `~/.cache/line07/pt/`. Paths staged by name; no absolute local path in new committed text. Do not push.

**Report:** at most 250 words: commits, each acceptance with its numbers, G4, choices, what is open.
