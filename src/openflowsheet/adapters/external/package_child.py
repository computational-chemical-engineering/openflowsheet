"""The bootstrap of an external unit's Python model (X27; design note section 9).

Run by `adapters.external.session` as `python -I package_child.py <package> <script> [arguments]`,
or with `-m <module>` in place of the script; on Windows under `windows_child.py`, as every child.
It imports the standard library only and nothing of this package.

An isolated interpreter looks for no module beside its script, so a model could not import the
other files of its package. This puts the package, and only it, in front of the module path, and
keeps the package's directory free of bytecode, since its files are hashed.
"""

from __future__ import annotations

import os
import runpy
import sys


def main() -> None:
    package, *arguments = sys.argv[1:]
    sys.dont_write_bytecode = True
    sys.path.insert(0, package)
    if arguments[0] == "-m":
        sys.argv = arguments[1:]
        runpy.run_module(arguments[1], run_name="__main__", alter_sys=True)
    else:
        sys.argv = [os.path.join(package, arguments[0]), *arguments[1:]]
        runpy.run_path(sys.argv[0], run_name="__main__")


if __name__ == "__main__":
    main()
