#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kiem thu YouTube trong Giai tri (One All v1.4.8): phan tich ket qua tim kiem, lay luong phat
bang yt-dlp (gia lap), menu Tim YouTube / Thinh hanh, va dinh tuyen phat qua relay.
Khong can mang va khong can yt-dlp that: moi nguon duoc gia lap.
Chay: GIAITRI_BACKEND=pil python3 tests/giaitri_youtube_test.py   (can Pillow)"""
import os, sys, json, stat, tempfile, shutil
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

def video(vid, title, channel, dur, views):
    return {"videoRenderer": {
        "videoId": vid,
        "title": {"runs": [{"text": title}]},
        "ownerText": {"runs": [{"text": channel}]},
        "lengthText": {"simpleText": dur},
        "viewCountText": {"simpleText": views},
    }}

FAKE_SEARCH = {"contents": {"twoColumnSearchResultsRenderer": {"primaryContents": {"sectionListRenderer": {"contents": [
    {"itemSectionRenderer": {"contents": [
        {"channelRenderer": {"title": {"simpleText": "Kênh ABC"}}},
        video("AAAAAAAAAAA", "Bài hát hay", "Ca sĩ X", "3:45", "1.2 triệu lượt xem"),
        {"shelfRenderer": {}},
        video("BBBBBBBBBBB", "Tiêu đề | có dấu gạch", "Kênh Y", "10:00", ""),
        video("CCCCCCCCCCC", "Thứ ba", "Kênh Z", "1:00:00", "5 lượt xem"),
    ]}},
]}}}}}

# ---------------- A. phan tich ket qua tim kiem
items = ytlite.parse_search(FAKE_SEARCH, 20)
check("parse: bo qua channelRenderer va shelf, giu 3 video", len(items) == 3, items)
check("parse: lay dung videoId", items[0]["yt"] == "AAAAAAAAAAA")
check("parse: tieu de ghep tu runs", items[0]["title"] == "Bài hát hay")
check("parse: sub ghep kenh, thoi luong, luot xem", items[0]["sub"] == "Ca sĩ X · 3:45 · 1.2 triệu lượt xem", items[0]["sub"])
check("parse: thieu luot xem thi khong them dau cham", items[1]["sub"] == "Kênh Y · 10:00", items[1]["sub"])
check("parse: tieu de co dau | giu nguyen", items[1]["title"] == "Tiêu đề | có dấu gạch", items[1]["title"])
check("parse: gioi han so ket qua", len(ytlite.parse_search(FAKE_SEARCH, 2)) == 2)
check("parse: JSON la / rong -> danh sach rong", ytlite.parse_search({}, 5) == [] and ytlite.parse_search(None, 5) == [])

# ---------------- B. tim kiem qua mang (gia lap urlopen)
class FakeResp:
    def __init__(self, data): self.data = data
    def read(self): return self.data
    def __enter__(self): return self
    def __exit__(self, *a): return False

real_urlopen = ytlite.urllib.request.urlopen
sent = {}
def fake_urlopen(req, timeout=None, context=None):
    sent["url"] = req.full_url
    sent["body"] = json.loads(req.data.decode("utf-8"))
    return FakeResp(json.dumps(FAKE_SEARCH).encode("utf-8"))
ytlite.urllib.request.urlopen = fake_urlopen
try:
    res = ytlite.search("  nhạc Việt  ", 5)
    check("search: goi dung endpoint innertube", sent["url"].endswith("/youtubei/v1/search"), sent.get("url"))
    check("search: gui dung tu khoa (da cat khoang trang)", sent["body"]["query"] == "nhạc Việt", sent.get("body"))
    check("search: tra ve ket qua", len(res) == 3)
    check("search: tu khoa rong -> khong goi mang", ytlite.search("   ") == [])

    def boom(*a, **k): raise OSError("khong co mang")
    ytlite.urllib.request.urlopen = boom
    try:
        ytlite.search("abc"); check("search loi mang -> YTError", False)
    except ytlite.YTError as e:
        check("search loi mang -> YTError co thong bao tieng Viet", "WiFi" in str(e), str(e))
finally:
    ytlite.urllib.request.urlopen = real_urlopen

# ---------------- C. lay luong phat bang yt-dlp gia lap
def make_fake_ytdlp(body):
    p = os.path.join(tmp, "yt-dlp-fake")
    with open(p, "w") as f:
        f.write("#!/bin/sh\necho \"$@\" >> \"%s/argv.log\"\n%s\n" % (tmp, body))
    os.chmod(p, os.stat(p).st_mode | stat.S_IEXEC | stat.S_IXGRP | stat.S_IXOTH)
    return p

argv_log = os.path.join(tmp, "argv.log")
fake = make_fake_ytdlp('case "$*" in *android*) exit 1;; *) echo "https://rr1.googlevideo.com/videoplayback?id=abc";; esac')
ytlite.YTDLP_CANDIDATES = [fake]
url = ytlite.stream_url("AAAAAAAAAAA")
check("stream: client android loi -> thu client mac dinh, lay duoc URL", url.startswith("https://rr1.googlevideo.com"), url)
calls = open(argv_log).read().splitlines()
check("stream: thu 2 lan (android roi mac dinh)", len(calls) == 2, calls)
check("stream: dung dinh dang muxed 720p (khong bv+ba)", all("-f 22/best[height<=720]" in c for c in calls), calls)
check("stream: co -g va URL watch", all("-g" in c and "watch?v=AAAAAAAAAAA" in c for c in calls), calls)

# khong co dong nao la http -> loi co thong bao
ytlite.YTDLP_CANDIDATES = [make_fake_ytdlp('echo "WARN: something"')]
try:
    ytlite.stream_url("AAAAAAAAAAA"); check("stream khong co URL -> YTError", False)
except ytlite.YTError as e:
    check("stream khong co URL -> YTError co thong bao", "luồng" in str(e), str(e))

# khong co yt-dlp nao
ytlite.YTDLP_CANDIDATES = [os.path.join(tmp, "khong-co")]
real_which = shutil.which
shutil.which = lambda name: None
try:
    ytlite.stream_url("AAAAAAAAAAA"); check("khong co yt-dlp -> YTError", False)
except ytlite.YTError as e:
    check("khong co yt-dlp -> thong bao huong dan dat file", "yt-dlp" in str(e), str(e))
finally:
    shutil.which = real_which

try:
    ytlite.stream_url(""); check("id rong -> YTError", False)
except ytlite.YTError:
    check("id rong -> YTError", True)

# ---------------- D. menu va dinh tuyen trong giao dien
class FakeMpv:
    def __init__(self): self.cmds = []; self.props = {}; self.alive = True
    def cmd(self, *a): self.cmds.append(a); return True
    def set(self, k, v): self.props[k] = v; return True

app = ui.App("/nonexistent", dry=True)
app.state = {"volume": 80}
app.sources = ui.load_sources()
app.mpv = FakeMpv()
app.bg = lambda work, done=None: (lambda r: done(r) if done else None)(_safe(work))
def _safe(work):
    try: return work()
    except Exception as e: return e

home = app.home()
yt_row = [r for r in home.rows if r.label == "YouTube"]
check("trang chu co muc YouTube", len(yt_row) == 1)
yt_row[0].act()
ym = app.stack[-1]
check("mo YouTube: 2 muc Tim video va Thinh hanh", [r.label for r in ym.rows] == ["Tìm video YouTube", "Thịnh hành"], [r.label for r in ym.rows])

# thinh hanh: dung ytlite.trending
ytlite.trending = lambda limit=20: ytlite.parse_search(FAKE_SEARCH, limit)
ym.rows[1].act()
fm = app.stack[-1]
check("Thinh hanh mo man hinh ket qua", fm.title == "THỊNH HÀNH", fm.title)
check("Thinh hanh: hien 3 video", len(fm.rows) == 3, len(fm.rows))
check("Thinh hanh: dong la tieu de, dong phu la kenh", fm.rows[0].label == "Bài hát hay" and fm.rows[0].sub.startswith("Ca sĩ X"), fm.rows[0].sub)

# tim kiem: go tu khoa -> ytlite.search
seen = {}
ytlite.search = lambda q, limit=20: (seen.__setitem__("q", q), ytlite.parse_search(FAKE_SEARCH, limit))[1]
app.search_yt("nhạc Việt")
sm = app.stack[-1]
check("Tim YouTube: goi ytlite.search voi tu khoa", seen.get("q") == "nhạc Việt", seen)
check("Tim YouTube: tieu de ket qua co tu khoa", lang.T(sm.title) == "TÌM YOUTUBE: nhạc Việt", lang.T(sm.title))
check("Tim YouTube: co 3 ket qua", len(sm.rows) == 3, len(sm.rows))

# loi mang khi tim -> thong bao tren man hinh, khong crash
def net_fail(q, limit=20): raise ytlite.YTError("Không kết nối được YouTube. Kiểm tra WiFi rồi thử lại.")
ytlite.search = net_fail
app.search_yt("abc")
em = app.stack[-1]
check("loi mang: man hinh ket qua hien thong bao loi", "WiFi" in em.empty and not em.rows, em.empty)

# phat: chon video -> stream_url -> relay -> loadfile
ytlite.search = lambda q, limit=20: ytlite.parse_search(FAKE_SEARCH, limit)
app.search_yt("abc")
sm = app.stack[-1]
got = {}
ytlite.stream_url = lambda vid: (got.__setitem__("vid", vid), "https://rr1.googlevideo.com/videoplayback?id=abc")[1]
sm.rows[0].act()
check("phat: lay luong dung videoId", got.get("vid") == "AAAAAAAAAAA", got)
loads = [c for c in app.mpv.cmds if c and c[0] == "loadfile"]
check("phat: mpv nhan loadfile qua relay 127.0.0.1", bool(loads) and loads[-1][1].startswith("http://127.0.0.1:"), loads)
check("phat: che do yt (khong tu sang video ke)", app.mode == "yt", app.mode)
check("phat: dang o trang thai playing", app.playing is True)

# het phim -> khong tu chuyen sang video ke (mode yt)
app.on_mpv({"event": "property-change", "name": "eof-reached", "data": True})
check("eof o che do yt: khong tu sang video ke", app.pidx == 0, (app.pidx, app.playing))

# luong phat loi -> thong bao, dung phat
app.stop_play()
def play_fail(vid): raise ytlite.YTError("Không lấy được luồng video. Video có thể bị giới hạn vùng hoặc cần cập nhật yt-dlp.")
ytlite.stream_url = play_fail
loads_before = len(app.mpv.cmds)
sm.rows[1].act()
check("loi luong: khong gui loadfile", len([c for c in app.mpv.cmds[loads_before:] if c and c[0] == "loadfile"]) == 0)
check("loi luong: dung trang thai phat", app.playing is False)
check("loi luong: hien thong bao tieng Viet", "luồng" in (app.toast_txt or ""), app.toast_txt)

# ---------------- E. lang: chuoi moi co ban dich tieng Anh
lang.set_lang("en")
check("EN: menu YOUTUBE", lang.T("YOUTUBE") == "YOUTUBE")
check("EN: thong bao loi luong duoc dich", lang.T("Không lấy được luồng video. Video có thể bị giới hạn vùng hoặc cần cập nhật yt-dlp.").startswith("Could not get"))
check("EN: tim kiem co tu khoa", lang.L("TÌM YOUTUBE: %s", "abc").render() == "SEARCH YOUTUBE: abc")
lang.set_lang("vi")

shutil.rmtree(tmp, ignore_errors=True)
print("\nTONG: %d dat, %d loi" % (ok, bad))
sys.exit(1 if bad else 0)
