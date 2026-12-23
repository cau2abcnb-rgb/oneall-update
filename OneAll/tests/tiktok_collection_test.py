#!/usr/bin/env python3
"""Kiem thu v2.0.7b: 'Ban be' / 'Dang theo doi' cua tai khoan qua resolver TikTok Brick (resolver GIA: may chu HTTP cuc bo
dung dinh dang bricktok.elf goi: /feed?collection=<kind>&refresh=<n>, thu lai bang &cache_only=1, retry_next/retry_after_ms)."""
import os, sys, json, shutil, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "Relax", "TikTokLite")
tmp = tempfile.mkdtemp(); dst = os.path.join(tmp, "Relax", "TikTokLite")
os.makedirs(os.path.join(tmp, "Relax"), exist_ok=True)
shutil.copy(os.path.join(SRC, "..", "widget_status.py"), os.path.join(tmp, "Relax", "widget_status.py"))
shutil.copytree(SRC, dst, ignore=shutil.ignore_patterns("data", "__pycache__", "*.log"))
os.makedirs(os.path.join(dst, "data"), exist_ok=True)
sys.path.insert(0, dst); os.chdir(dst)
import gfx; gfx.init_backend(prefer="pil", probe=False)
import btcore, ui, api, store
bad = 0
def check(n, c, extra=""):
    global bad; print(("PASS " if c else "FAIL ") + n + ("" if c else "  " + str(extra))); bad += 0 if c else 1

polls = {"n": 0}; reqs = []
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _j(self, code, o):
        b = json.dumps(o).encode(); self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query); reqs.append(self.path)
        if u.path != "/feed": return self._j(404, {"error": "not found"})
        col = (q.get("collection") or [""])[0]
        if col == "following":
            if "cache_only" not in q: return self._j(200, {"items": [], "retry_next": True, "retry_after_ms": 300})
            polls["n"] += 1
            if polls["n"] < 2: return self._j(200, {"items": [], "retry_next": True, "retry_after_ms": 300})
            return self._j(200, {"items": [
                {"id": "111", "title": "Video theo doi 1", "author": "abc", "author_name": "ABC", "cover": "/poster/111.jpg", "duration": 12000, "views": 5},
                {"id": "222", "title": {"text": "Video 2"}, "author": "xyz", "author_name": "XYZ", "thumb": "/poster/222.jpg", "duration": 9},
                {"id": "333", "photos": ["a"], "author": "p"}]})
        if col == "friends":
            return self._j(200, {"items": [], "notice": "friends_not_exposed"})
        if col == "boom": return self._j(503, {"error": "x"})
        return self._j(400, {"error": "bad"})
srv = HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
EP = "http://127.0.0.1:%d" % srv.server_port
btcore.DATA = os.path.join(tmp, "bt"); btcore.start = lambda timeout=12.0: EP

out, note = btcore.collection_feed("following", 0, wait=20)
check("following: cho resolver thu thap xong roi tra video", [v["id"] for v in out] == ["111", "222"], out)
check("bo qua bai anh (photos)", all(v["id"] != "333" for v in out))
check("lan dau KHONG cache_only, cac lan sau co cache_only=1 (giong bricktok.elf)", "cache_only" not in reqs[0] and "cache_only=1" in reqs[1], reqs)
check("link phat di qua resolver /video/<id>", out[0]["bt_play"] == EP + "/video/111" and out[1]["cover"] == EP + "/poster/222.jpg")
check("tac gia + tieu de + thoi luong", out[0]["uid"] == "abc" and out[0]["nick"] == "ABC" and out[1]["title"] == "Video 2" and abs(out[0]["duration"] - 12.0) < 0.01)
check("co tham so refresh", "collection=following&refresh=0" in reqs[0])
try: btcore.collection_feed("friends", 0, wait=5); ok = False; msg = ""
except RuntimeError as e: ok = True; msg = str(e)
check("friends_not_exposed -> thong bao tieng Viet ro rang", ok and "Bạn bè" in msg and "chưa cung cấp" in msg, msg)
try: btcore.collection_feed("nope"); ok = False
except RuntimeError: ok = True
check("loai danh sach la -> loi", ok)
btcore.COLL_NAMES["boom"] = "Thu loi"
try: btcore.collection_feed("boom", 0); ok = False; msg = ""
except RuntimeError as e: ok = True; msg = str(e)
check("HTTP 503 -> thong bao co ma loi", ok and "503" in msg, msg)
check("co ghi btcore_debug.log", os.path.getsize(os.path.join(btcore.DATA, "btcore_debug.log")) > 100)

# ---- tich hop qua fetch_more (luong UI): feed tai khoan
polls["n"] = 0
cfg = store.Settings(); lib = store.Library()
f = ui.Feed("btfollowing", "Đang theo dõi", [{"t": "btcoll", "arg": "following", "cur": 0, "more": True}])
new = ui.fetch_more(f, cfg, lib)
check("fetch_more: tra video cua tai khoan, het trang (khong lap vo han)", [v["id"] for v in new] == ["111", "222"] and f.more is False, (new, f.more))
f2 = ui.Feed("btfriends", "Bạn bè", [{"t": "btcoll", "arg": "friends", "cur": 0, "more": True}])
new2 = ui.fetch_more(f2, cfg, lib)
check("fetch_more: Ban be bi TikTok chan -> rong + thong bao tieng Viet", new2 == [] and "Bạn bè" in api.take_notice())
# loi Dang theo doi -> dung danh sach tac gia tren may
lib.following = [{"uid": "abc", "nick": "A"}]
api.user_posts = lambda uid, cur, n: ([{"id": "L1", "uid": uid, "title": "local"}], 0, False)
btcore.collection_feed = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("TikTok trả lỗi 500 cho mục Đang theo dõi"))
f3 = ui.Feed("btfollowing", "Đang theo dõi", [{"t": "btcoll", "arg": "following", "cur": 0, "more": True}])
new3 = ui.fetch_more(f3, cfg, lib)
check("Dang theo doi loi -> hien video tac gia da theo doi tren may + bao ro", [v["id"] for v in new3] == ["L1"] and "trên máy" in api.take_notice())
srv.shutdown()
print("\n--- tiktok_collection_test: %d loi" % bad); sys.exit(1 if bad else 0)
