"""Publish a complete generated file and SHA-256 receipt without replacing prior work."""
import hashlib
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext
import json
import os
from pathlib import Path


def displayed(value, digits):
    """Use the same decimal rule in manuscript spans, tabular cells and macros."""
    try:
        number = Decimal(str(value))
        if not number.is_finite() or number.adjusted() > 308:
            raise ValueError("Expected a finite metric in range")
        with localcontext() as context:
            context.prec = max(28, number.adjusted() + digits + 2)
            result = number.quantize(Decimal(1).scaleb(-digits), rounding=ROUND_HALF_UP)
        return format(abs(result) if result.is_zero() else result, "f")
    except InvalidOperation as exc:
        raise ValueError("Invalid numeric metric") from exc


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
