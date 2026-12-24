#!/usr/bin/env python3
"""Build an offline full-text index from generated Lwarp chapter HTML."""
from __future__ import annotations

import json
import sys
from html.parser import HTMLParser
from pathlib import Path

EXCLUDED_PAGES = {"404.html", "search.html", "main.html", "main_html.html"}


class Extract(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title_parts: list[str] = []
        self.in_title = False
        self.parts: list[str] = []
        self.headings: list[str] = []
        self.heading_parts: list[str] | None = None
        self.suppressed_tags: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self.suppressed_tags:
            return
        if tag in {"script", "style"}:
            self.suppressed_tags.append(tag)
            return
        if tag == "title":
            self.in_title = True
        if tag in {"h1", "h2", "h3"}:
            self.heading_parts = []

    def handle_endtag(self, tag: str) -> None:
        if self.suppressed_tags:
            if tag == self.suppressed_tags[-1]:
                self.suppressed_tags.pop()
            return
        if tag == "title":
            self.in_title = False
        if tag in {"h1", "h2", "h3"} and self.heading_parts is not None:
            value = " ".join(" ".join(self.heading_parts).split())
            if value:
                self.headings.append(value)
            self.heading_parts = None

    def handle_data(self, data: str) -> None:
        if self.suppressed_tags:
            return
        value = " ".join(data.split())
        if not value:
            return
        self.parts.append(value)
        if self.in_title:
            self.title_parts.append(value)
        if self.heading_parts is not None:
            self.heading_parts.append(value)


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: build_search.py SITE_DIRECTORY")
    root = Path(sys.argv[1]).resolve()
    if not root.is_dir():
        raise SystemExit(f"HTML site directory does not exist: {root}")

    documents: list[dict[str, object]] = []
    for page in sorted(root.glob("*.html")):
        if page.name in EXCLUDED_PAGES:
            continue
        parser = Extract()
        parser.feed(page.read_text(encoding="utf-8", errors="replace"))
        text = " ".join(" ".join(parser.parts).split())
        title = " ".join(parser.title_parts).strip() or page.stem
        if text.strip() and title.strip():
            documents.append(
                {
                    "url": page.name,
                    "title": title,
                    "headings": parser.headings[:80],
                    "text": text,
                }
            )

    if len(documents) < 2:
        raise SystemExit(
            "Expected at least two generated content pages for search; found "
            + str(len(documents))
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
        f"Built offline search index for {len(documents)} pages "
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
  <style>
    .search-panel{max-width:58rem;margin:2rem auto;padding:clamp(1rem,3vw,2rem);background:#fff;border:1px solid #dbe3eb;border-radius:1rem}
    .search-form{display:flex;gap:.6rem;flex-wrap:wrap}
    .search-form input{flex:1 1 18rem;min-width:0;padding:.8rem 1rem;border:1px solid #98a9ba;border-radius:.5rem;font:inherit}
    .search-form button{padding:.8rem 1.2rem;border:0;border-radius:.5rem;background:#174a78;color:white;font:inherit;font-weight:650;cursor:pointer}
    .search-result{padding:1rem 0;border-bottom:1px solid #dbe3eb}
    .search-result h2{font-size:1.15rem;margin:.1rem 0}
    .visually-hidden{position:absolute!important;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
  </style>
</head>
<body>
  <main class="bodycontainer">
    <section class="textbody search-panel">
      <nav aria-label="Book navigation">
        <a href="index.html">← Book contents</a>
        <span aria-hidden="true"> · </span>
        <a href="Book-NL.pdf">Download PDF</a>
      </nav>
      <h1>Search the book</h1>
      <p>Search across the generated chapters and appendices. Queries stay in your browser.</p>
      <form class="search-form" id="search-form" role="search">
        <label for="search-query" class="visually-hidden">Search terms</label>
        <input id="search-query" name="q" type="search" placeholder="Try a topic, term, or phrase…" autocomplete="off" required>
        <button type="submit">Search</button>
      </form>
      <p id="search-status" role="status" aria-live="polite">Loading the book index…</p>
      <ol id="search-results" aria-label="Search results"></ol>
    </section>
  </main>
  <script src="search.js" defer></script>
</body>
</html>
"""


if __name__ == "__main__":
    main()
