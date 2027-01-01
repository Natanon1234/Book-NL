#!/usr/bin/env bash
set -Eeuo pipefail
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
TEST_DIR="$(mktemp -d /tmp/booknl-finalize-smoke.XXXXXX)"
trap 'rm -rf "$TEST_DIR"' EXIT
DIST_DIR="$TEST_DIR/dist"
SITE_DIR="$DIST_DIR/html"
WORK_DIR="$TEST_DIR/build/html-source"
mkdir -p "$SITE_DIR/main-images" "$SITE_DIR/appendices/review" "$WORK_DIR"
cat > "$SITE_DIR/main.html" <<'HTML'
<!doctype html><html lang="en"><head><title>Comprehensive Content Guide</title><link rel="stylesheet" href="booknl.css"></head>
<body><section class="textbody"><main><h1>Comprehensive Content Guide</h1><p>Preface and General Principles of Medicine.</p>
<p>Clinical correlation. Test correlation. Concentration.</p>
<aside class="booknl-callout booknl-callout-clinical" role="note"><div class="booknl-callout-title">Clinical correlation</div><div class="booknl-callout-body"><p>Clinical example body and Thai marks: กิ่ กุ้ เกี๊ยะ</p></div></aside>
<aside class="booknl-callout booknl-callout-exam" role="note"><div class="booknl-callout-title">Test correlation</div><div class="booknl-callout-body"><p>Exam example body.</p></div></aside>
<aside class="booknl-callout booknl-callout-note" role="note"><div class="booknl-callout-title">General note</div><div class="booknl-callout-body"><p>Note example body.</p></div></aside>
<aside class="booknl-marginnote" role="note">Margin note example body.</aside>
<aside class="booknl-marginnote booknl-marginlisting"><pre>\includegraphics{diagram.png}</pre></aside>
<p>ภาษาไทย MathJax \(x^2+y^2\).</p>
<nav class="toc">
<a href="chapter1.html#chapter1" class="tocchapter" ><span class="sectionnumber">D1</span>&#x2003;General Principles of Medicine</a>
<a href="chapter1.html#s1" class="tocsection" ><span class="sectionnumber">1</span>&#x2003;Cells</a>
<a href="chapter1.html#membrane" class="tocsection" ><span class="sectionnumber">2</span>&#x2003;Cell Membrane</a>
<a href="chapter2.html#chapter2" class="tocchapter" ><span class="sectionnumber">D2</span>&#x2003;Heart</a>
</nav>
<img src="main-images/diagram.svg" alt="Example diagram"></main></section></body></html>
HTML
cat > "$SITE_DIR/chapter1.html" <<'HTML'
<!doctype html><html lang="en"><head><title>x</title><link rel="stylesheet" href="booknl.css"></head>
<body><main class="bodycontainer"><h1>main</h1><h3 id="chapter1"><span class="sectionnumber">D1&#x2003;</span>General Principles of Medicine</h3><p>Clinical correlation and test correlation in chapter text.</p>
<h4 id="s1"><span class="sectionnumber">1&#x2003;</span>Cells</h4><p>Organelle \(\rightarrow \) cell \
(\rightarrow \) tissue ภาษาไทย</p><h4 id="membrane"><span class="sectionnumber">2&#x2003;</span>Cell Membrane</h4><p>The cell membrane maintains the cell boundary.</p><a href="index.html">Contents</a></main></body></html>
HTML
cat > "$SITE_DIR/chapter2.html" <<'HTML'
<!doctype html><html lang="en"><head><title>x</title><link rel="stylesheet" href="booknl.css"></head>
<body><main class="bodycontainer"><h3 id="chapter2"><span class="sectionnumber">D2&#x2003;</span>Heart</h3><p><b>Cardiac</
b> output. The cell membrane regulates transport.</p></main></body></html>
HTML
cat > "$SITE_DIR/appendices/review/review.html" <<'HTML'
<!doctype html><html lang="en"><head><title>Nested review</title><link rel="stylesheet" href="../../booknl.css"></head>
<body><main class="bodycontainer"><h1 id="review">Nested review</h1><p>Renal function.</p><a href="../../index.html">Contents</a></main></body></html>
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
grep -q 'class="title-block"' "$SITE_DIR/main.html"
! grep -q 'book-cover-minimal-blue-medical-design' "$SITE_DIR/main.html"
grep -q 'class="site-header"' "$SITE_DIR/404.html"
grep -q 'src="site.js" defer' "$SITE_DIR/404.html"
grep -q 'href="index.html"' "$SITE_DIR/404.html"
grep -q 'class="site-header"' "$SITE_DIR/search.html"
grep -q 'href="index.html"' "$SITE_DIR/search.html"
grep -q 'src="site.js" defer' "$SITE_DIR/search.html"
grep -q 'D1.1' "$SITE_DIR/chapter1.html"
grep -q 'class="key-term-link" href="chapter1.html#membrane">cell membrane</a>' "$SITE_DIR/chapter2.html"
grep -q '<b>Cardiac</b> output' "$SITE_DIR/chapter2.html"
grep -q '<title>D1 General Principles of Medicine' "$SITE_DIR/chapter1.html"
grep -q 'rel="next" href="chapter2.html"' "$SITE_DIR/chapter1.html"
grep -q 'Organelle → cell' "$SITE_DIR/chapter1.html"
grep -q '^→ tissue' "$SITE_DIR/chapter1.html"
! grep -q '<h1>main</h1>' "$SITE_DIR/chapter1.html"
grep -q '"url":"chapter1.html#s1"' "$SITE_DIR/search-index.json"
grep -q '"url":"appendices/review/review.html#review"' "$SITE_DIR/search-index.json"
grep -q 'href="../../index.html"' "$SITE_DIR/appendices/review/review.html"
grep -q 'src="../../site.js" defer' "$SITE_DIR/appendices/review/review.html"
grep -q '<nav class="crumbs" aria-label="Breadcrumb"><ol>' "$SITE_DIR/chapter1.html"
grep -q '<meta charset="utf-8">' "$SITE_DIR/main.html"
grep -q '<meta charset="utf-8">' "$SITE_DIR/chapter1.html"
grep -q '<meta charset="utf-8">' "$SITE_DIR/chapter2.html"
grep -q '<meta charset="utf-8">' "$SITE_DIR/appendices/review/review.html"
grep -q '<span aria-current="page">D1 General Principles of Medicine</span>' "$SITE_DIR/chapter1.html"
grep -q '<a href="https://github.com/Natanon1234">Natanon Kittimongkolsuk</a>' "$SITE_DIR/chapter1.html"
grep -q 'CC-BY-SA licence' "$SITE_DIR/chapter1.html"
grep -q 'Please check the accuracy and quality of content before using this as a source' "$SITE_DIR/chapter1.html"
grep -q 'mailto:natanonkitti@gmail.com' "$SITE_DIR/chapter1.html"
grep -q 'href="https://creativecommons.org/licenses/by-sa/4.0/"' "$SITE_DIR/chapter1.html"
grep -q 'href="https://github.com/Natanon1234/Book-NL/issues/new"' "$SITE_DIR/chapter1.html"
grep -q 'Check doses and management against current guidelines' "$SITE_DIR/chapter1.html"
test -s "$SITE_DIR/search-index.json"
test -s "$SITE_DIR/Book-NL.pdf"
test -s "$DIST_DIR/Book-NL-html.zip"
unzip -t "$DIST_DIR/Book-NL-html.zip" >/dev/null
echo "HTML site preflight and finalization smoke tests passed."

grep -q 'class="booknl-callout booknl-callout-clinical"' "$SITE_DIR/main.html"
grep -q 'class="booknl-callout booknl-callout-exam"' "$SITE_DIR/main.html"
grep -q 'class="booknl-callout booknl-callout-note"' "$SITE_DIR/main.html"
grep -q 'class="booknl-marginnote"' "$SITE_DIR/main.html"
grep -q 'class="booknl-marginnote booknl-marginlisting"' "$SITE_DIR/main.html"

expect_validation_failure() {
  local expected="$1"
  local log="$2"
  if python3 "$ROOT_DIR/scripts/validate_html.py" "$SITE_DIR" >"$log" 2>&1; then
    echo "Expected HTML validator failure containing: $expected" >&2
    exit 1
  fi
  if ! grep -Fq "$expected" "$log"; then
    cat "$log" >&2
    echo "HTML validator failed for the wrong reason; expected: $expected" >&2
    exit 1
  fi
}

cp "$SITE_DIR/search-index.json" "$TEST_DIR/search-index.good.json"
python3 - "$SITE_DIR/search-index.json" <<'PY'
import json, sys
from pathlib import Path
path = Path(sys.argv[1])
documents = json.loads(path.read_text(encoding="utf-8"))
documents[0]["url"] = "../outside-the-site.html"
path.write_text(json.dumps(documents), encoding="utf-8")
PY
expect_validation_failure "Resource escapes the published site" "$TEST_DIR/escape.log"
cp "$TEST_DIR/search-index.good.json" "$SITE_DIR/search-index.json"

python3 - "$SITE_DIR/search-index.json" <<'PY'
import json, sys
from pathlib import Path
path = Path(sys.argv[1])
documents = json.loads(path.read_text(encoding="utf-8"))
documents[0]["url"] = "chapter1.html#missing-preflight-anchor"
path.write_text(json.dumps(documents), encoding="utf-8")
PY
expect_validation_failure "Search index points to a missing fragment" "$TEST_DIR/fragment.log"
cp "$TEST_DIR/search-index.good.json" "$SITE_DIR/search-index.json"

cp "$SITE_DIR/chapter1.html" "$TEST_DIR/chapter1.good.html"
python3 - "$SITE_DIR/chapter1.html" <<'PY'
import sys
from pathlib import Path
path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
text = text.replace("</body>", '<a href="missing-preflight-target.html">broken link probe</a></body>', 1)
path.write_text(text, encoding="utf-8")
PY
expect_validation_failure "broken local HTML/CSS resources" "$TEST_DIR/broken-link.log"
cp "$TEST_DIR/chapter1.good.html" "$SITE_DIR/chapter1.html"
echo "Negative preflight checks correctly rejected site traversal, missing anchors, and broken local links."
