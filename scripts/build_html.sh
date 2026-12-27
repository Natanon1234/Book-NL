#!/usr/bin/env bash
set -Eeuo pipefail
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
BUILD_ROOT="$ROOT_DIR/build"
DIST_DIR="$ROOT_DIR/dist"
WORK_DIR="$BUILD_ROOT/html-source"
SITE_DIR="$DIST_DIR/html"

for command in xelatex latexmk lwarpmk biber makeindex kpsewhich pdfcrop pdftocairo pdftotext pdftoppm python3 node; do
  command -v "$command" >/dev/null 2>&1 || { echo "Missing required HTML build tool: $command" >&2; exit 1; }
done
kpsewhich lwarp.sty >/dev/null || { echo "The TeX Live Lwarp package is not installed." >&2; exit 1; }

rm -rf "$WORK_DIR" "$SITE_DIR" "$DIST_DIR/Book-NL-html.zip"
mkdir -p "$WORK_DIR" "$SITE_DIR"

# No step may wait for keyboard input or loop for ever.
run() { timeout --foreground "${STEP_TIMEOUT:-1500}" "$@" </dev/null; }

# Work in a disposable copy: LaTeX and Lwarp create auxiliary files that
# should never dirty the checked-out source tree.
python3 - "$ROOT_DIR" "$WORK_DIR" <<'PY'
from pathlib import Path
import shutil
import sys
source, destination = map(Path, sys.argv[1:])
ignored = shutil.ignore_patterns(".git", "build", "dist", "__pycache__", ".DS_Store")
shutil.copytree(source, destination, dirs_exist_ok=True, ignore=ignored)
PY

# Rebuild all TeX include manifests from the current source tree in this clean
# workspace. New/deleted chapters therefore flow into HTML without editing the
# web adapter or maintaining a second chapter list.
python3 "$WORK_DIR/scripts/generate_tex_includes.py" "$WORK_DIR" --output-dir "$WORK_DIR/build"
export BOOKNL_INCLUDES_READY=1
# XeLaTeX is also run directly here, so repeat the memory setting from .latexmkrc.
export extra_mem_top=2500000 extra_mem_bot=2500000

cd "$WORK_DIR"
echo "Initial no-PDF XeLaTeX pass (creates the Lwarp project configuration)..."
run xelatex -no-pdf -interaction=nonstopmode -halt-on-error -file-line-error main.tex

echo "Building chapter-level HTML and resolving references/bibliography..."
run lwarpmk html
if [[ -s main_html.idx ]]; then
  echo "Building the HTML subject index..."
  run lwarpmk htmlindex
  run lwarpmk html
fi

echo "Converting TikZ and other LaTeX-generated figures to SVG..."
run lwarpmk limages

# Lwarp starts its per-image PDF crop/SVG conversions in the background and
# returns before the final batch necessarily completes. Wait for every image
# recorded in main-images.txt before copying the generated SVG directory.
python3 - "$WORK_DIR" <<'PY'
from pathlib import Path
import re
import sys
import time

root = Path(sys.argv[1])
manifest = root / "main-images.txt"
if not manifest.is_file():
    raise SystemExit(f"Lwarp image manifest is missing: {manifest}")

names = set()
for line in manifest.read_text(encoding="utf-8", errors="replace").splitlines():
    match = re.fullmatch(r"\|[^|]+\|(true|false)\|([^|]+)\|", line.strip(), re.IGNORECASE)
    if match:
        names.add(match.group(2))

if not names:
    print("No Lwarp-generated SVG images to wait for.")
else:
    deadline = time.monotonic() + 300
    previous_sizes = None
    stable_checks = 0
    while time.monotonic() < deadline:
        sizes = []
        missing = []
        for name in sorted(names):
            image = root / "main-images" / f"{name}.svg"
            if not image.is_file():
                missing.append(f"{name}.svg (missing)")
                continue
            size = image.stat().st_size
            if size <= 0:
                missing.append(f"{name}.svg (empty)")
                continue
            sizes.append((name, size))

        if not missing and len(sizes) == len(names):
            current_sizes = tuple(sizes)
            if current_sizes == previous_sizes:
                stable_checks += 1
            else:
                stable_checks = 0
            previous_sizes = current_sizes
            if stable_checks >= 2:
                break
        else:
            previous_sizes = None
            stable_checks = 0

        time.sleep(1)
    else:
        sample = ", ".join(missing[:20]) if "missing" in locals() else "unknown image files"
        raise SystemExit(
            f"Timed out waiting for Lwarp SVG conversion ({len(missing)} file(s) "
            f"missing or empty): {sample}"
        )

    print(
        f"All {len(names)} Lwarp SVG image(s) are present, non-empty, and stable."
    )
PY

run lwarpmk html

while IFS= read -r -d '' page; do
  relative="${page#"$WORK_DIR"/}"
  destination="$SITE_DIR/$relative"
  mkdir -p "$(dirname "$destination")"
  cp -f "$page" "$destination"
done < <(find "$WORK_DIR" -type f -name '*.html' ! -name 'main_html.html' -print0)
for asset in booknl.css lwarp.css lwarp_sagebrush.css lwarp_formal.css lwarp_mathjax.txt; do
  if [[ -s "$WORK_DIR/$asset" ]]; then cp -f "$WORK_DIR/$asset" "$SITE_DIR/$asset"; fi
done
if [[ -d "$WORK_DIR/main-images" ]]; then cp -a "$WORK_DIR/main-images" "$SITE_DIR/"; fi

# Preserve source image paths so all chapter and appendix figures resolve.
python3 - "$WORK_DIR" "$SITE_DIR" <<'PY'
from pathlib import Path
from urllib.parse import unquote
import re
import shutil
import sys
source, site = map(Path, sys.argv[1:])
pages = [page.read_text(encoding="utf-8", errors="replace") for page in site.rglob("*.html")]
linked = {unquote(name) for page in pages for name in re.findall(r'[^"/]+\.(?:png|jpe?g|svg|gif|webp)(?=")', page, re.I)}
assets = source / "assets"
if assets.is_dir():
    shutil.copytree(assets, site / "assets", dirs_exist_ok=True)
for image_dir in source.rglob("images"):
    if not image_dir.is_dir() or "archive" in image_dir.parts:
        continue
    relative = image_dir.relative_to(source)
    target = site / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        shutil.rmtree(target)
    # Leave out pictures that no page shows.
    shutil.copytree(image_dir, target, ignore=lambda _, names: [
        name for name in names if Path(name).suffix and name not in linked])
PY

if [[ ! -s "$SITE_DIR/main.html" ]]; then
  echo "Lwarp did not generate dist/html/main.html." >&2
  exit 1
fi

# Every chapter in the LaTeX source must have reached the website.
python3 - "$ROOT_DIR" "$SITE_DIR" <<'PY'
from pathlib import Path
import sys
root, site = map(Path, sys.argv[1:])
sys.path.insert(0, str(root / "scripts"))
from generate_tex_includes import book_chapter_count
from inject_site_nav import read_contents
entries = read_contents((site / "main.html").read_text(encoding="utf-8", errors="replace"))
found = sum(entry["level"] == "chapter" and bool(entry["number"]) for entry in entries)
expected = book_chapter_count(root)
if found != expected:
    raise SystemExit(f"The LaTeX source has {expected} numbered chapters, but the website contents list {found}.")
absent = sorted({entry["page"] for entry in entries if not (site / entry["page"]).is_file()})
if absent:
    raise SystemExit("Contents entries without a page: " + ", ".join(absent))
print(f"All {found} chapters in the LaTeX source are on the website.")
PY

echo "HTML conversion files are ready for site finalization: $SITE_DIR"
