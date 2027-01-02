# X28F-FIX2: the repairs of the review, and the manifest

Agent: `sonnet-implementer`, worktree `.claude/worktrees/x28f`, branch `wp/X28F`. Do not spawn sub-agents. Do not push. Context: 150k planned, 200k hard stop.

**Input:** `docs/reviews/X28F-review.md` (d616893b5); its labels are used here. Each correction is written there; build that and no more.

1. **M1,** the link. Then build the site as the workflow in `.github/workflows` does, in strict mode, if its tools are in the environment; else say so.
2. **M2,** in the changelog, `docs-site/guide/limitations.md` and the design note's row. The words of the review, its numbers, no 8 %.
3. **S3** (a test), **S4** (`> 0` in place of the two exact counts), and the one assertion for survivor 2 of section 7.
4. **N1, N2** in the design note. **N3,** the notice's text in its source, with what is generated from it (message pages, the two `message_entry` fixtures: the digest only).
5. **Not S1, not S2:** they change the rule that the signed card names. No change in `src` but the notice's text in the catalogue. If anything else in `src` seems needed, stop and report.
6. `docs/X28F_DECISIONS.md`: what was repaired; S1 and S2 stand as open, for the user.
7. **Manifest last,** `evidence/X28/<commit>/manifest.json`, `status: tested`, never `reviewed`. The id `X28` is in the schema's pattern; the scope says: the solver faults X28-F1 to F5 and F3, branch wp/X28F; the optimiser's package X28 is not in it. Pattern: `evidence/X27/04e5bc0d547c729075a2109caba82d78bb917de1/manifest.json`. Sources: `docs/X28F_DECISIONS.md`, the review. A number from an older commit is named with that commit. Limitations, at least: S1 with the review's numbers; the trace fault with M2's; 125 of 400 rough starts still fail; a failed run takes longer; `ACTIVE_SET_CYCLING` of section 7 of the note; CI at the head has not run; no human sign-off. Then `benchmarks/t08/support_envelope.yaml` (after the last entry), `HARVEST_SIZE`, `python scripts/t08_support_matrix.py --emit`.

**Checks:** `tests/test_x28f_hold_blocked.py`, `tests/f6/test_cold_recycle.py`, `tests/f6/test_held_set_routing.py`, `tests/f6/test_repropagated_start.py`, `tests/test_t07_w5e_application_results.py`, `tests/test_msg_*.py`, generator checks, manifest, harvest and envelope tests, `tests/test_case_census.py`, F0, registry check, ruff, mypy. Root `.venv/bin` first on PATH, `PYTHONPATH=src`, `~/.cache/line07/light.sh`, at most 2 cores, test folders below `~/.cache/line07/pt/`. No absolute local path in new text.

**Report:** at most 150 words.
