# LINE07-D5: design round on X08-CID-2-F1 (overshoot landing), W3 review S1, W3-RV-1-F1 (architect)

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Budget about 150k
context: read by `sed -n` range, never whole files or CI logs. Writes no production code (probe scripts under
`~/.cache/line07/d5/` are welcome). Report 200-300 words.

Authority: card `ofs-line07-x08-f1-overshoot` VERIFIED A (2026-12-12T21:46Z): "Run the planned design-lane round
(architect) on X08-CID-2-F1, W3 review S1 and W3-RV-1-F1 now; implement F1's ruling on wp/X08 as X08-CID-3 (Opus)
before the X08 merge card; then push wp/X08 once and let one CI run judge it."

## Where

- Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, head 7f85dae9 (not pushed;
  9e2af745 is the head CI judged). Output: append `## D5` to `docs/F6_DECISIONS.md` there with the three rulings,
  the work orders and open questions (each with a default); commit that path only (prefix `D5:`, trailers
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
  `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`). Do not push.
- wp/W3 (S1, RV-1-F1) is read-only for you: read it with `git show wp/W3:<path> | sed -n ...`. Do not touch
  `.claude/worktrees/w3` (a test run and an engineer use it).
- Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`; kernel variation with
  `OPENBLAS_CORETYPE=Prescott|Nehalem|Sandybridge|Haswell`.

## Item 1 (blocks the X08 merge): X08-CID-2-F1, overshoot landing in K03 §5.3

Facts (wp/X08 `docs/F6_DECISIONS.md`): ruling 2 of `## X08-CID` (line 3795 ff.) built R2, exact-target landing, for
the undershoot case; K03 §5.3 (c) in `docs/derivations/K03-solver-spec.md` (commit 9e2af745); code
`numerics/newton.py` `_target_landing`, `_release_step` (27ed23d7). Finding F1 at lines 3983-3990: under the synthetic
+4ε falsifier on Haswell, `tests/f6/test_std_heater.py::test_f6s_a4_duty_into_a_dormant_inlet_is_a_conflict` and
`test_v2_certificate_forms.py::test_cf3_...` end `STAGNATION`, R2 on or off: `α_max = 0.9999999999999991`, §5.3's
first paragraph lands only the exact-minimum-ratio outlet amounts, the others keep a residue, the trial halves, n_O
halves per iteration. The k = +4 duty case is a strict xfail (`OVERSHOOT_TIES`, DECISION X08-CID-2-a, dc3dab1c).

**New fact, a real kernel (CI 48998122709 at 9e2af745, macOS leg only):**
`tests/x08/test_x08_rounding_sign.py::test_x08cid2_dormant_heater_under_either_sign[k+4]` (log line 7349 ff.) ends CONVERGED but zero-flow
form `absent`, ĥ_O 999999.9999999995 (the seed), labelled [] ; on every x86 kernel locally (Prescott..Haswell) it is
`present` and labelled. All other legs pass this test. Log `~/.cache/line07/x08-ci3-failed.log` (grep, do not read
whole). The orchestrator read this as F1's class on a real kernel; check that reading first (it may be a different
mechanism: a converged-but-unlabelled outcome, not a stagnation), and say which.

Question: the rule for crossing ties on overshoot (several bound ratios within rounding of the minimum) so that the
dormant-heater and duty cases land and label on every kernel and under ±4ε, with no VERIFIED byte moving (coverage
132/50/82 rows byte-identical, F0 M1-M9, `main`'s Newton tests 767p). Give the K03 §5.3 text change (it rides on
the X08 merge card or a K03 amendment; say which), and work order X08-CID-3 (Opus) with numbered acceptance: the k = +4
xfail removed and passing under all four kernels, the macOS case's mechanism covered by a test that fails on x86
without the fix (a constructed tie, since macOS is not available locally), landings counted as CID-2 did.

## Item 2: W3 review S1 (latent, no registered case)

`/home/eajfpeters/Code/OpenFlowsheet/docs/reviews/W3-review.md` lines 30-37: `_Run.blocked` builds `x̂ = result.x + d`
(wp/W3 `phase/contract.py:714`) on the linear path; with the D4-1 trial map (W3 rulings
`docs/derivations/W3-round1-rulings.md` §15.4, on wp/W3) x̂ carries an invented ĥ. The reviewer proposes:
when the problem has a `trial_map`, x̂ := `trial_map(x, d, 1.0, x + d, ())` before L's outlet is zeroed. Rule it
(adopt, amend, or reject with reason) with the §15.4 sentence and a work order (lane, files, acceptance, a constructed
falsifier since no registered case reaches it).

## Item 3: W3-RV-1-F1

`docs/LINE07_DECISIONS.md` on main, entry LINE07-W3-RV-1-judged (grep it): a `StatePointRefusedError` from
`model.open` in a restart is not caught by `_restart_opening` (wp/W3 `phase/contract.py`, about :954-975 plus
W3-RV-1's restore 5e19f5d7), an untyped escape like the review's M1. Likely default: catch it as the `active_set`
refusal is caught. Rule it with a work order.

Items 2 and 3 land on wp/W3 and may share one work order; they do not block X08.

## Out of scope

The W3 U-2 card text (W3-D4-2 drafts it), D4-Q2 (K04 scales, 0.8), anything that moves a VERIFIED byte without
saying so as a STOP.

## Report (200-300 words)

Per item: the ruling in two sentences, the evidence (probe numbers), the work order id and lane; open questions with
defaults; whether any ruling needs a card beyond the X08 merge card.
