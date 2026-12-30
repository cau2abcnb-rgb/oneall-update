#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2.8.0: ban luu danh sach (hien ngay), hien dan tung kenh, lay san link. Khong dung mang."""
import os, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Relax", "GiaiTri"))
import ui, kiemhiep, ytplay
ui.gfx.init_backend(probe=False)
ui.DATA = tempfile.mkdtemp(); ui.CACHE = os.path.join(ui.DATA, "cache"); ui.LOGF = os.path.join(ui.DATA, "log")


def new_app():
    app = ui.App("/nonexistent", dry=True)
    app.bg = lambda work, done=None: _run(work, done)
    app.post = lambda fn: fn()
    return app


def _run(work, done):
    try:
        res = work()
    except Exception as e:
        res = e
    if done:
        done(res)


def film(i):
    return {"vid": "v%010d" % i, "title": "Phim %d" % i, "secs": 4000, "yt": True, "thumb": "x", "sub": "k"}


calls = []
app = new_app()
app.kh_fetch = lambda tab, sidx=0, query="", on_part=None: (calls.append((tab, sidx)), [film(1), film(2)])[1]
app.kh_open(); br = app.stack[-1]
assert br.loading and not br.items
br.load_at = 0; app.kh_load(br)
assert [x["vid"] for x in br.items] == [film(1)["vid"], film(2)["vid"]]

app2 = new_app()                                  # mo lai app: co ngay, khong goi mang
app2.kh_open(); br = app2.stack[-1]
assert len(br.items) == 2 and not br.loading and not br.load_at


def offline(*a, **k):
    raise ytplay.PlayError("Không kết nối được YouTube.", "URLError")


app2.kh_fetch = offline
br.cur = 1; app2.kh_load(br, force=True)          # mat mang: van giu danh sach
assert len(br.items) == 2 and br.cur == 1 and not br.err
app2.kh_fetch = lambda *a, **k: [film(3), film(1), film(2)]
app2.kh_load(br)                                  # cap nhat ngam: con tro o dung phim cu
assert br.items[br.cur]["vid"] == film(2)["vid"] and len(br.items) == 3
assert not app2.kh_store().put(app2.kh_key(br.tab, br.sidx), [film(9)]) and not app2.kh_store().put(app2.kh_key(br.tab, br.sidx), [])
print("ban_luu: DAT")

# hien dan: moi kenh tra loi la goi on_part
parts = []
def page(q, t):
    n = 1 if q.startswith("YOUKU") else 2
    return [dict(film(n), channel_id=kiemhiep.VN_CHANNELS[0][1])], None
kiemhiep.find("x", 0, page, channels=(("YOUKU", kiemhiep.VN_CHANNELS[0][1]), ("WeTV", kiemhiep.VN_CHANNELS[0][1])),
              on_part=parts.append)
assert [len(p) for p in parts[:2]] == [1, 2]
print("hien_dan: DAT")

# lay san link: bam A dung link da lay, moi link dung mot lan
n = []
ytplay.resolve = lambda vid: (n.append(vid), {"url": "u%d" % len(n), "ua": "a"})[1]
app.kh_preresolve("abcdefghijk")
assert app.kh_link("abcdefghijk")["url"] == "u1" and len(n) == 1
assert app.kh_link("abcdefghijk")["url"] == "u2"
print("lay_san_link: DAT")

# tai san: moi muc duoc luu; mat mang thi dung sau 3 lan
w = new_app(); w._kh_store = ui.kh_cache.Store(os.path.join(tempfile.mkdtemp(), "l.json"))
w.thumb_bytes = lambda url: b""
w.kh_fetch = lambda tab, sidx=0, query="", on_part=None: [film(1)]
w.kh_warmup(pause=0)
assert all(w.kh_store().get(w.kh_key(t[0], i)) for t in kiemhiep.TABS for i in range(len(t[6])))
w._kh_store = ui.kh_cache.Store(os.path.join(tempfile.mkdtemp(), "l.json"))
tries = []
w.kh_fetch = lambda *a, **k: (tries.append(1), offline())[1]
w.kh_warmup(pause=0)
assert len(tries) == 3
print("tai_san: DAT")

# ve man hinh co ban luu
cv = app.new_cv(app.W, app.H); app.draw_browser(cv, app.stack[-1])
print("ve: DAT")
