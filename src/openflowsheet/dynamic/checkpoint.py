"""The checkpoint of a run (ADR 0066 D14, Amendment 1 A-9; `schemas/run-checkpoint.schema.json`).

An envelope says which run its body belongs to: the kind, the route, the inputs, the model and the
extensions, each by version or SHA-256. A run resumes only from a checkpoint whose every such member
is its own; `Envelope.body_of` refuses the first that differs, `checkpoint_incompatible(<field>)`,
an input by its role. Every kind has `program_sha256()` among its inputs, as the role `program`: a
`model_version` has at most the compiler's own hash, not that of the modules that step or verify.
Where the checkpoint stands in its run, `trajectory_upto_chunk` and `job_sequence`, is recorded and
not compared. `files` pins what the run wrote so far; who resumes reads it (`runs/time_files.py`).

The body is the kind's, of the schema `body_schema`. This module does not read it, apart from
`encoded` and `decoded`, the form of a vector in a body: base64 of its `ieee754-be-v1` bytes.
"""

from __future__ import annotations

from base64 import b64decode, b64encode
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from importlib.machinery import EXTENSION_SUFFIXES
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final

import numpy as np

from openflowsheet import __version__
from openflowsheet.canonical import document_sha256, encode_doubles
from openflowsheet.registry.selfhash import self_sha256
from openflowsheet.registry.tokens import Coded
from openflowsheet.schema_check import SCHEMA_BASE, DocumentSchemaError, validate_document

if TYPE_CHECKING:
    import numpy.typing as npt

__all__ = [
    "CHECKPOINT_FORMAT",
    "CheckpointError",
    "Envelope",
    "decoded",
    "encoded",
    "program_sha256",
]

CHECKPOINT_FORMAT: Final = "openflowsheet-run-checkpoint-v1"
SCHEMA: Final = "run-checkpoint.schema.json"


class CheckpointError(Exception):
    """`checkpoint_incompatible(<field>)`."""

    def __init__(self, field: str) -> None:
        super().__init__(f"checkpoint_incompatible({field})")
        self.coded = Coded("checkpoint_incompatible", {"field": field})


@dataclass(frozen=True, slots=True)
class Envelope:
    """What a run and its checkpoints have in common. `inputs` are the SHA-256 of everything the
    run reads, by role: its documents, and its policy and options as roles of their own. They are
    compared in their order here. `extensions` are the rows of the extensions it uses.
    `body_schema` is a file of `schemas/`."""

    run_kind: tuple[str, str]
    route: tuple[str, str]
    inputs: Mapping[str, str]
    model_version: str
    extensions: Sequence[Sequence[str]]
    body_schema: str

    def _identity(self) -> dict[str, Any]:
        return {
            "checkpoint_format": CHECKPOINT_FORMAT,
            "run_kind": list(self.run_kind),
            "route": list(self.route),
            "inputs": dict(self.inputs),
            "model_version": self.model_version,
            "extensions_used_sha256": document_sha256([list(row) for row in self.extensions]),
            "body_schema": SCHEMA_BASE + self.body_schema,
        }

    def document(
        self,
        body: Mapping[str, Any],
        trajectory_upto_chunk: int | None,
        job_sequence: int,
        files: Mapping[str, str | None] | None = None,
    ) -> dict[str, Any]:
        """The checkpoint of this run with `body`. `files` are the SHA-256 of the trajectory's
        manifest and of the decision record's index as they stand beside it, `None` of a kind
        without a trajectory."""
        found = {
            **self._identity(),
            "body": dict(body),
            "files": None if files is None else dict(files),
            "trajectory_upto_chunk": trajectory_upto_chunk,
            "job_sequence": job_sequence,
        }
        validate_document(SCHEMA, found)
        validate_document(self.body_schema, body)
        return found

    def body_of(self, document: Any) -> dict[str, Any]:
        """The body of a checkpoint of this very run. Raises `CheckpointError`."""
        given = document if isinstance(document, Mapping) else {}
        for field, value in self._identity().items():
            if given.get(field) != value:
                raise CheckpointError(self._role(given) if field == "inputs" else field)
        try:
            validate_document(SCHEMA, given)
            validate_document(self.body_schema, given["body"])
        except DocumentSchemaError as error:
            raise CheckpointError("body") from error
        return dict(given["body"])

    def _role(self, given: Mapping[str, Any]) -> str:
        """The first input that `given` has not, or has with another hash; else one that this run
        has not."""
        found = given.get("inputs")
        other = found if isinstance(found, Mapping) else {}
        differing = [role for role, sha256 in self.inputs.items() if other.get(role) != sha256]
        return str((differing or sorted(other.keys() - self.inputs.keys()))[0])


def program_sha256() -> str:
    """The program that runs: the SHA-256 of [distribution version, self-hash of the package's
    modules], the compiled ones included. The version alone is the same for two development
    builds. Read from the files at each call, once per run (about 0.05 s)."""
    package = Path(__file__).resolve().parents[1]
    suffixes = (".py", *EXTENSION_SUFFIXES)
    modules = [
        path.relative_to(package.parent).as_posix()
        for path in package.rglob("*")
        if path.name.endswith(suffixes)
    ]
    return document_sha256([__version__, self_sha256(package.parent, modules)])


def encoded(values: npt.NDArray[np.float64]) -> str:
    """The numbers of `values`, row by row, a signed zero as +0.0."""
    return b64encode(encode_doubles(np.ravel(values))).decode("ascii")


def decoded(text: str) -> npt.NDArray[np.float64]:
    return np.frombuffer(b64decode(text), dtype=">f8").astype(np.float64)
