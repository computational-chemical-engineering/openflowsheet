"""T08.A49 / T08.B50: the served tool descriptions' digest after the description review (R-133).

T08.A49 and T08.B50 pin the digest of the MCP tool list as `v17-c2` served it,
`v17_c2_tool_descriptions_sha256` in `benchmarks/t08/reference_values.yaml` (`6d13e13d…`). The
design-lane description review (`docs/reviews/T08-description-review.md`, N1 and N2) changed two
texts, `validate.md` and `commit_change.md`, so the served digest moved. Frank decided on
2026-10-01 to carry V17 across that change with the change recorded (R-133). The old digest stays
registered as `v17-c2`'s; this module registers the new one beside it and shows that the change is
exactly those two files:

- the served digest is `T08_DESCRIPTIONS_SHA256`;
- against `v17-c2`'s per-file hashes (the review's table), the served files differ in exactly
  `validate.md` and `commit_change.md`;
- serving `v17-c2`'s two texts (byte copies in `tests/fixtures/t08/v17_c2_descriptions/`) in their
  place reproduces `6d13e13d…`, so nothing else on the served tool list (names, input schemas,
  the other 15 texts) moved.

**ADR 0019 Amendment 3 (M06, A3.2; approved by Frank on 2026-10-08).** `diff_revisions`'s
`outputSchema` gains the required member `elements`, so the served tool list moves again, to
`M06_A3_SERVED_SHA256`. With that one member taken out of that one tool's `outputSchema`
(`_without_a3_2`), the served list is R-133's `171dd768…` exactly, and with `v17-c2`'s two texts as
well it is `6d13e13d…`: nothing else moved. (Registered here pending the register entry the
amendment's surface move needs; M06 WO-2.)

**M02 (ADR 0033-0035) widens the served tool list additively** — the `experiment` operation and
its body, five artifact kinds, `revision_coupled`, `COUPLING_NOT_CONVERGED`,
`model_replacement_incompatible`, two widened descriptions — so the served digest moves again.
R-234 (design note M02 §14 B1, following R-192) rules how: this file's 0.1 constants and
`scripts/t08_rc.py`'s A49 constant are not edited; the move is bound to M02's additions by a
decomposition test — with M02's additions removed (`without_m02`, `tests/m02_schema_support.py`)
the served list is the base's registered digest (`M02_BASE_SERVED_SHA256`, M06's `6c4375b4…`
above, R-192), and the served tool descriptions are byte-identical. M02's own served digest is
registered at the merge commit, on the combined tree; the value measured without M06
(`8de83946…`) is evidence, not a pin.

**MSG (ADR 0058; R-934) widens the served tool list additively** — `RunResult.failure` in every
`outputSchema` that reaches a run result (D5), and the `explain` tool (D7) — so the served digest
moves to `MSG_SERVED_SHA256`.
With MSG's additions removed first (`without_msg`, `tests/msg_schema_support.py`) every
decomposition below holds as before, and the list is M04's served digest `455d01eb…` (R-457)
exactly (MSG-G10, `test_msgs_surface_move_decomposes_onto_m04s`).

**X02 (ADR 0070, ADR 0019 Amendment 15; R-950) widens it again, additively** — the optional
`solve_body.warm_start` in the job request every job tool serves — so the served digest moves to
`X02_SERVED_SHA256`. With X02's additions removed first (`without_x02`,
`tests/x02_schema_support.py`) the list is MSG's served digest `eaff4585…` exactly
(`test_x02s_surface_move_decomposes_onto_msgs`), and every decomposition below holds as before.

**OPT (ADR 0071, ADR 0019 Amendment 16; R-960) widens it again, additively** — the `optimize` job
operation (its request and result branches, `job_result.optimization`, six artifact kinds) and
`validate`'s optional `optimization` member — and changes two description texts (`validate.md`,
`submit_job.md`), so the served digest moves to `OPT_SERVED_SHA256`. With OPT's additions removed
and the two texts restored from their pre-OPT copies first (`without_opt`,
`tests/opt_schema_support.py`) the list is X02's served digest `f51b69bf…` exactly
(`test_opts_surface_move_decomposes_onto_x02s`), and every decomposition below holds as before.

**ST (ADR 0068, ADR 0019 Amendment 13; R-1000) widens it again, additively** — one tool,
`get_stream_table`, after `get_artifact` — so the served digest moves to `ST_SERVED_SHA256`. With
ST's tool removed first (`without_st`, `tests/st_schema_support.py`) the list is OPT's served
digest `3fdc797a…` exactly (`test_sts_surface_move_decomposes_onto_opts`), and every decomposition
below holds as before.

**X04 (ADR 0075, ADR 0019 Amendment 17; R-1010) widens it again, additively** —
`project_summary`'s `ambient_pressure`, an explanation number's `display`, `job_result`'s
`display_units`, the optional `display_units` request member of `get_job_result` and
`get_stream_table` — and changes those two tools' description texts, so the served digest moves to
`X04_SERVED_SHA256`. With X04's additions removed and the two texts restored from their pre-X04
copies first (`without_x04`, `tests/x04_schema_support.py`) the list is ST's served digest
`553b7612…` exactly (`test_x04s_surface_move_decomposes_onto_sts`), and every decomposition below
holds as before.

**F1 (ADR 0060 D11, ADR 0019 Amendment 7; R-1030) widens it again, additively** — two tools,
`list_capabilities` and `check_admission`, after `explain` — so the served digest moves to
`F1_SERVED_SHA256`. With F1's tools removed first (`without_f1`, `tests/f1_schema_support.py`) the
list is X04's served digest `6be1c002…` exactly (`test_f1s_surface_move_decomposes_onto_x04s`), and
every decomposition below holds as before.

**F3 (ADR 0061 D13, ADR 0019 Amendment 8; R-1051) widens it again, additively** — five tools, the
protocol `Records` — so the served digest moves to `F3_SERVED_SHA256`. With F3's tools removed
first (`without_f3`, `tests/f3_schema_support.py`) the list is F1's served digest `e2c44b6b…`
exactly (`test_f3s_surface_move_decomposes_onto_f1s`), and every decomposition below holds as
before.

**F2 (ADR 0062 D1) widens it again, additively** — ADR 0062 D1's 14 quantity kinds at the end of
`quantity.schema.json`'s kind enum, and one sentence of its description, served in `list_models`'
`outputSchema`, and F2-WO8 widens `check_admission.md`'s draft form to `<schema_version 1 or 2
document>` (the F2 review's ruling 3) — so the served digest moves to `F2_SERVED_SHA256`. With F2's
additions removed and that text restored first (`without_f2`, `tests/f2_schema_support.py`) the
list is F3's served digest `f7ec3c94…`
exactly (`test_f2s_surface_move_decomposes_onto_f3s`), and every decomposition below holds as
before.

**X06 (ADR 0078 D6, ADR 0019 Amendment 18; R-1073) widens it again, additively** — from X06-WO2
the three tools of the protocol `Branches`, the ChangeSet's optional `branch` member wherever the
ChangeSet is served, and the `branch` sentence in `commit_change.md` and `preview_change.md`; from
X06-WO3 the two tools of `SolvePolicies` and from X06-WO4 the four of `Administration` — so
the served digest moves to `X06_SERVED_SHA256`. With X06's additions removed and the two texts
restored from their pre-X06 copies first (`without_x06`, `tests/x06_schema_support.py`) the list
is F2's served digest `8eee5313…` exactly (`test_x06s_surface_move_decomposes_onto_f2s`), and
every decomposition below holds as before. F2 merges first, so X06 decomposes onto F2's (ADR 0078
D6, R-1072/R-1073; X06-FR0).
**F8 (ADR 0067 D5, ADR 0019 Amendment 12; R-1076) widens it again, additively** — the replay
report's reserved mode `forced_replay` and its two optional members `registry_comparison` and
`data_availability`, served in `get_job_result`'s `outputSchema` (D3's artifact kinds do not reach
the served list: MCP serves J5's consumer reading, the enum opened) — so the served digest moves
to `F8_SERVED_SHA256`. With F8's additions removed first (`without_f8`,
`tests/f8_schema_support.py`) the list is X06's served digest `ba4b5ce5…` exactly
(`test_f8s_surface_move_decomposes_onto_x06s`), and every decomposition below holds as before.
F2 and X06 merge first, so F8 decomposes onto X06's (R-1072/R-1073; F8-FR1).
**F5 (ADR 0064 D3; R-1077) widens it once more, additively** — the third phase contract
`F5-phase-contract-v3` and its description sentence, served in the solve-policy schema that
`register_solve_policy`'s input and `get_solve_policy`'s output embed — so the served digest moves
to `F5_SERVED_SHA256`. With F5's additions removed first (`without_f5`,
`tests/f5_schema_support.py`) the list is F8's served digest `de241b22…` exactly
(`test_f5s_surface_move_decomposes_onto_f8s`), and every decomposition below holds as before.
**F4 (ADR 0063 D6; R-1078) widens it once more, additively** — the optional `energy_check` member
and the named `scales.specific_enthalpy` property of the same embedded solve-policy schema — so the
served digest moves to `F4_SERVED_SHA256`. With F4's additions removed first (`without_f4`,
`tests/f4_schema_support.py`) the list is F5's served digest `845c352e…` exactly
(`test_f4s_surface_move_decomposes_onto_f5s`), and every decomposition below holds as before.
**F6 (ADR 0065 D5, ADR 0019 Amendment 10; R-1079) widens it once more, additively** — the third
member `sides` of `check_admission`'s request, the per-side form — so the served digest moves to
`F6_SERVED_SHA256`. With F6's addition removed first (`without_f6`, `tests/f6_schema_support.py`)
the list is F4's served digest `59eba35f…` exactly (`test_f6s_surface_move_decomposes_onto_f4s`),
and every decomposition below holds as before.
**F8-SL-18d (LINE07-SL-18-R ruling 1, ADR 0065 Amendment 10 part 2; R-1081) widens it once more,
additively** — the route value `v2_compiled` and its sentence in `get_job_result`'s
`run_result.solve_path` — so the served digest moves to `F8_ROUTE_SERVED_SHA256`. With SL-18d's
additions removed first (`without_f8_route`, `tests/f8_route_schema_support.py`) the list is F6's
served digest `046edf69…` exactly (`test_f8_routes_surface_move_decomposes_onto_f6s`), and every
decomposition below holds as before.
**X11 (ADR 0061 Amendment 1 item 3, ADR 0019 Amendment 19; R-1109) widens it once more,
additively** — the tool `fit_record`, after `register_record` — so the served digest moves to
`X11_SERVED_SHA256`. With X11's tool removed first (`without_x11`, `tests/x11_schema_support.py`)
the list is SL-18d's served digest `46ab5311…` exactly
(`test_x11s_surface_move_decomposes_onto_sl18ds`), and every decomposition below holds as before.

**PRISMA-WO3 (ADR 0062 Amendment PRISMA-A2) widens it once more, additively** — three quantity
kinds and one sentence in the kind enum `list_models`' `outputSchema` embeds — so the served digest
moves to `PRISMA_SERVED_SHA256`. With them removed first (`without_prisma`,
`tests/prisma_schema_support.py`) the list is X11's served digest `eff1f10a…` exactly
(`test_prisma_surface_move_decomposes_onto_x11s`), and every decomposition below holds as before.

**X17-WO1 (R-1101; ruling LINE07-X17-WO1-R4) widens it once more, additively** — R-1101's four
quantity kinds and one sentence in the kind enum `list_models`' `outputSchema` reaches twice — so
the served digest moves to `X17_SERVED_SHA256`. With X17's additions removed first (`without_x17`,
`tests/x17_schema_support.py`) the list is PrISMa's served digest `9724cb2a…` exactly
(`test_x17s_surface_move_decomposes_onto_prismas`; c_20 onto c_19, re-taken at the merge of `main`
into `wp/X17`), and every decomposition below holds as before. X17-WO4 extends the link with
`get_stream_table`'s input property `transport` (R-1103).

**F6-SATB (ADR 0064 Amendment 11) widens it once more, additively**: `cycle_rule`'s second value,
in `register_solve_policy`'s input schema and `get_solve_policy`'s output schema; the served digest
moves to `F6_CYCLE_SERVED_SHA256`. With it removed first (`without_f6_cycle`,
`tests/f6_cycle_schema_support.py`) the list is X17's `724a4809…` exactly
(`test_f6_satbs_surface_move_decomposes_onto_x17s`; c_21 onto c_20).

**F7-WO1 (ADR 0066 D3 and Amendment 1 A-3b) widens it once more, additively**: four quantity kinds
and their sentence in `list_models`' output schema, and the registry kind `holdup_kind` in the
schemas of `list_capabilities` and `get_job_result`; the served digest moves to `F7_SERVED_SHA256`.
With them removed first (`without_f7`, `tests/f7_schema_support.py`) the list is F6-SATB's
`01991c15…` exactly (`test_f7s_surface_move_decomposes_onto_f6_satbs`; c_22 onto c_21).

**X13 (ADR 0082 D5, R-1166) widens it once more, additively**: the quantity kind
`volumetric_reaction_rate` and its sentence in `list_models`' output schema; the served digest moves
to `X13_SERVED_SHA256`. With them removed first (`without_x13`, `tests/x13_schema_support.py`) the
list is F7's `becc5077…` exactly (`test_x13s_surface_move_decomposes_onto_f7s`; c_23 onto c_22).

**X07b (R-1349) widens it once more, additively**: the optional member `environment_record` of the
optimization report, in `get_job_result`'s output schema; the served digest moves to
`X07B_SERVED_SHA256`. With it removed first (`without_x07b`, `tests/x07b_schema_support.py`) the
list is F7-FIX-D's `a6fafa0c…` exactly (`test_x07bs_surface_move_decomposes_onto_f7_documents`; c_29
onto c_28).

**TX (R-1424) widens it once more, additively**: `submit_run` takes the scenario of a run in time as
a document, in its input schema; the served digest moves to `TX_SCENARIO_SERVED_SHA256`. With it
removed first (`without_scenario_document`, `tests/tx_scenario_schema_support.py`) the list is
X07b's `77c7b1ab…` exactly (`test_the_scenario_surface_move_decomposes_onto_x07bs`; c_30 onto c_29).

**TX-WO9** (R-1450; card `ofs-08-scenario-request`, A). The signed text of `submit_run` moves the
served digest to `TX_TEXT_SERVED_SHA256`. With F7-FIX-D's text put back (`without_tx_text`,
`tests/tx_text_schema_support.py`) the list is TX-WO6B's `4d061fd6…` exactly
(`test_the_signed_text_surface_move_decomposes_onto_the_scenarios`; c_31 onto c_30).

TX-WO17 (ADR 0066 Amendment 5, E-2; R-1458) added the tool `get_trajectory`; the served digest moves
to `TX_READ_SERVED_SHA256`. Without it (`without_tx_read`, `tests/tx_read_schema_support.py`) the
list is TX-WO9's `983bf9dc…` exactly
(`test_the_trajectory_tool_decomposes_onto_the_signed_text`; c_32 onto c_31).

TX, card `ofs-08-read-a-run` A (R-1461): the signed texts of `submit_run` and `get_artifact`; the
served digest moves to `TX_SIGNED_SERVED_SHA256`. With the texts before them
(`without_tx_signed`, `tests/tx_signed_schema_support.py`) the list is TX-WO17's `8553835c…`
exactly (`test_the_two_signed_texts_decompose_onto_the_trajectory_tool`; c_33 onto c_32).
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterator
from types import ModuleType
from typing import Any

import pytest
from conftest import REPO_ROOT, load_yaml
from f1_schema_support import F1_OPERATIONS, without_f1
from f2_schema_support import F2_DESCRIPTIONS, F2_KIND_NOTE, F2_KINDS, pre_f2_text, without_f2
from f3_schema_support import F3_OPERATIONS, without_f3
from f4_schema_support import F4_ENERGY_CHECK, F4_SCALE_KIND, without_f4
from f5_schema_support import F5_CONTRACT, F5_SENTENCE, without_f5
from f6_cycle_schema_support import (
    F6_CYCLE_BEFORE,
    F6_CYCLE_MOVED_TOOLS,
    F6_CYCLE_RULES,
    without_f6_cycle,
)
from f6_schema_support import F6_MEMBER, F6_MOVED_TOOLS, without_f6
from f7_checkpoint_schema_support import without_f7_checkpoint
from f7_fixd_schema_support import with_document_sha256, without_f7_text
from f7_runs_schema_support import without_f7_runs
from f7_schema_support import F7_KIND_NOTE, F7_KINDS, F7_MOVED_TOOLS, without_f7
from f7_submit_schema_support import F7_SUBMIT_OPERATIONS, without_f7_submit
from f8_route_schema_support import F8_ROUTE, F8_ROUTE_SENTENCE, PRE_F8_ROUTES, without_f8_route
from f8_schema_support import F8_REPLAY_MODE, F8_REPORT_MEMBERS, without_f8
from m02_schema_support import without_m02
from m04_schema_support import without_m04
from msg_schema_support import MSG_OPERATIONS, without_msg
from opt_schema_support import OPT_DESCRIPTIONS, pre_opt_text, without_opt
from prisma_schema_support import PRISMA_KIND_NOTE, PRISMA_KINDS, without_prisma
from st_schema_support import ST_OPERATIONS, without_st
from tx_read_schema_support import TX_READ_OPERATIONS, without_tx_read
from tx_scenario_schema_support import without_scenario_document
from tx_signed_schema_support import TX_SIGNED_DESCRIPTIONS, pre_wo17_text, without_tx_signed
from tx_text_schema_support import without_tx_text
from x02_schema_support import without_x02
from x04_schema_support import X04_DESCRIPTIONS, pre_x04_text, without_x04
from x06_schema_support import X06_DESCRIPTIONS, X06_OPERATIONS, pre_x06_text, without_x06
from x07b_schema_support import X07B_MEMBER, X07B_MOVED_TOOL, without_x07b
from x11_schema_support import X11_OPERATIONS, without_x11
from x13_schema_support import X13_KIND, X13_KIND_NOTE, without_x13
from x17_schema_support import X17_KIND_NOTE, X17_KINDS, X17_VOCAB_ITEMS, without_x17

from openflowsheet.application.operations import OPERATIONS
from openflowsheet.canonical import canonical_json

DESCRIPTIONS = REPO_ROOT / "src" / "openflowsheet" / "application" / "bindings" / "descriptions"
V17_C2_TEXTS = REPO_ROOT / "tests" / "fixtures" / "t08" / "v17_c2_descriptions"
MCP_OPERATIONS = sorted(name for name, op in OPERATIONS.items() if "mcp" in op.transports)
#: The MCP operations before MSG (ADR 0058 D7 added `explain`, whose text `v17-c2` never served).
PRE_MSG_MCP_OPERATIONS = sorted(
    set(MCP_OPERATIONS)
    - MSG_OPERATIONS
    - ST_OPERATIONS
    - F1_OPERATIONS
    - F3_OPERATIONS
    - X06_OPERATIONS
    - X11_OPERATIONS
    - F7_SUBMIT_OPERATIONS
    - TX_READ_OPERATIONS
)

#: R-133: the served descriptions' digest after N1 and N2 (`harness.tool_descriptions_sha256`).
T08_DESCRIPTIONS_SHA256 = "171dd768efcfb24f65d79d83a4f157dcfd1436935bf5106a247b84f3040e4d14"
#: ADR 0019 Amendment 3 (A3.2): the served tool list with `diff_revisions`'s `elements`.
M06_A3_SERVED_SHA256 = "6c4375b478d71c12b1211c17fafe7e58e9dfc0a05e11def2106799a6917631c9"
#: R-234: the base's registered served digest that M02's surface move decomposes onto: R-192's
#: (M06's Amendment 3), on `main` at M02's merge of it. (Evidence, not a pin: served with M02 and
#: without M06, the digest was `8de83946…`.)
M02_BASE_SERVED_SHA256 = M06_A3_SERVED_SHA256
#: R-457: M04's served digest, registered at the alpha's merge (`scripts/m07a_rc.py`'s `D_3`).
M04_SERVED_SHA256 = "455d01eb2f420032b27358798e6b331a0120aa1857f02ce3cb7851647849e125"
#: MSG-G10 (ADR 0058): the served digest with `RunResult.failure` (D5) and the `explain` tool (D7),
#: re-measured at MSG WO-11 after `explain.md`'s two review edits (Q6). (Evidence, not a pin: at
#: WO-7, before the edits, `1ca06b37…`; with `failure` alone, at WO-6, `b083ffe1…`.)
MSG_SERVED_SHA256 = "eaff45852d7596816d90d744078f537e46c723e577295d347d9d73aea0942eac"
#: X02 (ADR 0070, R-950): the served digest with `solve_body.warm_start` over MSG's list, measured
#: when `main` (MSG) was merged into `wp/X02`. (Evidence, not a pin: at X02 WO-2, over M04's list
#: before MSG, `0af895a0…`.)
X02_SERVED_SHA256 = "f51b69bf66569e35aebead73b66e98d58f24c84016db639536c0ee35181f4c7b"
#: OPT (ADR 0071, R-960): the served digest with OPT's additions and two texts over X02's list,
#: measured when `main` (X02) was merged into `wp/OPT` (`scripts/m07a_rc.py`'s `D_6`). (Evidence,
#: not a pin: at OPT WO-6, over M04's list before MSG and X02, `3fb06cad…`.)
OPT_SERVED_SHA256 = "3fdc797ad64485abf63fb491ebd56aa43dc510e62e9e218b0dd7a8fcc2e38a85"
#: ST G12 (ADR 0068, R-1000; design note §7): the served digest with the `get_stream_table` tool
#: over OPT's list, measured when `main` (OPT) was merged into `wp/ST` (`scripts/m07a_rc.py`'s
#: `D_7`). Without that tool it is `OPT_SERVED_SHA256` (c_7). (Evidence, not a pin: as c_5 over
#: MSG's list before X02 and OPT, `ebb4ca84…`; at WO-3, before the review's edits, `6705fb05…`.)
ST_SERVED_SHA256 = "553b76122fefd4f09d6e91d16e7096d05b9f7793bb88e1876252dc2213e24894"
#: X04 (ADR 0075, R-1010): the served digest with X04's display-units members and its two
#: description texts over ST's list, measured when `main` (ST) was merged into `wp/X04`
#: (`scripts/m07a_rc.py`'s `D_8`). Without them it is `ST_SERVED_SHA256` (c_8).
X04_SERVED_SHA256 = "6be1c002592524126617af8dd65d331513f4a96355f5381dba020ad561a2ba57"
#: F1 (ADR 0060 D11, R-1030): the served digest with F1's two tools over X04's list, measured at
#: F1-WO4a on `wp/F1`, re-taken at F1-WO4b, whose draft form changed `check_admission.md`, and at
#: the F1 review's fix round, which applied the design lane's edits to both texts
#: (`scripts/m07a_rc.py`'s `D_9`). Without them it is `X04_SERVED_SHA256` (c_9).
F1_SERVED_SHA256 = "e2c44b6b9c2a7f5689ed4f2fd96b6e9804d1a63e60a5c620d29b5b5d594bcebb"
#: F3 (ADR 0061 D13, R-1051): the served digest with F3's five `Records` tools over F1's list,
#: measured at F3-WO5b on `wp/F3` and re-taken at the F3 review 2 fix round (C6: the report
#: items' `at`; C11: the design lane's edits to four texts; `scripts/m07a_rc.py`'s `D_10`).
#: Without them it is `F1_SERVED_SHA256` (c_10).
F3_SERVED_SHA256 = "f7ec3c94233d30506ec2082a13c4e54d57bd540e43e97fdf877b1e3c75fed467"
#: F2 (ADR 0062 D1): the served digest with D1's 14 quantity kinds in `list_models`' output schema
#: over F3's list, measured at F2-WO2b on `wp/F2` (WO1 moved it; WO2 left it where WO1 did), and
#: re-taken at F2-WO8 for `check_admission.md`'s new text (`9a4b4eb3…` before). Without them it
#: is `F3_SERVED_SHA256`.
F2_SERVED_SHA256 = "8eee5313e1dff685ed3f5c7a60c6aa8fb7fea31d8fcd5c8ac608eac9450f304a"
#: X06 (ADR 0078 D6, R-1073): the served digest with X06-WO2's branches, X06-WO3's solve
#: policies and X06-WO4's administration over F2's list, measured at the X06 fix round on
#: `wp/X06` with the review's three text edits (`scripts/m07a_rc.py`'s `D_12`; `4a80f77f…` at
#: X06-WO3, `d0f0c8b7…` at X06-WO4), and re-taken at X06-FR0 over F2-WO8's list (`7792576e…`
#: before). Without them, with the two texts restored, it is `F2_SERVED_SHA256` (c_12 onto c_11).
X06_SERVED_SHA256 = "ba4b5ce59af4ac4c1e5d29f157ccd5d6308cc0a6282f0dc3434fc3b5cf88db62"
#: F8 (ADR 0067 D5, R-1076): the served digest with the replay report's reserved mode and its two
#: members in `get_job_result`'s output schema over X06's list, measured at F8-WO1b on `wp/F8`,
#: re-taken at F8-FR0 over F2-WO8's list (`c11d3877…` before) and at F8-FR1 over X06's list
#: (`3571c5c3…` before; `scripts/m07a_rc.py`'s `D_13`). Without them it is `X06_SERVED_SHA256`
#: (c_13 onto c_12).
F8_SERVED_SHA256 = "de241b22b43681d81d4afc02a2250ddef684b83fb258e9ae491bc8fee2c7fd94"
#: F5 (ADR 0064 D3, R-1077): the served digest with the third phase contract and its sentence in
#: the solve-policy schema that `register_solve_policy`'s input and `get_solve_policy`'s output
#: embed, measured at F5-S2a on `wp/F5` over F8's list (`scripts/m07a_rc.py`'s `D_14`). Without
#: them it is `F8_SERVED_SHA256` (c_14 onto c_13).
F5_SERVED_SHA256 = "845c352eda2e5e5b0e56bc55e53f03ac33d8b084c016a77140d45110229cfbae"
#: F4 (ADR 0063 D6, R-1078): the served digest with `energy_check` and `scales.specific_enthalpy`
#: in the same embedded solve-policy schema, measured at F4-WO4a's schema step on `wp/F5` over F5's
#: list (`scripts/m07a_rc.py`'s `D_15`). Without them it is `F5_SERVED_SHA256` (c_15 onto c_14).
F4_SERVED_SHA256 = "59eba35fdaa86017c7092308168ab2ed9e2ce2bd464ec9ec055ba71b981f1a45"
#: F6 (ADR 0065 D5, Amendment 10; R-1079): the served digest with `check_admission`'s per-side
#: request member `sides`, measured at F6-A10 on `wp/F6` over F4's list (`scripts/m07a_rc.py`'s
#: `D_16`). Without it it is `F4_SERVED_SHA256` (c_16 onto c_15).
F6_SERVED_SHA256 = "046edf692ea61e920898523755b61847f7e6882e80d6f73d8ded72cc1e4f4ed7"
#: F8-SL-18d (LINE07-SL-18-R ruling 1, ADR 0065 Amendment 10 part 2; R-1081): the served digest with
#: the route value `v2_compiled` and its sentence in `get_job_result`'s `run_result.solve_path`,
#: measured at SL-18d on `wp/F8` over F6's list (`scripts/m07a_rc.py`'s `D_17`). Without them it is
#: `F6_SERVED_SHA256` (c_17 onto c_16).
F8_ROUTE_SERVED_SHA256 = "46ab5311f91ddea0c391d1afb5bb74952fafc844ed363be11f5858e637c267ab"
#: X11 (ADR 0061 Amendment 1 items 3 and 4, R-1108, R-1109): the served digest with the tool
#: `fit_record` (X11-WO2; `1b78c8a8…` alone) and the `origins` member of each `search_records` item
#: (X11-WO3), measured on `wp/X11` over SL-18d's list (`scripts/m07a_rc.py`'s `D_18`). Without
#: both it is `F8_ROUTE_SERVED_SHA256` (c_18 onto c_17).
X11_SERVED_SHA256 = "eff1f10af209119bf90f47cd4bec038d197554793157fa652c3de0322a31a6f6"
#: PRISMA-WO3 (ADR 0062 Amendment PRISMA-A2; registration 14.3): the served digest with the three
#: isotherm kinds and one sentence appended to the kind enum that `list_models`' `outputSchema`
#: embeds, measured at PRISMA-WO3 on `wp/PRISMA` over SL-18d's list (`68933ab5…`) and re-taken at
#: the merge of `main` over X11's list (`scripts/m07a_rc.py`'s `D_19`). Without them it is
#: `X11_SERVED_SHA256` (c_19 onto c_18).
PRISMA_SERVED_SHA256 = "9724cb2ad9e08040b7ceaab086fddba59e3ed710d477dd8f06f457fe00741938"
#: X17-WO1 (R-1101; ruling LINE07-X17-WO1-R4): the served digest with R-1101's four quantity kinds
#: and their sentence in `list_models`' output schema, measured at X17-WO1b on `wp/X17` over
#: SL-18d's list (then `D_18`) and re-taken at the merge of `main` over PrISMa's list
#: (`scripts/m07a_rc.py`'s `D_20`; `0b168aaa…` before). Without them it is `PRISMA_SERVED_SHA256`
#: (c_20 onto c_19). X17-WO4 (R-1103, ADR 0068 Amendment X17-A3) added one input property,
#: `get_stream_table`'s optional `transport` (`{"type": "boolean"}`); the link `without_x17` takes
#: both out.
X17_SERVED_SHA256 = "724a4809ac579095f33f23275d36c8e914e79dc6f5e5d54c12a68462f4c37e36"
#: F6-SATB (ADR 0064 Amendment 11), registered at F6-INTEG3: the served digest with `cycle_rule`'s
#: second value (`scripts/m07a_rc.py`'s `D_21`). Without it, it is `X17_SERVED_SHA256` (c_21 onto
#: c_20). The other F6 packages move nothing that is served.
F6_CYCLE_SERVED_SHA256 = "01991c1591bdef506bb55ea6476419d16721545fbf5e19fafd894a2af7baf6a4"
#: F7-WO1 (ADR 0066 D3 and Amendment 1 A-3b): the served digest with the four dynamic quantity
#: kinds, their sentence and the registry kind `holdup_kind` (`scripts/m07a_rc.py`'s `D_22`).
#: Without them it is `F6_CYCLE_SERVED_SHA256` (c_22 onto c_21).
F7_SERVED_SHA256 = "becc507773bb7c736656b1e3cebc62c6f5d7a1c6323a2435263e30cb8c57b9b6"
#: X13 (ADR 0082 D5, R-1166): the served digest with the kind of a reaction rate and its sentence
#: (`scripts/m07a_rc.py`'s `D_23`). Without them it is `F7_SERVED_SHA256` (c_23 onto c_22).
X13_SERVED_SHA256 = "e55970a09674ba09fe369c301d1f99871a91a2afb7bfe2078eded16a3139f5c3"
#: F7-WO7a (ADR 0066 D11): the served digest with the job operation `run`, the job result's three
#: members and the four validation tasks and statuses (`scripts/m07a_rc.py`'s `D_24`). Without
#: them it is `X13_SERVED_SHA256` (c_24 onto c_23).
F7_RUNS_SERVED_SHA256 = "90af83fed49a5e7a719524cff5c8aad91e87dc2b69191e5879b0fb96ca1f2f4e"
#: The tools F7-WO7a moved, each with its moved members.
F7_RUNS_MOVED_TOOLS = {
    "cancel_job": {"outputSchema"},
    "commit_change": {"outputSchema"},
    "get_job": {"outputSchema"},
    "get_job_result": {"outputSchema"},
    "list_jobs": {"outputSchema"},
    "preview_change": {"outputSchema"},
    "submit_job": {"inputSchema", "outputSchema"},
    "validate_revision": {"inputSchema", "outputSchema"},
    "wait_job": {"outputSchema"},
}
#: F7-WO7b (ADR 0066 D11, D12): the served digest with `submit_run` and the progress of a run in
#: time (`scripts/m07a_rc.py`'s `D_25`). Without them it is `F7_RUNS_SERVED_SHA256`.
F7_SUBMIT_SERVED_SHA256 = "6bde940738bf8872c0358439ce1ff4c7c1e19bf6487c417000bb45a46ccd81a1"
#: The tools F7-WO7b moved, each with its moved members; `submit_run` is new.
F7_SUBMIT_MOVED_TOOLS = {
    name: {"outputSchema"}
    for name in ("cancel_job", "get_job", "list_job_events", "list_jobs", "wait_job")
} | {"submit_job": {"inputSchema", "outputSchema"}}
#: F7-WO8 (ADR 0066 D12, D14): the served digest with D12's artifact kinds and the `optimize` body's
#: `resume_from` (`scripts/m07a_rc.py`'s `D_26`). Without them it is `F7_SUBMIT_SERVED_SHA256`.
F7_CHECKPOINT_SERVED_SHA256 = "111848e62ca11ccfcb4c8dae500a2dfe7b41211885193612655d940f399e682c"
#: The tools F7-WO8 moved, each with its moved members.
F7_CHECKPOINT_MOVED_TOOLS = {
    name: {"outputSchema"} for name in ("cancel_job", "get_job", "list_jobs", "wait_job")
} | {name: {"inputSchema", "outputSchema"} for name in ("submit_job", "submit_run")}
#: F7-FIX-D (F7-REVIEW-C, C-2): the served digest with the reviewed text of `submit_run`
#: (`scripts/m07a_rc.py`'s `D_27`). With F7-WO7b's text it is `F7_CHECKPOINT_SERVED_SHA256`.
F7_TEXT_SERVED_SHA256 = "7ec33439c9201875bded314aa7e21ee39a36fe696d3245e5dc2b92d727c92f7a"
#: F7-FIX-D (ADR 0066 Amendment 2, B-5): the served digest without `{sha256}` in a run's `documents`
#: (`scripts/m07a_rc.py`'s `D_28`). With it, it is `F7_TEXT_SERVED_SHA256`.
F7_DOCUMENTS_SERVED_SHA256 = "a6fafa0c0e549e874333a888ba7e11c8ff541bbedf5c0a8568d2ad3cb991fd17"
#: X07b (R-1349): the served digest with the report's optional `environment_record`
#: (`scripts/m07a_rc.py`'s `D_29`). Without it, it is `F7_DOCUMENTS_SERVED_SHA256` (c_29 onto c_28).
X07B_SERVED_SHA256 = "77c7b1ab44c3b1ca347185441c570946575c342a17bfc1cae28e077d3727b675"
#: TX-WO6B (ADR 0066 Amendment 3, C-1): the served digest with the scenario as a document in
#: `submit_run` (`scripts/m07a_rc.py`'s `D_30`). Without it, it is
#: `X07B_SERVED_SHA256` (c_30 onto c_29).
TX_SCENARIO_SERVED_SHA256 = "4d061fd60146e20cacf0b2b373ccd16a166671d0b967f379b661624c70ef8c91"
#: TX-WO9 (R-1450): the served digest with the signed text of `submit_run` (`scripts/m07a_rc.py`'s
#: `D_31`). With F7-FIX-D's text it is `TX_SCENARIO_SERVED_SHA256` (c_31 onto c_30).
TX_TEXT_SERVED_SHA256 = "983bf9dce027130405b1253260e84b80400dadaafea574d3a45be52643f2438f"
#: TX-WO17 (R-1458) added the tool `get_trajectory` (`scripts/m07a_rc.py`'s `D_32`). Without it, it
#: is `TX_TEXT_SERVED_SHA256` (c_32 onto c_31).
TX_READ_SERVED_SHA256 = "8553835c5a79033ebaaa49a5f8af2ae1b17ad3cbf9eb66dc14d3b1377ebe7691"
#: TX (R-1461): the served digest with the signed texts of `submit_run` and `get_artifact`
#: (`scripts/m07a_rc.py`'s `D_33`). With those before, it is `TX_READ_SERVED_SHA256` (c_33 onto
#: c_32).
TX_SIGNED_SERVED_SHA256 = "f47762139e9d1e06a7f0c08b432ffba9b8981575b86a84ef922bf4cb15bfd2b6"
#: The files N1 and N2 changed; the only difference from `v17-c2`'s served texts.
CHANGED = ("commit_change", "validate")
#: Each description's SHA-256 as `v17-c2` served it: the table of
#: `docs/reviews/T08-description-review.md`, which hashed the files at `d43bf2c`, where the served
#: digest was still `6d13e13d…`.
V17_C2_FILE_SHA256 = {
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


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _tools(mcp: ModuleType) -> list[dict[str, Any]]:
    """The served tool list as `harness.tool_descriptions_sha256` digests it."""
    return [tool.model_dump(mode="json", exclude_none=True) for tool in mcp.tools()]


def _before_tx_signed(mcp: ModuleType) -> list[dict[str, Any]]:
    """TX-WO17's served list: the texts of `submit_run` and `get_artifact` before the card."""
    return without_tx_signed(_tools(mcp))


def _before_tx_read(mcp: ModuleType) -> list[dict[str, Any]]:
    """The served tool list without `get_trajectory`, TX-WO9's list."""
    return without_tx_read(_before_tx_signed(mcp))


def _before_tx_text(mcp: ModuleType) -> list[dict[str, Any]]:
    """The served tool list with F7-FIX-D's text of `submit_run`, TX-WO6B's list."""
    return without_tx_text(_before_tx_read(mcp))


def _before_tx_scenario(mcp: ModuleType) -> list[dict[str, Any]]:
    """The served tool list without the scenario as a document in `submit_run`, X07b's list."""
    return without_scenario_document(_before_tx_text(mcp))


def _before_x07b(mcp: ModuleType) -> list[dict[str, Any]]:
    """`_before_tx_scenario` without `environment_record` (`without_x07b`), F7-FIX-D's list."""
    stripped = without_x07b(_before_tx_scenario(mcp))
    assert isinstance(stripped, list)
    return stripped


def _before_f7_documents(mcp: ModuleType) -> list[dict[str, Any]]:
    """`_before_x07b` with `{sha256}` in a run's `documents` (`with_document_sha256`)."""
    restored = with_document_sha256(_before_x07b(mcp))
    assert isinstance(restored, list)
    return restored


def _before_f7_text(mcp: ModuleType) -> list[dict[str, Any]]:
    """`_before_f7_documents` with F7-WO7b's text of `submit_run`, WO8's list."""
    return without_f7_text(_before_f7_documents(mcp))


def _before_f7_checkpoint(mcp: ModuleType) -> list[dict[str, Any]]:
    """`_before_f7_text` without F7-WO8's additions (`without_f7_checkpoint`), F7-WO7b's list."""
    stripped = without_f7_checkpoint(_before_f7_text(mcp))
    assert isinstance(stripped, list)
    return stripped


def _before_f7_submit(mcp: ModuleType) -> list[dict[str, Any]]:
    """`_before_f7_checkpoint` without F7-WO7b's additions (`without_f7_submit`), WO7a's list."""
    stripped = without_f7_submit(_before_f7_checkpoint(mcp))
    assert isinstance(stripped, list)
    return stripped


def _before_f7_runs(mcp: ModuleType) -> list[dict[str, Any]]:
    """`_before_f7_submit` without F7-WO7a's additions (`without_f7_runs`), X13's list."""
    stripped = without_f7_runs(_before_f7_submit(mcp))
    assert isinstance(stripped, list)
    return stripped


def _before_x13(mcp: ModuleType) -> list[dict[str, Any]]:
    """`_before_f7_runs` without X13's kind (`without_x13`), F7-WO1's list."""
    stripped = without_x13(_before_f7_runs(mcp))
    assert isinstance(stripped, list)
    return stripped


def _before_f7(mcp: ModuleType) -> list[dict[str, Any]]:
    """`_before_x13` without F7-WO1's kinds (`without_f7`), F6-SATB's list."""
    stripped = without_f7(_before_x13(mcp))
    assert isinstance(stripped, list)
    return stripped


def _before_f6_cycle(mcp: ModuleType) -> list[dict[str, Any]]:
    """`_before_f7` without `cycle_rule`'s second value (`without_f6_cycle`), X17's list."""
    stripped = without_f6_cycle(_before_f7(mcp))
    assert isinstance(stripped, list)
    return stripped


def _before_x17(mcp: ModuleType) -> list[dict[str, Any]]:
    """The served tool list without F6-SATB's value and X17's four kinds, their sentence and
    `get_stream_table`'s `transport` (`without_x17`), PrISMa's list."""
    stripped = without_x17(_before_f6_cycle(mcp))
    assert isinstance(stripped, list)
    return stripped


def _before_prisma(mcp: ModuleType) -> list[dict[str, Any]]:
    """The served tool list without X17's additions and the three isotherm kinds and their
    sentence (`without_prisma`), X11's list."""
    stripped = without_prisma(_before_x17(mcp))
    assert isinstance(stripped, list)
    return stripped


def _before_x11(mcp: ModuleType) -> list[dict[str, Any]]:
    """The served tool list without PRISMA's isotherm kinds and X11's `fit_record` (`without_x11`),
    SL-18d's list."""
    stripped = without_x11(_before_prisma(mcp))
    assert isinstance(stripped, list)
    return stripped


def _before_f8_route(mcp: ModuleType) -> list[dict[str, Any]]:
    """The served tool list without X17's additions, PRISMA's kinds, X11's tool, SL-18d's route
    value and its sentence (`without_f8_route`), F6's list."""
    stripped = without_f8_route(_before_x11(mcp))
    assert isinstance(stripped, list)
    return stripped


def _before_f6(mcp: ModuleType) -> list[dict[str, Any]]:
    """The served tool list without SL-18d's and F6's additions (`without_f6`), F4's list."""
    stripped = without_f6(_before_f8_route(mcp))
    assert isinstance(stripped, list)
    return stripped


def _before_f4(mcp: ModuleType) -> list[dict[str, Any]]:
    """The served tool list without F6's and F4's additions (`without_f4`), F5's list."""
    stripped = without_f4(_before_f6(mcp))
    assert isinstance(stripped, list)
    return stripped


def _before_f5(mcp: ModuleType) -> list[dict[str, Any]]:
    """The served tool list without F4's and F5's additions (`without_f5`), F8's list."""
    stripped = without_f5(_before_f4(mcp))
    assert isinstance(stripped, list)
    return stripped


def _before_f8(mcp: ModuleType) -> list[dict[str, Any]]:
    """The served tool list without F5's and F8's additions (`without_f8`), X06's list."""
    stripped = without_f8(_before_f5(mcp))
    assert isinstance(stripped, list)
    return stripped


def _before_x06(mcp: ModuleType) -> list[dict[str, Any]]:
    """The served tool list without F8's and X06's additions (`without_x06`), F2's list."""
    stripped = without_x06(_before_f8(mcp))
    assert isinstance(stripped, list)
    return stripped


def _before_f2(mcp: ModuleType) -> list[dict[str, Any]]:
    """The served tool list without F8's and X06's additions and F2's 14 kinds (`without_f2`),
    F3's list."""
    stripped = without_f2(_before_x06(mcp))
    assert isinstance(stripped, list)
    return stripped


def _before_f3(mcp: ModuleType) -> list[dict[str, Any]]:
    """The served tool list without X06's additions, F2's kinds and F3's five tools (`without_f3`),
    F1's list."""
    stripped = without_f3(_before_f2(mcp))
    assert isinstance(stripped, list)
    return stripped


def _before_f1(mcp: ModuleType) -> list[dict[str, Any]]:
    """The served tool list without F3's five tools and F1's two (`without_f1`), X04's list:
    every earlier decomposition starts from it."""
    stripped = without_f1(_before_f3(mcp))
    assert isinstance(stripped, list)
    return stripped


def _digest(tools: list[dict[str, Any]]) -> str:
    return hashlib.sha256(canonical_json(tools)).hexdigest()


def _served_without_m02(mcp: ModuleType) -> str:
    """The served tool list's digest with M04's and then M02's additive members removed (R-234;
    M04's decomposes onto M02's the same way, `test_m04s_surface_move_decomposes_onto_m02s`)."""
    return _digest(
        without_m02(
            without_m04(
                without_msg(without_x02(without_opt(without_st(without_x04(_before_f1(mcp))))))
            )
        )
    )


def _without_a3_2(tools: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """`tools` with ADR 0019 Amendment 3's `elements` taken out of `diff_revisions`'s
    `outputSchema` alone (in place; returned for chaining)."""
    (diff,) = [tool for tool in tools if tool["name"] == "diff_revisions"]
    schema = diff["outputSchema"]
    assert schema["required"] == ["added", "changed", "elements", "removed"]
    del schema["properties"]["elements"]
    schema["required"].remove("elements")
    return tools


def _v17_c2_digest() -> str:
    """`v17-c2`'s served digest as registered (not changed by R-133)."""
    reference = load_yaml(REPO_ROOT / "benchmarks" / "t08" / "reference_values.yaml")
    registered = reference["registered"]["v17_c2_tool_descriptions_sha256"]["sha256"]
    assert isinstance(registered, str)
    return registered


@pytest.fixture
def mcp() -> Iterator[ModuleType]:
    """The MCP binding, with `tools()`'s cache emptied before and after (it caches the served
    descriptions)."""
    pytest.importorskip("mcp")
    from openflowsheet.application.bindings import mcp as binding

    binding.tools.cache_clear()
    yield binding
    binding.tools.cache_clear()


def test_the_served_digest_is_registered(mcp: ModuleType) -> None:
    from benchmarks.t07.v17 import harness

    assert _v17_c2_digest() == "6d13e13d660521c1a39dc245d5237c974a4273b0c3eeadb02d44538ba2669a4d"
    # R-234: M02 moved the served list; without M02's additions it is M06's (R-192), and without
    # Amendment 3's member as well it is R-133's.
    assert harness.tool_descriptions_sha256() != M06_A3_SERVED_SHA256
    assert _served_without_m02(mcp) == M06_A3_SERVED_SHA256
    assert (
        _digest(
            _without_a3_2(
                without_m02(
                    without_m04(
                        without_msg(
                            without_x02(without_opt(without_st(without_x04(_before_f1(mcp)))))
                        )
                    )
                )
            )
        )
        == T08_DESCRIPTIONS_SHA256
    )
    assert T08_DESCRIPTIONS_SHA256 != _v17_c2_digest()


def test_m02s_surface_move_decomposes_onto_the_base(mcp: ModuleType) -> None:
    """R-234: the served list minus M02's additions is the base's registered list, and M02 changed
    no tool's name or description text (T08.A18 is not reopened)."""
    from benchmarks.t07.v17 import harness

    served = without_m04(
        without_msg(without_x02(without_opt(without_st(without_x04(_before_f1(mcp))))))
    )
    stripped = without_m02(served)
    assert harness.tool_descriptions_sha256() != M02_BASE_SERVED_SHA256
    assert hashlib.sha256(canonical_json(stripped)).hexdigest() == M02_BASE_SERVED_SHA256
    assert [(t["name"], t["description"]) for t in served] == [
        (t["name"], t["description"]) for t in stripped
    ]
    # The texts are the files, byte for byte (OPT's and X04's two in their earlier form); the files
    # are pinned against the base below.
    by_tool = {op.mcp_tool: name for name, op in OPERATIONS.items() if op.mcp_tool is not None}
    for tool in served:
        name = by_tool[tool["name"]]
        assert tool["description"] == _pre_opt_file(name)


def _pre_opt_file(name: str) -> str:
    """Operation `name`'s description file, OPT's two in their pre-OPT form, X04's two in their
    pre-X04 form, F2's one in its pre-F2 form, X06's two in their pre-X06 form and TX's two as they
    were before c_33."""
    if name in TX_SIGNED_DESCRIPTIONS:
        return pre_wo17_text(name)
    if name in X06_DESCRIPTIONS:
        return pre_x06_text(name)
    if name in F2_DESCRIPTIONS:
        return pre_f2_text(name)
    if name in X04_DESCRIPTIONS:
        return pre_x04_text(name)
    if name in OPT_DESCRIPTIONS:
        return pre_opt_text(name)
    return (DESCRIPTIONS / f"{name}.md").read_text("utf-8")


def test_the_served_files_differ_from_v17_c2_in_exactly_the_two_reviewed_files() -> None:
    """Before OPT's two texts, X04's two and F2's one (restored from their pre-OPT, pre-X04 and
    pre-F2 copies), the files differ from `v17-c2`'s in exactly R-133's two; OPT and X04 changed
    exactly their two, F2 its one."""
    assert sorted(V17_C2_FILE_SHA256) == PRE_MSG_MCP_OPERATIONS
    served = {name: _sha256(_pre_opt_file(name)) for name in PRE_MSG_MCP_OPERATIONS}
    files = {name: (DESCRIPTIONS / f"{name}.md").read_text("utf-8") for name in MCP_OPERATIONS}
    assert sorted(n for n in MCP_OPERATIONS if files[n] != _pre_opt_file(n)) == sorted(
        {
            *OPT_DESCRIPTIONS,
            *X04_DESCRIPTIONS,
            *F2_DESCRIPTIONS,
            *X06_DESCRIPTIONS,
            *TX_SIGNED_DESCRIPTIONS,
        }
    )
    changed = sorted(
        name for name in PRE_MSG_MCP_OPERATIONS if served[name] != V17_C2_FILE_SHA256[name]
    )
    assert tuple(changed) == CHANGED
    for name in CHANGED:
        kept = (V17_C2_TEXTS / f"{name}.md").read_text("utf-8")
        assert _sha256(kept) == V17_C2_FILE_SHA256[name]


def test_restoring_the_two_files_reproduces_v17_c2s_digest(mcp: ModuleType) -> None:
    """With every link stripped (OPT's restoring its two texts to their pre-OPT form), `v17-c2`'s
    two texts in place of R-133's give `v17-c2`'s digest. (The texts are replaced after the
    strips: OPT's strip sets `validate`'s text to its pre-OPT form, which is R-133's.)"""
    texts = {
        OPERATIONS[name].mcp_tool: (V17_C2_TEXTS / f"{name}.md").read_text("utf-8")
        for name in CHANGED
    }
    stripped = _without_a3_2(
        without_m02(
            without_m04(
                without_msg(without_x02(without_opt(without_st(without_x04(_before_f1(mcp))))))
            )
        )
    )
    for tool in stripped:
        tool["description"] = texts.get(tool["name"], tool["description"])
    assert _digest(stripped) == _v17_c2_digest()


def test_m04s_surface_move_decomposes_onto_m02s(mcp: ModuleType) -> None:
    """M04 (ADR 0037 D6), following R-234: the served list minus M04's additions is M02's served
    list (which in turn decomposes onto the base above), M04 moved it, and M04 changed no tool's
    name or description text."""
    served = without_msg(without_x02(without_opt(without_st(without_x04(_before_f1(mcp))))))
    stripped = without_m04(served)
    assert _digest(stripped) != _digest(served)
    assert _digest(without_m02(stripped)) == M02_BASE_SERVED_SHA256
    assert [(t["name"], t["description"]) for t in served] == [
        (t["name"], t["description"]) for t in stripped
    ]


def test_msgs_surface_move_decomposes_onto_m04s(mcp: ModuleType) -> None:
    """MSG-G10 (ADR 0058, R-934): the served list is `MSG_SERVED_SHA256`; minus MSG's additions it
    is M04's registered list (R-457). MSG added one tool, `explain` (D7), and changed no other
    tool's name or description text."""
    served = without_x02(
        without_opt(without_st(without_x04(_before_f1(mcp))))
    )  # X02's and OPT's additions postdate MSG
    stripped = without_msg(served)
    assert _digest(served) == MSG_SERVED_SHA256
    assert _digest(stripped) == M04_SERVED_SHA256
    added = [t for t in served if t["name"] in {OPERATIONS[n].mcp_tool for n in MSG_OPERATIONS}]
    assert [t["name"] for t in added] == ["explain"]
    kept = [t for t in served if t not in added]
    assert [(t["name"], t["description"]) for t in kept] == [
        (t["name"], t["description"]) for t in stripped
    ]
    # Only `get_job_result`'s reaches a run result once inlined (an unused `$def` is not served).
    moved = [t["name"] for t, u in zip(kept, stripped, strict=True) if t != u]
    assert moved == [OPERATIONS["get_job_result"].mcp_tool]


def test_x02s_surface_move_decomposes_onto_msgs(mcp: ModuleType) -> None:
    """X02 (ADR 0070, R-950): the served list is `X02_SERVED_SHA256`; minus X02's additions it is
    MSG's served list (R-934, which decomposes onto M04's above). X02 added no tool and changed no
    tool's name or description text; the tools that moved are the six that serve the job request
    (`solve_body`)."""
    served = without_opt(without_st(without_x04(_before_f1(mcp))))  # OPT's additions postdate X02
    stripped = without_x02(served)
    assert _digest(served) == X02_SERVED_SHA256
    assert _digest(stripped) == MSG_SERVED_SHA256
    assert [(t["name"], t["description"]) for t in served] == [
        (t["name"], t["description"]) for t in stripped
    ]
    moved = {t["name"] for t, u in zip(served, stripped, strict=True) if t != u}
    assert moved == {
        OPERATIONS[name].mcp_tool
        for name in ("submit_job", "get_job", "list_jobs", "wait_job", "cancel_job")
    } | {OPERATIONS["get_job_result"].mcp_tool}


def test_opts_surface_move_decomposes_onto_x02s(mcp: ModuleType) -> None:
    """OPT (ADR 0071, R-960): the served list is `OPT_SERVED_SHA256`; minus OPT's additions, with
    its two texts restored, it is X02's served list (R-950, which decomposes onto MSG's and M04's
    above). OPT added no tool and changed no tool's name; the tools that moved are the six that
    serve the job request or result and `validate`, and the texts that changed are exactly
    `validate`'s and `submit_job`'s."""
    served = without_st(without_x04(_before_f1(mcp)))  # ST's tool postdates OPT
    stripped = without_opt(served)
    assert _digest(served) == OPT_SERVED_SHA256
    assert _digest(stripped) == X02_SERVED_SHA256
    assert [t["name"] for t in served] == [t["name"] for t in stripped]
    retexted = {
        t["name"]
        for t, u in zip(served, stripped, strict=True)
        if t["description"] != u["description"]
    }
    assert retexted == {OPERATIONS[name].mcp_tool for name in OPT_DESCRIPTIONS}
    moved = {t["name"] for t, u in zip(served, stripped, strict=True) if t != u}
    assert moved == {
        OPERATIONS[name].mcp_tool
        for name in ("submit_job", "get_job", "list_jobs", "wait_job", "cancel_job", "validate")
    } | {OPERATIONS["get_job_result"].mcp_tool}


def test_sts_surface_move_decomposes_onto_opts(mcp: ModuleType) -> None:
    """ST G12 (ADR 0068, R-1000): the served list is `ST_SERVED_SHA256`; minus ST's tool it is
    OPT's (`OPT_SERVED_SHA256`, which decomposes onto X02's, MSG's and M04's above). ST added one
    tool, `get_stream_table`, after `get_artifact`, and moved no other tool at all — name,
    description, input or output schema."""
    served = without_x04(_before_f1(mcp))  # X04's additions postdate ST
    stripped = without_st(served)
    assert _digest(served) == ST_SERVED_SHA256
    assert _digest(stripped) == OPT_SERVED_SHA256
    names = [t["name"] for t in served]
    added = [t for t in served if t["name"] in {OPERATIONS[n].mcp_tool for n in ST_OPERATIONS}]
    assert [t["name"] for t in added] == ["get_stream_table"]
    assert names.index("get_stream_table") == names.index("get_artifact") + 1
    assert [t for t in served if t not in added] == stripped
    (tool,) = added
    assert tool["description"] == pre_x04_text("get_stream_table")


def test_x04s_surface_move_decomposes_onto_sts(mcp: ModuleType) -> None:
    """X04 (ADR 0075, R-1010): the served list is `X04_SERVED_SHA256`; minus X04's additions, with
    its two texts restored, it is ST's (`ST_SERVED_SHA256`, which decomposes onto OPT's and the
    earlier lists above). X04 added no tool and changed no tool's name; the tools that moved are
    `get_project` (`ambient_pressure`), `get_job_result` (the request member, `display_units`,
    `display`), `get_stream_table` (the request member) and `explain` (`display`), and the texts
    that changed are exactly `get_job_result`'s and `get_stream_table`'s, each the file."""
    served = _before_f1(mcp)  # F1's tools postdate X04
    stripped = without_x04(served)
    assert _digest(served) == X04_SERVED_SHA256
    assert _digest(stripped) == ST_SERVED_SHA256
    assert [t["name"] for t in served] == [t["name"] for t in stripped]
    retexted = {
        t["name"]
        for t, u in zip(served, stripped, strict=True)
        if t["description"] != u["description"]
    }
    assert retexted == {OPERATIONS[name].mcp_tool for name in X04_DESCRIPTIONS}
    for tool in served:
        if tool["name"] in retexted:
            (name,) = [n for n in X04_DESCRIPTIONS if OPERATIONS[n].mcp_tool == tool["name"]]
            assert tool["description"] == (DESCRIPTIONS / f"{name}.md").read_text("utf-8")
    moved = {t["name"] for t, u in zip(served, stripped, strict=True) if t != u}
    assert moved == {
        OPERATIONS[name].mcp_tool
        for name in ("get_project", "get_job_result", "get_stream_table", "explain")
    }


def test_f1s_surface_move_decomposes_onto_x04s(mcp: ModuleType) -> None:
    """F1 (ADR 0060 D11, R-1030): the served list is `F1_SERVED_SHA256`; minus F1's two tools it is
    X04's (`X04_SERVED_SHA256`, which decomposes onto ST's and the earlier lists above). F1 added
    `list_capabilities` and `check_admission`, each served from its file (`check_admission`'s in
    its pre-F2 form: F2-WO8 changed it), and moved no other tool at all: name, description, input
    or output schema."""
    served = _before_f3(mcp)  # F3's tools postdate F1
    stripped = without_f1(served)
    assert _digest(served) == F1_SERVED_SHA256
    assert _digest(stripped) == X04_SERVED_SHA256
    added = [t for t in served if t["name"] in {OPERATIONS[n].mcp_tool for n in F1_OPERATIONS}]
    assert sorted(t["name"] for t in added) == ["check_admission", "list_capabilities"]
    assert [t for t in served if t not in added] == stripped
    for tool in added:
        name = tool["name"]
        expected = pre_f2_text(name) if name in F2_DESCRIPTIONS else None
        assert tool["description"] == (expected or (DESCRIPTIONS / f"{name}.md").read_text("utf-8"))


def test_f3s_surface_move_decomposes_onto_f1s(mcp: ModuleType) -> None:
    """F3 (ADR 0061 D13, R-1051): the served list is `F3_SERVED_SHA256`; minus F3's five tools it
    is F1's (`F1_SERVED_SHA256`, which decomposes onto X04's and the earlier lists above). F3
    added the five `Records` tools, each served from its file, and moved no other tool at all:
    name, description, input or output schema."""
    served = _before_f2(mcp)  # F2's and X06's additions postdate F3
    stripped = without_f3(served)
    assert _digest(served) == F3_SERVED_SHA256
    assert _digest(stripped) == F1_SERVED_SHA256
    added = [t for t in served if t["name"] in {OPERATIONS[n].mcp_tool for n in F3_OPERATIONS}]
    assert sorted(t["name"] for t in added) == sorted(F3_OPERATIONS)
    assert [t for t in served if t not in added] == stripped
    for tool in added:
        assert tool["description"] == (DESCRIPTIONS / f"{tool['name']}.md").read_text("utf-8")


def test_f2s_surface_move_decomposes_onto_f3s(mcp: ModuleType) -> None:
    """F2 (ADR 0062 D1): the served list is `F2_SERVED_SHA256`; minus F2's 14 kinds it is F3's
    (`F3_SERVED_SHA256`, which decomposes onto F1's and the earlier lists above). F2 added no tool
    and changed no tool's name; it changed one description text, `check_admission`'s (F2-WO8,
    restored from its pre-F2 copy by the strip), and moved `list_models` in exactly its two kind
    enums (pins' and choice options' `specifications`), each by exactly the 14 kinds and the
    description's one sentence."""
    served = _before_x06(mcp)  # X06's and F8's additions postdate F2
    stripped = without_f2(served)
    assert _digest(served) == F2_SERVED_SHA256
    assert _digest(stripped) == F3_SERVED_SHA256
    assert [t["name"] for t in served] == [t["name"] for t in stripped]
    moved = [(t, u) for t, u in zip(served, stripped, strict=True) if t != u]
    admission = OPERATIONS["check_admission"].mcp_tool
    assert sorted(t["name"] for t, _ in moved) == sorted(
        [OPERATIONS["list_models"].mcp_tool, admission]
    )
    ((text, text_before),) = [(t, u) for t, u in moved if t["name"] == admission]
    assert {**text, "description": text_before["description"]} == text_before
    assert text_before["description"] == pre_f2_text("check_admission")
    assert text["description"] == text_before["description"].replace(
        "<schema_version 1 document>", "<schema_version 1 or 2 document>"
    )
    ((tool, before),) = [(t, u) for t, u in moved if t["name"] != admission]
    assert tool["inputSchema"] == before["inputSchema"]
    pins = ("pins", "items", "properties", "specifications")
    options = ("choices", "items", "properties", "options", "items", "properties", "specifications")
    for path in (pins, options):
        kind, kind_before = (_at(t["outputSchema"], path) for t in (tool, before))
        assert kind["enum"] == [*kind_before["enum"], *F2_KINDS]
        assert kind["description"] == kind_before["description"] + F2_KIND_NOTE
        # Nothing else in the kind's schema moved.
        assert {k: v for k, v in kind.items() if k not in ("enum", "description")} == {
            k: v for k, v in kind_before.items() if k not in ("enum", "description")
        }
    # With the two kinds put back, the tool is F3's exactly: nothing else in it moved.
    for path in (pins, options):
        _at(tool["outputSchema"], path).update(_at(before["outputSchema"], path))
    assert tool == before


def test_f8s_surface_move_decomposes_onto_x06s(mcp: ModuleType) -> None:
    """F8 (ADR 0067 D5, R-1076): the served list is `F8_SERVED_SHA256`; minus F8's additions it is
    X06's (`X06_SERVED_SHA256`, which decomposes onto F2's and the earlier lists above; F8-FR1:
    F2 and X06 merge first, R-1072/R-1073). F8 added no
    tool and changed no tool's name or description text; the one tool that moved is
    `get_job_result`, in exactly its replay report: `mode` by the one reserved value and the
    properties by the two optional members, nothing else."""
    served = _before_f5(mcp)  # F5's additions postdate F8
    stripped = without_f8(served)
    assert _digest(served) == F8_SERVED_SHA256
    assert _digest(stripped) == X06_SERVED_SHA256
    assert [(t["name"], t["description"]) for t in served] == [
        (t["name"], t["description"]) for t in stripped
    ]
    moved = [(t, u) for t, u in zip(served, stripped, strict=True) if t != u]
    assert [t["name"] for t, _ in moved] == [OPERATIONS["get_job_result"].mcp_tool]
    ((tool, before),) = moved
    assert tool["inputSchema"] == before["inputSchema"]
    (report,) = tool["outputSchema"]["properties"]["replay_report"]["anyOf"][:1]
    (report_before,) = before["outputSchema"]["properties"]["replay_report"]["anyOf"][:1]
    assert report["properties"]["mode"]["enum"] == [
        *report_before["properties"]["mode"]["enum"],
        F8_REPLAY_MODE,
    ]
    assert sorted(set(report["properties"]) - set(report_before["properties"])) == sorted(
        F8_REPORT_MEMBERS
    )
    assert report["required"] == report_before["required"]  # both members optional
    # With the report put back, the tool is X06's exactly: nothing else in it moved.
    tool["outputSchema"]["properties"]["replay_report"]["anyOf"][0] = report_before
    assert tool == before


def _at(schema: dict[str, Any], path: tuple[str, ...]) -> dict[str, Any]:
    """The `kind` property schema of the `specifications` items at `path` under `models`' items."""
    node: Any = schema["properties"]["models"]["items"]["properties"]
    for key in path:
        node = node[key]
    kind = node["items"]["properties"]["kind"]
    assert isinstance(kind, dict)
    return kind


def test_x06s_surface_move_decomposes_onto_f2s(mcp: ModuleType) -> None:
    """X06 (ADR 0078 D6, R-1073; E-X06-22): the served list is `X06_SERVED_SHA256`; minus X06's
    additions, with its two texts restored, it is F2's (`F2_SERVED_SHA256`, which decomposes onto
    F3's and the earlier lists above). X06-WO2 added the three `Branches` tools after F3's and
    X06-WO3 the two `SolvePolicies` tools after them and X06-WO4 the four `Administration` tools
    after those, each served from its file; the tools that
    moved are the two that serve the ChangeSet as a request (`commit_change`, `preview_change`:
    the `branch` member and the text) and `get_job_result` (the optimization report's candidate
    ChangeSet), and nothing else moved. F8's additions postdate X06 (F8-FR1)."""
    served = _before_f8(mcp)
    stripped = without_x06(served)
    assert _digest(served) == X06_SERVED_SHA256
    assert _digest(stripped) == F2_SERVED_SHA256
    names = [t["name"] for t in served]
    added = [t for t in served if t["name"] in {OPERATIONS[n].mcp_tool for n in X06_OPERATIONS}]
    x06_tools = [
        "list_branches",
        "create_branch",
        "delete_branch",
        "register_solve_policy",
        "get_solve_policy",
        "get_policy",
        "grant_capability",
        "revoke_capability",
        "set_ambient_pressure",
    ]
    assert [t["name"] for t in added] == x06_tools
    assert names[-9:] == x06_tools
    for tool in added:
        assert tool["description"] == (DESCRIPTIONS / f"{tool['name']}.md").read_text("utf-8")
    kept = [t for t in served if t not in added]
    assert [t["name"] for t in kept] == [t["name"] for t in stripped]
    retexted = {
        t["name"]
        for t, u in zip(kept, stripped, strict=True)
        if t["description"] != u["description"]
    }
    assert retexted == {OPERATIONS[name].mcp_tool for name in X06_DESCRIPTIONS}
    moved = {t["name"] for t, u in zip(kept, stripped, strict=True) if t != u}
    assert moved == {
        OPERATIONS[name].mcp_tool for name in ("commit_change", "preview_change", "get_job_result")
    }


def test_f5s_surface_move_decomposes_onto_f8s(mcp: ModuleType) -> None:
    """F5 (ADR 0064 D3, R-1077): the served list is `F5_SERVED_SHA256`; minus F5's additions it is
    F8's (`F8_SERVED_SHA256`, which decomposes onto X06's and the earlier lists above). F5 added
    no tool and changed no tool's name or description text; the two tools that moved are
    `register_solve_policy` (input schema) and `get_solve_policy` (output schema), each in exactly
    the embedded solve-policy schema's `phase_contract`: the enum by the one value and the
    description by the one sentence, nothing else."""
    served = _before_f4(mcp)  # F4's additions postdate F5
    stripped = without_f5(served)
    assert _digest(served) == F5_SERVED_SHA256
    assert _digest(stripped) == F8_SERVED_SHA256
    assert [(t["name"], t["description"]) for t in served] == [
        (t["name"], t["description"]) for t in stripped
    ]
    moved = [(t, u) for t, u in zip(served, stripped, strict=True) if t != u]
    assert sorted(t["name"] for t, _ in moved) == ["get_solve_policy", "register_solve_policy"]
    blob = json.dumps([t for t, _ in moved], sort_keys=True)
    assert F5_CONTRACT in blob and F5_SENTENCE in blob
    assert F5_CONTRACT not in json.dumps(stripped) and F5_SENTENCE not in json.dumps(stripped)
    for tool, before in moved:
        assert without_f5(tool) == before


def test_f4s_surface_move_decomposes_onto_f5s(mcp: ModuleType) -> None:
    """F4 (ADR 0063 D6, R-1078): the served list is `F4_SERVED_SHA256`; minus F4's additions it is
    F5's (`F5_SERVED_SHA256`, which decomposes onto F8's and the earlier lists above). F4 added no
    tool and changed no tool's name or description text; the two tools that moved are
    `register_solve_policy` (input schema) and `get_solve_policy` (output schema), each in exactly
    the embedded solve-policy schema: the member `energy_check` and the property
    `scales.specific_enthalpy`, nothing else."""
    served = _before_f6(mcp)  # F6's addition postdates F4
    stripped = without_f4(served)
    assert _digest(served) == F4_SERVED_SHA256
    assert _digest(stripped) == F5_SERVED_SHA256
    assert [(t["name"], t["description"]) for t in served] == [
        (t["name"], t["description"]) for t in stripped
    ]
    moved = [(t, u) for t, u in zip(served, stripped, strict=True) if t != u]
    assert sorted(t["name"] for t, _ in moved) == ["get_solve_policy", "register_solve_policy"]
    blob = json.dumps([t for t, _ in moved], sort_keys=True)
    assert F4_ENERGY_CHECK in blob and F4_SCALE_KIND in blob
    assert F4_ENERGY_CHECK not in json.dumps(stripped)
    for tool, before in moved:
        assert without_f4(tool) == before


def test_f6s_surface_move_decomposes_onto_f4s(mcp: ModuleType) -> None:
    """F6 (ADR 0065 D5, Amendment 10; R-1079): the served list is `F6_SERVED_SHA256`; minus F6's
    addition it is F4's (`F4_SERVED_SHA256`, which decomposes onto F5's and the earlier lists
    above). F6 added no tool and changed no tool's name or description text; the one tool that
    moved is `check_admission`, in exactly its input schema's member `sides`, nothing else."""
    served = _before_f8_route(mcp)  # SL-18d's additions postdate F6
    stripped = without_f6(served)
    assert _digest(served) == F6_SERVED_SHA256
    assert _digest(stripped) == F4_SERVED_SHA256
    assert [(t["name"], t["description"]) for t in served] == [
        (t["name"], t["description"]) for t in stripped
    ]
    moved = [(t, u) for t, u in zip(served, stripped, strict=True) if t != u]
    assert tuple(t["name"] for t, _ in moved) == F6_MOVED_TOOLS
    ((tool, before),) = moved
    assert tool["outputSchema"] == before["outputSchema"]
    assert sorted(tool["inputSchema"]["properties"]) == ["pair", "revision", F6_MEMBER]
    assert sorted(before["inputSchema"]["properties"]) == ["pair", "revision"]
    assert {k: v for k, v in tool["inputSchema"].items() if k != "properties"} == {
        k: v for k, v in before["inputSchema"].items() if k != "properties"
    }
    assert without_f6(tool) == before


def test_f8_routes_surface_move_decomposes_onto_f6s(mcp: ModuleType) -> None:
    """F8-SL-18d (LINE07-SL-18-R ruling 1; R-1081): the served list is `F8_ROUTE_SERVED_SHA256`;
    minus SL-18d's additions it is F6's (`F6_SERVED_SHA256`, which decomposes onto F4's and the
    earlier lists above). SL-18d added no tool and changed no tool's name or description text; the
    one tool that moved is `get_job_result`, in exactly its output schema's `solve_path`: the value
    `v2_compiled` appended to the enum and one sentence appended to its description, nothing
    else. No served schema lists the offered policies, so `F6-compiled-v1` appears nowhere."""
    served = _before_x11(mcp)  # X17's additions, X11's tool and PRISMA's kinds postdate SL-18d
    stripped = without_f8_route(served)
    assert _digest(served) == F8_ROUTE_SERVED_SHA256
    assert _digest(stripped) == F6_SERVED_SHA256
    assert [(t["name"], t["description"]) for t in served] == [
        (t["name"], t["description"]) for t in stripped
    ]
    moved = [(t, u) for t, u in zip(served, stripped, strict=True) if t != u]
    assert tuple(t["name"] for t, _ in moved) == ("get_job_result",)
    ((tool, before),) = moved
    assert tool["inputSchema"] == before["inputSchema"]
    assert "F6-compiled-v1" not in json.dumps(served)
    (route, prior) = (
        t["outputSchema"]["properties"]["run_result"]["anyOf"][0]["properties"]["solve_path"]
        for t in (tool, before)
    )
    assert route["enum"] == [*PRE_F8_ROUTES, F8_ROUTE] and prior["enum"] == list(PRE_F8_ROUTES)
    assert route["description"] == prior["description"] + F8_ROUTE_SENTENCE
    assert json.dumps(served).count(F8_ROUTE) == 2  # the enum value and the sentence


def test_x11s_surface_move_decomposes_onto_sl18ds(mcp: ModuleType) -> None:
    """X11 (ADR 0061 Amendment 1 items 3 and 4, R-1108, R-1109; X11.E3, X11.E6): the served list is
    `X11_SERVED_SHA256`; minus `fit_record` and the `origins` member of `search_records`' items it
    is SL-18d's (`F8_ROUTE_SERVED_SHA256`, which decomposes onto F6's and the earlier lists above).
    X11 added the one tool, served from its file, after `register_record`, and moved no other
    tool: name, description, input or output schema, `search_records`' output schema by the one
    member."""
    served = _before_prisma(mcp)  # PRISMA's c_19 and X17's c_20 postdate X11
    stripped = without_x11(served)
    assert _digest(served) == X11_SERVED_SHA256
    assert _digest(stripped) == F8_ROUTE_SERVED_SHA256
    names = [t["name"] for t in served]
    assert names.index("fit_record") == names.index("register_record") + 1
    (added,) = [t for t in served if t["name"] == "fit_record"]
    others = [t for t in served if t is not added]
    assert [t for t in others if t["name"] != "search_records"] == [
        t for t in stripped if t["name"] != "search_records"
    ]
    (search,) = [t for t in others if t["name"] == "search_records"]
    (before,) = [t for t in stripped if t["name"] == "search_records"]
    assert search != before
    assert {k: v for k, v in search.items() if k != "outputSchema"} == {
        k: v for k, v in before.items() if k != "outputSchema"
    }
    assert added["description"] == (DESCRIPTIONS / "fit_record.md").read_text("utf-8")


def test_prisma_surface_move_decomposes_onto_x11s(mcp: ModuleType) -> None:
    """PRISMA-WO3 (ADR 0062 Amendment PRISMA-A2; registration A26): the served list is
    `PRISMA_SERVED_SHA256`; minus the three isotherm kinds and their sentence it is X11's
    (`X11_SERVED_SHA256`). No tool was added and no tool's name or description text changed;
    the one tool that moved is `list_models`, in exactly its output schema's two kind enums, each
    by the three kinds at its end and one appended sentence."""
    served = _before_x17(mcp)  # X17's c_20 postdates PRISMA
    stripped = without_prisma(served)
    assert _digest(served) == PRISMA_SERVED_SHA256
    assert _digest(stripped) == X11_SERVED_SHA256
    assert [(t["name"], t["description"]) for t in served] == [
        (t["name"], t["description"]) for t in stripped
    ]
    moved = [(t, u) for t, u in zip(served, stripped, strict=True) if t != u]
    assert tuple(t["name"] for t, _ in moved) == ("list_models",)
    ((tool, before),) = moved
    assert tool["inputSchema"] == before["inputSchema"]
    assert json.dumps(served).count("mass_density") == 2  # the two kind enums


def test_x17s_surface_move_decomposes_onto_prismas(mcp: ModuleType) -> None:
    """X17-WO1 (R-1101; ruling LINE07-X17-WO1-R4): X17's list is `X17_SERVED_SHA256`; minus
    X17's additions it is PrISMa's (`PRISMA_SERVED_SHA256`, which decomposes onto X11's and the
    earlier lists above; c_20 onto c_19 at the merge of `main` into `wp/X17`). X17 added no tool
    and changed no tool's name or description text; two tools moved. `list_models`, in exactly
    its output schema's two kind enums: R-1101's four kinds appended after PrISMa's three and one
    sentence appended to the description, nothing else. And (X17-WO4, R-1103) `get_stream_table`,
    in exactly its input schema: the optional boolean `transport`. The three `vocab-v2` items
    reach no served schema (DECISION X17-WO1-7)."""
    served = _before_f6_cycle(mcp)  # F6-SATB's c_21 postdates X17
    stripped = without_x17(served)
    assert _digest(served) == X17_SERVED_SHA256
    assert _digest(stripped) == PRISMA_SERVED_SHA256
    assert [(t["name"], t["description"]) for t in served] == [
        (t["name"], t["description"]) for t in stripped
    ]
    moved = {t["name"]: (t, u) for t, u in zip(served, stripped, strict=True) if t != u}
    assert sorted(moved) == ["get_stream_table", "list_models"]
    table, table_before = moved["get_stream_table"]
    assert {k: v for k, v in table.items() if k != "inputSchema"} == {
        k: v for k, v in table_before.items() if k != "inputSchema"
    }
    added = table["inputSchema"]["properties"].keys() - table_before["inputSchema"]["properties"]
    assert added == {"transport"}
    assert table["inputSchema"]["properties"]["transport"] == {"type": "boolean"}
    assert "transport" not in table["inputSchema"].get("required", [])
    tool, before = moved["list_models"]
    assert tool["inputSchema"] == before["inputSchema"]
    pins, options = (
        tool["outputSchema"]["properties"]["models"]["items"]["properties"][member]
        for member in ("pins", "choices")
    )
    kinds = (
        pins["items"]["properties"]["specifications"]["items"]["properties"]["kind"],
        options["items"]["properties"]["options"]["items"]["properties"]["specifications"]["items"][
            "properties"
        ]["kind"],
    )
    for kind in kinds:
        tail = len(X17_KINDS) + len(PRISMA_KINDS)
        assert tuple(kind["enum"][-tail - len(F2_KINDS) : -tail]) == F2_KINDS
        assert tuple(kind["enum"][-tail : -len(X17_KINDS)]) == PRISMA_KINDS
        assert tuple(kind["enum"][-len(X17_KINDS) :]) == X17_KINDS
        assert kind["description"].endswith(F2_KIND_NOTE + PRISMA_KIND_NOTE + X17_KIND_NOTE)
    text = json.dumps(served)
    assert all(text.count(f'"{name}"') == 2 for name in X17_KINDS)  # the two enums
    assert all(f'"{item}"' not in text for item in X17_VOCAB_ITEMS)
    assert "vocab" not in text


def test_f6_satbs_surface_move_decomposes_onto_x17s(mcp: ModuleType) -> None:
    """F6-SATB (ADR 0064 Amendment 11): its list is `F6_CYCLE_SERVED_SHA256`; with
    `cycle_rule` the one constant again it is X17's (`X17_SERVED_SHA256`; c_21 onto c_20). No tool
    and no name or description text moved; two tools moved, `register_solve_policy` in its input
    schema and `get_solve_policy` in its output schema, each in `cycle_rule` alone."""
    served = _before_f7(mcp)  # F7's c_22 postdates F6-SATB
    stripped = without_f6_cycle(served)
    assert _digest(served) == F6_CYCLE_SERVED_SHA256
    assert _digest(stripped) == X17_SERVED_SHA256
    moved = {t["name"]: (t, u) for t, u in zip(served, stripped, strict=True) if t != u}
    assert moved.keys() == F6_CYCLE_MOVED_TOOLS.keys()
    for name, member in F6_CYCLE_MOVED_TOOLS.items():
        tool, before = moved[name]
        holder = {"inputSchema": "policy", "outputSchema": "document"}[member]
        policy = tool[member]["properties"][holder]["properties"]
        assert policy["cycle_rule"] == F6_CYCLE_RULES
        policy["cycle_rule"] = F6_CYCLE_BEFORE
        assert tool == before


def test_f7s_surface_move_decomposes_onto_f6_satbs(mcp: ModuleType) -> None:
    """F7-WO1 (ADR 0066 D3 and Amendment 1 A-3b): its list is `F7_SERVED_SHA256`; without
    the four quantity kinds, their sentence and `holdup_kind` it is F6-SATB's (c_22 onto c_21).
    Three tools moved, in their schemas only."""
    served = _before_x13(mcp)  # X13's c_23 postdates F7
    stripped = _before_f7(mcp)
    assert _digest(served) == F7_SERVED_SHA256
    assert _digest(stripped) == F6_CYCLE_SERVED_SHA256
    moved = {t["name"]: (t, u) for t, u in zip(served, stripped, strict=True) if t != u}
    assert {
        name: {key for key in tool if tool[key] != before[key]}
        for name, (tool, before) in moved.items()
    } == F7_MOVED_TOOLS
    text = json.dumps(served)
    assert text.count(json.dumps(list(F7_KINDS))[1:-1]) == 2  # the two quantity kind enums
    assert text.count(json.dumps(F7_KIND_NOTE)[1:-1]) == 2
    assert text.count('"message_entries", "holdup_kind"]') == 5


def test_x13s_surface_move_decomposes_onto_f7s(mcp: ModuleType) -> None:
    """X13 (ADR 0082 D5, R-1166): X13's list is `X13_SERVED_SHA256`; without the kind and its
    sentence it is F7's (c_23 onto c_22). One tool moved, in its output schema only."""
    served = _before_f7_runs(mcp)  # F7-WO7a's c_24 postdates X13
    stripped = _before_x13(mcp)
    assert _digest(served) == X13_SERVED_SHA256
    assert _digest(stripped) == F7_SERVED_SHA256
    moved = {
        t["name"]: {key for key in t if t[key] != u[key]}
        for t, u in zip(served, stripped, strict=True)
        if t != u
    }
    assert moved == {"list_models": {"outputSchema"}}
    text = json.dumps(served)
    assert text.count(f'"{X13_KIND}"') == 2  # the two quantity kind enums
    assert text.count(json.dumps(X13_KIND_NOTE)[1:-1]) == 2


def test_f7_runs_surface_move_decomposes_onto_f7s(mcp: ModuleType) -> None:
    """F7-WO7a (ADR 0066 D11): the served list is `F7_RUNS_SERVED_SHA256`; without the `run`
    operation, its job-result members and the new tasks and statuses it is X13's (c_24 onto
    c_23). Schemas only: no tool is added and no description moves."""
    served = _before_f7_submit(mcp)  # WO7b's c_25 postdates F7-WO7a
    stripped = _before_f7_runs(mcp)
    assert _digest(served) == F7_RUNS_SERVED_SHA256
    assert _digest(stripped) == X13_SERVED_SHA256
    moved = {t["name"]: (t, u) for t, u in zip(served, stripped, strict=True) if t != u}
    assert {
        name: {key for key in tool if tool[key] != before[key]}
        for name, (tool, before) in moved.items()
    } == F7_RUNS_MOVED_TOOLS


def test_f7_submits_surface_move_decomposes_onto_f7_runs(mcp: ModuleType) -> None:
    """F7-WO7b (ADR 0066 D11, D12): WO7b's list is `F7_SUBMIT_SERVED_SHA256`; without
    `submit_run`, the three progress members and the `run` body's changed sentence it is F7-WO7a's
    (c_25 onto c_24). One tool is added, after `submit_job`; no other description moves."""
    served = _before_f7_checkpoint(mcp)  # F7-WO8 postdates F7-WO7b
    stripped = _before_f7_submit(mcp)
    assert _digest(served) == F7_SUBMIT_SERVED_SHA256
    assert _digest(stripped) == F7_RUNS_SERVED_SHA256
    names = [t["name"] for t in served]
    assert names.index("submit_run") == names.index("submit_job") + 1
    kept = [t for t in served if t["name"] != "submit_run"]
    moved = {t["name"]: (t, u) for t, u in zip(kept, stripped, strict=True) if t != u}
    assert {
        name: {key for key in tool if tool[key] != before[key]}
        for name, (tool, before) in moved.items()
    } == F7_SUBMIT_MOVED_TOOLS


def test_f7_checkpoints_surface_move_decomposes_onto_f7_submit(mcp: ModuleType) -> None:
    """F7-WO8 (ADR 0066 D12, D14): WO8's list is `F7_CHECKPOINT_SERVED_SHA256`; without D12's
    artifact kinds and the `optimize` body's `resume_from` it is F7-WO7b's (c_26 onto c_25). No tool
    is added and no description moves."""
    served, stripped = _before_f7_text(mcp), _before_f7_checkpoint(mcp)  # F7-FIX-D postdates it
    assert _digest(served) == F7_CHECKPOINT_SERVED_SHA256
    assert _digest(stripped) == F7_SUBMIT_SERVED_SHA256
    assert {
        tool["name"]: {key for key in tool if tool[key] != before[key]}
        for tool, before in zip(served, stripped, strict=True)
        if tool != before
    } == F7_CHECKPOINT_MOVED_TOOLS


def test_the_reviewed_submit_run_text_decomposes_onto_f7_checkpoint(mcp: ModuleType) -> None:
    """F7-FIX-D (F7-REVIEW-C, C-2): the list before B-5 is `F7_TEXT_SERVED_SHA256`; with F7-WO7b's
    text of `submit_run` it is F7-WO8's (c_27 onto c_26). One description moves, and no schema."""
    served, stripped = _before_f7_documents(mcp), _before_f7_text(mcp)  # B-5 postdates it
    assert _digest(served) == F7_TEXT_SERVED_SHA256
    assert _digest(stripped) == F7_CHECKPOINT_SERVED_SHA256
    assert {
        tool["name"]: {key for key in tool if tool[key] != before[key]}
        for tool, before in zip(served, stripped, strict=True)
        if tool != before
    } == {"submit_run": {"description"}}


def test_the_documents_surface_move_decomposes_onto_f7_text(mcp: ModuleType) -> None:
    """F7-FIX-D (ADR 0066 Amendment 2, B-5): its list is `F7_DOCUMENTS_SERVED_SHA256`; with
    `{sha256}` in a run's `documents` it is C-2's (c_28 onto c_27)."""
    served, stripped = _before_x07b(mcp), _before_f7_documents(mcp)  # X07b's c_29 postdates it
    assert _digest(served) == F7_DOCUMENTS_SERVED_SHA256
    assert _digest(stripped) == F7_TEXT_SERVED_SHA256
    assert {
        tool["name"]: {key for key in tool if tool[key] != before[key]}
        for tool, before in zip(served, stripped, strict=True)
        if tool != before
    } == F7_CHECKPOINT_MOVED_TOOLS


def test_x07bs_surface_move_decomposes_onto_f7_documents(mcp: ModuleType) -> None:
    """X07b (R-1349): its list is `X07B_SERVED_SHA256`; without the report's optional member
    `environment_record` it is F7-FIX-D's (`F7_DOCUMENTS_SERVED_SHA256`; c_29 onto c_28). One tool
    moved, `get_job_result`, in its output schema alone, and no schema requires the member."""
    served, stripped = _before_tx_scenario(mcp), _before_x07b(mcp)
    assert _digest(served) == X07B_SERVED_SHA256
    assert _digest(stripped) == F7_DOCUMENTS_SERVED_SHA256
    ((tool, before),) = [(t, u) for t, u in zip(served, stripped, strict=True) if t != u]
    assert tool["name"] == X07B_MOVED_TOOL
    assert [key for key in tool if tool[key] != before[key]] == ["outputSchema"]
    text = json.dumps(served)
    assert text.count(f'"{X07B_MEMBER}"') == text.count(f'"{X07B_MEMBER}": {{') == 1


def test_the_scenario_surface_move_decomposes_onto_x07bs(mcp: ModuleType) -> None:
    """TX-WO6B (ADR 0066 Amendment 3, C-1): the served list is `TX_SCENARIO_SERVED_SHA256`; without
    the scenario as a document it is X07b's (c_30 onto c_29). One tool moves, in its input only."""
    served, stripped = _before_tx_text(mcp), _before_tx_scenario(mcp)
    assert _digest(served) == TX_SCENARIO_SERVED_SHA256
    assert _digest(stripped) == X07B_SERVED_SHA256
    assert {
        tool["name"]: {key for key in tool if tool[key] != before[key]}
        for tool, before in zip(served, stripped, strict=True)
        if tool != before
    } == {"submit_run": {"inputSchema"}}


def test_the_signed_text_surface_move_decomposes_onto_the_scenarios(mcp: ModuleType) -> None:
    """TX-WO9 (R-1450): the served list is `TX_TEXT_SERVED_SHA256`; with F7-FIX-D's text of
    `submit_run` it is TX-WO6B's (c_31 onto c_30). One tool moves, in its description only."""
    served, stripped = _before_tx_read(mcp), _before_tx_text(mcp)
    assert _digest(served) == TX_TEXT_SERVED_SHA256
    assert _digest(stripped) == TX_SCENARIO_SERVED_SHA256
    assert {
        tool["name"]: {key for key in tool if tool[key] != before[key]}
        for tool, before in zip(served, stripped, strict=True)
        if tool != before
    } == {"submit_run": {"description"}}


def test_the_trajectory_tool_decomposes_onto_the_signed_text(mcp: ModuleType) -> None:
    """TX-WO17 (R-1458): the served list is `TX_READ_SERVED_SHA256`; without `get_trajectory` it is
    TX-WO9's (c_32 onto c_31). One tool is added, after `get_stream_table`; none moves."""
    served, stripped = _before_tx_signed(mcp), _before_tx_read(mcp)
    assert _digest(served) == TX_READ_SERVED_SHA256
    assert _digest(stripped) == TX_TEXT_SERVED_SHA256
    names = [tool["name"] for tool in served]
    assert names.index("get_trajectory") == names.index("get_stream_table") + 1
    assert len(served) == len(stripped) + 1


def test_the_two_signed_texts_decompose_onto_the_trajectory_tool(mcp: ModuleType) -> None:
    """TX (R-1461): the served list is `TX_SIGNED_SERVED_SHA256`; with the texts before the card
    it is TX-WO17's (c_33 onto c_32). Two tools move, in their descriptions only."""
    served, stripped = _tools(mcp), _before_tx_signed(mcp)
    assert _digest(served) == TX_SIGNED_SERVED_SHA256
    assert _digest(stripped) == TX_READ_SERVED_SHA256
    assert {
        tool["name"]: {key for key in tool if tool[key] != before[key]}
        for tool, before in zip(served, stripped, strict=True)
        if tool != before
    } == {name: {"description"} for name in TX_SIGNED_DESCRIPTIONS}


def test_a26_the_model_facing_size_of_the_tool_list(mcp: ModuleType) -> None:
    """V17-c3 A26 (registration §4's byte rule): 110,989 bytes for the 35 tools served at C;
    28,901 for `v17-c2`'s 17 tools as it served them (the strip chain of
    `test_restoring_the_two_files_reproduces_v17_c2s_digest`, whose digest is `6d13e13d…`);
    70,321 for the same 17 names as served at C."""
    from benchmarks.t07.v17 import c3_checks

    served = _before_f5(mcp)  # C is F8's 0.6 list; the 0.7 layers postdate it
    assert len(served) == 35 and _digest(served) == F8_SERVED_SHA256
    assert c3_checks.tool_list_bytes(served) == 110_989
    texts = {
        OPERATIONS[name].mcp_tool: (V17_C2_TEXTS / f"{name}.md").read_text("utf-8")
        for name in CHANGED
    }
    stripped = _without_a3_2(
        without_m02(
            without_m04(
                without_msg(without_x02(without_opt(without_st(without_x04(_before_f1(mcp))))))
            )
        )
    )
    for tool in stripped:
        tool["description"] = texts.get(tool["name"], tool["description"])
    assert _digest(stripped) == _v17_c2_digest()
    assert len(stripped) == 17 and c3_checks.tool_list_bytes(stripped) == 28_901
    names = {tool["name"] for tool in stripped}
    assert c3_checks.tool_list_bytes([t for t in served if t["name"] in names]) == 70_321
    # The control: one description changed by a byte moves the count.
    changed = [{**tool, "description": tool["description"] + "x"} for tool in served[:1]]
    assert c3_checks.tool_list_bytes(changed + served[1:]) == 110_990
