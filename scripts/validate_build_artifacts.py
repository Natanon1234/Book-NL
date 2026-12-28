#!/usr/bin/env python3
"""Verify that published ZIPs are safe and exactly match validated build trees."""
from __future__ import annotations

import argparse
import hashlib
import stat
import sys
import zipfile
from collections import Counter
from pathlib import Path, PurePosixPath

import publish_chapter_pdfs as publisher


AUXILIARY_SUFFIXES = {
    ".aux", ".bbl", ".bcf", ".blg", ".fdb_latexmk", ".fls",
    ".idx", ".ilg", ".ind", ".lof", ".log", ".lot", ".out",
    ".run.xml", ".synctex.gz", ".toc",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_pdf_file(path: Path) -> None:
    if not path.is_file() or path.stat().st_size < 100:
        raise RuntimeError(f"missing or implausibly small PDF: {path}")
    with path.open("rb") as stream:
        if stream.read(5) != b"%PDF-":
            raise RuntimeError(f"invalid PDF signature: {path}")


def archive_files(path: Path, required_prefix: str) -> dict[str, str]:
    if not path.is_file() or path.stat().st_size < 22:
        raise RuntimeError(f"missing or implausibly small ZIP archive: {path}")
    try:
        with zipfile.ZipFile(path) as archive:
            bad_member = archive.testzip()
            if bad_member is not None:
                raise RuntimeError(f"ZIP CRC check failed for {bad_member!r} in {path.name}")
            names = [item.filename for item in archive.infolist()]
            duplicates = sorted(name for name, count in Counter(names).items() if count > 1)
            if duplicates:
                raise RuntimeError(f"ZIP contains duplicate member names: {', '.join(duplicates[:10])}")
            result: dict[str, str] = {}
            for info in archive.infolist():
                name = info.filename
                member = PurePosixPath(name)
                raw_parts = name.rstrip("/").split("/")
                if (
                    not name
                    or name.startswith("/")
                    or "\\" in name
                    or any(part in {"", ".", ".."} for part in raw_parts)
                ):
                    raise RuntimeError(f"unsafe ZIP member path: {name!r}")
                if member.parts[0] != required_prefix:
                    raise RuntimeError(
                        f"unexpected top-level ZIP member {name!r}; expected {required_prefix!r}"
                    )
                mode = info.external_attr >> 16
                if stat.S_ISLNK(mode):
                    raise RuntimeError(f"ZIP contains a symbolic link: {name!r}")
                if info.flag_bits & 0x1:
                    raise RuntimeError(f"encrypted ZIP member is not supported: {name!r}")
                if info.is_dir():
                    continue
                if info.file_size == 0:
                    raise RuntimeError(f"ZIP contains an empty file: {name!r}")
                digest = hashlib.sha256()
                with archive.open(info) as stream:
                    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                        digest.update(chunk)
                result[name] = digest.hexdigest()
            return result
    except zipfile.BadZipFile as error:
        raise RuntimeError(f"invalid ZIP archive {path}: {error}") from error


def expected_files(root: Path) -> dict[str, Path]:
    if not root.is_dir():
        raise RuntimeError(f"expected build directory is missing: {root}")
    files: dict[str, Path] = {}
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise RuntimeError(f"symbolic link is not allowed in publication tree: {path}")
        if path.is_file():
            files[path.relative_to(root).as_posix()] = path
    return files


def compare_archive_to_tree(archive: Path, root: Path, prefix: str) -> int:
    entries = archive_files(archive, prefix)
    files = expected_files(root)
    expected_names = {f"{prefix}/{relative}" for relative in files}
    if set(entries) != expected_names:
        missing = sorted(expected_names - set(entries))
        extra = sorted(set(entries) - expected_names)
        details = []
        if missing:
            details.append("missing: " + ", ".join(missing[:15]))
        if extra:
            details.append("unexpected: " + ", ".join(extra[:15]))
        raise RuntimeError(f"{archive.name} does not exactly match {root}: {'; '.join(details)}")
    for relative, source in files.items():
        member = f"{prefix}/{relative}"
        if entries[member] != sha256_file(source):
            raise RuntimeError(f"{archive.name} contains different bytes for {member}")
        if (
            source.suffix.casefold() in AUXILIARY_SUFFIXES
            or source.name.casefold().endswith((".run.xml", ".synctex.gz"))
        ):
            raise RuntimeError(f"build-only auxiliary file leaked into published output: {relative}")
    return len(files)


def check_chapter_downloads(download_pdfs: list[Path], package: Path, root: Path = publisher.ROOT) -> None:
    """One download per chapter; a file holding one chapter is offered unchanged."""
    actual = Counter(sha256_file(path) for path in download_pdfs)
    expected = 0
    for source in publisher.chapter_sources(root):
        chapters = len(publisher.chapters_of(source))
        expected += chapters
        if chapters == 1:
            pdf = publisher.built_pdf(source, root, package)
            digest = sha256_file(pdf)
            if not actual[digest]:
                raise RuntimeError(f"no website download matches {pdf.relative_to(package)}")
            actual[digest] -= 1
    if len(download_pdfs) != expected:
        raise RuntimeError(f"expected one website download per chapter ({expected}), found {len(download_pdfs)}")


def validate_dist(dist: Path) -> dict[str, int]:
    dist = dist.resolve()
    main_pdf = dist / "Book-NL.pdf"
    package = dist / "package"
    site = dist / "html"
    package_zip = dist / "Book-NL-chapters-and-appendices.zip"
    html_zip = dist / "Book-NL-html.zip"

    validate_pdf_file(main_pdf)
    package_pdfs = sorted(package.rglob("*.pdf")) if package.is_dir() else []
    if not package_pdfs:
        raise RuntimeError("standalone PDF package contains no PDFs")
    for pdf in package_pdfs:
        validate_pdf_file(pdf)
    if not (package / "README.txt").is_file() or (package / "README.txt").stat().st_size == 0:
        raise RuntimeError("standalone PDF package is missing its non-empty README.txt")

    package_files = compare_archive_to_tree(package_zip, package, "package")
    html_files = compare_archive_to_tree(html_zip, site, "html")

    site_main_pdf = site / "Book-NL.pdf"
    validate_pdf_file(site_main_pdf)
    if sha256_file(main_pdf) != sha256_file(site_main_pdf):
        raise RuntimeError("HTML site's complete-book PDF differs from dist/Book-NL.pdf")

    downloads_dir = site / "downloads"
    download_pdfs = sorted(downloads_dir.glob("*.pdf")) if downloads_dir.is_dir() else []
    for pdf in download_pdfs:
        validate_pdf_file(pdf)
    check_chapter_downloads(download_pdfs, package)

    return {
        "standalone_pdfs": len(package_pdfs),
        "chapter_downloads": len(download_pdfs),
        "package_files": package_files,
        "html_files": html_files,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("dist", type=Path)
    args = parser.parse_args()
    try:
        report = validate_dist(args.dist)
    except Exception as error:
        print(f"Build artifact validation failed: {error}", file=sys.stderr)
        return 1
    print(
        "Build artifact validation passed: "
        f"{report['standalone_pdfs']} standalone PDFs, "
        f"{report['chapter_downloads']} chapter-download copies, "
        f"{report['package_files']} package files, and "
        f"{report['html_files']} HTML-edition files; ZIP members match their source trees byte-for-byte."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
