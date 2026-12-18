# LINE07-W3-WO2: `std.conversion_reactor` (W3 registration §2.1, §14 row 2)

Build lane, `opus-engineer` (unit model from design-approved equations; a `reviewer` pass follows at W3's end).
**Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it
first). No push. **Never use `git stash`.** Budget about 150k context; at the cap commit what is complete, write where
you stopped in `docs/W3_DECISIONS.md`, and end. Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5
<noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to
300 words. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n`. Long runs: log to a file, read the summary; run
each long suite in the foreground of one command with a timeout.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head **10fc6c3b** (main merged
in by W3-MM/MM2; all suites green there except A2, fixed at 4f10d6e7). Do not merge main yourself.

## Task

Build `std.conversion_reactor` exactly as `docs/derivations/W3-seider-vcm-registration.md` §2.1 states it (ports,
parameters, owned extent ξ, rows `rx_extent`, `mole[<c>]`, `rx_p`, `rx_t`, `rx_energy`; admissibility n_O,c >= 0 with
exact zeros at X = 1 and a stoichiometric co-reactant; zero-flow form D7 as `std.heater` does; the
`reaction_heat_datum(<c>)` notice when a component with ν_c != 0 has no formation enthalpy on the method's convention).
Read §0, §2 (the table :48-76, R-100 and F-100 rows), §2.1, §3, §6, §7 (VCM.A1, A14), §11 (F2), §14.

Follow the std-seed pattern: `docs/derivations/F6-std-seed.md` §4 and the nearest sibling `src/openflowsheet/std/heater.py`
(T mode, zero-flow swap) and its manifest, coverage-bases, matrix rows and digest registration (`without_<pkg>`), as
§14 row 2's file column names. The coverage declaration is normative in X10G's registration §5.1 (on branch
wp/X10G; read with `git show wp/X10G:docs/derivations/X10G-registration.md`, lines 155-165): `requires:
[[conn:mat-v1]]`, `coverage.feed: vapour`, `coverage.min_components: 2`.

Tests (new file under `tests/w3/`): the rows at R-100's and F-100's registered inlets (values from
`benchmarks/w3/reference.json`, read as `tests/w3/test_w3_flash_totality.py` reads it; VCM.A1's cells for streams 3 and 7 at the 2.016e-7 mol/s tolerance, with the exact
zeros exactly 0.0), the A14 notice, the zero-flow form, admissibility refusal of a negative outlet amount, and the
E-F6-4 mutation controls for the new unit (delete one bases entry; make one refusal untyped) and E-F6-9's generated
zero-flow coverage including it.

**STOP** (do not choose) on: an equation in §2.1 that cannot be written as stated, a method on which the energy basis
rule is ambiguous, or any F0 move (§14: none may move F0).

## Acceptance (judged on this alone)

The new tests pass; E-F6-4 and E-F6-9 tests pass with the unit included; `tests/w3` no new failures against 10fc6c3b
(report both counts); `tests/f6` no new failures; F0 `python scripts/corpus_identity.py --check` PASS; the LINE07
surface suites; `tests/test_f1_builtin_identity.py` and `scripts/registry_builtin.py --check` (a registry pin move is
a registered re-pin under the pre-1.0 policy, logged); ruff and mypy on touched files clean. DECISION W3-WO2-<n>
entries in `docs/W3_DECISIONS.md`. Report the head SHA and the counts.
