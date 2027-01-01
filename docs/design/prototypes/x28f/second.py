"""X28F-BOUND Revision 2 on the v2 route: the rule of `last.py` and the narrowed routing rule.

    PYTHONPATH=src:.:scripts:tests:tests/x13 python docs/design/prototypes/x28f/second.py \
        <off|all> <starts> <duties in W> [--split 0.5] [--hot]
    ... second.py alone <duties> [--hot]
    ... second.py <off|all> reactors

`<starts>` as in `route.py` (`today`, `eh`, `h`). `off`: the last start without the rule of
`last.py`. Routing (note 4.4): the open assignment stands only where the flash's set is a proper
part of the held set and the flash's tm is below 0, within its tolerance; where that is so at the
end, the point's stability entry takes the flash's tm and the flag. `alone`: the drum on the feed
only, without mixer, splitter and tear: the independent answer of 4.3. `reactors`: the
stoichiometric shift reactor in a loop that returns 0.5 to 0.999 of its outlet, H2O short or over.
"""

from __future__ import annotations

import argparse
import sys
import time
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent)]

import last  # noqa: E402
import route as starts  # noqa: E402

from openflowsheet.application import v2_compiled_run as v2  # noqa: E402

probe, ROUTING, REPORT = starts.probe, v2.V2Problem.phase_routing, v2._phase_report
SETS: list[tuple] = []


@contextmanager
def narrowed():
    """4.4 as Revision 2 states it, with what the point's entry says of it."""
    within: dict[str, float] = {}

    def phase_routing(self, instance, x):
        routed, point = ROUTING(self, instance, x), self.compiled.routed[instance].point
        within.pop(point, None)
        opened = self._assignments.get(instance)
        flash = self.model.discover(point, self.point_inputs(point, x))
        found = {p.phase.render() for p in flash.phases}
        holds = set(self.model.signature(point) or ())
        if opened is None or set(opened.order) != holds or not found < holds:
            return routed
        tm = flash.stability.tm_min
        near = flash.stability.near_threshold and tm is not None and tm < 0.0
        SETS.append((sorted(found), sorted(holds), tm, "stands" if near else "the flash's"))
        if not near:
            return routed
        within[point] = tm
        return replace(routed, assignment=opened)

    def told(problem, result):
        report = REPORT(problem, result)
        if report is None:
            return None
        return replace(report, points=tuple(
            replace(e, phase_stability=replace(
                e.phase_stability, near_threshold=True, tm_min=within[e.point_id]))
            if e.point_id in within else e
            for e in report.points
        ))  # fmt: skip

    v2.V2Problem.phase_routing, v2._phase_report = phase_routing, told
    try:
        yield
    finally:
        v2.V2Problem.phase_routing = ROUTING


def solved(document, letters, which, run):
    """Revision 2's order of starts, a first solve that is refused included (4.1)."""
    starts.held, starts.held_set = (lambda rule="hold": last.full_last(which=which)), narrowed
    SETS.clear()
    last.LOG.clear()
    last.SEEN.update(asked=0, again=0)
    v2._phase_report = REPORT
    try:
        with starts.more_starts(letters):
            return run(document)
    except v2.V2RunRefusedError as refused:
        if letters == "today" or "reactivation_seed_unavailable" not in str(refused):
            raise
        starts.LOG[:] = ["1:refused", "h"]
        with last.full_last(which=which), narrowed():
            return run(document)


def told(document, letters, which, run):
    began = time.process_time()
    try:
        found = solved(document, letters, which, run)
    except Exception as error:  # noqa: BLE001
        return f"RAISED {type(error).__name__}: {str(error)[:120]}"
    state = found.state()
    flows = {k: v for k, v in state.items() if k.startswith(("v@mixed~n", "r@mixed~n"))}
    sums = {s: sum(v for k, v in flows.items() if k[0] == s) for s in "vr"}
    least = min(v for k, v in state.items() if "~n[" in k)
    near = [
        (item.detail["check"], item.detail["value"])
        for item in found.certificate.limitations
        if item.kind == "near_threshold"
    ]
    judged = [f"{ratio:.1e} at {name}" for ratio, name, _, _ in last.LOG]
    return (
        f"{found.result.outcome}/{found.certificate.verification_status} v {sums['v']!r} r "
        f"{sums['r']!r} least {least:.1e} | {' '.join(starts.LOG)} | judged {judged}, one more "
        f"step in {last.SEEN['again']} | sets {SETS} | near {near} | "
        f"{time.process_time() - began:.1f} s"
    )


def alone(document):
    """`document` with the drum on the feed only."""
    keep = {"gas", "drum", "top", "bottom"}
    document["instances"] = [u for u in document["instances"] if u["id"] in keep]
    links = {c["id"]: c for c in document["connections"] if c["id"] in ("f", "v", "l")}
    links["f"]["to"]["instance"] = "drum"
    for link in (links["v"], links["l"]):
        if link["to"]["instance"] not in keep:
            link["to"]["instance"] = "bottom"
    document["connections"] = list(links.values())
    return document


def main():
    ask = argparse.ArgumentParser()
    ask.add_argument("rule", choices=("off", "all", "after", "alone"))
    ask.add_argument("words", nargs="+")
    ask.add_argument("--split", type=float, default=0.5)
    ask.add_argument("--hot", action="store_true")
    o = ask.parse_args()
    if o.words == ["reactors"]:
        import reactors

        for back in (0.5, 0.9, 0.99, 0.999):
            for short in (0.0, 1e-12, 1e-10, 5e-10, 2e-9, 1e-7, -1e-10, -1e-8):
                for make in (reactors.converted, reactors.drowned):
                    made = make(1.0 - short, 1.0, back)
                    end = told(made, "eh", o.rule, reactors.run)
                    print(f"{make.__name__} back {back} short {short:g}: {end}", flush=True)
        return
    probe.SPLIT, probe.T_FEED = o.split, 450.0 if o.hot else probe.T_FEED
    letters, duties = ("today", o.words) if o.rule == "alone" else (o.words[0], o.words[1:])
    for duty in map(float, duties):
        made = probe.document(duty)
        made = starts.turned(made) if o.hot else made
        made = alone(made) if o.rule == "alone" else made
        end = told(made, letters, o.rule, lambda d: v2.run_v2_compiled(
            d, probe.doc.stack({}), probe.F6_COMPILED_V1))  # fmt: skip
        print(f"{duty:.10g} W [{o.rule} {letters}] {end}", flush=True)


if __name__ == "__main__":
    main()
