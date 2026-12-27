#!/usr/bin/env python3
"""The preflight must catch each kind of fault it exists for, and stay quiet on good source."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import preflight

GOOD = r"""\documentclass{book}
% \includegraphics{commented-out.png}
\begin{document}
\chapter{A}\labch{a}
See \refch{a}; 50\% done. \texttt{\{}
\begin{verbatim}
\begin{unclosed} }
\end{verbatim}
\input{\booknlpath{part.tex}}
\end{document}
"""


class PreflightTest(unittest.TestCase):
    def run_on(self, text: str) -> str:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "main.tex").write_bytes(text.encode())
            (root / "part.tex").write_text(r"\section{B}\label{sec:b}")
            old_root, preflight.ROOT = preflight.ROOT, root
            preflight.errors.clear()
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    preflight.main()
            finally:
                preflight.ROOT = old_root
            return "\n".join(preflight.errors)

    def test_good_source_passes(self):
        self.assertEqual(self.run_on(GOOD), "")

    def test_faults_are_reported(self):
        faults = {
            r"\includegraphics{nowhere}": "missing image",
            r"\subfile{gone.tex}": "missing \\subfile file",
            r"\ref{sec:none}": "undefined label",
            r"\labch{a}": "also defined",
            r"\cite{nobody}": "not in the .bib",
            r"\textbf{open": "never closed",
            r"\end{itemize}": "closes",
            r"\newlist{x}{itemise}{1}": "newlist type",
            "a $\\\rightarrow$": "control character",
        }
        for fault, message in faults.items():
            with self.subTest(fault=fault):
                self.assertIn(message, self.run_on(GOOD.replace(r"\end{document}", fault + "\n\\end{document}")))


if __name__ == "__main__":
    unittest.main()
