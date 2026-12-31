"""The wheel's data at a release candidate: RC item `WHEEL-DATA` of the standing release procedure.

RP (`docs/derivations/release-procedure.md`) §3.6 moves V03.A17's ship-set and E01-data
inspection and V03.A19's fresh-venv probe out of the per-release script `scripts/v03_rc.py`
(step 17e) into this one, so that the item's script is a standing owner (§3.3). The checks and
their ids are 17e's; `scripts/v03_rc.py` itself is legacy and unchanged.

At `--commit C` (the checkout must be at C):

- `wheel.built`: `scripts/t08_dist.py --commit C` exits 0 and its record passes, so the wheel is
  T08.A43's, built from `git archive` of C. Step 3 judges T08.A43 itself on CI; here the build is
  only the input to the checks below.
- `a17.ship_set`: the wheel holds each ship-set file of `benchmarks/v03/registration.json` once,
  at `openflowsheet/_data/<path>`, with the repository's SHA-256; `a17.e01_data`: E01's seven data
  files of `docs/e01-data-licences.json` once each, with the recorded SHA-256;
  `a17.no_repository_only_file`: no member ends in a registered repository-only path.
- `a19.fresh_venv`: a fresh venv, `requirements.lock`, then the wheel with `--no-deps`, and the
  two probes, each exit 0; `a19.site_packages`, `a19.a` … `a19.d`: V03.A19 (a)–(d) from the probe
  run in that venv with `-I` from an empty directory; (c) equals the checkout's answers bitwise
  (every float as `float.hex`); `a19.probe_outputs`: both probe documents exist.

With `--f1-f3`, RC item `WHEEL-F1-F3` (line 0.5's design note `docs/briefs/REL050-line-0.5.md`
D-5): the installed package *uses* F1's and F3's package data, which neither a v1 solve nor a
replay reads, so a runtime file read from a repository path, or left undeclared, would otherwise
ship broken and pass every other step.

- `wheel.built` (WF-1): as above.
- `f1f3.probes` (WF-2): the probe runs in a fresh venv (`requirements.lock`, then the wheel
  `--no-deps`) with `-I` from an empty directory, importing from `site-packages`, and once in the
  checkout at C, importing from its `src/`; both exit 0 and find no entry point in group
  `openflowsheet.extensions` (WF-3 compares built-in registries only).
- `f1.registry_sha256` (WF-3): `list_capabilities()` through the Python binding of a fresh
  in-memory project returns a `CapabilityPage` in both, and the two `registry_sha256` are equal
  64-hex strings.
- `f3.legacy_records` (WF-4, as restated by the design-lane review REL050-R, Ruling 1): on each
  side, `search_records(limit=200)` through `next_cursor` to the end, in at most ceil(N/200) + 1
  pages, gives only items whose `store` is `legacy`, and their sorted `(id, record_sha256)` list
  equals the sorted `(id, sha256)` list of the index records over that side's files. Both lists
  are read here from `src/openflowsheet/records/legacy_index.json` in `git archive` of C, not
  through the code under test. The checkout's files are every entry of `files` (N records); the
  installed side's are those whose `path` P is package data at C, `openflowsheet/_data/P` being a
  key of `scripts/t08_dist.py`'s `expected_package_files` (N_pkg records). N >= 1 and N_pkg >= 1.
  The sides differ by ADR 0061 D8: a legacy file that is not package data is not available in a
  wheel and contributes no records. The probe itself stops after `PROBE_MAX_PAGES` pages and
  records `pagination did not end`, so a cursor that never ends fails the check instead of
  hanging it.
- `f4.composed_identity` (LINE07 slice note §9 risk 4, F4-WO2): on each side, the process
  registry's `COMPOSED_PROBE` descriptor (`composed.iapws95-v1`): its `descriptor_sha256` and
  `self_sha256` are 64-hex strings, equal between the installed package and the checkout, so a
  descriptor file, a schema or an implementation module missing from the wheel, or hashing
  differently there, fails by name.

With `--f2`, RC item `WHEEL-F2` (line 0.6's design note `docs/briefs/REL060-line-0.6.md` D-5):
the installed package *uses* F2's data on the v2 route (its schemas, the legacy index the
lowering reads), which neither a v1 solve nor a replay reaches. No floating point is compared.

- `wheel.built` (WV-1): as above.
- `f2.inputs`: the script writes, in the checkout at C, for each R of `F2_STATES` the v1 document
  (`scripts/corpus_identity.py` `revision_document`) and its raised v2 document, and N, the raised
  `g8/SYN-001-T06-NET02` with `materials.thermal_coordinate` `h_mass`; each raised document has
  `schema_version` 2 and N differs from its source only at `/materials/thermal_coordinate`. The
  SHA-256 of each document's canonical bytes is recorded. Both probes read these as data.
- `f2.probes` (WV-2): as WF-2, both probes with `F2_THREADS` = 1 (each probe records them).
- `f2.v2_runs_as_v1` (WV-3): on each side, each document committed in a fresh in-memory project
  gives `committed` and `READY_FOR_SIMULATION`, its `default` solve `CONVERGED`, and the run
  manifest's `artifact_r0_sha256` and `artifacts` of v2 equal v1's (ADR 0062 D8).
- `f2.r0_registered` (WV-4): on each side, each R's v2 `artifact_r0_sha256` equals F0's
  registered M3 of `benchmarks/f0/corpus.json` at C, read by `git show`, not through the code
  under test.
- `f2.refusal` (WV-5): on each side, `check_admission(revision=N)` raises `revision_unsupported`
  with `detail.unbound` exactly `F2_REFUSAL`, and the base's v2 document is admitted.

With `--x17`, RC item `WHEEL-X17` (line 0.7's design note `docs/briefs/REL070-line-0.7.md` D-4):
`get_stream_table(transport=True)` on the installed wheel. Its data was once read without being
declared, and the wheel raised `FileNotFoundError` where the checkout answered (X17 review M1). No
number is compared with a tolerance.

- `wheel.built` (WX-1): as above.
- `x17.inputs`: the script writes, in the checkout at C, the two documents both probes read as
  data. State `a`: `X17_PACKAGED` with its components declared in `X17_COMPONENTS`' order, every
  pressure 1.0e6 Pa and the temperature of S2 and S3 240 K; its records are package data. State
  `b`: `X17_UNPACKAGED`, unchanged; its record file `X17_RECORDS` is not package data, so an
  installed package refuses there by design (DECISION X17-FIX-1). `a` differs from its registered
  document only in those members.
- `x17.probes` (WX-2): as WV-2, with CoolProp made unimportable on both sides before the first
  `openflowsheet` import; each probe records what `import CoolProp` then raised.
- The *part* of a state on a side is the list `[stream id, phase id, transport]` over every listed
  phase, in document order, of a whole, `VERIFIED` table. A side that raised has no part, and each
  check below that reads it fails.
- `x17.packaged_equal` (WX-3): the two parts of `a` have the same canonical JSON.
- `x17.packaged_numbers` (WX-4): on each side, `mu`, `lambda` and the 10 `D_ms` cells of S1's and
  of S2's one VAPOR phase are numbers, finite and above zero.
- `x17.packaged_refusals` (WX-5): on each side, in S3's one LIQUID phase `mu` and `lambda` are
  refused `dependency_missing` (CoolProp) and the 10 `D_ms` cells `property_not_provided`.
- `x17.unpackaged_refused` (WX-6): the canonical JSON of the wheel's part of `b` equals that of
  the checkout's part in which each cell ADR 0068 X17-A3 routes to a source is
  `data_unavailable(<sha>)`: `mu` and `lambda` of the 2 VAPOR and 6 LIQUID phases and `D_ms` of
  the VAPOR ones. `<sha>` is component `A`'s of `X17_RECORDS` in the legacy index at C, read by
  `git show`. The 18 `D_ms` cells of the LIQUID phases stay `property_not_provided`.
- `x17.control.*`: four controls, each of which must fail exactly the checks named in
  `X17_CONTROLS`: `x17-transport-v1.json` deleted from the venv and probed again (the file is put
  back afterwards); one number of the wheel's part one unit in the last place higher; every number
  null on both sides; the wheel's answer for `b` a raised `FileNotFoundError`.

With `--l08`, RC item `WHEEL-L08` (line 0.8's design note `docs/briefs/REL080-line-0.8.md` D-5): a
run in time and two reactors on the installed wheel. Its checks, controls and probe are in
`scripts/wheel_l08.py`.

    python scripts/wheel_data_check.py --commit C [--out DIR] [--f1-f3 | --f2 | --x17 | --l08]
    <venv>/bin/python -I scripts/wheel_data_check.py probe --out J [--in-checkout] [--f1-f3]
    <venv>/bin/python -I scripts/wheel_data_check.py probe --f2 --inputs I --out J [--in-checkout]
    <venv>/bin/python -I scripts/wheel_data_check.py probe --x17 --inputs I --out J [--in-checkout]

The work directory is `--out`, or a temporary directory removed afterwards. The checks are
printed one per line, then the document of findings as one JSON line, then
`wheel data check: PASS|FAIL` (with `--f1-f3`, `wheel data check (F1, F3): PASS|FAIL`; with
`--f2`, `wheel data check (F2): PASS|FAIL`; with `--x17`, `wheel data check (X17): PASS|FAIL`; with
`--l08`, `wheel data check (L08): PASS|FAIL`);
with `--out`, the document is also `<out>/wheel-data-check.json` (`<out>/wheel-f1f3-check.json`,
`<out>/wheel-f2-check.json`, `<out>/wheel-x17-check.json`, `<out>/wheel-l08-check.json`).
Exit 0 iff every check passes, 1 otherwise, 2 when the checkout is not at C.

The probe imports only the standard library and the installed `openflowsheet`, so this module
imports nothing else at its top level.
"""

from __future__ import annotations

import argparse
import dataclasses
import enum
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import zipfile
from collections.abc import Callable, Collection, Mapping, Sequence
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
REGISTRATION = Path("benchmarks/v03/registration.json")
E01_DATA = Path("docs/e01-data-licences.json")
#: V03.A17: E01's data files in the wheel.
E01_FILE_COUNT = 7
#: A19 (c)'s states: S10's real-records reference states RE1–RE3
#: (`benchmarks/s10/reference_values_real.yaml` `closed_form.evaluate_phase`, n in the records'
#: order CH3OH, C2H5OH, H2O) and V03.A12's state (`tests/test_v03_wilson_ship.py`). The probe runs
#: where `benchmarks/` is not installed, so they are written here; a test pins them to the file.
A19_STATES: dict[str, tuple[tuple[float, float, float], float, float]] = {
    "RE1": ((0.6, 0.4, 1.0), 350.0, 101325.0),
    "RE2": ((1.0, 0.0, 1.0), 345.0, 101325.0),
    "RE3": ((0.0, 0.0, 1.0), 360.0, 80000.0),
    "A12": ((0.3, 0.3, 0.4), 350.0, 101325.0),
}
#: WHEEL-F1-F3: the entry-point group WF-2 requires empty in both probes, the committed index
#: whose records WF-4 lists, the form of a registry digest, WF-4's page size, and the probe's
#: own bound on pages (REL050-R F-3), which holds well above WF-4's ceil(N/200) + 1.
EXTENSIONS_GROUP = "openflowsheet.extensions"
LEGACY_INDEX = Path("src/openflowsheet/records/legacy_index.json")
HEX64 = re.compile("[0-9a-f]{64}")
PAGE_LIMIT = 200
PROBE_MAX_PAGES = 100
#: `f4.composed_identity`: the composed method whose registered identity both sides must share.
COMPOSED_PROBE = "composed.iapws95-v1"
#: WHEEL-F2: the states R (`<set>`, `<name>`) of WV-3 and WV-4, the base N is raised from, the
#: pointer at which N differs from it, WV-5's refusal, the thread variables both probes run with
#: (WV-2), and F0's registry, whose M3 is WV-4's expectation. WV-5's refusal was ADR 0062 D12's
#: `construct_unavailable(thermal_coordinate:h_mass, F6)` (F2 decision WO6b-5) until D-S5's
#: dispatch (DECISION F8-SL18b-1) dropped the lowering's `construct_unavailable` list: N does not
#: lower, so it is refused with the v2 compiler's refusal of its v1-form specification targets
#: (ADR 0065, "v1's target"; F8 DECISION CI1-3).
F2_STATES = (("g8", "SYN-001-T06-NET02"), ("s11-gp", "GP-C1"))
F2_BASE = "g8/SYN-001-T06-NET02"
THERMAL_COORDINATE = "/materials/thermal_coordinate"
F2_REFUSAL = "unsupported(construct_unavailable(specification_target:legacy, design-lane))"
F2_THREADS = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")
F0_REGISTRY = Path("benchmarks/f0/corpus.json")
#: WHEEL-X17: the registered cases (`<set>`, `<name>`) of states `a` and `b`; `a`'s declared
#: component order, pressure (Pa) and flash temperature (K); `b`'s record file and the component
#: whose record `data_unavailable` names (the first in provider order); the package data file
#: control 1 deletes; each side's phases of `a` (WX-4, WX-5) and `b`'s phase counts (WX-6).
X17_PACKAGED = ("m02", "C1-FLASH-F1-M02-v1")
X17_UNPACKAGED = ("g8", "SYN-001-T06-NET02")
X17_COMPONENTS = ("CH4", "NH3", "H2", "Ar", "N2")
X17_PRESSURE = 1.0e6
X17_FLASH_TEMPERATURE = 240.0
X17_RECORDS = "benchmarks/syn001/components.yaml"
X17_FIRST_COMPONENT = "A"
X17_DATA = Path("_data/benchmarks/x17/x17-transport-v1.json")
X17_VAPOUR_STREAMS = ("S1", "S2")
X17_LIQUID_STREAM = "S3"
X17_PHASE_COUNTS = {"LIQUID": 6, "VAPOR": 2}
#: WX-5's and WX-6's refusals.
X17_NO_COOLPROP = {
    "refused": "dependency_missing",
    "params": {"id": "transport.coolprop-v1", "extra": "coolprop"},
}
X17_NO_LIQUID_D = {
    state: {
        "refused": "property_not_provided",
        "params": {"provider": provider, "property": "D_ms@LIQUID"},
    }
    for state, provider in (("a", "pr-c1-v1"), ("b", "syn001"))
}
#: The four controls and the findings each must fail, no other (D-4).
X17_CONTROLS: dict[str, tuple[str, ...]] = {
    "data_deleted": ("packaged_equal", "packaged_numbers"),
    "one_ulp": ("packaged_equal",),
    "numbers_null": ("packaged_numbers",),
    "file_not_found": ("unpackaged_refused",),
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# -- V03.A17 over the wheel's members ------------------------------------------------------------


def wheel_findings(
    members: Mapping[str, bytes],
    ships: Mapping[str, str],
    e01_files: Mapping[str, str],
    repository_only: Sequence[str],
) -> dict[str, Any]:
    """V03.A17 over a wheel's `members` (name → bytes): `ships` maps each ship-set repository path
    to its SHA-256 (packaged at `openflowsheet/_data/<path>`), `e01_files` each E01 wheel path to
    its recorded SHA-256; no member may end in a repository-only path."""

    def found(name: str, digest: str) -> dict[str, Any]:
        present = [member for member in members if member == name]
        return {
            "member": name,
            "count": len(present),
            "sha256": sha256(members[name]) if present else None,
            "expected": digest,
            "ok": len(present) == 1 and sha256(members[name]) == digest,
        }

    ship_rows = {path: found(f"openflowsheet/_data/{path}", sha) for path, sha in ships.items()}
    e01_rows = {path: found(path, digest) for path, digest in e01_files.items()}
    present = sorted(
        member for member in members for path in repository_only if member.endswith(path)
    )
    return {"ship_set": ship_rows, "e01_data": e01_rows, "repository_only_present": present}


def wheel_members(dist: Path) -> tuple[Path | None, dict[str, bytes]]:
    wheels = sorted((dist / "dist").glob("*.whl"))
    if len(wheels) != 1:
        return None, {}
    with zipfile.ZipFile(wheels[0]) as archive:
        return wheels[0], {name: archive.read(name) for name in archive.namelist()}


# -- V03.A19 -------------------------------------------------------------------------------------


def a19_findings(
    installed: Mapping[str, Any], checkout: Mapping[str, Any], records_sha256: str
) -> dict[str, bool]:
    """V03.A19 (a)–(d) from the two probes' outputs and the repository's records SHA-256."""
    a = installed.get("a", {})
    b = installed.get("b", {})
    d = installed.get("d", {})
    return {
        "site_packages": "site-packages" in str(installed.get("module_file", ""))
        and not installed.get("checkout_records"),
        "a": a.get("is_file") is True and a.get("sha256") == records_sha256,
        "b": b.get("provider_id") == "wilson-ig-v2"
        and b.get("data_sha256") == records_sha256
        and b.get("certificate_describes_equal") is True,
        "c": bool(installed.get("c")) and installed.get("c") == checkout.get("c"),
        "d": d.get("type") == "RecordError"
        and str(d.get("message", "")).startswith("records_missing: "),
    }


def exact(value: Any) -> Any:
    """`value` as JSON with every float as `float.hex`, so that equality is bitwise."""
    if isinstance(value, float):
        return value.hex()
    if isinstance(value, enum.Enum):
        return exact(value.value)
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {item.name: exact(getattr(value, item.name)) for item in dataclasses.fields(value)}
    if isinstance(value, Mapping):
        return {str(key): exact(item) for key, item in sorted(value.items())}
    if isinstance(value, list | tuple):
        return [exact(item) for item in value]
    return value


def answers(provider: Any) -> dict[str, Any]:
    """A19 (c): each state's `evaluate_phase` (both phases, every property and derivative; the
    liquid's `lnphi` carries γ) and `flash` (its `k_values` are K)."""
    from openflowsheet.thermo import FlashRequest, PropertyRequest, StreamState  # noqa: PLC0415

    inputs = ("T", "P", "n_CH3OH", "n_C2H5OH", "n_H2O")
    found: dict[str, Any] = {}
    for name, (n, temperature, pressure) in A19_STATES.items():
        state = StreamState(n=n, temperature=temperature, pressure=pressure)
        phases = {
            phase: provider.evaluate_phase(
                PropertyRequest(
                    state=state,
                    phase=phase,
                    properties=provider.describe().properties,
                    derivatives=inputs,
                ),
                None,
            )
            for phase in ("LIQUID", "VAPOR")
        }
        flash = provider.flash(FlashRequest(state=state), None)
        found[name] = exact({"evaluate_phase": phases, "flash": flash})
    return found


def probe(checkout: bool) -> dict[str, Any]:
    import openflowsheet  # noqa: PLC0415
    from openflowsheet.thermo import wilson_ig  # noqa: PLC0415
    from openflowsheet.thermo.wilson_ig import WilsonIdealGasProvider  # noqa: PLC0415

    found: dict[str, Any] = {
        "module_file": openflowsheet.__file__,
        "version": openflowsheet.__version__,
        "checkout_records": str(wilson_ig._checkout_records() or ""),
    }
    if checkout:
        records = wilson_ig._checkout_records()
        if records is None:
            raise SystemExit("probe --in-checkout: openflowsheet is not imported from a checkout")
        found["c"] = answers(WilsonIdealGasProvider(records))
        return found
    from openflowsheet.application.binding_common import Unbound  # noqa: PLC0415
    from openflowsheet.application.revision_binding import provider_for  # noqa: PLC0415
    from openflowsheet.models.revision_flowsheet import WILSON_BASIS  # noqa: PLC0415
    from openflowsheet.resources import packaged_path  # noqa: PLC0415
    from openflowsheet.verify import certificate  # noqa: PLC0415

    path = packaged_path(wilson_ig.RECORDS_PATH)
    found["a"] = {
        "path": str(path),
        "is_file": path is not None and path.is_file(),
        "sha256": sha256(path.read_bytes()) if path is not None else None,
    }
    provider = provider_for(WILSON_BASIS)
    if isinstance(provider, Unbound):
        found["b"] = {"unbound": str(provider)}
    else:
        caps = provider.describe()
        found["b"] = {
            "provider_id": caps.provider_id,
            "data_sha256": caps.data_sha256,
            "certificate_describes_equal": certificate._wilson_provider().describe() == caps,
        }
    found["c"] = answers(WilsonIdealGasProvider(path)) if path is not None else {}
    try:
        WilsonIdealGasProvider()
    except Exception as error:  # noqa: BLE001 - (d) records which exception, if any, was raised
        found["d"] = {"type": type(error).__name__, "message": str(error)}
    else:
        found["d"] = {"type": None, "message": "no exception"}
    return found


# -- WHEEL-F1-F3 ---------------------------------------------------------------------------------


def _raised(error: BaseException) -> dict[str, str]:
    return {"type": type(error).__name__, "message": str(error)}


def _installation(checkout: bool, flag: str) -> dict[str, Any]:
    """What a probe says of the package it runs: `module_file`, `version` and the entry points of
    `EXTENSIONS_GROUP`. A `checkout` probe that does not import this checkout's `src/` is refused
    (`flag` names the mode)."""
    import importlib.metadata  # noqa: PLC0415

    import openflowsheet  # noqa: PLC0415

    if checkout and not Path(openflowsheet.__file__).resolve().is_relative_to(ROOT / "src"):
        raise SystemExit(f"probe --in-checkout {flag}: openflowsheet is not imported from {ROOT}")
    return {
        "module_file": openflowsheet.__file__,
        "version": openflowsheet.__version__,
        "entry_points": sorted(
            f"{point.name} = {point.value}"
            for point in importlib.metadata.entry_points(group=EXTENSIONS_GROUP)
        ),
    }


def probe_f1f3(checkout: bool) -> dict[str, Any]:
    """WF-2 to WF-4's probe through the Python binding of a fresh in-memory project: the entry
    points of `EXTENSIONS_GROUP`, the capability page's `registry_sha256`, and every record
    `search_records` lists. A call that raises is recorded by its type and message, so that the
    check it feeds fails by name; so is a cursor that has not ended after `PROBE_MAX_PAGES`."""
    found = _installation(checkout, "--f1-f3")
    from openflowsheet.application.local import LocalApplication  # noqa: PLC0415

    found["composed"] = probe_composed()
    try:
        application = LocalApplication.in_memory()
    except Exception as error:  # noqa: BLE001 - WF-3 and WF-4 record what was raised
        found["capabilities"] = found["records"] = {"error": _raised(error)}
        return found
    with application:
        try:
            page = application.list_capabilities()
            found["capabilities"] = {
                "page": type(page).__name__,
                "registry_sha256": page.registry_sha256,
            }
        except Exception as error:  # noqa: BLE001
            found["capabilities"] = {"error": _raised(error)}
        try:
            items: list[dict[str, Any]] = []
            pages = 0
            cursor = None
            while pages < PROBE_MAX_PAGES:
                records = application.search_records(limit=PAGE_LIMIT, cursor=cursor)
                pages += 1
                items += [
                    {key: item[key] for key in ("id", "record_sha256", "store")}
                    for item in records.items
                ]
                cursor = records.next_cursor
                if cursor is None:
                    break
            if cursor is None:
                found["records"] = {"pages": pages, "items": items}
            else:
                unended = {"type": "Pagination", "message": "pagination did not end"}
                found["records"] = {"pages": pages, "error": unended}
        except Exception as error:  # noqa: BLE001
            found["records"] = {"error": _raised(error)}
    return found


def legacy_index_pairs(
    index: Mapping[str, Any], paths: Collection[str] | None = None
) -> list[tuple[str, str]]:
    """WF-4's expected list: the sorted `(id, sha256)` pairs of the index's records over its
    `files`, or over those whose `path` is in `paths`."""
    return sorted(
        (record["id"], record["sha256"])
        for entry in index["files"]
        if paths is None or entry["path"] in paths
        for record in entry["records"]
    )


def package_data_legacy_paths(
    index: Mapping[str, Any], package_files: Collection[str]
) -> list[str]:
    """WF-4's installed side: the index's file paths P that are package data, that is whose
    `openflowsheet/_data/P` is in `package_files` (`t08_dist.expected_package_files`' keys)."""
    return sorted(
        entry["path"]
        for entry in index["files"]
        if f"openflowsheet/_data/{entry['path']}" in package_files
    )


def legacy_expectations(tree: Path, commit: str | None = None) -> tuple[dict[str, Any], list[str]]:
    """The committed index of the source tree `tree` and its package-data legacy paths, the
    latter by T08.A43's own reading of `pyproject.toml`; with `commit`, `tree` is first filled
    with `git archive` of it. Host side only: the probe imports nothing outside the standard
    library and `openflowsheet`."""
    import t08_dist  # noqa: PLC0415

    if commit is not None:
        t08_dist.export_commit(commit, tree)
    index = json.loads((tree / LEGACY_INDEX).read_text(encoding="utf-8"))
    package_files = t08_dist.expected_package_files(tree, t08_dist.pyproject(tree))
    return index, package_data_legacy_paths(index, package_files)


def page_bound(count: int) -> int:
    """WF-4's bound on pages for N records: ceil(N/200) + 1."""
    return -(-count // PAGE_LIMIT) + 1


def _listed(document: Mapping[str, Any]) -> list[tuple[str, str]] | None:
    """The sorted `(id, record_sha256)` pairs of a probe, or None unless every item is legacy."""
    items = document.get("records", {}).get("items")
    if not isinstance(items, list) or any(item.get("store") != "legacy" for item in items):
        return None
    return sorted((item.get("id"), item.get("record_sha256")) for item in items)


def _paged(document: Mapping[str, Any], bound: int) -> bool:
    pages = document.get("records", {}).get("pages")
    return isinstance(pages, int) and 1 <= pages <= bound


def probe_composed() -> dict[str, Any]:
    """`f4.composed_identity`'s probe: `COMPOSED_PROBE`'s registered `descriptor_sha256` and
    `self_sha256` in the process registry, or what resolving it raised."""
    from openflowsheet.registry import default_registry  # noqa: PLC0415

    try:
        entry = default_registry().resolve("property_method", COMPOSED_PROBE)
    except Exception as error:  # noqa: BLE001 - the check records what was raised
        return {"error": _raised(error)}
    return {
        "id": entry.id,
        "descriptor_sha256": entry.descriptor_sha256,
        "self_sha256": entry.self_sha256,
    }


def _composed_identity(sides: Sequence[Mapping[str, Any]]) -> bool:
    found = [side.get("composed", {}) for side in sides]
    hashes = [(item.get("descriptor_sha256"), item.get("self_sha256")) for item in found]
    return (
        all(item.get("id") == COMPOSED_PROBE for item in found)
        and all(isinstance(h, str) and HEX64.fullmatch(h) for pair in hashes for h in pair)
        and hashes[0] == hashes[1]
    )


def f1f3_findings(
    installed: Mapping[str, Any],
    checkout: Mapping[str, Any],
    index_pairs: Sequence[tuple[str, str]],
    package_pairs: Sequence[tuple[str, str]],
) -> dict[str, bool]:
    """WF-2's probe clauses, WF-3 and WF-4 from the two probe documents and the index's lists:
    `index_pairs` over every file (the checkout's, N), `package_pairs` over the package-data
    files (the installed side's, N_pkg)."""
    sides = (installed, checkout)
    bound = page_bound(len(index_pairs))
    digests = [side.get("capabilities", {}).get("registry_sha256") for side in sides]
    listed = [_listed(side) for side in sides]
    return {
        "site_packages": "site-packages" in str(installed.get("module_file", "")),
        "no_extensions": all(side.get("entry_points") == [] for side in sides),
        "registry_sha256": all(
            side.get("capabilities", {}).get("page") == "CapabilityPage" for side in sides
        )
        and all(isinstance(digest, str) and HEX64.fullmatch(digest) for digest in digests)
        and digests[0] == digests[1],
        "legacy_records": len(index_pairs) >= 1
        and len(package_pairs) >= 1
        and all(_paged(side, bound) for side in sides)
        and listed[0] == sorted(package_pairs)
        and listed[1] == sorted(index_pairs),
        "composed_identity": _composed_identity(sides),
    }


# -- WHEEL-F2 ------------------------------------------------------------------------------------


def canonical(document: Any) -> bytes:
    """A JSON document's canonical bytes: sorted keys, separators `,` `:`, UTF-8."""
    text = json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return text.encode("utf-8")


def differences(a: Any, b: Any, pointer: str = "") -> list[str]:
    """The JSON pointers at which `a` and `b` differ: a member present in one only, a list of
    another length, or unequal values (the deepest pointer of each)."""
    if isinstance(a, Mapping) and isinstance(b, Mapping):
        found: list[str] = []
        for key in sorted(set(a) | set(b)):
            step = f"{pointer}/{str(key).replace('~', '~0').replace('/', '~1')}"
            found += differences(a[key], b[key], step) if key in a and key in b else [step]
        return found
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [
            p
            for i, (x, y) in enumerate(zip(a, b, strict=True))
            for p in differences(x, y, f"{pointer}/{i}")
        ]
    return [] if type(a) is type(b) and a == b else [pointer]


def f2_inputs(coordinate: str = "h_mass") -> dict[str, Any]:
    """The probes' inputs, built in the checkout: for each R of `F2_STATES` its v1 document and
    the raised v2 document; and N, the base's v2 document with `materials.thermal_coordinate`
    `coordinate` (`h_mass` for the item; a test's control builds it with `T`). Host side only."""
    import copy  # noqa: PLC0415

    import corpus_identity  # noqa: PLC0415

    from openflowsheet.models.revision_flowsheet import legacy_providers  # noqa: PLC0415
    from openflowsheet.revision_v2.raise_v1 import raise_v1  # noqa: PLC0415

    revisions: dict[str, dict[str, Any]] = {}
    for run_set, name in F2_STATES:
        v1 = corpus_identity.revision_document(run_set, name)
        revisions[f"{run_set}/{name}"] = {"v1": v1, "v2": raise_v1(v1, legacy_providers())}
    refused = copy.deepcopy(revisions[F2_BASE]["v2"])
    refused["materials"]["thermal_coordinate"] = coordinate
    return {"revisions": revisions, "refused": refused}


def inputs_findings(inputs: Mapping[str, Any]) -> dict[str, Any]:
    """`f2.inputs`: the five documents' canonical SHA-256 (`<R>:v1`, `<R>:v2`, `N`), the pointers
    at which N differs from the base's v2 document, and whether every raised document has
    `schema_version` 2 and N differs only at `THERMAL_COORDINATE`, there `h_mass`."""
    revisions = inputs["revisions"]
    refused = inputs["refused"]
    digests = {
        f"{key}:{version}": sha256(canonical(revisions[key][version]))
        for key in sorted(revisions)
        for version in ("v1", "v2")
    }
    digests["N"] = sha256(canonical(refused))
    differ = differences(revisions[F2_BASE]["v2"], refused)
    raised = [revisions[key]["v2"] for key in revisions] + [refused]
    ok = (
        sorted(revisions) == sorted(f"{s}/{n}" for s, n in F2_STATES)
        and all(document.get("schema_version") == 2 for document in raised)
        and differ == [THERMAL_COORDINATE]
        and refused["materials"]["thermal_coordinate"] == "h_mass"
    )
    return {"documents": digests, "differences": differ, "ok": ok}


def registered_r0(registry_text: str) -> dict[str, Any]:
    """WV-4's expectation: each R's `artifact_r0_sha256` of F0's M3 in `registry_text` (the
    registry's bytes at C), or None where it holds none."""
    measures = json.loads(registry_text).get("measures", {}).get("M3", {})
    return {
        f"{s}/{n}": measures.get(f"{s}/{n}", {}).get("artifact_r0_sha256") for s, n in F2_STATES
    }


def _committed_run(document: Mapping[str, Any]) -> dict[str, Any]:
    """WV-3 for one document in a fresh in-memory project: commit its members other than
    `revision_id` and `parent_revision` as one `Change`, solve with `default`, read the run
    manifest. What raises is recorded by its type and message."""
    from openflowsheet.application.local import LocalApplication  # noqa: PLC0415
    from openflowsheet.application.transaction_types import Change, Edit  # noqa: PLC0415

    body = {k: v for k, v in document.items() if k not in ("revision_id", "parent_revision")}
    found: dict[str, Any] = {}
    try:
        with LocalApplication.in_memory() as application:
            change = Change(edits=tuple(Edit("set", (key,), value) for key, value in body.items()))
            committed = application.commit_change(change, None, "wheel-f2")
            found["status"] = exact(committed.status)
            validation = committed.validation
            found["validation"] = exact(validation.status) if validation is not None else None
            if committed.revision_id is None:
                found["detail"] = str(committed)[:2000]
                return found
            result = application.solve(committed.revision_id, "default")
            found["outcome"] = exact(result.outcome)
            manifests = [output for output in result.outputs if output.kind == "run_manifest"]
            found["run_manifests"] = len(manifests)
            if len(manifests) == 1:
                manifest = json.loads(application.artifact_bytes(manifests[0].artifact_id))
                found["artifact_r0_sha256"] = manifest.get("artifact_r0_sha256")
                found["artifacts"] = manifest.get("artifacts")
    except Exception as error:  # noqa: BLE001 - WV-3 records what was raised
        found["error"] = _raised(error) | _failing_checks(error)
    return found


def _failing_checks(error: BaseException) -> dict[str, list[str]]:
    """The `FAIL` checks (`<id>: <message>`) of the validation report an `ApplicationError`
    carries in its detail, so that a refused document's cause is in the record (control (b));
    nothing for any other error."""
    detail = getattr(getattr(error, "error", None), "detail", None)
    report = detail.get("report") if isinstance(detail, Mapping) else None
    checks = report.get("checks") if isinstance(report, Mapping) else None
    if not isinstance(checks, Sequence):
        return {}
    return {
        "failing_checks": [
            f"{check.get('id')}: {check.get('message')}"
            for check in checks
            if isinstance(check, Mapping) and check.get("result") == "FAIL"
        ]
    }


def _admission(document: Mapping[str, Any]) -> dict[str, Any]:
    """WV-5 for one document: `{"raised": {code, unbound}}` for an `ApplicationError`,
    `{"admitted": <report.admitted>}` when a report is returned, `{"error": …}` for anything
    else."""
    from openflowsheet.application.errors import ApplicationError  # noqa: PLC0415
    from openflowsheet.application.local import LocalApplication  # noqa: PLC0415

    try:
        with LocalApplication.in_memory() as application:
            report = application.check_admission(revision=document)
    except ApplicationError as error:
        detail = error.error.detail
        unbound = detail.get("unbound") if isinstance(detail, Mapping) else None
        return {"raised": {"code": error.error.code, "unbound": unbound}}
    except Exception as error:  # noqa: BLE001
        return {"error": _raised(error)}
    return {"admitted": bool(report.admitted)}


def probe_f2(checkout: bool, inputs_path: Path) -> dict[str, Any]:
    """WV-2 to WV-5's probe: the entry points of `EXTENSIONS_GROUP`, the thread variables, each
    input document's committed run (WV-3) and the admission of N and of the base's v2 (WV-5)."""
    found = _installation(checkout, "--f2")
    found["threads"] = {name: os.environ.get(name) for name in F2_THREADS}
    inputs = json.loads(inputs_path.read_text(encoding="utf-8"))
    found["runs"] = {
        key: {version: _committed_run(pair[version]) for version in ("v1", "v2")}
        for key, pair in sorted(inputs["revisions"].items())
    }
    found["refusal"] = {
        "N": _admission(inputs["refused"]),
        "v2": _admission(inputs["revisions"][F2_BASE]["v2"]),
    }
    return found


def _ran(run: Mapping[str, Any]) -> bool:
    """One document's WV-3 clauses: committed, ready, converged, a manifest with a 64-hex r0 and
    a name-to-64-hex `artifacts` index that holds `solution-state.json`."""
    artifacts = run.get("artifacts")
    return (
        run.get("status") == "committed"
        and run.get("validation") == "READY_FOR_SIMULATION"
        and run.get("outcome") == "CONVERGED"
        and run.get("run_manifests") == 1
        and isinstance(run.get("artifact_r0_sha256"), str)
        and HEX64.fullmatch(run["artifact_r0_sha256"]) is not None
        and isinstance(artifacts, dict)
        and "solution-state.json" in artifacts
        and all(isinstance(v, str) and HEX64.fullmatch(v) for v in artifacts.values())
    )


def f2_findings(
    installed: Mapping[str, Any], checkout: Mapping[str, Any], registered: Mapping[str, Any]
) -> dict[str, bool]:
    """WV-2's probe clauses and WV-3 to WV-5 from the two probe documents and F0's registered
    M3 (`registered_r0`)."""
    sides = (installed, checkout)
    keys = sorted(f"{s}/{n}" for s, n in F2_STATES)

    def runs(side: Mapping[str, Any]) -> dict[str, Any]:
        found = side.get("runs")
        return found if isinstance(found, dict) and sorted(found) == keys else {}

    def twin(side: Mapping[str, Any], key: str) -> bool:
        pair = runs(side).get(key, {})
        v1, v2 = pair.get("v1", {}), pair.get("v2", {})
        return (
            _ran(v1)
            and _ran(v2)
            and v2["artifact_r0_sha256"] == v1["artifact_r0_sha256"]
            and v2["artifacts"] == v1["artifacts"]
        )

    def r0(side: Mapping[str, Any], key: str) -> Any:
        return runs(side).get(key, {}).get("v2", {}).get("artifact_r0_sha256")

    refused = {"raised": {"code": "revision_unsupported", "unbound": F2_REFUSAL}}
    return {
        "site_packages": "site-packages" in str(installed.get("module_file", "")),
        "no_extensions": all(side.get("entry_points") == [] for side in sides),
        "threads": all(side.get("threads") == dict.fromkeys(F2_THREADS, "1") for side in sides),
        "v2_runs_as_v1": all(bool(runs(side)) and twin(side, k) for side in sides for k in keys),
        "r0_registered": all(
            isinstance(registered.get(k), str) and HEX64.fullmatch(registered[k]) for k in keys
        )
        and all(r0(side, k) == registered[k] for side in sides for k in keys),
        "refusal": all(
            side.get("refusal", {}).get("N") == refused
            and side.get("refusal", {}).get("v2") == {"admitted": True}
            for side in sides
        ),
    }


# -- WHEEL-X17 -----------------------------------------------------------------------------------


def x17_inputs() -> dict[str, Any]:
    """The probes' inputs, built in the checkout: state `a`'s changed document and state `b`'s
    registered one (D-4). Host side only."""
    import corpus_identity  # noqa: PLC0415

    packaged = corpus_identity.revision_document(*X17_PACKAGED)
    packaged["component_set"]["components"] = list(X17_COMPONENTS)
    for specification in packaged["specifications"]:
        if specification["kind"] == "pressure":
            specification["value"] = X17_PRESSURE
        elif specification["kind"] == "temperature" and specification["target"]["object_id"] in (
            "S2",
            "S3",
        ):
            specification["value"] = X17_FLASH_TEMPERATURE
    return {"a": packaged, "b": corpus_identity.revision_document(*X17_UNPACKAGED)}


def x17_inputs_findings(inputs: Mapping[str, Any], registered: Mapping[str, Any]) -> dict[str, Any]:
    """`x17.inputs`: the documents' canonical SHA-256, the pointers at which `a` differs from its
    `registered` document, and whether those are only the component order and specification
    values, the (stream, kind) values of `a` are D-4's, and `b` reads `X17_RECORDS`."""
    a, b = inputs["a"], inputs["b"]
    differ = differences(registered, a)
    values = {
        (row["target"]["object_id"], row["kind"]): row["value"]
        for row in a["specifications"]
        if row["kind"] in ("temperature", "pressure")
    }
    temperatures = {"S1": 673.15, "S2": X17_FLASH_TEMPERATURE, "S3": X17_FLASH_TEMPERATURE}
    expected = {(stream, "temperature"): value for stream, value in temperatures.items()} | {
        (stream, "pressure"): X17_PRESSURE for stream in temperatures
    }
    allowed = re.compile("/component_set/components/[0-9]+|/specifications/[0-9]+/value")
    ok = (
        bool(differ)
        and all(allowed.fullmatch(pointer) for pointer in differ)
        and a["component_set"]["components"] == list(X17_COMPONENTS)
        and sorted(registered["component_set"]["components"]) == sorted(X17_COMPONENTS)
        and values == expected
        and b["component_set"]["record_source"] == X17_RECORDS
    )
    return {
        "documents": {state: sha256(canonical(inputs[state])) for state in ("a", "b")},
        "differences": differ,
        "ok": ok,
    }


def x17_record_sha(index_text: str) -> str | None:
    """WX-6's `<sha>`: `X17_FIRST_COMPONENT`'s SHA-256 of `X17_RECORDS` in the legacy index
    `index_text`, or None unless it holds exactly one."""
    found = [
        record["sha256"]
        for entry in json.loads(index_text).get("files", [])
        if entry["path"] == X17_RECORDS
        for record in entry["records"]
        if record["id"] == X17_FIRST_COMPONENT
    ]
    return found[0] if len(found) == 1 else None


def _transport_table(document: Mapping[str, Any]) -> dict[str, Any]:
    """One state's answer in a fresh in-memory project: the document committed, solved with
    `default`, and of `get_stream_table(transport=True)` what makes the table whole and
    `VERIFIED` with `[stream id, phase id, transport]` of each listed phase. What raises is
    recorded by its type and message."""
    from openflowsheet.application.local import LocalApplication  # noqa: PLC0415
    from openflowsheet.application.transaction_types import Change, Edit  # noqa: PLC0415

    body = {k: v for k, v in document.items() if k not in ("revision_id", "parent_revision")}
    try:
        with LocalApplication.in_memory() as application:
            change = Change(edits=tuple(Edit("set", (key,), value) for key, value in body.items()))
            committed = application.commit_change(change, None, "wheel-x17")
            if committed.revision_id is None:
                return {"error": {"type": "NotCommitted", "message": str(committed)[:2000]}}
            solved = application.solve(committed.revision_id, "default")
            served = application.get_stream_table(solved.job_id, transport=True)
            return {
                "outcome": exact(solved.outcome),
                "truncated": served.truncated,
                "next_cursor": served.next_cursor,
                "verification_status": served.value["verification_status"],
                "part": [
                    [stream["id"], phase["id"], phase["transport"]]
                    for stream in served.value["streams"]
                    for substream in stream["substreams"]
                    for phase in substream["phases"]
                ],
            }
    except Exception as error:  # noqa: BLE001 - WX-3 to WX-6 record what was raised
        return {"error": _raised(error) | _failing_checks(error)}


def _without_coolprop() -> dict[str, str] | None:
    """WX-2: make CoolProp unimportable in this process, which must not have imported
    `openflowsheet` yet; what `import CoolProp` now raises, None if it does not."""
    import importlib  # noqa: PLC0415

    if "openflowsheet" in sys.modules or "CoolProp" in sys.modules:
        raise SystemExit("probe --x17: openflowsheet or CoolProp is already imported")
    sys.modules["CoolProp"] = None  # type: ignore[assignment]
    try:
        importlib.import_module("CoolProp")
    except ImportError as error:
        return _raised(error)
    return None


def probe_x17(checkout: bool, inputs_path: Path) -> dict[str, Any]:
    """WX-2 to WX-6's probe: CoolProp made unimportable first, then the package's identity, the
    thread variables and each state's answer."""
    coolprop = _without_coolprop()
    found = _installation(checkout, "--x17")
    found["coolprop"] = coolprop
    found["threads"] = {name: os.environ.get(name) for name in F2_THREADS}
    inputs = json.loads(inputs_path.read_text(encoding="utf-8"))
    found["states"] = {state: _transport_table(inputs[state]) for state in ("a", "b")}
    return found


def x17_part(side: Mapping[str, Any], state: str) -> list[Any] | None:
    """D-4's *part* of `state` on a side, None unless its table is whole and `VERIFIED`."""
    table = side.get("states", {}).get(state, {})
    whole = table.get("truncated") is False and table.get("next_cursor", "") is None
    if "error" in table or not whole or table.get("verification_status") != "VERIFIED":
        return None
    return table.get("part") or None


def _stream_transport(part: Sequence[Any], stream: str, family: str) -> dict[str, Any]:
    """The transport object of `stream`'s only phase, `{}` unless it has one, of `family`."""
    phases = [(phase, cells) for ident, phase, cells in part if ident == stream]
    return phases[0][1] if [phase["family"] for phase, _ in phases] == [family] else {}


def _all_pairs(cells: Mapping[str, Any]) -> bool:
    """`D_ms` has one cell for each pair of `X17_COMPONENTS`."""
    pairs = [frozenset(cell.get("pair", ())) for cell in cells.get("D_ms", [])]
    count = len(X17_COMPONENTS)
    return (
        len(pairs) == len(set(pairs)) == count * (count - 1) // 2
        and all(len(pair) == 2 for pair in pairs)
        and frozenset().union(*pairs) == set(X17_COMPONENTS)
    )


def _positive(cell: Mapping[str, Any]) -> bool:
    value = cell.get("value")
    return isinstance(value, float) and math.isfinite(value) and value > 0.0


def _vapours_are_numbers(part: Sequence[Any] | None) -> bool:
    """WX-4 on one side."""
    vapours = [_stream_transport(part or [], stream, "VAPOR") for stream in X17_VAPOUR_STREAMS]
    return all(
        _all_pairs(cells)
        and all(_positive(cell) for cell in (cells["mu"], cells["lambda"], *cells["D_ms"]))
        for cells in vapours
    )


def _liquid_is_refused(part: Sequence[Any] | None) -> bool:
    """WX-5 on one side."""
    cells = _stream_transport(part or [], X17_LIQUID_STREAM, "LIQUID")
    return (
        _all_pairs(cells)
        and cells["mu"] == cells["lambda"] == X17_NO_COOLPROP
        and all(cell == {"pair": cell["pair"], **X17_NO_LIQUID_D["a"]} for cell in cells["D_ms"])
    )


def x17_unpackaged(part: Sequence[Any] | None, sha: str | None) -> list[Any] | None:
    """WX-6's expected part: the checkout's `part` of `b` with each cell X17-A3 routes to a source
    refused `data_unavailable(<sha>)`; None unless it has `X17_PHASE_COUNTS`, three `D_ms` cells
    a phase, those of the LIQUID phases `property_not_provided`, and `sha` is a SHA-256."""
    if part is None or sha is None or HEX64.fullmatch(sha) is None:
        return None
    families = [phase["family"] for _, phase, _ in part]
    counts = {family: families.count(family) for family in sorted(set(families))}
    if counts != X17_PHASE_COUNTS:
        return None
    refused = {"refused": "data_unavailable", "params": {"sha": sha}}
    expected = []
    for stream, phase, cells in part:
        diffusivities = cells["D_ms"]
        if phase["family"] == "VAPOR":
            diffusivities = [{"pair": cell["pair"], **refused} for cell in diffusivities]
        elif any(c != {"pair": c["pair"], **X17_NO_LIQUID_D["b"]} for c in diffusivities):
            return None
        if len(diffusivities) != 3:
            return None
        expected.append(
            [stream, phase, {**cells, "mu": refused, "lambda": refused, "D_ms": diffusivities}]
        )
    return expected


def x17_findings(
    installed: Mapping[str, Any], checkout: Mapping[str, Any], sha: str | None
) -> dict[str, bool]:
    """WX-2's probe clauses and WX-3 to WX-6 from the two probe documents and the legacy index's
    SHA-256 (`x17_record_sha`)."""
    sides = (installed, checkout)
    packaged = [x17_part(side, "a") for side in sides]
    answered = x17_part(installed, "b")
    expected = x17_unpackaged(x17_part(checkout, "b"), sha)
    return {
        "site_packages": "site-packages" in str(installed.get("module_file", "")),
        "no_extensions": all(side.get("entry_points") == [] for side in sides),
        "threads": all(side.get("threads") == dict.fromkeys(F2_THREADS, "1") for side in sides),
        "no_coolprop": all(
            (side.get("coolprop") or {}).get("type") in ("ImportError", "ModuleNotFoundError")
            for side in sides
        ),
        "packaged_equal": None not in packaged and canonical(packaged[0]) == canonical(packaged[1]),
        "packaged_numbers": all(_vapours_are_numbers(part) for part in packaged),
        "packaged_refusals": all(_liquid_is_refused(part) for part in packaged),
        "unpackaged_refused": answered is not None
        and expected is not None
        and canonical(answered) == canonical(expected),
    }


def _null_numbers(value: Any) -> Any:
    """`value` with every JSON number null."""
    if isinstance(value, Mapping):
        return {key: _null_numbers(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_null_numbers(item) for item in value]
    return None if isinstance(value, int | float) and not isinstance(value, bool) else value


def _one_ulp(installed: dict[str, Any], _checkout: dict[str, Any]) -> None:
    """Control 2: `mu` of the first phase of the wheel's part of `a`, one unit in the last place
    higher."""
    cell = installed["states"]["a"]["part"][0][2]["mu"]
    cell["value"] = math.nextafter(cell["value"], math.inf)


def _numbers_null(installed: dict[str, Any], checkout: dict[str, Any]) -> None:
    """Control 3: every number of both sides' transport objects null."""
    for side in (installed, checkout):
        for table in side["states"].values():
            table["part"] = [[s, phase, _null_numbers(cells)] for s, phase, cells in table["part"]]


def _file_not_found(installed: dict[str, Any], _checkout: dict[str, Any]) -> None:
    """Control 4: the wheel's answer for `b` as X17's M1 gave it."""
    error = FileNotFoundError(2, "No such file or directory", X17_RECORDS)
    installed["states"]["b"] = {"error": _raised(error)}


X17_EDITS: dict[str, Callable[[dict[str, Any], dict[str, Any]], None]] = {
    "one_ulp": _one_ulp,
    "numbers_null": _numbers_null,
    "file_not_found": _file_not_found,
}


def x17_controls(
    installed: Mapping[str, Any],
    checkout: Mapping[str, Any],
    deleted: Mapping[str, Any],
    sha: str | None,
) -> dict[str, list[str] | None]:
    """The findings each control of `X17_CONTROLS` fails, sorted: `deleted` (control 1) is the
    wheel's probe without `X17_DATA`, the others are edits of copies of the two documents. None
    where a document has nothing to edit."""
    import copy  # noqa: PLC0415

    def failing(one: Mapping[str, Any], other: Mapping[str, Any]) -> list[str]:
        return sorted(name for name, ok in x17_findings(one, other, sha).items() if not ok)

    found: dict[str, list[str] | None] = {"data_deleted": failing(deleted, checkout)}
    for name, edit in X17_EDITS.items():
        one, other = copy.deepcopy(dict(installed)), copy.deepcopy(dict(checkout))
        try:
            edit(one, other)
        except (KeyError, IndexError, TypeError):
            found[name] = None
        else:
            found[name] = failing(one, other)
    return found


# -- the item --------------------------------------------------------------------------------------


def _check(checks: list[dict[str, Any]], check_id: str, passed: bool, **value: Any) -> None:
    checks.append({"id": check_id, "result": "pass" if passed else "fail", **value})


def _run(argv: Sequence[str], log: Path, cwd: Path = ROOT, **env: str) -> int:
    """Run `argv` without the caller's PYTHONPATH (plus `env`), its output to `log`."""
    environment = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"} | env
    with log.open("w", encoding="utf-8") as stream:
        done = subprocess.run(
            list(argv), cwd=cwd, env=environment, stdout=stream, stderr=subprocess.STDOUT
        )
    return done.returncode


def _json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _committed_text(commit: str, path: Path) -> str:
    """The JSON file `path` at `commit`, by `git show`; `{}` where the commit has none."""
    shown = subprocess.run(
        ["git", "show", f"{commit}:{path.as_posix()}", "--"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    return shown.stdout if shown.returncode == 0 else "{}"


def _built(commit: str, work: Path, logs: Path, checks: list[dict[str, Any]]) -> Path:
    """`wheel.built`: `scripts/t08_dist.py` at `commit` into `<work>/dist`, which is returned."""
    dist = work / "dist"
    script = ROOT / "scripts" / "t08_dist.py"
    built = _run(
        [sys.executable, str(script), "--out", str(dist), "--commit", commit], logs / "dist.log"
    )
    record_path = dist / "t08-a43-dist.json"
    record = _json(record_path)
    _check(
        checks,
        "wheel.built",
        built == 0 and record.get("passed") is True,
        exit_code=built,
        record_sha256=sha256(record_path.read_bytes()) if record_path.exists() else None,
    )
    return dist


def _fresh_venv(work: Path, wheel: Path | None, logs: Path, exits: dict[str, int | None]) -> Path:
    """A fresh venv in `<work>/wheelvenv`: `requirements.lock`, then `wheel` with `--no-deps`;
    the exit codes go to `exits` (`venv`, `lock`, `wheel`), and its python is returned."""
    venv = work / "wheelvenv"
    exits["venv"] = _run([sys.executable, "-m", "venv", str(venv)], logs / "venv.log")
    python = venv / "bin" / "python"
    if exits["venv"] == 0:
        pip = [str(python), "-m", "pip", "install"]
        exits["lock"] = _run([*pip, "-r", str(ROOT / "requirements.lock")], logs / "lock.log")
        if exits["lock"] == 0 and wheel is not None:
            exits["wheel"] = _run([*pip, "--no-deps", str(wheel)], logs / "wheel.log")
    return python


def run_checks(commit: str, work: Path) -> list[dict[str, Any]]:
    """Build the wheel at `commit` into `work`, install it into a fresh venv, probe, judge."""
    logs = work / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    checks: list[dict[str, Any]] = []
    dist = _built(commit, work, logs, checks)
    registration = json.loads((ROOT / REGISTRATION).read_text(encoding="utf-8"))["ship_set"]
    ships = {path: sha256((ROOT / path).read_bytes()) for path in registration["ships"]}
    e01 = json.loads((ROOT / E01_DATA).read_text(encoding="utf-8"))["files"]
    wheel, members = wheel_members(dist)
    findings = wheel_findings(
        members, ships, {row["path"]: row["sha256"] for row in e01}, registration["repository_only"]
    )
    _check(
        checks,
        "a17.ship_set",
        bool(members) and all(row["ok"] for row in findings["ship_set"].values()),
        wheel=wheel.name if wheel else None,
        members=len(members),
        rows=findings["ship_set"],
    )
    _check(
        checks,
        "a17.e01_data",
        len(findings["e01_data"]) == E01_FILE_COUNT
        and all(row["ok"] for row in findings["e01_data"].values()),
        rows=findings["e01_data"],
    )
    _check(
        checks,
        "a17.no_repository_only_file",
        bool(members) and not findings["repository_only_present"],
        present=findings["repository_only_present"],
    )
    installed_path = work / "a19-installed.json"
    checkout_path = work / "a19-checkout.json"
    probe_cwd = work / "probe-cwd"
    probe_cwd.mkdir(exist_ok=True)
    me = str(Path(__file__).resolve())
    exits: dict[str, int | None] = dict.fromkeys(("venv", "lock", "wheel", "probe", "checkout"))
    python = _fresh_venv(work, wheel, logs, exits)
    if exits["wheel"] == 0:
        exits["probe"] = _run(
            [str(python), "-I", me, "probe", "--out", str(installed_path)],
            logs / "probe.log",
            cwd=probe_cwd,
        )
    exits["checkout"] = _run(
        [sys.executable, me, "probe", "--in-checkout", "--out", str(checkout_path)],
        logs / "checkout.log",
        PYTHONPATH=str(ROOT / "src"),
    )
    _check(checks, "a19.fresh_venv", all(code == 0 for code in exits.values()), exits=exits)
    installed = _json(installed_path)
    checkout = _json(checkout_path)
    records_sha256 = ships.get("benchmarks/s10/records.yaml", "")
    for name, ok in a19_findings(installed, checkout, records_sha256).items():
        if name == "c":
            said: dict[str, Any] = {
                "states": sorted(installed.get("c") or {}),
                "installed_sha256": sha256(json.dumps(installed.get("c"), sort_keys=True).encode()),
                "checkout_sha256": sha256(json.dumps(checkout.get("c"), sort_keys=True).encode()),
            }
        else:
            said = {name: installed.get(name)} if name in installed else {}
        _check(checks, f"a19.{name}", ok, **said)
    _check(
        checks,
        "a19.probe_outputs",
        installed_path.exists() and checkout_path.exists(),
        installed_sha256=sha256(installed_path.read_bytes()) if installed_path.exists() else None,
        checkout_sha256=sha256(checkout_path.read_bytes()) if checkout_path.exists() else None,
        module_file=installed.get("module_file"),
        version=installed.get("version"),
    )
    return checks


def run_f1f3_checks(commit: str, work: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """WHEEL-F1-F3: build the wheel at `commit` into `work`, install it into a fresh venv, run
    the F1/F3 probe there and in the checkout, judge; the checks and the findings."""
    logs = work / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    checks: list[dict[str, Any]] = []
    wheel, _ = wheel_members(_built(commit, work, logs, checks))
    installed_path = work / "f1f3-installed.json"
    checkout_path = work / "f1f3-checkout.json"
    probe_cwd = work / "probe-cwd"
    probe_cwd.mkdir(exist_ok=True)
    me = str(Path(__file__).resolve())
    exits: dict[str, int | None] = dict.fromkeys(("venv", "lock", "wheel", "probe", "checkout"))
    python = _fresh_venv(work, wheel, logs, exits)
    if exits["wheel"] == 0:
        exits["probe"] = _run(
            [str(python), "-I", me, "probe", "--f1-f3", "--out", str(installed_path)],
            logs / "f1f3-probe.log",
            cwd=probe_cwd,
        )
    exits["checkout"] = _run(
        [sys.executable, me, "probe", "--f1-f3", "--in-checkout", "--out", str(checkout_path)],
        logs / "f1f3-checkout.log",
        PYTHONPATH=str(ROOT / "src"),
    )
    installed = _json(installed_path)
    checkout = _json(checkout_path)
    index, package_paths = legacy_expectations(work / "export", commit)
    expected = {
        "installed": legacy_index_pairs(index, package_paths),
        "checkout": legacy_index_pairs(index),
    }
    found = f1f3_findings(installed, checkout, expected["checkout"], expected["installed"])
    sides = {"installed": installed, "checkout": checkout}
    _check(
        checks,
        "f1f3.probes",
        all(code == 0 for code in exits.values())
        and found["site_packages"]
        and found["no_extensions"],
        exits=exits,
        module_file={side: doc.get("module_file") for side, doc in sides.items()},
        entry_points={side: doc.get("entry_points") for side, doc in sides.items()},
        probe_sha256={
            side: sha256(path.read_bytes()) if path.exists() else None
            for side, path in (("installed", installed_path), ("checkout", checkout_path))
        },
    )
    digests = {
        side: doc.get("capabilities", {}).get("registry_sha256") for side, doc in sides.items()
    }
    _check(
        checks,
        "f1.registry_sha256",
        found["registry_sha256"],
        **{side: doc.get("capabilities") for side, doc in sides.items()},
    )
    listed = {side: _listed(doc) for side, doc in sides.items()}
    records = {
        side: {
            "pages": doc.get("records", {}).get("pages"),
            "items": len(doc.get("records", {}).get("items") or []),
            "error": doc.get("records", {}).get("error"),
            "all_legacy": listed[side] is not None,
            "sha256": sha256(json.dumps(listed[side]).encode())
            if listed[side] is not None
            else None,
            "expected": len(expected[side]),
            "equals_index": listed[side] == expected[side],
        }
        for side, doc in sides.items()
    }
    count = len(expected["checkout"])
    legacy = {"n": count, "n_pkg": len(expected["installed"]), "package_data_paths": package_paths}
    _check(
        checks,
        "f3.legacy_records",
        found["legacy_records"],
        **legacy,
        page_bound=page_bound(count),
        **records,
    )
    _check(
        checks,
        "f4.composed_identity",
        found["composed_identity"],
        **{side: doc.get("composed") for side, doc in sides.items()},
    )
    findings = {
        "registry_sha256": digests,
        "composed_identity": {side: doc.get("composed") for side, doc in sides.items()},
        "legacy_records": legacy,
        "wheel_sha256": sha256(wheel.read_bytes()) if wheel is not None else None,
    }
    return checks, findings


def run_f2_checks(commit: str, work: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """WHEEL-F2: build the wheel at `commit` into `work`, write the inputs in the checkout,
    install the wheel into a fresh venv, run the F2 probe there and in the checkout, judge; the
    checks and the findings."""
    logs = work / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    checks: list[dict[str, Any]] = []
    wheel, _ = wheel_members(_built(commit, work, logs, checks))
    inputs_path = work / "f2-inputs.json"
    try:
        inputs = f2_inputs()
    except Exception as error:  # noqa: BLE001 - f2.inputs fails by name; the probes find no file
        _check(checks, "f2.inputs", False, error=_raised(error))
        documents: dict[str, str] = {}
    else:
        inputs_path.write_bytes(canonical(inputs))
        said = inputs_findings(inputs)
        documents = said["documents"]
        _check(checks, "f2.inputs", said["ok"], **said)
    installed_path = work / "f2-installed.json"
    checkout_path = work / "f2-checkout.json"
    probe_cwd = work / "probe-cwd"
    probe_cwd.mkdir(exist_ok=True)
    me = str(Path(__file__).resolve())
    threads = dict.fromkeys(F2_THREADS, "1")
    flags = ["probe", "--f2", "--inputs", str(inputs_path)]
    exits: dict[str, int | None] = dict.fromkeys(("venv", "lock", "wheel", "probe", "checkout"))
    python = _fresh_venv(work, wheel, logs, exits)
    if exits["wheel"] == 0:
        exits["probe"] = _run(
            [str(python), "-I", me, *flags, "--out", str(installed_path)],
            logs / "f2-probe.log",
            cwd=probe_cwd,
            **threads,
        )
    exits["checkout"] = _run(
        [sys.executable, me, *flags, "--in-checkout", "--out", str(checkout_path)],
        logs / "f2-checkout.log",
        cwd=ROOT,
        PYTHONPATH=str(ROOT / "src"),
        **threads,
    )
    sides = {"installed": _json(installed_path), "checkout": _json(checkout_path)}
    registered = registered_r0(_committed_text(commit, F0_REGISTRY))
    found = f2_findings(sides["installed"], sides["checkout"], registered)
    _check(
        checks,
        "f2.probes",
        all(code == 0 for code in exits.values())
        and found["site_packages"]
        and found["no_extensions"]
        and found["threads"],
        exits=exits,
        module_file={side: doc.get("module_file") for side, doc in sides.items()},
        entry_points={side: doc.get("entry_points") for side, doc in sides.items()},
        threads={side: doc.get("threads") for side, doc in sides.items()},
        probe_sha256={
            side: sha256(path.read_bytes()) if path.exists() else None
            for side, path in (("installed", installed_path), ("checkout", checkout_path))
        },
    )
    runs = {side: doc.get("runs") or {} for side, doc in sides.items()}

    def each(field: str) -> dict[str, Any]:
        return {
            side: {
                key: {version: run.get(field) for version, run in pair.items()}
                for key, pair in found_runs.items()
            }
            for side, found_runs in runs.items()
        }

    r0 = each("artifact_r0_sha256")
    artifacts_sha256 = {
        side: {
            key: {
                version: sha256(canonical(run["artifacts"])) if "artifacts" in run else None
                for version, run in pair.items()
            }
            for key, pair in found_runs.items()
        }
        for side, found_runs in runs.items()
    }
    _check(
        checks,
        "f2.v2_runs_as_v1",
        found["v2_runs_as_v1"],
        r0=r0,
        artifacts_sha256=artifacts_sha256,
        status=each("status"),
        validation=each("validation"),
        outcome=each("outcome"),
        error=each("error"),
    )
    _check(checks, "f2.r0_registered", found["r0_registered"], registered=registered, r0=r0)
    refusal = {side: doc.get("refusal") for side, doc in sides.items()}
    _check(checks, "f2.refusal", found["refusal"], expected=F2_REFUSAL, **refusal)
    findings = {
        "documents": documents,
        "r0": r0,
        "registered": registered,
        "artifacts_sha256": artifacts_sha256,
        "refusal": {
            side: ((said or {}).get("N") or {}).get("raised", {}).get("unbound")
            for side, said in refusal.items()
        },
        "wheel_sha256": sha256(wheel.read_bytes()) if wheel is not None else None,
    }
    return checks, findings


def _probe_without_data(
    venv: Path, probe: Callable[[], int], data_file: Path = X17_DATA
) -> int | None:
    """A control: `probe`'s exit code with `data_file` deleted from the package installed in
    `venv`, None where the venv does not hold the file once. The file is put back, so that a
    second run into the same work directory finds the wheel as installed."""
    paths = list(venv.glob(f"lib/python*/site-packages/openflowsheet/{data_file.as_posix()}"))
    if len(paths) != 1:
        return None
    data = paths[0].read_bytes()
    paths[0].unlink()
    try:
        return probe()
    finally:
        paths[0].write_bytes(data)


def run_x17_checks(commit: str, work: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """WHEEL-X17: build the wheel at `commit` into `work`, write the inputs in the checkout,
    install the wheel into a fresh venv, run the X17 probe there and in the checkout, judge, then
    run the controls; the checks and the findings."""
    import corpus_identity  # noqa: PLC0415

    logs = work / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    checks: list[dict[str, Any]] = []
    wheel, _ = wheel_members(_built(commit, work, logs, checks))
    inputs_path = work / "x17-inputs.json"
    try:
        inputs = x17_inputs()
        said = x17_inputs_findings(inputs, corpus_identity.revision_document(*X17_PACKAGED))
    except Exception as error:  # noqa: BLE001 - x17.inputs fails by name; the probes find no file
        said = {"ok": False, "error": _raised(error)}
    else:
        inputs_path.write_bytes(canonical(inputs))
    _check(checks, "x17.inputs", said["ok"], **said)
    outs = {name: work / f"x17-{name}.json" for name in ("installed", "checkout", "deleted")}
    for path in outs.values():
        path.unlink(missing_ok=True)
    probe_cwd = work / "probe-cwd"
    probe_cwd.mkdir(exist_ok=True)
    me = str(Path(__file__).resolve())
    threads = dict.fromkeys(F2_THREADS, "1")
    flags = ["probe", "--x17", "--inputs", str(inputs_path)]
    exits: dict[str, int | None] = dict.fromkeys(("venv", "lock", "wheel", "probe", "checkout"))
    python = _fresh_venv(work, wheel, logs, exits)

    def probe_wheel(name: str) -> int:
        return _run(
            [str(python), "-I", me, *flags, "--out", str(outs[name])],
            logs / f"x17-{name}.log",
            cwd=probe_cwd,
            **threads,
        )

    exits["checkout"] = _run(
        [sys.executable, me, *flags, "--in-checkout", "--out", str(outs["checkout"])],
        logs / "x17-checkout.log",
        PYTHONPATH=str(ROOT / "src"),
        **threads,
    )
    deleted_exit = None
    if exits["wheel"] == 0:
        exits["probe"] = probe_wheel("installed")
        deleted_exit = _probe_without_data(work / "wheelvenv", lambda: probe_wheel("deleted"))
    documents = {name: _json(path) for name, path in outs.items()}
    installed, checkout = documents["installed"], documents["checkout"]
    sides = {"installed": installed, "checkout": checkout}
    sha = x17_record_sha(_committed_text(commit, LEGACY_INDEX))
    found = x17_findings(installed, checkout, sha)
    _check(
        checks,
        "x17.probes",
        all(code == 0 for code in exits.values())
        and all(found[k] for k in ("site_packages", "no_extensions", "threads", "no_coolprop")),
        exits=exits,
        **{
            key: {side: document.get(key) for side, document in sides.items()}
            for key in ("module_file", "entry_points", "threads", "coolprop")
        },
        probe_sha256={
            name: sha256(path.read_bytes()) if path.exists() else None
            for name, path in outs.items()
        },
    )
    parts = {
        state: {
            side: sha256(canonical(part)) if (part := x17_part(document, state)) else None
            for side, document in sides.items()
        }
        for state in ("a", "b")
    }
    errors = {
        state: {
            side: document.get("states", {}).get(state, {}).get("error")
            for side, document in sides.items()
        }
        for state in ("a", "b")
    }
    for name, state in (
        ("packaged_equal", "a"),
        ("packaged_numbers", "a"),
        ("packaged_refusals", "a"),
        ("unpackaged_refused", "b"),
    ):
        _check(checks, f"x17.{name}", found[name], part_sha256=parts[state], error=errors[state])
    failed = x17_controls(installed, checkout, documents["deleted"], sha)
    for name, expected in X17_CONTROLS.items():
        ran = name != "data_deleted" or deleted_exit == 0
        _check(
            checks,
            f"x17.control.{name}",
            ran and failed[name] == sorted(expected),
            fails=failed[name],
            expected=sorted(expected),
        )
    findings = {
        "documents": said.get("documents", {}),
        "part_sha256": parts,
        "record_sha256": sha,
        "controls": failed,
        "wheel_sha256": sha256(wheel.read_bytes()) if wheel is not None else None,
    }
    return checks, findings


def _head() -> str:
    return subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.strip()


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("mode", nargs="?", choices=("probe",), help="probe: A19's probe only")
    parser.add_argument("--commit", help="C; the checkout must be at it")
    parser.add_argument("--out", type=Path, help="the work directory (default: a temporary one)")
    parser.add_argument(
        "--in-checkout", action="store_true", help="probe: the checkout's (c) answers only"
    )
    item = parser.add_mutually_exclusive_group()
    item.add_argument(
        "--f1-f3", action="store_true", help="RC item WHEEL-F1-F3 (or its probe) instead"
    )
    item.add_argument("--f2", action="store_true", help="RC item WHEEL-F2 (or its probe) instead")
    item.add_argument("--x17", action="store_true", help="RC item WHEEL-X17 (or its probe) instead")
    item.add_argument("--l08", action="store_true", help="RC item WHEEL-L08 instead")
    parser.add_argument(
        "--inputs", type=Path, help="probe --f2 or --x17: the inputs the item wrote"
    )
    arguments = parser.parse_args(argv)
    if arguments.mode == "probe":
        if arguments.out is None:
            parser.error("probe needs --out")
        if arguments.l08:
            parser.error("--l08's probe is scripts/wheel_l08.py")
        if arguments.f2:
            if arguments.inputs is None:
                parser.error("probe --f2 needs --inputs")
            found = probe_f2(arguments.in_checkout, arguments.inputs)
        elif arguments.x17:
            if arguments.inputs is None:
                parser.error("probe --x17 needs --inputs")
            found = probe_x17(arguments.in_checkout, arguments.inputs)
        elif arguments.f1_f3:
            found = probe_f1f3(arguments.in_checkout)
        else:
            found = probe(arguments.in_checkout)
        arguments.out.write_text(json.dumps(found, indent=1, sort_keys=True) + "\n", "utf-8")
        return 0
    if arguments.commit is None:
        parser.error("--commit is required")
    head = _head()
    if head != arguments.commit:
        print(f"refused: {ROOT} is at {head}, not at {arguments.commit}", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory(prefix="wheel-data-") as scratch:
        work = arguments.out or Path(scratch)
        work.mkdir(parents=True, exist_ok=True)
        if arguments.f2:
            checks, findings = run_f2_checks(head, work)
            document = {
                "format": "wheel-f2-check-v1",
                "commit": head,
                "findings": findings,
                "checks": checks,
            }
            name, title = "wheel-f2-check.json", "wheel data check (F2)"
        elif arguments.x17:
            checks, findings = run_x17_checks(head, work)
            document = {
                "format": "wheel-x17-check-v1",
                "commit": head,
                "findings": findings,
                "checks": checks,
            }
            name, title = "wheel-x17-check.json", "wheel data check (X17)"
        elif arguments.l08:
            import wheel_l08  # noqa: PLC0415

            checks, findings = wheel_l08.run_checks(head, work)
            document = {
                "format": "wheel-l08-check-v1",
                "commit": head,
                "findings": findings,
                "checks": checks,
            }
            name, title = "wheel-l08-check.json", "wheel data check (L08)"
        elif arguments.f1_f3:
            checks, findings = run_f1f3_checks(head, work)
            document = {
                "format": "wheel-f1f3-check-v1",
                "commit": head,
                "findings": findings,
                "checks": checks,
            }
            name, title = "wheel-f1f3-check.json", "wheel data check (F1, F3)"
        else:
            checks = run_checks(head, work)
            document = {"format": "wheel-data-check-v1", "commit": head, "checks": checks}
            name, title = "wheel-data-check.json", "wheel data check"
        if arguments.out is not None:
            text = json.dumps(document, indent=1, sort_keys=True) + "\n"
            (work / name).write_text(text, encoding="utf-8")
    for entry in checks:
        print(f"{entry['result'].upper():4} {entry['id']}")
    print(json.dumps(document, sort_keys=True, separators=(",", ":")))
    passed = all(entry["result"] == "pass" for entry in checks)
    print(f"{title}: {'PASS' if passed else 'FAIL'}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
