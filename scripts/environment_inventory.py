"""The licence and library inventory of a built `nlp` environment, on any platform (X07b design
section 4.5).

It records, for the environment `python -m openflowsheet.environments build nlp` made: each conda
package with its name, version, build, SHA-256, declared licence and licence notices; each pip
distribution with the fields of `scripts/t07_licence_inventory.py`; and each library NLP-1's solve
has loaded (`openflowsheet._platform.loaded_libraries`), with the package that owns it. The solve is
the one of `scripts/m03_ipopt_inventory.py`, the older audit of Linux x86-64, which reads symbols
too and stays beside this one; the notices are read by its functions.

`judged` holds the rules. The inventory fails on a loaded library that no package owns, outside the
operating system's directories; on a loaded library under the GPL without GCC's exception, or under
a licence that `ACCEPTED`, `ACCEPTED_AS`, `ACCEPTED_ON_WINDOWS` or `UPSTREAM_TEXTS` does not hold;
on a package named `mkl` or `intel*`; on a loaded METIS other than conda-forge's `metis` 5.1.0; and
on any HSL name.
METIS, MKL and HSL are known here by file and package names only.

Usage (with this checkout's `src` importable; the cache the environment was built with must still
be there, for the packages' notices)::

    python scripts/environment_inventory.py --env PREFIX           # writes this platform's record
    python scripts/environment_inventory.py --env PREFIX --check   # makes it again and compares
    python scripts/environment_inventory.py --check --recorded linux-x86_64

The last form needs no environment: it judges a committed record again and compares its packages
with the packaged locks. Exit status: 0 when nothing fails, 1 on a failure or a difference (a
record is written either way), 2 when there is nothing to judge, for example a platform without a
record. The record holds no path, time or user name of the machine. Libraries of the operating
system are compared on Linux, where they are the C library's; on Windows and macOS they change with
the system's updates, so a difference there is printed only.
"""

from __future__ import annotations

import argparse
import importlib.metadata
import importlib.util
import json
import os
import posixpath
import re
import subprocess
import sys
import tempfile
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path, PurePath, PurePosixPath, PureWindowsPath
from typing import Any, Final

from openflowsheet import _platform
from openflowsheet.environments import layout, lock_hashes, lock_names, packaged_text
from openflowsheet.environments.lockfiles import normalized, parse_conda, parse_pip
from openflowsheet.environments.verify import verify

Row = dict[str, Any]

ROOT: Final = Path(__file__).resolve().parent.parent
FORMAT: Final = "environment-inventory-v1"
RECORDS: Final = ROOT / "benchmarks" / "x07b"
ENVIRONMENT: Final = "nlp"
OPERATING_SYSTEM: Final = "operating system"
BUILD: Final = "python -m openflowsheet.environments build nlp --prefix PREFIX --cache CACHE"

#: The declared licences of conda packages the user accepted for the `nlp` extra (N1, R-450;
#: `docs/m03-ipopt-audit.md` section 7). Another one on a loaded library is unresolved.
ACCEPTED: Final = frozenset(
    {
        "0BSD",
        "Apache-2.0",
        "Apache-2.0 WITH LLVM-exception",
        "BSD-2-Clause",
        "BSD-3-Clause",
        "BSD-3-Clause AND SMLNJ",
        "CECILL-C",
        "EPL-2.0",
        "GPL-3.0-only WITH GCC-exception-3.1",
        "LGPL-2.1-only",
        "MIT",
        "Python-2.0",
        "Zlib",
        "blessing",
        "bzip2-1.0.6",
    }
)
#: A package whose declaration its own notice corrects: (name, declared) to the licence the notice
#: must be (audit section 6.4: conda-forge's metadata of Ipopt is stale).
ACCEPTED_AS: Final = {("ipopt", "EPL-1.0"): "EPL-2.0"}
#: Microsoft's runtime, on Windows only (the user's signature, R-1343): package to declared licence.
ACCEPTED_ON_WINDOWS: Final[Mapping[str, str]] = {
    "ucrt": "LicenseRef-MicrosoftWindowsSDK10",
    "vc14_runtime": "LicenseRef-MicrosoftVisualCpp2015-2022Runtime",
    "vcomp14": "LicenseRef-MicrosoftVisualCpp2015-2022Runtime",
}
#: Microsoft's C++ runtime inside a wheel, which declares nothing for it (numpy's for Windows holds
#: `numpy.libs/msvcp140-<hash>.dll`); accepted on Windows by the same signature, and by R-1380.
MICROSOFT_RUNTIME: Final = re.compile(r"\A(msvcp|vcruntime|concrt|vcomp)\d+[-_.]", re.IGNORECASE)
#: The declared licences of the pip distributions' libraries: the default install's own
#: (ADR 0006; T08.A30), by distribution.
ACCEPTED_PIP: Final[Mapping[str, frozenset[str]]] = {
    "casadi": frozenset({"LGPL-3.0"}),
    "numpy": frozenset(
        {
            "BSD-3-Clause",
            "Copyright (c) 2005-2024, NumPy Developers.; OSI Approved :: BSD License",
            "LGPL-2.1-or-later",
        }
    ),
    "pyyaml": frozenset({"MIT; OSI Approved :: MIT License"}),
    "rpds-py": frozenset({"MIT"}),
    "scipy": frozenset(
        {
            "BSD-3-Clause-Attribution",
            "Copyright (c) 2001-2002 Enthought, Inc. 2003-2024, SciPy Developers.; "
            "OSI Approved :: BSD License",
            "LGPL-2.1-or-later",
        }
    ),
}
#: The classes of `licence_class` that pass.
PASSING: Final = frozenset({"identified", "lgpl", "gpl-with-gcc-runtime-exception", "microsoft"})

#: Audit section 6.5: the three libraries whose package ships a wrong notice or none, by package,
#: file name and folder of `benchmarks/m03/notices`.
SUBSTITUTED: Final = (
    ("libsqlite", re.compile(r"\A(lib)?sqlite3[.]", re.IGNORECASE), "libsqlite3"),
    ("libuuid", re.compile(r"\Alibuuid[.]", re.IGNORECASE), "libuuid"),
    ("mumps-seq", re.compile(r"\A(lib)?pord", re.IGNORECASE), "libpord"),
)
#: The compiler libraries in casadi's wheels, which hold no text for them: distribution, version and
#: file under `site-packages`, all three, to the folder of `benchmarks/m03/notices` with the text of
#: the project and the release that file comes from (the user's signature, R-1380). Another version
#: of casadi can bring other files: it needs its own rows, after its files are read.
UPSTREAM_TEXTS: Final[Mapping[tuple[str, str, str], str]] = {
    ("casadi", "3.8.0", "casadi/libgcc_s_seh-1.dll"): "casadi-gcc-runtime",
    ("casadi", "3.8.0", "casadi/libstdc++-6.dll"): "casadi-gcc-runtime",
    ("casadi", "3.8.0", "casadi/libwinpthread-1.dll"): "casadi-libwinpthread",
    ("casadi", "3.8.0", "casadi/libc++.1.0.dylib"): "casadi-libcxx",
}

FORBIDDEN_PACKAGE: Final = re.compile(r"\A(mkl|intel|onemkl)|hsl", re.IGNORECASE)
MKL_LIBRARY: Final = re.compile(r"\A(lib)?mkl_", re.IGNORECASE)
#: `hsl` anywhere in a file's name, or one of the HSL routines Ipopt can load by itself.
HSL_LIBRARY: Final = re.compile(r"hsl|\A(lib)?ma(27|57|77|86|97)", re.IGNORECASE)
METIS: Final = ("conda-forge", "metis", "5.1.0")

#: Where each system keeps its own libraries. `/usr/local` is not one of them. Windows loads its
#: antivirus, Defender, into every process, from a folder of its own that has the version in it.
SYSTEM_DIRECTORIES: Final = {
    "linux": re.compile(r"/(usr/)?lib(32|64)?/"),
    "macos": re.compile(r"/usr/lib/|/System/"),
    "windows": re.compile(
        r"[a-z]:\\(windows|programdata\\microsoft\\windows defender\\platform)\\", re.IGNORECASE
    ),
}


class NothingToJudgeError(Exception):
    """The inventory cannot be made or compared; `code` says why, the text what to do."""

    def __init__(self, code: str, detail: str) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code


def _sibling(name: str) -> Any:
    """Another script of this folder, as a module."""
    path = Path(__file__).resolve().parent / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


M03: Final = _sibling("m03_ipopt_inventory")
P03: Final = M03.P03
T07: Final = _sibling("t07_licence_inventory")


# -- whose a loaded library is, from paths as text ------------------------------------------------


def _pure(path: str) -> PurePath:
    """A path as its own platform reads it: only a Windows path holds a backslash."""
    return PureWindowsPath(path) if "\\" in path else PurePosixPath(path)


def _key(relative: str, platform_id: str) -> str:
    """A path under the environment as the owners' index spells it; Windows ignores case."""
    return relative.lower() if platform_id.startswith("windows-") else relative


def owner_index(installed: Iterable[tuple[Row, Iterable[str]]], platform_id: str) -> dict[str, Row]:
    """The owner of each file, from `(owner, its files relative to the environment)` pairs. The
    first package that lists a file owns it."""
    index: dict[str, Row] = {}
    for owner, files in installed:
        for name in files:
            index.setdefault(_key(name, platform_id), owner)
    return index


def library_row(path: str, prefix: str, index: Mapping[str, Row], platform_id: str) -> Row:
    """One loaded library with its owner: a package, the operating system, or `None`. A path
    outside both is recorded by its file name only, since it is of this machine."""
    pure = _pure(path)
    if pure.is_relative_to(_pure(prefix)):
        relative = pure.relative_to(_pure(prefix)).as_posix()
        return {"path": f"$ENV/{relative}", "owner": index.get(_key(relative, platform_id))}
    if SYSTEM_DIRECTORIES[platform_id.split("-")[0]].match(path):
        return {"path": path, "owner": {"manager": OPERATING_SYSTEM}}
    return {"path": f"(outside)/{pure.name}", "owner": None}


# -- the judgement, from a record's own rows ------------------------------------------------------


def _conda_class(library: Row, package: Row, platform_id: str) -> str:
    name, declared = package["name"], package["declared_licence"]
    if platform_id.startswith("windows-") and (name, declared) in ACCEPTED_ON_WINDOWS.items():
        return "microsoft"
    notices = library.get("notices", package["notices"])
    read = ACCEPTED_AS.get((name, declared), declared)
    if read != declared and all(read not in notice["identifiers"] for notice in notices):
        return "unresolved"
    category = str(M03.judge(declared, notices))
    accepted = read in ACCEPTED or category not in PASSING
    return category if accepted else "unresolved"


def _upstream_notices(library: Row) -> list[Row] | None:
    """The committed texts `UPSTREAM_TEXTS` gives a pip distribution's library, if any."""
    owner = library["owner"]
    relative = library["path"].partition("/site-packages/")[2]
    folder = UPSTREAM_TEXTS.get((owner["name"], owner["version"], relative))
    return None if folder is None else M03.recipe_notices(folder)


def _pip_class(library: Row, platform_id: str) -> str:
    licence, name = library["licence"], library["owner"]["name"]
    if "notices" in library:
        ours = library["notices"] == _upstream_notices(library)
        return str(M03.judge(None, library["notices"])) if ours else "unresolved"
    if (
        platform_id.startswith("windows-")
        and licence["source"] == "none"
        and MICROSOFT_RUNTIME.match(PurePosixPath(library["path"]).name)
    ):
        return "microsoft"
    if licence["licence"] == P03.ADR0006_A1_GCC_RUNTIME_LICENCE:
        known = name in P03.ADR0006_A1_GCC_RUNTIME_DISTRIBUTIONS
        return "gpl-with-gcc-runtime-exception" if known else "gpl-family"
    category = str(licence["category"])
    accepted = licence["licence"] in ACCEPTED_PIP.get(name, ()) or category not in PASSING
    return category if accepted else "unresolved"


def licence_class(library: Row, packages: Mapping[str, Row], platform_id: str) -> str | None:
    """The licence class of one loaded library; `None` where its owner has none to judge."""
    owner = library["owner"] or {}
    if owner.get("manager") == "conda-forge":
        return _conda_class(library, packages[owner["name"]], platform_id)
    return _pip_class(library, platform_id) if owner.get("manager") == "pypi" else None


def _is_audited_metis(owner: Row | None) -> bool:
    owner = owner or {}
    return (owner.get("manager"), owner.get("name"), owner.get("version")) == METIS


def _library_failures(library: Row) -> list[str]:
    path, owner = library["path"], library["owner"]
    name = PurePosixPath(path.replace("\\", "/")).name
    licence = library["licence_class"]
    rules = {
        "no package owns this loaded library": owner is None,
        f"licence of a loaded library: {licence}": licence is not None and licence not in PASSING,
        "a METIS other than conda-forge metis 5.1.0": "metis" in name.lower()
        and not _is_audited_metis(owner),
        "an HSL name": HSL_LIBRARY.search(name) is not None,
        "Intel MKL": MKL_LIBRARY.search(name) is not None,
    }
    return [f"{path}: {rule}" for rule, broken in rules.items() if broken]


def judged(facts: Row) -> Row:
    """`facts` with each library's licence class and the list of everything that fails."""
    packages = {package["name"]: package for package in facts["conda_packages"]}
    libraries = [
        library | {"licence_class": licence_class(library, packages, facts["platform"])}
        for library in facts["loaded_libraries"]
    ]
    names = [*packages, *(row["name"] for row in facts["pip_distributions"])]
    failures = [f"{n}: a package of this name" for n in names if FORBIDDEN_PACKAGE.search(n)]
    failures += [failure for library in libraries for failure in _library_failures(library)]
    return facts | {"loaded_libraries": libraries, "failures": failures}


# -- the facts, from a built environment ----------------------------------------------------------


def conda_row(prefix: Path, package: Row) -> Row:
    """One conda package from its `conda-meta` record, with the notices it ships."""
    if not Path(package.get("extracted_package_dir") or "").is_dir():
        raise NothingToJudgeError(
            "inventory_cache_missing",
            f"the package cache, which holds the notices of {package['name']}, is gone; build the "
            f"environment again and keep its cache: {BUILD}",
        )
    row = {name: package[name] for name in ("name", "version", "build", "sha256")}
    notices = M03.conda_notices(prefix, package)
    for notice in notices:
        notice["path"] = notice["path"].replace("\\", "/")
    return row | {"declared_licence": package.get("license"), "notices": notices}


def pip_distributions(site: Path) -> dict[str, importlib.metadata.Distribution]:
    """The distributions conda did not install, by normalized name."""
    found = {
        normalized(str(distribution.metadata["Name"])): distribution
        for distribution in importlib.metadata.distributions(path=[str(site)])
        if (distribution.read_text("INSTALLER") or "").strip() != "conda"
    }
    return dict(sorted(found.items()))


def _pip_hashes(platform_id: str) -> dict[str, list[str]]:
    """The wheels the packaged locks allow, by distribution."""
    hashes: dict[str, list[str]] = {}
    for lock in lock_names(ENVIRONMENT, platform_id)[1:]:
        pins = parse_pip(packaged_text(lock), lock)
        hashes |= {name: sorted(pin.hashes) for name, pin in pins.items()}
    return hashes


def _files(distribution: importlib.metadata.Distribution, site: str) -> list[str]:
    """A distribution's files relative to the environment, whose `site-packages` is `site`."""
    entries = distribution.files or []
    return [posixpath.normpath(posixpath.join(site, entry.as_posix())) for entry in entries]


def _own_licence(library: Row, sources: Mapping[str, Any], site: str) -> Row:
    """The licence facts a library has of its own, beside its conda package's: a substituted
    notice, or what its pip distribution says of it with, for `UPSTREAM_TEXTS`, the text."""
    owner, path = library["owner"] or {}, library["path"]
    if owner.get("manager") == "pypi":
        relative = path.removeprefix(f"$ENV/{site}/")
        licence = P03.attribute_object(relative, *sources[owner["name"]])
        notices = _upstream_notices(library)
        return {"licence": licence} | ({} if notices is None else {"notices": notices})
    for package, name, folder in SUBSTITUTED:
        if package == owner.get("name") and name.match(PurePosixPath(path).name):
            return {"notices": M03.recipe_notices(folder)}
    return {}


def _is_library(path: str) -> bool:
    """Whether a loaded file is a library or a program. Linux lists every mapped file."""
    return not sys.platform.startswith("linux") or bool(M03.is_elf(Path(path)))


def activated_path(prefix: Path, rest: str) -> str:
    """PATH on Windows as conda's activation makes it: the folders of the packages' DLLs, `rest`."""
    folders = ("", "Library/mingw-w64/bin", "Library/usr/bin", "Library/bin", "Scripts", "bin")
    return ";".join([*(str(prefix / folder) for folder in folders), rest])


def child_environment(prefix: Path, platform_id: str) -> dict[str, str]:
    """The variables of the interpreter that solves NLP-1: the older audit's, and on Windows the
    folders conda's activation puts on PATH, which hold the packages' DLLs."""
    environ: dict[str, str] = M03._child_environment(prefix)
    if platform_id.startswith("windows-"):
        kept = ("SYSTEMROOT", "WINDIR", "TEMP", "TMP", "USERPROFILE")
        environ |= {name: os.environ[name] for name in kept if name in os.environ}
        system = str(PureWindowsPath(environ.get("SYSTEMROOT", r"C:\Windows")) / "System32")
        environ["PATH"] = activated_path(prefix, system)
    return environ


_REPORT: Final = r"""
from openflowsheet.studies.nlp.loaded_stack import loaded_paths
print(json.dumps({"termination": termination, "loaded": loaded_paths()}))
"""


def loaded_after_nlp_1(prefix: Path, platform_id: str) -> list[str]:
    """The libraries loaded once NLP-1 is solved, in either order of importing the project and
    cyipopt: which copy of a runtime is loaded can depend on the order."""
    python = layout.interpreter(prefix, ENVIRONMENT, platform_id)
    loaded: set[str] = set()
    for order in ("project-first", "nlp-first"):
        with tempfile.TemporaryDirectory() as scratch:
            log = str(Path(scratch) / "ipopt.log")
            arguments = [str(ROOT / "src"), order, log, str(ROOT / "tests")]
            done = subprocess.run(
                [str(python), "-I", "-c", M03.SOLVE_NLP_1 + _REPORT, *arguments],
                capture_output=True, text=True, check=False, cwd=scratch,
                env=child_environment(prefix, platform_id),
            )  # fmt: skip
        if done.returncode != 0:
            raise NothingToJudgeError("inventory_solve_failed", f"{order}: {done.stderr[-3000:]}")
        loaded.update(json.loads(done.stdout.strip().splitlines()[-1])["loaded"])
    return sorted(path for path in loaded if _is_library(path))


def _checked_environment(prefix: Path) -> tuple[str, Path]:
    """The platform and the `site-packages` of an environment that is as locked."""
    platform_id = _platform.platform_id()
    problems = verify(prefix)
    site = None if platform_id is None else layout.site_packages(prefix, platform_id)
    if problems or platform_id is None or site is None:
        detail = "; ".join(problems) or "no site-packages directory"
        raise NothingToJudgeError("inventory_environment_invalid", f"{detail}; {BUILD}")
    return platform_id, site


def _owned_files(
    metas: Sequence[Row], pip: Mapping[str, importlib.metadata.Distribution], site: str
) -> list[tuple[Row, list[str]]]:
    """Each package as an owner, with its files relative to the environment."""
    conda = [
        ({"manager": "conda-forge"} | {k: meta[k] for k in ("name", "version", "build")}, meta)
        for meta in metas
    ]
    return [(owner, meta["files"]) for owner, meta in conda] + [
        ({"manager": "pypi", "name": name, "version": found.version}, _files(found, site))
        for name, found in pip.items()
    ]


def inventory(prefix: Path) -> Row:
    """The judged record of the environment at `prefix`."""
    prefix = prefix.resolve()
    platform_id, site_path = _checked_environment(prefix)
    site = site_path.relative_to(prefix).as_posix()
    metas = M03.conda_packages(prefix)
    pip = pip_distributions(site_path)
    index = owner_index(_owned_files(metas, pip, site), platform_id)
    sources = {name: P03.licence_sources(found, site_path) for name, found in pip.items()}
    loaded = loaded_after_nlp_1(prefix, platform_id)
    libraries = [library_row(path, str(prefix), index, platform_id) for path in loaded]
    for path, row in zip(loaded, libraries, strict=True):
        if row["owner"] is None:
            print(f"no package owns {path}")  # its folder is not in the record
    hashes = _pip_hashes(platform_id)
    return judged(
        {
            "format": FORMAT,
            "environment": ENVIRONMENT,
            "platform": platform_id,
            "locks": lock_hashes(ENVIRONMENT, platform_id),
            "conda_packages": [conda_row(prefix, meta) for meta in metas],
            "pip_distributions": [
                T07.distribution_fields(name, found) | {"wheels": hashes.get(name, [])}
                for name, found in pip.items()
            ],
            "loaded_libraries": [row | _own_licence(row, sources, site) for row in libraries],
        }
    )


# -- the committed records ------------------------------------------------------------------------


def record_path(platform_id: str) -> Path:
    return RECORDS / f"nlp-inventory-{platform_id}.json"


def committed_record(path: Path, platform_id: str) -> Row:
    """The committed record, or the refusal that says how to make one."""
    if not path.is_file():
        raise NothingToJudgeError(
            "inventory_record_missing",
            f"{platform_id} has no committed inventory ({path.name}), so nothing says which "
            f"libraries and licences are accepted there. On that platform: {BUILD}; then python "
            "scripts/environment_inventory.py --env PREFIX; review the file and commit it",
        )
    record: Row = json.loads(path.read_text(encoding="utf-8"))
    return record


def _system_libraries(record: Row) -> set[str]:
    owned = {"manager": OPERATING_SYSTEM}
    return {row["path"] for row in record["loaded_libraries"] if row["owner"] == owned}


def _comparable(record: Row) -> Row:
    if record["platform"].startswith("linux-"):
        return record
    system = _system_libraries(record)
    kept = [row for row in record["loaded_libraries"] if row["path"] not in system]
    return record | {"loaded_libraries": kept}


def differences(new: Row, committed: Row) -> list[str]:
    """The members in which two records differ, the operating system's own changes left out."""
    a, b = _comparable(new), _comparable(committed)
    return [f"{key} differs" for key in sorted(a.keys() | b.keys()) if a.get(key) != b.get(key)]


def recorded_problems(record: Row, platform_id: str) -> list[str]:
    """What is wrong with a committed record, judged without the environment."""
    lock = lock_names(ENVIRONMENT, platform_id)[0]
    locked = {(p.name, p.sha256) for p in parse_conda(packaged_text(lock), lock).values()}
    rules = {
        "it is of another platform": record["platform"] != platform_id,
        "it was made from other locks": record["locks"] != lock_hashes(ENVIRONMENT, platform_id),
        "its conda packages are not the lock's": locked
        != {(row["name"], row["sha256"]) for row in record["conda_packages"]},
        "its judgement is not what the rules give": judged(record) != record,
    }
    broken_rules = [rule for rule, broken in rules.items() if broken]
    return [*broken_rules, *judged(record)["failures"]]


# -- the command ----------------------------------------------------------------------------------


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--env", type=Path, help="the built environment")
    what.add_argument(
        "--recorded", choices=sorted(_platform.PLATFORM_IDS.values()), action="append",
        help="with --check: judge this platform's committed record, without an environment",
    )  # fmt: skip
    parser.add_argument("--check", action="store_true", help="compare, and write nothing")
    parser.add_argument("--out", type=Path, help="the record, in place of the committed one")
    return parser


def _summary(platform_id: str, problems: Sequence[str], passed: str) -> int:
    print("\n".join([*problems, f"{platform_id}: {'FAILED' if problems else passed}"]))
    return 1 if problems else 0


def _judge_recorded(platforms: Iterable[str]) -> int:
    results = []
    for platform_id in platforms:
        record = committed_record(record_path(platform_id), platform_id)
        problems = recorded_problems(record, platform_id)
        results.append(_summary(platform_id, problems, "the committed record passes"))
    return max(results)


def _judge_environment(prefix: Path, out: Path | None, check: bool) -> int:
    platform_id = str(_platform.platform_id())
    path = out or record_path(platform_id)
    committed = committed_record(path, platform_id) if check else None
    record = inventory(prefix)
    counts = f"{len(record['loaded_libraries'])} loaded libraries"
    if committed is None:
        path.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(record, indent=1, sort_keys=True) + "\n"
        path.write_text(text, encoding="utf-8", newline="\n")
        return _summary(platform_id, record["failures"], f"{counts}, wrote {path.name}")
    for name in sorted(_system_libraries(record) ^ _system_libraries(committed)):
        print(f"the operating system's libraries changed: {name}")
    problems = differences(record, committed) + record["failures"]
    return _summary(platform_id, problems, f"{counts}, {path.name} reproduced")


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    arguments = parser.parse_args(argv)
    if arguments.recorded and not arguments.check:
        parser.error("--recorded needs --check")
    try:
        if arguments.recorded:
            return _judge_recorded(arguments.recorded)
        return _judge_environment(arguments.env, arguments.out, arguments.check)
    except NothingToJudgeError as error:
        print(error)
        return 2


if __name__ == "__main__":
    sys.exit(main())
