#!/usr/bin/env python3
"""Summarize diagnostics from the final XeLaTeX log."""
from __future__ import annotations
import argparse, re, sys
from pathlib import Path

BOX = {
 "overfull_hbox": re.compile(r"Overfull \\hbox \\(([\\d.]+)pt too wide\\)"),
 "underfull_hbox": re.compile(r"Underfull \\hbox \\(badness (\\d+)\\)"),
 "overfull_vbox": re.compile(r"Overfull \\vbox \\(([\\d.]+)pt too high\\)"),
 "underfull_vbox": re.compile(r"Underfull \\vbox \\(badness (\\d+)\\)"),
}
UNDEFINED = re.compile(r"(?:Reference|Hyper reference|Citation) .*undefined", re.I)
PACKAGE = re.compile(r"^Package ([^ ]+) Warning: (.*)$")
LATEX = re.compile(r"^LaTeX Warning: (.*)$")

def diagnostics(path):
 lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
 out = {key: [] for key in BOX}
 out.update(undefined_reference=[], package_warning=[], latex_warning=[])
 for n, line in enumerate(lines, 1):
  for key, pattern in BOX.items():
   if pattern.search(line): out[key].append((n, line.strip()))
  if UNDEFINED.search(line): out["undefined_reference"].append((n, line.strip()))
  m = PACKAGE.match(line)
  if m: out["package_warning"].append((n, m.group(1) + ": " + m.group(2)))
  m = LATEX.match(line)
  if m and not UNDEFINED.search(line): out["latex_warning"].append((n, m.group(1)))
 return out

def main():
 parser = argparse.ArgumentParser()
 parser.add_argument("logs", nargs="+", type=Path)
 parser.add_argument("--examples", type=int, default=8)
 args = parser.parse_args()
 failed = False
 for path in args.logs:
  if not path.is_file():
   print("Missing final XeLaTeX log: " + str(path), file=sys.stderr)
   failed = True
   continue
  found = diagnostics(path)
  print("\\nLaTeX diagnostics (final pass): " + str(path))
  for key, items in found.items():
   print("  " + key + ": " + str(len(items)))
   for line, message in items[:args.examples]:
    print("    " + str(path) + ":" + str(line) + ": " + message)
   if len(items) > args.examples:
    print("    ... " + str(len(items)-args.examples) + " more; see complete log")
  if found["undefined_reference"]: failed = True
 return 1 if failed else 0

if __name__ == "__main__":
 raise SystemExit(main())
