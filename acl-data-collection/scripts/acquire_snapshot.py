#!/usr/bin/env python3
"""Acquire one immutable public snapshot and write a portable acquisition manifest."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_source(url: str, max_bytes: int) -> bytes:
    if url.startswith("file://"):
        path = Path(url[7:]).expanduser()
        data = path.read_bytes()
    elif "://" not in url:
        data = Path(url).expanduser().read_bytes()
    else:
        request = urllib.request.Request(url, headers={"User-Agent": "ACL-autoresearch-snapshot/1.0"})
        with urllib.request.urlopen(request, timeout=60) as response:
            data = response.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise ValueError(f"source exceeds --max-bytes={max_bytes}")
    return data


def write_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as directory:
        temporary = Path(directory) / path.name
        temporary.write_bytes(data)
        os.replace(temporary, path)


def manifest_bytes(manifest: dict, target: Path) -> bytes:
    if target.suffix.lower() in {".yaml", ".yml"}:
        try:
            import yaml

            text = yaml.safe_dump(manifest, sort_keys=False, allow_unicode=True)
        except ImportError:
            text = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    else:
        text = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    return text.encode("utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, help="URL, file:// URL, or local path")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--source-id", required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--license", required=True)
    parser.add_argument("--license-file", type=Path)
    parser.add_argument("--expected-sha256")
    parser.add_argument("--max-bytes", type=int, default=2 * 1024 * 1024 * 1024)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if args.output.exists() and not args.force:
        parser.error(f"output already exists (use --force to replace a frozen snapshot): {args.output}")
    if args.manifest.exists() and not args.force:
        parser.error(f"manifest already exists (use --force to replace): {args.manifest}")
    if args.max_bytes < 1:
        parser.error("--max-bytes must be positive")
    try:
        data = read_source(args.source, args.max_bytes)
    except (OSError, ValueError, urllib.error.URLError) as exc:
        parser.error(f"source acquisition failed: {exc}")
    observed = digest(data)
    if args.expected_sha256 and observed.lower() != args.expected_sha256.lower():
        parser.error(f"sha256 mismatch: expected {args.expected_sha256}, observed {observed}")
    write_atomic(args.output, data)
    license_sha = None
    if args.license_file is not None:
        if not args.license_file.is_file():
            parser.error(f"license file not found: {args.license_file}")
        license_sha = digest(args.license_file.read_bytes())
    manifest = {
        "schema_version": "1.0",
        "source_id": args.source_id,
        "source": args.source,
        "revision": args.revision,
        "license": args.license,
        "license_file": str(args.license_file) if args.license_file else None,
        "license_sha256": license_sha,
        "output": str(args.output),
        "bytes": len(data),
        "sha256": observed,
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "status": "FROZEN_SNAPSHOT",
    }
    write_atomic(args.manifest, manifest_bytes(manifest, args.manifest))
    print(json.dumps({"status": "FROZEN_SNAPSHOT", "output": str(args.output),
                      "manifest": str(args.manifest), "sha256": observed}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
