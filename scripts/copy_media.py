#!/usr/bin/env python3
"""Copy archive images and PDFs into public/, excluding the R2-hosted rally video."""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / ".export" / "uploads"
DEST = ROOT / "public" / "wp-content" / "uploads"
SKIP_NAMES = {"kenan.mp4"}
SKIP_DIRS = {"cache", "wpcode"}
KEEP_SUFFIXES = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".pdf", ".ico"}


def main() -> None:
    if not SOURCE.exists():
        raise SystemExit(f"Missing {SOURCE}. Extract uploads from the All-in-One backup first.")
    if DEST.exists():
        shutil.rmtree(DEST)
    copied = 0
    for year in ("2023", "2024", "2025"):
        src_year = SOURCE / year
        if not src_year.exists():
            continue
        for path in src_year.rglob("*"):
            if not path.is_file():
                continue
            if path.name in SKIP_NAMES:
                continue
            if path.suffix.lower() not in KEEP_SUFFIXES:
                continue
            if any(part in SKIP_DIRS for part in path.parts):
                continue
            target = DEST / path.relative_to(SOURCE)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
            copied += 1
    print(f"Copied {copied} files to {DEST}")


if __name__ == "__main__":
    main()
