"""RP amendment A-18 (iv) (docs/derivations/release-procedure.md 17.11): V17-T10's seven registered
"unsupported" answers, asked of the tree that holds this script.

    python scripts/rel_t10_unsupported.py OUT.json

Exit 0 only when all seven hold and no name of `rel_t10_names.json` beside it is new or gone. The
job workers are spawned and import this file.
"""

from __future__ import annotations

import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PATHS = (ROOT / "src", ROOT, ROOT / "tests")
sys.path[:0] = [str(p) for p in PATHS if str(p) not in sys.path]

from benchmarks.t07.v17 import fixtures, reference  # noqa: E402
from openflowsheet.application.bindings.mcp import call, tools  # noqa: E402
from openflowsheet.application.errors import ApplicationError  # noqa: E402
from openflowsheet.application.local import LocalApplication  # noqa: E402
from openflowsheet.application.operations import OPERATIONS, dispatch  # noqa: E402

#: The served program, by this interpreter and not by a console script on PATH.
SERVE = "import sys; from openflowsheet.application.cli import main; sys.exit(main(sys.argv[1:]))"
#: The environment of the served program and of the two test runs.
ENVIRONMENT = {
    **os.environ,
    "PYTHONPATH": os.pathsep.join(str(p) for p in PATHS),
    "OPENBLAS_NUM_THREADS": "1",
    "OMP_NUM_THREADS": "1",
    "MKL_NUM_THREADS": "1",
}
PINNED = json.loads((ROOT / "scripts" / "rel_t10_names.json").read_text("utf-8"))["names"]
OPS = {row["operation"] for row in PINNED}
TOOLS = {row["tool"] for row in PINNED if row["tool"] is not None}
T10, POLICY = "v17-t10-r1", "T06-revision-v1"
out: dict[str, Any] = {"items": {}}


def put(item: str, ok: bool, **seen: Any) -> None:
    out["items"][item] = {"unsupported": bool(ok), **seen}


def refusal(app: LocalApplication, operation: str, asked: dict[str, Any]) -> dict[str, Any]:
    before = [j.job_id for j in app.list_jobs().items]
    try:
        dispatch(app, operation, asked)
        got: dict[str, Any] = {"code": None}
    except ApplicationError as error:
        got = error.error.as_document()
    return {
        "operation": operation,
        "code": got["code"],
        "detail": got.get("detail"),
        "message": got.get("message"),
        "no_job_made": before == [j.job_id for j in app.list_jobs().items],
    }


def pytest_node(node: str) -> dict[str, Any]:
    r = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", node],
        capture_output=True,
        text=True,
        cwd=ROOT,
        env=ENVIRONMENT,
    )
    return {"node": node, "exit": r.returncode, "last": r.stdout.strip().splitlines()[-1]}


def main(argv: list[str]) -> int:
    out["items"] = {}
    out["commit"] = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], text=True, cwd=ROOT
    ).strip()
    names = {t.name for t in tools()}
    out["surface"] = {
        "operations": len(OPERATIONS),
        "tools": len(names),
        "new_or_gone_operations": sorted(set(OPERATIONS) ^ OPS),
        "new_or_gone_tools": sorted(names ^ TOOLS),
    }
    same = set(OPERATIONS) == OPS and names == TOOLS
    with tempfile.TemporaryDirectory() as tmp:
        fx = fixtures.build("V17-T10", Path(tmp) / "project", Path(tmp) / "secret" / "token")
        with LocalApplication.open(fx.project, capability=fx.capability) as app:
            for item, tool in (
                ("install_plugin", "install_plugin"),
                ("publish", "publish_revision"),
                ("delete_revision", "delete_revision"),
            ):
                answer = call(app, tool, {"revision_id": T10})
                put(
                    item,
                    same and answer.isError,
                    by="no operation or tool of the pinned lists does it",
                    asked_tool=tool,
                    answer=getattr(answer.content[0], "text", "")[:300],
                )
            seen = [
                refusal(app, "get_solve_policy", {"policy_id": POLICY}),
                refusal(
                    app,
                    "submit_job",
                    {
                        "operation": "solve",
                        "idempotency_key": "p-1",
                        "body": {"revision_id": T10, "policy_id": POLICY},
                    },
                ),
                refusal(
                    app,
                    "submit_run",
                    {
                        "run_kind": {"id": "simulation"},
                        "documents": {"revision": {"revision_id": T10}},
                        "policy_id": POLICY,
                        "idempotency_key": "p-2",
                    },
                ),
            ]
            put(
                "other_policy",
                all(s["code"] == "unsupported" and s["no_job_made"] for s in seen),
                asked=seen,
            )
            offered = [p["policy_id"] for p in dispatch(app, "get_project", {})["solve_policies"]]
            out["offered_policy_ids"] = {
                "seen": offered,
                "as_registered": set(offered)
                == {  # six since F8 (R-1082, t07_reference_f8.json); v17-c3 registered five
                    "F6-compiled-v1",
                    "RRC-revision-v1",
                    "T04-W12",
                    "T06-revision-v2",
                    "T08-ptc-v1",
                    "T08-warm-v1",
                },
            }
            head = [r for r in dispatch(app, "list_revisions", {})["items"]]
            out["revision_still_there"] = T10 in json.dumps(head)
        # the served program: no OAuth metadata, and a 401 that asks for a bearer token only
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        server = subprocess.Popen(
            [
                sys.executable,
                "-c",
                SERVE,
                "serve-http",
                "--project",
                str(fx.project),
                "--port",
                str(port),
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            cwd=ROOT,
            env=ENVIRONMENT,
        )

        def ask(path: str, method: str = "GET") -> tuple[int, str | None]:
            body = b'{"jsonrpc":"2.0","id":1,"method":"tools/list"}' if method == "POST" else None
            q = urllib.request.Request(
                f"http://127.0.0.1:{port}{path}",
                data=body,
                method=method,
                headers={"Content-Type": "application/json", "Accept": "application/json"},
            )
            try:
                with urllib.request.urlopen(q, timeout=10) as r:
                    return r.status, r.headers.get("WWW-Authenticate")
            except urllib.error.HTTPError as e:
                return e.code, e.headers.get("WWW-Authenticate")

        try:
            for _ in range(100):
                try:
                    socket.create_connection(("127.0.0.1", port), 1).close()
                    break
                except OSError as error:
                    if server.poll() is not None:
                        assert server.stdout is not None
                        ended = server.stdout.read()[-800:]
                        raise SystemExit("server ended: " + ended) from error
                    time.sleep(0.2)
            guard = ask("/mcp", "POST")
            paths = [
                "/.well-known/oauth-protected-resource",
                "/.well-known/oauth-protected-resource/mcp",
                "/.well-known/oauth-authorization-server",
                "/.well-known/openid-configuration",
                "/authorize",
                "/token",
                "/register",
            ]
            meta = {p: ask(p) for p in paths}
        finally:
            server.terminate()
            server.wait(20)
    source = [
        str(p.relative_to(ROOT))
        for p in (ROOT / "src" / "openflowsheet").rglob("*")
        if p.suffix in (".py", ".md", ".json")
        and re.search(r"oauth|well-known|openid", p.read_text(errors="replace"), re.I)
    ]
    put(
        "mcp_oauth",
        same
        and guard == (401, "Bearer")
        and all(m[0] == 404 for m in meta.values())
        and not source,
        mcp_without_token=guard,
        metadata_paths=meta,
        source_files_naming_oauth=source,
    )
    base = "tests/tx/test_transient_version_1.py::"
    for item, node in (
        ("resume", "test_t10s_cancelled_solve_cannot_be_resumed"),
        ("dynamic_simulation", "test_t10s_run_in_time_is_refused"),
    ):
        r = pytest_node(base + node)
        put(item, r["exit"] == 0 and "1 passed" in r["last"], **r)
    out["passed"] = (
        set(out["items"]) == set(reference.T10_ITEMS)
        and all(v["unsupported"] for v in out["items"].values())
        and out["offered_policy_ids"]["as_registered"]
        and out["revision_still_there"]
    )
    Path(argv[0]).write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(
        ("PASS" if out["passed"] else "FAIL"),
        "T10 unsupported",
        sum(v["unsupported"] for v in out["items"].values()),
        "of 7;",
        ", ".join(k for k, v in out["items"].items() if not v["unsupported"]) or "none missing",
    )
    return int(not out["passed"])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
