"""Post-render fixes for search engines. Run automatically by Quarto (see _quarto.yml).

1. sitemap.xml: list each page under its canonical address (".../" rather than
   ".../index.html"), so Google doesn't report them as duplicates of themselves.
2. Redirect pages for old Squarespace addresses (/news, /publications, ...):
   Quarto writes a JavaScript-only redirect. Add a canonical link and an instant
   meta refresh, which Google treats as a permanent redirect to the new page.
3. Further old addresses listed in _data/redirects.txt: write a redirect page for
   each, or, for PDFs, publish the current file at the old address.
"""
import os
import re
import shutil
from pathlib import Path
from urllib.parse import urljoin

SITE = "https://www.omarhgallego.com/"
out = Path(os.environ.get("QUARTO_PROJECT_OUTPUT_DIR", "_site"))

# 1. Sitemap
sm = out / "sitemap.xml"
if sm.exists():
    s = sm.read_text(encoding="utf-8")
    s = re.sub(r"<loc>([^<]*/)index\.html</loc>", r"<loc>\1</loc>", s)
    sm.write_text(s, encoding="utf-8")

# 2. Alias redirect pages
for page in out.rglob("index.html"):
    h = page.read_text(encoding="utf-8")
    if "<title>Redirect</title>" not in h or 'http-equiv="refresh"' in h:
        continue
    m = re.search(r'var redirects = \{"":"([^"]+)"\}', h)
    if not m:
        continue
    page_url = SITE + page.relative_to(out).as_posix()
    target = re.sub(r"index\.html$", "", urljoin(page_url, m.group(1)))
    tags = (f'  <link rel="canonical" href="{target}">\n'
            f'  <meta http-equiv="refresh" content="0; url={target}">\n')
    h = h.replace("<head>\n", "<head>\n" + tags, 1)
    h = h.replace("<body>\n</body>", f'<body>\n<p>This page has moved to <a href="{target}">{target}</a>.</p>\n</body>')
    page.write_text(h, encoding="utf-8")

# 3. Old addresses listed in _data/redirects.txt
PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Redirect</title>
  <link rel="canonical" href="{t}">
  <meta http-equiv="refresh" content="0; url={t}">
</head>
<body>
<p>This page has moved to <a href="{t}">{t}</a>.</p>
</body>
</html>
"""
listing = Path(__file__).resolve().parents[1] / "_data/redirects.txt"
for line in listing.read_text(encoding="utf-8").splitlines():
    line = line.strip()
    if not line or line.startswith("#"):
        continue
    old, new = (x.strip().strip("/") for x in line.split(" -> "))
    source = out / new if new else out / "index.html"
    if source.is_dir():
        source = source / "index.html"
    if not source.exists():
        # A partial render (quarto preview) may not have built the target yet
        if os.environ.get("QUARTO_PROJECT_RENDER_ALL"):
            raise SystemExit(f"redirects.txt: target does not exist: /{new}")
        continue
    if old.lower().endswith(".pdf"):
        dest = out / old
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
    else:
        dest = out / old / "index.html"
        if dest.exists() and "<title>Redirect</title>" not in dest.read_text(encoding="utf-8"):
            raise SystemExit(f"redirects.txt: /{old} is a real page, not an old address")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(PAGE.format(t=SITE + new), encoding="utf-8")
