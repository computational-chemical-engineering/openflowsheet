"""K0 (ADR 0079 D2, D8): the release dry run of both distributions. Nothing is uploaded.

    python scripts/k0_release_dry_run.py <openflowsheet dist dir> <kernel dist dir>

After `twine check --strict` on both sets, this checks what a release from one tag must hold:
OpenFlowsheet's sdist and one pure `py3-none-any` wheel; the kernel's sdist and one stable-ABI
(`cp312-abi3`) wheel for each of the four CI platforms, each at most 2 MB; one version across
both; and OpenFlowsheet's wheel naming the kernel only under its `native` extra, at that exact
version (DECISION K0-7). Prints one summary line; exits 0 only on success.
"""

from __future__ import annotations

import email.parser
import re
import sys
import zipfile
from pathlib import Path

PLATFORMS = {
    "linux x86-64": re.compile(r"manylinux_2_28_x86_64"),
    "linux aarch64": re.compile(r"manylinux_2_28_aarch64"),
    "windows amd64": re.compile(r"win_amd64"),
    "macos arm64": re.compile(r"macosx_\d+_\d+_arm64"),
}
WHEEL_LIMIT = 2 * 1024 * 1024


def _requires(wheel: Path) -> list[str]:
    with zipfile.ZipFile(wheel) as archive:
        (name,) = [n for n in archive.namelist() if n.endswith(".dist-info/METADATA")]
        metadata = email.parser.Parser().parsestr(archive.read(name).decode("utf-8"))
    return list(metadata.get_all("Requires-Dist") or [])


def main(argv: list[str]) -> int:
    ofs_dir, kernel_dir = Path(argv[0]), Path(argv[1])
    problems: list[str] = []
    ofs_wheels = sorted(ofs_dir.glob("openflowsheet-*.whl"))
    ofs_sdists = sorted(ofs_dir.glob("openflowsheet-*.tar.gz"))
    if len(ofs_wheels) != 1 or len(ofs_sdists) != 1:
        problems.append(f"openflowsheet: {len(ofs_wheels)} wheels, {len(ofs_sdists)} sdists")
        return _report(problems)
    version = ofs_wheels[0].name.split("-")[1]
    if not ofs_wheels[0].name.endswith("-py3-none-any.whl"):
        problems.append(f"{ofs_wheels[0].name} is not pure")
    kernel_wheels = sorted(kernel_dir.glob("openflowsheet_native-*.whl"))
    if [p.name for p in kernel_dir.glob("*.tar.gz")] != [f"openflowsheet_native-{version}.tar.gz"]:
        problems.append(f"kernel sdist at {version} missing or extra sdists present")
    for label, pattern in PLATFORMS.items():
        found = [w for w in kernel_wheels if pattern.search(w.name)]
        if len(found) != 1:
            problems.append(f"{label}: {len(found)} kernel wheels")
    for wheel in kernel_wheels:
        if wheel.name.split("-")[1] != version:
            problems.append(f"{wheel.name}: version differs from {version}")
        if "-cp312-abi3-" not in wheel.name:
            problems.append(f"{wheel.name}: not cp312-abi3")
        if wheel.stat().st_size > WHEEL_LIMIT:
            problems.append(f"{wheel.name}: {wheel.stat().st_size} B > 2 MB")
    native = [r for r in _requires(ofs_wheels[0]) if r.startswith("openflowsheet-native")]
    if len(native) != 1 or f"=={version}" not in native[0] or 'extra == "native"' not in native[0]:
        problems.append(f"openflowsheet's kernel requirement is {native}")
    sizes = ", ".join(f"{w.name.split('-')[-1][:-4]} {w.stat().st_size} B" for w in kernel_wheels)
    return _report(problems, f"{version}; {len(kernel_wheels)} kernel wheels ({sizes})")


def _report(problems: list[str], detail: str = "") -> int:
    if problems:
        print(f"k0_release_dry_run: FAIL, {'; '.join(problems)}")
        return 1
    print(f"k0_release_dry_run: PASS, {detail}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
