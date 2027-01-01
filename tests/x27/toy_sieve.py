"""A test-only unit with a block of its own (X27-WO2): `x.toy_sieve`, `x.toy_external`, and their
registry. The two are one unit; the second's manifest says `external_process`, so only it may have a
tolerance above its kind's (X27-FIX3, M1).

One inlet, two outlets of the inlet's composition, pressure and enthalpy. The block gives the
first outlet's flows, n_1,c = n_c s, by the nonlinear law s = 1 / (1 + N P0 / (capacity P)), with N
the inlet's total flow, 1 mol/s in `capacity`, and P0 = 1e5 Pa. Rows: `toy_n[<c>]` (n_1,c minus the
block's output, at the unit's own `tolerance` when that is above 0), `toy_b[<c>]` (the balance) and
the copies of P and h. `noise` is a relative error of the answer, a function of the exact inputs.
"""

from __future__ import annotations

import functools
import hashlib
import struct
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any, Final

from openflowsheet.compile.spec import DomainError
from openflowsheet.registry import ExtensionPackage, Registry, discovery
from openflowsheet.std import (
    VERSION,
    common_manifest,
    declaration,
    descriptor,
    descriptor_sha256,
    dimension,
    material_port,
    row_entry,
    self_sha256,
    stream,
)
from openflowsheet.units_v2.types import (
    ContributionV2,
    UnitBinding,
    UnitDeclaration,
    WiringV2,
    algebraic_row,
)

MODEL_ID: Final = "x.toy_sieve"
EXTERNAL_ID: Final = "x.toy_external"
P0: Final = 1.0e5


def _parameter(name: str) -> dict[str, Any]:
    return {
        "name": name,
        "quantity_kind": "dimensionless",
        "structural": False,
        "domain": {"min": 0, "max": 1, "integer": False},
        "manipulable": False,
    }


MANIFEST: Final = common_manifest(
    ports=[
        material_port("inlet", "inlet"),
        {**material_port("outlet", "outlet"), "multiplicity": 2},
    ],
    parameters=[_parameter(name) for name in ("capacity", "noise", "tolerance")],
    rows=[
        row_entry("toy_n", "molar_flow", "n_1 - f(n, P) = 0", "port"),
        row_entry("toy_b", "molar_flow", "n_1 + n_2 - n = 0", "port"),
        row_entry("toy_p", "pressure", "P_out_j - P_in = 0", "port"),
        row_entry("toy_h", "specific_enthalpy", "h_out_j - h_in = 0", "port"),
    ],
    reactivation={"outlet": {"kind": "copy_inlet", "inlet": "inlet"}},
    initialization={"strategy": "upstream_propagation", "notes": "Each outlet from the inlet."},
    causal_evaluation=False,
    semantic_roles=["splitter"],
    coverage={"feed": "vapour", "parameters": {}, "specifications": []},
)
EXTERNAL: Final = {
    **MANIFEST,
    "execution": {**MANIFEST["execution"], "class": "external_process"},
}
DESCRIPTOR: Final = descriptor(MODEL_ID, "Toy", MANIFEST, ["toy_sieve.py"], factory=__name__)
EXTERNAL_DESCRIPTOR: Final = descriptor(
    EXTERNAL_ID, "External toy", EXTERNAL, ["toy_sieve.py"], factory=__name__
)


class SieveBlock:
    """The law of the module docstring with its exact Jacobian; inputs n_c, then P."""

    def __init__(self, block_id: str, components: int, capacity: float, noise: float) -> None:
        self.block_id = block_id
        self.input_ids = (*(f"n{k}" for k in range(components)), "P")
        self.output_ids = tuple(f"n{k}" for k in range(components))
        self.capacity, self.noise = capacity, noise

    def jacobian_pattern(self) -> tuple[tuple[int, int], ...]:
        return tuple(
            (i, j) for i in range(len(self.output_ids)) for j in range(len(self.input_ids))
        )

    def _share(self, inputs: Sequence[Any]) -> Any:
        *n, p = inputs
        if not p.real > 0.0:
            raise DomainError("the pressure is not above 0")
        return 1.0 / (1.0 + sum(n) * P0 / (self.capacity * p))

    def _error(self, inputs: Sequence[float], k: int) -> float:
        """Uniform in +-`noise`, from the bits of the inputs."""
        if self.noise == 0.0:
            return 0.0
        digest = hashlib.sha256(struct.pack(f"<{len(inputs)}dq", *inputs, k)).digest()
        return self.noise * (2.0 * int.from_bytes(digest[:6], "big") / 2.0**48 - 1.0)

    def values(self, inputs: Sequence[Any]) -> Sequence[Any]:
        share = self._share(inputs)
        return [n * share * (1.0 + self._error(inputs, k)) for k, n in enumerate(inputs[:-1])]

    def jacobian(self, inputs: Sequence[float]) -> Sequence[tuple[int, int, float]]:
        *n, p = inputs
        share, ratio = self._share(inputs), P0 / (self.capacity * p)
        by_flow, by_p = -(share**2) * ratio, share**2 * ratio * sum(n) / p
        found = []
        for i, flow in enumerate(n):
            found += [(i, j, flow * by_flow + (share if i == j else 0.0)) for j in range(len(n))]
            found.append((i, len(n), flow * by_p))
        return found


class ToySieve:
    reactivation: Final = MANIFEST["reactivation"]
    t_seed: Final = MANIFEST["t_seed"]
    model_id = MODEL_ID
    version = VERSION
    descriptor_sha256 = descriptor_sha256(DESCRIPTOR)
    self_sha256 = self_sha256(__file__, DESCRIPTOR)
    #: A test's change of the contribution.
    altered: Callable[[ContributionV2], ContributionV2] = staticmethod(lambda given: given)

    def __init__(self, parameters: Mapping[str, float]) -> None:
        self.capacity, self.noise = parameters["capacity"], parameters["noise"]
        self.tolerance = parameters["tolerance"] or None

    def declare(self, binding: UnitBinding) -> UnitDeclaration:
        carried = binding.ports["inlet"][0].carried
        rows = [f"{row}[{c}]" for row in ("toy_n", "toy_b") for c in carried]
        rows += [f"{row}[{j}]" for row in ("toy_p", "toy_h") for j in (1, 2)]
        return declaration(self, binding, MANIFEST, rows)

    def contribute(
        self, decl: UnitDeclaration, wiring: WiringV2, material: Any, mode: str
    ) -> ContributionV2:
        into = stream(wiring.material["inlet"][0])
        outs = [stream(c) for c in wiring.material["outlet"]]

        def made(k: int) -> Any:
            return lambda x, o, p, a: x[outs[0].amounts[k]] - o[f"ext.n{k}"]

        def balance(k: int) -> Any:
            return lambda x, o, p, a: (
                x[outs[0].amounts[k]] + x[outs[1].amounts[k]] - x[into.amounts[k]]
            )

        def copy(j: int, field: str) -> Any:
            return lambda x, o, p, a: x[getattr(outs[j], field)] - x[getattr(into, field)]

        count = len(into.amounts)
        builds = [made(k) for k in range(count)] + [balance(k) for k in range(count)]
        builds += [copy(j, field) for field in ("pressure", "h") for j in (0, 1)]
        kinds = ["molar_flow"] * (2 * count) + ["pressure"] * 2 + ["specific_enthalpy"] * 2
        own = [self.tolerance] * count + [None] * (count + 4)
        block = SieveBlock(f"{decl.instance}#ext", count, self.capacity, self.noise)
        return ToySieve.altered(
            ContributionV2(
                rows=tuple(
                    algebraic_row(row, build, kind, dimension(kind), tolerance)
                    for row, build, kind, tolerance in zip(
                        decl.rows, builds, kinds, own, strict=True
                    )
                ),
                parameters=tuple(
                    zip(
                        decl.parameters,
                        (self.capacity, self.noise, self.tolerance or 0.0),
                        strict=True,
                    )
                ),
                blocks=(block,),
                block_inputs={block.block_id: (*into.amounts, into.pressure)},
            )
        )


class ToyExternal(ToySieve):
    model_id = EXTERNAL_ID
    descriptor_sha256 = descriptor_sha256(EXTERNAL_DESCRIPTOR)
    self_sha256 = self_sha256(__file__, EXTERNAL_DESCRIPTOR)


BUILDERS: Final[Mapping[str, Callable[[Mapping[str, float]], ToySieve]]] = {
    MODEL_ID: ToySieve,
    EXTERNAL_ID: ToyExternal,
}


@functools.cache
def registry() -> Registry:
    """The built-in tables and the two toys."""
    package = ExtensionPackage(
        distribution="x27-toy",
        distribution_version="1.0.0",
        entry_point="x",
        import_root=Path(__file__).resolve().parent,
        document={
            "package_format": "openflowsheet-extension-package-v1",
            "namespace": "x",
            "descriptors": [DESCRIPTOR, EXTERNAL_DESCRIPTOR],
        },
    )
    built = Registry.build(builtin_tables=discovery.builtin_tables(), packages=[package])
    assert built.quarantined == (), built.quarantined
    return built
