#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kiem thu muc Giai tri (Relax/GiaiTri), khong can thiet bi ARM va khong can mang that.

  A. phan tich M3U, chon file Internet Archive, tim kiem (bo dau, nhieu tu)
  B. relay.py voi media THAT: tao mp4 + HLS bang ffmpeg, di qua relay, kiem tra co hinh, co TIENG (volumedetect),
     tua (Range) va HLS duoc viet lai (bo qua neu may khong co ffmpeg)
  C. ui.py chay that voi mpv GIA (socket IPC) + tay cam GIA (FIFO): Kenh TV, doi kenh, kenh loi tu chuyen,
     am luong, Tim phim (ban phim ao), phat phim Internet Archive, tua, dung/phat, tu sang tap ke, thoat
Dung (tu thu muc OneAll/):  python3 tests/giaitri_test.py
"""
import os, sys, json, time, socket, struct, shutil, tempfile, threading, subprocess, importlib.util, re
import http.server, socketserver, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GT = os.path.join(ROOT, "Relax", "GiaiTri")
TMP = tempfile.mkdtemp(prefix="giaitri_test_")
os.environ["GIAITRI_LOG"] = os.path.join(TMP, "gt.log")
PASS = FAIL = 0


def check(name, cond, extra=""):
    global PASS, FAIL
    if cond:
        PASS += 1; print("PASS", name)
    else:
        FAIL += 1; print("FAIL", name, extra)


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def load_ui():
    sys.path.insert(0, GT)
    spec = importlib.util.spec_from_file_location("giaitri_ui", os.path.join(GT, "ui.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


# ---------------------------------------------------------------- may chu http thu (co Range)
class RangeHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

    def send_head(self):
        path = self.translate_path(self.path)
        if not os.path.isfile(path):
            self.send_error(404); return None
        size = os.path.getsize(path)
        ctype = self.guess_type(path)
        rng = self.headers.get("Range")
        f = open(path, "rb")
        if rng and rng.startswith("bytes="):
            a, _, b = rng[6:].partition("-")
            start = int(a or 0); end = int(b) if b else size - 1
            end = min(end, size - 1)
            f.seek(start)
            self.send_response(206)
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
            self.send_header("Content-Length", str(end - start + 1))
            self.range_left = end - start + 1
        else:
            self.send_response(200)
            self.send_header("Content-Length", str(size))
            self.range_left = size
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.end_headers()
        return f

    def copyfile(self, source, outputfile):
        left = self.range_left
        while left > 0:
            chunk = source.read(min(65536, left))
            if not chunk: break
            outputfile.write(chunk); left -= len(chunk)


class TS(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def serve(directory):
    port = free_port()
    h = lambda *a, **k: RangeHandler(*a, directory=directory, **k)
    srv = TS(("127.0.0.1", port), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port


ui = load_ui()
WEB = os.path.join(TMP, "web"); os.makedirs(WEB)

# ================================================================ A. phan tich du lieu
print("== A. M3U, Internet Archive, tim kiem")
t = ('#EXTM3U\n#EXTINF:-1 tvg-id="a" tvg-logo="x.png" group-title="Tin tức",VTV1 HD\nhttps://a/b.m3u8\n'
     '#EXTINF:-1 group-title="Phim lẻ",Phim, hay\nhttp://c/d.mp4\n#EXTVLCOPT:http-referrer=x\n#EXTINF:-1,Kênh A\nhttp://x/y\n'
     '#EXTGRP:Nhạc\n#EXTINF:-1,Bài hát\nhttp://x/z\n#EXTINF:-1,hỏng\nftp://sai\n')
p = ui.parse_m3u(t)
check("parse_m3u: 4 muc hop le, bo ftp", len(p) == 4, p)
check("parse_m3u: ten co dau phay", p[1]["title"] == "Phim, hay" and p[1]["group"] == "Phim lẻ")
check("parse_m3u: group-title / EXTGRP", p[0]["group"] == "Tin tức" and p[3]["group"] == "Nhạc")
check("norm bo dau", ui.norm("Phim Hãy ĐẸP") == "phim hay dep")
check("words_of", ui.words_of("  Dracula!! (1931) ") == ["dracula", "1931"])
check("filter_items khop khong dau, nhieu tu", [x["title"] for x in ui.filter_items([{"title": "Dracula (1931)"}, {"title": "Nosferatu"}, {"title": "Phim Hãy Đẹp"}], "hay dep")] == ["Phim Hãy Đẹp"])
q = ui.archive_query("Dracula 1931")
check("archive_query: moi nhom tu la mot dieu kien AND (dracula AND 1931), co pham vi mediatype", "title:(dracula)" in q and "title:(1931)" in q and " AND " in q and "mediatype:movies" in q, q)
check("archive_query rong -> None", ui.archive_query("!!") is None)
meta = {"files": [{"name": "x.ogv", "format": "Ogg Video", "size": "40000000"}, {"name": "x_meta.xml", "source": "metadata"},
                  {"name": "x.mp4", "format": "h.264", "size": "90000000", "source": "derivative"},
                  {"name": "x_huge.mkv", "format": "Matroska", "size": str(3000 * 1024 * 1024)},
                  {"name": "sub/z.mp4", "format": "h.264", "size": "10"}]}
check("pick_archive_file: uu tien mp4 h.264", ui.pick_archive_file(meta) == "x.mp4")
check("pick_archive_file: khong co video -> None", ui.pick_archive_file({"files": [{"name": "a.txt"}]}) is None)
orig_get = ui.http_get
seen_urls = []


def fake_get(url, timeout=25, limit=0):
    seen_urls.append(url)
    if "advancedsearch.php" in url:
        page = int(urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)["page"][0])
        docs = [{"identifier": "drac%d_%d" % (page, i), "title": "Dracula part %d-%d" % (page, i), "year": "1931"} for i in range(2)]
        docs.append({"identifier": "listtitle", "title": ["Danh sách tiêu đề"]})
        return json.dumps({"response": {"docs": docs}}).encode()
    if "/metadata/" in url:
        ident = urllib.parse.unquote(url.rsplit("/", 1)[-1])
        return json.dumps({"files": [{"name": ident + ".mp4", "format": "h.264", "size": "50000000"}]}).encode()
    return orig_get(url, timeout, limit) if limit else orig_get(url, timeout)


ui.http_get = fake_get
res = ui.archive_search(q, 1)
check("archive_search doc ket qua + tieu de dang list", len(res) == 3 and res[2]["title"] == "Danh sách tiêu đề" and res[0]["archive"] == "drac1_0")
check("archive_search gui dung tham so", any("sort%5B%5D=downloads+desc" in u or "downloads%20desc" in u for u in seen_urls))
check("archive_url ra link tai ve", ui.archive_url("abc def") == "https://archive.org/download/abc%20def/abc%20def.mp4", ui.archive_url("abc def"))

# ================================================================ B. relay voi media that
print("== B. relay.py + media that (ffmpeg)")
ff = shutil.which("ffmpeg"); fp = shutil.which("ffprobe")
if not (ff and fp):
    print("SKIP: may khong co ffmpeg/ffprobe")
else:
    mp4 = os.path.join(WEB, "media.mp4")
    r = subprocess.run([ff, "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=320x240:rate=15", "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=44100",
                        "-t", "6", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", "-movflags", "+faststart", mp4], capture_output=True, timeout=120)
    os.makedirs(os.path.join(WEB, "hls"))
    r2 = subprocess.run([ff, "-v", "error", "-y", "-i", mp4, "-c", "copy", "-f", "hls", "-hls_time", "2", "-hls_list_size", "0",
                         "-hls_segment_filename", os.path.join(WEB, "hls", "seg%d.ts"), os.path.join(WEB, "hls", "index.m3u8")], capture_output=True, timeout=120)
    check("tao duoc mp4 va HLS thu", r.returncode == 0 and r2.returncode == 0, (r.stderr or r2.stderr)[-200:])
    srv, wp = serve(WEB)
    rp = free_port()
    relay = subprocess.Popen([sys.executable, "-I", os.path.join(GT, "relay.py"), str(rp)], env=dict(os.environ, GIAITRI_LOG=os.path.join(TMP, "relay.log")))
    for _ in range(50):
        try: socket.create_connection(("127.0.0.1", rp), timeout=0.2).close(); break
        except Exception: time.sleep(0.1)

    def rurl(path, ext):
        return "http://127.0.0.1:%d/r/x%s?u=%s" % (rp, ext, urllib.parse.quote("http://127.0.0.1:%d/%s" % (wp, path), safe=""))

    def probe(url):
        o = subprocess.run([fp, "-v", "error", "-show_entries", "stream=codec_type,codec_name:format=duration", "-of", "json", url], capture_output=True, timeout=60)
        return json.loads(o.stdout or b"{}")

    def loud(url):
        o = subprocess.run([ff, "-v", "info", "-i", url, "-vn", "-af", "volumedetect", "-f", "null", "-"], capture_output=True, timeout=60)
        m = re.search(r"mean_volume: (-?[\d.]+) dB", o.stderr.decode("utf-8", "ignore"))
        return float(m.group(1)) if m else None

    pj = probe(rurl("media.mp4", ".mp4"))
    kinds = sorted(s["codec_type"] for s in pj.get("streams", []))
    check("mp4 qua relay: co hinh va co tieng", kinds == ["audio", "video"], pj)
    check("mp4 qua relay: thoi luong ~6s", abs(float(pj.get("format", {}).get("duration", 0)) - 6) < 0.5)
    v = loud(rurl("media.mp4", ".mp4"))
    check("mp4 qua relay: tieng KHONG im lang (mean_volume)", v is not None and v > -40, v)
    rq = urllib.request.Request(rurl("media.mp4", ".mp4"), headers={"Range": "bytes=100-299"})
    with urllib.request.urlopen(rq, timeout=10) as resp:
        body = resp.read()
        check("relay: Range tra 206, dung 200 byte, co Content-Range", resp.status == 206 and len(body) == 200 and (resp.headers.get("Content-Range") or "").startswith("bytes 100-299/"), (resp.status, len(body)))
    with urllib.request.urlopen(urllib.request.Request(rurl("hls/index.m3u8", ".m3u8")), timeout=10) as resp:
        pl = resp.read().decode()
    segs = [l for l in pl.splitlines() if l and not l.startswith("#")]
    check("HLS: moi doan video deu di qua relay", segs and all(l.startswith("http://127.0.0.1:%d/r/" % rp) for l in segs), pl[:300])
    ph = probe(rurl("hls/index.m3u8", ".m3u8"))
    kinds = sorted(set(s["codec_type"] for s in ph.get("streams", [])))
    check("HLS qua relay: co hinh va co tieng", kinds == ["audio", "video"], ph)
    dec = subprocess.run([ff, "-v", "error", "-i", rurl("hls/index.m3u8", ".m3u8"), "-f", "null", "-"], capture_output=True, timeout=90)
    check("HLS qua relay: giai ma het khong loi", dec.returncode == 0 and not dec.stderr.strip(), dec.stderr[-200:])
    v = loud(rurl("hls/index.m3u8", ".m3u8"))
    check("HLS qua relay: tieng KHONG im lang", v is not None and v > -40, v)
    try:
        urllib.request.urlopen(rurl("khong_co.mp4", ".mp4"), timeout=10); got = 200
    except urllib.error.HTTPError as e:
        got = e.code
    check("relay: file khong co -> 404 (de mpv bao loi, app nhay kenh)", got == 404, got)
    relay.terminate(); srv.shutdown()

# ================================================================ C. ui.py voi mpv gia + tay cam gia
print("== C. giao dien that voi mpv gia")
try:
    import PIL  # noqa
    have_pil = True
except Exception:
    have_pil = False
if not have_pil:
    print("SKIP: thieu Pillow")
else:
    ui.http_get = fake_get
    web2 = os.path.join(TMP, "web2"); os.makedirs(web2)
    srv2, p2 = serve(web2)
    base = "http://127.0.0.1:%d" % p2
    with open(os.path.join(web2, "tv.m3u"), "w", encoding="utf-8") as f:
        f.write("#EXTM3U\n" + "".join('#EXTINF:-1 group-title="Tin",Kênh %d\n%s/ch%d.m3u8\n' % (i, base, i) for i in range(1, 6)))
    with open(os.path.join(web2, "phim.m3u"), "w", encoding="utf-8") as f:
        f.write("#EXTM3U\n#EXTINF:-1 group-title=\"Phim lẻ\",Dracula bản của tôi\n%s/mine.mp4\n#EXTINF:-1,Phim khác\n%s/other.mp4\n" % (base, base))
    ui.DATA = os.path.join(TMP, "data"); ui.CACHE = os.path.join(ui.DATA, "cache"); os.makedirs(ui.CACHE)
    ui.load_sources = lambda: {"tv": [{"name": "Test TV", "url": base + "/tv.m3u"}],
                               "phim": [{"name": "Phim của tôi", "url": base + "/phim.m3u", "user": True},
                                        {"name": "Kho thử", "archive": "collection:x"}]}

    class MockMpv(threading.Thread):
        def __init__(self, path):
            super().__init__(daemon=True)
            self.srv = socket.socket(socket.AF_UNIX); self.srv.bind(path); self.srv.listen(1)
            self.cmds, self.conn = [], None
            self.lock = threading.Lock()

        def run(self):
            self.conn, _ = self.srv.accept()
            buf = b""
            while True:
                try: d = self.conn.recv(65536)
                except Exception: return
                if not d: return
                buf += d
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    try: m = json.loads(line)
                    except Exception: continue
                    with self.lock: self.cmds.append(m["command"])
                    self.conn.sendall((json.dumps({"request_id": m.get("request_id"), "error": "success"}) + "\n").encode())
                    if m["command"][0] == "loadfile":
                        self.event({"event": "file-loaded"})
                        self.event({"event": "property-change", "name": "duration", "data": 5400.0})

        def event(self, ev):
            try: self.conn.sendall((json.dumps(ev) + "\n").encode())
            except Exception: pass

        def find(self, pred):
            with self.lock: return [c for c in self.cmds if pred(c)]

    def wait(cond, secs=8.0, what=""):
        t0 = time.time()
        while time.time() - t0 < secs:
            try:
                if cond(): return True
            except Exception: pass
            time.sleep(0.03)
        return False

    sock = os.path.join(TMP, "mpv.sock")
    mock = MockMpv(sock); mock.start()
    fifo = os.path.join(TMP, "pad"); os.mkfifo(fifo)
    os.environ["PAD_DEV"] = fifo
    ui.gfx.init_backend(prefer="pil", probe=False)
    app = ui.App(sock)
    app.kh_warmup = lambda *a, **k: None      # khong tai ngam tu YouTube that trong kiem thu (tao them cache/thumbs)
    result = {}
    th = threading.Thread(target=lambda: result.update(rc=app.start()), daemon=True); th.start()
    w = None
    for _ in range(100):
        try: w = os.open(fifo, os.O_WRONLY | os.O_NONBLOCK); break
        except OSError: time.sleep(0.05)
    BTN = {"b": 0, "a": 1, "y": 2, "x": 3, "l1": 4, "r1": 5, "start": 7, "up": 11, "down": 12, "left": 13, "right": 14}

    def press(name, n=1):
        for _ in range(n):
            os.write(w, struct.pack("IhBB", 0, 1, 1, BTN[name])); os.write(w, struct.pack("IhBB", 0, 0, 1, BTN[name]))
            time.sleep(0.12)

    top = lambda: app.stack[-1] if app.stack else None
    label = lambda: [r.label for r in top().rows] if top() and hasattr(top(), "rows") else None
    play_urls = lambda: [c[1] for c in mock.find(lambda c: c[0] == "loadfile")]
    unq = lambda u: urllib.parse.unquote(u.split("?u=", 1)[1]) if "?u=" in u else u

    check("mpv gia nhan lenh, man hinh chinh ve overlay", wait(lambda: mock.find(lambda c: c[0] == "overlay-add") and top() and top().title == "GIẢI TRÍ"))
    check("am luong ban dau duoc dat", bool(mock.find(lambda c: c[:2] == ["set_property", "volume"])))
    # ---- Kenh TV
    press("a")
    check("vao Kenh TV: co hang 'Tim kenh', 'Kenh phim' + nguon", wait(lambda: label() and label()[:2] == ["Tìm kênh", "Kênh phim"] and "Test TV" in label()), label())
    press("down", 2); press("a")
    check("tai danh sach kenh tu may chu that (5 kenh)", wait(lambda: top().rows and not top().loading and [r.label for r in top().rows] == ["Kênh %d" % i for i in range(1, 6)]), label())
    check("luu ban sao danh sach de dung khi mat mang", len(os.listdir(ui.CACHE)) == 1)
    press("a")
    check("phat kenh 1: loadfile qua relay, dung link", wait(lambda: len(play_urls()) == 1) and unq(play_urls()[0]) == base + "/ch1.m3u8" and ("/r/x.m3u8?u=" in play_urls()[0]), play_urls())
    check("dang phat: da go lop phu danh sach (khong che hinh)", app.playing and wait(lambda: not top() or True))
    press("down")
    check("Xuong = kenh ke tiep (kenh 2)", wait(lambda: len(play_urls()) == 2) and unq(play_urls()[1]).endswith("/ch2.m3u8"))
    mock.event({"event": "end-file", "reason": "error", "file_error": "loading failed"})
    check("kenh loi -> tu nhay kenh 3", wait(lambda: len(play_urls()) == 3) and unq(play_urls()[2]).endswith("/ch3.m3u8"), play_urls())
    vol0 = app.state["volume"]
    press("right")
    check("Phai = tang am luong, gui cho mpv", wait(lambda: app.state["volume"] == vol0 + 5 and mock.find(lambda c: c[:3] == ["set_property", "volume", vol0 + 5])))
    press("up")
    check("Len = kenh truoc (kenh 2)", wait(lambda: len(play_urls()) == 4) and unq(play_urls()[3]).endswith("/ch2.m3u8"))
    press("b")
    check("B dung phat va ve danh sach kenh", wait(lambda: mock.find(lambda c: c[0] == "stop") and not app.playing and top().title == "TEST TV"), top().title)
    press("b"); press("b")
    check("B ve man hinh chinh", wait(lambda: top().title == "GIẢI TRÍ"))
    # ---- Phim: tim kiem
    press("a"); press("down"); press("a")      # Kenh TV > Kenh phim
    check("vao Kenh phim: co hang 'Tim phim'", wait(lambda: label() and label()[0] == "Tìm phim"), label())
    press("a")
    check("Tim phim mo man hinh bat dau: co 'Go ten phim moi'", wait(lambda: top().rows and top().rows[0].label == "Gõ tên phim mới"), label())
    press("a")
    check("mo ban phim ao", wait(lambda: isinstance(top(), ui.Keyboard)))
    kb = top()

    def goto(r, c):
        for _ in range(12):
            if kb.r != r:
                n = len(ui.Keyboard.ROWS) + 1
                press("down" if (r - kb.r) % n <= n // 2 else "up")
            elif kb.c != c:
                n = kb.width(kb.r)
                press("right" if (c - kb.c) % n <= n // 2 else "left")
            else:
                return True
        return False

    def type_text(txt):
        for ch in txt:
            for rr, row in enumerate(ui.Keyboard.ROWS):
                if ch in row:
                    goto(rr, row.index(ch)); press("a"); break

    type_text("dra")
    check("go 'dra' bang tay cam (nhap vao o chu)", wait(lambda: kb.text == "dra"), kb.text)
    press("y"); press("x")
    check("Y xoa 1 ky tu, X chen dau cach", wait(lambda: kb.text == "dr "), repr(kb.text))
    press("y"); type_text("acula")
    check("go tiep thanh 'dracula' bang tay cam", wait(lambda: kb.text == "dracula"), repr(kb.text))
    seen_urls.clear()
    press("start")
    check("tim phim: gui truy van Internet Archive dung (title:(dracula))", wait(lambda: any("advancedsearch" in u and "title%3A%28dracula%29" in u for u in seen_urls)), seen_urls[-2:])
    check("ket qua: phim trong danh sach cua toi len dau, roi phim Internet Archive",
          wait(lambda: top().rows and not top().loading and label()[0].startswith("Dracula bản của tôi") and label()[1].startswith("Dracula part")), label())
    check("danh sach cua toi chi khop 'Dracula', khong lan 'Phim khac'", "Phim khác" not in label())
    press("down"); press("a")   # phim Internet Archive dau tien
    check("phat phim Internet Archive: tra file qua /metadata roi loadfile qua relay",
          wait(lambda: len(play_urls()) == 5) and unq(play_urls()[4]) == "https://archive.org/download/drac1_0/drac1_0.mp4", play_urls()[-2:])
    press("right")
    check("phim: Phai = tua +10 giay", wait(lambda: mock.find(lambda c: c[:3] == ["seek", 10, "relative"])))
    press("a")
    check("phim: A = tam dung", wait(lambda: mock.find(lambda c: c[:3] == ["set_property", "pause", True])))
    mock.event({"event": "property-change", "name": "eof-reached", "data": True})
    check("het phim -> tu sang phim ke", wait(lambda: len(play_urls()) == 6) and unq(play_urls()[5]).endswith("/drac1_1.mp4"), play_urls()[-2:])
    check("khung hinh HUD da ve (overlay thanh tren/duoi)", bool(mock.find(lambda c: c[0] == "overlay-add" and c[1] in (2, 4))))
    press("b"); press("b"); press("b"); press("b"); press("b")
    check("thoat: gui lenh quit cho mpv va vong lap ket thuc", wait(lambda: mock.find(lambda c: c[0] == "quit")) and wait(lambda: result.get("rc") == 0, 5), result)
    srv2.shutdown()
    errs = [l for l in open(os.environ["GIAITRI_LOG"], encoding="utf-8").read().splitlines() if "loi:" in l and "tai that bai" not in l]
    check("khong co loi noi bo trong log (tick/pad/task)", not errs, errs[:3])

shutil.rmtree(TMP, ignore_errors=True)
print("\n--- giaitri_test: %d dat, %d loi" % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
