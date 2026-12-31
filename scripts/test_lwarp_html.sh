#!/usr/bin/env bash
set -Eeuo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
for command in xelatex lwarpmk kpsewhich python3; do
  command -v "$command" >/dev/null 2>&1 || { echo "Missing Lwarp smoke-test tool: $command" >&2; exit 1; }
done
kpsewhich marvosym.sty >/dev/null || { echo "The marvosym package is not installed." >&2; exit 1; }
TEST_DIR="$(mktemp -d "${TMPDIR:-/tmp}/booknl-lwarp-smoke.XXXXXX")"
cp "$ROOT_DIR"/assets/fonts/NotoSans-Condensed*.ttf "$TEST_DIR/"
trap 'rm -rf "$TEST_DIR"' EXIT
cat > "$TEST_DIR/main.tex" <<'TEX'
\documentclass{scrbook}
\usepackage{fontspec}
\usepackage{unicode-math}
\setmainfont{NotoSans-Condensed}[Path=./,Extension=.ttf,ItalicFont=*Italic,SlantedFont=*Italic,BoldFont=*Bold,BoldItalicFont=*BoldItalic]
\usepackage[mathjax,latexmk]{lwarp}
\usepackage{marvosym}
\usepackage{amsthm}
\usepackage{enumitem}
\setlist[description]{noitemsep}
\usepackage[dvipsnames,table]{xcolor}
\usepackage{booktabs,array,ragged2e,longtable}
\definecolor{alignmentblue}{HTML}{DCEAF7}
\begin{warpHTML}
\makeatletter
\RenewDocumentCommand\section{s o m o}{\LWR@section{#1}{#2}{#3}{section}}
\RenewDocumentCommand\subsection{s o m o}{\LWR@section{#1}{#2}{#3}{subsection}}
\long\def\lowertitleback#1{\gdef\@lowertitleback{#1}}
\makeatother
\end{warpHTML}
\newcounter{booknlbox}
\renewcommand*{\thebooknlbox}{\arabic{booknlbox}}
\newenvironment{booknlcallout}{}{}
\begin{warpHTML}
\makeatletter
\newenvironment*{LWR@HTML@booknlcallout}{%
  \refstepcounter{booknlbox}%
  \LWR@htmltagc{aside class=\textquotedbl booknl-callout booknl-callout-clinical\textquotedbl role=\textquotedbl note\textquotedbl}%
  \LWR@htmltagc{div class=\textquotedbl booknl-callout-title\textquotedbl}Box~\thebooknlbox%
  \LWR@htmltagc{/div}%
  \LWR@htmltagc{div class=\textquotedbl booknl-callout-body\textquotedbl}%
}{%
  \LWR@htmltagc{/div}\LWR@htmltagc{/aside}%
}
\LWR@formattedenv{booknlcallout}
\makeatother
\end{warpHTML}
\NewDocumentEnvironment{wideequation}{}{\begin{equation}}{\end{equation}}
\begin{warpHTML}
\RenewDocumentEnvironment{wideequation}{+b}{\begin{equation}#1\end{equation}}{}
\end{warpHTML}
\makeatletter
\lowertitleback{SMOKE-COPYRIGHT-FIRST.\par SMOKE-COPYRIGHT-SECOND.}
\makeatother
\begin{document}
\warpHTMLonly{%
\begin{booknlcallout}
Lwarp semantic callout body.
\end{booknlcallout}%
\typeout{SMOKEBOOKNLCOUNTER=\thebooknlbox}%
}
\warpprintonly{\begin{description}[style=nextline,leftmargin=2.5em]}
\warpHTMLonly{\begin{description}[leftmargin=2.5em]}
\item[SMOKE-TERM] A description item must compile in HTML mode.
\warpprintonly{\end{description}}
\warpHTMLonly{\end{description}}
\section{Lwarp compatibility smoke test}\label{sec:smoke}
MV-ARROW-BEGIN \MVRightArrow{} MV-ARROW-END.
MATH-ARROW-BEGIN \(A\rightarrow B\) MATH-ARROW-END.
\subsection{Section and label}\label{subsec:smoke}
\makeatletter
\warpHTMLonly{\@lowertitleback}
\makeatother
\begin{wideequation}
  \Delta G = \Delta G^{\circ} + RT\ln Q
\end{wideequation}
\begin{longtable}{@{}>{\RaggedRight\arraybackslash}p{0.68\linewidth}>{\Centering\arraybackslash}p{0.08\linewidth}>{\Centering\arraybackslash}p{0.09\linewidth}>{\RaggedRight\arraybackslash}p{0.12\linewidth}@{}}
\toprule
\textbf{Competency / Topic} & \textbf{Weight (\%)} & \textbf{Items} & \textbf{Author} \\
\textit{Part 1A: Basic Medical Sciences} & & & \textit{Lead author} \\
\midrule
\endfirsthead
\warpprintonly{%
\toprule
\textbf{Competency / Topic} & \textbf{Weight (\%)} & \textbf{Items} & \textbf{Author} \\
\textit{Part 1A: Basic Medical Sciences} & & & \textit{Lead author} \\
\midrule
\endhead
}
\warpprintonly{%
\midrule
\multicolumn{4}{r}{\footnotesize Continued on next page} \\
\endfoot
}
\warpprintonly{%
\bottomrule
\endlastfoot
}
\cellcolor{alignmentblue}\textbf{B1 General Principles} & \cellcolor{alignmentblue}\textbf{10} & \cellcolor{alignmentblue}\textbf{30} & \cellcolor{alignmentblue}TBD \\
\rowcolor{alignmentblue}
B1.1 Biochemistry and molecular biology & & & \\
\warpHTMLonly{\bottomrule}
\end{longtable}
\end{document}
TEX
(
  cd "$TEST_DIR"
  xelatex -no-pdf -interaction=nonstopmode -halt-on-error -file-line-error main.tex
  lwarpmk html
  lwarpmk limages
  lwarpmk html
)
python3 - "$TEST_DIR/main.html" <<'PY'
from pathlib import Path
import html as html_module
import re
import sys
page = Path(sys.argv[1])
if not page.is_file() or page.stat().st_size == 0:
    raise SystemExit("Lwarp did not generate main.html.")
html = page.read_text(encoding="utf-8")
required = ("booknl-callout booknl-callout-clinical","booknl-callout-title","Lwarp semantic callout body","Lwarp compatibility smoke test","B1 General Principles","B1.1 Biochemistry and molecular biology","SMOKE-COPYRIGHT-FIRST.","SMOKE-COPYRIGHT-SECOND.","SMOKE-TERM","A description item must compile in HTML mode.","RT\\ln Q","MV-ARROW-BEGIN","MV-ARROW-END","MATH-ARROW-BEGIN","MATH-ARROW-END")
missing = [item for item in required if item not in html]
if missing:
    raise SystemExit("Lwarp smoke output is missing: " + ", ".join(missing))
visible_text = html_module.unescape(re.sub(r"<[^>]+>", " ", html))
if not re.search(r"\bBox\s+1\b", visible_text):
    callouts = re.findall(r"<aside\b.*?</aside>", html, flags=re.DOTALL)
    print("Lwarp callout HTML fragment:", callouts, file=sys.stderr)
    print("Lwarp visible text:", visible_text[:1800], file=sys.stderr)
    raise SystemExit("Lwarp smoke output is missing the visible numbered callout label Box 1.")
logs = list(page.parent.glob("*.log"))
missing_arrow = [log.name for log in logs if "Missing character: There is no →" in log.read_text(encoding="utf-8", errors="replace")]
if missing_arrow:
    raise SystemExit("Right-arrow glyph was dropped by the text font in: " + ", ".join(missing_arrow))
symbol_begin = html.find("MV-ARROW-BEGIN")
symbol_end = html.find("MV-ARROW-END", symbol_begin + len("MV-ARROW-BEGIN"))
symbol_fragment = html[symbol_begin:symbol_end] if symbol_begin >= 0 and symbol_end > symbol_begin else ""
if 'class="lateximagesource"' not in symbol_fragment or 'alt="(symbol 58)"' not in symbol_fragment:
    raise SystemExit("MarVoSym right arrow did not become a Lwarp inline symbol image: " + repr(symbol_fragment))
math_begin = html.find("MATH-ARROW-BEGIN")
math_end = html.find("MATH-ARROW-END", math_begin + len("MATH-ARROW-BEGIN"))
math_fragment = html[math_begin:math_end] if math_begin >= 0 and math_end > math_begin else ""
if r"\rightarrow" not in math_fragment:
    raise SystemExit("The mathematical right-arrow control was not preserved in MathJax: " + repr(math_fragment))
if "Continued on next page" in html:
    raise SystemExit("Print-only longtable footer leaked into HTML.")
if html.count("Competency / Topic") != 1:
    raise SystemExit("HTML table repeated its first-page heading.")
print("Lwarp HTML smoke test passed: sectioning, longtable, print/HTML split, and multiline copyright.")
PY
