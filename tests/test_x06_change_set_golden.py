"""E-X06-7 (ADR 0078 D2.4): every recorded ChangeSet request normalizes to the bytes and the
`request_sha256` it had before X06's branches.

The golden list `tests/fixtures/x06/change_set_golden.json` was written by this module's
`main` at `main` `aa5822ac` (the commit before X06) and committed before any branch code
(X06-WO2's first commit). Its sources: every JSON file under `tests/fixtures/` that validates
against `change-set.schema.json` (none at `aa5822ac`), and every `commit_change` and
`preview_change` tool input recorded in the agent transcripts committed under `benchmarks/` at
`aa5822ac` (303 requests; the V17 and OpenIDAES-450 runs), each normalized as the operation
normalizes it (`operations._decode_commit`, `_decode_preview`: `Change.from_change_set`, then
`as_change_set`; a preview completed by the placeholder key `preview`). X06 decision WO2-1
records why the transcripts are in the set. Records committed later are outside E-X06-7
(ruling SM-R1) and are checked only for D2.4's rule.

Regenerate (only at a commit where the normalization is meant to be the pre-X06 one):
`python tests/test_x06_change_set_golden.py --write tests/fixtures/x06/change_set_golden.json`.
Never at a later commit: the golden's SHA-256 is pinned.
"""

from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

from openflowsheet.application.transaction_types import Change
from openflowsheet.canonical import canonical_json, document_sha256
from openflowsheet.schema_check import DocumentSchemaError, validate_document

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "tests" / "fixtures" / "x06" / "change_set_golden.json"
SCHEMA = "change-set.schema.json"
PREVIEW_KEY = "preview"
OPERATIONS = ("commit_change", "preview_change")
# The golden as written at `aa5822ac` (ruling SM-R1 §3.2, SM-R1-A6).
GOLDEN_SHA256 = "6cdd663c15c5f1fb408f6da84c131e35e472ff9d0269c19e363a6b19c6410cc9"
N_GOLDEN = 303
GOLDEN_OPERATIONS = {"commit_change": 78, "preview_change": 225}


def _validates(document: object) -> bool:
    try:
        validate_document(SCHEMA, document)
    except DocumentSchemaError:
        return False
    return True


def _fixture_requests() -> Iterator[tuple[str, str, Mapping[str, Any]]]:
    for path in sorted((ROOT / "tests" / "fixtures").rglob("*.json")):
        if path == GOLDEN:
            continue
        try:
            document = json.loads(path.read_bytes())
        except ValueError:
            continue
        if _validates(document):
            yield path.relative_to(ROOT).as_posix(), "commit_change", document


def _transcript_requests() -> Iterator[tuple[str, str, Mapping[str, Any]]]:
    for path in sorted((ROOT / "benchmarks").rglob("transcript.jsonl")):
        relpath = path.relative_to(ROOT).as_posix()
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            message = entry.get("message") if isinstance(entry, dict) else None
            content = message.get("content") if isinstance(message, dict) else None
            for item in content if isinstance(content, list) else ():
                if not isinstance(item, dict) or item.get("type") != "tool_use":
                    continue
                operation = str(item.get("name", "")).rsplit("__", 1)[-1]
                document = item.get("input")
                if operation not in OPERATIONS or not isinstance(document, dict):
                    continue
                if operation == "preview_change":
                    document = {**document, "idempotency_key": PREVIEW_KEY}
                if _validates(document):
                    yield f"{relpath}:{number}:{item.get('id')}", operation, document


def normalized(document: Mapping[str, Any]) -> dict[str, Any]:
    """The request the operation hashes: the ChangeSet read and written back."""
    change, expected_revision, idempotency_key = Change.from_change_set(document)
    return change.as_change_set(expected_revision, idempotency_key)


def entries() -> list[dict[str, str]]:
    """The golden list's entries, from the sources as they stand, in source order."""
    found = []
    for source, operation, document in (*_fixture_requests(), *_transcript_requests()):
        request = normalized(document)
        found.append(
            {
                "source": source,
                "operation": operation,
                "normalized": canonical_json(request).decode("utf-8"),
                "request_sha256": document_sha256(request),
            }
        )
    return found


def _golden() -> list[dict[str, str]]:
    golden: list[dict[str, str]] = json.loads(GOLDEN.read_text(encoding="utf-8"))
    return golden


def test_the_golden_list_is_not_empty() -> None:
    assert len(_golden()) > 0


def test_every_recorded_request_normalizes_as_before() -> None:
    """E-X06-7 on the golden's own sources (SM-R1-A6, A7): each is found now and normalizes to
    the golden's bytes and `request_sha256`. Later records are normalized here (an exception
    fails) but compared only by D2.4's rule (the next test)."""
    assert hashlib.sha256(GOLDEN.read_bytes()).hexdigest() == GOLDEN_SHA256
    golden = _golden()
    assert len(golden) == N_GOLDEN
    assert Counter(entry["operation"] for entry in golden) == GOLDEN_OPERATIONS
    found = {entry["source"]: entry for entry in entries()}
    assert [found.get(entry["source"]) for entry in golden] == golden


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[0] != "--write":
        print("usage: test_x06_change_set_golden.py --write <golden.json>", file=sys.stderr)
        return 2
    found = entries()
    if not found:
        print("FAIL no request found", file=sys.stderr)
        return 1
    Path(argv[1]).write_text(json.dumps(found, indent=1, ensure_ascii=False) + "\n", "utf-8")
    print(f"PASS wrote {len(found)} entries")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))


def test_branch_head_and_an_absent_branch_give_the_same_bytes() -> None:
    """D2.4: `branch: "head"` is the main line and is omitted like an absent `branch`; a named
    branch is written, so it is part of the request's hash. For a golden source the expectation
    is the golden's bytes; for a later record (SM-R1) it is the same request without `branch`
    (SM-R1-A8); a recorded named branch is written exactly."""
    golden = {entry["source"]: entry for entry in _golden()}
    sources = [*_fixture_requests(), *_transcript_requests()]
    assert set(golden) <= {source for source, _, _ in sources}
    named = 0
    for source, _, document in sources:
        bare = {key: value for key, value in document.items() if key != "branch"}
        expected = (
            golden[source]["normalized"]
            if source in golden
            else canonical_json(normalized(bare)).decode("utf-8")
        )
        assert canonical_json(normalized({**bare, "branch": "head"})).decode("utf-8") == expected
        assert normalized({**bare, "branch": "what-if"}) == {
            **json.loads(expected),
            "branch": "what-if",
        }
        if document.get("branch", "head") != "head":
            named += 1
            assert normalized(document) == {**json.loads(expected), "branch": document["branch"]}
    print(f"D2.4 over {len(sources)} sources, {named} with a recorded named branch")
    assert named > 0
    assert Change(branch="head").as_change_set(None, "k") == Change().as_change_set(None, "k")
    assert "branch" not in Change().as_change_set(None, "k")
