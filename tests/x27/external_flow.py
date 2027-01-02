"""Flowsheets with an external unit for the whole route (X27-WO5): test support.

`package` writes a variant of `examples/external/shift_reactor`: the same closed form with argon in
the place of H2S (no record of H2S is in the repository; both are inert traces in the law), and what
a gate asks of it. `recycle` is the prototype's flowsheet (`docs/design/prototypes/x27/recycle.py`):
feed and recycle -> mixer -> reactor; its retentate -> a separator that keeps `KEEP` -> a splitter
that sends 1 - purge of it back. `alone` is the reactor between feeds and sinks.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parents[2]
for place in ("tests/x13", "tests/x27"):
    sys.path.insert(0, str(ROOT / place))

import unit_support as x13  # type: ignore[import-not-found]  # noqa: E402

from openflowsheet.registry import ExtensionPackage, Registry, discovery  # noqa: E402
from openflowsheet.registry.external import external_descriptor  # noqa: E402

SHIFT: Final = ROOT / "examples" / "external" / "shift_reactor"
GASES: Final = ("CO", "H2O", "CO2", "H2", "N2", "Ar")
FEED: Final = (1.0, 3.0, 0.05, 0.05, 0.02, 1e-6)
KEEP: Final = (1.0, 0.5, 0.1, 1.0, 1.0, 1.0)
T_FEED, P_IN = 620.0, 20e5
UNIT: Final = "R"

#: What a variant adds to the example's model. `{...}` is filled in by `package`.
TAIL: Final = '''

import hashlib
import os
import struct
import sys
import time

OPTIONS = {options!r}


class Variant(ShiftReactor):
    def __init__(self, opened):
        super().__init__(opened)
        self.seed = int(opened.settings["seed"])
        self.asked = {{"calculate": 0, "linearize": 0}}
        self.verifies = os.path.basename(os.getcwd()).endswith("-verifier")

    def faulty(self, kind):
        """The fault of the package, from its call on."""
        self.asked[kind] += 1
        fault = OPTIONS["fault"]
        if fault is None or fault["verifier"] != self.verifies or kind not in fault["in"]:
            return
        if self.asked[kind] < fault["at"] or not os.path.exists(fault["flag"] or __file__):
            return
        while fault["how"] == "hang":
            time.sleep(0.05)
        os._exit(3)

    def noisy(self, u, values):
        eps = OPTIONS["eps"]
        if not eps:
            return values
        given = [float("nan") if v is None else v for v in u.values()]
        bits = struct.pack(f"<{{len(given)}}dq", *given, self.seed)
        found = {{}}
        for name, value in values.items():
            digest = hashlib.sha256(bits + name.encode()).digest()
            draw = 2.0 * int.from_bytes(digest[:6], "big") / 2.0**48 - 1.0
            found[name] = value * (1.0 + eps * draw)
        return found

    def steep(self, u):
        """The prototype's reactor: a share exp(-rate 4.12 / N) of the CO is left, `rate` growing by
        the share `hot` per K above 620 K; fixed shares permeate, and T and P stay."""
        n = {{c: u[f"feed.n.{{c}}"] for c in COMPONENTS}}
        grown = OPTIONS["rate"] * cmath.exp(OPTIONS["hot"] * (u["feed.T"] - 620.0))
        slip = cmath.exp(-grown * 4.12 / sum(n.values()))
        converted = n["CO"] * (1.0 - slip)
        y = {{}}
        for c, sign, share in zip(COMPONENTS, (-1, -1, 1, 1, 0, 0), (0, 0, 0.1, 0.8, 0.02, 0)):
            made = n[c] * slip if c == "CO" else n[c] + sign * converted
            y[f"retentate.n.{{c}}"], y[f"permeate.n.{{c}}"] = made * (1 - share), made * share
        for port in ("retentate", "permeate"):
            y[f"{{port}}.T"], y[f"{{port}}.P"] = complex(u["feed.T"]), complex(u["feed.P"])
        return y, complex(converted)

    def law(self, u):
        """The example's outlets, or those of `steep` with a `rate`, for real or complex inputs. Of
        the components `absent` nothing permeates, and with `empty` nothing at all; a sweep joins
        the permeate."""
        y, converted = outlets(u) if OPTIONS["rate"] is None else self.steep(u)
        for c in COMPONENTS:
            if OPTIONS["empty"] or c in OPTIONS["absent"]:
                y[f"retentate.n.{{c}}"] += y[f"permeate.n.{{c}}"]
                y[f"permeate.n.{{c}}"] = 0.0 * y[f"permeate.n.{{c}}"]
            y[f"permeate.n.{{c}}"] += u.get(f"sweep.n.{{c}}", 0.0)
        return y, converted

    def answer(self, u):
        y, converted = self.law(u)
        values = {{k: max(v.real, 0.0) if ".n." in k else v.real for k, v in y.items()}}
        values = self.noisy(u, values)
        if OPTIONS["empty"]:
            values["permeate.T"] = None
        return values, {{"converted": converted.real}}

    def calculate(self, u):
        self.faulty("calculate")
        return self.answer(u)

    def wrong(self, entry):
        """The factor of an entry of the derivative: off by at most `jerr`."""
        draw = int.from_bytes(hashlib.sha256(entry.encode()).digest()[:6], "big") / 2.0**48
        return 1.0 + OPTIONS["jerr"] * (2.0 * draw - 1.0)

    def linearize(self, u):
        self.faulty("linearize")
        y, reports = self.answer(u)
        slopes = {{}}
        for name, value in u.items():
            if value is None:
                slopes[name] = dict.fromkeys(y, 0.0)
                continue
            moved, _ = self.law({{**u, name: complex(value, STEP)}})
            slopes[name] = {{
                output: complex(v).imag / STEP * self.wrong(output + name)
                for output, v in moved.items()
            }}
        return y, reports, slopes


if __name__ == "__main__":
    serve(Variant)
'''


def package(
    root: Path,
    name: str,
    *,
    eps: float = 0.0,
    exact: bool = True,
    first: str = "retentate",
    absent: Sequence[str] = (),
    empty: bool = False,
    sweep: bool = False,
    rate: float | None = None,
    hot: float = 0.0,
    jerr: float = 0.0,
    fault: Mapping[str, Any] | None = None,
    tail: str = TAIL,
    **members: Any,
) -> Path:
    """A package `example.<name>` below `root`; `members` replace members of the description."""
    place = root / name
    place.mkdir()
    place.joinpath("ofs_unit.py").write_bytes((SHIFT / "ofs_unit.py").read_bytes())
    source = (SHIFT / "model.py").read_text("utf-8").replace("H2S", "Ar")
    source = source[: source.index('if __name__ == "__main__"')]
    options: dict[str, Any] = {"eps": eps, "absent": list(absent), "empty": empty}
    options |= {"rate": rate, "hot": hot, "jerr": jerr}
    options["fault"] = fault and {"verifier": False, "flag": None, "at": 1, **fault}
    place.joinpath("model.py").write_text(source + tail.format(options=options), "utf-8")
    document = json.loads((SHIFT / "external-unit.json").read_text("utf-8").replace("H2S", "Ar"))
    document |= {"id": f"example.{name}", "repeatability": max(eps, 1e-10)}
    document["element_defect"] = max(10 * eps, 1e-9)
    if not exact:
        document["derivatives"] = {"method": "none"}
    if sweep:
        feed = document["ports"][0]
        feed["zero_flow"] = "accepted"
        document["ports"].append({**feed, "name": "sweep", "presence": "optional"})
        document["nominal"]["n_total"]["sweep"] = 1.0
    document["ports"].sort(key=lambda p: (p["direction"] == "outlet", p["name"] != first))
    document["parameters"].append(
        {
            "name": "seed",
            "quantity_kind": "dimensionless",
            "default": 0.0,
            "movable": False,
            "integer": True,
            "data_range": None,
            "call_range": {"min": 0.0, "max": 1e6},
        }
    )
    document |= members
    place.joinpath("external-unit.json").write_text(json.dumps(document), "utf-8")
    return place


def registry(root: Path, places: Iterable[Path]) -> Registry:
    """The built-in tables and the packages `places` below `root`."""
    descriptors = [external_descriptor(place / "external-unit.json", root) for place in places]
    document = {
        "package_format": "openflowsheet-extension-package-v1",
        "namespace": "example",
        "descriptors": descriptors,
    }
    given = ExtensionPackage("x27-external", "1.0.0", "example", root.resolve(), document)
    built = Registry.build(builtin_tables=discovery.builtin_tables(), packages=[given])
    assert built.quarantined == (), built.quarantined
    return built


def number(value: float, kind: str = "dimensionless", unit: str = "1") -> dict[str, Any]:
    return dict(x13.quantity(kind, unit, value))


def reactor(model: str, *, volume: float = 1.0, seed: int = 0) -> dict[str, Any]:
    parameters = {"volume": number(volume, "volume", "m3"), "seed": number(float(seed))}
    return dict(x13.instance(UNIT, model, "other", parameters))


def joined(name: str, source: tuple[str, str], target: tuple[str, str]) -> dict[str, Any]:
    return {
        "id": name,
        "kind": "material",
        "from": dict(zip(("instance", "port"), source, strict=True)),
        "to": dict(zip(("instance", "port"), target, strict=True)),
        "definition": "fluid",
    }


def sheet(
    instances: Sequence[Mapping[str, Any]],
    connections: Sequence[Mapping[str, Any]],
    feeds: Mapping[str, tuple[Sequence[float], float]],
    specifications: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """A revision of `GASES` at `P_IN`: each feed's id -> (flows in mol/s, T); its stream is the
    connection from it."""
    document = x13.document("std.sink", GASES, [], P_IN)
    given = {
        name: {"t_spec": number(t, "temperature", "K"), "p_spec": number(P_IN, "pressure", "Pa")}
        for name, (_, t) in feeds.items()
    }
    document["instances"] = [
        *(x13.instance(name, "std.feed", "feed", p) for name, p in given.items()),
        *instances,
    ]
    document["connections"] = [*connections]
    stream = {c["from"]["instance"]: c["id"] for c in connections}
    flows = [
        x13.specification(
            f"n_{name}_{c}", {"variable": amount(stream[name], c)}, "molar_flow", "mol/s", n
        )
        for name, (amounts, _) in feeds.items()
        for c, n in zip(GASES, amounts, strict=True)
    ]
    document["specifications"] = [*flows, *specifications]
    return dict(document)


def amount(stream: str, component: str) -> str:
    return f"{stream}@{x13.SUBSTREAM}~n[{component}]"


def sink(name: str) -> dict[str, Any]:
    return dict(x13.instance(name, "std.sink", "product_sink", {}))


def alone(
    unit: Mapping[str, Any],
    feed: Sequence[float] = FEED,
    specifications: Sequence[Mapping[str, Any]] = (),
    sweep: Sequence[float] | None = None,
) -> dict[str, Any]:
    """The reactor between feeds and sinks; a `sweep` of these flows is connected when given."""
    connections = [
        joined("F", ("f", "outlet"), (UNIT, "feed")),
        joined("RET", (UNIT, "retentate"), ("k1", "inlet")),
        joined("PER", (UNIT, "permeate"), ("k2", "inlet")),
    ]
    instances = [unit, sink("k1"), sink("k2")]
    feeds = {"f": (feed, T_FEED)}
    if sweep is not None:
        connections.append(joined("SWE", ("g", "outlet"), (UNIT, "sweep")))
        feeds["g"] = (sweep, T_FEED)
    return sheet(instances, connections, feeds, specifications)


def law(t: float, p: float, n: Sequence[float], volume: float = 1.0) -> dict[str, float]:
    """The closed form of the example, by output name."""
    sys.path.insert(0, str(SHIFT))
    import model  # type: ignore[import-not-found]  # noqa: PLC0415

    u = {f"feed.n.{c}": v for c, v in zip(model.COMPONENTS, n, strict=True)}
    found, _ = model.outlets({**u, "feed.T": t, "feed.P": p, "volume": volume})
    return {name.replace("H2S", "Ar"): complex(v).real for name, v in found.items()}


def passes(purge: float, count: int, feed: Sequence[float] = FEED) -> list[float]:
    """The recycle after `count` passes round the loop at `T_FEED`, from none."""
    back = [0.0] * len(GASES)
    for _ in range(count):
        out = law(T_FEED, P_IN, [n + r for n, r in zip(feed, back, strict=True)])
        left = [out[f"retentate.n.{c}"] for c in GASES]
        back = [(1.0 - purge) * k * n for k, n in zip(KEEP, left, strict=True)]
    return back


def recycle(
    unit: Mapping[str, Any],
    purge: float,
    feed: Sequence[float] = FEED,
    given: Sequence[float] | None = None,
) -> dict[str, Any]:
    """The prototype's flowsheet; both outlets of the separator and the recycle are at `T_FEED`.
    The recycle's hint is `given`, else the prototype's start, two passes."""
    fixed = {c: number(k) for c, k in zip(GASES, KEEP, strict=True)}
    pressures = {name: number(P_IN, "pressure", "Pa") for name in ("p_top", "p_bottom")}
    instances = [
        x13.instance("m", "std.mixer", "mixer", {}),
        unit,
        x13.instance(
            "sep", "std.component_separator", "separator", {"split_top": fixed, **pressures}
        ),
        x13.instance("sp", "std.splitter", "splitter", {"split_fraction": number(1.0 - purge)}),
        *map(sink, ("k1", "k2", "k3")),
    ]
    connections = [
        joined("F", ("f", "outlet"), ("m", "inlet")),
        joined("S", ("m", "outlet"), (UNIT, "feed")),
        joined("RET", (UNIT, "retentate"), ("sep", "inlet")),
        joined("PER", (UNIT, "permeate"), ("k1", "inlet")),
        joined("TOP", ("sep", "top"), ("sp", "inlet")),
        joined("BOT", ("sep", "bottom"), ("k2", "inlet")),
        joined("REC", ("sp", "outlet"), ("m", "inlet")),
        joined("PUR", ("sp", "outlet"), ("k3", "inlet")),
    ]
    back = passes(purge, 2, feed) if given is None else given
    next(c for c in connections if c["id"] == "REC")["initialization_hint"] = hinted(
        "REC", back, P_IN
    )
    cooled = [
        x13.specification(
            f"t_{stream}",
            {"derived": "T", "version": "1.0.0", "stream": stream},
            "temperature",
            "K",
            T_FEED,
        )
        for stream in ("TOP", "BOT")
    ]
    return sheet(instances, connections, {"f": (feed, T_FEED)}, cooled)


def hinted(stream: str, flows: Sequence[float], p: float) -> dict[str, Any]:
    """An `initialization_hint` of `stream` at `T_FEED`."""
    given = {
        amount(stream, c): number(n, "molar_flow", "mol/s")
        for c, n in zip(GASES, flows, strict=True)
    }
    given[f"{stream}~T"] = number(T_FEED, "temperature", "K")
    return given | {f"{stream}~P": number(p, "pressure", "Pa")}


def chain(
    units: Sequence[str],
    plan: Sequence[int],
    model: str,
    feed: Sequence[float] = FEED,
    back: bool = False,
) -> dict[str, Any]:
    """Reactors `units` in series by their retentates, declared in the order `plan`; each permeate
    goes to a sink. With `back` the last retentate returns through a splitter, which takes half of
    it out, and a mixer, which the feed joins."""
    made = [{**reactor(model, volume=0.5), "id": name} for name in units]
    connections = [joined("F", ("f", "outlet"), ("m", "inlet") if back else (units[0], "feed"))]
    if back:
        connections.append(joined("S", ("m", "outlet"), (units[0], "feed")))
    ends = [*((name, "feed") for name in units[1:]), ("sp" if back else "k0", "inlet")]
    for k, (name, end) in enumerate(zip(units, ends, strict=True)):
        connections += [
            joined(f"RET{k}", (name, "retentate"), end),
            joined(f"PER{k}", (name, "permeate"), (f"p{k}", "inlet")),
        ]
    instances = [*(made[i] for i in plan), *(sink(f"p{k}") for k in range(len(units))), sink("k0")]
    if back:
        instances += [
            x13.instance("m", "std.mixer", "mixer", {}),
            x13.instance("sp", "std.splitter", "splitter", {"split_fraction": number(0.5)}),
        ]
        torn = joined("REC", ("sp", "outlet"), ("m", "inlet"))
        torn["initialization_hint"] = hinted("REC", [0.3 * n for n in feed], P_IN)
        connections += [torn, joined("PUR", ("sp", "outlet"), ("k0", "inlet"))]
    return sheet(instances, connections, {"f": (feed, T_FEED)})


def ring(
    model: str, mixers: int, count: int = 2, share: float = 0.0, feed: Sequence[float] = FEED
) -> dict[str, Any]:
    """`count` reactors with a sweep, each fed by F0, F1, ...; the permeate of each is the sweep of
    the next one and that of the last the sweep of the first: a closed ring. `mixers` of its
    connections get a splitter, which takes half out (nothing else leaves the ring), and a mixer,
    which fresh nitrogen joins; the stream from the first mixer is torn, its hint being this
    nitrogen with `share` mol/s of CO2 and of H2."""
    names = [f"E{k}" for k in range(count)]
    instances = [{**reactor(model, volume=0.3), "id": name} for name in names]
    connections, feeds = [], {}
    for k, name in enumerate(names):
        feeds[f"f{k}"] = (feed, T_FEED)
        into = (names[(k + 1) % count], "sweep")
        connections += [
            joined(f"F{k}", (f"f{k}", "outlet"), (name, "feed")),
            joined(f"RET{k}", (name, "retentate"), (f"k{k}", "inlet")),
        ]
        instances.append(sink(f"k{k}"))
        if k < mixers:
            instances += [
                x13.instance(f"m{k}", "std.mixer", "mixer", {}),
                x13.instance(f"s{k}", "std.splitter", "splitter", {"split_fraction": number(0.5)}),
                sink(f"q{k}"),
            ]
            connections += [
                joined(f"OUT{k}", (f"s{k}", "outlet"), (f"q{k}", "inlet")),
                joined(f"BACK{k}", (f"s{k}", "outlet"), (f"m{k}", "inlet")),
                joined(f"G{k}", (f"g{k}", "outlet"), (f"m{k}", "inlet")),
            ]
            feeds[f"g{k}"] = ([0.0, 0.0, 0.0, 0.0, 0.5, 0.0], T_FEED)
            mixed = joined(f"W{k}", (f"m{k}", "outlet"), into)
            if k == 0:
                gas = [0.0, 0.0, share, share, 0.5, 0.0]
                mixed["initialization_hint"] = hinted("W0", gas, 1e5)
            connections.append(mixed)
            into = (f"s{k}", "inlet")
        connections.append(joined(f"PER{k}", (name, "permeate"), into))
    return sheet(instances, connections, feeds)
