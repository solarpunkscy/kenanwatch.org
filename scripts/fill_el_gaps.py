#!/usr/bin/env python3
"""Translate Greek-only post gaps into English and German Translation Fills."""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILLS = ROOT / "fills" / "posts"
CONTENT_POSTS = ROOT / "src" / "content" / "posts"
ENV_FILE = ROOT / ".env"

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fill_de_gaps import (  # noqa: E402
    ascii_slug,
    date_prefix,
    deepl_translate,
    load_dotenv,
    parse_post,
    protect_markdown,
    restore_markdown,
    unique_slug,
    yaml_quote,
)
from scan_translation_gaps import load_posts  # noqa: E402

EL_TO_EN_CATEGORY = {
    "arxeiwn-polumeswn": "media",
    "kampanies": "campaigns",
    "ekdiloseis": "events",
    "nea": "news",
    "arthra": "articles",
    "deltia-tupou": "press-releases",
    "sunenteukseis": "interviews",
    "gia-ton-kenan": "six-articles-for-kenan",
    "h-dikh": "trial",
    "kupros-eparxiako-dikasthrio-larnakas": "cyprus-larnaca-district-court",
    "kupros-anwtato-dikasthrio": "cyprus-supreme-court",
    "germania-omospondiako-dikasthrio-dikaiosunhs": "germany-federal-court-of-justice",
    "eurwpaiko-dikasthrio-anthrwpinwn-dikaiwmatwn": "european-court-human-rights",
    "eurwpaiko-dikasthrio-anthrwpinwn-dikaiwmatwn-kanonas-39": "european-court-human-rights-rule-39",
}

EL_TO_DE_CATEGORY = {
    "arxeiwn-polumeswn": "medien",
    "kampanies": "kampagnen",
    "ekdiloseis": "veranstaltungen",
    "nea": "nachrichten",
    "arthra": "artikel",
    "deltia-tupou": "presseerklaerungen",
    "sunenteukseis": "interviews-de",
    "gia-ton-kenan": "fuer-kenan",
    "h-dikh": "die-gerichtsverfahren",
    "kupros-eparxiako-dikasthrio-larnakas": "zypern-bezirksgericht-larnaca",
    "kupros-anwtato-dikasthrio": "zypern-oberster-gerichtshof",
    "germania-omospondiako-dikasthrio-dikaiosunhs": "deutschland-oberlandesgericht-hamburg",
    "eurwpaiko-dikasthrio-anthrwpinwn-dikaiwmatwn": "europaeischer-gerichtshof-fuer-menschenrechte",
    "eurwpaiko-dikasthrio-anthrwpinwn-dikaiwmatwn-kanonas-39": "egmr-regel-39",
}

TARGETS = {
    "en": {
        "deepl": "EN-GB",
        "formality": None,
        "categories": EL_TO_EN_CATEGORY,
        "path_prefix": "",
    },
    "de": {
        "deepl": "DE",
        "formality": "prefer_more",
        "categories": EL_TO_DE_CATEGORY,
        "path_prefix": "/de",
    },
}


def map_categories(el_categories: list, table: dict[str, str]) -> list[str]:
    mapped = []
    for slug in el_categories or []:
        dest = table.get(str(slug))
        if not dest:
            raise ValueError(f"no category mapping for {slug!r}")
        mapped.append(dest)
    return mapped


def existing_slugs(lang: str) -> set[str]:
    slugs: set[str] = set()
    for folder in (CONTENT_POSTS / lang, FILLS / lang):
        if not folder.is_dir():
            continue
        for path in folder.glob("*.md"):
            meta, _body = parse_post(path)
            slug = meta.get("slug")
            if slug:
                slugs.add(str(slug))
    return slugs


def fill_exists(lang: str, translation_key: str) -> bool:
    folder = FILLS / lang
    if not folder.is_dir():
        return False
    for path in folder.glob("*.md"):
        meta, _body = parse_post(path)
        if str(meta.get("translationKey") or "") == translation_key:
            return True
    return False


def fill_wp_id(lang: str, el_meta: dict) -> str:
    wp_id = str(el_meta.get("wpId") or "").strip()
    if wp_id:
        return f"fill-{lang}-{wp_id}"
    return f"fill-{lang}-{el_meta.get('translationKey')}"


def render_fill(
    lang: str,
    el_meta: dict,
    title: str,
    body: str,
    slug: str,
    categories: list[str],
) -> str:
    featured = el_meta.get("featuredImage")
    if featured in (None, "", "null"):
        featured_line = "featuredImage: null"
    else:
        featured_line = f"featuredImage: {yaml_quote(str(featured))}"
    category_lines = "\n".join(f"  - {yaml_quote(item)}" for item in categories)
    prefix = TARGETS[lang]["path_prefix"]
    path = f"{prefix}/" + "/".join(categories + [slug])
    text = body if body.endswith("\n") else body + "\n"
    if not text.startswith("\n"):
        text = "\n" + text
    return (
        "---\n"
        f"title: {yaml_quote(title)}\n"
        f"lang: {yaml_quote(lang)}\n"
        f"translationKey: {yaml_quote(str(el_meta.get('translationKey') or ''))}\n"
        f"slug: {yaml_quote(slug)}\n"
        f"path: {yaml_quote(path)}\n"
        f"date: {yaml_quote(str(el_meta.get('date') or ''))}\n"
        "categories:\n"
        f"{category_lines}\n"
        f"{featured_line}\n"
        'author: "Kenan Observatory"\n'
        f"wpId: {yaml_quote(fill_wp_id(lang, el_meta))}\n"
        "---"
        f"{text}"
    )


def collect_gaps() -> list[dict]:
    groups = load_posts()
    gaps = []
    for key, langs in groups.items():
        if "el" not in langs:
            continue
        missing = [lang for lang in ("en", "de") if lang not in langs]
        if not missing:
            continue
        el = langs["el"]
        source = ROOT / el["source"]
        meta, body = parse_post(source)
        gaps.append(
            {
                "key": key,
                "source": source,
                "meta": meta,
                "body": body,
                "date": str(meta.get("date") or el.get("date") or ""),
                "missing": missing,
            }
        )
    gaps.sort(key=lambda item: (item["date"], item["key"]))
    return gaps


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="print planned fills without calling DeepL")
    parser.add_argument("--limit", type=int, default=0, help="translate at most N open Greek source posts")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    load_dotenv(ENV_FILE)
    gaps = collect_gaps()
    pending = []
    for gap in gaps:
        missing = [lang for lang in gap["missing"] if not fill_exists(lang, gap["key"])]
        if missing:
            pending.append({**gap, "missing": missing})
    if args.limit and args.limit > 0:
        pending = pending[: args.limit]

    estimate = sum(
        (len(str(gap["meta"].get("title") or "")) + len(gap["body"])) * len(gap["missing"])
        for gap in pending
    )
    print(f"fill_el_gaps: open={len(gaps)} selected={len(pending)} source_chars≈{estimate}")
    for gap in pending:
        langs = ",".join(gap["missing"])
        print(f"  {gap['key']}  {gap['source'].relative_to(ROOT)}  → {langs}")

    if args.dry_run:
        print("fill_el_gaps: dry-run; no files written")
        return

    api_key = (os.environ.get("DEEPL_API_KEY") or "").strip()
    if not api_key:
        raise SystemExit("fill_el_gaps: DEEPL_API_KEY is missing")

    taken = {lang: existing_slugs(lang) for lang in TARGETS}
    written = 0
    for gap in pending:
        meta = gap["meta"]
        title = str(meta.get("title") or "")
        protected_title = protect_markdown(title)
        protected_body = protect_markdown(gap["body"])
        for lang in gap["missing"]:
            spec = TARGETS[lang]
            out_title_raw, out_body_raw = deepl_translate(
                api_key,
                [protected_title, protected_body],
                source_lang="EL",
                target_lang=spec["deepl"],
                formality=spec["formality"],
            )
            out_title = restore_markdown(out_title_raw).strip()
            out_body = restore_markdown(out_body_raw)
            categories = map_categories(list(meta.get("categories") or []), spec["categories"])
            slug = unique_slug(ascii_slug(out_title), taken[lang], str(meta.get("translationKey") or gap["key"]))
            taken[lang].add(slug)
            dest_dir = FILLS / lang
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest = dest_dir / f"{date_prefix(meta, gap['source'])}-{slug}.md"
            if dest.exists():
                print(f"fill_el_gaps: skip existing {dest.relative_to(ROOT)}")
                continue
            dest.write_text(
                render_fill(lang, meta, out_title, out_body, slug, categories),
                encoding="utf-8",
            )
            written += 1
            print(f"fill_el_gaps: wrote {dest.relative_to(ROOT)}")
            time.sleep(1.0)

    print(f"fill_el_gaps: wrote={written}")


if __name__ == "__main__":
    main()
