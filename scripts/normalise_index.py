#!/usr/bin/env python3
"""Merge index keys that differ only in spelling, capitalisation or number.

Only the argument of \\index{} changes; body text is never touched.
Run without arguments to report, or with --write to apply."""
import collections
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENTRY = re.compile(r"\\index\{((?:[^{}]|\{[^{}]*\})+)\}")
BRITISH = [("haem", "hem"), ("aemia", "emia"), ("oedema", "edema"), ("oesoph", "esoph"),
           ("paediatr", "pediatr"), ("diarrhoea", "diarrhea"), ("orrhoea", "orrhea"), ("oestr", "estr"),
           ("tumour", "tumor"), ("coeliac", "celiac"), ("anaesth", "anesth"), ("aetio", "etio")]


def key(term: str) -> str:
    value = term.casefold().replace("’", "'").strip()
    for british, american in BRITISH:
        value = value.replace(british, american)
    return re.sub(r"(?<=[a-z])-(?=[a-z])", " ", value)


def parts(raw: str) -> list[str] | None:
    """Levels of a plain entry; entries with sort keys, encaps or macros are left alone."""
    return None if any(c in raw for c in "|@\\{$") else raw.split("!")


def main() -> None:
    files = [*ROOT.glob("chapters/*.tex"), *ROOT.glob("appendices/**/*.tex")]
    files = [f for f in files if f.name != "chapter0.tex"]
    seen: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for f in files:
        for raw in ENTRY.findall(f.read_text(encoding="utf-8")):
            for level in parts(raw) or []:
                seen[key(level)][level.strip()] += 1
    # fold a plural onto its singular only when both are in the index
    plural = {k: k[:-1] for k in seen if len(k) > 5 and k.endswith("s") and not k.endswith(("ss", "is", "us"))
              and k[:-1] in seen}
    for many, one in plural.items():
        seen[one].update(seen.pop(many))
    best = {k: max(c, key=lambda t: (c[t], t[:1].islower())) for k, c in seen.items()}
    changed = collections.Counter()

    def fix(match: re.Match) -> str:
        levels = parts(match.group(1))
        if levels is None:
            return match.group(0)
        new = "!".join(best[plural.get(key(x), key(x))] for x in levels)
        if new != match.group(1):
            changed[(match.group(1), new)] += 1
        return "\\index{" + new + "}"

    for f in files:
        text = f.read_text(encoding="utf-8")
        new = ENTRY.sub(fix, text)
        if "--write" in sys.argv and new != text:
            f.write_text(new, encoding="utf-8")
    for (old, new), n in sorted(changed.items()):
        print(f"{n:4}  {old}  ->  {new}")
    print(f"{sum(changed.values())} entries merged ({len(changed)} distinct)")


if __name__ == "__main__":
    main()
