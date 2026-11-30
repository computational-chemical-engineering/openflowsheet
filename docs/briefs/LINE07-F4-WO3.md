# LINE07-F4-WO3 (SL-07): convention, anchors, bridges, shifts (ADR 0063 D4; E-F4-2, E-F4-3)

Build lane, `opus-engineer` (reviewer-adjacent: reference states and enthalpy shifts). **Do not spawn sub-agents
yourself.** Rules: `docs/LINE07_RULES.md` (read it first; it binds you). No push, merge, tag or dispatch, no LLM
session or billed call. Budget about 150k context: at the cap commit what is complete, log where you stopped in
`docs/F4_DECISIONS.md`, and end. Commit named paths only, messages prefixed `F4-WO3`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f4`, branch `wp/F4`, HEAD 3a6f0b8d (F4-WO1 and
F4-WO2 PASS: `methods/{vocabulary,compose,description,lock_view}.py`, the four composed descriptors in
`registry/builtin/methods.json`, `registry_sha256` bd178465...). Read `docs/F4_DECISIONS.md` first (F4-WO1-1 to
F4-WO2-7). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`.

## Specification

- ADR `docs/adr/0063-F4-property-methods.md`: D4 (`### D4. Convention, anchors, bridges`, from :80), the Work orders
  row 3 (:199: `methods/convention.py`; the CoolProp anchor calls the private `_jet` on a state the adapter builds as
  the guard does, `coolprop_heos.py:475`, Amendment 3), Exit tests E-F4-2 (Q2.A1-A9, A11, A12 (a), (d), (e); A11 (b)
  `unsupported` without the coolprop extra; O-12, O-13) and E-F4-3 (A3-a, the PR-C1 half: `composed.pr-c1-v1` on
  N2 and CH4; the `cubic.pr-v1` half waits for F4-WO5), E-F4-6 `anchor_unavailable`, `anchor_undetermined`,
  `convention_mismatch`. The Q2 rulings and assertions verbatim: `docs/roadmap/foundation-rulings.md` (Q2.R1-R10,
  Q2.A1-A12, Amendments 2, 3, 4).
- The slice note `docs/derivations/LINE07-slice.md` §4 row SL-07; I8 (a new built-in descriptor or schema value
  registers its registry and digest move in this WO; an F0 move is a stop).
- The FB-04 case (`wp/F5` 3d4196d2, `docs/derivations/FB04-registration.md`) composes `composed.iapws95-v1` on the
  s05 water record with anchor `ig`, datum 0 (shift = -h_ig(298.15 K)). Known open point, **do not resolve it here**:
  s05's water record carries no InChIKey, and D2's iapws95 rule (ADR 0063:52) as written refuses it; F4-WO2's tests
  compose on l01's H2O. Use l01's H2O where a composed IAPWS method is needed and log which record each test uses.

## Acceptance (judged on this alone)

1. `tests/f4/test_convention.py`: every Q2 assertion E-F4-2 names, each a test named by its id (print the count);
   the IAPWS-95 phi-zero anchor; A11 (b) `unsupported` when CoolProp is absent.
2. E-F4-3 PR-C1 half: `h_shifted(ig; T°)` = Δf h° within 2 ulp on N2 and CH4 (M01 records); the VAPOR at (T°, P°)
   differs by the departure with |Δ| >= 1 J/mol; the mutation (anchoring at the vapour root) fails beyond 2 ulp.
3. E-F4-6 refusals `anchor_unavailable`, `anchor_undetermined`, `convention_mismatch`, each triggered and catalogued.
4. F0 PASS (nine checks); legacy shifts and every legacy value unchanged (`tests/f4/test_m2_bitwise.py` still 606
   floats bitwise); surface suites, `tests/f4`, the F1/F2 tests touched pass; registry/digest moves registered;
   ruff, ruff format --check and mypy clean on touched files.

## Stops

As the rules; plus: an F0 move; a Q2 assertion the code cannot meet as written (report the id and the measured
number; do not loosen it); a need to change a legacy provider's numbers.

## Report

Commits; per acceptance item the line with numbers; registry and digest moves; F0; DECISIONs; what is left.
