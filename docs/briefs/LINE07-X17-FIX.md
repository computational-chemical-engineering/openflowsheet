# LINE07-X17-FIX: fix round after the X17 review (M1, S1-S3, N1; M2 and ruling 5 after the card)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read "Pre-1.0 policy", "Code health", "Before any
push"). No push. **Never use `git stash`.** Budget about 150k context. Commit named paths only, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and `OMP_NUM_THREADS=1
MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n` (another engineer runs a reactor box job on wp/X09).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x17`, branch `wp/X17`, head **883ab7bb**. The review:
`docs/reviews/X17-review.md` (must-fix from line 10, should-fix from 25, notes from 45, rulings from 66). Read it first;
each item states its change.

## Task, part 1 (now)

1. **M1** `stream_transport.py:205-208` raises `FileNotFoundError` on `transport=True` for SYN-001 and CoolProp-HEOS
   (s07) jobs in an installed package (their record files are not in `resources.PACKAGED`). Give those cells a typed
   refusal (an existing code where one fits; a new catalogue code only if none does, logged), and add a test with
   `_checkout_root` set to `None` that would have caught it.
2. **S1 / ruling 1** Lucas F_P at Z_c > 0.292: `transport_out_of_domain(<source>, critical_compressibility, Z_c,
   0.292)` for μ and λ only; a test with a zero-fraction such component (the reviewer measured NaN there).
3. **S2** a multi-component bundle in E1, so S-KG cells are checked bitwise against the core.
4. **N1 / X17-WO3-4** the catalogue `action` wording fix the review gives.
5. **S3** the manifest: E2 cites what it ran; P1 not claimed beyond the evidence (M1); B1 `verified`, not `pass`.

## Task, part 2 (only after the orchestrator sends you the card's outcome; if it has not arrived when part 1 is
committed and checked, report and end)

6. **M2 routing** per the signed option of card `ofs-line07-x17-routing` (A: one-component phase -> S-CP, other
   VAPOR/FLUID -> S-KG, Đ -> S-KG, no fallback, each cell names its source; B: R4's split; C: keep `ASSIGN` and state
   the limitation), with tests, and the ADR text the card names (ADR 0068 X17-A3 sentence for A; ADR 0019 Amendment 20
   corrected sentence for every option, from ruling 5).

**Identity:** a catalogue change re-pins the catalogue sha in its own commit (as before); a `COMPILER_MODULES` file
edit moves the compiler digest: prove x, state values, checks, reasons and outcomes bitwise equal to 883ab7bb (F5
cold/c1/c2, PERF fresh, FB-04) and re-take with cause, or **STOP** if a numeric field, reason or outcome differs.
DECISION X17-FIX-<n> entries.

## Acceptance (judged on this alone)

The new tests pass (M1's with no checkout; S1's refusal; S2's bundle bitwise); `tests/x17` pass; `tests/f4` 0
failures; F0 (`python scripts/corpus_identity.py --check`) PASS; `scripts/registry_builtin.py --check` and
`tests/test_f1_builtin_identity.py` pass; the LINE07 surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`,
`tests/test_m07a_surface_chain.py`) pass at the final head (run them last, once); `tests/test_evidence_manifests.py`;
whole-tree `ruff check .` and `ruff format --check .`; mypy on touched files; codehealth diff summary line. Report the
head SHA, counts and moved digests.
