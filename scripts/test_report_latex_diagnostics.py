#!/usr/bin/env python3
"""Self-test the final-pass LaTeX diagnostic parser and context reporter."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from report_latex_diagnostics import diagnostic_context, diagnostics

sample = """(./appendices/appendix 1-Medical Microbiology/01-bacteriology.tex
Overfull \\hbox (12.5pt too wide) in paragraph at lines 10--12
[]\\TU/NotoSans-Condensed(0)/m/n/10 hydroxymethylglutaryl-CoA synthase
Underfull \\hbox (badness 10000) in paragraph at lines 20--20
Overfull \\vbox (4.0pt too high) detected at line 31
LaTeX Warning: Reference missing-label on page 4 undefined.
Package hyperref Warning: Token not allowed in a PDF string.
"""

with tempfile.TemporaryDirectory() as directory:
    log = Path(directory) / "sample.log"
    log.write_text(sample, encoding="utf-8")
    found = diagnostics(log)
    assert len(found["overfull_hbox"]) == 1
    assert len(found["underfull_hbox"]) == 1
    assert len(found["overfull_vbox"]) == 1
    assert len(found["undefined_reference"]) == 1
    assert len(found["package_warning"]) == 1

    source_file, following = diagnostic_context(log, 2)
    assert source_file == "./appendices/appendix 1-Medical Microbiology/01-bacteriology.tex"
    assert following == [
        "[]\\TU/NotoSans-Condensed(0)/m/n/10 hydroxymethylglutaryl-CoA synthase"
    ]

print("Final-pass LaTeX diagnostic parser tests passed.")
