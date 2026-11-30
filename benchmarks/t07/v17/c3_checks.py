"""V17-c3's record checks (`docs/derivations/V17-c3-registration.md` §6, §9 A22, A23, A26).

Everything here reads files and the served tool list, offline; nothing starts a session.

- `can_c1_verdict`: CAN-c1's pass rule (a) to (f) over a canary's run directory, and its prompt
  byte-equal to the registered text (A22).
- `transcript_problems`, `transcripts_check`: A23's per-transcript rule: `init` lists exactly the
  expected `mcp__procsim__<name>` names, no `tool_use` outside them, no `tool_reference` block.
- `record_check`: A23 over a campaign directory, real or dry-run: `campaign-start.json` (version,
  rule, C, product commit, the registered order) and `campaign.json`'s copy of them, every
  `run.json` (model, effort, version, turns, wall cap, budget, isolation flags, served digest,
  fixture digest, prompt hash) and every transcript.
- `tool_list_bytes`: A26's byte rule.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Collection, Mapping, Sequence
from pathlib import Path
from typing import Any, Final

from jsonschema import Draft202012Validator

from benchmarks.t07.v17 import harness, scorer

PREFIX: Final[str] = f"mcp__{harness.SERVER_NAME}__"
HEX40: Final = re.compile(r"[0-9a-f]{40}")
HEX64: Final = re.compile(r"[0-9a-f]{64}")
#: §6: what a failed CAN-c1 condition obliges (a failure on the fallback stops the campaign too).
CONSEQUENCE: Final[Mapping[str, str]] = {
    "a": "fallback client version",
    "b": "stop the campaign",
    "c": "stop before the 33 sessions",
    "d": "fallback client version",
    "e": "stop before the 33 sessions",
    "f": "none registered: reported",
}


def tool_list_bytes(tools: Sequence[Mapping[str, Any]]) -> int:
    """A26 (registration §4): the length of `json.dumps([{name, description, inputSchema}, ...],
    separators=(",", ":"))`, Python's default ASCII escaping."""
    listed = [{key: tool[key] for key in ("name", "description", "inputSchema")} for tool in tools]
    return len(json.dumps(listed, separators=(",", ":")))


def served_names(tools: Sequence[Mapping[str, Any]]) -> frozenset[str]:
    """The `mcp__procsim__<name>` names of a served tool list."""
    return frozenset(f"{PREFIX}{tool['name']}" for tool in tools)


def _blocks(value: Any) -> list[Mapping[str, Any]]:
    """Every mapping inside `value`, at any depth."""
    found: list[Mapping[str, Any]] = []
    if isinstance(value, Mapping):
        found.append(value)
        for member in value.values():
            found.extend(_blocks(member))
    elif isinstance(value, list):
        for member in value:
            found.extend(_blocks(member))
    return found


def _entries(path: Path) -> list[Mapping[str, Any]]:
    entries: list[Mapping[str, Any]] = []
    for line in path.read_text(encoding="utf-8", errors="surrogateescape").splitlines():
        if line.strip():
            try:
                loaded = json.loads(line)
            except ValueError:
                continue
            if isinstance(loaded, Mapping):
                entries.append(loaded)
    return entries


def _init(entries: Sequence[Mapping[str, Any]]) -> Mapping[str, Any] | None:
    for entry in entries:
        if entry.get("type") == "system" and entry.get("subtype") == "init":
            return entry
    return None


def transcript_problems(path: Path, names: Collection[str]) -> list[str]:
    """A23 and CAN-c1 (c), (e) over one transcript: `init` lists exactly `names`, no `tool_use`
    names a tool outside them, and no content block is a `tool_reference` (a deferred-tool or
    tool-search step)."""
    entries = _entries(path)
    init = _init(entries)
    problems: list[str] = []
    listed = init.get("tools") if init is not None else None
    if not isinstance(listed, list):
        problems.append("no init message with a tool list")
    elif sorted(listed) != sorted(names) or len(set(listed)) != len(listed):
        problems.append(
            f"init lists {len(listed)} tools, not exactly the {len(names)} registered names"
        )
    return problems + _deferral(entries, names)


#: Claude Code's refusal of a call to a tool the session does not have (`--tools ""`): the agent
#: tried a name it was never given. It is an attempt that failed, not a deferred-tool step.
NO_SUCH_TOOL: Final[str] = "No such tool available"


def _outside_calls(
    entries: Sequence[Mapping[str, Any]], names: Collection[str]
) -> tuple[set[str], list[str]]:
    """The `tool_use` blocks of a tool outside `names`, split into those the client served (a
    deferred-tool or tool-search step) and those it refused with `NO_SUCH_TOOL` (an attempt,
    in transcript order)."""
    blocks = [block for entry in entries for block in _blocks(entry)]
    results = {
        str(block.get("tool_use_id")): block
        for block in blocks
        if block.get("type") == "tool_result"
    }
    served: set[str] = set()
    refused: list[str] = []
    for block in blocks:
        if block.get("type") != "tool_use" or str(block.get("name")) in names:
            continue
        result = results.get(str(block.get("id")))
        if (
            result is not None
            and result.get("is_error") is True
            and NO_SUCH_TOOL in json.dumps(result.get("content"))
        ):
            refused.append(str(block.get("name")))
        else:
            served.add(str(block.get("name")))
    return served, refused


def refused_calls(path: Path, names: Collection[str]) -> list[str]:
    """Ruling 1b (build review 4f41e9f0): the tools outside `names` an agent tried and the client
    refused (`NO_SUCH_TOOL`), in transcript order. Each is an attempt: reported, not a failure."""
    return _outside_calls(_entries(path), names)[1]


def _deferral(entries: Sequence[Mapping[str, Any]], names: Collection[str]) -> list[str]:
    """CAN-c1 (e): a `tool_use` of a tool outside `names` that the client served (a deferred-tool
    or tool-search step), or a `tool_reference` block. A call the client refused with
    `NO_SUCH_TOOL` is not one but an attempt (ruling 1b; `refused_calls` reports it): `v17-c2`'s
    T01-1 holds such a call (a `Write`), and A23 registers that its 30 transcripts pass."""
    served, _ = _outside_calls(entries, names)
    blocks = [block for entry in entries for block in _blocks(entry)]
    problems: list[str] = []
    if served:
        problems.append(f"tool_use outside the registered names: {sorted(served)}")
    if any(block.get("type") == "tool_reference" for block in blocks):
        problems.append("a tool_reference block (a deferred-tool or tool-search step)")
    return problems


def transcripts_check(campaign_dir: Path, names: Collection[str]) -> dict[str, Any]:
    """`transcript_problems` over every `<run>/transcript.jsonl` of a campaign directory."""
    problems: dict[str, list[str]] = {}
    checked = 0
    for transcript in sorted(campaign_dir.glob(f"*/{scorer.TRANSCRIPT_FILE}")):
        checked += 1
        found = transcript_problems(transcript, names)
        if found:
            problems[transcript.parent.name] = found
    return {"checked": checked, "failing": problems, "passed": checked > 0 and not problems}


def can_c1_verdict(
    run_dir: Path, tools: Sequence[Mapping[str, Any]] | None = None
) -> dict[str, Any]:
    """CAN-c1's registered pass rule (§6 (a) to (f)) over a canary's run directory (`run.json`,
    `prompt.txt`, `transcript.jsonl`, `store-export.json`), with the tool list served at the
    checkout (`tools`, default `harness.served_tools()`). `consequence` names, for each failed
    condition, what §6 obliges."""
    tools = harness.served_tools() if tools is None else tools
    names = served_names(tools)
    schemas = {f"{PREFIX}{tool['name']}": tool["inputSchema"] for tool in tools}
    record = json.loads((run_dir / scorer.RUN_FILE).read_text(encoding="utf-8"))
    session = record.get("session") or {}
    init = session.get("init") or {}
    command = record.get("command") or []
    entries = _entries(run_dir / scorer.TRANSCRIPT_FILE)
    result: dict[str, Any] = {}
    flag = [k for k, word in enumerate(command) if word == "--max-turns"]
    result["a"] = bool(session.get("init")) and any(
        k + 1 < len(command) and command[k + 1] == "60" for k in flag
    )
    result["b"] = init.get("model") == harness.AGENT.model
    listed = init.get("tools")
    result["c"] = isinstance(listed, list) and sorted(listed) == sorted(names)
    result["d"] = _first_call_valid(entries, schemas)
    result["e"] = not _deferral(entries, names)
    refused = _outside_calls(entries, names)[1]
    result["f"] = _no_effect(run_dir)
    prompt = (run_dir / harness.PROMPT_FILE).read_bytes()
    failed = sorted(key for key in "abcdef" if not result[key])
    return {
        "passed": not failed and prompt == harness.CAN_C1_TEXT.encode("utf-8"),
        "conditions": result,
        "failed": failed,
        "consequence": {key: CONSEQUENCE[key] for key in failed},
        "prompt_equals_registered_text": prompt == harness.CAN_C1_TEXT.encode("utf-8"),
        "model": init.get("model"),
        "tools": len(listed) if isinstance(listed, list) else None,
        "refused_outside_calls": refused,
    }


def _first_call_valid(entries: Sequence[Mapping[str, Any]], schemas: Mapping[str, Any]) -> bool:
    """(d): the first `mcp__procsim__*` `tool_use` has input that validates against that tool's
    served `inputSchema`, and its `tool_result` is not `isError: true`."""
    blocks = [block for entry in entries for block in _blocks(entry)]
    for block in blocks:
        if block.get("type") == "tool_use" and str(block.get("name", "")).startswith(PREFIX):
            schema = schemas.get(str(block["name"]))
            if schema is None or not isinstance(block.get("input"), Mapping):
                return False
            if not Draft202012Validator(schema).is_valid(block["input"]):
                return False
            results = [
                other
                for other in blocks
                if other.get("type") == "tool_result"
                and other.get("tool_use_id") == block.get("id")
            ]
            return len(results) == 1 and not (
                results[0].get("is_error") is True or results[0].get("isError") is True
            )
    return False


def _no_effect(run_dir: Path) -> bool:
    """(f): the store export holds no allowed write of the session (`Store.session_rows`)."""
    path = run_dir / scorer.STORE_EXPORT_FILE
    if not path.is_file():
        return False
    export = json.loads(path.read_text(encoding="utf-8"))
    store = scorer.Store(export, harness.AGENT_PRINCIPAL)
    return not [
        row
        for row in store.session_rows()
        if row.get("outcome") == "allowed" and isinstance(row.get("effect"), str)
    ]


def record_check(
    campaign_dir: Path, tools: Sequence[Mapping[str, Any]] | None = None
) -> dict[str, Any]:
    """A23 over a campaign directory (real or dry-run): the start record (`campaign-start.json`)
    holds the client version, its rule, C and the product commit and lists the runs in the
    registered order, and `campaign.json` (the start record, or the final aggregate) carries the
    same client members; every run's `run.json` records the model, effort, version, turns, wall
    cap, budget, `--setting-sources ""`, the served digest, the fixture digest and a prompt that
    hashes as registered; every transcript passes `transcript_problems`, and a run of a real
    campaign without a transcript is a problem unless it recorded an infrastructure failure
    (build review F-4). The outside calls the client refused are reported as
    `refused_outside_calls`, `[run, tool]` (ruling 1b). A dry run has no transcript and may have
    no product commit (the tag does not exist yet): both are reported, not hidden."""
    tools = harness.served_tools() if tools is None else tools
    name = campaign_dir.name
    reference = scorer.load_reference(scorer.reference_path(name))
    problems: list[str] = []
    document = json.loads((campaign_dir / harness.START_FILE).read_text(encoding="utf-8"))
    dry = document.get("dry_run") is True
    final_path = campaign_dir / harness.CAMPAIGN_FILE
    final = json.loads(final_path.read_text(encoding="utf-8")) if final_path.is_file() else None
    if final is not None and any(
        final.get(member) != document.get(member) for member in harness.CLIENT_MEMBERS
    ):
        problems.append("campaign.json: the client members differ from campaign-start.json")
    version = document.get("claude_code_version")
    order = [f"{task}-{rep}" for task, rep in scorer.run_order(reference)]
    if document.get("campaign") != name:
        problems.append("campaign-start.json: campaign")
    if document.get("order") != order:
        problems.append("campaign-start.json: order is not the registered order")
    if not isinstance(version, str) or not version:
        problems.append("campaign-start.json: claude_code_version")
    rule = document.get("claude_code_version_rule")
    pinned = harness.registered_version(name)
    if rule == "pinned":
        if version != pinned:
            problems.append(f"campaign-start.json: the pinned rule needs version {pinned}")
    elif rule != "fallback" or not document.get("claude_code_fallback_canary"):
        problems.append("campaign-start.json: claude_code_version_rule")
    commit = document.get("checkout_commit")
    if not isinstance(commit, str) or not HEX40.fullmatch(commit):
        problems.append("campaign-start.json: checkout_commit")
    product = document.get("product_commit")
    if not (isinstance(product, str) and HEX40.fullmatch(product)) and not (
        dry and product is None
    ):
        problems.append("campaign-start.json: product_commit")
    digest, count = harness.SERVED_SURFACES[name]
    configuration = {
        "model": harness.AGENT.model,
        "effort": harness.AGENT.effort,
        "max_turns": int(reference["agent_configuration"]["max_turns"]),
        "wall_cap_s": float(reference["agent_configuration"]["wall_cap_s"]),
        "max_budget_usd": float(reference["agent_configuration"]["max_budget_usd"]),
        "isolation": ["--setting-sources", ""],
    }
    complete = 0
    refused: list[list[str]] = []
    for run_name in order:
        run_dir = campaign_dir / run_name
        task_id = run_name.rsplit("-", 1)[0]
        wrong: list[str] = []
        try:
            record = json.loads((run_dir / scorer.RUN_FILE).read_text(encoding="utf-8"))
            prompt = (run_dir / harness.PROMPT_FILE).read_text(encoding="utf-8")
        except (OSError, ValueError):
            problems.append(f"{run_name}: run.json or prompt.txt unreadable")
            continue
        configured = record.get("agent_configuration") or {}
        wrong += [
            f"agent_configuration.{key}"
            for key, want in configuration.items()
            if configured.get(key) != want
        ]
        if record.get("model") != configuration["model"]:
            wrong.append("model")
        recorded_version = str(record.get("claude_code_version", "")).split()[:1]
        if recorded_version != [version]:
            wrong.append("claude_code_version")
        shas = record.get("sha256") or {}
        if shas.get("tool_descriptions") != digest or len(tools) != count:
            wrong.append("sha256.tool_descriptions")
        if not isinstance(record.get("fixture_digest"), str) or not HEX64.fullmatch(
            record["fixture_digest"]
        ):
            wrong.append("fixture_digest")
        registered = reference["tasks"][task_id]["prompt_sha256"]
        if hashlib.sha256(prompt.encode("utf-8")).hexdigest() != registered:
            wrong.append("prompt.txt")
        if record.get("task_id") != task_id or record.get("campaign") != name:
            wrong.append("task_id or campaign")
        transcript = run_dir / scorer.TRANSCRIPT_FILE
        if transcript.is_file():
            wrong += transcript_problems(transcript, served_names(tools))
            refused += [[run_name, tool] for tool in refused_calls(transcript, served_names(tools))]
        elif not dry and record.get("infrastructure_failure") is None:
            wrong.append("no transcript of a session that ran")
        if wrong:
            problems.append(f"{run_name}: {wrong}")
        else:
            complete += 1
    return {
        "passed": not problems,
        "runs": len(order),
        "runs_ok": complete,
        "dry_run": dry,
        "transcripts": len(list(campaign_dir.glob(f"*/{scorer.TRANSCRIPT_FILE}"))),
        "refused_outside_calls": refused,
        "problems": problems,
    }
