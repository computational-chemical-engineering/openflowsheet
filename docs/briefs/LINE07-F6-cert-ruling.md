# LINE07-F6-cert-ruling: which system does the v2 certificate check when forms or routing act?

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Advice only: no code
edits, no commits. Write the ruling to `/home/eajfpeters/Code/OpenFlowsheet/docs/derivations/F6-certificate-forms-ruling.md`
(about 120-200 lines); the orchestrator commits it. Report 200-300 words. Budget about 150k context: read by section
and by function (`grep -n`, `sed -n`).

## The question

The v2-compiled run's certificate (`verify/v2_certificate.py`, docstring 1-35; LINE07-slice D-S6; ADR 0063 D8, ADR
0064 D7, ADR 0065 D11) rebuilds everything it judges through `fresh_compile` and checks (1) every **declared** row at
`x` and (8) the v1 regularity screen of the fresh **declared** Jacobian. But at the run's state the solved system is not
the declared one in two cases, and both now block VERIFIED:

1. **Zero-flow forms (ADR 0065 D7; sheet `docs/derivations/F6-std-seed.md` §3 C4, C5).** At dormancy a unit's declared
   row (e.g. `feed.feed_h`: ṁ ĥ − Ḣ) is swapped for its label row (`feed.h_label`). Finding **F6-W5b2-F1**
   (`docs/F6_DECISIONS.md` wp/X08, grep it): FEED-Z (n = 0) passes every check except (8), `rank_limitation
   RANK_DEFICIENT`, because the declared `feed_h` has an empty ĥ column; the label row is never screened. Every dormant
   case with a form (feed, mixer, heater, turbine) grades the same. Engineer's proposal: (8) screens the fresh Jacobian
   with the forms the verifier's own state selects (D7: trigger read from `x`), each swapped row replaced by its label
   row as `V2Problem.open_forms` does, the swapped row's residual still checked (ADR 0012 D4 (c)'s closure test).
   Related, already built: DECISION F6-W5b1c-4 (the certificate carries the declared rows' tolerances, since the run
   swaps `feed_h` out) and orchestrator DECISION LINE07-W5b1c-F1 (`docs/LINE07_DECISIONS.md` on main: check (5) takes
   a dormant point, amounts read from `x` bitwise `+0.0`, as `not_applicable(ZERO_FLOW)`).
2. **Routed outlets (ADR 0065 D9).** Finding **F6-W4b2b-F1** (`docs/F6_DECISIONS.md` 941-944): a routed unit's
   declared rows have the form `x[n_k]`; at C = 1 check (1) evaluates the fresh compile's declared rows and the routed
   rows fail there loudly. The certificate needs the routed rows. `std.flash` (W5b-4) will be the first public routed
   unit; the route still refuses routed outlets at C > 1 (DECISION F6-W5b1c-5).

Rule on: what system checks (1) and (8) evaluate when forms are selected or outlets are routed; how the verifier
determines the forms and the routing **independently** of the run (from `x`, the fresh compile and the fresh model,
not from the solver's flags), so the certificate is not a replay of the solver's choices; what happens to a swapped
row (its residual, its closure test `zero_flow_conflict`); what the regularity screen covers at a dormant label row;
whether a mismatch between the run's and the verifier's selection is a failure and which row says so. Name the
negative controls that prove each rule bites (at least: a dormant point with a wrong label value; a selection the run
claims but `x` does not support; a routed row whose slot is swapped).

## Read (by section)

- `verify/v2_certificate.py`: docstring 1-35; `# -- (1), (2), (8): the fresh compile --` (174-); 577- (check (8)
  without a Jacobian).
- `application/v2_compiled_run.py`: `V2Problem.open_forms` (grep), `_phase_report` (872-).
- ADR 0065 (`docs/adr/0065-F6-unit-model-framework.md`): D6 (228-233), D7 (235-256), D9 (grep `^\*\*D9`/routing),
  D11 (grep), E-F6-9, E-F6-10, E-F6-16, E-F6-22 (495-540).
- ADR 0012 D4 (c) (grep `D4` in `docs/adr/0012*`); ADR 0007 D2.4 (grep).
- `docs/F6_DECISIONS.md` on wp/X08 (worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, head
  8caaf801): `## F6-W5b2` (finding F1), `## F6-W4b2b` (finding F1), `## F6-W5b1c` (DECISIONs -3, -4).

## Output (the ruling file)

Numbered rules R1..Rn; for each: the rule, its ADR basis, the negative control; then a work-order table (files,
acceptance ids) sized for one or two Opus WOs of about 150k each, stating which part lands with W5b-4/W5b-5
(`std.flash`) and which can land now for the formed units; then whether any ADR text needs an amendment (state the
edit; the orchestrator files it). If the question needs the user (a scientific requirement change), say so and stop.
