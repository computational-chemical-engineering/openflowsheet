# Decision request `ofs-08-tx-integrator`: accept the design for runs in time? (to hub; acting session OpenFlowsheet-TR09)

**What it is.** Version 0.8 is to calculate a flowsheet in time: a flash drum that fills, warms up and starts to boil, with a level controller on it. The method is designed and tried in a small test program on nine registered cases; there it stayed within the agreed accuracy, with about as many steps as an established solver or fewer. An independent reviewer has read the design, and the findings are written in. The program itself is not built yet. Four points need the user, because they change something the user signed or decide what a user of the program gets.

**1. The rule for the balance changes.**
- *The rule the user signed:* the amount of a substance in a vessel is taken from its own balance, so the balance always closes to rounding.
- *What went wrong:* that rule keeps the balance exact, but it can spoil the amount of a substance of which very little is present while much passes through. The run then crawls or stops. In a test with a very fast reaction it needed 1732 steps or did not finish; the new rule needs 444, the established solver 586.
- *The new rule:* the amount is the one the solver finds. The result of the balance itself is kept beside it and is used only to carry the balance to the next step. A step counts only when the two agree to 1e-11 of what is held plus what flows through.
- *What this means:* the balance is no longer exact by construction. It shows the real mismatch, and every step is checked against 1e-10 of all that was held or passed. The worst value in the tests was 3.7e-12.

**2. The instant of an event is found less sharply.** An event is, for example, the first vapour or a valve that reaches its limit. The agreed test asked for 0.4 nanoseconds at 4000 s into a run. That is finer than a pressure can be calculated, so not every event could pass. The new text asks for 4 microseconds there. For comparison: at the default accuracy the first vapour in the test drum may shift by 0.2 s, through the calculation as a whole, and still pass.

**3. A unit may bring its own time integration.**
- It exchanges mean flows with the flowsheet at fixed times that the user of the program gives. Part of the state of the run is then outside the solver, which an earlier accepted text did not allow.
- Its inside is not checked, and the error of the exchange is not controlled. Such a result is therefore never marked fully verified. Exchanging more often is the only remedy.
- In 0.8 this works for one unit per run, written in Python inside the program. **An external program (an FMU, another simulator) cannot be connected yet.** That comes with its first user.

**4. The default accuracy is one part in a million** (`rtol` = 1e-6). In every step, the estimated error of each unit is kept to about a millionth of the size of its quantities. Over a whole run the errors add up: in the nine tests the results were at most 8 millionths of their usual size off, and 100 millionths is the limit for passing. The user of the program can set it between 1e-3 and 1e-10; at 1e-10 a run takes three to four times as many steps.

**What "verified" will mean for a run in time.** A separate check recalculates from the stored results that
- all equations hold at the start, after every event and at the end;
- the balances hold from step to step in time, at every step;
- what is held, what passed and what was left agree.

**What it will not mean.** The report says each of these in words:
- how far the whole curve is from the exact one is not known, only that the error per step was controlled;
- an event that comes and goes inside one step is not seen; a smaller largest step is the remedy;
- values between the steps are interpolated and not checked;
- when only values at fixed intervals are stored, the check from step to step cannot be made, and the result is not marked fully verified.

**What 0.8 leaves out.** Two units have contents that change in time: the flash drum and the PI controller. All other units respond at once, and the report names them. There is no separate tank (a closed tank is a drum) and no slow valve. A tank open to the air is refused. A vessel that runs empty ends the run, with the results up to then kept; so does an outlet that would flow backwards. Reactors with contents come later.

**Question: accept this design?**
- **A (recommended). Accept.**
- **B. Accept with changes** that the user writes on the card. The text is changed first and comes back.
- **C. Do not accept.** Then the signed rule for the balance stays, and fast chemistry is outside what 0.8 promises; the event test is recorded as not met; units with their own time integration stay excluded.

**Without an answer:** the building goes on along this design on its own branch. Nothing of it goes into `main` or into a release before the user has answered.

**Actions on signature:**
- A: "Set ADR 0083 to Accepted as it stands on wp/D08-TX2 at 7e3b69fe5: its D3 replaces the two sentences of ADR 0066 A-8 from 'The accepted holdup is taken from its own row' to 'at every corrector tolerance', its D7 adds the member s to the trajectory row of ADR 0066 A-10, its D8 is added to ADR 0008 D2.3 and admits co-simulation in X11, and its D5 replaces assertion TX-A3 and line 318 of docs/derivations/TX-registration.md."
- B: "Change ADR 0083, and with it what it replaces in ADR 0066 A-8, ADR 0008 D2.3 and TX-A3 of docs/derivations/TX-registration.md, as the user's note says, and ask again; ADR 0083 stays Proposed until then."
- C: "Leave ADR 0083 Proposed; the two sentences of ADR 0066 A-8, ADR 0008 D2.3 and TX-A3 of docs/derivations/TX-registration.md stay as they are; wp/TX does not merge into main."
