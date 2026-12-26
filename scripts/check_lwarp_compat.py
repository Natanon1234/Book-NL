#!/usr/bin/env python3
"""Check active longtables and Lwarp compatibility hooks before compilation."""
from __future__ import annotations
import re
import sys
from pathlib import Path

SKIP_DIRS = {".git", "build", "dist", "archive", "node_modules", "__pycache__"}
ENV_TOKEN = re.compile(r"\\(begin|end)\s*\{longtable\}")


def strip_comments(source: str) -> str:
    output = []
    for line in source.splitlines(keepends=True):
        cut = len(line)
        for i, char in enumerate(line):
            if char != "%":
                continue
            slashes, j = 0, i - 1
            while j >= 0 and line[j] == "\\":
                slashes += 1
                j -= 1
            if slashes % 2 == 0:
                cut = i
                break
        output.append(line[:cut] + "".join("\n" if c == "\n" else " " for c in line[cut:]))
    return "".join(output)


def brace_end(source: str, opening: int) -> int | None:
    depth, i = 0, opening
    while i < len(source):
        c = source[i]
        if c == "\\":
            i += 1
            if i < len(source) and source[i].isalpha():
                while i < len(source) and source[i].isalpha():
                    i += 1
            elif i < len(source):
                i += 1
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return None


def groups(source: str, command: str) -> list[tuple[int, int]]:
    found = []
    for match in re.finditer(rf"\\{re.escape(command)}\s*\{{", source):
        opening = source.find("{", match.start(), match.end())
        closing = brace_end(source, opening)
        if closing is None:
            raise ValueError(f"Unclosed \\{command} group.")
        found.append((match.start(), closing + 1))
    return found


def inside(ranges: list[tuple[int, int]], position: int) -> bool:
    return any(start < position < end for start, end in ranges)


def line_no(source: str, position: int) -> int:
    return source.count("\n", 0, position) + 1


def check_file(path: Path, root: Path) -> tuple[int, list[str]]:
    original = path.read_text(encoding="utf-8")
    source = strip_comments(original)
    matches = list(ENV_TOKEN.finditer(source))
    errors, opened, count = [], None, 0
    for match in matches:
        if match.group(1) == "begin":
            if opened is not None:
                errors.append(f"{path.relative_to(root)}:{line_no(original, match.start())}: nested longtable")
            else:
                opened = match
            continue
        if opened is None:
            errors.append(f"{path.relative_to(root)}:{line_no(original, match.start())}: end without begin")
            continue
        count += 1
        block = source[opened.start():match.end()]
        suffixes = {
            "endfirsthead": "firsthead",
            "endhead": "head",
            "endfoot": "foot",
            "endlastfoot": "lastfoot",
        }
        markers = {
            name: list(re.finditer(rf"\\end({suffix})\b", block))
            for name, suffix in suffixes.items()
        }
        if any(len(found) != 1 for found in markers.values()):
            errors.append(f"{path.relative_to(root)}:{line_no(original, opened.start())}: expected one each of endfirsthead/endhead/endfoot/endlastfoot")
            opened = None
            continue
        positions = {name: markers[name][0].start() for name in suffixes}
        ordered = [positions[name] for name in suffixes]
        if ordered != sorted(ordered):
            errors.append(f"{path.relative_to(root)}:{line_no(original, opened.start())}: longtable markers out of order")
        print_groups = groups(block, "warpprintonly")
        html_groups = groups(block, "warpHTMLonly")
        if inside(print_groups, positions["endfirsthead"]):
            errors.append(f"{path.relative_to(root)}:{line_no(original, opened.start() + positions['endfirsthead'])}: endfirsthead must remain active in HTML")
        for name in ("endhead", "endfoot", "endlastfoot"):
            if not inside(print_groups, positions[name]):
                errors.append(f"{path.relative_to(root)}:{line_no(original, opened.start() + positions[name])}: {name} must be inside warpprintonly")
        after_last = positions["endlastfoot"] + len(r"\endlastfoot")
        html_footers = [(a, b) for a, b in html_groups if a > after_last and r"\bottomrule" in block[a:b]]
        if len(html_footers) != 1:
            errors.append(f"{path.relative_to(root)}:{line_no(original, opened.start())}: expected one HTML-only bottomrule after endlastfoot")
        opened = None
    if opened is not None:
        errors.append(f"{path.relative_to(root)}:{line_no(original, opened.start())}: unclosed longtable")
    return count, errors


def check_adapter(root: Path) -> list[str]:
    errors = []
    cls = strip_comments((root / "template/kaobook.cls").read_text(encoding="utf-8"))
    adapter = (root / "booknl-lwarp.sty").read_text(encoding="utf-8")
    required = [
        r"\RequirePackage{morewrites}",
        r"\RequirePackage[mathjax,latexmk]{lwarp}",
        r"\RequirePackage{amsthm}",
        r"\RequirePackage{template/kao}",
    ]
    positions = [cls.find(item) for item in required]
    if any(position < 0 for position in positions) or positions != sorted(positions):
        errors.append("kaobook.cls must load morewrites, lwarp, amsthm, then template/kao.")
    warp_start = adapter.find(r"\begin{warpHTML}")
    warp_end = adapter.rfind(r"\end{warpHTML}")
    make_at = adapter.find(r"\makeatletter", warp_start)
    setter = adapter.find(r"\long\def\lowertitleback", warp_start)
    make_other = adapter.find(r"\makeatother", setter)
    if not (0 <= warp_start < make_at < setter < make_other < warp_end):
        errors.append("booknl-lwarp.sty must define long lowertitleback inside makeatletter/makeatother and warpHTML.")
    for command in (r"\RenewDocumentCommand\section", r"\RenewDocumentCommand\subsection"):
        if adapter.find(command, warp_start, warp_end) < 0:
            errors.append(f"booknl-lwarp.sty is missing {command}.")

    required_html_adapters = (
        r"\LWR@formattedenv{clinicalcorrelation}",
        r"\LWR@formattedenv{testcorrelation}",
        r"\LWR@formattedenv{kaobox}",
        r"\BookNL@HTML@calloutstart",
        r"\refstepcounter{kaoboxcounter}",
        r"\LWR@htmltagc",
        r"\RenewDocumentCommand{\marginnote}",
        r"\RenewDocumentCommand{\sidenote}",
        r"\RenewDocumentCommand{\sidenotetext}",
        r"\RenewDocumentCommand{\marginclinicalcorrelation}",
        r"\RenewDocumentCommand{\margintestcorrelation}",
        r"\RenewDocumentEnvironment{marginfigure}",
        r"\RenewDocumentEnvironment{margintable}",
        "LWR@HTML@marginlisting",
        r"\LWR@formattedenv{marginlisting}",
        r"\RenewDocumentEnvironment{kaofloating}",
        r"\RenewDocumentEnvironment{widepar}",
        r"\RenewDocumentEnvironment{fullwidthpar}",
        r"\RenewDocumentEnvironment{wideequation}",
        r"\RenewDocumentCommand{\sidecite}",
        r"\RenewDocumentCommand{\sidesupercite}",
        r"\RenewDocumentCommand{\sidetextcite}",
        r"\RenewDocumentCommand{\sideparencite}",
        r"\RenewDocumentCommand{\hangp}",
        r"\RenewDocumentCommand{\hangstar}",
    )
    for required in required_html_adapters:
        if adapter.find(required, warp_start, warp_end) < 0:
            errors.append(f"booknl-lwarp.sty is missing HTML adapter {required}.")
    margin_start = adapter.find(r"\RenewDocumentCommand{\marginnote}", warp_start, warp_end)
    margin_make_at = adapter.rfind(r"\makeatletter", warp_start, margin_start)
    margin_make_other = adapter.find(r"\makeatother", margin_start, warp_end)
    if not (0 <= margin_make_at < margin_start < margin_make_other):
        errors.append(r"The \LWR@htmltagc margin-note adapter must be declared inside makeatletter/makeatother.")
    if r"\HCode" in adapter:
        errors.append("booknl-lwarp.sty must use Lwarp's \\LWR@htmltagc, not the undefined \\HCode helper.")

    marginlisting_start = adapter.find("LWR@HTML@marginlisting", warp_start, warp_end)
    if marginlisting_start >= 0:
        prior_make_at = adapter.rfind(r"\makeatletter", warp_start, marginlisting_start)
        prior_make_other = adapter.rfind(r"\makeatother", warp_start, marginlisting_start)
        next_make_other = adapter.find(r"\makeatother", marginlisting_start, warp_end)
        if not (prior_make_at > prior_make_other and next_make_other > marginlisting_start):
            errors.append("The @-named marginlisting HTML adapter must be defined inside makeatletter/makeatother.")
    return errors


def main() -> int:
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path.cwd().resolve()
    if not root.is_dir():
        print(f"Not a directory: {root}", file=sys.stderr)
        return 2
    errors = check_adapter(root)
    files = [path for path in root.rglob("*.tex") if not (set(path.relative_to(root).parts) & SKIP_DIRS)]
    total = 0
    for path in sorted(files):
        count, found = check_file(path, root)
        total += count
        errors.extend(found)
    if errors:
        print("Lwarp compatibility preflight failed:", file=sys.stderr)
        for error in errors:
            print("  - " + error, file=sys.stderr)
        return 1
    if total == 0:
        print("No active longtables found; refusing to skip validation.", file=sys.stderr)
        return 1
    print(f"Lwarp compatibility preflight passed: {total} active longtable(s), package order, and macro scope.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
