"""Convert WordPress/Divi HTML fragments to Markdown."""

from __future__ import annotations

import html
import re
from html.parser import HTMLParser
from urllib.parse import parse_qs, unquote, urlparse


PHOTON_HOSTS = {"i0.wp.com", "i1.wp.com", "i2.wp.com", "i3.wp.com"}
SITE_HOSTS = {
    "kenanwatch.org",
    "www.kenanwatch.org",
    "127.0.0.1",
}
VIDEO_R2 = "https://media.kenanwatch.org/wp-content/uploads/2024/06/kenan.mp4"


def rewrite_media_url(url: str) -> str:
    if not url:
        return url
    url = html.unescape(url.strip())
    parsed = urlparse(url)
    host = parsed.netloc.lower()
    path = unquote(parsed.path)

    if host in PHOTON_HOSTS:
        # i0.wp.com/www.kenanwatch.org/wp-content/uploads/...
        parts = path.lstrip("/").split("/", 1)
        if len(parts) == 2 and parts[0] in SITE_HOSTS | {"kenanwatch.org", "www.kenanwatch.org"}:
            path = "/" + parts[1]
        elif path.startswith("/kenanwatch.org/") or path.startswith("/www.kenanwatch.org/"):
            path = "/" + path.split("/", 2)[-1]
        host = ""

    if host in SITE_HOSTS or host == "":
        if path.endswith("/kenan.mp4") or path.endswith("kenan.mp4"):
            return VIDEO_R2
        if path.startswith("/wp-content/uploads/"):
            return path
        if "/wp-content/uploads/" in path:
            return path[path.index("/wp-content/uploads/") :]
    if "kenan.mp4" in url:
        return VIDEO_R2
    return url


def youtube_id(url: str) -> str | None:
    parsed = urlparse(url)
    host = parsed.netloc.lower().replace("www.", "")
    if host == "youtu.be":
        return parsed.path.lstrip("/") or None
    if host.endswith("youtube.com"):
        if parsed.path.startswith("/embed/"):
            return parsed.path.split("/")[2] or None
        query = parse_qs(parsed.query)
        if "v" in query:
            return query["v"][0]
    return None


class MarkdownConverter(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.stack: list[str] = []
        self.href: str | None = None
        self.list_type: list[str] = []
        self.list_index: list[int] = []
        self.in_pre = False
        self.skip = 0
        self.pending_space = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        attr = {key.lower(): (value or "") for key, value in attrs}
        if tag in {"script", "style"}:
            self.skip += 1
            return
        if self.skip:
            return
        if tag in {"p", "div", "section", "article", "header", "footer", "figure", "figcaption"}:
            self._block()
        elif tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self._block()
            self.parts.append("#" * int(tag[1]) + " ")
            self.stack.append(tag)
        elif tag == "br":
            self.parts.append("  \n")
        elif tag == "hr":
            self._block()
            self.parts.append("---\n\n")
        elif tag in {"strong", "b"}:
            self.parts.append("**")
            self.stack.append("strong")
        elif tag in {"em", "i"}:
            self.parts.append("*")
            self.stack.append("em")
        elif tag == "u":
            self.stack.append("u")
        elif tag == "sup":
            self.parts.append("^")
        elif tag == "a":
            href = rewrite_media_url(attr.get("href", ""))
            self.href = href
            self.parts.append("[")
            self.stack.append("a")
        elif tag == "img":
            src = rewrite_media_url(attr.get("src", ""))
            alt = attr.get("alt") or attr.get("title") or ""
            if src:
                self._block()
                self.parts.append(f"![{alt}]({src})\n\n")
        elif tag in {"ul", "ol"}:
            self._block()
            self.list_type.append(tag)
            self.list_index.append(0)
        elif tag == "li":
            self._newline()
            if self.list_type and self.list_type[-1] == "ol":
                self.list_index[-1] += 1
                self.parts.append(f"{self.list_index[-1]}. ")
            else:
                self.parts.append("- ")
            self.stack.append("li")
        elif tag == "blockquote":
            self._block()
            self.stack.append("blockquote")
        elif tag == "video":
            src = rewrite_media_url(attr.get("src", ""))
            if src:
                self._block()
                self.parts.append(
                    f'<video controls src="{src}"></video>\n\n'
                )
        elif tag == "source":
            src = rewrite_media_url(attr.get("src", ""))
            if src and "kenan.mp4" in src:
                self._block()
                self.parts.append(
                    f'<video controls src="{VIDEO_R2}"></video>\n\n'
                )
        elif tag == "iframe":
            src = attr.get("src", "")
            video_id = youtube_id(src)
            self._block()
            if video_id:
                self.parts.append(
                    f'<iframe src="https://www.youtube.com/embed/{video_id}" '
                    'title="YouTube video" allowfullscreen></iframe>\n\n'
                )
            elif src:
                self.parts.append(f"[Embedded content]({src})\n\n")
        elif tag == "table":
            self._block()
            self.stack.append("table")
        elif tag == "tr":
            self._newline()
            self.parts.append("| ")
        elif tag in {"td", "th"}:
            self.stack.append(tag)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in {"script", "style"}:
            self.skip = max(0, self.skip - 1)
            return
        if self.skip:
            return
        if tag in {"p", "div", "section", "article", "header", "footer", "figure", "figcaption"}:
            self._block()
        elif tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self._close("h")
            self.parts.append("\n\n")
        elif tag in {"strong", "b"}:
            self._close("strong")
            self.parts.append("**")
        elif tag in {"em", "i"}:
            self._close("em")
            self.parts.append("*")
        elif tag == "a":
            href = self.href or ""
            self._close("a")
            self.parts.append(f"]({href})" if href else "]")
            self.href = None
        elif tag in {"ul", "ol"}:
            if self.list_type:
                self.list_type.pop()
                self.list_index.pop()
            self.parts.append("\n\n")
        elif tag == "li":
            self._close("li")
            self.parts.append("\n")
        elif tag == "blockquote":
            self._close("blockquote")
            self.parts.append("\n\n")
        elif tag in {"td", "th"}:
            self._close(tag)
            self.parts.append(" | ")
        elif tag == "tr":
            self.parts.append("\n")
        elif tag == "table":
            self._close("table")
            self.parts.append("\n")
        elif tag == "video":
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if self.skip:
            return
        text = data.replace("\xa0", " ")
        if not self.in_pre:
            text = re.sub(r"[ \t]+", " ", text)
        if "blockquote" in self.stack:
            text = text.replace("\n", "\n> ")
        self.parts.append(text)

    def _close(self, tag: str) -> None:
        if tag == "h":
            while self.stack and self.stack[-1] not in {
                "h1",
                "h2",
                "h3",
                "h4",
                "h5",
                "h6",
            }:
                self.stack.pop()
            if self.stack:
                self.stack.pop()
            return
        if self.stack and self.stack[-1] == tag:
            self.stack.pop()

    def _newline(self) -> None:
        if self.parts and not self.parts[-1].endswith("\n"):
            self.parts.append("\n")

    def _block(self) -> None:
        if not self.parts:
            return
        current = "".join(self.parts)
        if not current.endswith("\n\n"):
            if current.endswith("\n"):
                self.parts.append("\n")
            else:
                self.parts.append("\n\n")

    def markdown(self) -> str:
        text = "".join(self.parts)
        text = html.unescape(text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = re.sub(r"[ \t]+\n", "\n", text)
        return text.strip() + ("\n" if text.strip() else "")


def html_to_markdown(fragment: str) -> str:
    parser = MarkdownConverter()
    parser.feed(fragment or "")
    parser.close()
    return parser.markdown()
