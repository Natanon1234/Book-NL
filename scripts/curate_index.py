#!/usr/bin/env python3
"""Keep the index to key terms, and index them wherever a chapter discusses them.

1. Removes entries that are ordinary words rather than terms ("overview",
   "case", "active"), and the same words used as sub-headings.
2. Adds the first mention, in each chapter, of a term that is already indexed
   somewhere else in the book. Only running text is touched.
Report by default; --write applies. Body wording never changes."""
from __future__ import annotations

import collections
import re
import sys
from pathlib import Path

try:  # optional: tells everyday words from specialist terms
    from wordfreq import zipf_frequency
except ImportError:
    zipf_frequency = None

ROOT = Path(__file__).resolve().parent.parent
ENTRY = re.compile(r"\\index\{((?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*)\}")
NOT_TERMS = set("""abstract acquisition actions active acute analysis basic branches case causes central childhood
choice chronic colour complications composition continuous criteria deep definition delivery description diagnosis
discussion distribution effects essential evaluation examination examples example exposure female functions
identification imaging information interpretation introduction labels layers length linear male matching measurement
mechanics mechanism number origin overview parts passive preservation prevention primary procedures process
productive pure quality regions release research results risks secondary sites stages structure summary testing
therapy timeline transformation treatment types white zone zones""".split()) | {"answers and explanations"}
EMPTY_SUBS = {"case", "answers and explanations", "overview", "definition", "introduction", "summary", "example",
              "examples"}
# Too general to add at every mention, though fine where an author indexed them.
BROAD = set("""blood body bone brain breast breathing cells chest ear eye growth heart immunity infection ion iron
joint kidney knee liver lung memory mood mouth muscle nerve nose oral oxygen pain sleep skin sound stomach strain
temperature tongue virus water bacteria anatomy pregnancy transport regulation research pressure function""".split())
SKIP_ENV = re.compile(r"\\(begin|end)\{(tikzpicture|axis|verbatim|lstlisting|tabular\w*|longtable|table|figure|"
                      r"equation\*?|align\*?)\}")
EXAMPLES = {"chapter0.tex", "chapter-template.tex"}


def files() -> list[Path]:
    found = [*ROOT.glob("chapters/*.tex"), *ROOT.glob("appendices/**/*.tex")]
    return sorted(p for p in found if p.name not in EXAMPLES)


def prune(match: re.Match, removed: collections.Counter) -> str:
    raw = match[1]
    if "|" in raw or "@" in raw:
        return match[0]
    levels = raw.split("!")
    kept = [levels[0]] + [x for x in levels[1:] if x.strip().casefold() not in EMPTY_SUBS]
    if len(kept) == 1 and kept[0].strip().casefold() in NOT_TERMS:
        removed[kept[0]] += 1
        return ""
    if kept != levels:
        removed[raw] += 1
    return "\\index{" + "!".join(kept) + "}"


def vocabulary(texts: dict[Path, str]) -> dict[str, re.Pattern]:
    terms = {}
    for text in texts.values():
        for raw in ENTRY.findall(text):
            if any(c in raw for c in "!|@\\{$") or len(raw) < 3:
                continue
            key = raw.casefold()
            if key in BROAD or key in NOT_TERMS or (len(raw) < 4 and not raw.isupper()):
                continue
            # an everyday single word is not added automatically
            if " " not in raw and "-" not in raw and not raw.isupper() and zipf_frequency(key, "en") >= 3.3:
                continue
            terms.setdefault(key, raw)
    patterns = {}
    for key, term in terms.items():
        flags = 0 if any(c.isupper() for c in term[1:]) else re.I
        patterns[key] = re.compile(r"(?<![\w\\{-])" + re.escape(term) + r"(?:s|es)?(?![\w}-])", flags)
    return {terms[k]: p for k, p in sorted(patterns.items(), key=lambda kv: -len(kv[0]))}


def depth_at(line: str, position: int) -> int:
    before = line[:position]
    braces = len(re.findall(r"(?<!\\)\{", before)) - len(re.findall(r"(?<!\\)\}", before))
    maths = before.count("\\(") - before.count("\\)") + len(re.findall(r"(?<!\\)\$", before)) % 2
    return braces + maths


def add_mentions(text: str, terms: dict[str, re.Pattern], added: collections.Counter) -> str:
    present = {part.casefold() for raw in ENTRY.findall(text) for part in raw.split("|")[0].split("!")}
    wanted = {t: p for t, p in terms.items() if t.casefold() not in present}
    lines = text.split("\n")
    environment = 0
    for number, line in enumerate(lines):
        moves = SKIP_ENV.findall(line)
        environment += sum(1 if kind == "begin" else -1 for kind, _ in moves)
        prose = line.lstrip()
        if environment or moves or not (prose.startswith("\\item ") or prose[:1].isalpha()):
            continue
        if "&" in line or "\\caption" in line:
            continue
        low = line.casefold()
        for term, pattern in [(t, p) for t, p in wanted.items() if t.casefold() in low]:
            code = re.split(r"(?<!\\)%", line)[0]
            found = pattern.search(ENTRY.sub(lambda m: " " * len(m[0]), code))
            if found and depth_at(line, found.start()) == 0:
                line = line[:found.end()] + "\\index{" + term + "}" + line[found.end():]
                added[term] += 1
                del wanted[term]
        lines[number] = line
    return "\n".join(lines)


def main() -> None:
    if zipf_frequency is None:
        raise SystemExit("Install wordfreq first: pip install wordfreq")
    removed: collections.Counter = collections.Counter()
    added: collections.Counter = collections.Counter()
    texts = {p: ENTRY.sub(lambda m: prune(m, removed), p.read_text(encoding="utf-8")) for p in files()}
    terms = vocabulary(texts)
    for path, text in texts.items():
        text = add_mentions(text, terms, added)
        if "--write" in sys.argv:
            path.write_text(text, encoding="utf-8")
    print(f"removed or simplified {sum(removed.values())} entries; added {sum(added.values())} "
          f"first mentions of {len(added)} terms (from {len(terms)} known terms)")


if __name__ == "__main__":
    main()
