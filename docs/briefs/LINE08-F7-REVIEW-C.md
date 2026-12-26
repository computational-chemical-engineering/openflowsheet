# LINE08-F7-REVIEW-C: independent review of F7, third part: jobs, stored files, the public interface

Design lane, `reviewer`. Worktree `.claude/worktrees/f7`, branch `wp/F7` at f89093197. Read-only on code and texts: findings go into one new file, `docs/reviews/LINE08-F7-review-C.md`, committed there (named path, no push). Do not spawn sub-agents. Rules: `docs/LINE08_RULES.md` in worktree d08f7c and, through it, `docs/LINE07_RULES.md`.
**Budget: 130k tokens planned, 200k hard stop: write what is open and stop.** Write each finding into the file when you have it. Questions are in order of weight.

**Why.** This is what a user and an agent meet of F7 in 0.8, and what stays readable in stored files. Review B has the step loop: do not read it.
**What was built.** `git diff d35d9593a f89093197 -- schemas src`, less the paths of review B (`docs/briefs/LINE08-F7-REVIEW-B.md`, "What was built"): 14 schemas, `runs/`, `application/{job_*,operations,validation*,store,local,cli}.py`, `application/jobs/`, `dynamic/{checkpoint,resume,trajectory}.py`, `studies/nlp/{greybox,resume,revision}.py`, the message catalogue, `registry/builtin/runs.json`; and `evidence/F7/`, the envelope rows L-F7-1, L-F7-2, U06, U08, the changelog lines.
**The originals.** ADR 0066 with Amendment 1 (Accepted; Amendment 2 is Proposed), `docs/design/F7-refresh.md` sections 3 and 4, `docs/derivations/F7-rulings.md`, `docs/derivations/F7-absent.md`, and `docs/F7_DECISIONS.md` on the branch by part and `grep` (815 lines and more). `docs/LINE08_DECISIONS.md` in worktree d08f7c has the judgments.

Mark each finding must-fix (before wp/F7 merges), should-fix or note, with the concrete input that goes wrong and the smallest fix. A statement about a source must be what that source says, not an abstract or a summary of it. "Not found" is not "absent": say what you searched. Say how many statements you checked, of about how many, and which you could not decide.
**Environment.** `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src` (tests: `src:tests/f7:tests/f6:tests`), OPENBLAS, OMP and MKL threads 1; every run through `~/.cache/line07/light.sh`, one at a time; no wide run (the orchestrator's runs at this head). Faults only in a clone in your own folder (`mktemp -d -p ~/.cache/line07`). Stop a process only by its own id. Commit trailers: `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes.

**Questions, each answered with evidence (a run or a `file:line`).**
1. *Resume.* Can a resumed run or `optimize` job differ from the uninterrupted one and say nothing, or accept a checkpoint that is not its own? Try changed input, policy, extension set, a flipped byte, a path outside the project, a job killed while it writes.
2. *Existing users.* Can `submit_job`, `solve`, `optimize`, stored jobs and stored requests of 0.7.1 behave otherwise or fail to load? The claim: stored `optimize` requests keep their SHA, and an old client ignores the new members.
3. *Authorisation.* `submit_run` and `run` over HTTP and MCP: is each scope the one that `submit_job` asks for, with no way around it?
4. *`submit_run.md`:* the independent description review that `tests/test_t08_w2_description_reviews.py` asks for. Read `docs/briefs/T08-description-review.md` and `application/bindings/descriptions/REVIEW.json` for the form; give your verdict on the text and the exact entry the orchestrator must write. You do not write a user's approval.
5. *Frozen on merge:* names, schema members and message codes that become public and that you would not want to keep. TX will write `s`, `X`, `t_r` and `slope_length` into these schemas: enough room?
6. *Texts.* Does each statement in the manifest, the envelope rows and the changelog hold against the code and the ADR? In particular, that dynamic simulation is not available yet.
7. *Do the tests test?* Break the code under five assertions of `tests/test_f7_*.py`, `tests/f7/test_resume.py` and `test_trajectory.py`.

**Report (250 words):** the must-fixes, the count of the others, the answers to 1 to 4 in one line each, the verdict.
