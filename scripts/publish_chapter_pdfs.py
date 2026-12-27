#!/usr/bin/env python3
"""Copy the standalone chapter PDFs into the site and link them from each page."""
from __future__ import annotations

import html
import re
import shutil
import sys
from pathlib import Path

from inject_site_nav import BOOK, simple_page

ROOT = Path(__file__).resolve().parent.parent


def package_dir(dist: Path) -> Path:
    published = dist / "package"
    if published.is_dir():
        return published
    build = dist.parent / "build" / "package"
    if build.is_dir():
        return build
    return published


def title_of(source: Path) -> str:
    text = re.sub(r"(?m)(?<!\\)%.*$", "", source.read_text(encoding="utf-8", errors="replace"))
    found = re.search(r"\\chapter\*?(?:\[[^\]]*\])?\{((?:[^{}]|\{[^{}]*\})+)\}", text)
    title = found.group(1) if found else source.stem.replace("-", " ").title()
    return " ".join(title.replace("\\&", "&").replace("--", "–").split())


def short_title_of(source: Path) -> str | None:
    """The web page is named after the contents title: \\chapter[short]{long}."""
    text = re.sub(r"(?m)(?<!\\)%.*$", "", source.read_text(encoding="utf-8", errors="replace"))
    found = re.search(r"\\chapter\[([^\]]+)\]", text)
    return " ".join(found.group(1).replace("\\&", "&").replace("--", "–").split()) if found else None


def match_key(title: str) -> str:
    """Compare titles without numbers, LaTeX commands, case or punctuation."""
    title = re.sub(r"^\s*(?:[A-E]?\d+(?:\.\d+)*|[A-E])\s+", "", title)
    title = re.sub(r"\\[a-zA-Z]+\*?(?:\{[^{}]*\})?", " ", title)
    return re.sub(r"[^a-z0-9\u0e00-\u0e7f]+", "", title.casefold().replace("&", "and"))


def main() -> None:
    dist = Path(sys.argv[1])
    package, site = package_dir(dist), dist / "html"
    pdfs = sorted(p for p in package.rglob("*.pdf") if "volumes" not in p.parts)
    if not pdfs:
        raise SystemExit(f"No chapter PDFs found under {package}")
    links: dict[str, str] = {}
    rows = []
    for pdf in pdfs:
        relative = pdf.relative_to(package)
        if relative.parts[0] == "chapters":
            source = ROOT / "chapters" / (pdf.stem + ".tex")
        else:
            source = ROOT / "appendices" / Path(*relative.parts[2:]).with_suffix(".tex")
        name = re.sub(r"[^A-Za-z0-9.]+", "-", pdf.name)
        (site / "downloads").mkdir(exist_ok=True)
        shutil.copy(pdf, site / "downloads" / name)
        title = title_of(source)
        links[match_key(title)] = f"downloads/{name}"
        short = short_title_of(source)
        if short:
            links.setdefault(match_key(short), f"downloads/{name}")
        rows.append(f'<li><a href="downloads/{name}" download>{html.escape(title)}</a></li>')
    (site / "downloads.html").write_text(
        simple_page("Chapter PDFs", f'<ul class="downloads">{"".join(rows)}</ul>'), encoding="utf-8")
    linked = 0
    unmatched = []
    for page in site.glob("*.html"):
        text = page.read_text(encoding="utf-8", errors="replace")
        title = re.search(rf"<title>(.*?) — {re.escape(BOOK)}</title>", text, re.S)
        if not title:
            continue
        key = match_key(html.unescape(title.group(1)))
        if key in links and 'class="chapter-pdf"' not in text:
            anchor = f' <a class="chapter-pdf" href="{links[key]}" download>Download this chapter (PDF)</a></h1>'
            text, n = re.subn(r"</h1>", anchor, text, count=1)
            linked += n
            page.write_text(text, encoding="utf-8")
        elif key not in links:
            unmatched.append(page.name)
    if unmatched:
        print("Pages without their own chapter PDF: " + ", ".join(sorted(unmatched)))
    print(f"Published {len(rows)} chapter PDFs; linked {linked} chapter pages.")


if __name__ == "__main__":
    main()
