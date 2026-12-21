# LINE07 exit harvest: every 0.7 exit, one row each (gate WT), 2026-12-21

Brief `docs/briefs/LINE07-HARVEST.md`. Read at main 8bf23aff (wp/X17 at d0c8bd32 for X17). Documentation only: no
test was run for this file; every status is read from a manifest, a decisions file or the code, with its anchor.
`evidence/<P>/<sha8>` abbreviates `evidence/<P>/<full sha>/manifest.json` (prefixes are unique). Status words: `met`,
`partly met` (what is missing), `open`, `moved` (deciding anchor), `refused-by-design` (anchor). "WO to close" is the
ADR's "## Work orders" name (ADR 0063 :200, 0064 :141, 0065 :590, 0067 :301).

**Counts.** ADR 0063 "## Exit tests" (:177-191): 8 ids; met 5, partly met 3, open 0, moved 0. ADR 0064 "## Exit
tests" (:117-133): 10 ids; met 5, partly met 3 (two with the rest moved to 0.8), open 2, moved 0; plus 3 amendment
exits (E-F5-11, -12, -13), met 3. ADR 0065 "## Exit tests" (:518-579): 22 ids; met 12, partly met 4, open 6, moved 0.
ADR 0067 WO4/WO6 ids: 4 rows; met 4. Line items: 7 plus G17; met 5 plus G17, open 2.

## ADR 0063 (F4)

| id | status | evidence | WO to close |
| --- | --- | --- | --- |
| E-F4-1 | met | (i) `evidence/F4/cc827962` F4.E-F4-1; (ii) Q2.A1 in F4.E-F4-2; (iii) `evidence/X08/26932a44` X08.E-F4-1 (77 rows, F4-WO5) | |
| E-F4-2 | partly met: Q2.A5's boundary and Q2.A9 (a)'s flowsheet half not built (`material/boundary.py` absent); O-13 (aarch64 floors) not re-read here | `evidence/F4/cc827962` F4.E-F4-2, limitations[2] | F4-WO4 (its rest, WO4b) |
| E-F4-3 | met | `evidence/F4/cc827962` F4.E-F4-3 (pr-c1 half); `evidence/X08/26932a44` X08.E-F4-1 (cubic clause) | |
| E-F4-4 | partly met: Q1.A6 (WO4b, boundary) not built; Q1.A1 assigned to F5-S1 by the line note (ADR 0063 :202), and F5's manifest evidences C = 1 TP/PH/PS without naming Q1.A1 | `evidence/F4/cc827962` F4.E-F4-4, limitations[3]; `evidence/F5/bc6bbfc5` F5.E-F5-6 | F4-WO4 (WO4b) |
| E-F4-5 | met | `evidence/F4/cc827962` F4.E-F4-5; verdict clause `evidence/F6/ab11af66` F6.E-F4-5-verdict | |
| E-F4-6 | partly met: `species_basis_incompatible` at the material boundary not built (the code exists only as F2's revision check, `revision_v2/validate.py:361`) | `evidence/F4/cc827962` F4.E-F4-6, limitations[2] | F4-WO4 (WO4b) |
| E-F4-7 | met | `evidence/X08/26932a44` X08.E-F4-7 (F4-WO5, WO5b) | |
| E-F4-8 | met (run level not named in any manifest) | point: `evidence/F4/cc827962` F4.E-F4-8; run: the `state_point.<point>` check of every v2 certificate (`src/openflowsheet/verify/v2_certificate.py:25-28`), FB-04 39 checks none failing (`evidence/F8/eca9f965` F8.S-2) | F4 close-out (row 6) records it |

## ADR 0064 (F5)

| id | status | evidence | WO to close |
| --- | --- | --- | --- |
| E-F5-1 | met | `evidence/F5/bc6bbfc5` F5.E-F5-1; re-run `evidence/F8/eca9f965` F8.S-7 | |
| E-F5-2 | open: no test forces the generalised controller (only a mention, `tests/f5/test_stab1_coverage.py:518`) | `evidence/F5/bc6bbfc5` F5.E-F5-2 (`not_in_scope: F5-W3`), limitations[4] | F5-WO3 (its W3) |
| E-F5-3 | partly met: Q5.A10 (a)'s attempt-level record (strict xfail F5-W2a4-1, `tests/f5/test_fluid_roots.py:199`) moved to 0.8 by `docs/reviews/X08-review.md:213`; the "[1e-9, 1e-7]" text is stale (`docs/W3_DECISIONS.md:1142`) | `evidence/X08/26932a44` X08.E-F5-3; `evidence/W3/20dd603f` W3.EXIT.E-F5-3 | 0.8 (moved) |
| E-F5-4 | met | `evidence/X08/26932a44` X08.E-F5-4 (A1-A5, A8) | |
| E-F5-5 | partly met: Q8.A3, Q8.A7 isotherm met; Q8.A5 salt disappearance (F5-W2d-F1) and Q8.A7's kinetic heater (F5-W2d2-F2) moved to 0.8 by `docs/reviews/X08-review.md:212, :215` | `evidence/X08/26932a44` X08.E-F5-5 (`fail`), X08.A14, A15, limitations[5], [7] | 0.8 (moved) |
| E-F5-6 | met | `evidence/F5/bc6bbfc5` F5.E-F5-6 | |
| E-F5-7 | met | `evidence/X08/26932a44` X08.E-F5-7, X08.A9 | |
| E-F5-8 | open: D6's `confined_exclusive` declaration does not exist in `src` or `tests` | `evidence/F5/bc6bbfc5` F5.E-F5-8 (`not_in_scope: F5-W5`), limitations[6] | F5-WO5 (its W5) |
| E-F5-9 | partly met: O-2 met; O-8 (N = 50 timing) not built | `evidence/F5/bc6bbfc5` F5.E-F5-9-O2, limitations[6] | F5-WO5 (its W5) |
| E-F5-10 | met | `evidence/X08/26932a44` X08.E-F5-10 (A10-A13) | |
| E-F5-11 (Am. 4, :407) | met | `evidence/STAB1/633ac45a` FL1.A0-A13, FL1.A14, FL1.A15-A18 | |
| E-F5-12 (Am. 5, :719) | met: A12's 15 % band missed (+17.6 %) and recorded as missed; A12 judged by A12' (ADR 0064 :790-792) | `evidence/STAB1/633ac45a` STAB1.A0-A9 to A15-A18 | |
| E-F5-13 (Am. 8, :1082) | met | `evidence/PrISMa/0d7017a8` PRISMA.A1-A15, A18, A20 | |

## ADR 0065 (F6)

| id | status | evidence | WO to close |
| --- | --- | --- | --- |
| E-F6-1 | open: no AST test for `std`/`units_v2` imports (`tests/test_package_imports.py:68` is a layer comment only) | `evidence/F6/ab11af66` F6.E-F6-1 (`not_in_scope: F6-WO9`) | F6-WO9 |
| E-F6-2 | met | `evidence/F6/ab11af66` F6.E-F6-2; W3 fixtures `evidence/W3/20dd603f` W3.EXIT.AM9-1 | |
| E-F6-3 | met | `evidence/F6/ab11af66` F6.E-F6-3 | |
| E-F6-4 | met | `evidence/X10g/58875472` X10G.E-F6-4 (50/50 VERIFIED, "complete" per Am. 8 (3)); `evidence/X08/26932a44` X08.E-F6-4 mutation, case; W3 rows AM9-4, AM9-5; `docs/F6_DECISIONS.md:4255` | |
| E-F6-5 | partly met: 7 of 9 compared cases equivalent (78 pending of 87); GAP-3 (TH-R1, undeclared tear) open; GAP-4 (GP-M2) `legacy_refused` (ADR 0065 Am. 10 (7), :1099-1104), not counted | `evidence/F6GAP/f40c695c` F6GAP.B3, B5, B6; `evidence/F6WO6/bc83ec7a` F6WO6.E-F6-5 (`fail`, 4 of 9, the registered trial verdict); `docs/briefs/CAP-PILOT-2-report.md:38-45` | F6-WO6 (rest: GAP-3) |
| E-F6-6 | partly met: 3 of 4 (TH-C1, TH-C2, TH-V1); TH-R1 refused on both legs (GAP-3) | `evidence/F6GAP/f40c695c` F6GAP.B4, B5; `evidence/F6WO6/bc83ec7a` F6WO6.E-F6-6 (`fail`, 1 of 4) | F6-WO6 (rest: GAP-3) |
| E-F6-7 | met | `evidence/X08/26932a44` X08.E-F6-7 | |
| E-F6-8 | met | `evidence/F6/ab11af66` F6.E-F6-8 | |
| E-F6-9 | met | `evidence/X08/26932a44` X08.E-F6-9, X08.A21; W3 AM9-4, AM9-5 | |
| E-F6-10 | partly met: (b)-(g) met; (a) is "inside E-F6-5", so it holds only on E-F6-5's 7 equivalent cases | `evidence/X08/26932a44` X08.E-F6-10 (A16-A19), X08.A17 | F6-WO6 (rest) |
| E-F6-11 | open: `units_v2/templates.py` absent | `evidence/F6/ab11af66` F6.E-F6-11 (`not_in_scope: F6-WO8`), limitations[7] | F6-WO8 |
| E-F6-12 | open: no `expressions/` package | `evidence/F6/ab11af66` F6.E-F6-12 (`not_in_scope: F6-WO3`), limitations[3] | F6-WO3 |
| E-F6-13 | met | `evidence/X08/26932a44` X08.E-F6-13 | |
| E-F6-14 | open: no `std/pid.py`, no specification sink | `evidence/F6/ab11af66` F6.E-F6-14 (`not_in_scope: F6-WO7`), limitations[6] | F6-WO7 |
| E-F6-15 | open: PERF skips S2 as `fixture_absent(E-F6-15)` (`docs/PERF_DECISIONS.md:46`) | `evidence/F6/ab11af66` F6.E-F6-11 (covers -15), limitations[7] | F6-WO8 |
| E-F6-16 | met | `evidence/F6/ab11af66` F6.E-F6-16; `evidence/F8/eca9f965` F8.S-2 | |
| E-F6-17 | met | `evidence/F6/ab11af66` F6.E-F6-17; coefficient clause W3.EXIT.AM9-1 | |
| E-F6-18 | open: no `heat-v1` construct, no `heat_direction` check | `evidence/F6/ab11af66` F6.E-F6-14 (covers -18), limitations[6] | F6-WO7 |
| E-F6-19 | partly met: residual and energy-check margins go to the coverage log (`scripts/coverage_matrix.py:650`); the ĉ_p,eff min/median/max log is not built | `evidence/F6/ab11af66` F6.E-F6-19 (`not_in_scope: F6-WO9`) | F6-WO9 |
| E-F6-20 | met | `evidence/F6WO6/bc83ec7a` F6WO6.E-F6-20 | |
| E-F6-21 | met, within the bridge limit `AdapterLimitError` that Am. 10 (:1092-1097) accepts | `evidence/F6WO6/bc83ec7a` F6WO6.E-F6-21, limitations[5] | |
| E-F6-22 | met | `evidence/F6/ab11af66` F6.E-F6-22 | |

## ADR 0067 (F8 WO4, WO6)

| id | status | evidence | WO to close |
| --- | --- | --- | --- |
| E-F8-7 (WO4) | met: function level in F8; the real-run form of Q9.A4/A7 (line note, ADR 0063 :213-222) passes since F5-W2a2, but no F8 manifest records it (F8 limitations[3] is stale) | `evidence/F8/eca9f965` F8.E-F8-7; `tests/f4/test_q9_route.py:136, :201`; `docs/F5_DECISIONS.md:469-476`; X11's Q9.A4 pattern check in `evidence/X11/0ecfa3e4` | |
| E-F8-2 (WO6, real runs) | met | `evidence/F8/eca9f965` F8.E-F8-2, S-4 | |
| E-F8-4 (WO6, embedded clause) | met | `evidence/F8/eca9f965` F8.E-F8-4, S-6 | |
| E-F8-6 (WO6, non-empty usage) | met | `evidence/F8/eca9f965` F8.E-F8-6 (5 usage rows) | |

WO6's `reproduce` clause: F8.WO6-reproduce, met. F8 limitations[1] (SL19-5, project-registered records on the public
route, owner F4): X08-WO3a (`docs/F6_DECISIONS.md:3220`) gave the compiled route record-defined components; no record
says whether that closes SL19-5.

## 0.7 line acceptance (roadmap "### 0.7", `docs/roadmap/roadmap.md:100-103`)

| item | status | evidence | to close |
| --- | --- | --- | --- |
| ADR 0063, 0064, 0065 Accepted | met | each ADR's header, card `ofs-line07-slice-adr-accept` A, 2026-12-03 | |
| Seider VCM against Table 2.7 | met | `evidence/W3/20dd603f` VCM.A13 (160 cells, 0 mismatch), A1-A18 | |
| textbook turbine, no declared phases | met; recorded only as slice S-1..S-8 (`docs/LINE07_DECISIONS.md:2167`), no line-item judgment | `evidence/F6/ab11af66` F6.E-F6-16; `evidence/F8/eca9f965` F8.S-2 | an orchestrator line judgment |
| a VLLE decanter | met | `evidence/X08/26932a44` X08.A22-A25 (public route VERIFIED, replay both ways) | |
| a complete coverage matrix | met: "complete" is defined, as X10G-registration section 6 (C1-C15, M1-M6), by ADR 0065 Am. 8 (3) (:829-832) | `evidence/X10g/58875472` X10G.C1-C15, M1-M6, E-F6-4 | re-run `coverage_matrix.py --check` at the RC head (W3 added rows; X10G limitations[2]) |
| `std.*` proved equivalent to the legacy units | open (E-F6-5 7/9, E-F6-6 3/4) | rows E-F6-5, -6 above | F6-WO6 rest (GAP-3); a design-lane reading of whether `legacy_refused` GP-M2 satisfies "proved" |
| the preview parts of the v2 schema frozen | open: no registration found; two preview slots are unbuilt (templates D13, F6-WO8; expression uses, F6-WO3), so "frozen after the line acceptance exercised them" (`docs/roadmap/target-architecture.md:1132-1135`) cannot hold for them | ADR 0065 :492-494 (the preview list) | a design-lane freeze registration (frozen or re-labelled preview, per slot) |
| G17 on v17-c3 | met | `docs/LINE07_DECISIONS.md:857` | |

## X items (registered exits, summary)

| item | where | checks met / total | open ids |
| --- | --- | --- | --- |
| X08 | main (b0ededd3); `evidence/X08/26932a44` | 44 / 47 | X08.A14, A15, E-F5-5 (moved to 0.8, `docs/reviews/X08-review.md:212, :215`) |
| X09 | main (19626c66); `evidence/X09/74ec881e` | 22 / 22 | none |
| X10G | main (2dc25d27); `evidence/X10g/58875472` | 4 / 4 (C1-C15, M1-M6 as two rows) | none |
| X11 | main (ccaee322); `evidence/X11/0ecfa3e4` | 19 / 19 | E4's released-codes half is REL070's (limitations[2]); the manifest says no X11 reviewer pass had run |
| X17 | wp/X17 d0c8bd32, CI 50891485071; `evidence/X17/29d23fc7` on the branch | 19 / 20 | X17.B1 reported, not gated; Q1 (NSRDS-NBS 10 dipoles) not established (limitations[1]); not merged |
| PrISMa | main (624743ba); `evidence/PrISMa/0d7017a8` | 28 / 29 | PRISMA.A21 blocked: WO4 waits for the user's Zenodo approval |

## Open work orders (not built at all)

1. **F4-WO4 rest (WO4b)**, `material/boundary.py`: Q1.A6, Q2.A5's boundary, Q2.A9 (a)'s flowsheet half,
   `species_basis_incompatible`. One Opus WO, medium (one module plus tests); D5 is design-adjacent, so a review.
2. **F4 close-out** (ADR 0063 row 6): catalogue, manifest (records E-F4-8's run level), gate, CI. Small, Sonnet.
3. **F5-WO3's W3** (E-F5-2): the forced-controller test seam over every two-candidate point. Small to medium, Opus,
   reviewer-adjacent (R0 sequences bitwise).
4. **F5-WO5's W5** (D6 `confined_exclusive`, E-F5-8, E-F5-9's O-8). Medium, Opus.
5. **F5 close-out** (ADR 0064 row 6). Small, Sonnet.
6. **F6-WO3** expressions (`expressions/{grammar,canonical,compile,evaluate}.py`, schema; E-F6-12). Large: a new
   package, likely 2 WOs.
7. **F6-WO7** constructs and controller (`std/pid.py`, specification sink, `heat-v1`, `heat_direction`; E-F6-14,
   -18; F6S.A12 = Q5.A11). Large, 2 to 3 WOs; design-lane rulings likely.
8. **F6-WO8** templates and scale (`units_v2/templates.py`, `scripts/f6_scaling.py`; E-F6-11, -15). Large; the
   slope <= 1.3 bound is a measured risk.
9. **F6-WO9** close-out (E-F6-1 AST test, catalogue, R19 log for E-F6-19, gate, CI). Small to medium, Sonnet.

Partly built, still open: F6-WO6 rest (GAP-3, TH-R1's undeclared tear; E-F6-5, -6, -10 (a)).

**Line items open:** `std.*` proved equivalent to the legacy units; the preview parts of the v2 schema frozen.
