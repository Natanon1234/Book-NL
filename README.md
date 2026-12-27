# Book NL

A study guide for the first part of the Thai National Licence Examination (NL1), written in LaTeX.

- **Read it online:** <https://natanon1234.github.io/Book-NL/>
- **Download the PDF:** <https://natanon1234.github.io/Book-NL/Book-NL.pdf>

The book is for revision. It is not an official publication, and doses and management should be checked against current guidelines.

## How it works

Edit only the LaTeX files. When a change reaches `main`, GitHub builds the PDF and the website from them, checks both and publishes them. A build takes about an hour, and progress is on the [Actions page](https://github.com/Natanon1234/Book-NL/actions). A pull request runs the same build without publishing. If a build fails, the website stays as it was.

The contents, chapter numbers, menu, page links, search, index and chapter downloads all come from the LaTeX, so none of them needs editing by hand.

| To | Do this |
| --- | --- |
| Edit a chapter | Change its `.tex` file |
| Add a main chapter | Copy `chapters/chapter-template.tex` to `chapters/chapter<number>.tex` |
| Add an appendix chapter | Copy the `chapter-template.tex` from any appendix into the right appendix folder and rename it |
| Remove a chapter | Delete its file, and any `\ref...` commands that point to it |
| Reorder main chapters | Rename the files: they are printed in order of file number |
| Reorder appendix chapters | Change the last number in `\standaloneappendixchaptersetup{<letter>}{<number>}` at the top of each file |
| Add an appendix | Make a folder in `appendices/` and copy an existing `*-volume.tex` into it, then change its letter, title and the name of the list it reads (`generated-appendix-chapters/<volume file name>.tex`) |
| Add a picture | Put it in the `images/` folder beside the chapter |

Main chapters are numbered in order without gaps, whatever number is in the file name.

## Changing the website

Work in LaTeX only; no script needs editing.

- **Titles and wording** (book name, title, author, footer, licence and
  home-page group names) are in `book-info.tex`.
- **Contents and dropdowns** follow your `\addpart`, `\chapter` and `\section`
  commands. A new `chapters/chapterN.tex` appears on its own.

## Folders

| Path | Contents |
| --- | --- |
| `main.tex` | Preamble, front matter, bibliography and index |
| `chapters/` | Main chapters; `chapter0.tex` holds the content plan and LaTeX examples |
| `appendices/` | One folder for each appendix |
| `template/` | The kaobook class and the cover |
| `main.bib` | References |
| `booknl.css`, `booknl-lwarp.sty` | The look of the website, and how LaTeX commands become web pages |
| `scripts/` | Build scripts and their tests |
| `docs/` | [Writing in LaTeX](docs/writing-in-latex.md) and [editing the website](docs/editing-the-website.md) |
| `imported/` | The [list of corrections](imported/corrections-log.md) made to the original notes, and the [source files](imported/README.md) |

## Building on your own computer

Install Python 3, a full TeX distribution (MacTeX, or TeX Live on Windows and Linux) and the fonts Noto Sans Condensed and Noto Sans Thai UI. On a Mac with Homebrew:

```sh
brew install --cask mactex font-noto-sans font-noto-sans-thai-ui
```

Then, from the project folder:

```sh
latexmk -xelatex main.tex                                   # the whole book
latexmk -xelatex -outdir=build chapters/chapter1.tex        # one chapter
bash scripts/build_html.sh && bash scripts/build_book.sh main && bash scripts/finalize_html.sh   # PDF and website, in dist/
```

A chapter compiled alone has the same number as in the whole book.

## Licence

[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The layout is based on [kaobook](https://github.com/fmarotta/kaobook).
