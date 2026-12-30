"""The scenario in a `submit_run` request (ADR 0066 Amendment 3, C-1; TX-design 14.1).

`documents.dynamic_scenario` is `{artifact_id}` or `{document}`, the scenario itself. `given` judges
a document against its schema and puts the artifact id that it will have in its place, before the
job request is made: the job, its hash, the worker and a resume see the id only, and the same
document is the same request in either form. `register` stores it, once a new job was admitted: a
job-less artifact row (the form of a registered policy, ADR 0078 D4.4) with the id
`dynamic-scenario:<its document_sha256>` and the canonical bytes in `run-documents/<sha256>.json`.
The id names the content, so a document that is there already is the same one.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Final

from openflowsheet.application.errors import api_error
from openflowsheet.application.store import ProjectStore, atomic_write_bytes
from openflowsheet.application.store_records import ArtifactRow
from openflowsheet.application.v2_scenario import DynamicRefusedError, time_refusals
from openflowsheet.canonical import canonical_json
from openflowsheet.dynamic.schema_findings import judged
from openflowsheet.schema_check import DocumentSchemaError

__all__ = ["given", "register"]

ROLE: Final = "dynamic_scenario"
SCHEMA: Final = "dynamic-scenario.schema.json"
KIND: Final = "dynamic_scenario"
ARTIFACT_PREFIX: Final = "dynamic-scenario:"
#: The directory under the project's files root that holds the documents.
DOCUMENT_DIR: Final = "run-documents"
#: Where the document stands in the request.
_WITHIN: Final = f"/documents/{ROLE}/document"


def given(request: Mapping[str, Any]) -> tuple[Mapping[str, Any], tuple[ArtifactRow, bytes] | None]:
    """`request` with the reference in the document's place, and the row and the bytes to store;
    any other request as it is, for `run_body`'s schema to judge, and `None`. Raises
    `DocumentSchemaError`, its pointer one into the request, and `invalid_request` for a rule on
    the times that needs no revision (`v2_scenario.time_refusals`)."""
    documents = request.get("documents")
    documents = documents if isinstance(documents, Mapping) else {}
    named = documents.get(ROLE)
    if not isinstance(named, Mapping) or named.keys() != {"document"}:
        return request, None
    try:
        judged(SCHEMA, named["document"])
    except DocumentSchemaError as error:
        raise DocumentSchemaError(error.schema, _WITHIN + error.pointer, error.message) from None
    broken = time_refusals(named["document"])
    if broken:
        coded, pointer = broken[0].coded, _WITHIN + broken[0].pointer
        shown: dict[str, Any] = {**coded.params, "code": coded.code, "pointer": pointer}
        raise api_error("invalid_request", str(DynamicRefusedError(broken)), **shown)
    data = canonical_json(named["document"])
    sha256 = hashlib.sha256(data).hexdigest()
    row = ArtifactRow(
        artifact_id=ARTIFACT_PREFIX + sha256,
        job_id=None,
        kind=KIND,
        name=f"{sha256}.json",
        sha256=sha256,
        size_bytes=len(data),
        relpath=f"{DOCUMENT_DIR}/{sha256}.json",
    )
    reference = {"artifact_id": row.artifact_id}
    return {**request, "documents": {**documents, ROLE: reference}}, (row, data)


def register(store: ProjectStore, files_root: Path, row: ArtifactRow, data: bytes) -> None:
    """Store the document of `given`: the file first, then its row unless the id has one."""
    path = files_root / row.relpath
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_bytes(path, data)
    with store.writing() as connection:
        if store.artifact_in(connection, row.artifact_id) is None:
            store.register_artifacts(connection, [row])
