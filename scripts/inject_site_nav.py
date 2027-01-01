#!/usr/bin/env python3
"""Turn raw Lwarp pages into the published Book NL site.

Adds the site header, a per-page contents list, previous/next links and a home
page, and repairs a few conversion artefacts. The book text is never edited.
"""
from __future__ import annotations

import html
import json
import posixpath
import re
import sys
import unicodedata
from html.parser import HTMLParser
from pathlib import Path
from typing import Iterator

import book_info

SKIP = {"404.html", "search.html"}
# Titles and wording are written in book-info.tex, never here.
INFO = book_info.load()
BOOK = INFO["shortname"]
CORE_TITLE = INFO["coreheading"]
GUIDE_WORD = INFO["authorguides"]
UNLISTED_PAGES = {"main.html", "Bibliography.html"}  # Linked separately on the home page.
LEVELS = {level: depth for depth, level in enumerate(
    ("part", "chapter", "section", "subsection", "subsubsection", "paragraph", "subparagraph"))}
SUBTITLE = INFO["subtitle"]

TITLE_BLOCK = (
    f'<div class="title-block"><h1>{html.escape(INFO["heading"])}</h1>'
    f'<p>{html.escape(SUBTITLE.removeprefix(INFO["heading"]).strip())}</p>'
    f'<p><i>{html.escape(INFO["author"])}</i></p></div>'
)
TOC_LINK = re.compile(
    r'<a href="([^"#]+)(#[^"]*)?" class="toc(part|chapter|section|subsection|subsubsection|paragraph|subparagraph)"\s*>(.*?)</a>',
    re.S,
)
HEADING = re.compile(r"<h([2-6])((?:\s[^>]*)?)>(.*?)</h\1>", re.S)
QUESTIONS = re.compile(r'\s*<span class="examquestions">\s*(.*?)\s*</span>', re.S)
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
LWARP_COMMENT = re.compile(r"<!--\s*\.{6}.*?\.{6}\s*-->\s*", re.S)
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
        number, title = split_number(QUESTIONS.sub("", label))
        questions = QUESTIONS.search(label)
        if level in {"part", "chapter"}:
            chapter = number
        elif chapter and is_decimal(number):
            number = f"{chapter}.{number}"
        entries.append(dict(page=page, anchor=anchor or "", level=level, number=number, title=title,
                            questions=plain(questions[1]) if questions else ""))
    return entries


def link_label(entry: dict) -> str:
    number = f'<span class="sectionnumber">{html.escape(entry["number"])}</span> ' if entry["number"] else ""
    return number + html.escape(entry["title"])


def questions_label(entry: dict) -> str:
    """The "[14 questions]" of a heading, for the home page only."""
    return f' <span class="examquestions">{html.escape(entry["questions"])}</span>' if entry.get("questions") else ""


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
    repo, author, licence = (html.escape(INFO[key]) for key in ("repository", "authorurl", "licenceurl"))
    links = [("Home", f"{prefix}index.html"), ("Search", f"{prefix}search.html"),
             ("Chapter PDFs", f"{prefix}downloads.html"), ("Whole book (PDF)", f"{prefix}Book-NL.pdf"),
             ("Report a mistake", f"{repo}/issues/new"), ("GitHub", repo)]
    name = html.escape(INFO["author"])
    # Link the author, licence, and contact address while keeping the wording
    # in book-info.tex as the single source of truth.
    note = html.escape(INFO["footer"]).replace(name, f'<a href="{author}">{name}</a>', 1)
    note = note.replace(
        "CC-BY-SA licence",
        f'<a href="{licence}">CC-BY-SA licence</a>',
        1,
    )
    footnote = html.escape(INFO["footernote"]).replace(
        "natanonkitti@gmail.com",
        '<a href="mailto:natanonkitti@gmail.com">natanonkitti@gmail.com</a>',
        1,
    )
    return (
        '<footer class="site-footer"><nav aria-label="Footer links">'
        + "".join(f'<a href="{href}">{text}</a>' for text, href in links)
        + f'</nav><p>{note}</p><p>{footnote}</p></footer>'
    )


def breadcrumb(trail: list[tuple[str, str | None]], prefix: str = "") -> str:
    """Accessible Book NL > part/appendix > chapter trail; site.js adds the current section."""
    items = [f'<li><a class="site-brand" href="{prefix}index.html">{html.escape(BOOK)}</a></li>']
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
        '<nav class="book-site-nav" aria-label="Site">'
        f'<a href="{prefix}index.html">Contents</a><a href="{prefix}search.html">Search</a>'
        f'<a href="{prefix}Book-NL.pdf">PDF</a><a href="{prefix}downloads.html">Chapter PDFs</a></nav>'
        f'<form class="site-search" action="{prefix}search.html" role="search">'
        '<input name="q" type="search" placeholder="Search" aria-label="Search the book"></form></header>'
    )


BACK_MATTER = {"Bibliography", "Index"}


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
            in_part = part and part[1] != own[1] and e["title"] not in BACK_MATTER
            return [part, own] if in_part else [own]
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




# Headings made only of these words name a kind of section, not a topic.
GENERIC_HEADING_WORDS = set("""
a adverse an and balance by components for from in into of on or the to with without
absorption abnormal answers appendices approach aspects assessment background basic bibliography causes
chapter checklist classification clinical complications conclusion considerations contents definition
definitions development diagnosis disease diseases disorders distribution drugs effects elimination
examination features findings function functions general histology indications infection inspection
interactions introduction investigation investigations laboratory layers lists management mechanism
mechanisms medicine metabolism miscellaneous monitoring normal notes other outline overview part
pathology pathophysiology pharmacology physiology presentation principles questions references reflexes research
review structure summary symptoms system text therapeutics therapy treatment type types
""".split())
# Thai vowel and tone marks belong to the word they follow.
WORD = re.compile(r"(?:[^\W_]|[\u0e31\u0e34-\u0e3a\u0e47-\u0e4e])+")
WORD_GAP = re.compile(r"\s+|\s?[-/\u2013]\s?")


def _key_term(title: str) -> tuple[str, ...]:
    """The words of a heading worth linking to, or nothing for a generic one."""
    words = tuple(WORD.findall(unicodedata.normalize("NFKC", title).casefold()))
    if words[:1] in {("the",), ("a",), ("an",)}:
        words = words[1:]
    if set(words) <= GENERIC_HEADING_WORDS or any(re.search(r"^\d+$", word) for word in words):
        return ()
    return words if len(words) > 1 or len(words[0]) >= 6 else ()


def build_key_term_targets(entries: list[dict]) -> dict[tuple[str, ...], tuple[str, str]]:
    """Map each distinctive heading to its page and anchor.

    A heading used on more than one page is left out, because either link could
    be the wrong one. On a single page, the highest-level heading wins.
    """
    guides = guide_pages(entries)
    found: dict[tuple[str, ...], list[dict]] = {}
    for entry in entries:
        if entry["level"] != "part" and entry["page"] not in UNLISTED_PAGES | guides:
            term = _key_term(entry["title"])
            if term:
                found.setdefault(term, []).append(entry)
    targets = {}
    for term, places in found.items():
        if len({place["page"] for place in places}) == 1:
            best = min(places, key=lambda place: LEVELS[place["level"]])
            targets[term] = (best["page"], best["anchor"])
    return targets


def _singulars(word: str) -> list[str]:
    """The word itself, then the forms it may be a plural of."""
    forms = [word]
    if word.endswith("ies"):
        forms.append(word[:-3] + "y")
    if word.endswith(("xes", "zes", "ches", "shes")):
        forms.append(word[:-2])
    if word.endswith("s") and not word.endswith("ss"):
        forms.append(word[:-1])
    return forms


_KEY_TERM_BLOCKED_TAGS = {
    "a", "button", "code", "footer", "h1", "h2", "h3", "h4", "h5", "h6",
    "head", "kbd", "math", "mjx-container", "nav", "noscript", "pre",
    "samp", "script", "style", "summary", "svg", "template", "textarea",
    "title",
}
_HTML_VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link",
    "meta", "param", "source", "track", "wbr",
}


class _KeyTermHTMLParser(HTMLParser):
    """Link visible prose only; never add anchors inside existing markup links/code."""

    def __init__(self, page_name: str, targets: dict[tuple[str, ...], tuple[str, str]]) -> None:
        super().__init__(convert_charrefs=True)
        self.page_name = page_name
        self.targets = targets
        self.stack: list[tuple[str, bool]] = []
        self.output: list[str] = []
        self.link_count = 0
        # Like an encyclopaedia, link the first occurrence of each destination
        # on a page rather than turning every repeated mention into a link.
        self.linked_targets: set[tuple[str, str]] = set()
        self.longest = max(map(len, targets), default=0)

    def _matches(self, data: str) -> Iterator[tuple[int, int, tuple[str, str]]]:
        """Yield the start, end and destination of each term, longest match first."""
        words = list(WORD.finditer(data))
        first = 0
        while first < len(words):
            last = first
            while last + 1 < min(len(words), first + self.longest) and WORD_GAP.fullmatch(
                    data, words[last].end(), words[last + 1].start()):
                last += 1
            for end in range(last, first - 1, -1):
                term = tuple(word.group().casefold() for word in words[first:end + 1])
                target = next((self.targets[term[:-1] + (form,)] for form in _singulars(term[-1])
                               if term[:-1] + (form,) in self.targets), None)
                if target:
                    yield words[first].start(), words[end].end(), target
                    first = end
                    break
            first += 1

    def _href(self, target: tuple[str, str]) -> str:
        target_page, anchor = target
        if target_page == self.page_name:
            return anchor or ""
        relative = posixpath.relpath(
            target_page,
            start=posixpath.dirname(self.page_name) or ".",
        )
        return relative + anchor

    def _blocked(self) -> bool:
        return any(blocked for _, blocked in self.stack)

    def _raw_text_context(self) -> bool:
        return any(tag in {"script", "style"} for tag, _ in self.stack)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        raw = self.get_starttag_text() or f"<{tag}>"
        self.output.append(raw)
        if tag not in _HTML_VOID_TAGS:
            values = dict(attrs)
            classes = set((values.get("class") or "").casefold().split())
            math_class = any(
                any(token in name for token in ("math", "formula", "equation"))
                for name in classes
            )
            self.stack.append((tag, tag in _KEY_TERM_BLOCKED_TAGS or math_class))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.output.append(self.get_starttag_text() or f"<{tag}/>")

    def handle_endtag(self, tag: str) -> None:
        self.output.append(f"</{tag}>")
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                del self.stack[index:]
                break

    def handle_data(self, data: str) -> None:
        if self._blocked():
            self.output.append(data if self._raw_text_context() else html.escape(data, quote=False))
            return
        rendered: list[str] = []
        offset = 0
        for start, end, target in self._matches(data):
            href = self._href(target)
            if not href or target in self.linked_targets:
                continue
            rendered.append(html.escape(data[offset:start], quote=False))
            rendered.append(
                f'<a class="key-term-link" href="{html.escape(href, quote=True)}">'
                f'{html.escape(data[start:end], quote=False)}</a>'
            )
            self.linked_targets.add(target)
            self.link_count += 1
            offset = end
        rendered.append(html.escape(data[offset:], quote=False))
        self.output.append("".join(rendered))

    def handle_entityref(self, name: str) -> None:
        self.output.append(f"&{name};")

    def handle_charref(self, name: str) -> None:
        self.output.append(f"&#{name};")

    def handle_comment(self, data: str) -> None:
        self.output.append(f"<!--{data}-->")

    def handle_decl(self, decl: str) -> None:
        self.output.append(f"<!{decl}>")

    def handle_pi(self, data: str) -> None:
        self.output.append(f"<?{data}?>")

    def unknown_decl(self, data: str) -> None:
        self.output.append(f"<![{data}]>")

    def linkify(self) -> tuple[str, int]:
        return "".join(self.output), self.link_count


def link_key_terms(
    html_text: str,
    page_name: str,
    targets: dict[tuple[str, ...], tuple[str, str]],
) -> tuple[str, int]:
    """Add internal links for unique LaTeX heading terms in visible page prose."""
    if not targets:
        return html_text, 0
    parser = _KeyTermHTMLParser(page_name, targets)
    parser.feed(html_text)
    parser.close()
    linked, count = parser.linkify()
    return (linked if count else html_text), count


def style_page(text: str, name: str, entries: list[dict], order: dict[str, dict]) -> str:
    prefix = root_prefix(name)
    text = text.replace("\\\n(", "\n\\(").replace("\\\n)", "\n\\)")
    # Lwarp repeats each heading in a comment, and can split accented letters there.
    text = LWARP_COMMENT.sub("", text)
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


def contents_tree(entries: list[dict]) -> list[dict]:
    """Nest the flat LaTeX table of contents by heading level."""
    roots: list[dict] = []
    stack: list[dict] = []
    for entry in entries:
        node = {**entry, "children": [], "link": True}
        while stack and LEVELS[stack[-1]["level"]] >= LEVELS[node["level"]]:
            stack.pop()
        (stack[-1]["children"] if stack else roots).append(node)
        stack.append(node)
    return roots


def is_guide(node: dict) -> bool:
    """True for the LaTeX help pages, which are for authors rather than readers."""
    return GUIDE_WORD in node["title"] or any(
        child["level"] == "section" and child["page"] == node["page"] for child in node["children"]
    ) and node["level"] == "part"


def guide_pages(entries: list[dict]) -> set[str]:
    return {node["page"] for top in contents_tree(entries) for node in [top, *top["children"]] if is_guide(node)}


def group(title: str, children: list[dict]) -> dict:
    return dict(level="part", number="", title=title, page="", anchor="", link=False, children=children)


def navigation_tree(entries: list[dict]) -> list[dict]:
    """Parts and chapters for the home page and menu, with the author guides last."""
    tree: list[dict] = []
    guides: list[dict] = []
    for node in contents_tree(entries):
        if node["level"] != "part":
            if node["page"] not in UNLISTED_PAGES:
                (guides if is_guide(node) else tree).append(node)
            continue
        chapters = [c for c in node["children"] if c["level"] == "chapter" and c["page"] not in UNLISTED_PAGES]
        if is_guide(node):
            guides.append({**node, "children": [c for c in node["children"] if c["level"] != "chapter"]})
            tree.append(group(CORE_TITLE, chapters))
        elif node["page"] in UNLISTED_PAGES:
            tree.append(group(node["title"], chapters))
        else:
            tree.append({**node, "children": chapters})
    tree = [node for node in tree if node["level"] != "part" or node["children"]]
    return tree + ([group(INFO["authorheading"], guides)] if guides else [])


def home_entry(root: Path, node: dict) -> str:
    """One contents line; its child headings open underneath."""
    target = html.escape(node["page"] + node["anchor"], quote=True)
    children = node["children"]
    size = ""
    if children:
        size = f'{len(children)} {children[0]["level"]}{"" if len(children) == 1 else "s"}'
    more = f'<span class="n">{size}</span>' if size else ""
    if children:
        more = (
            f'<details><summary>{size}<span class="visually-hidden"> in {html.escape(node["title"])}</span></summary>'
            f'<ol>{"".join(home_entry(root, child) for child in children)}</ol></details>'
        )
    return f'<li class="toc-{node["level"]}"><a href="{target}">{link_label(node)}</a>{questions_label(node)}{more}</li>'


def home_page(root: Path, entries: list[dict]) -> str:
    """Landing page, with the contents taken from the LaTeX table of contents."""
    sections: list[tuple[str, list[dict]]] = []
    for node in navigation_tree(entries):
        if node["level"] == "part":
            sections.append((f'<h2>{link_label(node)}{questions_label(node)}</h2>', node["children"]))
        elif sections and not sections[-1][0]:
            sections[-1][1].append(node)
        else:
            sections.append(("", [node]))
    contents = "".join(
        f'<section class="home-group">{heading}<ul>{"".join(home_entry(root, node) for node in nodes)}</ul></section>'
        for heading, nodes in sections
    )
    extra = "".join(
        f'<a href="{page}">{label}</a>' for page, label in
        [("main.html", "Front Matter and Detailed Contents"), ("Bibliography.html", "Bibliography"),
         ("Book-NL.pdf", "Whole book (PDF)"), ("downloads.html", "Chapter PDFs"), ("search.html", "Search")]
        if page.endswith(".pdf") or page in ("search.html", "downloads.html") or (root / page).is_file())
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{html.escape(SUBTITLE)}.">
<title>{BOOK} — {SUBTITLE}</title>
<link rel="stylesheet" href="booknl.css">
{HEAD_SCRIPT}
</head>
<body class="home">
{header()}
<main>
<h1 class="wordmark">{BOOK}</h1>
<p class="subtitle">{SUBTITLE}</p>
<form class="home-search" action="search.html" role="search"><input name="q" type="search" placeholder="Search the book" aria-label="Search the book"></form>
<div class="home-nav"><nav class="book-site-nav" aria-label="Site">{extra}</nav></div>
<h2 class="toc-heading">Table <i>of</i> Contents</h2>
{contents}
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


SECTION_MARK = re.compile(
    r'<h[1-6][^>]*><span class="sectionnumber">\s*([^<\s]+)'  # a numbered heading
    r'|booknl-callout-title">Box\s+([A-Z]?[\d.]+\d)'            # a numbered box
    r'|\bid="([^"]+)"')
INDEX_LOCATOR = re.compile(
    r'(?:\b[A-Z][a-z]+|\?\?)\s*<a\s+href="([^"#]*)#([^"]+)">[^<]*</a>|\?\?\s*([A-Z]?[\d.]+\d)')
CITED_ON = re.compile(r'\(cited on pages?\s(.*?)\)', re.S)
CITED_LINK = re.compile(r'<a\s+href="([^"#]*)#([^"]+)">[^<]*</a>')
BOX_LINK = re.compile(r'(<a\s+href="([^"#]*)#(box:[^"]+)">Box)(</a>)')


def locate_anchors(pages: dict[str, str]) -> tuple[dict, dict, dict]:
    """The section that holds each anchor, where each box is, and each box's number."""
    sections: dict[tuple[str, str], str] = {}
    boxes: dict[str, tuple[str, str]] = {}
    box_numbers: dict[tuple[str, str], str] = {}
    for page, text in pages.items():
        section = box = ""
        for heading, box_number, anchor in SECTION_MARK.findall(text):
            if heading:
                section = html.unescape(heading).strip()  # Lwarp ends the number with an em space
            elif box_number:
                box = box_number
            else:
                sections[page, anchor] = section
                if box and anchor.startswith("box:"):
                    boxes[box], box_numbers[page, anchor], box = (page, anchor), box, ""
    return sections, boxes, box_numbers


def section_links(targets: list[tuple[str, str]], sections: dict) -> str:
    """Links labelled with section numbers, one for each section."""
    links: dict[str, str] = {}
    for page, anchor in targets:
        label = sections.get((page, anchor))
        if label:
            links.setdefault(label, f'<a href="{page}#{anchor}">{label}</a>')
    return ", ".join(links.values())


def label_locators(pages: dict[str, str]) -> dict[str, str]:
    """Name the section in the index and bibliography, where Lwarp prints "Table 23"."""
    sections, boxes, box_numbers = locate_anchors(pages)

    def index_entry(match: re.Match) -> str:
        found = [(m[1], m[2]) if m[2] else boxes.get(m[3], ("", "")) for m in INDEX_LOCATOR.finditer(match[0])]
        links = section_links(found, sections)
        first = INDEX_LOCATOR.search(match[0])
        return match[0][:first.start()] + links + "\n</p>" if links else match[0]

    def citation(match: re.Match) -> str:
        links = section_links(CITED_LINK.findall(match[1]), sections)
        return f"(cited in {links})" if links else match[0]

    result = {}
    for page, text in pages.items():
        text = BOX_LINK.sub(
            lambda m: f"{m[1]} {box_numbers[m[2], m[3]]}{m[4]}" if (m[2], m[3]) in box_numbers else m[0], text)
        text = CITED_ON.sub(citation, text)
        result[page] = re.sub(
            r'<span class="index(?:sub)*item">(?:(?!</p>).)*?</p>',
            lambda m: index_entry(m) if INDEX_LOCATOR.search(m[0]) else m[0], text, flags=re.S)
    return result


def main() -> None:
    root = Path(sys.argv[1])
    source = root / "main.html"
    entries = read_contents(source.read_text(encoding="utf-8", errors="replace")) if source.is_file() else []
    order = page_order(entries)
    write_site_js(root, entries)
    (root / "downloads.html").write_text(
        simple_page("Chapter PDFs", "<p>The chapter PDFs for this version aren’t ready yet. "
                    'You can <a href="Book-NL.pdf">download the whole book</a> instead.</p>'), encoding="utf-8")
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

    pages = {page: (root / page).read_text(encoding="utf-8", errors="replace") for page in order if (root / page).is_file()}
    for page, text in label_locators(pages).items():
        if text != pages[page]:
            (root / page).write_text(text, encoding="utf-8")

    # Link terminology to the page/anchor that introduced it in the LaTeX TOC.
    # Ambiguous phrases are omitted by the resolver rather than pointing to the
    # wrong chapter. Only the current set of TOC pages is processed.
    term_targets = build_key_term_targets(entries)
    linked_total = 0
    for page_name in sorted({entry["page"] for entry in entries}):
        page = root / page_name
        if not page.is_file():
            continue
        text = page.read_text(encoding="utf-8", errors="replace")
        linked, count = link_key_terms(text, page_name, term_targets)
        if linked != text:
            page.write_text(linked, encoding="utf-8")
        linked_total += count
    print(
        f"Automatic internal links: {linked_total} link(s) from "
        f"{len(term_targets)} unambiguous LaTeX heading term(s)."
    )


if __name__ == "__main__":
    main()
