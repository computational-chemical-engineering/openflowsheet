"""K0d2 (codex K0d-RES, DECISION K0-29): the licence expression of `openflowsheet-native`, per
artifact, as an in-tree `[[tool.dynamic-metadata]]` provider of scikit-build-core 1.2.0.

A wheel embeds nanobind 3.1.0 (BSD-3-Clause) and the robin-map it carries (MIT) compiled into the
module, so its `License-Expression` is `Apache-2.0 AND BSD-3-Clause AND MIT`. The sdist holds our
own sources and the third-party notices only, no third-party code, so it keeps `Apache-2.0` and
marks the field `Dynamic` (core metadata 2.2: a wheel built from it may differ). Our own code, no
plugin dependency: scikit-build-core imports it from `native/build_support` (the sdist carries it).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

#: The sdist: our sources and the notices.
SDIST = "Apache-2.0"
#: Every wheel: our kernel with nanobind 3.1.0 and robin-map compiled in.
WHEEL = "Apache-2.0 AND BSD-3-Clause AND MIT"


class Licence:
    """scikit-build-core reports the build state first (`sdist`, `wheel`, `editable`,
    `metadata_wheel`, `metadata_editable`); only the sdist gets `SDIST`."""

    def __init__(self) -> None:
        self.state = "wheel"

    def build_state(self, build_state: str) -> None:
        self.state = build_state

    def dynamic_metadata(
        self, settings: Mapping[str, Any], project: Mapping[str, Any]
    ) -> dict[str, Any]:
        if settings:
            raise RuntimeError(f"build_support.licence takes no settings, got {sorted(settings)}")
        return {"license": SDIST if self.state == "sdist" else WHEEL}

    def dynamic_wheel(self, settings: Mapping[str, Any]) -> dict[str, bool]:
        return {"license": True}
