"""Render report/report_filled.md → report/report_filled.pdf.

Pure-Python pipeline: markdown → HTML → PDF (weasyprint). Avoids LaTeX.

Usage:
    python report/build_pdf.py
"""

from __future__ import annotations

import pathlib
import sys

import markdown
from weasyprint import HTML

_HERE = pathlib.Path(__file__).resolve().parent
_INPUT = _HERE / "report_filled.md"
_OUTPUT = _HERE / "report_filled.pdf"

# Academic-paper CSS — tightened pass for ≤8 page target.
_CSS = """
@page {
    size: letter;
    margin: 0.75in;
}
body {
    font-family: "Times New Roman", "Times", "Liberation Serif", serif;
    font-size: 10pt;
    line-height: 1.25;
    color: #111;
    orphans: 3;
    widows: 3;
}
h1 {
    font-size: 16pt;
    margin: 0.6em 0 0.3em 0;
    line-height: 1.15;
}
h2 {
    font-size: 13pt;
    margin: 0.5em 0 0.25em 0;
    border-bottom: 1px solid #888;
    padding-bottom: 0.08em;
}
h3 {
    font-size: 11pt;
    margin: 0.4em 0 0.2em 0;
    font-style: italic;
}
p {
    margin: 0.3em 0;
    text-align: justify;
}
ul, ol {
    margin: 0.3em 0 0.3em 1.2em;
}
li {
    margin: 0.3em 0;
}
code {
    font-family: "Menlo", "Consolas", "Liberation Mono", monospace;
    font-size: 9pt;
    background: #f4f4f4;
    padding: 0 2px;
    border-radius: 2px;
}
pre {
    font-family: "Menlo", "Consolas", "Liberation Mono", monospace;
    font-size: 9pt;
    background: #f4f4f4;
    padding: 0.5em;
    border-radius: 3px;
    overflow-x: hidden;
    white-space: pre-wrap;
}
blockquote {
    margin: 0.5em 0 0.5em 1em;
    padding-left: 0.8em;
    border-left: 3px solid #bbb;
    color: #333;
    font-style: italic;
}
table {
    border-collapse: collapse;
    margin: 0.5em 0;
    font-size: 9pt;
}
th, td {
    border: 1px solid #999;
    padding: 3px 8px;
    text-align: left;
}
th {
    background: #eee;
}
img {
    max-width: 75%;
    height: auto;
    display: block;
    margin: 0.5em auto;
    page-break-inside: avoid;
}
figcaption, .caption {
    font-size: 9pt;
    font-style: italic;
    text-align: center;
    color: #333;
}
a {
    color: #003a8c;
    text-decoration: none;
}
"""


def main() -> int:
    if not _INPUT.exists():
        print(f"ERROR: missing {_INPUT} — run report/build_report.py first")
        return 1

    md_text = _INPUT.read_text(encoding="utf-8")
    html_body = markdown.markdown(
        md_text,
        extensions=["extra", "tables", "fenced_code", "sane_lists"],
    )
    html_doc = (
        "<!DOCTYPE html><html><head><meta charset='utf-8'>"
        f"<style>{_CSS}</style>"
        "</head><body>"
        f"{html_body}"
        "</body></html>"
    )
    # base_url tells weasyprint where to resolve relative image paths
    # (e.g. "figures/fig_headline.png").
    HTML(string=html_doc, base_url=str(_HERE)).write_pdf(str(_OUTPUT))
    size = _OUTPUT.stat().st_size
    print(f"wrote {_OUTPUT} ({size:,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
