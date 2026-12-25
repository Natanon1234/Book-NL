#!/usr/bin/env python3
"""Show smaller WebP copies of large raster figures on the web pages.

Only <img src> changes, and every raster figure gets its size written in so the
text does not move while figures load. The link around each figure still opens the untouched
original, so no detail is lost.
"""
from __future__ import annotations

import html
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

MAX_WIDTH = 1400
MIN_BYTES = 60_000
IMG = re.compile(r'(<img\b[^>]*?\bsrc=")([^"]+\.(?:png|jpe?g))(")', re.I | re.S)


def convert(job: tuple[str, str]) -> tuple[str, tuple[int, int] | None]:
    from PIL import Image  # only needed when there are figures to convert

    Image.MAX_IMAGE_PIXELS = None  # the figures are our own, not untrusted uploads

    source, target = Path(job[0]), Path(job[1])
    with Image.open(source) as image:
        image = image.convert("RGBA" if "A" in image.getbands() or "transparency" in image.info else "RGB")
        if image.width > MAX_WIDTH:
            image = image.resize((MAX_WIDTH, round(image.height * MAX_WIDTH / image.width)), Image.LANCZOS)
        target.parent.mkdir(parents=True, exist_ok=True)
        image.save(target, "WEBP", quality=84, method=4)
        size = image.size
    if target.stat().st_size >= source.stat().st_size:
        target.unlink()
        return job[0], None
    return job[0], size


def source_path(root: Path, page: Path, src: str) -> Path | None:
    """Resolve an image URL relative to its HTML page, confined to the site."""
    parsed = urlsplit(html.unescape(src.strip()))
    if parsed.scheme or parsed.netloc or not parsed.path:
        return None
    candidate = (page.parent / unquote(parsed.path)).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError:
        return None
    return candidate if candidate.is_file() else None


def relative_web_path(target: Path, page: Path) -> str:
    """Return a URL from an HTML page to a site-root WebP output."""
    relative = Path(os.path.relpath(target, page.parent)).as_posix()
    return quote(relative, safe="/-._~")


def main() -> None:
    root = Path(sys.argv[1]).resolve()
    pages = {page: page.read_text(encoding="utf-8") for page in root.rglob("*.html")}
    sources = {
        source
        for page, text in pages.items()
        for _, src, _ in IMG.findall(text)
        if (source := source_path(root, page, src)) is not None
    }
    if not sources:
        print("Web images: no raster figures to optimise.")
        return

    try:
        from PIL import Image
    except ImportError as error:
        raise SystemExit(
            "Pillow is required to optimise raster figures; install python3-pil."
        ) from error

    Image.MAX_IMAGE_PIXELS = None
    originals: dict[Path, tuple[int, int]] = {}
    wanted: dict[Path, Path] = {}
    for source in sorted(sources):
        with Image.open(source) as image:
            originals[source] = image.size
        if source.stat().st_size >= MIN_BYTES:
            relative = source.relative_to(root)
            wanted[source] = root / "web-images" / relative.with_suffix(".webp")

    jobs = [(str(source), str(target)) for source, target in wanted.items()]
    with ProcessPoolExecutor() as pool:
        sizes = dict(pool.map(convert, jobs, chunksize=4))

    replace: dict[Path, tuple[Path, tuple[int, int]]] = {}
    before = after = 0
    for source, target in wanted.items():
        size = sizes[str(source)]
        if size:
            replace[source] = (target, size)
            before += source.stat().st_size
            after += target.stat().st_size

    for page, text in pages.items():
        def swap(match: re.Match) -> str:
            src = match.group(2)
            source = source_path(root, page, src)
            if source is None:
                return match.group(0)
            if source in replace:
                target, (width, height) = replace[source]
                new_src = relative_web_path(target, page)
            else:
                width, height = originals[source]
                new_src = src
            return f'{match.group(1)}{new_src}" width="{width}" height="{height}"'

        updated = IMG.sub(swap, text)
        if updated != text:
            page.write_text(updated, encoding="utf-8")

    print(f"Web images: {len(replace)} figures, {before/1e6:.0f} MB -> {after/1e6:.0f} MB.")


if __name__ == "__main__":
    main()
