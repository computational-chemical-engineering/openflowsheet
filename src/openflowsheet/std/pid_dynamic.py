"""`std.pid.dynamic`, the dynamic variant of `std.pid` (`docs/derivations/F7-rulings.md` R1; design
note F7-refresh 3.3): a P or PI controller in span form with limits, and back-calculation at them.

Ports and choices as `std.pid`. With e = sp - pv, sigma = +1 (`reverse`) or -1 (`direct`),

    K = sigma gain (out_max - out_min) / pv_span,   u = out_bias + K (e + r / tau_i).

Owned: the state `r[i]`, the integral of e (pv's kind times time; `law: pi` only), and the `out`
connection's `<c>~s`. Rows, as in the regime `tracking`:

- `integral` (`law: pi` only): dr/dt = e;
- `pid`: out - u = 0.

At a limit the route writes both (`application.v2_controllers`): `out` is the limit and
dr/dt = e + (tau_i/tau_t) (limit - u) / K, so the integral goes to the value that gives the limit
and the output leaves it at once when the error turns. `tau_t` left out is `tau_i`.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import replace
from typing import Any, Final

from openflowsheet.material.vid import VariableId
from openflowsheet.std import (
    VERSION,
    common_manifest,
    declaration,
    descriptor,
    descriptor_sha256,
    self_sha256,
)
from openflowsheet.std.pid import FROM_PORT
from openflowsheet.std.pid import MANIFEST as STEADY
from openflowsheet.std.pid import MODEL_ID as STEADY_ID
from openflowsheet.units_v2.controller import ACTIONS
from openflowsheet.units_v2.differential import closure, manifest_row, rate, rate_pair
from openflowsheet.units_v2.signals import signal_variable_id
from openflowsheet.units_v2.types import (
    ContributionV2,
    OwnedVariable,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
)

__all__ = ["BUILDERS", "DESCRIPTOR", "MANIFEST", "PidDynamic"]

MODEL_ID: Final = "std.pid.dynamic"


def _quantity(name: str, kind: str, manipulable: bool = False, **domain: Any) -> dict[str, Any]:
    return {
        "name": name,
        "quantity_kind": kind,
        "structural": False,
        "domain": {**domain, "integer": False},
        "manipulable": manipulable,
    }


def _choice(name: str, values: list[str]) -> dict[str, Any]:
    return {**_quantity(name, "dimensionless", values=values), "structural": True}


#: A manifest has no kind for the integral of a port's kind: it is given as of a dimensionless
#: signal. A loop's own column is of `integral(<pv's kind>)`.
INTEGRAL: Final = "integral(dimensionless)"
_STATE: Final = {"symbol": "i", "quantity_kind": INTEGRAL, "dimension": [0, 0, 1, 0, 0, 0, 0]}


def _signal_row(name: str, statement: str, accumulation: Any = None) -> dict[str, Any]:
    """A row of its port's kind; the dimension is bound per loop, as `std.pid`'s."""
    entry = manifest_row(name, "dimensionless", statement, accumulation)
    return {**entry, "quantity_kind": FROM_PORT}


MANIFEST: Final = common_manifest(
    modes=["dynamic"],
    variant_of=STEADY_ID,
    ports=STEADY["ports"],
    parameters=[
        _quantity("sp", FROM_PORT, manipulable=True),
        _quantity("out_min", FROM_PORT),
        _quantity("out_max", FROM_PORT),
        _choice("action", sorted(ACTIONS)),
        _choice("law", ["p", "pi"]),
        _quantity("gain", "dimensionless", min=0),
        _quantity("tau_i", "time", min=0),
        {**_quantity("tau_t", "time", min=0), "default_from": "tau_i"},
        _quantity("pv_span", FROM_PORT, min=0),
        _quantity("out_bias", FROM_PORT),
    ],
    internal_variables=[{"name": "i", "field": "r", "quantity_kind": INTEGRAL}],
    rows=[
        _signal_row(
            "integral",
            "law pi only; tracking: dr/dt = sp - pv; saturated: "
            "dr/dt = sp - pv + (tau_i/tau_t) (out_limit - u)/K",
            {"kind": "state_rate", "state": _STATE},
        ),
        _signal_row(
            "pid",
            "tracking: out - u = 0, u = out_bias + K (sp - pv + r/tau_i), "
            "K = -+ gain (out_max - out_min)/pv_span (direct, reverse); "
            "saturated: out - out_min = 0 | out - out_max = 0",
        ),
    ],
    initialization={"strategy": "none", "notes": "The run's start gives the integral."},
    causal_evaluation=False,
    semantic_roles=["controller"],
    validity={"domain": {}, "limitations": []},
    coverage={"parameters": {}, "specifications": []},
)
#: The declaration's manifest: a choice is no parameter id.
_DECLARED: Final = {
    **MANIFEST,
    "parameters": [p for p in MANIFEST["parameters"] if not p["structural"]],
    "internal_variables": [],
}

DESCRIPTOR: Final = descriptor(
    MODEL_ID,
    "Controller with integral action in time",
    MANIFEST,
    ["openflowsheet/std/pid_dynamic.py", "openflowsheet/std/pid.py"],
    factory=__name__,
    requires=(),
)


class PidDynamic:
    reactivation: Final = MANIFEST["reactivation"]
    t_seed: Final = MANIFEST["t_seed"]
    model_id = MODEL_ID
    version = VERSION
    descriptor_sha256 = descriptor_sha256(DESCRIPTOR)
    self_sha256 = self_sha256(__file__, DESCRIPTOR)

    def __init__(self, parameters: Mapping[str, Any]) -> None:
        self.parameters = dict(parameters)
        self.sigma = ACTIONS[parameters["action"]]
        self.sp, self.gain, self.law = (parameters[k] for k in ("sp", "gain", "law"))
        self.out_min, self.out_max = parameters["out_min"], parameters["out_max"]
        self.out_bias, self.pv_span = parameters["out_bias"], parameters["pv_span"]
        self.tau_i, self.tau_t = parameters["tau_i"], parameters["tau_t"]

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        """D3's declaration; without the integral for `law: p`."""
        (out,) = binding.ports["out"]
        integral = VariableId(tuple(binding.instance.split("/")), "r", ("i",)).render()
        states = (("integral", integral),) if self.law == "pi" else ()
        rows = (*(row for row, _ in states), "pid")
        owned = (*(r for _, r in states), signal_variable_id(out.connection))
        return replace(declaration(self, binding, _DECLARED, rows), owned_variables=owned)

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        (pv,), (out,) = wiring.variables["pv"], wiring.variables["out"]
        sp, low, high, gain, tau, _, span, bias = decl.parameters
        pv_kind, out_kind = wiring.kinds[pv][0], wiring.kinds[out][0]
        sigma = float(self.sigma)
        integrals = decl.owned_variables[:-1]

        def tracking(x: Any, o: Any, p: Any, a: Any) -> Any:
            k = sigma * p[gain] * (p[high] - p[low]) / p[span]
            error = p[sp] - x[pv]
            return x[out] - p[bias] - k * sum((x[r] / p[tau] for r in integrals), error)

        error = rate("integral", lambda x, o, p, a: p[sp] - x[pv], pv_kind)
        return ContributionV2(
            rows=(*(error for _ in integrals), closure("pid", tracking, out_kind)),
            owned_variables=(
                *(OwnedVariable(r, f"integral({pv_kind})", "rate_state") for r in integrals),
                OwnedVariable(out, out_kind, "signal"),
            ),
            parameters=tuple(
                (vid, self.parameters[p["name"]])
                for vid, p in zip(decl.parameters, _DECLARED["parameters"], strict=True)
            ),
            differential_pairs=tuple(rate_pair("integral", r) for r in integrals),
        )


#: D7's factory (`implementation.factory`): model id -> constructor from SI parameters.
BUILDERS: Final[Mapping[str, Callable[[Mapping[str, Any]], PidDynamic]]] = {MODEL_ID: PidDynamic}
