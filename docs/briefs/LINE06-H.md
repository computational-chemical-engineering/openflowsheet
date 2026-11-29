# LINE06-H: ledger, release notes, H1, H2 and step 18 at H2 for 0.6.0 (RP §9.2 steps 3-7)

Build lane, opus-engineer. **Do not spawn sub-agents yourself.** Rules: `docs/LINE06_RULES.md` (read it first; it
binds you). No tag, release, publish, push, merge or workflow dispatch. Budget about 150k context: if you near it,
commit what is complete, log where you stopped, and end. Commit named paths only, messages prefixed `REL060`,
trailers on every commit:
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report at most 25 lines.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rel060`, branch `wp/REL060`, HEAD **44d3874f**.
Line 0.6, package REL060, **C' = `139a20e774ee45c506a7577414f01231e12b5b42`** (K3' 8583730c, J' 412dd30b). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src` (add `:scripts` where a test needs it);
pytest-xdist is not installed (no `-n`). No D2.4 path may change after C' (`src/ schemas/ benchmarks/
requirements*.lock pyproject.toml MANIFEST.in README.md LICENSE NOTICE`): check `git diff --name-only <C'> HEAD`
before every commit.

## Facts established

- Verdicts `docs/reviews/REL060-verdicts.md` (a00b64a7, Judged 2026-11-29): 15 PASS; V14 FAIL (b), X31 FAIL (c);
  none BLOCKED. Same shape as 0.5.1 (`docs/reviews/REL051-verdicts.md`). Findings F-1, F-2 are answered (below);
  **F-4 binds the notes**: CHANGELOG `## Unreleased` has no F2 or F8 entry; `## v0.6.0` must add them and carry the
  line's "what it is not" phrases (the verdict counts 26) once each. F-5, F-6, F-7 (README wording) are deferred to
  0.6.1: do not touch README.md. F-8 needs nothing.
- Standing acceptances (`release/acceptances.md`, 44d3874f): `--lapses` at C' gives all seven `stands`: V14 (b) (the
  user, 2026-11-29, "Accept V14 (b) for 0.6."), X31 (c), Claim set, V17 carry (the user, 2026-11-29, "Carrying v17-c2
  for 0.6.0, with v17-c3 the first item for 0.7. Make sure it is done then."), M02 N1, M03 N1 (card
  `ofs-rel060-m03n1`), coolprop and lca licences.
- RC record `docs/REL060-rc-record.md` (71 rows), records under `evidence/REL060/<C'>/`, generator
  `evidence/REL060/<C'>/tools/make_record.py.txt`; tree record 9a01c49e; lapse report c9e35754.

## Do (0.5.1's recipe: `docs/REL051_DECISIONS.md` entry "2026-11-23: ledger, notes, H1, H2, step 18 at H2"; the long
form is 0.5.0's brief `/home/eajfpeters/Code/OpenFlowsheet/.git/codehealth/briefs/REL050-H.md` and RP §9.2, §10, §11)

1. **Ledger** (RP §9.2 step 3, RP.S17): `docs/requirements.yaml` from the verdicts at C', with
   `tests/test_rel060_ledger.py` modelled on `tests/test_rel051_ledger.py` (baseline: the v0.5.1 released ledger);
   run it, and the control (V14 to PASS) must fail. One commit.
2. **Notes** (RP §10, RP.S10): `CHANGELOG.md` `## v0.6.0` built from `## Unreleased` plus F2 (ADR 0062) and F8
   WO1-WO3, WO5 (ADR 0067) entries (F-4; sources `docs/F2_DECISIONS.md`, `docs/F8_DECISIONS.md`, the ADRs' decisions;
   claim nothing 0.6.0 does not ship), the `--markdown` table, the RP.S10 lines (V14 (b) 2026-11-29, X31 (c)
   2026-10-30), the standing rows, and each "what it is not" phrase once. Keep the house heading form (0.5.1 F-9).
   Run the notes tests. One commit.
3. **H1** (RP §11): the release manifest `evidence/REL060/<C'>/manifest.json` generated `tested` at a clean commit G,
   as 0.5.1 did; exit 0 with every check passing. If a check fails on a wording or record cell (0.5.1's RC-record
   step-1 status word), fix the source cell and regenerate from the committed generator, log it as a DECISION, and
   re-run; a substantive failure is a stop.
4. **H2** (RP §6.8, §9.1, RP.S16): mark any manifest-conditioned ADR on its stated condition; if none, H2 = H1.
5. **Step 18 at H2** (clean tree): `scripts/release_gate.py --line 0.6 --rc 139a20e774ee45c506a7577414f01231e12b5b42`;
   the last line must be **`v0.6.0 tag may be proposed: YES`**. Save the log under
   `evidence/REL060/<C'>/artifacts/step18-H2.log` (git-ignored) and record its SHA-256.
6. Log one dated entry `## 2026-11-29: ledger, notes, H1, H2, step 18 at H2` in `docs/REL060_DECISIONS.md`, with
   commits, test counts, the manifest's summary line and SHA-256, and step 18's last line.

## Stops (RP §12; report, do not choose)

Step 18 not YES; an H1 check failing on substance; anything needing a D2.4 change, a test or tool edit beyond the new
ledger test, or a record re-take; a verdict row the ledger cannot express. Never read or touch `~/.config/procsim/`;
never copy the V17 login token (R-116).

## Report (at most 25 lines)

Commit shas per step; ledger test counts and control; notes test counts; H1 summary line and SHA-256; H2; step 18's
last line and log SHA-256; D2.4 check; any DECISION or stop.
