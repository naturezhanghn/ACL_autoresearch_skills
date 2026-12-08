#!/usr/bin/env python3
"""Crop a 1536x1024 generated image to a 3:1 band and wrap it as a PDF."""

from __future__ import annotations

import argparse

from PIL import Image


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", help="input PNG (expected 1536x1024)")
    parser.add_argument("target", help="output PDF")
    parser.add_argument("--crop", default="0,256,1536,768", help="left,top,right,bottom")
    parser.add_argument("--dpi", type=float, default=216.33858267716536)
    args = parser.parse_args()
    image = Image.open(args.source).convert("RGB")
    if image.size != (1536, 1024):
        raise SystemExit(f"unexpected size {image.size}; expected 1536x1024")
    box = tuple(int(value) for value in args.crop.split(","))
    if len(box) != 4:
        raise SystemExit("--crop must be left,top,right,bottom")
    image.crop(box).save(args.target, "PDF", resolution=args.dpi)
    print(f"wrote {args.target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
