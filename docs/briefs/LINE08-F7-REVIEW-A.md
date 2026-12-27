# LINE08-F7-REVIEW-A: independent review of the first part of F7 (declarations, operators, opened points, absent components)

Design lane, `reviewer`. Read-only on code and texts: findings go into one new file, `docs/reviews/LINE08-F7-review-A.md`, committed on `wp/F7-REVA` in the worktree `.claude/worktrees/f7reva` (detached from the engineers; at d35d9593a; named path, no push). Do not spawn sub-agents. Rules: `docs/LINE08_RULES.md` in worktree d08f7c.
**Budget: 150k tokens planned; at 200k write what is open and stop.** Write each finding into the file when you have it. Questions are in order of weight.

**Why this part alone.** wp/X13 (the reactors) carries F7 up to d35d9593a and will merge into `main` before the rest of F7. Nothing of this part has been reviewed. The later part (`dynamic/{formula,corrector,trials,stepper,...}`, events, ledger, drum) gets its own review; do not read it, but where you find an error look whether `wp/F7` (4d70df1fa) has already repaired it and say so.
**What was built.** `git diff 44bc9d1ab d35d9593a -- src schemas`: 39 files, about 2650 lines. Commits: WO1 3b9964a07, efbc21f7d; WO2a 835366ac7, 8845f6ed5; WO4 30c66035a to 8ccc06844; WO3 5e05f2bd6; WO2c 884d16f62.
**The originals.** ADR 0066 with Amendment 1 (Accepted), `docs/adr/0066*.md` from "Amendment 1" on; `docs/design/F7-refresh.md` sections 3 and 4; `docs/derivations/F7-absent.md` sections 1, 3, 4; `docs/derivations/F7-rulings.md`; `docs/F7_DECISIONS.md` on the branch.
**Known, do not measure again.** WO2c: 263 columns of absent components at (P, H) against one-sided differences agree within 1.5e-6, 70 points with the switch off bit-equal; full CI legs have not run on it. `phase/multiphase.py` passed 2000 lines (goes to CH08).

**Questions, each answered with evidence (a run or a `file:line`).**
1. *Steady users.* Can anything of this part change the state, verdict, certificate or metadata of a steady flowsheet, or refuse one that ran? The claim is "additions only, only version stamps move". Look at `serialize.py`, `phase/contract.py`, `units_v2/compile.py`, `material/model.py`, `numerics/ptc.py`, `v2_compiled_run.py`.
2. *Residual and Jacobian* describe one function at one state: the opened point with a prescribed opening, the volumes by slot, the held and step operators, the column of an absent component. Compare with central or one-sided differences on cases of your own.
3. *The rank and steady-start checks* (ADR 0066 D7, A-6; `dynamic/index.py`): one system that is index 2 or rank deficient and passes, or one sound system that is refused.
4. *The declarations* (D3, D4, A-3b): can a manifest state a holdup, a rate state or a differential map that is wrong and accepted? Try six invalid documents of your own. Null payloads of the new registry kinds.
5. *Do the tests test?* Break the code under five assertions of `tests/f7` in a scratch clone.
6. *Frozen on merge:* names, schema members and message codes that become public with X13's merge and that you would not want to keep.

Mark each finding must-fix (before wp/X13 merges), should-fix or note, with the concrete input that goes wrong and the smallest fix. A statement about a source must be what that source says, not a summary of it. "Not found" is not "absent": say what you searched. Say how many statements you checked, of about how many, and which you could not decide.
**Environment.** `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src` (tests: `src:tests/f7:tests`), `OPENBLAS_NUM_THREADS=OMP_NUM_THREADS=MKL_NUM_THREADS=1`, run from the worktree; every run through `~/.cache/line07/light.sh`, one at a time; no wide run. Faults only in a clone in your own folder (`mktemp -d -p ~/.cache/line07`). Stop a process only by its own id. Commit trailers: `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes.
**Report (250 words):** the must-fixes, the count of the others, the answers to 1 to 3 in one line each, and the verdict: may this part go to `main` with X13 after its must-fixes.
