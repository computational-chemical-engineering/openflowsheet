# LINE07-X08-design-round3: the rulings X08-WO3 waits on (X08-WO2-F2 defects 1 and 2; X08-R11-Q1)

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first). You
write no production code. Output: one ruling note `docs/derivations/F6-X08-round3-rulings.md`, committed **on `main`
only** in `/home/eajfpeters/Code/OpenFlowsheet` (stage that one path; message `LINE07: X08 design round 3 rulings`).
Read the code read-only at `wp/X08` 876a0877 (`git -C /home/eajfpeters/Code/OpenFlowsheet show 876a0877:<path>`, or
the worktree `.claude/worktrees/x08`, where an engineer (X08-WO2b) is working now: never write there, and expect its
files under `std/`, `application/v2_compiled_run.py`, `scripts/` and `tests/` to be moving). You may run probes in a
detached worktree of your own under `~/.cache/line07/x08-round3/` (remove it at the end). Report 300 words. Hard budget
about 200k context; read by line range.

Precedent for form and tone: `docs/derivations/F6-X08-round2-rulings.md` on main. The build lane does not resolve a
scientific ambiguity by choosing. Rule on each item; draft exact ADR replacement text where one is needed (it rides on
the ADR 0064/0065 acceptance card); where an item needs the `specifier`, say so and stop on that item.

## Why now

X08-WO2 built `std.decanter` (X08 registration `docs/derivations/X08-decanter-registration.md` §4). Through the route
the registered case converges with the right routing, T_drum and amounts (worst 1.38e-15 relative), but the certificate
fails on `stream_point.H`: the verifier's fresh PH point on the heavy (aqueous, saturated, x_H 2.25e-18) outlet never
settles. X08-WO3 (the case VERIFIED, replayed from the wheel; X08.A22-A25) cannot pass until this is ruled.

## The items

1. **X08-WO2-F2, defect 1** (`phase/multiphase.py:323-367` `_rachford_rice`). The build-lane diagnosis
   `docs/design/X08-WO2-F2-diagnosis.md` (main; one screen; read it whole) finds two local faults: the `lstsq` with
   rcond 1e-14 on an RR Hessian spanning > 25 decades drops the bulk slot's direction, and the absolute step stop
   1e-16·Σz ends Newton while a trace slot is still climbing. Proposed (i) Jacobi scaling, (ii) a per-slot relative
   stop. Measured with both: F0 PASS; tests/f5, f6, t03_phase 724 passed, 2 failed (both pre-existing, stale matrix
   table); settles PH for n_H >= 1e-10. Rule: is (i)+(ii) the right repair (an argument that it changes no converged
   solution, only round-off of SS iterates), what the acceptance is for "digits may move" (bitwise on which corpus,
   which moves are admissible and how recorded), and the falsifiers (the note's RR operands and expected β).
2. **X08-WO2-F2, defect 2** (ADR 0064 D1, τ_β). For a true incipient amount in (0, τ_β Σn] the stability witness
   (accepted on tm* < -τ_tm alone, `phase/stability.py:351`) and τ_β's removal (`multiphase.py:456`, `638`)
   contradict each other: stage, remove, re-stage. The diagnosis proposes (iii): a witness whose staged slot τ_β
   removes on the same set closes the attempt one-phase "stable within τ_β", with a record. Note the diagnosis's other
   fact: every one of the 16 stability calls runs at **T = 200 K**, the PH bisection's lower T bound (`_bracketed`
   evaluates `at(lo)` first, `multiphase.py:1297`), 135 K from the solution, where the outlet is supersaturated by a
   factor 8e22; at 335.168 K the same trial gives tm* = -3.09e-14 (stable). So also rule whether a PH point may be
   refused because a TP flash at a bracket end it does not need fails to settle, i.e. whether the fault is (iii)'s
   policy, the bracket's evaluation order, or both. Give the falsifier each choice must meet (the note's repro settles
   as one FLUID near 335.168 K, or as named otherwise).
3. **ESCALATION X08-R11-Q1** (`docs/LINE07_DECISIONS.md` on main, entry `LINE07-X08-R11-split`, line 2218; round-2
   ruling 2 at `docs/derivations/F6-X08-round2-rulings.md` lines 89-117; WIP pre-check
   `~/.cache/line07/x08-r11-scratch/precheck-wip.patch`). (a) The coverage domain pre-check selected parameters by
   quantity kind and so judged `pressure_drop` (a difference, declared `quantity_kind: pressure`) against absolute P
   domains: 8 false violations. (b) Ruling 2's "one p_spec per block inside every admitted method's domain" is
   infeasible once wilson-ig-v2 constructs (P domain [3e4, 2e5] vs coolprop's 5e5 Pa feed). Rule (a) and (b); say
   whether held ADR text 7-8/7-11 changes.

## Output format

Per item: the ruling in one sentence; the argument (at most 12 lines); the build consequence as a work-order sketch
(files, acceptance with numbers, Opus or Sonnet, reviewer yes/no); ADR replacement text quoted exactly with its
section; `specifier needed` where it is. Then the order of the resulting work orders relative to X08-WO3 and F5-WO2.
End with a table: item, ruling, WO, blocks which exit, ADR text yes/no. At most about 200 lines.
