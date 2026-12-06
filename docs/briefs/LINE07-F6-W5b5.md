# LINE07-F6-W5b5 (W2): Q1.A9 (c) on `std.flash`; E-F6-7 assembled

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context**: at the cap commit what is complete, write in `docs/F6_DECISIONS.md` where you stopped,
end. Items are ordered by priority; drop from the end, never from the acceptance runs. No push. Report 200 to 300
words. Read narrowly (`grep -n`, `sed -n`); read by function. Do not read whole test files; read the one you copy.

Q1.A9 (c) (`docs/roadmap/foundation-rulings.md` 189-194): "A fixed-(T, P) flash opened single-phase with a two-phase
root: the restart's vapour ĥ bitwise its opening flash's. Each: no state-point evaluation with a label input
(instrumented count 0), no domain refusal, root `SAME` (`same_root`) as a cold start." It was never measured: W4b3d
had no v2 unit with a `phase_inactive` form and a `phase_outlet` kind; `std.flash` (W5b-4a/4a2, CERT-2 in W5b-4b) is
the first. W4b3c's note (`docs/F6_DECISIONS.md` 1285-1286) expects the released vapour port's amounts to lag at the
restart opening (ṁ = +0.0), as in ESCALATION F6-W4b3c-Q1 (parked for the design lane, DECISION LINE07-W4b3c-park:
a warm start from a dormant root is singular, the released port's ĥ column empty). **This order measures (c) and
assembles E-F6-7; it does not design around Q1.**

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head e961d4d1). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. No other agent runs. At e961d4d1:
battery GATE all 0 (4819 passed, 28 skipped, 14 xfailed; slice 8/8; F0 9/9), `compiler_sha256` 51efffd4.
Edits: `units_v2/reactivation.py` (default (ii) only), tests under `tests/f6/`. `application/v2_compiled_run.py` only
if the route cannot express the case and a test hook is the smallest change (say why). Read only: `verify/`,
`phase/`, `material/`, `methods/`, `models/`, `std/`, `units_v2/` other than `reactivation.py`.

## What is binding (read these lines only)

- ADR 0065 D8 (`docs/adr/0065-F6-unit-model-framework.md` 258-270), D9 (272-284), E-F6-7 (500).
- `docs/roadmap/foundation-rulings.md`: Q1.R6 (52-58), Q1.A9 (189-194).
- `docs/F6_DECISIONS.md` on wp/X08: the W4b3b ruling (1128-1225; the Lemma at about 1160-1168 says a `phase_outlet`
  seed reads the restart opening's flash point); `## F6-W4b3c` "Not done" and the `phase_outlet` note (1280-1290);
  `## F6-W4b3d` C5 (1368-1371); `## F6-W5b4a2` (1849-1901: the subcooled and dormant drums, the T case by hand).
- Code: `units_v2/reactivation.py` 311-315 (`phase_outlet`: `_enthalpy(outputs, chosen, layout, amounts)` with the
  **port's** amounts); `phase/contract.py` `reopen` (263) and `_reopen` (716); `tests/f6/test_reactivation.py`
  (the W4b3c strict xfails at 170-295, named on Q1 and open item 4); `tests/f6/test_std_flash*.py` (the cases to copy).

## Defaults (record each as DECISION F6-W5b5-n)

- (i) The case. Q1.A9's header names water at 300 K, 101 325 Pa; a pure-water fixed-(T, P) flash is not two-phase
  off saturation, and a one-component support grades `unsupported` (F6-W5b2b-F4, parked). Use the sheet method at
  C = 3 (FEED-1 composition): the root a two-phase FLS-1 T case (W5b-4a2 C2 T), the warm start from a converged
  subcooled-drum root (vapour port dormant, its ĥ labelled), the T specification then moved to FLS-1's two-phase T.
  Through the route if it expresses a T specification at C = 3, else hand-assembled (W5b-4a2's pattern); say which.
- (ii) The seed. D8 and Q1.R6 (1) say a phase outlet takes "its routed phase's ĥ from the opening flash": a property
  of the point's assigned phases (their own n_p, h_p), not of the port's amounts. If `_enthalpy` at 311-315 divides
  by the port's lagging ṁ and refuses as not finite, compute the seed from the point's assigned-phase amounts
  (Σ n_p h_p / Σ M n_p, summed from +0.0 in assignment order, the CERT-2 convention) in `reactivation.py` alone; it
  must leave every existing test and byte as it is (state it). If the point gives no per-phase amounts for the
  assigned slots (finding F6-W5b4b-F1's per-slot gap), stop on this item and record it.
- (iii) The solve. If, with the seed in place, the restart opening is singular or does not reach `same_root` (the
  lag of Q1), record the numbers under ESCALATION F6-W4b3c-Q1 (rank, the empty column, attempts) and keep that
  assertion strict xfail naming Q1. Do not change the contract, the warm-start amounts, or the residual.

## Task (one commit each, `F6-W5b5: ...`)

1. Q1.A9 (c) built and measured (defaults (i)-(iii)): the restart's vapour ĥ against an independent evaluation of the
   opening flash point (bitwise), `LABEL_INPUTS.count` by call site, refusals, attempts, `same_root` vs a cold start.
2. The mutation control for (c): the vapour port keeps its label at the restart (no re-seed); the run counts ≥ 1 or
   is refused, named (report which; if it is `LINEAR_SOLVE_FAILED` rather than a domain refusal, mark it as W4b3c's
   open item 4 did, strict xfail with that reason).
3. E-F6-7 assembled: one table in `docs/F6_DECISIONS.md` `## F6-W5b5` mapping (a), (b), (c) and the mutation
   control to the test ids that prove each, with status (passing; strict xfail and the finding or escalation it
   names). No duplicate tests: reference (a)'s existing ones (splitter, probe).

## Acceptance (judged on these alone)

- C1 Q1.A9 (c): the outcome with numbers: vapour ĥ |d| (bitwise or not), count 0 per call site, no domain refusal,
  `same_root`; or the part that fails recorded under Q1 with rank and the empty column (default (iii)).
- C2 the mutation control's outcome, named.
- C3 the E-F6-7 table; E-F6-7 stated as met, or not met with the parked items that block it.
- C4 `git diff e961d4d1 -- src/openflowsheet/{verify,phase,material,methods,models,std}/` empty and `units_v2/`
  limited to `reactivation.py`; `compiler_sha256` 51efffd4 (state it); no served digest or registry move;
  `tests/f6/test_reactivation*.py`, `test_std_flash*.py`, `test_std_splitter.py`, `test_v2_certificate_routing.py`,
  `test_zero_flow_coverage.py`, `test_fb04_verified.py` pass with strict xfails named (counts before and after).
- C5 `ruff check .` and `ruff format --check .` clean before the battery; then once, at the end: copy
  `~/.cache/line07/x08-w5b4b.sh` to `~/.cache/line07/x08-w5b5.sh` (GATE tag `f6-w5b5`, diff base e961d4d1, the
  read-only list of C4) and run it through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-w5b5
  <cmd>` in the background; wait for its notice; report the GATE line, pytest counts, slice SUMMARY. Start it with at
  least 40k context left (about 65 min).

## Report (200 to 300 words)

Commits; C1-C5 with numbers; DECISIONs and findings; tokens used. Next (not yours): F6-W5b6 (E-F6-4, E-F6-13, E-F6-9
on §4.10 in full).
