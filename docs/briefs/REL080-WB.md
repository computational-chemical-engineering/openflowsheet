# REL080-WB: amendment A-18, limit L12, the tests' line lists, stale texts (sonnet-implementer)

Do not spawn sub-agents yourself. Planned 130k context, hard stop 200k: commit what is complete, write where you stopped, end. Read `docs/LINE08_RULES.md` and through it `docs/LINE07_RULES.md`, then
`docs/briefs/REL080-line-0.8.md` D-2, F-4, sections 4, 6 and 7: they are the specification. Worktree and branch: given at launch (from wp/REL080). Commit named paths, prefix `REL080`, no push. Log
choices in `docs/REL080-WB_DECISIONS.md`. Runs through `~/.cache/line07/light.sh`; independent files side by side. No commit while tests run in the tree. No em dashes. A check is never made to pass by relaxing it.

One commit per item:
1. **W-4.** A-18 (section 4 of the note, word for word) into RP `docs/derivations/release-procedure.md` §4.4 and §8, its record as §17.11 in the form of §17.8; register entry **R-1464**, status as below. `tests/test_rel_v17_record.py` for the lines 0.7 (n = 21) and 0.8 (n = 33). Leave `release/acceptances.md` alone.
   Both cards are answered A and verified
   (2026-12-30): all of A-18 is accepted, so the register status is "accepted, 2026-12-30, cards `ofs-08-rel080-v17-carry` and `ofs-08-rel080-standing`". T10's test is REL080-WA's.
2. **W-5.** L12 in `benchmarks/t08/support_envelope.yaml`: no agent has used what 0.7 and 0.8 add; its numbers against `docs/reviews/V17C3-G17-verdict.md`. In the same file `:12711`: ADR 0066 Amendment 2 is
   Accepted (`docs/adr/0066-F7-problem-ir-run-kinds.md:521`), not Proposed. Then the generated pages by their generators.
3. **W-6.** `tests/test_rel_evidence_manifest.py:102` and `tests/test_rel_junit_cases.py:231` name line 0.8; the latter covers `L08-LINE`, with one count changed as a control.
4. **F-4's texts.** `docs-site/guide/interfaces.md:124` (an optimisation and a run in time resume, a simulation does not: L-F7-2), `docs-site/guide/limitations.md` (the row on dynamics), `docs/m03-ipopt-audit.md`
   (ADR 0032 Amendment 2 is Accepted). `README.md:31` and `messages/catalogue/records.yaml:412` (in `src/openflowsheet/`) promise items for 0.8. Card `ofs-08-x11-rest` A
   (verified 2026-12-30) puts them in 0.9: README "(estimation of properties and fetching them from the web are planned for 0.9)"; message "Fits of other forms are planned for release 0.9." with its generated pages. Check each new sentence against the code, not against the note.

Acceptance: `tests/test_rel_*.py`, `tests/test_t08_w2_support_envelope.py`, `tests/test_m07a_harvest.py`, the message and doc page tests of the files you moved; the `--check` of every generator over them; ruff over the
tree. If the catalogue's digest moves, its fixtures are taken again by their generator in their own commit. Report 200 to 300 words: commits, last lines of the runs, how many statements you checked against their source and which you could not.
