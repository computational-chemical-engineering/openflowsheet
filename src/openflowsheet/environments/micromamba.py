"""micromamba, the one static binary that installs and solves conda packages here, pinned by hash
per platform in `locks/micromamba.json`."""

from __future__ import annotations

import hashlib
import io
import json
import tarfile
import urllib.request
from pathlib import Path

from openflowsheet._files import atomic_write_bytes
from openflowsheet.environments import EnvironmentRefusedError, packaged_text


def download(url: str, sha256: str, target: Path) -> bytes:
    """The bytes of `url`, read from `target` when it already holds them; refused, and not kept,
    when their SHA-256 is another."""
    if target.is_file():
        data = target.read_bytes()
        if hashlib.sha256(data).hexdigest() == sha256:
            return data
    try:
        with urllib.request.urlopen(url, timeout=120) as answer:
            data = answer.read()
    except OSError as error:
        raise EnvironmentRefusedError(
            "environment_download_failed", f"{url}: {error}", status=1
        ) from error
    if hashlib.sha256(data).hexdigest() != sha256:
        raise EnvironmentRefusedError(
            "environment_download_hash", f"{url} is not the pinned file", status=1
        )
    atomic_write_bytes(target, data)
    return data


def fetch(platform_id: str, cache: Path) -> Path:
    """The pinned micromamba of the platform, extracted in `cache`; its path."""
    pin = json.loads(packaged_text("micromamba.json"))[platform_id]
    cache.mkdir(parents=True, exist_ok=True)
    archive = download(pin["url"], pin["sha256"], cache / f"{platform_id}-{Path(pin['url']).name}")
    windows = platform_id.startswith("windows-")
    member = "Library/bin/micromamba.exe" if windows else "bin/micromamba"
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:bz2") as package:
        content = package.extractfile(member)
        assert content is not None  # the archive is the pinned one, and the member is a file
        executable = cache / Path(member).name
        atomic_write_bytes(executable, content.read())
    executable.chmod(0o755)
    return executable
