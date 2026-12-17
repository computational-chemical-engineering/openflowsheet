# LINE07-X09-WO4: reactor start design for X09's wider box (design note, no production code)

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`
(read it first). No push. **Never use `git stash`.** Commit named paths only (the note, and a DECISION entry), trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.
Report 200 to 300 words. Python: `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`,
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`. The reactor environment (pymrm group child) is on this
workstation; cheap probes (a handful of single-point reactor evaluations, minutes, not a 21-point campaign) are
allowed to inform the design, logged with their commands. The two full runs are X09-WO5's, not yours.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x09`, branch `wp/X09` (head 83227926: registration and
X09-WO1). Deliverable: `docs/design/X09-reactor-start.md`, committed on wp/X09, plus DECISION X09-WO4-<n> entries in
`docs/X09_DECISIONS.md` (create it if absent, same shape as `docs/W3_DECISIONS.md`).

## Task (registration `docs/derivations/X09-registration.md` §6, §9, §15 row 4 and row 5; read §0, §6, §9, §12-§15)

Design the reactor start strategy that lets the box widen from v3 (rung V5, T_in [653.15, 693.15] K) to candidate W1
(T_in [573.15, 773.15] K) or W2 ([643.15, 733.15] K), and the variant v4's shape, and the run plan for X09-WO5. The
design must satisfy §6's five start-strategy requirements: (1) a pure function of the request and the variant: no
cache, no neighbour from another request, no clock (N6); (2) every limit a count; (3) a new start profile id recorded
in the variant and so in each request's identity; (4) v3 and profile `M01-S123-v2` byte-unchanged (append-only
variants); (5) X09.R3's start independence. Weigh at least §6's two candidates (S1 with a larger step count; a
request-determined continuation in T_in from the request's projection onto V5's box in registered steps, each step
S2-warm from the last) and choose one, with the argument and what would falsify it.

## Facts established

- Today's profile: `src/openflowsheet/adapters/pymrm/child.py` :30-56 (docstring: S1 cold at trace inlet, S2 warm
  at the true inlet from S1's fields, S3 polish), `PROFILE` :125-160 (`max_steps` 400), the stage sequence :688-770,
  E1 as amended :553. Variant v3: `src/openflowsheet/adapters/variants/pymrm-6089593-g2-nz800-s123-v3.json`. M01 hard
  domain `models/c1/boundary.py:74` (T [573.15, 773.15] K, P [5, 15] MPa, H2/N2 [1, 4], y_inert <= 0.2).
- Failure history (M02 design `docs/design/M02-pymrm-adapter.md` §14.5 at :1623, §14.7 at :2391; R-313, R-315 in
  `docs/decision-register.md` :7171): S1 exhausts its 400 steps at 573.15 K; NaN and certificate failures at
  773.15 K; every V1-V3 failure was a 653.15 K, y_inert 0.02 corner, every 0.2-inert twin `ok`.
- Selection rule is fixed (§6): W1 if all 21 points `ok` in each of two full runs, else W2 by the same rule, else
  "none" (v3 stays; N7 to the user). Do not change the rule, the 21 points or the candidates.
- Long runs go through `.claude/skills/line07/run.sh` with `LINE07_EXPECT` (one summary line, log in a file).

## Output: the note (about 2 to 4 pages) with

1. The chosen strategy and the rejected one(s), each with the argument and the probe evidence (commands, numbers).
2. The new profile id and its exact fields (counts, steps, dt_init per stage), the v4 variant JSON shape (diff
   against v3), and how the profile id enters request identity; how §6 (1)-(5) are each met.
3. X09-WO5's work order: files (`adapters/pymrm/child.py`, `adapters/variants/...-v4.json`,
   `benchmarks/x09/reactor_box.py`, record `benchmarks/x09/reactor-box.json`), the R1-R6 assertions it runs, the
   tests it adds, the expected wall time per full run, the F0 consequence (which F0 measures, if any, may move; v3
   must not), and its acceptance numbers.
4. Risks and what does not follow. Any point where the registration is inexecutable: STOP that point and say so
   (design-lane question for the orchestrator), do not amend the registration.
