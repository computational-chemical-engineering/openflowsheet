# LINE07-F6-W5b2b (W2): X-form `{derived}` specifications (sheet C3, C5); `std.heater` T and quality modes

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context**: at the cap commit what is complete, write in `docs/F6_DECISIONS.md` where you stopped,
end. Items are ordered by priority; drop from the end, never from the acceptance runs. No push. Report 200 to 300
words. Read narrowly (`grep -n`, `sed -n`); read by function. Do not read whole test files; read the one you copy.

W5b2 (wp/X08 215c8ab6..8caaf801) built the dormant point's check-(5) row, `std.mixer` and `std.heater` in duty mode,
every case hand-assembled (`sheet_method.Sheet`, `certified`). This order builds sheet C3 (a `{derived: X, stream: S}`
specification on an `h_mass` connection compiles to the X-form row ṁ_S ĥ_S − Ḣ^XP(n_S, X_spec, P_S) = 0 through an
XP point at S's amounts) and C5 (at dormancy the specification row reading the dormant point is the row that leaves
for the label, reported `not_applicable(zero_flow)`), for X ∈ {T, β}, and the heater's T and quality modes on it.
`{derived}` targets are refused today in `units_v2/binding.py:157` with owner F6-WO5 (this package), so this order
changes the compiler and moves `compiler_sha256` (register it). **Known and not yours:** a dormant formed case grades
UNVERIFIED on check (8) (finding F6-W5b2-F1; an architect ruling is running on it: keep such tests strict xfail on
that finding, do not touch `verify/`); `{energy}` targets (F6-WO7); ŝ and v targets (not needed by F6S; refuse them
typed as now unless trivial); routed-outlet targets on `std.flash` (W5b-4).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head 8caaf801). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. One other agent (an architect,
advice only, writes no file in this worktree) may run. Edits: `units_v2/binding.py`, `units_v2/compile.py` and the
`units_v2/` module that builds point requests and forms (find it; log which), `std/heater.py`, the message catalogue
for `specification_degenerate` if it is not registered (grep `src/openflowsheet` first), registry/matrix/pinned sets
if a descriptor moves, `scripts/zero_flow_coverage.py` (the heater's spec sets), tests under `tests/f6/`.
`verify/`, `phase/`, legacy `models/` read only; `application/v2_compiled_run.py` only for `_start`.

## What is binding (read these lines only)

- `docs/derivations/F6-std-seed.md`: §3 C3, C4, C5, C6 (54-97), §4.5 (139-155), §4.10 (231-244).
- ADR 0065 D4 (grep `^\*\*D4`; Amendment 6 6-3), D7 (235-256), D8 (258-270), D16 (grep).
- `units_v2/binding.py` docstring 26-40, `_specification` (145-); `tests/f6/test_specifications.py` (the refusal test
  that pins `derived:<id>`; change its expectation, do not delete it).
- `docs/F6_DECISIONS.md` `## F6-W5b2` (DECISIONs -1..-7, finding F1, the heater's hand assembly).
- Patterns: `std/heater.py`, `tests/f6/test_std_heater.py`, `std/feed.py` (its TP point `feed`).

## Defaults (record each as DECISION F6-W5b2b-n)

- (i) The X-form row is compiled by the framework from the specification (not written by each unit); its XP point is
  registered like a unit point, with candidates the method's and no declared phase.
- (ii) `specification_degenerate(<spec>)` where (X, P) does not fix the state, decided at the point (a pure component
  with T_spec = T_sat(P)); typed, not a solver failure.
- (iii) C5: at a dormant inlet with a T or β specification, the X-form row is the one swapped for ĥ's label and is
  reported `not_applicable(zero_flow)`; `HTR-energy` stays and gives Q = 0.

## Task (one commit each, `F6-W5b2b: ...`)

1. `{derived: T | β, stream: S}` on an `h_mass` connection compiled to the X-form row (default (i)); the refusal test
   updated; ŝ, v still refused typed.
2. `specification_degenerate` (default (ii)).
3. Heater T and quality modes; F6S.A4 HTR-T, pure B with T_spec = 360 K refused, pure B with β = 0.25.
4. C5 (default (iii)) on the heater; E-F6-9's heater row with its spec sets (the §4.10 "or the X-form spec (C5)" part).

## Acceptance (judged on these alone)

- C1 (HTR-T): FEED-1 → T_spec = 350 K: β = 0.101 368 723 426 727 76, vapour amounts (0.201 537 429 847 853 78,
  0.078 098 253 651 684 78, 0.024 470 486 780 644 716) mol/s, ĥ_O = −220 690.498 689 768 45 J/kg, Q = 23 237.850 393
  069 45 W (R, S as §3; P on β). Say whether it ran through `run_v2_compiled` or was hand-assembled.
- C2: pure B (0, 1, 0) at 300 K, T_spec = 360 K: `specification_degenerate(<spec>)`; quality β = 0.25: ĥ_O =
  −163 149.999 999 999 97 J/kg (R).
- C3 (C5): dormant inlet in T mode and in quality mode: ĥ_O bitwise ĥ_I, Q = 0, the X-form row `not_applicable
  (zero_flow)`; the grade (expect UNVERIFIED by F6-W5b2-F1 only: say so if so).
- C4 (E-F6-9): the heater's counts per spec set, 0 failures; §4.10's heater row reproduced in full; a mutation (the
  spec row not swapped at dormancy) names its failure.
- C5: `compiler_sha256` move stated and registered; served digests stated, moves registered (`tests/test_t08_w2_
  surface_digest.py` `without_<pkg>` pattern); `git diff 8caaf801 -- src/openflowsheet/verify/ src/openflowsheet/phase/
  src/openflowsheet/models/` empty; F0 must not move.
- C6: `ruff check .`, `ruff format --check .`, `python scripts/coverage_matrix.py --check`, `pytest -q tests/f5
  tests/f6` clean first; then once the battery through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/
  run.sh x08-w5b2b <cmd>` (copy `~/.cache/line07/x08-w5b2.sh`; read run.sh's usage line): `tests/f4 tests/f5 tests/f6
  tests/test_f1_*.py tests/test_f2_*.py tests/test_f3_*.py tests/test_f8_*.py`, the surface suites
  (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`); `python scripts/slice_e2e.py`
  SUMMARY PASS 8/8; `scripts/registry_builtin.py`, `coverage_matrix.py`, `records_legacy_index.py --check`, the message
  catalogue's check, `scripts/doc_pages.py --check` clean; F0 `scripts/corpus_identity.py --check` PASS. Start it in
  the background, **wait for its notice and report the summary line**.

## Report (200 to 300 words)

Commits; C1 to C5 with the numbers; C6's GATE line and counts; DECISIONs and findings; tokens used. Next work order
(not yours): F6-W5b3 (`std.pump`, `std.compressor`).
