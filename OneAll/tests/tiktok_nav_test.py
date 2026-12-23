#!/usr/bin/env python3
"""Kiem thu v2.0.7b: phim dieu khien thanh tab tren/duoi cua TikTok Lite (kieu TikTok), Ban be / Dang theo doi cua tai khoan, cai dat giao dien."""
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
bad = 0
def check(n, c):
    global bad; print(("PASS " if c else "FAIL ") + n); bad += 0 if c else 1
app = ui.App("/nonexistent"); app.W, app.H = 1280, 720
app.cfg["hud"] = "tiktok"; app.mode = "run"
vids = [{"id": str(i), "uid": "u%d" % i, "nick": "N%d" % i, "title": "V%d" % i, "likes": 10, "comments": 1, "shares": 1} for i in range(4)]
home = lambda: ui.Feed("trend", "Dành cho bạn", items=vids)
app.feed = home(); app.cur = vids[0]
log = []; shown = []
app.open_feed = lambda f, *a, **k: (log.append("feed:" + f.kind), setattr(app, "feed", f), setattr(app, "nav_hint", None))
app.open_screen = lambda s: (log.append("screen:" + getattr(s, "title", type(s).__name__)), shown.append(s))
app.toast = lambda t, s=0: log.append("toast:" + t)
app.download_current = lambda: log.append("download")
app.seek = lambda d: log.append("seek")
app.open_comments = lambda: log.append("comments")
app.render_all_hud = lambda: None
app.lib.following = [{"uid": "abc", "nick": "A"}]; app.lib.liked = [dict(vids[0])]
def press(k, sel=False):
    log.clear(); shown.clear()
    if sel: app.on_pad("select", "down")
    app.on_pad(k, "down"); app.on_pad(k, "up")
    if sel: app.on_pad("select", "up")
    return list(log)

# ---- chua dang nhap
app.tt_logged = lambda: False
check("chua dang nhap: Select+Trai -> theo doi tren may (danh sach local)", press("left", True) == ["feed:following"])
r = press("left", True); check("chua dang nhap: sang Ban be -> bao can dang nhap", len(r) == 1 and r[0].startswith("toast:Cần đăng nhập TikTok"))
# ---- da dang nhap: 3 tab tren
app.tt_logged = lambda: True; app.feed = home()
check("tab tren dang o 'Danh cho ban'", app.cur_top() == 2)
check("Select+Trai -> Dang theo doi CUA TAI KHOAN", press("left", True) == ["feed:btfollowing"] and app.cur_top() == 1)
check("Select+Trai -> Ban be", press("left", True) == ["feed:btfriends"] and app.cur_top() == 0)
check("Select+Trai o tab dau -> khong lam gi", press("left", True) == [])
check("Select+Phai -> Dang theo doi", press("right", True) == ["feed:btfollowing"])
check("Select+Phai -> Danh cho ban", press("right", True) == ["feed:trend"] and app.cur_top() == 2)
check("Select+Phai o tab cuoi -> khong lam gi", press("right", True) == [])
check("Select+Trai/Phai khong bi tua video", "seek" not in press("left", True) and "seek" not in press("right", True))
check("Trai/Phai khong Select van la tua video", press("left") == ["seek"] and press("right") == ["seek"])
# ---- thanh duoi
app.feed = home(); app.nav_hint = None
check("thanh duoi: dang o Trang chu", app.cur_nav() == 0)
check("Select+R1 -> Ban be", press("r1", True) == ["feed:btfriends"] and app.cur_nav() == 1)
check("Select+R1 -> Da thich", press("r1", True) == ["feed:liked"] and app.cur_nav() == 3)
r = press("r1", True); check("Select+R1 -> Ho so (menu tab Ho so)", len(shown) == 1 and shown[0].tabs[shown[0].i][0] == "Hồ sơ" and app.cur_nav() == 4)
check("Select+L1 tu Ho so -> Da thich", "feed:liked" in press("l1", True))
check("Select+L1 -> Ban be", press("l1", True) == ["feed:btfriends"])
check("Select+L1 -> Trang chu", press("l1", True) == ["feed:trend"] and app.cur_nav() == 0)
check("Select+Y -> Luu video", press("y", True) == ["download"])
check("L1 khong Select van la binh luan", press("l1") == ["comments"])
# ---- menu co muc Ban be
hub = app.menu_hub(); labels = [i.label for t in hub.tabs for i in t[1]().items]
check("menu Trang chu co 'Ban be' va 'Dang theo doi'", "Bạn bè" in labels and "Đang theo dõi" in labels)
# ---- ve thanh tren/duoi o ca 4 tab duoi + 3 tab tren, ca video ngang/doc
ovs = {}
app.ov = lambda oid, x, y, cv: ovs.__setitem__(oid, 1)
app.lib.is_liked = lambda i: False
for kind, title in (("trend", "Dành cho bạn"), ("btfriends", "Bạn bè"), ("btfollowing", "Đang theo dõi"), ("liked", "Đã thích"), ("btuser", "Video của tôi")):
    app.feed = ui.Feed(kind, title, items=vids); app.nav_hint = None
    for geo in ((0, 0, 1280, 720), (405, 0, 470, 720)):
        ovs.clear()
        try: app.render_tiktok(*geo); ok = True
        except Exception as e: ok = False; print(e)
        check("ve HUD feed=%s geo=%s" % (kind, geo[2]), ok and ui.OV_NAV in ovs and ui.OV_TOP in ovs)
# ---- cai dat giao dien mac dinh
d = os.path.join(tmp, "bt"); app.BRICKTOK_DATA = d
check("mac dinh = kieu TikTok (lite)", app.ui_mode_get() == "lite")
app.ui_mode_set("classic"); check("BrickTok goc -> tao userdata/classic_ui", os.path.exists(os.path.join(d, "classic_ui")) and app.ui_mode_get() == "classic")
app.ui_mode_set("lite"); check("quay lai kieu TikTok -> xoa classic_ui", not os.path.exists(os.path.join(d, "classic_ui")))
print("\n--- tiktok_nav_test: %d loi" % bad); sys.exit(1 if bad else 0)
