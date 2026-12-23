#!/usr/bin/env python3
"""Build a lightweight offline full-text index from generated chapter HTML."""
import json, sys
from html.parser import HTMLParser
from pathlib import Path
class Extract(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.title=""; self.in_title=False; self.heading=False; self.parts=[]; self.headings=[]; self.current=[]
    def handle_starttag(self, tag, attrs):
        if tag=="title": self.in_title=True
        if tag in {"h1","h2","h3"}: self.heading=True; self.current=[]
    def handle_endtag(self, tag):
        if tag=="title": self.in_title=False
        if tag in {"h1","h2","h3"} and self.heading:
            value=" ".join(" ".join(self.current).split())
            if value: self.headings.append(value)
            self.heading=False
    def handle_data(self,data):
        value=" ".join(data.split())
        if value:
            self.parts.append(value)
            if self.in_title: self.title += value+" "
            if self.heading: self.current.append(value)
def main():
    root=Path(sys.argv[1]).resolve(); docs=[]
    for page in sorted(root.glob("*.html")):
        if page.name in {"404.html","search.html"}: continue
        parser=Extract(); parser.feed(page.read_text(encoding="utf-8",errors="replace"))
        text=" ".join(parser.parts)
        if text.strip():
            docs.append({"url":page.name,"title":parser.title.strip() or page.stem,"headings":parser.headings[:40],"text":text[:250000]})
    if len(docs)<2: raise SystemExit("Expected at least two generated content pages for search; found "+str(len(docs)))
    (root/"search-index.json").write_text(json.dumps(docs,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    (root/"search.html").write_text(SEARCH_HTML,encoding="utf-8")
    print("Built offline search index for "+str(len(docs))+" pages.")
SEARCH_HTML="""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="Search the complete Book NL online edition."><title>Search — Book NL</title><link rel="stylesheet" href="booknl.css"><style>.search-panel{max-width:58rem;margin:2rem auto;padding:clamp(1rem,3vw,2rem);background:#fff;border:1px solid #dbe3eb;border-radius:1rem}.search-form{display:flex;gap:.6rem;flex-wrap:wrap}.search-form input{flex:1 1 18rem;min-width:0;padding:.8rem 1rem;border:1px solid #98a9ba;border-radius:.5rem;font:inherit}.search-form button{padding:.8rem 1.2rem;border:0;border-radius:.5rem;background:#174a78;color:white;font:inherit;font-weight:650;cursor:pointer}.search-result{padding:1rem 0;border-bottom:1px solid #dbe3eb}.search-result h2{font-size:1.15rem;margin:.1rem 0}</style></head><body><main class="bodycontainer"><section class="textbody search-panel"><nav aria-label="Book navigation"><a href="index.html">← Book contents</a></nav><h1>Search the book</h1><p>Search across the generated chapters and appendices. Queries stay in your browser.</p><form class="search-form" id="search-form" role="search"><label for="search-query" class="visually-hidden">Search terms</label><input id="search-query" name="q" type="search" placeholder="Try a topic, term, or phrase…" autocomplete="off" required><button type="submit">Search</button></form><p id="search-status" role="status" aria-live="polite">Loading the book index…</p><ol id="search-results" aria-label="Search results"></ol></section></main><script src="search.js" defer></script></body></html>"""
if __name__=="__main__": main()
