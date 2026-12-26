#!/usr/bin/env python3
"""Build an offline full-text index from generated Lwarp chapter HTML."""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from html.parser import HTMLParser
from pathlib import Path

from index_terms import index_terms

EXCLUDED_PAGES = {"downloads.html", "404.html", "search.html", "index.html", "main.html", "main_html.html"}


SUPPRESSED = {"script", "style", "header", "nav", "footer"}
VOID = {"br", "hr", "img", "input", "link", "meta", "source", "wbr", "col"}


class Extract(HTMLParser):
    """Split a page into sections, each starting at a heading that has an id."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title_parts: list[str] = []
        self.in_title = False
        self.hidden_depth = 0
        self.heading: list[str] | None = None
        self.sections: list[dict] = [{"id": "", "heading": "", "parts": []}]

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if self.hidden_depth:
            if tag not in VOID:
                self.hidden_depth += 1
            return
        # data-nosnippet marks Lwarp's block of MathJax macro definitions.
        classes = set((attributes.get("class") or "").split())
        # Hide only the page contents aside; callout and margin-note text is content.
        if (
            tag in SUPPRESSED
            or (tag == "aside" and "page-toc" in classes)
            or (tag == "div" and "data-nosnippet" in attributes)
        ):
            self.hidden_depth = 1
            return
        if tag == "title":
            self.in_title = True
        if tag in {"h1", "h2", "h3"}:
            self.heading = []
            if attributes.get("id"):
                self.sections.append({"id": attributes["id"], "heading": "", "parts": []})

    def handle_endtag(self, tag: str) -> None:
        if self.hidden_depth:
            if tag not in VOID:
                self.hidden_depth -= 1
            return
        if tag == "title":
            self.in_title = False
        if tag in {"h1", "h2", "h3"} and self.heading is not None:
            value = " ".join(" ".join(self.heading).split())
            if value and not self.sections[-1]["heading"]:
                self.sections[-1]["heading"] = value
            self.heading = None

    def handle_data(self, data: str) -> None:
        value = " ".join(data.split())
        if self.hidden_depth or not value:
            return
        if self.in_title:
            self.title_parts.append(value)
            return
        self.sections[-1]["parts"].append(value)
        if self.heading is not None:
            self.heading.append(value)


def is_excluded_page(page_url: str) -> bool:
    """Exclude generated special pages only at the site root."""
    return page_url in EXCLUDED_PAGES


def term_pattern(term: str) -> re.Pattern[str]:
    """Match curated key terms, including HTML-separated subscript text."""
    normal = unicodedata.normalize("NFKC", term).casefold()
    if any("\u0e00" <= char <= "\u0e7f" for char in normal):
        return re.compile(re.escape(normal))
    pieces = []
    for index, char in enumerate(normal):
        if index and normal[index - 1].isalnum() and char.isalnum():
            previous = normal[index - 1]
            if previous.isalpha() != char.isalpha():
                pieces.append(r"\s*")
        pieces.append(re.escape(char))
    return re.compile(r"(?<!\w)" + "".join(pieces) + r"(?!\w)", re.IGNORECASE)


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: build_search.py SITE_DIRECTORY")
    root = Path(sys.argv[1]).resolve()
    if not root.is_dir():
        raise SystemExit(f"HTML site directory does not exist: {root}")

    documents: list[dict[str, object]] = []
    key_terms = sorted(index_terms(), key=str.casefold)
    patterns: list[tuple[str, re.Pattern[str]]] = []
    for term in key_terms:
        patterns.append((term, term_pattern(term)))
    pages = 0
    for page in sorted(root.rglob("*.html")):
        page_url = page.relative_to(root).as_posix()
        if is_excluded_page(page_url):
            continue
        parser = Extract()
        parser.feed(page.read_text(encoding="utf-8", errors="replace"))
        parser.close()
        title = " ".join(parser.title_parts).strip() or page.stem
        title = title.removesuffix(" — Book NL")
        found = False
        for section in parser.sections:
            text = " ".join(section["parts"])
            if not text.strip():
                continue
            heading = section["heading"] or title
            normal_text = unicodedata.normalize("NFKC", text).casefold()
            documents.append(
                {
                    "url": page_url + (f"#{section['id']}" if section["id"] else ""),
                    "title": heading,
                    "headings": [title],
                    "text": text,
                    "terms": [term for term, pattern in patterns if pattern.search(normal_text)],
                }
            )
            found = True
        if not found:
            documents.append({"url": page_url, "title": title, "headings": [title], "text": title, "terms": []})
        pages += 1

    if pages < 2:
        raise SystemExit(
            f"Expected at least two generated content pages for search; found {pages}"
        )
    urls = [str(document["url"]) for document in documents]
    if len(urls) != len(set(urls)):
        raise SystemExit("Refusing to create a search index with duplicate page URLs.")

    index_path = root / "search-index.json"
    index_path.write_text(
        json.dumps(documents, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    (root / "search.html").write_text(SEARCH_HTML, encoding="utf-8")
    print(
        f"Built offline search index: {len(documents)} sections on {pages} pages "
        f"{sum(len(d.get('terms', [])) for d in documents)} key-term matches "
        f"({index_path.stat().st_size:,} bytes)."
    )


SEARCH_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="description" content="Search the complete Book NL online edition.">
  <title>Search — Book NL</title>
  <link rel="stylesheet" href="booknl.css">
  <script src="site.js" defer></script>
</head>
<body>
  <header class="site-header"><a class="site-brand" href="index.html">Book NL</a>
    <nav class="book-site-nav" aria-label="Book navigation"><a href="index.html">Contents</a><a href="search.html">Search</a><a href="Book-NL.pdf">PDF</a></nav>
  </header>
  <main class="search-panel">
      <h1>Search the book</h1>
      <form class="search-form" id="search-form" role="search">
        <label for="search-query" class="visually-hidden">Search terms</label>
        <input id="search-query" name="q" type="search" placeholder="Topic, term or phrase" autocomplete="off" required>
        <button type="submit">Search</button>
      </form>
      <p id="search-status" role="status" aria-live="polite">Loading the book index…</p>
      <ol id="search-results" aria-label="Search results"></ol>
  </main>
  <script src="search.js" defer></script>
</body>
</html>
"""


if __name__ == "__main__":
    main()
