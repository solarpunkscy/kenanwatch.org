#!/usr/bin/env python3
"""Rename percent-encoded build artifacts so hosts can serve the live decoded URLs."""

from __future__ import annotations

from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


def main() -> None:
    if not DIST.exists():
        raise SystemExit("dist/ is missing; run astro build first")
    renamed = 0
    for path in sorted(DIST.rglob("*"), key=lambda item: len(item.parts), reverse=True):
        if "%" not in path.name:
            continue
        target = path.with_name(unquote(path.name))
        if target == path:
            continue
        if target.exists():
            raise SystemExit(f"Cannot rename {path} to existing {target}")
        path.rename(target)
        renamed += 1
    print(f"Decoded {renamed} percent-encoded paths in {DIST}")


if __name__ == "__main__":
    main()
