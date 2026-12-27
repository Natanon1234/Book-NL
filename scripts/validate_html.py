#!/usr/bin/env python3
"""Validate generated Lwarp HTML pages, navigation, search, links, and assets."""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from build_search import EXCLUDED_PAGES

CSS_URL = re.compile(r"url\(\s*(['\"]?)(.*?)\1\s*\)", re.IGNORECASE)
CSS_IMPORT = re.compile(
    r"@import\s+(?:url\()?\s*(['\"])(.*?)\1\s*\)?",
    re.IGNORECASE,
)


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.refs: list[tuple[str, str, str]] = []
        self.text: list[str] = []
        self.tags: Counter[str] = Counter()
        self.anchors: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags[tag] += 1
        attributes = dict(attrs)

        for attr in ("id", "name"):
            value = attributes.get(attr)
            if value:
                self.anchors.add(value)

        for key in ("href", "src", "poster", "data", "data-src"):
            value = attributes.get(key)
            if value:
                self.refs.append((tag, key, value))

        srcset = attributes.get("srcset")
        if srcset:
            for candidate in srcset.split(","):
                candidate = candidate.strip()
                if candidate and not candidate.casefold().startswith("data:"):
                    self.refs.append((tag, "srcset", candidate.split()[0]))

    def handle_data(self, data: str) -> None:
        self.text.append(data)


def local_target(root: Path, source: Path, value: str) -> tuple[Path, str] | None:
    """Resolve local URL targets and reject traversal outside the published site."""
    try:
        parsed = urlsplit(value.strip())
    except ValueError as error:
        raise RuntimeError(
            f"Invalid URL {value!r} in {source.relative_to(root)}: {error}"
        ) from error

    if parsed.scheme or parsed.netloc:
        return None

    decoded_path = unquote(parsed.path)
    if not decoded_path:
        candidate = source
    elif decoded_path.startswith("/"):
        raise RuntimeError(
            f"Root-absolute local URL {value!r} is incompatible with the "
            "GitHub Pages project path /Book-NL/; use a relative URL."
        )
    else:
        candidate = source.parent / decoded_path

    resolved = candidate.resolve()
    try:
        resolved.relative_to(root.resolve())
    except ValueError as error:
        raise RuntimeError(
            f"Resource escapes the published site: {value!r} "
            f"(from {source.relative_to(root)})"
        ) from error

    if resolved.is_dir():
        resolved = resolved / "index.html"
    return resolved, unquote(parsed.fragment)


def main() -> int:
    argument_parser = argparse.ArgumentParser()
    argument_parser.add_argument("site", type=Path)
    args = argument_parser.parse_args()
    site = args.site.resolve()

    if not site.is_dir():
        raise RuntimeError(f"HTML site directory does not exist: {site}")

    pages = sorted(site.rglob("*.html"))
    if len(pages) < 2:
        raise RuntimeError(
            f"Expected a home page and chapter pages; found {len(pages)} HTML files."
        )

    required_html_pages = ("index.html", "search.html", "404.html", "downloads.html")
    absent_pages = [name for name in required_html_pages if not (site / name).is_file()]
    if absent_pages:
        raise RuntimeError(
            "Missing required site pages: " + ", ".join(absent_pages)
        )

    page_data: dict[Path, tuple[str, PageParser]] = {}
    combined_text: list[str] = []
    html_sources: list[str] = []
    counts: Counter[str] = Counter()
    image_refs = 0

    for page in pages:
        raw = page.read_text(encoding="utf-8", errors="replace")
        if re.search(r"</\s", raw):
            raise RuntimeError(f"Broken closing tag in {page.relative_to(site)}.")
        audit = PageParser()
        audit.feed(raw)
        page_data[page.resolve()] = (raw, audit)
        combined_text.extend(audit.text)
        html_sources.append(raw)
        counts.update(audit.tags)
        image_refs += audit.tags["img"]

        if audit.tags["title"] == 0:
            raise RuntimeError(f"HTML page has no <title>: {page.relative_to(site)}")
        if audit.tags["body"] == 0:
            raise RuntimeError(f"HTML page has no <body>: {page.relative_to(site)}")

    missing: list[str] = []
    broken_anchors: list[str] = []

    for page in pages:
        _, audit = page_data[page.resolve()]
        for tag, key, value in audit.refs:
            resolved = local_target(site, page, value)
            if resolved is None:
                continue
            target, fragment = resolved
            if not target.is_file():
                missing.append(
                    f"{page.relative_to(site)}: <{tag} {key}={value!r}>"
                )
                continue

            if fragment and target.suffix.casefold() in {".html", ".htm"}:
                target_data = page_data.get(target.resolve())
                if target_data and fragment not in target_data[1].anchors:
                    broken_anchors.append(
                        f"{page.relative_to(site)}: <{tag} {key}={value!r}> "
                        f"(missing #{fragment} in {target.relative_to(site)})"
                    )

    # Also audit local fonts, images, imports, and other CSS resources.
    css_refs = 0
    for stylesheet in sorted(site.rglob("*.css")):
        content = stylesheet.read_text(encoding="utf-8", errors="replace")
        css_urls = [match.group(2).strip() for match in CSS_URL.finditer(content)]
        css_urls.extend(match.group(2).strip() for match in CSS_IMPORT.finditer(content))

        for value in css_urls:
            if not value or value.startswith("#") or value.casefold().startswith("data:"):
                continue
            resolved = local_target(site, stylesheet, value)
            if resolved is None:
                continue
            css_refs += 1
            target, _ = resolved
            if not target.is_file():
                missing.append(
                    f"{stylesheet.relative_to(site)}: CSS url({value!r})"
                )

    if missing:
        sample = "\n".join(f"  - {item}" for item in missing[:50])
        raise RuntimeError(
            f"{len(missing)} broken local HTML/CSS resources:\n{sample}"
        )
    if broken_anchors:
        sample = "\n".join(f"  - {item}" for item in broken_anchors[:50])
        raise RuntimeError(
            f"{len(broken_anchors)} broken local HTML fragment links:\n{sample}"
        )

    root_special_pages = {"404.html", "search.html", "downloads.html", "index.html"}
    content_pages = [
        page for page in pages
        if page.relative_to(site).as_posix() not in root_special_pages
    ]
    for page in pages:
        raw, _ = page_data[page.resolve()]
        rel = page.relative_to(site)
        prefix = "../" * len(rel.parent.parts)
        if 'class="site-header"' not in raw or 'class="book-site-nav"' not in raw:
            raise RuntimeError(
                f"Consistent site header/navigation is missing from {rel.as_posix()}."
            )
        expected_links = (
            f'href="{prefix}index.html"',
            f'href="{prefix}search.html"',
            f'href="{prefix}Book-NL.pdf"',
            f'src="{prefix}site.js" defer',
        )
        if any(item not in raw for item in expected_links):
            raise RuntimeError(
                f"Home, search, PDF, or shared menu script is missing/correctly rooted on {rel.as_posix()}."
            )

    not_found_raw, _ = page_data[(site / "404.html").resolve()]
    if (
        'class="site-header"' not in not_found_raw
        or 'href="index.html"' not in not_found_raw
        or 'src="site.js" defer' not in not_found_raw
    ):
        raise RuntimeError("The 404 page must provide home navigation and the menu script.")

    search_raw, _ = page_data[(site / "search.html").resolve()]
    if (
        'class="site-header"' not in search_raw
        or 'href="index.html"' not in search_raw
        or 'src="site.js" defer' not in search_raw
    ):
        raise RuntimeError("The search page must provide home navigation and the menu script.")

    main_html_path = site / "main.html"
    if main_html_path.is_file():
        main_html_raw = main_html_path.read_text(encoding="utf-8", errors="replace")
        if 'class="title-block"' not in main_html_raw:
            raise RuntimeError("The HTML front matter is missing its typographic title block.")
    if any("book-cover-minimal-blue-medical-design.png" in raw for raw in html_sources):
        raise RuntimeError("The print cover image must not be included in the HTML edition.")

    required_files = (
        "index.html",
        "search.html",
        "search-index.json",
        "search.js",
        "site.js",
        "booknl.css",
        "Book-NL.pdf",
        "404.html",
        "downloads.html",
    )
    absent_files = [
        name for name in required_files
        if not (site / name).is_file() or (site / name).stat().st_size == 0
    ]
    if absent_files:
        raise RuntimeError(
            "Missing or empty required site files: " + ", ".join(absent_files)
        )

    search_html, search_page = page_data[(site / "search.html").resolve()]
    if (
        search_page.tags["form"] == 0
        or 'id="search-query"' not in search_html
        or 'role="search"' not in search_html
        or "search.js" not in search_html
    ):
        raise RuntimeError("Search page is missing its accessible form or client script.")

    try:
        search_docs = json.loads(
            (site / "search-index.json").read_text(encoding="utf-8")
        )
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Search index is not valid JSON: {error}") from error

    if not isinstance(search_docs, list) or len(search_docs) < 2:
        raise RuntimeError(
            "Search index must contain at least two content-page entries."
        )

    indexed_urls: list[str] = []
    for document in search_docs:
        # A heading followed directly by a subheading has no text of its own.
        if (
            not isinstance(document, dict)
            or not isinstance(document.get("text"), str)
            or not all(
                isinstance(document.get(field), str) and document[field].strip()
                for field in ("url", "title")
            )
        ):
            raise RuntimeError(
                "Search index contains an entry missing a url, title, or text field."
            )
        headings = document.get("headings")
        terms = document.get("terms")
        if not isinstance(headings, list) or any(
            not isinstance(value, str) or not value.strip() for value in headings
        ):
            raise RuntimeError(
                f"Search index has invalid headings for {document['url']}."
            )
        if not isinstance(terms, list) or any(
            not isinstance(value, str) or not value.strip() for value in terms
        ):
            raise RuntimeError(
                f"Search index has invalid curated key terms for {document['url']}."
            )
        if len({term.casefold() for term in terms}) != len(terms):
            raise RuntimeError(
                f"Search index repeats a key term for {document['url']}."
            )
        indexed_urls.append(document["url"])
        resolved = local_target(site, site / "search-index.json", document["url"])
        if resolved is None:
            raise RuntimeError(
                f"Search index contains a non-local page URL: {document['url']}"
            )
        target, fragment = resolved
        if not target.is_file() or target.suffix.casefold() not in {".html", ".htm"}:
            raise RuntimeError(
                f"Search index points to a missing or non-HTML page: {document['url']}"
            )
        if fragment:
            target_data = page_data.get(target.resolve())
            if target_data is None or fragment not in target_data[1].anchors:
                raise RuntimeError(
                    f"Search index points to a missing fragment: {document['url']}"
                )

    duplicates = sorted(
        url for url, count in Counter(indexed_urls).items() if count > 1
    )
    if duplicates:
        raise RuntimeError(
            "Search index contains duplicate page entries: " + ", ".join(duplicates)
        )

    expected_index = {
        page.relative_to(site).as_posix()
        for page in content_pages
        if page.relative_to(site).as_posix() not in EXCLUDED_PAGES
    }
    missing_index = sorted(expected_index - {url.partition("#")[0] for url in indexed_urls})
    if missing_index:
        raise RuntimeError(
            "Search index omits generated content pages: "
            + ", ".join(missing_index[:30])
        )
    if any(url in {"main.html", "main_html.html"} for url in indexed_urls):
        raise RuntimeError(
            "Search index contains duplicate Lwarp master-page aliases."
        )

    text = " ".join(combined_text)
    lowered = text.casefold()
    if re.search(r"(?<![A-Za-z\\])oindent(?![A-Za-z])", text, re.IGNORECASE):
        raise RuntimeError(
            "Stray 'oindent' text found in generated HTML; check the source for a missing noindent command backslash."
        )
    if re.search(r"\[\s*todo\s*\]", text, re.IGNORECASE):
        raise RuntimeError("Unresolved [todo] placeholder found in generated HTML; replace it with content or an editorial query.")
    required_text = {
        "book title": "comprehensive content guide",
        "preface": "preface",
        "main chapter": "general principles of medicine",
        "clinical callout": "clinical correlation",
        "exam callout": "test correlation",
        "theorem/custom math example": "concentration",
    }
    absent_text = [
        label for label, needle in required_text.items() if needle not in lowered
    ]
    if absent_text:
        raise RuntimeError(
            "Missing expected book/custom-function content: " + ", ".join(absent_text)
        )

    all_html_lower = "\n".join(html_sources).casefold()
    for callout in (
        'class="booknl-callout booknl-callout-clinical"',
        'class="booknl-callout booknl-callout-exam"',
        'class="booknl-callout booknl-callout-note"',
        'class="booknl-marginnote"',
        'class="booknl-marginnote booknl-marginlisting"',
    ):
        if callout not in all_html_lower:
            raise RuntimeError(f"Missing semantic HTML callout markup: {callout}")
    if image_refs == 0:
        raise RuntimeError("No raster or SVG <img> elements were found in the HTML pages.")
    svg_files = list(site.rglob("*.svg"))
    if not svg_files:
        raise RuntimeError(
            "No generated SVGs were found; TikZ/Lwarp image conversion may have failed."
        )
    empty_svg_files = [
        path.relative_to(site).as_posix()
        for path in svg_files
        if path.stat().st_size == 0
    ]
    if empty_svg_files:
        raise RuntimeError(
            "Generated SVG files are empty (Lwarp image conversion may still be "
            "running): " + ", ".join(empty_svg_files[:30])
        )
    if (
        "mathjax" not in all_html_lower
        and "math/tex" not in all_html_lower
        and "\\(" not in text
    ):
        raise RuntimeError("No MathJax or TeX math markup was found in the generated HTML.")

    thai_count = sum(1 for char in text if "\u0e00" <= char <= "\u0e7f")
    if thai_count == 0:
        raise RuntimeError("No Thai Unicode text survived the HTML conversion.")

    print(
        f"HTML validation passed: {len(pages)} pages, {image_refs} image elements, "
        f"{len(svg_files)} SVG(s), {counts['local_media_resources']} local media "
        f"resources, {css_refs} local CSS resources, {len(indexed_urls)} indexed sections, "
        f"{thai_count} Thai characters, {counts['a']} links; all local paths and "
        "HTML fragments resolve."
    )
    print(
        "Validated expected book text/custom callouts, MathJax, Thai text, graphics, "
        "navigation, PDF, and offline search."
    )
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        raise SystemExit(f"HTML validation failed: {error}")
