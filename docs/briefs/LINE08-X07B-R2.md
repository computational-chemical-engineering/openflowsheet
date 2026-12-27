# LINE08-X07B-R2: a name of the least or greatest entry, compared between machines

Design lane, `specifier`. Worktree `.claude/worktrees/x07b`, branch `wp/X07b` (964eb7ccc). **Budget: 60k tokens planned, 120k hard stop.** Do not spawn sub-agents, do not push. Another agent (X07B-13) works in the same tree on `scripts/` and `benchmarks/`: you write **only** `docs/derivations/X07b-ruling-1.md` (a dated addition; accepted text is not rewritten) and one register entry, in one commit made with `git commit -- <those paths>`. Read by `grep` and ranges. Rules: `docs/LINE08_RULES.md`, newest text in worktree d08f7c.

**The question.** Q-F2's `closest` in `benchmarks/m03/nlp-measurements.json` names the start with the smallest margin, its quantity and its ratio. Under the kernel `Sandybridge` the nlp module fails on `q_f2.closest.start: 2 against 1` and on nothing else. Ruling 1, section 5, last but one point, kept the older exception, which leaves the start out only where the two documents' smallest ratios agree within 1e-9 relative (`tests/m03_fixture_compare.py`, `_leave_out_the_closest_start`).

**Measured** (FINDING X07B-12-6, `docs/X07b_DECISIONS.md`): the quantity is Ipopt's final primal infeasibility, tolerance 1e-8. Starts 0, 1, 2: recorded 5.82e-11, 1.16e-10, 5.09e-11 (ratio 85.9, start 1); `Nehalem` 3.64e-11, 7.28e-11, 7.28e-11 (137.4, start 1 by order); `Sandybridge` 3.64e-11, 5.09e-11, 5.82e-11 (171.8, start 2). The registered margin factor is 10. Dispatches 2 and 3 passed on all three platforms, but their runners' kernels vary.

**The engineer's proposal** (not built): on every machine `closest` is judged within its own report: it is exactly the first of the least ratio over that report's starts, with that quantity and ratio, and its ratio is at least the margin factor; its start is compared with the record on the recorded class only; its quantity stays compared everywhere. This is B8's rule for NLP-1's candidate.

**Decide, with reasons:**
1. Accept, correct or refuse the proposal. If accepted: may `quantity` stay compared, or can it move for the same reason? Is each number from which `closest` follows still compared elsewhere, so that nothing is lost? Name the path for each.
2. **The whole class, so that this does not come back:** which other members of the compared documents (the M03 fixtures, `nlp-measurements.json`, the emitted documents) name an entry by a least or greatest value, or an order, that roundoff can decide? List them, each with its rule. Say what you searched.
3. The assertion's text and number as the next B row(s), and the injected faults that must be refused: at least a wrong start, a wrong ratio, a wrong quantity, a ratio under the factor.
No tolerance is widened. Prove the rule on the reports in hand (a small script in your scratch directory; three kernels through `OPENBLAS_CORETYPE`, dispatches 2 and 3 in `~/.cache/line07/x07b4-env{2,3}/art/`).

**Runs.** `.venv/bin` of the root checkout first on PATH, `PYTHONPATH=src`, one process at a time through `~/.cache/line07/light.sh`; the nlp environment is `~/.cache/line07/x07b3a/env` (read only). Register: R-1382. Commit prefixed `X07B-R2`, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes.
**Report (at most 200 words):** the ruling; the list of item 2; what the proof showed; not verified.
