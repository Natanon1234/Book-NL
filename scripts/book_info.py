"""Read the website's titles and wording from book-info.tex."""
from __future__ import annotations

import re
from pathlib import Path

SOURCE = Path(__file__).resolve().parent.parent / "book-info.tex"
COMMAND = re.compile(r"\\newcommand\*?\{?\\(book\w+)\}?\{((?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*)\}")
REQUIRED = ("shortname", "title", "heading", "subtitle", "author", "footer", "footernote", "licence",
            "licenceurl", "repository", "authorurl", "coreheading", "authorheading", "authorguides")


def plain(value: str) -> str:
    """The few LaTeX spellings that can appear in a title, as plain text."""
    for latex, text in (("---", "—"), ("--", "–"), ("``", "“"), ("''", "”"), ("~", " "),
                        (r"\&", "&"), (r"\%", "%"), (r"\_", "_"), (r"\#", "#")):
        value = value.replace(latex, text)
    value = re.sub(r"\\[a-zA-Z]+\*?\{([^{}]*)\}", r"\1", value)
    return " ".join(value.replace("{", "").replace("}", "").split())


def load(source: Path = SOURCE) -> dict[str, str]:
    text = re.sub(r"(?m)(?<!\\)%.*$", "", source.read_text(encoding="utf-8"))
    info = {name.removeprefix("book"): plain(value) for name, value in COMMAND.findall(text)}
    missing = [rf"\book{name}" for name in REQUIRED if name not in info]
    if missing:
        raise SystemExit(f"{source.name} is missing: {', '.join(missing)}")
    return info
