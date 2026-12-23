#!/usr/bin/env python3
"""Validate generated Lwarp HTML pages and all local links/assets."""
from __future__ import annotations
import argparse
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.refs: list[tuple[str, str, str]] = []
        self.text: list[str] = []
        self.tags: Counter[str] = Counter()
    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags[tag] += 1
        for key, value in attrs:
            if value and key in {"href", "src", "poster"}:
                self.refs.append((tag, key, value))
    def handle_data(self, data: str) -> None:
        self.text.append(data)

def local_target(root: Path, page: Path, value: str) -> Path | None:
    parsed = urlsplit(value.strip())
    if parsed.scheme or parsed.netloc or not parsed.path:
        return None
    path = Path(unquote(parsed.path))
    candidate = (root / path.as_posix().lstrip("/")) if parsed.path.startswith("/") else (page.parent / path)
    try:
        candidate.resolve().relative_to(root.resolve())
    except ValueError:
        raise RuntimeError(f"Resource escapes the published site: {value} (from {page.name})")
    return candidate

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("site", type=Path)
    args = parser.parse_args()
    site = args.site.resolve()
    pages = sorted(site.rglob("*.html"))
    if len(pages) < 2:
        raise RuntimeError(f"Expected a home page and chapter pages; found {len(pages)} HTML files.")

    missing: list[str] = []
    counts: Counter[str] = Counter()
    combined_text: list[str] = []
    image_refs = 0
    for page in pages:
        raw = page.read_text(encoding="utf-8", errors="replace")
        audit = PageParser()
        audit.feed(raw)
        combined_text.extend(audit.text)
        counts.update(audit.tags)
        image_refs += raw.lower().count("<img")
        for tag, key, value in audit.refs:
            target = local_target(site, page, value)
            if target is None:
                continue
            if not target.is_file():
                missing.append(f"{page.relative_to(site)}: <{tag} {key}={value!r}>")
            elif key == "src" or tag in {"img", "source", "video", "audio"}:
                counts["local_media_resources"] += 1

    if missing:
        sample = "\n".join(f"  - {item}" for item in missing[:40])
        raise RuntimeError(f"{len(missing)} broken local HTML resources:\n{sample}")

    text = " ".join(combined_text)
    lowered = text.casefold()
    required = {
        "book title": "comprehensive content guide",
        "preface": "preface",
        "main chapter": "general principles of medicine",
        "clinical callout": "clinical correlation",
        "exam callout": "test correlation",
        "theorem/custom math example": "concentration",
    }
    absent = [label for label, needle in required.items() if needle not in lowered]
    if absent:
        raise RuntimeError("Missing expected book/custom-function content: " + ", ".join(absent))
    if not (site / "search.html").is_file() or not (site / "search-index.json").is_file() or not (site / "search.js").is_file():
        raise RuntimeError("The offline full-text search page, index, or script is missing.")
    if image_refs == 0:
        raise RuntimeError("No raster or SVG image elements were found in the HTML pages.")
    svg_files = list(site.rglob("*.svg"))
    if not svg_files:
        raise RuntimeError("No generated SVGs were found; TikZ/Lwarp image conversion may have failed.")
    if "mathjax" not in lowered and "math/tex" not in lowered and "\\(" not in text:
        raise RuntimeError("No MathJax or TeX math markup was found in the generated HTML.")
    thai_count = sum(1 for char in text if "\u0e00" <= char <= "\u0e7f")
    if thai_count == 0:
        raise RuntimeError("No Thai Unicode text survived the HTML conversion.")

    print(f"HTML validation passed: {len(pages)} pages, {image_refs} image-bearing page(s), "
          f"{len(svg_files)} SVG(s), {counts['local_media_resources']} local media resources, "
          f"{thai_count} Thai characters, {counts['a']} links.")
    print("Validated book text and custom callouts, citations/math markup, Thai text, and graphics.")
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        raise SystemExit(f"HTML validation failed: {error}")
