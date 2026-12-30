#!/usr/bin/env python3
"""relay.py dung lai ket noi: du lieu khong duoc lan, ket noi cu chet phai tu mo lai."""
import os, sys, time, threading, urllib.request, urllib.parse, urllib.error
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

for k in list(os.environ):
    if "proxy" in k.lower():
        del os.environ[k]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Relax", "GiaiTri"))
import relay

opened, live_go = [], threading.Event()


def body(name, size=200000):
    return (name.encode() * size)[:size]


class Origin(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def setup(self):
        opened.append(self)
        super().setup()

    def log_message(self, *a):
        pass

    def reply(self, code, data, extra=()):
        self.send_response(code)
        for k, v in extra:
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        p = self.path
        if p.startswith("/missing"):
            return self.reply(404, b"no")
        if p.startswith("/moved"):
            return self.reply(302, b"", [("Location", "seg/moved-target")])
        if p in ("/chunked", "/live"):
            self.send_response(200)
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            for i in range(3):
                piece = body(str(i), 1000)
                self.wfile.write(b"%x\r\n%s\r\n" % (len(piece), piece))
                self.wfile.flush()
                if p == "/live" and i == 0:
                    live_go.wait(5)                       # phan sau den cham
            self.wfile.write(b"0\r\n\r\n")
            return
        data = body(p)
        rng = self.headers.get("Range")
        if rng:
            a, b = rng.split("=")[1].split("-")
            a, b = int(a), int(b or len(data) - 1)
            return self.reply(206, data[a:b + 1], [("Content-Range", "bytes %d-%d/%d" % (a, b, len(data)))])
        self.reply(200, data)
        if p.startswith("/drop"):
            self.close_connection = True                  # may chu am tham dong ket noi sau cau tra loi


def serve(server):
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server.server_address[1]


origin = serve(ThreadingHTTPServer(("127.0.0.1", 0), Origin))
srv = relay.Server(("127.0.0.1", 0), relay.Handler)
relay.Handler.port = serve(srv)


def url(path):
    return "http://127.0.0.1:%d/r/x.ts?u=%s" % (relay.Handler.port, urllib.parse.quote("http://127.0.0.1:%d%s" % (origin, path), safe=""))


def get(path, **headers):
    with urllib.request.urlopen(urllib.request.Request(url(path), headers=headers), timeout=15) as r:
        data = r.read()
    time.sleep(0.05)                                      # cho relay tra ket noi ve kho
    return data


for i in range(6):
    assert get("/seg/%d" % i) == body("/seg/%d" % i)
assert len(opened) == 1, "6 doan phai di chung mot ket noi, da mo %d" % len(opened)
assert get("/seg/r", Range="bytes=100-199") == body("/seg/r")[100:200]
assert get("/chunked") == body("0", 1000) + body("1", 1000) + body("2", 1000)
assert get("/moved") == body("/seg/moved-target")
assert len(opened) == 1, len(opened)
try:
    get("/missing")
    raise AssertionError("404 phai bao loi")
except urllib.error.HTTPError as e:
    assert e.code == 404
# may chu dong ket noi ranh: lan sau tu mo lai, khong loi
get("/drop/1")
time.sleep(0.2)
assert get("/seg/after-drop") == body("/seg/after-drop")
# nguoi xem tua / thoat giua chung: phan du khong duoc lan sang doan ke
r = urllib.request.urlopen(url("/big/abort"), timeout=15)
r.read(1000)
r.close()
time.sleep(0.3)
assert get("/seg/after-abort") == body("/seg/after-abort")
# nhieu yeu cau song song: moi ben nhan dung du lieu cua minh
bad = []


def hammer(n):
    for i in range(8):
        p = "/par/%d/%d" % (n, i)
        if get(p) != body(p):
            bad.append(p)


ts = [threading.Thread(target=hammer, args=(n,)) for n in range(8)]
[t.start() for t in ts]
[t.join(60) for t in ts]
assert not bad and not any(t.is_alive() for t in ts), bad[:3]
assert sum(len(v) for v in relay._idle.values()) <= relay.IDLE_MAX
# luong truc tiep: doan dau phai toi ngay, khong doi du 64K
r = urllib.request.urlopen(url("/live"), timeout=15)
t0 = time.time()
assert r.read(1000) == body("0", 1000) and time.time() - t0 < 2, "du lieu truc tiep bi giu lai"
live_go.set()
assert r.read() == body("1", 1000) + body("2", 1000)
print("PASS relay")
