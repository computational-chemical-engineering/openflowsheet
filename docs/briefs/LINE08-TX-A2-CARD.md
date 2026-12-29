# Decision request `ofs-08-tx-amendment-2` (acting session OpenFlowsheet-TR09): four corrections to the design text of runs in time

**What it is.** The closing review found four places where the accepted text of ADR 0083 says something that the finished program does not do, or that cannot be tested. The corrections change no result. The program is already built this way on its branch.

1. **A test was too strict in its number (A2-1).** The rule that keeps the balance exact when steps grow was to be shown by an error above 1e-10 without it. Measured is 4.2e-11 without the rule and 2.1e-12 with it, so the test now asks for a factor of 10 between the two. The rule itself stays.
2. **A run that no longer moves is stopped (A2-2).** After a restart, a step so short that no quantity changes in any digit is not accepted as a step, if the model had refused the longer one. The run ends with the reason "step too short". The accepted text gives that reason for another cause only.
3. **"Old runs are unchanged" gets its exception (A2-3).** The runs of the earlier fixed-step method are equal in every digit, except those that end at, or pass, the moment an outlet's flow turns round. Their end moves by at most 1e-8 s (measured: 5.6e-9 s).
4. **One comparison is dropped (A2-4).** The case with a separately integrated jacket cannot be compared with the reference program IDAS, because IDAS has no such exchange. The other eight cases are compared and agree. The jacket case keeps all its other tests.

**Question: accept Amendment 2 of ADR 0083?**
- **A (recommended). Accept all four.**
- **B. Accept with changes** that the user writes on the card; the changed text comes back.
- **C. Do not accept.** The exits E-TX-2, E-TX-3 and E-TX-9 are then recorded as not met in full.

**Default without an answer:** the amendment stays Proposed, and TX does not go into `main`.

**Action on signature, A:** "Set Proposed Amendment 2 (A2-1 to A2-4) of ADR 0083 to Accepted as it stands on wp/TX-FIX-C at 4efdcdd7f."
**Action, B:** "Change Amendment 2 of ADR 0083 as the user writes on this card, and send the changed text back on a new card; nothing is accepted before that."
**Action, C:** "Leave Amendment 2 of ADR 0083 Proposed and record E-TX-2, E-TX-3 and E-TX-9 as not met in full."

health: no source file changes (a design text).
