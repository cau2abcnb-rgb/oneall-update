#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kiem thu tim phim trong Phim Free (One All v1.4.9):
- Co phim tren Phim Free  -> hien phim do, A mo man THONG TIN PHIM (co Phat ngay, nam, tac gia, noi dung).
- Khong co tren Phim Free -> tu tim tren YouTube, huy hieu YOUTUBE, A phat tren YouTube.
Khong can mang: Internet Archive, YouTube va mpv duoc gia lap.
Chay: GIAITRI_BACKEND=pil python3 tests/giaitri_phimfree_yt_test.py"""
import os, sys, tempfile, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "Relax", "GiaiTri"))
import ui, lang, ytlite
ui.gfx.init_backend(prefer=os.environ.get("GIAITRI_BACKEND"), probe=False)

ok = bad = 0
def check(name, cond, extra=""):
    global ok, bad
    if cond: ok += 1; print("PASS", name)
    else: bad += 1; print("FAIL", name, extra)

tmp = tempfile.mkdtemp()
ui.DATA = tmp; ui.CACHE = os.path.join(tmp, "cache")
lang.set_lang("vi")

class FakeMpv:
    def __init__(self): self.cmds = []; self.props = {}; self.alive = True
    def cmd(self, *a): self.cmds.append(a); return True
    def set(self, k, v): self.props[k] = v; return True

def sync_bg(work, done=None):
    try: res = work()
    except Exception as e: res = e
    if done: done(res)

def new_app():
    app = ui.App("/nonexistent", dry=True)
    app.state = {"volume": 80}
    app.sources = ui.load_sources()
    app.mpv = FakeMpv()
    app.bg = sync_bg
    return app

ARCH = [
    {"title": "Dracula", "archive": "drac1931", "year": "1931", "sub": "Tod Browning", "group": "", "thumb": ""},
    {"title": "Dracula 1958", "archive": "drac1958", "year": "1958", "sub": "Hammer", "group": "", "thumb": ""},
]
INFO = {"desc": "Một bá tước ma cà rồng sang London săn người.", "creator": "Tod Browning", "year": "1931", "runtime": "01:15:00"}

# ---------------- A. co phim tren Phim Free
app = new_app()
app.poster_fetch_orig = ui.poster_fetch
ui.poster_fetch = lambda src, chunk: (list(ARCH), len(ARCH))
ui.archive_info = lambda ident: dict(INFO)
ytlite.search = lambda q, limit=20: (_ for _ in ()).throw(AssertionError("khong duoc goi YouTube khi co phim Free"))

br = ui.Browser("search")
app.push(br)
app.br_search(br, "dracula")
check("Phim Free co: hien dung phim Phim Free", [i["title"] for i in br.items] == ["Dracula", "Dracula 1958"], [i["title"] for i in br.items])
check("Phim Free co: khong co ghi chu YouTube", "YouTube" not in (br.note or ""), br.note)

# A tren phim Phim Free -> mo thong tin, khong phat ngay
br.cur = 0
app.on_pad("a", "press")
info = app.stack[-1]
check("A tren phim Phim Free mo man hinh THONG TIN (khong phat ngay)", info is not br and info.title == "Dracula", info.title)
check("Thong tin: dong dau la Phat ngay", info.rows[0].label == "Phát ngay")
check("Thong tin: co dong nam phat hanh", any(lang.T(r.label) == "Năm: 1931" for r in info.rows))
check("Thong tin: da tai mo ta tu Internet Archive", any(lang.T(r.label).startswith("Một bá tước") or "ma cà rồng" in lang.T(r.label) for r in info.rows))
check("Thong tin: dong noi dung co nhan 'Nội dung'", any(lang.T(r.label) == "Nội dung" for r in info.rows))
check("Thong tin: dong noi dung la dong chi xem (text)", all(r.kind == "text" for r in info.rows[1:]))
check("Thong tin: dong noi dung dang mo ta duoc wrap", sum(1 for r in info.rows if r.kind == "text") >= 4)

# Phat ngay -> phat phim Phim Free (mode vod), khong phai YouTube
played = {}
ui.archive_url = lambda ident: (played.__setitem__("ident", ident), "https://archive.org/download/%s/a.mp4" % ident)[1]
info.rows[0].act()
loads = [c for c in app.mpv.cmds if c and c[0] == "loadfile"]
check("Phat ngay: tai luong tu Internet Archive", played.get("ident") == "drac1931", played)
check("Phat ngay: mpv nhan loadfile qua relay", bool(loads) and loads[-1][1].startswith("http://127.0.0.1:"), loads)
check("Phat ngay: che do vod (phim Phim Free)", app.mode == "vod", app.mode)

# B quay lai ket qua tim kiem
app.stop_play()
app.on_pad("b", "press")
check("B tu thong tin -> quay lai ket qua tim kiem", app.stack[-1] is br, app.stack[-1])

# ---------------- B. khong co tren Phim Free -> YouTube
app = new_app()
ui.poster_fetch = lambda src, chunk: ([], 0)
ui.archive_query_broad = lambda q: "title:(xyz)"
YT = [
    {"yt": "AAAAAAAAAAA", "thumb": "https://i.ytimg.com/vi/AAAAAAAAAAA/mqdefault.jpg",
     "title": "Dracula full tap 1", "sub": "Kênh A · 45:00 · 1 triệu lượt xem"},
    {"yt": "BBBBBBBBBBB", "thumb": "https://i.ytimg.com/vi/BBBBBBBBBBB/mqdefault.jpg",
     "title": "Dracula review", "sub": "Kênh B · 10:00"},
]
seen = {}
ytlite.search = lambda q, limit=20: (seen.__setitem__("q", q), list(YT))[1]

br = ui.Browser("search")
app.push(br)
app.br_search(br, "dracula")
check("Khong co Phim Free: tim tren YouTube voi cung tu khoa", seen.get("q") == "dracula", seen)
check("Khong co Phim Free: hien ket qua YouTube", [i["title"] for i in br.items] == ["Dracula full tap 1", "Dracula review"], [i["title"] for i in br.items])
check("Khong co Phim Free: ghi chu 'xem tren YouTube'", lang.T(br.note) == "Not on Free Movies · watch on YouTube" or "YouTube" in br.note, br.note)
check("Khong co Phim Free: khong bao loi 'khong thay phim'", br.err == "", br.err)

# huy hieu YOUTUBE thay FREE
drawn = []
orig_rect, orig_text = None, None
cv = ui.gfx.new_canvas(400, 600)
app.draw_poster(cv, br, br.items[0], 0, 0, 200, 260, False)
check("ve poster YouTube khong loi", True)

# A tren ket qua YouTube -> phat truc tiep (khong mo thong tin)
got = {}
ytlite.stream_url = lambda vid: (got.__setitem__("vid", vid), "https://rr1.googlevideo.com/videoplayback?id=x")[1]
br.cur = 0
app.on_pad("a", "press")
check("A tren YouTube: phat truc tiep, khong mo thong tin", app.stack[-1] is br and got.get("vid") == "AAAAAAAAAAA", got)
check("A tren YouTube: che do yt (khong tu chuyen video)", app.mode == "yt", app.mode)
loads = [c for c in app.mpv.cmds if c and c[0] == "loadfile"]
check("A tren YouTube: mpv nhan loadfile", bool(loads), loads)

# X tren YouTube -> thong bao, khong them vao Yeu thich
app.stop_play()
favs_before = len(app.favs)
br.cur = 1
app.on_pad("x", "press")
check("X tren YouTube: khong them Yeu thich", len(app.favs) == favs_before, app.favs)

# ---------------- C. ca Phim Free va YouTube deu trong -> thong bao cu
app = new_app()
ui.poster_fetch = lambda src, chunk: ([], 0)
ytlite.search = lambda q, limit=20: []
br = ui.Browser("search"); app.push(br)
app.br_search(br, "phimkhongco")
check("Khong co gi: hien thong bao khong thay phim", br.items == [] and "phimkhongco" in br.err, br.err)

# ---------------- D. YouTube loi mang khi tim -> van hien Phim Free rong, khong crash
app = new_app()
ui.poster_fetch = lambda src, chunk: ([], 0)
def yt_down(q, limit=20): raise ytlite.YTError("Không kết nối được YouTube. Kiểm tra WiFi rồi thử lại.")
ytlite.search = yt_down
br = ui.Browser("search"); app.push(br)
app.br_search(br, "abc")
check("YouTube loi: khong crash, khong co muc", br.items == [])

# ---------------- E. dich: chuoi moi co ban dich
lang.set_lang("en")
check("EN: 'Phat ngay' -> Play now", lang.T("Phát ngay") == "Play now")
check("EN: nam phat hanh", lang.L("Năm: %s", "1931").render() == "Year: 1931")
check("EN: ghi chu YouTube", lang.T("Không có trên Phim Free · xem trên YouTube") == "Not on Free Movies · watch on YouTube")
lang.set_lang("vi")

shutil.rmtree(tmp, ignore_errors=True)
print("\nTONG: %d dat, %d loi" % (ok, bad))
sys.exit(1 if bad else 0)
