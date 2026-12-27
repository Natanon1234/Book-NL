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
bash scripts/check_source.sh
```

This runs the formatting check and every test that needs no TeX. GitHub runs it on every pull request, then builds the whole book. `python3 scripts/normalise_index.py` reports index terms spelt in two ways, and `--write` merges them.

What each check covers:

- `validate_html.py` keeps checking page presence, local links, fragments, navigation, and search-index coverage.
- `validate_html_quality.py` adds UTF-8, document semantics, unique IDs, ARIA targets, accessible controls and links, safe URL schemes, and decoded image/SVG checks.
- `validate_pdf_artifacts.py` checks PDF metadata, geometry, encryption, font embedding, selectable text and raster output. Release builds also render every page.
- `validate_build_artifacts.py` checks ZIP safety, CRCs, exact file lists and byte-for-byte parity between archives and their build directories.
- `verify_release_assets.py` checks that the uploaded release files match the validated build outputs; the Pages smoke test checks every search-indexed page and fragment.

For a completed build, the output-level checks can be run with:

```bash
python3 scripts/validate_html.py dist/html
python3 scripts/validate_html_quality.py dist/html
python3 scripts/validate_pdf_artifacts.py dist/Book-NL.pdf
python3 scripts/validate_build_artifacts.py dist
```
