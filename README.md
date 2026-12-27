# Book NL

Book NL is a LaTeX textbook project prepared as a comprehensive study and reference guide for the Thai National Licence Examination 1 (NL1). It is built from modular chapter and appendix sources, with a shared bibliography and a customised kaobook template. The repository supports both a complete-book build and standalone PDFs for individual chapters and appendix volumes.

The book is an educational resource. Its printed notice explains its non-official status, limitations, and responsibility for clinical use.

## Build and editorial status

The source build version is **V0.4b** (recorded in the copyright page generated from `main.tex`). The GitHub Actions workflow is the release gate: it checks source formatting and HTML tooling, builds the HTML edition, compiles the complete book and standalone chapter/appendix PDFs, validates links and search, and rasterises every PDF page for render checks.

Automated compilation and rendering do not establish medical accuracy or source completeness. Uncertain transcribed fragments are marked inline as **Editorial query** items instead of being completed by guesswork. The outstanding source-reconciliation items are tracked in [`imported/source-manifest.md`](imported/source-manifest.md). In particular, the D3 answer list remains unverified, some source-image mappings still need editorial disposition, and the B2, B3, B8, and B11 main-book chapters remain outlines rather than complete teaching chapters. Treat those areas as known editorial gaps, not as validated content.

## The online edition

- The home page, chapter menu, and on-page contents are generated from the current LaTeX table of contents. Expand a chapter or section to reveal its child headings; the hierarchy follows the LaTeX part/chapter/section/subsection levels automatically.
- The printed table of contents can remain concise; the online edition uses the HTML build's TOC depth and renders every level present in that TOC as nested, expandable navigation.
- **Menu** (every page) opens the same generated chapter hierarchy. **Theme** switches light and dark mode.
- Add a main-book chapter as `chapters/chapter<number>.tex` with a real `\chapter{...}` command. The build discovers these files in numeric order; no include list in `main.tex` needs editing. Removing the source removes it from the next PDF/HTML build.
- Appendix volumes named `*-volume.tex` are discovered automatically. Within a volume folder, top-level chapter files containing `\chapter{...}` are included automatically and ordered by `\standaloneappendixchaptersetup{<letter>}{<number>}` when present, otherwise by filename. If a chapter owns nested subfiles, include them from that parent chapter as usual; the generator detects those references so the child files are not double-included. A new volume should use the same generated-manifest input pattern as the existing A–D volume files.
- Every build regenerates the TeX include manifests from the current source tree and creates the HTML output directory from scratch. The landing page, recursive chapter menu, breadcrumbs, previous/next links, search index, chapter-PDF links, and internal key-term links are then derived from the generated LaTeX output. Removed sources therefore leave no stale pages or navigation links. Ordinary chapter additions, removals, and renames do not require edits to the HTML adapter or navigation JavaScript.
- **Search** is ranked and tolerates typing errors; it covers headings, body text and index terms.
- Key terms mentioned in the prose are automatically linked to the most relevant unique chapter/section heading and its anchor. Ambiguous phrases that occur as headings on multiple pages are deliberately left unlinked rather than sent to an arbitrary destination; existing links, code, formulas, and headings are not rewritten.
- **Chapter PDFs** lists a separate download for each chapter. These are added in CI after `build_book.sh package`
  by `python3 scripts/publish_chapter_pdfs.py dist`.

## Editing a single chapter

Every chapter and appendix `.tex` file compiles on its own from the repository root:

```bash
latexmk -xelatex "chapters/chapter1.tex"
```

## Repository layout

## HTML edition

The project includes a responsive, chapter-navigable HTML edition intended for GitHub Pages:

- Intended public URL after successful deployment: https://natanon1234.github.io/Book-NL/
- Equations use MathJax; TikZ diagrams are exported as SVG; original PNG/JPEG figures, tables, bibliography, index, and internal cross-references are retained.
- The HTML adapter turns kaobook margin figures/tables and margin callouts into readable in-flow content, replaces margin-only chapter TOCs with web navigation, and renders margin citations inline.

Build it locally from the repository root (XeLaTeX, latexmk, Biber, MakeIndex, Lwarp, Poppler, and the project fonts are required):

```sh
bash scripts/build_html.sh
bash scripts/build_book.sh main
bash scripts/finalize_html.sh
bash scripts/build_book.sh package
```

The HTML conversion step creates `dist/html/main.html` from the LaTeX master document. Finalization reads the generated TOC, builds the landing page and recursive navigation, and writes `dist/html/index.html` and `dist/Book-NL-html.zip`. The build starts with a clean HTML output directory, then validates local links, page fragments, figures, TikZ SVGs, MathJax markup, document semantics, and representative book/custom-command content. GitHub Actions builds and validates both PDF and HTML on pushes and pull requests; publishing a GitHub Release attaches the deliverables and deploys the HTML edition to GitHub Pages. GitHub Pages must be configured under **Settings → Pages → Build and deployment → Source → GitHub Actions**. The workflow deploys the validated HTML directory after a successful push to `main` or a published GitHub Release; pull-request runs only build and validate the deliverables.


- `main.tex` — full book entry point; includes the planning and LaTeX-cookbook chapter and the combined appendix collection.
- `appendices/appendix-volume.tex` — combined appendix entry point; it collects the physiology, pharmacology, medical microbiology and immunology, and integrated topic-review volumes.
- `appendices/appendix 1-Physiology/physiology-volume.tex` — standalone physiology volume with chapters A1 and A2.
- `appendices/appendix 2-Pharmacology/pharmacology-volume.tex` — standalone pharmacology volume with chapters B1 and B2.
- `appendices/appendix 3-Medical Microbiology and Immunology/medical-microbiology-volume.tex` — standalone volume with chapters C1–C5 on bacteriology, virology, medical mycology, medical parasitology, and immune responses to bacterial infection.
- `appendices/appendix 4-Review Notes/review-notes-volume.tex` — standalone integrated review volume, Appendix D, containing chapters D1–D16.
- `appendices/appendix 5-Step 1 Basic Medical Sciences/step1-basic-medical-sciences-volume.tex` — Step 1 Basic Medical Sciences outline (B1--B11), the 300-question legacy distribution, the 2024 criteria update, and a crosswalk to the 2027 Part 1 table (Appendix E).
- `chapters/` — independently compilable main-book chapters, including the active planning and LaTeX-cookbook chapter `chapter0.tex`.
- `appendices/` — independently compilable appendix chapters and pharmacology topic files, plus standalone appendix volumes.
- `chapters/images/` — chapter figures; current B1 examples are `b1-expression-distribution-histogram.png` and `b1-gene-transcription-translation-diagram.png`.
- `appendices/appendix 1-Physiology/images/` and `appendices/appendix 2-Pharmacology/images/` — figures for their respective appendix chapters; the A1 membrane-transport figure is chapter-prefixed and descriptive.
- `template/part1a-table-rows.tex` — table-row fragment used by the cookbook chapter; it is not a standalone document.
- `main.bib` — bibliography database shared by the full book and standalone content files.
- `assets/` — active book-cover image and other book assets.
- `archive/unused-covers/` — unused cover designs, named with the `unused-` prefix; duplicates are identified as such.
- `imported/` — source inventory and staging location for the original Google Docs exports. The binary DOCX/ZIP bundle is inventoried but still requires Git LFS upload; see `imported/source-manifest.md`.
- `template/` — kaobook class/style support files and custom cover-page definitions.

## Local setup

Extract the complete ZIP archive and keep its directory structure intact. Compile from the project root (the folder containing `main.tex`). Its local folder name may be `Book-NL`, `Book NL`, or another name. The project relies on the adjacent `template/`, `chapters/`, `appendices/`, `assets/`, image folders, and bibliography files. The `archive/` folder holds unused cover designs and is not required for compilation.

The full book requires XeLaTeX, `latexmk`, Biber, MakeIndex, ZIP tools, the LaTeX packages used by the kaobook template, and these fonts. The all-PDF render check additionally uses Poppler utilities (`pdfinfo` and `pdftoppm`) and Python Pillow:

- `Noto Sans Condensed` and `Noto Sans Thai UI` are operating-system fonts. Install both families before compiling; installing only the Latin font causes a missing-font error when Thai text is processed.
- Latin Modern Mono and Latin Modern Math are TeX-distribution fonts. The project loads them by filename, so they do not need to be installed through the operating-system font manager.

Use a complete TeX distribution where possible: MacTeX on macOS or the full TeX Live scheme on Windows/Linux. Minimal installations may be missing `latexmk`, Biber, MakeIndex, Latin Modern, or LaTeX packages required by the template. MiKTeX can install missing packages when prompted, but ensure its package-on-demand option is enabled.

### macOS

- With Homebrew, install the fonts with `brew install --cask font-noto-sans font-noto-sans-thai-ui`.
- Alternatively, download the Noto Sans and Noto Sans Thai UI font families from Google Fonts, open the downloaded `.ttf` files in Font Book, and install them.
- Install MacTeX for XeLaTeX, `latexmk`, Biber, MakeIndex, and the template's LaTeX packages. If you use BasicTeX or another minimal TeX Live installation, install missing packages with `tlmgr`; at minimum, install the Latin Modern font packages with `sudo tlmgr install lm lm-math`.

### Windows

- Download the Noto Sans and Noto Sans Thai UI font families from Google Fonts and extract their archives.
- Select the `.ttf` files for both families, right-click, and choose **Install** (or **Install for all users**). Install the available font styles, including italic and bold variants.
- Install the full TeX Live distribution, or MiKTeX with XeLaTeX, `latexmk`, Biber, MakeIndex, and package-on-demand enabled. If Latin Modern fonts are missing, install TeX Live packages `lm` and `lm-math` with `tlmgr install lm lm-math`, or install those packages through MiKTeX Console. If MiKTeX prompts to install missing packages during compilation, allow it.

### Linux

Install a full TeX Live distribution, including XeLaTeX, `latexmk`, Biber, MakeIndex, and the template's LaTeX packages. Install both Noto font families for your user or system, then refresh the font cache if your distribution requires it.

After installing the Noto fonts, restart your editor or terminal so XeLaTeX can detect them, and confirm both family names appear in the system font manager. Check that the required TeX executables are on your `PATH`:

```sh
command -v xelatex latexmk biber makeindex kpsewhich
```

In Windows PowerShell, use `Get-Command xelatex, latexmk, biber, makeindex, kpsewhich`. Latin Modern fonts are provided by the TeX distribution, not the OS font manager. Check their availability with `kpsewhich lmmono10-regular.otf` and `kpsewhich latinmodern-math.otf`; each command should print a file path. If either returns no path, install the `lm` and `lm-math` packages using the TeX package manager for your distribution. On a standard MacTeX installation, prefix the `tlmgr` command with `sudo`.

Appendix and chapter files detect the master preamble when compiled from the Prism workspace root, the project root, or their own source folder. You can compile the open chapter directly; no editor compiler-path setting is required for standalone previews.

### Compile

Run commands from the project root (the folder containing `main.tex`, `main.bib`, `template/`, `chapters/`, and `appendices/`). Use XeLaTeX rather than pdfLaTeX because the project uses system fonts and Unicode text.

#### Build the complete book (recommended)

On macOS or Linux, open Terminal:

```sh
cd "/path/to/your/project-root"
python3 scripts/generate_tex_includes.py .
latexmk -cd -xelatex main.tex
```

On Windows, open PowerShell:

```powershell
Set-Location "C:\path\to\your\project-root"
python scripts/generate_tex_includes.py .
latexmk -cd -xelatex main.tex
```

`latexmk` is the recommended command for the final book. It reruns XeLaTeX until references settle and runs Biber and MakeIndex when the bibliography and index need updating. The finished PDF is `main.pdf` beside `main.tex`.

#### Manual full-book build

Use this only when you cannot use `latexmk`. Run these commands in order from the project root:

```sh
python3 scripts/generate_tex_includes.py .
xelatex main.tex
biber main
makeindex main.idx
xelatex main.tex
xelatex main.tex
```

The first XeLaTeX pass creates the files used by Biber and MakeIndex. Biber generates the bibliography, MakeIndex generates the subject index, and the final XeLaTeX passes include those outputs and resolve cross-references. The template loads `imakeidx` with `noautomatic`, so a single `xelatex main.tex` pass will not generate the index. Ensure XeLaTeX, Biber, and MakeIndex are available on your `PATH`.

The build writes `main.pdf` and temporary LaTeX files beside `main.tex`. The cover is unnumbered; the copyright page displays the build date and is page `i`, followed by the dedication page as `ii`. Front matter continues with lowercase Roman numerals, and the main text restarts at Arabic page `1`.

#### Build appendix volumes

Run these commands from the project root to compile the combined appendix collection or an individual volume:

- `latexmk -xelatex -outdir=build/appendices appendices/appendix-volume.tex`
- `latexmk -xelatex -outdir=build/physiology "appendices/appendix 1-Physiology/physiology-volume.tex"`
- `latexmk -xelatex -outdir=build/pharmacology "appendices/appendix 2-Pharmacology/pharmacology-volume.tex"`
- `latexmk -xelatex -outdir=build/medical-microbiology "appendices/appendix 3-Medical Microbiology and Immunology/medical-microbiology-volume.tex"`
- `latexmk -xelatex -outdir=build/review-notes "appendices/appendix 4-Review Notes/review-notes-volume.tex"`
- `latexmk -xelatex -outdir=build/step1-basic-medical-sciences "appendices/appendix 5-Step 1 Basic Medical Sciences/step1-basic-medical-sciences-volume.tex"`

The review-notes volume is Appendix D and contains chapters D1–D16. The 2027 examination-alignment volume is Appendix E and should be read as a navigation aid, not as a substitute for the official Table of Specification.

#### Preview individual chapters

For rapid previews, compile an individual chapter from the project root:

- `latexmk -xelatex -outdir=build chapters/chapter0.tex`
- `latexmk -xelatex -outdir=build "appendices/appendix 1-Physiology/01-physiology-foundations.tex"`
- `latexmk -xelatex -outdir=build "appendices/appendix 1-Physiology/02-membrane-transport-and-excitability.tex"`
- `latexmk -xelatex -outdir=build "appendices/appendix 2-Pharmacology/overview-of-pharmacology.tex"`
- `latexmk -xelatex -outdir=build "appendices/appendix 2-Pharmacology/01-pharmacokinetics.tex"`
- `latexmk -xelatex -outdir=build "appendices/appendix 2-Pharmacology/02-pharmacodynamics.tex"`
- `latexmk -xelatex -outdir=build "appendices/appendix 2-Pharmacology/02-safe-prescribing.tex"`
- `latexmk -xelatex -outdir=build "appendices/appendix 3-Medical Microbiology and Immunology/01-bacteriology.tex"`
- `latexmk -xelatex -outdir=build "appendices/appendix 3-Medical Microbiology and Immunology/02-virology.tex"`
- `latexmk -xelatex -outdir=build "appendices/appendix 3-Medical Microbiology and Immunology/03-medical-mycology.tex"`
- `latexmk -xelatex -outdir=build "appendices/appendix 3-Medical Microbiology and Immunology/04-medical-parasitology.tex"`
- `latexmk -xelatex -outdir=build "appendices/appendix 3-Medical Microbiology and Immunology/05-immunology-bacterial-infection.tex"`

The cookbook chapter uses self-contained TikZ examples, so it can be compiled to the build folder like other standalone chapters.

Appendix chapters use hierarchical labels A1–A2, B1–B2, C1–C5, D1–D16, and E1. Each chapter starts on a new page with its own margin table of contents. Pharmacokinetics and pharmacodynamics are separate topic files assembled into pharmacology chapter B1; each topic file can also be compiled alone with its wrapper chapter. Thai text can be entered directly; the configured Unicode script switching selects the Thai font automatically.

## Automated compilation and rendered-page validation

The same end-to-end pipeline used by CI can be run locally from the repository root. It includes the complete book, standalone main chapters, appendix topics, and all five individual appendix volumes:

```sh
bash scripts/build_book.sh
```

The script rebuilds the complete book, every numbered main-book chapter, each standalone appendix chapter/topic, the combined appendix collection, and all five individual appendix volumes. It then checks the generated PDFs, bibliography/reference log, package contents, and ZIP integrity.

**Note:** the script removes and recreates the local `build/` and `dist/` directories at the start of a run. Move any files you need to keep out of those folders first.

### Render review

After compilation, the renderer processes **every page of every generated PDF**, including the complete book and each standalone output. It uses Poppler to rasterize pages, then verifies that each rendered image is non-empty, decodes successfully, and has valid dimensions. The full-size temporary page images are discarded after verification.

The retained review output is:

- `dist/Book-NL.pdf` — the complete book.
- `dist/Book-NL-chapters-and-appendices.zip` — the standalone chapter/topic and appendix-volume PDFs.
- `build/logs/` — saved LaTeX logs for the compiled sources.
- `build/render-review/render-report.md` and `render-report.json` — per-PDF and whole-build page counts, validation results, and contact-sheet links.
- `build/render-review/contact-sheets/` — sequential previews of every rendered page, arranged in groups of up to 12 pages for quick visual inspection.

The contact sheets are a visual review aid: inspect them for missing content, unexpected blank pages, clipping, or layout shifts. Successful image decoding proves that the pages rendered; it does not establish the medical accuracy of the text or replace editorial review.

### GitHub Actions and storage

The workflow in `.github/workflows/book-build.yml` runs for pull requests targeting `main` and for pushes to `main` and published releases, and can also be started manually with `workflow_dispatch`. A push to `main` or a published release also deploys the HTML edition to GitHub Pages. It does not run on other branch pushes. Superseded runs for the same pull request are cancelled.

To keep Actions storage use modest, CI retains the compact contact sheets and render reports as an artifact for three days. The full PDF, ZIP, and HTML outputs are kept for 30 days because the release and Pages jobs download them.

## Step 1 Basic Medical Sciences (B1--B11) and current examination alignment

Appendix E uses the Step 1 Basic Medical Sciences structure in Medical Council Announcement 12/2555, Part 1A: B1 General Principles followed by B2--B11 organ-system domains. The latest Step 1 weighting is CMA Announcement 6/2567 (23 April 2024), which retains the 2012 competency framework, revises the Table of Specification distribution, and applies from examinations in July 2024 onward. The 300-question B1--B11 allocation is reproduced in Appendix E and confirmed by the November 2026 Step 1 examination notice.

A separate section records the transition to CMA Announcement 2/2569, the new 250-question NMLE Part 1 Table of Specification effective **1 January 2027**. That new Part 1 framework is broader than the Step 1 Basic Medical Sciences outline; it is included as a clearly separate transition reference, not as the replacement structure for the Step 1 textbook.

The existing chapter sequence is retained to avoid renumbering established labels and cross-references. Chapter 0 remains a separate drafting and planning chapter and has not been revised.

## Part 1A content-planning table

Chapter 0 remains in the drafting phase and has intentionally not been revised in this update. It currently presents a planning table based on the historical Part 1A outline in Medical Council Notification 12/2555. Topic rows live in `template/part1a-table-rows.tex` and follow the source numbering hierarchy and order (for example, B1, B1.1, then B1.1.1). The table uses the landscape page width and omits the source PDF page-number column. Its planning columns are competency/topic, weight, items, and author; weights, item counts, and author assignments are editorial fields rather than values stated in the notification. Row colors retain the source learning-priority distinctions. This historical draft table is not the new 2027 examination allocation. Appendix E distinguishes the 2012 Step 1 outline, the 2024 competency revision, and the 2027 Part 1 examination table.

## Website architecture and editing

The web edition is generated from the LaTeX sources; do not hand-edit files under dist/html/. Main authoring points:

- booknl.css controls typography, layout, responsive rules, dark mode, and callout styles.
- booknl-lwarp.sty is the adapter layer for custom LaTeX environments and commands.
- scripts/inject_site_nav.py and scripts/site.js generate shared navigation and reader controls.
- `scripts/index_terms.py` extracts every explicit key term from the main book, chapters, and appendices. `scripts/build_search.py` creates section-level records containing full body text and matched index terms; `scripts/search.js` ranks exact, prefix, substring, and typo-tolerant matches across the complete text, headings, and curated index terms.
- scripts/validate_html.py and the smoke tests check generated links, anchors, callouts, navigation, search, Thai text, and assets.

Edit the sources and regenerate the website; this keeps output reproducible and future changes reviewable.

## Clinical-correlation boxes

Use `clinicalcorrelation` for an in-text box. With no options, it uses the default “Clinical correlation” title and green colors. Override the title with `frametitle`, and set the body and title-bar colors with `backgroundcolor` and `frametitlebackgroundcolor`:

```latex
\begin{clinicalcorrelation}[
  frametitle={Clinical takeaway},
  backgroundcolor=RoyalBlue!12!White,
  frametitlebackgroundcolor=RoyalBlue!25!White
]
Connect the mechanism to a clinical finding.
\end{clinicalcorrelation}
```

Color values use `xcolor` syntax, so you can choose a named color or mix it with white to make a lighter fill. Set both background keys to keep the body and title bar coordinated.

For a margin box, `\marginclinicalcorrelation` takes the vertical offset first, then the same optional box-style keys, followed by the content in braces:

```latex
\marginclinicalcorrelation[.5cm][
  frametitle={Clinical takeaway},
  backgroundcolor=RoyalBlue!12!White,
  frametitlebackgroundcolor=RoyalBlue!25!White
]{Connect the mechanism to a clinical finding.}
```

Both optional arguments can be omitted; existing calls with only a vertical offset continue to work. See the box examples in `chapters/chapter0.tex` for default, title-only, color-only, and combined styling.
## Chapter templates

Start a new main-book chapter by copying `chapters/chapter-template.tex` to a numbered file in `chapters/`. It contains the shared `subfiles` wrapper, standalone setup, chapter heading, chapter label, and margin table of contents. Update the standalone chapter counter passed to `\standalonechaptersetup{...}` so compiling the chapter by itself gives the correct number; the current template uses `12`, so its standalone chapter is numbered 13. Add the new `\subfile{...}` to `main.tex` when it should appear in the complete book.

For appendices, copy the relevant `chapter-template.tex` within the Physiology, Pharmacology, or Medical Microbiology and Immunology directory. Their appendix groups are `A`, `B`, and `C`, respectively. Change the final numeric argument of `\standaloneappendixchaptersetup{A}{3}`, `{B}{3}`, or `{C}{6}` to the chapter number you want. If the chapter should appear in its appendix volume, add its filename to that volume's `\subfile` list. The templates are intentionally not included in any volume. Keep the source structure and filenames intact so the standalone wrappers can locate `main.tex` and shared assets.

`chapters/chapter0.tex` is the project's copyable LaTeX cookbook and an active planning chapter in the full book. It demonstrates the custom commands and visual conventions below; use the empty template for actual chapter content rather than editing the cookbook into a content chapter.

## Authoring cookbook and custom commands

### Chapter structure and headings

- Begin with `\chapter{...}`, then `\labch{key}` and `\margintoc`. The latter prints a local margin table of contents.
- Use `\section[Short contents title]{Full printed title}` when a long section needs a compact table-of-contents title. `\subsection` supports the same short-title pattern. Add `\labsec{key}` or `\labsubsec{key}` directly after the heading.
- `\addpart{...}` creates a part divider. For standalone source files, use the wrapper pattern in the chapter templates and preserve the `\ifSubfilesClassLoaded` conditional setup.

### Labels and cross-references

Custom label commands prepend a type-specific namespace to the key. Do not include that namespace in the argument:

| Element | Label command | Common reference commands |
| --- | --- | --- |
| Page | `\labpage{key}` | `\refpage{key}`, `\vrefpage{key}` |
| Part | `\labpart{key}` | `\arefpart{key}`, `\avrefpart{key}`, `\refpart{key}`, `\vrefpart{key}`, `\nrefpart{key}`, `\frefpart{key}` |
| Chapter | `\labch{key}` | `\refch{key}`, `\refchshort{key}`, `\vrefch{key}`, `\nrefch{key}`, `\frefch{key}` |
| Section | `\labsec{key}` | `\refsec{key}`, `\refsecshort{key}`, `\vrefsec{key}`, `\nrefsec{key}`, `\frefsec{key}` |
| Subsection | `\labsubsec{key}` | `\refsubsec{key}`, `\refsubsecshort{key}`, `\vrefsubsec{key}`, `\nrefsubsec{key}`, `\frefsubsec{key}` |
| Figure / table | `\labfig{key}`, `\labtab{key}` | `\reffig{key}`, `\reffigshort{key}`, `\vreffig{key}`, `\reftab{key}`, `\vreftab{key}` |
| Equation | `\labeq{key}` | `\refeq{key}`, `\refeqshort{key}`, `\vrefeq{key}` |
| Theorem-like item | `\labdef`, `\labassum`, `\labthm`, `\labprop`, `\lablemma`, `\labremark`, `\labexample`, `\labexercise` | Corresponding `\ref...` and `\vref...` commands, such as `\refdef{key}` and `\refthm{key}` |

For figures and tables, put the label immediately after `\caption` or `\captionof`; for equations and theorem-like blocks, put it inside the numbered environment. Compile enough times for references to resolve. Full helper definitions live in `template/kaorefs.sty`.

### Lists, tables, and figures

- Use ordinary `itemize`, `enumerate`, and `description` environments. The project styles nested bullets and removes excess list spacing by default.
- Use `booktabs` rules (`\toprule`, `\midrule`, `\bottomrule`) in tables. Prefer explicit `p{...}` column widths when cells contain prose. Use `\captionof{table}{...}` for a non-floating table and `\labtab{...}` after its caption.
- Store external graphics in the `images/` folder belonging to their content collection: `chapters/images/` for main-book chapters or the relevant appendix's `images/` folder. Prefix filenames with the chapter identifier (`chapter-0-`, `a1-`, `b1-`, etc.), followed by a concise lowercase, hyphen-separated description of the image. The active cover is `assets/book-cover-minimal-blue-medical-design.png`; unused cover designs are kept in `archive/unused-covers/` with filenames beginning `unused-`.
- Use `\includegraphics[width=\linewidth]{...}` for an external graphic and give it a descriptive `\caption{...}` followed by `\labfig{...}`. Write paths relative to the project root using `\booknlroot`, for example `\includegraphics[width=\linewidth]{\booknlroot chapters/images/chapter-0-example-diagram.png}`. TikZ is already loaded for native vector diagrams and custom shapes.
- `marginfigure` and `margintable` place compact content in the page margin. Keep their contents small enough to fit the margin width. `marginlisting` is provided for a short margin code listing.

### Page layouts and margin elements

- `\pagelayout{margin}` restores the normal text-plus-margin layout; `\pagelayout{wide}` removes the side margin area; `\pagelayout{fullwidth}` selects the full-width layout. Restore the desired layout after a local change.
- Wrap a rotated page in `landscape`. `widepar` extends a paragraph into the outside margin, `fullwidthpar` spans the page width, and `wideequation` wraps a numbered equation at the wider width. Avoid nesting width-changing layouts.
- `\marginnote[<vertical offset>]{...}` places an unnumbered margin note. `\sidenote{...}` creates a numbered sidenote. `\margintoc[<vertical offset>]` creates the chapter's local contents in the margin.

### Boxes and theorem environments

- `kaobox` is a general note box. `clinicalcorrelation` and `testcorrelation` provide the standard clinical and exam callouts. Each accepts the mdframed options such as `frametitle`, `backgroundcolor`, and `frametitlebackgroundcolor`.
- `\marginclinicalcorrelation[<vertical offset>][<box options>]{<body>}` creates a styled clinical box in the margin. `\margintestcorrelation[<vertical offset>]{<body>}` creates the standard test-correlation box in the margin.
- `kaocounter` is a numbered comment box; its counter resets by section.
- Available theorem environments are `theorem`, `proposition`, `lemma`, `corollary`, `definition`, `remark`, `example`, and `exercise`. Their styles and optional framed mode are defined in `template/kaotheorems.sty`.

### Citations and bibliography helpers

The project uses `biblatex` with Biber and the shared `main.bib`. Standard commands include `\cite`, `\parencite`, `\textcite`, and `\supercite`; optional postnotes use biblatex syntax, for example `\parencite[chap.~1]{Costanzo2014BRS}`. Custom margin citation commands are `\sidecite`, `\sidesupercite`, `\sidetextcite`, and `\sideparencite`. Each takes a bibliography key as its required final argument; optional leading arguments control the margin-note offset and citation prenote/postnote. Start with the simple form `\sidecite{Costanzo2014BRS}`. Citation command definitions and exact optional-argument handling are in `template/kaobiblio.sty`.

### Small typography helpers

The preamble defines `\invitro`, `\invivo`, `\cis`, `\trans`, `\etal`, `\denovo`, `\adhoc`, `\etcetera`, `\etc`, `\ie`, `\eg`, `\vs`, and `\cfr` for consistent italicized scientific phrases and abbreviations. `\hairsp` inserts a very small space. `\Command{...}`, `\Class{...}`, `\Package{...}`, `\Option{...}`, `\Environment{...}`, and `\Path{...}` typeset technical identifiers. `\blankpage` inserts a blank page, and `\na` provides an em dash for table cells; `\hangp{...}` and `\hangstar` are compact table-alignment helpers; `\monthyear` prints the current month and year. These definitions are in `template/kao.sty`.

For concrete, compilable examples of lists, TikZ shapes, tables, figures, margin content, boxes, equations, theorem environments, listings, citations, and cross-references, see `chapters/chapter0.tex`.

To compile the empty templates directly from the project root, use the same standalone XeLaTeX workflow as other chapter files:

```sh
latexmk -xelatex -outdir=build chapters/chapter-template.tex
latexmk -xelatex -outdir=build "appendices/appendix 1-Physiology/chapter-template.tex"
latexmk -xelatex -outdir=build "appendices/appendix 2-Pharmacology/chapter-template.tex"
```

The generated files go under `build/`; do not add template source files to the volume `\subfile` lists unless they are first copied and given real chapter content.

## Editing the website

See [docs/editing-the-website.md](docs/editing-the-website.md).
