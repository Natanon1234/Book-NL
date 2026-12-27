#!/usr/bin/env python3
"""Deep, reproducible checks for complete-book and standalone PDF deliverables."""
from __future__ import annotations

import argparse
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path


def run(command: list[str]) -> str:
    result = subprocess.run(
        command,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return result.stdout


def parse_pdfinfo(output: str) -> dict[str, object]:
    fields: dict[str, str] = {}
    for line in output.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            fields[key.strip().casefold()] = value.strip()
    pages_match = re.fullmatch(r"\d+", fields.get("pages", ""))
    if not pages_match or int(fields["pages"]) < 1:
        raise RuntimeError("pdfinfo did not report a positive page count")
    size_match = re.match(
        r"([0-9]+(?:\.[0-9]+)?)\s+x\s+([0-9]+(?:\.[0-9]+)?)\s+pts",
        fields.get("page size", ""),
        re.I,
    )
    if not size_match:
        raise RuntimeError("pdfinfo did not report a valid default page size")
    width, height = (float(size_match.group(1)), float(size_match.group(2)))
    if not (72 <= width <= 5000 and 72 <= height <= 5000):
        raise RuntimeError(f"implausible PDF page dimensions: {width:g} x {height:g} pt")
    if fields.get("encrypted", "").casefold().startswith("yes"):
        raise RuntimeError("PDF is encrypted and may not be readable by students")
    if not fields.get("pdf version"):
        raise RuntimeError("pdfinfo did not report a PDF version")
    return {"pages": int(fields["pages"]), "width": width, "height": height, "fields": fields}


def unembedded_fonts(output: str) -> list[str]:
    lines = output.splitlines()
    header_index = next(
        (i for i, line in enumerate(lines) if re.search(r"\bname\b", line) and re.search(r"\bemb\b", line)),
        None,
    )
    if header_index is None:
        raise RuntimeError("pdffonts output is missing its font table header")
    header = lines[header_index]
    type_start = header.casefold().index("type")
    emb_start = header.casefold().index("emb")
    sub_start = header.casefold().find("sub", emb_start + 3)
    if sub_start < 0 or not (type_start < emb_start < sub_start):
        raise RuntimeError("pdffonts output is missing its font or embedded-font columns")
    found: list[str] = []
    not_embedded: list[str] = []
    for line in lines[header_index + 1:]:
        if not line.strip() or set(line.strip()) <= {"-"}:
            continue
        status = line[emb_start:sub_start].strip().casefold()
        if status not in {"yes", "no"}:
            continue
        name = line[:type_start].strip() or "(unnamed font)"
        found.append(name)
        if status != "yes":
            not_embedded.append(name)
    if not found:
        raise RuntimeError("PDF contains no embedded text fonts")
    return not_embedded


def text_metrics(text: str, page_count: int) -> dict[str, int]:
    if "\ufffd" in text or "\x00" in text:
        raise RuntimeError("extracted PDF text contains replacement or NUL characters")
    chunks = text.split("\f")
    if chunks and not chunks[-1].strip():
        chunks.pop()
    if len(chunks) != page_count:
        raise RuntimeError(
            f"pdftotext returned {len(chunks)} page block(s), but pdfinfo reports {page_count}"
        )
    nonempty = sum(len(re.sub(r"\s+", "", page)) >= 8 for page in chunks)
    minimum_nonempty = max(1, math.ceil(page_count * 0.80))
    if nonempty < minimum_nonempty:
        raise RuntimeError(
            f"only {nonempty}/{page_count} pages contain extractable text "
            f"(minimum {minimum_nonempty}); check for blank or image-only pages"
        )
    characters = len(re.sub(r"\s+", "", text))
    # A new chapter may still be only a heading, so the minimum depends on length alone.
    if characters < page_count * 15:
        raise RuntimeError(
            f"PDF has suspiciously little extractable text ({characters} characters for {page_count} pages)"
        )
    return {"pages": page_count, "text_pages": nonempty, "characters": characters}


def render_samples(pdf: Path, page_count: int) -> int:
    from PIL import Image

    samples = sorted({1, max(1, (page_count + 1) // 2), page_count})
    with tempfile.TemporaryDirectory(prefix="booknl-pdf-samples-") as temporary:
        folder = Path(temporary)
        for number in samples:
            prefix = folder / f"page-{number}"
            run([
                "pdftoppm", "-f", str(number), "-l", str(number),
                "-singlefile", "-png", "-scale-to", "1200",
                str(pdf), str(prefix),
            ])
            rendered = prefix.with_suffix(".png")
            if not rendered.is_file() or rendered.stat().st_size < 100:
                raise RuntimeError(f"page {number} did not produce a usable raster image")
            try:
                with Image.open(rendered) as image:
                    image.verify()
                with Image.open(rendered) as image:
                    image.load()
                    if image.width < 100 or image.height < 100:
                        raise RuntimeError(f"page {number} raster dimensions are too small")
            except Exception as error:
                raise RuntimeError(f"page {number} raster is corrupt: {error}") from error
    return len(samples)


def validate_pdf(pdf: Path) -> dict[str, object]:
    if not pdf.is_file() or pdf.stat().st_size < 100:
        raise RuntimeError(f"PDF is missing or implausibly small: {pdf}")
    with pdf.open("rb") as stream:
        if stream.read(5) != b"%PDF-":
            raise RuntimeError(f"invalid PDF signature: {pdf}")
    info = parse_pdfinfo(run(["pdfinfo", str(pdf)]))
    fonts = unembedded_fonts(run(["pdffonts", str(pdf)]))
    if fonts:
        raise RuntimeError("PDF has non-embedded fonts: " + ", ".join(fonts[:20]))
    extracted = run(["pdftotext", "-layout", "-enc", "UTF-8", str(pdf), "-"])
    metrics = text_metrics(extracted, int(info["pages"]))
    samples = render_samples(pdf, int(info["pages"]))
    return {
        "file": str(pdf),
        "bytes": pdf.stat().st_size,
        "pages": info["pages"],
        "embedded_fonts": "yes",
        "text_pages": metrics["text_pages"],
        "text_characters": metrics["characters"],
        "raster_samples_verified": samples,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("pdfs", nargs="+", type=Path)
    args = parser.parse_args()
    failures: list[str] = []
    validated = 0
    for pdf in args.pdfs:
        try:
            report = validate_pdf(pdf)
            validated += 1
            print(
                f"PDF passed: {report['file']} — {report['pages']} pages, "
                f"{report['text_pages']} text pages, {report['embedded_fonts']} embedded fonts, "
                f"{report['raster_samples_verified']} raster samples."
            )
        except Exception as error:
            failures.append(f"{pdf}: {error}")
    if failures:
        print("PDF artifact validation failed:", file=sys.stderr)
        for failure in failures:
            print(f"  - {failure}", file=sys.stderr)
        return 1
    print(f"PDF artifact validation passed for all {validated} PDF(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
