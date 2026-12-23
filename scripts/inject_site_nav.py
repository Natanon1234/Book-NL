#!/usr/bin/env python3
"""Inject consistent navigation into every generated Lwarp page."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
nav='<nav class="book-site-nav" aria-label="Book NL site navigation"><a href="index.html">Book contents</a><a href="search.html">Search the book</a><a href="Book-NL.pdf">Download PDF</a></nav>'
style='<style>.book-site-nav{display:flex;gap:1rem;flex-wrap:wrap;align-items:center;margin:0 auto 1rem;max-width:78rem;padding:.7rem 1rem;background:#eaf2f8;border:1px solid #dbe3eb;border-radius:.65rem;font-weight:650}.book-site-nav a{text-decoration:none}.visually-hidden{position:absolute!important;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}</style>'
for page in root.glob("*.html"):
    if page.name in {"404.html","search.html"}: continue
    html=page.read_text(encoding="utf-8",errors="replace")
    if "book-site-nav" in html: continue
    if "</head>" in html: html=html.replace("</head>",style+"</head>",1)
    lower=html.lower(); pos=lower.find(">",lower.find("<body"))
    if pos>=0: html=html[:pos+1]+nav+html[pos+1:]
    page.write_text(html,encoding="utf-8")
