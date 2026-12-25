# Standing acceptances

**Authority.** `docs/derivations/release-procedure.md` (RP) §8 is the normative text; ADR 0055 D3 is its policy
(R-918, R-919). The generic gate (`scripts/release_gate.py`, WO-R3) reads this file for every line whose
`gate_set.acceptances` names it, from the 0.4 line on. The 0.1–0.3 lines keep reading their policy ADRs.
**Seeded** 2026-11-06 by WO-R1 (design lane, `specifier`) at C₀.₃ = `a3e508e3` (0.3.0's release candidate):
ADR 0053's six cells verbatim (D3.6), and the licence acceptance of V03 spec §11 N-11 (ADR 0055 N-7).

**How the gate reads it (RP §8.1).** Exactly one table has a `Frank's acceptance` column (failure clauses) and
exactly one has a `Frank's answer` column (decision items). Each is read by column, and each answer cell by the
R-466 cell rule: with `*` and backticks removed it starts `accepted, YYYY-MM-DD`. The `Scope` cell is the text
between its outer backticks, read as written: it is never passed through the cell rule's `*` removal, which would
delete a glob's `**`. `Fingerprint` is 64 lower-case hex digits; `Accepted at` is a 40-hex commit id.

**How it changes (RP §8.4, §8.5).** A row stands at C while its scope recomputed at C equals `Fingerprint`. A row
whose scope differs has lapsed and counts as absent. It is replaced only by Frank's new dated answer, with the
fingerprint and commit at that C; the replaced row moves, unedited, to the history list at the end. Nothing else
edits a row. Table rows are longer than 120 columns because a table row cannot wrap and answer cells are verbatim.

## Failure clauses

| D3 clause | Frank's acceptance | Scope | Fingerprint | Accepted at |
| --- | --- | --- | --- | --- |
| V14 (b) | accepted, 2026-12-25, the user, Decision Desk card `ofs-08-071-release`, choice A ("Yes, publish it"), signed 2026-12-25T21:05:41Z: "Accept V14 (b) for 0.7.1 at the release candidate 2944a87e0, as for 0.7.0 (PTC ends at the middle solution from 149 of 441 starts on both CI platforms, identical to 0.7.0). When the release gate says that the v0.7.1 tag may be proposed and the dry run of the release workflow from the pushed branch wp/REL071 has succeeded: set and push the tag v0.7.1, dispatch the release workflow from that tag with the release notes, and after the publication merge wp/REL071 into main and push main. The upload to PyPI waits for the user's approval on GitHub." (asked after the verdicts at C = 2944a87e were judged that day, `docs/reviews/REL071-verdicts.md`, F-1) | `paths:src/openflowsheet/**,benchmarks/t08/ptc_r1/**,docs/reviews/T08-verdict-V14b.md` | `331d94d3c26872cd82fcf155fd194cc8e625ee3fbdd18c02e12b3ad9a2dc73bb` | `2944a87e01bf57dda23bac44a46f7e89058be474` |
| X31 (c) | accepted, 2026-10-30 — Frank, verbatim: "Accept (Recommended)" (the default in this row; asked in plain words after W21's new judgement) | `paths:docs/reviews/S09-verdicts.md,benchmarks/s03/**,benchmarks/s09/**` | `59503316001e10b9c3760e41271d5be31f515cdd99a6581fe6f6e87276611864` | `a3e508e35fc5451fe56fa7b70941621992d35b50` |

## Decision items

| Frank item | Default | Frank's answer | Scope | Fingerprint | Accepted at |
| --- | --- | --- | --- | --- | --- |
| Claim set | V11–V20, W21–W26 and X31 claimed; W27 not claimed (no campaign at 0.3.0). Alternative: claim W27 with a new W27 campaign under registration version 3 (R-808; three canaries and the approved runs; USD 15–45, the scale Frank approved for 0.2.0; about one working day), with C_W cut before C | accepted, 2026-10-30 — Frank, verbatim: "Yes, no W27 claim (Recommended)" (the default in this row; asked in plain words after W21's new judgement) | `extract:claim_set` | `f4a3cfbee85d5c3d6fff6df5c1224e6d68fff7a14d88ff59e4017cb77990a881` | `a3e508e35fc5451fe56fa7b70941621992d35b50` |
| V17 carry | carry `v17-c3`'s agent evidence (V17: G17 met, 27 of 30, on 0.6.0's product; its base is link c_13, R-1076) to 0.7.0 across the eight served-surface changes since, c_14 to c_21, which no agent has seen: R-1077, R-1078, R-1079, R-1081, R-1109, PRISMA-A2, R-1101 and F5-A11 (R-1131), with no new agent run; and T08.B50's surface across all twenty-one links, these eight and c_1 to c_13: R-192, R-234, R-295, R-934, R-950, R-960, R-1000, R-1010, R-1030, R-1051, R-1072, R-1073, R-1076 (RP §4.4 as amended by A-15, R-1134). Alternative: a new billed campaign `v17-c4` on 0.7's surface | accepted, 2026-12-24, the user, Decision Desk card `ofs-line07-rel070-dates`, choice A ("Confirm both answers, continue the release"), signed 2026-12-24T08:41:40Z: "Accept V14 (b) for 0.7.0 at the release candidate 60a3cd7a2, as for 0.6.0 (PTC ends at the saddle from 149 of 441 starts on both CI platforms, identical to 0.6.0), and confirm the V17 carry for 0.7.0 as signed on card `ofs-line07-rel070-v17-carry` A (`v17-c3`'s agent evidence, 27 of 30 on 0.6.0's product, across the eight surface changes since, with no new agent run). The orchestrator writes both rows in `release/acceptances.md` with the date of this signature, and the release continues under card `ofs-line07-rel070-presign` A, whose other conditions stay in force.". The confirmed answer is the row of 2026-12-23 in the history below; its condition is met: step 8 passes at C2 with 21 links (26/26 on `ref-x86-64` and on both CI Linux legs, `docs/REL070-rc-record.md`) | `extract:links + extract:served_digest` | `680bf0a98bdb5539967341a394499234ad1115c86f9796e5763c3f2da92e3f26` | `60a3cd7a2c38dda6e1eac4b5b536e5802bdf6b3d` |
| M02 N1 | ship the reactor child process labelled "not a sandbox" | accepted, 2026-11-22, Frank, verbatim: "Keep the label" (Decision Desk card `ofs-rel050-m02-n1`, choice A, signed 2026-11-22T22:38:34Z: "Keep shipping the reactor child process labelled 'not a sandbox' in 0.5.0, scope adapters/external/ as at C.") | `paths:src/openflowsheet/adapters/external/**` | `7de4c9316455eb93fd2777a7161bb9c5d45d679dfb04419bb034ede64a094680` | `0a800e69f200e52dae7e5f3d2d56810bc8f10e27` |
| M03 N1 | accept the licences of the optional `nlp` extra | accepted, 2026-11-29, Frank, verbatim: "Re-accept and resume" (Decision Desk card `ofs-rel060-m03n1`, choice A, signed 2026-11-29T09:00:19Z: "Re-accept M03 N1 (the licences of the optional nlp extra) at C' 139a20e7 for the 0.6.0 release, and resume the release under the user's 2026-11-29 01:40 authorization and its other conditions (every CI run green, step 18 YES, no RP stop)."; lapsed at C' because K3' re-took `benchmarks/m03/ipopt-inventory-x86_64.json` on the RC host: libc6 u4 to u5, a host-state field, one workload module; the `nlp` pins unchanged) | `extract:pyproject_extra:nlp + paths:docs/m03-ipopt-audit.md,benchmarks/m03/ipopt-inventory-*.json,scripts/build-m03-ipopt-env.sh` | `e7a21cfbf9580288f5a2e55290c0e27093bcbd60030e12002486524522eebfae` | `139a20e774ee45c506a7577414f01231e12b5b42` |
| coolprop and lca licences | accept the licence decisions of the two new extras: `coolprop`, R-624 (CoolProp is MIT; its numpy as under R-135); `lca`, R-900 (WO-B1/D04's audit of the pinned Brightway lock). V18 stays PASS | accepted, 2026-10-30 — Frank, verbatim: "Accept (Recommended)" (the default of V03 spec §11 N-11, asked in plain words after W21's new judgement; R-624 and R-900 accepted; V18 stays PASS) | `extract:pyproject_extra:coolprop + extract:pyproject_extra:lca + paths:requirements-coolprop.lock,docs/s07-coolprop-licences.json,benchmarks/e01/brightway/lca-pip.lock,docs/e01-lca-licences.json` | `0bb1c6342c455070cc02bf754274efb4d7fcf8f9180bafefcdbd7783e78b2ce7` | `a3e508e35fc5451fe56fa7b70941621992d35b50` |

## Seed computation (not read by the gate)

Computed at `a3e508e35fc5451fe56fa7b70941621992d35b50` by RP §8.2's definitions, with the design lane's reference
implementation (not committed; RP §15 Q-9). REL.A19 recomputes every value with WO-R3's implementation. The term
hashes are listed so that a disagreement can be traced to one term. `files` counts the tree entries a `paths:` term
selected; every glob matched at least one (RP §8.2, rule P3). For an `extract:` term the last column is its
canonical JSON, the exact bytes whose SHA-256 is the term hash.

| Row | Term | Term hash (SHA-256) | Value or files |
| --- | --- | --- | --- |
| V14 (b) | `paths:src/openflowsheet/**,benchmarks/t08/ptc_r1/**,docs/reviews/T08-verdict-V14b.md` | `1ee9389695dd2bb7ecdf47f4c932900346c4eabab442820f83451a31e7b45072` | 301 files (`src/openflowsheet/**` 287, `benchmarks/t08/ptc_r1/**` 13, `docs/reviews/T08-verdict-V14b.md` 1) |
| X31 (c) | `paths:docs/reviews/S09-verdicts.md,benchmarks/s03/**,benchmarks/s09/**` | `aeb7c5e5fb96e890aa3b572c1bc9a3c890adf96c9f6bf40b77957b056a7c985e` | 84 files (`docs/reviews/S09-verdicts.md` 1, `benchmarks/s03/**` 61, `benchmarks/s09/**` 22) |
| Claim set | `extract:claim_set` | `cf80a54ec21cd859bb86505f0b1d3d0b6db95839d31ddcc2848f1e48fdb2319b` | `{"claimed":["V11","V12","V13","V14","V15","V16","V17","V18","V19","V20","W21","W22","W23","W24","W25","W26","X31"],"not_claimed":["W27"]}` |
| V17 carry | `extract:links` | `fa4d94045d52947649a9ce4a7324517a38a913df789a5a98fce09ce431b4c797` | `["R-192","R-234","R-295"]` |
| V17 carry | `extract:served_digest` | `54d3fe119042936b7d419afb07775a10d8b2592362052e1ead482d556cd3a6fb` | `"455d01eb2f420032b27358798e6b331a0120aa1857f02ce3cb7851647849e125"` |
| M02 N1 | `paths:src/openflowsheet/adapters/external/**` | `1027b7c169c1be820c60a520b034f08370e11a6f239491e35cd408fa8e718811` | 3 files (`src/openflowsheet/adapters/external/**` 3) |
| M03 N1 | `extract:pyproject_extra:nlp` | `1d8e69bd6f2854a0ce183b6a1d04e1435ad5b36b3d08113b4440c540b7e37256` | `["cyipopt==1.7.0","packaging==26.3","pyomo==6.10.1"]` |
| M03 N1 | `paths:docs/m03-ipopt-audit.md,benchmarks/m03/ipopt-inventory-*.json,scripts/build-m03-ipopt-env.sh` | `628e6936bff6caf8431b351aa74ef9f59c8d42986ac7d5fa9cb325cad1a0ad7e` | 3 files (`docs/m03-ipopt-audit.md` 1, `benchmarks/m03/ipopt-inventory-*.json` 1, `scripts/build-m03-ipopt-env.sh` 1) |
| coolprop and lca licences | `extract:pyproject_extra:coolprop` | `e0a7d78446ffd5d4170426d691f88772fa73134616fdef400eba6b3447b97fed` | `["CoolProp==8.0.0"]` |
| coolprop and lca licences | `extract:pyproject_extra:lca` | `133d618a85d023c606ed5f09ca71b33f0f431f3d883cf668ea3d6406416f4372` | `["bw2calc==2.5.0","bw2data==4.7"]` |
| coolprop and lca licences | `paths:requirements-coolprop.lock,docs/s07-coolprop-licences.json,benchmarks/e01/brightway/lca-pip.lock,docs/e01-lca-licences.json` | `e9dee04fff7b03e789e0234a59cae1d088a51949374cfbd6dec1f8ea60003c69` | 4 files (`requirements-coolprop.lock` 1, `docs/s07-coolprop-licences.json` 1, `benchmarks/e01/brightway/lca-pip.lock` 1, `docs/e01-lca-licences.json` 1) |

**Why these scopes (ADR 0055 D3.6).**
- `X31 (c)`: its evidence is a document fact (S09 verdict 3: one independent reference for RC4), not re-run, so
  R-453's determining files are the verdict document and the reference data.
- `V14 (b)`: `gate_row:V14` needs the evidence fingerprint Φ, which is deferred with ADR 0055 D2 (Frank,
  2026-10-31). Until D2 is taken up the scope is D3.6's path fallback, which puts `src/` in it (R-453). It lapses at
  any release that changes `src/openflowsheet/`, so V14 (b) is asked again at 0.4.0 (R-919) and at every such
  release until D2. Measured at `main` = `1fcdbb1b`: this term already differs from the seed, while every other
  `paths:` term, the three `pyproject_extra` terms and `links` are equal to theirs (`claim_set` and
  `served_digest` are read from 0.4.0's line file and RC records, which do not exist yet).
- `coolprop and lca licences`: the two extras' requirement lists, the coolprop lock (R-624), the lca lock (R-900),
  and the two licence inventories that MR-12 v03 cites (V03 spec §9.3).

## History (not read by the gate)

Replaced rows are moved here unedited, each with the date and the C at which it lapsed.

- Lapsed at C = 84c66547, 2026-11-10 (failure clauses):

  | V14 (b) | accepted, 2026-10-30 — Frank, verbatim: "Accept (Recommended)" (the default in this row; asked in plain words after W21's new judgement) | `paths:src/openflowsheet/**,benchmarks/t08/ptc_r1/**,docs/reviews/T08-verdict-V14b.md` | `7506c9086342b8bbe038f9aef651d18e98d3268305937f3c52f4ac999a6f7a77` | `a3e508e35fc5451fe56fa7b70941621992d35b50` |

- Lapsed at C = 84c66547, 2026-11-10 (decision items):

  | V17 carry | carry `v17-c2`'s agent evidence (V17, and T08.B50's surface) across R-192, R-234 and R-295, with no new link at C (V03.A23). Alternative: a new V17 campaign (about USD 10, one hour) | accepted, 2026-10-30 — Frank, verbatim: "Reuse 0.2.0's (Recommended)" (the default in this row; asked in plain words after W21's new judgement) | `extract:links + extract:served_digest` | `367fdf465f7793d9c4224da4617130993a05d1f029b749b593d2f97d6c2d98f6` | `a3e508e35fc5451fe56fa7b70941621992d35b50` |

- Lapsed at C' = ee934680, 2026-11-23 (failure clauses):

  | V14 (b) | accepted, 2026-11-22, Frank, verbatim: "Accept as at 0.4.0" (Decision Desk card `ofs-rel050-v14b`, choice A, signed 2026-11-22T23:44:56Z: "Accept V14 (b) for 0.5.0 as at 0.4.0: PTC ends at the saddle from 149 of 441 starts on both CI legs, unchanged; the V14 (b) acceptance row is renewed at C = 0a800e69 with scope as before.") | `paths:src/openflowsheet/**,benchmarks/t08/ptc_r1/**,docs/reviews/T08-verdict-V14b.md` | `82469c086226671b8b0b39ed5603ef141112dd0f9fc405a8a77bd58f9ec92c40` | `0a800e69f200e52dae7e5f3d2d56810bc8f10e27` |

- Lapsed at C = 0a800e69, 2026-11-22 (failure clauses):

  | V14 (b) | accepted, 2026-11-10, Frank, verbatim: "Accept (Recommended)" (the default in this row; asked in plain words on the decision board, item `rel040-v14b`, answered 2026-11-10T13:30:17Z) | `paths:src/openflowsheet/**,benchmarks/t08/ptc_r1/**,docs/reviews/T08-verdict-V14b.md` | `1abcb2af52dd7adea49ba73c872c9e84db4638caac4e535d397e3b55197075d0` | `84c665477b512548f38a6335f51648732b1fe5bb` |

- Lapsed at C = 0a800e69, 2026-11-22 (decision items):

  | V17 carry | carry `v17-c2`'s agent evidence (V17, and T08.B50's surface) across R-192, R-234, R-295, R-934, R-950, R-960, R-1000 and R-1010, with no new agent run at C (V03.A23; RP amendment A-12, R-1009). Alternative: a new V17 campaign (about USD 10 of plan allowance, about one hour) | accepted, 2026-11-10, Frank, verbatim: "Reuse 0.2.0's agent run (Recommended)" (the default in this row; asked in plain words on the decision board, item `rel040-v17-carry`, answered 2026-11-10T13:29:14Z) | `extract:links + extract:served_digest` | `1cb47347f22af819c2fa1b325e1d71b9438916e0107661228c7d56438bc428f3` | `84c665477b512548f38a6335f51648732b1fe5bb` |

  | M02 N1 | ship the reactor child process labelled "not a sandbox" | accepted, 2026-10-30 — Frank, verbatim: "Yes, ship it (Recommended)" (the default in this row; asked in plain words after W21's new judgement) | `paths:src/openflowsheet/adapters/external/**` | `c1b16371d5bd35a668e8ae3b11194ab41459cbf6ce165662dfdbd0015fff9cf4` | `a3e508e35fc5451fe56fa7b70941621992d35b50` |

- Lapsed at C' = 139a20e7, 2026-11-29 (decision items):

  | V17 carry | carry `v17-c2`'s agent evidence (V17, and T08.B50's surface) across R-192, R-234, R-295, R-934, R-950, R-960, R-1000, R-1010, R-1030 and R-1051, with no new agent run at C (V03.A23; RP amendment A-12, R-1009). Alternative: a new V17 campaign (a registered campaign `v17-c3` with tasks for F1's and F3's tools; planned for 0.6) | accepted, 2026-11-22, Frank, verbatim: "Carry for 0.5, campaign in 0.6 (Recommended)" (asked in plain words in the REL050 session on 2026-11-22, after the Decision Desk card `ofs-rel050-v17-carry` (choice B, a new campaign at C) was found to need a registered campaign and a new candidate; this answer replaces that card) | `extract:links + extract:served_digest` | `9f4fb274bec701f2d923e7594e35e490d7c22ff108c82c738fb884fdefab6615` | `0a800e69f200e52dae7e5f3d2d56810bc8f10e27` |
  | M03 N1 | accept the licences of the optional `nlp` extra | accepted, 2026-10-30 — Frank, verbatim: "Accept (Recommended)" (the default in this row; asked in plain words after W21's new judgement) | `extract:pyproject_extra:nlp + paths:docs/m03-ipopt-audit.md,benchmarks/m03/ipopt-inventory-*.json,scripts/build-m03-ipopt-env.sh` | `8eafbfef5ec2f333e341659182d4d824852c11b6bc4532914a9879715956a430` | `a3e508e35fc5451fe56fa7b70941621992d35b50` |

- Lapsed at C' = 139a20e7, 2026-11-29 (failure clauses):

  | V14 (b) | accepted, 2026-11-23, Frank, verbatim: "Accept for 0.5.1 (Recommended)" (asked in the REL051 session chat, where for 0.5.1 the user's chat answers replace Decision Desk cards; the option read: "add a new row 'V14 (b)' to release/acceptances.md dated 2026-11-23, Accepted at C' = ee934680 ... V14 stays FAIL in the notes and the release can proceed, as at 0.5.0"; PTC ends at the saddle from 149 of 441 starts on both CI legs, unchanged) | `paths:src/openflowsheet/**,benchmarks/t08/ptc_r1/**,docs/reviews/T08-verdict-V14b.md` | `5718167d51f860377e9ec03dd80ebd6e6081b2492dcb54f13915a6f418ccf509` | `ee934680d94879032b34ae8649baa31ff5a210c8` |

- Replaced at C' = 139a20e7, 2026-11-29, by the user's plain-words confirmation (decision items; scope and fingerprint unchanged):

  | V17 carry | carry `v17-c2`'s agent evidence (V17, and T08.B50's surface) across R-192, R-234, R-295, R-934, R-950, R-960, R-1000, R-1010, R-1030, R-1051, R-1072, R-1073 and R-1076, with no new agent run at C (V03.A23; RP amendment A-12, R-1009). Alternative: a new V17 campaign (a registered campaign `v17-c3` with tasks for F1's and F3's tools) | accepted, 2026-11-29, Frank, verbatim: "if all CI is green, you can proceed with the 0.6 release" (in the LINE06 session chat, 2026-11-29, after being told that message 1 would hold the predicted lapses V14 (b) and V17's carry-over; for 0.6.0 that answer replaces the message-1 cards, `docs/LINE06_DECISIONS.md` 2026-11-29; confirmed by Decision Desk card `ofs-rel060-m03n1`, choice A, signed 2026-11-29T09:00:19Z, "resume the release under the user's 2026-11-29 01:40 authorization"; no `v17-c3` campaign at 0.6.0) | `extract:links + extract:served_digest` | `f35ce5d58ee8dcc7a4311ba19e2f0d96e3b823f00fb11d7532e21b262009bd37` | `139a20e774ee45c506a7577414f01231e12b5b42` |

- Lapsed at C2 = 60a3cd7a, 2026-12-24 (decision items):

  | V17 carry | carry `v17-c2`'s agent evidence (V17, and T08.B50's surface) across R-192, R-234, R-295, R-934, R-950, R-960, R-1000, R-1010, R-1030, R-1051, R-1072, R-1073 and R-1076, with no new agent run at C (V03.A23; RP amendment A-12, R-1009). Alternative: a new V17 campaign (a registered campaign `v17-c3` with tasks for F1's and F3's tools) | accepted, 2026-11-29, Frank, verbatim: "Carrying v17-c2 for 0.6.0, with v17-c3 the first item for 0.7. Make sure it is done then." (asked in plain words in the LINE06 session chat on 2026-11-29 after the verdicts at C' = 139a20e7, confirming the carry the user's 01:40 answer "if all CI is green, you can proceed with the 0.6 release" had given; verdict finding F-2) | `extract:links + extract:served_digest` | `f35ce5d58ee8dcc7a4311ba19e2f0d96e3b823f00fb11d7532e21b262009bd37` | `139a20e774ee45c506a7577414f01231e12b5b42` |

- Lapsed at C2 = 60a3cd7a, 2026-12-24 (failure clauses):

  | V14 (b) | accepted, 2026-11-29, Frank, verbatim: "Accept V14 (b) for 0.6." (asked in the LINE06 session chat on 2026-11-29, after the verdicts at C' = 139a20e7 were judged that day, RP §8.5 message 2; for 0.6.0 the user's chat answers replace Decision Desk cards for messages 1 and 2; PTC ends at the saddle from 149 of 441 starts on both CI legs, unchanged, `docs/reviews/REL060-verdicts.md`) | `paths:src/openflowsheet/**,benchmarks/t08/ptc_r1/**,docs/reviews/T08-verdict-V14b.md` | `6d092ba63b7bbb4f796638643568ab00069f1c2e65153d2ae356f6372223e18d` | `139a20e774ee45c506a7577414f01231e12b5b42` |

- Replaced at C2 = 60a3cd7a, 2026-12-24, by the user's confirmation after the verdicts (decision items; scope and fingerprint unchanged):

  | V17 carry | carry `v17-c3`'s agent evidence (V17: G17 met, 27 of 30, on 0.6.0's product; its base is link c_13, R-1076) to 0.7.0 across the eight served-surface changes since, c_14 to c_21, which no agent has seen: R-1077, R-1078, R-1079, R-1081, R-1109, PRISMA-A2, R-1101 and F5-A11 (R-1131), with no new agent run; and T08.B50's surface across all twenty-one links, these eight and c_1 to c_13: R-192, R-234, R-295, R-934, R-950, R-960, R-1000, R-1010, R-1030, R-1051, R-1072, R-1073, R-1076 (RP §4.4 as amended by A-15, R-1134). Alternative: a new billed campaign `v17-c4` on 0.7's surface | accepted, 2026-12-23, the user, Decision Desk card `ofs-line07-rel070-v17-carry`, choice A ("The old test counts; say so in the notes"), signed 2026-12-23T17:18:46Z: "For 0.7.0, carry `v17-c3`'s agent evidence (G17 met, 27 of 30, on 0.6.0's product) across the eight served-surface changes since (R-1077, R-1078, R-1079, R-1081, R-1109, PRISMA-A2, R-1101, F5-A11 which is R-1131), with no new agent run, and T08.B50's surface across all twenty-one links. The orchestrator writes this as the replacement `V17 carry` row at the release candidate, on condition that step 8 (the surface chain) passes there with these links; this waives RP §8.5's "dated on or after Judged" for this row at 0.7.0 only. RP amendment A-15 (R-1134), which names `v17-c3` as the 0.7 line's agent record, is accepted." The card's condition is met: step 8 passes at C2 = 60a3cd7a with 21 links (26/26 on `ref-x86-64` and on both CI Linux legs, `docs/REL070-rc-record.md`) | `extract:links + extract:served_digest` | `680bf0a98bdb5539967341a394499234ad1115c86f9796e5763c3f2da92e3f26` | `60a3cd7a2c38dda6e1eac4b5b536e5802bdf6b3d` |

- Lapsed at C = 2944a87e, 2026-12-25 (failure clauses):

  | V14 (b) | accepted, 2026-12-24, the user, Decision Desk card `ofs-line07-rel070-dates`, choice A ("Confirm both answers, continue the release"), signed 2026-12-24T08:41:40Z: "Accept V14 (b) for 0.7.0 at the release candidate 60a3cd7a2, as for 0.6.0 (PTC ends at the saddle from 149 of 441 starts on both CI platforms, identical to 0.6.0), and confirm the V17 carry for 0.7.0 as signed on card `ofs-line07-rel070-v17-carry` A (`v17-c3`'s agent evidence, 27 of 30 on 0.6.0's product, across the eight surface changes since, with no new agent run). The orchestrator writes both rows in `release/acceptances.md` with the date of this signature, and the release continues under card `ofs-line07-rel070-presign` A, whose other conditions stay in force." (asked after the verdicts at C2 = 60a3cd7a were judged that day, `docs/reviews/REL070-verdicts.md`, F-1) | `paths:src/openflowsheet/**,benchmarks/t08/ptc_r1/**,docs/reviews/T08-verdict-V14b.md` | `fa39555e2ba1b1e55bf823c81a11a305d741c8525cfdf69ebbda40c60c0bbf83` | `60a3cd7a2c38dda6e1eac4b5b536e5802bdf6b3d` |
