# LINE07-X09-spec: X09 domain widening registration (PR liquid regime, pure-NH3 flash, wider reactor box)

Design lane, `specifier`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first). Write
the registration, its reference values and the work-order table only; no production code, no push, no LLM session or
billed call. Budget about 150k context; at the cap commit what is complete, write where you stopped, end. Report at
most 30 lines.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x09`, branch `wp/X09` (base: main after wp/STAB1F's
merge; the orchestrator gives the SHA at launch). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.` (mpmath, CoolProp 8.0.0 and `thermo` are in that venv; check versions and record them).

## Why

The user signed card `ofs-line07-scope` B (2026-12-17): 0.7.0 keeps X09 ("PR liquid regime, pure-ammonia flash, wider
reactor box · F6 · specifier", roadmap `docs/roadmap/roadmap.md` "### 0.7"), with a specifier pass and work orders.
Origin: ADR 0056 row 10 (`docs/adr/0056-capability-extension-plan.md:36`): "The PR liquid regime and pure-NH3 flash; a
wider reactor inlet box with a start strategy (needs the reactor owner's model behaviour outside today's box)".

## Facts (recon `docs/briefs/LINE07-X09-recon.md`, spot-checked by the orchestrator)

- N5, `docs/design/M02-pymrm-adapter.md:879`: "the PR LIQUID regime and pure-NH3 saturation route are deferred; such
  feeds are refused typed." The refusal: `src/openflowsheet/verify/pr_c1.py:326-328`
  (`phase_admissibility`, `pr_liquid_regime_unsupported`), tested `tests/test_m02_wo8_verifier.py:228`.
- N7, same file :2038: v0.2 ships the reactor on the box selected by measurement; the full 573.15-773.15 K box needs a
  new start strategy (S1 fails at 573.15 K after 400 steps; NaN and certificate failures at 773.15 K). R-315
  (`docs/decision-register.md:7171`): candidate rungs V4-V6. Box `src/openflowsheet/studies/trust_region/study.py:119`
  `REAL_BOX = (653.15, 693.15)`; hard domain `src/openflowsheet/models/c1/boundary.py:74` (573.15, 773.15),
  `inert_min` :111 (default 0.0), checked :401; start strategies `src/openflowsheet/adapters/pymrm/child.py:30` (S1
  cold, S2 warm, S2 unused). Measurement gap: M02 design note §13.
- Ammonia loop benchmarks: `benchmarks/m02/c1-loop-real.json`, `g12-real-loop-v3.json`, `variant-v3-provisional.json`,
  `g11-coverage-v3.json`.
- PR now: `methods/cubic_pr.py` (`cubic.pr-v1`, `single` model, every phase FLUID; real-root selection via
  `cubic_roots` :195). Since 0.6 the F5 multiphase core exists (ADR 0064 with Amendments 3-5, ADR 0081 VS1) and X08's
  decanter runs `cubic.pr-v1` tables. On wp/W3 only (not main): PR-liquid checks at Seider states
  (`tests/w3/test_w3_pr_states.py:399`, VCM.A9-A11, W3-WO5) and the PR entropy face column at an exact zero (W3-R1-7).
- Pure component: `phase/multiphase.py:276` refuses several components on a confined support
  (`construct_unavailable(confined_support:...:several)`); no single-component PH/PS/TP flash test found;
  `tests/f5/test_delegated_face.py:99` has pure NH3 LIQUID at 240 K. A pure-component PH flash inside the dome is
  degenerate in T (T fixed by P; H sets the split): the same structure that made F5's drum start flash cost 42
  bisection steps at a binary three-phase point (DECISION LINE07-F5-speed-stop). Register how it is solved, not only
  that it is.
- No exit test names the PR liquid regime, pure components or the reactor box.

## Deliverable

`docs/derivations/X09-registration.md` plus machine-readable references (`benchmarks/x09/reference.json`, its
generator under `docs/derivations/scripts/` with `--check`), in the style of `docs/derivations/W3-seider-vcm-registration.md`
(authority and scope; why; the cases; references at 50 digits from an independent oracle: CoolProp for pure NH3
saturation and properties, `thermo` or mpmath for PR at the registered states; matching rules; tolerances with floors
and margins; numbered falsifiable assertions; start and the four outcomes fixed before the run; findings with defaults;
open questions with defaults; what this does not establish; work orders with lane, files, assertions, identity).

Decide and register, each with the argument:
1. **PR liquid regime:** what lifting N5 means on the M02 C1 path (which streams of the ammonia loop are liquid, e.g.
   the product separator), on the v2 route, or both; what replaces `pr_liquid_regime_unsupported`; which liquid
   states are registered.
2. **Pure-NH3 flash:** TP, PH, PS at and around saturation, C = 1, both routes if both are in scope; the degenerate
   in-dome case's formulation.
3. **Wider reactor box:** the target box (the full hard domain or a measured part), the start strategy (R-315's V4-V6
   or new), and what happens outside: typed refusal with a reason. If the start strategy is a software-design choice
   rather than a registration, mark the work order "architect first" as W3-WO4 did.
4. The relation to W3 (Seider liquid states) and X08, so no assertion is registered twice.

## Acceptance (the orchestrator judges on these)

The registration committed on wp/X09 with numbered assertions; every assertion has a reference value from an
oracle independent of OpenFlowsheet or an analytic expectation; the generator's `--check` passes; each of items 1-4
decided with its argument; a work-order table whose every row names its files, its assertions and an acceptance
number; register entries proposed (ids from the next free, see `docs/LINE07_STATE.md`).

## Report (at most 30 lines)

Head SHA, files, the number of assertions, the oracle versions, the decisions on items 1-4, the work orders (count,
lanes), open questions with defaults.
