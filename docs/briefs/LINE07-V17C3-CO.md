# LINE07-V17C3-CO: close-out of wp/V17C3's build (evidence manifest `tested`, harvest, battery)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it
first; it binds you). No push, merge, tag, dispatch, **no LLM session, canary, campaign session or billed call**.
Never read or touch `~/.config/procsim/`; never copy the V17 login token (R-116). Budget about 120k context. Commit
named paths only, messages prefixed `V17C3-CO`, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/v17c3`, branch `wp/V17C3`, HEAD a3737adf. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`.

## Task (complete spec)

Write the build's evidence manifest `evidence/V17C3/<G>/manifest.json` with `status: tested` at a clean commit G
(the branch head after any harvest edit; follow X06's close-out: `docs/X06_DECISIONS.md` lines 546-560, and the
manifest form of `evidence/X06/1a2782d1a9e8c79d21692d20ce9872e391e10931/manifest.json`: keys `work_package`,
`commit`, `requirements`, `status`, `inputs`, `commands`, `checks`, `artifacts`, `limitations`, `review`). Content:
- `work_package` `V17C3`; `requirements`: the registration's assertions this build establishes (A1-A21, A23, A25-A28;
  A22 and A24 need the billed campaign and its verdict and are listed as limitations, not checks).
- `checks`: each acceptance line with its real numbers from `docs/V17C3_DECISIONS.md` and
  `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_DECISIONS.md` (WO-1 to WO-5 and FR entries), re-run where the
  manifest test needs a command it can execute.
- `limitations`: no campaign has run; G17 not judged; the four errata (1a-1d) and the FX-14 reading; CAN-c1 pending.
- `review`: the two reviews (`docs/reviews/V17-c3-registration-review.md`, `docs/reviews/V17C3-build-review.md`) and
  their closure (fix rounds 75864a47 and a3737adf). **Never set `reviewed`** on the package (CLAUDE.md).
- Harvest: if `tests/test_evidence_manifests.py` or `tests/test_m07a_harvest.py` require the new manifest's
  limitations and non-pass checks to be harvested (`HARVEST_SIZE` and the harvest table, as X06 did), do it in the
  same commit and state the new `HARVEST_SIZE`.

## Acceptance (judged on this alone)

The battery in one process: `tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py
tests/test_evidence_manifests.py tests/test_m07a_harvest.py tests/test_msg_*.py tests/test_doc_pages*.py` passes
(report passed/skipped/failed); `ruff check` and `ruff format --check` on the files this branch changed
(`git diff --name-only 11da877b HEAD -- '*.py'`) clean; F0 PASS; `t07_reference.py --check` passes. The tree is clean
at G and the manifest names G.

## Report

G; manifest path and its `status`; check count; harvest change; battery counts; ruff; F0.
