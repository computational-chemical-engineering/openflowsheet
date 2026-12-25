# LINE08-D08-TX-R2: the ledger rule of the transient integrator, second version (note section 3, ADR 0083 D3)

Design lane, `architect`. Worktree `.claude/worktrees/d08tx`, branch `wp/D08-TX2` (head ab45a158a). Documents only. Do not spawn sub-agents, do not push. **Plan 100k tokens; at 160k commit and stop.** Rules: `docs/LINE08_RULES.md` in worktree d08f7c.

**Read.** `docs/reviews/LINE08-D08-TX-check.md` (whole, 92 lines); `docs/design/TX-design.md` sections 1 (P1), 2.3, 2.5, 3, 9 (WO1), 11, 12; ADR 0083 D2, D3, the rejected alternatives, E-TX-3, the card's defaults; ADR 0066 A-8 and A-9; `docs/derivations/F7-absent.md` section 3; `src/openflowsheet/dynamic/{corrector,ledger,formula}.py`.

**What failed.** The checker (own integrator) found: the signed rule keeps the closure and fails on steps, not on closure, so the note's reason and E-TX-3 are false; the row's defects add up through the BDF recurrence, so the row test implies no bound of the closure; the switch 1e6 stops runs at rtol 1e-8 and below; the row test at 1e-13 refuses every step when a balance row calls a kernel with noise 1e-10.

**The rule to work out (the orchestrator's; test it before you adopt it).** Each history row holds two values of a differential column:
- `x_c`, the corrector's value: the state, the predictor, the error estimate, the weights, every other row, the output;
- `X_c := (F_r(x) - psi_r)/a`, the row's own value: **only** in `psi_r = sum w_i X_c,i` of the column's own formula. This is what A-8 wanted the own value for.
- Quadratures as built: `q_new = (f - psi^q)/a` at the last iterate.
- A step is accepted when `|x_c - X_c| = |rho_r|/a <= tol_row (|x_c| + G_r/a)`.

*Derivation.* `a X_new + sum w_i X_i = F_r` and `a q_new + sum w_i q_i = F_r` (summed over the parts), so X - x(0) - q obeys the homogeneous recurrence: only rounding feeds it. The closure of the state is then `x_c - x_c(0) - q = (x_c - X_c) + rounding`: **the defect of the current step alone, no sum over steps.** So the row test does bound the closure, and `tol_row` may be loose: 1e-11 instead of 1e-13.
No switch, no dependence on rtol. X_c may be wrong by more than x_c, even negative, for a radical: it enters only through psi_r, where the stiff row forgets it.

*Measured* (steps; worst closure), checker's integrator (`~/.cache/line07/txtwo/{bdf,t}.py`, rules `note`, `tied` = the checker's proposal, `two`) and the architect's probe (`~/.cache/line07/txown.p9Xa/two.py`):

| Case | note | tied | two, 1e-13 | two, 1e-11 |
| --- | --- | --- | --- | --- |
| TX-6, rtol 1e-4 / 1e-6 / 1e-8 / 1e-10 | 227 / 429 / 865 / 1773 | 227 / 429 / 863 / 1774 | 227 / 429 / 859 / 1775 | the same; 3.4e-10, 1.4e-12, 1.1e-12, 1.8e-13 |
| chain k2 = 1e7, matrix 3 % off, 1e-8 / 1e-10 | 776 / no end | 360 / 700 | 360 / 700 | 360 / 700; 1.3e-12 |
| chain k2 = 1e6, noise 1e-12 | 2401 | 312 | 2522, 2.9e-9 | 191; 6.1e-13 |
| chain k2 = 1e6, noise 1e-10 | no start | step limit | no start | step limit; with tol_row 1e-9: 189, 5.2e-11 |
| start phase, defects of 1e-13 injected | 1.4e-9 (corrector's value with row test) | | 5.3e-12 | |
| forced ratios 2, 0.5 with orders 5, 1 | 0.99 | | 0.22 | |

Probe, all with tol_row 1e-13: TX-6 254, 437, 859, 1775 steps with E as the note's rule; TX-4 143, 283, 541, 991 (the note's rule stops at 1e-10); TX-9B 161, 323, 608 (both rules stop at 1e-10, t = 2417.9 s: say why, or that 1e-10 is outside the promise for that case). The two that remain: 3.4e-10 at the start of TX-6 at 1e-4 and the forced schedule are rounding of the homogeneous recurrence under doublings at order 3 and more (parasitic root 3.93 per doubling at k = 3); it is the formula's zero-stability, not the row.

**Decide and write.**
1. Is the rule right? Look for the case that breaks it: a trace washed out to 1e-216 and an exact 0 (F7-absent rule 4), a column at its bound, `below_bound` when X_c < 0, restart after an event (which of the two values starts the new history?), a transfer of holdups at a phase change, resume bitwise (one more value per history row in the checkpoint), algebraic columns. If it fails, say so and take the checker's rule or another one.
2. `tol_row`: a number and its reason, and what happens on a noisy row (X13's rates sit in balance rows, user units): a declared noise, a refusal that names the row, or both.
3. The rounding growth of the recurrence: is a rule on orders and doublings needed (for example no doubling twice in a row at k >= 3), or is it a check only? TX-A7's band stays 1e-10 of gross; at which times is it judged?
4. Rewrite note section 3 and P1, WO1's row and deciding number, ADR 0083 D3 (the replaced sentences of A-8 word for word), its reason, the rejected alternatives, E-TX-3 with a control that is true, and the sentence for the user's card, in plain words. Correct TX-WO4's "signature on R1": ADR 0066 with A-11 is accepted. Register rows that change.
5. If item 3 or the restart changes section 2, change it there.

**Environment.** `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin/python`, threads at 1, scratch by `mktemp -d -p ~/.cache/line07`, runs through `~/.cache/line07/light.sh`. One commit prefixed `LINE08-D08-TX-R2`, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`, named paths. No em dashes.
**Report (25 lines):** adopted or not and why, the breaking cases tried with numbers, tol_row, item 3, the card's sentence, what remains unverified.
