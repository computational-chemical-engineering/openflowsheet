"""FB-04 (`benchmarks/f5/fb04/revision.json`) written with templates (ADR 0065 D13, E-F6-11).

`stage()` is a template revision with FB-04's turbine alone; `train()` one with the feed, a `stage`
instance, the connection `S1` between them and the feed's specification, so it nests; `plant()` the
flowsheet with one `train` instance and the sink. `flat()` is the same flowsheet written by hand
with the flattened ids. `Library` is an in-memory template store keyed by `content_hash`."""

from __future__ import annotations

import copy
import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Final

from openflowsheet.revision_v2 import content_hash

ROOT: Final = Path(__file__).resolve().parents[2]
FB04: Final = ROOT / "benchmarks/f5/fb04/revision.json"


def fb04() -> dict[str, Any]:
    document: dict[str, Any] = json.loads(FB04.read_text(encoding="utf-8"))
    return document


def element(document: Mapping[str, Any], member: str, ident: str) -> dict[str, Any]:
    (found,) = (e for e in document[member] if e["id"] == ident)
    return dict(found)


def instance(
    ident: str,
    revision: str,
    ports: Mapping[str, str],
    parameters: Mapping[str, str],
    values: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """A template instance."""
    return {
        "id": ident,
        "model": {"id": "template", "version": "1.0.0", "artifact_ref": None},
        "semantic_role": "other",
        "parameters": dict(values or {}),
        "policy": {"fidelity": "nominal", "validity": "declared"},
        "template": {
            "revision": revision,
            "ports": dict(ports),
            "parameters": dict(parameters),
        },
    }


class Library(dict[str, dict[str, Any]]):
    """Template revisions by `content_hash`; `read` is a `TemplateReader`."""

    def add(self, document: dict[str, Any]) -> str:
        sha = content_hash(document)
        self[sha] = document
        return sha

    def read(self, sha: str) -> dict[str, Any] | None:
        return self.get(sha)


def _bare(ident: str) -> dict[str, Any]:
    document = fb04()
    document.update(revision_id=ident, instances=[], connections=[], specifications=[])
    return document


def stage() -> dict[str, Any]:
    document = _bare("fb04-stage")
    document["instances"] = [element(fb04(), "instances", "turbine")]
    return document


STAGE_PORTS: Final = {"inlet": "turbine.inlet", "outlet": "turbine.outlet"}
STAGE_PARAMETERS: Final = {"p_out": "turbine.p_spec", "eta": "turbine.eta"}


def train(library: Library) -> dict[str, Any]:
    source, document = fb04(), _bare("fb04-train")
    document["instances"] = [
        element(source, "instances", "feed"),
        instance("stage", library.add(stage()), STAGE_PORTS, STAGE_PARAMETERS),
    ]
    s1 = element(source, "connections", "S1")
    s1["to"] = {"instance": "stage", "port": "inlet"}
    document["connections"] = [s1]
    document["specifications"] = copy.deepcopy(source["specifications"])
    return document


def plant(library: Library, ident: str = "train") -> dict[str, Any]:
    source, document = fb04(), _bare("fb04-plant")
    document["instances"] = [
        instance(
            ident, library.add(train(library)), {"outlet": "stage.outlet"}, {"p_out": "stage.p_out"}
        ),
        element(source, "instances", "sink"),
    ]
    s2 = element(source, "connections", "S2")
    s2["from"] = {"instance": ident, "port": "outlet"}
    document["connections"] = [s2]
    return document


def flat() -> dict[str, Any]:
    """`plant()` written flat, by hand."""
    document = fb04()
    document["revision_id"] = "fb04-flat"
    feed, turbine, sink = document["instances"]
    feed["id"], turbine["id"] = "train/feed", "train/stage/turbine"
    document["instances"] = [feed, turbine, sink]
    s1, s2 = document["connections"]
    s1["id"] = "train/S1"
    s1["from"]["instance"], s1["to"]["instance"] = "train/feed", "train/stage/turbine"
    s2["from"]["instance"] = "train/stage/turbine"
    document["connections"] = [s2, s1]
    (n_feed,) = document["specifications"]
    n_feed["id"], n_feed["target"] = "train/n_feed", {"variable": "train/S1@mixed~n[H2O]"}
    return document
