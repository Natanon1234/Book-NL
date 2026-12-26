#!/usr/bin/env python3
"""Rejoin closing tags that Lwarp's PDF-to-text step split across two lines.

Browsers ignore "</" + line break + "b>", so bold, italics or a link would run
on to the end of the page.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SPLIT_CLOSING_TAG = re.compile(r"</\s+([a-zA-Z][a-zA-Z0-9]*)\s*>")


def main() -> None:
    total = 0
    for page in Path(sys.argv[1]).rglob("*.html"):
        text = page.read_text(encoding="utf-8")
        text, count = SPLIT_CLOSING_TAG.subn(r"</\1>", text)
        if count:
            page.write_text(text, encoding="utf-8")
            total += count
    print(f"Split closing tags repaired: {total}.")


if __name__ == "__main__":
    main()
