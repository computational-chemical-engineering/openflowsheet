"""The `trajectory` command (ADR 0066 Amendment 5): its arguments, the request of a page, the pages
of an answer put together, and the written table. `cli.command_trajectory` calls `run`.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from collections.abc import Callable, Mapping, Sequence
from typing import Any, Final

__all__ = ["add_arguments", "run"]

FORMATS: Final[tuple[str, ...]] = ("text", "json", "csv")


def add_arguments(command: argparse.ArgumentParser) -> None:
    command.add_argument("--project", required=True, help="the project directory")
    command.add_argument("--job", required=True, help="the id of a job of the kind transient")
    command.add_argument(
        "--variable",
        action="append",
        default=[],
        help="a variable's id, once for each; without one the variables are listed",
    )
    command.add_argument("--from", dest="t_from", type=float, default=None, help="first time, s")
    command.add_argument("--to", dest="t_to", type=float, default=None, help="last time, s")
    command.add_argument("--max-rows", type=int, default=200, help="2 to 2000 (default 200)")
    command.add_argument("--every", action="store_true", help="every stored row, none left out")
    command.add_argument("--format", choices=FORMATS, default="text")
    command.add_argument("--output", default=None, help="write to this file, not to stdout")


def run(
    arguments: argparse.Namespace,
    human: Callable[[Exception], str],
    print_refusal: Callable[..., int],
) -> int:
    """Named quantities of a run in time against time, as text, JSON or CSV, or the list of them;
    the exit code. `human` and `print_refusal` are the command line's own."""
    from openflowsheet.application.authz import PolicyRefusedError
    from openflowsheet.application.errors import ApplicationError
    from openflowsheet.application.local import LocalApplication
    from openflowsheet.application.operations import dispatch
    from openflowsheet.application.store_records import StoreError

    try:
        application = LocalApplication.open(arguments.project)
    except (StoreError, PolicyRefusedError) as error:
        print(human(error), file=sys.stderr)
        return 1
    with application:
        try:
            document = _assembled(
                lambda asked: dispatch(application, "get_trajectory", asked), _request(arguments)
            )
        except ApplicationError as refused:
            return print_refusal(refused.error, document=arguments.format == "json")
    _write(document, arguments)
    return 0


def _request(arguments: argparse.Namespace) -> dict[str, Any]:
    """The `get_trajectory` request of the first page."""
    asked: dict[str, Any] = {"job_id": arguments.job, "max_rows": arguments.max_rows}
    if arguments.variable:
        asked |= {"variables": arguments.variable, "every": arguments.every}
    given = {"t_from": arguments.t_from, "t_to": arguments.t_to}
    return asked | {name: t for name, t in given.items() if t is not None}


def _assembled(fetch: Callable[[dict[str, Any]], Any], asked: Mapping[str, Any]) -> dict[str, Any]:
    """The answer to `asked` with the rows, or the listed variables, of all its pages."""
    whole: dict[str, Any] = fetch(dict(asked))
    paged = "rows" if whole["fields"] else "variables"
    while whole["next_cursor"] is not None:
        page = fetch({**asked, "cursor": whole["next_cursor"]})
        whole[paged] = whole[paged] + page[paged]
        whole["next_cursor"] = page["next_cursor"]
    whole["returned"] = len(whole["rows"])
    return whole


def _write(document: Mapping[str, Any], arguments: argparse.Namespace) -> None:
    """The answer in `--format`, to stdout or to the file `--output` names."""
    render = {"text": _text, "json": _json, "csv": _csv}[arguments.format]
    text = render(document)
    if arguments.output is None:
        sys.stdout.write(text)
    else:
        with open(arguments.output, "w", encoding="utf-8", newline="") as out:
            out.write(text)


def _json(document: Mapping[str, Any]) -> str:
    return json.dumps(document, indent=2, ensure_ascii=False) + "\n"


def _table(document: Mapping[str, Any]) -> list[Sequence[Any]]:
    """The head and the rows: the values, or the list of the variables."""
    variables = document["variables"]
    if not document["fields"]:
        listed = [[column["id"], column["kind"], column["unit"] or ""] for column in variables]
        return [["id", "kind", "unit"], *listed]
    head = [f"{column['id']} [{column['unit'] or '?'}]" for column in variables]
    return [["t [s]", "order", *head], *document["rows"]]


def _csv(document: Mapping[str, Any]) -> str:
    out = io.StringIO()
    csv.writer(out, lineterminator="\n").writerows(_table(document))
    return out.getvalue()


def _shown(cell: Any) -> str:
    return f"{cell:.8g}" if isinstance(cell, float) else str(cell)


def _text(document: Mapping[str, Any]) -> str:
    cells = [[_shown(cell) for cell in row] for row in _table(document)]
    widths = [max(map(len, column)) for column in zip(*cells, strict=True)]
    adjust = str.rjust if document["fields"] else str.ljust
    lines = [
        "  ".join(adjust(cell, width) for cell, width in zip(row, widths, strict=True)).rstrip()
        for row in cells
    ]
    return "\n".join([*lines, *_remarks(document)]) + "\n"


def _remarks(document: Mapping[str, Any]) -> list[str]:
    """What the table alone does not say."""
    found = [""] if document["fields"] or not document["complete"] else []
    for column in document["summary"] or ():
        least, greatest = (
            f"{_shown(column[name]['value'])} at {_shown(column[name]['t'])} s"
            for name in ("least", "greatest")
        )
        found.append(f"{column['id']}: least {least}, greatest {greatest}")
    if document["thinned"] is not None:
        found.append(
            f"{document['returned']} of {document['stored']} stored rows; --every gives all"
        )
    if not document["complete"]:
        found.append("the run has not ended, or was interrupted: these are the rows written so far")
    return found
