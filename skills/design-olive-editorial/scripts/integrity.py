"""Small, dependency-free integrity helpers for editorial render artifacts.

Hashes detect accidental changes to files; they are not signatures or proof that
the recorded review was performed.  The review command records an explicit
attestation by its caller.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile
from typing import Any


SCHEMA = "olive-editorial-qa/v1"


def file_record(path: str | Path) -> dict[str, str | int]:
    """Return a SHA-256/byte-count record for a stable, regular local file.

    Refuse symbolic links and detect changes made while a file is being read.
    This prevents a report from silently hashing a different external target or
    accepting a partially written output.
    """
    path = Path(path)
    if path.is_symlink():
        raise ValueError(f"Artifact must not be a symbolic link: {path.name}")
    flags = (
        os.O_RDONLY
        | getattr(os, "O_BINARY", 0)
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_NONBLOCK", 0)
    )
    descriptor = os.open(path, flags)
    with os.fdopen(descriptor, "rb") as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode):
            raise ValueError(f"Artifact must be a regular file: {path.name}")
        digest = hashlib.sha256()
        length = 0
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
            length += len(block)
        after = os.fstat(stream.fileno())
    before_state = (before.st_size, before.st_mtime_ns, before.st_ctime_ns)
    after_state = (after.st_size, after.st_mtime_ns, after.st_ctime_ns)
    current = os.stat(path, follow_symlinks=False)
    current_state = (current.st_size, current.st_mtime_ns, current.st_ctime_ns)
    if (
        before_state != after_state
        or after_state != current_state
        or (after.st_dev, after.st_ino) != (current.st_dev, current.st_ino)
        or length != before.st_size
        or not stat.S_ISREG(current.st_mode)
    ):
        raise ValueError(f"Artifact changed while it was being read: {path.name}")
    return {"sha256": digest.hexdigest(), "bytes": length}


def write_json(path: str | Path, data: Any) -> None:
    """Atomically replace a UTF-8 JSON file with deterministic formatting.

    The temporary file lives beside the destination, so replacement stays on
    the same filesystem.  NaN and Infinity are rejected instead of producing
    nonstandard JSON.  The caller is responsible for selecting the destination.
    """
    path = Path(path)
    text = json.dumps(
        data, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False
    ) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as stream:
            temporary = Path(stream.name)
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(temporary, 0o644)
        os.replace(temporary, path)
        temporary = None
        if hasattr(os, "O_DIRECTORY"):
            directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def approval_digest(report: dict[str, Any]) -> str:
    """Bind approval to every report field except mutable review bookkeeping."""
    basis = {
        key: value
        for key, value in report.items()
        if key not in {"status", "visual_review"}
    }
    encoded = json.dumps(
        basis, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()
