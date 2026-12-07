#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kiem thu phat YouTube trong Giai tri (v1.5.2), gia lap mang. Chay: python3 tests/giaitri_ytplay_test.py"""
import os, sys, json, tempfile, threading, urllib.request, urllib.error
HERE = os.path.dirname(os.path.abspath(__file__))
GT = os.path.join(HERE, "..", "Relax", "GiaiTri")
sys.path.insert(0, GT)
import ui, ytplay, relay, lang
ui.gfx.init_backend(prefer=os.environ.get("GIAITRI_BACKEND"), probe=False)

ok = bad = 0
def check(name, cond, extra=""):
    global ok, bad
    if cond: ok += 1; print("PASS", name)
    else: bad += 1; print("FAIL", name, extra)

def fmt(itag, url, mime, h=360):
    return {"itag": itag, "url": url, "mimeType": mime, "height": h, "qualityLabel": "%dp" % h}
MUX18 = fmt(18, "https://rr1.googlevideo.com/videoplayback?id=1", 'video/mp4; codecs="avc1.42001E, mp4a.40.2"')
VONLY = fmt(137, "https://rr1.googlevideo.com/videoplayback?id=2", 'video/mp4; codecs="avc1.640028"', 1080)
OK = {"playabilityStatus": {"status": "OK"}, "videoDetails": {"title": "Hoat hinh"},
      "streamingData": {"formats": [MUX18], "adaptiveFormats": [VONLY]}}

# 1. pick_format
check("pick: uu tien itag 18 (tron)", ytplay.pick_format(OK)["itag"] == 18)
check("pick: bo qua dinh dang chi co hinh", ytplay.pick_format({"streamingData": {"formats": [VONLY]}}) is None)
cipher = {"itag": 18, "signatureCipher": "s=abc&url=x", "mimeType": 'video/mp4; codecs="avc1, mp4a.40.2"'}
check("pick: bo qua dinh dang ma hoa chu ky (khong co url)", ytplay.pick_format({"streamingData": {"formats": [cipher]}}) is None)
m22 = fmt(22, "https://rr1.googlevideo.com/videoplayback?id=3", 'video/mp4; codecs="avc1.64001F, mp4a.40.2"', 720)
check("pick: khong co itag 18 -> lay muxed cao nhat <= 720p", ytplay.pick_format({"streamingData": {"formats": [m22]}})["itag"] == 22)

# 2. resolve
calls = []
def post_ok(url, body, headers, timeout=10):
    calls.append((body["context"]["client"]["clientName"], headers.get("User-Agent")))
    return OK
r = ytplay.resolve("dQw4w9WgXcQ", post=post_ok)
check("resolve: tra url googlevideo + UA cua client", r["url"].startswith("https://rr1.googlevideo.com/") and "com.google.android" in r["ua"], r)
check("resolve: chat luong 360p", r["quality"] == "360p")
check("resolve: client dau tien thanh cong thi dung lai", len(calls) == 1)
for bad_id in ("", "short", "dQw4w9WgXcQ; rm -rf", None, "https://youtu.be/dQw4w9WgXcQ"):
    try: ytplay.resolve(bad_id, post=post_ok); res = None
    except ytplay.PlayError as e: res = e
    check("resolve: ma video sai bi tu choi (%r)" % (bad_id,), res is not None)

seq = []
def post_fallback(url, body, headers, timeout=10):
    n = body["context"]["client"]["clientName"]; seq.append(n)
    if n == "ANDROID_VR":
        return {"playabilityStatus": {"status": "LOGIN_REQUIRED", "reason": "Sign in"}}
    return OK
r = ytplay.resolve("dQw4w9WgXcQ", post=post_fallback)
check("resolve: client dau that bai -> thu client ke tiep", seq == ["ANDROID_VR", "ANDROID"] and r["client"] == "ANDROID", seq)

def post_age(url, body, headers, timeout=10):
    return {"playabilityStatus": {"status": "LOGIN_REQUIRED", "reason": "This video may be inappropriate for some users. Sign in to confirm your age"}}
try: ytplay.resolve("dQw4w9WgXcQ", post=post_age); e = None
except ytplay.PlayError as ex: e = ex
check("resolve: video gioi han tuoi -> thong bao ro", e is not None and "độ tuổi" in str(e), e)

def post_gone(url, body, headers, timeout=10):
    return {"playabilityStatus": {"status": "ERROR", "reason": "Video unavailable"}}
try: ytplay.resolve("dQw4w9WgXcQ", post=post_gone); e = None
except ytplay.PlayError as ex: e = ex
check("resolve: video da xoa -> thong bao ro", e is not None and "không tồn tại" in str(e), e)

def post_net(url, body, headers, timeout=10):
    raise urllib.error.URLError("khong co mang")
try: ytplay.resolve("dQw4w9WgXcQ", post=post_net); e = None
except ytplay.PlayError as ex: e = ex
check("resolve: mat mang -> bao WiFi", e is not None and "WiFi" in str(e), e)
check("resolve: chi tiet loi khong chua URL luong", e is not None and "googlevideo" not in e.detail)

# 2b. du phong yt-dlp cai san tren may
def post_dead(url, body, headers, timeout=10):
    return {"playabilityStatus": {"status": "UNPLAYABLE", "reason": "x"}}
fake = os.path.join(tempfile.mkdtemp(), "yt-dlp"); open(fake, "w").write("#!/bin/sh\n"); os.chmod(fake, 0o755)
class R:
    def __init__(s, rc, out): s.returncode, s.stdout = rc, out
cmds = []
def run_ok(cmd): cmds.append(cmd); return R(0, "WARNING x\nhttps://rr2.googlevideo.com/videoplayback?id=9\n")
r = ytplay.resolve("dQw4w9WgXcQ", post=post_dead, ytdlp_paths=[fake], ytdlp_run=run_ok)
check("du phong: Innertube hong -> dung yt-dlp co san", r["client"] == "yt-dlp" and r["url"].startswith("https://rr2.googlevideo.com/"), r)
check("du phong: lenh co -f 18, --get-url, --no-playlist", "--get-url" in cmds[0] and "--no-playlist" in cmds[0] and any(a.startswith("18/") for a in cmds[0]))
check("du phong: ma video that nam trong URL watch", cmds[0][-1] == "https://www.youtube.com/watch?v=dQw4w9WgXcQ")
try: ytplay.resolve("dQw4w9WgXcQ", post=post_dead, ytdlp_paths=["/khong/co/yt-dlp"], ytdlp_run=run_ok); e = None
except ytplay.PlayError as ex: e = ex
check("du phong: khong co yt-dlp -> van bao loi ro (khong crash)", e is not None, e)
def run_fail(cmd): return R(1, "")
try: ytplay.resolve("dQw4w9WgXcQ", post=post_dead, ytdlp_paths=[fake], ytdlp_run=run_fail); e = None
except ytplay.PlayError as ex: e = ex
check("du phong: yt-dlp cung loi -> bao loi (khong crash)", e is not None, e)
cmds.clear()
try: ytplay.resolve("dQw4w9WgXcQ", post=post_gone, ytdlp_paths=[fake], ytdlp_run=run_ok); e = None
except ytplay.PlayError as ex: e = ex
check("du phong: video da xoa -> KHONG thu yt-dlp", e is not None and cmds == [], cmds)
try: ytplay.resolve("dQw4w9WgXcQ", post=post_net, ytdlp_paths=[fake], ytdlp_run=run_ok); e = None
except ytplay.PlayError as ex: e = ex
check("du phong: mat mang -> KHONG thu yt-dlp, bao WiFi", e is not None and "WiFi" in str(e) and cmds == [], (e, cmds))

# 3. tim kiem khong khoa
def sr(vid, title, owner, length="12:34"):
    return {"videoRenderer": {"videoId": vid, "title": {"runs": [{"text": title}]}, "ownerText": {"runs": [{"text": owner}]},
                              "lengthText": {"simpleText": length}, "publishedTimeText": {"simpleText": "2 năm trước"},
                              "thumbnail": {"thumbnails": [{"url": "x"}]}}}
SEARCH = {"contents": {"twoColumnSearchResultsRenderer": {"primaryContents": {"sectionListRenderer": {"contents": [
    {"itemSectionRenderer": {"contents": [sr("aaaaaaaaaaa", "Tom và Jerry", "Kênh A"), {"shelfRenderer": {}}, sr("bbbbbbbbbbb", "Phim hay", "Kênh B", "1:02:03"),
                                           sr("aaaaaaaaaaa", "Trung", "Kênh A")]}}]}}}}}
items = ytplay.parse_search(SEARCH)
check("tim: lay video, bo muc khong phai video va muc trung", [i["vid"] for i in items] == ["aaaaaaaaaaa", "bbbbbbbbbbb"], items)
check("tim: ten + kenh + link youtu.be", items[0]["title"] == "Tom và Jerry" and items[0]["channel"] == "Kênh A" and items[0]["url"] == "https://youtu.be/aaaaaaaaaaa")
check("tim: thoi luong 1:02:03 = 3723s", items[1]["secs"] == 3723)
check("tim: co co yt va thumb i.ytimg.com", items[0]["yt"] is True and "i.ytimg.com" in items[0]["thumb"])
check("tim: ket qua cung dang voi ytapi (cac khoa poster can)", all(k in items[0] for k in ("title", "yt", "archive", "vid", "url", "sub", "thumb", "tag", "year")))
got = ytplay.search("tom jerry", post=lambda u, b, h, t=10: SEARCH)
check("search: tra ve danh sach", len(got) == 2)
try: ytplay.search("zzz", post=lambda u, b, h, t=10: {}); e = None
except ytplay.PlayError as ex: e = ex
check("search: khong co ket qua -> thong bao", e is not None and "Không thấy" in str(e))
sent = {}
ytplay.search("  tom   jerry ", post=lambda u, b, h, t=10: (sent.update(b), SEARCH)[1])
check("search: gom khoang trang trong tu khoa", sent.get("query") == "tom jerry", sent)

# 4. giao dien: A phat YouTube -> resolve -> mpv loadfile qua relay co UA
tmp = tempfile.mkdtemp(); ui.DATA = tmp; ui.CACHE = os.path.join(tmp, "cache"); ui.LOGF = os.path.join(tmp, "giaitri.log")
app = ui.App("/nonexistent", dry=True); app.state = {"volume": 80}
def _sync_bg(work, done=None):
    try: res = work()
    except Exception as e: res = e
    if done: done(res)
app.bg = _sync_bg
app.post = lambda fn: fn()
class FakeMpv:
    alive = True
    def __init__(self): self.cmds = []; self.props = {}
    def cmd(self, *a): self.cmds.append(a)
    def set(self, k, v): self.props[k] = v
app.mpv = FakeMpv()
lang.set_lang("vi")
real_resolve = ytplay.resolve
STREAM = "https://rr1.googlevideo.com/videoplayback?id=SECRET&sig=TOKEN"
ytplay.resolve = lambda vid, **k: {"url": STREAM, "ua": "com.google.android.youtube/21.26.364 (Linux; U; Android 11) gzip", "quality": "360p", "client": "ANDROID"}
vids = [{"title": "Tom và Jerry", "yt": True, "archive": None, "vid": "aaaaaaaaaaa", "url": "https://youtu.be/aaaaaaaaaaa", "sub": "A", "tag": "YouTube"},
        {"title": "Phim hay", "yt": True, "archive": None, "vid": "bbbbbbbbbbb", "url": "https://youtu.be/bbbbbbbbbbb", "sub": "B", "tag": "YouTube"}]
app.play_list(vids, 0, "vod")
lf = [c for c in app.mpv.cmds if c and c[0] == "loadfile"]
check("A: mpv loadfile duoc goi", len(lf) == 1, app.mpv.cmds)
u = lf[0][1] if lf else ""
check("A: mpv mo qua relay cuc bo (http 127.0.0.1)", u.startswith("http://127.0.0.1:") and "/r/x.mp4?u=" in u, u)
check("A: relay nhan UA cua client Android", "&ua=com.google.android.youtube" in u.replace("%2F", "/"), u)
check("A: link luong that duoc ma hoa trong tham so u", "googlevideo.com" in urllib.request.unquote(u) )
log_txt = open(ui.LOGF, encoding="utf-8").read() if os.path.exists(ui.LOGF) else ""
check("log khong chua URL luong / token", "SECRET" not in log_txt and "TOKEN" not in log_txt and "googlevideo" not in log_txt, log_txt[-300:])
check("log co ma video", "aaaaaaaaaaa" in log_txt)
app.step(1)
lf = [c for c in app.mpv.cmds if c and c[0] == "loadfile"]
check("R1/buoc: sang video ke tiep cung phat", len(lf) == 2 and app.pidx == 1)

# loi khi resolve -> thong bao cu the, dung phat
def deny(vid, **k): raise ytplay.PlayError("Video riêng tư.", "x")
ytplay.resolve = deny
app.mpv.cmds.clear()
app.play_list(vids, 0, "vod")
check("loi resolve: hien thong bao cu the", app.toast_txt == "Video riêng tư.", app.toast_txt)
check("loi resolve: khong goi loadfile", not [c for c in app.mpv.cmds if c and c[0] == "loadfile"])
check("loi resolve: dung phat (playing = False)", app.playing is False)
ytplay.resolve = real_resolve

# 5. relay: UA di theo tham so, mac dinh khi khong co / co ky tu la
check("relay: UA mac dinh khi trong", relay.clean_ua("") == relay.UA and relay.clean_ua(None) == relay.UA)
check("relay: bo xuong dong trong UA (chong chen header)", "\n" not in relay.clean_ua("abc\r\nX-Evil: 1") and relay.clean_ua("abc\r\nX-Evil: 1") == "abcX-Evil: 1")
check("relay: cat UA qua dai", len(relay.clean_ua("a" * 1000)) == 200)
seen = {}
class FakeResp:
    status = 200; headers = {}
    def read(self, n=-1): return b""
    def close(self): pass
    def geturl(self): return "u"
def fake_open(req, timeout=None, context=None):
    seen["ua"] = req.get_header("User-agent"); seen["range"] = req.get_header("Range"); return FakeResp()
real_open = urllib.request.urlopen; urllib.request.urlopen = fake_open
try:
    relay.open_upstream("https://rr1.googlevideo.com/videoplayback", "bytes=0-", "com.google.android.youtube/21.26.364")
finally:
    urllib.request.urlopen = real_open
check("relay: gui dung UA cua client + Range", seen.get("ua") == "com.google.android.youtube/21.26.364" and seen.get("range") == "bytes=0-", seen)


# ---- phân trang Innertube: lấy token trang sau, gửi đúng body continuation, không giới hạn 24
CONT = {"onResponseReceivedCommands": [{"appendContinuationItemsAction": {"continuationItems": [
    {"continuationItemRenderer": {"continuationEndpoint": {"continuationCommand": {"token": "TOKNEXT"}}}}]}}]}
check("innertube: đọc được token trang sau", ytplay.next_token(CONT) == "TOKNEXT")
check("innertube: không có token thì None", ytplay.next_token({}) is None)
sent_b = {}
def _p(u, b, h, t=10):
    sent_b.update(b); return CONT
items_p, nxt_p = ytplay.search_page("tom", "TOKNEXT", post=_p)
check("innertube: trang tiếp gửi 'continuation' (không gửi query lại)", sent_b.get("continuation") == "TOKNEXT" and "query" not in sent_b, sent_b)
check("innertube: trả về token tiếp theo", nxt_p == "TOKNEXT")
check("innertube: không còn giới hạn 24 mục khi parse", len(ytplay.parse_search(SEARCH, limit=None)) >= len(ytplay.parse_search(SEARCH)))

print("\n--- giaitri_ytplay_test: %d dat, %d loi" % (ok, bad))
sys.exit(1 if bad else 0)
