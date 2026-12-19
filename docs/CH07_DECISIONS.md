# CH07 decisions (append-only)

Package: CH07, the 0.7 code-health paydown (card `ofs-line07-codehealth`, answer A, VERIFIED 2026-12-17;
`docs/LINE07_DECISIONS.md` 2026-12-17 08:12Z). Design note: `docs/design/CH07-split-plan.md`. Format: DECISION id:
question -> choice. Alternative. Reversible by. Grep this file; do not read it whole.

## Architect (CH07-A, 2026-12-19, measured at wp/CH07 9abd491c)

- **DECISION CH07-D1** Gate mode: which `codehealth gate` mode judges a CH07 step? -> `refactor` mode only, no
  `.codehealth/restructure/` or `interface/` plans (the brief forbids touching `.codehealth/*`). Consequence: no public
  name (no leading underscore) moves, changes signature or disappears; a new module holds only private module-level
  names; code moves to a new module only when it has no runtime reference to a name that stays behind (else a cycle).
  Alternative: restructure mode with orchestrator-committed plans (as S19), which would also allow moving
  `V2RunRefusedError`, `TearSeed`, `carried_index`, multiphase's `Slot`/`TAU_BETA` and phase_check's public constants
  into lower modules and so split `v2_compiled_run.py`, `v2_certificate.py` and `model.py` by file as well.
  Reversible by: a later package commits restructure plans and moves code; nothing in CH07 blocks that.
- **DECISION CH07-D2** New modules: which files does CH07 create? -> exactly three, each a verbatim move of a
  self-contained private group: `phase/rachford_rice.py` (multiphase's Rachford-Rice group), `phase/pure_saturation.py`
  (multiphase's X09 saturation kernel), `verify/phase_check_reads.py` (phase_check's eight leaf helpers). Every other
  restructuring is in-module. Alternative: in-module only (multiphase keeps the `huge_file` smell; phase_check, at 984
  NLOC, crosses the 1000-NLOC `large_file` threshold during extraction, which fails the gate and `codehealth diff`).
  Reversible by: moving the groups back (verbatim) in one commit per module.
- **DECISION CH07-D3** Work-order split: five modules, one Opus WO each? -> six WOs: `phase/multiphase.py` is split
  into M1 (fixed-set kernel) and M2 (set logic and spec flashes): 2687 lines, 560.9 debt and about 1500 lines of
  functions to restructure do not fit 150k context. Riders: `phase/contract.py` with VR (`v2_compiled_run.py`, its
  only src caller of `contract.solve`, same tests); the `methods/cubic_pr.py:240-242` comment with MM (as
  PERF-VCM-RV-N2 names). Alternative: contract.py with PC; cubic_pr with M1. Reversible by: re-assigning in the briefs
  before the WO starts.
- **DECISION CH07-D4** Order: -> WO-0 (baseline, tooling), M1, PC, M2, VC, MM, VR, then one reviewer. Hashed WOs (M1,
  M2, MM: their files are in `COMPILER_MODULES`) run strictly in sequence because each re-pins the same identity
  files; M2 needs M1's file. PC, VC and VR are independent and may each run beside one hashed WO, in pairs (M1 with
  PC, M2 with VC, MM with VR), when no other critical-path agent needs a slot. Alternative: strictly sequential.
  Reversible by: running the list sequentially (the default whenever a slot is short).
- **DECISION CH07-D5** Acceptance procedure: how is each WO judged? -> (a) a static-only trial gate (the WO base's
  `.codehealth/config.toml` with every `[[gate.tier]]` removed, passed with `--config`; exit 3 is a pass) over the WO's
  src-only commits, for every WO; (b) the full refactor gate where its tiers apply (PC, VC, VR: no compiler pin
  moves; for PC at its last src commit, before the test retarget); (c) the CH07 suite, F0, the PERF count comparison
  and the identity evidence at the WO head. Alternative: the full gate for every WO; impossible for M1, M2 and MM,
  whose src change moves `COMPILER_SHA256_PIN` and the PERF certificate pins (tests the gate forbids a step to edit).
  Reversible by: dropping (a) for WOs that pass (b).
- **DECISION CH07-D6** Identity evidence of a hashed WO: -> the PERF-VCM-PIN-1 procedure (count pilot at base and
  head, F1 certificate and state documents differing in `/model_version` alone, re-pin `COMPILER_SHA256_PIN` and a
  new `CH07_<WO>_MOVED` table first in `CERTIFICATE_MOVED`), with the count files compared after masking the
  frame-provenance fields `via`, `caller` and the `model` label suffix, which a restructure moves by design (line
  numbers and function names of callers). Alternative: `benchmarks.perf.run --compare-counts` unmasked; it fails on any
  shifted line. Reversible by: comparing unmasked and reading the differences by hand.
- **DECISION CH07-D7** Debt metric: what does "debt over the module falls and no other file rises" mean when code
  moves to a new module? -> the module set (the module plus the new modules split off it) is the unit;
  `codehealth diff --base <WO base> --head HEAD` must PASS (no rise over touched files, no new file smell, no new brain
  function, no new cycle edge); every pre-existing file other than the module set keeps its debt. Targets per module
  set are in the note, section 6. Alternative: per file, which would count a verbatim move as a rise. Reversible by:
  reporting per file.
- **DECISION CH07-D8** W3's rises outside the five modules (`phase/flash.py::flash` +2, `units_v2/compile.py::_derived`
  +1, part of R-6's +27.9) -> not edited in CH07; the rest of R-3, R-4, R-6 and X09's +47.0 sit in functions CH07
  restructures and are paid there. Alternative: add the two files (two more hashed edits, no further debt of note).
  Reversible by: a later code-health item.
- **DECISION CH07-D9** Speed: how is "restructuring never slows the solver" checked? -> by design rules on every WO
  (extract at loop level, no per-iteration allocation, no recomputation; the PERF evaluation counts must stay equal)
  and one PERF timing pilot at the end of CH07 (CH07 base against CH07 head, quiet slot under LINE07 rules), pass when
  no fixture's median wall rises by more than 3 %. Alternative: a timing run per WO (six quiet slots). Reversible by:
  adding per-WO timing to a WO brief.
- **DECISION CH07-D10** Shared Newton/sensitivity layout: `_newton` and `implicit_rows` build the same unknown layout
  and the same local blocks; CH07-M1 builds both from one `_layout` and one `_local_block` (residual and Jacobian
  paths describe the same function; CLAUDE.md scientific conduct). The shared `_local_block` computes the
  normalisation `x` only for a non-incipient slot (`implicit_rows`'s form), so `_newton` stops evaluating an unused
  `x` for the incipient slot: no value changes, and no exception can (numpy's default errstate warns, never raises,
  and no enclosing `np.errstate(... = "raise")` exists). Alternative: `_newton`'s form (compute `x` for every slot);
  equally harmless. Reversible by: one line in `_local_block`.
