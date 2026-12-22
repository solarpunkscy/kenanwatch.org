#!/usr/bin/env python3
"""Translate open German post gaps with DeepL and write Translation Fills."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
FILLS_DE = ROOT / "fills" / "posts" / "de"
CONTENT_DE = ROOT / "src" / "content" / "posts" / "de"
ENV_FILE = ROOT / ".env"

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scan_translation_gaps import FM_RE, load_posts  # noqa: E402

EN_TO_DE_CATEGORY = {
    "six-articles-for-kenan": "fuer-kenan",
    "trial": "die-gerichtsverfahren",
    "cyprus-larnaca-district-court": "zypern-bezirksgericht-larnaca",
    "cyprus-supreme-court": "zypern-oberster-gerichtshof",
    "germany-federal-court-of-justice": "deutschland-oberlandesgericht-hamburg",
    "news": "nachrichten",
    "interviews": "interviews-de",
    "articles": "artikel",
    "press-releases": "presseerklaerungen",
    "events": "veranstaltungen",
    "media": "medien",
    "campaigns": "kampagnen",
    "european-court-human-rights": "europaeischer-gerichtshof-fuer-menschenrechte",
    "european-court-human-rights-rule-39": "egmr-regel-39",
}

CLDC_DAY_RE = re.compile(r"^cldc-day-(\d+)$")
CSC_DAY_RE = re.compile(r"^csc-day-(\d+)$")
MD_LINK_RE = re.compile(r"(!?\[[^\]]*\]\()([^)]+)(\))")
BARE_URL_RE = re.compile(r"(?:https?://|mailto:)[^\s)>\]]+")
KW_TAG_RE = re.compile(r"<kw>(.*?)</kw>", re.DOTALL)
# DeepL tag_handling v2 sometimes annotates ignored markdown URLs as "(url)".
DEEPL_MD_URL_RE = re.compile(r"\]\((https?://[^\s)]+)(?:\s+\(url\))?\)?")
RETRY_STATUSES = {429, 500, 502, 503, 504}


def load_dotenv(path: Path) -> None:
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("'").strip('"')
        if key and key not in os.environ:
            os.environ[key] = value


def deepl_host(api_key: str) -> str:
    if api_key.endswith(":fx"):
        return "https://api-free.deepl.com"
    return "https://api.deepl.com"


def yaml_quote(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def parse_post(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    match = FM_RE.match(text)
    if not match:
        raise ValueError(f"missing frontmatter: {path}")
    data = yaml.safe_load(match.group(1))
    if not isinstance(data, dict):
        raise ValueError(f"invalid frontmatter: {path}")
    return data, text[match.end() :]


def xml_escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def xml_unescape(text: str) -> str:
    return (
        text.replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&quot;", '"')
        .replace("&apos;", "'")
        .replace("&amp;", "&")
    )


def protect_markdown(text: str) -> str:
    held: list[str] = []

    def stash(url: str) -> str:
        held.append(url)
        return f"\x00KW{len(held) - 1}\x00"

    protected = MD_LINK_RE.sub(lambda m: m.group(1) + stash(m.group(2)) + m.group(3), text)
    protected = BARE_URL_RE.sub(lambda m: stash(m.group(0)), protected)
    escaped = xml_escape(protected)
    for i, url in enumerate(held):
        escaped = escaped.replace(f"\x00KW{i}\x00", f"<kw>{xml_escape(url)}</kw>")
    return escaped


def restore_markdown(text: str) -> str:
    restored = KW_TAG_RE.sub(lambda m: xml_unescape(m.group(1)), text)
    restored = xml_unescape(restored)
    return DEEPL_MD_URL_RE.sub(r"](\1)", restored)


def ascii_slug(title: str) -> str:
    folded = (
        title.replace("Ä", "Ae")
        .replace("Ö", "Oe")
        .replace("Ü", "Ue")
        .replace("ä", "ae")
        .replace("ö", "oe")
        .replace("ü", "ue")
        .replace("ß", "ss")
    )
    folded = unicodedata.normalize("NFKD", folded)
    folded = "".join(ch for ch in folded if not unicodedata.combining(ch))
    folded = folded.lower()
    folded = re.sub(r"[^a-z0-9]+", "-", folded).strip("-")
    return folded or "post"


def series_slug(en_slug: str) -> str | None:
    match = CLDC_DAY_RE.match(en_slug or "")
    if match:
        return f"zbl-tag-{match.group(1)}"
    match = CSC_DAY_RE.match(en_slug or "")
    if match:
        return f"zog-tag-{match.group(1)}"
    return None


def de_categories(en_categories: list) -> list[str]:
    mapped = []
    for slug in en_categories or []:
        de_slug = EN_TO_DE_CATEGORY.get(str(slug))
        if not de_slug:
            raise ValueError(f"no German category mapping for {slug!r}")
        mapped.append(de_slug)
    return mapped


def existing_de_slugs() -> set[str]:
    slugs: set[str] = set()
    for folder in (CONTENT_DE, FILLS_DE):
        if not folder.is_dir():
            continue
        for path in folder.glob("*.md"):
            data, _body = parse_post(path)
            slug = data.get("slug")
            if slug:
                slugs.add(str(slug))
    return slugs


def unique_slug(base: str, taken: set[str], translation_key: str) -> str:
    if base not in taken:
        return base
    suffix = re.sub(r"[^a-z0-9]+", "-", translation_key.lower()).strip("-")
    candidate = f"{base}-{suffix}" if suffix else f"{base}-de"
    n = 2
    while candidate in taken:
        candidate = f"{base}-{suffix}-{n}" if suffix else f"{base}-de-{n}"
        n += 1
    return candidate


def fill_wp_id(en_meta: dict) -> str:
    wp_id = str(en_meta.get("wpId") or "").strip()
    if wp_id:
        return f"fill-de-{wp_id}"
    return f"fill-de-{en_meta.get('translationKey')}"


def date_prefix(en_meta: dict, source: Path) -> str:
    date = str(en_meta.get("date") or "")
    if len(date) >= 10:
        return date[:10]
    return source.name[:10]


def render_fill(
    en_meta: dict,
    de_title: str,
    de_body: str,
    slug: str,
    categories: list[str],
) -> str:
    featured = en_meta.get("featuredImage")
    if featured in (None, "", "null"):
        featured_line = "featuredImage: null"
    else:
        featured_line = f"featuredImage: {yaml_quote(str(featured))}"
    category_lines = "\n".join(f"  - {yaml_quote(slug_)}" for slug_ in categories)
    path = "/de/" + "/".join(categories + [slug])
    body = de_body if de_body.endswith("\n") else de_body + "\n"
    if not body.startswith("\n"):
        body = "\n" + body
    return (
        "---\n"
        f"title: {yaml_quote(de_title)}\n"
        'lang: "de"\n'
        f"translationKey: {yaml_quote(str(en_meta.get('translationKey') or ''))}\n"
        f"slug: {yaml_quote(slug)}\n"
        f"path: {yaml_quote(path)}\n"
        f"date: {yaml_quote(str(en_meta.get('date') or ''))}\n"
        "categories:\n"
        f"{category_lines}\n"
        f"{featured_line}\n"
        'author: "Kenan Observatory"\n'
        f"wpId: {yaml_quote(fill_wp_id(en_meta))}\n"
        "---"
        f"{body}"
    )


def collect_gaps() -> list[dict]:
    groups = load_posts()
    gaps = []
    for key, langs in groups.items():
        if "de" in langs or "en" not in langs:
            continue
        en = langs["en"]
        source = ROOT / en["source"]
        meta, body = parse_post(source)
        gaps.append(
            {
                "key": key,
                "source": source,
                "meta": meta,
                "body": body,
                "date": str(meta.get("date") or en.get("date") or ""),
            }
        )
    gaps.sort(key=lambda item: (item["date"], item["key"]))
    return gaps


def deepl_translate(
    api_key: str,
    texts: list[str],
    *,
    source_lang: str = "EN",
    target_lang: str = "DE",
    formality: str | None = "prefer_more",
) -> list[str]:
    payload = {
        "text": texts,
        "source_lang": source_lang,
        "target_lang": target_lang,
        "tag_handling": "xml",
        "ignore_tags": ["kw"],
    }
    if formality:
        payload["formality"] = formality
    data = json.dumps(payload).encode("utf-8")
    url = f"{deepl_host(api_key)}/v2/translate"
    last_error = "DeepL request failed"
    for attempt in range(8):
        req = urllib.request.Request(
            url,
            data=data,
            method="POST",
            headers={
                "Authorization": f"DeepL-Auth-Key {api_key}",
                "Content-Type": "application/json",
                "User-Agent": "kenanwatch-fill-de-gaps/1.0",
            },
        )
        retry_after = 0.0
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            translations = body.get("translations") or []
            if len(translations) != len(texts):
                raise RuntimeError("DeepL returned an unexpected translation count")
            return [item.get("text") or "" for item in translations]
        except urllib.error.HTTPError as exc:
            last_error = f"DeepL HTTP {exc.code}"
            if exc.code not in RETRY_STATUSES or attempt == 7:
                raise RuntimeError(last_error) from None
            header = exc.headers.get("Retry-After") if exc.headers else None
            if header:
                try:
                    retry_after = float(header)
                except ValueError:
                    retry_after = 0.0
        except urllib.error.URLError:
            last_error = "DeepL network error"
            if attempt == 7:
                raise RuntimeError(last_error) from None
        time.sleep(max(retry_after, min(60, 2 ** attempt)))
    raise RuntimeError(last_error)


def planned_filename(gap: dict, slug: str | None) -> str:
    prefix = date_prefix(gap["meta"], gap["source"])
    if slug:
        return f"{prefix}-{slug}.md"
    return f"{prefix}-<from-de-title>.md"


def fill_exists_for_key(translation_key: str) -> bool:
    if not FILLS_DE.is_dir():
        return False
    for path in FILLS_DE.glob("*.md"):
        meta, _body = parse_post(path)
        if str(meta.get("translationKey") or "") == translation_key:
            return True
    return False


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="print planned fills without calling DeepL")
    parser.add_argument("--limit", type=int, default=0, help="translate at most N open gaps")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    load_dotenv(ENV_FILE)
    gaps = collect_gaps()
    pending = [gap for gap in gaps if not fill_exists_for_key(gap["key"])]
    if args.limit and args.limit > 0:
        pending = pending[: args.limit]

    estimate = sum(len(str(gap["meta"].get("title") or "")) + len(gap["body"]) for gap in pending)
    print(f"fill_de_gaps: open={len(gaps)} selected={len(pending)} source_chars≈{estimate}")

    taken = existing_de_slugs()
    for gap in pending:
        known_slug = series_slug(str(gap["meta"].get("slug") or ""))
        dest_name = planned_filename(gap, known_slug)
        print(f"  {gap['key']}  {gap['source'].relative_to(ROOT)}  → fills/posts/de/{dest_name}")

    if args.dry_run:
        print("fill_de_gaps: dry-run; no files written")
        return

    api_key = (os.environ.get("DEEPL_API_KEY") or "").strip()
    if not api_key:
        raise SystemExit("fill_de_gaps: DEEPL_API_KEY is missing")

    FILLS_DE.mkdir(parents=True, exist_ok=True)
    written = 0
    for gap in pending:
        meta = gap["meta"]
        title = str(meta.get("title") or "")
        protected_title = protect_markdown(title)
        protected_body = protect_markdown(gap["body"])
        de_title_raw, de_body_raw = deepl_translate(api_key, [protected_title, protected_body])
        de_title = restore_markdown(de_title_raw).strip()
        de_body = restore_markdown(de_body_raw)
        categories = de_categories(list(meta.get("categories") or []))
        base_slug = series_slug(str(meta.get("slug") or "")) or ascii_slug(de_title)
        slug = unique_slug(base_slug, taken, str(meta.get("translationKey") or gap["key"]))
        taken.add(slug)
        filename = f"{date_prefix(meta, gap['source'])}-{slug}.md"
        dest = FILLS_DE / filename
        if dest.exists():
            print(f"fill_de_gaps: skip existing {dest.relative_to(ROOT)}")
            continue
        dest.write_text(render_fill(meta, de_title, de_body, slug, categories), encoding="utf-8")
        written += 1
        print(f"fill_de_gaps: wrote {dest.relative_to(ROOT)}")
        time.sleep(1.0)

    print(f"fill_de_gaps: wrote={written}")


if __name__ == "__main__":
    main()
