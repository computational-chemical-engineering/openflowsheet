# LINE08-REL071-H: ledger, release notes, manifest and step 18 for 0.7.1 (RP §9.2 steps 3 to 7)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE08_RULES.md`. Worktree `.claude/worktrees/rel071`, branch `wp/REL071` (head 3881d57dd). No tag, release, publish, push, merge or workflow dispatch; no edit of `release/acceptances.md`, of D2.4 paths or of records. Commit named paths, messages prefixed `REL071`, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. **Budget 130k tokens per part, hard stop 200k.**

**Procedure and precedent:** `docs/briefs/REL070-H.md` items 1 to 6 (read REL070 as REL071, the values below), and what its engineers did: `docs/REL070_DECISIONS.md` (grep `H1`, `notes`, `ledger`) with their commits. C = `2944a87e01bf57dda23bac44a46f7e89058be474`, K3 = `ea2eab989b695a7b81a351503e7991c8261778cf`, J = `905fdb06db1ed7da29df373cbb9966ac3cc93579`; CI runs 51787632555 and 51787649989; verdicts `docs/reviews/REL071-verdicts.md` (3881d57dd).

**Part A, now (items 1 and 2):**
1. Ledger: `docs/requirements.yaml` from the verdicts, with `tests/test_rel071_ledger.py` modelled on `tests/test_rel070_ledger.py` (baseline: v0.7.0's released ledger). The control (V14 to PASS) must fail.
2. Notes: the `## v0.7.1` section of `CHANGELOG.md` in the house form, short: a patch. It must hold the six items of "Question 4" of the verdict document and the sentences of F-2 and F-4, the 29 phrases of the line file each word for word and exactly once ("no W27 claim in 0.7.0" included, DECISION K3-2; beside it in other words that 0.7.1 does not claim W27 either). Say plainly: what was wrong, in which release (0.7.0 only), what to do (install 0.7.1, solve `std.*` flowsheets of 0.7.0 again), that `validate` does not see it, that a parameter of another kind with the same dimension is refused too, and that no agent run was made for 0.7.1.
   Every number from the records at C, not from 0.7.0's notes. `PENDING(F1)` only where the text quotes the date of the `V14 (b)` answer. No em dashes in new prose but in the house heading form. Run every test that names CHANGELOG, README or the line file.
   **Then stop and report.** Name the tests that fail only for the missing answer.

**Part B, after the orchestrator has written the row `V14 (b)` (a fresh engineer; items 3 to 6):** fill `PENDING(F1)`; H1 with `scripts/release_evidence_manifest.py --line 0.7 --commit <C> --k3 <K3> --ci-run 51787632555 --ci-run 51787649989 --tmp <a folder outside the repository>` (DECISION K3-3); H2; step 18 must end `v0.7.1 tag may be proposed: YES`; H3.

**Stops:** as in REL070-H.md. **Environment:** `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src:.:scripts`, threads at 1; tests through `~/.cache/line07/light.sh`.
**Report (20 lines):** commits, test counts, what is pending, any claim you could not find in a record.

## Part B: the state it starts from (2026-12-25 21:10Z)

- The row `V14 (b)` is in (wp/REL071 02ae36ff4, card `ofs-08-071-release` A, VERIFIED, signed 2026-12-25T21:05:41Z). `--lapses` shows seven `stands`; `release_gate.py --line 0.7 --rc <C>` has one reason left, the manifest.
- `PENDING(F1)` in `CHANGELOG.md` (lines 41 and 70) becomes `2026-12-25`, the date of the row. Print the `--markdown` table again and replace the table by it. No `PENDING` may remain. The heading carries the date 2026-12-25 in the house form.
- H1 needs a clean commit; the manifest is committed alone. `evidence/REL071/<C>/manifest.json`. Then H2, step 18 (log to `evidence/REL071/<C>/artifacts/step18-H2.log`, git-ignored, its SHA-256 in the log), H3, step 18 again at H3.
- Run afterwards every test that names CHANGELOG, README, the line file or the ledger, and `python scripts/prepush.py --base v0.7.0` in a clean detached worktree at the head only if it takes no input a release branch lacks; else say so. Not pushed: the orchestrator pushes.
