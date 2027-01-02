#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

BUILD_DIR="${BUILD_DIR:-$ROOT_DIR/build}"
DIST_DIR="${DIST_DIR:-$ROOT_DIR/dist}"
PACKAGE_DIR="$BUILD_DIR/package"
LOG_DIR="$BUILD_DIR/logs"
MODE="${1:-all}"

case "$MODE" in
  all|main|package) ;;
  *)
    echo "Usage: $0 [all|main|package]" >&2
    exit 2
    ;;
esac

if [[ "$MODE" == "package" ]]; then
  if [[ ! -s "$DIST_DIR/Book-NL.pdf" || ! -s "$LOG_DIR/main.log" ]]; then
    echo "Package mode requires a completed main PDF build and build/logs/main.log." >&2
    exit 1
  fi
  rm -rf "$PACKAGE_DIR"
  mkdir -p "$PACKAGE_DIR/chapters" "$LOG_DIR" "$DIST_DIR"
elif [[ "$MODE" == "main" ]]; then
  # Build HTML first so an Lwarp failure does not consume the full PDF build.
  # Preserve build/html-source and dist/html for the finalization step.
  rm -rf "$LOG_DIR" "$PACKAGE_DIR"
  rm -f "$DIST_DIR/Book-NL.pdf" "$DIST_DIR/Book-NL-chapters-and-appendices.zip" "$DIST_DIR/Book-NL-html.zip"
  mkdir -p "$LOG_DIR" "$PACKAGE_DIR/chapters" "$DIST_DIR"
else
  rm -rf "$BUILD_DIR" "$DIST_DIR"
  mkdir -p "$BUILD_DIR" "$DIST_DIR" "$PACKAGE_DIR/chapters" "$LOG_DIR"
fi

assert_pdf() {
  local pdf="$1"
  if [[ ! -s "$pdf" ]]; then
    echo "Expected a non-empty PDF at: $pdf" >&2
    exit 1
  fi
  if [[ "$(head -c 5 "$pdf")" != "%PDF-" ]]; then
    echo "File is not a valid PDF: $pdf" >&2
    exit 1
  fi
}

compile_tex() {
  local source="$1"
  local destination="$2"
  local source_dir
  local filename
  local stem
  local output_dir
  local pdf_path
  local log_path

  source_dir="$(dirname "$source")"
  filename="$(basename "$source")"
  stem="${filename%.tex}"
  # One output directory per source, so parallel builds never share files.
  output_dir="$BUILD_DIR/tex/$source_dir"
  [[ "$source" == "main.tex" ]] || output_dir="$output_dir/$stem"
  pdf_path="$output_dir/$stem.pdf"
  log_path="$output_dir/$stem.log"

  mkdir -p "$output_dir" "$(dirname "$destination")" "$LOG_DIR/$source_dir"

  echo "::group::XeLaTeX: $source"
  local quiet_args=()
  # Suppress transient warnings printed by intermediate latexmk passes only.
  # The final .log is retained and reported below, so real warnings stay visible.
  [[ "$source" == "main.tex" ]] && quiet_args=(-silent)
  (
    # Keep the working directory at the project root so the master preamble,
    # class files, images, bibliography, and shared fragments resolve with
    # the same root-relative paths for both the full book and subfiles.
    cd "$ROOT_DIR"
    latexmk \
      "${quiet_args[@]}" \
      -xelatex \
      -outdir="$output_dir" \
      -interaction=nonstopmode \
      -halt-on-error \
      -file-line-error \
      "$source" </dev/null
  )
  echo "::endgroup::"

  assert_pdf "$pdf_path"
  if [[ ! -s "$log_path" ]]; then
    echo "Expected a XeLaTeX log at: $log_path" >&2
    exit 1
  fi

  cp "$pdf_path" "$destination"
  cp "$log_path" "$LOG_DIR/$source_dir/$stem.log"

  # Remove auxiliary files from the isolated output directory while keeping
  # the compiled PDF and saved diagnostic log.
  latexmk -c -outdir="$output_dir" "$source" >/dev/null
}

# Compile source/destination pairs, JOBS at a time. A failure prints that
# file's log and fails the build after the running jobs finish.
JOBS="${JOBS:-$(nproc)}"
compile_all() {
  local source destination console failed="$BUILD_DIR/failed.txt"
  : > "$failed"
  while (( $# )); do
    source="$1" destination="$2"
    shift 2
    console="$LOG_DIR/$(echo "$source" | tr '/ ' '__').console"
    mkdir -p "$LOG_DIR"
    {
      if ! (set -e; compile_tex "$source" "$destination") > "$console" 2>&1; then
        echo "$source" >> "$failed"
        tail -n 60 "$console"
      else
        echo "Compiled $source"
      fi
    } &
    while (( $(jobs -rp | wc -l) >= JOBS )); do wait -n || true; done
  done
  wait
  if [[ -s "$failed" ]]; then
    echo "These files failed to compile:" >&2
    cat "$failed" >&2
    exit 1
  fi
}

validate_main_log() {
  local main_log="$LOG_DIR/main.log"
  if [[ ! -s "$main_log" ]]; then
    echo "Expected the complete-book XeLaTeX log at: $main_log" >&2
    exit 1
  fi

  if grep -n -E \
    'There were undefined references|(Citation|Reference) .*undefined|Label .* multiply defined' \
    "$main_log"; then
    echo "The complete book contains unresolved references/citations or duplicate labels." >&2
    exit 1
  fi
}

export BOOKNL_INCLUDES_READY=1
if [[ "$MODE" != "package" ]]; then
  echo "Generating chapter and appendix includes from the current LaTeX sources..."
  python3 scripts/generate_tex_includes.py "$ROOT_DIR" --output-dir "$ROOT_DIR/build"
  echo "Building the complete book..."
  compile_tex "main.tex" "$DIST_DIR/Book-NL.pdf"
fi

validate_main_log
python3 scripts/report_latex_diagnostics.py "$LOG_DIR/main.log"
assert_pdf "$DIST_DIR/Book-NL.pdf"

if [[ "$MODE" == "main" ]]; then
  echo "Main book PDF is ready for HTML generation: $DIST_DIR/Book-NL.pdf"
  exit 0
fi

echo "Building every numbered main-book chapter..."
mapfile -t MAIN_CHAPTERS < <(
  python3 scripts/generate_tex_includes.py "$ROOT_DIR" --list main
)
if [[ "${#MAIN_CHAPTERS[@]}" -eq 0 ]]; then
  echo "No numbered main-book chapter sources were found." >&2
  exit 1
fi

PAIRS=()
for source in "${MAIN_CHAPTERS[@]}"; do
  chapter_name="$(basename "${source%.tex}")"
  PAIRS+=("$source" "$PACKAGE_DIR/chapters/$chapter_name.pdf")
done

echo "Building each standalone appendix chapter/topic..."
mapfile -t APPENDIX_SOURCES < <(
  python3 scripts/generate_tex_includes.py "$ROOT_DIR" --list appendices
)
APPENDIX_COUNT=0
for source in "${APPENDIX_SOURCES[@]}"; do
  relative_path="${source#appendices/}"
  relative_stem="${relative_path%.tex}"
  PAIRS+=("$source" "$PACKAGE_DIR/appendices/chapters/$relative_stem.pdf")
  APPENDIX_COUNT=$((APPENDIX_COUNT + 1))
done

if [[ "$APPENDIX_COUNT" -eq 0 ]]; then
  echo "No standalone appendix chapter sources were found." >&2
  exit 1
fi

# The volumes retypeset every appendix a second and third time, so CI builds
# them only for releases (BUILD_VOLUMES=0 skips them).
mapfile -t APPENDIX_VOLUMES < <(
  python3 scripts/generate_tex_includes.py "$ROOT_DIR" --list volumes
)
# A "volume" file with a chapter of its own (Step 1) is that chapter: build it
# with the other chapters, always, so that it can be downloaded.
COMBINED=()
for source in "${APPENDIX_VOLUMES[@]}"; do
  if grep -qE '^[^%]*\\chapter\*?[[{]' "$source"; then
    relative_path="${source#appendices/}"
    PAIRS+=("$source" "$PACKAGE_DIR/appendices/chapters/${relative_path%.tex}.pdf")
    APPENDIX_COUNT=$((APPENDIX_COUNT + 1))
  else
    COMBINED+=("$source")
  fi
done
APPENDIX_VOLUMES=("${COMBINED[@]}")
[[ "${BUILD_VOLUMES:-1}" == "1" ]] || APPENDIX_VOLUMES=()
for source in "${APPENDIX_VOLUMES[@]}"; do
  volume_name="$(basename "${source%.tex}")"
  PAIRS+=("$source" "$PACKAGE_DIR/appendices/volumes/$volume_name.pdf")
done
echo "Compiling $(( ${#PAIRS[@]} / 2 )) standalone PDFs, $JOBS at a time..."
compile_all "${PAIRS[@]}"

cat > "$PACKAGE_DIR/README.txt" <<'PACKAGE_README'
Book NL — standalone PDF package

chapters/
  One PDF for each numbered main-book chapter.

appendices/chapters/
  Standalone appendix chapter/topic PDFs, preserving the source appendix
  directory structure.

appendices/volumes/
  One PDF for each LaTeX file matching *-volume.tex under appendices/.

The complete book, including front matter, main chapters, appendices,
bibliography, and index, is distributed separately as Book-NL.pdf.
PACKAGE_README

EXPECTED_PDFS=$((${#MAIN_CHAPTERS[@]} + APPENDIX_COUNT + ${#APPENDIX_VOLUMES[@]}))
ACTUAL_PDFS="$(find "$PACKAGE_DIR" -type f -name '*.pdf' | wc -l | tr -d ' ')"
if [[ "$ACTUAL_PDFS" -ne "$EXPECTED_PDFS" ]]; then
  echo "Package PDF count mismatch: expected $EXPECTED_PDFS, found $ACTUAL_PDFS." >&2
  exit 1
fi

# Publish the standalone package alongside the release artifacts. Keep the
# build/package tree for ZIP assembly and render review, and expose the same
# package contents at dist/package for the website publisher.
rm -rf "$DIST_DIR/package"
cp -a "$PACKAGE_DIR" "$DIST_DIR/package"

(
  cd "$BUILD_DIR"
  zip -q -r -0 "$DIST_DIR/Book-NL-chapters-and-appendices.zip" package
)
unzip -t "$DIST_DIR/Book-NL-chapters-and-appendices.zip"
assert_pdf "$DIST_DIR/Book-NL.pdf"
test -s "$DIST_DIR/Book-NL-chapters-and-appendices.zip"

# Rasterize every page from the complete book and every standalone PDF. The
# contact sheets are retained for visual review; full-size page renders are
# temporary so the CI artifact stays compact.
mapfile -t PACKAGE_PDFS < <(find "$PACKAGE_DIR" -type f -name '*.pdf' -print | sort)
if [[ "${#PACKAGE_PDFS[@]}" -eq 0 ]]; then
  echo "No standalone PDFs were produced for render validation." >&2
  exit 1
fi
if [[ "${RENDER_REVIEW:-1}" == "1" ]]; then
  python3 scripts/render_pdf_review.py \
  --output "$BUILD_DIR/render-review" \
  "$DIST_DIR/Book-NL.pdf" \
  "${PACKAGE_PDFS[@]}"
fi

echo
echo "Build package created successfully:"
echo "  $DIST_DIR/Book-NL.pdf"
echo "  $DIST_DIR/Book-NL-chapters-and-appendices.zip"
echo "  Main chapters: ${#MAIN_CHAPTERS[@]}"
echo "  Appendix chapter/topic PDFs: $APPENDIX_COUNT"
echo "  Appendix volumes: ${#APPENDIX_VOLUMES[@]}"
echo "  PDFs inside ZIP: $ACTUAL_PDFS"
