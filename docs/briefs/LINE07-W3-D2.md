# LINE07-W3-D2: W3 design round 2 (architect ruling)

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Budget about 150k
context: read the anchors below by `sed -n` range, not whole files. Writes no production code (probe scripts under
`~/.cache/line07/w3d2/` are welcome). Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head 8f0224d9. Output: append
`## 13. Design round 2` to `docs/derivations/W3-round1-rulings.md` and commit that path only (prefix `W3-D2:`,
trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`). Do not push. W3-R1-5b (opus-engineer)
works beside you on wp/W3-R1-5b in `.claude/worktrees/w3-r15b` (`phase/stability.py`, `verify/`): you do not touch
that tree. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`.

## Questions, in priority order

**D2-1 (main item; W3-R1-1-F1).** `cubic.pr-v1`'s unrestricted TP flash at the HR drum's x0 state (z = HCl 20, VC 50,
EDC 60 mol/s; face order C2H4, Cl2, EDC, VC, HCl = (0, 0, 60, 50, 20); 330 K, 486360 Pa) returns **one phase**. The
50-digit PR reference (`docs/derivations/scripts/w3_panel_reference.py` `tp_flash`; rerun by the orchestrator,
`~/.cache/line07/w3r11f1/ref.py`) gives β 0.351408505705, x (HCl 0.030561754, VC 0.29297819, EDC 0.67646006), y
(0.38139105, 0.55374933, 0.064859619). Probe `~/.cache/line07/w3r11f1/probe.py` records `stage: FLUID.2 from
wilson_vapour (tm* -1.606)`, `removed FLUID.2: beta 0.0 (SS)` and `stable_within_tau_beta(...)`: the X08 round 3
ruling 2 path (`docs/derivations/F6-X08-round3-rulings.md`, item 2; code `phase/multiphase.py:46-52` docstring,
`_within_tau_beta` around 1120-1150 and its use in `_tp` around 1190-1210; successive substitution and removal
around 560-580) labels the set stable although the staged witness had tm* −1.606. Rule: why the staged vapour slot
goes to β 0 under SS here (measure it: β per SS step, the RR solution from the staged compositions), what admission
test `within_tau_beta` lacks (a witness below τ_β is only plausible when |tm*| is small; −1.6 is not), and what the
flash does instead (re-stage, a Newton set solve without SS, a bounded RR, or another rule). Give the work order
(Opus; files; acceptance: this state returns the reference set within 1e-8; X08's `within_tau_beta` cases keep their
outcome, list them; F0, coverage 50, the suites unchanged or each moved case named). Note X08 is in CI for its merge
into main; a change to its ruling 2 lands on wp/W3 and is reported as an X08-ruling amendment.

**D2-2 (Q7 reading, depends on D2-1).** After W3-R1-2, HR φ = 0.01 ends FAILED `ACTIVE_SET_CYCLING` (4 attempts,
8 iterations; attempt 2 `kernel_disagrees(t_drum#xp, FLUID)`, attempt 3 converges in 6 iterations, closure
`inadmissible(t_drum#xp, FLUID)`, restart signature already used) and φ = 0.001 FAILED `CHECKPOINT_INCOMPATIBLE`
(1 attempt, 2 iterations; restart reopen DomainError outside the T box). Recorded as the Q7 result (`failed`,
rulings §1 (d)). Both runs open the drum one-phase at x0 (D2-1). Rule whether this is a Q7 result at all or a
start-rule defect (cycle-start `docs/derivations/W3-cycle-start.md` §6 decision rule: "P1 FAIL: a start-rule defect";
the drum's opening signature is wrong at x0), and therefore whether the HR φ = 0.01, 0.001 runs are re-measured after
D2-1's fix before the cycle-start §6 design question (nested-EO tear against globalization) is asked. Default:
re-measure first.

**D2-3 (confirm or overrule).** DECISION W3-R1-2-2 (`docs/W3_DECISIONS.md` `## W3-R1-2`, commit dd1f920a): a material
`DomainError` during a restart's reopen (`phase/contract.py` `_restart_opening`, around 982) refuses the opening the
way `opening_check`'s `active_set` does (T03 §5.1): terminal `CHECKPOINT_INCOMPATIBLE`,
`checkpoint_incompatible(active_set, <point>)`. Alternative the engineer rejected: flash every routing at the
pre-reseed state inside `opening_check`. One paragraph.

**D2-4 (Q-6 branch encoding).** DECISION LINE07-W3-Q6 (`docs/LINE07_DECISIONS.md`, grep `LINE07-W3-Q6`): 207 held-0
branch-change events (f5 158, w3 49, x08 0, F0 0), every inspected one rule 5's path (ii) (a held 0 reading a lone top
root; rulings §12 rule 5). The f5 events are one-component PH flashes near critical (19.86 MPa), a continuous
supercritical path across the inflection with no phase boundary, where removing rule 5 would raise `root_absent`
where the flash is total today. Rule: keep rule 5 and close Q-6 with the latent gap recorded (and in what words), or
a narrower encoding (e.g. branch change allowed only where no two-root region separates the states). Default: keep
rule 5, close.

## Constraints (do not reopen)

Rulings §12 (held root is a density branch) stands. No warm PH bracket (§3). No bound-policy projection (ADR 0015).
HR registration unchanged (§1 (c)). Identity: any moved byte of F0 or of a VERIFIED coverage case is named with its
reason; X08's and W3's cases are unreleased.

## Output

`## 13` with one subsection per question: the ruling, the measured evidence (script and numbers), the work orders
(rows like §9: id, scope and files, acceptance numbers, lane, order), and new questions each with a default.
