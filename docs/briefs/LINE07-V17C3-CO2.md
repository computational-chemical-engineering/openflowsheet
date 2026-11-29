# LINE07-V17C3-CO2: finish the close-out of wp/V17C3 (work-package id by ADR 0059 D3, then the manifest)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it
first). No push, merge, tag, dispatch, LLM session, canary, campaign session or billed call. Never read or touch
`~/.config/procsim/`; never copy the V17 login token (R-116). Never set `reviewed`. Budget about 120k context. Commit
named paths only, messages prefixed `V17C3-CO`, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/v17c3`, branch `wp/V17C3`, HEAD a3737adf, with
**uncommitted work from the previous close-out agent** (see `docs/LINE07_DECISIONS.md`, entry "V17C3-CO stopped"):
`evidence/V17C3/a3737adf…/manifest.json`, harvest rows in `benchmarks/t08/support_envelope.yaml`, `HARVEST_SIZE` in
`tests/test_m07a_harvest.py`, `docs/support-matrix.md`; its generator `/tmp/claude-1000/co/gen.py`. Check
`git status` first. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`.

## Do, in this order

1. **Commit A (isolated, nothing else in it):** in `schemas/evidence-manifest.schema.json` append the single
   alternative `|V17C3` to `properties.work_package.pattern` (before `)$`); add to
   `docs/adr/0059-evidence-work-package-ids.md` a section "## Amendment 1 (2026-11-29, by D3): `V17C3`" stating the one
   added alternative, that it is applied by D3 ("one alternative per id"), that it is additive (every id the previous
   pattern accepts is still accepted), and the commit; update the pinned pattern string in
   `tests/test_evidence_manifests.py` (`test_rid_a01_pattern_is_one_alternative_added` and any other test pinning the
   string; keep the additivity test passing and add `V17C3` to its accepted examples). Stage only those three files.
   Run `tests/test_evidence_manifests.py` (with the uncommitted manifest present it may still fail on other grounds;
   report). Let G = commit A.
2. **Battery at G**, one process: `tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py
   tests/test_evidence_manifests.py tests/test_m07a_harvest.py tests/test_msg_*.py tests/test_doc_pages*.py`
   (with the manifest and harvest edits present in the tree, uncommitted). F0. `t07_reference.py --check`.
3. Move the manifest to `evidence/V17C3/<G>/manifest.json`, regenerate it with `commit` = G and the battery's real
   counts (no "pending" text anywhere), `status: tested`, `review` naming the two reviews and their closures, never
   `reviewed`. Re-run `tests/test_evidence_manifests.py`, `tests/test_m07a_harvest.py`,
   `tests/test_t08_w2_support_envelope.py` and `scripts/t08_support_matrix.py --check`.
4. **Commit B:** the manifest, the harvest rows, `HARVEST_SIZE`, `docs/support-matrix.md` (and nothing else).

## Acceptance

Commit A touches exactly three files; the battery at G passes (report counts; any failure other than an expected
manifest-pattern one before step 3 is a stop); after commit B the manifest tests and the harvest test pass; tree clean.

## Report

A and B shas; G; battery counts; manifest tests after B; F0; `HARVEST_SIZE`.
