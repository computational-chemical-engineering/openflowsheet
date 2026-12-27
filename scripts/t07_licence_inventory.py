"""T07 W6d, gate G19: the licence inventory of the optional `server` extra's closure.

Design note §11.1 and D-Q5. The closure is every distribution reachable from the `server` extra's
requirements in `pyproject.toml`, walked through each installed distribution's `Requires-Dist`
with its environment markers evaluated for the running interpreter (so `pywin32`, which `mcp`
requires on Windows only, is not in a Linux closure) and with requested extras followed
(`pyjwt[crypto]` brings `cryptography`). Every term is **read from the installed distribution** —
`License-Expression`, else `License` plus the licence classifiers, and the SHA-256 of every licence
file under `.dist-info/` — never guessed, per ADR 0006's rule that a term is read from a shipped
notice or recorded as unresolved.

The verdict fails on

- a **GPL-family** licence (LGPL and AGPL included) anywhere in the closure: D-Q5 sends it to the
  design lane;
- an **unresolved** licence: no expression, no `License` field, no classifier and no licence file;
- a licence **outside `ALLOWED`**: G19 itself only forbids the two above, but a new licence family
  is a design-lane question too (T07 W6d brief), so the list is closed and every entry is justified.
  `ALLOWED_FOR` admits a term for one named distribution only (pywin32's `PSF`, R-1063).

`compiled` is read from the installed wheel's `WHEEL` file (`Root-Is-Purelib: false`, or a tag other
than `*-none-any`). The wheel SHA-256s are of the wheel files themselves, which an installed
environment does not keep; `--wheels DIR` hashes the files in a directory filled by `pip download`
(both CI architectures, W0.6's commands), and without it the record's `wheels` are empty. The keys
are `x86_64` and `aarch64` for Linux, `macos-arm64` and `windows-x86_64` for the others (X07b).

`--extra coolprop` (S07 spec §17.3, R-624) judges the `coolprop` extra's increment over the base
install: a distribution that is also in the closure of `[project].dependencies` (a *base member*,
numpy) is listed in `base_members`, held to its `requirements.lock` pin, and not judged here —
the base install is T08.A30's. Every other row goes through the same verdict against the same
`ALLOWED`.

Usage (in an environment that has the extra, e.g. `pip install -r requirements.lock`):
    python scripts/t07_licence_inventory.py [--wheels DIR] [--out docs/t07-server-licences.json]
    python scripts/t07_licence_inventory.py --extra coolprop [--wheels DIR] \\
        [--out docs/s07-coolprop-licences.json]

Exit status 0 when the verdict passes, 1 when it fails; the record is written either way.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata as metadata
import json
import re
import struct
import sys
import tomllib
import zipfile
from pathlib import Path
from typing import TYPE_CHECKING, Any

# `packaging` is imported where it is used: `scripts/environment_inventory.py` takes
# `distribution_fields` in an `nlp` environment, which holds it on Linux x86-64 only.
if TYPE_CHECKING:
    from packaging.requirements import Requirement

ROOT = Path(__file__).resolve().parent.parent
FORMAT = "t07-server-licences-v1"
FORMAT_COOLPROP = "s07-coolprop-licences-v1"
LOCK = ROOT / "requirements.lock"

GPL_FAMILY = re.compile(r"\b(A|L)?GPL|GNU (Lesser |Affero |Library )?General Public", re.IGNORECASE)

# Every licence the closure may carry, as the distribution declares it (`License-Expression`, else
# the `License` field). A licence not listed here fails the verdict and goes to the design lane.
ALLOWED: dict[str, str] = {
    "MIT": "permissive",
    "MIT-0": "permissive (MIT without the attribution condition); cffi",
    "BSD-3-Clause": "permissive",
    "Apache-2.0": "permissive",
    "Apache-2.0 OR BSD-3-Clause": "permissive, dual; cryptography",
    "PSF-2.0": "permissive (Python Software Foundation licence); typing_extensions, already in the "
    "base closure through jsonschema",
    "MPL-2.0": "weak, file-level copyleft, used unmodified; certifi (httpx's CA bundle, no drop-in "
    "replacement). Accepted by the build lane under ADR 0006: docs/T07_DECISIONS.md, decision E5",
}

# A term allowed for one distribution only, keyed by (PEP 503 name, declared term): a ruling that
# admits one distribution's term does not open that family to the rest of the closure, and a new
# term declared by the same distribution fails again.
ALLOWED_FOR: dict[tuple[str, str], str] = {
    ("pywin32", "PSF"): "Python Software Foundation licence, compiled; `mcp`'s Windows-only "
    "requirement, absent from a Linux or macOS closure. Allowed as a Windows-only dependency of "
    "the server extra by Frank (Decision Desk ofs-x07a-pywin32-licence, option A): R-1063",
}


# A library that a wheel of the extra carries beside its own modules (`<name>.libs/`, put there by
# `delvewheel` or `auditwheel`), admitted by (PEP 503 name, path) with its bytes. Any other file
# there, or other bytes at that path, fails the verdict.
ADMITTED_BUNDLED: dict[tuple[str, str], dict[str, str]] = {
    ("coolprop", "coolprop.libs/msvcp140-a4c2229bdc2a2a630acdc095b4d86008.dll"): {
        "sha256": "a4c2229bdc2a2a630acdc095b4d86008e5c3e3bc7773174354f3da4f5beb9cde",
        "name": "Microsoft's C++ runtime library msvcp140",
        "accepted": "Decision Desk ofs-08-coolprop-windows, choice A, signed 2026-12-27 07:09:59Z",
    },
}

# (record key, what a wheel's platform tag holds for it), X07b design section 4.5.
WHEEL_PLATFORMS = (
    ("x86_64", "linux", "x86_64"),
    ("aarch64", "linux", "aarch64"),
    ("macos-arm64", "macosx", "arm64"),
    ("windows-x86_64", "win", "amd64"),
)


def extra_requirements(pyproject: Path, extra: str) -> list[Requirement]:
    from packaging.requirements import Requirement  # noqa: PLC0415

    with pyproject.open("rb") as handle:
        project = tomllib.load(handle)["project"]
    return [Requirement(text) for text in project["optional-dependencies"][extra]]


def base_requirements(pyproject: Path) -> list[Requirement]:
    from packaging.requirements import Requirement  # noqa: PLC0415

    with pyproject.open("rb") as handle:
        project = tomllib.load(handle)["project"]
    return [Requirement(text) for text in project["dependencies"]]


def lock_pins(lock: Path) -> dict[str, str]:
    """`requirements.lock`'s `name==version` pins, keyed by canonical name."""
    from packaging.utils import canonicalize_name  # noqa: PLC0415

    pins: dict[str, str] = {}
    for line in lock.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#") and "==" in line:
            name, version = line.split("==", 1)
            pins[canonicalize_name(name)] = version.strip()
    return pins


def _wanted(requirement: Requirement, extras: set[str]) -> bool:
    if requirement.marker is None:
        return True
    return any(requirement.marker.evaluate({"extra": extra}) for extra in extras | {""})


def closure(roots: list[Requirement]) -> dict[str, metadata.Distribution]:
    """Every installed distribution reachable from `roots`, keyed by canonical name."""
    from packaging.requirements import Requirement  # noqa: PLC0415
    from packaging.utils import canonicalize_name  # noqa: PLC0415

    found: dict[str, metadata.Distribution] = {}
    extras: dict[str, set[str]] = {}
    queue = [requirement for requirement in roots if _wanted(requirement, set())]
    while queue:
        requirement = queue.pop()
        name = canonicalize_name(requirement.name)
        requested = set(requirement.extras)
        if name in found and requested <= extras[name]:
            continue
        # An absent distribution is a broken environment, not a licence question: let it raise.
        distribution = found.get(name) or metadata.distribution(requirement.name)
        if not requirement.specifier.contains(distribution.version, prereleases=True):
            raise SystemExit(f"{name} {distribution.version} does not satisfy {requirement}")
        found[name] = distribution
        extras[name] = extras.get(name, set()) | requested
        for text in distribution.requires or []:
            child = Requirement(text)
            if _wanted(child, extras[name]):
                queue.append(child)
    return found


def _licence_files(distribution: metadata.Distribution, crlf_is_lf: bool = False) -> dict[str, str]:
    files: dict[str, str] = {}
    for entry in distribution.files or []:
        path = str(entry)
        if ".dist-info/" not in path:
            continue
        inside = path.split(".dist-info/", 1)[1]
        base = inside.rsplit("/", 1)[-1].upper()
        if inside.startswith("licenses/") or base.startswith(
            ("LICENSE", "LICENCE", "COPYING", "NOTICE", "AUTHORS")
        ):
            data = Path(str(entry.locate())).read_bytes()
            if crlf_is_lf:
                data = data.replace(b"\r\n", b"\n")
            files[inside] = hashlib.sha256(data).hexdigest()
    return dict(sorted(files.items()))


def _compiled(distribution: metadata.Distribution) -> bool:
    wheel = distribution.read_text("WHEEL") or ""
    fields = [line.split(":", 1) for line in wheel.splitlines() if ":" in line]
    purelib = [value.strip().lower() for key, value in fields if key.strip() == "Root-Is-Purelib"]
    tags = [value.strip() for key, value in fields if key.strip() == "Tag"]
    return purelib != ["true"] or any(not tag.endswith("-none-any") for tag in tags)


def _file_version(data: bytes) -> str | None:
    """The file version in a Windows binary's version resource (`VS_FIXEDFILEINFO`), if any."""
    at = data.find(struct.pack("<I", 0xFEEF04BD))
    if at < 0:
        return None
    _, _, high, low = struct.unpack_from("<4I", data, at)
    return f"{high >> 16}.{high & 0xFFFF}.{low >> 16}.{low & 0xFFFF}"


def _is_bundled(name: str, path: str) -> bool:
    return path.startswith(f"{name}.libs/") and not path.endswith("/")


def _admitted(name: str, path: str, digest: str) -> bool:
    return ADMITTED_BUNDLED.get((name, path), {}).get("sha256") == digest


def _bundled_row(name: str, path: str, data: bytes) -> dict[str, Any]:
    digest = hashlib.sha256(data).hexdigest()
    ruling = ADMITTED_BUNDLED[name, path] if _admitted(name, path, digest) else {}
    return {"file": path, "sha256": digest, "version": _file_version(data), **ruling}


def _installed_bundled(name: str, distribution: metadata.Distribution) -> list[dict[str, Any]]:
    return [
        _bundled_row(name, str(entry), Path(str(entry.locate())).read_bytes())
        for entry in distribution.files or []
        if _is_bundled(name, str(entry))
    ]


def _wheel_bundled(name: str, wheel: Path) -> list[dict[str, Any]]:
    with zipfile.ZipFile(wheel) as archive:
        return [
            _bundled_row(name, path, archive.read(path))
            for path in sorted(archive.namelist())
            if _is_bundled(name, path)
        ]


def _wheels(
    directory: Path | None, name: str, version: str, bundled: bool
) -> dict[str, dict[str, Any]]:
    """The downloaded wheels of one distribution, keyed by platform (`any`, `x86_64` and `aarch64`
    on Linux, `macos-arm64`, `windows-x86_64`). With `bundled`, a wheel that carries libraries
    lists them."""
    from packaging.utils import parse_wheel_filename  # noqa: PLC0415

    if directory is None:
        return {}
    found: dict[str, dict[str, Any]] = {}
    for path in sorted(directory.glob("*.whl")):
        wheel_name, wheel_version, _, tags = parse_wheel_filename(path.name)
        if wheel_name != name or str(wheel_version) != version:
            continue
        platforms = {tag.platform for tag in tags}
        key = (
            "any"
            if platforms == {"any"}
            else next(
                (
                    key
                    for key, system, arch in WHEEL_PLATFORMS
                    if any(system in p and arch in p for p in platforms)
                ),
                "other",
            )
        )
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        found[key] = {"file": path.name, "sha256": digest}
        if bundled and (libraries := _wheel_bundled(name, path)):
            found[key]["bundled"] = libraries
    return found


def verdict_of(entry: dict[str, Any]) -> str:
    declared = entry["license_expression"] or entry["license"]
    text = " ".join(filter(None, [declared, *entry["license_classifiers"]]))
    if GPL_FAMILY.search(text):
        return "gpl-family"
    if not (declared or entry["license_classifiers"] or entry["license_files"]):
        return "unresolved"
    if declared not in ALLOWED and (entry["name"], declared) not in ALLOWED_FOR:
        return "not-allowed"
    return "ok"


def distribution_fields(
    name: str, distribution: metadata.Distribution, *, crlf_is_lf: bool = False
) -> dict[str, Any]:
    """One distribution's licence terms, read from its installed metadata. With `crlf_is_lf` a
    licence file is hashed with its line ends made LF (CoolProp's Windows wheel has CRLF)."""
    meta = distribution.metadata
    licence = meta.get("License")
    return {
        "name": name,
        "version": distribution.version,
        "license_expression": meta.get("License-Expression"),
        # A few distributions put the whole licence text in `License`; its first line names it.
        "license": None if licence is None else licence.strip().splitlines()[0],
        "license_classifiers": sorted(
            value.removeprefix("License :: ")
            for value in meta.get_all("Classifier") or []
            if value.startswith("License ::")
        ),
        "license_files": _licence_files(distribution, crlf_is_lf),
        "compiled": _compiled(distribution),
    }


def inventory(pyproject: Path, wheels: Path | None, extra: str = "server") -> dict[str, Any]:
    roots = extra_requirements(pyproject, extra)
    members = closure(roots)
    base_members: list[dict[str, str]] = []
    if extra != "server":
        pins = lock_pins(LOCK)
        for name in sorted(closure(base_requirements(pyproject)).keys() & members.keys()):
            version = members.pop(name).version
            if pins.get(name) != version:
                raise SystemExit(f"{name}: off-lock {version} (lock: {pins.get(name)})")
            base_members.append({"name": name, "version": version})
    # The server record is older than both rules and is not taken again with them. Bundled
    # libraries are judged in the distributions the extra names, not in what they depend on.
    increment = extra != "server"
    named = {requirement.name.lower() for requirement in roots} if increment else set()
    rows = []
    unadmitted: set[str] = set()
    for name, distribution in sorted(members.items()):
        entry = distribution_fields(name, distribution, crlf_is_lf=increment)
        entry["wheels"] = _wheels(wheels, name, distribution.version, name in named)
        entry["verdict"] = verdict_of(entry)
        rows.append(entry)
        if name in named:
            libraries = _installed_bundled(name, distribution)
            for wheel in entry["wheels"].values():
                libraries += wheel.get("bundled", [])
            unadmitted |= {
                f"{name}: bundled library not admitted: {library['file']}"
                for library in libraries
                if not _admitted(name, library["file"], library["sha256"])
            }
    record: dict[str, Any] = {
        "format": FORMAT if extra == "server" else FORMAT_COOLPROP,
        "extra": extra,
        "requirements": [str(requirement) for requirement in roots],
        "python": ".".join(str(part) for part in sys.version_info[:3]),
        "distributions": rows,
        "failures": [f"{row['name']}: {row['verdict']}" for row in rows if row["verdict"] != "ok"]
        + sorted(unadmitted),
    }
    if extra != "server":
        record["base_members"] = base_members
    return record


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pyproject", type=Path, default=ROOT / "pyproject.toml")
    parser.add_argument("--wheels", type=Path, help="a directory of `pip download`ed wheels")
    parser.add_argument("--out", type=Path, help="write the record here (JSON)")
    parser.add_argument("--extra", choices=["server", "coolprop"], default="server")
    args = parser.parse_args()
    record = inventory(args.pyproject, args.wheels, args.extra)
    text = json.dumps(record, indent=1, sort_keys=True) + "\n"
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    for row in record["distributions"]:
        declared = row["license_expression"] or row["license"] or "—"
        compiled = "compiled" if row["compiled"] else "pure"
        print(f"{row['name']} {row['version']}: {declared} ({compiled}) {row['verdict']}")
    count = len(record["distributions"])
    if record["failures"]:
        print(f"G19 FAILED ({count} distributions): " + "; ".join(record["failures"]))
        return 1
    print(f"G19: {count} distributions, no GPL-family, unresolved or unlisted licence")
    return 0


if __name__ == "__main__":
    sys.exit(main())
