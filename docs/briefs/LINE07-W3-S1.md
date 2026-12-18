# LINE07-W3-S1: ruling on W3-WO2's STOP (component-valued parameters, zero-flow swap, the reaction-heat notice)

Design lane, `specifier`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`
(read it first). No push. **Never use `git stash`.** Commit named paths only, trailers `Co-Authored-By: Claude Opus
5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200
to 300 words. Python: `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head **574df78b**. The STOP record:
`docs/W3_DECISIONS.md:1145-1181` (read it whole; it carries the code anchors). The registration:
`docs/derivations/W3-seider-vcm-registration.md` §2.1 (:77-92, `std.conversion_reactor`), §2.2 (:93-106,
`std.component_separator`, `split_top:<c>`), §7 VCM.A14, §11 F2, §14. ADR 0065 by section (`grep -n '^#'`), its D2,
D11 and the reaction-path text, Amendments 6-7 (:655-690); `docs/derivations/F6-S1-rulings.md` §9 item 1 (indexed
parameters need a D2/D11 change); `docs/derivations/F6-std-seed.md` §4 and sheet §4.5 (T-mode heater swap).

## Facts established (orchestrator-checked)

- **S1.** `schemas/model-manifest-v2.schema.json` has `index` only on `internal_variables` and `rows`, not on
  parameters: a manifest parameter is a scalar quantity or a choice string from fixed `domain.values`. A
  component-id string on a non-choice parameter is refused `parameter_quantity_invalid`
  (`application/v2_compiled_run.py` `_parameter_refusals`). So §2.1's `stoich` (vector ν_c) and `key` (component id)
  and §2.2's `split_top:<c>` cannot be declared today. Revisions already carry `reaction_sets` (validated in
  `revision_v2/validate.py:159-218`); the engineer reports the binding path from a revision reaction to an owned
  `xi[<reaction id>]` is unbuilt and refused (anchors in the STOP record).
- **S2** (not yours; sequencing): coverage mechanics (`min_components`, `units` sub-entries) arrive with X10G-WO3 after
  card `ofs-line07-adr0065-am8` (Amendment 8, on wp/X10G's registration); W3-WO2/WO3 follow X10G-WO3 by X10G's own
  table. Number your amendment **9**.
- **S3.** §2.1's "swap `rx_energy`" at a dormant inlet leaves Q's column empty (the h_mass link row loses ĥ_O too; Q
  appears only in `rx_energy`). The engineer's default: trigger on the outlet port, swap the link row, an owned
  `t_out` with `rx_t` as its tie row (the feed's pattern), one row more than §2.1 lists.
- **S4.** No mechanism lets a unit attach a notice to its duty; `reaction_heat_datum` exists nowhere in the code;
  leaving the duty out of the verified set touches certificates.

## Task

Decide S1, S3, S4 as the design lane, smallest change that serves both W3 units and does not foreclose W3.1b
(registration §13):
1. **S1:** choose between (a) ν from the revision's reaction path (`reaction_sets` + the instance's reference; owned
   `xi[<reaction id>]`) with `key` a component-valued structural parameter, (b) a general component-indexed /
   component-valued parameter grammar in the manifest (D2, D11), or another option you can argue; say what
   `split_top:<c>` uses. Write it as **ADR 0065 Amendment 9 (Proposed)**: decision, affected requirements and exits,
   schema/interface deltas (interfaces may be redesigned now, via ADR, no shims), migration impact, acceptance
   evidence, and the work orders it implies (files, lane, acceptance numbers), sized to about 150k context each.
2. **S3:** edit §2.1 (and §2.2 if affected) so the zero-flow form is non-singular; state the row count; verify the
   Jacobian structure argument (which column each dormant-pattern row set covers).
3. **S4:** specify the notice mechanism and how a noticed duty leaves the verified set (certificate side), or move
   VCM.A14 to a registered finding with a default; whichever is smaller and keeps A14 falsifiable.
4. The card text for the user (Decision Desk via hub; "the user", never a first name; each option with its action
   text, a recommendation), as `docs/derivations/W3-S1-card-text.md`.
5. DECISION W3-S1-<n> entries in `docs/W3_DECISIONS.md`; register entries proposed from **R-1117** on.

STOP (report, do not choose) only where a scientific requirement of the registration would have to change.

## Acceptance (judged on this alone)

Amendment 9 Proposed with every section above; §2.1/§2.2 edits with the zero-flow row count and the column
argument; S4 settled or moved with a default; the card text file; the W3-WO2/WO3 work orders rewritten with
acceptance numbers; no production code. Report: the S1 choice and why, the new WO list, the card's options.
