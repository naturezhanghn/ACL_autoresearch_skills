#!/usr/bin/env python3
"""Inspect installed distributions and opt-in local checkpoints without importing their code."""
from __future__ import annotations

import argparse
import hashlib
from importlib import metadata
import json
import os
from pathlib import Path
import platform
import re
import subprocess

PACKAGES = ("torch", "transformers", "datasets", "accelerate", "peft", "trl", "ms-swift",
            "llamafactory", "verl", "vllm", "safetensors", "sacrebleu", "numpy")
NAME = re.compile(r"[A-Za-z0-9_.-]{1,120}")


def safe_tag(value):
    if not isinstance(value, str) or not NAME.fullmatch(value) or value in (".", ".."):
        raise ValueError("use a short public alias")
    return value


def binding(arg):
    label, sep, key = arg.partition("=")
    if not sep or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
        raise ValueError("expected ALIAS=ENV_VAR_NAME")
    label = safe_tag(label)
    if not os.environ.get(key):
        raise ValueError(f"environment variable missing for {label}")
    root = Path(os.environ[key]).expanduser().resolve(strict=True)
    if not root.is_dir():
        raise ValueError(f"expected a local directory for {label}")
    return label, root


def document(root, filename):
    file = root / filename
    if not file.resolve(strict=True).is_relative_to(root) or file.stat().st_size > 16 << 20:
        raise ValueError("unexpected metadata file")
    raw = file.read_bytes()
    value = json.loads(raw)
    if not isinstance(value, dict):
        raise ValueError("expected metadata object")
    return value, hashlib.sha256(raw).hexdigest()


def checkpoint(root):
    """Presence and declared shard coverage only. A pilot must actually load these files."""
    config, config_sha = document(root, "config.json")
    result = {"config_sha256": config_sha, "model_type": safe_tag(config.get("model_type", "unknown"))}
    index = "model.safetensors.index.json"
    if (root / index).is_file():
        spec, result["index_sha256"] = document(root, index)
        if not isinstance(spec.get("weight_map"), dict) or not spec["weight_map"]:
            raise ValueError("empty weight index")
        weights = {safe_tag(s) for s in spec["weight_map"].values()}
    else:
        weights = {"model.safetensors"}
    size = 0
    for part in weights:
        file = root / part
        if not part.endswith(".safetensors") or not file.is_file() or not file.resolve().is_relative_to(root):
            raise ValueError("missing or external model shard")
        length = file.stat().st_size
        with file.open("rb") as handle:
            head = handle.read(8)
            n = int.from_bytes(head, "little")
            if n < 2 or n + 8 > length or handle.read(1) != b"{":
                raise ValueError("invalid tensor header or unexpanded LFS pointer")
        size += length
    result.update(shards=len(weights), weight_bytes=size,
                  tokenizer_present=any((root / n).is_file() for n in ("tokenizer.json", "tokenizer.model")),
                  custom_loader_declared=bool(config.get("auto_map")))
    return result


def source_revision(root):
    # Use only the explicitly selected checkout, never a containing project's revision.
    if not (root / ".git").exists():
        raise ValueError("expected checkout root")
    head = subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", "HEAD"],
                          capture_output=True, text=True, timeout=10, check=True).stdout.strip()
    if not re.fullmatch(r"[a-f0-9]{40,64}", head):
        raise ValueError("invalid source revision")
    return {"head": head}


def inventory(models, repos):
    result = {"python": platform.python_version(), "distributions": {}, "checkpoints": {}, "sources": {},
              "note": "Metadata only. Verify compatibility, weights, task template and save/reload in a bounded pilot."}
    for name in PACKAGES:
        try:
            version = metadata.version(name)
        except metadata.PackageNotFoundError:
            version = None
        result["distributions"][name] = version
    for args, key, check in ((models, "checkpoints", checkpoint), (repos, "sources", source_revision)):
        for item in args:
            label, directory = binding(item)
            if label in result[key]:
                raise ValueError("repeated alias")
            result[key][label] = check(directory)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", action="append", default=[], metavar="ALIAS=ENV")
    parser.add_argument("--source", action="append", default=[], metavar="ALIAS=ENV")
    args = parser.parse_args()
    try:
        result = inventory(args.checkpoint, args.source)
    except (OSError, ValueError, TypeError, RuntimeError, subprocess.SubprocessError) as exc:
        # Local paths and malformed metadata can be sensitive. Avoid echoing their values.
        reason = str(exc) if type(exc) is ValueError else type(exc).__name__
        print(json.dumps({"status": "BLOCKED", "reason": reason}))
        return 3
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
