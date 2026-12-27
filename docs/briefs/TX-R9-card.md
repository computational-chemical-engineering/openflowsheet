# Decision request `ofs-08-resumed-run` (DRAFT, to hub; acting session OpenFlowsheet-TR09): what may a stopped and resumed run in time claim, and what can be replayed?

**What it is.** A run in time can take long. When it is stopped, it can go on from its last checkpoint, a file with the state at that moment. After every run the program checks the stored result again, step by step, and says `VERIFIED` or not. The accepted design (ADR 0064, 0066 and 0067) changes in a few sentences.

**What a user notices**

1. **A resumed run can be verified.** Now a run that was stopped and resumed after any event (a phase that appears, a controller at its limit) always ends as "not verified", since the check covers the last part only. With this change the program reads the files of the first part too, makes sure that they are unchanged, and checks the whole run. The result says at what time the run was resumed.
2. **A checkpoint works only with the version of the program that wrote it.** After an update, a stopped run starts from the beginning. Otherwise nobody could say that both parts were calculated in the same way.
3. **A refused checkpoint says what differs:** the flowsheet, the scenario, the options, the program, or a missing file. Now it names one check number for all of them.
4. **A run in time cannot be packed into a replay bundle in 0.8.** A replay bundle is the file with which somebody else repeats a calculation on another computer. The accepted design had this for runs in time in the same package. The core of it is built and works on one computer. What is missing is the bundle itself and the comparison between computers. The proposal: a package after 0.8, and the documentation of 0.8 says so.
   Until then a user repeats a run by submitting it again. The job keeps its whole record.

One more change has no effect that a user sees, apart from time: at an event the program no longer repeats a slow phase calculation for an answer that it has already. Two test cases with a drum that fills up take about half the time, with every digit the same. Other cases gain little or nothing. In rare cases, such as a trace of a very volatile gas dissolved in water, the last digits can change, and now and then a calculation at an event can succeed where it failed before, or fail where it succeeded. A wrong result is not accepted: the check of the final state is unchanged.

Nothing changes for steady calculations and optimizations. No released version writes such a checkpoint, so nothing that exists breaks.

**Question: accept these changes?**

- **A (recommended). Accept all.**
- **B. Accept points 1 to 3, and build point 4 in 0.8 after all.** This is at least one large work order more, and 0.8 comes later.
- **C. Accept with changes** that the user writes on the card. The text is changed first and comes back.
- **D. Do not accept.** A resumed run then stays "not verified" whenever an event lies before the checkpoint, and point 4 has to be built, since the accepted design asks for it.

**Default without an answer:** the building goes on as in A on its own branch. Nothing of it goes into `main` or into a release before the user has answered.

**Actions on signature**

- A: "Set Proposed Amendment 13 of ADR 0064, Proposed Amendment 4 of ADR 0066 (D-1 to D-4) and Proposed Amendment 1 of ADR 0067 (E-1, E-2) to Accepted as they stand on wp/D08-TX9 at <commit>."
- B: "Set Proposed Amendment 13 of ADR 0064, Proposed Amendment 4 of ADR 0066 (D-1 to D-4) and E-1 of Proposed Amendment 1 of ADR 0067 to Accepted as they stand on wp/D08-TX9 at <commit>, strike E-2, and plan the replay bundle of a run in time in 0.8."
- C: "Change the three amendments as the user's note says and ask again; they stay Proposed until then."
- D: "Leave ADR 0064, 0066 and 0067 as accepted and strike the three amendments."

**No signature needed** (for the record, not on the card): the names of the control's memory in a checkpoint, the list of checkpoints by name in the result, a failed check without a finite value, and the slot of 9.3e-13, which stays as it is (`TX-design.md`, 15.3).
