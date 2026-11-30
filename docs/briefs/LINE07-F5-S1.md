# LINE07-F5-S1 (SL-10): the phase service at C = 1 (TP, PH, PS; discovery; the two-phase set; stability; E-F5-6)

Build lane, `opus-engineer` (numerics: flash, derivatives by the implicit-function theorem). **Do not spawn
sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first; it binds you). No push, merge, tag or dispatch,
no LLM session or billed call. **Never use `git stash`.** Budget about 150k context: at the cap commit what is
complete, log where you stopped in `docs/F5_DECISIONS.md`, and end. Commit named paths only, messages prefixed
`F5-S1`, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f5`, branch `wp/F5`, HEAD 670b2cfd (F5-S2a, the
FB-04 registration, and wp/F4 through F4-FR1 merged: `material/{model,point_solve,scales}.py`, composed methods, the
convention; ADR 0063 Amendment SL-09: water on IAPWS-95 is s05's, M = 0.018015268). Read `docs/F5_DECISIONS.md`,
`docs/F4_DECISIONS.md` (F4-WO4a, F4-FR1) and `docs/reviews/F4-slice-review.md` (F-1: the point solve's floor cases;
F-9: report the PS floor). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`.

## Specification

- The slice note `docs/derivations/LINE07-slice.md`: decision **D-S3** (§3, lines ~79-92: the full `phase/` API for
  exactly one component; specs TP, PH, PS; discovery by ADR 0064 D1's bracketed search over the TP flash; the fixed
  set at pi = 2 by D1's C = 1 reduction; stability by the scalar test, claim `exact`; IFT derivatives, dT/dh = 0 at
  pi = 2; C > 1 refused `construct_unavailable(flash:multicomponent, F5-WO2)`; **pi = 1 has one solver forever,
  `material/point_solve.py`, never re-implemented**), §4 row SL-10 and its detail bullet (files
  `phase/{__init__,types,flash,stability,fixed_set,order,labels}.py`; Q4.R3's order for VAPOR and LIQUID; MaterialModel
  points with `candidates: "method"` call `phase.flash` at openings), §9 risk 2 (**first hour**: evaluate
  |ln f_V - ln f_L| at `Tsat`(P) for 20 pressures across FB-04's range; if above O-2's 1e-10, stop and report, a fact
  for the design lane before SL-14) and risk 3 (the derivative check).
- ADR `docs/adr/0064-F5-phase-equilibrium.md` D1, D3, D4 (FB-04's PS point: candidates the method's, no phase
  declared), Exit tests E-F5-6 and E-F5-9's O-2 clause. The FB-04 registration and reference:
  `docs/derivations/FB04-registration.md`, `benchmarks/f5/fb04/reference.json` (FB04.A1-A10; O3: this WO measures the
  derivative floor at FB-04's states).

## Acceptance (judged on this alone)

1. `tests/f5/test_flash_c1.py`: TP, PH, PS against the 50-digit reference: T within 3e-9 K, beta within 1e-10; IFT
   derivatives against central differences within 1e-6 relative at a superheated, a wet and a subcooled state;
   dT/dh exactly 0 at pi = 2; C > 1 refused.
2. `tests/f5/test_fb04_probe.py`: E-F5-6, the FB-04 isentropic PS point as a test-only probe on `composed.iapws95-v1`
   (s05 water), no phase declared: beta and h within FB04's registered tolerances of the reference (numbers printed);
   opening signature {VAPOR} at the inlet, {VAPOR, LIQUID} at the isentropic point.
3. Risk 2's 20-pressure table and O-2 at E-F5-6's states (max |tm*| <= 1e-10, value printed); the achieved PS and PH
   residual floors and the derivative floor at FB-04's states logged in `docs/F5_DECISIONS.md`.
4. F0 PASS (nine checks); surface suites, `tests/f4`, `tests/f5` pass; registry/catalogue moves registered (I8; a
   served-digest move: stop and ask for R number and link id); ruff, ruff format --check, mypy clean. Tree clean.

## Stops

As the rules; plus: risk 2's equality above 1e-10; an F0 move; a served-digest move; a need to edit
`orchestrator/region.py` or `material/point_solve.py`'s algorithm (report; F4 owns it).
