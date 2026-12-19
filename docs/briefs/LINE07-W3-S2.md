# LINE07-W3-S2: ruling, the verifier's claimed path at a β edge (STOP W3-WO3b-S1)

Design lane, `specifier` (certificate and regularity policy; phase logic; a ruling with a work order). **Do not spawn
sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first). Write no
production code. Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head
**2f248180** (or later docs-only). Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5
<noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. No push.
**Never use `git stash`.** Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; at most 3 parallel pytest
processes; long runs through `.claude/skills/line07/run.sh` (stop a withdrawn job with `jobrun --cancel NAME`, not
`kill`). Budget about 150k context: at 130k commit what is complete, write where you stopped, end.

**The question.** W3-WO3b-1 (Opus) built `std.component_separator` (fc8f01ff..2f248180). Both VCM unit solves
converge, then `certify` raises `LinAlgError: Singular matrix` on the claimed path: `compiled_checks` ->
`material/model.py:713 open_claimed(S_top#xp)` -> `phase/flash.py:354 claimed_flash` -> `phase/flash.py:294
_equilibrium` -> `phase/multiphase.py:986 implicit_rows` (raises near line 1132). `phase/multiphase.py:2584
claimed_face` returns `incipient=None` (via `_closure(..., None, ...)`, line 2516), so the PBETA rows at a β ∈ {0, 1}
edge have no incipient slot. Rule: what ADR 0081 D2's claimed path ("one state, no rediscovery in default mode")
does at a β edge, so that the VCM's β-edge stream points certify, and a wrong claim still fails.

**Facts (log `## W3-WO3b` in `docs/W3_DECISIONS.md`, lines ~1816-1930, read the STOP entry at ~1880 whole):**
- T11 246.71306226037422 K (rel 1.6e-16 to VCM.A6), T14 305.38521528149244 K (rel 8.2e-15): the solves are right.
- Not C = 1 only: T-100 in duty mode with the bottom alone (stream 12, C = 2, β 0) fails the same way.
- No route run with a β-edge X-form spec was certified before: WO3a tested the material layer, WO3c `phase_check`.
- Q-R5-2 measured: every evaluate/open/settle of `S_top#xp`, `S_bottom#xp` saw x[β] bitwise β* (0x1p+0, 0x0.0p+0).
- Cost (Q-S1-2): T-100 12.65 s to the certificate (C = 2 bubble edge: 43 TP flashes per opening, 43 more at the
  start's detached opening); T-101 0.92 s (C = 1 edges, 0 TP flashes).
- The engineer's options: (a) the claim carries the incipient composition W; (b) the verifier re-solves W at the
  claimed (T, P), a Newton step on the claimed path; (c) the claimed path builds no implicit rows at an edge (the
  verifier reads values only). Engineer's default: (c) if no certificate check reads those rows, else (b). Not built.
- Constraints: ADR 0081 D2.3 kept exact (no check id added or removed in default mode; a corpus (id, result) change
  is a STOP, never a re-pin); F0 M5/M7 determinism. CH07 will restructure `multiphase.py`, `phase_check.py`,
  `v2_certificate.py`, `material/model.py` later: keep the WO's footprint small.

**Authority to read by section:** ADR 0081 D2 (line 76 on) and its D2.x table (line ~233); ADR 0065 Amendment 9 row 5
(the W3-WO3b acceptance, `docs/adr/0065-F6-unit-model-framework.md` ~1016); W3 rulings §17 and §19
(`docs/derivations/W3-round1-rulings.md`) for the form and the βP state point; ADR 0064 D2 for the incipient phase.

**Deliverable:** §20 in `docs/derivations/W3-round1-rulings.md`: measured (reproduce the failure once, cheapest
case), the ruling (which of (a)-(c) or another, the checks that read the rows, scope: β edges only or every claimed
open; identity: which pins, registered runs and F0 rows move, measured, or "none"), rejected alternatives with
reasons, and a work order W3-S2-WO with numbered assertions (W3S2.A1...) that include: T-100 and T-101 VERIFIED;
the stream 12 duty-mode case certified; a perturbed claim (wrong β or wrong T at the edge) still fails; F0 unchanged.
Say whether it folds into the next W3-WO3b step. Any ADR sentence goes to the W3 card batch as text, with a default.
Log `DECISION W3-S2-n` under `## W3-S2` in `docs/W3_DECISIONS.md`.

Report in 200-300 words: the ruling, the WO and where it sits, identity moves, the commit SHA, questions for the card.
