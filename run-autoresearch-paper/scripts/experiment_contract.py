#!/usr/bin/env python3
"""Validate and normalize an ACL autoresearch experiment contract."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

from contract_lib import load_structured, normalize_contract


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(temp, path)


def cmd_validate(args: argparse.Namespace) -> int:
    contract = normalize_contract(
        load_structured(Path(args.contract)),
        require_holdout=args.require_holdout,
    )
    print(json.dumps(contract, ensure_ascii=False, indent=2))
    return 0


def cmd_normalize(args: argparse.Namespace) -> int:
    contract = normalize_contract(
        load_structured(Path(args.contract)),
        require_holdout=args.require_holdout,
    )
    output = Path(args.output).expanduser().resolve()
    atomic_write_json(output, contract)
    print(json.dumps({"contract": str(output), "normalized": contract}, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_validate = sub.add_parser("validate", help="validate and print a normalized contract")
    p_validate.add_argument("--contract", required=True)
    p_validate.add_argument(
        "--require-holdout",
        action="store_true",
        help="require holdout_verify before the contract can be used for acceptance",
    )
    p_validate.set_defaults(func=cmd_validate)

    p_normalize = sub.add_parser("normalize", help="write a normalized JSON contract")
    p_normalize.add_argument("--contract", required=True)
    p_normalize.add_argument("--output", required=True)
    p_normalize.add_argument("--require-holdout", action="store_true")
    p_normalize.set_defaults(func=cmd_normalize)

    args = parser.parse_args()
    try:
        return args.func(args)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
