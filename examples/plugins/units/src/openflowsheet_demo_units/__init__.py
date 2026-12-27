"""The example plugin's package document (namespace `demo_units`; ADR 0060 D7).

Two descriptors: the unit model `demo_units.pressure_drop` (`pressure_drop.py`) and the property
method `demo_units.water` (`water.py`). The registry calls `package()` while it is being built, so
this module imports only the standard library; the implementations are imported when a run
resolves their factories. Each descriptor's `modules` lists every file its results depend on, so a
change to any of them changes the extension's identity.
"""

from __future__ import annotations

from typing import Any, Final

__all__ = ["PRESSURE_DROP", "WATER", "package"]

NAMESPACE: Final = "demo_units"
VERSION: Final = "0.1.0"


def _port(name: str) -> dict[str, Any]:
    return {
        "name": name,
        "kind": "material",
        "direction": name,
        "multiplicity": 1,
        "subset_fill": False,
        "accepts": ["mat-v1"],
    }


def _row(
    name: str, kind: str, dimension: list[int], statement: str, **index: str
) -> dict[str, Any]:
    return {
        "id": name,
        "accumulation": {"kind": "algebraic"},
        "quantity_kind": kind,
        "dimension": dimension,
        "statement": statement,
        **index,
    }


def _descriptor(
    kind: str, name: str, title: str, module: str, attribute: str, **members: Any
) -> dict[str, Any]:
    return {
        "descriptor_format": "openflowsheet-extension-v1",
        "kind": kind,
        "id": f"{NAMESPACE}.{name}",
        "version": VERSION,
        "title": title,
        "status": "implemented",
        "requires": [],
        "provides": [],
        "limitations": [],
        "platforms": ["any"],
        "pip_extra": None,
        "data_rights": None,
        "implementation": {
            "modules": [
                "openflowsheet_demo_units/__init__.py",
                f"openflowsheet_demo_units/{module}.py",
            ],
            "factory": {
                "module": f"openflowsheet_demo_units.{module}",
                "attribute": attribute,
                "key": None,
            },
        },
        **members,
    }


#: The unit's descriptor; its payload is the unit manifest (ADR 0065 D2).
PRESSURE_DROP: Final = _descriptor(
    "unit_model",
    "pressure_drop",
    "Fixed pressure drop",
    "pressure_drop",
    "build",
    requires=[["conn:mat-v1"]],
    payload={
        "manifest_format": "openflowsheet-unit-manifest-v2",
        "modes": ["steady"],
        "variant_of": None,
        "ports": [_port("inlet"), _port("outlet")],
        "parameters": [
            {
                "name": "dp",
                "quantity_kind": "pressure",
                "structural": False,
                "domain": {"min": 0, "integer": False},
                "manipulable": True,
            }
        ],
        "internal_variables": [],
        "state_points": [],
        "control_volumes": [],
        "rows": [
            _row("mole", "molar_flow", [0, 0, -1, 0, 1, 0, 0], "n_out - n_in = 0", index="carried"),
            _row("drop_p", "pressure", [-1, 1, -2, 0, 0, 0, 0], "P_out - P_in + dp = 0"),
            _row("drop_h", "specific_enthalpy", [2, 0, -2, 0, 0, 0, 0], "h_out - h_in = 0"),
        ],
        "zero_flow_forms": [],
        "zero_holdup_forms": [],
        "reactivation": {"outlet": {"kind": "copy_inlet", "inlet": "inlet"}},
        "t_seed": "first_flowing_inlet",
        "phase_routing": [],
        "heat_ports": [],
        "heat_curve": None,
        "initialization": {"strategy": "upstream_propagation", "notes": "Outlet from inlet."},
        "causal_evaluation": False,
        "semantic_roles": ["valve"],
        "derivatives": [{"output": "residuals", "with_respect_to": ["x"], "method": "analytic"}],
        "execution": {
            "class": "native",
            "derivative_method": "analytic",
            "thread_safety": "thread_safe",
            "cost_class": "cheap",
        },
        "stateful": False,
        "validity": {"domain": {"phases": ["VAPOR", "LIQUID"]}, "limitations": []},
        "coverage": {
            "feed": "vapour",
            "parameters": {"dp": {"value": 50000.0, "unit": "Pa"}},
            "specifications": [],
        },
    },
)

_ITEMS: Final = ("h", "s", "v", "Z", "cp", "lnphi", "Psat", "Tsat")

#: The property method's descriptor (ADR 0063 D1).
WATER: Final = _descriptor(
    "property_method",
    "water",
    "Water by IAPWS-95, from a plugin",
    "water",
    "DELEGATE",
    provides=["conn:mat-v1", *(f"vocab:{item}:1" for item in _ITEMS), "flash:PBETA"],
    payload={
        "family": "helmholtz",
        "phase_models": [{"phase": "LIQUID"}, {"phase": "VAPOR"}],
        "vocabulary": {"items": list(_ITEMS), "version": "vocab-v1"},
        "derivative_orders": {"P": 1, "T": 1, "n": 1},
        "domain_rules": {"domain": "delegate"},
        "required_fields": ["formation", "identity"],
        "attributes_read": [],
        "convention_capability": {"native": "IAPWS95-ref-v1"},
        "max_components": 1,
    },
)


def package() -> dict[str, Any]:
    """The extension package document."""
    return {
        "package_format": "openflowsheet-extension-package-v1",
        "namespace": NAMESPACE,
        "descriptors": [PRESSURE_DROP, WATER],
    }
