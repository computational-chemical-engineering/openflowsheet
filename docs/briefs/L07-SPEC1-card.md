# LINE07: L07-SPEC1 ADR amendments, card `ofs-line07-spec1` (DECISION-REQUEST to hub 2026-12-22)

Source: `docs/derivations/L07-SPEC1-rulings.md` on main (aafa3ba0), specifier pass judged PASS
(`docs/LINE07_DECISIONS.md`, LINE07-L07-SPEC1-JUDGED). Three ADR amendments plus one reading the user must confirm.

## Facts for the card

1. **Energy connection sign (item 1; rulings §1.9).** Two units joined by an energy connection: the ADRs disagree on
   the sign when both ports are inlets (every std unit's energy port is an inlet today). Ruling: the connection's value
   is the heat flow from the `from` unit to the `to` unit; the `from` unit reads it as heat lost, the `to` unit as heat
   gained, so energy is conserved on every connection. Energy ports no longer have to run outlet-to-inlet. No released
   number or builtin hash moves. Amends ADR 0065 D10 and D4 and ADR 0062 D9 (frozen core text, hence the card). Needed
   before F6 merges.
2. **Preview parts of the v2 schema (item 2; rulings §3.5; line item L07-7).** Under the pre-1.0 policy the byte-level
   schema freeze belongs to the 0.9 rehearsal. Ruling: "frozen" for 0.7 means *registered* (shape stated in the ADR,
   pinned by a fixture, changed only by amendment). Two slots registered at 0.7.0 (per-instance method overrides,
   confirmed when F4-WO4d passes; templates, confirmed when F6-WO8 passes); eleven stay preview into 0.8, each refused
   with a typed code. The 0.7 release notes disclose the reading. Amends ADR 0065 D19 and ADR 0062 D13.
3. **Expression kind check (item 3; rulings §6.4).** `temperature + temperature` passes the expression check today
   although ADR 0001 D1.3 calls it undefined. Ruling: refuse exactly D1.3's two undefined temperature operations with
   a new code `expression_kind_mismatch`; constants stay dimensionless. Amends ADR 0065's catalogue list and D12. One
   small work order (F6-WO3b).

## Action texts (verbatim)

A (recommendation): "Accept the three ADR amendments of L07-SPEC1 as written in docs/derivations/L07-SPEC1-rulings.md
§1.9, §3.5 and §6.4 (energy connection sign by end; v2 preview slots registered at 0.7.0 with 'frozen' read as
'registered' and the byte-level freeze at 0.9, disclosed in the 0.7 release notes; new code expression_kind_mismatch).
The orchestrator applies the ADR text in one docs commit, and F6-WO7c, F6-WO3b and the freeze fixtures are built on
them."

B: "Accept amendments 1 and 3 of L07-SPEC1 (§1.9, §6.4) as written; do not accept amendment 2: line item L07-7 (the
preview parts of the v2 schema frozen) moves to 0.8 and the 0.7 release notes say so."

C: "Accept amendment 1 of L07-SPEC1 (§1.9) only; amendments 2 and 3 are not accepted: L07-7 moves to 0.8, and the
expression check keeps its dimension-only reading with the ADR 0001 D1.3 conflict listed as a known limitation in the
0.7 release notes (no F6-WO3b)."

Reason for A: each ruling follows existing authority (ADR 0062 D9 and Q5.A12 already describe item 1; ADR 0001 D1.3
item 3); item 2 keeps L07-7 in 0.7 at the cost of a weaker reading of "frozen", which the notes disclose. Against A:
item 2's reading may be seen as narrowing the line item; B is the conservative choice on that point.
