# LINE07-CH07-MM: `material/model.py` (in-module), the cubic_pr comment, the `_early_union` retarget (opus-engineer)

Standing rules: `docs/LINE07_RULES.md` (read "Code health" and the git rules). Do not spawn sub-agents yourself. Do
not push.

## Task

Carry out work order MM of the CH07 split plan exactly as written: `docs/design/CH07-split-plan.md` on `wp/CH07`,
section 4.5 (the splits of `MaterialModel._evaluate_face`, `_evaluate_native`, `_evaluate_two_phase`, `state_point`,
`open_claimed`, `_incipient_rows`, `phase_outputs`, `entries_read`; `provider_face(provider)` stays in
`_evaluate_face` (PERF-VCM-3); direct callers of `self._flash` keep the call; the `methods/cubic_pr.py` comment edit,
comment only), section 2 (constraints, seams 2.4, hazards 2.5, performance 2.6), section 5 (sequence: src commits,
static trial, **identity commit (a) to (f), with (e) the registry re-pin**, docs commit; trailer `Codehealth-Debt:
<before> -> <after>`; the moved-pins constant is `CH07_MM_MOVED`), section 6 (gates). MM also carries
**CH07-M2-RULE-1**: `_early_union` and `_early_code` in `phase/multiphase.py` onto `_TCase` per 4.2 and DECISION
CH07-M2-1's proposal, with the one test helper `_attempt` in `tests/f5/test_fl1_early_union.py` retargeted; their
ceiling 6 is judged here. Read `docs/CH07_DECISIONS.md` first, from "## CH07-M1" to its end (M2's identity commit
CH07-M2-PIN is the pattern; PC's and VC's DECISIONs show the accepted helper forms). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/ch07`, branch `wp/CH07`, **WO base `5b682d2b`** (the
orchestrator's VC judgment; M1, M1FIX, M2, PC, VC in).

## Facts established

- Module set: `material/model.py` debt 184.3 (plan; confirm with `codehealth scan` first and report the measured
  value), plus `_early_union` 7.0 and `_early_code` 6.0 in multiphase.py. arch 102 violations, 1 cycle, 11 edges; F0
  PASS M1..M9; patch_noop 1 flag `tests/test_f8_platform_refs.py:245`. `COMPILER_SHA256_PIN` 30270884 (in
  `tests/f6/test_structure_v2.py`, the value MM's identity commit replaces, if `model.py` is a compiler module; if the
  pin does not move, say so and why). `registry_sha256` moves only at MM (G10).
- Quiet standing sets (BASELINE CH07-WO0-QUIET): G3a 4628 passed 0 failed; G3b 309 passed 0 failed. Any failing id is
  new. G3a/G3b/G5 commands in `~/.cache/line07/ch07/quiet_chain.sh`. G5 / G12 (a): the PERF count pilot at the MM
  head against `~/.cache/line07/ch07/vc-counts` (VC's head; src identical to the WO base) with `--moved
  certificate_sha256,certificate_canonical_sha256,bundle_certificate_sha256,structural_sha256`, clean tree, quiet
  host, `flags` unmasked: must print `PASS counts`. G12 (b): only `/model_version` differs in F1 cold's certificate and
  state documents. G2 (full gate) is not part of MM (plan section 5: G2 for PC, VC, VR).
- G1 reading (CH07-M1-RULE-2): judged on the static checks other than `config`; static config
  `~/.cache/line07/ch07/static-MM.toml` (copy static-VC.toml, base `5b682d2b`). Any other failing check is a miss.
- Bitwise (as M1, PC, VC): record the results (or exception type and text) of the eight 4.5 methods, `state_point`'s
  public calls, and `_t_early`'s results (the caller of `_early_union`, whose signature changes), serial at base and
  head over tests/f4 f5 f6 w3 x08 x09 prisma and `tests/test_perf3_verifier_bookkeeping.py`; report calls compared and
  differing (must be 0).
- **Host sharing and waiting:** the orchestrator may run a generator sweep or a short check on another worktree
  (2 cores). Run G3a, G3b and G5 one at a time; before each, check `pgrep -af 'pytest|benchmarks.perf'`. If one runs,
  wait with a Monitor until-loop on its process id (`kill -0 <pid>`), never on `pgrep -f <pattern>` (FINDING
  LINE07-WAITLOOP). Long runs: `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh <name> ...` with
  `run_in_background`; **set `LINE07_CORES` to the run's worker count** (8 for G3a, 1 for serial runs; run.sh refuses
  without it and sets `TMPDIR` on home). Every pytest run passes
  `--basetemp=/home/eajfpeters/.cache/line07/pt/<run name>` (FINDING LINE07-TMP-INODES). Never edit a script while a
  job runs it.
- Anti-gaming (DECISION LINE07-CH-GAMING-1): (a') rises outside the module set <= 0.2 x the module set's fall; (a'')
  report the `shape (touched, python)` line; the module-set cognitive total must not rise; `[diff] strict = true`: no
  allow suppressions, no ignore markers, no `.codehealth/*` edits; no `# fmt: skip` line packing to meet an NLOC
  limit (CH07-M2-NOTE-1).
- Downstream: the second capability-contract trial (GAP-1, `docs/derivations/F6GAP-rulings.md` on `wp/F6GAP`) builds
  on `material/model.py` after MM. Do not implement anything of it; keep `state_point`'s signature and its refusal
  codes exactly.

## Acceptance (judged on these alone; a miss is a miss)

G1, G3a, G3b, G4, G5, G6 (module set <= 60, the ceilings of 4.5, `_early_union` and `_early_code` <= 6, every new
helper <= 6, no brain function in the module set, DIFF PASS, every pre-existing file outside the module set
unchanged except the named pins, the retargeted test helper and the cubic_pr comment), G7 (whole-tree `ruff check .`,
`ruff format --check .`, mypy), G8, G9 (no new import edge), G10 (after the re-pin), G12 with the identity commit of
section 5 ((a) to (f)); (a'), (a''); bitwise 0 differing. Thread pins (`OPENBLAS/OMP/MKL_NUM_THREADS=1`) and
`PYTHONPATH=src` on every local run; tools by absolute path from the main checkout as section 6 lists.

## STOP (commit what is complete, write the stop in `docs/CH07_DECISIONS.md`, report)

Any differing leaf other than `/model_version` in G12 (b); any count difference in G5 other than a load flag caused by
a concurrent suite (then re-run once on a quiet host); a bitwise difference; a new failing id in G3a/G3b; a needed edit
outside `material/model.py`, `phase/multiphase.py` (`_early_union`, `_early_code` only), the cubic_pr comment, the
pins the identity commit names and tests that patch or call a moved name (each listed in a DECISION); a reading of 4.5
the plan does not settle that would change numerics, a refusal code, an output order or a digest; a seam of 2.4 whose
signature or call form would change. At about 150k context: commit, write the stop point, end.

## Report (200-300 words)

Commits; module-set debt before -> after and each 4.5 function's debt, plus `_early_union`/`_early_code`; `debt flow`
and `shape` lines; G1 exit and checks; G3a/G3b counts; G4, G5, G8, G9, G10 lines; bitwise calls compared and
differing; G12 (a) line and (b) result; the new `COMPILER_SHA256_PIN` and registry pin, 8 chars each; any DECISION or
STOP; context used.
