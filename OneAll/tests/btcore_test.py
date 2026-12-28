# -*- coding: utf-8 -*-
"""btcore: resolver gia (HTTP cuc bo) -> kiem tra khoi dong, lay feed kenh, link phat, loi co nghia."""
import os, sys, json, stat, tempfile, shutil, urllib.request
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "OneAll") if os.path.isdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "OneAll")) else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "Relax", "TikTokLite"))
import btcore
T = tempfile.mkdtemp(); pak = os.path.join(T, "pak"); data = os.path.join(T, "data"); os.makedirs(pak); os.makedirs(os.path.join(data, "native-core"))
fake = r'''#!/usr/bin/env python3
import sys, json, http.server, socketserver, threading
a = sys.argv; ep = a[a.index("--endpoint-file") + 1]
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *x): pass
    def do_GET(self):
        if self.path.startswith("/feed?channel=nobody"):
            self.send_response(200); self.end_headers(); self.wfile.write(json.dumps({"items": []}).encode()); return
        if self.path.startswith("/feed?channel="):
            b = json.dumps({"payload": {"items": [
                {"id": "7001", "title": "clip 1", "author": "toi_day", "author_name": "Toi", "cover": "/image/7001", "duration": 15000, "views": 9},
                {"id": "7002", "title": "anh", "author": "toi_day", "photos": ["x"]},
                {"id": "7003", "title": {"text": "clip 3"}, "author": "toi_day", "duration": 22}], "hasMore": False}}).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(b); return
        if self.path.startswith("/video/"):
            self.send_response(206); self.send_header("Content-Type", "video/mp4"); self.end_headers(); self.wfile.write(b"\x00\x01"); return
        self.send_response(404); self.end_headers()
s = socketserver.TCPServer(("127.0.0.1", 0), H)
open(ep, "w").write("http://127.0.0.1:%d" % s.server_address[1])
s.serve_forever()
'''
exe = os.path.join(pak, "bricktok-resolver"); open(exe, "w").write(fake); os.chmod(exe, 0o755)
btcore.configure(pak, data)
bad = 0
def chk(n, c):
    global bad
    print(("PASS " if c else "FAIL ") + n); bad += 0 if c else 1
chk("clean_nick: @Toi_Day -> toi_day", btcore.clean_nick(" @Toi_Day ") == "toi_day")
chk("clean_nick: link tiktok", btcore.clean_nick("https://www.tiktok.com/@abc.def?lang=vi") == "abc.def")
chk("clean_nick: ky tu la bi tu choi", btcore.clean_nick("a b$") == "")
try: btcore.channel_feed("toi_day"); chk("chua dang nhap -> bao loi", False)
except RuntimeError as e: chk("chua dang nhap -> bao loi tieng Viet", "đăng nhập" in str(e))
open(os.path.join(data, "native-core", "session.json"), "w").write('{"a":1}')
v = btcore.channel_feed("@toi_day")
chk("feed: bo anh, giu 2 video (boc payload.items)", [x["id"] for x in v] == ["7001", "7003"])
chk("link phat = endpoint/video/<id>", v[0]["bt_play"].endswith("/video/7001") and v[0]["bt_play"].startswith("http://127.0.0.1:"))
chk("thoi luong ms -> giay", abs(v[0]["duration"] - 15.0) < 0.01 and v[1]["duration"] == 22)
chk("cover tuong doi duoc noi endpoint", v[0]["cover"].startswith("http://127.0.0.1:") and v[0]["cover"].endswith("/image/7001"))
chk("title dang dict -> text", v[1]["title"] == "clip 3")
chk("page_url dung", v[0]["page_url"] == "https://www.tiktok.com/@toi_day/video/7001")
chk("probe link phat", btcore.probe(v[0]) is True)
try: btcore.channel_feed("nobody"); chk("kenh rong -> bao loi", False)
except RuntimeError as e: chk("kenh rong -> bao loi tieng Viet", "chưa có video" in str(e))
pid = int(open(os.path.join(data, "btcore.pid")).read())
btcore.stop()
chk("stop() tat resolver va xoa pid", not os.path.exists(os.path.join(data, "btcore.pid")))
try: os.kill(pid, 0); alive = True
except OSError: alive = False
chk("tien trinh resolver da tat", not alive)
chk("co file debug", os.path.getsize(os.path.join(data, "btcore_debug.log")) > 100)
shutil.rmtree(T, ignore_errors=True)
print("TAT CA DAT" if not bad else "CO %d LOI" % bad); sys.exit(1 if bad else 0)
