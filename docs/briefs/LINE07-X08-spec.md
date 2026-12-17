# LINE07-X08-spec (W2.1): the decanter registration and E-F5-4's systems (X08 specifier pass)

Design lane, `specifier`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first). Write
the registration, its reference values and the work-order table only; no production code, no push, no LLM session or
billed call. Budget about 150k context; at the cap commit what is complete, write where you stopped, end. Report at
most 30 lines.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (base f7c7dc59 = main after
the slice milestone SM: F4, F5, F6, F8 slices merged). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.` (mpmath 1.3.0 is in that venv).

## Why

Step 2 of the 0.7 line is the VLLE decanter (`docs/derivations/LINE07-slice.md` §7 step 2, lines 263-270; roadmap
"### 0.7": "X08: decanter and extraction (LLE, VLLE) · F6 · specifier"; line acceptance "a VLLE decanter"). W2's gate:
the decanter `VERIFIED` and its v2 bundle replayed from the wheel (`scripts/slice_e2e.py`); E-F5-3, -4, -5, -10;
E-F6-9, -10. Your pass is ADR 0064 risk 3 ("Registered LLE/VLLE systems need the specifier's registration"; default
E-F5-4's two systems) and slice risk 5's falsifier (§9 item 5: widening falsifies a decision accepted at SM).

## Facts on main (f7c7dc59)

- `src/openflowsheet/phase/` has `stability, flash, order, labels, contract, indicators, fixed_set, types`, built at
  C = 1 only (slice S1): C > 1 is refused `construct_unavailable(flash:multicomponent, F5-WO2)` (`phase/flash.py:5`).
- No `cubic.pr-v1` provider exists (F4-WO5 is unbuilt). No `std.flash` in `src/` (F6-W5b is unbuilt); its equations
  are in `docs/derivations/F6-std-seed.md` §4.7 (lines 166-190): ports `vapor`, `liquid`, PH drum point, forms
  `flash-dormant`, `flash-outlet-<port>`, F6S.A6. Coverage table §4.10 (line 231). `benchmarks/f6/coverage-matrix.json`.
- Registered so far: `benchmarks/f5/fb04/` (the turbine, your SL-01 pass; template:
  `docs/derivations/FB04-registration.md`, `docs/briefs/LINE07-FB04-reg.md`). Reference scripts live in
  `docs/derivations/scripts/` with `--check` modes (e.g. `f6_std_seed_reference.py`).

## Read by section (grep -n '^#' first)

- ADR 0064 `docs/adr/0064-F5-phase-equilibrium.md`: Exit tests :117-133 (E-F5-3, -4, -5, -10), Work orders :141-156,
  Risks :158-167, Amendment 1 :191 on.
- ADR 0065 `docs/adr/0065-F6-unit-model-framework.md`: D9 routing :272-288, E-F6-9 and E-F6-10 :502-512, Work orders
  :558-578, Amendment 6 :644 on.
- `docs/roadmap/foundation-rulings.md`: Q1.A3, A4, A7 (:171-187); Q4 Assertions :720-832 (A1-A12, A16); Q5 Assertions
  :942-1013 (A1-A10); Q8.A3, A5, A7 (:1172-1182).
- `docs/derivations/F6-std-seed.md` §4.7 and §4.10.

## Deliverable

1. `docs/derivations/X08-decanter-registration.md` with numbered falsifiable assertions `X08.A1..`, each with its
   tolerance and the exit id it serves:
   - **Scope.** The VLLE decanter for 0.7. Extraction: state what enters 0.7 (default: the decanter only; a
     multistage extractor goes to the "X08 rest" item after W3, as the slice's critical path names it) and why.
   - **E-F5-4's systems:** (i) symmetric Margules A = 2.4, ideal gas, synthetic Antoine (`split`); (ii) `cubic.pr-v1`
     water/n-hexane with a synthetic-labelled k_ij (`single`); every parameter value. If you change a default, say why.
   - **The registered LLE and VLLE states** that Q4.A1-A11, Q5.A1-A10 (every feed outside [1e-9, 1e-7] of the τ_tm
     boundary), Q1.A3, A4, A7 and E-F5-10 (TV; PBETA β = 0 bubble; TBETA β = 1 dew; a binary PH point at π = C + 1)
     run on, with closed forms where they exist.
   - **E-F5-5:** Q8.A3 and A7 carry numbers; register what Q8.A5 lacks (salt system, dilution path), or state with a
     reason why E-F5-5 belongs to a later step.
   - **E-F6-10** (b) the `single` heavy-oil/water density-inversion probe (two specifications, the inversion between
     them), (e) PR water/n-hexane at 300 K, 5 bar, (f) the `split` two-port LL decanter with `vapor: null`, (g) the
     Q4.A16 routing vectors: the states and expected routings.
   - **The decanter flowsheet case** (feed(s), the decanter, sinks; no declared phase anywhere): which unit carries it
     (`std.flash` with D9's `light_to_heavy` list, or a separate `std.*` unit; decide, and keep F6S.A6 and std.flash's
     §4.10 rows byte-unchanged), its specifications, outlet amounts and compositions, duty, the coverage rows E-F6-9
     adds, and the `VERIFIED` route (public route, v2 bundle, replay from the wheel as `scripts/slice_e2e.py`).
2. `benchmarks/x08/reference.json` from `docs/derivations/scripts/x08_reference.py`: an independent 50-digit (mpmath)
   implementation, not importing `openflowsheet`; `--check` recomputes and compares. E-F5-4's bar is 1e-8 absolute.
3. A work-order table (in the registration, its last section): W2's order from slice §7 step 2 (F4-WO5 if the
   registration needs `cubic.pr-v1`; F5-W1; F5-W2; F5-W4; F6-W4b; F6-W5b's `std.flash` and the units the case names;
   X08's own WOs), each with files, the assertions and exit ids it must pass, identity (none may move F0), and lane
   (Opus/Sonnet).
4. **Conflicts:** every place where ADR 0064, 0065 or the std seed is silent, contradicts this case, or would need a
   change, as a numbered finding with a default. Do not amend an ADR; the orchestrator routes findings.
5. One commit on `wp/X08`, message `X08: decanter registration (specifier, W2.1)`, named paths only, trailers
   `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
   `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.

## Acceptance (the orchestrator judges on these)

`python docs/derivations/scripts/x08_reference.py --check` passes; every exit id of W2's gate (E-F5-3, -4, -5, -10;
E-F6-9, -10) is covered by a registered state or excluded with a reason; every assertion has a number and a tolerance;
`scripts/corpus_identity.py --check` still PASS (docs and benchmarks only, nothing registered in the corpus moves).

## Report (at most 30 lines)

Systems and parameters; the decanter case in two lines; assertion count by exit id; the `--check` result; F0; the
commit sha; the WO count with lanes; the findings (one line each) and any default you changed.
