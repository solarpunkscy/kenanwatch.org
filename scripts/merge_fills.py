#!/usr/bin/env python3
"""Re-apply Translation Fills after WordPress convert (fills win)."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILLS = ROOT / "fills"
CONTENT = ROOT / "src" / "content"
DATA = ROOT / "src" / "data"
PUBLIC = ROOT / "public"


def merge_posts() -> int:
    count = 0
    for lang in ("en", "de"):
        src = FILLS / "posts" / lang
        dest = CONTENT / "posts" / lang
        if not src.is_dir():
            continue
        dest.mkdir(parents=True, exist_ok=True)
        for path in sorted(src.glob("*.md")):
            shutil.copy2(path, dest / path.name)
            count += 1
    return count


def merge_categories() -> int:
    fill_path = FILLS / "categories.json"
    live_path = DATA / "categories.json"
    if not fill_path.is_file():
        return 0
    fills = json.loads(fill_path.read_text(encoding="utf-8"))
    live = json.loads(live_path.read_text(encoding="utf-8")) if live_path.is_file() else []
    by_id = {row["id"]: i for i, row in enumerate(live)}
    for row in fills:
        idx = by_id.get(row["id"])
        if idx is None:
            live.append(row)
            by_id[row["id"]] = len(live) - 1
        else:
            live[idx] = row
    live_path.write_text(
        json.dumps(live, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return len(fills)


def write_redirects_file(redirects: dict[str, str]) -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "redirects.json").write_text(
        json.dumps(redirects, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    PUBLIC.mkdir(exist_ok=True)
    lines = [f"{src} {dst} 301" for src, dst in sorted(redirects.items())]
    (PUBLIC / "_redirects").write_text("\n".join(lines) + "\n", encoding="utf-8")


def merge_redirects() -> int:
    fill_path = FILLS / "redirects.json"
    live_path = DATA / "redirects.json"
    if not fill_path.is_file():
        return 0
    fills = json.loads(fill_path.read_text(encoding="utf-8"))
    redirects = json.loads(live_path.read_text(encoding="utf-8")) if live_path.is_file() else {}
    redirects.update(fills)
    write_redirects_file(redirects)
    return len(fills)


def main() -> None:
    if not FILLS.is_dir():
        print("fills/: missing; nothing to merge")
        return
    posts = merge_posts()
    cats = merge_categories()
    redirs = merge_redirects()
    print(f"merge_fills: posts={posts} categories={cats} redirects={redirs}")


if __name__ == "__main__":
    main()
