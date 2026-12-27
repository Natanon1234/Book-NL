# Preflight checks

`python3 scripts/preflight.py` takes seconds and needs no TeX: missing images and
files, undefined or duplicate labels, unknown citations, unbalanced braces and
environments, and broken commands.

`bash scripts/preflight_latex.sh` then makes one XeLaTeX pass over the book (set
`BASE_REF=origin/main` to also compile the chapters you changed).

CI runs both before the long builds.
