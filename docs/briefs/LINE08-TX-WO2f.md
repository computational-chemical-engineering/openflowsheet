# LINE08-TX-WO2f: a new matrix only where an event is close to zero

Build lane, `opus-engineer`. Worktree `.claude/worktrees/tx`, branch `wp/TX` (head a210253d5). A measurement that decides TX-WO2d; no production code is committed. Do not spawn sub-agents, do not push.
**Budget: 50k tokens planned, 90k hard stop.** Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`.

**Why.** TX-WO2e (`docs/TX_DECISIONS.md`, part TX-WO2e; read it whole) missed its criterion: one more iteration with the *kept* matrix leaves 9.2e-11 of the size at rtol 3e-5. With a *new* matrix the noise is at most 8.2e-15 at all nine tolerances and no event is false, but every solve then costs a Jacobian (11 to 67 % more time). S_g with the signed band also leaves a false event at 3e-5, and serves linear functions only.
A noise can only miscount an event at a state where the function is near its zero. So: refine only there.

**The rule under trial.** After the corrector has settled, read each event function that has algebraic columns. If for one of them |g| <= T, make one update with a **new** matrix at the settled state, judge the state again (bounds, underflow, row test), and store, book and read that state. Else the settled state stands. T = 0.1 rtol S, S the size of the function as R5's S_g gives it for a linear function; for any other function sum_j |dg/dx_j| (|x_j| + s_j) at that state. The largest noise measured is 7e-4 rtol of the size, so T has a margin of about 140. If T must be other than this, say so, with the number that forces it, and count that as a miss of this rule.

**Measure** in a trial copy made from `~/.cache/line07/txwo2e.hi7s` (copy it to your own folder, `mktemp -d -p ~/.cache/line07`; its scripts run "before", "kept" and "fresh"; add "near"):
1. False and missed events of the emulated pair at the nine tolerances of TX-WO2e, and of R5's table of functions at 1e-4 and 1e-6, rising and falling.
2. The noise over the size at the states with |g| <= T; and at the states with |g| > T whether the sign of g and of g plus or minus the band is that of the "fresh" state: count each that differs.
3. Cost, over the seven cases of TX-WO2e-5: Jacobians, evaluations, time, and how often the rule fires; also the drum with an event that stays near its threshold for the whole run (the worst case).
4. Runs without such an event keep their bits (the 16 of TX-WO2e-7). A rerun of one case gives the same bytes.

**The criterion, fixed before the run.** (a) No event false or missed in 1, but R5's two below the floor of their kind. (b) In 2: noise below phi over the size at every state inside T, and no differing sign outside it. (c) In the seven cases: at most 10 % more Jacobians and at most 5 % more time (least of 3; if the shared machine makes the time unsteady, say so and give the evaluations). The worst case of 3 is reported and is not part of (c).
If (a) to (c) hold, TX-WO2d builds this rule with the signed band and S_g is not built. If not, TX-WO2d builds S_g together with the kept iteration, and the miss at 3e-5 is judged on it. Report misses as misses; do not change the criterion.

**Speed.** Run independent cases side by side, at most 4 processes, OPENBLAS, OMP and MKL threads 1; timings alone, one process.
**Outcome.** MEASURED and FINDING lines in `docs/TX_DECISIONS.md`, part TX-WO2f, one commit, prefixed `TX-WO2f`, named paths, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes.
**Report (at most 200 words):** (a), (b), (c) met or not, with the worst number of each; the worst case's cost; what the rule changes in `dynamic/`; not verified.
