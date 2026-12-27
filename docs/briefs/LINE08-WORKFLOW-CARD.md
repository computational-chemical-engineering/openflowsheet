# Decision request: how the 0.8 work is ordered, and how large one work order may be

**Why now.** In 0.8 every work order done by an Opus engineer went over its token budget: seven orders, 244k to 358k tokens at the end, 290k on average, against budgets of 100k to 250k. The standing rule says about 150k. An engineer has used about
160k before it builds anything, because it must read first. So the 150k rule cannot be kept, and splitting work smaller only repeats the reading.

**What the figures mean.** They are the size of the agent's working memory at its last step, not the billed amount. Every further step costs more when that memory is larger. So a somewhat higher limit saves handovers, but no limit at all is wasteful.
The weekly budget and the limit on the number of agents are not part of this card and do not change.

**Question 1: the limit per work order?**
- **A (recommended). 300k as the planned size for an Opus engineer, with a hard stop at 350k.** Design and review agents: 250k. Sonnet agents: 200k. At the stop the agent commits what is complete and writes down where it is; a fresh agent continues. This matches what the
  work has needed. Cost: later steps of a long order are more expensive, and a very full memory can make an agent less careful, which the checks of each result must catch.
- **B. Keep about 150k.** Cheaper steps, but more orders, more handovers, and the reading is repeated each time. Most orders would have to be cut in two or three.
- **C. No limit per order, only the weekly budget.** Fewest handovers, but one order can run away unnoticed.

**Question 2: one broad brief for a whole result, instead of a brief per work order?** An example of such a result: "the four reactor units work, with these tests". Engineers then follow each other on one brief and one checkpoint file, and the result is judged once, at the end.
Two trials in 0.7 gave no clear answer. The first took 19 hours and 1.6 million tokens, the second 18 hours and 3.7 million, because its design was not settled and needed five more rulings. Neither shows a saving over separate work orders.
- **A (recommended). One more trial, on the reactor units (X13-WO4, WO5 and WO6 together).** It starts only when the solver core is repaired and connected, so that the design is settled. The remaining dynamics orders go on as now, beside it, as the comparison. Reported at the end: tokens,
  hours, handovers and defects found late. Risk: an error made early is found later, because no result is judged in between.
- **B. Make broad briefs the default for all of 0.8.** Less steering, without evidence that it is cheaper.
- **C. Keep a brief per work order.** Each result is judged at once. This caught several errors early in 0.8.

**Unchanged under every option:** the independent review of each package, CI on all four platforms before a merge, the identity check of all results on `main`, and the user's signature on design decisions.

**Default if only question 1 is answered:** C on question 2, so nothing changes there.

**Actions on signature:**
- 1A: "Replace the 150k rule for work orders in CLAUDE.md and the LINE07 and LINE08 rules by: Opus engineer 300k planned and 350k hard stop, design and review agents 250k, Sonnet agents 200k."
- 1B: "Keep the 150k rule for work orders and cut the open 0.8 work orders to fit it."
- 1C: "Remove the limit per work order from CLAUDE.md and the LINE07 and LINE08 rules; the weekly budget stays."
- 2A: "Run X13-WO4, WO5 and WO6 as one outcome brief after X13-WO3b passes, and report its cost against the F7 work orders."
- 2B: "Make outcome briefs the default for all open 0.8 packages."
- 2C: "Keep one brief per work order for 0.8."
