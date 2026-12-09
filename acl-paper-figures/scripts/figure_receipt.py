"""Publish a complete generated file and SHA-256 receipt without replacing prior work."""
import hashlib
import json
import os
from pathlib import Path


def publish(candidate: Path, output: Path, metadata: dict, digest_key: str,
            receipt_path: Path | None = None) -> None:
    metadata[digest_key] = hashlib.sha256(candidate.read_bytes()).hexdigest()
    record = candidate.with_name("receipt.json")
    record.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    os.link(candidate, output)
    try:
        os.link(record, receipt_path or output.with_suffix(output.suffix + ".json"))
    except OSError:
        output.unlink()
        raise
