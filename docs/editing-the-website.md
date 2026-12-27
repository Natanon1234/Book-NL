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
bash scripts/test_finalize_html.sh
python3 scripts/normalise_index.py   # report duplicate index keys; --write merges them
```

The full web build needs `lwarpmk`; GitHub Actions runs it on every pull request.
