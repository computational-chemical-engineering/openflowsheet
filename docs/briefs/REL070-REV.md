# REL070-REV: review of the 0.7 release checks before K3 (RP §13 (3), one scoped pass)

`reviewer`. Do not spawn sub-agents yourself. Budget about 150k context. Read `docs/LINE07_RULES.md` (Runs, Cores, Git)
first. You change no code; you write `docs/reviews/REL070-prep-review.md` and commit it by name (prefix `REL070`), no
push. The dispatch message gives the worktree and the head.

**Question.** Would each new check of `release/lines/0.7.json` fail if the thing it names were broken, and is each
statement in the note, the RP amendment and the notes draft what its original says?

Scope, `git diff 4935f8ece..<head>`:
1. `scripts/slice_e2e.py` S-8, `scripts/wheel_data_check.py --x17`, `scripts/f6_equivalence.py --check`,
   `scripts/vs1_audit_preflight.py`, `tests/f6/test_fb04_verified.py::test_tb_2_no_phase_is_declared`, and their tests,
   against `docs/briefs/REL070-line-0.7.md` D-4 to D-6 and L07-SPEC1 (`docs/derivations/L07-SPEC1-rulings.md` §4).
   Attack each with one plausible wrong product, not only with the authors' controls.
2. `release/lines/0.7.json`: the seven new items' commands, legs and counts; the 29 phrases, each true of the tree.
3. RP A-15 (§4.4, §17.8), R-1134 and `tests/test_rel_v17_record.py`. Originals: the `run.json` files, `LINKS` in
   `scripts/m07a_rc.py` (21 links), R-133, R-137, `docs/reviews/V17C3-G17-verdict.md`.
4. `docs/briefs/REL070-notes-draft.md` and L12 in `benchmarks/t08/support_envelope.yaml`. Originals: the F4, F5, F6
   manifests under `evidence/`, the ADRs named, the code.

A statement about a source must be what that source says, not an abstract or a summary of it.
'Not found' is not 'absent': say what you searched. Say how many statements you checked, of about how many, and
which you could not decide.

Rulings asked: (a) WB-2 to WB-4 in `docs/REL070-WB_DECISIONS.md`; (b) whether `f6_equivalence.py --check` must also judge
step 2's own `control_fails` and `non_vacuous`; (c) WA-3 in `docs/REL070-WA_DECISIONS.md`: may the transport refusal lack
`detail.foundation`.

Already run, do not repeat: the acceptance runs in the two decisions files and `docs/LINE07_DECISIONS.md` (grep REL070).
Independent slow runs go side by side in the two `light.sh` slots, each with its own output directory.

Output: must-fix, should-fix and notes, each with `file:line` and the failing scenario; the rulings; what you did not
check. Report at most 250 words.
