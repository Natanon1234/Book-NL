#!/usr/bin/env bash
# One XeLaTeX pass without writing a PDF: finds TeX errors, missing packages and
# memory limits in minutes, before the long HTML and PDF builds.
# With BASE_REF set, changed chapters are also compiled on their own.
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
OUT_DIR="${OUT_DIR:-$ROOT_DIR/build/preflight}"
rm -rf "$OUT_DIR"
# main.tex reads chapter lists and settings generated from the source files.
python3 scripts/generate_tex_includes.py "$ROOT_DIR" --output-dir "$ROOT_DIR/build" >/dev/null

pass() {
  local source="$1" out="$OUT_DIR/$(echo "${1%.tex}" | tr '/ ' '__')"
  mkdir -p "$out"
  echo "Checking $source"
  # Compile in the file's own folder, as an editor does.
  if ! (cd "$(dirname "$source")" && timeout --foreground "${STEP_TIMEOUT:-900}" \
      xelatex -no-pdf -interaction=nonstopmode -halt-on-error -file-line-error \
      -output-directory="$out" "$(basename "$source")") </dev/null >"$out/console.log" 2>&1; then
    echo "::error file=$source::LaTeX pass failed"
    grep -a -E -A6 '^!|^[^ ]+\.tex:[0-9]+:|capacity exceeded' "$out/console.log" | head -n 40 || true
    grep -a 'BOOKNL MARGINPAR DEBUG' "$out/console.log" | tail -n 60 || true
    tail -n 15 "$out/console.log"
    return 1
  fi
  # Glyphs the fonts lack print as blanks without failing the build.
  grep -a -h 'Missing character' "$out"/*.log | sort | uniq -c | head -n 20 || true
}

pass main.tex

failed=0
if [[ -n "${BASE_REF:-}" ]]; then
  while IFS= read -r -d '' source; do
    [[ -f "$source" ]] && grep -q '^[[:space:]]*\\documentclass' "$source" || continue
    [[ "$source" == "main.tex" ]] && continue
    # These two compile only from an appendix folder; test_single_chapter.sh tests copies.
    [[ "$source" == appendices/*-template.tex ]] && continue
    pass "$source" || failed=1
  done < <(git diff --name-only -z --diff-filter=AMR "$BASE_REF...HEAD" -- 'chapters/*.tex' 'appendices/*.tex')
fi
exit "$failed"
