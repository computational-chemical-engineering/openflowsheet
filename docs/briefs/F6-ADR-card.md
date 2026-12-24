# LINE07: F6's ADR amendments, card `ofs-line07-f6-adr` (DECISION-REQUEST to hub 2026-12-23)

Texts: wp/F6-INT at 7e60dd712 (local branch, all marked Proposed).

Facts for the card
1. **Unit framework (ADR 0065 Amendments 11 and 12).** The rules built in F6's second half are written down: controllers, signals, templates, checks by
   the independent verifier. No legacy unit family is retired in 0.7: `thermal` matches in 10 of 16 combinations, 5 have no comparison case and 1 is refused by the old route.
   **An acceptance criterion is read less strictly:** E-F6-10 (a) asks that phases are routed "bitwise as" the old units. Amendment 11 reads this as: each phase leaves by the same connection;
   the amounts may differ in the last digits (measured: 5 units in the last place), because the new units solve in enthalpy and the old ones in temperature. F6 counts this exit as met on that reading.
2. **Second start.** A recycle flowsheet whose solve stalls gets one more try from a recomputed start. This made the 100-unit scaling case converge; the
   scaling target is met narrowly (1.254 against 1.3). The saved result does not say which start was used (named in the release notes).
3. **Inlets exactly on a phase boundary (ADR 0064 Amendment 11).** A drum whose liquid is pumped now runs. The restart rule against cycling allows a
   repeated phase set only when the residual has dropped tenfold. The sign of a machine's work is judged at 1e-6 W instead of 0. A policy that asks for
   the new restart rule under the older contracts v1 and v2 gets the old rule without a message (F6-SATB-4), and a looser heat-rate tolerance also
   loosens the sign check (F6-SATB-5).
4. **Stream table for `std.*` runs (ADR 0068 amendment).** Temperatures and phases are shown for these runs; before, the table was refused. A request for transport properties
   on such a run is refused with a clear reason.
5. **Plugin units (ADR 0062 D11).** Units from an installed plugin may run on the new framework. Accepted text says `std.*` units only, so this widens it.

A (recommendation): "Accept ADR 0065 Amendments 11 and 12, ADR 0064 Amendment 11, the ADR 0068 stream-table amendment and the ADR 0062 D11 plugin-unit
amendment as written on wp/F6-INT at 7e60dd712. The orchestrator sets their status to Accepted and names their limits in the 0.7 release notes."

B: "Accept ADR 0065 Amendments 11 and 12, ADR 0064 Amendment 11 and the ADR 0068 stream-table amendment as written on wp/F6-INT at 7e60dd712, not the ADR 0062 D11
amendment. The orchestrator reverts commit cc8cd3a1 on wp/F6-INT, and 0.7 has plugin property methods but no plugin units."

