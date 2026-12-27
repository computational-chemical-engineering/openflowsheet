# LINE07-L07-SPEC1: batched design-lane rulings for the 0.7 line (specifier)

Design lane, `specifier`. Standing rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first).
**Do not spawn sub-agents yourself.** Do not push. Writes no production code. **Never use `git stash`.**

Work in a new worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/l07spec1` on a new branch
`wp/L07-SPEC1` from `main` (`git worktree add -b wp/L07-SPEC1 .claude/worktrees/l07spec1 main`). Write one file,
`docs/derivations/L07-SPEC1-rulings.md`, one section per question below, and commit it there (named paths; trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`). **Do not edit an ADR.** Where a ruling needs an ADR
amendment, write the amendment text in the rulings file under "Proposed amendment" with the ADR, section and line it
replaces; the orchestrator files the acceptance card. Budget about 200k context: read by section (`grep -n '^#'`,
`sed -n` ranges), never whole ADRs or decision logs.

Each section: the question; the facts (with anchors); the options; **the ruling** and why; what it changes (files,
pins, identity: does any `builtin-sha256`, `model_version` or F0 case move?); numbered falsifiable assertions a build
WO is judged on; whether it needs a card (ADR amendment, frozen core per ADR 0065 D19 :485-494) or none.

## Questions

**S1. Sign and port direction of an energy connection (blocks F6-WO7c; highest priority).** STOP F6-WO7-S1:
`docs/F6_DECISIONS.md` section "## F6-WO7" on branch `wp/F6-WO7` (`git show a0f25db6:docs/F6_DECISIONS.md | sed -n
4333,4365p`), and the orchestrator's judgment `docs/LINE07_DECISIONS.md:5669-5683`. Facts: every `std.*` energy port is
`direction: inlet` (`std/heater.py:65`, `component_separator.py:97`, `conversion_reactor.py:84`, `decanter.py:75`,
`flash.py:69`, `machines.py:150`); F2 requires a connection's `from` on an outlet port (`revision_v2/validate.py:410`),
so two heaters joined by `heat-v1` are refused `port_direction_conflict`. ADR 0065 D10 (:320-327, "D4.1's sign, inlet
port: into the unit") and ADR 0062 D9 (:219, "Value = energy flow from `from` to `to`") disagree on that case: by port
both units read +Q; by end, `to` +Q and `from` −Q. They coincide on every revision F2 admits today. Options: (A) by end,
F2's direction rule waived for energy ports; (B) by port, F2 kept, std units that may give heat away gain an outlet
energy port (every std descriptor and `builtin-sha256` move); (C) acceptance moves to the condenser-reboiler of WO7c
with an outlet heat port. Engineer's default (A). Note D19 freezes "D10's endpoint semantics" as core. Rule it with
assertions for: two heaters on one connection (duties bitwise negatives, overall balance within tau_E), a condenser-
reboiler pair, a connection to a boundary, and the `{energy: c}` specification and probe target's sign.

**GAP-4. Does `legacy_refused` satisfy "proved" for line item L07-6 ("std.* proved equivalent to the legacy units")?**
GP-M2 is `legacy_refused` under ADR 0065 Amendment 10 (7) (:1084-1104) and not counted in E-F6-5
(`docs/LINE07_EXIT_HARVEST.md:53`; 7 of 9 compared cases equivalent; GAP-3 TH-R1 is F6-WO9's, not yours). Rule the
reading of "proved" for the line item and for E-F6-5/E-F6-6 (count, exclude with reason, or a required alternative
evidence), with the criterion F6-WO9 is judged on.

**Freeze. Registration of the v2 schema's preview parts (line item L07-7).** ADR 0065 D19 (:485-494) lists the preview
slots (templates D13, per-side method overrides, phase assertions in `candidates`, declared port maps, expression
uses, `equipment`/`equipment_class`, sizing and costing hooks), "preview to the end of 0.6". Register, per slot: frozen
at 0.7.0 as is, frozen with a stated shape, or kept preview into 0.8 with a reason, and the check that proves the
frozen shape (schema test, fixture). Take into account: F4-BND-D admits `overrides` per instance with `method_set` a
registered method id, `side` and the MethodSet object form stay refused (`docs/derivations/F4-BND-design.md` on
`wp/F4-WO4b` e3e550d6, §§ on admission); F6-WO3's expression layer (`expressions/`, on `wp/F6-WO3` 396ac540, D12).
F6-WO8 (E-F6-11, E-F6-15; ledger `docs/LINE07_WORKORDERS.yaml`, grep `F6-WO8`) has not run: for any slot it shapes,
register the criterion and mark it "confirm at F6-WO8's judgment".

**Turbine. Line item L07-3 ("the textbook turbine with no declared phases").** Evidence recorded:
`evidence/F6/ab11af66` E-F6-16 and `evidence/F8/eca9f965` S-2 (slice S-1..S-8, `docs/LINE07_DECISIONS.md:2167`); the
W3 ruling LINE07-W3-RV2-M1 (`docs/LINE07_DECISIONS.md:5173`) on the turbine's `bounds_and_domain` rows. Record the
line-item judgment: met or not, against what, and what a reader of the release notes may claim.

**X11. Wall-clock budget of a test on shared CI runners.** `tests/x11/test_x11_fit.py::
test_x11_a_10000_point_fit_within_two_seconds` failed twice on CI (2.393 s on ubuntu-latest, main 1655ebea,
`docs/LINE07_DECISIONS.md:5593-5601`; macOS on X09, FINDING LINE07-X09-CI-1 at :4856). Rule: budget on CI legs, on the
reference host only (SMM-TR09, `ref-x86-64`), CPU time, or a ratio to a calibration workload; what the CI legs assert
instead. No relaxed check without the reason written; REL070's dispatch needs a green main push run, so this is ruled
before REL070.

**F6-WO3-3. Constants with units; kind rules beyond dimensions.** `git show 396ac540:docs/F6_DECISIONS.md | sed -n
4282,4300p` (DECISION F6-WO3-3, strict reading taken) and `docs/LINE07_DECISIONS.md:5629-5632`. Questions: may an
expression constant carry a unit (now dimensionless; dimensioned constants became parameters, e.g. the heater's
`M[c]`)? Should ADR 0001 D1.3 kind rules refuse beyond dimensions (`temperature + temperature` passes now)? Also judge
F6-WO3-5's new code `expression_invalid` (not in D12). Rule; say if the strict reading stands unchanged (no WO) or
what WO follows.

## Report (200-300 words)

Head SHA; per question: the ruling in one line, card needed (yes/no, which ADR section), identity moves, the WO it
feeds; anything you could not rule and why.
