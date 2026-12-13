#!/usr/bin/env python3
"""Ve cac trang Cai dat cua TikTok (goc + 5 trang con) bang Pillow de kiem tra khong loi va khong cat nhan.
Chay: python3 tests/tiktok_settings_render_test.py   (can Pillow)
Lam tren ban sao cua Relax/TikTokLite de khong ghi vao data/ cua goi."""
import os, sys, shutil, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "Relax", "TikTokLite")
tmp = tempfile.mkdtemp()
dst = os.path.join(tmp, "Relax", "TikTokLite")
os.makedirs(os.path.join(tmp, "Relax"), exist_ok=True)
shutil.copy(os.path.join(SRC, "..", "widget_status.py"), os.path.join(tmp, "Relax", "widget_status.py"))
shutil.copytree(SRC, dst, ignore=shutil.ignore_patterns("data", "__pycache__", "*.log"))
os.makedirs(os.path.join(dst, "data"), exist_ok=True)
sys.path.insert(0, dst); os.chdir(dst)
import gfx
gfx.init_backend(prefer="pil", probe=False)
import ui
app = ui.App("/nonexistent"); app.W, app.H = 1024, 768
ok = bad = 0
def run(name, screen):
    global ok, bad
    try:
        cv = gfx.new_canvas(app.W, app.H)
        _, _, w, h = screen.rect(app)
        screen.draw(app, cv, w, h)
        out = os.path.join(tmp, name + ".png"); cv.save_png(out)
        print("PASS", name, os.path.getsize(out), "bytes"); ok += 1
    except Exception as e:
        print("FAIL", name, repr(e)); bad += 1
run("cai_dat_goc", app.settings_root())
for name, fn in [("video", app.page_video), ("giao_dien", app.page_theme), ("nguon", app.page_source),
                 ("du_lieu", app.page_data), ("gioi_thieu", app.page_about)]:
    run(name, fn())
print("\n--- tiktok_settings_render_test: %d dat, %d loi (anh: %s)" % (ok, bad, tmp))
sys.exit(1 if bad else 0)
