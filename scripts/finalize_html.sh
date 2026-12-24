#!/usr/bin/env bash
set -Eeuo pipefail
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
DIST_DIR="${DIST_DIR:-$ROOT_DIR/dist}"
SITE_DIR="${SITE_DIR:-$DIST_DIR/html}"
WORK_DIR="${WORK_DIR:-$ROOT_DIR/build/html-source}"
PREFLIGHT_ONLY="${PREFLIGHT_ONLY:-0}"

if [[ ! -s "$SITE_DIR/main.html" ]]; then
  echo "Lwarp output is missing: $SITE_DIR/main.html" >&2
  exit 1
fi

if [[ "$PREFLIGHT_ONLY" == "1" ]]; then
  # The placeholder permits validation of every HTML/PDF link before the
  # expensive main PDF build. It is removed before this step exits.
  printf 'Temporary PDF link placeholder; replaced after the main PDF build.\n' > "$SITE_DIR/Book-NL.pdf"
elif [[ -s "$DIST_DIR/Book-NL.pdf" ]]; then
  cp "$DIST_DIR/Book-NL.pdf" "$SITE_DIR/Book-NL.pdf"
else
  echo "The complete PDF is missing: $DIST_DIR/Book-NL.pdf" >&2
  exit 1
fi

if [[ "$PREFLIGHT_ONLY" != "1" && -s "$WORK_DIR/main_html.pdf" ]]; then
  cp "$WORK_DIR/main_html.pdf" "$SITE_DIR/Book-NL-web-render.pdf"
fi
cp "$SITE_DIR/main.html" "$SITE_DIR/index.html"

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

if [[ "$PREFLIGHT_ONLY" == "1" ]]; then
  rm -f "$SITE_DIR/Book-NL.pdf"
  echo "HTML structure preflight passed; temporary PDF placeholder removed."
  exit 0
fi

rm -f "$DIST_DIR/Book-NL-html.zip"
(cd "$DIST_DIR" && zip -q -r -0 Book-NL-html.zip html)
unzip -t "$DIST_DIR/Book-NL-html.zip" >/dev/null
test -s "$DIST_DIR/Book-NL-html.zip"
echo "HTML edition built and validated: $SITE_DIR/index.html"
