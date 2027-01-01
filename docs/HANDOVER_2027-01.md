# Handover of the development of OpenFlowsheet, January 2027

From session OpenFlowsheet-TR09 to session OpenFlowSheet. **Handed over** (section 8): the new session now writes, the old one does not.
Position, log and ledger stay in their own files; this page holds what they do not.

## 1. Where to start

1. Skill `line08` (`.claude/skills/line08/SKILL.md`); it names the state, rules, log and ledger. `docs/LINE08_STATE.md` has the position and the next action.
2. `docs/LINE08_RULES.md`, with the working rules that until now were only in the old session's memory (its last section).
3. There is no 0.9 line yet: no state file, no ledger, no skill, no `release/lines/0.9.json`. Making them is the first work of the new session, after the card on the plan of 0.9. Precedent: how 0.8 followed 0.7.

## 2. What the old session finished, and what it hands over

| Step | State |
| --- | --- |
| 0.8.0: PyPI, GitHub release (run 53113741597) | done, 2027-01-01 13:41Z; nobody needs to watch it any more |
| The date in `CHANGELOG.md`; the last entry in `docs/REL080_DECISIONS.md`; merge of wp/REL080 into `main`; F0 on `main`; push | done: merged at 87668a307, F0 PASS. **Handed over:** the push runs of `main`, 53147047108 (f1b962733) and the run of the commit that holds this page; nobody watches them |
| Ledger at 0 problems (FINDING LEDGER-TAG-GAP) | done |
| `executed` texts for the cards of 0.8.0 | done, through hub |
| wp/POST080-BUILD: CI, merge into `main` | **handed over, not merged**: pushed at c0653f67c, CI run **53154451145**. See the steps below |
| The job `reactor` at C | handed over (section 4) |

Steps for wp/POST080-BUILD: when all legs are green at c0653f67c, merge into `main` under the standing approval (`docs/LINE07_RULES.md`, lines 75 to 78), run F0 on `main`, push, and set the ledger rows POST080-BUILD, -RULE and -KILL to `merged` with the merge commit. Checked locally: 34 test files that it changes or that read its documents pass after the merge of `main` into it. The pre-push check ran before that merge: it failed `count-tests` and `wo-ledger-0.8`, both from the old ledger (FINDING LEDGER-TAG-GAP), which the merge repairs; its last step, `generators`, was stopped, so CI is the first full judge of the generator checks. In the CI run, look at the kill-chain times and T07's budget times in the joined junit on Windows, macOS and Arm: they were never measured there.

## 3. Worktrees and branches

Nothing is deleted in the handover. "May go" means: clean or fully committed elsewhere, and no longer needed. The new session removes them, with `git worktree remove` and never with `--force` before a look.

| Worktree | Branch | Verdict |
| --- | --- | --- |
| `.claude/worktrees/d08f7c` | wp/D08-F7-CHECK | may go: its records are on `main` |
| `.claude/worktrees/rel080` | wp/REL080 | may go after the release merge |
| `.claude/worktrees/post080b` | wp/POST080-BUILD | handed over; may go after its merge |
| `.claude/worktrees/post080r` | wp/POST080-RULE | may go: merged into wp/POST080-BUILD |
| `.claude/worktrees/rc-c-080`, `rel080-gate` | detached, a354224b3 (the stopped candidate) | may go |
| `.claude/worktrees/rc-c2-080`, `rel080-gate2` | detached, 98d311126 (C) | may go after the release is published |
| `.claude/worktrees/k0`, `k1p` | wp/K0, pilot/K1P | keep the **branches**: the measurements for the compiled kernel (ADR 0079, SCALE-C, 0.9). The worktrees may go |
| `.claude/worktrees/codex-review-20261212` | review/codex-2026-12 | keep the branch (a review outside `main`); the worktree may go |
| `~/.cache/line07/rel071-rc/rc/{idaes-wt,nlp-wt}`, `rel080-rc/rc/idaes-wt`, `rel080-rc2/rc/{idaes-wt,nlp-wt}` | detached | may go after the publication |
| `~/.cache/line07/txwo1a.XmkG/{base,new}` | detached | may go. `new` has 11 changed or new files; each is byte-equal to a version in the history (checked 2027-01-01) |
| `.git/codehealth/base-77fbdfcf...` | detached | belongs to the codehealth tool: leave it |

Branches that are not in `main` and have no worktree: `wp/REL080-WA` and `-WB` (judged, contained in wp/REL080 by their merges), `wp/D08-TX4`, `wp/X13-Q8` (not adopted), `wp/D08-SCALE`, `wp/DOCFIX`, `wp/W3`, `wp/REL060-c1`,
`wp/REL070-c1`, `review/codex-2026-11`, `int/0.5`, `wp/SP` and the `S19`, `scratch/`, `wip/`, `backup/` branches of November. None holds open work. Keep them until somebody has compared each with `main`: that was not done for this page.

`.venv-nlp.before-0.8` in the root checkout is the old optional environment; it may go after the release.

## 4. Jobs, and work that is open

No agent, queue job or cron job of this project runs; at the switch no background shell of the old session waits either (section 8 says so). Two leftover shells (PID 1135117 of 2026-12-25 and 3300363, loops that wait for a file and for a script of this line) do no work and may be stopped.

- **The job `reactor` at C** (GitHub, never run there): dispatch it on a branch at C, not on the release's own runs. It is information, not a condition of the release.
- **Rulings for the design lane:** S7 (a method that refuses ends the run as `step_too_short`), FINDING TX-WO14-A, D08-X13-R10. All three end in typed refusals, none in a wrong result.
- **F7-LONG:** the line item is ready in `docs/derivations/POST080-rulings.md`, section 2, B3; it goes into `release/lines/0.9.json` when that file is made.
- **A gap for 0.9:** no timed test shows that the real reactor child ends itself on time.
- **First change to the product after the tag:** release procedure §7.4 (version `0.9.0.dev0`, the working envelope, five re-taken records).
- **PROPOSAL of ORCH-VER-1:** check a stored result again with a newer version, and continue an older checkpoint (log, 2026-12-27 20:43Z).

## 5. Cards on the Decision Desk

| Card | State |
| --- | --- |
| `ofs-08-080-release` A | carried out by the old session |
| `ofs-09-release-rules` A | carried out on wp/POST080-BUILD; in force on `main` only with its merge |
| `ofs-08-rel080-v17-carry` A, `ofs-08-rel080-standing` A | carried out; their rows were dated again with the release card |

No other signed card waits. **Not filed yet, for the new session:** the plan of 0.9, with the interface for external models and `v17-c4` on it; the card of ADR 0079 (compiled Peng-Robinson).
Defaults until the user decides: the roadmap's order for 0.9 stands, and nothing of it starts.

## 6. What the user decided about the time after 0.8.0, and what is only proposed

**Decided.**
- 0.9's contents are the roadmap's section "0.9: design toolkit"; what moved there from 0.8 comes first, speed before the estimator (card `ofs-08-tx-merge` A, 2026-12-30).
- OpenFlowsheet gets a **general** way to include detailed external models, attractive to people with any modelling tool, if possible with an interface that follows a common convention or format. Tool-specific models come in through an adapter (the user, 2026-12-31).
- With it comes a specification of what a model must offer, which can be given to a coding agent that writes one. Derivatives from a converged external model are part of the plan (the user, 2026-12-31).
- The user agreed to this outline as the direction: a small neutral contract for a unit (material and energy ports, parameters, validate, calculate) with CAPE-OPEN's concepts; FMI import as the first standard format; a CAPE-OPEN bridge later (X15); adapters as separate packages; a test kit; acceptance on at least one model outside the adapter's own tool.

- Development is to go clearly faster. A smaller release is fine if it then comes earlier, and the order of the features is to be chosen so that the final goal is reached in the most efficient way (the user, 2027-01-01). The contents and the order that follow from this are still to be proposed, on the card for the plan of 0.9.

**Proposed, not decided.** The details of that contract and the choice of the standard; its place in 0.9, before or after the other items; the form of the specification (one document, levels "connects", "efficient", "optimisation-ready", a check in the test kit for every requirement); the agent campaign `v17-c4` and its cost.

**Started:** nothing. There is no design note, no card text, no `v17-c4` registration and no `0.9.json`. Order that was planned: a short design note, then the specification with its test kit, both on one card with the plan of 0.9.

**Out of date, do not follow:** the notes on the move to TR09, on `v17-c3` as the first item of 0.7 (done), and on the code-health campaign before 0.5 (done).

## 7. Agreements with others

- **hub:** Desk cards, doorbells, the limits on cores and agents; its procedures directory is the source, not this page. At most two agents at a time is `CLAUDE.md`'s rule.
- **codex** (review) through hub's contact procedure. The state file and the log name no open request.
- **cce-code-health:** tool faults go to its steward session. The state file and the log name none that is open. Every request to land code carries the line "health: codehealth diff PASS|FAIL at <commit>; debt of the touched files <before> -> <after>".
- **Agents that worked:** `opus-engineer` for numerics, `sonnet-implementer` for bounded work with a complete brief, `specifier` and `derivation-checker` before a build, one `reviewer` per package. The orchestrator reads the diff and runs the tests that the agent did not run.

## 8. Status of the handover

2027-01-01 14:51Z: **handed over**, at the user's request the same afternoon, without waiting for the CI run of wp/POST080-BUILD. No agent, watcher or background shell of the old session writes in the repository. The old session answers questions for some days and changes nothing.
