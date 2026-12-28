#!/usr/bin/env python3
"""Copy the standalone chapter PDFs into the site and link them from each page."""
from __future__ import annotations

import html
import re
import shutil
import subprocess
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


CHAPTER = re.compile(r"\\chapter\*?(?:\[([^\]]*)\])?\{((?:[^{}]|\{[^{}]*\})+)\}")
SUBFILE = re.compile(r"\\subfile\{([^{}]+)\}")


def read(source: Path) -> str:
    """The source without comments."""
    return re.sub(r"(?m)(?<!\\)%.*$", "", source.read_text(encoding="utf-8", errors="replace"))


def tidy(title: str) -> str:
    title = re.sub(r"\\protect\s*\\footnote\w*", "", title)
    return " ".join(title.replace("\\&", "&").replace("--", "–").split())


def chapters_of(source: Path) -> list[tuple[str, str | None]]:
    """(title, contents title) for every chapter in a file, in order."""
    return [(tidy(long), tidy(short) if short else None) for short, long in CHAPTER.findall(read(source))]


def chapter_sources(root: Path) -> list[Path]:
    """Files that hold whole chapters: not templates, volumes, or pieces of another chapter."""
    files = [p for p in [*root.glob("chapters/*.tex"), *root.glob("appendices/**/*.tex")]
             if not p.stem.endswith("template")]
    files = [p for p in files if chapters_of(p)]
    pieces = {(p.parent / Path(name.strip()).name).resolve()
              for p in files for name in SUBFILE.findall(read(p))}
    return sorted(p for p in files if p.resolve() not in pieces)


def built_pdf(source: Path, root: Path, package: Path) -> Path:
    """Where build_book.sh puts the standalone PDF of a source file."""
    relative = source.relative_to(root).with_suffix(".pdf")
    if relative.parts[0] == "chapters":
        return package / relative
    return package / "appendices" / "chapters" / Path(*relative.parts[1:])


def chapter_pages(pdf: Path) -> list[int]:
    """First page of each chapter, from the destinations hyperref writes."""
    listing = subprocess.run(["pdfinfo", "-dests", str(pdf)], check=True, capture_output=True, text=True).stdout
    return sorted({int(page) for page in re.findall(r'^\s*(\d+)\s.*"(?:chapter|appendix)\.\d+"', listing, re.M)})


def extract(pdf: Path, first: int, last: int | None, target: Path) -> None:
    pages = [f"-dFirstPage={first}"] + ([f"-dLastPage={last}"] if last else [])
    subprocess.run(["gs", "-q", "-dSAFER", "-dBATCH", "-dNOPAUSE", "-sDEVICE=pdfwrite", "-dPDFSETTINGS=/prepress",
                    "-dAutoRotatePages=/None", *pages, f"-sOutputFile={target}", str(pdf)], check=True)


def slug(title: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "-", title).strip("-") or "chapter"


def publish(package: Path, downloads: Path, root: Path = ROOT) -> list[tuple[str, str | None, str]]:
    """One PDF per chapter in downloads/; returns (title, contents title, file name)."""
    downloads.mkdir(parents=True, exist_ok=True)
    published: list[tuple[str, str | None, str]] = []
    missing: list[str] = []
    used: set[str] = set()
    for source in chapter_sources(root):
        chapters, pdf = chapters_of(source), built_pdf(source, root, package)
        if not pdf.is_file():
            missing.append(f"{source.relative_to(root)} (no PDF was built)")
            continue
        starts = chapter_pages(pdf) if len(chapters) > 1 else [1]
        if len(starts) != len(chapters):
            missing.append(f"{source.relative_to(root)} ({len(chapters)} chapters, {len(starts)} found in its PDF)")
            continue
        for index, (title, short) in enumerate(chapters):
            name = slug(title)
            while name.casefold() in used:
                name += "-" + slug(source.stem)
            used.add(name.casefold())
            target = downloads / f"{name}.pdf"
            if len(chapters) == 1:
                shutil.copy(pdf, target)
            else:
                extract(pdf, starts[index], starts[index + 1] - 1 if index + 1 < len(starts) else None, target)
            published.append((title, short, target.name))
    if missing:
        raise SystemExit("Chapters without a download:\n  " + "\n  ".join(missing))
    return published


def match_key(title: str) -> str:
    """Compare titles without numbers, LaTeX commands, case or punctuation."""
    title = re.sub(r"^\s*(?:[A-E]?\d+(?:\.\d+)*|[A-E])\s+", "", title)
    title = re.sub(r"\\[a-zA-Z]+\*?(?:\{[^{}]*\})?", " ", title)
    return re.sub(r"[^a-z0-9\u0e00-\u0e7f]+", "", title.casefold().replace("&", "and"))


def main() -> None:
    dist = Path(sys.argv[1])
    package, site = package_dir(dist), dist / "html"
    published = publish(package, site / "downloads")
    if not published:
        raise SystemExit(f"No chapter sources found under {ROOT}")
    links: dict[str, str] = {}
    rows = []
    for title, short, name in published:
        links[match_key(title)] = f"downloads/{name}"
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
    # A chapter whose page was not recognised is still listed on downloads.html.
    reached = {m for page in site.glob("*.html") if page.name != "downloads.html"
               for m in re.findall(r'class="chapter-pdf" href="downloads/([^"]+)"',
                                   page.read_text(encoding="utf-8", errors="replace"))}
    for title, _, name in published:
        if name not in reached:
            print(f"::warning::No web page link for the chapter “{title}”")
    if unmatched:
        print("Pages that are not chapters: " + ", ".join(sorted(unmatched)))
    print(f"Published {len(rows)} chapter PDFs; linked {linked} chapter pages.")


if __name__ == "__main__":
    main()
