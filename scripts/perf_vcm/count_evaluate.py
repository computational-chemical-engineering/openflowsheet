"""PERF-VCM-a Part 1: an evaluation-count audit of `CubicPR.evaluate` on the Seider VCM probe.

    PYTHONPATH=src:.:scripts python scripts/perf_vcm/count_evaluate.py [<out.json>]

Runs `scripts/w3/q7_probe.py`'s two stages on `benchmarks/w3/revision.json` (its `precheck`, then
its `run`: `run_v2_compiled` under F6-compiled-v1) with `CubicPR.evaluate` and the P1-2 proxy
(`phase.reuse.ExactEvaluate.evaluate`) counted, nothing else changed. Every `CubicPR.evaluate`
call (a store **miss**, or a call outside any store) is recorded with

- its **site**: the first frame outside `phase/reuse.py` (`trials.evaluate_point`, `multiphase._at`,
  ...);
- its **flash**: the `ExactEvaluate` store it missed in (one per native or claimed flash call),
  with that flash's point id and entry (`native_flash` or `claimed_flash`), or none;
- its **stage**: `precheck`, `start` (`_start`), `solve` or `certify`, and within the solve the
  contract's step (`screen`, `converged`, `_open`, Newton's residual or Jacobian, ...);
- its **route** inside the flash: `_spec_bracket` (the PBETA/TV bracket over T), `_spec_edge`,
  `_bracketed` (a PH/PS bracket), a plain `_tp`, or the contract's own `test_set`;
- its **exact key**: `(id(face), phase, T, P, n)` as float64 bit patterns, the P1-2 key with the
  face's identity added.

A key seen in an earlier miss of **another** flash is a **cross-flash repeat**: the same face
answer, recomputed because the P1-2 store dies with its flash. A key first seen in this flash is
**new** (a miss inside its own flash cannot repeat: the store would have hit). The script also
counts the native flash calls and their distinct `(point, inputs)` bit patterns (whole-flash
repeats that P1-1's one-entry-per-point store missed).

Prints the tables and one line `SUMMARY count_evaluate ...`; writes every count to `<out.json>`
(default `~/.cache/line07/perf-vcm-count.json`). Counting only: the probe's own numbers are not
graded here.
"""

from __future__ import annotations

import collections
import importlib
import json
import sys
import time
from pathlib import Path
from types import FrameType
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "w3"))

import numpy as np  # noqa: E402
import q7_probe as probe  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.methods.cubic_pr import CubicPR  # noqa: E402
from openflowsheet.phase import reuse  # noqa: E402

#: the module (`openflowsheet.phase.flash` the attribute is the package's `flash` function)
flash_module: Final[Any] = importlib.import_module("openflowsheet.phase.flash")

#: frames that name the route inside a flash, innermost first wins
ROUTES: Final = ("_spec_edge", "_spec_union", "_spec_bracket", "_bracketed", "claimed_face",
                 "_tp", "test_set", "_saturation", "_pure_spec", "_pure_beta")  # fmt: skip
#: contract / Newton frames that name the solve's step, outermost first
STEPS: Final = ("_start", "solve_newton", "_line_search", "jacobian", "residual", "screen",
                "converged", "blocked", "kernel_disagrees", "_open", "reopen", "settle",
                "opening_check", "at_candidate", "point_checks", "_target_flow")  # fmt: skip


class Audit:
    """The counters; `stage` is set by the driver (`precheck`, `run`)."""

    def __init__(self) -> None:
        self.stage = "precheck"
        self.flashes: dict[int, dict[str, Any]] = {}  # id(proxy) -> its record
        self.proxies: list[Any] = []  # kept alive so that no id is reused
        self.requests: collections.Counter[tuple[str, str]] = collections.Counter()
        self.misses: list[dict[str, Any]] = []
        self.native: list[tuple[str, str, bytes]] = []  # (stage, point, input bits)
        self.flashes_by_seq: dict[int, dict[str, Any]] = {}  # filled after the run


AUDIT: Final = Audit()


def _short(frame: FrameType) -> str:
    name = frame.f_code.co_filename.split("/openflowsheet/")[-1].removesuffix(".py")
    return f"{name.split('/')[-1]}.{frame.f_code.co_name}"


def _ofs_frames(frame: FrameType | None) -> list[FrameType]:
    found = []
    while frame is not None:
        if "/openflowsheet/" in frame.f_code.co_filename:
            found.append(frame)
        frame = frame.f_back
    return found  # innermost first


def _site(frames: list[FrameType]) -> str:
    for frame in frames:
        if not frame.f_code.co_filename.endswith(("phase/reuse.py", "methods/cubic_pr.py")):
            return _short(frame)
    return "?"


def _stage(frames: list[FrameType]) -> str:
    names = [f.f_code.co_name for f in reversed(frames)]  # outermost first
    if AUDIT.stage == "precheck":
        return "precheck"
    if "certify" in names:
        top = "certify"
    elif "_start" in names:
        top = "start"
    elif "solve" in names:
        top = "solve"
    else:
        top = "other"
    steps = [n for n in names if n in STEPS and n != "_start"]
    return f"{top}:{'>'.join(dict.fromkeys(steps)) or '-'}"


def _route(frames: list[FrameType]) -> str:
    names = {f.f_code.co_name for f in frames}
    for route in ROUTES:
        if route in names:
            return route
    return "-"


def _key(face: Any, phase: str, t: Any, p: Any, n: Any) -> tuple[Any, ...]:
    t, p, a = (np.asarray(x, dtype=float) for x in (t, p, n))
    return (id(face), phase, t.shape, t.tobytes(), p.shape, p.tobytes(), a.shape, a.tobytes())


def install() -> None:
    """Counting wrappers on `CubicPR.evaluate`, `ExactEvaluate.evaluate`, `flash.reusing_face`
    and `flash.native_flash` (the wrapped functions run unchanged)."""
    evaluate, proxied, wrap = (
        CubicPR.evaluate,
        reuse.ExactEvaluate.evaluate,
        flash_module.reusing_face,
    )
    native = flash_module.native_flash

    def counted(self: Any, phase: str, temperature: Any, pressure: Any, n: Any) -> Any:
        frames = _ofs_frames(sys._getframe(1))
        caller = sys._getframe(1)
        proxy = caller.f_locals.get("self") if caller.f_code.co_name == "evaluate" else None
        record = AUDIT.flashes.get(id(proxy)) if isinstance(proxy, reuse.ExactEvaluate) else None
        AUDIT.misses.append({
            "key": _key(self, phase, temperature, pressure, n),
            "site": _site(frames),
            "flash": None if record is None else record["seq"],
            "stage": _stage(frames),
            "route": _route(frames),
        })  # fmt: skip
        return evaluate(self, phase, temperature, pressure, n)

    def counted_request(self: Any, phase: str, temperature: Any, pressure: Any, n: Any) -> Any:
        frames = _ofs_frames(sys._getframe(1))
        AUDIT.requests[(_site(frames), _stage(frames))] += 1
        record = AUDIT.flashes.get(id(self))  # none: a store read outside a flash (the model's)
        if record is not None:
            record["requests"] += 1
        return proxied(self, phase, temperature, pressure, n)

    def per_flash(module: Any, name: str) -> None:
        """Count `module.name`'s calls per flash (its first argument is the flash's face)."""
        original = getattr(module, name)

        def counted_call(face: Any, *args: Any, **kw: Any) -> Any:
            record = AUDIT.flashes.get(id(face))
            if record is not None:
                record[name] += 1
            return original(face, *args, **kw)

        setattr(module, name, counted_call)

    def wrapped(face: Any, *store: Any) -> Any:
        proxy = wrap(face, *store)
        if isinstance(proxy, reuse.ExactEvaluate):
            caller = sys._getframe(1)
            AUDIT.proxies.append(proxy)
            AUDIT.flashes[id(proxy)] = {
                "seq": len(AUDIT.proxies) - 1,
                "entry": caller.f_code.co_name,
                "point": str(caller.f_locals.get("point")),
                "stage": _stage(_ofs_frames(caller)),
                "requests": 0,
                "_tp": 0,
                "tangent_plane": 0,
            }
        return proxy

    def native_counted(inputs: Any, *args: Any, point: str = "", **kw: Any) -> Any:
        bits = np.asarray(inputs, dtype=float).tobytes()
        AUDIT.native.append((AUDIT.stage, point, bits))
        return native(inputs, *args, point=point, **kw)

    CubicPR.evaluate = counted  # type: ignore[method-assign]
    reuse.ExactEvaluate.evaluate = counted_request  # type: ignore[method-assign]
    flash_module.reusing_face = wrapped
    flash_module.native_flash = native_counted
    from openflowsheet.material import model as material_model

    material_model.native_flash = native_counted  # type: ignore[attr-defined]
    multiphase = importlib.import_module("openflowsheet.phase.multiphase")
    per_flash(multiphase, "_tp")
    per_flash(multiphase, "tangent_plane")


def tables() -> dict[str, Any]:
    """Every count the FINDING quotes, from `AUDIT`."""
    first_flash: dict[tuple[Any, ...], int | None] = {}
    seen_stage: dict[tuple[Any, ...], str] = {}
    by_site: dict[str, collections.Counter[str]] = collections.defaultdict(collections.Counter)
    by_stage: dict[str, collections.Counter[str]] = collections.defaultdict(collections.Counter)
    by_route: dict[str, collections.Counter[str]] = collections.defaultdict(collections.Counter)
    by_point: dict[str, collections.Counter[str]] = collections.defaultdict(collections.Counter)
    origin: collections.Counter[str] = collections.Counter()
    per_flash: collections.Counter[int | None] = collections.Counter()
    for miss in AUDIT.misses:
        key, flash = miss["key"], miss["flash"]
        if key not in first_flash:
            kind = "new"
            first_flash[key], seen_stage[key] = flash, miss["stage"]
        elif flash is None:
            kind = "repeat_unstored"
        else:
            kind = "repeat_cross_flash"
            origin[f"{seen_stage[key].split(':')[0]}->{miss['stage'].split(':')[0]}"] += 1
        point = "-" if flash is None else AUDIT.flashes_by_seq[flash]["point"]
        for table, label in ((by_site, miss["site"]), (by_stage, miss["stage"]),
                             (by_route, miss["route"]), (by_point, point)):  # fmt: skip
            table[label][kind] += 1
            table[label]["calls"] += 1
        per_flash[flash] += 1
    counts = [n for f, n in per_flash.items() if f is not None]
    native = collections.Counter((s, p, b) for s, p, b in AUDIT.native)
    native_by_stage: dict[str, collections.Counter[str]] = collections.defaultdict(
        collections.Counter
    )
    for (stage, _, _), n in native.items():
        native_by_stage[stage]["calls"] += n
        native_by_stage[stage]["distinct"] += 1
    totals = collections.Counter(k for t in by_site.values() for k in t.elements() if k != "calls")
    requests: collections.Counter[str] = collections.Counter()
    for (site, _), n in AUDIT.requests.items():
        requests[site] += n

    def plain(table: dict[str, collections.Counter[str]]) -> dict[str, dict[str, int]]:
        return {k: dict(v) for k, v in sorted(table.items(), key=lambda kv: -kv[1]["calls"])}

    return {
        "evaluate_calls": len(AUDIT.misses),
        "distinct_keys_run": len(first_flash),
        "kinds": dict(totals),
        "cross_flash_origin": dict(origin),
        "proxy_requests": sum(AUDIT.requests.values()),
        "proxy_requests_by_site": dict(requests),
        "flashes": len(AUDIT.proxies),
        "flash_calls_by_stage": dict(
            collections.Counter(f["stage"].split(":")[0] for f in AUDIT.flashes.values())
        ),
        "evaluate_per_flash": {
            "min": min(counts, default=0),
            "median": float(np.median(counts)) if counts else 0.0,
            "max": max(counts, default=0),
        },
        "native_flash_calls": dict(native_by_stage),
        "top_flashes": [
            {**{k: v for k, v in f.items()}, "misses": per_flash[f["seq"]]}
            for f in sorted(AUDIT.flashes.values(), key=lambda f: -per_flash[f["seq"]])[:12]
        ],
        "by_site": plain(by_site),
        "by_stage": plain(by_stage),
        "by_route": plain(by_route),
        "by_point": plain(by_point),
    }


def _print(name: str, table: dict[str, dict[str, int]], limit: int = 40) -> None:
    print(f"\n{name}: calls / new / cross-flash repeat / unstored repeat")
    for label, row in list(table.items())[:limit]:
        print(f"  {row['calls']:6d} {row.get('new', 0):6d} {row.get('repeat_cross_flash', 0):6d} "
              f"{row.get('repeat_unstored', 0):6d}  {label}")  # fmt: skip


def main(argv: list[str]) -> int:
    out = Path(argv[0]) if argv else Path.home() / ".cache" / "line07" / "perf-vcm-count.json"
    install()
    document = json.loads((probe.W3 / "revision.json").read_text(encoding="utf-8"))
    started = time.perf_counter()
    probe.precheck(document)
    AUDIT.stage = "run"
    ran = probe.run(document)
    wall = time.perf_counter() - started
    AUDIT.flashes_by_seq = {f["seq"]: f for f in AUDIT.flashes.values()}
    found = tables()
    found["wall_s"] = wall
    found["outcome"] = None if ran["found"] is None else ran["found"].result.outcome
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(found, indent=1) + "\n", encoding="utf-8")
    for name in ("by_site", "by_stage", "by_route", "by_point"):
        _print(name, found[name])
    print("\ntop flashes: seq stage point entry | misses requests _tp tangent_plane")
    for f in found["top_flashes"]:
        head = f"  {f['seq']:3d} {f['stage']:45s} {f['point']:22s} {f['entry']:14s}"
        print(f"{head} | {f['misses']:5d} {f['requests']:5d} {f['_tp']:3d} {f['tangent_plane']:3d}")
    for key in ("kinds", "cross_flash_origin", "proxy_requests_by_site", "flash_calls_by_stage",
                "evaluate_per_flash", "native_flash_calls"):  # fmt: skip
        print(f"{key}: {found[key]}")
    kinds = found["kinds"]
    print(
        f"SUMMARY count_evaluate evaluate {found['evaluate_calls']}"
        f" distinct {found['distinct_keys_run']} new {kinds.get('new', 0)}"
        f" cross-flash {kinds.get('repeat_cross_flash', 0)}"
        f" unstored-repeat {kinds.get('repeat_unstored', 0)} | proxy requests"
        f" {found['proxy_requests']} | flashes {found['flashes']} | {found['outcome']}"
        f" | wall {wall:.1f} s (instrumented)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
