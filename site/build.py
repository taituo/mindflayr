#!/usr/bin/env python3
"""Build the mindflayr site: site/content/*.md -> _site/ (static HTML).

Usage: python3 site/build.py [--out _site]
Requires: pip install markdown pyyaml
Same machinery as taituo/slmradar, re-themed for mind reading.
"""
import re
import shutil
import sys
from datetime import date
from html import escape
from pathlib import Path

import markdown
import yaml

SITE = Path(__file__).resolve().parent
OUT = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else SITE.parent / "_site"


def front_matter(text):
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    return (yaml.safe_load(m.group(1)) or {}, m.group(2)) if m else ({}, text)


def columnize(html):
    """Split article HTML at <h2> into section panels; wide content spans both columns."""
    parts = re.split(r"(?=<h2[ >])", html)
    out = []
    for i, part in enumerate(parts):
        if not part.strip():
            continue
        if i == 0 and not part.lstrip().startswith("<h2"):
            out.append(f'<div class="block intro span">{part}</div>')
            continue
        heads = re.findall(r"<thead>(.*?)</thead>", part, re.S)
        widest = max((h.count("<th") for h in heads), default=0)
        code = re.findall(r"<pre>(.*?)</pre>", part, re.S)
        long_code = any(len(l) > 75 for c in code for l in c.splitlines())
        wide = long_code or 'class="cards"' in part or widest >= 4 or len(part) > 2600
        out.append(f'<section class="block{" span" if wide else ""}">{part}</section>')
    return '<div class="columns">' + "".join(out) + "</div>"


def main():
    template = (SITE / "templates/page.html").read_text()
    pages = []
    for f in sorted((SITE / "content").glob("*.md")):
        meta, body = front_matter(f.read_text())
        meta.setdefault("title", f.stem)
        pages.append((meta, body, f.stem))
    pages.sort(key=lambda p: p[0].get("order", 99))

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    shutil.copytree(SITE / "assets", OUT / "assets")
    (OUT / ".nojekyll").write_text("")

    shown = [(m, s) for m, _, s in pages if not m.get("hidden")]
    for meta, body, slug in pages:
        md = markdown.Markdown(extensions=["tables", "fenced_code", "attr_list", "md_in_html", "toc"],
                               extension_configs={"toc": {"permalink": "#", "toc_depth": "2-3"}})
        html = md.convert(body)
        html = re.sub(r"(<table>.*?</table>)", r'<div class="md-table">\1</div>', html, flags=re.S)
        if meta.get("columns", True):
            html = columnize(html)
        nav = "".join(
            f'<a href="{s}.html"{" aria-current=page" if s == slug else ""}>'
            f'<span class="n">{i:02d}</span>{escape(m.get("nav", m["title"]))}</a>'
            for i, (m, s) in enumerate(shown, 1))
        num = next((i for i, (_, s) in enumerate(shown, 1) if s == slug), 0)
        home = slug == "index"
        art = '<img class="hero-art" src="assets/img/mindflayr-400.png" width="400" height="400" alt="">' if home else ""
        page = (template
                .replace("{{title}}", escape(meta["title"]))
                .replace("{{sub}}", escape(meta.get("sub", "")))
                .replace("{{jp}}", escape(meta.get("jp", "")))
                .replace("{{num}}", f"{num:02d}")
                .replace("{{label}}", escape(meta.get("nav", meta["title"])).upper())
                .replace("{{hero_class}}", "hero hero-home" if home else "hero")
                .replace("{{hero_art}}", art)
                .replace("{{nav}}", nav)
                .replace("{{content}}", html)
                .replace("{{built}}", date.today().isoformat()))
        (OUT / f"{slug}.html").write_text(page)
    print(f"built {len(pages)} pages -> {OUT}")


if __name__ == "__main__":
    main()
