# Decision request (to hub): two rules for the next releases, from 0.8.0's verdicts

Acting session OpenFlowsheet-TR09. Source: `docs/derivations/POST080-rulings.md` on wp/POST080-RULE (a91c91768). No hurry; 0.8.0 does not depend on it. Default without an answer: both old rules stay.

## Card `ofs-09-release-rules`: two changes in how releases are checked?

**1. An earlier CI run.** For 0.8.0 a test met Windows for the first time on the release candidate and failed; repairing it cost 3 h 43 min and one full CI run. Proposed: when the version is cut, CI runs on all platforms next to the full local test, and the release goes on only when it is green. It costs about 15 runner hours per release and almost no extra calendar time. The check of the candidate itself stays.

**2. What one time limit measures.** The program that runs an external reactor must end itself when its time is up. The registered rule says: gone 3 s after it was started. That time includes starting up, which is slow on a busy machine, so the test had been widened to 7 s and proved almost nothing. Proposed: gone at most 2.5 s after it has set its own deadline (2.0 s is exact); the start-up time is recorded, not judged.
What is lost: the rule no longer shows that the program starts within a second. The sister rule, gone 2.5 s after the stop signal, returns to its registered value and needs no decision.

- **A (recommended). Accept both.**
- **B. Only the earlier CI run.** The time limit stays 3 s after the start, tested on Linux.
- **C. Neither.**

**Actions on signature:**
- A: "Accept amendment A-19 of the release procedure (one green CI push run at the cut commit K3, beside the local full gate, before the records of the candidate are made) and the amendment of M02's gate G3 (f) (the child ends itself 1.95 to 2.5 s after it has set its own deadline, in place of 3 s after its start; the start-up time is recorded and not judged). The orchestrator enters both texts of docs/derivations/POST080-rulings.md in the release procedure, the design note and the decision register."
- B: "Accept amendment A-19 of the release procedure (one green CI push run at the cut commit K3, beside the local full gate, before the records of the candidate are made). M02's gate G3 (f) stays as registered."
- C: "Change neither rule."
