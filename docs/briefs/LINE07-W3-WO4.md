# LINE07-W3-WO4: declared tear seeds on the v2 compiled route (Opus)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context; at the cap commit what is complete, write where you stopped in `docs/W3_DECISIONS.md`,
end. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3` (base a0695425 or later). Run
with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. Another agent (specifier W3.1b)
may commit docs on the same branch meanwhile: commit only your named paths; on `index.lock` wait and retry. Do not
push. Long runs (start_digests, slice_e2e, the surface suites) through
`/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh` (read its header for usage), log under
`~/.cache/line07/`.

## Task

Build W3-WO4 exactly as `docs/derivations/W3-cycle-start.md` specifies: §4 the design (normative), §5 the work order
(steps 1-4, the synthetic loop, gates C1-C14, stops). Read §1-§3 for the facts and decisions, §7 findings F4-F10 for
the defaults you apply (log each one you rely on as `W3-WO4-<n>` in `docs/W3_DECISIONS.md`). Do not build §6's Q7
probe (it needs WO2, WO3, WO5) and do not touch the conversion reactor or the component separator (finding F3 goes
to WO2/WO3). The ADR 0065 amendment in §8 is not yours: do not edit any ADR.

Step 1 (the baseline) is committed before any route change, so that C1 compares against the unchanged code.

## Acceptance (the orchestrator judges on these alone)

Gates C1 to C14 of §5 with their numbers (C1's N reported; C3's G17 strings quoted before and after), each PASS or
MISS. Plus `ruff check` clean on the files you touched. A stop of §5 is reported, not worked around.

## Report (200-300 words)

C1-C14 one line each with the number; commit shas; W3-WO4 decisions; anything left over.
