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
VOLUME_LETTER = re.compile(r"\\appendixchaptergroup\s*\{\s*([A-Za-z])\s*\}")
APPENDIX_CHAPTER_ORDER = re.compile(
    r"\\standaloneappendixchaptersetup\s*\{\s*([A-Za-z])\s*\}\s*\{\s*(\d+)\s*\}"
)
EXCLUDED_SOURCE_NAMES = {"chapter-template.tex"}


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


def chapter_count(source: str) -> int:
    """How many numbered chapters a file adds to the book."""
    return len(re.findall(r"\\chapter(?!\*)\s*[\[{]", strip_comments(source)))


def chapter_numbers(root: Path) -> list[str]:
    """Give every file the number it has in the complete book.

    A chapter PDF is compiled alone, so it cannot count the chapters before it.
    Each line defines a macro named after the file, which main.tex looks up.
    """
    lines = []

    def record(source: Path, before: int, letter: str = "") -> None:
        lines.append(rf"\expandafter\def\csname booknlnumber@{source.stem}\endcsname{{{{{letter}}}{{{before}}}}}")

    before = 0
    for source in main_chapters(root):
        record(source, before)
        before += chapter_count(source.read_text(encoding="utf-8", errors="replace"))
    letters: dict[str, Path] = {}
    for volume in appendix_volumes(root):
        found = VOLUME_LETTER.search(strip_comments(volume.read_text(encoding="utf-8", errors="replace")))
        letter, before = (found.group(1) if found else ""), 0
        if letter in letters:
            raise ValueError(f"Appendix letter {letter} is used by both {letters[letter].name} and {volume.name}.")
        if letter:
            letters[letter] = volume
        for source in appendix_chapters(volume):
            text = source.read_text(encoding="utf-8", errors="replace")
            record(source, before, letter)
            for topic in sorted(referenced_subfiles(text)):
                if (source.parent / topic).is_file():
                    record(source.parent / topic, before, letter)
            before += chapter_count(text)
    return lines


def book_chapter_count(root: Path) -> int:
    """Numbered chapters in the complete book, including those in volume files."""
    volumes = appendix_volumes(root)
    sources = main_chapters(root) + volumes + [path for volume in volumes for path in appendix_chapters(volume)]
    return sum(chapter_count(path.read_text(encoding="utf-8", errors="replace")) for path in sources)


def image_path_line(root: Path) -> str:
    """The \\graphicspath command for assets/ and every images/ folder."""
    folders = ["assets"] + sorted(
        path.relative_to(root).as_posix()
        for top in ("chapters", "appendices") for path in (root / top).rglob("images") if path.is_dir())
    return r"\graphicspath{" + "".join(rf"{{\booknlpath{{{folder}/}}}}" for folder in folders) + "}"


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

    write_manifest(output_dir / "generated-settings.tex", [image_path_line(root), *chapter_numbers(root)])

    appendix_count = 0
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
        appendix_count += write_manifest(
            generated_dir / manifest_name,
            [include_line(source, root, folder, "appendixcollectionparent") for source in appendix_chapters(volume)])

    return {
        "main_chapters": main_count,
        "appendix_volumes": volume_count,
        "appendix_chapters": appendix_count,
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
