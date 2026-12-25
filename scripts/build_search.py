#!/usr/bin/env python3
"""Build an offline full-text index from generated Lwarp chapter HTML."""
from __future__ import annotations

import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

EXCLUDED_PAGES = {"downloads.html", "404.html", "search.html", "index.html", "main.html", "main_html.html"}


SUPPRESSED = {"script", "style", "header", "aside", "nav"}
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
        if tag in SUPPRESSED or (tag == "div" and "data-nosnippet" in attributes):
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


def index_terms() -> set[str]:
    """Key terms marked with \\index in the LaTeX sources."""
    root = Path(__file__).resolve().parent.parent
    terms: set[str] = set()
    for path in [*root.glob("chapters/*.tex"), *root.glob("appendices/**/*.tex")]:
        for raw in re.findall(r"\\index\{((?:[^{}]|\{[^{}]*\})+)\}", path.read_text(encoding="utf-8", errors="replace")):
            for part in raw.split("|")[0].split("!"):
                term = re.sub(r"\\[a-zA-Z]+|[{}$]", "", part.split("@")[-1]).strip()
                if len(term) > 2:
                    terms.add(term)
    return terms


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: build_search.py SITE_DIRECTORY")
    root = Path(sys.argv[1]).resolve()
    if not root.is_dir():
        raise SystemExit(f"HTML site directory does not exist: {root}")

    documents: list[dict[str, object]] = []
    patterns = [(t, re.compile(r"(?<!\w)" + re.escape(t.lower()) + r"(?!\w)")) for t in sorted(index_terms())]
    pages = 0
    for page in sorted(root.glob("*.html")):
        if page.name in EXCLUDED_PAGES:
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
            documents.append(
                {
                    "url": page.name + (f"#{section['id']}" if section["id"] else ""),
                    "title": heading,
                    "headings": [title],
                    "text": text,
                    "terms": [t for t, p in patterns if t.lower() in text.lower() and p.search(text.lower())],
                }
            )
            found = True
        if not found:
            documents.append({"url": page.name, "title": title, "headings": [title], "text": title})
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
