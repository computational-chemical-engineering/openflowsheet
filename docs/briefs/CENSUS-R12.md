# CENSUS-R12: registration of plan rows 1 and 2 (`specifier`)

Worktree `.claude/worktrees/census`, or the branch that replaces it after the merge (`wp/CMP-R12`). Rules: `docs/LINE08_RULES.md`. Context 250k tokens, hard stop. Do not spawn sub-agents yourself. Do not push. Approved by the user: card `ofs-10-evidence-2`, option A, 2027-01-01.

## Question

Which cases, equations, data, compared quantities and tolerances do we register, before any other program is run, for
- **row 1:** the Rankine cycle TH-C1 and the steam turbine FB-04 against IDAES and TESPy;
- **row 2:** the Gibbs reactors EQ3 and AD2 (reforming), AD1 (shift) and EQ4 (ammonia, Peng-Robinson) against IDAES?

Input: `docs/roadmap/1.0-census-ruling.md` sections 4 and 6 and Amendment 1; `docs/derivations/S09-spec.md` and `S10-spec.md` for the procedure and the form; `docs/derivations/X13-spec.md`; `benchmarks/case-census.yaml` for where each case is registered; `docs/reference-environments.md`.

## Conditions already decided

- Order: registration committed, then a tool-only run that measures the tool's own floor (two settings), then the comparison. The floor is at most a tenth of the tolerance; otherwise the tolerance is raised before any comparison, or the pair is `NOT_COMPARABLE`.
- Row 1: an absolute part plus 1e-6 of the value, as S03 section 6. 1e-6 of the pump power alone is 1.3e-9 of the boiler duty. TESPy's water is CoolProp's, as is TH-C1's reference: say so; it is not a second source for the water properties.
- EQ4 has no test that runs it as a unit from a revision. State what must be built for that; until then its pair is not booked.
- Each row has a control that must fail (IF97 for IAPWS-95; ln phi dropped), with its expected size.
- Say per tool what it shares with us: data, formulation, code. Open the tool's own source for this (IDAES 2.13.0 is in `.venv-idaes`), not a summary of it.
- No comparison is run. Do not look at a tool's answer for a registered state. Running our side, and the tool on another state to see that it can express the problem, is allowed; log it.

## Product

`docs/derivations/CMP-R12-registration.md` (at most 250 lines), with numbered falsifiable assertions, and the machine-readable states and tolerances under `benchmarks/cmp/`; a work order for the build lane with files and acceptance, including what is needed to install TESPy reproducibly (version, licence, lock file). Questions that need a decision are listed with a default.

## Report

200 words: the registered pairs, the tolerances with their reason, what is at risk, open questions, the commit id.
