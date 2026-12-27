---
name: line08
description: Resume or run OpenFlowsheet's 0.8 line campaign (LINE08) - dynamics (F7, TX), reactors (X13), environments (X07b), the items moved from 0.7, code health, then the 0.8.0 release. Read order, routing by role, how a work order is written and judged, merge order, what waits for the user. Use after a context reset or when asked to continue 0.8, F7, TX, X13 or X07b.
---

# LINE08: the 0.8 line, orchestrator procedure

Position, numbers and rules live in files on `main` (`/home/eajfpeters/Code/OpenFlowsheet`). Read, in order:

1. `docs/LINE08_STATE.md`; then `python3 scripts/wo_ledger.py --check` (one line) and `--next`. `docs/LINE08_WORKORDERS.yaml` is the only list of
   the line's work orders, exits and line items. A problem count above 0 is fixed before any new brief.
2. `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`.
3. By `grep`, not whole: `docs/LINE08_DECISIONS.md`, and `docs/LINE07_DECISIONS.md` for `D08`.
4. The package's authority by section: F7 = ADR 0066 + `docs/design/F7-refresh.md` + `docs/derivations/F7-rulings.md`; X13 = `docs/derivations/X13-spec.md`;
   TX = `docs/derivations/TX-registration.md`; SCALE = `docs/design/D08-scale.md`.
5. For the release: the `rel050` skill's order, with LINE07's release entries as the latest precedent.

## Procedure

The `line07` skill's sections "Roles", "A work order" (with its ledger discipline), "Merge order per package", "Waits for the user" and
"Milestones and self-reset" hold as written, with these replacements: every `LINE07` file is its `LINE08` counterpart; no v17-c3 roles; no
capability-contract trial. `derivation-checker` checks each load-bearing derivation before a card or a build rests on it.

Reset prompt: `python3 ~/.claude/tools/self_reset.py "Resume LINE08: invoke the line08 skill."`
