"""Registers `shift_reactor`, a model in a program of its own, as a unit of OpenFlowsheet.

`pyproject.toml` names `package` as the entry point of the namespace `example`: every id of a model
in it starts with `example.`. Installed with `pip install -e`, the files stay in this directory, and
OpenFlowsheet reads the description there. It starts the model only in a run."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from openflowsheet.registry.external import external_descriptor

HERE = Path(__file__).resolve().parent


def package() -> dict[str, Any]:
    """The extension package with one unit model."""
    return {
        "package_format": "openflowsheet-extension-package-v1",
        "namespace": "example",
        "descriptors": [external_descriptor(HERE / "shift_reactor" / "external-unit.json", HERE)],
    }
