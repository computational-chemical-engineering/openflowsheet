# LINE08-TX-WO2c: the start step, the band's scale, the floor of gross

Build lane, `opus-engineer`. Worktree `.claude/worktrees/tx`, branch `wp/TX` (wp/D08-TX3 is merged in; start from its head and name it in the log). Other engineers work in other worktrees; touch none. Do not spawn sub-agents, do not push.
**Budget: 200k tokens planned, 300k hard stop** (then commit what is complete, write where you stopped, end). Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`.

**Task.** Row WO2c of `docs/design/TX-design.md` section 9, whole: its files, its pass, must-fail and no-change columns are the acceptance. It repairs what TX-WO2b missed.
**Read:** the texts marked R3 in 2.2, 2.5, 2.6, section 3 and section 13; `docs/TX_DECISIONS.md` "## TX-WO2b"; `src/openflowsheet/dynamic/{stepper,run_state,slope,search,reader,ledger,regroup}.py`; `tests/tx/{test_cubic_drum,test_registered}.py`. The design's trial copy `~/.cache/line07/d08txr3.CLXU` shows one way; it is not to be merged.
What the check of these rulings changed, if anything, is in the note already or at the end of this brief.

**Order of commits.** (1) the start step with `GroupRecord.jump`; (2) the longer look at an entering component; (3) S_g; (4) the floor in the loop and `closure_worst`; (5) the tests' own treatment and the two strict xfails go. After each, `tests/f7` under `bdf.fixed1` is unedited and bit-equal.
**Not here:** the certificate's checks and notices (WO6), resume (WO7), the policy members: TX-WO3 builds the policy on `wp/TX-WO3` at this moment, so give the start step's 1e-3 and 10, `event_noise` and the 10 weights as settings in one place, and do not touch `orchestrator/`, `weights.py` or the schemas. F7-FIX-B's three items stay out.

**Stops.** A pass line that fails: look for the cause for at most 60k tokens, write the numbers down and report. A registered number of G2 that moves by more than the event bands explain. A rule of the note that must change.
**Checks.** `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH`, `PYTHONPATH=src:tests/tx:tests/f7:tests`, OPENBLAS, OMP and MKL threads 1; runs through `~/.cache/line07/light.sh`; tests that stay in the suite add at most about 3 minutes, the rest as measurements in the log; at the end `ruff check .`, `ruff format --check .`, `mypy`, `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base <your start> --head HEAD`, `python scripts/doc_pages.py --check`, then `tests/tx`, `tests/f7` and `tests/test_msg_*.py` once on the clean tree. **The orchestrator does the wide run and the prepush.** Known red: `t07_reference`, `test_t08_w2_description_reviews`.
Faults only in scratch copies (own folder by `mktemp -d -p ~/.cache/line07`); no commits while tests run; stop only your own processes, by id; no waiting loop in a second shell. DECISION, MEASURED and FINDING lines in `docs/TX_DECISIONS.md` as TX-WO2c-n. Register numbers R-1331 to R-1335.
Commits prefixed `TX-WO2c`, named paths, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes.
**Report (200 to 300 words):** the drum as built first (end, rejections, E_S and E over the nominals, at three tolerances); the other cases; must-fail; bit equality; largest `jump`; decisions; not verified.
