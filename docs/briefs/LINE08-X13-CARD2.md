# Decision request `ofs-08-x13-amendment`: the reactor units are built; accept four small changes of the agreed text? (to hub; acting session OpenFlowsheet-TR09)

**What it is.** On 24 December the user accepted ADR 0082, the design of the reactor units (Gibbs, equilibrium, stirred tank, plug flow). The four units are now built and tested, and an independent reviewer has read them; the three errors the reviewer found are repaired. While building, the design lane had to settle points that the agreed text left open or had wrong. No result of an existing unit changes.

**The changes that a user of the program can notice:**
1. **A second try for reactors that ignite.** When a first solve of a stirred tank or a plug flow fails, the program follows the reactor through time from its feed and starts again from where that ends. A run that already converged is not touched.
2. **Two new notices.** One says that a reaction is so fast in both directions that its rate cannot be resolved from the state; the other says why no steady state was found.
3. **One more check on the result.** For a plug flow held at a fixed temperature, the checker now verifies that the outlet really is at that temperature. The reviewer found that a wrong temperature could pass before.
4. **A reactor without flow.** The text now says which temperature and duty are reported then: the specified temperature, and zero duty.

**One known exception is registered.** For the Gibbs and the equilibrium reactor, a state "feed flows in, nothing flows out" cannot be evaluated. It is no solution of any flowsheet, and a run that is given it ends in a refusal or a failed check, never in a wrong result.

**What is not decided here.** The merge into `main` follows the standing rule (review, green CI). The release of 0.8.0 gets its own cards.

**Question: accept these changes of the text?**
- **A (recommended). Accept.** The texts become valid as they stand on the branch.
- **B. Accept with changes** that the user writes on the card. The text is changed first and comes back.
- **C. Do not accept.** The reactors stay on their branch until the points are settled another way.

**Default without an answer:** the reactors stay on their branch; other work goes on.

**Actions on signature:**
- A: "Set Amendment 1 of ADR 0082 (1-1 to 1-9) and notes 14-1 and 14-2 of ADR 0065 to Accepted, as they stand on wp/X13 at 24447c857."
- B: "Change Amendment 1 of ADR 0082 and notes 14-1 and 14-2 of ADR 0065 as the user's note says, and ask again."
- C: "Leave Amendment 1 of ADR 0082 and notes 14-1 and 14-2 of ADR 0065 Proposed; wp/X13 does not merge into main."
