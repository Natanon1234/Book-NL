#!/usr/bin/env python3
"""House-style copy edit of running text (typography only, never wording).

Leaves comments, maths, diagrams, verbatim text, labels, index keys and
already-italic text untouched.  Report by default; --write applies."""
import collections
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NESTED = r"\{(?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*\}"
PROTECT = re.compile(
    r"(?<!\\)%.*$|\\\(.*?\\\)|\\\[.*?\\\]|(?<!\\)\$[^$]*\$|"
    r"\\(?:index|label|lab\w+|ref\w*|cite\w*|url|href|includegraphics(?:\[[^\]]*\])?|emph|textit|verb)" + NESTED)
SKIP_ENV = re.compile(r"\\(begin|end)\{(tikzpicture|axis|verbatim|lstlisting|minted|equation\*?|align\*?)\}")
ORGANISMS = ("Staphylococcus aureus|Escherichia coli|E\\. coli|S\\. aureus|Candida albicans|Helicobacter pylori|"
             "H\\. pylori|Streptococcus pneumoniae|Haemophilus influenzae|Mycobacterium tuberculosis")
RULES = [
    ("e.g./i.e.", re.compile(r"(?<![A-Za-z.\\])(e\.?g|i\.?e)(?:\.(?![A-Za-z])|(?=[ ,:~)]))"),
     lambda m: ("e.g." if m[1][0] == "e" else "i.e.")),
    ("X/Y-linked", re.compile(r"\b([XY]) linked\b"), r"\1-linked"),
    ("Gram-positive/negative", re.compile(r"\b[Gg]ram (positive|negative)\b"), r"Gram-\1"),
    ("space before comma", re.compile(r"(?<=[A-Za-z)\]]) +,(?=[ A-Za-z]|$)"), ","),
    ("doubled comma", re.compile(r",,(?=[ A-Za-z]|$)"), ","),
    ("subscript formulae", re.compile(r"(?<![A-Za-z0-9\\{_-])(p|P|Pa|PA|Sa|Sp)?(CO|O|H|HCO)([23])(O?)(?![A-Za-z0-9_}])"),
     lambda m: (m[0] if (m[2] + m[3] + m[4]) not in ("CO2", "O2", "H2O", "HCO3")
                else f"{m[1] or ''}{m[2]}\\textsubscript{{{m[3]}}}{m[4]}")),
    ("italic organism names", re.compile(r"(?<![A-Za-z{\\])(" + ORGANISMS + r")(?![A-Za-z])"), r"\\emph{\1}"),
]
HEADING = re.compile(r"\\(part|chapter|section|subsection|subsubsection|paragraph|title|setchapter)\b")


def edit(line: str, counts: collections.Counter) -> str:
    kept: list[str] = []

    def hide(match: re.Match) -> str:
        kept.append(match[0])
        return f"\x00{len(kept) - 1}\x00"

    text = PROTECT.sub(hide, line)
    for name, pattern, replacement in RULES:
        if HEADING.search(line) and name in ("subscript formulae", "italic organism names"):
            continue
        new = pattern.sub(replacement, text)
        if new != text:
            counts[name] += sum(1 for m in pattern.finditer(text) if m.expand(replacement if isinstance(replacement, str) else "") != m[0]) if isinstance(replacement, str) else 1
            text = new
    return re.sub(r"\x00(\d+)\x00", lambda m: kept[int(m[1])], text)


def main() -> None:
    counts: collections.Counter = collections.Counter()
    for path in sorted([*ROOT.glob("chapters/*.tex"), *ROOT.glob("appendices/**/*.tex")]):
        if path.name in ("chapter0.tex", "chapter-template.tex"):
            continue
        lines = path.read_text(encoding="utf-8").split("\n")
        depth = 0
        for i, line in enumerate(lines):
            found = SKIP_ENV.findall(line)
            opened = sum(1 if kind == "begin" else -1 for kind, _ in found)
            drawing = re.match(r"\s*\\(node|draw|path|fill|coordinate|definecolor|tikzset)\b", line)
            if not depth and not found and not drawing:
                lines[i] = edit(line, counts)
            depth += opened
        if "--write" in sys.argv:
            path.write_text("\n".join(lines), encoding="utf-8")
    for name, n in counts.most_common():
        print(f"{n:5}  {name}")


if __name__ == "__main__":
    main()
