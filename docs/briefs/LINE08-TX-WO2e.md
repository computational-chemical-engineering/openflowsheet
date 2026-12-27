# LINE08-TX-WO2e: does one more corrector iteration make the scale S_g unnecessary?

Build lane, `opus-engineer`. Worktree `.claude/worktrees/tx`, branch `wp/TX` (its head). A measurement that decides TX-WO2d; no production code is committed except on the last line of "Outcome". Do not spawn sub-agents, do not push.
**Budget: 70k tokens planned, 120k hard stop.** Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`.

**Why.** D08-TX-R5 (`docs/design/TX-design.md` 2.6 "Band", section 11 rows R5): the noise that the corrector leaves in an accepted state has no bound in rtol (2.1e-8 of the size at 3e-5 against a phi of 1e-11), so events can be counted on rounding with the signed band and with the scale S_g. One more iteration left at most 9.3e-15 at the four tolerances run. If that holds, the signed band serves every function, linear or not, S_g is not built, and the user has no new band text to sign.

**Measure,** with a trial copy of the package in your own folder (`mktemp -d -p ~/.cache/line07`); the trial scripts of R5 are in `~/.cache/line07/d08txr5.sVQp/t` (copy, do not change):
1. The rule under trial: at every state at which an event with algebraic columns is read, one more iteration of the corrector with the matrix it already has. Say whether the state that is stored and the state that is read are then the same, and what the ledger's test sees.
2. The noise over the size at rtol 1e-6, 3e-6, 1e-5, 2e-5, 3e-5, 6e-5, 1e-4, 3e-4 and 1e-3, on the cubic drum and on the water vessel, before and after.
3. The false events of the emulated pair of vessels at the same nine tolerances with the signed band, before and after; and of R5's table of functions on the drum at 1e-4 and 1e-6, all of them, the nonlinear ones too, rising and falling.
4. The cost: solves, evaluations and time of the drum, the flooding drums and three registered cases of `tests/tx`, with an event declared; and that a run without such an event keeps its bits.

**The criterion, fixed before the run.** The iteration is the cure if (a) no event is false or missed in 3, but for those that R5 names as below the floor of their kind; (b) the noise stays below phi over the size at all nine tolerances in both vessels; (c) it costs less than 10 % more solves in each case of 4. Otherwise S_g is built as TX-WO2d says. Report misses as misses; do not change the criterion.
A vessel without vapour near 1 bar (4e-10 bar of rounding of its contents) is a known limit of both and is no part of (a) to (c): log it.

**Outcome.** MEASURED and FINDING lines in `docs/TX_DECISIONS.md`, part TX-WO2e, one commit, prefixed `TX-WO2e`, named paths, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes.
**Report (at most 200 words):** (a), (b), (c) met or not, with the worst number of each; what the iteration would change in `dynamic/`; not verified.
