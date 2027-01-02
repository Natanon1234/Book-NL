#!/usr/bin/env python3
"""Summarize diagnostics from the final XeLaTeX log."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

BOX = {
    "overfull_hbox": re.compile(r"Overfull \\hbox \(([0-9.]+)pt too wide\)"),
    "underfull_hbox": re.compile(r"Underfull \\hbox \(badness ([0-9]+)\)"),
    "overfull_vbox": re.compile(r"Overfull \\vbox \(([0-9.]+)pt too high\)"),
    "underfull_vbox": re.compile(r"Underfull \\vbox \(badness ([0-9]+)\)"),
}
UNDEFINED = re.compile(r"(?:Reference|Hyper reference|Citation) .*undefined", re.I)
PACKAGE = re.compile(r"^Package ([^ ]+) Warning: (.*)$")
LATEX = re.compile(r"^LaTeX Warning: (.*)$")
TEX_INPUT = re.compile(r"\(([^()\r\n]*?\.tex)(?:\s|$)")


def diagnostics(path: Path):
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    out = {key: [] for key in BOX}
    out.update(undefined_reference=[], package_warning=[], latex_warning=[])

    for number, line in enumerate(lines, 1):
        for key, pattern in BOX.items():
            if pattern.search(line):
                out[key].append((number, line.strip()))
        if UNDEFINED.search(line):
            out["undefined_reference"].append((number, line.strip()))

        package_warning = PACKAGE.match(line)
        if package_warning:
            out["package_warning"].append(
                (number, package_warning.group(1) + ": " + package_warning.group(2))
            )

        latex_warning = LATEX.match(line)
        if latex_warning and not UNDEFINED.search(line):
            out["latex_warning"].append((number, latex_warning.group(1)))

    return out


def diagnostic_context(path: Path, line_number: int, following_lines: int = 2):
    """Return the nearest TeX input filename and text immediately after a log warning."""
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    source_file = None
    for line in reversed(lines[:line_number - 1]):
        match = TEX_INPUT.search(line)
        if match:
            source_file = match.group(1)
            break

    following = []
    for line in lines[line_number:]:
        if any(pattern.search(line) for pattern in BOX.values()):
            break
        if UNDEFINED.search(line) or PACKAGE.match(line) or LATEX.match(line):
            break
        if line.strip():
            following.append(line.strip())
            if len(following) >= following_lines:
                break

    return source_file, following


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("logs", nargs="+", type=Path)
    parser.add_argument(
        "--examples",
        type=int,
        default=50,
        help="maximum examples per diagnostic category (default: 50)",
    )
    args = parser.parse_args()
    failed = False

    for path in args.logs:
        if not path.is_file():
            print("Missing final XeLaTeX log: " + str(path), file=sys.stderr)
            failed = True
            continue

        found = diagnostics(path)
        print("\nLaTeX diagnostics (final pass): " + str(path))
        for key, items in found.items():
            print("  " + key + ": " + str(len(items)))
            for line_number, message in items[:args.examples]:
                print("    " + str(path) + ":" + str(line_number) + ": " + message)
                if key == "overfull_hbox":
                    source_file, following = diagnostic_context(path, line_number)
                    if source_file:
                        print("        nearest TeX input: " + source_file)
                    for context_line in following:
                        print("        log text: " + context_line)

            if len(items) > args.examples:
                print(
                    "    ... "
                    + str(len(items) - args.examples)
                    + " more; see complete log"
                )

        if found["undefined_reference"]:
            failed = True

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
