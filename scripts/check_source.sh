#!/usr/bin/env bash
# Quick checks of the source, scripts and tests. No TeX needed; takes a few seconds.
set -Eeuo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

python3 scripts/check_tex_formatting.py --base "${1:-origin/main}"
python3 scripts/check_lwarp_compat.py
python3 scripts/generate_tex_includes.py
python3 scripts/preflight.py   # missing files, broken references, syntax
for test in scripts/test_*.py; do
  arguments=()
  [[ "$test" == */test_deployment.py ]] && arguments=(--self-test)
  echo "$test"
  python3 "$test" "${arguments[@]}"
done
for script in scripts/*.sh; do bash -n "$script"; done
node --check scripts/search.js
node --check scripts/site.js
node scripts/test_search.js scripts/search.js
bash scripts/test_finalize_html.sh
