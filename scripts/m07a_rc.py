"""M07a WO-5: the alpha's step 8, the surface chain and G16-b (V02 alpha release spec §5.3, §8.2).

`0.2.0a1`'s RC job runs `scripts/t08_rc.py`'s subcommands unchanged for steps 1–10 except step 8
(§8.2). T08.A49's check, `t08_rc.py surface`, pins the served MCP tool list to R-133's digest
`171dd768…`; that digest moved twice since (MR-1), and `t08_rc.py`'s A49 constants are 0.1 records
that are not edited (R-192, R-234). This script's `surface` subcommand replaces step 8 (MR-6) and
writes M07a.A37's record:

1. the served digest `d(T(C_α))` is the last link's registered digest `D_m`;
2. stripping link m's additions, then link m−1's from that result, and so on down to link 1, gives
   `D_{k−1}` after each strip, ending at R-133's `D_0` (each strip is applied to the previous
   strip's output; two separate strips of the served list do not satisfy this);
3. with every link stripped, `v17-c2`'s `validate.md` and `commit_change.md` in place of the served
   two give `v17-c2`'s `6d13e13d…` (R-137), which carries A49's request/response-schema clause;
4. the MCP tools are exactly the 17 of `V17_C2_FILE_SHA256`, and each description file's SHA-256 is
   that table's value, except `validate` and `commit_change`, whose files are R-133's;

then G16-b, every run clean against the carried-surface reference
(`scorer.CARRIED_SURFACE_REFERENCE_PATH`: `t07_reference_t08.json` at the alpha,
`t07_reference_rrc.json` from RRC on, V17 spec Amendment RRC-1, `t07_reference_c3.json` from V17-c3,
`t07_reference_f8.json` from F8-1 on). The run count is the document's tasks times its
`reference_clients` (`reference.expected_runs()`): 40 of 40 under the t08, rrc and c2 documents (ten
tasks, four transports), 55 of 55 under c3 and f8 (eleven tasks, the five transports with
`mcp-http`). The loop is `t08_rc.step_surface`'s, restated here because that step is not edited.
§5.3's negative controls (i)–(iv) are in `tests/test_m07a_surface_chain.py`.

**The links** (§5.3's table; a new MCP-visible change is a new link with a register entry, a strip
function, a registered digest and Frank's carry extended to name it):

- c_1, R-192 (ADR 0019 Amendment 3, A3.2): `elements` in `diff_revisions`'s `outputSchema`;
  `D_1` = `6c4375b4…` (`tests/test_t08_w2_surface_digest.py`'s `M06_A3_SERVED_SHA256`).
- c_2, R-234 (M02 note §14 B1): M02's enum values, branches, members and `$defs`, stripped by
  `tests/m02_schema_support.py`'s `without_m02` (R-234's decomposition function); `D_2` =
  `383b4e2c…`, the digest served on the tree that merged M02 into `main` (M02's manifest at
  `ba90619` records it as `checks[0].value.mcp_tool_list.served_sha256`; build decision B-WO5-1).
- c_3, R-295 (ADR 0037 D6, ADR 0019 Amendment 5): M04's `surrogate_study` job kind, stripped by
  `tests/m04_schema_support.py`'s `without_m04` (R-295's decomposition function); `D_3` =
  `455d01eb…`, registered at the alpha's merge into `main` (R-457).
- c_4, R-934 (ADR 0058 D5, D7): MSG's `RunResult.failure` and its `explain` tool, stripped by
  `tests/msg_schema_support.py`'s `without_msg` (MSG-G10's decomposition function); `D_4` =
  `eaff4585…`, measured at MSG WO-11 after `explain.md`'s review edits
  (`tests/test_t08_w2_surface_digest.py`'s `MSG_SERVED_SHA256`; `1ca06b37…` at WO-7, `b083ffe1…` at
  WO-6, before `explain`).
- c_5, R-950 (ADR 0070, ADR 0019 Amendment 15): X02's `solve_body.warm_start` (and the experiment
  request's `start` and result's `profile_sha256`, where served), stripped by
  `tests/x02_schema_support.py`'s `without_x02`; `D_5` = `f51b69bf…`, measured on the tree that
  merged `main` (MSG's c_4) into `wp/X02` (`tests/test_t08_w2_surface_digest.py`'s
  `X02_SERVED_SHA256`; `0af895a0…` at X02 WO-2, over M04's list before MSG).
- c_6, R-960 (ADR 0071, ADR 0019 Amendment 16): OPT's `optimize` job operation (enum value, the
  request and result branches, `job_result.optimization`, six artifact kinds), `validate`'s
  `optimization` member, and the two description texts it changed (`validate.md`,
  `submit_job.md`, restored from their pre-OPT copies), stripped by
  `tests/opt_schema_support.py`'s `without_opt`; `D_6` = `3fdc797a…`, measured on the tree that
  merged `main` (X02's c_5) into `wp/OPT` (`tests/test_t08_w2_surface_digest.py`'s
  `OPT_SERVED_SHA256`; `3fb06cad…` at OPT WO-6, as c_4 over M04's list before MSG and X02; OPT
  D-51, D-59, D-87). Item 4 judges the texts with every link's description change undone
  (`texts_before_links`).
- c_7, R-1000 (ADR 0068, ADR 0019 Amendment 13): ST's `get_stream_table` tool, stripped by
  `tests/st_schema_support.py`'s `without_st` (ST G12's decomposition function); `D_7` =
  `553b7612…`, measured on the tree that merged `main` (OPT's c_6) into `wp/ST`
  (`tests/test_t08_w2_surface_digest.py`'s `ST_SERVED_SHA256`; `ebb4ca84…` as c_5 over MSG's list
  before X02 and OPT, `6705fb05…` at ST WO-3; ST WO-7).
- c_8, R-1010 (ADR 0075, ADR 0019 Amendment 17): X04's display units — `project_summary`'s
  `ambient_pressure`, an explanation number's `display`, `job_result`'s `display_units`, the
  `display_units` request member of `get_job_result` and `get_stream_table`, and the two
  description texts it changed (`get_job_result.md`, `get_stream_table.md`, restored from their
  pre-X04 copies), stripped by `tests/x04_schema_support.py`'s `without_x04`; `D_8` = `6be1c002…`,
  measured on the tree that merged `main` (ST's c_7) into `wp/X04`
  (`tests/test_t08_w2_surface_digest.py`'s `X04_SERVED_SHA256`; X04's final work order). Item 4
  judges both texts in their pre-X04 form (`texts_before_links`).
- c_9, R-1030 (ADR 0060 D11, ADR 0019 Amendment 7): F1's two tools, `list_capabilities` and
  `check_admission`, stripped by `tests/f1_schema_support.py`'s `without_f1`; `D_9` =
  `e2c44b6b…`, re-taken at the F1 review's fix round on `wp/F1` when the design lane's review
  edited both texts (`e59f3d22…` at F1-WO4a, `24966bee…` at F1-WO4b, when the draft form changed
  `check_admission.md`; `tests/test_t08_w2_surface_digest.py`'s `F1_SERVED_SHA256`). F1 changed
  no existing text; its two files are pinned at their own hashes (`F1_FILE_SHA256`).
- c_10, R-1051 (ADR 0061 D13, ADR 0019 Amendment 8): F3's five tools of the protocol `Records`
  (`search_records`, `get_record`, `register_record`, `validate_record`, `assess_rights`),
  stripped by `tests/f3_schema_support.py`'s `without_f3`; `D_10` = `f7ec3c94…`, measured at
  F3-WO5b on `wp/F3` (`248c2e74…`) and re-taken at the F3 review 2 fix round, whose C6 gave
  `validate_record`'s report items `at` (`153b892e…`) and whose C11 applied the design lane's
  edits to four of the five texts (`tests/test_t08_w2_surface_digest.py`'s `F3_SERVED_SHA256`).
  F3 changed no existing text; its five files are pinned at their own hashes (`F3_FILE_SHA256`).
- c_11, R-1072 (ADR 0062 D1, ADR 0019 Amendment 9): F2's 14 quantity kinds, appended to the kind
  enum that `list_models`' `outputSchema` serves at its two `specifications` places, and the
  sentence F2-WO1 added to that enum's description, stripped by `tests/f2_schema_support.py`'s
  `without_f2`, and the one description text F2-WO8 changed (`check_admission.md`, the F2
  review's ruling 3: `<schema_version 1 or 2 document>`), restored from its pre-F2 copy by the
  same strip; `D_11` = `8eee5313…`, measured at F2-WO8 on `wp/F2`
  (`tests/test_t08_w2_surface_digest.py`'s `F2_SERVED_SHA256`). F2 adds no tool; item 4 judges
  `check_admission.md` in its pre-F2 form (`texts_before_links`), at F1's pinned hash.
- c_12, R-1073 (ADR 0078 D6, ADR 0019 Amendment 18): X06's branches (X06-WO2, D2) and solve
  policies (X06-WO3, D4) — the three tools of the protocol `Branches` (`list_branches`,
  `create_branch`, `delete_branch`) and the two of `SolvePolicies` (`register_solve_policy`,
  `get_solve_policy`) and, from X06-WO4 (D5), the four of `Administration` (`get_policy`,
  `grant_capability`, `revoke_capability`, `set_ambient_pressure`), the
  ChangeSet's optional `branch` member wherever the ChangeSet is served, and the two description
  texts it changed (`commit_change.md`, `preview_change.md`, restored from their pre-X06 copies),
  stripped by `tests/x06_schema_support.py`'s `without_x06`; `D_12` = `ba4b5ce5…`, measured at
  the X06 fix round on `wp/X06`, the review's three text edits (`7e8393a5…` at X06-WO2,
  `4a80f77f…` at X06-WO3, `d0f0c8b7…` at X06-WO4;
  `tests/test_t08_w2_surface_digest.py`'s `X06_SERVED_SHA256`), and re-taken at X06-FR0 on
  `wp/X06` after the merge of `wp/F2`'s F2-WO8 (`7792576e…` before). F2 merges first, so c_12
  decomposes onto F2's c_11 (R-1072, R-1073: the second to merge decomposes onto the first's).
  Its nine new files are pinned at their own hashes (`X06_FILE_SHA256`); item 4 judges the two
  changed texts in their pre-X06 form (`texts_before_links`).
- c_13, R-1076 (ADR 0067 D5, ADR 0019 Amendment 12): F8's replay-report additions, the reserved
  mode `forced_replay` and the two optional members `registry_comparison` and
  `data_availability`, served in `get_job_result`'s `outputSchema` (D3's artifact kinds move only
  R4-G3 snapshots: MCP serves the kind enum opened), stripped by `tests/f8_schema_support.py`'s
  `without_f8`; `D_13` = `de241b22…`, re-taken at F8-FR1 on `wp/F8` after the merge of `wp/X06`
  (`3571c5c3…` at F8-FR0 after `wp/F2`'s F2-WO8, `c11d3877…` before;
  `tests/test_t08_w2_surface_digest.py`'s `F8_SERVED_SHA256`). F2 and X06 merge first, so c_13
  decomposes onto X06's c_12 (R-1072, R-1073: the third to merge decomposes onto the second's).
  F8 adds no tool and changes no description text, so item 4 is unchanged by it.
- c_14, R-1077 (ADR 0064 D3, F5-S2a): F5's third phase contract `F5-phase-contract-v3` and its
  description sentence, served in the solve-policy schema that `register_solve_policy`'s input
  and `get_solve_policy`'s output embed, stripped by `tests/f5_schema_support.py`'s `without_f5`;
  `D_14` = `845c352e…` (`tests/test_t08_w2_surface_digest.py`'s `F5_SERVED_SHA256`), which
  decomposes onto F8's c_13 (`D_13` = `de241b22…`). F5 adds no tool and changes no description
  text, so item 4 is unchanged by it.
- c_15, R-1078 (ADR 0063 D6, F4-WO4a): F4's `energy_check` member and the named
  `scales.specific_enthalpy` property, served in the solve-policy schema that
  `register_solve_policy`'s input and `get_solve_policy`'s output embed, stripped by
  `tests/f4_schema_support.py`'s `without_f4`; `D_15` = `59eba35f…`
  (`tests/test_t08_w2_surface_digest.py`'s `F4_SERVED_SHA256`), which decomposes onto F5's c_14
  (`D_14` = `845c352e…`). F4 adds no tool and changes no description text, so item 4 is
  unchanged by it.
- c_16, R-1079 (ADR 0065 D5, ADR 0019 Amendment 10; F6-A10): `check_admission`'s per-side
  request member `sides` (`{unit, sides: {<side>: {method, definition}}}`), served in that tool's
  input schema, stripped by `tests/f6_schema_support.py`'s `without_f6`; `D_16` = `046edf69…`
  (`tests/test_t08_w2_surface_digest.py`'s `F6_SERVED_SHA256`), which decomposes onto F4's c_15
  (`D_15` = `59eba35f…`). F6 adds no tool and changes no description text, so item 4 is
  unchanged by it.
- c_17, R-1081 (LINE07-SL-18-R ruling 1, ADR 0065 Amendment 10 part 2; F8-SL-18d): the route
  value `v2_compiled` and its description sentence, served in `get_job_result`'s `outputSchema`
  (`run_result.solve_path`), and the offered policy `F6-compiled-v1` (no served list carries it),
  stripped by `tests/f8_route_schema_support.py`'s `without_f8_route`; `D_17` = `46ab5311…`
  (`tests/test_t08_w2_surface_digest.py`'s `F8_ROUTE_SERVED_SHA256`), which decomposes onto F6's
  c_16 (`D_16` = `046edf69…`). SL-18d adds no tool and changes no description text, so item 4 is
  unchanged by it.
- c_18, R-1109 (ADR 0019 Amendment 19, ADR 0061 Amendment 1 item 3; X11-WO2): the tool `fit_record`
  (X11 registration 1.5) and, from X11-WO3, the member `origins` of each `search_records` item
  (registration 1.4), both stripped by `tests/x11_schema_support.py`'s `without_x11`; `D_18` is
  `tests/test_t08_w2_surface_digest.py`'s `X11_SERVED_SHA256`, which decomposes onto SL-18d's c_17
  (`D_17` = `46ab5311…`). Its one new file is pinned at its own hash (`X11_FILE_SHA256`); X11
  changes no existing text.
- c_19, PRISMA-A2 (ADR 0062 Amendment PRISMA-A2; PRISMA-WO3): the three isotherm quantity kinds
  (`specific_amount`, `reciprocal_pressure`, `mass_density`) and one sentence, appended to the
  kind enum of `quantity.schema.json` that `list_models`' `outputSchema` embeds, stripped by
  `tests/prisma_schema_support.py`'s `without_prisma`; `D_19` = `9724cb2a…`
  (`tests/test_t08_w2_surface_digest.py`'s `PRISMA_SERVED_SHA256`), re-taken at the merge of
  `main` into `wp/PRISMA` (`68933ab5…` before, onto SL-18d's c_17). X11 merges first, so c_19
  decomposes onto X11's c_18 (`D_18` = `eff1f10a…`). It adds no tool and changes no description
  text, so item 4 is unchanged by it.
- c_20, R-1101 (X17-WO1, ruling LINE07-X17-WO1-R4): R-1101's four quantity kinds and one sentence
  in the kind enum, served twice in `list_models`' `outputSchema`, stripped by
  `tests/x17_schema_support.py`'s `without_x17`, and (X17-WO4, R-1103) `get_stream_table`'s
  optional input property `transport`, stripped by the same link; `D_20` = `724a4809…`
  (`tests/test_t08_w2_surface_digest.py`'s `X17_SERVED_SHA256`), re-taken at the merge of `main`
  into `wp/X17` (`0b168aaa…` before, as c_18 onto SL-18d's c_17; `e5c04710…` before X17-WO4).
  X11 and PrISMa merge first, so c_20 decomposes onto PrISMa's c_19 (`D_19` = `9724cb2a…`). X17
  adds no tool and changes no description text, so item 4 is unchanged by it.
- c_21, F5-A11 (ADR 0064 Amendment 11; F6-SATB, registered at F6-INTEG3): the second value of
  `solve-policy.schema.json`'s `cycle_rule`, served in `register_solve_policy`'s `inputSchema` and
  `get_solve_policy`'s `outputSchema`, stripped by `tests/f6_cycle_schema_support.py`'s
  `without_f6_cycle`; `D_21` = `01991c15…` (`tests/test_t08_w2_surface_digest.py`'s
  `F6_CYCLE_SERVED_SHA256`), onto X17's c_20 (`D_20` = `724a4809…`). It adds no tool and changes no
  description text, so item 4 is unchanged by it.
- c_22, F7-A1 (ADR 0066 D3 and Amendment 1 A-3b; F7-WO1): the four quantity kinds `volume`, `time`,
  `amount`, `energy` and one sentence in `list_models`' output schema, and the registry kind
  `holdup_kind` in `list_capabilities`' and `get_job_result`'s schemas, stripped by
  `tests/f7_schema_support.py`'s `without_f7`; `D_22` = `becc5077…`
  (`tests/test_t08_w2_surface_digest.py`'s `F7_SERVED_SHA256`), onto F6-SATB's c_21. It adds no
  tool and changes no description text, so item 4 is unchanged by it.
- c_23, R-1166 (ADR 0082 D5; X13): the quantity kind `volumetric_reaction_rate` and one sentence in
  `list_models`' output schema, stripped by `tests/x13_schema_support.py`'s `without_x13`; `D_23` =
  `e55970a0…` (`tests/test_t08_w2_surface_digest.py`'s `X13_SERVED_SHA256`), onto F7's c_22. It
  adds no tool and changes no description text, so item 4 is unchanged by it.
- c_24, R-1280 (ADR 0066 D11; F7-WO7a): the job operation `run` with its body, the job result's
  `run_kind`, `result` and `verification_status`, and the validation tasks `transient`,
  `synthesis`, `batch` and `analysis` with their statuses, stripped by
  `tests/f7_runs_schema_support.py`'s `without_f7_runs`; `D_24` = `90af83fe…`
  (`tests/test_t08_w2_surface_digest.py`'s `F7_RUNS_SERVED_SHA256`), onto X13's c_23. It adds no
  tool and changes no description text, so item 4 is unchanged by it.
- c_25, R-1314 (ADR 0066 D11, D12, ADR 0019 Amendment 11; F7-WO7b): the tool `submit_run`, the
  progress members `time_s`, `time_end_s` and `segment`, and the `run` body's description without
  its last sentence, stripped by `tests/f7_submit_schema_support.py`'s `without_f7_submit`; `D_25`
  = `6bde9407…` (`tests/test_t08_w2_surface_digest.py`'s `F7_SUBMIT_SERVED_SHA256`), onto c_24.
  Its one new file is pinned at its own hash (`F7_SUBMIT_FILE_SHA256`); it changes no existing text.
- c_26, R-1326 (ADR 0066 D12, D14, Amendment 1 A-9; F7-WO8): the seven artifact kinds of D12 and the
  `optimize` body's `resume_from`, stripped by `tests/f7_checkpoint_schema_support.py`'s
  `without_f7_checkpoint`; `D_26` = `111848e6…` (`tests/test_t08_w2_surface_digest.py`'s
  `F7_CHECKPOINT_SERVED_SHA256`), onto c_25. It adds no tool and changes no description text.
- c_27, R-1353 (F7-FIX-D; docs/reviews/LINE08-F7-review-C.md, C-2): the reviewed text of
  `submit_run`, restored by `tests/f7_fixd_schema_support.py`'s `without_f7_text`; `D_27` =
  `7ec33439…` (`tests/test_t08_w2_surface_digest.py`'s `F7_TEXT_SERVED_SHA256`), onto c_26.
- c_28, R-1354 (ADR 0066 Amendment 2, B-5; F7-FIX-D): a run's document is no longer named by
  `{sha256}`, put back by `tests/f7_fixd_schema_support.py`'s `with_document_sha256`; `D_28` =
  `a6fafa0c…` (`F7_DOCUMENTS_SERVED_SHA256` there), onto c_27. It changes no description text.
- c_29, R-1349 (X07b design section 4.4; X07B-3a): the optional member `environment_record` of the
  optimization report's `solver.environment`, served in `get_job_result`'s output schema, stripped
  by `tests/x07b_schema_support.py`'s `without_x07b`; `D_29` = `77c7b1ab…`
  (`tests/test_t08_w2_surface_digest.py`'s `X07B_SERVED_SHA256`), onto F7-FIX-D's c_28. It adds no
  tool and changes no description text, so item 4 is unchanged by it.
- c_30, R-1424 (ADR 0066 Amendment 3, C-1; TX-WO6B): `submit_run` takes the scenario of a run in
  time as the document itself, taken out by `tests/tx_scenario_schema_support.py`'s
  `without_scenario_document`; `D_30` = `4d061fd6…` (`TX_SCENARIO_SERVED_SHA256` there), onto
  X07b's c_29. It moves the tool's `inputSchema` only.
- c_31, R-1450 (TX-WO9; card `ofs-08-scenario-request`, A): the signed text of `submit_run`,
  taken out by `tests/tx_text_schema_support.py`'s `without_tx_text`; `D_31` = `983bf9dc…`
  (`tests/test_t08_w2_surface_digest.py`'s `TX_TEXT_SERVED_SHA256`), onto c_30. It moves that
  tool's description only.
- c_32, R-1458 (ADR 0066 Amendment 5, E-2; TX-WO17): the tool `get_trajectory`, taken out by
  `tests/tx_read_schema_support.py`'s `without_tx_read`; `D_32` = `8553835c…`
  (`TX_READ_SERVED_SHA256` there), onto c_31. Its one new file is pinned at its own hash
  (`TX_READ_FILE_SHA256`); it changes no existing text and no other tool.
- c_33, R-1461 (card `ofs-08-read-a-run`, A): the signed texts of `submit_run` and
  `get_artifact`, taken out by `tests/tx_signed_schema_support.py`'s `without_tx_signed`;
  `D_33` = `f4776213…` (`TX_SIGNED_SERVED_SHA256` there), onto c_32. It moves the two
  descriptions only.

The released 0.2.0a1 ran the two-link chain (its committed record at `C_α²`); a re-run of the
alpha's step 8 uses this script at the tag.

**Registered values** are restated with their sources, and `tests/test_m07a_surface_chain.py`
holds each equal to its source.

    PYTHONPATH=src:. python scripts/m07a_rc.py surface --out <path>
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

sys.path.insert(0, str(Path(__file__).resolve().parent))
import t08_rc  # noqa: E402

ROOT: Final = t08_rc.ROOT
DESCRIPTIONS: Final = ROOT / "src" / "openflowsheet" / "application" / "bindings" / "descriptions"
V17_C2_TEXTS: Final = ROOT / "tests" / "fixtures" / "t08" / "v17_c2_descriptions"

Tools = list[dict[str, Any]]

#: R-133's digest, the chain's end `D_0` (`t08_rc.py`'s 0.1 constant, read, not restated).
D_0: Final = t08_rc.R133_DESCRIPTIONS_SHA256
#: `v17-c2`'s served digest (R-137), item 3's target.
V17_C2_DIGEST: Final = t08_rc.V17_C2_DESCRIPTIONS_SHA256
#: The two files N1 and N2 changed (R-133).
CHANGED: Final = ("commit_change", "validate")
#: Each description's SHA-256 as `v17-c2` served it (`tests/test_t08_w2_surface_digest.py`'s
#: `V17_C2_FILE_SHA256`, the table of `docs/reviews/T08-description-review.md`).
V17_C2_FILE_SHA256: Final = {
    "cancel_job": "e87d799cbe4c32f845772273180fc44d0571fc09a4071a41bd5ef299fab1e557",
    "commit_change": "53266974fe402613f3b147da7bc4673c5d57f55d2f3bf9f7c5dc48f5c9b0b384",
    "diff_revisions": "4a351ae2d7f67e5ff026cc5551109eeb19d7556eedbd2dd50298032858430fea",
    "get_artifact": "22cb20636e1f01efa15af3458e83978ad762e5d5279229db8d8723e6e7122883",
    "get_job": "349d0218d98e272591986daddfd1a87474d37c6a7d473f355e90ddfbf14a56b7",
    "get_job_result": "7eeab9bbee35cd31f55269dd2cd5de2ba4147d531a58ea4b5103e8c903f3520d",
    "get_project": "9ac0612f06676a8ebea3ff185df1fb942a3350efb79f63be53c1c05244aec6fb",
    "get_revision": "02442571d8c73ce99121f9248e712214fde89cca7d493c88876f6eb018cae932",
    "inspect_structure": "4e7c30320406679057dba4933e89a3e77f769538106b396961c1b677c45c9e8d",
    "list_job_events": "66b1ec26d3b22a53e17e43732d56496fd3e28db339298b0e3557987ef836c7d3",
    "list_jobs": "ffe3183f0de54bcf71b90151d8170915af647182bea734a682719fd8e04a6e03",
    "list_models": "941766bdd62094110bf39cacc25c6515efac4041e782f2cae8c5abcacd291db7",
    "list_revisions": "12c3e8f9c506c79fb7ef52e23630ac3cea548c04ed5b80b2e5f0a629a5beaec4",
    "preview_change": "a90d23555bc367af9f91e62704f7f4bc3e5a41d386f99d36a65a89cb7e70b701",
    "submit_job": "61b8509cafb9b4ab101e54622b68b36cf8e938b54df65db105b29b5c36c1771d",
    "validate": "302dc544f519046e25efe6d5a5e83840b6017bfbd36d94a3e3e54435eaae7c12",
    "wait_job": "4a5b99596c771bf6b3254fa9c294e8ad32077de45c3a2e64b93eda0dca37a01c",
}
#: c_4 (R-934, ADR 0058 D7): the one tool MSG added, `explain`, its file pinned as `v17-c2`'s are.
#: Its two reviews are `REVIEW.json`'s, which `tests/test_t08_w2_description_reviews.py` holds.
MSG_FILE_SHA256: Final = {
    "explain": "f1fca282f28f7e1a0f0dc6407bb405734f18b811fc97f7e0f5d0b0afac9b8d3e",
}
#: c_7 (R-1000, ADR 0068): the one tool ST added, `get_stream_table`, its file pinned as MSG's is,
#: after the ST review's three description edits. Its two reviews were `REVIEW.json`'s (design
#: lane, `docs/reviews/ST-review.md`; Frank's, 2026-11-08) until X04's c_8 changed the file; item 4
#: judges its pre-X04 copy (`texts_before_links`).
ST_FILE_SHA256: Final = {
    "get_stream_table": "76ac57f3a89b616157986b1b650a2793d1fa3271f705745c8c853249aa59fe1d",
}
#: c_9 (R-1030, ADR 0060 D11): the two tools F1 added, their files pinned as ST's is. Their reviews
#: (design lane; Frank's) are pending in `REVIEW.json`.
F1_FILE_SHA256: Final = {
    "check_admission": "e758eeb60054cb4dbc200a0106d5919edd8e3ede618a58e46345bda509d03a65",
    "list_capabilities": "4999ee1af99efa6261ce1a4524a42b65a975704d3a7f1edd0ae73964e337fd5e",
}
#: c_10 (R-1051, ADR 0061 D13): the five tools F3 added, their files pinned as F1's are, at the
#: texts of the F3 review 2 fix round (C11, the design lane's edits). Their reviews (design lane;
#: Frank's) are pending in `REVIEW.json`.
F3_FILE_SHA256: Final = {
    "assess_rights": "b9c5a7f5d2853dbf927946515fcfac5db6e2ca0c7de133d99d459345d8e11a53",
    "get_record": "eaf900f8d831cd9e7723d39787d8839728da10a94f517551baed6ad0334c9219",
    "register_record": "de9cb3b51546e2a35836dd67771fbb439ab57a84a34655ad4ec87db881aedc20",
    "search_records": "3e9067682714ce53c370d643c345f920fa3f22755abf2a604485202437b9059d",
    "validate_record": "7661ac4dbef2a2c9c881c2d35eab35b2393dfec0265689e2c45315a1447fb502",
}
#: c_12 (R-1073, ADR 0078 D2.5, D4.5, D5.2): the three tools X06-WO2 added, the two of X06-WO3
#: and the four of X06-WO4, their files pinned as F3's are.
#: `REVIEW.json`: the design lane's reviews recorded (X06 review ruling 2); the human ones pending.
X06_FILE_SHA256: Final = {
    "create_branch": "c5a5108a87a6eb0a36cf3c3e3a828c702728ac37f5f6381b94c07143302199a6",
    "delete_branch": "0220874b57aecf2be3314c72b9558ab027c2ccf9155360e18750b77884abba3c",
    "list_branches": "73b23d6b7c8e6b4ae3aef988de477945c1c0c63647fb3aff9a03a18b78b3083f",
    "get_solve_policy": "d471d3547aff611b701ba26a38402205109ac30ce4eb81f3ba2313f7de8b185a",
    "register_solve_policy": "a246826c9c6df511e33f7679b459b52ab825f916dbedb3a4cbd7f2abda61ce7c",
    "get_policy": "e323b09a047aa5bea6929806657d9fad13e67da762258a1109969a8229bdca74",
    "grant_capability": "c85ad53d684ee83f63dd20e8b4c534bb8c0f7a049db21faa5bf314ca58e8e87f",
    "revoke_capability": "a2b603410c53121a938b1a1473400df1b022c8092cd646d6aa07d3e88b660194",
    "set_ambient_pressure": "e48673d10cadd0de650e8d25aad857fc17936abca9bdecab1242d54e89b96573",
}
#: c_18 (R-1109): the tool X11-WO2 added, its file pinned as F3's are. Its reviews are pending in
#: `REVIEW.json`.
X11_FILE_SHA256: Final = {
    "fit_record": "ca6f9fde86862bcb860774b5746df5c5b3266506ade60eecd2031eaff2095cfc",
}
#: F7-WO7b (R-1314): the new operation's description file.
F7_SUBMIT_FILE_SHA256: Final = {
    "submit_run": "9cc5b1627e7e3a50301dc54dd3d68f3a0bc4e011cd9c0b0484121aaabeb529ea"
}
#: c_32 (R-1458, ADR 0066 Amendment 5): the one tool TX added, `get_trajectory`, its file pinned as
#: F7's is. Its reviews (design lane; the user's) are `REVIEW.json`'s.
TX_READ_FILE_SHA256: Final = {
    "get_trajectory": "7342fbb29dcd0e1711c8c6268188b0d327af8066490e895e2c64fd42dcc30761",
}
#: The two changed files as R-133 carried them: their reviewed hashes in `REVIEW.json` as v0.1.0
#: released it (`PUBLIC_ROOT`).
R133_FILE_SHA256: Final = {
    "commit_change": "fd7ff7a808c6f0dbd3af2a45eb5b62c83c7e104a1ef433fc96a6fbbc6a05dd32",
    "validate": "1025385ae14e0fb4dde1b65f79c71e1bff19eb87559e7fa740d3b3357e754d7e",
}


def digest(tools: Tools) -> str:
    """`harness.tool_descriptions_sha256`'s rule on a tool list already dumped."""
    from openflowsheet.canonical import canonical_json  # noqa: PLC0415

    return hashlib.sha256(canonical_json(tools)).hexdigest()


def served_tools() -> Tools:
    """`T(C)`: the served MCP tool list as the digest rule dumps it."""
    from openflowsheet.application.bindings import mcp  # noqa: PLC0415

    mcp.tools.cache_clear()
    try:
        return [tool.model_dump(mode="json", exclude_none=True) for tool in mcp.tools()]
    finally:
        mcp.tools.cache_clear()


def strip_a3_2(tools: Tools) -> Tools:
    """s_1 (R-192): `tools` without `elements` in `diff_revisions`'s `outputSchema`."""
    out = copy.deepcopy(tools)
    for tool in out:
        if tool["name"] == "diff_revisions":
            schema = tool["outputSchema"]
            schema["properties"].pop("elements", None)
            schema["required"] = [name for name in schema["required"] if name != "elements"]
    return out


def strip_m02(tools: Tools) -> Tools:
    """s_2 (R-234): `tools` without M02's additions (`m02_schema_support.without_m02`)."""
    t08_rc._tests_on_path()
    from m02_schema_support import without_m02  # noqa: PLC0415

    stripped = without_m02(copy.deepcopy(tools))
    assert isinstance(stripped, list)
    return stripped


def strip_m04(tools: Tools) -> Tools:
    """s_3 (R-295): `tools` without M04's additions (`m04_schema_support.without_m04`)."""
    t08_rc._tests_on_path()
    from m04_schema_support import without_m04  # noqa: PLC0415

    stripped = without_m04(copy.deepcopy(tools))
    assert isinstance(stripped, list)
    return stripped


def strip_msg(tools: Tools) -> Tools:
    """s_4 (R-934): `tools` without MSG's additions (`msg_schema_support.without_msg`)."""
    t08_rc._tests_on_path()
    from msg_schema_support import without_msg  # noqa: PLC0415

    stripped = without_msg(copy.deepcopy(tools))
    assert isinstance(stripped, list)
    return stripped


def strip_x02(tools: Tools) -> Tools:
    """s_5 (R-950): `tools` without X02's additions (`x02_schema_support.without_x02`)."""
    t08_rc._tests_on_path()
    from x02_schema_support import without_x02  # noqa: PLC0415

    stripped = without_x02(copy.deepcopy(tools))
    assert isinstance(stripped, list)
    return stripped


def strip_opt(tools: Tools) -> Tools:
    """s_6 (R-960): `tools` without OPT's additions (`opt_schema_support.without_opt`), with the
    two description texts OPT changed restored."""
    t08_rc._tests_on_path()
    from opt_schema_support import without_opt  # noqa: PLC0415

    stripped = without_opt(copy.deepcopy(tools))
    assert isinstance(stripped, list)
    return stripped


def strip_x04(tools: Tools) -> Tools:
    """s_8 (R-1010): `tools` without X04's additions (`x04_schema_support.without_x04`), with the
    two description texts X04 changed restored."""
    t08_rc._tests_on_path()
    from x04_schema_support import without_x04  # noqa: PLC0415

    stripped = without_x04(copy.deepcopy(tools))
    assert isinstance(stripped, list)
    return stripped


def strip_st(tools: Tools) -> Tools:
    """s_7 (R-1000): `tools` without ST's tool (`st_schema_support.without_st`)."""
    t08_rc._tests_on_path()
    from st_schema_support import without_st  # noqa: PLC0415

    stripped = without_st(copy.deepcopy(tools))
    assert isinstance(stripped, list)
    return stripped


def strip_f1(tools: Tools) -> Tools:
    """s_9 (R-1030): `tools` without F1's two tools (`f1_schema_support.without_f1`)."""
    t08_rc._tests_on_path()
    from f1_schema_support import without_f1  # noqa: PLC0415

    stripped = without_f1(copy.deepcopy(tools))
    assert isinstance(stripped, list)
    return stripped


def strip_f3(tools: Tools) -> Tools:
    """s_10 (R-1051): `tools` without F3's five tools (`f3_schema_support.without_f3`)."""
    t08_rc._tests_on_path()
    from f3_schema_support import without_f3  # noqa: PLC0415

    stripped = without_f3(copy.deepcopy(tools))
    assert isinstance(stripped, list)
    return stripped


def strip_f2(tools: Tools) -> Tools:
    """s_11 (R-1072): `tools` without F2's 14 kinds and their sentence, with the one description
    text F2 changed (`check_admission`) restored (`f2_schema_support.without_f2`)."""
    t08_rc._tests_on_path()
    from f2_schema_support import without_f2  # noqa: PLC0415

    stripped = without_f2(copy.deepcopy(tools))
    assert isinstance(stripped, list)
    return stripped


def strip_x06(tools: Tools) -> Tools:
    """s_12 (R-1073): `tools` without X06's additions (`x06_schema_support.without_x06`), with the
    two description texts X06 changed restored."""
    t08_rc._tests_on_path()
    from x06_schema_support import without_x06  # noqa: PLC0415

    stripped = without_x06(copy.deepcopy(tools))
    assert isinstance(stripped, list)
    return stripped


def strip_f8(tools: Tools) -> Tools:
    """s_13 (R-1076): `tools` without F8's replay-report mode and members
    (`f8_schema_support.without_f8`)."""
    t08_rc._tests_on_path()
    from f8_schema_support import without_f8  # noqa: PLC0415

    stripped = without_f8(copy.deepcopy(tools))
    assert isinstance(stripped, list)
    return stripped


def strip_f5(tools: Tools) -> Tools:
    """s_14 (R-1077): `tools` without F5's third phase contract and its sentence
    (`f5_schema_support.without_f5`)."""
    t08_rc._tests_on_path()
    from f5_schema_support import without_f5  # noqa: PLC0415

    stripped = without_f5(copy.deepcopy(tools))
    assert isinstance(stripped, list)
    return stripped


def strip_f4(tools: Tools) -> Tools:
    """s_15 (R-1078): `tools` without F4's `energy_check` and `scales.specific_enthalpy`
    (`f4_schema_support.without_f4`)."""
    t08_rc._tests_on_path()
    from f4_schema_support import without_f4  # noqa: PLC0415

    stripped = without_f4(copy.deepcopy(tools))
    assert isinstance(stripped, list)
    return stripped


def strip_f6(tools: Tools) -> Tools:
    """s_16 (R-1079): `tools` without `check_admission`'s per-side member `sides`
    (`f6_schema_support.without_f6`)."""
    t08_rc._tests_on_path()
    from f6_schema_support import without_f6  # noqa: PLC0415

    stripped = without_f6(copy.deepcopy(tools))
    assert isinstance(stripped, list)
    return stripped


def strip_f8_route(tools: Tools) -> Tools:
    """s_17 (R-1081): `tools` without the route value `v2_compiled`, its sentence and the offered
    policy `F6-compiled-v1` (`f8_route_schema_support.without_f8_route`)."""
    t08_rc._tests_on_path()
    from f8_route_schema_support import without_f8_route  # noqa: PLC0415

    stripped = without_f8_route(copy.deepcopy(tools))
    assert isinstance(stripped, list)
    return stripped


def strip_x11(tools: Tools) -> Tools:
    """s_18 (R-1109): `tools` without X11's `fit_record` (`x11_schema_support.without_x11`)."""
    t08_rc._tests_on_path()
    from x11_schema_support import without_x11  # noqa: PLC0415

    stripped = without_x11(copy.deepcopy(tools))
    assert isinstance(stripped, list)
    return stripped


def strip_prisma(tools: Tools) -> Tools:
    """s_19 (PRISMA-A2): `tools` without the three isotherm kinds and their sentence in the kind
    enum (`prisma_schema_support.without_prisma`)."""
    t08_rc._tests_on_path()
    from prisma_schema_support import without_prisma  # noqa: PLC0415

    stripped = without_prisma(copy.deepcopy(tools))
    assert isinstance(stripped, list)
    return stripped


def strip_x17(tools: Tools) -> Tools:
    """s_20 (R-1101): `tools` without R-1101's four quantity kinds and their sentence
    (`x17_schema_support.without_x17`)."""
    t08_rc._tests_on_path()
    from x17_schema_support import without_x17  # noqa: PLC0415

    stripped = without_x17(copy.deepcopy(tools))
    assert isinstance(stripped, list)
    return stripped


def strip_f6_cycle(tools: Tools) -> Tools:
    """s_21 (F5-A11): `tools` with `cycle_rule` the one constant again
    (`f6_cycle_schema_support.without_f6_cycle`)."""
    t08_rc._tests_on_path()
    from f6_cycle_schema_support import without_f6_cycle  # noqa: PLC0415

    stripped = without_f6_cycle(copy.deepcopy(tools))
    assert isinstance(stripped, list)
    return stripped


def strip_f7(tools: Tools) -> Tools:
    """s_22 (F7-A1): `tools` without the four dynamic quantity kinds, their sentence and the
    registry kind `holdup_kind` (`f7_schema_support.without_f7`)."""
    t08_rc._tests_on_path()
    from f7_schema_support import without_f7  # noqa: PLC0415

    stripped = without_f7(copy.deepcopy(tools))
    assert isinstance(stripped, list)
    return stripped


def strip_x13(tools: Tools) -> Tools:
    """s_23 (R-1166): `tools` without the kind of a reaction rate and its sentence
    (`x13_schema_support.without_x13`)."""
    t08_rc._tests_on_path()
    from x13_schema_support import without_x13  # noqa: PLC0415

    stripped = without_x13(copy.deepcopy(tools))
    assert isinstance(stripped, list)
    return stripped


def strip_f7_runs(tools: Tools) -> Tools:
    """s_24 (R-1280): `tools` without the job operation `run`, its job-result members and the
    four validation tasks and statuses (`f7_runs_schema_support.without_f7_runs`)."""
    t08_rc._tests_on_path()
    from f7_runs_schema_support import without_f7_runs  # noqa: PLC0415

    stripped = without_f7_runs(copy.deepcopy(tools))
    assert isinstance(stripped, list)
    return stripped


def strip_f7_submit(tools: Tools) -> Tools:
    """s_25 (R-1314): `tools` without `submit_run` and the progress of a run in time
    (`f7_submit_schema_support.without_f7_submit`)."""
    t08_rc._tests_on_path()
    from f7_submit_schema_support import without_f7_submit  # noqa: PLC0415

    stripped = without_f7_submit(copy.deepcopy(tools))
    assert isinstance(stripped, list)
    return stripped


def strip_f7_checkpoint(tools: Tools) -> Tools:
    """s_26 (R-1326): `without_f7_checkpoint` on a copy."""
    t08_rc._tests_on_path()
    from f7_checkpoint_schema_support import without_f7_checkpoint  # noqa: PLC0415

    stripped = without_f7_checkpoint(copy.deepcopy(tools))
    assert isinstance(stripped, list)
    return stripped


def strip_f7_text(tools: Tools) -> Tools:
    """s_27 (R-1353): `without_f7_text` on a copy."""
    t08_rc._tests_on_path()
    from f7_fixd_schema_support import without_f7_text  # noqa: PLC0415

    return without_f7_text(copy.deepcopy(tools))


def strip_f7_documents(tools: Tools) -> Tools:
    """s_28 (R-1354): `with_document_sha256`."""
    t08_rc._tests_on_path()
    from f7_fixd_schema_support import with_document_sha256  # noqa: PLC0415

    restored = with_document_sha256(copy.deepcopy(tools))
    assert isinstance(restored, list)
    return restored


def strip_x07b(tools: Tools) -> Tools:
    """s_29 (R-1349): `tools` without the report's member `environment_record`
    (`x07b_schema_support.without_x07b`)."""
    t08_rc._tests_on_path()
    from x07b_schema_support import without_x07b  # noqa: PLC0415

    stripped = without_x07b(copy.deepcopy(tools))
    assert isinstance(stripped, list)
    return stripped


def strip_tx_scenario(tools: Tools) -> Tools:
    """s_30 (R-1424): `without_scenario_document` on a copy."""
    t08_rc._tests_on_path()
    from tx_scenario_schema_support import without_scenario_document  # noqa: PLC0415

    return without_scenario_document(copy.deepcopy(tools))


def strip_tx_text(tools: Tools) -> Tools:
    """s_31 (R-1450): `without_tx_text` on a copy."""
    t08_rc._tests_on_path()
    from tx_text_schema_support import without_tx_text  # noqa: PLC0415

    return without_tx_text(copy.deepcopy(tools))


def strip_tx_read(tools: Tools) -> Tools:
    """s_32 (R-1458): `without_tx_read` on a copy."""
    t08_rc._tests_on_path()
    from tx_read_schema_support import without_tx_read  # noqa: PLC0415

    return without_tx_read(copy.deepcopy(tools))


def strip_tx_signed(tools: Tools) -> Tools:
    """s_33 (R-1461): `without_tx_signed` on a copy."""
    t08_rc._tests_on_path()
    from tx_signed_schema_support import without_tx_signed  # noqa: PLC0415

    return without_tx_signed(copy.deepcopy(tools))


@dataclass(frozen=True)
class Link:
    """One registered surface change c_k: its register entry, its strip function s_k, and the
    served digest D_k after it."""

    name: str
    register: str
    strip: Callable[[Tools], Tools]
    digest: str


LINKS: Final = (
    Link(
        "c_1",
        "R-192",
        strip_a3_2,
        "6c4375b478d71c12b1211c17fafe7e58e9dfc0a05e11def2106799a6917631c9",
    ),
    Link(
        "c_2",
        "R-234",
        strip_m02,
        "383b4e2c004810663a3e3f80c591730bc95894e35736619eacac0f51e51b5403",
    ),
    Link(
        "c_3",
        "R-295",
        strip_m04,
        "455d01eb2f420032b27358798e6b331a0120aa1857f02ce3cb7851647849e125",
    ),
    Link(
        "c_4",
        "R-934",
        strip_msg,
        "eaff45852d7596816d90d744078f537e46c723e577295d347d9d73aea0942eac",
    ),
    Link(
        "c_5",
        "R-950",
        strip_x02,
        "f51b69bf66569e35aebead73b66e98d58f24c84016db639536c0ee35181f4c7b",
    ),
    Link(
        "c_6",
        "R-960",
        strip_opt,
        "3fdc797ad64485abf63fb491ebd56aa43dc510e62e9e218b0dd7a8fcc2e38a85",
    ),
    Link(
        "c_7",
        "R-1000",
        strip_st,
        "553b76122fefd4f09d6e91d16e7096d05b9f7793bb88e1876252dc2213e24894",
    ),
    Link(
        "c_8",
        "R-1010",
        strip_x04,
        "6be1c002592524126617af8dd65d331513f4a96355f5381dba020ad561a2ba57",
    ),
    Link(
        "c_9",
        "R-1030",
        strip_f1,
        "e2c44b6b9c2a7f5689ed4f2fd96b6e9804d1a63e60a5c620d29b5b5d594bcebb",
    ),
    Link(
        "c_10",
        "R-1051",
        strip_f3,
        "f7ec3c94233d30506ec2082a13c4e54d57bd540e43e97fdf877b1e3c75fed467",
    ),
    Link(
        "c_11",
        "R-1072",
        strip_f2,
        "8eee5313e1dff685ed3f5c7a60c6aa8fb7fea31d8fcd5c8ac608eac9450f304a",
    ),
    Link(
        "c_12",
        "R-1073",
        strip_x06,
        "ba4b5ce59af4ac4c1e5d29f157ccd5d6308cc0a6282f0dc3434fc3b5cf88db62",
    ),
    Link(
        "c_13",
        "R-1076",
        strip_f8,
        "de241b22b43681d81d4afc02a2250ddef684b83fb258e9ae491bc8fee2c7fd94",
    ),
    Link(
        "c_14",
        "R-1077",
        strip_f5,
        "845c352eda2e5e5b0e56bc55e53f03ac33d8b084c016a77140d45110229cfbae",
    ),
    Link(
        "c_15",
        "R-1078",
        strip_f4,
        "59eba35fdaa86017c7092308168ab2ed9e2ce2bd464ec9ec055ba71b981f1a45",
    ),
    Link(
        "c_16",
        "R-1079",
        strip_f6,
        "046edf692ea61e920898523755b61847f7e6882e80d6f73d8ded72cc1e4f4ed7",
    ),
    Link(
        "c_17",
        "R-1081",
        strip_f8_route,
        "46ab5311f91ddea0c391d1afb5bb74952fafc844ed363be11f5858e637c267ab",
    ),
    Link(
        "c_18",
        "R-1109",
        strip_x11,
        "eff1f10af209119bf90f47cd4bec038d197554793157fa652c3de0322a31a6f6",
    ),
    Link(
        "c_19",
        "PRISMA-A2",
        strip_prisma,
        "9724cb2ad9e08040b7ceaab086fddba59e3ed710d477dd8f06f457fe00741938",
    ),
    Link(
        "c_20",
        "R-1101",
        strip_x17,
        "724a4809ac579095f33f23275d36c8e914e79dc6f5e5d54c12a68462f4c37e36",
    ),
    Link(
        "c_21",
        "F5-A11",
        strip_f6_cycle,
        "01991c1591bdef506bb55ea6476419d16721545fbf5e19fafd894a2af7baf6a4",
    ),
    Link(
        "c_22",
        "F7-A1",
        strip_f7,
        "becc507773bb7c736656b1e3cebc62c6f5d7a1c6323a2435263e30cb8c57b9b6",
    ),
    Link(
        "c_23",
        "R-1166",
        strip_x13,
        "e55970a09674ba09fe369c301d1f99871a91a2afb7bfe2078eded16a3139f5c3",
    ),
    Link(
        "c_24",
        "R-1280",
        strip_f7_runs,
        "90af83fed49a5e7a719524cff5c8aad91e87dc2b69191e5879b0fb96ca1f2f4e",
    ),
    Link(
        "c_25",
        "R-1314",
        strip_f7_submit,
        "6bde940738bf8872c0358439ce1ff4c7c1e19bf6487c417000bb45a46ccd81a1",
    ),
    Link(
        "c_26",
        "R-1326",
        strip_f7_checkpoint,
        "111848e62ca11ccfcb4c8dae500a2dfe7b41211885193612655d940f399e682c",
    ),
    Link(
        "c_27",
        "R-1353",
        strip_f7_text,
        "7ec33439c9201875bded314aa7e21ee39a36fe696d3245e5dc2b92d727c92f7a",
    ),
    Link(
        "c_28",
        "R-1354",
        strip_f7_documents,
        "a6fafa0c0e549e874333a888ba7e11c8ff541bbedf5c0a8568d2ad3cb991fd17",
    ),
    Link(
        "c_29",
        "R-1349",
        strip_x07b,
        "77c7b1ab44c3b1ca347185441c570946575c342a17bfc1cae28e077d3727b675",
    ),
    Link(
        "c_30",
        "R-1424",
        strip_tx_scenario,
        "4d061fd60146e20cacf0b2b373ccd16a166671d0b967f379b661624c70ef8c91",
    ),
    Link(
        "c_31",
        "R-1450",
        strip_tx_text,
        "983bf9dce027130405b1253260e84b80400dadaafea574d3a45be52643f2438f",
    ),
    Link(
        "c_32",
        "R-1458",
        strip_tx_read,
        "8553835c5a79033ebaaa49a5f8af2ae1b17ad3cbf9eb66dc14d3b1377ebe7691",
    ),
    Link(
        "c_33",
        "R-1461",
        strip_tx_signed,
        "f47762139e9d1e06a7f0c08b432ffba9b8981575b86a84ef922bf4cb15bfd2b6",
    ),
)


def with_v17_c2_texts(tools: Tools) -> Tools:
    """`tools` with `v17-c2`'s two texts in place of the served `validate` and `commit_change`
    (a tool's served description is its file, byte for byte)."""
    from openflowsheet.application.operations import OPERATIONS  # noqa: PLC0415

    kept = {
        OPERATIONS[name].mcp_tool: (V17_C2_TEXTS / f"{name}.md").read_text("utf-8")
        for name in CHANGED
    }
    out = copy.deepcopy(tools)
    for tool in out:
        if tool["name"] in kept:
            tool["description"] = kept[tool["name"]]
    return out


def chain(tools: Tools, links: Sequence[Link] = LINKS) -> list[dict[str, Any]]:
    """§5.3 items 1–3 on `tools`: one row per item and link, in the order they are judged —
    the served digest (item 1, link m), each strip from link m down to link 1 (item 2), and
    `v17-c2`'s texts on the fully stripped list (item 3)."""
    last = links[-1]
    found = digest(tools)
    rows = [
        {
            "item": 1,
            "link": last.name,
            "register": last.register,
            "expected": last.digest,
            "found": found,
            "pass": found == last.digest,
        }
    ]
    current = tools
    for k in range(len(links), 0, -1):
        link = links[k - 1]
        current = link.strip(current)
        expected = links[k - 2].digest if k > 1 else D_0
        found = digest(current)
        rows.append(
            {
                "item": 2,
                "link": link.name,
                "register": link.register,
                "expected": expected,
                "found": found,
                "pass": found == expected,
            }
        )
    found = digest(with_v17_c2_texts(current))
    rows.append(
        {
            "item": 3,
            "link": None,
            "register": "R-137",
            "expected": V17_C2_DIGEST,
            "found": found,
            "pass": found == V17_C2_DIGEST,
        }
    )
    return rows


def first_failure(rows: Sequence[Mapping[str, Any]]) -> str | None:
    """The link (with its register entry) at which the chain first fails, or None."""
    for row in rows:
        if not row["pass"]:
            return f"{row['link']} ({row['register']})" if row["link"] else row["register"]
    return None


def description_texts() -> dict[str, str]:
    """Each MCP operation's served description file, by operation name."""
    from openflowsheet.application.operations import OPERATIONS  # noqa: PLC0415

    return {
        name: (DESCRIPTIONS / f"{name}.md").read_text("utf-8")
        for name, operation in OPERATIONS.items()
        if "mcp" in operation.transports
    }


def texts_before_links(texts: Mapping[str, str]) -> dict[str, str]:
    """`texts` (operation name -> description file) with every link's description change undone:
    c_6's two files (OPT) in their pre-OPT form, c_8's two (X04) in their pre-X04 form, c_11's
    one (F2, `check_admission.md`) in its pre-F2 form, c_12's two (X06) in their pre-X06 form
    and c_27's one (F7-FIX-D, `submit_run.md`) in F7-WO7b's.
    The other links changed no existing text (MSG's c_4 added `explain.md`, ST's c_7
    `get_stream_table.md`, F1's c_9 `list_capabilities.md` and `check_admission.md`, F3's c_10
    five `Records` files, X06's c_12 nine files (`Branches`, `SolvePolicies`, `Administration`),
    each pinned at its own hash; F2's c_11 added none; F8's c_13, F5's c_14, F4's c_15, F6's
    c_16, F8's c_17, PRISMA's c_19, X17's c_20, F6-SATB's c_21, F7's c_22, X13's c_23 and F7's
    c_24 changed no file and added none; F7's c_25 added `submit_run.md`, which c_27 changed;
    X07b's c_29 and TX's c_30 changed no file and added none; TX's c_31 changed `submit_run.md`,
    which c_27's undoing restores to F7-WO7b's; TX's c_32 added `get_trajectory.md`; TX's c_33
    changed `submit_run.md`, restored with c_27's, and `get_artifact.md`, restored here)."""
    t08_rc._tests_on_path()
    from f2_schema_support import F2_DESCRIPTIONS, pre_f2_text  # noqa: PLC0415
    from f7_fixd_schema_support import FIXD_DESCRIPTIONS, pre_fixd_text  # noqa: PLC0415
    from opt_schema_support import OPT_DESCRIPTIONS, pre_opt_text  # noqa: PLC0415
    from tx_signed_schema_support import TX_SIGNED_DESCRIPTIONS, pre_wo17_text  # noqa: PLC0415
    from x04_schema_support import X04_DESCRIPTIONS, pre_x04_text  # noqa: PLC0415
    from x06_schema_support import X06_DESCRIPTIONS, pre_x06_text  # noqa: PLC0415

    def before(name: str, text: str) -> str:
        if name in FIXD_DESCRIPTIONS:
            return pre_fixd_text(name)
        if name in TX_SIGNED_DESCRIPTIONS:
            return pre_wo17_text(name)
        if name in X06_DESCRIPTIONS:
            return pre_x06_text(name)
        if name in F2_DESCRIPTIONS:
            return pre_f2_text(name)
        if name in X04_DESCRIPTIONS:
            return pre_x04_text(name)
        return pre_opt_text(name) if name in OPT_DESCRIPTIONS else text

    return {name: before(name, text) for name, text in texts.items()}


def description_problems(texts: Mapping[str, str]) -> list[str]:
    """§5.3 item 4 on `texts` (operation name -> description file): one line per failure. The
    tools are `v17-c2`'s 17, MSG's `explain` (c_4), ST's `get_stream_table` (c_7), F1's
    `list_capabilities` and `check_admission` (c_9), F3's five `Records` tools (c_10) and X06's
    nine tools (c_12: `Branches`, `SolvePolicies`, `Administration`), X11's `fit_record`
    (c_18), F7's `submit_run` (c_25) and TX's `get_trajectory` (c_32), each file at its pinned
    hash."""
    problems: list[str] = []
    pinned = {
        **V17_C2_FILE_SHA256,
        **MSG_FILE_SHA256,
        **ST_FILE_SHA256,
        **F1_FILE_SHA256,
        **F3_FILE_SHA256,
        **X06_FILE_SHA256,
        **X11_FILE_SHA256,
        **F7_SUBMIT_FILE_SHA256,
        **TX_READ_FILE_SHA256,
    }
    if sorted(texts) != sorted(pinned):
        problems.append(
            f"tools {sorted(texts)} are not v17-c2's 17, MSG's explain, ST's get_stream_table, "
            "F1's list_capabilities and check_admission, F3's five Records tools and X06's three "
            "Branches, two SolvePolicies and four Administration tools, X11's fit_record, "
            "F7's submit_run and TX's get_trajectory"
        )
    for name in sorted(set(texts) & set(pinned)):
        if name in CHANGED:
            expected, source = R133_FILE_SHA256[name], "R-133's"
        elif name in MSG_FILE_SHA256:
            expected, source = MSG_FILE_SHA256[name], "MSG's"
        elif name in ST_FILE_SHA256:
            expected, source = ST_FILE_SHA256[name], "ST's"
        elif name in F1_FILE_SHA256:
            expected, source = F1_FILE_SHA256[name], "F1's"
        elif name in F3_FILE_SHA256:
            expected, source = F3_FILE_SHA256[name], "F3's"
        elif name in X06_FILE_SHA256:
            expected, source = X06_FILE_SHA256[name], "X06's"
        elif name in X11_FILE_SHA256:
            expected, source = X11_FILE_SHA256[name], "X11's"
        elif name in F7_SUBMIT_FILE_SHA256:
            expected, source = F7_SUBMIT_FILE_SHA256[name], "F7's"
        elif name in TX_READ_FILE_SHA256:
            expected, source = TX_READ_FILE_SHA256[name], "TX's"
        else:
            expected, source = V17_C2_FILE_SHA256[name], "v17-c2's"
        found = hashlib.sha256(texts[name].encode("utf-8")).hexdigest()
        if found != expected:
            problems.append(f"{name}.md: {found} is not {source} {expected}")
    return problems


def served_texts_are_the_files(tools: Tools, texts: Mapping[str, str]) -> bool:
    """Each served tool's description is its operation's file, byte for byte."""
    from openflowsheet.application.operations import OPERATIONS  # noqa: PLC0415

    by_tool = {OPERATIONS[name].mcp_tool: text for name, text in texts.items()}
    return {tool["name"]: tool["description"] for tool in tools} == by_tool


def g16b(out: Path, checks: list[dict[str, Any]], expected_class: str) -> list[dict[str, Any]]:
    """G16-b over the carried-surface document's tasks and transports (`t08_rc.step_surface`'s
    loop): `reference.expected_runs()` runs, 40 under rrc and c2, 55 under c3."""
    t08_rc._tests_on_path()
    from benchmarks.t07.v17 import reference  # noqa: PLC0415

    runs: list[dict[str, Any]] = []
    for task in reference.TASKS:
        for transport in reference.TRANSPORTS:
            record = reference.run(task, transport, out / "g16b" / task / transport)
            numbers = reference.verdict(record)
            run = json.loads((record.directory / "run.json").read_bytes())
            conditions = record.scores["completion"]["conditions"]
            runs.append(
                {
                    "task": task,
                    "transport": transport,
                    "clean": bool(reference.clean(numbers))
                    and all(conditions.values())
                    and record.scores["infrastructure_failure"] is None,
                    "attributable": run["provenance"].get("machine_class") == expected_class
                    and run["provenance"].get("tree_clean") is not None,
                }
            )
    clean = sum(run["clean"] for run in runs)
    t08_rc.check(
        checks,
        "a37.g16b_clean",
        clean == len(runs) == reference.expected_runs(),
        clean=clean,
        runs=len(runs),
        not_clean=[(r["task"], r["transport"]) for r in runs if not r["clean"]],
    )
    t08_rc.check(checks, "a16.g16b_records_attributable", all(r["attributable"] for r in runs))
    return runs


def step_surface(arguments: argparse.Namespace) -> int:
    os.environ.update({name: "1" for name in t08_rc.THREAD_VARIABLES})
    out: Path = arguments.out
    tools = served_tools()
    rows = chain(tools)
    texts = description_texts()
    problems = description_problems(texts_before_links(texts))
    checks: list[dict[str, Any]] = []
    for row in rows:
        suffix = f"{row['link']}_{row['register']}" if row["link"] else row["register"]
        t08_rc.check(
            checks,
            f"a37.item{row['item']}.{suffix}".replace("-", "").lower(),
            row["pass"],
            expected=row["expected"],
            found=row["found"],
        )
    t08_rc.check(
        checks,
        "a37.item4.tools_and_files",
        not problems and served_texts_are_the_files(tools, texts),
        problems=problems,
    )
    expected_class = t08_rc.machine_class()
    runs = g16b(out, checks, expected_class)
    return t08_rc.finish(
        out / "rc-alpha-surface.json",
        "surface-alpha",
        checks,
        chain=rows,
        first_failure=first_failure(rows),
        runs=runs,
        provenance={**t08_rc.provenance(), "machine_class": expected_class},
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="step", required=True)
    commands.add_parser("surface").add_argument("--out", type=Path, required=True)
    arguments = parser.parse_args(argv)
    arguments.out = arguments.out.resolve()
    return step_surface(arguments)


if __name__ == "__main__":
    sys.exit(main())
