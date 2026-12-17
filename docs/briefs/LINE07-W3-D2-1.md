# LINE07-W3-D2-1: a witness's slot is born on its declared branch (Opus)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context (W3 agents have run 160-266k: read narrow, `grep -n` and `sed -n` ranges). At the cap commit
what is complete, write where you stopped in `docs/W3_DECISIONS.md`, end. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head 36c8b97f. W3-R1-5b works
beside you on wp/W3-R1-5b in `.claude/worktrees/w3-r15b` (`phase/stability.py`, `verify/`, `tests/w3/test_row5_pb.py`):
you do not touch those files or that tree. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.`. Do not push. Long runs through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh`,
logs under `~/.cache/line07/`.

## Task

The design is ruled and adopted (DECISION LINE07-W3-D2-adopt): `docs/derivations/W3-round1-rulings.md` §13 at
36c8b97f. Your work order is §13.5's row **W3-D2-1** (line 551), built to §13.1's "Design (normative for W3-D2-1)"
(lines 443-458), with §13.1 "Identity" (459-464), §13.2 (the reading of HR φ 0.01 and 0.001, lines 466-495), §13.4's
Q-6 close words (508-544) and the gates §13.6. Open questions §13.7 with their defaults: a D2-Q1 hit stops that item
only; D2-Q4 > 0 is a STOP.

## Facts established

- Architect probes `~/.cache/line07/w3d2/p1.py` to `p5.py` (diagnostics). Orchestrator rerun of `p2.py` at 36c8b97f:
  staged slot holding 2, 5 SS + Newton: two slots, |Δβ| 7.772e-16, |Δx|, |Δy| 5.551e-16 against the 50-digit
  reference; holding 0, Newton only: FLUID.2 removed (amount fraction 5.134e-13), witness `wilson_vapour` tm*
  −1.6060715371106427.
- The earlier "Q7 result: failed" for HR φ 0.01, 0.001 (W3-R1-2) is **withdrawn** (§13.2: those runs started with the
  drum one-phase at x0, a start defect). Architect's patched probe: φ 0.1 VERIFIED (1 attempt, 7 iterations, 30.4 s);
  φ 0.01 CHECKPOINT_INCOMPATIBLE (a Newton trial takes the drum to about 380 K, one-phase there); φ 0.001
  BOUND_BLOCKED. Record what you measure; read it by §13.2's rule (D2-Q2 decides whether R1-4 comes first).
- Baseline at 8f0224d9 (W3-R1-2's run): surface 2546 passed, 28 skipped; `tests/f5` 371 passed, 13 xfailed;
  `tests/f6` 555 passed, 2 skipped, 2 xfailed; `tests/x08` 18 passed; `tests/w3` 89 passed, 16 xfailed; F0 PASS;
  coverage 132 triples, 50 VERIFIED; `slice_e2e` 8/8. The §13 commit is docs only, so these hold at 36c8b97f.
- The Q-6 probe of W3-R1-3b (rerun it with classes, §13.4): see `docs/W3_DECISIONS.md` `## W3-R1-3b` for its script
  path and DECISION LINE07-W3-Q6 in `docs/LINE07_DECISIONS.md` (207 events: f5 158, w3 49, x08 0, F0 0).
- `model_version` and `compiler_sha256` of `cubic.pr-v1` runs move by construction: re-pin in one commit and name them
  (precedent DECISION W3-R1-3b-mv); that is not a STOP.

## Rejected (do not revisit)

A bound on |tm*| in `within_tau_beta`'s admission (§13.1 (b): refuted by X08's tm* −8.2e22 case); re-staging; a Newton
set solve without SS (both lose the slot, p2); changing SS, RR, τ_β, the report or the records; changing openings
(§13.4: W3-D2-4o is conditional on D2-Q3).

## Acceptance (the orchestrator judges on these alone)

The row's acceptance, each item with its number: U1; the X08 cases bitwise (G-D2b, every listed number); §12 T1 to T5
(T4 228/228); HR (A15 [0.1] unmarked and passing, φ 0.1 VERIFIED, φ 0.01 and 0.001 traces as listed); the Q-6 re-run
by class with D2-Q3 and D2-Q4 counts; identity (F0, matrix 132/50, slice 8/8, suites against the baseline with every
moved case named by class (a) or (b)). `ruff check`/`ruff format --check` clean on touched Python. Commits prefix
`W3-D2-1:`, named paths, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log `## W3-D2-1` in `docs/W3_DECISIONS.md`
(DECISION W3-D2-1-1, the X08-ruling amendment entry, the Q-6 close in §13.4's words).

**Stops:** an X08 case moves; a case passing at 8f0224d9 raises `root_absent` or `FlashError` (D2-Q1: file the state,
stop that item); D2-Q4 > 0; a VERIFIED byte of F0 or the coverage matrix moves; a loosened tolerance.

## Report (200-300 words)

Each acceptance item PASS/MISS with its number, the HR traces in one line each, D2-Q1..Q4 facts, commits.
