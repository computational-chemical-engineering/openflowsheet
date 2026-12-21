# LINE07-W3-HR1-WO: the verifier reads held roots on their branch; (γ) compares read branches

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`
(code-health rule; pre-push lint rule: whole-tree `ruff check .` and `ruff format --check .`, DECISION LINE07-PUSH-LINT-1).
Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head **a0e193cf**. Commit named paths
only, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. No push. Env: `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`, `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`.

**Task.** Implement work order W3-HR1-WO exactly as written in `docs/derivations/W3-round1-rulings.md` §16.6 (steps 1-6,
assertions HR1.A1 to A8), on the ruling §16.2-16.5 (read those sections; §16.1 holds the measured table HR1.A2 registers).
Two commits: Part A ((γ) on read branches) then Part B (the verifier's reads), each with its tests. No file under `phase/`,
`methods/`, `material/`.

**Established facts.** At cf8664c7 `tests/x09` has 4 failing `BELOW_THE_BOX` cases (CH4 PH 1e5, 5e5, 1e6 Pa; CH4 PS 2e6 ->
5e5 Pa): the route stores root 0, the core 2, with one root at the answer. Rejected and measured (do not retry): changing
`multiphase._one_phase` or `_opening` to store the declared branch (breaks `test_x09_s1_no_saturation_exits_early` N2 1e6,
Ar 4e6 and turns compressor-PS1 FAILED via `claim_unbound(root)`). The specifier pre-validated the new (γ) clause: 174 of 174
on tests/x09 + the FL1 file. Probes and variant diffs: `~/.cache/line07/w3hr1/`. The label reaches no replay identity,
certificate field or digest (§16.5), so no pin may move.

**Acceptance (judged on this alone).** `tests/x09` 118 passed; `tests/w3` + `tests/f6` 855 passed, 3 xfailed; `tests/f5`
689 passed, 1 skipped, 13 xfailed; `tests/x08` at cf8664c7's counts (measure them first); surface suites 2555 passed,
28 skipped; F0 PASS (`scripts/corpus_identity.py --check`); `COMPILER_SHA256_PIN` and every pinned digest unmoved;
whole-tree ruff check and format clean; `codehealth diff --base main` reported. The pre-fix controls of HR1.A4-A6 measured
at the parent commit and logged. A moved byte, pin or digest, or an existing test whose outcome changes: STOP, commit
nothing for that part, report. HR1-Q2's counter probe (count recorded) is in scope if it fits; HR1-Q3 is not.

Log `## W3-HR1-WO` in `docs/W3_DECISIONS.md` with every number. Run long suites through a script that writes the log to
a file and prints one summary line. Report 200-300 words: commits, each acceptance number, the pre-fix controls, the step-5
list's count, anything left over.
