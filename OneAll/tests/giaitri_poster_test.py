#!/usr/bin/env python3
"""Kiem tra giao dien Phim le / Phim bo kieu poster va cau truc Kenh TV > Kenh phim.
Chay: GIAITRI_BACKEND=pil python3 tests/giaitri_poster_test.py  (can Pillow). Khong can mang: nguon duoc gia lap."""
import os, sys, io, json, time, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "Relax", "GiaiTri"))
import ui
ui.gfx.init_backend(prefer=os.environ.get("GIAITRI_BACKEND"), probe=False)

ok = bad = 0
def check(name, cond):
    global ok, bad
    if cond: ok += 1; print("PASS", name)
    else: bad += 1; print("FAIL", name)

tmp = tempfile.mkdtemp()
ui.DATA = tmp; ui.CACHE = os.path.join(tmp, "cache")
app = ui.App("/nonexistent", dry=True)
app.state = {"volume": 80}
app.sources = ui.load_sources()
app.dry = True
posted = []
app.bg = lambda work, done=None: (lambda r: done(r) if done else None)(_safe(work))
def _safe(work):
    try: return work()
    except Exception as e: return e

# ---- 1. cau truc menu
home = app.home()
labels = [r.label for r in home.rows]
check("trang chu: Kenh TV, Phim thuyet minh (khong con Phim Free)", labels[:2] == ["Kênh TV", "Phim thuyết minh"] and "Phim Free" not in labels and "Phim lẻ" not in labels)
home.rows[1].act(); fb = app.stack[-1]
check("Phim thuyet minh mo man hinh co tab, tab dau Phim bo", isinstance(fb, ui.Browser) and fb.kh and fb.tab == "bo")
check("Phim thuyet minh co du tab, khong lap", [t for t, _ in fb.tabs] == ["fav", "bo", "le", "dh", "ng", "vn", "search"])
app.pop()
app.stack = [home]
app.open_sources("tv"); tvm = app.stack[-1]
tvl = [r.label for r in tvm.rows]
check("Kenh TV co muc 'Kenh phim'", "Kênh phim" in tvl)
check("Kenh TV khong con 'Phim' / 'Phim bo' cu", "Phim" not in tvl and "Phim bộ" not in tvl)
check("Kenh TV them nguon Free-TV", any("Free-TV" in l for l in tvl))
tvm.rows[tvl.index("Kênh phim")].act(); km = app.stack[-1]
kl = [r.label for r in km.rows]
check("Kenh phim: co Tim phim", kl[0] == "Tìm phim")
check("Kenh phim: chua cac muc phim cu (phim le, phim bo...)", any("Phim lẻ" in l for l in kl) and any("Phim bộ" in l for l in kl))
check("Kenh phim: chua kenh phim 24/7", any("Kênh phim 24/7" in l for l in kl))
check("tieu de Kenh phim", km.title == "KÊNH PHIM")

# ---- 2. nguon poster
ps = app.sources["poster"]
check("co 4 tab nguon poster", all(k in ps and len(ps[k]) >= 3 for k in ("new", "le", "bo", "hh")))
check("nguon phim le >= 5", len(ps["le"]) >= 5)

# ---- 3. gia lap Internet Archive: 130 muc, moi dot 48
def fake_fetch(src, chunk):
    base = (chunk - 1) * ui.POSTER_ROWS
    n = min(ui.POSTER_ROWS, max(0, 130 - base))
    return [{"title": "Phim %s %d" % (src["name"][:6], base + i), "archive": "id%d" % (base + i), "year": str(1950 + i % 50),
             "sub": "Internet Archive", "tag": "Internet Archive", "thumb": ""} for i in range(n)], 130
real_fetch = ui.poster_fetch
ui.poster_fetch = fake_fetch
app.stack = [app.home()]
app.open_browser("le"); br = app.stack[-1]
check("mo Phim le: tab le, 48 muc dau", br.tab == "le" and len(br.items) == 48 and br.total == 130)
check("tong trang = 17", -(-br.total // ui.Browser.PER) == 17)
app.on_pad("down", "down"); check("xuong = +4", br.cur == 4)
app.on_pad("right", "down"); check("phai = +1", br.cur == 5)
app.on_pad("r2", "down"); check("R2 = sang trang (+8)", br.cur == 13)
app.on_pad("l2", "down"); check("L2 = ve trang (-8)", br.cur == 5)
br.cur = 41; app.br_more(br)
check("gan cuoi dot -> tu tai them", len(br.items) == 96)
br.cur = 90; app.br_more(br); check("tai dot 3", len(br.items) == 130)
br.cur = 129; app.on_pad("down", "down"); check("o cuoi khong vuot", br.cur == 129)
app.on_pad("r2", "down"); check("R2 o cuoi khong vuot", br.cur == 129)

# ---- 4. tab bar
br.cur = 2; app.on_pad("up", "down")
check("len o hang dau -> thanh tab", br.focus == "tabs")
app.on_pad("right", "down"); check("phai tren tab -> Phim bo", br.tab == "bo" and br.focus == "tabs")
app.on_pad("right", "down"); check("phai tiep -> Hoat hinh", br.tab == "hh")
app.on_pad("left", "down"); app.on_pad("left", "down"); app.on_pad("left", "down")
check("trai ve Moi cap nhat", br.tab == "new")
app.on_pad("left", "down"); check("trai ve Yeu thich", br.tab == "fav")
app.on_pad("left", "down"); check("vong sang Tim kiem", br.tab == "search")
app.on_pad("right", "down"); app.on_pad("right", "down"); app.on_pad("right", "down")
check("quay lai Phim le", br.tab == "le")
app.on_pad("down", "down"); check("xuong tu tab -> luoi", br.focus == "grid")

# ---- 5. doi nguon L1/R1
n0 = br.srcs[br.sidx]["name"]
app.on_pad("r1", "down"); check("R1 doi nguon", br.sidx == 1)
app.on_pad("l1", "down"); app.on_pad("l1", "down"); check("L1 vong nguon", br.sidx == len(br.srcs) - 1)
br.load_at = 0; app.br_load(br)
check("tai lai dot dau sau khi doi nguon", len(br.items) == 48)

# ---- 6. yeu thich
br.cur = 3; app.on_pad("x", "down")
check("X them yeu thich", len(app.favs) == 1 and app.is_fav(br.items[3]))
check("luu favs.json", os.path.exists(os.path.join(tmp, "favs.json")))
app2 = ui.App("/nonexistent", dry=True)
check("nap lai yeu thich", len(app2.favs) == 1)
app.on_pad("x", "down"); check("X lan 2 bo yeu thich", len(app.favs) == 0)
app.on_pad("x", "down")
app.br_switch(br, "fav"); check("tab Yeu thich co 1 muc", len(br.items) == 1)
br.focus = "grid"; app.on_pad("x", "down"); check("bo thich ngay trong tab Yeu thich", len(br.items) == 0 and len(app.favs) == 0)

# ---- 7. tim kiem
ui.poster_fetch = real_fetch
seen_q = []
def fake_page(q, sort="downloads desc", page=1, rows=48):
    seen_q.append((q, page))
    return [{"title": "Hoạt hình 3D %d-%d" % (page, i), "archive": "n%d_%d" % (page, i), "year": "2010", "sub": "x", "thumb": ""} for i in range(48)], 120
ui.archive_page = fake_page
app.br_search(br, "phim hoạt hình 3d")
q0 = seen_q[0][0]
check("tim tren toan Internet Archive (khong gioi han bo suu tap)", "collection:" not in q0 and q0.startswith("mediatype:movies AND ("))
check("tim: dich 'hoat hinh' sang animation/cartoon, giu 3d, bo tu 'phim'", "title:(animation OR cartoon OR animated)" in q0 and "title:(3d)" in q0 and "phim" not in q0)
check("tim: tong so ket qua lay tu Internet Archive (120)", br.tab == "search" and br.total == 120 and br.chunk == 1)
br.cur = 45; app.br_more(br)
check("tim: co phan trang, tai them dot 2 (96 muc)", seen_q[-1][1] == 2 and len(br.items) == 96)
app.br_search(br, "nosferatu")
check("tim phim -> tab Tim kiem co ket qua", br.tab == "search" and len(br.items) >= 1 and br.items[0]["tag"] == "Internet Archive")
app.br_switch(br, "le"); app.br_switch(br, "search")
check("quay lai Tim kiem: tim lai tu khoa cu", br.query == "nosferatu" and len(br.items) >= 1)
app.br_ask(br); check("START/A mo man hinh tim phim (co 'Go ten phim moi')", app.stack[-1].rows[0].label == "Gõ tên phim mới"); app.pop()

ui.poster_fetch = fake_fetch
# ---- 8. phat tu poster
played = []
app.play_list = lambda items, i, mode: played.append((items[i]["title"], mode))
app.br_switch(br, "le", now=True); br.focus = "grid"; br.cur = 2; app.on_pad("a", "down")
check("A tren poster -> phat (che do vod)", played and played[0][1] == "vod")

# ---- 9. danh sach M3U cua nguoi dung co tvg-logo -> poster, chia le/bo theo nhom
ui.poster_fetch = real_fetch
d = os.path.join(tmp, "phim"); os.makedirs(d)
open(os.path.join(d, "mine.m3u"), "w", encoding="utf-8").write(
    '#EXTM3U\n#EXTINF:-1 tvg-logo="http://x/a.jpg" group-title="Phim lẻ",Phim A (2020)\nhttp://x/a.mp4\n'
    '#EXTINF:-1 tvg-logo="http://x/b.jpg" group-title="Phim bộ",Phim B tập 1\nhttp://x/b.mp4\n')
ui.EXT_USER = tmp; ui.DATA = os.path.join(tmp, "nodata")
app.sources = ui.load_sources(); ui.DATA = tmp
le = app.poster_sources("le"); bo = app.poster_sources("bo")
mine_le = [x for x in le if x.get("user")]; mine_bo = [x for x in bo if x.get("user")]
check("nguon cua ban xuat hien o Phim le va Phim bo", len(mine_le) == 1 and len(mine_bo) == 1)
il, _ = ui.poster_fetch(mine_le[0], 1); ib, _ = ui.poster_fetch(mine_bo[0], 1)
check("Phim le chi lay nhom phim le", [x["title"] for x in il] == ["Phim A (2020)"])
check("Phim bo lay nhom phim bo", [x["title"] for x in ib] == ["Phim B tập 1"])
check("lay duoc nam tu ten phim", il[0]["year"] == "2020")
check("lay duoc logo lam poster", il[0]["thumb"] == "http://x/a.jpg")

# ---- 10. ve man hinh poster voi anh gia
from PIL import Image, ImageDraw
def fake_jpg(i):
    im = Image.new("RGB", (200 + i * 7, 300), ((i * 53) % 255, (i * 97) % 255, (i * 31) % 255))
    ImageDraw.Draw(im).ellipse([20, 40, 170, 190], fill=(255 - (i * 40) % 255, 200, 90))
    b = io.BytesIO(); im.save(b, "JPEG"); return b.getvalue()
app.dry = False
app.thumb_bytes = lambda url: fake_jpg(int(url.rsplit("/", 1)[1]))
app.post = lambda fn: fn()
class SyncQ:
    def __init__(s): s.l = []
    def put(s, k): s.l.append(k)
app._tq = SyncQ(); app._tworkers = True
br = ui.Browser("le"); app.stack = [app.home(), br]
side, top, cw, ch, gap = app.br_geom(app.W, app.H)
check("o poster ti le dung (dai > rong)", ch > cw > 150)
br.srcs = app.poster_sources("le")
br.items = [{"title": "Nosferatu: Một bản giao hưởng kinh hoàng %d" % i, "archive": "id%d" % i, "year": str(1920 + i), "sub": "Internet Archive",
             "tag": "Internet Archive", "thumb": "http://x/%d" % i} for i in range(1, 17)]
br.total = 640; br.cur = 1
cv = app.new_cv(app.W, app.H); app.draw_browser(cv, br)
check("ve lan 1 xep hang cho tai anh", len(app._tq.l) >= 8)
for key in list(app._tq.l):
    try: app.on_thumb(key, ui.gfx.load_image(fake_jpg(int(key[0].rsplit("/", 1)[1])), key[1], key[2]))
    except Exception as e: print("thumb", e)
app.favs = [br.items[2]]
out = tempfile.mkdtemp()
cv = app.new_cv(app.W, app.H); app.draw_browser(cv, br); cv.save_png(os.path.join(out, "poster.png"))
check("ve poster co anh -> PNG", os.path.getsize(os.path.join(out, "poster.png")) > 20000)
if os.environ.get("KEEP_PNG"): import shutil; shutil.copy(os.path.join(out, "poster.png"), os.environ["KEEP_PNG"])
app.thumbs.clear()
for k in range(70): app.on_thumb(("u%d" % k, 1, 1), None)
check("RAM: toi da 60 anh", len(app.thumbs) <= 60)
br.focus = "tabs"; br.tab = "search"; br.items = []; br.total = 0
cv = app.new_cv(app.W, app.H); app.draw_browser(cv, br)
check("ve tab rong khong loi", True)

print("\n--- giaitri_poster_test: %d dat, %d loi" % (ok, bad))
sys.exit(1 if bad else 0)
