# LINE07-W3-WO2c: reacting units in the certificate and the evidence (ADR 0065 Am. 9, row 2)

Build lane, `opus-engineer` (certificates; a `reviewer` pass on certificates follows at W3's review). **Do not spawn
sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head **027dd083**. No push. **Never use
`git stash`.** Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log choices as `DECISION W3-WO2c-n` in
`docs/W3_DECISIONS.md`. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`,
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no xdist (at most 3 parallel pytest processes; another
engineer runs on wp/PRISMA). Budget about 150k context: at 130k commit what is complete, write where you stopped, end.

**Authority:** ADR 0065 Amendment 9 on wp/W3 (read by section; decisions 9-5 (the certificate's check (3) and check
(7) for reacting units) and 9-6 (the `reaction_heat_datum` notice in the run evidence), the "Work orders" table row 2
(`grep -n 'W3-WO2c' docs/adr/0065-F6-unit-model-framework.md`), binding for files and acceptance);
`docs/derivations/W3-seider-vcm-registration.md` §2.1, §2.2, VCM.A14 as amended by W3-S1; `docs/W3_DECISIONS.md`
W3-S1-1..7 and W3-WO2a-1..8 (WO2a's module `application/v2_instances.py`, the carried order, refusal order).

**Facts:** W3-WO2a PASS (027dd083; merge of main 3a29b855): grammar, ids `p[name][c]`, `xi[r]`; compiler 61ed3a07;
PERF chain `W3_WO2A_MOVED` F1 c5876c2a, F5D ae6e0d93; catalogue 5ebddda4; F0 PASS. `std.conversion_reactor` does not
exist yet (W3-WO2b); row 2's checks run on R-100's and F-100's registered doubles through the `UnitTerms` builder and
a test-only reacting unit where the row needs a run.

**Task (row 2):** `verify/v2_certificate.py` (9-5); the `UnitTerms` builder; `run/evidence.py`,
`application/revision_run.py` (9-6); `messages/catalogue/notices.yaml`; `tests/w3/test_w3s1_certificate.py`,
`tests/w3/test_w3s1_notice.py`. `v2_certificate.py` is a CH07 target: do not grow it without need; log any rise. Where
Am. 9 is silent, take the reading that changes no existing byte, log it, carry on; a scientific ambiguity: STOP.

**Acceptance (row 2, judged on this alone):** (1) check (3) at R-100's registered doubles (streams 1, 2 in, 3 out,
ξ = 201.59660888888889 mol/s): all five values exactly 0.0; at F-100's (6 in, 7 out, same ξ): |v| <= 1e-12 mol/s; with
the ν ξ term dropped (mutation) C2H4, Cl2, EDC miss by 201.59660888888889 mol/s; (2) every non-reacting check value
bitwise unchanged (surface suites and F0 unchanged); (3) check (7): 0.0 at R-100's outlet; with Cl2 fed at
100.798304444444445 mol/s (key C2H4, X = 1) the value is 100.79830444444444 mol/s within 1e-12 relative and the check
fails; (4) the notice rule on the six cases of row 2 with exact sets; (5) `run-evidence.json` `notices` sorted and
unique, no notice in the certificate, `r0_projection` unchanged; plus F0 PASS, surface suites (`tests/test_t07_*.py
tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`), `tests/f6`, `tests/w3`, `tests/test_f1_builtin_identity.py`,
`tests/test_perf2_reconstruct.py`, `tests/test_msg_*.py`, `tests/test_m07a_harvest.py`, `scripts/registry_builtin.py
--check`, `scripts/doc_pages.py --check`, whole-tree `ruff check .` and `ruff format --check .`. A `COMPILER_MODULES`
edit: PERF count proof vs 027dd083 and one re-pin with cause; a differing x, value, check, reason or outcome of an
existing case is a STOP. Codehealth `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base
main --head HEAD` line, rises logged.

**Report (200-300 words):** head SHA; each acceptance item with its number; digests moved (old -> new, cause); test
counts; codehealth line; DECISIONs; what is left.
