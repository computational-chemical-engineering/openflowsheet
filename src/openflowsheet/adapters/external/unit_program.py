"""The program of an external unit's child: its package, its interpreter and its command line
(X27, design note sections 4.1 and 9).

The child works in the session's private directory, not in its package. So each argument of the
description's `command` that is a file of the package becomes that file's absolute path, and a
Python model runs under `package_child.py`, in an isolated interpreter that sees the package.
"""

from __future__ import annotations

import shutil
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from openflowsheet.adapters.external.launcher import ChildProgram, child_command
from openflowsheet.registry.external import ExternalDescription, ExternalDescriptionError
from openflowsheet.registry.selfhash import SelfHashUnavailableError, file_sha

__all__ = ["PACKAGE_CHILD", "ExternalProgram"]

#: The script that runs a Python model.
PACKAGE_CHILD: Final = Path(__file__).with_name("package_child.py")
#: The argument of `command` that stands for the interpreter.
PYTHON: Final = "{python}"


@dataclass(frozen=True)
class ExternalProgram:
    """A registered model: its checked `description`, its `package` (the directory of the
    description) and the interpreter that `{python}` names. `environment_root` is where the
    environment's Numba cache lives; without it the session's own directory."""

    description: ExternalDescription
    package: Path
    python: Path
    environment_root: Path | None = None

    def command(self, directory: Path, path: str) -> list[str]:
        """The command line of a child in `directory`; a program without `/` is looked up in
        `path`. Raises `FileNotFoundError` when there is none, and `ExternalDescriptionError` for
        an option of the interpreter other than `-m`."""
        package = self.package.resolve()
        program, *arguments = self.description.document["command"]
        given = [_placed(package, argument) for argument in arguments]
        if program != PYTHON:
            return [_found(package, program, path), *given]
        if not arguments or (arguments[0].startswith("-") and arguments[0] != "-m"):
            raise ExternalDescriptionError("external_description_invalid", pointer="/command/1")
        # no `absolute` of a link's target: a virtual environment is found by the link's own place
        child = ChildProgram(self.python.absolute(), PACKAGE_CHILD, directory)
        return [*child_command(child, handshake=False), str(package), *given]

    def moved_files(self) -> tuple[str, ...]:
        """The files of the package that are no longer those of the description's digests."""
        return tuple(
            name for name, digest in self.description.files.items() if self._sha(name) != digest
        )

    def _sha(self, name: str) -> str | None:
        try:
            return file_sha(self.package, name)
        except SelfHashUnavailableError:
            return None

    def limit_s(self, default: float) -> float:
        """The description's own time limit of a call, else `default`."""
        given: Mapping[str, float] = self.description.document.get("time", {})
        return float(given.get("limit_s", default))


def _placed(package: Path, argument: str) -> str:
    """`argument`, or the value of an option `--name=value`, as an absolute path when it is a file
    of the package."""
    option, equals, value = argument.partition("=") if argument.startswith("-") else ("", "", "")
    text = value if equals else argument
    place = package / text
    return f"{option}{equals}{place}" if text and place.is_file() else argument


def _found(package: Path, program: str, path: str) -> str:
    """The program of a model that is not in Python."""
    if "/" in program:
        return str(package / program)
    found = shutil.which(program, path=path)
    if found is None:
        raise FileNotFoundError(f"no program {program}")
    return found
