#!/usr/bin/env python3
"""Turn raw Lwarp pages into the published Book NL site.

Adds the site header, a per-page contents list, previous/next links and a home
page, and repairs a few conversion artefacts. The book text is never edited.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

SKIP = {"404.html", "search.html"}
BOOK = "Book NL"
SUBTITLE = "Comprehensive Content Guide for the Thai National Licence Examination 1"

TITLE_BLOCK = (
    '<div class="title-block"><h1>Comprehensive Content Guide</h1>'
    '<p>for the Thai National Licence Examination 1</p><p><i>Natanon Kittimongkolsuk</i></p></div>'
)
TOC_LINK = re.compile(
    r'<a href="([^"#]+)(#[^"]*)?" class="toc(part|chapter|section|subsection|subsubsection|paragraph|subparagraph)"\s*>(.*?)</a>',
    re.S,
)
HEADING = re.compile(r"<h([2-6])((?:\s[^>]*)?)>(.*?)</h\1>", re.S)
NUMBER = re.compile(r'(<span class="sectionnumber">)(.*?)(</span>)', re.S)

# Single-symbol formulas are printed as text: hundreds of them per chapter would
# otherwise each be typeset by MathJax while the page loads.
SYMBOLS = {
    "rightarrow": "→", "to": "→", "leftarrow": "←", "leftrightarrow": "↔",
    "Rightarrow": "⇒", "uparrow": "↑", "downarrow": "↓", "times": "×",
    "geq": "≥", "leq": "≤", "ge": "≥", "le": "≤", "pm": "±", "approx": "≈",
    "star": "⋆", "rightleftharpoons": "⇌",
    "gg": "≫", "ll": "≪", "neq": "≠",
}
# Editor's notes are bold in print; on the web they get their own quieter style.
EDITOR_NOTE = re.compile(
    r"<b>\s*(\[(?:Accuracy|Author|Editorial|Verify|Source) "
    r"(?:(?!</?p\b|</b>).)*\])\s*</b>", re.S)
SIMPLE_MATH = re.compile(r"\\\(\s*\\(" + "|".join(SYMBOLS) + r")\s*\\\)")


def plain(fragment: str) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", "", fragment))
    text = re.sub(r"\\\((.*?)\\\)", lambda m: m.group(1).replace("\\", ""), text)
    return " ".join(text.split())


def split_number(fragment: str) -> tuple[str, str]:
    match = NUMBER.search(fragment)
    if not match:
        return "", plain(fragment)
    return plain(match.group(2)), plain(fragment[: match.start()] + fragment[match.end():])


def is_decimal(number: str) -> bool:
    return bool(re.fullmatch(r"\d+(\.\d+)*", number))


def read_contents(main_html: str) -> list[dict]:
    """Return the book contents with full (chapter-prefixed) section numbers."""
    start = main_html.find('<nav class="toc"')
    if start < 0:
        return []
    block = main_html[start:main_html.find("</nav>", start)]
    entries, chapter = [], ""
    for page, anchor, level, label in TOC_LINK.findall(block):
        number, title = split_number(label)
        if level in {"part", "chapter"}:
            chapter = number
        elif chapter and is_decimal(number):
            number = f"{chapter}.{number}"
        entries.append(dict(page=page, anchor=anchor or "", level=level, number=number, title=title))
    return entries


def link_label(entry: dict) -> str:
    number = f'<span class="sectionnumber">{html.escape(entry["number"])}</span> ' if entry["number"] else ""
    return number + html.escape(entry["title"])


def root_prefix(page_name: str) -> str:
    """Relative prefix from an output page back to the HTML site root."""
    depth = len(Path(page_name).parent.parts)
    return "../" * depth


def head_script(prefix: str = "") -> str:
    return (
        # Runs before the page is drawn, so the reader's choices never flash.
        "<script>(function(r){r.classList.add('has-script');try{var t=localStorage.getItem('booknl-theme');"
        "if(t)r.dataset.theme=t;var c=localStorage.getItem('booknl-toc');if(c)r.dataset.toc=c}catch(e){}})"
        "(document.documentElement)</script>"
        f'<script src="{prefix}site.js" defer></script>'
    )


HEAD_SCRIPT = head_script()


def rebase_existing_page_links(text: str, prefix: str) -> str:
    """Rebase shared-site navigation and assets in existing nested HTML pages."""
    if not prefix:
        return text
    for local in ("index.html", "search.html", "Book-NL.pdf", "downloads.html", "booknl.css"):
        text = text.replace(f'href="{local}"', f'href="{prefix}{local}"')
    text = text.replace('action="search.html"', f'action="{prefix}search.html"')
    text = text.replace('src="site.js"', f'src="{prefix}site.js"')
    return text


def footer(prefix: str = "") -> str:
    repo = "https://github.com/Natanon1234/Book-NL"
    author = "https://github.com/Natanon1234"
    licence = "https://creativecommons.org/licenses/by-sa/4.0/"
    links = [
        ("Contents", f"{prefix}index.html"),
        ("Search", f"{prefix}search.html"),
        ("Chapter PDFs", f"{prefix}downloads.html"),
        ("Complete book PDF", f"{prefix}Book-NL.pdf"),
        ("Source code", repo),
        ("Report a mistake", f"{repo}/issues/new"),
    ]
    return (
        '<footer class="site-footer"><nav aria-label="Footer links">'
        + "".join(f'<a href="{href}">{text}</a>' for text, href in links)
        + "</nav>"
        + '<p>Made by <a href="' + author + '">Natanon Kittimongkolsuk</a> for students preparing for the NL1 exam. '
        + 'Shared under the <a href="' + licence + '">Creative Commons Attribution-ShareAlike 4.0 (CC BY-SA 4.0) licence</a>, '
        + "so you can share and adapt these notes with attribution under the same terms.</p>"
        + "<p>These notes are for exam revision, not clinical guidance.</p></footer>"
    )


def breadcrumb(trail: list[tuple[str, str | None]], prefix: str = "") -> str:
    """Accessible Book NL > part/appendix > chapter trail; site.js adds the current section."""
    items = [f'<li><a class="site-brand" href="{prefix}index.html">Book NL</a></li>']
    for index, (label, target) in enumerate(trail):
        text = html.escape(label)
        last = index == len(trail) - 1
        if target and not last:
            item = f'<li class="short"><a href="{prefix}{html.escape(target, quote=True)}">{text}</a></li>'
        else:
            current = ' aria-current="page"' if last else ""
            item = f'<li><span{current}>{text}</span></li>'
        items.append(item)
    return f'<nav class="crumbs" aria-label="Breadcrumb"><ol>{"".join(items)}</ol></nav>'


def header(prefix: str = "", trail: list[tuple[str, str | None]] | None = None) -> str:
    return (
        f'<header class="site-header">{breadcrumb(trail or [], prefix)}'
        '<nav class="book-site-nav" aria-label="Book NL site navigation">'
        f'<a href="{prefix}index.html">Contents</a><a href="{prefix}search.html">Search</a>'
        f'<a href="{prefix}Book-NL.pdf">PDF</a><a href="{prefix}downloads.html">Chapter PDFs</a></nav>'
        f'<form class="site-search" action="{prefix}search.html" role="search">'
        '<input name="q" type="search" placeholder="Search" aria-label="Search the book"></form></header>'
    )


def page_trail(entries: list[dict], page: str) -> list[tuple[str, str | None]]:
    """The part (or appendix) and chapter that a page belongs to."""
    part = None
    for e in entries:
        if e["page"] == "main.html":
            continue
        label = (e["number"] + " " + e["title"]).strip()
        if e["level"] == "part":
            # "Appendix D: Integrated Topic Reviews" is short enough as "Appendix D".
            part = (label.split(":")[0], e["page"] + e["anchor"])
            if e["page"] != page:
                continue
        elif e["level"] != "chapter":
            continue
        if e["page"] == page:
            if e["level"] == "part" and any(x["page"] == page and x["level"] == "chapter" for x in entries):
                continue
            own = (label, e["page"] + e["anchor"])
            return [part, own] if part and part[1] != own[1] else [own]
    return []


def page_contents(entries: list[dict], page: str) -> str:
    local = [e for e in entries if e["page"] == page and e["level"] != "part"]
    if len(local) < 3:
        return ""
    items = "".join(
        f'<li class="lvl-{e["level"]}"><a href="{html.escape(e["anchor"] or "#")}">{link_label(e)}</a></li>'
        for e in local
    )
    return (
        '<aside class="page-toc"><details open><summary>On this page</summary>'
        f'<nav aria-label="On this page"><ol>{items}</ol></nav></details></aside>'
        # Collapse on narrow screens so that the text comes first.
        "<script>if(matchMedia('(max-width:70rem)').matches)"
        "document.querySelector('.page-toc details').open=false</script>"
    )


def page_order(entries: list[dict]) -> dict[str, dict]:
    """First chapter (or part) heading on every page, in reading order."""
    order: dict[str, dict] = {}
    for e in entries:
        if e["level"] in {"part", "chapter"} and e["page"] != "main.html":
            if e["page"] not in order or (order[e["page"]]["level"] == "part" and e["level"] == "chapter"):
                order[e["page"]] = e
    return order


def pager(order: dict[str, dict], page: str, prefix: str = "") -> str:
    pages = list(order)
    if page not in order:
        return ""
    i, parts = pages.index(page), []
    if i > 0:
        parts.append(f'<a class="prev" rel="prev" href="{prefix}{pages[i-1]}"><small>Previous</small>{link_label(order[pages[i-1]])}</a>')
    parts.append(f'<a class="up" href="{prefix}index.html"><small>Up</small>Contents</a>')
    if i + 1 < len(pages):
        parts.append(f'<a class="next" rel="next" href="{prefix}{pages[i+1]}"><small>Next</small>{link_label(order[pages[i+1]])}</a>')
    return f'<nav class="pager" aria-label="Previous and next chapter">{"".join(parts)}</nav>'


def number_headings(text: str) -> str:
    """Show D7.1 instead of 1, and make the chapter title the page's <h1>."""
    chapter = ""

    def fix(match: re.Match) -> str:
        nonlocal chapter
        level, attrs, body = int(match.group(1)), match.group(2), match.group(3)
        number, _ = split_number(body)
        if level <= 3:
            chapter = number
        elif chapter and is_decimal(number):
            body = NUMBER.sub(lambda m: f"{m.group(1)}{chapter}.{m.group(2)}{m.group(3)}", body, count=1)
        new = max(1, level - 2)
        kind = {2: "part-title", 3: "chapter-title"}.get(level, "")
        if kind:
            attrs = f' class="{kind}"' + attrs
        return f"<h{new}{attrs}>{body}</h{new}>"

    return HEADING.sub(fix, text)


def describe_images(text: str) -> str:
    """Give figures their caption as alternative text and load them lazily."""
    def figure(match: re.Match) -> str:
        block = match.group(0)
        caption = re.search(r'class="figurecaption">(.*?)</div>', block, re.S)
        if caption:
            alt = html.escape(plain(caption.group(1)), quote=True)
            block = block.replace('alt="(image)"', f'alt="{alt}"')
        return block

    text = re.sub(r"<figure\b.*?</figure>", figure, text, flags=re.S)
    return re.sub(r"<img\b(?![^>]*loading=)", '<img loading="lazy" decoding="async"', text)


def ensure_utf8_charset(text: str) -> str:
    """Make the generated document's UTF-8 byte encoding explicit."""
    has_charset = re.search(r"<meta\b[^>]*\bcharset\s*=", text, re.I)
    has_http_equiv = re.search(
        r"<meta\b(?=[^>]*http-equiv\s*=\s*['\"]?content-type)"
        r"(?=[^>]*content\s*=\s*['\"][^'\"]*charset\s*=\s*utf-8)",
        text,
        re.I,
    )
    if has_charset or has_http_equiv:
        return text
    return re.sub(
        r"(<head\b[^>]*>)",
        r'\1<meta charset="utf-8">',
        text,
        count=1,
        flags=re.I,
    )


def secure_blank_target_links(text: str) -> str:
    """Add opener protections to links that open a new browsing context."""
    anchor_tag = re.compile(r"<a\b(?:[^>\"']|\"[^\"]*\"|'[^']*')*>", re.I | re.S)
    blank_target = re.compile(
        r"\s+target\s*=\s*(?:\"_blank\"|'_blank'|_blank)(?=\s|/?>)",
        re.I,
    )
    rel_attribute = re.compile(
        r"\s+rel\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>]+))",
        re.I,
    )

    def secure_anchor(match: re.Match) -> str:
        tag = match.group(0)
        if not blank_target.search(tag):
            return tag

        rel = rel_attribute.search(tag)
        tokens = next((value for value in rel.groups() if value is not None), "").split() if rel else []
        additions = [
            value for value in ("noopener", "noreferrer")
            if value not in {token.casefold() for token in tokens}
        ]
        if not additions:
            return tag

        value = " ".join(tokens + additions)
        if rel:
            return tag[:rel.start()] + f' rel="{value}"' + tag[rel.end():]
        closing = re.search(r"/\s*>$", tag)
        insertion = closing.start() if closing else len(tag) - 1
        return tag[:insertion] + f' rel="{value}"' + tag[insertion:]

    return anchor_tag.sub(secure_anchor, text)


def style_page(text: str, name: str, entries: list[dict], order: dict[str, dict]) -> str:
    prefix = root_prefix(name)
    text = text.replace("\\\n(", "\n\\(").replace("\\\n)", "\n\\)")
    text = SIMPLE_MATH.sub(lambda m: SYMBOLS[m.group(1)], text)
    text = re.sub(r"<h1>\s*main\s*</h1>", "", text, count=1)
    title = order.get(name, {}).get("title")
    if title:
        number = order[name]["number"]
        text = re.sub(r"<title>.*?</title>",
                      lambda _: f"<title>{html.escape((number + ' ' if number else '') + title)} — {BOOK}</title>",
                      text, count=1, flags=re.S)
    text = re.sub(r'<nav class="(?:top|bot)navigation">.*?</nav>', "", text, flags=re.S)
    text = re.sub(r'<div class="sidetoccontainer">.*?</nav>\s*</div>', "", text, count=1, flags=re.S)
    text = number_headings(text)
    text = describe_images(text)
    text = EDITOR_NOTE.sub(r'<span class="editor-note">\1</span>', text)
    if '<nav class="toc"' in text and entries:
        # Same numbers in the detailed contents as on the pages themselves.
        chapter = ""

        def toc(match: re.Match) -> str:
            nonlocal chapter
            number, _ = split_number(match.group(4))
            if match.group(3) in {"part", "chapter"}:
                chapter = number
            elif chapter and is_decimal(number):
                return match.group(0).replace(
                    f'<span class="sectionnumber">{number}<', f'<span class="sectionnumber">{chapter}.{number}<', 1)
            return match.group(0)

        start = text.find('<nav class="toc"')
        end = text.find("</nav>", start)
        text = text[:start] + TOC_LINK.sub(toc, text[start:end]) + text[end:]
    body = re.search(r"<body[^>]*>", text, re.I)
    if body:
        trail = page_trail(entries, name) or ([("Front Matter and Contents", None)] if name == "main.html" else [])
        text = text[:body.end()] + header(prefix, trail) + text[body.end():]
    text = text.replace("</head>", head_script(prefix) + "</head>", 1)
    if prefix:
        text = text.replace('href="booknl.css"', f'href="{prefix}booknl.css"')
    if name == "main.html":
        text = text.replace('<section class="textbody">', '<section class="textbody">' + TITLE_BLOCK, 1)
    local = page_contents(entries, name)
    if local and '<main class="bodycontainer">' in text:
        text = text.replace('<main class="bodycontainer">', local + '<main class="bodycontainer">', 1)
    text = text.replace("</body>", footer(prefix) + "</body>", 1)
    nav = pager(order, name, prefix)
    if nav:
        text = text.replace("</main>", nav + "</main>", 1)
    return ensure_utf8_charset(text)


def word_count(path: Path) -> int:
    text = path.read_text(encoding="utf-8", errors="replace")
    start = text.find('<section class="textbody">')
    text = re.sub(r"<(script|style)\b.*?</\1>|<div data-nosnippet.*?</div>", " ", text[max(start, 0):], flags=re.S)
    return len(plain(text).split())


def contents_tree(entries: list[dict]) -> list[dict]:
    """Build a hierarchy from the levels already present in LaTeX's TOC."""
    depths = {
        "part": 0,
        "chapter": 1,
        "section": 2,
        "subsection": 3,
        "subsubsection": 4,
        "paragraph": 5,
        "subparagraph": 6,
    }
    roots: list[dict] = []
    stack: list[tuple[int, dict]] = []

    for entry in entries:
        level = entry["level"]
        if level not in depths:
            continue
        node = {**entry, "children": []}
        depth = depths[level]
        while stack and stack[-1][0] >= depth:
            stack.pop()
        if stack:
            stack[-1][1]["children"].append(node)
        else:
            roots.append(node)
        stack.append((depth, node))

    return roots


def navigation_tree(entries: list[dict]) -> list[dict]:
    """Keep published TOC items and promote children past front-matter pages."""
    def visible(node: dict) -> list[dict]:
        children = [
            child
            for source_child in node["children"]
            for child in visible(source_child)
        ]
        if node["page"] in {"main.html", "Bibliography.html"}:
            if node["level"] == "part" and children:
                return [{**node, "children": children, "link": False}]
            return children
        return [{**node, "children": children, "link": True}]

    return [child for node in contents_tree(entries) for child in visible(node)]


def home_page(root: Path, entries: list[dict]) -> str:
    """Generate the landing-page contents directly from the current LaTeX TOC."""
    tree = navigation_tree(entries)

    child_names = {
        "chapter": "chapter",
        "section": "section",
        "subsection": "subsection",
        "subsubsection": "subsubsection",
        "paragraph": "paragraph",
        "subparagraph": "subparagraph",
    }

    def render_node(node: dict) -> str:
        label = link_label(node)
        if node["link"]:
            title = (
                f'<a class="toc-title" href="{html.escape(node["page"] + node["anchor"], quote=True)}">'
                f'{label}</a>'
            )
        else:
            title = f'<span class="toc-title">{label}</span>'

        children = node["children"]
        more = ""
        if children:
            child_level = children[0]["level"]
            noun = child_names.get(child_level, "item")
            count = len(children)
            plural = "" if count == 1 else "s"
            more = (
                f'<details><summary>{count} {noun}{plural}'
                f'<span class="visually-hidden"> in {html.escape(node["title"])}</span></summary>'
                f'<ol>{"".join(render_node(child) for child in children)}</ol></details>'
            )
        return f'<li class="toc-entry toc-{node["level"]}">{title}{more}</li>'

    sections: list[str] = []
    pending: list[dict] = []

    def flush_pending() -> None:
        if pending:
            sections.append(
                f'<section class="home-group"><ul>{"".join(render_node(node) for node in pending)}</ul></section>'
            )
            pending.clear()

    for node in tree:
        if node["level"] == "part" and node["children"]:
            flush_pending()
            group_title = link_label(node)
            if node["link"]:
                group_title = (
                    f'<a href="{html.escape(node["page"] + node["anchor"], quote=True)}">'
                    f'{group_title}</a>'
                )
            sections.append(
                f'<section class="home-group"><h2>{group_title}</h2>'
                f'<ul>{"".join(render_node(child) for child in node["children"])}</ul></section>'
            )
        else:
            pending.append(node)
    flush_pending()

    resources = []
    if (root / "main.html").is_file():
        resources.append(('<a href="main.html">', "Front matter and detailed contents"))
    if (root / "Bibliography.html").is_file():
        resources.append(('<a href="Bibliography.html">', "Bibliography"))
    extra = "".join(f'{opening}{label}</a>' for opening, label in resources)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{SUBTITLE}.">
<title>{BOOK} — {SUBTITLE}</title>
<link rel="stylesheet" href="booknl.css">
{HEAD_SCRIPT}
</head>
<body class="home">
{header()}
<main>
<h1 class="wordmark">{BOOK}</h1>
<p class="subtitle">{SUBTITLE}</p>
<form class="home-search" action="search.html" role="search"><input name="q" type="search" placeholder="Search" aria-label="Search the book"></form>
<div class="home-nav"><nav class="book-site-nav" aria-label="Additional book resources">{extra}</nav></div>
<h2 class="toc-heading">Table of Contents</h2>
{"".join(sections)}
{footer()}
</main>
</body>
</html>
"""


def simple_page(title: str, body: str) -> str:
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1"><title>{title} — {BOOK}</title>'
            f'<link rel="stylesheet" href="booknl.css">{HEAD_SCRIPT}</head><body>{header(trail=[(title, None)])}'
            f'<main class="search-panel"><h1>{title}</h1>{body}</main>{footer()}</body></html>\n')


def write_site_js(root: Path, entries: list[dict]) -> None:
    def serialise(node: dict) -> dict:
        return {
            "t": (node["number"] + " " + node["title"]).strip(),
            "u": node["page"] + node["anchor"],
            "level": node["level"],
            "link": node["link"],
            "children": [serialise(child) for child in node["children"]],
        }

    tree = [serialise(node) for node in navigation_tree(entries)]
    source = (Path(__file__).with_name("site.js")).read_text(encoding="utf-8")
    (root / "site.js").write_text(
        "window.BOOK_NAV=" + json.dumps(tree, ensure_ascii=False, separators=(",", ":")) + ";\n" + source,
        encoding="utf-8",
    )

def main() -> None:
    root = Path(sys.argv[1])
    source = root / "main.html"
    entries = read_contents(source.read_text(encoding="utf-8", errors="replace")) if source.is_file() else []
    order = page_order(entries)
    write_site_js(root, entries)
    (root / "downloads.html").write_text(
        simple_page("Chapter PDFs", "<p>Chapter PDFs are added when the site is packaged. "
                    '<a href="Book-NL.pdf">Download the complete book.</a></p>'), encoding="utf-8")
    for page in sorted(root.rglob("*.html")):
        page_name = page.relative_to(root).as_posix()
        if page_name in SKIP | {"downloads.html"} or (page_name == "index.html" and entries):
            continue
        text = page.read_text(encoding="utf-8", errors="replace")
        if "book-site-nav" not in text:
            page.write_text(style_page(text, page_name, entries, order), encoding="utf-8")
        else:
            prefix = root_prefix(page_name)
            if 'src="site.js" defer' not in text:
                text = text.replace("</head>", head_script(prefix) + "</head>", 1)
            text = rebase_existing_page_links(text, prefix)
            page.write_text(ensure_utf8_charset(text), encoding="utf-8")
    if entries:
        (root / "index.html").write_text(home_page(root, entries), encoding="utf-8")

    # Lwarp citation links can open new tabs without protecting the opener.
    for page in sorted(root.rglob("*.html")):
        text = page.read_text(encoding="utf-8", errors="replace")
        secured = secure_blank_target_links(text)
        if secured != text:
            page.write_text(secured, encoding="utf-8")


if __name__ == "__main__":
    main()
