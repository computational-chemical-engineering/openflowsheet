# LINE07-F6GAP-S12: design-lane ruling on CAP-PILOT-2 STOPs F6GAP-S1 and F6GAP-S2 (specifier)

Standing rules: `docs/LINE07_RULES.md`. Do not spawn sub-agents yourself. Do not push. Write no production code.

## Task

The second capability-contract trial (`docs/briefs/CAP-PILOT-2.md`, branch `wp/F6GAP`, worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6gap`, head b1098dd2) built GAP-2 to your rulings
`docs/derivations/F6GAP-rulings.md` (§3) and stopped twice. Rule on both in one amendment section appended to that file
(`## 9. Amendment A1 (2026-12-21): STOPs S1 and S2`), commit it on `wp/F6GAP` (named path, message
`F6GAP: rulings A1 (S1, S2)`), and say whether the user must sign anything (an ADR acceptance or a Desk card) before
the trial may continue; if so, write the card text (question, options with exact action text, recommendation) to
`docs/briefs/F6GAP-S12-card.md` on the same branch.

## S1 (G2.4's bound)

§3.4 row 4 asks, at the traces 1e-300 and 1e-12, the C2H5OH column of T's row finite with |·| > 1e2 "(measured ≥ 6.4e2,
P13)". P13 (§1 table, line ~46) gives 1e-12: −2.38e3, −2.21e3, −4.77e1; 1e-300: −5.42e4, −5.22e4, −6.40e2 (Z1, 360 K,
357 K). The 6.4e2 minimum is the 1e-300 row only. Measured at cc1f3a06: Z1 1e-12 −2.379e3, Z2 (357 K) 1e-12 −4.768e1;
1e-300 passes both. Node `tests/f5/test_f6gap_gap2.py::test_g2_4_a_trace_takes_part[Z2-357.0-90000.0-families1-1e-12]`
fails as written. Engineer's proposal: > 1e2 at 1e-300 only; at 1e-12 finite and nonzero, quoted. Orchestrator's
interim reading (not applied): keep > 1e2 at 1e-300; at 1e-12 each value rounds to P13's 3-digit value. Rule the
bound; a reading weaker than the assertion's purpose ("any threshold ≥ 1e-300 reads 0.0 at a trace") is not acceptable.

## S2 (F0 moves)

§3.2 item 1 requires an edit to `src/openflowsheet/thermo/wilson_ig_v2.py` (refuse only the zero component's own ds/dn).
`wilson-ig-v2`'s `implementation_sha256` hashes that file's source. At cc1f3a06 `scripts/corpus_identity.py --check`
FAILs: M2 and M3 5/61 wrong (s11-gp/GP-C1, -C2, -C3, -M1, -M2: their registered `model_version` carries the
`...-wilson-ig-v2-fff6d9ebaea2-...` prefix), M6 2/85 (`sample/provider/wilson-ig-v2/evaluate_phase`, `.../flash`), M9
1/42 (`src/openflowsheet/thermo/wilson_ig_v2.py`). M1, M4, M5, M7, M8 PASS. The S11 GP suites and tests/f5 pass (787
passed, 1 failed = the S1 node), so values look unmoved; that is not yet checked key by key. Your own G2.7 asks F0 PASS
and "a moved existing byte" as the failure, and §3.5 names only `COMPILER_SHA256_PIN`: the ruling contradicts itself.
The built-in `registry_sha256` also moved (03aa9f67 -> b24c6d6b, DECISION F6GAP-PIN-2) for the same reason.

Context: wilson-ig-v2 is on main and in v0.6.0. ADR 0077 (S19 W5) is the precedent for re-registering identity values
that are functions of edited files' bytes, with an exact moved-key check (read its Decision and Alternatives;
`scripts/w5_identity.py`). DECISION LINE07-W3-R1-3b-mv (`docs/LINE07_DECISIONS.md` line 2315) judged a similar move "not a
STOP" only because that method was not on main and F0 did not see it. ADR 0065 D17 (legacy freeze) is at
`docs/adr/0065*.md` line 450. Options the engineer named: (a) put the rule in a module outside the hashed source
(e.g. the delegated face, against R4's "one function"); (b) a registered F0 re-take of the five cases plus M6/M9 rows,
with an exact moved-key check showing only identity keys move; (c) other. Rule which, with the acceptance check the
engineer runs (exact commands and what must and must not move), and amend G2.7 and §3.5 to match.

## Report (200-300 words)

The two rulings in one line each, the amendment commit SHA, whether a card is needed (and its file), and anything the
next engineer must do first.
