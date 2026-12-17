#!/usr/bin/env python3
"""Probe provider configuration and optional chat/JSON capability before use."""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from contract_lib import load_structured


SCHEMA_VERSION = "1.0"
SUPPORTED_TYPES = {"openai_chat", "openai_compatible_chat"}
SUPPORTED_CAPABILITIES = {"chat", "json"}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(temp, path)


def post_json(url: str, body: dict[str, Any], headers: dict[str, str],
              timeout: float) -> dict[str, Any]:
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None

    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )
    with urllib.request.build_opener(NoRedirect).open(request, timeout=timeout) as response:
        payload = json.loads(response.read(1 << 20).decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("provider returned non-object JSON")
    return payload


def probe_provider(provider: dict[str, Any], live: bool) -> dict[str, Any]:
    checks: list[dict[str, str]] = []

    def add(name: str, status: str, detail: str) -> None:
        checks.append({"check": name, "status": status, "detail": detail})

    name = str(provider.get("name", "")).strip()
    provider_type = str(provider.get("type", "")).strip()
    def configured(key):
        env = provider.get(key + "_env")
        if env is not None:
            if key in provider or not isinstance(env, str) or not re.fullmatch(r"[A-Za-z_]\w*", env):
                raise ValueError(f"give exactly one {key} or {key}_env")
            return os.environ.get(env, "").strip()
        return str(provider.get(key) or "").strip()

    base_url = configured("base_url").rstrip("/")
    model = configured("model")
    key_env = str(provider.get("api_key_env", "")).strip()
    allow_no_key = provider.get("allow_no_key") is True
    requires = provider.get("requires", ["chat"])
    timeout = float(provider.get("timeout_sec", 30))
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("timeout_sec must be finite and positive")
    if not isinstance(requires, list) or not requires or not all(isinstance(x, str) for x in requires):
        raise ValueError(f"{name}: requires must be a list of strings")
    unknown_caps = set(requires) - SUPPORTED_CAPABILITIES
    if unknown_caps:
        add("capabilities", "blocked", f"unsupported: {sorted(unknown_caps)}")
    else:
        add("capabilities", "pass", ",".join(requires))
    add("name", "pass" if name else "blocked", name or "missing")
    add("type", "pass" if provider_type in SUPPORTED_TYPES else "blocked",
        provider_type or "missing")
    parsed = urllib.parse.urlsplit(base_url)
    local = parsed.hostname in ("localhost", "127.0.0.1", "::1")
    usable = (parsed.hostname and not parsed.query and not parsed.fragment and parsed.username is None
              and (parsed.scheme == "https" or (parsed.scheme == "http" and local)))
    add("base_url", "pass" if usable else "blocked",
        "configured" if usable else "use HTTPS or a loopback service without credentials or query parameters")
    add("model", "pass" if model else "blocked", "configured" if model else "missing")
    api_key = os.environ.get(key_env, "") if key_env else ""
    if not key_env:
        add("api_key_env", "warn" if allow_no_key else "blocked",
            "not configured; allow_no_key is required")
    elif api_key:
        add("api_key_env", "pass", "set")
    else:
        add("api_key_env", "warn" if allow_no_key else "blocked",
            "missing")

    actual_model = ""
    usage = None
    if live and not any(x["status"] == "blocked" for x in checks):
        try:
            content = "Reply with exactly OK."
            if "json" in requires:
                content = 'Return exactly {"ok": true} and nothing else.'
            body = {
                "model": model,
                "messages": [{"role": "user", "content": content}],
                "temperature": 0,
                "max_tokens": 16,
            }
            headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
            response = post_json(f"{base_url}/chat/completions", body, headers, timeout)
            actual_model = str(response.get("model", ""))
            raw = response.get("usage")
            if isinstance(raw, dict):
                usage = {k: raw[k] for k in ("prompt_tokens", "completion_tokens", "total_tokens")
                         if type(raw.get(k)) is int and raw[k] >= 0} or None
            choice = response.get("choices", [{}])[0]
            message = choice.get("message", {}) if isinstance(choice, dict) else {}
            text = message.get("content")
            if not isinstance(text, str) or not text.strip():
                raise ValueError("empty content")
            add("live_chat", "pass", "nonempty reply")
            if "json" in requires:
                parsed = json.loads(text)
                if not isinstance(parsed, dict) or parsed.get("ok") is not True:
                    raise ValueError("JSON response did not match schema")
                add("live_json", "pass", "matched")
        except Exception as exc:
            add("live_probe", "blocked", type(exc).__name__)

    statuses = {x["status"] for x in checks}
    verdict = "BLOCKED" if "blocked" in statuses else "WARN" if "warn" in statuses else "PASS"
    return {
        "name": name,
        "verdict": verdict,
        "requested_model": provider.get("model") if "model_env" not in provider else None,
        "reported_model": actual_model if actual_model and actual_model == provider.get("model") else None,
        "model_name_matches": model == actual_model if actual_model else None,
        "usage": usage,
        "checks": checks,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p_check = sub.add_parser("check", help="check provider configuration")
    p_check.add_argument("--config", required=True)
    p_check.add_argument("--live", action="store_true",
                         help="send a minimal chat/JSON request; may consume tokens")
    p_check.add_argument("--output", default="")
    p_check.set_defaults(func=cmd_check)
    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(f"error: {type(exc).__name__}. Check the provider schema and environment.", file=sys.stderr)
        return 2


def cmd_check(args: argparse.Namespace) -> int:
    config = load_structured(Path(args.config).expanduser().resolve())
    providers = config.get("providers")
    if not isinstance(providers, list) or not providers:
        raise ValueError("config.providers must be a non-empty list")
    rows = [probe_provider(item, args.live) for item in providers]
    statuses = {row["verdict"] for row in rows}
    verdict = "BLOCKED" if "BLOCKED" in statuses else "WARN" if "WARN" in statuses else "PASS"
    payload = {
        "schema_version": SCHEMA_VERSION,
        "checked_at": utc_now(),
        "mode": "live" if args.live else "static",
        "verdict": verdict,
        "providers": rows,
    }
    if args.output:
        atomic_write_json(Path(args.output).expanduser().resolve(), payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if verdict == "PASS" else 1 if verdict == "WARN" else 3


if __name__ == "__main__":
    raise SystemExit(main())
