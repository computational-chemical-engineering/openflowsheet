"""An isothermal plug flow reactor: n-butane to isobutane, first order and reversible.

Replace this model by your own. Numbers are in SI units: mol/s, K, Pa, m3.
"""

import math

from ofs_unit import serve

GAS_CONSTANT = 8.314462618  # J/(mol K)


class Reactor:
    def __init__(self, opened):
        self.activity = opened.settings["activity"]

    def calculate(self, u):
        normal, iso = u["feed.n.n-butane"], u["feed.n.isobutane"]
        hydrogen = u["feed.n.hydrogen"]
        t, p = u["feed.T"], u["feed.P"]

        forward = self.activity * 0.02 * math.exp(-6000.0 * (1.0 / t - 1.0 / 450.0))  # 1/s
        equilibrium = math.exp(900.0 / t - 1.6)  # isobutane over n-butane
        volume_flow = (normal + iso + hydrogen) * GAS_CONSTANT * t / p  # m3/s
        time = u["volume"] / volume_flow

        # the distance to equilibrium decays exponentially along the tube
        reached = 1.0 - math.exp(-forward * (1.0 + 1.0 / equilibrium) * time)
        converted = reached * (normal * equilibrium - iso) / (1.0 + equilibrium)

        y = {
            "product.n.n-butane": normal - converted,
            "product.n.isobutane": iso + converted,
            "product.n.hydrogen": hydrogen,
            "product.T": t,
            "product.P": p,
        }
        return y, {"conversion": converted / normal if normal > 0 else None}


if __name__ == "__main__":
    serve(Reactor)
