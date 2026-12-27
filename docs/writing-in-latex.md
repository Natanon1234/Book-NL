# Writing in LaTeX

`chapters/chapter0.tex` holds a working example of everything below.

## Chapter structure

- Begin with `\chapter{...}`, then `\labch{key}` and `\margintoc`, which prints the contents of the chapter in the margin.
- Use `\section[Short title]{Full title}` when a long heading needs a shorter form in the contents. Put `\labsec{key}` or `\labsubsec{key}` directly after the heading.
- `\addpart{...}` starts a part of the book.
- Put `\index{term}` at the first mention of each key term in a section. The website's search uses the same terms.

## Labels and cross-references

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

## Lists, tables, and figures

- Use ordinary `itemize`, `enumerate`, and `description` environments. The project styles nested bullets and removes excess list spacing by default.
- Use `booktabs` rules (`\toprule`, `\midrule`, `\bottomrule`) in tables. Prefer explicit `p{...}` column widths when cells contain prose. Use `\captionof{table}{...}` for a non-floating table and `\labtab{...}` after its caption.
- Store external graphics in the `images/` folder belonging to their content collection: `chapters/images/` for main-book chapters or the relevant appendix's `images/` folder. Prefix filenames with the chapter identifier (`chapter-0-`, `a1-`, `b1-`, etc.), followed by a concise lowercase, hyphen-separated description of the image. The active cover is `assets/book-cover-minimal-blue-medical-design.png`; unused cover designs are kept in `archive/unused-covers/` with filenames beginning `unused-`.
- Use `\includegraphics[width=\linewidth]{...}` for an external graphic and give it a descriptive `\caption{...}` followed by `\labfig{...}`. Write paths relative to the project root using `\booknlroot`, for example `\includegraphics[width=\linewidth]{\booknlroot chapters/images/chapter-0-example-diagram.png}`. TikZ is already loaded for native vector diagrams and custom shapes.
- `marginfigure` and `margintable` place compact content in the page margin. Keep their contents small enough to fit the margin width. `marginlisting` is provided for a short margin code listing.

## Page layouts and margin elements

- `\pagelayout{margin}` restores the normal text-plus-margin layout; `\pagelayout{wide}` removes the side margin area; `\pagelayout{fullwidth}` selects the full-width layout. Restore the desired layout after a local change.
- Wrap a rotated page in `landscape`. `widepar` extends a paragraph into the outside margin, `fullwidthpar` spans the page width, and `wideequation` wraps a numbered equation at the wider width. Avoid nesting width-changing layouts.
- `\marginnote[<vertical offset>]{...}` places an unnumbered margin note. `\sidenote{...}` creates a numbered sidenote. `\margintoc[<vertical offset>]` creates the chapter's local contents in the margin.

## Boxes and theorem environments

- `kaobox` is a general note box. `clinicalcorrelation` and `testcorrelation` provide the standard clinical and exam callouts. Each accepts the mdframed options such as `frametitle`, `backgroundcolor`, and `frametitlebackgroundcolor`.
- `\marginclinicalcorrelation[<vertical offset>][<box options>]{<body>}` creates a styled clinical box in the margin. `\margintestcorrelation[<vertical offset>]{<body>}` creates the standard test-correlation box in the margin.
- `kaocounter` is a numbered comment box; its counter resets by section.
- Available theorem environments are `theorem`, `proposition`, `lemma`, `corollary`, `definition`, `remark`, `example`, and `exercise`. Their styles and optional framed mode are defined in `template/kaotheorems.sty`.

## Citations and bibliography helpers

The project uses `biblatex` with Biber and the shared `main.bib`. Standard commands include `\cite`, `\parencite`, `\textcite`, and `\supercite`; optional postnotes use biblatex syntax, for example `\parencite[chap.~1]{Costanzo2014BRS}`. Custom margin citation commands are `\sidecite`, `\sidesupercite`, `\sidetextcite`, and `\sideparencite`. Each takes a bibliography key as its required final argument; optional leading arguments control the margin-note offset and citation prenote/postnote. Start with the simple form `\sidecite{Costanzo2014BRS}`. Citation command definitions and exact optional-argument handling are in `template/kaobiblio.sty`.

## Small typography helpers

The preamble defines `\invitro`, `\invivo`, `\cis`, `\trans`, `\etal`, `\denovo`, `\adhoc`, `\etcetera`, `\etc`, `\ie`, `\eg`, `\vs`, and `\cfr` for consistent italicised scientific phrases and abbreviations. `\hairsp` inserts a very small space. `\Command{...}`, `\Class{...}`, `\Package{...}`, `\Option{...}`, `\Environment{...}`, and `\Path{...}` typeset technical identifiers. `\blankpage` inserts a blank page, and `\na` provides an em dash for table cells; `\hangp{...}` and `\hangstar` are compact table-alignment helpers; `\monthyear` prints the current month and year. These definitions are in `template/kao.sty`.

For concrete, compilable examples of lists, TikZ shapes, tables, figures, margin content, boxes, equations, theorem environments, listings, citations, and cross-references, see `chapters/chapter0.tex`.

## Clinical-correlation boxes in detail

Use `clinicalcorrelation` for an in-text box. With no options, it uses the default “Clinical correlation” title and green colours. Override the title with `frametitle`, and set the body and title-bar colours with `backgroundcolor` and `frametitlebackgroundcolor`:

```latex
\begin{clinicalcorrelation}[
  frametitle={Clinical takeaway},
  backgroundcolor=RoyalBlue!12!White,
  frametitlebackgroundcolor=RoyalBlue!25!White
]
Connect the mechanism to a clinical finding.
\end{clinicalcorrelation}
```

Colour values use `xcolor` syntax, so you can choose a named colour or mix it with white to make a lighter fill. Set both background keys to keep the body and title bar matched.

For a margin box, `\marginclinicalcorrelation` takes the vertical offset first, then the same optional box-style keys, followed by the content in braces:

```latex
\marginclinicalcorrelation[.5cm][
  frametitle={Clinical takeaway},
  backgroundcolor=RoyalBlue!12!White,
  frametitlebackgroundcolor=RoyalBlue!25!White
]{Connect the mechanism to a clinical finding.}
```

Both optional arguments can be omitted; existing calls with only a vertical offset continue to work. See the box examples in `chapters/chapter0.tex` for default, title-only, color-only, and combined styling.
