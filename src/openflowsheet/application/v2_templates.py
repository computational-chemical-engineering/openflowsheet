"""Template instances at bind time (ADR 0065 D13): the project's revisions as the template store.

A template is a v2 revision of the same project, named by its `content_hash`. `stored_revision`
reads one from the project store; `jobs.runner.record_stack` hands it to every reader of the record
stack (`StoreStack.revisions`), so admission, the run and a reproduce's rerun read templates where
they read records. `flattened` is the revision those three compile
(`units_v2.templates.flatten`); it is derived and never stored: the record, the bundle's
`revision.json` and the certificate name the authored revision.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

from openflowsheet.application.revisions import content_hash
from openflowsheet.units_v2.templates import flatten

if TYPE_CHECKING:
    from openflowsheet.application.store import ProjectStore
    from openflowsheet.records.stack import StoreStack
    from openflowsheet.revision_v2 import RevisionV2

__all__ = ["flattened", "stored_revision"]


def stored_revision(store: ProjectStore, sha: str) -> Mapping[str, Any] | None:
    """The document of the project's first committed v2 revision whose `content_hash` is `sha`,
    recomputed from its bytes, or `None`."""
    with store.reading() as connection:
        row = connection.execute(
            "SELECT revision_id FROM revisions WHERE content_sha256 = ? ORDER BY ordinal", (sha,)
        ).fetchone()
        found = None if row is None else store.get_revision(connection, row[0])
    if found is None or found.document.get("schema_version") != 2 or found.content_hash != sha:
        return None
    return found.document


def flattened(
    revision: RevisionV2, stack: StoreStack | None
) -> tuple[RevisionV2, tuple[tuple[str, str], ...]]:
    """`revision` with its template instances flattened from `stack`'s revisions, and its
    `template` structure sources; `revision` itself and `()` when it has none. Raises
    `units_v2.templates.TemplateRefusedError`; without revisions to read every template is
    `template_unavailable`."""
    from openflowsheet.revision_v2 import RevisionV2

    if not any("template" in instance for instance in revision.document["instances"]):
        return revision, ()
    read = None if stack is None else stack.revisions
    found = flatten(
        revision.document,
        (lambda _: None) if read is None else read,
        content_hash(revision.document),
    )
    return RevisionV2(dict(found.document)), found.sources
