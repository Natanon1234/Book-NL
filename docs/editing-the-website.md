# Editing the website

The site is generated; edit these sources, never the output in `dist/`.

| To change | Edit |
| --- | --- |
| Colours, fonts, spacing, dark mode, callout boxes | `booknl.css` (colour variables are in `:root`) |
| Menu, live breadcrumb trail, theme switch, contents column, keyboard shortcuts | `scripts/site.js` |
| Home page, title block, header/footer links, attribution, disclaimer, static breadcrumbs, previous/next | `scripts/inject_site_nav.py` |
| Search ranking, typo tolerance, spelling variants, abbreviations | `scripts/search.js` (`fold`, `SAME`) |
| Which terms search treats as key terms | `\index{...}` in the `.tex` files |
| How a LaTeX command or box appears on the web | `booknl-lwarp.sty` |

A new custom command or environment needs a web form in `booknl-lwarp.sty`
(inside `warpHTML`) and an example in `chapters/chapter0.tex`.

## Checks before pushing

```bash
python3 scripts/check_tex_formatting.py --base origin/main
python3 scripts/check_lwarp_compat.py
node scripts/test_search.js
python3 scripts/test_site_nav.py
python3 scripts/test_validate_html.py
python3 scripts/test_html_quality.py
python3 scripts/test_pdf_artifacts.py
python3 scripts/test_build_artifacts.py
python3 scripts/test_release_assets.py
python3 scripts/test_deployment.py --self-test
bash scripts/test_finalize_html.sh
python3 scripts/normalise_index.py   # report duplicate index keys; --write merges them
```

The full web build needs `lwarpmk`; GitHub Actions runs it on every pull request.

The new checks are additive to the original gates:

- `validate_html.py` keeps checking page presence, local links, fragments, navigation, and search-index coverage.
- `validate_html_quality.py` adds UTF-8, document semantics, unique IDs, ARIA targets, accessible controls and links, safe URL schemes, and decoded image/SVG checks.
- `validate_pdf_artifacts.py` checks PDF metadata, geometry, encryption, font embedding, selectable text and raster output. The PR build also renders every page of every packaged PDF.
- `validate_build_artifacts.py` checks ZIP safety, CRCs, exact file lists and byte-for-byte parity between archives and their build directories.
- `verify_release_assets.py` checks that the uploaded release files match the validated build outputs; the Pages smoke test checks every search-indexed page and fragment.

For a completed build, the output-level checks can be run with:

```bash
python3 scripts/validate_html.py dist/html
python3 scripts/validate_html_quality.py dist/html
python3 scripts/validate_pdf_artifacts.py dist/Book-NL.pdf
python3 scripts/validate_build_artifacts.py dist
```
