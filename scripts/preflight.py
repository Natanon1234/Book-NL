#!/usr/bin/env python3
"""Seconds-long source checks that run before any TeX build.

Every problem in the book is reported in one go, so one run is enough to fix
them all.  Needs only Python."""
from __future__ import annotations

import collections
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMAGE_TYPES = ("", ".pdf", ".png", ".jpg", ".jpeg", ".eps", ".svg")
VERBATIM = re.compile(r"\\begin\{(verbatim\*?|lstlisting|minted)\}.*?\\end\{\1\}", re.S)
INLINE_VERBATIM = re.compile(r"\\(?:verb\*?|lstinline)(\W).*?\1|\\texttt\{(?:[^{}]|\{[^{}]*\})*\}")
COMMENT = re.compile(r"(?<!\\)((?:\\\\)*)%.*")
# Demonstration and template files show commands rather than use them.
EXAMPLES = {"chapter0.tex", "chapter-template.tex", "volume-template.tex"}

errors: list[str] = []


def report(path: Path, line: int, message: str) -> None:
    errors.append(f"{path.relative_to(ROOT)}:{line}: {message}")


PATH_HELPER = re.compile(r"\\booknlpath\s*\{([^{}]*)\}")


def code(text: str) -> str:
    """Source without comments or verbatim text, path helper unwrapped; line numbers are kept."""
    text = VERBATIM.sub(lambda m: "\n" * m[0].count("\n"), text)
    text = INLINE_VERBATIM.sub("", text)
    text = "\n".join(COMMENT.sub(r"\1", line) for line in text.split("\n"))
    return PATH_HELPER.sub(r"\1", text)


def line_of(text: str, position: int) -> int:
    return text.count("\n", 0, position) + 1


def tex_files() -> list[Path]:
    return sorted(p for p in [*ROOT.glob("*.tex"), *ROOT.glob("chapters/**/*.tex"),
                              *ROOT.glob("appendices/**/*.tex")])


def check_characters(path: Path, raw: bytes) -> None:
    for number, line in enumerate(raw.split(b"\n"), 1):
        bad = re.search(rb"[\x00-\x08\x0b\x0c\x0e-\x1f]|\r(?!$)", line)
        if bad:
            report(path, number, f"control character {bad[0]!r} (a broken \\r, \\t or \\b command?)")
        if re.search(rb"^(ightarrow|extbf\{|extit\{|oindent|oprule|idrule|ottomrule|egin\{|abel\{)", line):
            report(path, number, "command has lost its backslash")
    try:
        raw.decode("utf-8")
    except UnicodeDecodeError as error:
        report(path, raw.count(b"\n", 0, error.start) + 1, "file is not valid UTF-8")


def check_structure(path: Path, text: str) -> None:
    depth = 0
    for match in re.finditer(r"\\.|[{}]", text, re.S):
        if match[0] == "{":
            depth += 1
        elif match[0] == "}":
            depth -= 1
            if depth < 0:
                report(path, line_of(text, match.start()), "closing brace without an opening brace")
                depth = 0
    if depth:
        report(path, text.count("\n"), f"{depth} brace(s) never closed")
    # \newenvironment bodies legitimately open in one group and close in another.
    if re.search(r"\\(re)?newenvironment|\\NewDocumentEnvironment", text):
        return
    stack: list[tuple[str, int]] = []
    for match in re.finditer(r"\\(begin|end)\{([^{}]+)\}", text):
        kind, name, number = match[1], match[2], line_of(text, match.start())
        if kind == "begin":
            stack.append((name, number))
        elif not stack or stack[-1][0] != name:
            opened = f"\\begin{{{stack[-1][0]}}} from line {stack[-1][1]}" if stack else "nothing"
            report(path, number, f"\\end{{{name}}} closes {opened}")
            return
        else:
            stack.pop()
    for name, number in stack:
        report(path, number, f"\\begin{{{name}}} is never ended")


def exists(base: Path, target: str, suffixes: tuple[str, ...], extra: list[Path]) -> bool:
    for folder in [base, ROOT, *extra]:
        for suffix in suffixes:
            if (folder / (target + suffix)).is_file():
                return True
    return False


def expand(target: str) -> str:
    return re.sub(r"\\(booknlroot|subfix)\s*", "", target).strip().strip('"')


def check_files(path: Path, text: str) -> None:
    # A chapter compiled alone looks for its pictures in these folders only.
    image_dirs = [path.parent / "images", ROOT / "assets", ROOT / "chapters" / "images"]
    for match in re.finditer(r"\\includegraphics\*?\s*(?:\[[^\]]*\])?\s*\{([^{}]+)\}", text):
        target = expand(match[1])
        if "\\" in target or "#" in target:
            continue  # built from a macro; the TeX pass covers it
        if not exists(path.parent, target, IMAGE_TYPES, image_dirs):
            report(path, line_of(text, match.start()),
                   f"missing image: {target} (put it in {(path.parent / 'images').relative_to(ROOT)}/)")
    for match in re.finditer(r"\\(input|include|subfile)\s*\{([^{}]+)\}", text):
        target = expand(match[2])
        if "\\" in target or "#" in target:
            continue
        if not exists(path.parent, target, ("", ".tex"), []):
            report(path, line_of(text, match.start()), f"missing \\{match[1]} file: {target}")
    for match in re.finditer(r"\\newlist\{[^{}]*\}\{([^{}]*)\}", text):
        if match[1] not in ("itemize", "enumerate", "description"):
            report(path, line_of(text, match.start()), f"\\newlist type must not be '{match[1]}'")


def check_header(path: Path, text: str) -> None:
    """Without these lines a chapter does not compile on its own."""
    if path.parent == ROOT or r"\chapter" not in text:
        return
    found = re.search(r"\\documentclass\[([^\]]*)\]\{subfiles\}", text)
    if not found or not (path.parent / found[1]).resolve() == ROOT / "main.tex":
        up = "../" * len(path.parent.relative_to(ROOT).parts)
        report(path, 1, f"the file must start with \\documentclass[{up}main.tex]{{subfiles}}")
    if not re.search(r"\\standalone\w*setup", text):
        report(path, 1, "a \\standalonechaptersetup or \\standaloneappendixchaptersetup line is missing")


def master_files() -> list[Path]:
    """main.tex and everything it pulls in: one label namespace."""
    seen: list[Path] = []
    queue = [ROOT / "main.tex"]
    while queue:
        path = queue.pop()
        if path in seen or not path.is_file():
            continue
        seen.append(path)
        text = code(path.read_text(encoding="utf-8", errors="replace"))
        for target in re.findall(r"\\(?:input|include|subfile)\s*\{([^{}]+)\}", text):
            target = expand(target)
            for base in (ROOT, path.parent):
                candidate = base / (target if target.endswith(".tex") else target + ".tex")
                if candidate.is_file():
                    queue.append(candidate)
                    break
    return seen


LABEL_PREFIX = {"ch": "ch", "sec": "sec", "subsec": "subsec", "fig": "fig", "tab": "tab", "eq": "eq", "part": "part"}


def check_references(sources: dict[Path, str]) -> None:
    labels: dict[str, list[tuple[Path, int]]] = collections.defaultdict(list)
    for path, text in sources.items():
        if path.name in EXAMPLES:
            continue
        for match in re.finditer(r"\\label\{([^{}#\\]+)\}", text):
            labels[match[1]].append((path, line_of(text, match.start())))
        for match in re.finditer(r"\\lab(ch|sec|subsec|fig|tab|eq|part)\{([^{}#\\]+)\}", text):
            labels[f"{LABEL_PREFIX[match[1]]}:{match[2]}"].append((path, line_of(text, match.start())))
    for name, places in labels.items():
        if len(places) > 1:
            first = places[0][0].relative_to(ROOT)
            report(places[1][0], places[1][1], f"label '{name}' is also defined in {first}:{places[0][1]}")
    reference = re.compile(r"\\(ref|pageref|nameref|autoref|eqref|vref|cref|Cref|hyperref\s*\[|"
                           r"refch|refsec|refsubsec|reffig|reftab|refeq|refpart|vrefch|vrefsec|vreffig|vreftab)"
                           r"(?:\{|(?<=\[))([^{}\]#\\]+)[}\]]")
    keys = set()
    for bib in ROOT.glob("*.bib"):
        keys |= set(re.findall(r"@\w+\s*\{\s*([^,\s]+)\s*,", bib.read_text(encoding="utf-8", errors="replace")))
    for path, text in sources.items():
        if path.name in EXAMPLES:
            continue
        for match in reference.finditer(text):
            command, names = match[1], match[2]
            short = re.fullmatch(r"v?ref(ch|sec|subsec|fig|tab|eq|part)", command)
            for name in names.split(","):
                name = name.strip()
                full = f"{LABEL_PREFIX[short[1]]}:{name}" if short else name
                if full not in labels:
                    report(path, line_of(text, match.start()), f"reference to undefined label '{full}'")
        for match in re.finditer(r"\\(?:auto|paren|text|side)?cite[tp]?\*?(?:\[[^\]]*\]){0,2}\{([^{}#\\]+)\}", text):
            for key in match[1].split(","):
                if key.strip() and key.strip() != "*" and key.strip() not in keys:
                    report(path, line_of(text, match.start()), f"citation '{key.strip()}' is not in the .bib file")


def main() -> int:
    for path in tex_files():
        raw = path.read_bytes()
        check_characters(path, raw)
        text = code(raw.decode("utf-8", errors="replace"))
        check_structure(path, text)
        if path.name not in EXAMPLES:
            check_files(path, text)
            check_header(path, text)
    check_references({p: code(p.read_text(encoding="utf-8", errors="replace")) for p in master_files()})
    if errors:
        print(f"Preflight found {len(errors)} problem(s):")
        for message in errors:
            print(f"  {message}")
            file, line, text = message.split(":", 2)
            print(f"::error file={file},line={line}::{text.strip()}")
        return 1
    print(f"Preflight passed: {len(tex_files())} TeX files, {len(master_files())} in the complete book.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
