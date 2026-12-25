#!/usr/bin/env python3
"""Extract visible, explicitly curated LaTeX index entries for web search."""
from __future__ import annotations

import re
import unicodedata
from pathlib import Path


def strip_verbatim_environments(source: str) -> str:
    """Remove code/listing environments so example commands are not indexed."""
    pattern = re.compile(
        r"\\begin\{(?P<name>verbatim\*?|Verbatim\*?|lstlisting\*?|minted|comment)\}"
        r"(?:\[[^\]]*\])?(?:\{[^{}]*\})?.*?"
        r"\\end\{(?P=name)\}",
        re.DOTALL,
    )
    return pattern.sub(
        lambda match: "".join("\\n" if char == "\\n" else " " for char in match.group()),
        source,
    )


def strip_latex_comments(source: str) -> str:
    """Remove unescaped TeX comments while preserving line breaks."""
    output = []
    for line in source.splitlines(keepends=True):
        cut = len(line)
        for index, char in enumerate(line):
            if char != "%":
                continue
            slashes = 0
            cursor = index - 1
            while cursor >= 0 and line[cursor] == "\\":
                slashes += 1
                cursor -= 1
            if slashes % 2 == 0:
                cut = index
                break
        output.append(line[:cut] + "".join("\n" if char == "\n" else " " for char in line[cut:]))
    return "".join(output)


def group_end(source: str, opening: int) -> int | None:
    depth = 0
    index = opening
    while index < len(source):
        char = source[index]
        if char == "\\":
            index += 1
            if index < len(source) and source[index].isalpha():
                while index < len(source) and source[index].isalpha():
                    index += 1
            elif index < len(source):
                index += 1
            continue
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return index
        index += 1
    return None


def split_top_level(value: str, separator: str) -> list[str]:
    parts = []
    depth = 0
    start = 0
    index = 0
    while index < len(value):
        char = value[index]
        if char == "\\" and index + 1 < len(value):
            index += 2
            continue
        if char == "{":
            depth += 1
        elif char == "}":
            depth = max(0, depth - 1)
        elif char == separator and depth == 0:
            parts.append(value[start:index])
            start = index + 1
        index += 1
    parts.append(value[start:])
    return parts


def display_text(value: str) -> str:
    """Strip typography wrappers while retaining the printed term."""
    value = re.sub(r"\\text(?:it|bf|sf|tt|sc|rm)\s*", "", value)
    value = re.sub(r"\\(?:emph|ensuremath|mbox)\s*", "", value)
    value = re.sub(r"\\[A-Za-z@]+\*?", " ", value)
    # Join mathematical subscript/superscript content to its base token:
    # TCID$_{50}$ -> TCID50, CO$_2$ -> CO2.
    value = re.sub(r"[_^]\s*\{([^{}]*)\}", r"\1", value)
    value = re.sub(r"[_^]([A-Za-z0-9]+)", r"\1", value)
    value = value.replace("{", "").replace("}", "").replace("$", "")
    value = value.replace("~", " ")
    value = unicodedata.normalize("NFKC", value)
    return re.sub(r"\s+", " ", value).strip()


def parse_index_entry(raw: str) -> set[str]:
    """Return display terms in one MakeIndex entry; discard see/seealso aliases."""
    components = split_top_level(raw, "|")
    main = components[0]
    # Ignore cross-reference targets, but retain the actual indexed term.
    display = split_top_level(main, "@")[-1]
    levels = [display_text(level) for level in split_top_level(display, "!")]
    return {
        term for term in levels
        if term and any(char.isalnum() for char in term)
    }


def index_terms(root: Path | None = None) -> set[str]:
    """Return only non-commented, explicitly marked key terms."""
    project = root or Path(__file__).resolve().parent.parent
    terms: dict[str, str] = {}
    sources = ([project / "main.tex"] if (project / "main.tex").is_file() else [])
    sources += [*project.glob("chapters/*.tex"), *project.glob("appendices/**/*.tex")]
    for path in sources:
        raw_source = path.read_text(encoding="utf-8", errors="replace")
        source = strip_latex_comments(strip_verbatim_environments(raw_source))
        for match in re.finditer(r"\\index\s*\{", source):
            opening = source.find("{", match.start(), match.end())
            closing = group_end(source, opening)
            if closing is None:
                raise ValueError(f"Unclosed \\index entry in {path}")
            for term in parse_index_entry(source[opening + 1:closing]):
                terms.setdefault(term.casefold(), term)
    return set(terms.values())


if __name__ == "__main__":
    values = sorted(index_terms(), key=str.casefold)
    print(f"Found {len(values)} unique key terms.")
    for value in values:
        print(value)
