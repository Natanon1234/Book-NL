#!/usr/bin/env python3
"""Generate LaTeX include manifests from the current chapter source tree.

The build owns these generated manifests. Authors add, rename, or remove chapter
files in the source folders; the PDF and HTML builds regenerate the manifests
before compiling, so no hand-maintained include list or stale page is required.
"""
from __future__ import annotations

import argparse
import re
import shutil
from pathlib import Path, PurePosixPath

CHAPTER_COMMAND = re.compile(r"\\chapter\*?(?:\s*\[[^\]]*\])?\s*\{")
SUBFILE_COMMAND = re.compile(r"\\subfile\s*\{([^{}]+)\}")
APPENDIX_CHAPTER_ORDER = re.compile(
    r"\\standaloneappendixchaptersetup\s*\{\s*([A-Za-z])\s*\}\s*\{\s*(\d+)\s*\}"
)
EXCLUDED_SOURCE_NAMES = {
    "chapter-template.tex",
    "review-notes-standalone.tex",
}


def strip_comments(source: str) -> str:
    """Remove unescaped TeX comments while preserving line boundaries."""
    return re.sub(r"(?<!\\)%[^\n]*", "", source)


def has_chapter(source: str) -> bool:
    """Only include real chapter source files, not arbitrary TeX fragments."""
    source = strip_comments(source)
    source = re.sub(
        r"\\begin\{(?:verbatim|Verbatim|lstlisting|minted)\}.*?"
        r"\\end\{(?:verbatim|Verbatim|lstlisting|minted)\}",
        "",
        source,
        flags=re.S,
    )
    return bool(CHAPTER_COMMAND.search(source))


def referenced_subfiles(source: str) -> set[str]:
    """Return sibling .tex filenames included by a source's \\subfile commands."""
    result: set[str] = set()
    for raw in SUBFILE_COMMAND.findall(strip_comments(source)):
        target = raw.strip().replace(r"\booknlroot", "").strip()
        wrapped = re.search(r"\\booknlpath\s*\{([^{}]+)\}", target)
        if wrapped:
            target = wrapped.group(1)
        target = target.strip().strip("{}").replace("\\", "/")
        name = PurePosixPath(target).name
        if name:
            result.add(name if name.endswith(".tex") else name + ".tex")
    return result


def natural_sort_key(value: str) -> tuple[tuple[int, object], ...]:
    """Sort chapter0, chapter2, chapter10 in human numeric order."""
    pieces = re.split(r"(\d+)", value.casefold())
    return tuple((0, int(piece)) if piece.isdigit() else (1, piece) for piece in pieces)


def main_chapters(root: Path) -> list[Path]:
    directory = root / "chapters"
    sources = [
        path for path in directory.iterdir()
        if path.is_file()
        and re.fullmatch(r"chapter\d+\.tex", path.name)
        and has_chapter(path.read_text(encoding="utf-8", errors="replace"))
    ]
    return sorted(sources, key=lambda path: natural_sort_key(path.name))


def appendix_volumes(root: Path) -> list[Path]:
    sources = [
        path for path in (root / "appendices").rglob("*-volume.tex")
        if path.is_file()
        and path.relative_to(root).as_posix() != "appendices/appendix-volume.tex"
        and "archive" not in path.parts
    ]

    def volume_key(path: Path) -> tuple[int, tuple[tuple[int, object], ...]]:
        match = re.search(r"appendix\s+(\d+)", path.parent.name, re.I)
        number = int(match.group(1)) if match else 10_000
        return number, natural_sort_key(path.relative_to(root).as_posix())

    return sorted(sources, key=volume_key)


def appendix_topics(volume: Path) -> list[Path]:
    """Every chapter or topic file of a volume; each also has its own PDF."""
    return sorted((
        path for path in volume.parent.glob("*.tex")
        if path.is_file()
        and path.name not in EXCLUDED_SOURCE_NAMES
        and not path.name.endswith("-volume.tex")
    ), key=lambda path: natural_sort_key(path.name))


def appendix_chapters(volume: Path) -> list[Path]:
    """The chapters a volume includes directly, in chapter order."""
    candidates = appendix_topics(volume)
    candidate_names = {path.name for path in candidates}
    referenced: set[str] = set()
    for source in candidates:
        referenced.update(referenced_subfiles(source.read_text(encoding="utf-8", errors="replace")))
    referenced &= candidate_names

    top_level = [
        path for path in candidates
        if path.name not in referenced
        and has_chapter(path.read_text(encoding="utf-8", errors="replace"))
    ]

    def chapter_key(path: Path) -> tuple[object, ...]:
        source = strip_comments(path.read_text(encoding="utf-8", errors="replace"))
        match = APPENDIX_CHAPTER_ORDER.search(source)
        if match:
            return (0, match.group(1).upper(), int(match.group(2)), natural_sort_key(path.name))
        return (1, "", 0, natural_sort_key(path.name))

    return sorted(top_level, key=chapter_key)


def include_line(source: Path, root: Path, parent: str | None = None, flag: str | None = None) -> str:
    """The \\subfile command for one source.

    subfiles resolves paths against the folder of the file being read. When the
    TeX macro named by flag exists, that folder is parent; otherwise it is the
    folder of the document being compiled, which \\booknlpath accounts for.
    """
    from_root = source.relative_to(root).as_posix()
    direct = r"\subfile{\booknlpath{" + from_root + "}}"
    if parent is None or flag is None:
        return direct
    nested = r"\subfile{" + PurePosixPath(from_root).relative_to(parent).as_posix() + "}"
    return rf"\ifcsname {flag}\endcsname{nested}\else{direct}\fi"


def write_manifest(path: Path, lines: list[str]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    header = "% Generated by scripts/generate_tex_includes.py; do not edit."
    path.write_text("\n".join([header, *lines]) + "\n", encoding="utf-8")
    return len(lines)


def generate(root: Path, output_dir: Path) -> dict[str, int]:
    root = root.resolve()
    output_dir = output_dir.resolve()
    main = main_chapters(root)
    volumes = appendix_volumes(root)

    if not main:
        raise RuntimeError(f"No main-book chapter files found under {root / 'chapters'}")
    if not volumes:
        raise RuntimeError(f"No appendix *-volume.tex files found under {root / 'appendices'}")

    generated_dir = output_dir / "generated-appendix-chapters"
    if generated_dir.exists():
        shutil.rmtree(generated_dir)
    generated_dir.mkdir(parents=True, exist_ok=True)

    main_count = write_manifest(
        output_dir / "generated-main-chapters.tex", [include_line(source, root) for source in main])
    volume_count = write_manifest(
        output_dir / "generated-appendix-volumes.tex",
        [include_line(source, root, "appendices", "booknlmainbook") for source in volumes])

    chapter_count = 0
    manifest_names: set[str] = set()
    for volume in volumes:
        manifest_name = volume.stem + ".tex"
        if manifest_name in manifest_names:
            raise RuntimeError(
                f"Appendix volume manifest name collision for {manifest_name}; "
                "give volume files unique basenames."
            )
        manifest_names.add(manifest_name)
        folder = volume.parent.relative_to(root).as_posix()
        chapter_count += write_manifest(
            generated_dir / manifest_name,
            [include_line(source, root, folder, "appendixcollectionparent") for source in appendix_chapters(volume)])

    return {
        "main_chapters": main_count,
        "appendix_volumes": volume_count,
        "appendix_chapters": chapter_count,
    }


def list_sources(root: Path, kind: str) -> list[Path]:
    """Sources of one kind, in book order, for the standalone PDF builds."""
    if kind == "main":
        return main_chapters(root)
    volumes = appendix_volumes(root)
    if kind == "volumes":
        return volumes
    return [source for volume in volumes for source in appendix_topics(volume)]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("root", nargs="?", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--list", choices=("main", "appendices", "volumes"),
                        help="print these source paths instead of writing the includes")
    args = parser.parse_args()
    root = args.root.resolve()
    if args.list:
        for source in list_sources(root, args.list):
            print(source.relative_to(root).as_posix())
        return 0
    output_dir = args.output_dir.resolve() if args.output_dir else root / "build"
    try:
        counts = generate(root, output_dir)
    except (OSError, RuntimeError) as error:
        parser.exit(1, f"Chapter include generation failed: {error}\n")
    print(
        "Generated LaTeX includes: "
        f"{counts['main_chapters']} main chapter(s), "
        f"{counts['appendix_volumes']} appendix volume(s), "
        f"{counts['appendix_chapters']} top-level appendix chapter(s)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
