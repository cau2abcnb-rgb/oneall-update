#!/usr/bin/env python3
"""Kiem thu native.py (feed tu resolver, may chu gia) + noi vao fetch_more + fallback tikwm.
Chay: python3 tests/tiktok_native_test.py   (can Pillow)"""
import os, sys, shutil, tempfile, threading, json, http.server, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "Relax", "TikTokLite")
tmp = tempfile.mkdtemp(); os.makedirs(os.path.join(tmp, "Relax")); dst = os.path.join(tmp, "Relax", "TikTokLite")
shutil.copy(os.path.join(SRC, "..", "widget_status.py"), os.path.join(tmp, "Relax", "widget_status.py")) if os.path.exists(os.path.join(SRC, "..", "widget_status.py")) else None
shutil.copytree(SRC, dst, ignore=shutil.ignore_patterns("data", "__pycache__", "*.log"))
os.makedirs(os.path.join(dst, "data"), exist_ok=True)
MODE = {"m": "dict"}
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path != "/feed": self.send_response(404); self.end_headers(); return
        if MODE["m"] == "err": self.send_response(500); self.end_headers(); return
        a = {"id": "111", "desc": "Video A #vui", "author": {"uniqueId": "cau2abc", "nickname": "Cau"}, "playUrl": "/video?id=111",
             "cover": "https://x/c.jpg", "stats": {"diggCount": 5, "playCount": 99}, "duration": 12}
        b = {"video_id": "222", "title": "B", "authorUniqueId": "bob", "url": "https://cdn/b.mp4"}
        c = {"id": "333", "images": [1]}                      # bai anh -> bo
        d = {"title": "khong id"}                              # thieu id -> bo
        body = {"dict": {"items": [a, b, c, d]}, "list": [a, b], "nested": {"data": {"videos": [a]}}}[MODE["m"]]
        raw = json.dumps(body).encode(); self.send_response(200); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)
srv = http.server.HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
EP = "http://127.0.0.1:%d" % srv.server_port
sys.path.insert(0, dst); os.chdir(dst)
import native
bad = 0
def check(n, c):
    global bad; print(("PASS " if c else "FAIL ") + n); bad += 0 if c else 1
os.environ.pop("TIKTOK_NATIVE_ENDPOINT", None)
check("khong co endpoint -> khong dung native, tra []", not native.available() and native.feed() == [])
os.environ["TIKTOK_NATIVE_ENDPOINT"] = EP + "/"
for m in ("dict", "list", "nested"):
    MODE["m"] = m; native._fail[0] = 0
    v = native.feed()
    check("schema %s: lay duoc video" % m, len(v) >= 1 and v[0]["id"] in ("111",))
MODE["m"] = "dict"; native._fail[0] = 0; v = native.feed()
check("bo bai anh + muc thieu id", [x["id"] for x in v] == ["111", "222"])
check("link tuong doi -> tuyet doi", v[0]["play"] == EP + "/video?id=111" and v[1]["play"] == "https://cdn/b.mp4")
check("truong UI day du", v[0]["nick"] == "Cau" and v[0]["uid"] == "cau2abc" and v[0]["likes"] == 5 and v[0]["views"] == 99 and v[0]["page_url"].endswith("/video/111"))
MODE["m"] = "err"; native._fail[0] = 0
check("loi server -> [] khong nem loi", native.feed() == [] and native._fail[0] == 1)
native.feed(); native.feed()
check("3 loi lien tiep -> tam tat native", not native.available())
# fetch_more: dang nhap + native -> dung native; loi -> roi ve tikwm (gia lap bang api.trending)
import gfx; gfx.init_backend(prefer="pil", probe=False)
import api, auth, ui, store
auth.store.save("session.json", {"cookies": {}, "name": "T", "source": "nxt", "ts": 1})
check("auth.logged_in nhan phien nxt", auth.logged_in())
native._fail[0] = 0; MODE["m"] = "dict"
calls = {"tikwm": 0}
api.trending = lambda *a, **k: (calls.__setitem__("tikwm", calls["tikwm"] + 1) or [{"id": "T1"}])
feed = ui.Feed("trend", "Thinh hanh", [{"t": "trend", "arg": None, "cur": 0, "more": True}]); cfg = store.Settings(); lib = store.Library()
new = ui.fetch_more(feed, cfg, lib)
check("fetch_more dung native khi dang nhap", [x["id"] for x in new] == ["111", "222"] and calls["tikwm"] == 0)
MODE["m"] = "err"; native._fail[0] = 0
feed2 = ui.Feed("trend", "Thinh hanh", [{"t": "trend", "arg": None, "cur": 0, "more": True}]); new2 = ui.fetch_more(feed2, cfg, lib)
check("native loi -> fallback tikwm", [x["id"] for x in new2] == ["T1"] and calls["tikwm"] == 1)
auth.logout()
check("logout xoa phien", not auth.logged_in())
MODE["m"] = "dict"; native._fail[0] = 0; calls["tikwm"] = 0
feed3 = ui.Feed("trend", "Thinh hanh", [{"t": "trend", "arg": None, "cur": 0, "more": True}]); new3 = ui.fetch_more(feed3, cfg, lib)
check("chua dang nhap -> tikwm nhu cu", [x["id"] for x in new3] == ["T1"] and calls["tikwm"] == 1)
print("\nTHAT BAI: %d" % bad if bad else "\nTAT CA DAT"); sys.exit(1 if bad else 0)
