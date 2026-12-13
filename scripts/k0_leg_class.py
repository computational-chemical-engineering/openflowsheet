"""K0b (ADR 0079 D4; design PERF-P2 §7.6a/b; codex K0-RES): a leg's class, fixed from its
environment before the seed's differential runs, never from the differential's outcome.

    python scripts/k0_leg_class.py [--record R.json]   # this environment: prints the class
    python scripts/k0_leg_class.py --dry               # the four CI legs' known environments

The fingerprint is §7.6a's: platform tag, libc, numpy version and its active CPU dispatch (after
`NPY_DISABLE_CPU_FEATURES`), the kernel's compiler, version, flags and processor, and
`KERNEL_SOURCE_SHA256`. The registry `tests/data/k0_fingerprints.json` decides the class:

- `reference`: the fingerprint equals a recorded reference fingerprint. The differential is
  bitwise (`OFS_K0_LEG=reference`), and a failure fails the leg: it is never retried as anything
  else.
- `non-reference`: one of the other legs §7.6b names (macOS arm64, Windows, Linux aarch64). The
  2^-40 comparison binds and a failure fails the leg.
- `unqualified`: any other environment, the reference platform on an unrecorded fingerprint
  included (another glibc, numpy, dispatch, compiler or kernel source). §7.6b binds there ("until
  then 6b applies"); the raw bitwise counts are gathered as diagnostics, and the leg stays
  unqualified pending review: only a registry entry, after review, makes a fingerprint reference.

Prints the class alone on stdout (the CI step reads it); `--record` writes the fingerprint and
the reason as JSON.
"""

from __future__ import annotations

import argparse
import importlib
import json
import platform
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parent.parent
REGISTRY = REPO / "tests" / "data" / "k0_fingerprints.json"
CLASSES = ("reference", "non-reference", "unqualified")
#: The fields a fingerprint is compared on (§7.6a), in this order.
FIELDS = ("platform", "libc", "numpy", "numpy_active_features", "build", "kernel_source_sha256")


def fingerprint() -> dict[str, Any]:
    """This process's fingerprint, with the native module as `OFS_KERNEL=native` would load it."""
    import numpy as np  # noqa: PLC0415 - the dry table needs neither numpy nor the module

    from openflowsheet import kernels  # noqa: PLC0415

    features = importlib.import_module("numpy._core._multiarray_umath").__cpu_features__
    module = kernels.native_module()
    return {
        "platform": kernels.platform_tag(),
        "libc": list(platform.libc_ver()),
        "numpy": np.__version__,
        "numpy_active_features": sorted(k for k, v in features.items() if v),
        "build": dict(module.BUILD_INFO),
        "kernel_source_sha256": module.KERNEL_SOURCE_SHA256,
    }


def registry() -> dict[str, Any]:
    return dict(json.loads(REGISTRY.read_text(encoding="utf-8")))


def classify(found: dict[str, Any], table: dict[str, Any]) -> tuple[str, str]:
    """(class, reason) for a fingerprint under the registry (module docstring)."""
    for entry in table["reference"]:
        if all(found.get(field) == entry["fingerprint"][field] for field in FIELDS):
            return "reference", f"recorded reference fingerprint {entry['id']}"
    if found.get("platform") in table["non_reference_platforms"]:
        return "non-reference", f"{found.get('platform')} is a §7.6b leg"
    differences = [
        (entry["id"], [f for f in FIELDS if found.get(f) != entry["fingerprint"][f]])
        for entry in table["reference"]
    ]
    nearest, fields = min(differences, key=lambda pair: len(pair[1]))
    return (
        "unqualified",
        f"no recorded fingerprint matches ({nearest} differs in {', '.join(fields)})",
    )


def _known_legs(table: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """The CI legs' environments as far as they are known before a run, each built on the
    first reference fingerprint with only what is known to differ changed."""
    base = table["reference"][0]["fingerprint"]
    with_avx512 = sorted(
        [*base["numpy_active_features"], "AVX512F", "AVX512CD", "AVX512_SKX", "AVX512BW"]
    )
    ubuntu = base | {"libc": ["glibc", "2.39"]}
    return [(f"recorded {e['id']}", e["fingerprint"]) for e in table["reference"]] + [
        ("recorded, other kernel sources", base | {"kernel_source_sha256": "0" * 64}),
        ("ubuntu-latest, AVX-512 disabled", ubuntu),
        ("ubuntu-latest, default dispatch", ubuntu | {"numpy_active_features": with_avx512}),
        ("ubuntu-24.04-arm", base | {"platform": "linux-aarch64", "libc": ["glibc", "2.39"]}),
        ("windows-latest", base | {"platform": "win32-amd64", "libc": ["", ""]}),
        ("macos-latest", base | {"platform": "darwin-arm64", "libc": ["", ""]}),
    ]


def dry_table() -> list[tuple[str, str, str]]:
    table = registry()
    return [(name, *classify(found, table)) for name, found in _known_legs(table)]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--record", type=Path, help="write the fingerprint and reason here")
    parser.add_argument("--dry", action="store_true", help="the CI legs' known environments")
    args = parser.parse_args()
    if args.dry:
        for name, leg, reason in dry_table():
            print(f"{name:34s} {leg:14s} {reason}")
        return 0
    found = fingerprint()
    leg, reason = classify(found, registry())
    if args.record is not None:
        args.record.parent.mkdir(parents=True, exist_ok=True)
        document = {"class": leg, "reason": reason, "fingerprint": found}
        args.record.write_text(json.dumps(document, indent=1), encoding="utf-8")
    print(leg)
    print(f"k0_leg_class: {leg} ({reason})", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
