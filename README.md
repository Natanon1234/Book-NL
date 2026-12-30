# Book NL

A study guide for the first part of the Thai National Licence Examination (NL1), written in LaTeX.

- **Read it online:** <https://natanon1234.github.io/Book-NL/>
- **Download the PDF:** <https://natanon1234.github.io/Book-NL/Book-NL.pdf>

The book is for revision. It is not an official publication, and doses and management should be checked against current guidelines.

## Contributing

Corrections, clearer wording, new notes and pictures are all welcome.

**Not sure how to edit, or only want to report a mistake?** [Open an issue](https://github.com/Natanon1234/Book-NL/issues/new/choose) and fill in the form. No LaTeX is needed.

### Make a small change in the browser

You need only a free GitHub account.

1. Find the file in the [`chapters`](chapters) or [`appendices`](appendices) folder. The search box at the top of GitHub finds any sentence from the book.
2. Open it and click the pencil (**Edit this file**). If GitHub offers to make your own copy (a fork), accept.
3. Make the change, then click **Commit changes** and **Propose changes**.
4. Click **Create pull request** and fill in the form. A pull request asks for your change to be added to the book.

### Make a larger change on your computer

1. [Fork the repository](https://github.com/Natanon1234/Book-NL/fork) and clone your copy.
2. Make a branch: `git switch -c my-change`.
3. Edit the `.tex` files, or start a new one from a [template](#templates).
4. Open the chapter in your editor and press **Compile** to see it as a PDF ([how to set up](#building-on-your-own-computer)).
5. Commit, push the branch and open a pull request.

### What happens next

- GitHub checks the change and builds the whole book, which takes about an hour. You can see the result at the bottom of the pull request.
- If a check fails, click **Details** to see why. Fix the file on the same branch and the checks start again.
- Once the checks pass and the change has been reviewed, it is merged. The website and PDF then update by themselves, in about another hour.
- If that build fails, the website stays as it was. Progress is on the [Actions page](https://github.com/Natanon1234/Book-NL/actions).

By contributing, you agree to share your work under the book's [licence](#licence).

## Templates

Copy a template; do not edit the original. Each one says how to add and remove a chapter, and has examples of a list, table, picture, link, reference and coloured box.

| To add | Copy | Save it as |
| --- | --- | --- |
| A main chapter | [`chapters/chapter-template.tex`](chapters/chapter-template.tex) | `chapters/chapter<number>.tex`, with the next free number |
| An appendix chapter | [`appendices/chapter-template.tex`](appendices/chapter-template.tex) | Any clear name, in the folder of the right appendix |
| A whole appendix | [`appendices/volume-template.tex`](appendices/volume-template.tex) | `<name>-volume.tex`, in a new folder in `appendices/` |

## Common changes

Edit only the LaTeX files. The contents, chapter numbers, menu, page links, search, index and chapter downloads are all made from them, so none of these needs editing by hand.

| To | Do this |
| --- | --- |
| Add a chapter | Copy a [template](#templates), name it, and write. Do not add it to any list |
| Edit a chapter | Change its `.tex` file |
| Remove a chapter | Delete its file, and any `\ref...` commands that point to it |
| Reorder main chapters | Rename the files: they are printed in order of file number |
| Reorder appendix chapters | Change the last number in `\standaloneappendixchaptersetup{<letter>}{<number>}` at the top of each file |
| Add a picture | Put it in the `images/` folder beside the chapter, and use its file name alone: `\includegraphics{my-picture.png}` |
| Show the number of examination questions | Write `\examquestions{14}` at the end of a heading |
| Add a reference | Add it to `main.bib`, then cite it with `\parencite{key}` |

Main chapters are numbered in order without gaps, starting from `chapter0.tex`, which is Chapter 1. The printed number is therefore one more than the number in the file name.

## Writing style

- Use British spelling: *oedema*, *haemoglobin*, *tumour*.
- Prefer short bullet points, with key terms in bold and arrows (`\(\rightarrow\)`) for cause and effect.
- Add `\index{term}` the first time a key term appears in a section. It feeds both the index and the website's search.
- Give every picture and table a caption: `\caption[Short title.]{Short title. Full description.}`
- Type out tables and text rather than adding a picture of them.
- Add only pictures you made or are allowed to share, and name the source in the caption.
- Never add patient details, or anyone's name, contact details or student number.
- Give a source when you change a medical fact, and add a line to the [list of corrections](imported/corrections-log.md).

[Writing in LaTeX](docs/writing-in-latex.md) explains the commands for boxes, margin notes, links and tables. [`chapters/chapter0.tex`](chapters/chapter0.tex) shows them working.

## Changing the website

Work in LaTeX only; no script needs editing.

- **Titles and wording** (book name, title, author, footer, licence and
  home-page group names) are in `book-info.tex`.
- **Contents and dropdowns** follow your `\addpart`, `\chapter` and `\section`
  commands. A new `chapters/chapter<number>.tex` appears on its own.

## Folders

| Path | Contents |
| --- | --- |
| `main.tex` | Preamble, front matter, bibliography and index |
| `chapters/` | Main chapters, in the order of the examination outline (B1–B11); `chapter0.tex` holds the content plan and LaTeX examples |
| `appendices/` | One folder for each appendix: microbiology, laboratory and practice questions, and the examination outline |
| `assets/` | The cover and the fonts |
| `.github/` | The automatic build, and the issue and pull request forms |
| `template/` | The kaobook class and the cover |
| `main.bib` | References |
| `booknl.css`, `booknl-lwarp.sty` | The look of the website, and how LaTeX commands become web pages |
| `scripts/` | Build scripts and their tests |
| `docs/` | [Writing in LaTeX](docs/writing-in-latex.md) and [editing the website](docs/editing-the-website.md) |
| `imported/` | The [list of corrections](imported/corrections-log.md) made to the original notes, and the [source files](imported/README.md) |
| `archive/` | Covers and pictures that the book no longer uses |

## Building on your own computer

Install a full TeX distribution: [MacTeX](https://tug.org/mactex/) on a Mac, or [TeX Live](https://tug.org/texlive/) on Windows and Linux. The fonts are in the repository.

### One chapter

Open its `.tex` file and compile it. The PDF appears beside it, with the same chapter number as in the book. This works in any chapter, straight after cloning.

| Editor | How |
| --- | --- |
| VS Code | Install the **LaTeX Workshop** extension, choose **File → Open Folder** and open the whole `Book-NL` folder. Open a chapter and press **Ctrl+Alt+B** (**Cmd+Option+B** on a Mac). |
| TeXstudio | Open the chapter and press **F5** (Build & View). It reads the right compiler from the top of the file. |
| Another editor | Choose **XeLaTeX** as the compiler and **Biber** for the bibliography. |
| Terminal | `latexmk chapters/chapter3.tex` |

A link to another chapter shows as **??** when a chapter is compiled alone. It works in the whole book.

### The whole book

This also needs Python 3. From the project folder:

```sh
latexmk main.tex
```

To make the PDF and the website together, in `dist/`:

```sh
bash scripts/build_html.sh && bash scripts/build_book.sh main && bash scripts/finalize_html.sh
```

## Licence

[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The layout is based on [kaobook](https://github.com/fmarotta/kaobook).
