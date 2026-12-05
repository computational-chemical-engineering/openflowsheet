# Triage of the Codex project review (2026-11-29)

Review: `docs/reviews/EXT-codex-project-review.md` (gpt-6.2-sol, high effort, web search; reviewed `126cf336` =
the v0.6.0 tree). Triage by the orchestrator of LINE07. Nothing here changes plan or scope until the user decides;
each row says what adopting it would mean.

## Factual points acted on

- The CHANGELOG heading of v0.6.0 still read "unreleased" after the tag: fixed on `wp/REL060-after` (aaa83570), as
  42b06d69 did for 0.5.1.
- "The wider MCP run was interrupted": the review's own sampling limit, not a project defect (X06 suites pass in CI).

## Recommendations, ranked by value for 0.7 and cost

| # | Review rec. | Today | Proposal | Cost | Needs |
| --- | --- | --- | --- | --- | --- |
| 1 | R1 one native v2 journey first | 0.7 acceptance already names the turbine with no declared phases; LINE07 builds F4, F5, F6 breadth first, then the cases | Reorder 0.7 as a vertical slice: turbine through F4 composed properties, an F6 generic unit, certificate, native v2 bundle and wheel replay, before widening methods and units; then decanter (F5), then Seider VCM | re-sequencing only; no new WOs | the user (order of 0.7) |
| 2 | R5 measure the agent surface | v17-c3 built and closed out; CI running; spend card next | unchanged; already first. Holdout tasks and separate model / engineering scores go to a later c4 registration | none now | none |
| 3 | R4 risk-based CI and release | user rule "push only when CI must judge"; first 0.6 cut lost a step-14 recut to a stale nlp inventory; CLAUDE.md (touched tests) and LINE06's learned rule (full gate) disagree | (a) move every pinned-inventory and selection check into an RC preflight before step 1; (b) record CI runner time and time to first failure per release; (c) one written gate rule replacing the two | (a) one WO in RP machinery; (b) small; (c) a rules edit | the user for (c) |
| 4 | R9 refresh the OpenIDAES-450 census | last census 0.3.0.dev0, zero candidates | re-run the W27 classification at each release with separate counts (accessible, representable, solvable, verified, optimizable) and rank unmet capabilities by cases unlocked | one WO per release | the user (it is the long-term goal's measure) |
| 5 | R2 matched reference panel | X31 columns (3 of 4 with two references), SYN-001 ensemble, Seider VCM planned | register one hard recycle and one phase-boundary case beside Seider VCM, with start budgets and tolerances before running | one specifier pass + WOs | the user (scope) |
| 6 | R3 support envelope at the point of action | binder and admission report hold eligibility; support matrix is a generated page | fold into F6/X01: generate unit x method x phase guidance from the declarations; each refusal names the next edit | inside F6/X01 WOs | none (design lane) |
| 7 | R6 phase-boundary failures diagnostic | F5 ADR 0064 exits | add to F5's exit tests: refusal carries the decisive stability value, phase signature and attempted restart | inside F5 | none (design lane) |
| 8 | R7 judge PTC | V14 (b) accepted for 0.6 | instrument the registered basin against the Newton baseline when PTC is next touched | small, later | none now |
| 9 | R8 reference adapter, FMU exchange | X15, TX on the roadmap (0.8+) | keep for 0.8; first slice a read-only IDAES or DWSIM runner for one declared case | later | the user at 0.8 |
| 10 | R10 1.0 product contract | roadmap names feature families per line | a short 1.0 acceptance draft (migrations, installs, evidence, workflows, envelope tiers) | one specifier pass | the user |

## Comparison with IDAES and DWSIM (the review's conclusion, condensed)

IDAES leads on model composition, property framework, initialization and library breadth; DWSIM leads on authoring,
thermodynamic packages, unit choice and dynamics, and already ships MCP. OpenFlowsheet's distinct claim is the public
contract: a scoped verification grade and a replay artifact returned with every solve, and explicit failure
semantics. Relative solver robustness is unmeasured; the review recommends matched comparison fixtures rather than
claims.
