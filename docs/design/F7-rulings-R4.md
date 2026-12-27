# F7 rulings R4: the scales of the index guard; the members of a checkpoint

2026-12-26, design lane, order LINE08-F7-R4, at `wp/F7` 1d1617edb. Authority: this file decides DECISION F7-FIX-C-8, FINDING F7-FIX-C-9,
DECISIONS F7-FIX-C-3 and -4 and FINDING F7-FIX-C-2 of `docs/F7_DECISIONS.md`. Register: R-1355, R-1356. It changes no signed text of ADR 0066
(section 5). No step's solve changes its scaling: no trajectory moves by a bit, except the *end* of a run with checkpoints and a closed outlet (2.1).

## 1. The index guard (R-1355)

**Ruling.** Two questions, two scalings.

| Question | Block | Limit | Where |
|---|---|---|---|
| Is the block singular? Refusal `dae_index_unsupported(<rows>)` | the algebraic block in **its own scales** (1.1) | estimate absent or < `SINGULAR` = 1e-15 | t0 and after every held solve, the same function |
| Are its variables hardly determined? Notice `dae_index_near_singular` | the block in the fixed scales, as now | < `TAU_ILL` = 1e-8, band as now | the same |
| Is a steady start determined? `initial_state_undetermined` | F in the fixed scales, as now | < `TAU_ILL` | `check_steady_start`, unchanged |

So `check_restart` becomes `check_algebraic` with its notice; its rule "only an exactly singular block" goes. F7-FIX-C-1 and -7 stay (what is judged after
a failed solve; a deficient block ends the run only when no group follows). The proposal of the brief, largest entries, is **rejected** (1.3).

### 1.1 The block's own scales

B is the algebraic block in the fixed scales, n rows, stored zeros dropped, c_ij = -ln|B_ij|.

1. A perfect matching j -> m(j) on the nonzero entries with the largest product of |B_m(j)j|, that is the smallest sum of c (`scipy.sparse.csgraph.
   min_weight_full_bipartite_matching` on c - min c + 1, since a weight 0 is no entry there). None exists: the block is singular, no estimate.
2. u = 0; repeat u_i <- min(u_i, min_j (u_m(j) + c_ij - c_m(j)j)) until nothing falls by more than 1e-9, at most n passes. v_j = c_m(j)j - u_m(j).
   These are the duals of the matching: u_i + v_j <= c_ij, with equality on the matching.
3. Entry (i, j) times 2^(round(u_i / ln 2) + round(v_j / ln 2)), the sum of exponents applied at once (`np.ldexp`).

**Amendment (the orchestrator's check, 2026-12-26): the weights are c_ij = -log2|B_ij|, rounded to the nearest multiple of 2^-20.** With the unrounded weights scipy 1.15.3's
matching does not return for some blocks: 6 of the first 438 random dependent blocks (rows and columns times 1 to 1e-12) ran without end. On the grid every sum in the matching and in step 2
is exact, so step 2 ends when nothing falls, and the exponents are round(u_i) + round(v_j). MEASURED on the grid: none of 40000 blocks hangs; dependent at most 8.2e-17, sound (diagonally
strong) at least 8.8e-4; largest entry 1.9971, smallest matched one 0.5005. No limit changes.

Then every entry is at most 2 and every matched one at least 1/2, in modulus. The factors are powers of 2, so no entry is rounded and an exactly singular block
stays one. A row or column of zeros has no matching and is refused. One application; nothing is iterated further. The estimate is `_condition`'s of this
matrix, and the rows named are `_free_columns` of its transpose.

### 1.2 Why the notice keeps the fixed scales: it is true

MEASURED, the drum of `tests/f7/drum_runs.py`, specified start, the guess of the feed's enthalpy 10 % off: at 1e-9, 1e-12 and 1e-14 mol/s the solve
converges with `I~h` wrong by 7.2e-5 relative beside a right `feed_t` (420 K); at 1e-6 mol/s it is right to 2.2e-16. An error of h times such a flow is under the
row's tolerance. That is what the notice says: hardly determined, less accurate. The free direction
of the runs with a feed from 0 is `~h` of that stream, and of those behind it, and nothing else; there the value was right to 9 digits, because the solve began at it.
Nor can the block's own scales give the notice: they call regular Q5.A13 (c) and (d) (0.81 to 0.86), `_two_that_read_one_sum(1e-9)` (0.26) and `_tied(3e-9)` (0.81), which
must carry it: a block near index 2 because one entry is small is regular for every value of that entry but 0.

**Why the steady start does not follow.** T' = q (300 K - T), T in units of 100 K, q = 1e-12: `solve` converges at 300.000000 from the guess 300 and at
400.000000 from 400; at q = 1e-9 both give 300. The state is a guess, and the fixed scales, those of the solve, are what sees it. The refusal is right.

### 1.3 The numbers that separate

Largest estimate of a singular block against the smallest of a sound one. "Largest entries": rows, then columns, to their largest entry, powers of 2.

| Set | fixed | largest entries | own scales (1.1) |
|---|---|---|---|
| singular: 1200 blocks of 4 to 37 rows, a rounded dependent row (R-1339) | 5.4e-17 | 3.3e-17 (300) | 5.4e-17 |
| singular: the same, that row times 1e-12 | 8.2e-29 | 4.6e-17 (300) | 4.4e-17 |
| singular: the same, rows and columns times 1 to 1e-12 | 7.7e-18 | 3.1e-17 (300) | 5.9e-17 |
| singular: `tests/f7` (7 blocks, F7-FIX-B's 40) | 3.0e-17 | 2.5e-17 | 3.3e-17 |
| sound: every start and held solve of `tests/f7` but `test_index.py`, 631 less those 7 | **8.6e-18** | 1.6e-5 | **1.0e-2** |
| sound: the drum started at 1e-6, 1e-9, 1e-12 mol/s | 8.8e-10, e-13, **e-16** | 2.6e-3 | 8.1e-2 |
| sound: 300 blocks, diagonally strong, rows and columns times 1 to 1e-12 | 5.6e-24 | 3.6e-11 | 3.8e-3 |
| sound: the chain of R4-1 at a flow of 1e-6, 1e-12, 1e-14 | 5.4e-8, e-14, **e-16** | 5.2e-8, e-14, **e-16** | 3.2e-2 to 4.3e-2 |

Between 5.9e-17 and 3.8e-3 there is nothing: 1e-15 stays, 17 times above the one (it grows with the rows) and 1e12 below the other. All blocks of `tests/f7` give the same
refusals as now. **Rejected: largest entries.** An energy row h_out n_out - h_in n_in has a coefficient of n that is not small where the temperature
changes, so its largest entry is 1 and the flow stays the pivot: the chain's estimate falls with the flow and a sound start is refused below 2e-14.

### 1.4 An entry that is only rounding (amendment, LINE08-D08-TX-R7, 2026-12-27; R-1406)

The own scales bring every matched entry to 1, so an entry that should be 0 and is rounding hides a singular block: a rigid vessel full of a liquid with kappa = 0 has dV/dP = -1.1e-23 m3/Pa from the split of the phases, and `own_rcond_1` was 0.022 (R-1398).
**The rule.** Before 1.1, with J the unscaled Jacobian of all rows and columns at x and s_j the nominal of column j, the entry (i, j) of the block is taken as 0 where

    abs(J_ij) max(abs(x_j), s_j)  <=  1e-13 G_i,        G_i = sum over all columns k, the held ones too, of abs(J_ik x_k)

In words: a change of the column by its whole size does not move the row by more than the rounding of the row's own terms, so the row does not determine that column. It is used for the refusal and for the rows it names. The notice's estimate in the fixed scales reads the block as it is, and no solve is touched. A row with G_i = 0 loses nothing.
*Why it refuses no sound block of a stream that hardly flows:* there G_i falls with the flow as the entries do, so the ratio does not depend on the flow; an amount has at least its nominal as its size. *What it does refuse:* a block in which some column is fixed only by a row that sees it below 1e-13 of its terms. The row gives such a column to three digits at best.
MEASURED: 1198 blocks of 31 of the 33 files of `tests/f7` (not `test_vessel_events.py`, `test_resume.py`), 268 of them singular: no verdict changes, though 435 blocks have entries below the limit. Of 135 sound blocks in `test_index.py`, `test_opening.py`, `test_drum_phases.py` and part of `test_drum_level.py`, 128 are refused by no limit up to 1e-2, and the first of the other 7 by 1e-3. The rounding in the drum's block is at most 1.1e-15 (kappa from 1e-9 to 0). The flooded drum of TX-4 keeps every needed entry down to kappa = 1e-14 /Pa (7.5e-10), and at kappa = 0 it is refused at t_0, `dae_index_unsupported(drum.volume_state)`; TX-9B with kappa = 0 ends at t_0 in the opening's own solve, `LINEAR_SOLVE_FAILED`. So the limit is 100 times above the rounding and 1e4 below anything needed.
*Rejected:* a limit on the entry itself or on the entry in its nominal scales (a dormant stream's entries are as small); refuse where `rcond_1` < 1e-15 (the sound starts of 1.3 at 1e-12 mol/s have 1e-16); an exact zero from the phase split where one phase is open (it is one source of such entries, not the rule, and it would move steady Jacobians).

**Falsifier.** A sound block (its determinant known in closed form to be nonzero) whose estimate in its own scales is below 1e-13, or a dependent one above 1e-15.
**The known gap.** A row of which nothing but rounding is left (exact zeros that came out as 1e-17) looks regular in any scaling of its own: up to 4.2e-2. It is not
refused; it carries the notice, by the fixed scales (at most 1.7e-17). R4-4 holds that down. No unit of the tests makes one.

**Cost,** MEASURED: 0.4 ms for the scales and 0.8 ms for a second estimate at 30 rows (now about 3 ms per held solve), 2.3 and 2.5 ms at 300; 240 and 715 ms at 3000 rows.

## 2. The checkpoint's body (R-1356)

The transient body is internal until TX (ADR 0066 A-9) and no release wrote one. So a member that a run needs is **required**, and a body without it is refused
`checkpoint_incompatible(body)`. No rule for an absent member is needed, and none may be invented: an absent member would mean a run that differs silently.

| Candidate | Ruling | Type and place | Written by |
|---|---|---|---|
| largest flows | **in** | `largest`: object, outlet amount column -> number >= 0, a member of the body; its names are exactly the problem's outlets | F7, now |
| notices so far | **in** | `events.notices`: array of [t, code, object of the params' strings], in the run's order | F7, now |
| time of the last firing | **out**; `events.slides` leaves the body and the schema | none | nobody |
| `ledger.closure` | in the schema since F7-FIX-D (C-11), optional; stays so on wp/F7 | base64 vector, as it is | TX; required in the commit in which TX writes it |

**2.1 `largest`: yes, it changes a result.** `RunState._still` lets an outlet that is held at 0 have an inward demand of 1e-6 of its own largest flow. A
checkpoint forgets that flow, and behind a closed outlet the limit is then 1e-12 of the scale. MEASURED on the vessel of R4-7, whose back pressure rises above it by
4e-7 in 160 s: without checkpoints the run reaches its horizon, 150 s; with one every 10 steps it ends `outlet_flow_reversal` at 40.0000001 s, every 100 steps at 40.5 s. So the
end of a run depends on the cadence of its checkpoints. (Rounding alone did not do it: 16 vessels that blow down to a constant back pressure all reached 200 s at
each cadence.) With `checkpointed` made to do nothing, all three cadences agree, here and in R4-7's second case. `RunState.checkpointed` and its call go; the running job and the resumed one hold the same numbers, so they stay byte-equal.

**2.2 Notices.** Q5.R11 puts them in the trajectory certificate with rcond and time. Neither the trajectory nor the body has them, so the certificate of a resumed run would be
silent about the earlier ones and differ from that of the run without a stop. It is C-11's case. One entry per group with a notice.

**2.3 Slides.** No checkpoint is written while a slide is open, and a slide is dropped when more than 3 accepted steps follow its last firing, or ends the run at 5 firings, so a
checkpoint waits some 16 steps at most. The member is therefore always empty; it lacks the time, and `Regroup.stepped` would fail on a restored entry (`slid[key]`; read, not run). A schema
that is frozen with it promises what no reader does. A later version can add a member with the time.

## 3. Registered tests

Every number is from section 1 or 2; "now" is the head above. Each test must be seen to fail as said.

- **R4-1** (`test_index.py`) *A flow with a temperature difference.* Four units i, columns (n, h, T)_i; rows n_i - n_(i-1); 0.3 n_i + e h_i - e h_(i-1); h_i - T_i
  (terms of unit 0 omitted). Lower block triangular, |det| = e^4, so sound for every e > 0. e = 1e-6, 1e-9, 1e-12, 1e-14, 1e-200: `check_algebraic` accepts; the estimate in
  own scales lies in [1e-2, 1e-1]; the notice is there for all but 1e-6 (5.43e-8). Fails now, and with largest entries, at 1e-14 and 1e-200.
- **R4-2** *Dependent rows.* `test_a_dependent_row_is_refused_after_rounding` as it is, and with the dependent row times 1e-12, at t0 and at a restart: refused, the rows
  named exactly, the estimates < 1e-16 for its 40 blocks. The restart fails now: a notice only. E-F7-4 (a) to (f) and `_tied` stay unchanged, numbers included.
- **R4-3** *Only the defect is named.* R4-1's chain at e = 1e-12 (rows 0 to 11) beside a random 5 x 5 block whose last row is 0.3 row 0 - 0.7 row 1: refused, rows
  12, 13, 16 and no other. Fails now: 11 rows are named, 8 of them of the sound chain.
- **R4-4** *The gap.* A row ((a + b) + c) - (a + (b + c)) of three random rows in a block of 9, 20 and 37 rows, draws with a nonzero remainder and a matching: whatever
  the verdict, it is a refusal or the notice. Fails if the notice is moved to the own scales.
- **R4-5** *The scaling.* On the blocks of R4-1 and R4-2: every entry <= 2 and every matched one >= 1/2 in modulus; the ratio to the entry given is exactly a power of 2; an
  empty row, an empty column and `_two_that_read_one_sum(0.0)` are refused, at a restart too.
- **R4-6** (`test_opening.py`) *A start at a small flow.* The drum with its feed at 1e-12, 1e-9, 1e-6 mol/s from the first instant: opens, notice at t0 with rcond 8.8e-16, 8.8e-13, 8.8e-10
  (1 %), and runs 4 s in steps of 1 s, no end, |closure| <= 1e-13 of the throughput (measured 4.1e-15). Fails now at 1e-12. Beside it the steady case of 1.2 at
  q = 1e-12: `check_steady_start` refuses `initial_state_undetermined(T)`; at q = 1 it accepts. Fails if the steady start follows the own scales.
- **R4-7** (`test_stepper.py`) *The cadence does not decide.* N' = -y; P = N^1.4; y = (P - p_b) sqrt(P), y >= 0 an outlet; N(0) = 2; h = 0.5 s; p_b = 1 to 40 s, then linear to
  1 + d at 200 s; t_end 150 s; checkpoints never, every 10, every 100. d = 4e-7: no end, all three, equal N and y to 1e-10. d = 1e-5: `outlet_flow_reversal(tank, out)`, all three, at
  112.0 s within one step. Closed form: the largest flow is y(0) = (2^1.4 - 1) 2^0.7 = 2.6627, the demand of a step (p_b - 1)/(1 + 1.4 h), so t = 40 + 160 x 2.6627e-6 x 1.7/1e-5 = 112.4 s.
  d = 4e-7 and d = 1e-5 fail now.
- **R4-8** (`test_resume.py`) In a body, `largest` is the maximum of each outlet's column over all accepted rows so far, bit for bit, at the second checkpoint too. A run with a
  notice before its checkpoint: `limitations` of the resumed run equals that of the whole one, entry by entry; its next checkpoint has the same bytes.
- **R4-9** (`test_resume.py`) A body without `largest`, without `events.notices`, with `events.slides`, or with an outlet's name changed: `checkpoint_incompatible(body)`.
- **R4-10** *Nothing moves.* Every record of `tests/f7` at the base and after, hashed as in F7-FIX-B: equal, notices included.

## 4. What the engineer builds (one Opus order, planned 100k tokens; two commits)

1. New `src/openflowsheet/dynamic/own_scales.py`, one function (1.1), about 40 lines. `dynamic/index.py`: `BlockCondition` gets the second estimate, which alone decides
   `singular`; `limitation` and `notice` become one; `check_algebraic` as ruled; `check_restart` returns its notice; docstring and `SINGULAR`'s comment. `regroup.py`,
   `opening.py`: only the calls. Tests R4-1 to R4-6; `test_the_limit_of_a_singular_block` follows the class.
2. `dynamic/run_state.py` (`checkpointed` goes), `stepper.py` (`_body`; `RunResult` gets the notices before the checkpoint, `limitations` has them all),
   `resume.py`, `schemas/transient-checkpoint.schema.json`, the fixture `with_closure.json`. Tests R4-7 to R4-9.

Then R4-10. **Pins that move: none found.** Neither the schema's hash nor these modules are in a digest (searched: `docs`, `evidence`, `schemas`, `src`, `tests`, `scripts` for the
schema's SHA-256; `COMPILER_MODULES` has no `dynamic/`; F7-FIX-D changed the schema with no pin). F7's evidence manifest names `docs/F7_DECISIONS.md` by hash and is re-taken.

**For TX, not here:** the certificate reads `RunResult.limitations`; it requires `closure` when it writes it; with the notice first served, its message's `why` gets a second
example: "a stream that hardly flows: its enthalpy is then less accurate".

## 5. For a card, and what is not established

**Signed text.** None changes. ADR 0066 D7 says that below 1e-8 the run carries a limitation, "not a refusal", and does not mention the refusal of a singular block, in the code since
R-1318. *Needs the user's preference:* one sentence in the next amendment, "a block that is singular in its own scales, or only up to rounding, is refused `dae_index_unsupported`".
Recommended default: build as ruled, put the sentence on the next card. This ruling refuses fewer sound starts than the code it replaces.

**Not established.** Blocks of more than 37 rows in the tests, more than 300 in random ones; a defect whose rows nearly depend on each other by physics (that is the notice's); the stream
enthalpy's error at a small flow is reported, not repaired; the resumed run with the new members was not run, only read; no claim on `wp/TX`, whose code was not run.
