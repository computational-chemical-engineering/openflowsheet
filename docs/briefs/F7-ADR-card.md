# ADR 0066 (F7: dynamic problems, run kinds, job resume), acceptance card

Proposed card id `ofs-08-f7-adr-0066`. Text: `docs/adr/0066-F7-problem-ir-run-kinds.md` with its Amendment 1, which is
section 2 of `docs/design/F7-refresh.md` (branch `wp/D08-F7`). Independent review: `docs/reviews/F7-refresh-review.md`; its
five must-fixes are applied (note, section 8). The signature is needed before `wp/F7` merges into `main`; it starts no billed run.

**What it is.** The layer 0.8 needs to simulate in time: contents of vessels as conserved states, phase changes and
controller limits as events with an instant, a ledger that closes, results written while the run goes on, and jobs that resume
from a checkpoint with the same bytes. No steady result changes. The integrator users will run is the next package (TX);
until then `transient` is listed and refused.

**A (recommendation).** "Accept ADR 0066 with Amendment 1 as written in section 2 of `docs/design/F7-refresh.md` on
`wp/D08-F7`, with the defaults listed on this card. The orchestrator inserts the amendment, sets the status to Accepted,
applies the note's section 7 to the other documents, and starts F7 when F6 is on `main`."

**B.** "Not now. ADR 0066 stays Proposed; the orchestrator starts no F7 work and holds TX, and reports what else in 0.8 can go
first (X13, X07b)."

**Defaults taken in A; the user may change any of them by naming it.**

1. Emptied vessels that stay in a run, refilling, and wall and rotor heat or momentum move to X26; in 0.8 a run ends, with its
   results kept, at the moment a vessel is empty.
2. Resume of `optimization` jobs stays in F7 (as the signed card on ADR 0078 has it).
3. A plain `simulation` job does not resume in the middle of a solve in 0.8; the request is refused.
4. The dynamic units are named `std.flash.dynamic` and `std.pid.dynamic`.
5. A vented tank stays refused until X25's scope is decided; the run kind `study` stays listed and refused.
6. A level loop is written as a flowsheet of dynamic units; that flowsheet is refused as a steady simulation.
7. A saturated controller tracks its limit (back-calculation) instead of freezing its integral.
8. F7's own step loop is first order and internal; order 1 to 5 with error control comes with TX.

**Still open, none blocks the signature:** three design-lane rulings before the work orders that use them (a watch function that
starts at an event, the controller law, the drum's valve laws), and what certifies a trajectory (before TX).
