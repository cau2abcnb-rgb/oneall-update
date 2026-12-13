#!/usr/bin/env python3
"""Kiem thu dang nhap QR TikTok bang may chu gia (khong can mang) + ve man hinh QR / menu / HUD o co chu 100-200%.
Chay: python3 tests/tiktok_qr_login_test.py   (can Pillow)"""
import os, sys, shutil, tempfile, threading, json, time, http.server, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "Relax", "TikTokLite")
tmp = tempfile.mkdtemp(); dst = os.path.join(tmp, "Relax", "TikTokLite")
for f in ("widget_status.py",):
    os.makedirs(os.path.join(tmp, "Relax"), exist_ok=True); shutil.copy(os.path.join(SRC, "..", f), os.path.join(tmp, "Relax", f))
shutil.copytree(SRC, dst, ignore=shutil.ignore_patterns("data", "__pycache__", "*.log"))
os.makedirs(os.path.join(dst, "data"), exist_ok=True)

STATE = {"polls": 0}
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _j(self, o, cookie=None):
        b = json.dumps(o).encode(); self.send_response(200)
        self.send_header("Content-Type", "application/json")
        if cookie: self.send_header("Set-Cookie", cookie)
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path == "/login/qrcode": self._j({}, "passport_csrf_token=CSRF9; Path=/")
        elif u.path.startswith("/passport/web/") and self.headers.get("x-tt-passport-csrf-token") != "CSRF9":
            self._j({"message": "error", "data": {"error_code": 7}})
        elif u.path == "/passport/web/get_qrcode/":
            STATE["polls"] = 0
            self._j({"message": "success", "data": {"qrcode_index_url": "https://www.tiktok.com/t/ZTfake123/", "token": "TOK1", "expire_time": "120"}})
        elif u.path == "/passport/web/check_qrconnect/":
            STATE["polls"] += 1; n = STATE["polls"]
            st = "new" if n < 2 else "scanned" if n < 3 else "confirmed"
            d = {"status": st}
            if st == "confirmed": d["redirect_url"] = "http://%s/passport/web/login_redirect/" % self.headers["Host"]
            self._j({"message": "success", "data": d})
        elif u.path == "/passport/web/login_redirect/": self._j({}, "sessionid=SID123; Path=/")
        elif u.path == "/passport/web/account/info/": self._j({"data": {"screen_name": "Cau2abc", "avatar_url": ""}})
        else: self.send_response(404); self.end_headers()
srv = http.server.HTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
os.environ["TIKTOK_PASSPORT_BASE"] = "http://127.0.0.1:%d" % srv.server_port

sys.path.insert(0, dst); os.chdir(dst)
import gfx; gfx.init_backend(prefer="pil", probe=False)
import auth, ui
bad = 0
def check(name, cond):
    global bad
    print(("PASS " if cond else "FAIL ") + name); bad += 0 if cond else 1

# 1) luong dang nhap
s = auth.QrSession(); q = s.new_qr()
check("new_qr tra ve url + token", q["url"].endswith("ZTfake123/") and q["token"] == "TOK1" and q["ttl"] == 120)
seq = [s.poll() for _ in range(3)]
check("poll: new -> scanned -> confirmed", seq == ["new", "scanned", "confirmed"])
check("nhan duoc sessionid", s.cookie("sessionid") == "SID123")
check("luu phien", s.save() == "Cau2abc" and auth.logged_in() and auth.user_label() == "Cau2abc")
auth.logout(); check("dang xuat", not auth.logged_in())
m = auth.matrix_for(q["url"]); check("tao ma QR", m and len(m) >= 21 and len(m) == len(m[0]))

# 2) ve man hinh o nhieu co chu
app = ui.App("/nonexistent"); app.W, app.H = 1024, 768
def shot(name, screen):
    cv = gfx.new_canvas(app.W, app.H); _, _, w, h = screen.rect(app)
    c2 = gfx.new_canvas(w, h); screen.draw(app, c2, w, h)
    cv.clear((30, 30, 40, 255)); cv.image  # noqa
    out = os.path.join(tmp, name + ".png"); c2.save_png(out); return out
for fsz in (100, 140, 200):
    app.cfg["font_scale"] = fsz
    scr = ui.QrLoginScreen(); scr.matrix = m; scr.state = "new"; scr.ttl, scr.t0 = 120, time.time() - 30
    import types; scr.auth = auth
    shot("qr_%d" % fsz, scr)
    scr.state = "scanned"; shot("qr_scanned_%d" % fsz, scr)
    shot("menu_%d" % fsz, app.menu_hub()); shot("caidat_%d" % fsz, app.page_theme())
    from screens import SearchScreen
    shot("ban_phim_%d" % fsz, SearchScreen([("hài hước", "hài hước")], lambda q: None))
    # HUD
    app.cur = {"id": "1", "uid": "cau2abc", "nick": "Cau2abc Official", "title": "Mot video thu nghiem rat dai de xem chu to co bi tran khong #vui #tiktok", "music": "Nhac nen", "likes": 1234, "comments": 56, "views": 99999}
    app.feed = ui.Feed("t", "Thịnh hành", items=[app.cur])
    for compact in (False, True):
        c3 = gfx.new_canvas(296 if not compact else 330, 768 if not compact else 210)
        app.draw_info(c3, c3.w, c3.h, compact); c3.save_png(os.path.join(tmp, "hud_info_%d_%d.png" % (fsz, compact)))
    c4 = gfx.new_canvas(296, 768); app.draw_rail(c4, 296, 768, False); c4.save_png(os.path.join(tmp, "hud_rail_%d.png" % fsz))
check("ve du man hinh o 100/140/200%", True)
print("anh:", tmp)
sys.exit(1 if bad else 0)
