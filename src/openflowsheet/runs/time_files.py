"""The files a run in time gives its job as it goes (ADR 0066 D12 to D14): trajectory chunks,
checkpoints and manifests, each an output event when it is written.

A route makes one `TimeFiles` and hands its `recorder` and `checkpoints` to the step loop, then
calls `finish`. A checkpoint closes the trajectory's chunk; the manifest of the chunks so far, not
complete, stands beside it. In a job that resumes, `body` is the checkpoint's, and the chunks go on
from it: the manifest names those of the earlier jobs too, which hold their files
(`RunHost.earlier`).
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import replace
from typing import TYPE_CHECKING, Any, Final

from openflowsheet.canonical import canonical_json, document_sha256
from openflowsheet.dynamic.checkpoint import CheckpointError, Envelope
from openflowsheet.dynamic.record import Recorder
from openflowsheet.dynamic.resume import DEFAULT_EVERY, Checkpoints
from openflowsheet.dynamic.trajectory import TrajectoryWriter

if TYPE_CHECKING:
    from openflowsheet.orchestrator.dynamic_policy import DynamicPolicy
    from openflowsheet.runs.route import RunHost

__all__ = ["MANIFEST", "TimeFiles"]

#: The complete trajectory's manifest.
MANIFEST: Final = "trajectory/manifest.json"
#: The role in a checkpoint's inputs of what `TimeFiles` is given beside the envelope.
TIME_FILES: Final = "time_files"


def _beside(chunk: int) -> str:
    return f"trajectory/manifest-{chunk:06d}.json"


class TimeFiles:
    def __init__(
        self,
        host: RunHost,
        envelope: Envelope,
        variable_ids: Sequence[str],
        policy: DynamicPolicy,
        every: int = DEFAULT_EVERY,
        optional: Sequence[str] = (),
    ) -> None:
        """`every` is the cadence (`Checkpoints`), `optional` the integrator's own trajectory
        fields (`TrajectoryWriter`). The three decide what the files hold, so they are an input of
        the run beside those of `envelope`, by the role `TIME_FILES`. Raises `CheckpointError` when
        the job resumes from a checkpoint of another run."""
        own = {"every": every, "policy": policy.as_document(), "optional": list(optional)}
        inputs = {**envelope.inputs, TIME_FILES: document_sha256(own)}
        self._host, self._envelope = host, replace(envelope, inputs=inputs)
        found = host.checkpoint()
        #: The body to resume from; `None` in a job that starts at the beginning.
        self.body = None if found is None else self._envelope.body_of(found)
        earlier = [] if found is None else self._chunks(found["trajectory_upto_chunk"])
        self._writer = TrajectoryWriter(
            self._chunk, host.job_id, envelope.model_version, variable_ids, optional, earlier
        )
        self.recorder = Recorder(self._writer.append, policy)
        self.checkpoints = Checkpoints(self._checkpoint, every)

    def finish(self) -> str:
        """Closes the trajectory; the artifact id of its manifest."""
        self.recorder.flush()
        self._writer.close_chunk()
        return self._manifest(MANIFEST, complete=True)

    def _chunks(self, upto: int | None) -> list[dict[str, Any]]:
        data = None if upto is None else self._host.earlier(_beside(upto))
        if data is None:
            raise CheckpointError("trajectory_upto_chunk")
        chunks: list[dict[str, Any]] = json.loads(data)["chunks"]
        return chunks

    def _chunk(self, name: str, data: bytes) -> None:
        self._host.output("trajectory_chunk", name, data)

    def _manifest(self, name: str, *, complete: bool) -> str:
        data = canonical_json(self._writer.manifest(complete))
        return self._host.output("trajectory_manifest", name, data)

    def _checkpoint(self, body: dict[str, Any]) -> None:
        self.recorder.flush()
        self._writer.close_chunk()
        upto = self._writer.last_chunk
        assert upto is not None  # the state of the checkpoint is a row
        self._manifest(_beside(upto), complete=False)
        document = self._envelope.document(body, upto, self._host.events())
        name = f"checkpoints/checkpoint-{upto:06d}.json"
        self._host.output("run_checkpoint", name, canonical_json(document))
