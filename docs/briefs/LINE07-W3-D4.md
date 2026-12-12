# LINE07-W3-D4: W3 design round 4, the cycle-start §6 question (architect ruling)

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Budget about 150k
context: read the anchors below by `sed -n` range, not whole files. Writes no production code (probe scripts under
`~/.cache/line07/w3d4/` are welcome). Report 200-300 words.

## Where

Output: append `## 15. Design round 4: the cycle-start §6 question` to `docs/derivations/W3-round1-rulings.md` in
worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3-d4` (branch `wp/W3-D4`, head 4258f70a = wp/W3 with
W3-D2-1, R1-5b, R1-8, rulings §14, R1-4 continued, R1-6 revised, D3-1b) and commit that path only (prefix `W3-D4:`,
trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`). Do not push. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`; long probes through
`/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh <name> <cmd>` (log `~/.cache/line07/<name>.log`, PID
in `<name>.pid`; wait on your own PID, never on `pgrep -f pytest`). Other agents work in `.claude/worktrees/w3-r15c`
(`verify/`) and `.claude/worktrees/x08`: touch neither.

## The question

**D4-1 (Q7 failed: cycle-start §6).** The hard-recycle panel HR (`docs/derivations/W3-row5-panel.md`, drum at 330 K,
4.8 atm, purge φ with loop gain 1 − φ, κ(I − J) 17 / 217 / 2247 at φ 0.1 / 0.01 / 0.001) converges at φ 0.1 (VERIFIED,
1 attempt, 7 iterations) and fails at φ 0.01 and 0.001 from a consistent start. By rulings §13.2 and D2-Q2 = no, both
are the Q7 result, `failed`. `docs/derivations/W3-cycle-start.md` §6 (lines 252-275; the decision rule's last
sentences) then asks one design-lane question: **a nested-EO tear iteration** (the cut problem solved by EO with the
tear as a pinned inlet, accelerated by `numerics/anderson.py` on the tear vector, which reopens D-S2,
`docs/derivations/LINE07-slice.md:72-78`) **against a globalization change** (the walls are caused by full Newton
steps that move the drum's ĥ far off T_D). Rule which, or a third option you can defend with a measurement, and give
the work orders. Say also what 0.7 needs: whether φ 0.01 and 0.001 must converge for W3's exit, or can stay a recorded
`failed` with the negative control (then the design lands in a later line); this is a scope call that goes to the
user on a card, so give it as a recommendation with its default.

## Facts established (do not re-measure unless your ruling needs a new number)

- The traces at W3-D2-1 (`docs/W3_DECISIONS.md` lines 620-636; probes `~/.cache/line07/w3d21/hr/h1.py`, logs
  `~/.cache/line07/w3d21-hr{,2,3,4}.log`):
  - φ 0.01: FAILED `CHECKPOINT_INCOMPATIBLE`, 2 attempts, 4 iterations, 55.9 s. Attempt 0: 2 iterations, drum
    FLUID+FLUID.2, wall `phase_wall(patience, phase_set:D#drum:FLUID+FLUID.2->FLUID)`; the wall trials' PH flashes
    close on one liquid slot at 260.225 and 244.34 K (T_D 330 K). Attempt 1 from the rejected trial: drum FLUID, its
    trials two-phase 377.161 down to 296.072 K, wall `zero_flow_form:D:flash_outlet_vapor:absent->present`; the reopen
    raises `DomainError: D#drum: the spec is outside the T box (240.0, 800.0)` -> terminal
    `checkpoint_incompatible(active_set, D#drum)`.
  - φ 0.001: FAILED `BOUND_BLOCKED`, 3 attempts, 6 iterations, 110.8 s: walls two -> one -> two phases at D#drum
    (wall trials one liquid slot 272.787, 289.892 K), attempt 2 blocked at iteration 1 on `h5@mixed~n[EDC]`, no
    `amount:` observation.
- Since then R1-4 (vanishing-slot conversion, rulings §8, §14.1) and D3-1b (set-solve seed, §14.1) merged; R1-4
  reported HR φ 0.01 / 0.001 unchanged (its hook returns None there), and D3-1b's seed fires in no existing test.
  Confirm both outcomes once at 4258f70a (`tests/w3/test_row5_hr.py` A16 cases, or the h1 probe) before you build on
  them; a changed outcome class is reported first.
- Rulings §13.2's earlier "≈ 380 K vapour" wall-trial reading is erratum'd in §14.4 (cold one-phase liquid).
- The cycle-start design (W3-cycle-start.md §3 W4-D3, lines 112-130) argued EO from the seeded start suffices; its §10
  says HR "may need the tear iteration this note does not design".

## Constraints (do not reopen)

Rulings §12, §13.1, §14 stand. No warm PH bracket (§3). No bound-policy projection (ADR 0015). The HR, PB and VCM
registrations and the registered start are unchanged (a `failed` run stays `failed`; nobody moves the start). No
VERIFIED byte of F0 or the coverage matrix moves. A change to `numerics/newton.py` meets X08's pending card
(K03 §5.3 exact-target landing, X08-CID ruling 2, waiting on the user): name any overlap. K03
(`docs/derivations/K03-solver-spec.md`) and T04 (`docs/derivations/T04-globalization-spec.md`) by section only.

## Output

`## 15` with: the ruling and its reasoning; the measured evidence (script, numbers; one cheapest falsifier for the
chosen option, run); the scope recommendation for 0.7 with its default; work orders as rows like §14.5 (id, scope and
files, acceptance numbers, lane Opus/Sonnet, order); verification gates; whether an ADR amendment is needed (D-S2's
text is in LINE07-slice; ADR 0065 is W3's amendment card); new questions each with a default.
