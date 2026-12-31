#!/usr/bin/env python3
"""Additional semantic and accessibility checks for the generated HTML edition.

This validator is deliberately additive: validate_html.py remains the existing
structural/link/search-index gate. This pass checks document semantics that a
permissive HTML parser and a successful link check cannot guarantee.
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

from validate_html import local_target



LOCAL_REFERENCE_ATTRIBUTES = (
    "href", "src", "poster", "data", "data-src", "action",
    "formaction", "cite", "background", "longdesc", "xlink:href",
)
ARIA_IDREF_ATTRIBUTES = ("aria-labelledby", "aria-describedby")
SAFE_SCHEMES = {"", "http", "https", "mailto", "tel"}
class SemanticParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: Counter[str] = Counter()
        self.html_attrs: dict[str, str | None] = {}
        self.ids: list[str] = []
        self.label_for: set[str] = set()
        self.references: list[tuple[str, str, str]] = []
        self.images: list[dict[str, str | None]] = []
        self.inputs: list[dict[str, str | None]] = []
        self.title_parts: list[str] = []
        self.in_title = False
        self.charset_ok = False
        self.links: list[dict[str, str]] = []
        self.active_links: list[dict[str, str]] = []
        self.issues: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._start(tag, attrs)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._start(tag, attrs)
        self.handle_endtag(tag)

    def _start(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags[tag] += 1
        values = dict(attrs)
        if tag == "html":
            self.html_attrs = values
        if tag == "title":
            self.in_title = True
        if tag == "meta":
            charset = values.get("charset")
            content = values.get("content") or ""
            content_type = values.get("http-equiv", "").casefold() == "content-type"
            self.charset_ok |= bool(charset and charset.casefold() == "utf-8")
            self.charset_ok |= bool(content_type and re.search(r"charset\s*=\s*utf-8", content, re.I))
        identifier = values.get("id")
        if identifier:
            self.ids.append(identifier)
        label_for = values.get("for")
        if tag == "label" and label_for:
            self.label_for.add(label_for)
        for attr in ARIA_IDREF_ATTRIBUTES:
            value = values.get(attr)
            if value:
                self.references.extend((attr, token, tag) for token in value.split())
        for attr in LOCAL_REFERENCE_ATTRIBUTES:
            value = values.get(attr)
            if value is not None:
                self.references.append((attr, value, tag))
        srcset = values.get("srcset")
        if srcset:
            for candidate in srcset.split(","):
                candidate = candidate.strip()
                if candidate and not candidate.casefold().startswith("data:"):
                    self.references.append(("srcset", candidate.split()[0], tag))
        if tag == "img":
            self.images.append(values)
        if tag == "input":
            self.inputs.append(values)
        if tag == "a" and values.get("href") is not None:
            link = {
                "href": values.get("href") or "",
                "label": values.get("aria-label") or values.get("title") or "",
                "target": values.get("target") or "",
                "rel": values.get("rel") or "",
            }
            self.links.append(link)
            self.active_links.append(link)
        if tag == "img" and self.active_links and values.get("alt"):
            self.active_links[-1]["label"] += " " + values["alt"]
        for attribute in values:
            if re.fullmatch(r"on[a-z]+", attribute, re.I):
                self.issues.append(f"inline event handler {attribute!r} is not allowed")

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        if self.active_links:
            self.active_links[-1]["label"] += " " + data

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False
        if tag == "a" and self.active_links:
            # Links cannot be nested in valid HTML; finish the most recent link.
            self.active_links[-1]["label"] = " ".join(self.active_links[-1]["label"].split())
            self.active_links.pop()



def validate_image_file(path: Path) -> None:
    """Decode a local published image instead of trusting its extension or existence."""
    if not path.is_file() or path.stat().st_size == 0:
        raise RuntimeError("image is missing or empty")
    suffix = path.suffix.casefold()
    if suffix == ".svg":
        try:
            root = ET.parse(path).getroot()
        except (ET.ParseError, OSError) as error:
            raise RuntimeError(f"SVG is not well-formed XML: {error}") from error
        if root.tag.split("}")[-1].casefold() != "svg":
            raise RuntimeError("SVG file does not have an <svg> root element")
        has_size = bool(root.get("viewBox")) or bool(root.get("width") and root.get("height"))
        if not has_size:
            raise RuntimeError("SVG has no viewBox or explicit width and height")
        if len(root) == 0:
            raise RuntimeError("SVG contains no drawable or definition elements")
        return
    if suffix not in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tif", ".tiff", ".ico"}:
        raise RuntimeError(f"unsupported raster image extension {suffix!r}")
    try:
        from PIL import Image
    except ImportError as error:
        raise RuntimeError("Pillow is required to decode published raster images") from error
    try:
        with Image.open(path) as image:
            image.verify()
        with Image.open(path) as image:
            image.load()
            if image.width < 1 or image.height < 1:
                raise RuntimeError("image has invalid dimensions")
            if image.format not in {"PNG", "JPEG", "GIF", "WEBP", "BMP", "TIFF", "ICO"}:
                raise RuntimeError(f"unexpected raster format {image.format!r}")
    except Exception as error:
        raise RuntimeError(f"raster image cannot be decoded: {error}") from error


def audit_page(path: Path, root: Path) -> list[str]:
    relative = path.relative_to(root).as_posix()
    failures: list[str] = []
    try:
        raw = path.read_bytes().decode("utf-8")
    except UnicodeDecodeError as error:
        return [f"{relative}: invalid UTF-8 at byte {error.start}"]
    corruptions = list(re.finditer("[\\x00\\ufffd]", raw))
    if corruptions:
        for match in corruptions[:10]:
            offset = match.start()
            line = raw.count("\\n", 0, offset) + 1
            line_start = raw.rfind("\\n", 0, offset) + 1
            column = offset - line_start + 1
            context = raw[max(0, offset - 100):min(len(raw), offset + 100)]
            codepoint = ord(match.group())
            byte_offset = len(raw[:offset].encode("utf-8"))
            failures.append(
                f"{relative}: invalid character U+{codepoint:04X} at "
                f"character {offset} (byte {byte_offset}, line {line}, column {column}); "
                f"context={ascii(context)}"
            )
        if len(corruptions) > 10:
            failures.append(
                f"{relative}: {len(corruptions) - 10} additional invalid character(s) omitted"
            )

    parser = SemanticParser()
    try:
        parser.feed(raw)
        parser.close()
    except Exception as error:
        failures.append(f"{relative}: HTML parsing failed: {error}")
        return failures

    for tag in ("html", "head", "body", "title"):
        if parser.tags[tag] != 1:
            failures.append(f"{relative}: expected exactly one <{tag}>, found {parser.tags[tag]}")
    if not parser.html_attrs.get("lang"):
        failures.append(f"{relative}: <html> must declare a non-empty lang attribute")
    if not parser.charset_ok:
        failures.append(f"{relative}: document must declare UTF-8 character encoding")
    if not " ".join(parser.title_parts).strip():
        failures.append(f"{relative}: <title> must contain readable text")
    if parser.tags["h1"] < 1:
        failures.append(f"{relative}: page must contain a visible top-level <h1>")

    for attr, value, tag in parser.references:
        if tag not in {"img", "source"} or attr not in {"src", "data-src", "srcset"}:
            continue
        try:
            target, _ = local_target(root, path, value)
            if target is not None:
                validate_image_file(target)
        except Exception as error:
            failures.append(
                f"{relative}: image reference {value!r} is invalid: {error}"
            )

    duplicate_ids = sorted(value for value, count in Counter(parser.ids).items() if count > 1)
    if duplicate_ids:
        failures.append(f"{relative}: duplicate id attributes: {', '.join(duplicate_ids[:20])}")
    id_set = set(parser.ids)
    for attr, target, tag in parser.references:
        if attr in ARIA_IDREF_ATTRIBUTES and target not in id_set:
            failures.append(f"{relative}: <{tag}> {attr} references missing id {target!r}")
        if attr in {"href", "src", "poster", "data", "data-src", "action",
                    "formaction", "cite", "background", "longdesc", "xlink:href", "srcset"}:
            if not target.strip():
                failures.append(f"{relative}: <{tag}> has an empty {attr} reference")
                continue
            try:
                scheme = urlsplit(target.strip()).scheme.casefold()
            except ValueError:
                failures.append(f"{relative}: <{tag}> has malformed {attr} URL {target!r}")
                continue
            if scheme not in SAFE_SCHEMES and not (
                scheme == "data" and tag == "img" and target.casefold().startswith("data:image/")
            ):
                failures.append(f"{relative}: unsafe URL scheme {scheme!r} in <{tag}> {attr}")

    for image in parser.images:
        if "alt" not in image:
            failures.append(f"{relative}: every <img> must have an alt attribute (use alt=\"\" when decorative)")
    for field in parser.inputs:
        input_type = (field.get("type") or "text").casefold()
        if input_type in {"hidden", "submit", "button", "reset", "image"}:
            continue
        has_name = any((field.get(key) or "").strip() for key in ("aria-label", "aria-labelledby", "title"))
        identifier = field.get("id")
        if identifier and identifier in parser.label_for:
            has_name = True
        if not has_name:
            failures.append(
                f"{relative}: <input type={input_type!r}> needs an associated <label>, aria-label, aria-labelledby, or title"
            )

    for link in parser.links:
        if not link["label"].strip():
            failures.append(f"{relative}: link {link['href']!r} has no accessible name")
        if link["target"].casefold() == "_blank":
            rel = {item.casefold() for item in link["rel"].split()}
            if not {"noopener", "noreferrer"}.issubset(rel):
                failures.append(f"{relative}: target=\"_blank\" link must include rel=\"noopener noreferrer\"")

    for issue in parser.issues:
        failures.append(f"{relative}: {issue}")
    return failures


def validate_site(site: Path) -> list[str]:
    if not site.is_dir():
        return [f"HTML site directory does not exist: {site}"]
    pages = sorted(site.rglob("*.html"))
    if len(pages) < 2:
        return [f"Expected multiple HTML pages; found {len(pages)}."]
    failures: list[str] = []
    for page in pages:
        failures.extend(audit_page(page, site))
    return failures


def main() -> int:
    argument_parser = argparse.ArgumentParser()
    argument_parser.add_argument("site", type=Path)
    args = argument_parser.parse_args()
    site = args.site.resolve()
    failures = validate_site(site)
    if failures:
        print("HTML semantic/accessibility validation failed:", file=sys.stderr)
        for failure in failures[:100]:
            print(f"  - {failure}", file=sys.stderr)
        if len(failures) > 100:
            print(f"  ... and {len(failures) - 100} additional issue(s)", file=sys.stderr)
        return 1
    print(f"HTML semantic/accessibility validation passed for {len(list(site.rglob('*.html')))} page(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
