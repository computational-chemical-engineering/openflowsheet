# Decision request `ofs-08-tx-amendment-1` (draft by LINE08-D08-TX-R6, for the orchestrator to send): accept six additions to the design for runs in time?

**What it is.** On 2026-12-25 the user accepted the design for calculating a flowsheet in time (ADR 0083). The first runs with real phase equilibrium then showed cases that the accepted text does not cover: the test drum stopped at the moment when the first liquid appeared, after 11 s. Six additions repair this. They are built or ordered on the working branch; nothing of it is in a release.

**What changes against the accepted text**

1. **When a phase appears or disappears, or a flow takes another way** (A1-1). Pressures and flows can then jump at once. The program first takes one very short trial step with the new phases, reads the new values from it, drops the step and goes on. The contents of the vessels and the balance are not touched. If no step short enough can be solved around an event, the program does not invent its time: it reports the two times between which it lies, and it stops if the event switches something.
2. **How sharply an event is judged** (A1-2). An event is a condition that passes zero, such as "pressure less 24.5 bar". The accepted text judged every event against a fixed small number. A pressure of 100 bar is not known that well at the coarser accuracies, so an event could be counted on rounding. For conditions that only add and subtract pressures, temperatures, levels and flows, the limit now follows the size of these quantities: 1e-10 of it at the default accuracy, 2e-8 bar for the difference of two pressures of 100 bar. All other conditions stay as accepted.
3. **The balance check of a very small amount** (A1-3). Where almost nothing is held and almost nothing passes, the check compared rounding with rounding and failed. It now never asks for more than 1e-10 of the nominal amount, and the report names where this was used.
4. **What the report shows** (A1-4). The trial step of point 1 is stored and checked with the rest. A warning is given when pressure or enthalpy really jumps there, which means that the event was found late.
5. **How our own tests judge a run without agreed scales** (A1-5). An error is compared with the usual size of a quantity (nominal plus largest value so far), and the temperature is judged too. The limit does not change. No run of a user is judged by this.
6. **One more round of solving per step** (A1-6), only when an event reads a pressure, temperature, level or flow. It makes these values much more accurate at the moment they are judged.

**What it means for a run**

- The test drum now runs through the appearance and the disappearance of the liquid. Its largest error is 1.4 to 6.5 times the accuracy asked for; 100 is the limit. Vessels that flood, or in which the last bubble collapses, stopped before and now run to their ends at the default accuracy.
- Adding an event on a pressure to a run changes its last digits, within the accuracy (at the coarse accuracy 1e-4 one event moved by 5 ms in 99 s), and took up to about a quarter more time in the test cases. A run without such an event does not change.
- A run that ends with a condition too close to zero says so by name: whether the event happened cannot be said.

**What stays uncertain** (the guide or the report says the points on events)

- A condition that passes zero by less than its limit is not counted. A run that starts exactly at a condition can count it once, and carry out its action, although nothing passes. The order of two events that are almost at the same time (for two pressures of 100 bar within 2e-8 s when their difference moves by 1 bar/s, within 2e-4 s at 1e-4 bar/s) can be wrong.
- A condition that comes to rest at zero can still be counted on rounding, without a message: in a vessel full of cold liquid near 1 bar; at accuracies between those tested (it was seen at 3e-5 with point 2 or point 6 alone, and both together leave almost no margin there; the default 1e-6 is tested and sound); and, for conditions with products, powers or logarithms, at pressures above about 5 to 10 bar when the accuracy is set to 1e-5 or coarser. The guide says how to write a condition.
- A fault that the solver and the balance share could pass the step check. Over 100,000 steps, all in one direction, it could add up to 1e-4 of the nominal amount at the default accuracy.
- Some difficult cases still stop, with a message. A trace of gas (1e-7 mol/s) that enters a full vessel can stop at once, and one boiling-water case stops at two of three accuracies.

**Question: accept these six additions?**

- **A (recommended). Accept all six.**
- **B. Accept all but the two on events** (points 2 and 6). Then every event is judged as accepted on 2026-12-25; in a test with two vessels at one pressure, near 100 bar and at a coarse accuracy, this counted one or more events that did not happen.
- **C. Accept with changes** that the user writes on the card. The text is changed first and comes back.
- **D. Do not accept.** Then a run stops where a phase appears or disappears and a flow or pressure jumps.

**Default without an answer:** the building goes on with all six on its own branch. Nothing of it goes into `main` or into a release before the user has answered.

**Actions on signature** (COMMIT: the orchestrator writes the hash of the text, after the marked place in the note's 2.6 is filled)

- A: "Set Proposed Amendment 1 of ADR 0083 (A1-1 to A1-6) to Accepted as it stands on wp/TX at COMMIT: it adds to D2, D3, D4 and D7 of ADR 0083 what its items say."
- B: "Set A1-1, A1-3, A1-4 and A1-5 of Proposed Amendment 1 of ADR 0083 to Accepted as they stand on wp/TX at COMMIT; strike A1-2 and A1-6, and take commits 5837c5941 and d392b8e1f back on wp/TX before it merges into main."
- C: "Change Proposed Amendment 1 of ADR 0083 as the user's note says and ask again; it stays Proposed until then."
- D: "Leave Amendment 1 of ADR 0083 Proposed; the accepted text of 2026-12-25 stays as it is; wp/TX does not merge into main."
