"""F7-WO8 (ADR 0066 D13, exit E-F7-9): the chunks of a trajectory and their manifest."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import numpy as np
import pytest

from openflowsheet.dynamic import trajectory
from openflowsheet.dynamic.trajectory import (
    TrajectoryError,
    TrajectoryReader,
    TrajectoryRow,
    TrajectoryWriter,
    chunk_name,
)
from openflowsheet.schema_check import validate_document
from openflowsheet.units.columns import column_unit

IDS = ("a", "b", "c")


def rows(count: int = 7) -> list[TrajectoryRow]:
    """Numbers that a decimal text would round, a signed zero, and an event's two rows."""
    found = [
        TrajectoryRow(k / 3.0, min(k, 1), np.array([np.pi**k, -1.0 / (k + 3.0), 5e-324 * k]))
        for k in range(count)
    ]
    found.insert(3, replace(found[2], order=0, x=np.array([1.0, 2.0, 1e300])))
    return found


def written(
    given: list[TrajectoryRow], closed_after: int = 4, **members: Any
) -> tuple[TrajectoryWriter, dict[str, bytes]]:
    files: dict[str, bytes] = {}
    writer = TrajectoryWriter(files.__setitem__, "job", "m" * 64, IDS, **members)
    for k, row in enumerate(given, 1):
        writer.append(row)
        if k == closed_after:
            writer.close_chunk()
    writer.close_chunk()
    return writer, files


def bits(row: TrajectoryRow) -> Any:
    return row.t.hex(), row.order, row.x.tobytes(), row.s, row.slope_length


def test_the_rows_come_back_bitwise() -> None:
    given = rows()
    writer, files = written(given)
    manifest = writer.manifest(True)
    validate_document("trajectory-manifest.schema.json", manifest)
    assert [c["rows"] for c in manifest["chunks"]] == [4, 4]
    found = TrajectoryReader(manifest, IDS, files.get).rows()
    assert [bits(row) for row in found] == [bits(row) for row in given]


def test_s_and_the_slope_length_are_fields_of_their_own() -> None:
    given = [
        TrajectoryRow(1.0, 0, np.zeros(3), 0.0, 1e-18),
        TrajectoryRow(1.0, 1, np.ones(3), 1e-18),
    ]
    writer, files = written(given, optional=("slope_length", "s"))
    manifest = writer.manifest(True)
    validate_document("trajectory-manifest.schema.json", manifest)
    assert manifest["fields"] == ["t", "s", "order", "slope_length", "x"]
    found = TrajectoryReader(manifest, IDS, files.get).rows()
    assert [bits(row) for row in found] == [bits(row) for row in given]
    with pytest.raises(ValueError, match="in a trajectory of"):
        written(given)
    with pytest.raises(ValueError, match="in a trajectory of"):
        written(rows(), optional=("s",))


def test_a_signed_zero_is_stored_as_plus_zero() -> None:
    writer, files = written([TrajectoryRow(0.0, 0, np.array([-0.0, 1.0, -0.0]))])
    (row,) = TrajectoryReader(writer.manifest(True), IDS, files.get).rows()
    assert not np.signbit(row.x).any()


@pytest.mark.parametrize("chunk", [0, 1])
@pytest.mark.parametrize("place", [0, 17, -1])
def test_one_flipped_bit_is_a_corrupt_chunk(chunk: int, place: int) -> None:
    writer, files = written(rows())
    broken = bytearray(files[chunk_name(chunk)])
    broken[place] ^= 1
    files[chunk_name(chunk)] = bytes(broken)
    with pytest.raises(TrajectoryError) as caught:
        TrajectoryReader(writer.manifest(True), IDS, files.get).rows()
    assert str(caught.value) == f"trajectory_chunk_corrupt({chunk})"


def test_a_shorter_and_a_missing_chunk() -> None:
    writer, files = written(rows())
    short = {**files, chunk_name(1): files[chunk_name(1)][:-8]}
    with pytest.raises(TrajectoryError, match=r"trajectory_chunk_corrupt\(1\)"):
        TrajectoryReader(writer.manifest(True), IDS, short.get).rows()
    del files[chunk_name(0)]
    with pytest.raises(TrajectoryError, match=r"trajectory_incomplete\(0\)"):
        TrajectoryReader(writer.manifest(True), IDS, files.get).rows()
    manifest = writer.manifest(True)
    del manifest["chunks"][0]
    with pytest.raises(TrajectoryError, match=r"trajectory_incomplete\(0\)"):
        TrajectoryReader(manifest, IDS, files.get)


def test_a_column_by_variable_and_time_reads_only_the_chunks_it_needs() -> None:
    given = rows()
    writer, files = written(given)
    asked = []

    def read(name: str) -> bytes | None:
        asked.append(name)
        return files.get(name)

    reader = TrajectoryReader(writer.manifest(True), IDS, read)
    times, values = reader.column("b", 1.2, 1.7)
    kept = [row for row in given if 1.2 <= row.t <= 1.7]
    assert list(times) == [row.t for row in kept] and len(kept) == 2
    assert list(values) == [row.x[1] for row in kept]
    assert asked == [chunk_name(1)]
    whole = reader.column("a")
    assert list(whole[0]) == [row.t for row in given]  # both rows of the event
    with pytest.raises(ValueError, match="not the trajectory's"):
        TrajectoryReader(writer.manifest(True), ("a", "c", "b"), files.get)


def test_a_full_chunk_closes_itself_and_a_resumed_writer_goes_on(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(trajectory, "_CHUNK_BYTES", 3 * 8 * 5 + 7)
    given = rows()
    writer, files = written(given, closed_after=0)
    assert [c["rows"] for c in writer.manifest(True)["chunks"]] == [3, 3, 2]
    first, begun = written(given[:3], closed_after=0)
    second, rest = written(given[3:], closed_after=0, earlier=first.manifest(False)["chunks"])
    assert {**begun, **rest} == files
    assert second.manifest(True) == writer.manifest(True)
    assert (first.last_chunk, second.last_chunk) == (0, 2)


def test_a_complete_manifest_needs_every_chunk_closed() -> None:
    writer = TrajectoryWriter({}.__setitem__, "job", "m", IDS)
    writer.append(rows()[0])
    assert writer.manifest(False)["chunks"] == []
    with pytest.raises(ValueError, match="still open"):
        writer.manifest(True)


def test_a_row_of_order_0_may_have_s_above_0() -> None:
    """A start step after a restart (TX design, section 7, ruling R3)."""
    x = np.array([1.0, -2.0, 3.0])
    given = [TrajectoryRow(5.0, 0, x, 0.0, 0.25), TrajectoryRow(5.125, 0, 2 * x, 0.125, 0.0)]
    writer, files = written(given, optional=("s", "slope_length"))
    read = TrajectoryReader(writer.manifest(True), IDS, files.get).rows()
    assert [bits(row) for row in read] == [bits(row) for row in given]


def test_the_manifest_names_its_columns_when_their_kinds_are_known() -> None:
    kinds = {"a": "molar_flow", "b": "integral(temperature)", "c": "of_a_plugin"}
    manifest, bare = (
        TrajectoryWriter({}.__setitem__, "job", "m", ids).manifest(True) for ids in (kinds, IDS)
    )
    validate_document("trajectory-manifest.schema.json", manifest)
    named = manifest.pop("variables")
    assert manifest == bare
    assert named == [
        {"id": "a", "kind": "molar_flow", "unit": "mol/s"},
        {"id": "b", "kind": "integral(temperature)", "unit": "K s"},
        {"id": "c", "kind": "of_a_plugin", "unit": None},
    ]


@pytest.mark.parametrize(
    ("kind", "unit"),
    [
        ("pressure", "Pa"),
        ("entropy_flow", "W/K"),
        ("integral(entropy_flow)", "J/K"),
        ("integral(dimensionless)", "s"),
        ("integral(specific_enthalpy)", "(J/kg) s"),
        ("integral(of_a_plugin)", None),
    ],
)
def test_the_unit_of_a_column(kind: str, unit: str | None) -> None:
    assert column_unit(kind) == unit
