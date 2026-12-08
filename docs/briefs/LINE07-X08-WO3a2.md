# LINE07-X08-WO3a2 (W2): a unit-field specification target on the compiled branch (X08-WO3a's STOP)

Build lane, `opus-engineer`; application layer, reviewed in the X08 package `reviewer` pass. **Do not spawn
sub-agents yourself.** Rules: `docs/LINE07_RULES.md` on main (read it first). **Hard budget 120k context**: read by line
range. No push. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, base **929e6a84** (X08-WO3a's
head; clean). `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. Scratch
`~/.cache/line07/x08-wo3a2-scratch/`; WO3a's probes and sweep in `~/.cache/line07/x08-wo3a-scratch/` and step 0's
`premise.py` in `~/.cache/line07/x08-wo3-scratch/` (copy, do not edit in place).

## The STOP and the orchestrator's decision (DECISION LINE07-X08-WO3a-ii, `docs/LINE07_DECISIONS.md` on main)

With the record stack the X08 case is known component-wise but still refused: F2's `variables()`
(`src/openflowsheet/revision_v2/validate.py:494-516`) renders connection variable ids only, so the duty specification's
unit-field target `decanter~Q[duty]` gives `specification_target_unknown(q_decanter)`. The compiler knows the target
(`units_v2/compile.py:614-630` `_specification_refusals` against `kinds`, called at :786, at compile time), but
`admit()` (`units_v2/binding.py:329`) does not check targets today. The WO3a log: worktree `docs/F6_DECISIONS.md`
`## X08-WO3a` (lines 7-19 for the STOP and options).

**Decision (option ii, made safe):** as DECISION F8-SL18b-1 does for F4 previews (`application/validation.py:527-582`,
`_f4_preview`), on the compiled branch `v2_admission` no longer refuses on F2's `specification_target_unknown` for a
specification whose target names an instance of a v2 unit; instead `admit()` judges every such target itself, with the
**same lookup the compiler uses to build `kinds` for unit fields** (find it; one function, no second list of fields),
and returns the compiler's `specification_target_unknown(<spec id>)` for a field the unit does not have. So the fault
stays refused at commit, with the same code. Targets on connections and the lowered branch: unchanged (F2 judges
them). Rejected: (i) F2's `variables()` renders v2 unit fields (its map is typed `(ConnectionLayout, Slot)`, F2's core
changes); (ii) bare (a bad target would pass commit and fail only at solve). Edit only `application/validation.py` and
`units_v2/binding.py` (neither is hashed by `compiler_sha256`; confirm with `compile/structure_v2.py:84`
`COMPILER_MODULES`; if the lookup needs an edit in a hashed file, STOP).

## Acceptance (judged on these alone)

- **a.** WO3a's strict xfails (T1 with the stack, T5) pass and are converted. New tests in
  `tests/f6/test_record_admission.py`: (M1) the case with the duty target mutated to `decanter~Qx[duty]` is refused at
  `v2_admission` with exactly `specification_target_unknown(q_decanter)`; (M2) the same mutation with a connection
  target (FB-04's revision, one target renamed) is still refused by F2 as at the base, message bytes unchanged.
- **b.** WO3a's sweep rerun (its scripts): the 2054-file JSON set and the 52 Python-built v2 documents, `v2_admission`
  at the base (929e6a84) against your head, with and without the stack: report N and every difference; admissible only
  for a compiled-branch document whose sole change is a refusal of a unit-field target that the compiler now resolves.
- **c.** WO3a's acceptance e, now in full: step 0's `premise.py` (HO last) on the checkout **and** the wheel: commit
  READY, solve CONVERGED and VERIFIED (only `phase_admissibility.feed#feed.spec` `not_applicable`); wall time of each
  solve.
- **d.** `compiler_sha256` 276e03ae, `registry_sha256` 04e2648c unmoved; F0 PASS; `git diff --stat 929e6a84 -- src`
  names only the two files.
- **e.** Battery: copy `~/.cache/line07/x08-wo3a.sh` to `~/.cache/line07/x08-wo3a2.sh` (GATE tag `x08-wo3a2`, diff base
  929e6a84, src exclusions the two files), through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh
  x08-wo3a2 <cmd>` in the background, wait for the notice, start it with >= 40k context left: GATE `matrix=1` standing,
  all else 0; pytest 0 failed; slice 8/8; matrix 26/55.
- A miss is a STOP: commit what is complete, log `## X08-WO3a2` in `docs/F6_DECISIONS.md`, report.

## Report (200 to 300 words)

Commits; a-e with numbers; DECISIONs (X08-WO3a2-n); STOPs; tokens used.
