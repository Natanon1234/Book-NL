#!/usr/bin/env bash
set -Eeuo pipefail
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
BUILD_ROOT="$ROOT_DIR/build"
DIST_DIR="$ROOT_DIR/dist"
WORK_DIR="$BUILD_ROOT/html-source"
SITE_DIR="$DIST_DIR/html"

for command in xelatex latexmk lwarpmk biber makeindex kpsewhich pdftotext pdftoppm python3 node; do
  command -v "$command" >/dev/null 2>&1 || { echo "Missing required HTML build tool: $command" >&2; exit 1; }
done
kpsewhich lwarp.sty >/dev/null || { echo "The TeX Live Lwarp package is not installed." >&2; exit 1; }

rm -rf "$WORK_DIR" "$SITE_DIR" "$DIST_DIR/Book-NL-html.zip"
mkdir -p "$WORK_DIR" "$SITE_DIR"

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

cd "$WORK_DIR"
echo "Initial XeLaTeX pass (creates the Lwarp project configuration)..."
latexmk -xelatex -interaction=nonstopmode -halt-on-error -file-line-error main.tex

echo "Building chapter-level HTML and resolving references/bibliography..."
lwarpmk html
if [[ -s main_html.idx ]]; then
  echo "Building the HTML subject index..."
  lwarpmk htmlindex
  lwarpmk html
fi

echo "Converting TikZ and other LaTeX-generated figures to SVG..."
lwarpmk limages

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

lwarpmk html

find "$WORK_DIR" -maxdepth 1 -type f -name '*.html' ! -name 'main_html.html' -exec cp -f {} "$SITE_DIR/" \;
for asset in booknl.css lwarp.css lwarp_sagebrush.css lwarp_formal.css lwarp_mathjax.txt; do
  if [[ -s "$WORK_DIR/$asset" ]]; then cp -f "$WORK_DIR/$asset" "$SITE_DIR/$asset"; fi
done
if [[ -d "$WORK_DIR/main-images" ]]; then cp -a "$WORK_DIR/main-images" "$SITE_DIR/"; fi

# Preserve source image paths so all chapter and appendix figures resolve.
python3 - "$WORK_DIR" "$SITE_DIR" <<'PY'
from pathlib import Path
import shutil
import sys
source, site = map(Path, sys.argv[1:])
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
    shutil.copytree(image_dir, target)
PY

if [[ ! -s "$DIST_DIR/Book-NL.pdf" ]]; then
  echo "The complete PDF build did not produce dist/Book-NL.pdf." >&2
  exit 1
fi
cp "$DIST_DIR/Book-NL.pdf" "$SITE_DIR/Book-NL.pdf"
if [[ -s "$WORK_DIR/main_html.pdf" ]]; then cp "$WORK_DIR/main_html.pdf" "$SITE_DIR/Book-NL-web-render.pdf"; fi
if [[ ! -s "$SITE_DIR/main.html" ]]; then echo "Lwarp did not generate main.html." >&2; exit 1; fi
cp "$SITE_DIR/main.html" "$SITE_DIR/index.html"

# Add local search and consistent site navigation.
python3 "$ROOT_DIR/scripts/inject_site_nav.py" "$SITE_DIR"
python3 "$ROOT_DIR/scripts/build_search.py" "$SITE_DIR"
cp "$ROOT_DIR/scripts/search.js" "$SITE_DIR/search.js"
node --check "$SITE_DIR/search.js"
node "$ROOT_DIR/scripts/test_search.js" "$SITE_DIR/search.js"

cat > "$SITE_DIR/404.html" <<'HTML'
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Page not found — Book NL</title>
  <link rel="stylesheet" href="booknl.css">
</head>
<body>
  <main class="bodycontainer">
    <section class="textbody">
      <h1>Page not found</h1>
      <p>This page may have moved in a newer edition of the book.</p>
      <p><a href="index.html">Return to the Book NL contents</a></p>
    </section>
  </main>
</body>
</html>
HTML

python3 "$ROOT_DIR/scripts/validate_html.py" "$SITE_DIR"
(cd "$DIST_DIR" && zip -q -r -9 Book-NL-html.zip html)
unzip -t "$DIST_DIR/Book-NL-html.zip" >/dev/null
test -s "$DIST_DIR/Book-NL-html.zip"
echo "HTML edition built successfully: $SITE_DIR/index.html"
