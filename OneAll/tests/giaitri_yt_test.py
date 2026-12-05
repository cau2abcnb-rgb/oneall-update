#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kiem thu YouTube trong Giai tri: tim bang YouTube Data API (gia lap), hien poster,
A chi mo man chi tiet (KHONG phat), khoa khong ghi ra log, va ma khong co yt-dlp.
Chay: python3 tests/giaitri_yt_test.py"""
import io, json, os, sys, tempfile, urllib.error, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
GT = os.path.join(HERE, "..", "Relax", "GiaiTri")
sys.path.insert(0, GT)
import ui, ytapi, lang
ui.gfx.init_backend(prefer=os.environ.get("GIAITRI_BACKEND"), probe=False)

ok = bad = 0
def check(name, cond, extra=""):
    global ok, bad
    if cond: ok += 1; print("PASS", name)
    else: bad += 1; print("FAIL", name, extra)

tmp = tempfile.mkdtemp()
ui.DATA = tmp; ui.CACHE = os.path.join(tmp, "cache"); ui.LOGF = os.path.join(tmp, "giaitri.log")
FAKE_KEY = "AIzaSyFAKEKEY_" + "x" * 24

# ---------- 1. ytapi: phan tich, loi, khoa
resp = {"items": [
    {"id": {"kind": "youtube#video", "videoId": "dQw4w9WgXcQ"},
     "snippet": {"title": "Tom &amp; Jerry - tập 1", "channelTitle": "Kênh A",
                 "publishedAt": "2024-05-01T10:00:00Z",
                 "thumbnails": {"medium": {"url": "https://i.ytimg.com/vi/dQw4w9WgXcQ/mqdefault.jpg"}}}},
    {"id": {"kind": "youtube#channel", "channelId": "UC1"}, "snippet": {"title": "kênh, không phải video"}},
]}
items = ytapi.parse_search(resp)
check("parse: chi lay video (bo kenh)", len(items) == 1, items)
check("parse: giai ma &amp; trong tieu de", items[0]["title"] == "Tom & Jerry - tập 1")
check("parse: link youtu.be", items[0]["url"] == "https://youtu.be/dQw4w9WgXcQ")
check("parse: nam xuat ban + ten kenh", items[0]["year"] == "2024" and items[0]["channel"] == "Kênh A")
check("parse: khong co archive (khong dung duong phat cua Internet Archive)", items[0]["archive"] is None)
check("loi: het han muc -> thong bao rieng", "hạn mức" in ytapi.error_message(403, json.dumps({"error": {"errors": [{"reason": "quotaExceeded"}]}})))
check("loi: khoa sai (400)", "không hợp lệ" in ytapi.error_message(400, json.dumps({"error": {"errors": [{"reason": "keyInvalid"}]}})))
check("loi: chua bat API (403 accessNotConfigured)", "chưa được bật" in ytapi.error_message(403, json.dumps({"error": {"errors": [{"reason": "accessNotConfigured"}]}})))
kp = os.path.join(tmp, "youtube_key.txt")
open(kp, "w", encoding="utf-8").write("  %s \n" % FAKE_KEY)
check("doc khoa: bo khoang trang/xuong dong", ytapi.read_key(extra_paths=(kp,)) == FAKE_KEY)
open(kp, "w", encoding="utf-8").write("ngan")
check("khoa qua ngan / sai dinh dang -> bi bo qua", ytapi.read_key(extra_paths=(kp,)) is None)
check("khong co file -> None", ytapi.read_key(extra_paths=(os.path.join(tmp, "khong_co.txt"),)) is None)
# file khoa do Windows tao: co BOM, UTF-16, xuong dong CRLF (truong hop thuc te tren the nho RELAX)
for name, raw in {"bom": b"\xef\xbb\xbf" + (FAKE_KEY + "\r\n").encode(), "utf16": (FAKE_KEY + "\r\n").encode("utf-16"),
                  "crlf": (FAKE_KEY + "\r\n").encode()}.items():
    fp = os.path.join(tmp, name + ".txt"); open(fp, "wb").write(raw)
    check("khoa tu file Windows (%s) duoc doc dung" % name, ytapi.read_key(extra_paths=(fp,)) == FAKE_KEY)
fp = os.path.join(tmp, "rong.txt"); open(fp, "wb").write(b"\n  \n")
check("file co noi dung sai -> trang thai invalid (khong nhan nham la 'chua co')", ytapi.read_key_status(extra_paths=(fp,))[1] == "invalid")
check("khong co file -> trang thai missing", ytapi.read_key_status(extra_paths=(os.path.join(tmp, "none.txt"),))[1] == "missing")

class FakeResp(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): return False
def fake_urlopen_ok(req, timeout=None, context=None):
    fake_urlopen_ok.url = req.full_url
    return FakeResp(json.dumps(resp).encode("utf-8"))
def fake_urlopen_quota(req, timeout=None, context=None):
    raise urllib.error.HTTPError(req.full_url, 403, "Forbidden", {}, io.BytesIO(json.dumps({"error": {"errors": [{"reason": "quotaExceeded"}]}}).encode()))

real_urlopen = urllib.request.urlopen
urllib.request.urlopen = fake_urlopen_ok
res = ytapi.search(FAKE_KEY, "  tom   jerry ")
check("search: goi dung API chinh thuc + khoa + tu khoa da gon", "googleapis.com/youtube/v3/search" in fake_urlopen_ok.url and "key=" + FAKE_KEY in fake_urlopen_ok.url and "q=tom+jerry" in fake_urlopen_ok.url, fake_urlopen_ok.url)
check("search: tra ve video", len(res) == 1)
urllib.request.urlopen = fake_urlopen_quota
try:
    ytapi.search(FAKE_KEY, "x"); quota_msg = None
except ytapi.YTError as e:
    quota_msg = str(e)
check("search: het han muc -> YTError co thong bao", quota_msg and "hạn mức" in quota_msg, quota_msg)
urllib.request.urlopen = real_urlopen

# ---------- 2. giao dien: tab YouTube, poster, A mo chi tiet (khong phat)
check("tab YouTube co trong thanh tab", any(t == "yt" for t, _ in ui.Browser.TABS))
check("lich su YouTube tach rieng khoi lich su phim", ui.yt_hist_path() != ui.hist_path())

app = ui.App("/nonexistent", dry=True)
app.state = {"volume": 80}
def _sync_bg(work, done=None):
    try:
        res = work()
    except Exception as e:          # giong ham bg() that: loi duoc chuyen cho done()
        res = e
    if done:
        done(res)
app.bg = _sync_bg
lang.set_lang("vi")
played = []
app.play_list = lambda *a, **k: played.append(a)

# khong co khoa
ui.DATA = tmp
os.environ.pop("X", None)
real_status = ytapi.read_key_status
ytapi.read_key_status = lambda extra_paths=(): (None, "missing")
br = ui.Browser("yt"); app.push(br)
app.br_yt_search(br, "dragon")
check("khong co khoa: bao ro cach dat khoa (khong crash)", "Chưa có khóa" in br.err, br.err)

# co khoa, tim thanh cong
ytapi.read_key_status = lambda extra_paths=(): (FAKE_KEY, "ok")
ytapi.search = lambda key, q, timeout=12: ytapi.parse_search(resp)
app.br_yt_search(br, "tom jerry")
check("co khoa: hien poster video YouTube", len(br.items) == 1 and br.items[0]["yt"] is True, br.items)
check("co khoa: ghi lich su YouTube (file rieng)", os.path.exists(ui.yt_hist_path()))
check("co khoa: ghi chu so luong toi da", lang.T(br.note).startswith("Tối đa"), lang.T(br.note))
check("khong dung nguon Internet Archive cho YouTube", br.srcs and br.srcs[0].get("yt") is True)

# A tren video: chi mo chi tiet, KHONG phat
br.cur = 0
app.br_key(br, "a", False)
top = app.stack[-1]
check("A tren video YouTube: mo man chi tiet", isinstance(top, ui.Menu) and lang.T(top.title) == "YOUTUBE", getattr(top, "title", None))
check("A tren video YouTube: KHONG goi trinh phat", played == [], played)
texts = [r.label for r in top.rows]
check("man chi tiet co link youtu.be", any("youtu.be/dQw4w9WgXcQ" in str(t) for t in texts), texts)
check("man chi tiet co ten kenh", any("Kênh A" in lang.T(t) for t in texts))

# loi han muc hien trong poster
def quota_search(key, q, timeout=12): raise ytapi.YTError("Hết hạn mức YouTube trong ngày. Thử lại sau.")
ytapi.search = quota_search
app.stack = app.stack[:1]; br2 = ui.Browser("yt"); app.push(br2)
app.br_yt_search(br2, "x")
check("het han muc: hien thong bao tren man poster", "hạn mức" in br2.err, br2.err)

# khoa khong duoc ghi ra log
ytapi.search = lambda key, q, timeout=12: (_ for _ in ()).throw(ytapi.YTError("Khóa YouTube API không hợp lệ. Kiểm tra youtube_key.txt."))
app.stack = app.stack[:1]; br3 = ui.Browser("yt"); app.push(br3)
ytapi.read_key_status = lambda extra_paths=(): (FAKE_KEY, "ok")
app.br_yt_search(br3, "x")
log_txt = open(ui.LOGF, encoding="utf-8").read() if os.path.exists(ui.LOGF) else ""
check("khoa API khong bao gio xuat hien trong log", FAKE_KEY not in log_txt)
ytapi.read_key_status = real_status

# ---------- 3. ma nguon: khong co duong phat YouTube bang yt-dlp / luong video
banned = ["yt-dlp", "youtube-dl", "ytdl", "googlevideo", "yt_dlp", "-g\"", "loadfile"]
for f in ("ui.py", "ytapi.py"):
    src = open(os.path.join(GT, f), encoding="utf-8").read().lower()
    hits = [b for b in banned if b in src and not (f == "ui.py" and b == "loadfile")]
    check("%s: khong co yt-dlp / luong video YouTube" % f, not hits, hits)

print("\n--- giaitri_yt_test: %d dat, %d loi" % (ok, bad))
sys.exit(1 if bad else 0)
