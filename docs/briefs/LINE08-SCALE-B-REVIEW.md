# LINE08-SCALE-B-REVIEW: independent review of the lockstep trials

Design lane, `reviewer`. Read only on code: worktree `.claude/worktrees/scaleb`, branch `wp/SCALE-B`, head 700443e43, parent main 0066c7f9a (`git diff main...HEAD`; `src/` about 600 lines). A wide run of that head is under way in `~/.cache/line07/scaleb2/wide`: leave it alone. Do not spawn sub-agents, do not push. **Budget: 150k tokens planned, 220k hard stop.** Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`, in worktree d08f7c.

**What it is.** The trials of one tangent-plane stability test advance together, one batched call of the property model per round, in the solver (`phase/lockstep.py`, `phase/trials.py`, `phase/reuse.py`, `phase/multiphase.py`) and, with a driver of its own, in the verifier (`verify/tpd_search.py`). Its claim: a column of ten stages takes 17.6 s of CPU in place of 67.8 s, and **no bit of any result moves** but the provenance hashes.

**Authority.** `docs/design/D08-scale.md` sections 3, 4, 5.2 and 6; ADR 0064 D2, D5 and D6; ADR 0005 D3; ADR 0080 D2. The log: `docs/PERF_DECISIONS.md`, parts SCALE-B and SCALE-B2, with its gates.

**Judge.**
1. *One arithmetic.* Is the generator form of each minimisation the old code, step by step: caps, order of evaluation, what the last point is, a refusal in the middle, the evaluation cap in the verifier (its old exception is gone), merged jobs, counters, record texts? Look for a path that the bitwise cases do not reach.
2. *`batch_exact`.* Is "a batch of N points is N single calls, bitwise" true of every operation in `methods/cubic_pr.py` for a reason, or by today's numpy only (SIMD loops with a scalar rest, reductions, `np.roots`-like code, alignment, strides)? What may differ on ARM, macOS and Windows, or in another numpy? Is B1's test strong enough to catch it there, and what happens to a user whose numpy differs from ours: a wrong result, or a slower or differently rounded one?
3. *Speculation and exceptions.* Job 2 runs before it is known to be wanted: can that change a store, a count, a record, or what a caller sees? The drivers catch every `Exception` and go again job by job: can that hide a fault of ours for good (a batch path that always fails and is only slow)? Is there a test that would notice?
4. *Independence of the verifier.* It still imports nothing of `phase/`; does anything now make solver and verifier share a wrong number that they did not share before?
5. *The merge.* The table "What the merge met": is a change of main missing (F5's exclusions, X13, F7, F6)? Is the repair of `_job` complete?
6. *The tests.* Which fault would pass them? Plant at least two in a scratch copy (for example a batch that returns the wrong point's column; an iterate prefetched under the wrong key) and say what caught them.
7. *The pins and the claim.* Do the forced-hash proof and the comparison script show what the log says?

Say how many statements of the log you checked, of about how many, and which you could not decide. "Not found" is not "absent": say what you searched.

**Runs.** `.venv/bin` of the root checkout first on PATH, `PYTHONPATH=src:.:scripts`, OPENBLAS, OMP and MKL threads 1, one process, through `~/.cache/line07/light.sh`; scratch copies in `~/.cache/line07/scaleb-rev/`.
**Deliver:** `docs/reviews/LINE08-SCALE-B-review.md`, written in worktree scaleb and committed there alone (trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`; no em dashes): findings numbered, each must-fix, should-fix or note, with file and line, the smallest case and the repair.
**Report (at most 200 words):** must-fix and should-fix in a line each; the answer to 2 in two sentences; what you planted; head; not verified.
