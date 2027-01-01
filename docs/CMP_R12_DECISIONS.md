# CMP-R12 decisions and state

Authority: `docs/derivations/CMP-R12-registration.md` (R). Work order: `docs/briefs/CMP-R12-WO1.md`. Branch `wp/CMP-R12`.

## Position (2027-01-01)

| Part | State | Commit |
| --- | --- | --- |
| A, EQ4 as a unit | done | `a42189eb9` |
| B, TESPy's environment | done | `d92623414` |
| C, tool scripts and rules 0 to 2d, run on the probes | done | `d6527752d` |
| C, the tool-only run on the registered states | done | `4402c07e3` |
| D, our values and the comparison | **not started** | |

**Stopped after part C, as the brief says: both C-IF97 controls of TESPy are `NOT_COMPARABLE` by rule 2c** (Q-1 below).
No difference between a tool's number for a registered state and an expectation or a value of ours has been computed, printed or looked at.

**Next action.** The design lane rules on Q-1, as an amendment of R before any comparison. Then part D: `--ours`, rules 3 and 4, `--check` in
`scripts/cmp_r12_comparison.py` (rules 0 to 2d are there), its entry in `scripts/generator_checks.yaml`, `tests/test_cmp_r12.py`, the census, the manifest.

## Part A

- The test passes with R 8's bounds and fails with Q displaced by 5e-3 W. Census: 59 distinct cases (20 on real components), 10 unsure; before 58, 19 and 11.
  The pinned count of the family "reactors" in `tests/test_case_census.py` goes from 12 to 13 for this one row, and `docs/roadmap/1.0-census.md` follows.

## Part B

- Two builds from nothing give `pip freeze` sha256 `715a8e9a9a7211533502bfdeec9d38e5d1775b8d363cb32ef1bacf5fe6ab4b05`. 25 distributions, all wheels; `iapws` is not among them.
- `uv` is no longer at `~/.local/bin/uv`. The lock was compiled with a `uv` 0.13.5 that another program had installed on the host; nothing was installed for it.
- `.gitignore` already has `.venv-*/`, which covers `.venv-tespy`; no line was added.

## Part C

**The probes (CMP.A3), largest distance to the closed form in tolerances, both settings.** IDAES: water 1.4e-7, reactors 2.5e-5, C-PUMP 0.0135, C-PHI 2.3e-5. TESPy: W1 6.9e-4, W2 8.6e-4. The limit is 0.1.

**The registered states.** Every run converged at its first start: IDAES with 0 degrees of freedom and "Optimal Solution Found", TESPy with `status` 0. Fingerprints are the documented ones.

| Record | Rules 0 to 2d | Largest \|A - B\| in τ |
| --- | --- | --- |
| IDAES TH-C1 | pass | 6.1e-8 |
| IDAES FB-04 | pass | 6.3e-10 |
| IDAES EQ3 | pass | 1.5e-8 |
| IDAES AD2 | pass | 2.2e-9 |
| IDAES AD1 | pass | 1.3e-9 |
| IDAES EQ4 | pass | 1.1e-10 |
| IDAES C-PUMP-TH-C1 | pass | 2.2e-10 |
| IDAES C-PHI-EQ3, AD2, AD1, EQ4 | pass | 2.1e-9, 4.6e-10, 3.4e-10, 3.5e-9 |
| TESPy TH-C1 | pass | 0 |
| TESPy FB-04 | pass | 0 |
| TESPy C-IF97-TH-C1 | **2c: given T off by 1.3e-2 K (feed) and 2.5e-4 K (boiler outlet); limit 2e-5 K** | 0 |
| TESPy C-IF97-FB-04 | **2c: given T off by 3.3e-4 K (inlet); limit 2e-5 K** | 0 |

Reproduce: `python scripts/cmp_r12_comparison.py --rules`. No τ needs an amendment for the floor.

- **TESPy's zero floor is not void.** `B` starts from a normalised residual of 0.23 (TH-C1) and 0.014 (FB-04), goes on for 10 iterations, and ends at the same bits as `A`; `residual_history` is in the records.
  After TESPy's presolve the turbine is one linear equation in h_out and the cycle two equations, so R 5's estimate of up to 0.1 τ in W_pump is not met here. (R 13 Q1.)
- **R 13 Q3:** the IF97 back end returns every property that the network asks for; both controls end with status 0.
- The records keep two numbers that R does not ask for, in TESPy's only: `h_at_given_T` (the tool's own h(p, T) at each given T) and `residual_history`.
  The reactors' inlet entropy is left out: an absent species has no ln x there, and no rule needs it.
- The brief asks for degrees of freedom; for TESPy this is the number of variables minus equations left after its presolve.

## Q-1, for the design lane: C-IF97 in TESPy against rule 2c

- **What happens.** TESPy turns a given T into h(p, T) and solves for h. In the record T is T(p, h), and CoolProp's IF97 back end takes that from another equation than h(p, T).
  In all four runs the record's h at each given T equals the tool's own h(p, T_given) bit for bit (difference 0.0 J/kg). So the specification is met in the control's own model, but not as rule 2c reads it back.
- **Consequence as R stands.** R 6: a control that is `NOT_COMPARABLE` makes that tool's pairs on the same case `NOT_COMPARABLE(control)`. Both TESPy pairs fall, though both pass rules 0 to 2d themselves. The six IDAES pairs are not affected: their C-IF97 is by substitution.
- **Options.** (a) For C-IF97 in TESPy, rule 2c checks a given T as |h - h(p, T_given)| with the back end's own h(p, T), as R 7 already does for h_s ("In C-IF97 h_s is the back end's own h(p, s)") and as its words "each against its own model" suggest.
  The number is in the records, so no new run is needed; the design lane sets the limit. (b) C-IF97 is judged for TESPy by substitution, which is the default of R 13 Q3 for a control that does not run. (c) R stands and the two TESPy pairs are `NOT_COMPARABLE(control)`.
- **The engineer would take (a)**, because the control then still runs in the tool. Nothing was changed: rule 2c is coded as registered.

## Open for part D

- `schemas/evidence-manifest.schema.json` does not admit the work package id `CMP-R12`; the manifest needs the pattern widened, as was done for CH07 and CH08. The tool records are in `evidence/CMP-R12/tool/`, without a commit in the path.
