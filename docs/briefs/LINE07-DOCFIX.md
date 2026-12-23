# LINE07-DOCFIX: errors still in the public pages after the documentation audit

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/docfix`, branch `wp/DOCFIX`, from dc2f191e5
(wp/F6-INT; it is merged back there before F6's CI run). No push. **Never use `git stash`.** Commit named paths only, trailers `Co-Authored-By: Claude Sonnet 5.6 (your own model's name if it
differs) <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`, one thread, through `~/.cache/line07/light.sh`. Temporary files only in `~/.cache/line07/docfix/`. **Hard budget 100k context**; at the budget commit, report, end.
Log: a section "LINE07-DOCFIX" at the end of `docs/REL070_DOC_AUDIT.md` (the table, below).
 Source: hub's blind test of 2026-12-23 (two reviewers on `docs-site/` around 76ccd4821), relayed by
message. The findings are leads, not facts: **check each in the code first**, repair the ones that hold, list the ones that do not. Line numbers are at 76ccd4821^.
Rules: `docs/LINE07_RULES.md`. Search every page for the same claim. Generated pages are repaired at their source and re-emitted.

MUST
1. `guide/limitations.md` and `index.md`: "tearing with safeguarded Anderson acceleration and restart". Anderson and its restart are library-only (`docs/recovery-edges.yaml` E1, support matrix L43); loops
   resolve to `newton_tear`, no offered policy requests `anderson`. **Confirmed** at 4a97dff1e+ (`messages/catalogue/limitations.yaml:381`).
2. `guide/limitations.md` ("Human review ... pending in every evidence manifest") and `index.md`: `evidence/K01/b44dea0e*/manifest.json` carries the user's numerical sign-off of 2026-09-23. **Confirmed**;
   count the manifests that carry one. This is a statement about the user's own review: propose the wording, keep to what the manifests say (the signer states that it is no guarantee),
   as a **separate last commit** that touches nothing else, so that it can wait for the user (the orchestrator files the card).
3. `guide/concepts.md:31`: "the `optimization` task is not offered through the application". `application/validation.py:112`, `local.py:388-413`, `cli.py:1067` handle it, and `limitations.md` says otherwise; the
   status table lacks `READY_FOR_OPTIMIZATION`. **Confirmed** for `validation.py`.
4. `guide/plugins.md`: other kinds "checked only to be an object": false for `unit_model` and `property_method` (`registry/__init__.py:252-291`); a bad one is quarantined.

SHOULD
5. Platforms list Linux only; `install.md` and the matrix also give Windows x86-64 and macOS arm64 with limits.
6. "every call" is audited: a 401 is not (`bindings/mcp_http.py:16-19`).
7. `guide/property-bases.md`: `pr-c1-v1` "vapour only" (`pr_c1.py:777`, matrix L42).
8. `guide/plugins.md`: notices also go into the run evidence (`run/evidence.py`).
9. `derived_quantity` with phase candidates gives `construct_unavailable`.
10. The support matrix (U02) and the generated units page miss the `std.*` units.

Acceptance: a table finding -> evidence (`file:line`) -> repair or "does not hold"; `scripts/doc_pages.py --check`, `tests/test_msg_docs.py`, the docs-site and support-matrix tests, ruff clean; no `src/` change
besides text the generators read.

A user-visible statement you write is as narrow as its evidence. A pinned digest, `src/` numerics or an Accepted ADR text that would have to move is a STOP on that item.

**Report (at most 250 words):** head SHA; the table in one line per item; item 2's old and new wording verbatim, with the number of manifests that carry a sign-off; failing ids.
