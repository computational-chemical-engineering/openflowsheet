"""LINE07 PERF-1: the P0 runner (`docs/derivations/PERF-plan.md` §3.6, amended by §0.1 A1-A5).

    python benchmarks/perf/run.py --protocol benchmarks/perf/protocol.json \
        --mode {timing,count,profile} [--pilot] [--fixture ID ...] [--kinds KIND ...] \
        --out evidence/PERF/<sha12>/ [--core 2] [--tag NAME]

The parent imports nothing from `openflowsheet`. It spawns one child per process sample, pinned
with `taskset -c <core>`, and appends one JSON line per sample to `<out>/samples.jsonl`; it writes
`summary.json`, `host.json`, `counts/<fixture>.json` (count mode), `profile/<fixture>.json`
(profile mode) and pstats files under `<out>/artifacts/`. It prints one line:

    SUMMARY PERF-P0 sha=<12> protocol=<12> sampled=<k>/<n> skipped=<list> noisy=<k>
        partition=OK|FAIL upper=OK|FAIL(<misses>/<n>)|n/a setup_upper=<over>/<n>|n/a
        identity=OK|FAIL wall=<s>

`partition` is `other >= 0` in every sample; `upper` is gate P0 (3)'s `other <= max(10 ms, 5 % of
total)` on the admitted samples (timing mode), `setup_upper` the setup samples over it (reported,
not judged; DECISION PERF-2-1).

A child is this file run with `--child <spec.json>`; its first statement stamps
`time.perf_counter_ns()` (`proc` ends there, `import` starts). Boundaries wrap the route's
functions from outside (no source edit) and partition the wall time exclusively (A1): a nested
boundary's time is subtracted from its parent's, `other = total - sum(boundaries but glue)`.
Unexpected outcomes are kept and flagged, never dropped or replaced (A3).
"""

from __future__ import annotations

import time as _time

T0_NS = _time.perf_counter_ns()

import argparse  # noqa: E402
import contextlib  # noqa: E402
import hashlib  # noqa: E402
import importlib  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import platform  # noqa: E402
import shutil  # noqa: E402
import statistics  # noqa: E402
import struct  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
from collections import Counter, defaultdict  # noqa: E402
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence  # noqa: E402
from dataclasses import fields, is_dataclass  # noqa: E402
from pathlib import Path  # noqa: E402
from typing import Any, Final  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
MAIN_CHECKOUT = Path("/home/eajfpeters/Code/OpenFlowsheet")
NLP_ENV = MAIN_CHECKOUT / ".venv-nlp"
REACTOR_VARIANT = "pymrm-6089593-g2-nz800-s123-v1"
#: The base kinds of the warm process, in their per-index order (`protocol.json` kinds.warm).
WARM_ORDER = ("warm", "c1", "warm-sep", "c2")
SUMMARY_KEYS = ("outcome", "verification_status", "policy_id", "solve_path", "job_status")
#: The certificate digests' schemes (PERF-2d, codex PERF-2b-RES (a)), dual-written per sample from
#: protocol 566a99e0 on: `certificate_sha256` is P0's, unchanged (typed: `1.0` and `1` differ), so
#: P0 and the F5D pins stay comparable; `certificate_canonical_sha256` hashes the bundle's bytes
#: (ADR 0002 canonical JSON, `1.0` spelled `1`) and binds the sample to its bundle; written on the
#: legacy route's certificates too from protocol PERF-2e-1 on (`solve_route`'s, the bundle's).
HASH_SCHEME = {
    "certificate_sha256": "json-dumps-sort-keys-default-str-v1",
    "certificate_canonical_sha256": "canonical-json-v1",
}
CERTIFICATE_FILE = "artifacts/solution-certificate.json"


def now() -> int:
    return _time.perf_counter_ns()


# == digests ======================================================================================


def digest(obj: Any, h: Any = None) -> str | None:
    """An exact structural digest: float64 bit patterns, ndarray dtype, shape and bytes, dataclass
    fields in order; 16 hex characters at the top level (the PERF-0 probe's `digest`)."""
    top = h is None
    h = h or hashlib.sha256()
    import numpy as np

    if isinstance(obj, np.ndarray):
        h.update(str((obj.dtype, obj.shape)).encode())
        h.update(np.ascontiguousarray(obj).tobytes())
    elif isinstance(obj, float):
        h.update(b"f" + struct.pack("<d", obj))
    elif isinstance(obj, tuple | list):
        h.update(b"(%d" % len(obj))
        for item in obj:
            digest(item, h)
    elif isinstance(obj, dict):
        for key in sorted(obj, key=repr):
            h.update(repr(key).encode())
            digest(obj[key], h)
    elif is_dataclass(obj) and not isinstance(obj, type):
        h.update(type(obj).__name__.encode())
        for field in fields(obj):
            digest(getattr(obj, field.name), h)
    else:
        h.update(repr(obj).encode())
    return h.hexdigest()[:16] if top else None


def x_sha256(x: Any) -> str:
    """v2: the float64 bytes of `result.x`; legacy: sorted (name, float64 bits) of the state."""
    if isinstance(x, Mapping):
        body = b"".join(
            name.encode() + b"\0" + struct.pack("<d", float(value))
            for name, value in sorted(x.items())
        )
        return hashlib.sha256(body).hexdigest()
    import numpy as np

    return hashlib.sha256(np.asarray(x, dtype=np.float64).tobytes()).hexdigest()


def certificate_sha256(certificate: Any) -> str:
    document = certificate.as_document()
    return hashlib.sha256(json.dumps(document, sort_keys=True, default=str).encode()).hexdigest()


def certificate_canonical_sha256(certificate: Any) -> str:
    """SHA-256 of `canonical_json(certificate.as_document())`: the bundle's certificate bytes."""
    from openflowsheet.canonical import canonical_json

    return hashlib.sha256(canonical_json(certificate.as_document())).hexdigest()


def bundle_certificate_sha256(bundle: Path | None) -> str | None:
    """SHA-256 of a bundle's certificate file (read after the measured call); none without one."""
    path = None if bundle is None else bundle / CERTIFICATE_FILE
    return file_sha256(path) if path is not None and path.is_file() else None


def checks_sha256(certificate: Any) -> str:
    checks = [
        (c.id, c.result, None if c.value is None else struct.pack("<d", float(c.value)).hex())
        for c in certificate.checks
    ]
    return hashlib.sha256(json.dumps(checks).encode()).hexdigest()


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# == child: boundaries ============================================================================


class Boundaries:
    """The exclusive, stack-based partition (A1)."""

    def __init__(self) -> None:
        self.frames: list[list[Any]] = []
        self.exclusive: Counter[str] = Counter()
        self.calls: Counter[str] = Counter()
        self.captured: dict[str, Any] = {}

    def reset(self) -> None:
        self.exclusive.clear()
        self.calls.clear()
        self.captured.clear()

    def wrap(
        self,
        name: str,
        function: Callable[..., Any],
        *,
        pass_inside: str | None = None,
        inside: str | None = None,
        when: Callable[..., bool] | None = None,
        capture: Callable[[Any, tuple[Any, ...]], None] | None = None,
    ) -> Callable[..., Any]:
        stack = self

        def wrapped(*arguments: Any, **keywords: Any) -> Any:
            if (
                (pass_inside and any(f[0].startswith(pass_inside) for f in stack.frames))
                or (inside and not (stack.frames and stack.frames[-1][0] == inside))
                or (when is not None and not when(*arguments))
            ):
                return function(*arguments, **keywords)
            frame: list[Any] = [name, now(), 0]
            stack.frames.append(frame)
            try:
                result = function(*arguments, **keywords)
                if capture is not None:
                    capture(result, arguments)
                return result
            finally:
                duration = now() - frame[1]
                stack.frames.pop()
                stack.exclusive[name] += duration - frame[2]
                stack.calls[name] += 1
                if stack.frames:
                    stack.frames[-1][2] += duration

        wrapped.__wrapped__ = function  # type: ignore[attr-defined]
        return wrapped


def within_upper_bound(sample: Mapping[str, Any]) -> bool | None:
    """Gate P0 (3)'s upper bound `other <= max(10 ms, 5 % of total)`; `None` without a total."""
    if sample.get("other_s") is None or sample.get("total_s") is None:
        return None
    return bool(sample["other_s"] <= max(0.010, 0.05 * sample["total_s"]))


def _resolve(target: str) -> tuple[Any, str]:
    """`module:attr` or `module:Class.attr` -> (owner, attribute name)."""
    module_name, _, path = target.partition(":")
    owner: Any = importlib.import_module(module_name)
    *parents, attribute = path.split(".")
    for parent in parents:
        owner = getattr(owner, parent)
    return owner, attribute


def install_boundaries(stack: Boundaries, route: Mapping[str, Any]) -> list[str]:
    """Wrap every function `route` names; returns the targets that do not exist (a Stop)."""
    missing = []
    for boundary in route["boundaries"]:
        targets = boundary.get("target")
        if boundary["name"] in ("proc", "import") or not isinstance(targets, list | str):
            continue
        for target in [targets] if isinstance(targets, str) else targets:
            try:
                owner, attribute = _resolve(target)
                function = getattr(owner, attribute)
            except (ImportError, AttributeError):
                missing.append(target)
                continue
            options: dict[str, Any] = {}
            if boundary.get("pass_through_inside"):
                options["pass_inside"] = boundary["pass_through_inside"]
            if boundary.get("only_directly_inside"):
                options["inside"] = boundary["only_directly_inside"]
            if boundary["name"] == "store":
                options["when"] = lambda self: getattr(self, "_store", None) is None
            if attribute == "run_v2_compiled":
                options["capture"] = _capture_v2(stack)
            elif attribute == "execute_plan":
                options["capture"] = lambda result, _a: stack.captured.update(
                    x=None if result.state is None else x_sha256(result.state),
                    counters=_plain(result.counters),
                )
            elif attribute in ("verify_revision", "verify_bound"):
                options["capture"] = lambda result, _a: stack.captured.update(
                    certificate=certificate_sha256(result), checks=checks_sha256(result)
                )
            elif attribute == "solve_route":
                options["capture"] = _capture_route(stack)
            raw = vars(owner).get(attribute) if isinstance(owner, type) else None
            if isinstance(raw, classmethod | staticmethod):
                wrapped = stack.wrap(boundary["name"], raw.__func__, **options)
                setattr(owner, attribute, type(raw)(wrapped))
            else:
                setattr(owner, attribute, stack.wrap(boundary["name"], function, **options))
    return missing


def _capture_v2(stack: Boundaries) -> Callable[[Any, tuple[Any, ...]], None]:
    def capture(found: Any, _arguments: tuple[Any, ...]) -> None:
        stack.captured.update(
            x=x_sha256(found.result.x),
            certificate=certificate_sha256(found.certificate),
            certificate_object=found.certificate,  # hashed after the measured window
            checks=checks_sha256(found.certificate),
            message=str(found.result.message)[:300],
            counters=_plain(found.result.counters),
            route_outcome=found.result.outcome,
        )

    return capture


def _capture_route(stack: Boundaries) -> Callable[[Any, tuple[Any, ...]], None]:
    """The legacy route's certificate as the bundle holds it (PERF-2e-1): `solve_route`'s, the
    verifier's result with the plan's `policy_id` and `plan_id` set (`_run_identity`); hashed
    after the measured window. `certificate_sha256` stays the verifier's result's (P0's)."""

    def capture(run: Any, _arguments: tuple[Any, ...]) -> None:
        if getattr(run, "certificate", None) is not None:
            stack.captured["certificate_object"] = run.certificate

    return capture


def _plain(value: Any) -> Any:
    if is_dataclass(value) and not isinstance(value, type):
        return {f.name: _plain(getattr(value, f.name)) for f in fields(value)}
    if isinstance(value, list | tuple):
        return [_plain(v) for v in value]
    if isinstance(value, Mapping):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, int | float | str | bool) or value is None:
        return value
    return repr(value)


# == child: count hooks ===========================================================================


class Counts:
    """Count mode's per-call hooks (PERF-plan §3.5)."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.models: dict[int, str] = {}
        self.flashes: list[dict[str, Any]] = []
        self.current: list[dict[str, Any] | None] = [None]
        self.calls: Counter[str] = Counter()
        self.property_keys: dict[str, Counter[str]] = defaultdict(Counter)
        self.property_batch: Counter[str] = Counter()
        self.instances: dict[int, str] = {}

    def tag(self, instance: Any) -> str:
        known = self.instances.get(id(instance))
        if known is None:
            known = f"{type(instance).__name__}#{len(self.instances)}"
            self.instances[id(instance)] = known
        return known

    def install(self) -> None:
        import numpy as np

        from openflowsheet.material import model as mm
        from openflowsheet.methods import cubic_pr
        from openflowsheet.numerics import linear
        from openflowsheet.phase import multiphase as mp

        counts = self
        initial = mm.MaterialModel.__init__

        def init(model: Any, *arguments: Any, **keywords: Any) -> None:
            initial(model, *arguments, **keywords)
            counts.models[id(model)] = f"M{len(counts.models)}:{sys._getframe(1).f_code.co_name}"
            counts.calls["material_models"] += 1

        mm.MaterialModel.__init__ = init  # type: ignore[method-assign,assignment,attr-defined,unused-ignore]
        flash = mm.MaterialModel._flash

        def counted_flash(model: Any, point_id: Any, inputs: Any) -> Any:
            f1, f2 = sys._getframe(1), sys._getframe(2)
            raw = np.asarray(inputs, dtype=np.float64).tobytes()
            record: dict[str, Any] = {
                "seq": len(counts.flashes),
                "model": counts.models.get(id(model), "?"),
                "via": f1.f_code.co_name,
                "caller": f"{Path(f2.f_code.co_filename).name}:{f2.f_code.co_name}:{f2.f_lineno}",
                "point": str(point_id),
                "inputs_sha": hashlib.sha256(raw).hexdigest()[:16],
                "pr": 0,
                "pr_keys": set(),
                "bracketed": 0,
                "solve_set": 0,
                "closure": 0,
                "tp": 0,
            }
            previous = counts.current[0]
            counts.current[0] = record
            start = now()
            try:
                result = flash(model, point_id, inputs)
                record["result"] = digest(result[0])
                record["face"] = digest(result[1])
                return result
            except Exception as error:
                record["error"] = f"{type(error).__name__}: {str(error)[:120]}"
                raise
            finally:
                record["wall_s"] = (now() - start) / 1e9
                record["pr_distinct"] = len(record.pop("pr_keys"))
                counts.flashes.append(record)
                counts.current[0] = previous

        mm.MaterialModel._flash = counted_flash  # type: ignore[method-assign,assignment,attr-defined,unused-ignore]

        def counted(name: str, function: Callable[..., Any]) -> Callable[..., Any]:
            def wrapped(*arguments: Any, **keywords: Any) -> Any:
                counts.calls[name] += 1
                if counts.current[0] is not None and name in counts.current[0]:
                    counts.current[0][name] += 1
                return function(*arguments, **keywords)

            return wrapped

        mp._bracketed = counted("bracketed", mp._bracketed)
        mp.solve_set = counted("solve_set", mp.solve_set)
        mp._closure_within_tau_beta = counted("closure", mp._closure_within_tau_beta)
        mp._tp = counted("tp", mp._tp)
        linear.splu = counted("splu", linear.splu)  # type: ignore[method-assign,assignment,attr-defined,unused-ignore]
        from openflowsheet.application import v2_compiled_run as vr
        from openflowsheet.verify import v2_certificate as vc

        vr.compile_problem = counted("compile_problem", vr.compile_problem)  # type: ignore[method-assign,assignment,attr-defined,unused-ignore]
        for method in ("mass_flow", "energy_units", "unit_tolerance"):
            setattr(
                vc._Verifier, method, counted(f"verifier.{method}", getattr(vc._Verifier, method))
            )
        evaluate = cubic_pr.CubicPR.evaluate

        def pr(face: Any, phase: Any, temperature: Any, pressure: Any, n: Any) -> Any:
            t = np.asarray(temperature, dtype=float)
            p = np.asarray(pressure, dtype=float)
            a = np.asarray(n, dtype=float)
            key = (repr(phase), t.shape, t.tobytes(), p.shape, p.tobytes(), a.shape, a.tobytes())
            counts.note(f"CubicPR.evaluate:{counts.tag(face)}", key, str(a.shape[0]))
            if counts.current[0] is not None:
                counts.current[0]["pr"] += 1
                counts.current[0]["pr_keys"].add(key)
            return evaluate(face, phase, temperature, pressure, n)

        cubic_pr.CubicPR.evaluate = pr  # type: ignore[method-assign,assignment,attr-defined,unused-ignore]
        for module_name in ("iapws95", "coolprop_heos", "wilson_ig", "syn001", "pr_lib"):
            module = importlib.import_module(f"openflowsheet.thermo.{module_name}")
            for value in list(vars(module).values()):
                if not isinstance(value, type) or value.__module__ != module.__name__:
                    continue
                for method in ("evaluate_phase", "flash"):
                    if method in vars(value):
                        setattr(
                            value,
                            method,
                            counts.provider(value.__name__, method, vars(value)[method]),
                        )

    def note(self, family: str, key: Any, batch: str) -> None:
        self.property_keys[family][hashlib.sha256(repr(key).encode()).hexdigest()[:20]] += 1
        self.property_batch[f"{family.split(':')[0]}:batch={batch}"] += 1

    def provider(self, owner: str, method: str, function: Callable[..., Any]) -> Callable[..., Any]:
        counts = self

        def wrapped(instance: Any, request: Any, context: Any) -> Any:
            counts.note(f"{owner}.{method}:{counts.tag(instance)}", digest(request), "request")
            return function(instance, request, context)

        return wrapped

    def document(self) -> dict[str, Any]:
        by_family: dict[str, dict[str, int]] = {}
        for family, keys in sorted(self.property_keys.items()):
            by_family[family] = {"calls": sum(keys.values()), "distinct": len(keys)}
        return {
            "flashes": self.flashes,
            "calls": dict(sorted(self.calls.items())),
            "property_calls": by_family,
            "property_batches": dict(sorted(self.property_batch.items())),
            "material_models": sorted(self.models.values()),
        }


# == child: profile ===============================================================================

PROFILE_GROUPS = (
    ("peng_robinson", ("openflowsheet/methods/cubic_pr.py",)),
    ("flash_search", ("openflowsheet/phase/",)),
    ("newton_linear_algebra", ("openflowsheet/numerics/", "/numpy/", "/scipy/")),
)


def _group(filename: str, function: str) -> str:
    text = filename.replace("\\", "/")
    for name, needles in PROFILE_GROUPS:
        if any(n in text for n in needles):
            return name
    if filename == "~" and ("numpy" in function or "scipy" in function):
        return "newton_linear_algebra"
    return "other"


def profile_report(stats: Mapping[Any, Any], top: int = 40) -> dict[str, Any]:
    """Top `top` functions by self time and the four groups' self-time shares: `by_file` (numpy
    and scipy in the Newton group, as the brief lists them) and `attributed` (the self time of a
    function outside `openflowsheet` charged to its callers' groups in proportion to the time
    each caller spent in it, up to five levels; DECISION PERF-1-6)."""
    total = sum(entry[2] for entry in stats.values()) or 1.0
    rows = sorted(stats.items(), key=lambda item: -item[1][2])[:top]
    table = [
        {
            "function": f"{Path(f).name}:{line}:{name}" if f != "~" else name,
            "module": f,
            "tottime_s": round(entry[2], 6),
            "calls": entry[1],
            "per_call_us": round(entry[2] / entry[1] * 1e6, 3) if entry[1] else None,
            "share": round(entry[2] / total, 5),
        }
        for (f, line, name), entry in rows
    ]
    by_file: dict[str, float] = defaultdict(float)
    for (f, _line, name), entry in stats.items():
        by_file[_group(f, name)] += entry[2]

    def own(key: Any) -> bool:
        return "openflowsheet/" in key[0].replace("\\", "/")

    def charge(key: Any, amount: float, depth: int, into: dict[str, float]) -> None:
        if own(key) or depth >= 5:
            into[_group(key[0], key[2])] += amount
            return
        callers = stats.get(key, (0, 0, 0, 0, {}))[4]
        spent = sum(c[2] for c in callers.values())
        if not callers or spent <= 0:
            into[_group(key[0], key[2])] += amount
            return
        for caller, c in callers.items():
            charge(caller, amount * c[2] / spent, depth + 1, into)

    attributed: dict[str, float] = defaultdict(float)
    for key, entry in stats.items():
        charge(key, entry[2], 0, attributed)
    groups = ("peng_robinson", "flash_search", "newton_linear_algebra", "other")
    return {
        "total_self_s": round(total, 6),
        "top": table,
        "groups_by_file": {g: round(by_file[g] / total, 5) for g in groups},
        "groups_attributed": {g: round(attributed[g] / total, 5) for g in groups},
    }


# == child: the routes ============================================================================


def _response(code: int, text: str) -> dict[str, Any]:
    try:
        document = json.loads(text) if text.strip().startswith("{") else {}
    except json.JSONDecodeError:
        document = {}
    if code != 0:
        return {"outcome": "REFUSED", "refusal_code": document.get("code"), "exit_code": code}
    return {k: document.get(k) for k in (*SUMMARY_KEYS, "structural_sha256", "job_id")}


def _cli_solve(project: Path, revision_id: str) -> dict[str, Any]:
    from openflowsheet.application.cli import main

    request = json.dumps({"revision_id": revision_id, "policy_id": "default"})
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = main(["api", "--project", str(project), "solve", "--json", request])
    return _response(code, out.getvalue())


def _dispatch_solve(app: Any, revision_id: str) -> dict[str, Any]:
    from openflowsheet.application.errors import ApplicationError
    from openflowsheet.application.operations import dispatch

    try:
        document = dispatch(app, "solve", {"revision_id": revision_id, "policy_id": "default"})
    except ApplicationError as refused:
        return {"outcome": "REFUSED", "refusal_code": refused.error.code}
    return {k: document.get(k) for k in (*SUMMARY_KEYS, "structural_sha256", "job_id")}


class Child:
    def __init__(self, spec: Mapping[str, Any]) -> None:
        self.spec = spec
        self.mode = spec["mode"]
        self.stack = Boundaries()
        self.counts = Counts() if self.mode == "count" else None
        self.profiles: list[dict[str, Any]] = []
        self.t_import_ns = 0
        self.capture: Any = None

    def prepare(self, route: Mapping[str, Any] | None) -> None:
        import openflowsheet.application.cli  # noqa: F401
        import openflowsheet.application.jobs.runner  # noqa: F401
        import openflowsheet.application.local  # noqa: F401
        import openflowsheet.application.operations  # noqa: F401
        import openflowsheet.application.revision_run  # noqa: F401
        import openflowsheet.application.v2_compiled_run  # noqa: F401
        import openflowsheet.verify.v2_certificate  # noqa: F401

        if route is not None:
            missing = install_boundaries(self.stack, route)
            if missing:
                raise SystemExit(f"STOP boundary functions missing on this tree: {missing}")
        if self.spec.get("capture"):
            from benchmarks.perf.capture import FlashCapture

            counts = self.counts
            self.capture = FlashCapture(
                Path(self.spec["capture"]["index"]),
                Path(self.spec["capture"]["blobs"]),
                self.spec["capture"]["points"],
                digest,
                None if counts is None else lambda model: counts.models.get(id(model), "?"),
            )
            self.capture.install()  # before the counts, whose frames stay the solver's
        if self.counts is not None:
            self.counts.install()
        self.t_import_ns = now()

    def measured(self, call: Callable[[], dict[str, Any]], label: str) -> dict[str, Any]:
        """One measured call: its response, boundaries, captures, counts and profile."""
        self.stack.reset()
        if self.counts is not None:
            self.counts.reset()
        profiler = None
        if self.mode == "profile":
            import cProfile

            profiler = cProfile.Profile()
        if self.capture is not None:
            self.capture.start(f"{self.spec['row']}-{label}")
        start = now()
        if profiler is not None:
            profiler.enable()
        try:
            response = call()
        except Exception as error:  # noqa: BLE001 - kept as the sample's outcome
            response = {
                "outcome": "CHILD_EXCEPTION",
                "error": f"{type(error).__name__}: {error}"[:500],
            }
        if profiler is not None:
            profiler.disable()
        end = now()
        if self.capture is not None:
            self.capture.finish()
        certificate = self.stack.captured.pop("certificate_object", None)
        if certificate is not None:
            self.stack.captured["certificate_canonical"] = certificate_canonical_sha256(certificate)
        record: dict[str, Any] = {
            **response,
            "start_ns": start,
            "end_ns": end,
            "exclusive_ns": dict(self.stack.exclusive),
            "boundary_calls": dict(self.stack.calls),
            "captured": dict(self.stack.captured),
        }
        if self.counts is not None:
            record["counts"] = self.counts.document()
        if profiler is not None:
            import pstats

            path = Path(self.spec["artifacts"]) / f"{self.spec['row']}-{label}.pstats"
            path.parent.mkdir(parents=True, exist_ok=True)
            profiler.dump_stats(str(path))
            stats = pstats.Stats(str(path)).stats  # type: ignore[attr-defined]
            record["profile"] = {
                "pstats": str(path),
                "sha256": file_sha256(path),
                **profile_report(stats),
            }
        return record


def child_setup(spec: Mapping[str, Any]) -> dict[str, Any]:
    """The fixture's template project: `project init`, then its change set committed (untimed)."""
    sys.path.insert(0, str(ROOT))
    from benchmarks.perf.fixtures import BUILDERS, sha256_json
    from openflowsheet.application.local import LocalApplication
    from openflowsheet.application.transaction_types import Change

    builder = BUILDERS[spec["row"]]
    change_set = builder()
    found = sha256_json(change_set)
    if found != spec["change_set_sha256"]:
        raise SystemExit(
            f"STOP {spec['row']}: change set {found} != protocol's {spec['change_set_sha256']}"
        )
    project = Path(spec["project"])
    with LocalApplication.create(project, project_id=f"perf-{spec['row'].lower()}") as app:
        change, expected, key = Change.from_change_set(change_set)
        committed = app.commit_change(change, expected, key)
        if committed.status != "committed":
            raise SystemExit(f"STOP {spec['row']}: commit {committed.status}")
    return {"revision_id": committed.revision_id}


def child_cold(child: Child, spec: Mapping[str, Any]) -> list[dict[str, Any]]:
    project = Path(spec["project"])
    record = child.measured(
        lambda: _cli_solve(project, spec["revision_id"]), f"{spec['kind']}{spec['index']}"
    )
    record["bundle_certificate_sha256"] = bundle_certificate_sha256(_job_bundle(project, record))
    return [record]


def _job_bundle(project: Path, record: Mapping[str, Any]) -> Path | None:
    job_id = record.get("job_id")
    return None if not job_id else project / "jobs" / str(job_id) / "bundle"


def child_warm(child: Child, spec: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The warm process (protocol kinds.warm): c1, c2 committed, one discarded solve, then the
    per-index order warm, c1, warm-sep, c2 (warm only when the fixture has no changes)."""
    sys.path.insert(0, str(ROOT))
    from benchmarks.perf.fixtures import BUILDERS, changed_specifications, document_of
    from openflowsheet.application.local import LocalApplication
    from openflowsheet.application.transaction_types import Change, Edit

    out = []
    with LocalApplication.open(spec["project"]) as app:
        base = spec["revision_id"]
        revisions = {"warm": base, "warm-sep": base}
        if spec["changes"]:
            document = document_of(BUILDERS[spec["row"]]())
            for change in ("c1", "c2"):
                with app.store.reading() as connection:
                    head = app.store.head(connection)
                committed = app.commit_change(
                    Change(
                        edits=(
                            Edit(
                                "set", ("specifications",), changed_specifications(document, change)
                            ),
                        )
                    ),
                    head,
                    f"perf-{spec['row']}-{change}",
                )
                revisions[change] = committed.revision_id
        order = WARM_ORDER if spec["changes"] else ("warm",)
        plan = [("warm-discard", 0)] + [
            (kind, i) for i in range(1, spec["n"] + 1) for kind in order
        ]
        for kind, index in plan:
            revision = revisions["warm" if kind == "warm-discard" else kind]

            def solve(revision_id: str = revision) -> dict[str, Any]:
                return _dispatch_solve(app, revision_id)

            record = child.measured(solve, f"{kind}{index}")
            record["bundle_certificate_sha256"] = bundle_certificate_sha256(
                _job_bundle(Path(spec["project"]), record)
            )
            out.append({**record, "kind": kind, "index": index, "revision_id": revision})
    return out


def child_replay(child: Child, spec: Mapping[str, Any]) -> list[dict[str, Any]]:
    from openflowsheet.application.local import LocalApplication
    from openflowsheet.application.policy_types import ReplayPolicy

    def replay() -> dict[str, Any]:
        with LocalApplication.open(spec["project"]) as app:
            row = app.store.artifact(f"{spec['job_id']}:bundle")
            assert row is not None, spec["job_id"]
            report = app.reproduce(app.files_root / row.relpath, ReplayPolicy(rerun=True))
        return {
            "outcome": f"{report.mode}:{report.verdict}",
            "differences": len(report.differences),
        }

    # The rerun this replay wrote: the one new `jobs/*/rerun` (a project replayed N times holds N;
    # taking the only one bound replay 1 alone, PERF-6b). Listed outside the measured region.
    before = set(Path(spec["project"]).glob("jobs/*/rerun"))
    record = child.measured(replay, f"replay{spec['index']}")
    reruns = sorted(set(Path(spec["project"]).glob("jobs/*/rerun")) - before)
    record["bundle_certificate_sha256"] = bundle_certificate_sha256(
        reruns[0] if len(reruns) == 1 else None
    )
    return [record]


def child_direct(child: Child, spec: Mapping[str, Any]) -> list[dict[str, Any]]:
    """F5D: the PERF-0 pilot's direct route (A1's separate counts row)."""
    for part in ("tests/f6", "tests", "scripts"):
        sys.path.insert(0, str(ROOT / part))
    os.chdir(ROOT / "tests/f6")
    from test_record_admission import _projections, case_revision  # type: ignore[import-not-found]
    from test_route_c3 import RUN_POLICY  # type: ignore[import-not-found]

    from openflowsheet.application import v2_compiled_run as vr
    from openflowsheet.application.local import LocalApplication
    from openflowsheet.application.operations import dispatch

    document = case_revision()
    with LocalApplication.in_memory() as app:
        records = {"format": "record-v2-json", "content": json.dumps(_projections())}
        dispatch(app, "register_record", {"file": records})
        stack = app._core.records

        def run() -> dict[str, Any]:
            found = vr.run_v2_compiled(document, stack, RUN_POLICY)
            return {
                "outcome": found.result.outcome,
                "verification_status": found.certificate.verification_status,
            }

        return [child.measured(run, f"cold{spec['index']}")]


def child_external(child: Child, spec: Mapping[str, Any]) -> list[dict[str, Any]]:
    """F6 (performance.py run_case 'C-MW') and F7 (g12_real_loop.py): their own phase times."""
    work = Path(spec["project"])
    work.mkdir(parents=True, exist_ok=True)
    if spec["row"] == "F6":
        sys.path.insert(0, str(ROOT / "benchmarks/opt"))
        import performance  # type: ignore[import-not-found]

        def run() -> dict[str, Any]:
            request = json.loads((performance.REQUESTS / "C-MW.json").read_bytes())
            result = performance.run_case("C-MW", request, work)
            return {"outcome": "RECORDED", "runner": _plain(result)}

    else:
        sys.path.insert(0, str(ROOT / "benchmarks/m02"))
        import g12_real_loop  # type: ignore[import-not-found]

        def run() -> dict[str, Any]:
            out = work / "g12.json"
            sys.argv = ["g12_real_loop.py", "--out", str(out)]
            code = g12_real_loop.main()
            document = json.loads(out.read_text("utf-8")) if out.is_file() else {}
            summary = document.get("summary") or {}
            return {
                "outcome": summary.get("outcome", f"EXIT_{code}"),
                "verification_status": summary.get("verification_status"),
                "runner": summary,
            }

    return [child.measured(child.stack.wrap("runner", run), f"cold{spec['index']}")]


def speed_index() -> dict[str, Any]:
    """PERF-plan §3.2: median ms per `CubicPR.evaluate` at batch 1 over 400 calls (X08 W/H)."""
    sys.path.insert(0, str(ROOT / "tests/f4"))
    import numpy as np
    from test_cubic_pr import x08_parameters  # type: ignore[import-not-found]

    from openflowsheet.methods.cubic_pr import PHASE, CubicPR

    pr = CubicPR(x08_parameters(("W", "H")))
    rng = np.random.default_rng(1)
    k = 64
    t, p, n = rng.uniform(280, 420, k), rng.uniform(1e5, 5e5, k), rng.uniform(0.01, 1.0, (k, 2))
    for _ in range(20):
        pr.evaluate(PHASE, t[:1], p[:1], n[:1])
    times = []
    for i in range(400):
        j = i % k
        start = now()
        pr.evaluate(PHASE, t[j : j + 1], p[j : j + 1], n[j : j + 1])
        times.append(now() - start)
    return {"speed_index_ms": statistics.median(times) / 1e6, "calls": 400}


def child_main(spec_path: Path) -> int:
    spec = json.loads(spec_path.read_text("utf-8"))
    child = Child(spec)
    plan = spec["plan"]
    if plan == "setup":
        result: Any = child_setup(spec)
    elif plan == "speed":
        result = speed_index()
    else:
        child.prepare(spec.get("route"))
        runner = {
            "cold": child_cold,
            "warm": child_warm,
            "replay": child_replay,
            "direct": child_direct,
            "external": child_external,
        }[plan]
        result = runner(child, spec)
        for record in result:
            record["child_t0_ns"] = T0_NS
            record["child_import_ns"] = child.t_import_ns
            record["peak_rss_mb"] = _peak_rss_mb()
    Path(spec["result"]).write_text(json.dumps(result, default=str), encoding="utf-8")
    return 0


# == parent =======================================================================================


# The protocol runs on POSIX hosts. On Windows the module stays importable (its pure helpers are
# tested there) and the two POSIX-only probes say so instead of failing at import.
if sys.platform == "win32":

    def _peak_rss_mb() -> float | None:
        return None

    def load_average() -> float:
        raise NotImplementedError("the PERF protocol runs on POSIX hosts (os.getloadavg)")

else:
    import resource

    def _peak_rss_mb() -> float | None:
        """Peak resident set size of this process in MB (Linux ru_maxrss is in KiB)."""
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024

    def load_average() -> float:
        return float(os.getloadavg()[0])


def git_state() -> tuple[str, bool]:
    sha = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True
    ).stdout.strip()
    dirty = bool(
        subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=no"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        ).stdout.strip()
    )
    return sha, dirty


def _read(path: str) -> str:
    try:
        return Path(path).read_text("utf-8").strip()
    except OSError:
        return "unavailable"


def host_document(core: int, python: str) -> dict[str, Any]:
    cpuinfo = _read("/proc/cpuinfo")
    models = [
        line.split(":", 1)[1].strip()
        for line in cpuinfo.splitlines()
        if line.startswith("model name")
    ]
    probe = subprocess.run(
        [
            python,
            "-c",
            "import io,contextlib,hashlib,json,platform,numpy,scipy\n"
            "try:\n import casadi; cv=casadi.__version__\nexcept Exception as e: cv=repr(e)\n"
            "b=io.StringIO()\nwith contextlib.redirect_stdout(b): numpy.show_config()\n"
            "print(json.dumps({'python':platform.python_version(),'numpy':numpy.__version__,"
            "'scipy':scipy.__version__,'casadi':cv,'numpy_config_sha256':hashlib.sha256(b.getvalue().encode()).hexdigest()}))",
        ],
        capture_output=True,
        text=True,
    )
    versions = json.loads(probe.stdout.strip().splitlines()[-1])
    return {
        "hostname": platform.node(),
        "cpu_model": models[0] if models else "unavailable",
        "cores": os.cpu_count(),
        "scaling_governor": _read(f"/sys/devices/system/cpu/cpu{core}/cpufreq/scaling_governor"),
        "kernel": platform.release(),
        "glibc": "-".join(platform.libc_ver()),
        **versions,
        "threads": {
            k: os.environ.get(k)
            for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")
        },
        "pinned_core": core,
    }


class Runner:
    def __init__(self, arguments: argparse.Namespace) -> None:
        self.args = arguments
        self.protocol_path = Path(arguments.protocol)
        self.protocol = json.loads(self.protocol_path.read_text("utf-8"))
        self.protocol_sha = file_sha256(self.protocol_path)
        self.sha, self.dirty = git_state()
        self.out = Path(arguments.out)
        #: Projects, specs, results and child logs: outside the evidence tree (never committed).
        self.work = Path(arguments.work) / self.sha[:12] / f"{arguments.mode}-{arguments.tag}"
        self.artifacts = self.out / "artifacts" / f"{arguments.mode}-{arguments.tag}"
        self.samples_path = self.out / "samples.jsonl"
        self.samples: list[dict[str, Any]] = []
        self.skipped: list[str] = []
        self.stops: list[str] = []
        self.host_sha = ""

    # -- children --------------------------------------------------------------------------------

    def spawn(
        self, spec: dict[str, Any], python: str | None = None, env: Mapping[str, str] | None = None
    ) -> tuple[Any, int, float, float, str]:
        self.work.mkdir(parents=True, exist_ok=True)
        row, kind, index = spec.get("row", "host"), spec.get("kind", ""), spec.get("index", "")
        name = f"{row}-{spec['plan']}-{kind}{index}"
        spec_path = self.work / f"{name}.spec.json"
        spec["result"] = str(self.work / f"{name}.result.json")
        spec["artifacts"] = str(self.artifacts.resolve())
        spec["mode"] = self.args.mode
        if self.args.capture_points and spec.get("route") is not None:
            spec["capture"] = {
                "points": list(self.args.capture_points),
                "index": str((self.out / "p2-0a-capture").resolve()),
                "blobs": str((self.artifacts / "p2-0a-capture").resolve()),
            }
        Path(spec["result"]).unlink(missing_ok=True)
        spec_path.write_text(json.dumps(spec), encoding="utf-8")
        command = [
            "taskset",
            "-c",
            str(self.args.core),
            python or sys.executable,
            str(Path(__file__).resolve()),
            "--child",
            str(spec_path),
        ]
        load_before = load_average()
        spawned = now()
        completed = subprocess.run(
            command, cwd=ROOT, capture_output=True, text=True, env={**os.environ, **(env or {})}
        )
        load_after = load_average()
        log = self.work / f"{name}.log"
        log.write_text(
            completed.stdout[-20000:] + "\n--stderr--\n" + completed.stderr[-20000:],
            encoding="utf-8",
        )
        result = (
            json.loads(Path(spec["result"]).read_text("utf-8"))
            if Path(spec["result"]).is_file()
            else None
        )
        if result is None:
            tail = completed.stderr.strip().splitlines()[-3:]
            for line in tail:
                if line.startswith("STOP") or "STOP " in line:
                    self.stops.append(line)
        return result, spawned, load_before, load_after, str(log)

    # -- samples ---------------------------------------------------------------------------------

    def fixture_rows(self) -> Iterator[tuple[str, Mapping[str, Any]]]:
        for fixture in self.protocol["fixtures"]:
            rows = fixture.get("rows") or [fixture["id"]]
            for row in rows:
                if (
                    self.args.fixture
                    and row not in self.args.fixture
                    and fixture["id"] not in self.args.fixture
                ):
                    continue
                yield row, fixture

    def route(self, fixture: Mapping[str, Any]) -> Any:
        routes = self.protocol["routes"]
        if fixture["id"] in ("F6", "F7"):
            return routes["external"]
        return (
            routes["v2_compiled"]
            if fixture.get("solve_path") == "v2_compiled"
            else routes["legacy"]
        )

    def n_for(self, row: str, kind: str) -> int:
        if self.args.pilot or self.args.smoke or self.args.mode != "timing":
            return 1
        table = self.protocol.get("n_table") or {}
        key = f"{row}:{kind}"
        if key not in table:
            raise SystemExit(
                f"no frozen N for {key} in protocol.json (run the pilot and freeze the N table)"
            )
        return int(table[key])

    def expected(self, fixture: Mapping[str, Any], kind: str) -> Any:
        if kind in ("c1", "c2"):
            return fixture["changes"][kind]["expected"]
        if kind == "replay":
            replay = fixture["replay"]["expected"]
            return {"outcome": f"{replay['mode']}:{replay['verdict']}"}
        return fixture["expected"]

    def judge(self, record: Mapping[str, Any], expected: Mapping[str, Any]) -> bool:
        if "refusal_code" in expected:
            return (
                record.get("outcome") == "REFUSED"
                and record.get("refusal_code") == expected["refusal_code"]
            )
        for key in ("outcome", "verification_status", "policy_id"):
            if key in expected and record.get(key) != expected[key]:
                return False
        if "message_contains" in expected:
            return expected["message_contains"] in str(
                record.get("captured", {}).get("message", "")
            )
        if "outcome" not in expected:
            return record.get("outcome") == "RECORDED"
        return True

    def add(
        self,
        row: str,
        fixture: Mapping[str, Any],
        kind: str,
        index: int,
        record: Mapping[str, Any] | None,
        spawned: int | None,
        load: tuple[float, float],
        log: str,
        flags: Sequence[str] = (),
    ) -> dict[str, Any]:
        sample: dict[str, Any] = {
            "protocol_sha256": self.protocol_sha,
            "git_sha": self.sha,
            "git_dirty": self.dirty,
            "host_sha256": self.host_sha,
            "fixture": row,
            "kind": kind,
            "mode": self.args.mode,
            "index": index,
            "pilot": bool(self.args.pilot),
            "smoke": bool(self.args.smoke),
            "core": self.args.core,
            "tag": self.args.tag,
            "load_before": round(load[0], 2),
            "load_after": round(load[1], 2),
            "log": log,
        }
        flags = list(flags)
        if record is None:
            sample.update(outcome="child_error", total_s=None)
            flags.append("child_error")
            self._finish(sample, flags)
            return sample
        exclusive = {k: v / 1e9 for k, v in record.get("exclusive_ns", {}).items()}
        if spawned is not None and kind not in ("warm", "warm-sep", "warm-discard", "c1", "c2"):
            total_ns = record["end_ns"] - spawned
            exclusive["proc"] = (record["child_t0_ns"] - spawned) / 1e9
            exclusive["import"] = (record["child_import_ns"] - record["child_t0_ns"]) / 1e9
        else:
            total_ns = record["end_ns"] - record["start_ns"]
        total = total_ns / 1e9
        named = sum(v for k, v in exclusive.items() if k != "glue")
        captured = record.get("captured", {})
        sample.update(
            outcome=record.get("outcome"),
            verification_status=record.get("verification_status"),
            policy_id=record.get("policy_id"),
            solve_path=record.get("solve_path"),
            refusal_code=record.get("refusal_code"),
            job_id=record.get("job_id"),
            total_s=total,
            exclusive_s=exclusive,
            other_s=total - named,
            boundary_calls=record.get("boundary_calls"),
            x_sha256=captured.get("x"),
            certificate_sha256=captured.get("certificate"),
            certificate_canonical_sha256=captured.get("certificate_canonical"),
            bundle_certificate_sha256=record.get("bundle_certificate_sha256"),
            hash_scheme=HASH_SCHEME,
            checks_sha256=captured.get("checks"),
            structural_sha256=record.get("structural_sha256"),
            route_message=captured.get("message"),
            newton_counters=captured.get("counters"),
            peak_rss_mb=record.get("peak_rss_mb"),
            runner=record.get("runner"),
            error=record.get("error"),
        )
        if (
            kind != "warm-discard"
            and kind != "warm-sep"
            and not self.judge(sample | {"captured": captured}, self.expected(fixture, kind))
        ):
            flags.append("unexpected_outcome")
        if sample["other_s"] < 0:
            flags.append("partition_negative")
        unbound = bundle_unbound(sample, self.required_bound(row, kind, sample))
        if unbound is not None:
            flags.append(f"certificate_bundle_{unbound}")
        if max(load) > self.protocol["host"]["load"]["threshold"]:
            flags.append("load")
        if "counts" in record:
            self.write_counts(row, kind, index, record["counts"])
            sample["counts_file"] = f"counts/{row}.json"
        if "profile" in record:
            self.write_profile(row, kind, record["profile"])
            sample["profile_file"] = f"profile/{row}.json"
        self._finish(sample, flags)
        return sample

    def required_bound(self, row: str, kind: str, sample: Mapping[str, Any]) -> frozenset[str]:
        """The `BOUND` digests this sample must carry (PERF-2e-2; none on an exempt protocol)."""
        if not binding_required(self.protocol, sample):
            return frozenset()
        key = f"{row}:{BASE_KIND.get(kind, kind)}"
        return expected_bound(self.protocol, {self.args.mode}).get(key, frozenset())

    def _finish(self, sample: dict[str, Any], flags: list[str]) -> None:
        sample["flags"] = flags
        self.samples.append(sample)
        with self.samples_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(sample, sort_keys=True, default=str) + "\n")

    def write_counts(self, row: str, kind: str, index: int, counts: Mapping[str, Any]) -> None:
        directory = self.out / "counts" / f"{self.args.mode}-{self.args.tag}"
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"{row}.json"
        document = json.loads(path.read_text("utf-8")) if path.is_file() else {}
        document[f"{kind}#{index}"] = counts
        path.write_text(
            json.dumps(document, indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8"
        )

    def write_profile(self, row: str, kind: str, profile: Mapping[str, Any]) -> None:
        directory = self.out / "profile"
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"{row}.json"
        document = json.loads(path.read_text("utf-8")) if path.is_file() else {}
        document[kind] = {**profile, "pstats": os.path.relpath(profile["pstats"], self.out)}
        path.write_text(json.dumps(document, indent=1, sort_keys=True) + "\n", encoding="utf-8")

    # -- fixtures --------------------------------------------------------------------------------

    def probe_env(self, fixture: Mapping[str, Any]) -> tuple[str | None, str, dict[str, str]]:
        """(python, probe output, environment) or (None, reason, {}) when the env is absent."""
        if fixture["env"] == "nlp":
            python = NLP_ENV / "bin/python"
            env = {"PYTHONNOUSERSITE": "1", "PYOMO_CONFIG_DIR": str(NLP_ENV / "share/pyomo")}
            if not python.is_file():
                return None, f"{python} absent", {}
            probe = subprocess.run(
                [str(python), "-c", "import pyomo.environ, openflowsheet; print('ok')"],
                capture_output=True,
                text=True,
                cwd=ROOT,
                env={**os.environ, **env},
            )
            ok = probe.returncode == 0
            return (str(python) if ok else None), (probe.stdout + probe.stderr)[-500:], env
        if fixture["env"] == "reactor":
            probe = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "openflowsheet.adapters.pymrm.env",
                    "verify",
                    "--variant",
                    REACTOR_VARIANT,
                ],
                capture_output=True,
                text=True,
                cwd=ROOT,
            )
            ok = probe.returncode == 0
            return (sys.executable if ok else None), (probe.stdout + probe.stderr)[-500:], {}
        return sys.executable, "base", {}

    def setup(self, row: str, fixture: Mapping[str, Any]) -> tuple[Path, str]:
        template = self.work / row / "template"
        if template.exists():
            shutil.rmtree(template)
        digest_of = fixture["change_set_sha256"]
        if isinstance(digest_of, Mapping):
            digest_of = digest_of[row]
        result, *_ = self.spawn(
            {"row": row, "plan": "setup", "project": str(template), "change_set_sha256": digest_of}
        )
        if result is None:
            raise SystemExit(f"STOP setup of {row} failed (see {self.work})")
        return template, result["revision_id"]

    def fresh(self, row: str, template: Path, label: str) -> Path:
        project = self.work / row / label
        if project.exists():
            shutil.rmtree(project)
        shutil.copytree(template, project)
        return project

    def rerunning(self) -> bool:
        """The rerun rules apply to counted timing samples only (not the pilot, not count or
        profile mode)."""
        return self.args.mode == "timing" and not self.args.pilot

    def loaded(self, load: tuple[float, float]) -> bool:
        return max(load) > float(self.protocol["host"]["load"]["threshold"])

    def process_sample(
        self,
        row: str,
        fixture: Mapping[str, Any],
        spec: dict[str, Any],
        flags: Sequence[str] = (),
        python: str | None = None,
        env: Mapping[str, str] | None = None,
    ) -> dict[str, Any]:
        """One process sample under the load rule: rerun once, immediately, when loaded."""
        kind, index = spec["kind"], spec["index"]
        result, spawned, lb, la, log = self.spawn(dict(spec), python=python, env=env)
        record = result[0] if result else None
        if self.rerunning() and self.loaded((lb, la)) and "discarded" not in flags:
            self.add(
                row, fixture, kind, index, record, spawned, (lb, la), log, [*flags, "load_rerun"]
            )
            result, spawned, lb, la, log = self.spawn(dict(spec), python=python, env=env)
            record = result[0] if result else None
            flags = [*flags, "rerun", *(["noisy"] if self.loaded((lb, la)) else [])]
        return self.add(row, fixture, kind, index, record, spawned, (lb, la), log, flags)

    def warm_process(
        self,
        row: str,
        fixture: Mapping[str, Any],
        spec: dict[str, Any],
        rerun_set: bool,
        refresh: Callable[[], Path],
    ) -> None:
        """The warm process under the load rule (the whole process is rerun once when loaded).

        The rerun runs on a fresh copy of the template (`refresh`): the first attempt committed c1
        and c2 into its project, and repeating their idempotency keys against the moved head is
        refused (`idempotency_key_reused`; PERF-6 timing-run2, F2, F3, F5 warm).
        """

        def write(result: Any, load: tuple[float, float], log: str, extra: list[str]) -> None:
            if result is None:
                self.add(row, fixture, "warm", 0, None, None, load, log, extra)
            for record in result or []:
                flags = ["discarded"] if record["kind"] in ("warm-discard", "warm-sep") else []
                self.add(
                    row,
                    fixture,
                    record["kind"],
                    record["index"],
                    record,
                    None,
                    load,
                    log,
                    [*flags, *extra],
                )

        base = ["set2"] if rerun_set else []
        result, _spawned, lb, la, log = self.spawn(dict(spec))
        if self.rerunning() and self.loaded((lb, la)):
            write(result, (lb, la), log, [*base, "load_rerun"])
            spec = {**spec, "project": str(refresh())}
            result, _spawned, lb, la, log = self.spawn(dict(spec))
            write(
                result,
                (lb, la),
                log,
                [*base, "rerun", *(["noisy"] if self.loaded((lb, la)) else [])],
            )
            return
        write(result, (lb, la), log, base)

    def dispersed(self, row: str, kinds: Sequence[str]) -> list[str]:
        """The kinds of `row` whose counted samples exceed the dispersion bound (gate P0 (4))."""
        over = []
        for kind in kinds:
            totals = [
                s["total_s"]
                for s in self.samples
                if s["fixture"] == row
                and s.get("kind") == kind
                and s.get("total_s") is not None
                and not {"discarded", "load_rerun", "unexpected_outcome", "child_error"}
                & set(s["flags"])
            ]
            if len(totals) > 1:
                median = statistics.median(totals)
                if median and (max(totals) - min(totals)) / median > (0.10 if median > 1 else 0.20):
                    over.append(kind)
        return over

    def run_fixture(self, row: str, fixture: Mapping[str, Any]) -> None:
        if fixture.get("skipped"):
            self.skipped.append(f"{row}:{fixture['skipped'].split(':')[0]}")
            self.add_skip(row, fixture["skipped"])
            return
        modes = fixture.get("modes")
        if modes and self.args.mode not in modes:
            self.add_skip(row, f"mode_not_in_row({','.join(modes)})")
            return
        kinds = [k for k in fixture["kinds"] if not self.args.kinds or k in self.args.kinds]
        route = self.route(fixture)
        if fixture["id"] in ("F6", "F7"):
            python, probe, env = self.probe_env(fixture)
            if python is None:
                reason = f"environment_unavailable({fixture['env']})"
                self.skipped.append(f"{row}:{reason}")
                self.add_skip(row, reason, probe)
                return
            for index in range(1, self.n_for(row, "cold") + 1):
                spec = {
                    "row": row,
                    "plan": "external",
                    "kind": "cold",
                    "index": index,
                    "project": str(self.work / row / f"run{index}"),
                    "route": None,
                }
                self.process_sample(
                    row, fixture, spec, ["env_probe:" + probe.strip()[-80:]], python, env
                )
            return
        if fixture["id"] == "F5D":
            spec = {"row": row, "plan": "direct", "kind": "cold", "index": 1, "route": route}
            self.process_sample(row, fixture, spec)
            return
        template, revision_id = self.setup(row, fixture)
        cold_job: list[tuple[Path, str]] = []

        def cold(first: int, count: int, extra: Sequence[str]) -> None:
            for index in range(first, first + count):
                project = self.fresh(row, template, f"cold{index}")
                spec = {
                    "row": row,
                    "plan": "cold",
                    "kind": "cold",
                    "index": index,
                    "project": str(project),
                    "revision_id": revision_id,
                    "route": route,
                }
                sample = self.process_sample(row, fixture, spec, extra)
                if sample.get("job_id") and not cold_job:
                    cold_job.append((project, sample["job_id"]))

        def replay(first: int, count: int, extra: Sequence[str]) -> None:
            for index in range(first, first + count):
                project, job_id = cold_job[0]
                spec = {
                    "row": row,
                    "plan": "replay",
                    "kind": "replay",
                    "index": index,
                    "project": str(project),
                    "job_id": job_id,
                    "route": route,
                }
                self.process_sample(row, fixture, spec, extra)

        def warm(extra_set: bool) -> None:
            label = "warm2" if extra_set else "warm"
            project = self.fresh(row, template, label)
            spec = {
                "row": row,
                "plan": "warm",
                "kind": "warm",
                "index": 0,
                "project": str(project),
                "revision_id": revision_id,
                "route": route,
                "n": self.n_for(row, "warm"),
                "changes": "c1" in kinds,
            }
            self.warm_process(
                row,
                fixture,
                spec,
                extra_set,
                lambda: self.fresh(row, template, f"{label}-rerun"),
            )

        if "cold" in kinds or "replay" in kinds:
            if self.args.mode == "timing":
                project = self.fresh(row, template, "warmup")
                spec = {
                    "row": row,
                    "plan": "cold",
                    "kind": "cold-warmup",
                    "index": 0,
                    "project": str(project),
                    "revision_id": revision_id,
                    "route": route,
                }
                self.process_sample(row, fixture, spec, ["discarded"])
            cold(
                1,
                self.n_for(row, "cold") if "cold" in kinds else 1,
                [] if "cold" in kinds else ["discarded"],
            )
        if "warm" in kinds:
            warm(False)
        if "replay" in kinds and cold_job:
            replay(1, self.n_for(row, "replay"), [])
        if not self.rerunning():
            return
        over = self.dispersed(row, kinds)
        if "cold" in over:
            n = self.n_for(row, "cold")
            cold(n + 1, n, ["set2"])
        if {"warm", "c1", "c2"} & set(over):
            warm(True)
        if "replay" in over and cold_job:
            n = self.n_for(row, "replay")
            replay(n + 1, n, ["set2"])

    def add_skip(self, row: str, reason: str, probe: str = "") -> None:
        sample = {
            "protocol_sha256": self.protocol_sha,
            "git_sha": self.sha,
            "git_dirty": self.dirty,
            "host_sha256": self.host_sha,
            "fixture": row,
            "mode": self.args.mode,
            "pilot": bool(self.args.pilot),
            "tag": self.args.tag,
            "skipped": reason,
            "probe_output": probe,
        }
        self._finish(sample, ["skipped"])

    # -- summary ---------------------------------------------------------------------------------

    def summary(self) -> dict[str, Any]:
        rows: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for s in self.samples:
            if s.get("skipped") or "discarded" in s["flags"]:
                continue
            rows[f"{s['fixture']}:{s['kind']}"].append(s)
        out: dict[str, Any] = {}
        for key, samples in sorted(rows.items()):
            judged = "set2" if any("set2" in s["flags"] for s in samples) else None
            good = [
                s
                for s in samples
                if not {"unexpected_outcome", "child_error", "load_rerun"} & set(s["flags"])
                and (judged is None or judged in s["flags"])
            ]
            totals = [s["total_s"] for s in good]
            entry: dict[str, Any] = {
                "n": len(good),
                "judged_set": judged or "set1",
                "flagged": [s["index"] for s in samples if s not in good],
                "blocked": any(
                    "unexpected_outcome" in s["flags"] or "child_error" in s["flags"]
                    for s in samples
                ),
                "x_sha256": sorted({str(s.get("x_sha256")) for s in samples}),
                "certificate_sha256": sorted({str(s.get("certificate_sha256")) for s in samples}),
                "other_min_s": min(
                    (s["other_s"] for s in samples if s.get("other_s") is not None), default=None
                ),
                "other_max_s": max(
                    (s["other_s"] for s in good if s.get("other_s") is not None), default=None
                ),
                "upper_n": sum(1 for s in good if within_upper_bound(s) is not None),
                "upper_misses": [s["index"] for s in good if within_upper_bound(s) is False],
            }
            if totals:
                median = statistics.median(totals)
                entry.update(median_s=median, min_s=min(totals), max_s=max(totals), raw_s=totals)
                at_median = min(good, key=lambda s: abs(s["total_s"] - median))
                entry["split_at_median"] = {
                    **at_median["exclusive_s"],
                    "other": at_median["other_s"],
                }
                spread = (max(totals) - min(totals)) / median if median else 0.0
                entry["dispersion"] = spread
                entry["noisy"] = len(totals) > 1 and spread > (0.10 if median > 1 else 0.20)
            out[key] = entry
        return out

    def partition_upper(self, summary: Mapping[str, Any]) -> dict[str, Any]:
        """Gate P0 (3)'s upper bound, timing mode only (count and profile wrappers inflate other):
        judged on the admitted samples (the statistic's, per row); the setup samples (cold warm-up,
        warm discard, warm separators, a replay row's discarded cold) reported apart, not judged
        (PERF-2-1)."""
        if self.args.mode != "timing":
            return {"judged": False, "line": "n/a", "setup_line": "n/a"}
        n = sum(e["upper_n"] for e in summary.values())
        misses = {k: e["upper_misses"] for k, e in summary.items() if e["upper_misses"]}
        setup = [
            {
                "fixture": s["fixture"],
                "kind": s["kind"],
                "index": s["index"],
                "total_s": s["total_s"],
                "other_s": s["other_s"],
                "within": within_upper_bound(s),
            }
            for s in self.samples
            if "discarded" in s.get("flags", ()) and within_upper_bound(s) is not None
        ]
        over = sum(1 for s in setup if not s["within"])
        missed = sum(len(v) for v in misses.values())
        return {
            "judged": True,
            "rule": "other <= max(10 ms, 5 % of total)",
            "admitted_n": n,
            "admitted_misses": misses,
            "setup": setup,
            "line": "OK" if not missed else f"FAIL({missed}/{n})",
            "setup_line": f"{over}/{len(setup)}",
        }

    def run(self) -> int:
        started = now()
        self.out.mkdir(parents=True, exist_ok=True)
        host = host_document(self.args.core, sys.executable)
        speed, *_ = self.spawn({"plan": "speed"})
        host["speed_index"] = speed
        host_path = self.out / "host.json"
        documents = json.loads(host_path.read_text("utf-8")) if host_path.is_file() else {}
        documents[f"{self.args.mode}-{self.args.tag}"] = host
        host_path.write_text(
            json.dumps(documents, indent=1, sort_keys=True) + "\n", encoding="utf-8"
        )
        self.host_sha = hashlib.sha256(json.dumps(host, sort_keys=True).encode()).hexdigest()
        rows = list(self.fixture_rows())
        for row, fixture in rows:
            self.run_fixture(row, fixture)
            if self.stops:
                break
        summary = self.summary()
        upper = self.partition_upper(summary)
        summary_path = self.out / "summary.json"
        documents = json.loads(summary_path.read_text("utf-8")) if summary_path.is_file() else {}
        documents[f"{self.args.mode}-{self.args.tag}"] = {
            "git_sha": self.sha,
            "protocol_sha256": self.protocol_sha,
            "rows": summary,
            "partition_upper": upper,
            "skipped": self.skipped,
            "stops": self.stops,
        }
        summary_path.write_text(
            json.dumps(documents, indent=1, sort_keys=True) + "\n", encoding="utf-8"
        )
        sampled = len({s["fixture"] for s in self.samples if not s.get("skipped")})
        partition = all((s.get("other_s") is None or s["other_s"] >= 0) for s in self.samples)
        identity = all(
            len(e["x_sha256"]) == 1 and len(e["certificate_sha256"]) == 1 for e in summary.values()
        )
        blocked = [k for k, e in summary.items() if e["blocked"]]
        noisy = sum(1 for e in summary.values() if e.get("noisy"))
        line = (
            f"SUMMARY PERF-P0 sha={self.sha[:12]} protocol={self.protocol_sha[:12]} "
            f"sampled={sampled}/{len(rows)} skipped={','.join(self.skipped) or '-'} "
            f"noisy={noisy} partition={'OK' if partition else 'FAIL'} "
            f"upper={upper['line']} setup_upper={upper['setup_line']} "
            f"identity={'OK' if identity else 'FAIL'} wall={(now() - started) / 1e9:.0f}"
        )
        if blocked:
            line += f" blocked={','.join(blocked)}"
        if self.stops:
            line += f" STOP={self.stops[0][:120]}"
        print(line, flush=True)
        return 1 if (self.stops or blocked or not partition) else 0


# == reports over finished runs ===================================================================


def _without_walls(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {k: _without_walls(v) for k, v in value.items() if not k.endswith("wall_s")}
    if isinstance(value, list):
        return [_without_walls(v) for v in value]
    return value


def compare_counts(first: Path, second: Path) -> int:
    """Gate P0 (6): two count runs' `counts/<mode>-<tag>/` directories, equal but for walls."""
    names = sorted({p.name for p in first.glob("*.json")} | {p.name for p in second.glob("*.json")})
    differing = []
    for name in names:
        a, b = first / name, second / name
        if not (a.is_file() and b.is_file()):
            differing.append(f"{name}:missing")
            continue
        if _without_walls(json.loads(a.read_text("utf-8"))) != _without_walls(
            json.loads(b.read_text("utf-8"))
        ):
            differing.append(name)
    verdict = "PASS" if not differing else "FAIL"
    print(f"{verdict} count identity files={len(names)} differing={','.join(differing) or '-'}")
    return 0 if not differing else 1


def flash_table(counts: Path, key: str = "cold#1", point: str = "drum") -> dict[str, Any]:
    """Gate P0 (7): the native flashes at `point` in `counts`'s `key` entry (PERF-plan §4)."""
    document = json.loads(counts.read_text("utf-8"))[key]
    flashes = [f for f in document["flashes"] if point in f["point"]]
    return {
        "flashes": len(document["flashes"]),
        f"{point}_flashes": len(flashes),
        f"{point}_input_digests": sorted({f["inputs_sha"] for f in flashes}),
        f"{point}_result_digests": sorted({f.get("result", "error") for f in flashes}),
        "pr_calls_per_flash": sorted({f["pr"] for f in flashes}),
        "pr_distinct_per_flash": sorted({f["pr_distinct"] for f in flashes}),
        "tp_per_flash": sorted({f["tp"] for f in flashes}),
        "solve_set_per_flash": sorted({f["solve_set"] for f in flashes}),
        "closures_per_flash": sorted({f["closure"] for f in flashes}),
        "calls": document["calls"],
        "rows": [
            {
                k: f.get(k)
                for k in (
                    "seq",
                    "model",
                    "via",
                    "caller",
                    "point",
                    "inputs_sha",
                    "pr",
                    "pr_distinct",
                    "wall_s",
                )
            }
            for f in document["flashes"]
        ],
    }


#: The digests a sample carries, in the order `identity_across` compares them.
DIGESTS = ("x_sha256", "certificate_sha256", "checks_sha256", "structural_sha256")
#: The bundle-binding digests (PERF-2d-3): required by protocol and route on a sample under
#: `PRESENCE_AMENDMENTS`' rules (`binding_required`, `expected_bound`); compared to each other
#: within a sample (`bundle_unbound`), and `certificate_canonical_sha256` across samples (PERF-2f,
#: `canonical=`).
BOUND = ("certificate_canonical_sha256", "bundle_certificate_sha256")
#: The protocol amendments whose `exempt_protocol_sha256` names the protocols before the rules; the
#: last of them in the protocol governs (PERF-2f dropped PERF-2e-1's protocol from the list).
PRESENCE_AMENDMENTS = ("PERF-2e-2", "PERF-2f")
#: The kinds judged under another's pair (the warm process's extra solves, the cold warm-up).
BASE_KIND = {"warm-discard": "warm", "warm-sep": "warm", "cold-warmup": "cold"}
#: What else must be equal per fixture and kind (codex PERF-2-RES 1: statuses, refusals, outcomes).
VERDICT_FIELDS = ("outcome", "verification_status", "refusal_code")
#: Gate P0 (5)'s existing pins (PERF-plan §4): F5D's x and certificate digests.
IDENTITY_PINS = {
    "F5D:cold": (
        "e83e571c6401a135b923ccd44359accd03eb7c893d2ae7f6137fb93801442af1",
        "11543719d3cf2f41082a0b921f26204cd66a5c6c7a6f31bab8e3cb4eb031f63b",
    )
}


def binding_required(protocol: Mapping[str, Any], sample: Mapping[str, Any]) -> bool:
    """Whether `sample` falls under PERF-2e-2's presence rules: its protocol digest is not one of
    the governing amendment's `exempt_protocol_sha256` (the last of `PRESENCE_AMENDMENTS` in the
    protocol: P0, P1 and PERF-2d's protocols, by digest; never a flag on the sample). A protocol
    without such an amendment requires nothing."""
    governing = [
        a for a in protocol.get("amendments", ()) if a.get("decision") in PRESENCE_AMENDMENTS
    ]
    if governing:
        return sample.get("protocol_sha256") not in governing[-1]["exempt_protocol_sha256"]
    return False


def bundle_unbound(sample: Mapping[str, Any], required: frozenset[str]) -> str | None:
    """Why a sample is not bound to its bundle, none when it is (PERF-2d-3; PERF-2e-2, codex
    PERF-2d-RES: a missing side never passes): `mismatch` when both digests are present and
    unequal; `missing_canonical` or `missing_bundle` when `required` (the sample's `BOUND` set
    by protocol and route, `expected_bound`; empty on an exempt sample) names both and one is
    absent."""
    canonical, held = (sample.get(name) for name in BOUND)
    if canonical is not None and held is not None:
        return "mismatch" if canonical != held else None
    if required >= frozenset(BOUND):
        return "missing_canonical" if canonical is None else "missing_bundle"
    return None


def expected_pairs(protocol: Mapping[str, Any], modes: set[str]) -> dict[str, frozenset[str]]:
    """Every `<row>:<kind>` the protocol registers for a set run in `modes`, with the digests
    each sample of it must carry (PERF-2b; codex PERF-2-RES 1, "presence incl F5D no bundle"):
    none on the external rows (F6, F7) and on a registered refusal (its route returns no result),
    no `structural_sha256` on F5D (the direct route writes no bundle) and on a replay (the
    replay reports a verdict; its rerun's digests are x and certificate), all four otherwise.
    A row registered `skipped`, or restricted to modes none of `modes`, is expected nowhere."""
    pairs: dict[str, frozenset[str]] = {}
    for fixture in protocol["fixtures"]:
        if fixture.get("skipped") or (fixture.get("modes") and not modes & set(fixture["modes"])):
            continue
        for row in fixture.get("rows") or [fixture["id"]]:
            for kind in fixture["kinds"]:
                if fixture["id"] in ("F6", "F7") or "refusal_code" in fixture.get("expected", {}):
                    present: frozenset[str] = frozenset()
                elif fixture["id"] == "F5D" or kind == "replay":
                    present = frozenset(DIGESTS[:3])
                else:
                    present = frozenset(DIGESTS)
                pairs[f"{row}:{kind}"] = present
    return pairs


def expected_bound(protocol: Mapping[str, Any], modes: set[str]) -> dict[str, frozenset[str]]:
    """Per `<row>:<kind>` of `expected_pairs`, the `BOUND` digests a sample under PERF-2e-2's
    rules must carry: `certificate_canonical_sha256` wherever a certificate exists (the pair
    expects `certificate_sha256`), `bundle_certificate_sha256` beside it wherever the route
    writes a bundle (every certifying pair but F5D's direct route, which writes none: a bundle
    digest there fails), neither on the external rows and a refusal."""
    return {
        key: frozenset()
        if "certificate_sha256" not in present
        else frozenset(BOUND[:1] if key.split(":")[0] == "F5D" else BOUND)
        for key, present in expected_pairs(protocol, modes).items()
    }


def sample_status(sample: Mapping[str, Any]) -> str:
    """What one sample is to the identity judges (PERF-5c, codex PERF-5b-RES: one classifier for
    `identity_tokens` and `coverage_tokens`). A skip marker is a `skipped` field or a `skipped`
    flag; a skip's identity has neither kind nor index (`add_skip`: a row registered `skipped`, a
    mode skip, an environment skip of F6/F7). `skip`: a skip marker on a skip identity without an
    outcome; `skipped_required`: a skip marker on a sample with a kind or an index (one the
    declaration requires as a real sample; never coverage); `crashed`: no skip marker, a
    `child_error` or no outcome (never coverage); `skip_outcome`: a skip identity carrying an
    outcome (never coverage); `held`: a real sample."""
    marked = bool(sample.get("skipped")) or "skipped" in sample.get("flags", ())
    skip_id = sample.get("kind") is None and sample.get("index") is None
    outcome = sample.get("outcome")
    if marked and not skip_id:
        return "skipped_required"
    if not marked and outcome in (None, "child_error"):
        return "crashed"
    if skip_id:
        return "skip_outcome" if outcome is not None else "skip"
    return "held"


#: The statuses `identity_tokens` counts as absent (they carry no digests): its PERF-2b rule
#: "skipped and child_error samples count as absent". A `skip_outcome` sample is judged as a real
#: one there (its `<row>:None` pair is unexpected).
ABSENT_STATUSES: Final = frozenset({"skip", "skipped_required", "crashed"})


def identity_across(samples_files: Sequence[Path], protocol: Mapping[str, Any]) -> int:
    """Gate P0 (5), strict, over `samples_files` (`identity_tokens`): the rows and the verdict line
    printed, 0 exactly when the line is `PASS`."""
    tokens, lines = identity_tokens(samples_files, protocol)
    for line in lines:
        print(line)
    return 0 if not any(tokens.values()) else 1


def identity_tokens(
    samples_files: Sequence[Path], protocol: Mapping[str, Any]
) -> tuple[dict[str, list[str]], list[str]]:
    """Gate P0 (5), strict (PERF-2b, codex PERF-2-RES 1): over every sample in `samples_files`
    (any mode, the pilot included), per fixture and kind, one value of each digest
    (`DIGESTS`, the structural one included) and of each verdict field (`VERDICT_FIELDS`); each
    sample carries exactly the digests `expected_pairs` names (and, under PERF-2e-2's rules, the
    `BOUND` digests `expected_bound` names, bound to each other by `bundle_unbound`); every
    expected pair is present and none other; the `BOUND[0]` digest of the samples that require it
    is one value per pair across the samples (PERF-2f; `canonical=`); F5D's x and certificate equal
    their §4 pins. Skipped
    and `child_error` samples carry nothing and count as absent (`sample_status`,
    `ABSENT_STATUSES`). No field is masked. Returns the
    failure tokens by name (an empty list is `-`) and the lines `identity_across` prints, the
    verdict line last."""
    seen: dict[str, set[tuple[str | None, ...]]] = defaultdict(set)
    modes: dict[str, set[str]] = defaultdict(set)
    #: Per pair, each sample's (present digests, required digests): `DIGESTS` always, `BOUND`
    #: on a sample `binding_required` names (PERF-2e-2).
    presence: dict[str, list[tuple[frozenset[str], frozenset[str]]]] = defaultdict(list)
    unbound: set[str] = set()
    #: Per pair, the distinct `certificate_canonical_sha256` of the samples whose `expected_bound`
    #: requires it (codex PERF-2e-RES (1), PERF-2f): the final document must not change across runs.
    canonical: dict[str, set[str]] = defaultdict(set)
    absent = 0
    samples: list[dict[str, Any]] = []
    for path in samples_files:
        for line in path.read_text("utf-8").splitlines():
            s = json.loads(line)
            if sample_status(s) in ABSENT_STATUSES:
                absent += 1
                continue
            kind = BASE_KIND.get(s.get("kind"), s.get("kind"))
            key = f"{s['fixture']}:{kind}"
            seen[key].add(tuple(s.get(name) for name in (*DIGESTS, *VERDICT_FIELDS)))
            modes[key].add(s["mode"])
            samples.append(s | {"_key": key})
    used = set().union(*modes.values()) if modes else set()
    expected, bound = expected_pairs(protocol, used), expected_bound(protocol, used)
    for s in samples:
        key = s["_key"]
        names = (*DIGESTS, *BOUND) if binding_required(protocol, s) else DIGESTS
        required = bound.get(key, frozenset()) if names != DIGESTS else frozenset()
        if bundle_unbound(s, required) is not None:
            unbound.add(key)
        if BOUND[0] in required and s.get(BOUND[0]) is not None:
            canonical[key].add(s[BOUND[0]])
        present = frozenset(name for name in names if s.get(name) is not None)
        presence[key].append((present, expected.get(key, frozenset()) | required))
    missing = sorted(set(expected) - set(seen))
    unexpected = sorted(set(seen) - set(expected))
    differing = sorted(k for k, v in seen.items() if len(v) != 1)
    wrong_presence = sorted(
        k for k, v in presence.items() if k in expected and any(a != b for a, b in v)
    )
    canonical_differing = sorted(k for k, v in canonical.items() if len(v) != 1)
    pinned = sorted(
        k
        for k, pin in IDENTITY_PINS.items()
        if k in seen and {(v[0], v[1]) for v in seen[k]} != {pin}
    )
    lines = []
    for key in sorted(seen):
        x, c, _checks, structural, outcome, *_ = sorted(seen[key], key=repr)[0]
        lines.append(
            f"{key} modes={','.join(sorted(modes[key]))} x={str(x)[:12]} cert={str(c)[:12]} "
            f"structural={str(structural)[:12]} outcome={outcome} distinct={len(seen[key])}"
        )
    tokens = {
        "missing": missing,
        "unexpected": unexpected,
        "differing": differing,
        "presence": wrong_presence,
        "pins": pinned,
        "bundle": sorted(unbound),
        "canonical": [f"{k}[{'|'.join(sorted(canonical[k]))}]" for k in canonical_differing],
    }
    bad = any(tokens.values())
    lines.append(
        f"{'PASS' if not bad else 'FAIL'} identity rows={len(seen)} expected={len(expected)} "
        f"absent_samples={absent} missing={','.join(missing) or '-'} "
        f"unexpected={','.join(unexpected) or '-'} differing={','.join(differing) or '-'} "
        f"presence={','.join(wrong_presence) or '-'} pins={','.join(pinned) or '-'} "
        f"bundle={','.join(tokens['bundle']) or '-'} "
        f"canonical={','.join(tokens['canonical']) or '-'}"
    )
    return tokens, lines


#: The historical deviations `--identity-baseline` tolerates in the strict judge's line, each by
#: the baseline run's `git_sha` (12 digits), the token and its entry, with the reason (codex
#: PERF-R-RES A: an enumerated list named in code; nothing else is tolerated). An entry is
#: tolerated only where the baseline file alone carries it.
BASELINE_DEVIATIONS: Final[Mapping[tuple[str, str, str], str]] = {
    ("3e5620f198fc", "pins", "F5D:cold"): (
        "P1's count-run3: F5D's x and certificate digests drifted from the P0 pins of PERF-plan "
        "§4 with the registry and model-version digests (I4's own move, PERF-2 STOP); the "
        "reconstruction (PERF-2d, benchmarks/perf/reconstruct.py) reaches the pins from it"
    ),
}

#: A sample's identity for `--identity-baseline`'s coverage: mode, row, kind and index (a row's
#: registered or mode skip has neither kind nor index).
SampleId = tuple[str, str, str | None, int | None]


def declared_samples(
    protocol: Mapping[str, Any], mode: str, fixtures: Sequence[str], kinds: Sequence[str]
) -> Counter[SampleId]:
    """Every sample a run `--mode mode --fixture fixtures --kinds kinds` writes when nothing
    fails, repeats included, in `Runner.run_fixture`'s enumeration. Count and profile mode only:
    a timing run's repeats depend on the dispersion and load rules, so they are not declared in
    advance (unsupported, not guessed). An environment skip of F6/F7 is not declared."""
    if mode not in ("count", "profile"):
        raise SystemExit(f"--identity-baseline: unsupported for --mode {mode} (count, profile)")
    declared: Counter[SampleId] = Counter()
    for fixture in protocol["fixtures"]:
        for row in fixture.get("rows") or [fixture["id"]]:
            if fixtures and row not in fixtures and fixture["id"] not in fixtures:
                continue
            modes = fixture.get("modes")
            if fixture.get("skipped") or (modes and mode not in modes):
                declared[(mode, row, None, None)] += 1
                continue
            chosen = [k for k in fixture["kinds"] if not kinds or k in kinds]
            if fixture["id"] in ("F6", "F7", "F5D"):
                declared[(mode, row, "cold", 1)] += 1
                continue
            if "cold" in chosen or "replay" in chosen:
                declared[(mode, row, "cold", 1)] += 1
            if "warm" in chosen:
                declared[(mode, row, "warm-discard", 0)] += 1
                for kind in WARM_ORDER if "c1" in chosen else ("warm",):
                    declared[(mode, row, kind, 1)] += 1
            if "replay" in chosen:
                declared[(mode, row, "replay", 1)] += 1
    return declared


#: The `sample_status` values `coverage_tokens` reports as failures, in the verdict line's order.
COVERAGE_FAILURES: Final = ("crashed", "skipped_required", "skip_outcome")


def coverage_tokens(path: Path, declared: Counter[SampleId]) -> dict[str, list[str]]:
    """`path`'s samples against `declared`: `lost` (a declared sample the file does not hold),
    `extra` (one it holds beyond the declaration), and the `sample_status` failures, never
    coverage: `crashed` (a `child_error` or outcome-less sample), `skipped_required` (a skip
    marker on a sample with a kind or an index), `skip_outcome` (a skip identity carrying an
    outcome); each entry `<file>@<mode>:<row>:<kind>:<index>`. A skip is coverage exactly where the
    declaration expects one (a skip identity, `declared_samples`); elsewhere it is `extra`
    (PERF-5c, codex PERF-5b-RES)."""
    held: Counter[SampleId] = Counter()
    failed: dict[str, list[SampleId]] = {name: [] for name in COVERAGE_FAILURES}
    for line in path.read_text("utf-8").splitlines():
        s = json.loads(line)
        sample: SampleId = (s["mode"], s["fixture"], s.get("kind"), s.get("index"))
        status = sample_status(s)
        if status in ("skip", "held"):
            held[sample] += 1
        else:
            failed[status].append(sample)

    def named(found: Iterable[SampleId]) -> list[str]:
        return sorted(f"{path}@{':'.join(str(part) for part in sample)}" for sample in found)

    return {
        "lost": named((declared - held).elements()),
        "extra": named((held - declared).elements()),
        **{name: named(entries) for name, entries in failed.items()},
    }


def identity_against_baseline(
    baseline: Path,
    heads: Sequence[Path],
    protocol: Mapping[str, Any],
    mode: str,
    fixtures: Sequence[str],
    kinds: Sequence[str],
) -> int:
    """Gate P0 (5) for a head run against a baseline file (PERF-R finding 8b, codex PERF-R-RES A).
    Prints the strict judge's rows and line over the baseline and the heads, unchanged, and then
    one verdict line; 0 exactly when (1) every head holds exactly the samples its run declares
    (`declared_samples` of `mode`, `fixtures`, `kinds`; repeats included, a crash or a removed
    record fails even where the baseline holds the pair; a skip counts only where the declaration
    expects one, `coverage_tokens`), (2) the baseline holds exactly the
    samples of a full run in its own mode, and (3) every token of the strict line is a
    `BASELINE_DEVIATIONS` entry of this baseline that the baseline's own line carries."""
    first = json.loads(baseline.read_text("utf-8").splitlines()[0])
    base_sha, base_mode = str(first.get("git_sha", ""))[:12], first["mode"]
    raw, lines = identity_tokens([baseline, *heads], protocol)
    for line in lines:
        print(line)
    own, _ = identity_tokens([baseline], protocol)
    tolerated, added = [], []
    for token, entries in raw.items():
        for entry in entries:
            if (base_sha, token, entry) in BASELINE_DEVIATIONS and entry in own[token]:
                tolerated.append(f"{token}:{entry}")
            else:
                added.append(f"{token}:{entry}")
    found: dict[str, list[str]] = {name: [] for name in ("lost", "extra", *COVERAGE_FAILURES)}
    for path, declared in (
        (baseline, declared_samples(protocol, base_mode, (), ())),
        *((head, declared_samples(protocol, mode, fixtures, kinds)) for head in heads),
    ):
        for name, entries in coverage_tokens(path, declared).items():
            found[name] += entries
    bad = bool(added) or any(found.values())
    print(
        f"{'PASS' if not bad else 'FAIL'} identity-baseline baseline={base_sha} heads={len(heads)} "
        f"added={','.join(added) or '-'} lost={','.join(found['lost']) or '-'} "
        f"extra={','.join(found['extra']) or '-'} crashed={','.join(found['crashed']) or '-'} "
        f"skipped_required={','.join(found['skipped_required']) or '-'} "
        f"skip_outcome={','.join(found['skip_outcome']) or '-'} "
        f"tolerated={','.join(tolerated) or '-'}"
    )
    return 0 if not bad else 1


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="LINE07 PERF-1 P0 runner")
    parser.add_argument("--child", type=Path)
    parser.add_argument("--protocol", default=str(ROOT / "benchmarks/perf/protocol.json"))
    parser.add_argument("--mode", choices=("timing", "count", "profile"), default="timing")
    parser.add_argument(
        "--pilot",
        action="store_true",
        help="one sample per fixture and kind, outside the statistic",
    )
    parser.add_argument(
        "--smoke",
        action="store_true",
        help="timing mode with N = 1 and the rerun rules, every sample outside the statistic",
    )
    parser.add_argument("--fixture", nargs="*", default=[])
    parser.add_argument("--kinds", nargs="*", default=[])
    parser.add_argument("--out")
    parser.add_argument("--core", type=int, default=2)
    parser.add_argument("--work", default=str(Path.home() / ".cache/line07/perf/work"))
    parser.add_argument(
        "--tag", default="run1", help="names this invocation's work, counts and summary entries"
    )
    parser.add_argument(
        "--capture-points",
        nargs="*",
        default=[],
        help="count mode: preserve each listed point's _flash inputs and results (P2-0a, PERF-2-2)",
    )
    parser.add_argument("--compare-counts", nargs=2, type=Path, metavar=("DIR1", "DIR2"))
    parser.add_argument("--flash-table", type=Path, metavar="COUNTS_JSON")
    parser.add_argument("--identity", nargs="+", type=Path, metavar="SAMPLES_JSONL")
    parser.add_argument(
        "--identity-baseline",
        type=Path,
        metavar="SAMPLES_JSONL",
        help="judge the --identity files as one head run (--mode, --fixture, --kinds as it ran)"
        " against this baseline file (identity_against_baseline)",
    )
    arguments = parser.parse_args(argv)
    if arguments.child is not None:
        return child_main(arguments.child)
    if arguments.compare_counts:
        return compare_counts(*arguments.compare_counts)
    if arguments.identity_baseline is not None:
        if not arguments.identity:
            parser.error("--identity-baseline needs the head run's files as --identity")
        return identity_against_baseline(
            arguments.identity_baseline,
            arguments.identity,
            json.loads(Path(arguments.protocol).read_text("utf-8")),
            arguments.mode,
            arguments.fixture,
            arguments.kinds,
        )
    if arguments.identity:
        return identity_across(
            arguments.identity, json.loads(Path(arguments.protocol).read_text("utf-8"))
        )
    if arguments.flash_table:
        table = flash_table(arguments.flash_table)
        print(json.dumps({k: v for k, v in table.items() if k != "rows"}, sort_keys=True))
        return 0
    if not arguments.out:
        parser.error("--out is required")
    return Runner(arguments).run()


if __name__ == "__main__":
    sys.exit(main())
