#!/usr/bin/env python3
"""Show smaller WebP copies of large raster figures on the web pages.

Only <img src> changes, and every raster figure gets its size written in so the
text does not move while figures load. The link around each figure still opens the untouched
original, so no detail is lost.
"""
from __future__ import annotations

import html
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from urllib.parse import unquote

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


def main() -> None:
    root = Path(sys.argv[1])
    pages = {page: page.read_text(encoding="utf-8") for page in root.glob("*.html")}
    raster_sources = {
        src
        for text in pages.values()
        for _, src, _ in IMG.findall(text)
        if (root / unquote(html.unescape(src))).is_file()
    }
    if not raster_sources:
        print("Web images: no raster figures to optimise.")
        return

    try:
        from PIL import Image
    except ImportError as error:
        raise SystemExit(
            "Pillow is required to optimise raster figures; install python3-pil."
        ) from error

    Image.MAX_IMAGE_PIXELS = None
    wanted: dict[str, str] = {}
    originals: dict[str, tuple[int, int]] = {}
    for text in pages.values():
        for _, src, _ in IMG.findall(text):
            path = root / unquote(html.unescape(src))
            if path.is_file() and src not in originals:
                with Image.open(path) as image:
                    originals[src] = image.size
            if path.is_file() and path.stat().st_size >= MIN_BYTES:
                wanted[src] = "web-images/" + re.sub(r"[^A-Za-z0-9-]+", "-", Path(unquote(src)).with_suffix("").as_posix()) + ".webp"
    jobs = [(str(root / unquote(html.unescape(src))), str(root / new)) for src, new in wanted.items()]
    with ProcessPoolExecutor() as pool:
        sizes = dict(pool.map(convert, jobs, chunksize=4))
    before = after = 0
    replace: dict[str, tuple[str, tuple[int, int]]] = {}
    for src, new in wanted.items():
        original = root / unquote(html.unescape(src))
        size = sizes[str(original)]
        if size:
            replace[src] = (new, size)
            before += original.stat().st_size
            after += (root / new).stat().st_size
    for page, text in pages.items():
        def swap(match: re.Match) -> str:
            src = match.group(2)
            if src not in originals:
                return match.group(0)
            new, (width, height) = replace.get(src, (src, originals[src]))
            return f'{match.group(1)}{new}" width="{width}" height="{height}"'
        updated = IMG.sub(swap, text)
        if updated != text:
            page.write_text(updated, encoding="utf-8")
    print(f"Web images: {len(replace)} figures, {before/1e6:.0f} MB -> {after/1e6:.0f} MB.")


if __name__ == "__main__":
    main()
