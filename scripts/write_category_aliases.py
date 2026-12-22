#!/usr/bin/env python3
"""Merge Category Alias → Canonical Category Archive URL redirects into public/_redirects."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "src" / "data"
PUBLIC = ROOT / "public"


def alias_for(category: dict) -> str | None:
    path = category["path"]
    lang = category["lang"]
    alias = None
    if lang == "en" and path.startswith("/category/"):
        alias = path[len("/category") :]
    elif lang == "el" and "/kathgoria/" in path:
        alias = path.replace("/kathgoria/", "/", 1)
    elif lang == "de" and "/category/" in path:
        alias = path.replace("/category/", "/", 1)
    if not alias or alias == path or alias in {"/", "/el", "/de"}:
        return None
    return alias


def main() -> None:
    categories = json.loads((DATA / "categories.json").read_text(encoding="utf-8"))
    redirects = json.loads((DATA / "redirects.json").read_text(encoding="utf-8"))
    aliases = {}
    for category in categories:
        alias = alias_for(category)
        if alias:
            aliases[alias] = category["path"]

    # Exact post/page paths win over aliases if they ever collide.
    reserved = set()
    for name in ("posts.json", "pages.json"):
        for item in json.loads((DATA / name).read_text(encoding="utf-8")):
            reserved.add(item["path"])
    for category in categories:
        reserved.add(category["path"])
    reserved.update({"/", "/el", "/de"})

    for alias, target in aliases.items():
        if alias in reserved:
            continue
        redirects[alias] = target

    (DATA / "redirects.json").write_text(
        json.dumps(redirects, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    lines = [f"{src} {dst} 301" for src, dst in sorted(redirects.items())]
    PUBLIC.mkdir(exist_ok=True)
    (PUBLIC / "_redirects").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"category aliases: {len(aliases)}; redirects total: {len(redirects)}")


if __name__ == "__main__":
    main()
