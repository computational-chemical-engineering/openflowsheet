# LINE08-D08-TX-CHECK: does the changed ledger rule of the transient integrator hold? (`derivation-checker`)

**Do not spawn sub-agents yourself.** Read-only in the repository except one new file (below). Plan 100k tokens, stop at 150k and report what you have. Worktree `.claude/worktrees/d08tx`, branch `wp/D08-TX2` (head 31dde6ad7). Rules: `docs/LINE08_RULES.md` in worktree d08f7c. No numerics of the product change here.

**Why.** ADR 0066 A-8 is signed by the user (`docs/adr/0066*.md:467-472`): after a BDF step the accepted holdup is taken from its own row, `x_c := (F_r(x) - psi_r)/a`, "to roundoff, at every order and at every corrector tolerance". The design of the integrator (`docs/design/TX-design.md` section 3, ADR 0083 D3) says that this fails for stiff rows and replaces it. The user will be asked to amend a signed rule, so the claim needs an independent check. Nothing is built on it before your verdict.

**The claims, to be re-derived by you and not read off the note:**
1. **Failure.** The own-row value carries the error of the other columns times |dF_r/dx_j|/a. Give the condition under which A-8 loses the holdup, and the condition under which it amplifies from step to step.
2. **Closure.** With the row test `|F_r(x) - (a x_c + psi_r)|/a <= 1e-13 (|x_c| + G_r/a)`, G_r = sum_j |dF_r/dx_j x_j|, and the quadratures `q_new = (f - psi^q)/a`, bound |x_c(t) - x_c(0) - sum of q| over n steps of variable length and order (1 to 5, fixed leading coefficient). Defects propagate through the recurrence: is the accumulated closure bounded for the variable-step formula, and by what? Is 1e-10 of the gross implied, or only observed?
3. **The switch** `G_r/a <= 1e6 |x_c|`, or the column at its bound. Is 1e6 defensible (what relative error does it admit)? A column that crosses it from step to step mixes two values: does the ledger still close, and does the error estimate see a jump? Does the rule keep what `docs/derivations/F7-absent.md` section 3 rule 4 needs (an exact 0 stays 0, a washed-out trace keeps its relative accuracy)?
4. **Reach.** Is the row test attainable in double precision for a flowsheet with a property kernel, where F_r itself carries noise far above u G_r (a relative 1e-10 of an enthalpy, say)? If not, a run would refuse steps for ever: say what the rule should be then.
5. **Alternative.** The own-row value everywhere, together with the row test.

**Measured by the orchestrator** (the architect's probe `~/.cache/line07/d08tx.nbUJ/probe.py`, variants run in `~/.cache/line07/txown.p9Xa`, `all.log`; the probe is not independent of the design):

| TX-6 (Robertson), rtol | signed rule | own row everywhere, with row test | the note's rule |
| --- | --- | --- | --- |
| 1e-4 | no end in 60 s | no end in 60 s | 254 steps, closure 1.2e-12 |
| 1e-6 | step length collapses at t = 3.8e10 s | 495 steps, 1.8e-15 | 437 steps, 6.4e-15 |
| 1e-8 | 1415 steps (230 rejected), 7.2e-15 | 951 steps, 7.2e-15 | 865 steps, 1.5e-14 |

On TX-4, TX-5 and TX-9B the three rules give the same steps and errors. Without own values and without row test the closure is 5.0e-8. The note reports 1158 steps and closure 0.13 for the signed rule at 1e-6 where the orchestrator's run stopped: find out which is right or why they differ.

**The falsifier must be yours:** a small integrator of your own (your own formula for the coefficients, not the probe's code) on Robertson and on one linear stiff chain with an analytic solution in which one holdup is far below its throughput. Try to break claim 2 and claim 3 with alternating step ratios and order changes.

**Deliver:** `docs/reviews/LINE08-D08-TX-check.md` on wp/D08-TX2 (at most 120 lines), one commit prefixed `LINE08-D08-TX-CHECK`, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`, not pushed. Per claim: holds, holds with a correction (the corrected sentence), or fails (the counterexample with its numbers); what you did not check. Python: `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin/python`, one thread, scratch by `mktemp -d -p ~/.cache/line07`, runs through `~/.cache/line07/light.sh`. No em dashes.
**Report (25 lines):** the verdict per claim, the counterexamples, the sentence that should stand on the user's card.
