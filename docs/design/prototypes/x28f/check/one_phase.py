"""X28F-DC2, point 3: is the held set the better answer where the three conditions of 4.4 hold?

    PYTHONPATH=src:.:scripts:tests python docs/design/prototypes/x28f/check/one_phase.py <VC> ...

The cold-recycle drum (`tests/f6/probe_cold_recycle.py`, half of the liquid back) on 10 mol/s of EDC
with `VC` mol/s of VC: one component at 0, almost one below 1e-3. The two duties where one phase
ends come from the drum on the feed alone; around each, duties for a small phase of 1e-9 to 1e-6
mol/s (and none). Independent answer: the drum on the feed alone, whose small phase is a straight
line in the duty. Prints the end under today's route and under Revision 2's last start alone (the
hold rule, (g) and the D9 rule from the first start) and where the flash and the held set disagree.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]

import last  # noqa: E402
import second  # noqa: E402

from openflowsheet.application import v2_compiled_run as v2  # noqa: E402

probe = second.probe


def run(document, rule):
    """The vapour and the liquid that leave the drum, the end, the last disagreement, the flag."""
    second.SETS.clear()
    last.LOG.clear()
    v2._phase_report = second.REPORT
    solve = lambda: v2.run_v2_compiled(document, probe.doc.stack({}), probe.F6_COMPILED_V1)  # noqa: E731
    try:
        if rule:
            with last.full_last(), second.narrowed():
                found = solve()
        else:
            found = solve()
    except Exception as error:  # noqa: BLE001
        return None, None, f"RAISED {type(error).__name__}: {str(error)[:60]}", None, None
    state = found.state()
    v, liquid = (sum(x for k, x in state.items() if k.startswith(f"{s}@mixed~n[")) for s in "vl")
    near = [i.detail["value"] for i in found.certificate.limitations if i.kind == "near_threshold"]
    end = f"{found.result.outcome}/{found.certificate.verification_status}"
    return v, liquid, end, [(a, b, f"{tm:.2g}", w) for a, b, tm, w in second.SETS[-1:]], near


def alone(duty):
    return run(second.alone(probe.document(duty)), False)


def edge(which, low, high):
    """The duty where the vapour (0) or the liquid (1) ends: bisection between one that has none
    and one that has some, then the straight line through two duties just inside."""
    for _ in range(40):
        middle = 0.5 * (low + high)
        low, high = (middle, high) if not (alone(middle)[which] or 0.0) > 1e-4 else (low, middle)
    inside = [high + k * 0.5 * (1 if which == 0 else -1) for k in (1, 2)]
    a, b = (alone(q)[which] for q in inside)
    slope = (b - a) / (inside[1] - inside[0])
    return inside[0] - a / slope, slope


def main():
    probe.SPLIT = 0.5
    for word in sys.argv[1:]:
        gas = float(word)
        probe.FEED = {"VC": gas, "EDC": 10.0} if gas else {"EDC": 10.0}
        for which, none, some in ((0, 5e4, 3e5), (1, 6e5, 3e5)):
            duty, slope = edge(which, none, some)
            print(
                f"VC {gas:g}: {'vapour' if which == 0 else 'liquid'} ends at {duty!r} W", flush=True
            )
            for small in (1e-6, 1e-7, 3e-8, 1e-8, 1e-9, 0.0, -1e-7):
                q = duty + small / slope
                ends = []
                for rule in (False, True):
                    found = run(probe.document(q), rule)
                    amount = None if found[0] is None else (found[0], found[1] * 0.5)[which]
                    ends.append(
                        f"{amount if amount is None else f'{amount:.3e}'} {found[2]} "
                        f"{found[3]} near {found[4]}"
                    )
                only = alone(q)
                print(
                    f"  small phase {small:g}: alone {only[which]:.3e} {only[2]} near {only[4]} | "
                    f"today {ends[0]} | last start {ends[1]}",
                    flush=True,
                )


if __name__ == "__main__":
    main()
