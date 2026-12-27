# REL070-FIX: the fix round after `docs/reviews/REL070-prep-review.md`

`opus-engineer`, worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rel070a`, branch `wp/REL070-WA`. Do not
spawn sub-agents yourself. Budget about 150k context; at the cap commit, write where you stopped, end. Read
`docs/LINE07_RULES.md` (Runs, Cores, Git), then the review whole: its *Corrections* are the specification.

One commit per group, messages prefixed `REL070`, named paths, no push:

1. **M1** `scripts/f6_equivalence.py` `_eq3` and **M2** `scripts/vs1_audit_preflight.py` `unaudited`, as the review
   writes them, one flipped-record test per clause. Then plant the reviewer's two faults again (probes and logs in
   `~/.cache/line07/rel070rev/`): both scripts must now exit 1. RP §6.11's rule on `unsupported` rows does not change.
   **S2**: the script gets `--rc DIR` in the way `junit-cases` has it (`scripts/release_rc.py`), and `VS1-AUDIT`'s
   command passes `--rc $RC_OUT`; show that the runner substitutes it and that the rows land in the record.
2. **Line file** `release/lines/0.7.json`: **M3** (phrase 14, the review's text, also in the notes draft), **S1** (the two
   template cases; read both counts in a CI junit file first, run 51290307404, `~/.cache/line07/rel070/junit` if they are
   there), S2's command. The note `docs/briefs/REL070-line-0.7.md` follows (D-5 table and EQ-3, D-6, D-7 row 14), and
   says that the review asked for it. The A-15 slip: `0.3.json` has no `gates`, so "the lines 0.4 to 0.6" where A-15
   speaks of `gates.V17.documents` (RP §4.4 and §17.8, the note's section 4); state that 0.3 carried `v17-c2` too, if
   the RP says so.
3. **L12** (**S4**): both documents as evidence; regenerate what depends on it with the generators, `--check` clean.
4. **Notes draft**: S3, S5 (with STAB1's two recorded misses), S6, S7, S8; the undecided "two heaters in series" against
   its finding; one sentence with X17.B1's number (reported, not gated; read it in the X17 manifest or record, not in the
   review). Each corrected statement is checked against the original, not against the review.

Do not touch: version strings, `README.md`, the envelope's header and harvest rows, `HARVEST_*`, `docs/LINE07_*` (another
agent works on those in `wp/REL070`). Log choices in `docs/REL070-WA_DECISIONS.md`. Where you disagree with a correction,
say so with the evidence and leave that item.

Acceptance: `f6_equivalence.py --check` PASS, exit 0; `vs1_audit_preflight.py` PASS with 2 certificates; both planted
faults exit 1; `tests/test_rel_*.py`, `tests/f5/test_vs1_audit_preflight.py`, `tests/f6/test_equivalence_run.py`,
`tests/f6/test_templates.py`, `tests/test_t08_w2_support_envelope.py`, `tests/test_t07_w5e_application_results.py`,
`tests/test_msg_*.py` and `tests/test_doc_pages.py` pass; the loader as in the note's section 8; `ruff check .` and
`ruff format --check .` clean.

Runs: `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src`, one command per
`~/.cache/line07/light.sh` slot, both slots side by side; test files through
`bash ~/.cache/line07/parfiles.sh <tag> 2 <files...>`. Scripts of your own: about a minute. Report at most 250 words.
