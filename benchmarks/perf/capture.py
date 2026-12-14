"""LINE07 PERF-2 Task 1: the P2-0a capture (codex PERF-1-RES; DECISION PERF-2-2).

Preserves, for the named points, the exact inputs of each `MaterialModel._flash` call, the call's
configuration identity and its original outer result, so that P2-0a can later replay a fresh
isolated `_flash` at the same inputs (P1-2 off and on) without a full solve.

Installed by the runner's child from outside (no source edit) when its spec carries `capture`
(`run.py --capture-points`), before the count wrappers, so the counts' `via`/`caller` frames are
the solver's. Per measured call it writes `<index>/<label>.json` (inputs as float64 hex, the
configuration identity, the result and face digests the count runs record) and per captured call
one exact encoding `<blobs>/<label>-<seq>.json.gz` (`encode_exact`, every float64 by its bit
pattern), whose sha256 the index records. `digest_encoded(encode_exact(x)) == run.digest(x)`
(tested), so an encoding alone re-proves the digest. A failing flash is recorded as its error
and re-raised.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import struct
from collections.abc import Callable, Mapping, Sequence
from dataclasses import fields, is_dataclass
from pathlib import Path
from typing import Any


def encode_exact(obj: Any) -> Any:
    """A JSON form of `obj` that loses no bit: the traversal of `run.digest`, floats and arrays by
    their bytes (hex), anything else by its repr (as the digest hashes it)."""
    import numpy as np

    if isinstance(obj, np.ndarray):
        array = np.ascontiguousarray(obj)
        return {
            "nd": str((obj.dtype, obj.shape)),
            "dtype": array.dtype.str,
            "shape": list(array.shape),
            "hex": array.tobytes().hex(),
        }
    if isinstance(obj, float):
        return {"f": struct.pack("<d", obj).hex()}
    if isinstance(obj, tuple | list):
        return {"t" if isinstance(obj, tuple) else "l": [encode_exact(item) for item in obj]}
    if isinstance(obj, dict):
        return {"d": [[repr(key), encode_exact(obj[key])] for key in sorted(obj, key=repr)]}
    if is_dataclass(obj) and not isinstance(obj, type):
        return {
            "dc": type(obj).__name__,
            "fields": [[f.name, encode_exact(getattr(obj, f.name))] for f in fields(obj)],
        }
    return {"r": repr(obj), "type": f"{type(obj).__module__}.{type(obj).__qualname__}"}


def digest_encoded(encoded: Any, h: Any = None) -> str | None:
    """`run.digest` of the object `encoded` was made from, recomputed from the encoding alone."""
    top = h is None
    h = h or hashlib.sha256()
    if "nd" in encoded:
        h.update(encoded["nd"].encode())
        h.update(bytes.fromhex(encoded["hex"]))
    elif "f" in encoded:
        h.update(b"f" + bytes.fromhex(encoded["f"]))
    elif "t" in encoded or "l" in encoded:
        items = encoded.get("t", encoded.get("l"))
        h.update(b"(%d" % len(items))
        for item in items:
            digest_encoded(item, h)
    elif "d" in encoded:
        for key, value in encoded["d"]:
            h.update(key.encode())
            digest_encoded(value, h)
    elif "dc" in encoded:
        h.update(encoded["dc"].encode())
        for _name, value in encoded["fields"]:
            digest_encoded(value, h)
    else:
        h.update(encoded["r"].encode())
    return h.hexdigest()[:16] if top else None


def _hex(values: Sequence[float]) -> str:
    return struct.pack(f"<{len(values)}d", *values).hex()


def configuration(model: Any, point_id: str) -> dict[str, Any]:
    """What `_flash` reads besides the inputs (PERF-plan §5 P1-1): the registered point (spec,
    masses, candidates, form, phase, outputs) and its composition's method and provider."""
    point = model._points[point_id]
    provider = point.composition.provider
    return {
        "point_id": point_id,
        "spec": [list(pair) for pair in point.spec],
        "form": point.form,
        "phase": point.phase,
        "outputs": list(point.outputs),
        "masses_hex": _hex(point.masses),
        "candidates": list(point.candidates),
        "composition_method": str(point.composition.method),
        "provider_type": f"{type(provider).__module__}.{type(provider).__qualname__}",
        "provider_data_sha256": provider.describe().data_sha256,
        "key_prefix_sha256": hashlib.sha256(repr(point.key_prefix).encode()).hexdigest(),
    }


class FlashCapture:
    def __init__(
        self,
        index: Path,
        blobs: Path,
        points: Sequence[str],
        digest: Callable[[Any], str | None],
        tag: Callable[[Any], str] | None = None,
    ) -> None:
        self.index = index
        self.blobs = blobs
        self.points = tuple(points)
        self.digest = digest
        self.tag = tag
        self.label = "unlabelled"
        self.records: list[dict[str, Any]] = []
        self.seq = 0

    def start(self, label: str) -> None:
        self.label, self.records, self.seq = label, [], 0

    def install(self) -> None:
        from openflowsheet.material import model as mm

        capture = self
        flash = mm.MaterialModel._flash

        def captured(model: Any, point_id: Any, inputs: Any) -> Any:
            seq = capture.seq
            capture.seq += 1
            if not any(str(point_id).endswith(p) for p in capture.points):
                return flash(model, point_id, inputs)
            values = [float(v) for v in inputs]
            record: dict[str, Any] = {
                "seq": seq,
                "model": capture.tag(model) if capture.tag is not None else None,
                "inputs_hex": _hex(values),
                "inputs_sha": hashlib.sha256(bytes.fromhex(_hex(values))).hexdigest()[:16],
                "configuration": configuration(model, str(point_id)),
            }
            try:
                result = flash(model, point_id, inputs)
            except Exception as error:
                record["error"] = f"{type(error).__name__}: {str(error)[:300]}"
                capture.records.append(record)
                raise
            capture.keep(record, result)
            return result

        mm.MaterialModel._flash = captured  # type: ignore[method-assign,assignment]

    def keep(self, record: dict[str, Any], result: Any) -> None:
        self.blobs.mkdir(parents=True, exist_ok=True)
        name = f"{self.label}-{record['seq']:02d}.json.gz"
        encoded = encode_exact(result)
        data = gzip.compress(json.dumps(encoded, sort_keys=True).encode(), mtime=0)
        (self.blobs / name).write_bytes(data)
        record.update(
            result=self.digest(result[0]),
            face=self.digest(result[1]),
            result_reencoded=digest_encoded(encoded["t"][0]),
            encoding=name,
            encoding_sha256=hashlib.sha256(data).hexdigest(),
        )
        self.records.append(record)

    def finish(self) -> None:
        if not self.records:
            return
        self.index.mkdir(parents=True, exist_ok=True)
        (self.index / f"{self.label}.json").write_text(
            json.dumps({"label": self.label, "flashes": self.records}, indent=1, sort_keys=True)
            + "\n",
            encoding="utf-8",
        )


def summarize(directory: Path) -> Mapping[str, Any]:
    """Per label: the captured flashes' seq, model, inputs and result digests (for the DECISION)."""
    out: dict[str, Any] = {}
    for path in sorted(directory.glob("*.json")):
        document = json.loads(path.read_text("utf-8"))
        out[document["label"]] = [
            (f["seq"], f["model"], f["inputs_sha"], f.get("result"), f.get("face"), f.get("error"))
            for f in document["flashes"]
        ]
    return out
