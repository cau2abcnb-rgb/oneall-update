#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kiem thu YouTube trong Giai tri (v1.5.2): tim bang YouTube Data API (gia lap), hien poster,
A tren poster = PHAT tren may (play_list), khoa khong ghi ra log, khong dung yt-dlp.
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
import ssl as _ssl
ctx = ytapi.make_ssl_context()
check("HTTPS cho YouTube CO kiem tra chung chi (khong tat xac minh)", ctx.verify_mode == _ssl.CERT_REQUIRED and ctx.check_hostname is True)
check("co chung chi goc di kem (assets/cacert.pem) de may thieu CA van ket noi", len(ctx.get_ca_certs()) > 0, len(ctx.get_ca_certs()))
seen = {}
def fake_urlopen_ctx(req, timeout=None, context=None):
    seen["ctx"] = context
    return fake_urlopen_ok(req, timeout=timeout, context=context)
urllib.request.urlopen = fake_urlopen_ctx
ytapi.search(FAKE_KEY, "x")
check("search dung ngu canh SSL co xac minh", seen.get("ctx") is not None and seen["ctx"].verify_mode == _ssl.CERT_REQUIRED)
urllib.request.urlopen = fake_urlopen_ok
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
def fake_urlopen_ssl(req, timeout=None, context=None):
    raise urllib.error.URLError(_ssl.SSLError(1, "[SSL: CERTIFICATE_VERIFY_FAILED] cert failed"))
urllib.request.urlopen = fake_urlopen_ssl
try:
    ytapi.search(FAKE_KEY, "x"); ssl_err = None
except ytapi.YTError as e:
    ssl_err = e
check("loi SSL: thong bao mang + chi tiet ky thuat", ssl_err is not None and "WiFi" in str(ssl_err) and "CERTIFICATE_VERIFY_FAILED" in ssl_err.detail, getattr(ssl_err, "detail", None))
check("chi tiet loi ky thuat khong chua khoa API", FAKE_KEY not in ssl_err.detail)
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
import ytplay
_ks = ytplay.search_page
ytplay.search_page = lambda q, token=None, timeout=10, post=None: ([{"title": "Rong " + q, "yt": True, "archive": None, "vid": "aaaaaaaaaaa", "url": "https://youtu.be/aaaaaaaaaaa", "sub": "K", "channel": "K", "year": "", "published": "", "thumb": "", "tag": "YouTube"}], None)
app.br_yt_search(br, "dragon")
check("khong co khoa: van tim duoc (tim khong khoa, khong bao thieu khoa)", len(br.items) == 1 and not br.err, (br.items, br.err))
ytplay.search_page = _ks
def _boom(q, token=None, timeout=10, post=None): raise ytplay.PlayError("Không kết nối được YouTube. Kiểm tra WiFi.", "URLError")
ytplay.search_page = _boom
app.br_yt_search(br, "dragon")
check("khong co khoa + mat mang: bao loi mang (khong crash)", "WiFi" in br.err, br.err)
ytplay.search_page = _ks

# co khoa, tim thanh cong
ytapi.read_key_status = lambda extra_paths=(): (FAKE_KEY, "ok")
ytapi.search_page = lambda key, q, token=None, timeout=12: (ytapi.parse_search(resp), None)
app.br_yt_search(br, "tom jerry")
check("co khoa: hien poster video YouTube", len(br.items) == 1 and br.items[0]["yt"] is True, br.items)
check("co khoa: ghi lich su YouTube (file rieng)", os.path.exists(ui.yt_hist_path()))
check("co khoa: ghi chu tai them khi cuon", lang.T(br.note).startswith("Cuộn"), lang.T(br.note))
# phan trang YouTube: co token thi tai them, khong trung video, het token thi dung
_pages = {"p2": ([{"title": "Trang 2", "yt": True, "archive": None, "vid": "ccccccccccc", "url": "u", "sub": "", "channel": "", "year": "", "published": "", "thumb": "", "tag": "YouTube"},
                  {"title": "Trung", "yt": True, "archive": None, "vid": "dQw4w9WgXcQ", "url": "u", "sub": "", "channel": "", "year": "", "published": "", "thumb": "", "tag": "YouTube"}], None)}
ytapi.search_page = lambda key, q, token=None, timeout=12: ((ytapi.parse_search(resp), "TOK1") if not token else _pages["p2"])
app.stack = app.stack[:1]; br4 = ui.Browser("yt"); app.push(br4)
app.br_yt_search(br4, "phan trang")
check("phan trang: danh sach ngan thi tu tai trang 2 (khong trung video)", [i["vid"] for i in br4.items] == ["dQw4w9WgXcQ", "ccccccccccc"], [i["vid"] for i in br4.items])
check("phan trang: het token thi dung (khong tai vo han)", br4.yt.get("token") is None and len(br4.items) >= br4.total, (br4.yt, br4.total))
app.br_yt_more(br4)
check("phan trang: goi tiep khi het token khong them gi", len(br4.items) == 2, len(br4.items))
check("khong dung nguon Internet Archive cho YouTube", br.srcs and br.srcs[0].get("yt") is True)

# A tren video: PHAT (play_list voi danh sach ket qua, che do vod)
br.cur = 0
played.clear()
app.br_key(br, "a", False)
check("A tren video YouTube: goi trinh phat", len(played) == 1 and played[0][1] == 0 and played[0][2] == "vod", played)
check("A tren video YouTube: truyen dung muc (vid)", played and played[0][0][0].get("vid") == "dQw4w9WgXcQ")

# co khoa nhung API loi (het han muc) -> roi ve tim khong khoa
def quota_search(key, q, token=None, timeout=12): raise ytapi.YTError("Hết hạn mức YouTube trong ngày. Thử lại sau.", "HTTP 403")
ytapi.search_page = quota_search
ytplay.search_page = lambda q, token=None, timeout=10, post=None: ([{"title": "Du phong", "yt": True, "archive": None, "vid": "bbbbbbbbbbb", "url": "u", "sub": "", "channel": "", "year": "", "published": "", "thumb": "", "tag": "YouTube"}], None)
app.stack = app.stack[:1]; br2 = ui.Browser("yt"); app.push(br2)
app.br_yt_search(br2, "x")
check("het han muc API: tu dong tim khong khoa, van co ket qua", len(br2.items) == 1 and not br2.err, (br2.items, br2.err))
ytplay.search_page = _ks
# khoa khong duoc ghi ra log
ytapi.search_page = lambda key, q, token=None, timeout=12: (_ for _ in ()).throw(ytapi.YTError("Khóa YouTube API không hợp lệ. Kiểm tra youtube_key.txt.", "HTTP 400"))
ytplay.search_page = _boom
app.stack = app.stack[:1]; br3 = ui.Browser("yt"); app.push(br3)
ytapi.read_key_status = lambda extra_paths=(): (FAKE_KEY, "ok")
app.br_yt_search(br3, "x")
log_txt = open(ui.LOGF, encoding="utf-8").read() if os.path.exists(ui.LOGF) else ""
check("khoa API khong bao gio xuat hien trong log", FAKE_KEY not in log_txt)
ytapi.read_key_status = real_status
ytplay.search_page = _ks

# ---------- 3. ma nguon: khong dung yt-dlp / youtube-dl / ytdl (chi Innertube thuan Python)
banned = ["yt-dlp", "youtube-dl", "ytdl", "yt_dlp"]
for f in ("ui.py", "ytapi.py", "relay.py"):
    src = open(os.path.join(GT, f), encoding="utf-8").read().lower()
    hits = [b for b in banned if b in src]
    check("%s: khong dung yt-dlp" % f, not hits, hits)

print("\n--- giaitri_yt_test: %d dat, %d loi" % (ok, bad))
sys.exit(1 if bad else 0)
