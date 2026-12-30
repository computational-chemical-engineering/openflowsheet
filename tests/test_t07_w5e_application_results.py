"""T07 W5e: the JobControl and Inspection result shapes are frozen in
`schemas/application-results.schema.json` (design note ruling round 4, W5a-Q2, §11.3–§11.4 as
amended; ADR 0019 Amendment 1; gates R4-G3 and R4-G4).

- **The move is inert (R4-G3).** For each of the 20 operations of `b13d556`, `canonical_json`
  of its response schema with every `$ref` inlined equals the snapshot taken at `b13d556`, whose
  `operations.py` is `9b541df`'s. The snapshot is pinned here as SHA-256 digests; `artifact_bytes`
  has no response schema (its response is bytes). Amendments 2 and 3 re-take `list_models` and
  `diff_revisions`, and Amendment 3 adds `list_audit`.
- **The schema.** One `$def` per response shape in `OPERATIONS` with no published schema of its
  own, named in snake_case after its Python result type, a page `<item>_page`; each such operation
  `$ref`s its `$def`.
- **Fixtures (R4-G3).** At least one valid fixture per `$def`, emitted from real responses through
  `dispatch` (`scripts/t07_schema_fixtures.py`, the job-fixture precedent, R-015), and one invalid
  fixture per `$def`: the valid one with a required member removed.
- **Responses (R4-G3).** Every response the W4 and W5 tests produce is held to its operation's
  response schema — now the published `$def` — by `test_t07_w5a_operations` (every operation
  through `dispatch`, and G13) and by `t07_jobs_support.response_schema_violations` at the
  teardown of the W4 test projects.
- **The frozen list (R4-G4).** `docs/interfaces-frozen.md` §2 lists the file, and ADR 0019 carries
  Amendment 1.
"""

from __future__ import annotations

import hashlib
import os
import sys
import tempfile
from pathlib import Path
from typing import Any
from urllib.parse import urldefrag, urljoin

import pytest
from conftest import REPO_ROOT, load_json
from f1_schema_support import F1_OPERATIONS
from f2_schema_support import F2_KINDS, F2_MOVED_OPERATIONS, without_f2
from f3_schema_support import F3_OPERATIONS
from f4_schema_support import F4_MOVED_OPERATIONS, without_f4
from f5_schema_support import F5_CONTRACT, F5_MOVED_OPERATIONS, without_f5
from f6_cycle_schema_support import F6_CYCLE_MOVED_OPERATIONS, without_f6_cycle
from f7_checkpoint_schema_support import without_f7_checkpoint
from f7_fixd_schema_support import with_document_sha256
from f7_runs_schema_support import without_f7_runs
from f7_schema_support import F7_MOVED_OPERATIONS, without_f7
from f7_submit_schema_support import F7_SUBMIT_OPERATIONS, without_f7_submit
from f8_route_schema_support import F8_ROUTE_MOVED_OPERATIONS, without_f8_route
from f8_schema_support import F8_MOVED_OPERATIONS, F8_REPORT_MEMBERS, without_f8
from jsonschema import Draft202012Validator
from m02_schema_support import without_m02
from m04_schema_support import without_m04
from msg_schema_support import MSG_OPERATIONS, without_msg
from opt_schema_support import without_opt
from prisma_schema_support import PRISMA_KINDS, PRISMA_MOVED_OPERATIONS, without_prisma
from st_schema_support import ST_OPERATIONS
from tx_read_schema_support import TX_READ_OPERATIONS
from x02_schema_support import without_x02
from x04_schema_support import without_x04
from x06_schema_support import X06_OPERATIONS, without_x06
from x07b_schema_support import X07B_MOVED_OPERATIONS, without_x07b
from x11_schema_support import X11_MOVED_OPERATIONS, X11_OPERATIONS, without_x11
from x13_schema_support import without_x13
from x17_schema_support import X17_KINDS, X17_MOVED_OPERATIONS, without_x17

from openflowsheet.application.operations import OPERATIONS, Operation
from openflowsheet.canonical import canonical_json
from openflowsheet.schema_check import SCHEMA_BASE, schema_errors

SCHEMA = "application-results.schema.json"
SCHEMA_DIR = REPO_ROOT / "schemas"
FIXTURES = REPO_ROOT / "tests" / "fixtures" / "schemas" / "application_results"
#: The operation each `$def` answers (§4.3), by the rule: the snake_case of its result type.
DEF_OF_OPERATION: dict[str, str] = {
    "submit_job": "submit_result",
    "list_jobs": "job_page",
    "list_job_events": "job_event_page",
    "wait_job": "job_wait",
    "get_project": "project_summary",
    "list_models": "model_registry_view",
    "list_revisions": "revision_page",
    "get_revision": "projection",
    "inspect_structure": "projection",
    "get_artifact": "projection",
    "diff_revisions": "semantic_diff",
    # ADR 0019 Amendment 3 (A3.3)
    "list_audit": "audit_page",
    # ADR 0058 D7 (MSG WO-7)
    "explain": "message_entry",
    # ADR 0068 (ST): the stream table is a projection, as every other view
    "get_stream_table": "projection",
    "get_trajectory": "trajectory_view",
    # ADR 0060 D11 (F1, ADR 0019 Amendment 7)
    "list_capabilities": "capability_page",
    "check_admission": "admission_report",
    # ADR 0061 D13 (F3, ADR 0019 Amendment 8)
    "search_records": "record_page",
    "get_record": "record_view",
    "register_record": "record_registration_result",
    "fit_record": "record_registration_result",
    "validate_record": "record_validation_report",
    "assess_rights": "rights_assessment_result",
    # ADR 0078 D2.5 (X06, ADR 0019 Amendment 18)
    "list_branches": "branch_page",
    "create_branch": "branch_result",
    "delete_branch": "branch_result",
    # ADR 0078 D4.5 (X06)
    "register_solve_policy": "solve_policy_registration",
    "get_solve_policy": "solve_policy_view",
    # ADR 0078 D5.2 (X06); `get_policy`'s response is `project-policy.schema.json`, published
    "grant_capability": "grant_result",
    "revoke_capability": "revoke_result",
    "set_ambient_pressure": "ambient_pressure_result",
}
#: `revision_summary`, `audit_record` and `capability_descriptor` are pages' items, each its own
#: `$def`. F3's `effective_rights`, `rights_row` and `record_finding` are its responses' parts.
#: `explanation` is MSG's (ADR 0058 D3): no operation's response is it, `RunResult.failure` and
#: a transported `ApiError`'s `detail` carry it.
DEFS = frozenset(
    {
        *DEF_OF_OPERATION.values(),
        "revision_summary",
        "audit_record",
        "capability_descriptor",
        "explanation",
        "effective_rights",
        "rights_row",
        "record_finding",
        "branch",
        "trajectory_point",
    }
)
#: R4-G3: SHA-256 of `canonical_json` of each operation's fully resolved response schema, taken at
#: `b13d556` with `resolved_response` below (`None`: no response schema).
SNAPSHOT_AT_B13D556: dict[str, str | None] = {
    "validate": "dbbdaa6c1e6859398c5d685df7c881b8739fa786b4db981d00c071ed4aff7582",
    "commit_change": "d416001ea57015e2f08b602623c845d4fb3606575fd03eb363d888b813b58941",
    "solve": "9a9b75207b7d94467ade4dff227760dbe059451f94fc5d573fae35ff687498c7",
    "reproduce": "8e62572a35ecd04613e194db6cbf82cd53da11cd150d7360a1056b0fbb31cd66",
    "submit_job": "0cd08fb1d03d1ff16f89db5d9a6c6602bcac8772740d30ed2ff49595cf2e3995",
    "get_job": "599ebcdb703795bae609c5a804dfbd54b7f9b489ee9cf328cf879948dddcb736",
    "list_jobs": "cf3c8df4f34064a7ee04a5ef098fe5304b25b0ccede5aa69d180de9571dce660",
    "list_job_events": "8784978e7d6a6cde8a94b70c14252f0f4a9dfa3b6d2ddd2f771fde74dfe4a835",
    "wait_job": "347d746a0ef4806b14a83d7c7d3cb4bc909a488c30d65fc0f4cea4afaf537986",
    "cancel_job": "599ebcdb703795bae609c5a804dfbd54b7f9b489ee9cf328cf879948dddcb736",
    "get_job_result": "7a8610722f2d4644e792e571879f9c01d43693ea3f767d3be724839bd53a4598",
    "get_project": "0eb1108f60e26c855b4e72747118184be043d60fdcf4237355f6f5a4e415253b",
    "list_models": "6b4d0be4dbe3e7f309f53c192fbbc7ec1fb3cbe005a6a88b45274bdf1616203f",
    "list_revisions": "33627ba534225466aed55586e31158b1c703f72a533cf6337255f59a0baa19fc",
    "get_revision": "951b77ea0f69a0eb8f5cb7d44a9c1c570dd6d05d57b7c72de05a7a7e61208465",
    "diff_revisions": "9544ff03264e46a0684f8a89e45197b37319db193c21ec97d7f0ecde908e1dea",
    "inspect_structure": "951b77ea0f69a0eb8f5cb7d44a9c1c570dd6d05d57b7c72de05a7a7e61208465",
    "preview_change": "d416001ea57015e2f08b602623c845d4fb3606575fd03eb363d888b813b58941",
    "get_artifact": "951b77ea0f69a0eb8f5cb7d44a9c1c570dd6d05d57b7c72de05a7a7e61208465",
    "artifact_bytes": None,
}


# -------------------------------------------------------------------------- $ref resolution


def _published() -> dict[str, Any]:
    documents = (load_json(path) for path in sorted(SCHEMA_DIR.glob("*.schema.json")))
    return {document["$id"]: document for document in documents}


def _target(document: Any, fragment: str) -> Any:
    """RFC 6901 over a JSON Schema document (a `$ref` fragment is a pointer here)."""
    node = document
    for token in fragment.split("/")[1:] if fragment else ():
        node = node[token.replace("~1", "/").replace("~0", "~")]
    return node


def _resolved(
    schema: Any,
    base: str,
    published: dict[str, Any],
    seen: tuple[str, ...],
    in_defs: bool = False,
) -> Any:
    """`schema` inlined. A cyclic `$ref` raises, except one met inside a `$defs` member, which
    becomes a `$comment` naming it (OPT D-60): `optimization-request.schema.json`'s
    `$defs/optimize_body` refers to its own document's root, so inlining that root reaches the
    body again through its `$defs`. Only inputs that raised before take that branch, so no earlier
    snapshot moves."""
    if isinstance(schema, list):
        return [_resolved(item, base, published, seen, in_defs) for item in schema]
    if not isinstance(schema, dict):
        return schema
    members = {
        key: _resolved(value, base, published, seen, in_defs or key == "$defs")
        for key, value in schema.items()
        if key != "$ref"
    }
    if "$ref" not in schema:
        return members
    absolute = urljoin(base, schema["$ref"])
    if absolute in seen:
        if in_defs:
            return {**members, "$comment": f"recursive reference to {absolute}, not inlined"}
        raise ValueError(f"a cyclic $ref: {absolute}")
    uri, fragment = urldefrag(absolute)
    target = _resolved(
        _target(published[uri], fragment), uri, published, (*seen, absolute), in_defs
    )
    if not members:
        return target
    assert "allOf" not in members, "a $ref beside an allOf"
    return {**members, "allOf": [target]}


def _live_response(operation: Operation) -> Any:
    """The operation's response schema with every `$ref` inlined, recursively: a `$ref` alone is
    replaced by its target, one with siblings becomes `allOf: [target]` beside them."""
    if operation.response_schema is None:
        return None
    return _resolved(dict(operation.response_schema), "", _published(), ())


def _f7_response(operation: Any) -> Any:
    """`_live_response` as F7 left it (`without_x07b`, the newest link)."""
    return without_x07b(_live_response(operation))


def _wo8_response(operation: Any) -> Any:
    """`_f7_response` as F7-WO8 left it (`with_document_sha256`)."""
    return with_document_sha256(_f7_response(operation))


def resolved_response(operation: Operation) -> Any:
    """`_wo8_response` without F7-WO8's, F7-WO7b's and F7-WO7a's additions
    (`without_f7_checkpoint`, `without_f7_submit`, `without_f7_runs`), which every snapshot up to
    `SNAPSHOT_F7` predates."""
    return without_f7_runs(without_f7_submit(without_f7_checkpoint(_wo8_response(operation))))


def _digest(document: Any) -> str | None:
    return None if document is None else hashlib.sha256(canonical_json(document)).hexdigest()


# ----------------------------------------------------------------------------------- R4-G3


#: ADR 0019 Amendment 2 (approved by Frank on 2026-09-27; T07 ruling round 6, B2 item 4, gate
#: G-R6-6): `model_registry_view`'s pins and choice options gain the required member
#: `specifications`. `list_models`'s snapshot is re-taken; every other operation's stands.
SNAPSHOT_AMENDMENT_2: dict[str, str | None] = {
    "list_models": "12d8824519a37a41eafa12a88308bbafa563ccd706d226c60f3f39310b6cad85",
}
#: ADR 0019 Amendment 3, A3.2 (approved by Frank on 2026-10-08; M06 design note §4.2, gate G5):
#: `semantic_diff` gains the required member `elements`. `diff_revisions`'s snapshot is re-taken;
#: with the member removed it is the `b13d556` snapshot again.
SNAPSHOT_AMENDMENT_3: dict[str, str | None] = {
    "diff_revisions": "07f04027b7ce896a9c42e0dcd6b45ab60f518edfbd992e60aa50d707e79b473e",
    # A3.3: the new operation `list_audit`, by addition (it had no snapshot to move from).
    "list_audit": "658c9b64bf105525b15916eafa494c88bf54920d697853a3debaaddada2b9a7c",
}


#: M02 (ADR 0033-0035, design note §3.6): the operations whose resolved response embeds a schema
#: M02 widened additively (`job`, `run-result`, `solve-event`, `api-error`, `transaction-result`).
#: Re-taken; with M02's additions removed every one is its earlier snapshot again (G1 (c),
#: `tests/test_m02_schemas.py`). The `job.schema.json`-embedding ones re-taken again at WO-6,
#: where `job_result`'s `experiment` member admits null for a job ended before any attempt.
SNAPSHOT_M02: dict[str, str | None] = {
    "commit_change": "c44597cdfdff995b96c491f8b4de0e71d17c79d442519e4b8e5cbeee81a28207",
    "preview_change": "c44597cdfdff995b96c491f8b4de0e71d17c79d442519e4b8e5cbeee81a28207",
    "solve": "892799e0e9385badcd353ae38e1ec483b6510abb04983647a922d87f6a929505",
    "submit_job": "e9abdbeb0d5cdfcabb497a0961bf1472852954c148f520f51ec93d9630a704da",
    "get_job": "1d3c46e2e941994d4f946f1b8de9cd31a256b0d9306c18d298a2af70f25325c4",
    "cancel_job": "1d3c46e2e941994d4f946f1b8de9cd31a256b0d9306c18d298a2af70f25325c4",
    "list_jobs": "0ae6014c2dba7c1801b3ae33b8ce87125ecaa0005e1671214537c1dbe60d1a81",
    "list_job_events": "9e7f7152392798eec6d79c2be32ca7c90287dcce754cfb4c9d2cb5c3dab561fa",
    "wait_job": "1b119ce8f27d361d598aef22268d9c5046daa73814670687909c6f4719142ccb",
    "get_job_result": "e76fcd6c22749c16c55c2246e2542ede607bca861661c7be2ebc7d10425a07f4",
}


#: M04 (ADR 0037 D6, ADR 0019 Amendment 5): the operations whose resolved response embeds
#: `job.schema.json`, which gains the `surrogate_study` operation, its body branch, two artifact
#: kinds and `job_result`'s `surrogate_study` member. Re-taken; with M04's additions removed
#: (`tests/m04_schema_support.py`) every one is its `SNAPSHOT_M02` value again
#: (`tests/test_m04_study_job.py`). Re-taken at M04 Amendment 2 (build log E26): the body's
#: `plan_id` pattern admits `b2-it<i>`; `solve`, `list_job_events` and `get_job_result` do not
#: embed the body and stand.
SNAPSHOT_M04: dict[str, str | None] = {
    "solve": "5b57cd405a07bb31faa5dbd975099aaef6acff63369a80679b2fc38d18be245a",
    "submit_job": "122685ba5d8a10abda155f2c780ca4cbd153f30a020ccff24bec8ef3a7df49f2",
    "get_job": "495b5e39670d2e50f1afcc65f74d62d72df39cf3684caa01ba398cc074a50688",
    "cancel_job": "495b5e39670d2e50f1afcc65f74d62d72df39cf3684caa01ba398cc074a50688",
    "list_jobs": "073d671f237aa768695a443de80abd50dfafb6ec180896a0db0ee2ddb92f1aea",
    "list_job_events": "fea66b274012462bf3b573a88ade48356e41c93cbbea288f480db93e5bdbbcbf",
    "wait_job": "5fc1ef1fa2774bece09c8d401cbb986b008a33b46a628964edb83c405f2dd030",
    "get_job_result": "a4ae235fb61b8566dbc660f1f864a7c7f8ab122e4000fee0825b5f414bfa988a",
}


#: MSG-G10 (ADR 0058 D5, R-934): `RunResult` gains the required, nullable member `failure`, so
#: every response that reaches a run result moves. Taken at MSG WO-6; with MSG's additions removed
#: (`tests/msg_schema_support.py`) each is its value before MSG again
#: (`test_msg_g10_without_failure_every_response_is_its_pre_msg_snapshot`).
SNAPSHOT_MSG: dict[str, str | None] = {
    "solve": "9c4b2e9ac57f55e1b27f8fe51c8701e06c8a001c372efb2369d66e8f6b29611d",
    "submit_job": "8b41af7869075bc82b0aaae51c436524098a95adf5337cf554aa83571042218e",
    "get_job": "fa671751435bb82de48af731c8207a30fa09fe4d411d57acacbbfd69c2bf381c",
    "list_jobs": "b4e10d15c0e000e135467398e17f0162beb67a8d78cf86909df384291a38eca6",
    "wait_job": "a67fe653b2fb80f6ef2a3ca7cd73f2cbab6091656fae3b38683ff153297a23cc",
    "cancel_job": "fa671751435bb82de48af731c8207a30fa09fe4d411d57acacbbfd69c2bf381c",
    "get_job_result": "aec2e54622d8776e59d4e34134e9b5911ddeb7ccce3f29ee496ad0d3e083e526",
}
#: MSG-G10 (ADR 0058 D7): the `explain` row is new (`message_entry`). Taken at MSG WO-7; it has no
#: pre-MSG value, and `without_msg` leaves no other operation's snapshot moved by it.
SNAPSHOT_MSG_EXPLAIN: dict[str, str | None] = {
    "explain": "a4fcafe739c5fa4e6a82cc75170d6b67b915126b5329129f15a84da8a3f26127",
}
#: X02 (ADR 0070, ADR 0019 Amendment 15): the operations whose resolved response embeds
#: `job.schema.json`'s `solve_body`, which gains the optional `warm_start`. Taken at X02 WO-2 over
#: M04's responses, re-taken when `main` (MSG) was merged into `wp/X02`; with X02's additions
#: removed (`tests/x02_schema_support.py`) each is its `SNAPSHOT_MSG` (or `SNAPSHOT_M04`) value
#: again (`test_x02_without_warm_start_every_response_is_its_pre_x02_snapshot`).
SNAPSHOT_X02: dict[str, str | None] = {
    "submit_job": "c7c943e33959eb52a9444cac3590d9220c2b949e577b84390d0e4b452a1e216d",
    "get_job": "58acf056845fbc271e282b7b653c27e98341a719ef8c2b9e02ed64c60c4b2fbf",
    "cancel_job": "58acf056845fbc271e282b7b653c27e98341a719ef8c2b9e02ed64c60c4b2fbf",
    "list_jobs": "531d74323c395c369c1e312733360fa4c856045f66b4f591ff84b9d28eed350b",
    "wait_job": "aee140a905404cbc4541de59eff9fb9d3c2bb6c9e1ca5f410d60fdb28996cc5d",
    "get_job_result": "9347208b0c04ff78b686323c6f23107fd57612cf80dbe4f1bd59eeaf957e82cf",
}
#: OPT (ADR 0071, ADR 0019 Amendment 16): the operations whose resolved response embeds an enum or
#: branch OPT widened (the job operation, the request and result branches, the artifact kinds).
#: Taken at OPT WO-6, re-taken when `main` (MSG, X02) was merged into `wp/OPT`; with OPT's additions
#: removed (`tests/opt_schema_support.py`) each is its `SNAPSHOT_X02` (or earlier) value again
#: (`test_opt_without_its_additions_every_response_is_its_pre_opt_snapshot`).
SNAPSHOT_OPT: dict[str, str | None] = {
    "solve": "7e6839850000e0be81db15fcaa59b88bd367d73f5649b6e3844fc16b13ec4ada",
    "submit_job": "b1b7ebfde3cb0fdffab462dca8765513c5c14336dc20ef62bef3fa5d3092c696",
    "get_job": "d6514613a8d894e37295b4a38e7120351256fc3a9938806a7d95677f1347e36a",
    "list_jobs": "386b39be780ea2d036e0b1c060804c79e29c7bfb06ae23b22c16c9347b34dea7",
    "list_job_events": "751ec851357114a79d56275011fdbe8840e03b36e21d4a2a377fd36e2c364887",
    "wait_job": "38629f7b22454f174e3e0a13bedc9285292b63757dca93e10c41f26b638c5660",
    "cancel_job": "d6514613a8d894e37295b4a38e7120351256fc3a9938806a7d95677f1347e36a",
    "get_job_result": "9a3e82fb0d6f8f89cbd5729489ae82e6c2340e299b7d5a2e9c7ee29024063c8e",
}
#: ST G12 (ADR 0068): the `get_stream_table` row is new; its response is the `projection` `$def`,
#: so its snapshot is `get_artifact`'s, and no other snapshot moves (`st_schema_support`).
SNAPSHOT_ST: dict[str, str | None] = {
    "get_stream_table": "951b77ea0f69a0eb8f5cb7d44a9c1c570dd6d05d57b7c72de05a7a7e61208465",
}
#: X04 (ADR 0075, ADR 0019 Amendment 17; R-1010): the operations whose resolved response embeds
#: `project_summary` (`ambient_pressure`, D6.3), an explanation's numbers (`display`, D7.1–D7.2) or
#: `job_result` (`display_units`, D7.4–D7.5). Taken in X04's final work order over ST's responses;
#: with X04's additions removed (`tests/x04_schema_support.py`) each is its `SNAPSHOT_ST` (or
#: earlier) value again (`test_x04_without_its_additions_every_response_is_its_pre_x04_snapshot`).
SNAPSHOT_X04: dict[str, str | None] = {
    "get_project": "0124a532c7cf9c5d84850b609253b594346258a6ed83224c47e208e069664ff2",
    "solve": "e7f66229ba0e6c43c21226fb4db3cd8e273da6838ea95a5423603d89e50bab04",
    "submit_job": "9a6b2d2623b0c5c98cf3c6726465897834f20bd9a283bdb4797a996c87ca69d6",
    "get_job": "8d01b63a3caa3f024a5014619cd48f15552fa3a1306df93634eef687c9a4cfe5",
    "list_jobs": "c7bb7114734034dd108ecc61d10ac72c0b22d494ea4f1b87eae0f9d17efb31a0",
    "wait_job": "fd16741d814bbae321fb820832fcde74bc229a8a8908078ce3e8255071b9d681",
    "cancel_job": "8d01b63a3caa3f024a5014619cd48f15552fa3a1306df93634eef687c9a4cfe5",
    "get_job_result": "866c3ca98e8c4cdf25f6b73cc5049f9d3e28c5bd5ef8cef045fd03e69bb52364",
    "explain": "eb32f91fcb5209fcf0893734c083a4c6a357e4524557f78c537d5461a9f894c2",
}
#: F1 (ADR 0060 D11, ADR 0019 Amendment 7; R-1030): the two rows are new, each its own `$def`
#: (`capability_page`, `admission_report`). Taken at F1-WO4a; no other snapshot moves
#: (`f1_schema_support`), so every earlier test below skips these two rows.
SNAPSHOT_F1: dict[str, str | None] = {
    "list_capabilities": "d786a16f050783886196dbf3a12ccfd40c19fa59b934a3c5480dc925144bbe29",
    "check_admission": "d04b98395b96b33e94de4dd48678bd31c24ddb1cf7c42b1ca9455e27f25da43f",
}
#: F3 (ADR 0061 D13, ADR 0019 Amendment 8; R-1051): the protocol `Records`, five new rows, each
#: its own `$def`. Taken at F3-WO5b (`validate_record` re-taken at the F3 review 2 fix round, C6:
#: `900b2712…` -> `eb6a1cfa…`, the report items' `at`); no other snapshot moves
#: (`f3_schema_support`), so every earlier test below skips these five rows as it skips F1's.
SNAPSHOT_F3: dict[str, str | None] = {
    "search_records": "e52240dd9b11ea74a2e2dd6be1e622b0a889afc8ea4f02cdbf2accd9c5ebae43",
    "get_record": "4ec84cbffa730be82cf3e66eda167b8d2ca48c8dafba6345b49890d131fe409a",
    "register_record": "59785fe388c3f7a54885c7c761e1c2909aca2c649289a385d3a008219e9d4f94",
    "validate_record": "eb6a1cfac1228e68222dea0d162a130ffd885746a821d28e74c89252863b5ac0",
    "assess_rights": "75d3f1093dd2a4e564d3e77763f5e2c4487f4f29bf147a0e68be192d524364ee",
}
#: X11 (ADR 0019 Amendment 19; R-1108, R-1109): `fit_record` answers F3's
#: `record_registration_result`, so its row is `register_record`'s value; `search_records` moved by
#: the one member `origins` of each page item (X11-WO3: `e52240dd…` -> `95a2e5a1…`, which
#: `without_x11` restores exactly); no other snapshot moves (`x11_schema_support`).
SNAPSHOT_X11: dict[str, str | None] = {
    "fit_record": "59785fe388c3f7a54885c7c761e1c2909aca2c649289a385d3a008219e9d4f94",
    "search_records": "95a2e5a1906a063250231d9156390ff4e63deddf65ec49b856854488e712a02e",
}
#: F2 (ADR 0062 D1, F2-WO2b): WO1's 14 quantity kinds widen `quantity.schema.json`'s kind enum (and
#: its description), which `model_registry_view`'s `specifications` reach. `list_models`' snapshot
#: is re-taken over Amendment 2's `12d88245…`; with F2's additions removed
#: (`tests/f2_schema_support.py`) it is that value again, and no other snapshot moves
#: (`test_f2_without_its_additions_every_response_is_its_pre_f2_snapshot`).
SNAPSHOT_F2: dict[str, str | None] = {
    "list_models": "854fab3332da26b0f51e5f6cb113095238e2f8f3db52a61196e83c536de16541",
}
#: X06 (ADR 0078 D2, ADR 0019 Amendment 18; R-1073): the protocol `Branches`, three new rows
#: (`branch_page`, `branch_result`), and the six job rows whose resolved response embeds the
#: optimization report's candidate ChangeSet, which gained the optional `branch` (D2.4). Taken at
#: X06-WO2; with X06's additions removed (`tests/x06_schema_support.py`) each moved row is its
#: earlier value again (`test_x06_without_its_additions_every_response_is_its_pre_x06_snapshot`).
#: X06-WO3 (D4.5) adds the two `SolvePolicies` rows (`solve_policy_registration`,
#: `solve_policy_view`, which embeds `solve-policy.schema.json`); no earlier row moved.
#: X06-WO4 (D5.2) adds the four `Administration` rows (`get_policy` is the published
#: `project-policy.schema.json`, with its optional `administration`; `grant_result`,
#: `revoke_result`, `ambient_pressure_result`); no earlier row moved.
SNAPSHOT_X06: dict[str, str | None] = {
    "submit_job": "37062a2659f7d42d53c863f3c36e14105c6459086cafa47a3a4dc206bcaca93d",
    "get_job": "e93cc75b9fceebc21d7be6bac868709a67edbc37db9a01567a3f1f253b44bbcf",
    "list_jobs": "e3c7bb3eb7a008c21b88bcbe9736bb23c2eef6c75d9051be8f5acdf3d4ceb2ef",
    "wait_job": "ac5026bdfc49359373c504f67e846f39b25af95bfb6a350b40b0f5cb6a094100",
    "cancel_job": "e93cc75b9fceebc21d7be6bac868709a67edbc37db9a01567a3f1f253b44bbcf",
    "get_job_result": "4d1095d2016aed0f8e677f59d6ac5ff75bd6703be628819f632b221e8b1bf1e4",
    "list_branches": "b0986117381b92f6bee2e609a9afdece1fee48e7400110d8e1fd764f17f2a397",
    "create_branch": "a138701b640a4ffe3a0e9feac58ca3d9a397ffb3a4b93601fde4ddeb02e59cb7",
    "delete_branch": "a138701b640a4ffe3a0e9feac58ca3d9a397ffb3a4b93601fde4ddeb02e59cb7",
    "register_solve_policy": "4a3a5b104fcce374826c09e6c8dc66da9f28c49310308e35c76184ffdc889379",
    "get_solve_policy": "528b6090c542396444ad87474a81f91be98599d875aedd85d3cd52be7b23a6fd",
    "get_policy": "e3711772737d88f9e205fdd24efeccce97d937e7d87a211097064c7c1e24b9cd",
    "grant_capability": "0cd20320de39f482cc88e7881b844eede4f6112ab6416e7d68bac140e7aa21e0",
    "revoke_capability": "52cdce3fa0d494e325ef4e47dda796b063223ae2ea30efdec553a774073b9266",
    "set_ambient_pressure": "5b6096106719fded803e7821c938273bbcf3a01d6965d47d889656a7b0ff6678",
}
#: F8 (ADR 0067 D3, D5; ADR 0019 Amendment 12; R-1076, F8-WO1b): the replay report's reserved mode
#: `forced_replay` and its two optional members, which `reproduce` serves and the job's result
#: embeds (`get_job`, `cancel_job`, `get_job_result`), and D3's seven artifact kinds, which every
#: response listing artifacts reaches. Re-taken over each row's earlier value (`reproduce`'s at
#: `b13d556`, `list_job_events`' OPT's, `solve`'s X04's, the six job rows X06 moved X06's: those
#: six re-taken at F8-FR1, the merge of `wp/X06`); with F8's additions removed
#: (`tests/f8_schema_support.py`) each is that value again, and no other snapshot moves
#: (`test_f8_without_its_additions_every_response_is_its_pre_f8_snapshot`).
SNAPSHOT_F8: dict[str, str | None] = {
    "solve": "c16899780d90326523d603be73c78038a4c26e3a3abe77d5fa40b52a505c9ab4",
    "reproduce": "2251b1df84cf3b623f6b5e83c30c4c792d2547c779d1defad26c637bb544c822",
    "submit_job": "df78156822cffa82daa2ad98fe2af6ada5d99d494c735cbd8597069f0e89eff1",
    "get_job": "edb993723f11d956c20b8b806401b70bd8e6bbf565f4b0d8ae56e2346065c7a0",
    "list_jobs": "7360318d1e2d1ace4b6ef7686ab140c3e0c8aadb8a175d511b806368c70b0d20",
    "list_job_events": "899d4dabedede30164f742f81790c1badfbc564d3cf9c138d3807e084331ea8c",
    "wait_job": "cbe7897dc381669dcc27d74733c7c4f9f53e4d53d368ea4959176a7fe6c814ef",
    "cancel_job": "edb993723f11d956c20b8b806401b70bd8e6bbf565f4b0d8ae56e2346065c7a0",
    "get_job_result": "deab711db8fe626bd63823a8cd223a11c8e227c9e6794d9bf2678ce0bf9d09be",
}
#: F5 (ADR 0064 D3, F5-S2a; LINE07-slice I8): the third phase contract `F5-phase-contract-v3` and
#: its sentence widen `solve-policy.schema.json`'s `phase_contract`, which `get_solve_policy`'s
#: `solve_policy_view` embeds. Re-taken over X06's `528b6090…`; with F5's additions removed
#: (`tests/f5_schema_support.py`) it is that value again, and no other snapshot moves
#: (`test_f5_without_its_additions_every_response_is_its_pre_f5_snapshot`).
SNAPSHOT_F5: dict[str, str | None] = {
    "get_solve_policy": "1e1414d2c24ed2d00961b5444536e7d2bc2c87d6300bdaf47636bc908618f144",
}
#: F4 (ADR 0063 D6, R-1078): the optional member `energy_check` and the named property
#: `scales.specific_enthalpy` widen `solve-policy.schema.json`, which `get_solve_policy`'s
#: `solve_policy_view` embeds. Re-taken over F5's `1e1414d2…`; with F4's additions removed
#: (`tests/f4_schema_support.py`) it is that value again, and no other snapshot moves
#: (`test_f4_without_its_additions_every_response_is_its_pre_f4_snapshot`).
SNAPSHOT_F4: dict[str, str | None] = {
    "get_solve_policy": "3b6f1cecc6aaedaa640d53b27a49dbfe8fbfcfe9bb0c2495dbd763b4a0794bee",
}
#: F8-SL-18d (LINE07-SL-18-R ruling 1, ADR 0065 Amendment 10 part 2; R-1081): the route value
#: `v2_compiled` and its sentence widen `run-result.schema.json`'s `solve_path`, which every
#: response embedding a run result reaches (`solve`, and the job operations through the job's
#: result). Re-taken over each row's `SNAPSHOT_F8` value; with SL-18d's additions removed
#: (`tests/f8_route_schema_support.py`) each is that value again, and no other snapshot moves
#: (`test_f8_route_without_its_additions_every_response_is_its_pre_sl18d_snapshot`).
SNAPSHOT_F8_ROUTE: dict[str, str | None] = {
    "solve": "46a1a20020bf52990c368043f52288c216a3c63ef3f3e1a4d57404775609d19a",
    "submit_job": "2cae89015ca8668df2c1a1059334cfd70fbe0eda6bf28e8ed100bf266d11e193",
    "get_job": "f5980bb25c1b48f6dbe50188632373f5cf9475bf8aa75950d2761036d866e8f1",
    "list_jobs": "3a228a6fe657ceaf806a66757ab25f8d1833f606f7ed8fe5978f3a0195a3e35a",
    "wait_job": "a2f6f9ba22df760d2ff53158c6b10362fde04e7240c0866c00f48722e27cbfc7",
    "cancel_job": "f5980bb25c1b48f6dbe50188632373f5cf9475bf8aa75950d2761036d866e8f1",
    "get_job_result": "062c3e4b2eb5d12b4892e73cca6134e900d3d77d6c0f0c00e79801ce5753a1c9",
}
#: PRISMA-WO3 (ADR 0062 Amendment PRISMA-A2; registration 14.3): the three isotherm kinds and one
#: sentence widen the kind enum of `quantity.schema.json`, which `list_models`' resolved response
#: embeds (as F2's 14 kinds do). Re-taken over F2's row; with the additions removed
#: (`tests/prisma_schema_support.py`) it is that value again, and no other snapshot moves
#: (`test_prisma_without_its_additions_every_response_is_its_pre_prisma_snapshot`).
SNAPSHOT_PRISMA: dict[str, str | None] = {
    "list_models": "7e52d1e449d48dd4aea7ae34b77d016df13320b19ea63c722ce1d543cf6c3d04",
}
#: X17-WO1 (R-1101; ruling LINE07-X17-WO1-R4): R-1101's four quantity kinds and their sentence
#: widen `quantity.schema.json`'s kind enum, which `list_models`' `model_registry_view` reaches (as
#: F2's 14 did). Taken over `SNAPSHOT_F2` on `wp/X17` (`c75074f7…`) and re-taken over
#: `SNAPSHOT_PRISMA` at the merge of `main` (X17-MM); with X17's additions removed
#: (`tests/x17_schema_support.py`) it is `SNAPSHOT_PRISMA`'s value again, and no other snapshot
#: moves (`test_x17_without_its_additions_every_response_is_its_pre_x17_snapshot`).
SNAPSHOT_X17: dict[str, str | None] = {
    "list_models": "c638b956f761d6ea44fc0ed2eef38991a0d50b046085595fd21aa5801694a9f1",
}
#: F6-SATB (ADR 0064 Amendment 11): `cycle_rule`'s second value widens `solve-policy.schema.json`,
#: which `get_solve_policy`'s `solve_policy_view` embeds. Taken over `SNAPSHOT_F4`; with the value
#: removed (`tests/f6_cycle_schema_support.py`) it is that value again, and no other snapshot moves
#: (`test_f6_satb_without_its_value_every_response_is_its_pre_satb_snapshot`).
SNAPSHOT_F6_CYCLE: dict[str, str | None] = {
    "get_solve_policy": "ccbdd918817504613b24ccaa5fa0009f172883468845b5ab7c14f2fab871aeb2",
}
#: F7-WO1 (ADR 0066 D3 and Amendment 1 A-3b): four quantity kinds and their sentence
#: (`list_models`) and the registry kind `holdup_kind` (`list_capabilities`, and a replay report's
#: registry comparison in the job operations). With them removed (`tests/f7_schema_support.py`)
#: each row is its earlier value again, and no other snapshot moves
#: (`test_f7_without_its_kinds_every_response_is_its_pre_f7_snapshot`).
SNAPSHOT_F7: dict[str, str | None] = {
    "cancel_job": "f71568609c321c35f674c2c79ac6c64eda8ac35cb8586d6f40e3bf2f240b3254",
    "get_job": "f71568609c321c35f674c2c79ac6c64eda8ac35cb8586d6f40e3bf2f240b3254",
    "get_job_result": "2dccaafe1c1445901d8dd5338dc7bd6c73671c17d7204d0607ed4d4eff4de63f",
    "list_capabilities": "f233a922a355fe7d57d7f6c4973027a0274003e725d451677f429626d59d026e",
    "list_jobs": "1aa33b9eb6e41fc761c59a97f84ea31f33a462e37e5d263eabeba2e35277dcf4",
    "list_models": "7b95289f69aeef48cc22df91aaf411b6e5feca4ba54b9e34e0e35770c0df739f",
    "reproduce": "6bc51f4e39e85ed92ac277767e3c9412f4875785125607e6b1e4f51f2b6b46c5",
    "submit_job": "47eaf8062ebac27d6222b19ea5a85521174ea0a7f5780566d695c24dd18086f6",
    "wait_job": "fee7d90c4014b27c221bb12fc545dcfe05dde5b6bb80521752a4aea52742a728",
}
#: X13 (ADR 0082 D5, R-1166): the kind of a reaction rate and its sentence in `list_models`. With
#: them removed (`tests/x13_schema_support.py`) the row is `SNAPSHOT_F7`'s again, and no other
#: snapshot moves (`test_x13_without_its_kind_every_response_is_f7s_snapshot`).
SNAPSHOT_X13: dict[str, str | None] = {
    "list_models": "468066abf23b16b1d0ac442d9e04427748b0246727bbffd9196a477f1849868a",
}
#: F7-WO7a (ADR 0066 D11): the `run` operation and `run_body` (a job's request), the job result's
#: three members, and the report's four tasks and statuses (`validate` and the transactions). With
#: them removed (`tests/f7_runs_schema_support.py`) each row is its earlier value again
#: (`test_f7_runs_without_their_additions_every_response_is_its_earlier_snapshot`).
SNAPSHOT_F7_RUNS: dict[str, str | None] = {
    "cancel_job": "abf987b1937ba29d434508d05828333490648072d10214bd90aaa97200607016",
    "commit_change": "0c84052c8abd7886be45e74f11cc51abd0f094265f8dfe7a950d7ffa9591403b",
    "get_job": "abf987b1937ba29d434508d05828333490648072d10214bd90aaa97200607016",
    "get_job_result": "723759a63c6d65900fbdd77848f93d515c01158e64c2d03f6b96171507ccda84",
    "list_jobs": "014a3f879b8ea0e61bfa591eb0c795ed0acd77134216009c472b34ee9d946e22",
    "preview_change": "0c84052c8abd7886be45e74f11cc51abd0f094265f8dfe7a950d7ffa9591403b",
    "submit_job": "f4eebf4f9497fdacf768eb9f02b7d9834ab6b72e2f0650465830e5b869313325",
    "validate": "37426cd27086c697319f44ea90649b2e9b3809d5df9c56bbd14a069b480e990f",
    "wait_job": "6d071e0cd760abb01d2490ba5861da1ddb2bb3530bf139d4c978bf98cbc6d8c4",
}
#: F7-WO7b (ADR 0066 D11, D12): `submit_run` answers the `Job`, and the job's progress gains three
#: members. With them removed (`tests/f7_submit_schema_support.py`) each row is its earlier value
#: again (`test_f7_submit_without_its_additions_every_response_is_its_earlier_snapshot`).
SNAPSHOT_F7_SUBMIT: dict[str, str | None] = {
    "cancel_job": "e5a7fc40b484c91d66dddf2a6e7255db0abda3e204c9c4fccaf2cd1a3167e802",
    "get_job": "e5a7fc40b484c91d66dddf2a6e7255db0abda3e204c9c4fccaf2cd1a3167e802",
    "list_job_events": "add573b1356cedca85a8fb38aedc2f95c6e0454681f07f500fb929b842e04e32",
    "list_jobs": "c4770c598fc1a9f8c0fc3dad3c17c7ddd429c1a219209a8cd8f66c54fa9b2204",
    "submit_job": "9f9c759b581751d81c444a7eb1b25fe8feb00a522f0d7f5cb0a20f1cf6219087",
    "submit_run": "e5a7fc40b484c91d66dddf2a6e7255db0abda3e204c9c4fccaf2cd1a3167e802",
    "wait_job": "bbdb66eb9154c9a8f7cfe14cc483e9f6b91d395b8163467a7af9e7b64f3781fa",
}
#: F7-FIX-D (ADR 0066 Amendment 2, B-5): no `{sha256}` in the `documents` of a `run` body. With it
#: (`with_document_sha256`) each row is its `SNAPSHOT_F7_CHECKPOINT` value again.
SNAPSHOT_F7_DOCUMENTS: dict[str, str | None] = {
    "submit_job": "93e7bd8fd3428263f9e6e41a7fe888de0f0f49620240facc6bf71d7eb60cf760",
    "submit_run": "69bcd123cdaf530af799eda2c64344770c82b829332299a7c2c96992444c2384",
    "get_job": "69bcd123cdaf530af799eda2c64344770c82b829332299a7c2c96992444c2384",
    "list_jobs": "78ceacba84bc7edde168945c634e9af00f2d27686e4f2b5facafc7aa401b04d0",
    "wait_job": "ba55caf5828a938f165ab01772cd418052ada8d7ef5bc053d353d107e870c6de",
    "cancel_job": "69bcd123cdaf530af799eda2c64344770c82b829332299a7c2c96992444c2384",
}
#: F7-WO8 (ADR 0066 D12, D14): D12's seven artifact kinds in every reference to an artifact. Without
#: them (`tests/f7_checkpoint_schema_support.py`) each row is its earlier value again
#: (`test_f7_checkpoint_without_its_additions_every_response_is_its_earlier_snapshot`).
SNAPSHOT_F7_CHECKPOINT: dict[str, str | None] = {
    "cancel_job": "c1ab6304113998073c1db422765ed9051862f671aabb718467300e42cbca5b01",
    "get_job": "c1ab6304113998073c1db422765ed9051862f671aabb718467300e42cbca5b01",
    "get_job_result": "a3d5ac5662b1167d9300fa5f2226e71886fbde9adafc2061c9a9afc4d9da29a7",
    "list_job_events": "2657e8a1846cfeacca2d2379bcc301f4b9ce760304974e5c60285b4e7ccf7cd3",
    "list_jobs": "c967938347e8854027699d5146738ee12707f6e0b982dc3927aa6fe1f3adc627",
    "solve": "5d43b412ed7dbc509a19982791fab7609996d771c813f31bc5866d1758a6f2ed",
    "submit_job": "ff8d79488af52ae8c6d5b2993bfe280f182e5c6460fd6f786f24a955e8c32418",
    "submit_run": "c1ab6304113998073c1db422765ed9051862f671aabb718467300e42cbca5b01",
    "wait_job": "0201d3978c7bc3fd1d971cca5dd39d3682a47686857dea4aa10f95601ba7dca5",
}
#: X07b (R-1349): the optimization report's optional `environment_record`, in the seven responses
#: that embed a job. Without the member (`tests/x07b_schema_support.py`) each row is its earlier
#: value again (`test_x07b_without_the_record_every_response_is_its_snapshot_before`).
SNAPSHOT_X07B: dict[str, str | None] = {
    "submit_job": "0355a5b0f0d85f0a2ae878bb526ca1c4c3ea3de83268bab151707d6757aee85f",
    "submit_run": "059919f3d9ca9b295162573f21ecf7531e6d9933471ad8381e7be015034b0071",
    "get_job": "059919f3d9ca9b295162573f21ecf7531e6d9933471ad8381e7be015034b0071",
    "list_jobs": "12e3773e67c39f0f3b4eaca148ed1b901e9393744bf9d9dceb8dfb2bd48664b1",
    "wait_job": "2f1296349fed5fe7c5671b7bafb283e48bc4061ae223c4ebd7c479226a29c42b",
    "cancel_job": "059919f3d9ca9b295162573f21ecf7531e6d9933471ad8381e7be015034b0071",
    "get_job_result": "e6eda04985f4b070d2ede60e3c1a85cb25a6ca2fda761d5be652f07754ac9854",
}
#: The rows later than X04, each with its own snapshot (F1's, F3's, X06's, X11's and F7's; F2
#: adds no row).
#: TX-WO17 (ADR 0066 Amendment 5, E-2; R-1458): the row `get_trajectory`, `trajectory_view`.
SNAPSHOT_TX_READ: dict[str, str | None] = {
    "get_trajectory": "63d1ef07d1f5ef2280eaa8563b676ba09310d4cd03ab60a76bf5e7f24668ca72",
}
LATER_ROWS = (
    F1_OPERATIONS
    | F3_OPERATIONS
    | X06_OPERATIONS
    | X11_OPERATIONS
    | F7_SUBMIT_OPERATIONS
    | TX_READ_OPERATIONS
)
#: The rows before F7-WO7b's `submit_run`, which every earlier snapshot covers.
#: The rows before TX-WO17 (R-1458) added `get_trajectory`, and those before `submit_run`.
ROWS = {name: op for name, op in OPERATIONS.items() if name not in TX_READ_OPERATIONS}
EARLIER_ROWS = {name: op for name, op in ROWS.items() if name not in F7_SUBMIT_OPERATIONS}


def _without_specifications(schema: Any) -> Any:
    """`schema` with Amendment 2's member taken out of every pin and option: its property and its
    entry in `required`."""
    if isinstance(schema, list):
        return [_without_specifications(item) for item in schema]
    if not isinstance(schema, dict):
        return schema
    out = {key: _without_specifications(value) for key, value in schema.items()}
    properties = out.get("properties")
    if isinstance(properties, dict) and {"name", "port", "quantity"} <= set(properties):
        properties.pop("specifications", None)
        out["required"] = [member for member in out["required"] if member != "specifications"]
    return out


#: Every row as it was before F7-WO1, the later snapshot of a row last.
SNAPSHOT_BEFORE_F7: dict[str, str | None] = {
    **SNAPSHOT_AT_B13D556,
    **SNAPSHOT_AMENDMENT_2,
    **SNAPSHOT_AMENDMENT_3,
    **SNAPSHOT_M02,
    **SNAPSHOT_M04,
    **SNAPSHOT_MSG,
    **SNAPSHOT_MSG_EXPLAIN,
    **SNAPSHOT_X02,
    **SNAPSHOT_OPT,
    **SNAPSHOT_ST,
    **SNAPSHOT_X04,
    **SNAPSHOT_F1,
    **SNAPSHOT_F3,
    **SNAPSHOT_X11,
    **SNAPSHOT_F2,
    **SNAPSHOT_X06,
    **SNAPSHOT_F8,
    **SNAPSHOT_F5,
    **SNAPSHOT_F4,
    **SNAPSHOT_F8_ROUTE,
    **SNAPSHOT_PRISMA,
    **SNAPSHOT_X17,
    **SNAPSHOT_F6_CYCLE,
}


def test_r4_g3_every_resolved_response_schema_equals_the_snapshot() -> None:
    measured = {name: _digest(_live_response(op)) for name, op in OPERATIONS.items()}
    assert len(measured) == 42
    assert measured == {
        **SNAPSHOT_BEFORE_F7,
        **SNAPSHOT_F7,
        **SNAPSHOT_X13,
        **SNAPSHOT_F7_RUNS,
        **SNAPSHOT_F7_SUBMIT,
        **SNAPSHOT_F7_CHECKPOINT,
        **SNAPSHOT_F7_DOCUMENTS,
        **SNAPSHOT_X07B,
        **SNAPSHOT_TX_READ,
    }
    assert set(SNAPSHOT_TX_READ) == TX_READ_OPERATIONS
    assert set(SNAPSHOT_X07B) == X07B_MOVED_OPERATIONS
    assert set(SNAPSHOT_F7) == F7_MOVED_OPERATIONS
    assert set(SNAPSHOT_F6_CYCLE) == F6_CYCLE_MOVED_OPERATIONS
    assert set(SNAPSHOT_PRISMA) == PRISMA_MOVED_OPERATIONS
    assert set(SNAPSHOT_X17) == X17_MOVED_OPERATIONS
    assert set(SNAPSHOT_F8_ROUTE) == F8_ROUTE_MOVED_OPERATIONS
    assert set(SNAPSHOT_F4) == F4_MOVED_OPERATIONS
    assert set(SNAPSHOT_F5) == F5_MOVED_OPERATIONS
    assert X06_OPERATIONS <= set(SNAPSHOT_X06)
    assert set(SNAPSHOT_F1) == F1_OPERATIONS
    assert set(SNAPSHOT_F2) == F2_MOVED_OPERATIONS
    assert set(SNAPSHOT_F8) == F8_MOVED_OPERATIONS
    assert set(SNAPSHOT_F3) == F3_OPERATIONS
    assert set(SNAPSHOT_X11) == X11_OPERATIONS | X11_MOVED_OPERATIONS
    assert SNAPSHOT_X11["fit_record"] == SNAPSHOT_F3["register_record"]
    search = resolved_response(OPERATIONS["search_records"])
    assert _digest(without_x11(search)) == SNAPSHOT_F3["search_records"]
    assert _digest(search) == SNAPSHOT_X11["search_records"]
    assert SNAPSHOT_ST["get_stream_table"] == SNAPSHOT_AT_B13D556["get_artifact"]
    for operation in OPERATIONS.values():
        assert "$ref" not in canonical_json(resolved_response(operation)).decode("utf-8")


def test_f7_runs_without_their_additions_every_response_is_its_earlier_snapshot() -> None:
    earlier = {**SNAPSHOT_BEFORE_F7, **SNAPSHOT_F7, **SNAPSHOT_X13}
    rows = EARLIER_ROWS
    assert {name: _digest(resolved_response(op)) for name, op in rows.items()} == earlier
    live = {
        name: _digest(without_f7_submit(without_f7_checkpoint(_wo8_response(op))))
        for name, op in rows.items()
    }
    assert {name for name in live if live[name] != earlier[name]} == set(SNAPSHOT_F7_RUNS)


def test_f7_submit_without_its_additions_every_response_is_its_earlier_snapshot() -> None:
    earlier = {**SNAPSHOT_BEFORE_F7, **SNAPSHOT_F7, **SNAPSHOT_X13, **SNAPSHOT_F7_RUNS}
    live = {name: _digest(without_f7_checkpoint(_wo8_response(op))) for name, op in ROWS.items()}
    stripped = {
        n: _digest(without_f7_submit(without_f7_checkpoint(_wo8_response(op))))
        for n, op in ROWS.items()
    }
    assert stripped == {**earlier, "submit_run": earlier["get_job"]}
    assert {n for n in live if live[n] != earlier.get(n)} == set(SNAPSHOT_F7_SUBMIT)


def test_f7_checkpoint_without_its_additions_every_response_is_its_earlier_snapshot() -> None:
    earlier = {
        **SNAPSHOT_BEFORE_F7,
        **SNAPSHOT_F7,
        **SNAPSHOT_X13,
        **SNAPSHOT_F7_RUNS,
        **SNAPSHOT_F7_SUBMIT,
    }
    live = {name: _wo8_response(op) for name, op in ROWS.items()}
    assert {n: _digest(without_f7_checkpoint(row)) for n, row in live.items()} == earlier
    assert {n for n in live if _digest(live[n]) != earlier[n]} == set(SNAPSHOT_F7_CHECKPOINT)


def test_with_the_document_sha256_every_response_is_f7_checkpoints_snapshot() -> None:
    moved = {n: _digest(_wo8_response(OPERATIONS[n])) for n in SNAPSHOT_F7_DOCUMENTS}
    assert moved == {n: SNAPSHOT_F7_CHECKPOINT[n] for n in SNAPSHOT_F7_DOCUMENTS}
    live = {n: _f7_response(op) for n, op in ROWS.items()}
    assert {n for n, row in live.items() if with_document_sha256(row) != row} == set(moved)


def test_x07b_without_the_record_every_response_is_its_snapshot_before() -> None:
    """R4-G3 for X07b (R-1349): without the report's optional `environment_record`, the seven
    responses that embed a job are their snapshots before it, and the strip changes no other."""
    before = {
        **SNAPSHOT_BEFORE_F7,
        **SNAPSHOT_F7,
        **SNAPSHOT_X13,
        **SNAPSHOT_F7_RUNS,
        **SNAPSHOT_F7_SUBMIT,
        **SNAPSHOT_F7_CHECKPOINT,
        **SNAPSHOT_F7_DOCUMENTS,
    }
    assert {n: _digest(_f7_response(op)) for n, op in ROWS.items()} == before
    live = {n: _live_response(op) for n, op in ROWS.items()}
    assert {n for n, row in live.items() if without_x07b(row) != row} == set(SNAPSHOT_X07B)


def test_x06_without_its_additions_every_response_is_its_pre_x06_snapshot() -> None:
    """R4-G3 for X06 (ADR 0078 D6, R-1073): with X06's additions removed every resolved response
    of an earlier row is its snapshot before X06, and exactly the rows of `SNAPSHOT_X06` moved
    (its three new rows besides)."""
    before = {
        **SNAPSHOT_AT_B13D556,
        **SNAPSHOT_AMENDMENT_2,
        **SNAPSHOT_AMENDMENT_3,
        **SNAPSHOT_M02,
        **SNAPSHOT_M04,
        **SNAPSHOT_MSG,
        **SNAPSHOT_MSG_EXPLAIN,
        **SNAPSHOT_X02,
        **SNAPSHOT_OPT,
        **SNAPSHOT_ST,
        **SNAPSHOT_X04,
        **SNAPSHOT_F1,
        **SNAPSHOT_F3,
        **SNAPSHOT_X11,
        **SNAPSHOT_F2,  # F2 merges before X06 (R-1072/R-1073)
    }
    assert set(before) == set(EARLIER_ROWS) - X06_OPERATIONS
    moved = []
    for name, operation in EARLIER_ROWS.items():
        if name in X06_OPERATIONS:
            continue
        resolved = without_f8(
            without_f8_route(
                without_prisma(
                    without_x17(
                        without_f6_cycle(without_f7(without_x13(resolved_response(operation))))
                    )
                )
            )
        )  # F8's additions postdate X06
        assert _digest(without_x06(resolved)) == before[name], name
        if _digest(resolved) != before[name]:
            moved.append(name)
    assert sorted(moved) == sorted(set(SNAPSHOT_X06) - X06_OPERATIONS)


def test_x04_without_its_additions_every_response_is_its_pre_x04_snapshot() -> None:
    """R4-G3 for X04 (ADR 0075, R-1010): with X04's additions removed every resolved response is
    its snapshot before X04, and exactly the operations of `SNAPSHOT_X04` moved."""
    before = {
        **SNAPSHOT_AT_B13D556,
        **SNAPSHOT_AMENDMENT_2,
        **SNAPSHOT_AMENDMENT_3,
        **SNAPSHOT_M02,
        **SNAPSHOT_M04,
        **SNAPSHOT_MSG,
        **SNAPSHOT_MSG_EXPLAIN,
        **SNAPSHOT_X02,
        **SNAPSHOT_OPT,
        **SNAPSHOT_ST,
    }
    assert set(before) == set(EARLIER_ROWS) - LATER_ROWS
    moved = []
    for name, operation in EARLIER_ROWS.items():
        if name in LATER_ROWS:  # F1's (ADR 0060) and F3's (ADR 0061) rows postdate X04
            continue
        # F2's, X06's and F8's additions postdate X04
        resolved = without_f2(
            without_x06(
                without_f8(
                    without_f8_route(
                        without_prisma(
                            without_x17(
                                without_f6_cycle(
                                    without_f7(without_x13(resolved_response(operation)))
                                )
                            )
                        )
                    )
                )
            )
        )
        assert _digest(without_x04(resolved)) == before[name], name
        if _digest(resolved) != before[name]:
            moved.append(name)
    assert sorted(moved) == sorted(SNAPSHOT_X04)


def test_opt_without_its_additions_every_response_is_its_pre_opt_snapshot() -> None:
    """OPT (ADR 0071): with OPT's additions removed, every operation's resolved response is its
    snapshot before OPT, and exactly the operations of `SNAPSHOT_OPT` moved."""
    before = {
        **SNAPSHOT_AT_B13D556,
        **SNAPSHOT_AMENDMENT_2,
        **SNAPSHOT_AMENDMENT_3,
        **SNAPSHOT_M02,
        **SNAPSHOT_M04,
        **SNAPSHOT_MSG,
        **SNAPSHOT_MSG_EXPLAIN,
        **SNAPSHOT_X02,
    }
    moved = []
    for name, operation in EARLIER_ROWS.items():
        if name in ST_OPERATIONS | LATER_ROWS:  # later rows, each with its own snapshot
            continue
        # X04's (ADR 0075), F2's (ADR 0062), X06's (ADR 0078) and F8's (ADR 0067) additions
        # postdate OPT: they are taken out first, the later first.
        resolved = without_x04(
            without_f2(
                without_x06(
                    without_f8(
                        without_f8_route(
                            without_prisma(
                                without_x17(
                                    without_f6_cycle(
                                        without_f7(without_x13(resolved_response(operation)))
                                    )
                                )
                            )
                        )
                    )
                )
            )
        )
        assert _digest(without_opt(resolved)) == before[name], name
        if _digest(resolved) != before[name]:
            moved.append(name)
    assert sorted(moved) == sorted(SNAPSHOT_OPT)


def test_msg_g10_without_failure_every_response_is_its_pre_msg_snapshot() -> None:
    """MSG-G10: with `RunResult.failure` and MSG's `$defs` removed, every operation's resolved
    response is its snapshot before MSG, and exactly the operations of `SNAPSHOT_MSG` moved; the
    `explain` row (ADR 0058 D7) is the only operation MSG added."""
    before = {
        **SNAPSHOT_AT_B13D556,
        **SNAPSHOT_AMENDMENT_2,
        **SNAPSHOT_AMENDMENT_3,
        **SNAPSHOT_M02,
        **SNAPSHOT_M04,
    }
    # ST's row (ADR 0068) is later than MSG and has its own snapshot (`SNAPSHOT_ST`).
    assert set(EARLIER_ROWS) - set(before) - ST_OPERATIONS - LATER_ROWS == MSG_OPERATIONS
    assert MSG_OPERATIONS == set(SNAPSHOT_MSG_EXPLAIN)
    moved = []
    for name, operation in EARLIER_ROWS.items():
        if name in MSG_OPERATIONS | ST_OPERATIONS | LATER_ROWS:
            continue
        # X02's (ADR 0070) and OPT's (ADR 0071) additions postdate MSG: they are taken out
        # first, the later first.
        resolved = without_x02(
            without_opt(
                without_x04(
                    without_f2(
                        without_x06(
                            without_f8(
                                without_f8_route(
                                    without_prisma(
                                        without_x17(
                                            without_f6_cycle(
                                                without_f7(
                                                    without_x13(resolved_response(operation))
                                                )
                                            )
                                        )
                                    )
                                )
                            )
                        )
                    )
                )
            )
        )
        assert _digest(without_msg(resolved)) == before[name], name
        if _digest(resolved) != before[name]:
            moved.append(name)
    assert sorted(moved) == sorted(SNAPSHOT_MSG)


def test_x02_without_warm_start_every_response_is_its_pre_x02_snapshot() -> None:
    """X02 (ADR 0070): with X02's three optional members removed, every operation's resolved
    response is its snapshot before X02 (after MSG), and exactly the operations of `SNAPSHOT_X02`
    moved."""
    before = {
        **SNAPSHOT_AT_B13D556,
        **SNAPSHOT_AMENDMENT_2,
        **SNAPSHOT_AMENDMENT_3,
        **SNAPSHOT_M02,
        **SNAPSHOT_M04,
        **SNAPSHOT_MSG,
        **SNAPSHOT_MSG_EXPLAIN,
    }
    moved = []
    for name, operation in EARLIER_ROWS.items():
        if name in ST_OPERATIONS | LATER_ROWS:  # later rows, each with its own snapshot
            continue
        # OPT's (ADR 0071), X04's (ADR 0075), F2's (ADR 0062), X06's (ADR 0078) and F8's (ADR
        # 0067) additions postdate X02: they are taken out first, the later first.
        resolved = without_opt(
            without_x04(
                without_f2(
                    without_x06(
                        without_f8(
                            without_f8_route(
                                without_prisma(
                                    without_x17(
                                        without_f6_cycle(
                                            without_f7(without_x13(resolved_response(operation)))
                                        )
                                    )
                                )
                            )
                        )
                    )
                )
            )
        )
        assert _digest(without_x02(resolved)) == before[name], name
        if _digest(resolved) != before[name]:
            moved.append(name)
    assert sorted(moved) == sorted(SNAPSHOT_X02)


def test_f8_without_its_additions_every_response_is_its_pre_f8_snapshot() -> None:
    """R4-G3 for F8 (ADR 0067 D3, D5; R-1076): with F8's replay-report members, reserved mode and
    artifact kinds removed, every resolved response is its snapshot before F8 (F2's and X06's
    included),
    exactly the operations of `SNAPSHOT_F8` moved, and the two members are optional."""
    before = {
        **SNAPSHOT_AT_B13D556,
        **SNAPSHOT_AMENDMENT_2,
        **SNAPSHOT_AMENDMENT_3,
        **SNAPSHOT_M02,
        **SNAPSHOT_M04,
        **SNAPSHOT_MSG,
        **SNAPSHOT_MSG_EXPLAIN,
        **SNAPSHOT_X02,
        **SNAPSHOT_OPT,
        **SNAPSHOT_ST,
        **SNAPSHOT_X04,
        **SNAPSHOT_F1,
        **SNAPSHOT_F3,
        **SNAPSHOT_X11,
        **SNAPSHOT_F2,
        **SNAPSHOT_X06,  # F2 and X06 merge before F8 (R-1072/R-1073; F8-FR1)
    }
    assert set(before) == set(EARLIER_ROWS)  # F8 adds no operation
    moved = []
    for name, operation in EARLIER_ROWS.items():
        # F5 (F5-S2a) moved `get_solve_policy` after F8: its additions are taken out first.
        resolved = without_f5(
            without_f4(
                without_f8_route(
                    without_prisma(
                        without_x17(
                            without_f6_cycle(without_f7(without_x13(resolved_response(operation))))
                        )
                    )
                )
            )
        )
        assert _digest(without_f8(resolved)) == before[name], name
        if _digest(resolved) != before[name]:
            moved.append(name)
    assert sorted(moved) == sorted(SNAPSHOT_F8)
    report = resolved_response(OPERATIONS["reproduce"])
    assert report["properties"]["mode"]["enum"][-1] == "forced_replay"
    assert set(F8_REPORT_MEMBERS) <= set(report["properties"])
    assert not set(F8_REPORT_MEMBERS) & set(report["required"])


def test_f5_without_its_additions_every_response_is_its_pre_f5_snapshot() -> None:
    """R4-G3 for F5 (ADR 0064 D3, F5-S2a): with F5's contract value and its sentence removed,
    every resolved response is its snapshot before F5 (F8's included), exactly the operations of
    `SNAPSHOT_F5` moved, and in `get_solve_policy` exactly the `phase_contract` enum changed, by
    exactly the one value at its end."""
    before = {
        **SNAPSHOT_AT_B13D556,
        **SNAPSHOT_AMENDMENT_2,
        **SNAPSHOT_AMENDMENT_3,
        **SNAPSHOT_M02,
        **SNAPSHOT_M04,
        **SNAPSHOT_MSG,
        **SNAPSHOT_MSG_EXPLAIN,
        **SNAPSHOT_X02,
        **SNAPSHOT_OPT,
        **SNAPSHOT_ST,
        **SNAPSHOT_X04,
        **SNAPSHOT_F1,
        **SNAPSHOT_F3,
        **SNAPSHOT_X11,
        **SNAPSHOT_F2,
        **SNAPSHOT_X06,
        **SNAPSHOT_F8,
    }
    assert set(before) == set(EARLIER_ROWS)  # F5 adds no operation
    moved = []
    for name, operation in EARLIER_ROWS.items():
        resolved = without_f4(
            without_f8_route(
                without_prisma(
                    without_x17(
                        without_f6_cycle(without_f7(without_x13(resolved_response(operation))))
                    )
                )
            )
        )  # F4's additions postdate F5
        assert _digest(without_f5(resolved)) == before[name], name
        if _digest(resolved) != before[name]:
            moved.append(name)
    assert sorted(moved) == sorted(SNAPSHOT_F5)
    enums = [
        node["enum"]
        for node in _nodes(resolved_response(OPERATIONS["get_solve_policy"]))
        if isinstance(node, dict) and F5_CONTRACT in node.get("enum", [])
    ]
    assert enums == [["T03-phase-contract-v1", "T05b-phase-contract-v2", F5_CONTRACT]]


def test_f4_without_its_additions_every_response_is_its_pre_f4_snapshot() -> None:
    """R4-G3 for F4 (ADR 0063 D6, R-1078): with `energy_check` and `scales.specific_enthalpy`
    removed, every resolved response is its snapshot before F4 (F5's included), exactly the
    operations of `SNAPSHOT_F4` moved, and in `get_solve_policy` the policy's properties gained
    exactly `energy_check` and its `scales` exactly `specific_enthalpy`."""
    before = {
        **SNAPSHOT_AT_B13D556,
        **SNAPSHOT_AMENDMENT_2,
        **SNAPSHOT_AMENDMENT_3,
        **SNAPSHOT_M02,
        **SNAPSHOT_M04,
        **SNAPSHOT_MSG,
        **SNAPSHOT_MSG_EXPLAIN,
        **SNAPSHOT_X02,
        **SNAPSHOT_OPT,
        **SNAPSHOT_ST,
        **SNAPSHOT_X04,
        **SNAPSHOT_F1,
        **SNAPSHOT_F3,
        **SNAPSHOT_X11,
        **SNAPSHOT_F2,
        **SNAPSHOT_X06,
        **SNAPSHOT_F8,
        **SNAPSHOT_F5,
    }
    assert set(before) == set(EARLIER_ROWS)  # F4 adds no operation
    moved = []
    for name, operation in EARLIER_ROWS.items():
        resolved = without_f8_route(
            without_prisma(
                without_x17(without_f6_cycle(without_f7(without_x13(resolved_response(operation)))))
            )
        )
        assert _digest(without_f4(resolved)) == before[name], name
        if _digest(resolved) != before[name]:
            moved.append(name)
    assert sorted(moved) == sorted(SNAPSHOT_F4)
    policies = [
        node
        for node in _nodes(resolved_response(OPERATIONS["get_solve_policy"]))
        if isinstance(node, dict) and "energy_check" in node.get("properties", {})
    ]
    assert len(policies) == 1
    assert list(policies[0]["properties"]["scales"]["properties"]) == ["specific_enthalpy"]


def test_f8_route_without_its_additions_every_response_is_its_pre_sl18d_snapshot() -> None:
    """R4-G3 for F8-SL-18d (R-1081): with the route value `v2_compiled` and its sentence removed,
    every resolved response is its snapshot before SL-18d (F4's included), exactly the operations
    of `SNAPSHOT_F8_ROUTE` moved, and every moved `solve_path` enum gained exactly the one value at
    its end."""
    before = {
        **SNAPSHOT_AT_B13D556,
        **SNAPSHOT_AMENDMENT_2,
        **SNAPSHOT_AMENDMENT_3,
        **SNAPSHOT_M02,
        **SNAPSHOT_M04,
        **SNAPSHOT_MSG,
        **SNAPSHOT_MSG_EXPLAIN,
        **SNAPSHOT_X02,
        **SNAPSHOT_OPT,
        **SNAPSHOT_ST,
        **SNAPSHOT_X04,
        **SNAPSHOT_F1,
        **SNAPSHOT_F3,
        **SNAPSHOT_X11,
        **SNAPSHOT_F2,
        **SNAPSHOT_X06,
        **SNAPSHOT_F8,
        **SNAPSHOT_F5,
        **SNAPSHOT_F4,
    }
    assert set(before) == set(EARLIER_ROWS)  # SL-18d adds no operation
    moved = []
    for name, operation in EARLIER_ROWS.items():
        resolved = without_prisma(
            without_x17(without_f6_cycle(without_f7(without_x13(resolved_response(operation)))))
        )  # postdate SL-18d
        assert _digest(without_f8_route(resolved)) == before[name], name
        if _digest(resolved) != before[name]:
            moved.append(name)
            enums = [
                node["enum"]
                for node in _nodes(resolved)
                if isinstance(node, dict) and "v2_compiled" in node.get("enum", [])
            ]
            assert enums and all(
                enum == ["revision_eo", "legacy_eo", "revision_coupled", "v2_compiled"]
                for enum in enums
            ), name
    assert sorted(moved) == sorted(SNAPSHOT_F8_ROUTE)


def test_prisma_without_its_additions_every_response_is_its_pre_prisma_snapshot() -> None:
    """R4-G3 for PRISMA-WO3 (ADR 0062 Amendment PRISMA-A2): with the three isotherm kinds and
    their sentence removed, every resolved response (X17's additions taken out first) is its
    snapshot before PRISMA (SL-18d's and X11's included), exactly the operations of
    `SNAPSHOT_PRISMA` moved, and in `list_models` every kind enum that moved gained exactly the
    three kinds at its end."""
    before = {
        **SNAPSHOT_AT_B13D556,
        **SNAPSHOT_AMENDMENT_2,
        **SNAPSHOT_AMENDMENT_3,
        **SNAPSHOT_M02,
        **SNAPSHOT_M04,
        **SNAPSHOT_MSG,
        **SNAPSHOT_MSG_EXPLAIN,
        **SNAPSHOT_X02,
        **SNAPSHOT_OPT,
        **SNAPSHOT_ST,
        **SNAPSHOT_X04,
        **SNAPSHOT_F1,
        **SNAPSHOT_F3,
        **SNAPSHOT_X11,
        **SNAPSHOT_F2,
        **SNAPSHOT_X06,
        **SNAPSHOT_F8,
        **SNAPSHOT_F5,
        **SNAPSHOT_F4,
        **SNAPSHOT_F8_ROUTE,
    }
    assert set(before) == set(EARLIER_ROWS)  # PRISMA adds no operation
    moved = []
    for name, operation in EARLIER_ROWS.items():
        resolved = without_x17(
            without_f6_cycle(without_f7(without_x13(resolved_response(operation))))
        )  # X17's c_20 postdates PRISMA
        assert _digest(without_prisma(resolved)) == before[name], name
        if _digest(resolved) != before[name]:
            moved.append(name)
            enums = [
                node["enum"]
                for node in _nodes(resolved)
                if isinstance(node, dict) and PRISMA_KINDS[0] in node.get("enum", [])
            ]
            assert enums and all(
                tuple(enum[-len(PRISMA_KINDS) :]) == PRISMA_KINDS and "number_flow" in enum
                for enum in enums
            ), name
    assert sorted(moved) == sorted(SNAPSHOT_PRISMA)


def test_x17_without_its_additions_every_response_is_its_pre_x17_snapshot() -> None:
    """R4-G3 for X17-WO1 (R-1101): with R-1101's four kinds and their sentence removed, every
    resolved response is its snapshot before X17 (SL-18d's, X11's and PrISMa's included), exactly
    the operations of `SNAPSHOT_X17` moved, and in `list_models` exactly the two kind enums
    changed, each by exactly X17's four kinds after PrISMa's three."""
    before = {
        **SNAPSHOT_AT_B13D556,
        **SNAPSHOT_AMENDMENT_2,
        **SNAPSHOT_AMENDMENT_3,
        **SNAPSHOT_M02,
        **SNAPSHOT_M04,
        **SNAPSHOT_MSG,
        **SNAPSHOT_MSG_EXPLAIN,
        **SNAPSHOT_X02,
        **SNAPSHOT_OPT,
        **SNAPSHOT_ST,
        **SNAPSHOT_X04,
        **SNAPSHOT_F1,
        **SNAPSHOT_F3,
        **SNAPSHOT_X11,
        **SNAPSHOT_F2,
        **SNAPSHOT_X06,
        **SNAPSHOT_F8,
        **SNAPSHOT_F5,
        **SNAPSHOT_F4,
        **SNAPSHOT_F8_ROUTE,
        **SNAPSHOT_PRISMA,
    }
    assert set(before) == set(EARLIER_ROWS)  # X17 adds no operation
    moved = []
    for name, operation in EARLIER_ROWS.items():
        # F6-SATB's c_21 and F7's c_22 postdate X17.
        resolved = without_f6_cycle(without_f7(without_x13(resolved_response(operation))))
        assert _digest(without_x17(resolved)) == before[name], name
        if _digest(resolved) != before[name]:
            moved.append(name)
    assert sorted(moved) == sorted(SNAPSHOT_X17)
    resolved = without_f7(without_x13(resolved_response(OPERATIONS["list_models"])))
    enums = _kind_enums(resolved)
    stripped = _kind_enums(without_x17(resolved))
    assert len(enums) == 2 and sorted(stripped) == sorted(enums)
    for path, enum in enums.items():
        assert enum == [*stripped[path], *X17_KINDS]
        assert tuple(stripped[path][-len(PRISMA_KINDS) :]) == PRISMA_KINDS


def test_f6_satb_without_its_value_every_response_is_its_pre_satb_snapshot() -> None:
    """R4-G3 for F6-SATB (ADR 0064 Amendment 11): `get_solve_policy`'s response with `cycle_rule`
    the one constant again is `SNAPSHOT_F4`'s, and the strip changes no other response, so with
    `test_r4_g3_every_resolved_response_schema_equals_the_snapshot` no other row moved."""
    moved = {}
    for name, operation in EARLIER_ROWS.items():
        resolved = without_f7(
            without_x13(resolved_response(operation))
        )  # F7's c_22 postdates F6-SATB
        stripped = without_f6_cycle(resolved)
        if stripped != resolved:
            moved[name] = _digest(stripped)
    assert moved == {name: SNAPSHOT_F4[name] for name in SNAPSHOT_F6_CYCLE}


def test_f7_without_its_kinds_every_response_is_its_pre_f7_snapshot() -> None:
    """R4-G3 for F7-WO1 (ADR 0066 D3 and Amendment 1 A-3b): with the four quantity kinds, their
    sentence and `holdup_kind` removed, every resolved response is its snapshot before F7."""
    stripped = {
        name: _digest(without_f7(without_x13(resolved_response(op))))
        for name, op in EARLIER_ROWS.items()
    }
    assert stripped == SNAPSHOT_BEFORE_F7


def test_x13_without_its_kind_every_response_is_f7s_snapshot() -> None:
    """R4-G3 for X13 (ADR 0082 D5): with the kind and its sentence removed, every resolved response
    is its snapshot at F7."""
    stripped = {
        name: _digest(without_x13(resolved_response(op))) for name, op in EARLIER_ROWS.items()
    }
    assert stripped == {**SNAPSHOT_BEFORE_F7, **SNAPSHOT_F7}


def _nodes(node: Any) -> Any:
    """Every dict and list in `node`, depth first."""
    yield node
    children = node.values() if isinstance(node, dict) else node if isinstance(node, list) else ()
    for child in children:
        yield from _nodes(child)


def test_f2_without_its_additions_every_response_is_its_pre_f2_snapshot() -> None:
    """R4-G3 for F2 (ADR 0062 D1): with F2's 14 kinds and their sentence removed, every resolved
    response is its snapshot before F2 (F3's rows included), exactly the operations of
    `SNAPSHOT_F2` moved, and in `list_models` exactly the two kind enums changed, each by exactly
    F2's 14 kinds."""
    before = {
        **SNAPSHOT_AT_B13D556,
        **SNAPSHOT_AMENDMENT_2,
        **SNAPSHOT_AMENDMENT_3,
        **SNAPSHOT_M02,
        **SNAPSHOT_M04,
        **SNAPSHOT_MSG,
        **SNAPSHOT_MSG_EXPLAIN,
        **SNAPSHOT_X02,
        **SNAPSHOT_OPT,
        **SNAPSHOT_ST,
        **SNAPSHOT_X04,
        **SNAPSHOT_F1,
        **SNAPSHOT_F3,
        **SNAPSHOT_X11,
    }
    # F2 adds no operation; X06's rows postdate F2 (R-1072/R-1073), each with its own snapshot.
    assert set(before) == set(EARLIER_ROWS) - X06_OPERATIONS
    moved = []
    for name, operation in EARLIER_ROWS.items():
        if name in X06_OPERATIONS:
            continue
        # X06's and F8's additions postdate F2
        resolved = without_x06(
            without_f8(
                without_f8_route(
                    without_prisma(
                        without_x17(
                            without_f6_cycle(without_f7(without_x13(resolved_response(operation))))
                        )
                    )
                )
            )
        )
        assert _digest(without_f2(resolved)) == before[name], name
        if _digest(resolved) != before[name]:
            moved.append(name)
    assert sorted(moved) == sorted(SNAPSHOT_F2)
    resolved = without_prisma(
        without_x17(without_f7(without_x13(resolved_response(OPERATIONS["list_models"]))))
    )
    enums = _kind_enums(resolved)
    assert sorted(enums) == [
        "/properties/models/items/properties/choices/items/properties/options/items/properties"
        "/specifications/items/properties/kind",
        "/properties/models/items/properties/pins/items/properties/specifications/items"
        "/properties/kind",
    ]
    stripped = _kind_enums(without_f2(resolved))
    assert sorted(stripped) == sorted(enums)
    for path, enum in enums.items():
        assert enum[: len(stripped[path])] == stripped[path]
        assert tuple(enum[len(stripped[path]) :]) == F2_KINDS


def _kind_enums(node: Any, path: str = "") -> dict[str, list[Any]]:
    """Every enum of `node` that holds `molar_volume` (the quantity kind enum), by JSON path."""
    found: dict[str, list[Any]] = {}
    if isinstance(node, list):
        for index, item in enumerate(node):
            found |= _kind_enums(item, f"{path}/{index}")
    elif isinstance(node, dict):
        enum = node.get("enum")
        if isinstance(enum, list) and "molar_volume" in enum:
            found[path] = enum
        for key, value in node.items():
            found |= _kind_enums(value, f"{path}/{key}")
    return found


def test_g_r6_6_list_models_moved_only_by_the_approved_additive_member() -> None:
    """R4-G3 differs only in `model_registry_view`, and only by `specifications`: with that member
    removed from its pins and options, `list_models`'s resolved schema is the `b13d556`
    snapshot again, and no other `$def` of the file moved."""
    resolved = resolved_response(OPERATIONS["list_models"])
    assert _digest(resolved) != SNAPSHOT_AT_B13D556["list_models"]
    assert _digest(_without_specifications(resolved)) == SNAPSHOT_AT_B13D556["list_models"]
    # M02's additive members are taken out first (G1 (c)); they are M02's, not Amendment 2's.
    moved = [
        name
        for name in SNAPSHOT_AT_B13D556
        if _digest(
            without_m02(
                without_m04(
                    without_msg(
                        without_x02(
                            without_opt(
                                without_x04(
                                    without_x06(
                                        without_f8(
                                            without_f8_route(
                                                without_prisma(
                                                    without_x17(
                                                        without_f7(
                                                            without_x13(
                                                                resolved_response(OPERATIONS[name])
                                                            )
                                                        )
                                                    )
                                                )
                                            )
                                        )
                                    )
                                )
                            )
                        )
                    )
                )
            )
        )
        != SNAPSHOT_AT_B13D556[name]
    ]
    # `list_audit` is ADR 0019 Amendment 3's row, `explain` ADR 0058 D7's, `get_stream_table`
    # ADR 0068's, `list_capabilities` and `check_admission` ADR 0060 D11's, Records' five ADR
    # 0061 D13's.
    assert sorted(set(OPERATIONS) - set(SNAPSHOT_AT_B13D556)) == sorted(
        ["check_admission", "explain", "get_stream_table", "list_audit", "list_capabilities"]
        + sorted(F3_OPERATIONS)
        + sorted(X06_OPERATIONS)
        + sorted(X11_OPERATIONS)
        + sorted(F7_SUBMIT_OPERATIONS)
        + sorted(TX_READ_OPERATIONS)
    )
    # ADR 0019 Amendment 3 (A3.2) moves `diff_revisions` too; its own test below.
    assert moved == ["list_models", "diff_revisions"]


def test_g5_diff_revisions_moved_only_by_the_approved_additive_member() -> None:
    """ADR 0019 Amendment 3, A3.2: with `elements` removed from `semantic_diff`'s properties and
    `required`, `diff_revisions`'s resolved schema is the `b13d556` snapshot again."""
    resolved = resolved_response(OPERATIONS["diff_revisions"])
    assert _digest(resolved) == SNAPSHOT_AMENDMENT_3["diff_revisions"]
    assert resolved["required"] == ["added", "changed", "elements", "removed"]
    without = {
        **resolved,
        "required": [member for member in resolved["required"] if member != "elements"],
        "properties": {
            key: value for key, value in resolved["properties"].items() if key != "elements"
        },
    }
    assert _digest(without) == SNAPSHOT_AT_B13D556["diff_revisions"]


def test_g_r6_6_every_pin_lists_its_pin_encodings() -> None:
    """The response validates against the amended schema, and each pin's and each option's
    `specifications` is its `pin_encodings`."""
    from openflowsheet.application.local import LocalApplication
    from openflowsheet.application.model_signatures import MODEL_SIGNATURES, pin_encodings

    with tempfile.TemporaryDirectory() as scratch:
        with LocalApplication.create(Path(scratch) / "p", project_id="g-r6-6") as application:
            view = application.list_models().as_document()
    assert schema_errors(f"{SCHEMA}#/$defs/model_registry_view", view) == []
    checked = {"syn001.": 0, "c1.": 0}
    for model in view["models"]:
        if model["model_id"].startswith("thermal."):
            # S11 I1b (the C6-2 precedent): the `thermal.*` entries are checked by
            # `test_s11_thermal_binding`, so this test's base keys stand.
            continue
        signature = MODEL_SIGNATURES[model["model_id"]]
        options = [o for c in signature.choices for o in c.options]
        listed = [*model["pins"], *(o for c in model["choices"] for o in c["options"])]
        for entry, pin in zip(listed, (*signature.pins, *options), strict=True):
            assert entry["name"] == pin.name
            expected = [e.as_document() for e in pin_encodings(signature, pin)]
            assert entry["specifications"] == expected
            checked[model["model_id"].split(".", 1)[0] + "."] += 1
    # SYN-001's 16 as before; M02's join (R-280) adds the C1 feed's 3, heater's 1, flash's 4.
    assert checked == {"syn001.": 16, "c1.": 8}


def test_the_schema_is_draft_2020_12_with_an_id_and_a_description() -> None:
    document = load_json(SCHEMA_DIR / SCHEMA)
    Draft202012Validator.check_schema(document)
    assert document["$id"] == SCHEMA_BASE + SCHEMA
    assert len(document["description"]) > 80


def test_one_def_per_unpublished_shape_and_each_operation_refs_it() -> None:
    assert set(load_json(SCHEMA_DIR / SCHEMA)["$defs"]) == DEFS
    for name, operation in OPERATIONS.items():
        expected = DEF_OF_OPERATION.get(name)
        if expected is not None:
            assert operation.response_schema == {
                "$ref": f"{SCHEMA_BASE}{SCHEMA}#/$defs/{expected}"
            }, name
        elif operation.response_schema is not None:
            # Every other response is a published schema of its own, referenced whole.
            (reference,) = operation.response_schema.values()
            assert list(operation.response_schema) == ["$ref"], name
            assert SCHEMA not in reference, name


def _valid(name: str) -> list[Path]:
    return sorted((FIXTURES / name / "valid").glob("*.json"))


def _invalid(name: str) -> list[Path]:
    return sorted((FIXTURES / name / "invalid").glob("*.json"))


@pytest.mark.parametrize("name", sorted(DEFS))
def test_r4_g3_every_def_has_a_valid_and_an_invalid_fixture(name: str) -> None:
    reference = f"{SCHEMA}#/$defs/{name}"
    assert _valid(name) and _invalid(name), name
    for path in _valid(name):
        assert schema_errors(reference, load_json(path)) == [], path
    for path in _invalid(name):
        fixture = load_json(path)
        assert set(fixture) == {"expect_error", "document"}, path
        errors = schema_errors(reference, fixture["document"])
        assert any(fixture["expect_error"] in error for error in errors), (path, errors)


def test_the_fixtures_are_what_real_responses_emit_today(monkeypatch: pytest.MonkeyPatch) -> None:
    """R-015: regenerated from real responses, the fixtures are equal with the members that differ
    between generations masked (timestamps, output digests and sizes, the git commit)."""
    # `_pin_threads` sets the pins for the rest of the process: set them here, undone at teardown.
    for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
        monkeypatch.setenv(name, os.environ.get(name, "1"))
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    from t07_schema_fixtures import application_results_documents, stable

    emitted = application_results_documents()
    committed = sorted(
        path.relative_to(FIXTURES.parent).as_posix() for path in FIXTURES.rglob("*.json")
    )
    assert sorted(emitted) == committed
    for name, document in emitted.items():
        assert stable(document) == stable(load_json(FIXTURES.parent / name)), name


# ----------------------------------------------------------------------------------- R4-G4


def test_r4_g4_the_frozen_list_and_the_adr_carry_the_schema() -> None:
    frozen = (REPO_ROOT / "docs" / "interfaces-frozen.md").read_text("utf-8")
    section = frozen.split("## 2.", 1)[1].split("## 3.", 1)[0]
    assert f"schemas/{SCHEMA}" in section
    adr = (REPO_ROOT / "docs" / "adr" / "0019-application-contract-v1.md").read_text("utf-8")
    assert "## Amendment 1" in adr and SCHEMA in adr
