# LINE07-X08-design-batch: one ruling round on the parked F6/F5 build questions of wp/X08

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first). You
write no production code. Output: one ruling note `docs/derivations/F6-X08-batch-rulings.md`, committed **on `main`
only** in `/home/eajfpeters/Code/OpenFlowsheet` (stage that one path; commit message `LINE07: X08 design batch
rulings`). Read the evidence read-only from the worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`
(branch `wp/X08`, head 77c724e8 or later): an engineer (F6-W5b6c, tests and scripts only) works there; do not write
to it. Report 300 words.

Why now: W2 (the decanter line) has built every F6-W5b work order; the items below were parked by the build lane as
scientific or design choices (LINE07 rules: the build lane does not resolve a scientific ambiguity by choosing). They
now block exit tests: E-F6-7 (Q1.A9 (a)-(c) with mutation control), E-F6-4 (the coverage matrix: 15 of 50 admitted
triples `VERIFIED`; 23 misses are F5-WO2's multicomponent route and out of scope here; 12 trace to items below) and
X08-WO2 (`std.decanter`). Rule on each; where a ruling needs an ADR text change, draft the exact replacement text
(it rides on the ADR 0065/0064 acceptance card). Where an item needs the `specifier` (a derivation or a registered
number) say so and stop on that item; do not derive it here.

## The items (evidence anchors in the worktree's `docs/F6_DECISIONS.md` unless named)

**A. Blocking E-F6-7** (ADR 0065 D8 258-270, E-F6-7 500; `docs/roadmap/foundation-rulings.md` Q1.R6 52-58, Q1.A9
189-194; the W4b3b ruling `## F6-W4b3b ruling` about 1128-1225; the E-F6-7 table about 2025-2040):
1. ESCALATION F6-W4b3c-Q1 (1257-1270): the warm start from a dormant root is singular (released port's ĥ column empty:
   its only entry is −ṁ = −0.0); `LINEAR_SOLVE_FAILED` at iteration 0 whatever the re-seed. Blocks Q1.A9 (b) `SAME`
   and FB-04 C4. Question: what the contract or the warm-start amounts must do (D8's text vs a solver-level remedy).
2. Finding F6-W4b3c-F1 (1252-1256): Q1.A9 (b)'s 1.3e7 J/kg floor cites a formation enthalpy that `ELEMENTAL-ref-v1`
   water does not carry (|ĥ| = 2.435e6). What replaces the floor.
3. Finding F6-W5b5-F1 (2008-2015): Q1.A9 (c)'s mutation control (label kept at restart) cannot be seen by the
   label-input counter (no point reads the outlet) and is caught only by the bitwise check. Is that control
   sufficient, or what control does Q1.A9 (c) mean.

**B. Blocking E-F6-4 cases or X08-WO2:**
4. Finding F6-W4b1-F2 (758-762): `F6-compiled-v1` has no residual tolerance for `specific_enthalpy` (a label row's
   kind on `mat-v1`); the route raises an untyped `PolicyScalesError` (valve, splitter on coolprop/iapws95: 4 triples).
   The probe policy uses 1e-9 + 1e-12 × 1e6 J/kg. Amend the registered policy? With what value and argument.
5. Finding F6-W5b4b-F1 = F5-W2a2-3 (1930-1936; `docs/F5_DECISIONS.md` 490): a `single` method's chain gives per-slot
   `n`/`h` outputs for its head only; `std.flash` cannot run a two-liquid PR drum; blocks `std.decanter` on PR through
   the route (X08-WO2). The per-slot output channel's design (names, where it lives, identity impact).
6. ESCALATION F6-W5b6b-Q1 (2209-2216): the v2 revision schema types every instance parameter as a quantity, so the
   pump's structural text parameter `work_model` cannot reach the route (4 triples). Options (a) schema amendment by
   ADR + `work_model` in the pump's `coverage`, (b) numeric encoding, (c) one unit id per model. Memory note: the user
   allows outward interfaces to be redesigned now, by ADR, without shims.
7. ESCALATION F6-W5b6a-Q1 and finding F2 (2127-2131, 2141): `composed.pr-c1-v1` realises no liquid with z > 0, so the
   pump and flash coverage feed `liquid` is missing there. Which reading of D16 (unit names a state every admitted
   method has vs per-method fallback vs z = 0 lights).
8. Finding F6-W5b6a-F3 (2142-2145): `std.flash` on coolprop-heos (R134a, 280 K, 5e5 Pa, Q 1e4 W) converges, β 0.461,
   certificate FAILED `stream_point.O1` (`stream_point_refused(O1)`) at the saturated-vapour outlet; iapws95's same
   case VERIFIED. Is the verifier's refusal correct (and the case's state wrong), or what the stream-point check must
   do at a saturated outlet of a pure fluid.
9. Finding F6-W5b2b-F4 (1678-1681): the verifier's phase check at a degenerate (zero-amount) support refuses
   `lnphi_H not served by a native composition` -> `unsupported`; blocks pure-B VERIFIED (CERT-2 CR-1). How stability
   is tested on a degenerate support.

**C. Quality, not blocking an exit now (rule briefly or defer with a reason):**
10. Finding F6-W5b2b-F1 (1666-1670): no βP point (quality mode of the heater) in `phase/`/`material/`.
11. Findings F6-W5b1b-F1 (1465-) and F6-W5b2b-F3 (1674-): a solved copy row lands ±1 ulp off its label depending on
    the start; an exact final pass in `phase/contract.py`, or (B) read as ≤ 1 ulp for solved copies.
12. DECISION F6-W5b3-5 (1798-1803): the verifier does not see `split`/`single`, so sheet §4.8's `single` exemption from
    the machines' character test is not built (the refusal is stricter, not looser).

## Output format

`docs/derivations/F6-X08-batch-rulings.md`: per item, the ruling in one sentence; the argument (at most 12 lines);
the build consequence as a work-order sketch (files, acceptance with numbers where they exist, Opus or Sonnet);
any ADR replacement text, quoted exactly with its section; `specifier needed` where it is. End with a table:
item, ruling, WO, blocks which exit, ADR text yes/no. At most about 450 lines.
