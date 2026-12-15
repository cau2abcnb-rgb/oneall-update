#!/usr/bin/env python3
"""Kiem tra dieu khien cac thanh kieu TikTok bang tay cam (v7.3): Select vao che do chon thanh,
can di chuyen giua tab dau / cot nut phai / tab day, A kich hoat, B thoat.
Chay: python3 tests/tiktok_bars_nav_test.py   (can Pillow)"""
import os, sys, shutil, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "Relax", "TikTokLite")
tmp = tempfile.mkdtemp()
dst = os.path.join(tmp, "Relax", "TikTokLite"); os.makedirs(os.path.join(tmp, "Relax"))
shutil.copy(os.path.join(SRC, "..", "widget_status.py"), os.path.join(tmp, "Relax", "widget_status.py"))
shutil.copytree(SRC, dst, ignore=shutil.ignore_patterns("data", "__pycache__", "*.log", "pylib", "TikTok_Cau2abc", "bin", "cache"))
os.makedirs(os.path.join(dst, "data")); sys.path.insert(0, dst); os.chdir(dst)
import gfx
gfx.init_backend(prefer="pil", probe=False)
import ui

class FakeMpv:
    alive = True
    def __init__(s, *a): pass
    def cmd(s, *a, **k): pass
    def set(s, *a, **k): pass
    def overlay(s, *a, **k): pass
    def overlay_remove(s, *a): pass
    def fileno(s): return -1
    def read(s): return []

app = ui.App("/nonexistent"); app.mpv = FakeMpv(); app.mode = "run"; app.cv_ok = True
app.vw, app.vh = 576, 1024
app.feed = ui.Feed("trend", "Dành cho bạn", [{"t": "trend", "arg": None, "cur": 0, "more": True}])
app.cur = {"id": "1", "uid": "abc", "title": "x #y", "music": "Nhac nen"}
app.feed.items = [app.cur]
calls = []
for name in ("toggle_like", "toggle_follow", "open_comments", "download_current", "share_current", "open_creator",
             "open_search", "_open_following", "_open_liked", "step"):
    setattr(app, name, (lambda n: (lambda *a: calls.append(n)))(name))
app.open_feed = lambda f, *a, **k: calls.append("feed:" + f.kind)
app.open_screen = lambda s: calls.append("screen")
app.run_search = lambda q: calls.append("search:" + q)
app.menu_hub = lambda: None; app.topics_screen = lambda: None

ok = bad = 0
def check(name, cond):
    global ok, bad
    print(("PASS " if cond else "FAIL ") + name); ok += cond; bad += (not cond)
def key(n): app.feed_key(n, False)
def at(): return app.fz

check("mac dinh khong o che do chon thanh", at() is None)
app.bar_toggle(); check("Select vao che do chon thanh, bat dau o nut tim", at() == ("rail", 1))
key("down"); check("xuong: binh luan", at() == ("rail", 2))
key("up"); key("up"); check("len het cot nut: avatar", at() == ("rail", 0))
key("up"); check("len tiep: nut tim kiem tren dau", at() == ("top", 2))
key("left"); key("left"); key("left"); check("trai: tab Dang theo doi (khong vuot bien)", at() == ("top", 0))
key("right"); check("phai: tab Danh cho ban", at() == ("top", 1))
app.fz = ("rail", 5); key("down"); check("het cot nut, xuong: thanh tab day (Ho so)", at() == ("nav", 4))
key("left"); key("left"); check("trai tren thanh day", at() == ("nav", 2))
key("up"); check("len tu nut giua: tim kiem tren dau", at() == ("top", 2))
app.fz = ("nav", 3); key("up"); check("len tu tab Da thich: dia nhac", at() == ("rail", 5))
app.fz = ("nav", 4); key("right"); check("phai het thanh day khong vuot bien", at() == ("nav", 4))
app.fz = ("rail", 3); key("left"); check("trai tu cot nut: thanh day", at() == ("nav", 3))

def act(z, i, want):
    calls.clear(); app.fz = (z, i); key("a")
    check("A tai %s/%d -> %s" % (z, i, want), calls == [want] or (want in calls))
act("top", 0, "_open_following"); act("top", 1, "feed:trend"); act("top", 2, "open_search")
act("rail", 0, "toggle_follow"); act("rail", 1, "toggle_like"); act("rail", 2, "open_comments")
act("rail", 3, "download_current"); act("rail", 4, "share_current"); act("rail", 5, "search:Nhac nen")
act("nav", 0, "feed:trend"); act("nav", 1, "screen"); act("nav", 2, "open_search")
act("nav", 3, "_open_liked"); act("nav", 4, "screen")
app.lib.is_following = lambda u: True
act("rail", 0, "open_creator")
calls.clear(); app.fz = ("rail", 1); key("x"); check("X trong che do chon van thich nhanh", calls == ["toggle_like"])
calls.clear(); app.fz = ("rail", 1); key("r2"); check("R2 van sang video sau", calls == ["step"])
app.fz = ("rail", 1); key("b"); check("B thoat che do chon thanh (khong thoat app)", at() is None and app.running)
app.bar_toggle(); app.bar_toggle(); check("Select lan nua cung thoat", at() is None)
app.cur = None; app.bar_toggle(); check("khong co video: vao thang thanh day", at() == ("nav", 0))
app.fz = None; app.cur = {"id": "1", "uid": "abc", "title": "x"}
calls.clear(); key("down"); check("ngoai che do chon, cu dung nhu cu (xuong = video sau)", calls == ["step"])
app.feed.kind = "liked"; check("tab day sang 'Da thich' khi dang xem video da thich", app.nav_active() == 3)
app.feed.kind = "following"; app.fz = ("top", 0); app.cur = {"id": "1", "uid": "abc", "title": "x"}
try:
    app.render_hud(); check("ve lai toan bo HUD khong loi", True)
except Exception as e:
    check("ve lai toan bo HUD khong loi: %r" % e, False)
print("\n--- tiktok_bars_nav_test: %d dat, %d loi" % (ok, bad))
sys.exit(1 if bad else 0)
