# LINE07-F6-WO7b (last part): Q5.A11's registered cases and the dormant `pv` refusal (plan steps 6, 8)

Build lane, `opus-engineer` (phase logic at the opening; the F6 reviewer reads it). **Do not spawn sub-agents yourself.**
Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read first: Pre-1.0 policy, Code health, Before any
push, Host runs). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6wo7`, branch `wp/F6-WO7`, continue
from its head b8b45106 (F6-WO7b4). No push. **Never use `git stash`.** Commit named paths only, trailers
`Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. Log choices as `DECISION F6-WO7b-n` (from 14) in
`docs/F6_DECISIONS.md`, section "F6-WO7b (last part)". Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1
MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`. Temporary files only in `~/.cache/line07/f6wo7b/`.

**Hard budget 100k context.** Read `docs/F6_DECISIONS.md` section "F6-WO7b4" only; code by function with
`sed -n`/`grep -n`; no log whole. Commit per item. Wide run once at the end: `~/.cache/line07/chk_shard.sh <tag> 2 <dirs and
test files>` (2 parallel parts plus F0; it reads the current directory) through `.claude/skills/line07/run.sh` with
`LINE07_CORES=3` (**not more**: the host is shared until 12-24).

**Authority:** Q5.A11 and Q5.R9 (`docs/roadmap/foundation-rulings.md` :976-988, :882-896); sheet §4.9
(`docs/derivations/F6-std-seed.md`, "### 4.9 `std.pid` (steady)"). The numbers there are registered: do not adjust one. A
case that does not meet its number is a finding, reported as such. A scientific ambiguity: STOP and report.

**Facts established (b8b45106).** On the compiled route (C = 1) the regimes converge, certify, saturate and replay
(`tests/w3/test_w3_signals.py`, `test_wo7b2_*`, `test_wo7b4_*`). The route refuses C > 1, so Q5.A11 (C = 3, liquid
(1, 1, 1) mol/s, 300 K) runs on `tests/f6/sheet_method.py`'s `Sheet` (`add` :320, `compile` :358, `problem` :378,
`evidence` :448, `certified` :504), whose `UnitTerms` lack `choices`, whose `V2Evidence` lacks `signals`, and whose
`_label_scales` call lacks `saturated_rows`. Verifier: `verify/v2_controller.py`. FINDING F6-WO7s-F2
(`docs/F6_DECISIONS.md` :4428): a derived probe on a dormant stream has the row 0 = 0.

**Task.**
1. Step 6: extend `Sheet` as needed (test harness only) and run Q5.A11 (a) to (d) with both of its mutation controls.
2. Step 8: at the opening, a `std.pid` whose `pv` probes a dormant stream is refused
   `inactive_phase_read(<probe row>, <point>)` (sheet §4.9). Only a controller's `pv`: what a probe without a controller
   does on a dormant stream stays F6-WO7s-F2's question, unless the same rule already covers it (then say so).

**Acceptance (judged on this alone):**
1. (a) `tracking`, Q = 6000 W, T_out = 320 K; (b) `tracking` -> `saturated_high`, Q = 3000 W, T_out = 310 K, e = +10 K,
   notice `controller_saturated`; (c) `direct`: `tracking` -> `saturated_high` -> `saturated_low`, Q = 0 W, T_out =
   300 K, sigma e = -20 K; (d) out_max = 6000 W: Q = 6000 W, T_out = 320 K, flagged `near_threshold`. Each `VERIFIED`, T
   within 3.4e-6 K and Q within 1.01e-3 W of the closed form (quote the achieved differences).
2. Mutation controls: sigma flipped closes (b) at `saturated_low` and (c) at `saturated_high`; without the closure
   condition (b) stays at `tracking` with Q = 6000 W > out_max, and the verifier fails that state.
3. The dormant `pv` refusal with the exact code, on the compiled route; a control that a flowing stream is not refused.
4. F0 (`python scripts/corpus_identity.py --check`) PASS, no existing case moved (a moved case is a STOP); complete
   `tests/f5`, `tests/f6`, `tests/w3`, `tests/x08`, the surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py
   tests/test_m07a_surface_chain.py`), `tests/test_msg_*.py`, `tests/test_package_imports.py`,
   `tests/test_f1_builtin_identity.py`, `tests/test_perf2_reconstruct.py`, **all at the final code head**;
   `scripts/msg_catalogue.py check`, `scripts/registry_builtin.py --check`, `scripts/doc_pages.py --check`,
   `scripts/coverage_matrix.py --check`; mypy on touched modules; whole-tree `ruff check .` and `ruff format --check .`.
   **Name every failing test id**, also one you believe is inherited. Pins re-pinned once with their cause.
5. Codehealth `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base b8b45106 --head HEAD`: no
   file under `src/` rises. Quote the summary line.

**Report (at most 250 words):** head SHA; items 1-5 with numbers; pins; test counts and failing ids; DECISIONs; what
F6-WO7c starts from.
