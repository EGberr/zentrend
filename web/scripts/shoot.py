"""Photograph the 3D objects for lists and menus. Needs the dev server, Playwright, Chrome and Pillow.

uv run --with playwright --with pillow python web/scripts/shoot.py http://localhost:5177 web/public/goods [id,id]
"""

import base64
import io
import sys
from pathlib import Path

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

url, out = sys.argv[1], Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--enable-gpu", "--use-angle=metal"])
    g = b.new_page()
    g.on("console", lambda m: m.type == "error" and print("console:", m.text[:200]))
    g.on("pageerror", lambda e: print("page:", e))
    g.goto(f"{url}/studio.html")
    g.wait_for_function("!!window.shot", timeout=30000)
    ids = sys.argv[3].split(",") if len(sys.argv) > 3 else g.evaluate("ids")
    n, cols = 300, 9 if len(ids) > 12 else 4
    sheet = Image.new("RGB", (cols * n, ((len(ids) - 1) // cols + 1) * n), "#b9bcc4")
    d = ImageDraw.Draw(sheet)
    for i, x in enumerate(ids):
        raw = base64.b64decode(g.evaluate('([a,s])=>shot(a,s,"#ffffff")', [x, 1024]).split(",")[1])
        im = Image.open(io.BytesIO(raw)).convert("RGBA").resize((512, 512), Image.LANCZOS)
        im.save(out / f"{x}.webp", quality=86, method=6)
        t = im.resize((n, n), Image.LANCZOS)
        sheet.paste(t, ((i % cols) * n, (i // cols) * n), t)
        d.text(((i % cols) * n + 8, (i // cols) * n + 6), x, fill="black")
    sheet.save(out.parent.parent / "sheet.png" if len(sys.argv) < 5 else sys.argv[4])
    b.close()
