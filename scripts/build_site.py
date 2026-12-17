#!/usr/bin/env python3
# TETISA WOOD — single-file build: embed all assets as Base64 into index.html
#
# Portable path resolution: inside a checkout of the tetisa-wood repo the assets live in
# assets/{images,logos,brand}; inside the TETISA authoring workspace the original locations
# are used as fallback. Rebuilding is byte-identical in both layouts.
import base64, io, os, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)  # repo root when checked out; authoring workspace root in the sandbox

def _first(*paths):
    for p in paths:
        if p and os.path.exists(p):
            return p
    raise FileNotFoundError("none of these paths exist: " + ", ".join(str(p) for p in paths))

# optional: build_site.py [template] [out_dir]  (defaults = production single-file site)
SRC = sys.argv[1] if len(sys.argv) > 1 else _first(os.path.join(HERE, "site_template.html"),
                                                   "/home/z/my-project/scripts/site_template.html")
IMG = _first(os.path.join(ROOT, "assets", "images"), "/home/z/my-project/download/tetisa-images")
LOGO_DIR = _first(os.path.join(ROOT, "assets", "logos"), IMG)
BRAND = _first(os.path.join(ROOT, "assets", "brand"), "/home/z/my-project/upload")
_in_repo = os.path.isdir(os.path.join(ROOT, "assets", "images"))
WEB = sys.argv[2] if len(sys.argv) > 2 else (ROOT if _in_repo else "/home/z/my-project/download/tetisa-wood-website")
DOMAIN = "https://tetisa-wood.ir/"  # PLACEHOLDER — edit after domain purchase / via admin SEO tab
os.makedirs(WEB, exist_ok=True)

PHOTOS = ["hero", "tray", "coasters", "resinbox", "board", "plate", "workshop", "texture", "gift", "riser"]
LOGOS = ["logoFa", "logoFaCream", "logoLat", "logoLatCream"]

def b64_photo(name, max_w=1150, q=78):
    im = Image.open(os.path.join(IMG, name + ".jpg")).convert("RGB")
    if im.width > max_w:
        im = im.resize((max_w, int(im.height * max_w / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=q, optimize=True, progressive=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()

def b64_logo(name, h=160):
    im = Image.open(os.path.join(LOGO_DIR, name + ".png")).convert("RGBA")
    if im.height > h:
        im = im.resize((int(im.width * h / im.height), h), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()

def b64_logo_hd(path, h=640):
    """High-res trimmed logo for the interactive 3D intro stage."""
    im = Image.open(path).convert("RGBA")
    bbox = im.getchannel("A").getbbox()
    if bbox:
        im = im.crop(bbox)
    if im.height > h:
        im = im.resize((max(1, int(im.width * h / im.height)), h), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    print(f"  hd-logo {os.path.basename(path)}: trimmed size {im.size}")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()

assets = {}
for p in PHOTOS:
    assets[p] = b64_photo(p)
for l in LOGOS:
    assets[l] = b64_logo(l, h=200 if "Fa" in l or "Lat" in l else 200)
def brand_file(*names):
    """Resolve an original brand file: repo name first, then the sandbox upload name."""
    return _first(*[os.path.join(BRAND, n) for n in names])

assets["logoFaHD"] = b64_logo_hd(brand_file("tetisa-fa-logo.png", "Tetisa Logo.png"), 900)
assets["logoLatHD"] = b64_logo_hd(brand_file("tetisa-latin-logo.png", "Tetisa latin logo.png"), 800)

html = open(SRC, encoding="utf-8").read()
inject = "const ASSETS = {" + ",".join(f'"{k}":"{v}"' for k, v in assets.items()) + "};"
assert "const ASSETS = {};" in html, "asset marker missing"
html = html.replace("const ASSETS = {};", inject)

out = os.path.join(WEB, "index.html")
open(out, "w", encoding="utf-8").write(html)

robots = f"""User-agent: *
Allow: /
Sitemap: {DOMAIN}sitemap.xml
"""
open(os.path.join(WEB, "robots.txt"), "w").write(robots)
urls = [DOMAIN, DOMAIN + "?lang=en", DOMAIN + "?lang=ar"]
sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
for u in urls:
    sitemap += f"<url><loc>{u}</loc></url>\n"
sitemap += "</urlset>\n"
open(os.path.join(WEB, "sitemap.xml"), "w").write(sitemap)

size = os.path.getsize(out) / 1024 / 1024
print(f"index.html written: {size:.2f} MB, assets: {len(assets)}")
for k, v in assets.items():
    print(f"  {k}: {len(v)//1024} KB(b64)")
