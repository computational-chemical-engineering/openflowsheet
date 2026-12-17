# LINE07-W3-R1: W3 design round 1 (architect)

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first). You
write no production code. Budget about 200k context: read by `grep -n` and `sed -n` ranges. Report 200-300 words;
the rulings go in the file below.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head 59c1747d. Commit only your
note (prefix `W3-R1:`, named path, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`). Do not push. Runs (probes) with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`, logs under `~/.cache/line07/`.

## Context

W3 is the 0.7 line's Seider vinyl-chloride case (`docs/derivations/W3-seider-vcm-registration.md`, WO table §14)
plus a row-5 hard-case panel (`docs/derivations/W3-row5-panel.md`: PB phase boundary §3, HR hard recycle §4,
assertions §6, WOs §9). Done: WO1 records, WO4 declared tear seeds (`docs/derivations/W3-cycle-start.md`), WO5
`cubic.pr-v1` selectable, WO8 PB case, WO9 HR case, WO10, WO13 (route runs `{derived}` targets). Waiting: WO2, WO3
(reactor, separator; Opus), WO6 (the full case; its step 1 is the Q7 probe, cycle-start §6), WO7, WO11, WO12. The
panel did its job: it found the defects below. Each finding is in `docs/W3_DECISIONS.md` at the line given, with its
measured numbers and the engineer's default; read the entry, not the whole file.

## The questions (one ruling each)

| # | Finding | Line | Question |
| --- | --- | --- | --- |
| 1 | W3-WO13-F2 (+ W3-WO9-F2) | 347, 201 | HR ends `BOUND_BLOCKED` at 0 iterations at every φ: hint-omitted amounts `h5~n[VC]`, `n[HCl]` sit on their lower bound 0 with a negative first Newton direction. Is this the start rule (omitted = `+0.0`, cycle-start W4-D1), the bound policy (an active bound at x0 under F6-compiled-v1's globalization), or the registered seed? Note: panel §4 calls a miss "with all units built" a Q7 result, but a 0-iteration stop is not a convergence measurement. Rule what the route should do, and whether the HR registration changes. |
| 2 | W3-WO8-F3 | 253 | PB-B hint `BOUND_BLOCKED` at iteration 1 (`amount:D#drum:FLUID` 0.1201): same mechanism as 1 or different? |
| 3 | W3-WO8-F4, W3-WO13-F3 | 257, 352 | PB-D hint refused `root_absent` at T = 380.0 K (the PH bisection's midpoint over [240, 800] K, not a default; the 379.64 K of F3 unexplained). Should an opening at a hinted TP inlet bisect PH at all, and is `root_absent` there the right typed outcome or a start defect? |
| 4 | W3-WO8-F2 | 247 | PB-D prop (1253 τ_tm below the boundary) stagnates after 23 iterations in one FLUID, no restart, class numerical; the panel predicted wrong regime (screen tm* < −τ_tm, restart LIQUID -> two-phase). Why does the screen not fire, and what should? |
| 5 | W3-WO8-F1 (panel F5, Q3) | 242 | PB-C VERIFIED with tm_min 4.5e-11 < τ_tm and no `near_threshold` anywhere at C > 1 (silent ambiguity). Where does the C > 1 carrier go (`phase/stability.py:125` sets it at C = 1)? |
| 6 | W3-WO8-F5 | 261 | X08-WO4's class map reads every converged one-phase C > 1 run as `ambiguous` via `indicator_untracked(D#drum, FLUID.2)`. Is the map or the note wrong? |
| 7 | W3-WO5-F1 | 145 | `std.pump` refused `non-finite Jacobian entry`: PH inlet point outputs S, and `cubic.pr-v1`'s ideal-mixing entropy has ds/dn_j = +inf at x_j = 0; stream 4 has four exact zeros. Blocks WO6's P-100 (and any machine reading S at an exact zero). Rule the fix (S row at x_j = 0, component dormancy in the machine's point, or other) and its identity impact. |
| 8 | W3-WO13-F1 | 321 | A `CompileRefusedError` after admission still reaches the caller untyped; two existing tests pin that. Type it or not? |
| 9 | W3-WO5-1, W3-WO5-F2, W3-WO5-F3, W3-WO4-F1 | 111, 155, 159, 75 | Profile `w3` provenance class (fixes record SHAs); β reading when every PR phase is FLUID (WO6's A13 vf against the book); records file not packaged (WO7 replay from the wheel); W3-WO4-F1. Accept the engineers' defaults or rule otherwise; one line each. |

Rules for rulings: an item that changes numerics of an existing VERIFIED run, identity (record SHAs, served digests,
F0) or a frozen interface says so and names its evidence. Use a cheap probe (a script under 200 lines, log in a file)
where a fact decides a ruling; say "inferred" where you did not run it. Already tried and rejected: the 380 K is not a
T default (W3-WO13-F3, step 5); loosening tolerances or re-registering classes to fit a run is not on the table.

## Deliverable

`docs/derivations/W3-round1-rulings.md`: per item the ruling, the reason, the evidence (probe log or `file:line`),
the identity impact; then a work-order table (id `W3-R1-<n>`, files, acceptance check with numbers, lane Opus or
Sonnet, order), each WO small enough for one engineer at about 150k context. Mark which WOs must precede WO2/WO3/WO6
and which may batch later. Items whose ruling is a value judgment for the user: give the options with action text
and your default.

## Report (200-300 words)

The rulings in one line each, the WO table's ids and order, the commit sha, and anything for the user.
