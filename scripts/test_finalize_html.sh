#!/usr/bin/env bash
set -Eeuo pipefail
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
TEST_DIR="$(mktemp -d /tmp/booknl-finalize-smoke.XXXXXX)"
trap 'rm -rf "$TEST_DIR"' EXIT
DIST_DIR="$TEST_DIR/dist"
SITE_DIR="$DIST_DIR/html"
WORK_DIR="$TEST_DIR/build/html-source"
mkdir -p "$SITE_DIR/main-images" "$WORK_DIR"
cat > "$SITE_DIR/main.html" <<'HTML'
<!doctype html><html lang="en"><head><title>Comprehensive Content Guide</title><link rel="stylesheet" href="booknl.css"></head>
<body><main><h1>Comprehensive Content Guide</h1><p>Preface and General Principles of Medicine.</p>
<p>Clinical correlation. Test correlation. Concentration.</p><p>ภาษาไทย MathJax \(x^2+y^2\).</p>
<img src="main-images/diagram.svg" alt="Example diagram"><a href="chapter1.html#chapter1">Chapter 1</a></main></body></html>
HTML
cat > "$SITE_DIR/chapter1.html" <<'HTML'
<!doctype html><html lang="en"><head><title>General Principles of Medicine</title><link rel="stylesheet" href="booknl.css"></head>
<body><main id="chapter1"><h1>General Principles of Medicine</h1><p>Clinical correlation and test correlation in chapter text.</p><p>ภาษาไทย</p><a href="index.html">Contents</a></main></body></html>
HTML
cat > "$SITE_DIR/booknl.css" <<'CSS'
@import url("lwarp_sagebrush.css");
CSS
: > "$SITE_DIR/lwarp_sagebrush.css"
cat > "$SITE_DIR/main-images/diagram.svg" <<'SVG'
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><circle cx="5" cy="5" r="4"/></svg>
SVG

PREFLIGHT_ONLY=1 DIST_DIR="$DIST_DIR" SITE_DIR="$SITE_DIR" WORK_DIR="$WORK_DIR" bash "$ROOT_DIR/scripts/finalize_html.sh"
test ! -e "$SITE_DIR/Book-NL.pdf"
printf 'PDF smoke fixture\n' > "$DIST_DIR/Book-NL.pdf"
DIST_DIR="$DIST_DIR" SITE_DIR="$SITE_DIR" WORK_DIR="$WORK_DIR" bash "$ROOT_DIR/scripts/finalize_html.sh"
test -s "$SITE_DIR/index.html"
test -s "$SITE_DIR/search-index.json"
test -s "$SITE_DIR/Book-NL.pdf"
test -s "$DIST_DIR/Book-NL-html.zip"
unzip -t "$DIST_DIR/Book-NL-html.zip" >/dev/null
echo "HTML site preflight and finalization smoke tests passed."
