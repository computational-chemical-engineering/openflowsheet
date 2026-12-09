# LINE07-F5-WO2b-3a (F5-WO2, part b, order 3 of 5, first half): the delegated route

Build lane, `opus-engineer` (phase logic, the material model's exact path, compiler identity). **Do not spawn
sub-agents yourself.** Rules: `docs/LINE07_RULES.md` on main (read it first). **Hard budget 150k context**: read by
line range, never whole files (`material/model.py` is over 1200 lines, `phase/multiphase.py` over 1400). No push.
Report 200-300 words.

WO2b-3 is split (DECISION LINE07-F5-WO2b3-split): **3a** (this) builds the route and proves it (G5, G6, the R4 test);
**3b** (next, fresh agent) runs and logs the 17 cases, R6 (decanter on wilson), R9 (wall time) and the part-c grid.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, base **577b7944** (clean).
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. Scratch
`~/.cache/line07/f5-wo2b3a-scratch/`. Log: a new section `## F5-WO2b-3a` in the worktree's `docs/F5_DECISIONS.md`
(read `## F5-WO2b-1` and `## F5-WO2b-2` there first, lines about 1380-1500: the face's API, the opening hook,
DECISIONs F5-WO2b-1-1..4 and F5-WO2b-2-1..6).

## Authority

Design note on main `docs/derivations/F5-WO2b-design.md` (adopted): **5.2** (`provider_opening`), **5.3 last bullet**
(`flash()`, `delegated_flash`, the `native_flash` protocol), **5.4** (`MaterialModel`), lines 136-171; section 3
(constraints) and section 4 Q1 (lines 33-82). Gates: **section 7 G5, G6** (lines 223-227). Section 8 R3, R4.
Orchestrator rulings on main `docs/LINE07_DECISIONS.md` (last entries): **LINE07-F5-WO2b1-R4** (the split call; its
last sentence is this order's R4 test), LINE07-F5-WO2b2-tm. Not this order's: 5.5 (verifier, WO2b-4), 5.6 and the
matrix table (WO2b-5), the 17-case log, R6, R9, the grid (WO2b-3b).

## Facts

- Face and provider (WO2b-1): `methods/delegated_face.py` `DelegatedFace`, `DelegatedProvider`, `delegated_face()`.
  Opening hook (WO2b-2): `flash_face(..., opening=)` in `phase/multiphase.py`; with it, `warm` is refused
  (F5-WO2b-2-2) and TV/PBETA/TBETA are refused `construct_unavailable(flash_face:<form>:delegated, design-lane)`.
- `phase/flash.py`: `_tp_label` :86, `flash` :103 (the `isinstance(method, NativeProvider)` branch :133, the
  `flash:multicomponent` refusal :134), `native_flash` :170 (parameter typed `NativeProvider`).
- `material/model.py`: `self._faces` :319, opened-point paths :523-559, `_flash` :569 (the `NativeProvider` test
  :582), :629, :674, :798, :919, `_evaluate` :953 (dispatch :955). Unchanged by design: :1014, :1049, :1213 (declared-
  phase batch paths) and `entries_read` :1158.
- `compile/structure_v2.py` `COMPILER_MODULES` :84 holds `material/model.py` and the `phase/` modules but not
  `phase/flash.py`; `methods/delegated_face.py` joins it here, so `compiler_sha256` moves from **da69bdef** (register
  old -> new in the log; no test pins it; the surface suites must still pass, i.e. no served digest moves).
- Matrix at base: 33/55 VERIFIED, 22 misses, all composed rows refused `flash:multicomponent`. After this order the
  composed rows (wilson-ig-v2 11, pr-c1 feed, heater, mixer, sink, splitter, valve) reach a solve; they may end
  VERIFIED, FAILED (the C > 1 verifier has no delegated branch until WO2b-4) or refused. Either is fine here: **only
  the 33 base VERIFIED rows are gated** (byte-identical).
- G5 and R4 states: reuse the setups in `~/.cache/line07/f5-wo2b-design-scratch/measure.py` and
  `~/.cache/line07/f5-wo2b2-scratch/` (wilson 350 K, 1e5 Pa, z (0.3, 0.3, 0.4); pr-c1 240 K, 5e5 Pa, z_light 1e-5).

## Task (commits `F5-WO2b-3a: ...`)

1. `phase/flash.py`: `provider_opening(method, context)` per 5.2; `native_flash`'s parameter becomes a protocol
   (`face`, `keys`, `describe`, `describe_method`); `delegated_flash`; `flash()` routes a `ComposedProvider` with
   support > 1 to `delegated_flash(...)[0]` when `delegated_face` returns a face, else keeps today's refusal.
2. `material/model.py` per 5.4: `_face_provider(point)` (the `NativeProvider`, or one cached `DelegatedProvider` per
   composition) replaces the opened-point `isinstance(provider, NativeProvider)` tests at :536, :582, :629, :798,
   :919, :955; nothing else moves. `compile/structure_v2.py`: add `methods/delegated_face.py`.
3. Tests `tests/f5/test_delegated_route.py`: **G5** (wilson two_phase PH; pr-c1 two_phase PH: dT/d(inputs) and
   dn_p/d(inputs) against central differences of re-flashed points, 1e-6 relative; FD in the test only); **R4** per
   ruling LINE07-F5-WO2b1-R4 (wilson PH with one z_c = 0 flashes, implicit rows finite; the PS twin refused with a
   typed code, name it); `flash()` on iapws95 / coolprop-heos / cubic.pr-v1 unchanged (a bitwise pin at one state each).
4. Log DECISIONs (each isolated in its commit) and findings. Anything 5.2-5.4 leaves open that changes what Newton
   reads at a native or C = 1 point, or a G5 miss you can only close by changing the face, is a STOP with numbers.

Edit only `phase/flash.py`, `material/model.py`, `compile/structure_v2.py`, the new test file, the log. Any other
`src/` edit is a STOP.

## Acceptance (judged on these alone)

- **C1.** G5 both cases, worst relative error per derivative block in the log.
- **C2.** R4 test as stated.
- **C3.** G6: the 33 base VERIFIED rows' matrix log lines byte-identical base vs head (say how compared); `tests/f5`,
  `tests/f6`, E-F5 and `tests/test_f8_*` pass unchanged; `compiler_sha256` da69bdef -> new registered,
  `registry_sha256` 90b72525 unmoved; surface suites pass.
- **C4.** Battery: copy `~/.cache/line07/f5-wo2b2.sh` to `~/.cache/line07/f5-wo2b3a.sh` (GATE tag `f5-wo2b3a`, diff
  base 577b7944, src exclusions the three files above), run through
  `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh f5-wo2b3a bash ~/.cache/line07/f5-wo2b3a.sh` in
  the background, wait for the notice: GATE `matrix=1` allowed (the table is rewritten in WO2b-5), `verified_rows=0`,
  all else 0; pytest 0 failed; slice 8/8; F0 PASS. In the log: the head status of each of the 17 composed rows as the
  battery's matrix run reports it (one line each, no analysis; 3b does that).
- A miss is a STOP: commit what is complete, log where you stopped, report.

## Report (200 to 300 words)

Commits; C1-C4 with numbers; the 17 rows' status counts; DECISIONs, findings, STOPs; tokens used.
