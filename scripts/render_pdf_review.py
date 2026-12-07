#!/usr/bin/env python3
"""Render every page in a PDF set and create contact sheets for visual review."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

COLUMNS = 3
ROWS = 4
PAGES_PER_SHEET = COLUMNS * ROWS
CARD_WIDTH = 300
CARD_HEIGHT = 414
THUMBNAIL_SIZE = (276, 378)
RENDER_SCALE = 720


def command_output(command: list[str]) -> str:
    result = subprocess.run(
        command, check=True, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, text=True
    )
    return result.stdout


def page_count(pdf: Path) -> int:
    info = command_output(["pdfinfo", str(pdf)])
    match = re.search(r"^Pages:\s+(\d+)\s*$", info, re.MULTILINE)
    if not match or int(match.group(1)) < 1:
        raise RuntimeError(f"Could not read a valid page count: {pdf}")
    return int(match.group(1))


def validate_and_render_pages(pdf: Path, start: int, end: int, folder: Path) -> list[Path]:
    prefix = folder / "page"
    command_output([
        "pdftoppm", "-f", str(start), "-l", str(end),
        "-jpeg", "-jpegopt", "quality=58,optimize=y",
        "-scale-to", str(RENDER_SCALE), str(pdf), str(prefix)
    ])
    images = sorted(
        folder.glob("page-*.jpg"),
        key=lambda path: int(re.search(r"-(\d+)\.jpg$", path.name).group(1))
    )
    expected = end - start + 1
    if len(images) != expected:
        raise RuntimeError(f"Rendered {len(images)} of {expected} pages ({start}-{end}): {pdf}")

    for number, image_path in zip(range(start, end + 1), images):
        if image_path.stat().st_size == 0:
            raise RuntimeError(f"Page {number} rendered an empty image: {pdf}")
        try:
            with Image.open(image_path) as image:
                image.verify()
            with Image.open(image_path) as image:
                image.load()
                if image.width < 10 or image.height < 10:
                    raise RuntimeError(f"Page {number} has invalid image dimensions: {pdf}")
        except Exception as error:
            raise RuntimeError(f"Page {number} did not decode correctly in {pdf}: {error}") from error
    return images


def safe_name(pdf: Path) -> str:
    stem = re.sub(r"[^A-Za-z0-9._-]+", "-", pdf.stem).strip("-._") or "document"
    digest = hashlib.sha1(str(pdf).encode("utf-8")).hexdigest()[:8]
    return f"{stem[:60]}-{digest}"


def contact_sheet(images: list[Path], first_page: int, label: str, destination: Path) -> None:
    canvas = Image.new("RGB", (COLUMNS * CARD_WIDTH, 38 + ROWS * CARD_HEIGHT), "white")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default()
    draw.text((8, 9), label[:120], fill="black", font=font)

    for offset, image_path in enumerate(images):
        number = first_page + offset
        column, row = offset % COLUMNS, offset // COLUMNS
        left, top = column * CARD_WIDTH, 38 + row * CARD_HEIGHT
        with Image.open(image_path) as image:
            thumbnail = image.convert("RGB")
            thumbnail.thumbnail(THUMBNAIL_SIZE, Image.Resampling.LANCZOS)
        x = left + (CARD_WIDTH - thumbnail.width) // 2
        y = top + 5 + (THUMBNAIL_SIZE[1] - thumbnail.height) // 2
        canvas.paste(thumbnail, (x, y))
        draw.text((left + 8, top + CARD_HEIGHT - 22), f"Page {number}", fill="black", font=font)

    destination.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(destination, format="JPEG", quality=68, optimize=True)


def render_pdf(pdf: Path, output: Path) -> dict:
    if not pdf.is_file() or pdf.stat().st_size == 0:
        raise RuntimeError(f"Missing or empty PDF: {pdf}")
    pages = page_count(pdf)
    label = str(pdf)
    sheets = []

    with tempfile.TemporaryDirectory(prefix="booknl-render-") as temporary:
        temp_root = Path(temporary)
        for start in range(1, pages + 1, PAGES_PER_SHEET):
            end = min(start + PAGES_PER_SHEET - 1, pages)
            folder = temp_root / f"pages-{start:05d}"
            folder.mkdir(parents=True)
            images = validate_and_render_pages(pdf, start, end, folder)
            name = f"{safe_name(pdf)}-pages-{start:05d}-{end:05d}.jpg"
            target = output / "contact-sheets" / name
            contact_sheet(images, start, label, target)
            sheets.append(str(target.relative_to(output)))

    return {
        "pdf": label,
        "bytes": pdf.stat().st_size,
        "pages": pages,
        "pages_rendered_and_verified": pages,
        "contact_sheets": sheets,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Render and validate every page of every supplied PDF."
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("pdfs", nargs="+", type=Path)
    args = parser.parse_args()

    pdfs = sorted({item.resolve() for item in args.pdfs}, key=lambda item: str(item).lower())
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    documents, failures = [], []

    for index, pdf in enumerate(pdfs, start=1):
        print(f"[{index}/{len(pdfs)}] Rendering {pdf}", flush=True)
        try:
            documents.append(render_pdf(pdf, output))
        except Exception as error:
            failures.append({"pdf": str(pdf), "error": str(error)})
            print(f"ERROR: {pdf}: {error}", file=sys.stderr, flush=True)

    total_pages = sum(item["pages"] for item in documents)
    rendered_pages = sum(item["pages_rendered_and_verified"] for item in documents)
    sheet_count = sum(len(item["contact_sheets"]) for item in documents)
    report = {
        "status": "passed" if not failures and len(documents) == len(pdfs) else "failed",
        "pdf_count": len(pdfs),
        "pdfs_validated": len(documents),
        "total_pages": total_pages,
        "pages_rendered_and_verified": rendered_pages,
        "contact_sheet_count": sheet_count,
        "failures": failures,
        "documents": documents,
    }
    (output / "render-report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    lines = [
        "# PDF render review",
        "",
        f"**Status:** {report['status'].upper()}",
        f"**PDFs validated:** {len(documents)} / {len(pdfs)}",
        f"**Pages rendered and image-verified:** {rendered_pages} / {total_pages}",
        f"**Contact sheets:** {sheet_count}",
        "",
        "Every page was rasterized, decoded, and checked for non-empty output and valid image dimensions.",
        "Contact sheets contain sequential page previews for visual inspection.",
        "",
        "## Documents",
        "",
        "| PDF | Pages rendered | Contact sheets |",
        "| --- | ---: | ---: |",
    ]
    for item in documents:
        links = ", ".join(
            f"[{Path(sheet).name}]({sheet})" for sheet in item["contact_sheets"]
        )
        lines.append(f"| {item['pdf']} | {item['pages_rendered_and_verified']} | {links} |")
    if failures:
        lines.extend(["", "## Failures", ""])
        lines.extend(f"- {item['pdf']}: {item['error']}" for item in failures)
    (output / "render-report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(
        f"Render validation: {report['status']} — {len(documents)}/{len(pdfs)} PDFs, "
        f"{rendered_pages} pages, {sheet_count} contact sheets.",
        flush=True,
    )
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
