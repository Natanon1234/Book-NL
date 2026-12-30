#!/usr/bin/env python3
"""Build an offline full-text index from generated Lwarp chapter HTML."""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from html.parser import HTMLParser
from pathlib import Path

import book_info
from index_terms import index_terms
from inject_site_nav import SYMBOLS, guide_pages, read_contents, simple_page

SPECIAL_PAGES = {"downloads.html", "404.html", "search.html", "index.html", "main.html", "main_html.html"}


SUPPRESSED = {"script", "style", "header", "nav", "footer"}
BLOCK = {"p", "li", "div", "td", "th", "tr", "table", "ul", "ol", "dd", "dt", "figure", "figcaption", "h1", "h2", "h3", "h4", "h5", "h6", "br"}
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
        if tag in BLOCK:
            self.add(" ")
        if self.hidden_depth:
            if tag not in VOID:
                self.hidden_depth += 1
            return
        # data-nosnippet marks Lwarp's block of MathJax macro definitions.
        classes = set((attributes.get("class") or "").split())
        # Hide the question counts and the page contents aside; callout and margin-note text is content.
        if (
            tag in SUPPRESSED
            or "examquestions" in classes
            or (tag == "aside" and "page-toc" in classes)
            or (tag == "div" and "data-nosnippet" in attributes)
        ):
            self.hidden_depth = 1
            return
        if tag == "title":
            self.in_title = True
        if tag in {"h1", "h2", "h3", "h4"}:
            self.heading = []
            if attributes.get("id"):
                self.sections.append({"id": attributes["id"], "heading": "", "parts": []})

    def add(self, data: str) -> None:
        """Keep the text exactly as set, so H<sub>2</sub>O is indexed as H2O."""
        if self.hidden_depth or self.in_title:
            return
        self.sections[-1]["parts"].append(data)
        if self.heading is not None:
            self.heading.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in BLOCK:
            self.add(" ")
        if self.hidden_depth:
            if tag not in VOID:
                self.hidden_depth -= 1
            return
        if tag == "title":
            self.in_title = False
        if tag in {"h1", "h2", "h3", "h4"} and self.heading is not None:
            value = " ".join("".join(self.heading).split())
            if value and not self.sections[-1]["heading"]:
                self.sections[-1]["heading"] = value
            self.heading = None

    def handle_data(self, data: str) -> None:
        if self.in_title and not self.hidden_depth:
            self.title_parts.append(" ".join(data.split()))
            return
        self.add(data)


GREEK = {name: chr(code) for name, code in dict(
    alpha=0x3B1, beta=0x3B2, gamma=0x3B3, delta=0x3B4, epsilon=0x3B5, kappa=0x3BA, lambda_=0x3BB,
    mu=0x3BC, pi=0x3C0, sigma=0x3C3, omega=0x3C9, Delta=0x394).items()}


def readable_math(text: str) -> str:
    """Formulas are searched and shown as plain text: \\(\\alpha_1\\) becomes α1."""
    def convert(match: re.Match) -> str:
        body = re.sub(r"\\(?:mathrm|text|mathbf|mathit|frac)\b", " ", match.group(1))
        body = re.sub(r"\\([A-Za-z]+) ?", lambda m: SYMBOLS.get(m.group(1), GREEK.get(m.group(1), " ")), body)
        return re.sub(r"[{}_^\\]", "", body).strip()
    return re.sub(r"\\\((.*?)\\\)", convert, text, flags=re.S)


def excluded_pages(root: Path) -> set[str]:
    """Pages that are not book text: generated ones, and the LaTeX help for authors."""
    contents = root / "main.html"
    entries = read_contents(contents.read_text(encoding="utf-8", errors="replace")) if contents.is_file() else []
    return SPECIAL_PAGES | guide_pages(entries)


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


class TermMatcher:
    """Find the index terms in a text, trying only terms whose longest word occurs in it."""

    WORD = re.compile(r"[^\W\d_]+|\d+")

    def __init__(self, terms: list[str]) -> None:
        self.by_word: dict[str, list[tuple[int, str, re.Pattern[str]]]] = {}
        self.always: list[tuple[int, str, re.Pattern[str]]] = []
        for order, term in enumerate(terms):
            entry = (order, term, term_pattern(term))
            normal = unicodedata.normalize("NFKC", term).casefold()
            words = self.WORD.findall(normal)
            # Thai is written without spaces, so its terms can start inside a word.
            if words and not re.search("[\u0e00-\u0e7f]", normal):
                self.by_word.setdefault(max(words, key=len), []).append(entry)
            else:
                self.always.append(entry)

    def find(self, text: str) -> list[str]:
        candidates = list(self.always)
        for word in set(self.WORD.findall(text)):
            candidates += self.by_word.get(word, ())
        return [term for _, term, pattern in sorted(candidates, key=lambda entry: entry[0])
                if pattern.search(text)]


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: build_search.py SITE_DIRECTORY")
    root = Path(sys.argv[1]).resolve()
    if not root.is_dir():
        raise SystemExit(f"HTML site directory does not exist: {root}")

    documents: list[dict[str, object]] = []
    matcher = TermMatcher(sorted(index_terms(), key=str.casefold))
    excluded = excluded_pages(root)
    pages = 0
    for page in sorted(root.rglob("*.html")):
        page_url = page.relative_to(root).as_posix()
        if page_url in excluded:
            continue
        parser = Extract()
        parser.feed(page.read_text(encoding="utf-8", errors="replace"))
        parser.close()
        title = " ".join(parser.title_parts).strip() or page.stem
        title = title.removesuffix(f" — {book_info.load()['shortname']}")
        found = False
        for section in parser.sections:
            text = " ".join(readable_math("".join(section["parts"])).split())
            if section["heading"] in {"Index", "Bibliography"}:
                continue
            # The heading is stored apart; its number and words need not repeat.
            text = text.removeprefix(section["heading"]).strip()
            if not text and not section["heading"]:
                continue
            heading = section["heading"] or title
            normal_text = unicodedata.normalize("NFKC", heading + " " + text).casefold()
            documents.append(
                {
                    "url": page_url + (f"#{section['id']}" if section["id"] else ""),
                    "title": heading,
                    "headings": [title],
                    "text": text,
                    "terms": matcher.find(normal_text),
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
    (root / "search.html").write_text(simple_page("Search the book", SEARCH_FORM), encoding="utf-8")
    print(
        f"Built offline search index: {len(documents)} sections on {pages} pages "
        f"{sum(len(d.get('terms', [])) for d in documents)} key-term matches "
        f"({index_path.stat().st_size:,} bytes)."
    )


SEARCH_FORM = """<form class="search-form" id="search-form" role="search">
<label for="search-query" class="visually-hidden">Search terms</label>
<input id="search-query" name="q" type="search" placeholder="Disease, drug or mechanism" autocomplete="off" autofocus required>
<button type="submit">Search</button>
</form>
<p id="search-status" role="status" aria-live="polite">Getting search ready…</p>
<ol id="search-results" aria-label="Search results"></ol>
<script src="search.js" defer></script>"""


if __name__ == "__main__":
    main()
