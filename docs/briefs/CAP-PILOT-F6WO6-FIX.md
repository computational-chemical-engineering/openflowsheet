# CAP-PILOT-F6WO6-FIX: the trial's fix round and manifest (opus-engineer)

Outcome brief: `docs/briefs/CAP-PILOT-F6WO6.md` (the trial record; sections 2-4 hold). Standing rules:
`docs/LINE07_RULES.md`. Do not spawn sub-agents yourself. Do not push. Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6wo6`, branch `wp/F6WO6`, head d125f558.

## Task

Continue from `docs/F6WO6_CHECKPOINT.md`. Read the review `docs/reviews/F6WO6-review.md` in full (it is short) and
fix its must-fix **M1** and should-fix **S1, S2, S3, S4, S5**, each as the review prescribes, each in its own commit
`F6WO6: <what> (review Mn/Sn)`, with a DECISION in `docs/F6WO6_DECISIONS.md` where you choose anything. Then write the
manifest `evidence/F6WO6/<commit>/manifest.json`, `status: tested`, in one commit that also carries the
`support_envelope` fix (review ruling 5: the entries at `support_envelope.yaml` about lines 10430 and 10481, the
harvest rows, the T08 digest move, `HARVEST_SIZE`, `docs/support-matrix.md` re-emitted; the `without_<pkg>` pattern;
the F6 slice manifest's historical text is not edited). The manifest records **E-F6-5 and E-F6-6 NOT MET** with the
counts (A1: 9 compared, 4 equivalent, 5 not_equivalent with their typed refusals; A2: 1 of 4 on the composable bases)
and the GAP route (GAP-1, GAP-2 std gaps for 0.7 via the design lane; GAP-3 harness tear; GAP-4 waits for the user),
E-F6-20 and E-F6-21 met (E-F6-21 qualified by S1's limit), and does not mark F6-WO6 done. Last, rewrite the
checkpoint ("fix round done; next: merge card").

Notes on items:
- M1: same code and args; direction-neutral `why`/`action`; regenerate `docs-site/messages`, re-pin the two
  `message_entry` fixtures and the catalogue sha256 in the same commit (the catalogue already moves on this branch).
- S1: record the limit in the proposed Amendment 10 (4) text (`docs/derivations/F6WO6-S1-ruling.md`), not in ADR 0065.
- S4: an edit to `.codehealth/config.toml` (module entry for `openflowsheet.units_v2.adapter_v1`, comment citing
  E-F6-1). `[diff] strict = true` is on. If `codehealth diff --base 9909ea50 --head HEAD` (pin 73465f0e) fails the
  config edit itself as strict, revert S4, keep DECISION F6WO6-12, and report it; do not work around strict.
- Optional, only if it fits in one harness file plus one line in the Amendment 10 text and context allows: GAP-3 (the
  map declares a tear where the legacy route tears, seeded from document data by the legacy tear-start rule, never
  from the legacy solution). Its result is recorded as a new measurement beside the registered one; A1's registered
  denominator and verdict are not changed. Otherwise leave GAP-3 for later and say so.

## Host sharing

A CH07 engineer runs suites and a PERF count pilot on this host. Before any suite of more than a few hundred tests,
check `pgrep -af 'pytest|benchmarks.perf'` shows no other suite; if one runs, wait with a Monitor until-loop. Thread
pins (`OPENBLAS/OMP/MKL_NUM_THREADS=1`) and `PYTHONPATH=src:scripts` on every run; long runs via
`/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh <name> ...` with `run_in_background`.

## Acceptance (a miss is a miss)

Each of M1, S1-S5 done as prescribed, with the tests the review names (S1: `c1.tp_heater` refused; a non-owning pair
through `_checked`; S2: `no_case(<unit>)` and per-unit case counts in `parity.json`); `scripts/f6_parity.py --check`
and every generator `--check` the branch touches clean; F0 PASS M1-M9 unchanged counts; the touched tests plus
`tests/f6`, `tests/test_evidence_manifests.py`, `tests/test_t08_w2_support_envelope.py`, `tests/test_m07a_harvest.py`,
the msg suites, `tests/test_f1_builtin_identity.py` pass; whole-tree `ruff check .`, `ruff format --check .`, mypy
clean; `codehealth diff` line and `shape` line reported. STOPs as the outcome brief's section 4 (an identity move
other than M1's catalogue move and the manifest commit's T08 digest is a STOP). At about 130k context: commit,
checkpoint, end.

## Report (200-300 words)

Commits; each item's outcome and test; catalogue sha256 old -> new; the manifest path and its exit statuses; F0;
suite counts; ruff/mypy; codehealth diff and shape lines; GAP-3 done or left; any STOP or DECISION; context used.
