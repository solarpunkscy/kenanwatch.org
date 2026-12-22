#!/usr/bin/env python3
"""Convert the Kenan Watch WordPress dump into Markdown content."""

from __future__ import annotations

import html
import json
import re
import shutil
from collections import defaultdict
from pathlib import Path
from urllib.parse import unquote, urlparse

from html_to_markdown import html_to_markdown, rewrite_media_url, youtube_id
from wp_sql import load_dump, load_table

ROOT = Path(__file__).resolve().parents[1]
DUMP = ROOT / ".export" / "database.sql"
UPLOADS = ROOT / ".export" / "uploads"
CONTENT = ROOT / "src" / "content"
DATA = ROOT / "src" / "data"
PUBLIC = ROOT / "public"

SKIP_POST_IDS = {
    234867,  # leftover German Day 21 duplicate
    234873,  # leftover Greek Day 21 duplicate
    234971,  # leftover Greek duplicate
    234747,  # Day 12 EN empty
    234755,  # Day 12 DE empty
    234763,  # Day 12 EL empty
    234722,  # Kölibri EN empty
    234730,  # Kölibri DE empty
    234287,  # German Theophilos empty
    234783,  # 7 Feb 2024 EL empty
    234790,  # 7 Feb 2024 DE empty
}

LANG_OVERRIDE = {
    236099: "el",
    236105: "de",
}

TRANSLATION_OVERRIDE = {
    236099: "feb-2026-release",
    236103: "feb-2026-release",
    236105: "feb-2026-release",
}

UNCATEGORIZED = {
    "uncategorized",
    "mh-kathgoriopoihmeno",
    "unkategorisiert",
}

# Recategorize posts that have no usable category.
RECATEGORIZE = {
    587: 61,  # Greek Day 2 -> Larnaca District Court
    234468: 11,  # Day 10 EN -> Germany Federal Court
    234474: 103,  # Day 10 DE -> Hamburg OLG
    234483: 68,  # Day 10 EL -> German Federal Court
}

PAGE_IDS = {
    63: ("en", "about", "/about"),
    825: ("el", "about", "/el/to-parathrhthrio"),
    234150: ("de", "about", "/de/ueber-uns"),
    232591: ("en", "help", "/how-to-help"),
    232708: ("el", "help", "/el/pws-mporeis-na-bohthhseis"),
}

HELP_COPY = {
    "en": {
        "title": "How you can help",
        "path": "/how-to-help",
        "body": (
            "Thank you for standing with Kenan Ayas and for every contribution "
            "that made this work possible.\n\n"
            "Nothing is currently needed.\n\n"
            "[Read the current update](/news/press-releases/kenan-was-released-from-prison-the-struggle-continues-freedom-for-cyprus-freedom-for-kurdistan)\n"
        ),
    },
    "el": {
        "title": "Πώς μπορείς να βοηθήσεις",
        "path": "/el/pws-mporeis-na-bohthhseis",
        "body": (
            "Ευχαριστούμε που σταθήκατε δίπλα στον Κενάν Αγιάς και για κάθε "
            "συνεισφορά που έκανε δυνατή αυτή τη δουλειά.\n\n"
            "Αυτή τη στιγμή δεν χρειάζεται κάτι.\n\n"
            "[Διαβάστε την τρέχουσα ενημέρωση](/el/nea/deltia-tupou/o-kenan-apofylakistike-o-agonas-synechizetai-eleytheria-stin-kypro-eleytheria-sto-koyrdistan)\n"
        ),
    },
    "de": {
        "title": "Wie ihr helfen könnt",
        "path": "/de/wie-ihr-helfen-koennt",
        "body": (
            "Danke, dass ihr zu Kenan Ayas gestanden habt und für jeden Beitrag, "
            "der diese Arbeit möglich gemacht hat.\n\n"
            "Derzeit wird nichts benötigt.\n\n"
            "[Aktuelle Mitteilung lesen](/de/nachrichten/presseerklaerungen/kenan-wurde-aus-der-haft-entlassen-der-kampf-geht-weiter-freiheit-fur-zypern-freiheit-fur-kurdistan)\n"
        ),
    },
}

SITE_EMAILS = (
    "info@kenanwatch.org",
    "translate@kenanwatch.org",
)

LANG_PREFIX = {"en": "", "el": "/el", "de": "/de"}
CATEGORY_BASE = {"en": "/category", "el": "/el/kathgoria", "de": "/de/category"}
ABOUT_PATH = {
    "en": "/about",
    "el": "/el/to-parathrhthrio",
    "de": "/de/ueber-uns",
}


def yaml_quote(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def decode_dynamic(value: str) -> str:
    match = re.fullmatch(r"@ET-DC@([A-Za-z0-9+/=]+)@", value.strip())
    if not match:
        return value
    try:
        import base64

        payload = json.loads(base64.b64decode(match.group(1)))
        return str(payload.get("content") or "")
    except Exception:
        return ""


def strip_empty_check(content: str) -> str:
    text = content or ""
    text = re.sub(r"\[/?et_pb_[^\]]*\]", " ", text)
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def extract_attr(shortcode: str, name: str) -> str:
    match = re.search(rf'{name}="([^"]*)"', shortcode)
    if match:
        return html.unescape(match.group(1))
    match = re.search(rf"{name}='([^']*)'", shortcode)
    return html.unescape(match.group(1)) if match else ""


def convert_divi(content: str, title: str, featured: str | None) -> str:
    text = content.replace("<!-- [et_pb_line_break_holder] -->", "\n")
    chunks: list[str] = []

    # Drop forms, sliders, blog listings, and homepage chrome.
    text = re.sub(
        r"\[et_pb_contact_form\b[^\]]*\].*?\[/et_pb_contact_form\]",
        "",
        text,
        flags=re.S,
    )
    text = re.sub(r"\[et_pb_(?:blog|post_slider|fullwidth_header)\b[^\]]*\](?:\[/et_pb_[^\]]+\])?", "", text)
    text = re.sub(r"\[et_pb_code\b[^\]]*\].*?\[/et_pb_code\]", "", text, flags=re.S)

    pattern = re.compile(
        r"\[et_pb_(heading|text|image)\b([^\]]*)\](?:(.*?)\[/et_pb_\1\])?",
        re.S,
    )
    pos = 0
    found = False
    for match in pattern.finditer(text):
        found = True
        kind, attrs, inner = match.group(1), match.group(2), match.group(3) or ""
        if kind == "heading":
            heading = decode_dynamic(extract_attr(attrs, "title")) or title
            if heading and heading not in {"post_title", "site_title"}:
                chunks.append(f"## {heading}\n")
        elif kind == "image":
            src = extract_attr(attrs, "src")
            dynamic = decode_dynamic(src)
            if dynamic == "post_featured_image" or "post_featured_image" in src:
                src = featured or ""
            src = rewrite_media_url(src)
            alt = extract_attr(attrs, "alt") or extract_attr(attrs, "title_text")
            if src:
                chunks.append(f"![{alt}]({src})\n")
        else:
            chunks.append(html_to_markdown(inner))
        pos = match.end()

    if not found:
        cleaned = re.sub(r"\[/?et_pb_[^\]]*\]", "", text)
        return html_to_markdown(cleaned)
    return "\n".join(chunk for chunk in chunks if chunk.strip()).strip() + "\n"


def convert_gutenberg(content: str) -> str:
    text = re.sub(r"<!-- /?wp:.*?-->", "", content, flags=re.S)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    return html_to_markdown(text)


def convert_body(content: str, title: str, featured: str | None) -> str:
    raw = embed_youtube_urls(content or "")
    if "[et_pb_" in raw:
        body = convert_divi(raw, title, featured)
    elif "<!-- wp:" in raw:
        body = convert_gutenberg(raw)
    else:
        body = html_to_markdown(raw) if "<" in raw else (raw.strip() + "\n")

    return body.strip() + "\n"


def embed_youtube_urls(content: str) -> str:
    def embed_youtube(match: re.Match[str]) -> str:
        video_id = youtube_id(match.group(0) if match.group(0).startswith("http") else "https://" + match.group(0))
        if not video_id:
            return match.group(0)
        return (
            f'<iframe src="https://www.youtube.com/embed/{video_id}" '
            'title="YouTube video" allowfullscreen></iframe>'
        )

    content = re.sub(
        r'<a\b[^>]*href=["\'](?:https?://)?(?:www\.)?(?:youtube\.com/watch\?v=[\w-]+|youtu\.be/[\w-]+)["\'][^>]*>.*?</a>',
        lambda match: embed_youtube(
            re.search(
                r"(?:https?://)?(?:www\.)?(?:youtube\.com/watch\?v=[\w-]+|youtu\.be/[\w-]+)",
                match.group(0),
            )
        ),
        content,
        flags=re.I | re.S,
    )
    return re.sub(
        r"(?:https?://)?(?:www\.)?(?:youtube\.com/watch\?v=[\w-]+|youtu\.be/[\w-]+)",
        embed_youtube,
        content,
    )


def strip_site_contacts(markdown: str) -> str:
    text = markdown
    for email in SITE_EMAILS:
        text = re.sub(rf"\[([^\]]*)\]\(mailto:{re.escape(email)}\)", r"\1", text, flags=re.I)
        text = re.sub(re.escape(email), "", text, flags=re.I)
    text = re.sub(r"mailto:info@kenanwatch\.org", "", text, flags=re.I)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip() + "\n"


def category_path(term_id: int, terms: dict, tax_by_term: dict) -> list[str]:
    slugs: list[str] = []
    current = term_id
    seen = set()
    while current and current not in seen:
        seen.add(current)
        term = terms[current]
        slugs.append(term["slug"])
        current = int(tax_by_term[current]["parent"] or 0)
    return list(reversed(slugs))


def pick_primary_category(
    post_id: int,
    lang: str,
    cats: list[int],
    terms: dict,
    tax_by_term: dict,
    cat_lang: dict,
) -> int | None:
    usable = []
    for term_id in cats:
        slug = terms[term_id]["slug"]
        if slug in UNCATEGORIZED:
            continue
        language = cat_lang.get(term_id)
        if language and language != lang:
            continue
        usable.append(term_id)
    if not usable:
        usable = [term_id for term_id in cats if terms[term_id]["slug"] not in UNCATEGORIZED]
    if not usable and post_id in RECATEGORIZE:
        return RECATEGORIZE[post_id]
    if not usable:
        return RECATEGORIZE.get(post_id)
    usable.sort(key=lambda term_id: len(category_path(term_id, terms, tax_by_term)), reverse=True)
    return usable[0]


def post_path(lang: str, cat_slugs: list[str], slug: str) -> str:
    prefix = LANG_PREFIX[lang]
    middle = "/".join(cat_slugs)
    return f"{prefix}/{middle}/{slug}".replace("//", "/")


def write_markdown(path: Path, frontmatter: dict, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["---"]
    for key, value in frontmatter.items():
        if isinstance(value, list):
            if not value:
                lines.append(f"{key}: []")
            else:
                lines.append(f"{key}:")
                for item in value:
                    lines.append(f"  - {yaml_quote(str(item))}")
        elif isinstance(value, bool):
            lines.append(f"{key}: {'true' if value else 'false'}")
        elif value is None:
            lines.append(f"{key}: null")
        else:
            lines.append(f"{key}: {yaml_quote(str(value))}")
    lines.append("---")
    lines.append("")
    path.write_text("\n".join(lines) + body, encoding="utf-8")


def attachment_file(posts_by_id: dict, meta_by_post: dict, attachment_id: str | None) -> str | None:
    if not attachment_id:
        return None
    attached = meta_by_post.get(int(attachment_id), {}).get("_wp_attached_file")
    if attached:
        return "/wp-content/uploads/" + attached.lstrip("/")
    post = posts_by_id.get(int(attachment_id))
    if post and post.get("guid"):
        return rewrite_media_url(post["guid"])
    return None


def collect_old_urls(
    lang: str,
    original_lang: str | None,
    slug: str,
    original_cats: list[int],
    terms: dict,
    tax_by_term: dict,
    guid: str,
) -> set[str]:
    urls: set[str] = set()
    prefixes = {LANG_PREFIX.get(original_lang or lang, "")}
    if original_lang != lang or original_lang in {None, "en"}:
        prefixes.add("")
    prefixes.add(LANG_PREFIX[lang])
    cat_paths = []
    for term_id in original_cats or [0]:
        if term_id and term_id in terms:
            cat_paths.append("/".join(category_path(term_id, terms, tax_by_term)))
        else:
            cat_paths.extend(
                [
                    "uncategorized",
                    "mh-kathgoriopoihmeno",
                    "unkategorisiert",
                ]
            )
    if not cat_paths:
        cat_paths = ["uncategorized"]
    for prefix in prefixes:
        for cat in cat_paths:
            urls.add(f"{prefix}/{cat}/{slug}".replace("//", "/"))
            # WordPress sometimes omitted the parent category.
            urls.add(f"{prefix}/{cat.split('/')[-1]}/{slug}".replace("//", "/"))
    if guid:
        parsed = urlparse(guid)
        if parsed.path and parsed.path not in {"/", ""} and not parsed.query:
            urls.add(unquote(parsed.path.rstrip("/")))
    # Keep only path-like values.
    return {url if url.startswith("/") else f"/{url}" for url in urls if url}


def main() -> None:
    sql = load_dump(DUMP)
    posts = load_table(sql, "SERVMASK_PREFIX_posts")
    meta_rows = load_table(sql, "SERVMASK_PREFIX_postmeta")
    terms_rows = load_table(sql, "SERVMASK_PREFIX_terms")
    tax_rows = load_table(sql, "SERVMASK_PREFIX_term_taxonomy")
    rel_rows = load_table(sql, "SERVMASK_PREFIX_term_relationships")
    translations = load_table(sql, "SERVMASK_PREFIX_icl_translations")

    posts_by_id = {int(row["ID"]): row for row in posts}
    terms = {int(row["term_id"]): row for row in terms_rows}
    tax_by_term = {}
    cat_lang = {}
    cat_trid = {}
    cat_by_trid_lang = {}
    for row in tax_rows:
        if row["taxonomy"] == "category":
            tax_by_term[int(row["term_id"])] = row
    tt_to_term = {
        int(row["term_taxonomy_id"]): int(row["term_id"])
        for row in tax_rows
        if row["taxonomy"] == "category"
    }
    for row in translations:
        if row["element_type"] == "tax_category" and row["element_id"]:
            term_id = tt_to_term.get(int(row["element_id"]))
            if term_id:
                cat_lang[term_id] = row["language_code"]
                cat_trid[term_id] = row["trid"]
                cat_by_trid_lang[(row["trid"], row["language_code"])] = term_id

    lang_of = {}
    trid_of = {}
    for row in translations:
        if row["element_type"] in {"post_post", "post_page"} and row["element_id"]:
            lang_of[int(row["element_id"])] = row["language_code"]
            trid_of[int(row["element_id"])] = row["trid"]

    meta_by_post: dict[int, dict[str, str]] = defaultdict(dict)
    for row in meta_rows:
        meta_by_post[int(row["post_id"])][row["meta_key"]] = row["meta_value"] or ""

    cats_of: dict[int, list[int]] = defaultdict(list)
    for row in rel_rows:
        term_id = tt_to_term.get(int(row["term_taxonomy_id"]))
        if term_id:
            cats_of[int(row["object_id"])].append(term_id)

    if CONTENT.exists():
        shutil.rmtree(CONTENT)
    CONTENT.mkdir(parents=True)
    DATA.mkdir(parents=True, exist_ok=True)

    inventory = {
        "published_posts": 0,
        "kept_posts": 0,
        "skipped": [],
        "recategorized": [],
        "language_overrides": [],
    }
    routes = []
    redirects = {}
    posts_out = []

    published_posts = [
        row
        for row in posts
        if row["post_type"] == "post" and row["post_status"] == "publish"
    ]
    inventory["published_posts"] = len(published_posts)

    for row in published_posts:
        post_id = int(row["ID"])
        title = html.unescape(row["post_title"] or "")
        slug = row["post_name"]
        original_lang = lang_of.get(post_id)
        lang = LANG_OVERRIDE.get(post_id, original_lang)
        if post_id in SKIP_POST_IDS:
            inventory["skipped"].append({"id": post_id, "reason": "planned-skip", "title": title})
            continue
        if not lang:
            inventory["skipped"].append({"id": post_id, "reason": "no-language", "title": title})
            continue
        featured = attachment_file(
            posts_by_id, meta_by_post, meta_by_post[post_id].get("_thumbnail_id")
        )
        body = convert_body(row["post_content"] or "", title, featured)
        if not strip_empty_check(body):
            inventory["skipped"].append({"id": post_id, "reason": "empty-body", "title": title})
            continue
        if featured and featured not in body:
            body = f"![ ]({featured})\n\n" + body

        original_cats = cats_of.get(post_id, [])
        localized_cats = []
        for term_id in original_cats:
            trid = cat_trid.get(term_id)
            localized_cats.append(cat_by_trid_lang.get((trid, lang), term_id) if trid else term_id)
        primary = pick_primary_category(
            post_id, lang, localized_cats, terms, tax_by_term, cat_lang
        )
        if not primary:
            inventory["skipped"].append({"id": post_id, "reason": "no-category", "title": title})
            continue
        if post_id in RECATEGORIZE or not original_cats or all(
            terms[term_id]["slug"] in UNCATEGORIZED for term_id in original_cats
        ):
            inventory["recategorized"].append(
                {
                    "id": post_id,
                    "from": [terms[term_id]["slug"] for term_id in original_cats],
                    "to": terms[primary]["slug"],
                }
            )
        if post_id in LANG_OVERRIDE:
            inventory["language_overrides"].append(
                {"id": post_id, "from": original_lang, "to": lang}
            )

        cat_slugs = category_path(primary, terms, tax_by_term)
        path = post_path(lang, cat_slugs, slug)
        translation_key = TRANSLATION_OVERRIDE.get(
            post_id, f"trid-{trid_of.get(post_id, post_id)}"
        )
        frontmatter = {
            "title": title,
            "lang": lang,
            "translationKey": translation_key,
            "slug": slug,
            "path": path,
            "date": row["post_date"],
            "categories": cat_slugs,
            "featuredImage": featured,
            "author": "Kenan Observatory",
            "wpId": str(post_id),
        }
        filename = f"{row['post_date'][:10]}-{slug}.md"
        write_markdown(CONTENT / "posts" / lang / filename, frontmatter, body)
        record = {**frontmatter, "body": body, "kind": "post"}
        posts_out.append(record)
        routes.append({"path": path, "kind": "post", "lang": lang, "translationKey": translation_key})

        for old in collect_old_urls(
            lang,
            original_lang,
            slug,
            original_cats,
            terms,
            tax_by_term,
            row.get("guid") or "",
        ):
            if old != path:
                redirects.setdefault(old, path)

    # Pages
    pages_out = []
    for post_id, (lang, kind, path) in PAGE_IDS.items():
        row = posts_by_id[post_id]
        title = html.unescape(row["post_title"] or "")
        featured = attachment_file(
            posts_by_id, meta_by_post, meta_by_post[post_id].get("_thumbnail_id")
        )
        if kind == "help":
            title = HELP_COPY[lang]["title"]
            body = HELP_COPY[lang]["body"]
            path = HELP_COPY[lang]["path"]
        else:
            body = strip_site_contacts(
                convert_body(row["post_content"] or "", title, featured)
            )
            # Drop leftover contact headings if the form was the only content under them.
            body = re.sub(r"\n## Contact.*", "\n", body, flags=re.I)
        frontmatter = {
            "title": title,
            "lang": lang,
            "translationKey": kind,
            "slug": path.rstrip("/").split("/")[-1],
            "path": path,
            "date": row["post_date"],
            "categories": [],
            "featuredImage": featured,
            "author": "Kenan Observatory",
            "wpId": str(post_id),
        }
        write_markdown(CONTENT / "pages" / lang / f"{kind}.md", frontmatter, body)
        pages_out.append({**frontmatter, "kind": "page"})
        routes.append({"path": path, "kind": "page", "lang": lang, "translationKey": kind})

    # German help page did not exist in WordPress.
    de_help = HELP_COPY["de"]
    frontmatter = {
        "title": de_help["title"],
        "lang": "de",
        "translationKey": "help",
        "slug": "wie-ihr-helfen-koennt",
        "path": de_help["path"],
        "date": "2026-12-21T00:00:00",
        "categories": [],
        "featuredImage": None,
        "author": "Kenan Observatory",
        "wpId": "new-de-help",
    }
    write_markdown(CONTENT / "pages" / "de" / "help.md", frontmatter, de_help["body"])
    pages_out.append({**frontmatter, "kind": "page"})
    routes.append(
        {
            "path": de_help["path"],
            "kind": "page",
            "lang": "de",
            "translationKey": "help",
        }
    )

    # Categories
    categories_out = []
    used_term_ids = set()
    for post in posts_out:
        # recover term by walking slugs
        pass
    for term_id, tax in tax_by_term.items():
        lang = cat_lang.get(term_id)
        if not lang:
            continue
        slug = terms[term_id]["slug"]
        if slug in UNCATEGORIZED:
            continue
        slugs = category_path(term_id, terms, tax_by_term)
        archive = f"{CATEGORY_BASE[lang]}/{'/'.join(slugs)}"
        name = html.unescape(terms[term_id]["name"])
        category = {
            "id": term_id,
            "lang": lang,
            "name": name,
            "slug": slug,
            "slugs": slugs,
            "path": archive,
            "parent": int(tax["parent"] or 0),
        }
        trid = cat_trid.get(term_id)
        if trid is not None:
            category["trid"] = int(trid)
        categories_out.append(category)
        routes.append({"path": archive, "kind": "category", "lang": lang, "translationKey": f"cat-{term_id}"})

    # Homepage and chrome redirects
    redirects.update(
        {
            "/home": "/",
            "/el/arxikh": "/el",
            "/de/home": "/de",
            "/author/user": "/about",
            "/author/kenanobservatory": "/about",
            "/el/author/user": ABOUT_PATH["el"],
            "/el/author/kenanobservatory": ABOUT_PATH["el"],
            "/de/author/user": ABOUT_PATH["de"],
            "/de/author/kenanobservatory": ABOUT_PATH["de"],
            "/feed": "/feed",
        }
    )
    # language homepages with trailing slash handled by host
    canonical_paths = {post["path"] for post in posts_out} | {
        page["path"] for page in pages_out
    } | {category["path"] for category in categories_out} | {"/", "/el", "/de"}

    def category_alias(category: dict) -> str | None:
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

    for category in categories_out:
        alias = category_alias(category)
        if alias and alias not in canonical_paths:
            redirects[alias] = category["path"]

    for path, target in list(redirects.items()):
        if path == target or path in canonical_paths:
            redirects.pop(path)

    inventory["kept_posts"] = len(posts_out)
    inventory["pages"] = len(pages_out)
    inventory["categories"] = len(categories_out)
    inventory["redirects"] = len(redirects)

    (DATA / "posts.json").write_text(json.dumps(posts_out, ensure_ascii=False, indent=2), encoding="utf-8")
    (DATA / "pages.json").write_text(json.dumps(pages_out, ensure_ascii=False, indent=2), encoding="utf-8")
    (DATA / "categories.json").write_text(
        json.dumps(categories_out, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (DATA / "redirects.json").write_text(
        json.dumps(redirects, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8"
    )
    (ROOT / ".export" / "inventory.json").write_text(
        json.dumps(inventory, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    PUBLIC.mkdir(exist_ok=True)
    redirect_lines = [f"{src} {dst} 301" for src, dst in sorted(redirects.items())]
    (PUBLIC / "_redirects").write_text("\n".join(redirect_lines) + "\n", encoding="utf-8")

    print(json.dumps({k: inventory[k] for k in inventory if k != "skipped"}, indent=2))
    print("skipped", len(inventory["skipped"]))
    for item in inventory["skipped"]:
        print(" skip", item)


if __name__ == "__main__":
    main()
