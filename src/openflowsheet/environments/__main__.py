"""`python -m openflowsheet.environments build | verify | lock` (X07b design section 4.3).

Exit status: 0 done or in order; 1 a build that failed, or an environment that is not its locks';
2 a request that is refused before anything is made."""

from __future__ import annotations

import argparse
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

from openflowsheet.environments import LOCKS, EnvironmentRefusedError
from openflowsheet.environments.build import build
from openflowsheet.environments.solve import SUBDIRS, solve
from openflowsheet.environments.verify import verify


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m openflowsheet.environments", description=__doc__
    )
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("build", help="make an environment from the packaged locks")
    make.add_argument("environment", choices=sorted(LOCKS))
    make.add_argument("--prefix", type=Path, required=True, help="where; it must not exist")
    make.add_argument("--cache", type=Path, help="keep the downloads here for the next build")
    make.add_argument(
        "--project",
        default="pypi",
        help="install openflowsheet from `pypi` (default: this version), a wheel file, or `none`",
    )
    make.set_defaults(run=_build)
    check = commands.add_parser("verify", help="compare an environment with the packaged locks")
    check.add_argument("prefix", type=Path)
    check.set_defaults(run=_verify)
    lock = commands.add_parser("lock", help="solve a new conda lock and print it (maintainers)")
    lock.add_argument("environment", choices=["nlp"])
    lock.add_argument("--platform", choices=sorted(SUBDIRS), required=True)
    lock.add_argument("--cache", type=Path, help="keep the downloads here")
    lock.set_defaults(run=_lock)
    return parser


def _build(arguments: argparse.Namespace) -> int:
    python = build(
        arguments.environment, arguments.prefix, cache=arguments.cache, project=arguments.project
    )
    print(f"built {arguments.environment}: {python}")
    return 0


def _verify(arguments: argparse.Namespace) -> int:
    problems = verify(arguments.prefix)
    for problem in problems:
        print(f"environment_not_as_locked: {problem}", file=sys.stderr)
    if not problems:
        print(f"{arguments.prefix}: as locked")
    return 1 if problems else 0


def _lock(arguments: argparse.Namespace) -> int:
    with tempfile.TemporaryDirectory(prefix="openflowsheet-lock-") as scratch:
        sys.stdout.write(solve(arguments.platform, arguments.cache or Path(scratch)))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    try:
        status: int = arguments.run(arguments)
    except EnvironmentRefusedError as refusal:
        print(refusal, file=sys.stderr)
        return refusal.status
    return status


if __name__ == "__main__":
    sys.exit(main())
