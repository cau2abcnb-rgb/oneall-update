#!/usr/bin/env python3
"""Kiem tra tu dong kiem tra kenh TV: cham xanh (phat duoc) / do (khong phat duoc) / xam (dang kiem tra).
Khong goi mang that: thay urlopen va probe_url bang gia lap.  Chay: GIAITRI_BACKEND=pil python3 tests/giaitri_probe_test.py"""
import os, sys, time, json, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "Relax", "GiaiTri"))
import ui
ui.gfx.init_backend(prefer=os.environ.get("GIAITRI_BACKEND"), probe=False)

ok = bad = 0
def check(name, cond):
    global ok, bad
    if cond: ok += 1; print("PASS", name)
    else: bad += 1; print("FAIL", name)

# ---- gia lap urlopen cho probe_url ----
class Resp:
    def __init__(self, status, body): self.status, self._b = status, body
    def read(self, n=-1): return self._b[:n] if n and n > 0 else self._b
    def getcode(self): return self.status
    def __enter__(self): return self
    def __exit__(self, *a): return False

RESP = {}
def fake_urlopen(req, timeout=None, context=None):
    url = req.full_url
    spec = RESP.get(url, (200, b"#EXTM3U\n#EXTINF:-1,x\nhttp://s/x.m3u8\n"))
    if isinstance(spec, Exception): raise spec
    return Resp(*spec)
ui.urllib.request.urlopen = fake_urlopen

# 1. probe_url: phan loai
RESP["http://a/ok.m3u8"] = (200, b"#EXTM3U\n")
RESP["http://a/mp4.ts"] = (206, b"\x47\x40\x00\x10" * 100)
RESP["http://a/404"] = (404, b"not found")
RESP["http://a/html"] = (200, b"<!DOCTYPE html><html><title>Just a moment...</title>")
RESP["http://a/empty"] = (200, b"")
RESP["http://a/net"] = OSError("connection reset")
check("m3u8 hop le -> xanh", ui.probe_url("http://a/ok.m3u8")[0] is True)
check("dong video 206 -> xanh", ui.probe_url("http://a/mp4.ts")[0] is True)
check("HTTP 404 -> do", ui.probe_url("http://a/404") == (False, "HTTP 404"))
check("trang HTML chan -> do", ui.probe_url("http://a/html")[0] is False)
check("rong -> do", ui.probe_url("http://a/empty")[0] is False)
check("loi mang -> do", ui.probe_url("http://a/net")[0] is False)

# 2. App: luong nen cap nhat cham, luu cache, khong kiem tra lai khi con moi
tmp = tempfile.mkdtemp()
ui.DATA = tmp; ui.CACHE = os.path.join(tmp, "cache")
app = ui.App("/nonexistent", dry=True)
app.state = {"volume": 80}
app.dry = False                       # bat luong kiem tra (van dung gia lap)
calls = []
def fake_probe(url, timeout=6):
    calls.append(url)
    return (url.endswith("good"), "ok" if url.endswith("good") else "HTTP 500")
ui.probe_url = fake_probe

items = [{"title": "Kênh A", "url": "http://k/good"}, {"title": "Kênh B", "url": "http://k/bad"},
         {"title": "Không link", "url": ""}]
m = ui.Menu("KÊNH", [], hint="")
app.fill_list(m, items, "tv", {})
check("hang co link co thuoc tinh url", getattr(m.rows[0], "url", None) == "http://k/good")
check("hang khong link khong co cham", getattr(m.rows[2], "url", None) is None)
check("luc dau dang kiem tra (xam)", app.row_dot(m.rows[0]) == ui.PROBE_COL["wait"])
app.push(m)

def drain(timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        while not app.q.empty():
            app.q.get()()           # chay cac cap nhat ve luong chinh
        if not app._pending and app._pq.empty() and app.q.empty():
            return True
        time.sleep(0.05)
    return False

check("kiem tra xong het", drain())
check("kenh tot -> xanh", app.row_dot(m.rows[0]) == ui.PROBE_COL["ok"])
check("kenh loi -> do", app.row_dot(m.rows[1]) == ui.PROBE_COL["bad"])
check("moi link goi mang dung 1 lan", sorted(calls) == ["http://k/bad", "http://k/good"])
check("ghi probe.json", os.path.exists(os.path.join(tmp, "probe.json")))
check("ghi tong ket: 1 hoat dong, 1 loi", "Hoạt động 1" in app.probe_note(m) and "Lỗi 1" in app.probe_note(m))

# 3. mo lai danh sach: dung cache, khong goi mang lai
calls.clear()
m2 = ui.Menu("KÊNH", [], hint=""); app.fill_list(m2, items, "tv", {})
check("mo lai: cham hien ngay (cache)", app.row_dot(m2.rows[0]) == ui.PROBE_COL["ok"] and app.row_dot(m2.rows[1]) == ui.PROBE_COL["bad"])
drain(); check("mo lai: khong goi mang lai", calls == [])

# 4. cache het han -> kiem tra lai
for k in app.probe_cache: app.probe_cache[k]["ts"] = 0
m3 = ui.Menu("KÊNH", [], hint=""); app.fill_list(m3, items, "tv", {})
drain(); check("het han: kiem tra lai", sorted(calls) == ["http://k/bad", "http://k/good"])

# 5. tat tu kiem tra: khong goi mang, van hien cache
calls.clear(); app.state["probe"] = False
for k in app.probe_cache: app.probe_cache[k]["ts"] = 0
m4 = ui.Menu("KÊNH", [], hint=""); app.fill_list(m4, items, "tv", {})
drain(); check("tat: khong goi mang", calls == [])
check("tat: cham het han thanh xam", app.row_dot(m4.rows[0]) == ui.PROBE_COL["wait"])

# 6. ve cham o che do danh sach va luoi (khong loi)
app.state["probe"] = True
app.probe_cache = {}; app.save_probe()
mv = ui.Menu("KÊNH", [], hint=""); app.fill_list(mv, items, "tv", {}); app.push(mv)
for mode in ("list", "grid"):
    app.state["layout"] = mode
    try:
        out = tempfile.mkdtemp(); cv = app.new_cv(app.W, app.H); app.draw_menu(cv, mv)
        cv.save_png(os.path.join(out, mode + ".png"))
        check("ve %s co cham" % mode, os.path.getsize(os.path.join(out, mode + ".png")) > 1000)
    except Exception as e:
        check("ve %s khong loi (%r)" % (mode, e), False)

print("\n--- giaitri_probe_test: %d dat, %d loi" % (ok, bad))
sys.exit(1 if bad else 0)
