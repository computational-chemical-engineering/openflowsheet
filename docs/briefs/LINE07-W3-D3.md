# LINE07-W3-D3: W3 design round 3 (architect ruling)

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Budget about 150k
context: read the anchors below by `sed -n` range, not whole files. Writes no production code (probe scripts under
`~/.cache/line07/w3d3/` are welcome). Report 200-300 words.

## Where

Output: append `## 14. Design round 3` to `docs/derivations/W3-round1-rulings.md` in worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3` (branch `wp/W3`, head 494b857a: W3-D2-1, R1-5b and R1-8
merged) and commit that path only (prefix `W3-D3:`, trailers `Co-Authored-By: Claude Opus 5.5
<noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`). Do not push.
Probe R1-4's code in worktree `.claude/worktrees/w3-r14` (branch `wp/W3-R1-4`, d607dc2e, not merged); R1-6's uncommitted
edit is `~/.cache/line07/r16-uncommitted.diff` (worktree `w3-r16`, base a4360060). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. X08 agents work in
`.claude/worktrees/x08`: do not touch it.

The cycle-start §6 question (nested-EO tear against globalization, with the HR φ 0.01 and 0.001 traces) is **not** in
this round; it gets its own round next. Keep this one to the items below.

## Questions, in priority order

**D3-1 (W3-R1-4 STOP).** R1-4 built rulings §8's vanishing-slot conversion (log `docs/W3_DECISIONS.md` `## W3-R1-4`,
line 728 on wp/W3-R1-4). PB-B hint now VERIFIED in 2 attempts (attempt 0 `BOUND_BLOCKED` on `s10v@mixed~n[HCl]`,
restart `vanishing_slot(D#drum, FLUID)`); R5.A3, R5.A10[PB-B hint] pass (orchestrator rerun: 9 passed). The row's stop
hit: 7 of 9 tests asserting a v2 `BOUND_BLOCKED` flip, all in `tests/f5/test_boundary_diagnostics.py` (X08's file,
not on `main`, unreleased): `test_f_b1` now `CONVERGED`, and `test_each_diagnostic_item_with_its_value[{MG-VB, MG-VB',
PR-LB}-zero_flow-{v,r}]` restart through `vanishing_slot` and converge, class still zero flow. §8 says "Only runs that
end terminal `BOUND_BLOCKED` with kernel agreement today can change". Rule: are these the moves §8 intends (then each
test's new assertion, and whether the X08 zero-flow diagnostic loses what it was built to show), or is §8 too wide
(then its narrowing, measured on these 7 and PB-B hint)? Also confirm or overrule R1-4's decisions -2 (blocked direction
set to exactly zero on the released set Z*: with the raw direction a 1.59e-17 Cl2 trace made `F9#feed`'s opening refuse
`root_absent`, the job ended `unsupported`) and -3 (class map reads `vanishing_slot` as zero flow), and rule its F1 (the
TP flash at `F9#feed` loses FLUID root 0 on a 1.6e-17 trace: a totality defect of the kind §12/§13.1 addressed?).

**D3-2 (W3-R1-6 STOP, rulings §5).** The closure report is reachable (`ContractResult.closure`, `phase/contract.py`
384, 576-593), but §5's rule fails on two facts: (1) X08-WO4's four `ambiguous` carrier cells
(`test_the_four_classes_are_told_apart_on_the_carrier[MG-VB, MG-VB', PR-LB, PR-LB'-ambiguous]`, built with the
`track` double) converge with an answered tm_min and would read `none`; (2) PB-D hint's closure is
`[('F9#feed', tm_min None, near False, 'stable'), ('D#drum', None, False, 'stable')]`: tm_min None with reason `stable`
(the C > 1 path), so R5.A6 stays `ambiguous` under §5's literal rule. Rule how the ambiguous cells are re-expressed
and what a C > 1 closure with tm_min None, reason `stable` reads as; give R1-6's revised row.

**D3-3 (W3-R1-5b findings).** F1: the certificate's `near_threshold` limitation carries `value` = the verifier's
trivial tm* (−1.1e-16), not the solver's 4.5166e-11, and `threshold` null (a misleading value). F2: at C = 1 the
verifier could raise the flag itself. Rule each (fix with a row, or accept with words).

**D3-4 (W3-D2-1 findings, text).** F1: §13.2's "≈380 K vapour" is a bisection midpoint; the drum's wall trials are cold
one-phase liquid 244-290 K (classes unchanged). F2: the f5 events are opening-born (ii-o) with a root-count change
(1 → 3, c2² − 3c1 > 0 at both states), not §13.4's class (iii); Q-6 closed by D2-Q3's default. Give the corrected
words for §13.2 and §13.4 (as §14 errata; do not edit §13).

## Constraints (do not reopen)

Rulings §12 (held root is a density branch) and §13.1 (born branch) stand. No warm PH bracket (§3). No bound-policy
projection (ADR 0015). HR, PB, VCM registrations unchanged. No VERIFIED byte of F0 or the coverage matrix moves; X08's
cases are unreleased, `main`'s are not.

## Output

`## 14` with one subsection per question: the ruling, the measured evidence (script, numbers), the work orders (rows
like §9: id, scope and files, acceptance numbers, lane Opus/Sonnet, order; R1-4's row may continue on wp/W3-R1-4), and
new questions each with a default.
