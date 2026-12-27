"""LINE07 F6-PUB: a revision v2 through the public contract (`LocalApplication`): commit,
`validate`, `solve`, the bundle's artifacts, `reproduce`. Nothing here calls `run_v2_compiled`."""

from __future__ import annotations

import itertools
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from f8_bundle_v2_support import gate

from openflowsheet.application.local import LocalApplication
from openflowsheet.application.policy_types import ReplayPolicy
from openflowsheet.application.transaction_types import Change, Edit
from openflowsheet.run.bundle import read_artifact

_NAMES = itertools.count()


def commit(app: LocalApplication, document: Mapping[str, Any]) -> str:
    """`document`'s members as a new revision at the project's head."""
    name = f"r{next(_NAMES)}"
    members = {k: v for k, v in document.items() if k not in ("revision_id", "parent_revision")}
    with app.store.reading() as connection:
        head = app.store.head(connection)
    edits = tuple(Edit("set", (key,), value) for key, value in members.items())
    committed = app.commit_change(Change(edits=edits, new_revision_id=name), head, name)
    assert committed.status == "committed", committed
    return name


def refusals(app: LocalApplication, revision_id: str) -> set[str]:
    """`<code>(<param values>)` of every failed check of the public `validate`; empty when ready."""
    report = app.validate(revision_id, "simulation").as_document()
    failed = [check["message"] for check in report["checks"] if check["result"] == "FAIL"]
    found = {refusal for message in failed for refusal in message.split("; ")}
    assert bool(found) != (report["status"] == "READY_FOR_SIMULATION"), report
    return found


@dataclass(frozen=True)
class PublicRun:
    """One public solve: its result document and its bundle's artifacts."""

    app: LocalApplication
    result: dict[str, Any]

    @property
    def verdict(self) -> tuple[str, str, str]:
        found = self.result
        return found["outcome"], found["verification_status"], found["solve_path"]

    @property
    def bundle(self) -> Any:
        row = self.app.store.artifact(f"{self.result['job_id']}:bundle")
        assert row is not None
        return self.app.files_root / row.relpath

    def artifact(self, name: str) -> dict[str, Any]:
        document: dict[str, Any] = read_artifact(self.bundle, name)
        return document

    def replay(self) -> tuple[str, str, tuple[Any, ...]]:
        with gate.pinned_threads():
            report = self.app.reproduce(self.bundle, ReplayPolicy(rerun=True))
        return report.mode, report.verdict, tuple(report.differences)


def solve(app: LocalApplication, document: Mapping[str, Any]) -> PublicRun:
    """`document` committed, admitted by `validate` and solved by the default policy."""
    revision_id = commit(app, document)
    assert refusals(app, revision_id) == set()
    with gate.pinned_threads():
        return PublicRun(app, app.solve(revision_id, "default").as_document())
