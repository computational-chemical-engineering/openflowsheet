# LINE08-F7-WO1: kinds, metadata and the map type

Build lane, `opus-engineer`. Rules: `docs/LINE08_RULES.md` (and through it `docs/LINE07_RULES.md`). Worktree `.claude/worktrees/f7`, branch `wp/F7` from `main`, with
`wp/REL070-after` (91c450c4e) merged in first. Do not spawn sub-agents yourself. Budget 100k; at the cap commit what is complete and say where you stopped.

**Task.** `docs/design/F7-refresh.md`, the section "F7-WO1, ready to run": its items 1 to 8, its "Not in WO1" and its *Acceptance* are the specification, word for word. Read also ADR 0066 D3, D4 and Amendment 1's
clauses A-1 onward in the note's section 2 as far as items 1 to 8 use them.

**Facts.** ADR 0066 is Accepted with Amendment 1 (2026-12-24, card `ofs-08-f7-adr-0066` A); start the branch from a commit that has it. Also correct the comment above `JobOperation` in
`application/jobs/model.py` (it announces `solve_resume`; ADR 0066 D14 as amended replaces it), if that moves no digest. The note was written on 2026-12-22 against `main` before 0.7.0: check each `file:line` before you rely on it, and log a moved anchor. The pins that move (the registry digest and what depends on it) are re-taken in their own
commit with the cause named; any other moved pin is a stop.

**What not to do.** No compiler change, no `dynamic/` package, no unit. No default that makes an existing metadata document change: E-F7-12 is exact.

**Acceptance.** The note's *Acceptance* for WO1 (E-F7-7, E-F7-12 and its counts); F0 (`scripts/corpus_identity.py --check`); the surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`);
`tests/f6`; `tests/test_f1_builtin_identity.py` and `scripts/registry_builtin.py --check`; `codehealth diff` with no unexplained rise; whole-tree ruff. Wide runs only through `~/.cache/line07/wide.sh`, in the background.
Decisions go into `docs/F7_DECISIONS.md`. **Report (200 to 300 words):** each acceptance number, the pins moved with their cause, DECISIONs taken, what is left.
