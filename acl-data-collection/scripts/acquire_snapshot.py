#!/usr/bin/env python3
"""Acquire one immutable public snapshot and write a portable acquisition manifest."""

from __future__ import annotations

from contextlib import ExitStack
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


def publish_pair(output: Path, data: bytes, manifest: Path, record: bytes, force: bool) -> None:
    """Stage both files before publishing. Serialize competing writers, including --force."""
    targets = (output, manifest)
    with ExitStack() as cleanup:
        prepared = []
        for path, payload in zip(targets, (data, record)):
            path.parent.mkdir(parents=True, exist_ok=True)
            lock = path.with_name("." + path.name + ".snapshot-lock")
            lock.mkdir()
            cleanup.callback(lock.rmdir)
            if path.is_symlink() or (path.exists() and not path.is_file()):
                raise ValueError(f"expected a regular file destination: {path}")
            if path.exists() and not force:
                raise FileExistsError(f"destination already exists: {path}")
            work = Path(cleanup.enter_context(tempfile.TemporaryDirectory(dir=path.parent)))
            candidate = work / "new"
            candidate.write_bytes(payload)
            previous = None
            if path.exists():
                previous = work / "previous"
                os.link(path, previous)
            prepared.append((path, candidate, previous))

        # Publish the manifest last, so a success receipt follows the data. Restore
        # any prior bytes on a handled publication failure, even in force mode.
        with ExitStack() as rollback:
            for path, candidate, previous in prepared:
                if force:
                    os.replace(candidate, path)
                else:
                    os.link(candidate, path)
                if previous is None:
                    rollback.callback(path.unlink)
                else:
                    rollback.callback(os.replace, previous, path)
            rollback.pop_all()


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
    paths = [args.output, args.manifest]
    if args.license_file:
        paths.append(args.license_file)
    if "://" not in args.source or args.source.startswith("file://"):
        paths.append(Path(args.source.removeprefix("file://")).expanduser())
    for index, target in enumerate(paths[:2]):
        resolved = target.resolve()
        for other in paths[index + 1:]:
            other_path = other.resolve()
            if (resolved == other_path or resolved in other_path.parents or other_path in resolved.parents
                    or (target.exists() and other.exists() and target.samefile(other))):
                parser.error(f"snapshot paths must refer to separate files: {target}, {other}")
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
    license_sha = None
    if args.license_file is not None:
        if not args.license_file.is_file():
            parser.error(f"license file not found: {args.license_file}")
        try:
            license_sha = digest(args.license_file.read_bytes())
        except OSError as exc:
            parser.error(f"could not read license: {exc}")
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
    try:
        publish_pair(args.output, data, args.manifest, manifest_bytes(manifest, args.manifest), args.force)
    except (OSError, ValueError) as exc:
        parser.error(f"could not publish snapshot: {exc}")
    print(json.dumps({"status": "FROZEN_SNAPSHOT", "output": str(args.output),
                      "manifest": str(args.manifest), "sha256": observed}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
