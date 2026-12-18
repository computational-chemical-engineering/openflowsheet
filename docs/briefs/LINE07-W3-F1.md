# LINE07-W3-F1: ruling, the C = 1 stability row at a β edge (finding W3-WO3c-F1)

Design lane, `specifier` (certificate and regularity policy; a ruling with a work order). **Do not spawn sub-agents
yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first). Write no production
code. Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head **3e41fe8c** (or later
docs-only). Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. No push. **Never use `git stash`.** Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`; at most 3 parallel pytest processes; long runs through `.claude/skills/line07/run.sh`
(stop a withdrawn job with `jobrun --cancel NAME`, not `kill`). Budget about 150k context: at 130k commit what is
complete, write where you stopped, end.

**The question.** At C_active = 1 the certificate's stability row fails on any tm* < 0.0 (ADR 0064 D2's scalar rule;
`phase/stability.py` around 118-132 is the C = 1 path), with no τ_tm margin. A C = 1 β edge (β = 0 or 1) sits exactly
at saturation, so its tm* is zero up to roundoff, and the stability row's verdict is the sign of roundoff. W3 rulings
§17.7 claims "the two rows (stability, saturation) together bound |tm*| ≤ τ_tm"; that holds at C > 1 only. W3-WO3b's
VCM case certifies C_active = 1 edges, which can then come out FAILED for no physical reason. Rule: what the C = 1
stability test is at a β edge (and whether anywhere else), so that a point at saturation within roundoff passes and a
point 1e-6 K into the two-phase side still fails.

**Facts (measured by W3-WO3c at 666b6083; log `## W3-WO3c` in `docs/W3_DECISIONS.md` lines ~1738-1795, read it whole):**
- τ_tm = 1e-8. C > 1 near band |tm_min| ≤ 1e-7 (rulings §2/Q5, around line 110-118; open question Q-3 "unify C = 1
  and C > 1 near edges", default No).
- C = 1 edges, tm* at the reference T: stream 11 +5.3e-16, stream 14 **−4.16e-17 (stability `fail` today)**, stream 15
  +2.4e-16. Moved 1e-6 K into the one-phase side, saturation fails at 2.72e-8, 2.55e-8, 1.99e-8.
- C > 1 edges: stream 12 (β 0) stability fails at T + 1e-6 K with −1.551e-8; stream 7 (β 1) fails at T − 1e-6 K with
  −1.340e-8. So δ = 1e-6 K gives |tm| about 1.3 to 2.7 τ_tm on both sides.
- W3-WO3c's own default: unchanged; it suggested the C = 1 scalar test use −τ_tm at a β edge. Not tried.
- Related, do not rule here: Q-R5-2 (§18) on bitwise 0/1 iterates at edges is WO3b's measurement.

**Authority to read by section:** W3 rulings §17 (whole, lines 1205-1450) and §18.6-18.7 for the form; ADR 0064 D2
(`grep -n '^#' docs/adr/0064*`), ADR 0025 D3 for the stability row and its `near_threshold` limitation (§14 D3-3).

**Deliverable:** §19 in `docs/derivations/W3-round1-rulings.md`: measured, ruling (values, scope, identity: which
pins or registered runs move, measured, or "none"), rejected alternatives, a work order W3-F1-WO with numbered
assertions (W3F1.A1...) that include the stream 14 case passing and the 1e-6 K two-phase-side probes still failing,
and whether it folds into W3-WO3b as a step (WO3b's step 0 is already W3-R5-WO). Any ADR sentence goes to the W3 card
batch as text, with a default. Log `DECISION W3-F1-n` under `## W3-F1` in `docs/W3_DECISIONS.md`.

Report in 200-300 words: the ruling, the WO and where it sits, identity moves, the commit SHA, questions for the card.
