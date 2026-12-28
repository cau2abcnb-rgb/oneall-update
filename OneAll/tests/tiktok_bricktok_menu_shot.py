#!/usr/bin/env python3
"""Ve anh menu TikTok Lite: khi chua cai BrickTok va khi da cai (mo phong duong dan)."""
import os, sys, shutil, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "Relax", "TikTokLite")
tmp = tempfile.mkdtemp(); dst = os.path.join(tmp, "Relax", "TikTokLite")
os.makedirs(os.path.join(tmp, "Relax"), exist_ok=True)
shutil.copy(os.path.join(SRC, "..", "widget_status.py"), os.path.join(tmp, "Relax", "widget_status.py"))
shutil.copytree(SRC, dst, ignore=shutil.ignore_patterns("data", "__pycache__", "*.log"))
os.makedirs(os.path.join(dst, "data"), exist_ok=True)
sys.path.insert(0, dst); os.chdir(dst)
import gfx; gfx.init_backend(prefer="pil", probe=False)
import ui
app = ui.App("/nonexistent"); app.W, app.H = 1024, 768
app.cfg["font_scale"] = 140
for name, ready in (("chua_cai", False), ("da_cai", True)):
    app.bricktok_ready = (lambda r: (lambda: r))(ready)
    scr = app.settings_root()
    _, _, w, h = scr.rect(app)
    c = gfx.new_canvas(w, h); scr.draw(app, c, w, h)
    out = os.path.join(tmp, "menu_%s.png" % name); c.save_png(out); print(out, )
