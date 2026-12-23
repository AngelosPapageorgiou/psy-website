#!/usr/bin/env python3
"""Χτίζει το στατικό site στον φάκελο docs/ (αυτόν δημοσιεύει το GitHub Pages).

Χρήση:   python3 source/build.py
Απαιτεί: pip install jinja2 pyyaml markdown
"""
import datetime as dt
import hashlib
import json
import re
import shutil
from pathlib import Path

import jinja2
import markdown
import yaml
from markupsafe import Markup

SRC = Path(__file__).resolve().parent
OUT = SRC.parent / "docs"

# Σελίδες που χτίζονται προς το παρόν. Οι υπόλοιπες (ψυχοθεραπεία, θέματα,
# άρθρα, γραφείο κ.λπ.) έχουν έτοιμο περιεχόμενο στο source/ και προστίθενται
# εδώ όταν ολοκληρωθεί το design των δύο πρώτων.
BUILT = {"index.html", "sxetika.html"}
# Πού οδηγούν οι σύνδεσμοι σελίδων που δεν έχουν χτιστεί ακόμη
FALLBACK = {"epikoinonia.html": "index.html#epikoinonia", "grafeio.html": "index.html#epikoinonia"}

MONTHS = ["Ιανουαρίου", "Φεβρουαρίου", "Μαρτίου", "Απριλίου", "Μαΐου", "Ιουνίου",
          "Ιουλίου", "Αυγούστου", "Σεπτεμβρίου", "Οκτωβρίου", "Νοεμβρίου", "Δεκεμβρίου"]


def greek_date(d):
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def read_md(path):
    text = path.read_text(encoding="utf-8")
    meta, body = {}, text
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", text, re.S)
    if m:
        meta = yaml.safe_load(m.group(1)) or {}
        body = m.group(2)
    html = markdown.markdown(body, extensions=["extra", "sane_lists"])
    return meta, html


def load_collection(name):
    items = []
    for p in sorted((SRC / "content" / name).glob("*.md")):
        meta, html = read_md(p)
        meta["slug"] = p.stem
        meta["path"] = f"{name}/{p.stem}.html"
        meta["html"] = html
        items.append(meta)
    if name == "arthra":
        items.sort(key=lambda x: x["date"], reverse=True)
        for it in items:
            it["date_text"] = greek_date(it["date"])
    else:
        items.sort(key=lambda x: x.get("order", 99))
    return items


def main():
    site = yaml.safe_load((SRC / "site.yml").read_text(encoding="utf-8"))
    site["year"] = dt.date.today().year
    site["phone_href"] = "+30" + re.sub(r"\D", "", site["phone"])
    site["mobile_href"] = "+30" + re.sub(r"\D", "", site.get("mobile") or "")
    site["site_url"] = (site.get("site_url") or "").rstrip("/")

    data = yaml.safe_load((SRC / "content" / "data.yml").read_text(encoding="utf-8"))
    coll = {n: load_collection(n) for n in ("psychotherapeia", "themata", "arthra")}

    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(SRC / "templates"),
        autoescape=jinja2.select_autoescape(["html"]),
        trim_blocks=True, lstrip_blocks=True,
    )
    icon_dir = SRC / "icons"

    def icon(name, cls="ico"):
        svg = (icon_dir / f"{name}.svg").read_text(encoding="utf-8")
        svg = re.sub(r"<!--.*?-->", "", svg, flags=re.S).strip()
        head, rest = svg.split(">", 1)
        head = re.sub(r'\s(class|width|height)="[^"]*"', "", head)
        svg = head.replace("<svg", f'<svg class="{cls}" width="20" height="20" aria-hidden="true" focusable="false"', 1) + ">" + rest
        return Markup(re.sub(r"\s+", " ", svg))

    env.globals["icon"] = icon

    @jinja2.pass_context
    def url(ctx, target):
        root = ctx.get("root") or ""
        if target.split("#")[0] in BUILT:
            return root + target
        if target in FALLBACK:
            return root + FALLBACK[target]
        return "#soon"

    env.globals["url"] = url
    env.filters["fill"] = lambda s: (s or "").replace("{area}", site["area_phrase"]).replace(
        "{name}", site["name"]).replace("{role}", site["role"]).replace(
        "{license_no}", site["license"].split("αρ.")[-1].strip())
    env.filters["tojson_ld"] = lambda v: Markup(
        json.dumps(v, ensure_ascii=False, indent=2).replace("</", "<\\/"))

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    nav = [
        ("sxetika.html", "Σχετικά"),
        ("psychotherapeia.html", "Ψυχοθεραπεία"),
        ("themata.html", "Θέματα"),
        ("grafeio.html", "Το γραφείο"),
        ("arthra.html", "Άρθρα"),
        ("syxnes-erotiseis.html", "Ερωτήσεις"),
    ]
    written = []

    # Έκδοση στατικών αρχείων: αλλάζει όταν αλλάζουν, ώστε ο browser να μην κρατά παλιό στυλ
    h = hashlib.sha1()
    for f in ("static/css/style.css", "static/js/main.js"):
        h.update((SRC / f).read_bytes())
    asset_v = h.hexdigest()[:10]

    def render(template, out_path, **ctx):
        depth = out_path.count("/")
        section = out_path.split("/")[0] if depth else out_path
        if section in ("psychotherapeia", "themata", "arthra"):
            section += ".html"
        html = env.get_template(template).render(
            site=site, data=data, nav=nav, root="../" * depth, v=asset_v, path=out_path,
            section=section, coll=coll, **ctx)
        target = OUT / out_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(html, encoding="utf-8")
        written.append(out_path)

    # Σελίδες
    render("index.html", "index.html")
    render("sxetika.html", "sxetika.html")

    # Στατικά αρχεία
    shutil.copytree(SRC / "static", OUT / "assets")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")

    # robots.txt & sitemap.xml
    robots = "User-agent: *\n"
    if site["draft"]:
        robots += "Disallow: /\n"
    else:
        robots += "Allow: /\n"
        if site["site_url"]:
            robots += f"Sitemap: {site['site_url']}/sitemap.xml\n"
            today = dt.date.today().isoformat()
            urls = "".join(
                f"  <url><loc>{site['site_url']}/{'' if p == 'index.html' else p}</loc>"
                f"<lastmod>{today}</lastmod></url>\n"
                for p in written)
            (OUT / "sitemap.xml").write_text(
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                f"{urls}</urlset>\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(robots, encoding="utf-8")

    print(f"OK: {len(written)} σελίδες στο {OUT}")


if __name__ == "__main__":
    main()
