"""The chunked trajectory of a run in time (ADR 0066 D13, Amendment 1 A-10).

A trajectory is a manifest (`schemas/trajectory-manifest.schema.json`) and its chunk files. A chunk
holds rows in the order they were recorded, each row its manifest's `fields` in order, every number
an `ieee754-be-v1` double (ADR 0002; signed zeros as +0.0):

- `t`, s; `s`, the time since the last restart, for an integrator that keeps one;
- `order`, that of the step that ends here, 0 for an initial or re-initialised state and for a start
  step, whose `s` is above 0 (TX design, section 7);
- `slope_length`, s, for an integrator that starts on a slope: read at order 0 only, 0.0 elsewhere;
- `x`, every column in the problem's variable order.

A row has a fixed length, so a chunk is a matrix. The chunk's name is that of its index. The bytes
depend on the rows and on where chunks are closed, on nothing else: a checkpoint closes one, and a
resumed run goes on with the next index.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final, Literal

import numpy as np

from openflowsheet.canonical import ENCODING_ID, document_sha256, encode_doubles
from openflowsheet.registry.tokens import Coded
from openflowsheet.schema_check import validate_document
from openflowsheet.units.columns import column_unit

if TYPE_CHECKING:
    import numpy.typing as npt

__all__ = [
    "TRAJECTORY_FORMAT",
    "TrajectoryError",
    "TrajectoryReader",
    "TrajectoryRow",
    "TrajectoryWriter",
    "chunk_name",
]

TRAJECTORY_FORMAT: Final = "openflowsheet-trajectory-v1"
SCHEMA: Final = "trajectory-manifest.schema.json"
#: D13: the most bytes of a chunk that holds more than one row.
_CHUNK_BYTES: Final = 8_388_608
_WIDTH: Final = 8
#: The fields that an integrator may leave out, in the order they have in a row.
_OPTIONAL: Final = ("s", "slope_length")


class TrajectoryError(Exception):
    """`trajectory_chunk_corrupt` or `trajectory_incomplete`, with the chunk's index."""

    def __init__(self, code: str, index: int) -> None:
        super().__init__(f"{code}({index})")
        self.coded = Coded(code, {"index": str(index)})


@dataclass(frozen=True, slots=True)
class TrajectoryRow:
    """A recorded state. `s` and `slope_length` are `None` where the integrator has none."""

    t: float
    order: int
    x: npt.NDArray[np.float64]
    s: float | None = None
    slope_length: float | None = None


def chunk_name(index: int) -> str:
    """The file of chunk `index` under the run's directory."""
    return f"trajectory/chunk-{index:06d}.bin"


class TrajectoryWriter:
    """Writes the rows of one run. `emit(name, data)` gets each chunk when it closes. `optional`
    names the fields of `s` and `slope_length` that the integrator has. `earlier` are the chunk
    entries that a resumed run follows, from the manifest beside its checkpoint. `variable_ids` are
    the columns in order; where they map to their kinds, the manifest names them (Amendment 5)."""

    def __init__(
        self,
        emit: Callable[[str, bytes], None],
        run_id: str,
        model_version: str,
        variable_ids: Sequence[str] | Mapping[str, str],
        optional: Sequence[str] = (),
        earlier: Sequence[Mapping[str, Any]] = (),
    ) -> None:
        self._emit, self._optional = emit, tuple(n for n in _OPTIONAL if n in optional)
        self._chunks = [dict(entry) for entry in earlier]
        self._rows: list[bytes] = []
        self._times: list[float] = []
        slope = tuple(name for name in self._optional if name == "slope_length")
        fields = ("t", *(n for n in self._optional if n == "s"), "order", *slope, "x")
        self._width = _WIDTH * (len(fields) - 1 + len(variable_ids))
        self._head: dict[str, Any] = {
            "trajectory_format": TRAJECTORY_FORMAT,
            "run_id": run_id,
            "model_version": model_version,
            "variable_ids_sha256": document_sha256(list(variable_ids)),
            "variable_count": len(variable_ids),
            "fields": list(fields),
            "encoding": ENCODING_ID,
            "rows_per_chunk": max(1, _CHUNK_BYTES // self._width),
        }
        if isinstance(variable_ids, Mapping):
            self._head["variables"] = [
                {"id": name, "kind": kind, "unit": column_unit(kind)}
                for name, kind in variable_ids.items()
            ]

    @property
    def last_chunk(self) -> int | None:
        """The index of the last closed chunk."""
        return self._chunks[-1]["index"] if self._chunks else None

    @property
    def last_time(self) -> float | None:
        """The time of the last row of the last closed chunk."""
        return self._chunks[-1]["t_last"] if self._chunks else None

    def append(self, row: TrajectoryRow) -> None:
        given = {name for name in _OPTIONAL if getattr(row, name) is not None}
        if given - set(self._optional) or ("s" in self._optional and row.s is None):
            raise ValueError(f"a row with {sorted(given)} in a trajectory of {self._optional}")
        s = () if row.s is None else (row.s,)
        slope = (row.slope_length or 0.0,) if "slope_length" in self._optional else ()
        encoded = encode_doubles((row.t, *s, float(row.order), *slope)) + encode_doubles(row.x)
        if len(encoded) != self._width:
            raise ValueError(f"a row of {len(encoded)} bytes in a trajectory of {self._width}")
        self._rows.append(encoded)
        self._times.append(row.t)
        if len(self._rows) == self._head["rows_per_chunk"]:
            self.close_chunk()

    def close_chunk(self) -> None:
        """Emits what was appended since the last chunk; nothing when that is no row."""
        if not self._rows:
            return
        data = b"".join(self._rows)
        index = 0 if self.last_chunk is None else self.last_chunk + 1
        self._emit(chunk_name(index), data)
        entry = {
            "index": index,
            "t_first": self._times[0],
            "t_last": self._times[-1],
            "rows": len(self._rows),
            "sha256": hashlib.sha256(data).hexdigest(),
            "size_bytes": len(data),
        }
        self._chunks.append(entry)
        self._rows, self._times = [], []

    def manifest(self, complete: bool) -> dict[str, Any]:
        """The manifest of the closed chunks. A complete one has every row."""
        if complete and self._rows:
            raise ValueError("a complete manifest with a chunk still open")
        return {**self._head, "chunks": [dict(c) for c in self._chunks], "complete": complete}


class TrajectoryReader:
    """Reads a trajectory. `read(name)` gives a chunk file's bytes, `None` when it is not there.
    Every chunk's size and SHA-256 are checked before it is decoded. Raises `TrajectoryError`."""

    def __init__(
        self,
        manifest: Mapping[str, Any],
        variable_ids: Sequence[str],
        read: Callable[[str], bytes | None],
    ) -> None:
        validate_document(SCHEMA, manifest)
        if document_sha256(list(variable_ids)) != manifest["variable_ids_sha256"]:
            raise ValueError("the variable ids are not the trajectory's")
        self._read, self._chunks = read, manifest["chunks"]
        self._position = {name: k for k, name in enumerate(variable_ids)}
        self._fields = {name: k for k, name in enumerate(manifest["fields"])}
        self._columns = len(self._fields) - 1 + len(self._position)
        self._complete = manifest["complete"]
        #: The chunk decoded last, by its index: a table often starts in the one `between` read.
        self._last: tuple[int, npt.NDArray[np.float64]] | None = None
        for index, entry in enumerate(self._chunks):
            if entry["index"] != index:
                raise TrajectoryError("trajectory_incomplete", index)

    def rows(self) -> list[TrajectoryRow]:
        """Every row, in the order recorded."""
        return [self._row(values) for entry in self._chunks for values in self._decoded(entry)]

    def column(
        self, variable: str, start: float = -np.inf, end: float = np.inf
    ) -> tuple[npt.NDArray[np.float64], npt.NDArray[np.float64]]:
        """The times in [`start`, `end`] and the values of `variable` there. Only the chunks that
        overlap are read. An event has two rows at its time, before and after it."""
        found = self.table(self.between(start, end), [variable])
        return found[:, 0], found[:, -1]

    def between(self, start: float, end: float) -> tuple[int, int]:
        """The numbers of the rows with a time in [`start`, `end`]: the first and one past the
        last. Only a chunk that holds such a limit is read."""
        first, stop = self._before(start, "left"), self._before(end, "right")
        return first, max(first, stop)

    def table(self, rows: tuple[int, int], variables: Sequence[str]) -> npt.NDArray[np.float64]:
        """The rows with these numbers (`between`), each `t`, `order`, `s` (`nan` where the
        integrator has none) and the values of `variables`. Only the chunks with one are read."""
        at = [self._fields["t"], self._fields["order"], self._fields.get("s", 0)]
        at += [self._fields["x"] + self._position[name] for name in variables]
        found: list[npt.NDArray[np.float64]] = [np.empty((0, len(at)))]
        offset = 0
        for entry in self._chunks:
            low, high = max(rows[0] - offset, 0), min(rows[1] - offset, entry["rows"])
            if low < high:
                found.append(self._decoded(entry)[low:high, at])
            offset += entry["rows"]
        table = np.concatenate(found)
        if "s" not in self._fields:
            table[:, 2] = np.nan
        return table

    def _before(self, limit: float, side: Literal["left", "right"]) -> int:
        """How many rows have a time below `limit`, or at most it on the `right`."""
        count = 0
        for entry in self._chunks:
            t = np.array([entry["t_first"], entry["t_last"]])
            within = int(np.searchsorted(t, limit, side))
            if within == 2:
                count += entry["rows"]
                continue
            if within == 1:
                times = self._decoded(entry)[:, self._fields["t"]]
                count += int(np.searchsorted(times, limit, side))
            break
        return count

    def _decoded(self, entry: Mapping[str, Any]) -> npt.NDArray[np.float64]:
        index = entry["index"]
        if self._last is not None and self._last[0] == index:
            return self._last[1]
        data = self._read(chunk_name(index))
        if data is None:
            code = "trajectory_incomplete" if self._complete else "trajectory_chunk_corrupt"
            raise TrajectoryError(code, index)
        whole = len(data) == entry["size_bytes"] == _WIDTH * self._columns * entry["rows"]
        if not whole or hashlib.sha256(data).hexdigest() != entry["sha256"]:
            raise TrajectoryError("trajectory_chunk_corrupt", index)
        found = np.frombuffer(data, dtype=">f8").astype(np.float64)
        self._last = (index, found.reshape(entry["rows"], self._columns))
        return self._last[1]

    def _row(self, values: npt.NDArray[np.float64]) -> TrajectoryRow:
        at = self._fields
        order = int(values[at["order"]])
        s = float(values[at["s"]]) if "s" in at else None
        slope = float(values[at["slope_length"]]) if "slope_length" in at and order == 0 else None
        return TrajectoryRow(float(values[at["t"]]), order, values[at["x"] :], s, slope)
