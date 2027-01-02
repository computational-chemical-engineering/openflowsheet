"""A water-gas shift reactor with a membrane that lets hydrogen through: CO + H2O = CO2 + H2.

The equations have a closed solution: the conversion of CO is of first order, and each component
permeates in proportion to its flow. With z from 0 to 1 along the reactor:

    d n_CO / dz = -Da n_CO            CO and H2O do not permeate
    d n_c / dz  = Da n_CO - s_c n_c   CO2 and H2, permeation number s_c

The gas heats up by the heat of reaction; both outlets have that temperature. Every formula below
also works with complex numbers. `linearize` uses this: the derivative of f to x is the imaginary
part of f(x + ih) / h for a very small h, exact to the last digits (the complex step).
"""

import cmath

from ofs_unit import OutOfRange, serve

COMPONENTS = ("CO", "H2O", "CO2", "H2", "N2", "H2S")
PERMEATE_PRESSURE = 1.0e5  # Pa
HEAT_OF_REACTION = 41200.0  # J per mol of CO
HEAT_CAPACITY = 33.0  # J/(mol K)
STEP = 1e-30


def decayed(x):
    """(1 - exp(-x)) / x, which is 1 at x = 0."""
    if abs(x) > 0.5:
        return (1.0 - cmath.exp(-x)) / x
    term = total = 1.0
    for k in range(2, 20):
        term = -term * x / k
        total += term
    return total


def remaining(entering, made, da, s):
    """The flow at the outlet of a component that is made with `da` and permeates with `s`."""
    return entering * cmath.exp(-s) + made * da * cmath.exp(-da) * decayed(s - da)


def outlets(u):
    """All outputs and the converted CO, for real or complex inputs."""
    n = {c: u.get(f"feed.n.{c}", 0.0) for c in COMPONENTS}
    t, p, volume = u["feed.T"], u["feed.P"], u["volume"]
    total = sum(n.values())
    da = 8.0 * cmath.exp(-6000.0 * (1.0 / t - 1.0 / 650.0)) * volume / total
    permeation = 3.0 * (p / 20.0e5) * volume / total

    converted = n["CO"] * (1.0 - cmath.exp(-da))
    made = {"CO": -converted, "H2O": -converted, "CO2": converted, "H2": converted}
    retentate = {
        "CO": n["CO"] * cmath.exp(-da),
        "H2O": n["H2O"] - converted,
        "CO2": remaining(n["CO2"], n["CO"], da, permeation / 50.0),
        "H2": remaining(n["H2"], n["CO"], da, permeation),
        "N2": n["N2"] * cmath.exp(-permeation / 200.0),
        "H2S": n["H2S"],
    }
    temperature = t + HEAT_OF_REACTION * converted / (HEAT_CAPACITY * total)

    y = {f"retentate.n.{c}": retentate[c] for c in COMPONENTS}
    for c in COMPONENTS:
        through = n[c] + made.get(c, 0.0) - retentate[c] if c in ("CO2", "H2", "N2") else 0.0
        y[f"permeate.n.{c}"] = complex(through)
    y["retentate.T"] = y["permeate.T"] = temperature
    y["retentate.P"] = p - 3000.0 * total**2 * volume
    y["permeate.P"] = complex(PERMEATE_PRESSURE)
    return y, converted


class ShiftReactor:
    def __init__(self, opened):
        missing = sorted({"CO", "H2O", "CO2", "H2"} - set(opened.components))
        if missing:  # N2 and H2S only pass through, so a flowsheet need not have them
            raise ValueError(f"the model needs the components of its reaction: {missing}")
        self.outputs = opened.outputs

    def calculate(self, u):
        y, converted = outlets(u)
        values = {name: y[name].real for name in self.outputs}
        if values["retentate.P"] <= 0.0:
            raise OutOfRange("feed.n_total")  # the pressure drop is above the pressure
        for name, value in values.items():
            if ".n." in name:
                values[name] = max(value, 0.0)  # the roundoff of a difference
        return values, {"converted": converted.real}

    def linearize(self, u):
        y, reports = self.calculate(u)
        slopes = {}
        for name, value in u.items():
            moved, _ = outlets({**u, name: complex(value, STEP)})
            slopes[name] = {output: complex(moved[output]).imag / STEP for output in self.outputs}
        return y, reports, slopes


if __name__ == "__main__":
    serve(ShiftReactor)
