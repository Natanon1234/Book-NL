#!/usr/bin/env bash
# A chapter must compile on its own straight after cloning: in its own folder,
# with no generated files, no fonts installed and no settings. Compiles copies of
# the three templates and one real chapter, or the files given.
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TEMP="$(mktemp -d)"
trap 'rm -rf "$TEMP"' EXIT
CLONE="$TEMP/clone"
mkdir "$CLONE"
tar -C "$ROOT_DIR" --exclude=./.git --exclude=./build --exclude=./dist --exclude=./archive -cf - . | tar -C "$CLONE" -xf -
cd "$CLONE"

if (( $# )); then
  SOURCES=("$@")
else
  appendix="$(dirname "$(find appendices -name '*-volume.tex' -path '*/appendix 1-*' | head -n 1)")"
  cp chapters/chapter-template.tex chapters/chapter99.tex
  cp appendices/chapter-template.tex "$appendix/new-topic.tex"
  volume="appendices/appendix 99-New Appendix"
  mkdir "$volume"
  cp appendices/volume-template.tex "$volume/my-appendix-volume.tex"
  cp appendices/chapter-template.tex "$volume/01-first-topic.tex"
  SOURCES=(chapters/chapter99.tex "$appendix/new-topic.tex" "$volume/my-appendix-volume.tex" chapters/chapter7.tex)
fi

compile() {
  local source="$1" copy="$TEMP/$2" name
  cp -al "$CLONE" "$copy"  # two chapters in one folder would share temporary files
  name="$(basename "${source%.tex}")"
  # A whole appendix takes its chapter list from this script, which .latexmkrc runs.
  if [[ "$source" == *-volume.tex ]]; then python3 "$copy/scripts/generate_tex_includes.py" "$copy" --output-dir "$copy/build" >/dev/null; fi
  cd "$copy/$(dirname "$source")"
  if ! timeout --foreground "${STEP_TIMEOUT:-600}" \
      latexmk -norc -xelatex -interaction=nonstopmode -file-line-error "$name.tex" </dev/null >"$name.console" 2>&1; then
    echo "::error file=$source::does not compile on its own"
    grep -a -E -A6 '^!|^[^ ]+\.tex:[0-9]+:' "$name.console" | head -n 40 || true
    return 1
  fi
  if grep -a -E 'File .* not found|Missing character|Citation .* undefined' "$name.log"; then
    echo "::error file=$source::compiles, but something is missing from the PDF"
    return 1
  fi
  echo "$source compiles on its own"
}

jobs=()
for source in "${SOURCES[@]}"; do compile "$source" "${#jobs[@]}" & jobs+=($!); done
failed=0
for job in "${jobs[@]}"; do wait "$job" || failed=1; done
exit "$failed"
