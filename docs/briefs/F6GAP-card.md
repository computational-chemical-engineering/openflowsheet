# Card ofs-line07-f6gap-am (DECISION-REQUEST to hub 2026-12-20; acting session OpenFlowsheet-TR09)

Verify with `python3 ~/.claude/tools/decision_desk_verify.py D ofs-line07-f6gap-am --action "<text>"`, text exactly as below
(without the "A (recommended): " marker). Source: `docs/derivations/F6GAP-rulings.md` §8 on wp/F6GAP d5d8b68e.

Context: GAP-1 of the F6-WO6 trial. std.* refuses a beta-specified saturated point (the canonical Rankine specification) on the delegating pure-fluid methods, so corpus cases TH-C1 and TH-C2 cannot be equivalent. The design ruling (wp/F6GAP d5d8b68e, 12 assertions, checked against the S05 saturation records) serves it as the saturated pair; this changes Accepted ADR text. Predicted with GAP-2 (no card needed): E-F6-5 7 of 9, E-F6-6 3 of 4. Built after CH07 VC and MM merge.


A (recommended): Accept ADR 0064 Amendment 9 as `docs/derivations/F6GAP-rulings.md` section 2.6 states it: on a delegating property method with one component that answers Tsat (composed.iapws95-v1, composed.coolprop-heos-v1), a beta/P state point is the saturated pair at T = Tsat(P) for every beta in [0, 1], the empty phase kept at amount zero so that the edges beta = 0 and 1 are served with exact derivatives and certified by a saturation row; mixtures stay refused. Those two methods then provide flash:PBETA, and the component separator's two coverage rows on them move from limitation to built when their cases verify (0.7.0 counts 56 / 5 / 17 / 52 / 26 of 156), with ADR 0062 D2's and ADR 0065's count sentences corrected in the same commit.

B: Accept the same Amendment 9 for the state point and its certificate, but the two methods do not provide flash:PBETA: the separator rows stay limitation, the 0.7.0 counts stay 54 / 5 / 19 / 52 / 26, and W3 rulings section 21's rule "a method provides flash:PBETA iff the material layer serves beta/P on it" is narrowed to native methods.

C: Do not amend ADR 0064: beta/P stays refused on every delegating method in 0.7, TH-C1 and TH-C2 stay not equivalent, and the second capability-contract trial closes GAP-2 alone.
