# LINE07-X08-design-round2: the rulings X08-WO2 waits on (X08-R4-Q1, X08-R5-F1, X08-R7-Q1, X08-R6)

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first). You
write no production code. Output: one ruling note `docs/derivations/F6-X08-round2-rulings.md`, committed **on `main`
only** in `/home/eajfpeters/Code/OpenFlowsheet` (stage that one path; commit message `LINE07: X08 design round 2
rulings`). Read the evidence read-only in the worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`
(branch `wp/X08`, head 4b2a4b50); no one else works there now, but do not write to it. Report 300 words. Hard budget
about 200k context; read by line range (`sed -n`), not whole files.

Why now: the first batch (`docs/derivations/F6-X08-batch-rulings.md` on main, the precedent for form and tone; its
rulings 5, 7, 8 are the parents of items 1, 4, 3 below) has been built (X08-R1 to R9). Four items remain, and X08-WO2
(`std.decanter`, `docs/derivations/X08-decanter-registration.md` §12) must not start until items 1 and 3 are ruled.
The build lane does not resolve a scientific ambiguity by choosing. Rule on each; draft exact ADR replacement text
where one is needed (it rides on the ADR 0064/0065 acceptance card); where an item needs the `specifier` (a derivation
or a registered number) say so and stop on that item.

## The items (anchors: the worktree's `docs/F6_DECISIONS.md` unless named)

1. **X08-R4-Q1 = findings X08-R4-F1 and X08-R4-F2** (2520-2556; parent: batch ruling 5, lines 190-223 of the batch
   note). After X08-R4 built the per-slot channel, E-F6-10 (e) (PR two-liquid drum through the route) solves,
   CONVERGED in 3 attempts, but the certificate is FAILED (`false_success_detected`):
   - F2 (a residual): `std/feed.py:143-145` `feed_h` = m·h_hat minus `enthalpy_flow(point, point.slots)`, summed over
     the chain's head only. At 300 K the feed point opens (FLUID, FLUID.2), h_p (-30 983.29, -45 562.39) J/mol, n_p
     (0.50020, 0.49980): full H/m -734 614.78 J/kg, the residual's -297 487.66 J/kg (FLUID only); the drum at that h
     and Q = 0 lands at 386.45 K with three phases. Every unit residual that reads `<slot>.n`, `.h` over `point.slots`
     has the same gap at a `single` chain.
   - F1 (the verifier): `verify/v2_certificate.py:556-568` refuses `fresh routing refused: flash#drum outputs no n, h
     of FLUID.2`; `:597` reads the `fls_h` rows by name. With F1 fixed the certificate grades the F2 state.
   Question: where the full enthalpy flow of a `single` chain lives (a channel the residuals read, or `point.slots`
   widened), and whether the verifier reads the same channel; identity impact (which digests move, which certificates
   stay bitwise). Blocks X08-WO2 on PR.
2. **X08-R5-F1** (2590-2600): the pump coverage case's p_spec 1e7 Pa is outside composed.coolprop-heos-v1's TP-flash
   domain [100, 5e6] Pa at `unit#isen` (EVALUATION_ERROR before the first attempt; the incompressible model converges
   but its `stream_point.O1` is refused likewise). iapws95 VERIFIED on the same case. Question: per-method case
   parameters (against D16's one case per triple and batch ruling 7's "no per-method fallback"), a lower p_spec for
   every method, or the triple recorded as out of the method's domain (and how the matrix then counts it).
3. **X08-R7-Q1** (2664-2722; parent: batch ruling 8, lines 293-315). Diagnosis: O1's h equals h_V,sat to the bit, but
   the spec target (mass times h) rounds 1 ulp (1.137e-13) below the vapour's saturated enthalpy flow; `discover`
   admits VAPOR+LIQUID (r_V = +1.137e-13), the lever rule rounds beta to 1.0, the liquid amount is 0.0, and the
   provider refuses the liquid at n = (0.0,) as dormant (`material/model.py:585` `_flash`, `phase/fixed_set.py:145`
   `solve_fixed_set`, `thermo/coolprop_heos.py:1055`). Options (a) amounts from the residuals (moves every C = 1
   two-phase amount's bits), (b) a lever amount of exactly 0.0 reduces the set to the other phase (a
   boundary-classification rule that can change only points refused today; scratch probe: the case VERIFIED, iapws95
   unchanged, fired once), (c) an active slot at +0.0. Batch ruling 8 said a band, tolerance or boundary rule returns
   here. Question: which, and its exact statement (where it lives, the test for "exactly 0.0", what C > 1 does with
   the same rounding, which ADR clause it amends). Blocks the coolprop-heos x `std.flash` triple.
4. **X08-R6 and batch open question 6** (`## X08-R6`, 2725-2770; parent: batch ruling 7, lines 266-292). The 36-point
   grid on composed.pr-c1-v1 gave no LIQUID: 33 points [LIQUID, VAPOR], 3 [VAPOR] (350 K, 3e7 Pa), including
   z_light = 1e-8 at 240 K, 5e6 Pa. Ruling 7 argued that stability is continuous in z, so a small enough z_light is
   single-phase above P_sat(NH3). The measurement contradicts that unless the method's flash keeps H2, N2, Ar, CH4 out
   of its liquid (the `omitted` reason, `benchmarks/f6/coverage-bases.yaml:50-53`; the delegating multicomponent route
   is F5-WO2). Question: is the two-phase result a property of the method (a defect for F5-WO2), and then is the
   user's choice (open question 6: de-admit liquid units on pr-c1, or a z = 0 liquid now that ruling 9's degenerate
   support is built, X08-R8) still the right pair, or is a third option (the NL triples wait for F5-WO2, as their MC
   neighbours do) the default. Give the card text for the user's choice, options with their action text.

## Output format

Per item: the ruling in one sentence; the argument (at most 12 lines); the build consequence as a work-order sketch
(files, acceptance with numbers where they exist, Opus or Sonnet); any ADR replacement text quoted exactly with its
section; `specifier needed` where it is. Then the order of the resulting work orders before and after X08-WO2. End with
a table: item, ruling, WO, blocks which exit, ADR text yes/no. At most about 250 lines.
