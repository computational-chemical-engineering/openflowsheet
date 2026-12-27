# LINE07-F5-MM: merge main, X11-T1 and PRISMA-WO4 into wp/F5-W3, re-pin, re-take F5's manifest, preflight

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first:
Pre-1.0 policy, Code health, Before any push, Host runs). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f5w3`, branch `wp/F5-W3`, from ae5b5faa (the branch's head). No push. **Never use `git stash`.**
Commit named paths only, trailers `Co-Authored-By: Claude Sonnet 5.6 (your own model's name if it differs) <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log in `docs/F5_DECISIONS.md` (new section "F5-MM" at the end). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`. Temporary files only in `~/.cache/line07/f5mm/`. Several agents work at the same time, each in its own
worktree: touch no other worktree.

**Hard budget 110k context.** Read by function or section with `sed -n`/`grep -n`, never a whole large file or log. Commit at
each step. **Wide run:** once, at the final code head, only through `~/.cache/line07/wide.sh <tag> <test dirs and files>`, started
in the background from your worktree: it waits for one of two shared slots, runs two parallel parts plus F0 and prints one line
(details in `~/.cache/line07/<tag>/`). Before it, run only the test files you touch, one process.

**Part 1, merges** (merge commits, no squash, no push). `git merge --no-ff main`, then `git merge --no-ff wp/X11-T1` (b54fc919), then `git merge
--no-ff wp/PRISMA-WO4` (6e23415e; a rights row and an extract, no digest moves expected). Seven files conflict in the first, all additive on both sides or a digest:
- `benchmarks/t08/support_envelope.yaml`: keep both sides' harvest rows (X17's and F5's); `docs/support-matrix.md` is re-emitted by its
  generator, never merged by hand; `HARVEST_SIZE` in `tests/test_m07a_harvest.py` keeps both comment histories and the sum the test computes.
- `COMPILER_SHA256_PIN` in `tests/f6/test_structure_v2.py`: both histories kept; the new pin is the digest the merged tree gives, with its
  cause line: main's modules as at 76f2c644 with F5's `phase/` changes, old 86e9df42 (F5) and 76f2c644 (main).
- the two T07 `message_entry` fixtures: the merged catalogue's sha.
- `tests/test_perf2_reconstruct.py`: both `*_MOVED` tables kept, plus one for this merge.
Precedent for wording and method: "X17-MM" in `docs/X17_DECISIONS.md`. **Every re-pin needs its proof that only the digest moved** (with the
old compiler digest forced, the old pins pass; F0 has no moved case). A value, x, check or outcome that moves is a STOP: report it.

**Part 2, the manifest.** `evidence/F5/<full SHA of the merged code head>/manifest.json`, taken as `docs/briefs/LINE07-F5-WO6.md`
(main checkout) describes, from 1e44280c's manifest, with these changes:
- E-F5-2 stays **fail**, value "75 of 82 identical; the 7 others are all the corpus's restarts after `phase_disappeared`" (ADR 0064 Amendment 10-1,
  Accepted 2026-12-22); E-F5-3 and E-F5-5 as they are, citing Amendment 10-2 for the parts moved to 0.8.
- The limitation "Open (a) of F5-W5b" is removed: F5-FIX M-2 closed it (section F5-FIX). Open (b) stays (X21), with F5-FIX's note for X21.
- `review`: reviewer ran (`docs/reviews/F5-review.md`), M-1 to M-3 fixed in F5-FIX; pending the human sign-off, never `reviewed`.
- Runs: F5-FIX's wide run at 5953a5c9 (227 files, 5030 passed, 37 skipped, 25 xfailed, 0 failed, F0 PASS) and yours below. No CI yet.
- `compiler_sha256` history to the merged pin.
1e44280c's manifest stays in place as it is. Harvest rows, `HARVEST_SIZE` and the support matrix in the same commit (LINE07_RULES
"Evidence manifest and the harvest").

**Part 3, preflight**, in this order: `scripts/registry_builtin.py --check`, `scripts/msg_catalogue.py check`, `scripts/doc_pages.py --check`,
`scripts/coverage_matrix.py --check`, `tests/test_f1_builtin_identity.py`, whole-tree `ruff check .` and `ruff format --check .`, mypy as
`scripts/check.sh` calls it. Then one wide run at the final head:
`~/.cache/line07/wide.sh f5mm-wide tests` (the whole `tests` directory: this head goes to CI; start it in the background).

**Acceptance (judged on this alone):** (1) the three merges in, `git log -3 --merges`; `git diff main...HEAD --stat -- src` lists F5's files and the rights register only;
(2) every pin moved, old -> new, cause, proof; (3) the manifest validates, exits E-F5-1 to -13 present, results as above; (4) preflight clean and
the wide run with 0 failed, F0 PASS. Name every failing test id, also one you believe is caused by this host's environment.

**Report (at most 250 words):** head SHA; items 1-4; HARVEST_SIZE old -> new.
