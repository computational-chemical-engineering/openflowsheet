"""LINE07 E0 (PERF-P2-design §10.3): the legacy store through libyaml and opened by digest.

A: every legacy record's canonical bytes, its `objects` row and its lookup keys are equal between
the store as it was (PyYAML's pure-Python `SafeLoader`, every file imported at the first access)
and as it is (libyaml when present, a file imported at the first read of one of its records).
B: a file whose bytes differ from the committed index still fails at the first access (open),
before any read; a record whose SHA differs from the index fails at the first read of its file
(DECISION E0-1); the user-file loader keeps its repeated-key and alias refusals.
"""

from __future__ import annotations

import copy
import re
import threading
import time
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path
from typing import Any

import pytest
import yaml

from openflowsheet.messages.yaml_io import yaml_load
from openflowsheet.records import normalize
from openflowsheet.records.importers import legacy
from openflowsheet.records.resolve import lookup_keys
from openflowsheet.records.stack import INSTALLATION_LEGACY, LegacyStore
from openflowsheet.records.store import RecordStore, RecordStoreError
from openflowsheet.registry.tokens import Coded

REPO_ROOT = Path(__file__).resolve().parents[1]


def _python_load(text: str) -> Any:
    return yaml.load(text, Loader=yaml.SafeLoader)  # noqa: S506 (the safe loader)


def _index_shas() -> list[str]:
    return [r["sha256"] for entry in legacy.committed_index()["files"] for r in entry["records"]]


def _keys(store: RecordStore, shas: Iterable[str]) -> dict[tuple[str, str], frozenset[str]]:
    """Every lookup key of the records `shas` -> the SHAs `store` gives for it."""
    found: dict[tuple[str, str], frozenset[str]] = {}
    for sha in shas:
        record = store.record(sha)
        assert record is not None, sha
        for scheme, value in lookup_keys(sha, record):
            found[(scheme, value)] = store.shas_for(scheme, value)
    return found


def test_a_every_legacy_record_is_byte_equal_before_and_after(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    shas = _index_shas()
    # 153 at E0 (ec107bab) + 5: W3-WO5 step 1 (67f6775f), legacy profile `w3`
    # (`benchmarks/w3/components.yaml`, five component records; W3-CI1 A).
    # + 9: X13-WO1, legacy profile `x13` (`benchmarks/x13/components.yaml`).
    assert len(shas) == 167
    with monkeypatch.context() as patched:
        patched.setattr(legacy, "yaml_load", _python_load)
        legacy.profiles.cache_clear()
        before = LegacyStore(legacy.available_records).store()
        before_bytes = {sha: before.object_bytes(sha) for sha in shas}
        before_rows, before_keys = before.objects(), _keys(before, shas)
    legacy.profiles.cache_clear()
    after = LegacyStore.by_digest(legacy.available_parts).store()
    assert {sha: after.object_bytes(sha) for sha in shas} == before_bytes
    assert None not in before_bytes.values()
    assert after.objects() == before_rows
    assert _keys(after, shas) == before_keys


def test_a_libyaml_parses_every_legacy_file_as_the_python_loader() -> None:
    """The documents themselves, for every file the index names, the profiles and the K04
    policy `run.compare` reads at import."""
    paths = [entry["path"] for entry in legacy.committed_index()["files"]]
    paths += [
        "src/openflowsheet/records/legacy_profiles.yaml",
        "benchmarks/k04/reference_values.yaml",
    ]
    for path in paths:
        text = (REPO_ROOT / path).read_text(encoding="utf-8")
        assert yaml_load(text) == _python_load(text), path


def _edited_l01(original: Callable[[str], bytes | None]) -> Callable[[str], bytes | None]:
    target = "benchmarks/l01/components.yaml"

    def edited(path: str) -> bytes | None:
        data = original(path)
        if path != target or data is None:
            return data
        text = data.decode("utf-8")
        match = re.search(r"value: (-?[0-9][0-9.e+-]*)", text)
        assert match is not None
        return (
            text[: match.start(1)]
            + repr(float(match.group(1)) * (1 + 2**-52))
            + text[match.end(1) :]
        ).encode()

    return edited


def _count_imports(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The files `legacy.import_file` imports from now on, in order."""
    imported: list[str] = []
    original = legacy.import_file

    def counted(profile: legacy.Profile, data: bytes, **keywords: Any) -> legacy.ImportedFile:
        imported.append(profile.file)
        return original(profile, data, **keywords)

    monkeypatch.setattr(legacy, "import_file", counted)
    return imported


def test_b_a_file_whose_bytes_differ_fails_at_open(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(legacy, "available_bytes", _edited_l01(legacy.available_bytes))
    imported = _count_imports(monkeypatch)
    store = LegacyStore.by_digest(legacy.available_parts)
    with pytest.raises(RecordStoreError) as caught:
        store.store()
    assert caught.value.coded == Coded(
        "legacy_record_drift", {"file": "benchmarks/l01/components.yaml", "id": "H2"}
    )
    assert imported == []  # refused on the bytes alone, nothing parsed


def test_b_a_record_whose_sha_differs_fails_at_the_first_read_of_its_file(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    index = copy.deepcopy(dict(legacy.committed_index()))
    (s10,) = [entry for entry in index["files"] if entry["profile"] == "s10"]
    wrong = s10["records"][3]
    wrong["sha256"] = "0" * 64
    monkeypatch.setattr(legacy, "committed_index", lambda: index)
    store = LegacyStore.by_digest(legacy.available_parts).store()  # the bytes are the index's
    (x08,) = [entry for entry in index["files"] if entry["profile"] == "x08"]
    assert store.record(x08["records"][0]["sha256"]) is not None  # another file reads
    with pytest.raises(RecordStoreError) as caught:
        store.record(s10["records"][0]["sha256"])
    assert caught.value.coded == Coded(
        "legacy_record_drift", {"file": s10["path"], "id": wrong["id"]}
    )
    with pytest.raises(RecordStoreError):  # still refused: the part stays unloaded
        store.objects()


def test_b_a_read_imports_only_its_file_and_a_listing_imports_all(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    imported = _count_imports(monkeypatch)
    store = LegacyStore.by_digest(legacy.available_parts).store()
    assert imported == []
    files = {entry["path"]: entry for entry in legacy.committed_index()["files"]}
    x08 = files["benchmarks/x08/components.yaml"]["records"]
    assert store.record(x08[0]["sha256"]) is not None
    assert store.object_bytes(x08[1]["sha256"]) is not None
    assert imported == ["benchmarks/x08/components.yaml"]
    assert len(store.objects()) == 167  # 153 + `w3` (+5) + `x13` (+9), as test a
    assert sorted(imported) == sorted(files)


def test_b_a_sha_the_index_does_not_hold_loads_every_file_first(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A miss is answered only after every file is imported and checked, so a stale index entry
    is refused as drift at the read of the record's true SHA (test_rel_wheel_f2's control B)."""
    imported = _count_imports(monkeypatch)
    store = LegacyStore.by_digest(legacy.available_parts).store()
    assert store.record("f" * 64) is None
    assert len(imported) == len(legacy.committed_index()["files"])
    index = copy.deepcopy(dict(legacy.committed_index()))
    (x08,) = [entry for entry in index["files"] if entry["profile"] == "x08"]
    true_sha = x08["records"][1]["sha256"]
    x08["records"][1]["sha256"] = "0" * 64
    monkeypatch.setattr(legacy, "committed_index", lambda: index)
    stale = LegacyStore.by_digest(legacy.available_parts).store()
    with pytest.raises(RecordStoreError) as caught:
        stale.record(true_sha)
    assert caught.value.coded == Coded(
        "legacy_record_drift", {"file": x08["path"], "id": x08["records"][1]["id"]}
    )


def test_b_a_part_whose_loader_raises_once_is_retried() -> None:
    sha = _index_shas()[0]
    record = INSTALLATION_LEGACY.store().record(sha)
    assert record is not None
    calls = 0

    def load() -> list[Mapping[str, Any]]:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise RuntimeError("first load fails")
        return [record]

    store = LegacyStore.by_digest(lambda: {sha: load}).store()
    with pytest.raises(RuntimeError, match="first load fails"):
        store.record(sha)
    assert store.record(sha) == record
    assert calls == 2


def test_b_two_threads_reading_one_part_import_it_once_and_no_other() -> None:
    """Review S1: the second of two concurrent first reads of one part waits for the first and
    then finds the record; it does not take the miss branch and import every part."""
    first, second = _index_shas()[:2]
    full = INSTALLATION_LEGACY.store()
    records = {sha: full.record(sha) for sha in (first, second)}
    calls: dict[str, int] = {first: 0, second: 0}
    entered = threading.Event()

    def loader(sha: str) -> Callable[[], list[Mapping[str, Any]]]:
        def load() -> list[Mapping[str, Any]]:
            calls[sha] += 1
            if sha == first:
                entered.set()
                time.sleep(0.2)
            record = records[sha]
            assert record is not None
            return [record]

        return load

    parts = {first: loader(first), second: loader(second)}
    store = LegacyStore.by_digest(lambda: parts).store()
    found: list[Any] = []
    one = threading.Thread(target=lambda: found.append(store.record(first)))
    one.start()
    assert entered.wait(5)
    two = threading.Thread(target=lambda: found.append(store.record(first)))
    two.start()
    one.join(5)
    two.join(5)
    assert found == [records[first], records[first]]
    assert calls == {first: 1, second: 0}


@pytest.mark.parametrize(
    "text",
    ["name: a\nname: b\n", "a: &x {k: 1}\nb: *x\n", "a: &x {k: 1}\nb:\n  <<: *x\n  k: 2\n"],
    ids=["repeated-key", "alias", "merge-through-alias"],
)
def test_b_the_user_file_loader_keeps_its_refusals(text: str) -> None:
    with pytest.raises(yaml.YAMLError):
        normalize.loaded(text, syntax="yaml")
