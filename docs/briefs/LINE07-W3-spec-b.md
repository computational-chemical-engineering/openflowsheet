# LINE07-W3-spec-b (W3.1b): the row-5 panel, one hard recycle and one phase-boundary case (specifier)

Design lane, `specifier`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first). Write
the registration, its reference values and the work-order rows only; no production code, no push. Budget about 150k
context; at the cap commit what is complete, write where you stopped, end. Report at most 30 lines.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. An `opus-engineer` (W3-WO4: the cycle
start in `application/v2_compiled_run.py`, `tests/f6/test_cycle_start.py`, `scripts/w3/`) commits on the same branch
meanwhile: commit only your named paths; on `index.lock` wait and retry.

## Why

Codex review item 2, adopted as row 5 (`docs/LINE07_DECISIONS.md` 2026-11-29; text in
`git show review/codex-2026-11:docs/reviews/EXT-codex-project-review.md`, line 108): beside one real published
flowsheet (Seider VCM, registered in W3.1a), **one difficult recycle and one phase-boundary case**, with input sets,
matching rules, start budgets and acceptance tolerances registered before running; a public case ledger with
denominators, reference provenance, numerical error and the distinction among refusal, failure, mismatch and verified
success; "Include a measured dataset for at least one property claim." Slice §7 step 3.1 and §9 (`docs/derivations/LINE07-slice.md`).

## Read first

- `docs/derivations/W3-seider-vcm-registration.md`: §2 the case, §3 method and data, §5-§6 matching and tolerances,
  §8 start, budgets and the four outcomes, §9 the ledger row, §13 "what W3.1b should reuse" (the generator's PR and
  saturation/flash routines; the 16 -> mixer recycle made non-trivial by a purge or a non-stoichiometric conversion;
  stream 10, bubble pressure 10.80 atm at 12 atm, moved across the boundary by the valve's p_spec), §14 the WO table.
- `docs/derivations/W3-cycle-start.md` §4 (the declared tear seed: `initialization_hint` on the connection) and §6
  (the Q7 probe); the hard recycle is where Q7 is stressed, so say what it measures beyond Seider's.
- `docs/derivations/scripts/w3_vcm_reference.py` (reuse its routines by import or copy; your script must still not
  import `openflowsheet`).

## Deliverable

1. `docs/derivations/W3-row5-panel.md` with numbered assertions `R5.A1..`, each with tolerance and outcome class:
   - **Hard recycle:** a case that is hard for a stated, measurable reason (recycle ratio, a loop that closes only
     through a purge or an equilibrium, a near-singular tear, sensitivity of the loop gain), on the W3 unit set and
     `cubic.pr-v1` records (or a method that exists at wp/W3's head; no new provider). Registered inputs, the start
     (tear hint and seed per W3-cycle-start §4), the budget, an independent closed form or 50-digit reference, and
     what "hard" is measured by (e.g. the loop gain or the Newton contraction predicted from the reference Jacobian).
   - **Phase-boundary case:** stream 10's valve p_spec on both sides of and near the bubble pressure (state the
     distances from the boundary relative to F5's τ_tm band), the expected phase signature and outcome at each, and
     what the diagnostics (ADR 0064 64-e/64-f, `root_absent`, the class map of X08-WO4) must report on the side that
     is expected to refuse or change regime. Distinguish wrong regime, zero flow, ambiguous phase/root, numerical
     failure (Codex item 6) where the case can show them.
   - **The measured dataset:** one property claim of the W3 method checked against a measured, citable dataset with
     its rights stated (for example a published binary VLE or vapour-pressure set for one of the five components);
     if no dataset with clear rights is reachable offline, say so and register the default (which claim, which source
     to acquire, who acquires it).
   - **The ledger:** the panel's rows in W3.1a's §9 format, denominators (cases, states), and how a refusal, failure,
     mismatch and verified success are counted.
2. `benchmarks/w3/panel/reference.json` from `docs/derivations/scripts/w3_panel_reference.py` (`--check` recomputes
   and compares; independent of `openflowsheet`).
3. Work-order rows appended to the panel note in W3.1a §14's layout (files, assertions, identity, lane), and the
   order relative to W3-WO2..WO7.
4. **Two rulings for W3-WO1 (records), batched here** (facts in `docs/W3_DECISIONS.md` W3-WO1-4, -5 on wp/W3;
   records `benchmarks/w3/components.yaml`, test `tests/w3/test_w3_records.py`, commits 2ccc6b15, 38be8d62):
   (a) **T08.A32** (`tests/test_t08_w2_inventory.py:697-745`): a real record file is admitted only through
   `VETTED_RECORD_FILES` or `PROVIDER_IDENTITY_RECORD_FILES`, and "adding a file takes a design-lane amendment that
   names its vetting". Write that amendment for `benchmarks/w3/components.yaml` (which vetting JSON and predicate,
   following `_m01_vetted`/`_l01_vetted`/`_s10_vetted`; e.g. a `benchmarks/w3/records-vetting.json` binding the records'
   sha256 to `reference.json` and the generator), as a numbered text the build lane applies; both A32 tests currently
   fail with the file present. (b) **Elemental mass check:** the records carry CoolProp 8.0.0's molar masses; against
   the repository's atomic weights (H 1.00794, C 12.0107, Cl 35.453) C2H4 differs by 2.14e-5 relative, EDC 1.62e-6,
   HCl 1.10e-6 (Cl2, VC exact). The 1e-6 bar in the WO1 brief was the orchestrator's, not a registered rule. Rule the
   bar for `elemental_verification: VERIFIED` on EOS molar masses (for instance the IUPAC standard atomic weight
   intervals, or the EOS's own M with the check stated against it), or that these records say PENDING; state the
   number.
5. Findings, numbered, each with a default. Do not amend an ADR.
6. One commit on `wp/W3`, message `W3: row-5 panel registration (specifier, W3.1b)`, named paths only, trailers
   `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
   `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.

## Acceptance (the orchestrator judges on these)

`w3_panel_reference.py --check` passes; `w3_vcm_reference.py --check` still passes; each case has inputs, start,
budget, tolerances and outcome definitions written before any OpenFlowsheet run; every assertion has a number and a
tolerance; the measured-dataset item is registered or deferred with a named default; rulings 4 (a) and (b) each
with a number or an applicable text; F0 PASS.

## Report (at most 30 lines)

Each case in three lines (what makes it hard / where the boundary is); the dataset; assertion counts; `--check`; F0;
commit sha; WO rows with lanes; findings one line each.
