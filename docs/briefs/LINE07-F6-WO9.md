# LINE07-F6-WO9: F6's close-out (ADR text, manifest, preflight)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first: Evidence
manifest and the harvest, Pre-1.0 policy, Before any push, Cores, Host runs). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6int`,
branch `wp/F6-INT`, from 87c4c96f7. No push. **Never use `git stash`.** Commit named paths only,
trailers `Co-Authored-By: Claude Sonnet 5.6 (your own model's name if it differs) <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log in `docs/F6_DECISIONS.md` (new section "F6-WO9" at the end). Environment, light.sh and
jobrun as in `docs/briefs/LINE07-F6-INTEG.md` (main checkout). Temporary files only in `~/.cache/line07/f6wo9/`.

**Hard budget 110k context.** Read by section with `sed -n`/`grep -n`. Commit at each part. No `src/` change but part 2b's: another that seems needed is a STOP.

**Part 1, ADR text** (one docs commit). Apply `docs/briefs/F6-ADR-amendments.md` (main checkout) as it says, all with status Proposed. Remove "which this
branch does not hold yet" from ADR 0064 Amendment 11's numbering note if Amendment 10 is now there. Do not change an Accepted text. Write the decision-register entry F6-INTEG3-1 owes (link c_21, label `F5-A11`: ADR 0064 Amendment 11, Proposed; next free number R-1129).

**Part 2, the manifest.** `evidence/F6/<full SHA of the code head>/manifest.json`, from `evidence/F6/ab11af66*/manifest.json` (it stays in place as it is),
in the form F5's close-out used (`evidence/F5/`, newest; section "F5-MM" in `docs/F5_DECISIONS.md`):
- Exits E-F6-1 to E-F6-22, all present, each with a test or script run **at this head**, or a citation of another package's manifest where
  `docs/LINE07_WORKORDERS.yaml` (main checkout, `exits`) names one. E-F6-5: 8 equivalent and 1 `legacy_refused` of 9; E-F6-6: 4 of 4; E-F6-10 (a): route
  by the same connection, amounts to rounding (ADR 0065 Amendment 11); E-F6-15: compile 0.598, iteration 1.254, 5 of 5 `VERIFIED` (F6-INTEG3, a44509379; `src/` is unchanged since; host load 7 to 12). An exit whose evidence
  you cannot run or cite is written as it is, never as pass.
- Limitations: `docs/reviews/F6-review.md` ruling 9 and "Not established"; F6-FIX-F1 and -F2; E-F6-15's thin margin and N = 263 not run; no record of
  which start was used; no family at parity.
- `review`: the reviewer ran, M1 to M3 and S1, S3, S4, S5 fixed in F6-FIX; pending the human sign-off, never `reviewed`. No CI yet.
- Harvest rows, `HARVEST_SIZE` and `docs/support-matrix.md` in the same commit.

**Part 2b, limitation L15** (DOCFIX's STOP). Its text says "Linux only"; the platforms are those `docs-site/guide/limitations.md` and `install.md` now give. Correct it in
`src/openflowsheet/messages/catalogue/limitations.yaml` (a text the generators read: the one `src/` change of this work order), re-emit the pages, move the catalogue's sha256 where it is pinned (the T07
`message_entry` fixtures; precedent "F5-MM"), with the proof that only the digest moved. One commit, before the manifest's code head is taken.

**Part 3, preflight**, in this order: `scripts/registry_builtin.py --check`, `scripts/msg_catalogue.py check`, `scripts/doc_pages.py --check`,
`scripts/coverage_matrix.py --check`, `scripts/f6_equivalence.py --check`, `scripts/f6_parity.py --check`, `scripts/f6_heat_capacity.py --check`,
`tests/test_f1_builtin_identity.py`, `tests/test_t08_w2_support_envelope.py`, `tests/test_m07a_harvest.py`, whole-tree `ruff check .` and
`ruff format --check .`, mypy as `scripts/check.sh` calls it. No wide run: the orchestrator runs all test files at your start head now (worktree f6run).

**Acceptance (judged on this alone):** (1) the ADR diff holds the amendments file's text and nothing Accepted changed; (2) the manifest validates, 22 exits present
with evidence at this head; (3) harvest tests pass; (4) preflight clean; `git diff --stat <start>..HEAD -- src` lists `limitations.yaml` only.

**Report (at most 250 words):** head SHA; items 1-4; clauses of Amendment 12 item 4 you corrected; HARVEST_SIZE old -> new; every failing id.
