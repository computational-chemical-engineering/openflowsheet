"""Which material definitions of a version 2 document the run reads: those a connection names.
Its readers are `units_v2.binding`, which offers it too, and `application.confinement`."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


def used_definitions(document: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """The material definitions that a material connection names, in document order."""
    used = {c["definition"] for c in document["connections"] if c["kind"] == "material"}
    return [d for d in document["materials"]["definitions"] if d["id"] in used]
