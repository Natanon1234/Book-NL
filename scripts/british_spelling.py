#!/usr/bin/env python3
"""Convert running text to British spelling.

LaTeX commands, labels, references, file paths, comments and official
American names are left alone.  Report by default; --write applies."""
import collections
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NESTED = r"\{(?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*\}"
PROTECT = re.compile(
    r"\\newlist\{[^}]*\}\{[^}]*\}|(?<!\\)%.*$|\\(?:label|lab[a-z]+|ref[a-z]*|[a-zA-Z]*ref|[a-z]*cite[a-z]*|url|href|includegraphics|input|subfile|"
    r"documentclass|usepackage|begin|end|texttt|verb|path|color|textcolor|colorbox|definecolor|pagecolor|graphicspath|newlist|setlist|rowcolor|rowcolors|cellcolor|columncolor|arrayrulecolor|newtcolorbox|tcbset|pgfplotsset)"
    r"\*?(?:\[[^\]]*\])?(?:" + NESTED + r")?|\\[a-zA-Z@]+|\S+\.(?:png|jpe?g|pdf|tex|bib|sty)\b|\S+/\S+\.\w+|"
    r"https?://\S+|Centers for Disease Control(?: and Prevention)?|World Health Organization|"
    r"National [A-Z][a-z]+ Center|[A-Z][a-z]+ Center for [A-Z][a-z]+")

# Words that are also TeX/TikZ keywords: only changed on lines that are plainly prose.
CODE_WORDS = {"color": "colour", "colors": "colours", "colored": "coloured", "center": "centre", "centers": "centres",
              "gray": "grey", "program": "programme", "programs": "programmes"}
CODE_LINE = re.compile(r"=|\\(node|draw|path|fill|tikz|definecolor|color|set|new|renew|def|edef)|/\.style|^\s*[a-z ]+,?$")

STEMS = [  # (American, British), matched inside words
    (r"\bhem(?=o|at|ic\b|orr)", "haem"), (r"(?<=anti)hem(?=o|orr)", "haem"),
    (r"(?<![Aa]cad)(?<=[b-z])(?<!\bh)emia(?=s?\b)", "aemia"),
    (r"\b(an|isch|glyc|hyperglyc|hypoglyc|leuk|ur|septic|bacter|vir|tox|hypox|hyperlipid|hyperkal|hypokal|hypervol|hypovol|azot)emic", r"\1aemic"),
    (r"(?<!o)edema", "oedema"), (r"(?<![og])esophag", "oesophag"),
    (r"(?:(?<=gastro)|(?<=tracheo)|(?<=azygo))esophag", "-oesophag"),
    (r"(?<=anti)estrogen", "-oestrogen"), (r"(?<![oi])estrogen", "oestrogen"), (r"(?<!o)estradiol", "oestradiol"), (r"(?<![o])estr(?=one\b|iol\b|us\b|ous\b)", "oestr"),
    (r"rrhea", "rrhoea"), (r"pnea\b", "pnoea"), (r"pneic\b", "pnoeic"), (r"celiac", "coeliac"), (r"\bfec(?=es\b|al)", "faec"),
    (r"anesthe", "anaesthe"), (r"pediatric", "paediatric"), (r"orthopedic", "orthopaedic"), (r"gynecolog", "gynaecolog"),
    (r"(?<!a)etiolog", "aetiolog"), (r"\bameb", "amoeb"), (r"maneuver(?=s?\b)", "manoeuvre"), (r"maneuvering", "manoeuvring"),
]
# -ize and -ization in general; "size", "seize" and "prize" are not suffixes.
STEMS.append((r"(?<=[a-z]{3})(?<!pr)(?<!se)(?<!s)iz(?=(?:e|ed|es|ing|er|ers|ation|ations|ational|able)\b)", "is"))
STEMS = [(re.compile(a, re.I), b) for a, b in STEMS]

WORDS: dict[str, str] = {}


def add(american: str, british: str, endings: str = " s") -> None:
    for end in endings.split(" "):
        WORDS[american + end] = british + end


for a in ["tumor", "behavior", "favor", "labor", "neighbor", "vapor", "odor", "flavor", "harbor", "honor", "endeavor"]:
    add(a, a[:-2] + "our", " s ed ing al able ably ite less")
add("colorless", "colourless"); add("colorful", "colourful"); add("coloration", "colouration"); add("discoloration", "discolouration")
add("discolor", "discolour", " s ed ation"); add("coloring", "colouring")
add("fiber", "fibre"); add("liter", "litre"); add("milliliter", "millilitre"); add("deciliter", "decilitre")
add("microliter", "microlitre"); add("centimeter", "centimetre"); add("millimeter", "millimetre"); add("caliber", "calibre")
add("titer", "titre"); add("centered", "centred", ""); add("centering", "centring", "")
for a in ("organiz recogniz characteriz metaboliz neutraliz immuniz steriliz utiliz minimiz maximiz stabiliz "
          "localiz hospitaliz randomiz summariz emphasiz specializ normaliz visualiz mineraliz depolariz repolariz "
          "hyperpolariz polariz oxidiz synthesiz categoriz prioritiz generaliz hydroliz ioniz phagocytoz sensitiz "
          "desensitiz opsoniz immobiliz mobiliz colonis colonicz colon" ).split()[:-3] + ["coloniz", "individualiz",
          "optimiz", "standardiz", "harmoniz", "penaliz", "apologiz", "criticiz", "memoriz", "theoriz", "hypothesiz",
          "vaporiz", "crystalliz", "solubiliz", "internaliz", "externaliz", "lyophiliz", "keratiniz", "cauteriz",
          "catheteriz", "anesthetiz", "revasculariz", "vasculariz", "hyalinis", "lateraliz", "centraliz", "decentraliz"]:
    b = a[:-1] + "s"
    for end in ("e", "es", "ed", "ing", "er", "ers", "ation", "ations", "ational", "able"):
        WORDS[a + end] = b + end
for a in ("analy", "paraly", "cataly", "hydroly", "electroly", "dialy"):
    for end in ("ze", "zed", "zes", "zing", "zer", "zers"):
        WORDS[a + end] = a + end.replace("z", "s", 1)
for a, b in [("defense", "defence"), ("offense", "offence"), ("aging", "ageing"), ("artifact", "artefact"),
             ("modeling", "modelling"), ("modeled", "modelled"), ("labeled", "labelled"), ("labeling", "labelling"),
             ("unlabeled", "unlabelled"), ("signaling", "signalling"), ("counseling", "counselling"),
             ("traveled", "travelled"), ("traveling", "travelling"), ("channeled", "channelled"),
             ("fulfill", "fulfil"), ("enroll", "enrol"), ("analog", "analogue"), ("catalog", "catalogue"),
             ("mold", "mould"), ("anesthetic", "anaesthetic"), ("skeptical", "sceptical"), ("plow", "plough")]:
    add(a, b)
add("leukemoid", "leukaemoid"); add("hemin", "haemin"); add("heme", "haem")
for k in list(WORDS):  # common prefixes
    for p in ("un", "de", "re", "hyper", "hypo", "dis", "non", "over", "under", "micro", "auto"):
        WORDS.setdefault(p + k, p + WORDS[k])


def match_case(source: str, target: str) -> str:
    if source.isupper() and len(source) > 1:
        return target.upper()
    return target[:1].upper() + target[1:] if source[:1].isupper() else target


def edit(line: str, counts: collections.Counter, drawing: bool) -> str:
    kept: list[str] = []

    def hide(m: re.Match) -> str:
        kept.append(m[0])
        return f"\x00{len(kept) - 1}\x00"

    text = PROTECT.sub(hide, line)
    code = drawing or bool(CODE_LINE.search(line))

    def word(m: re.Match) -> str:
        old = m[0]
        key = old.lower()
        new = WORDS.get(key) or (None if code else CODE_WORDS.get(key))
        if new:
            new = match_case(old, new)
        else:
            new = old
            for pattern, repl in STEMS:
                new = pattern.sub(lambda s: match_case(s[0], s.expand(repl)), new)
        if new != old:
            counts[f"{old.lower()} -> {new.lower()}"] += 1
        return new

    text = re.sub(r"[A-Za-z]+", word, text)
    return re.sub(r"\x00(\d+)\x00", lambda m: kept[int(m[1])], text)


def main() -> None:
    counts: collections.Counter = collections.Counter()
    for path in sorted([*ROOT.glob("chapters/*.tex"), *ROOT.glob("appendices/**/*.tex")]):
        if path.name in ("chapter0.tex", "chapter-template.tex"):
            continue
        lines = path.read_text(encoding="utf-8").split("\n")
        depth = 0
        for i, line in enumerate(lines):
            moves = re.findall(r"\\(begin|end)\{(tikzpicture|axis|verbatim|lstlisting|minted)\}", line)
            if any(env in ("verbatim", "lstlisting", "minted") for _, env in moves):
                pass
            lines[i] = edit(line, counts, depth > 0)
            depth += sum(1 if kind == "begin" else -1 for kind, _ in moves)
        if "--write" in sys.argv:
            path.write_text("\n".join(lines), encoding="utf-8")
    for pair, n in sorted(counts.items()):
        print(f"{pair} x{n}")
    print(f"TOTAL {sum(counts.values())} words, {len(counts)} distinct")


if __name__ == "__main__":
    main()
