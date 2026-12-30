#!/usr/bin/env python3
"""Put Thai vowel and tone marks back on their letters in the website.

Lwarp reads the page text back out of a PDF, where a mark above or below a letter
can land after a space or on the next line. The LaTeX source has the same letters
in the right order, so each Thai passage is looked up there and copied from it.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

MARK = "\u0e31\u0e34-\u0e3a\u0e47-\u0e4e"
RUN = re.compile(r"[\u0e00-\u0e7f](?:[\u0e00-\u0e7f\s]*[\u0e00-\u0e7f])?")
STRAY = re.compile(rf"(?:^|[^\u0e00-\u0e7f])[{MARK}]")
MARKS = re.compile(rf"[{MARK}\s]")


def split_sara_am(text: str) -> str:
    """A PDF gives back sara am as two characters; compare it that way."""
    return text.replace("\u0e33", "\u0e4d\u0e32")


def join_sara_am(text: str) -> str:
    return re.sub("\u0e4d([\u0e48-\u0e4b]?)\u0e32", "\\1\u0e33", text)


class ThaiSource:
    """The Thai passages of the source, searchable by their letters alone."""

    def __init__(self, texts):
        self.letters, self.units = "", []
        for run in {run for text in texts for run in RUN.findall(text)}:
            for unit in re.findall(rf"\s*[^\s{MARK}][{MARK}]*", split_sara_am(run)):
                self.letters += unit.strip()[0]
                self.units.append(re.sub(r"\s+", " ", unit))
            self.letters += "\n"  # a passage never continues into the next one
            self.units.append("")

    def repair(self, run: str) -> str:
        run = split_sara_am(run)
        letters = MARKS.sub("", run)
        marks = sorted(re.findall(f"[{MARK}]", run))
        found, start = None, self.letters.find(letters) if letters else -1
        while start >= 0:
            passage = "".join(self.units[start:start + len(letters)]).strip()
            if sorted(re.findall(f"[{MARK}]", passage)) == marks:
                return join_sara_am(passage)
            found = found or passage
            start = self.letters.find(letters, start + 1)
        # Marks lost at the edge of a passage: only a long match is certain.
        return join_sara_am(found if found and len(letters) >= 8 else run)


def repair_html(page: str, source: ThaiSource) -> str:
    # Even pieces are text, odd ones are tags.
    pieces = re.split(r"(<[^>]*>)", page)
    pieces[::2] = [RUN.sub(lambda match: source.repair(match[0]), piece) for piece in pieces[::2]]
    return "".join(pieces)


def main() -> None:
    root, site = Path(sys.argv[1]), Path(sys.argv[2])
    files = [root / "main.tex", *(p for folder in ("chapters", "appendices", "template")
                                  for p in (root / folder).rglob("*.tex"))]
    source = ThaiSource(path.read_text(encoding="utf-8") for path in files if path.is_file())
    changed = 0
    for path in sorted(site.rglob("*.html")):
        page = path.read_text(encoding="utf-8")
        fixed = repair_html(page, source)
        if fixed != page:
            path.write_text(fixed, encoding="utf-8")
            changed += 1
        for text in re.split(r"<[^>]*>", fixed):
            for match in STRAY.finditer(text):
                print(f"Warning: {path.name}: loose Thai mark in {text[max(0, match.start() - 20):match.end() + 20]!r}")
    print(f"Repaired Thai text in {changed} page(s).")


if __name__ == "__main__":
    main()
