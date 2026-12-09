"""Generate one concept candidate from a fact-checked spec and style reference."""
import argparse
import base64
import hashlib
import json
import re
import tempfile
import time
from pathlib import Path

from figure_receipt import publish


def publish_png(encoded, output, size, metadata):
    from PIL import Image

    with tempfile.TemporaryDirectory(dir=output.parent) as directory:
        candidate = Path(directory) / "candidate.png"
        candidate.write_bytes(base64.b64decode(encoded, validate=True))
        with Image.open(candidate) as image:
            if image.format != "PNG":
                raise ValueError("Expected PNG")
            if size != "auto" and size != f"{image.width}x{image.height}":
                raise ValueError("Unexpected image dimensions")
            image.verify()
        with Image.open(candidate) as image:
            image.load()
        publish(candidate, output, metadata, "image_sha256", output.with_suffix(".metadata.json"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--kind", choices=["teaser", "framework"], required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model", help="Override the model specified in the figure spec")
    args = parser.parse_args()
    try:
        from openai import OpenAI
    except ImportError:
        parser.error("This illustration command requires the optional openai package")
    if args.output.exists() or args.output.with_suffix(".metadata.json").exists():
        parser.error("Candidate or receipt already exists; choose a new output path")
    spec = json.loads(args.spec.read_text(encoding="utf-8"))[args.kind]
    reference = args.spec.parent / spec["reference"]
    prompt = spec["prompt"]
    model = args.model or spec.get("model") or "gpt-image-2.5-flare"
    size = spec.get("size", "1536x1024")
    config = args.config.read_text(encoding="utf-8")
    key = re.search(r"sk-[A-Za-z0-9_-]+", config)
    url = re.search(r"https?://[^\s，。]+", config)
    if not key or not url:
        parser.error("Missing configuration fields; values withheld")
    start = time.monotonic()
    try:
        client = OpenAI(api_key=key.group(), base_url=url.group().rstrip("/"), timeout=600, max_retries=0)
        with reference.open("rb") as image:
            reference_hash = hashlib.sha256(image.read()).hexdigest()
            image.seek(0)
            response = client.images.edit(model=model, image=[image], prompt=prompt, n=1,
                                          size=size, quality="high", output_format="png")
        metadata = {
            "kind": args.kind, "model": model, "size": size, "elapsed_seconds": time.monotonic() - start,
            "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(), "reference_sha256": reference_hash,
            "usage": response.usage.model_dump() if getattr(response, "usage", None) else None,
            "spec": args.spec.name, "output": args.output.name,
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        publish_png(response.data[0].b64_json, args.output, size, metadata)
    except Exception as exc:
        print(json.dumps({"status": "failed", "error_type": type(exc).__name__,
                          "http_status": getattr(exc, "status_code", None),
                          "detail": "Provider body and credentials withheld"}), flush=True)
        return 1
    print(json.dumps({"status": "saved", "kind": args.kind, "output": str(args.output)}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
