"""Chiếu màn hình máy lên tivi: trang xem qua trình duyệt (MJPEG kiểu PNG) và Google Cast (ảnh)."""
import array, html, wave, io, re, subprocess, urllib.request, urllib.parse, fcntl, json, os, select, socket, ssl, struct, sys, threading, time, zlib, random
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
P = lambda n: os.path.join(HERE, n)
PORT = int(os.environ.get("CAST_PORT", "8080"))
FB = os.environ.get("CAST_FB", "/dev/fb0")
frame = [b"", 0]            # ảnh mới nhất, số thứ tự
size = [1024, 768]
status = {"tv": "Đang tìm tivi..."}
RELAX = os.environ.get("CAST_RELAX", os.path.join(HERE, "..", "Relax"))
TYPES = {".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".aac": "audio/aac", ".ogg": "audio/ogg", ".opus": "audio/ogg", ".flac": "audio/flac", ".wav": "audio/wav"}


def audio():
    """Tiếng đang phát: (mã bài, đường dẫn tệp hoặc link, kiểu, đang phát) hoặc None. Truyện ưu tiên hơn nhạc."""
    def alive(p):
        try:
            os.kill(int(open(p).read()), 0)
            return True
        except (OSError, ValueError):
            return False
    d = os.path.join(RELAX, "RetroBooks", "data")
    try:
        if alive(os.path.join(d, "listen.pid")):
            st = json.load(open(os.path.join(d, "listen.state"), encoding="utf-8"))
            if st.get("audio") and not st.get("standby"):
                return "s" + st["audio"], os.path.join(d, "listen.wav"), "audio/wav", not st["paused"]
        d = os.path.join(RELAX, "Music", "data")
        if alive(os.path.join(d, "player.pid")):
            last = json.load(open(os.path.join(d, "last.json"), encoding="utf-8"))
            t = last["queue"][last["idx"]]
            src = t.get("path") or t.get("url") or ""
            now = open(os.path.join(d, "now.txt"), encoding="utf-8").read().split("\n")
            web = src.startswith("http://") or src.startswith("https://")
            kind = TYPES.get(os.path.splitext(src.split("?")[0])[1].lower(), "audio/mpeg" if web else None)
            if kind and t.get("src") != "sc" and (web or os.path.isfile(src)):
                return "m%x" % zlib.crc32(src.encode()), src, kind, len(now) > 2 and now[2] == "playing"
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        pass
    return None


PAGE = """<meta charset=utf-8><meta name=viewport content="width=device-width"><body style="margin:0;background:#000;font-family:sans-serif">
<img id=s style="width:100vw;height:100vh;object-fit:contain"><audio id=a></audio>
<button id=b style="position:fixed;right:16px;bottom:16px;font-size:28px;padding:14px 24px">Bấm OK để bật tiếng</button>
<script>var on=false,cur="",B="/PIN/";var live=true;function n(){s.src=B+(live?"v?":"s.png?")+Date.now()}s.onload=function(){if(!live)setTimeout(n,40)};s.onerror=function(){live=false;setTimeout(n,300)};n();
b.onclick=function(){on=true;b.style.display="none";cur="";a.play().catch(function(){})};b.focus();
setInterval(function(){if(!on)return;var x=new XMLHttpRequest();x.open("GET",B+"a.json?on="+(a.paused?0:1)+"&"+Date.now());x.onload=function(){var j=JSON.parse(x.responseText);
if(!j.id){a.pause();return}if(j.id!=cur){cur=j.id;a.src=j.url;a.play().catch(function(){})}else if(!j.play)a.pause();else if(a.paused&&!a.ended)a.play().catch(function(){})};x.send()},700)</script>"""


def audio_info(base):
    a = audio()
    if not a:
        return {"id": ""}
    url = a[1] if a[1].startswith("http") else "%s/a?%s" % (base, a[0])
    return {"id": a[0], "url": url, "type": a[2], "play": a[3]}


def grab():
    with open(FB, "rb") as f:
        if FB.startswith("/dev/"):
            v, x = bytearray(160), bytearray(80)
            fcntl.ioctl(f, 0x4600, v)
            fcntl.ioctl(f, 0x4602, x)
            w, h, _, _, _, yo, bpp = struct.unpack_from("7I", v)
            line = struct.unpack_from("I", x, 48)[0]
        else:                # file giả để thử
            w, h, yo, bpp, line = 1024, 768, 0, 32, 4096
        if bpp != 32:
            raise OSError("fb %d bit chưa hỗ trợ" % bpp)
        f.seek(yo * line)
        return w, h, line, f.read(line * h)


def png(w, h, line, raw):
    rows = []
    for y in range(h):
        s = raw[y * line:y * line + w * 4]
        d = bytearray(w * 3 + 1)
        d[1::3], d[2::3], d[3::3] = s[2::4], s[1::4], s[0::4]
        rows.append(bytes(d))
    def chunk(t, b):
        return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(b"".join(rows), 1)) + chunk(b"IEND", b""))


sys.path.append(os.path.join(HERE, "..", "Relax", "TikTokLite", "pylib"))
try:
    from PIL import Image
except Exception:
    Image = None


def encode(w, h, line, raw):
    """JPEG (nhanh, nhẹ, tivi nào cũng đọc) nếu có PIL, không thì PNG."""
    if Image:
        out = io.BytesIO()
        Image.frombuffer("RGB", (w, h), raw, "raw", "BGRX", line, 1).save(out, "JPEG", quality=88, subsampling=0)
        return out.getvalue()
    return png(w, h, line, raw)


def mime(b):
    return "image/jpeg" if b[:2] == b"\xff\xd8" else "image/png"


def capture():
    last = None
    while True:
        try:
            g = grab()
            crc = zlib.crc32(g[3])
            if crc != last:
                size[:] = g[0], g[1]
                last, frame[0] = crc, encode(*g)
                frame[1] += 1
        except Exception as e:
            status["tv"] = "Lỗi đọc màn hình: %s" % e
        time.sleep(0.04 if Image else 0.5)


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return ""
    finally:
        s.close()


def make_handler(pin):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, kind, body):
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def send_video(self):      # luồng ảnh liên tục: có hình mới là đẩy ngay, không đợi tivi hỏi
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=f")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            shown, at = -1, 0
            try:
                while True:
                    if frame[0] and (frame[1] != shown or time.time() - at > 2):
                        shown, at, b = frame[1], time.time(), frame[0]
                        self.wfile.write(b"--f\r\nContent-Type: %s\r\nContent-Length: %d\r\n\r\n" % (mime(b).encode(), len(b)) + b + b"\r\n")
                    time.sleep(0.02)
            except OSError:
                pass

        def avi_headers(self):
            self.send_response(200)
            self.send_header("Content-Type", "video/avi")
            self.send_header("transferMode.dlna.org", "Streaming")
            self.send_header("contentFeatures.dlna.org", "DLNA.ORG_OP=00;DLNA.ORG_CI=1;DLNA.ORG_FLAGS=01700000000000000000000000000000")
            self.end_headers()

        def mpeg_headers(self, kind):
            self.send_response(200)
            self.send_header("Content-Type", "video/mpeg")
            self.send_header("transferMode.dlna.org", "Streaming")
            self.send_header("contentFeatures.dlna.org", MPEG[kind][4])
            self.end_headers()

        def do_HEAD(self):         # tivi Sony hỏi trước bằng HEAD
            if self.path.split("?")[0] == "/%s/v.avi" % pin:
                return self.avi_headers()
            kind = self.path.split("?")[0].rsplit("/", 1)[-1]
            if kind in MPEG and self.path.split("?")[0] == "/%s/%s" % (pin, kind):
                return self.mpeg_headers(kind)
            self.send_response(200)
            self.send_header("Content-Type", mime(frame[0]))
            self.send_header("Content-Length", str(len(frame[0])))
            self.end_headers()

        def send_audio(self):
            a = audio()
            if not a or a[1].startswith("http"):
                return self.send_error(404)
            size = os.path.getsize(a[1])
            m = self.headers.get("Range", "")[6:].split("-")
            lo = int(m[0]) if m[0].isdigit() else 0
            hi = min(int(m[1]), size - 1) if len(m) > 1 and m[1].isdigit() else size - 1
            if lo > hi:
                return self.send_error(416)
            self.send_response(206 if self.headers.get("Range") else 200)
            self.send_header("Content-Type", a[2])
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(hi - lo + 1))
            if self.headers.get("Range"):
                self.send_header("Content-Range", "bytes %d-%d/%d" % (lo, hi, size))
            self.end_headers()
            try:
                with open(a[1], "rb") as f:
                    f.seek(lo)
                    left = hi - lo + 1
                    while left > 0:
                        b = f.read(min(65536, left))
                        if not b:
                            break
                        self.wfile.write(b)
                        left -= len(b)
            except OSError:
                pass

        def do_GET(self):
            path = self.path.split("?")[0]
            if path == "/%s" % pin:
                self.send("text/html", PAGE.replace("PIN", pin).encode())
            elif path == "/%s/a.json" % pin:
                if "on=1" in self.path and audio():
                    heard()
                self.send("application/json", json.dumps(audio_info("/" + pin)).encode())
            elif path == "/%s/a" % pin:
                self.send_audio()
            elif path == "/%s/v.avi" % pin:
                self.avi_headers()
                try:
                    stream_avi(self.wfile)
                except OSError:
                    pass
            elif path in ["/%s/%s" % (pin, k) for k in MPEG]:
                kind = path.rsplit("/", 1)[-1]
                self.mpeg_headers(kind)
                try:
                    stream_mpeg(self.wfile, kind)
                except OSError as e:
                    print(kind, repr(e), flush=True)
            elif path == "/%s/v" % pin:
                self.send_video()
            elif path == "/%s/s.png" % pin:
                self.send(mime(frame[0]), frame[0])
            else:
                self.send_error(404)
    return H


# ---- Google Cast (CASTV2) ----
def discover(wait=3):
    """mDNS _googlecast._tcp -> {tên: ip}"""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    q = struct.pack(">6H", 0, 0, 1, 0, 0, 0) + b"".join(
        bytes([len(x)]) + x for x in (b"_googlecast", b"_tcp", b"local")) + b"\0" + struct.pack(">2H", 12, 0x8001)
    found = {}
    try:
        s.sendto(q, ("224.0.0.251", 5353))
        end = time.time() + wait
        while time.time() < end:
            if select.select([s], [], [], 0.3)[0]:
                data, addr = s.recvfrom(9000)
                i = data.find(b"fn=")
                if i > 0:
                    found[data[i + 3:i + data[i - 1]].decode("utf-8", "replace")] = addr[0]
    except OSError:
        pass
    finally:
        s.close()
    return found


def scan(ip, port=8009):
    """Dò cả dải mạng tìm cổng Google Cast: dùng khi router chặn mDNS (box cắm dây, máy dùng Wi-Fi)."""
    if not ip:
        return {}
    base, found = ip.rsplit(".", 1)[0] + ".", {}
    def probe(h):
        try:
            socket.create_connection((base + str(h), port), 0.6).close()
            found["IP " + base + str(h)] = base + str(h)
        except OSError:
            pass
    ts = [threading.Thread(target=probe, args=(h,), daemon=True) for h in range(1, 255)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return found


def varint(n):
    out = b""
    while n > 127:
        out, n = out + bytes([n & 127 | 128]), n >> 7
    return out + bytes([n])


def message(dst, ns, payload):
    s = lambda tag, t: bytes([tag]) + varint(len(t.encode())) + t.encode()
    body = b"\x08\x00" + s(0x12, "sender-0") + s(0x1a, dst) + s(0x22, "urn:x-cast:com.google.cast." + ns) + b"\x28\x00" + s(0x32, json.dumps(payload))
    return struct.pack(">I", len(body)) + body


def parse(body):
    """Lấy trường chuỗi số 6 (payload JSON) của CastMessage."""
    i, out = 0, {}
    def num():
        nonlocal i
        n = sh = 0
        while True:
            b = body[i]
            i += 1
            n |= (b & 127) << sh
            sh += 7
            if b < 128:
                return n
    while i < len(body):
        tag = num()
        if tag & 7 == 0:
            num()
        else:
            n = num()
            out[tag >> 3] = body[i:i + n]
            i += n
    return json.loads(out.get(6, b"{}"))


def cast(ip, name, url, port=8009):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname, ctx.verify_mode = False, ssl.CERT_NONE   # tivi dùng chứng chỉ tự ký
    with ctx.wrap_socket(socket.create_connection((ip, port), 8)) as s:
        send = lambda d, ns, p: s.sendall(message(d, ns, p))
        send("receiver-0", "tp.connection", {"type": "CONNECT"})
        send("receiver-0", "receiver", {"type": "LAUNCH", "appId": "CC1AD845", "requestId": 1})
        buf, app, shown, ping, loaded, rid = b"", None, -1, 0, 0, 2
        track, session, playing = None, None, True
        tvplay = False
        while selected() == name:
            if session and track and tvplay:
                heard()
            if time.time() - ping > 5:
                ping = time.time()
                send("receiver-0", "tp.heartbeat", {"type": "PING"})
            a = audio_info(url) if app else {"id": ""}
            if not a["id"] and track:      # hết tiếng: quay lại chiếu hình
                track, session, shown = None, None, -1
            if a["id"] and time.time() - loaded > 0.7:
                if a["id"] and a["id"] != track:
                    track, loaded, rid, playing, session = a["id"], time.time(), rid + 1, True, None
                    send(app, "media", {"type": "LOAD", "requestId": rid, "autoplay": True, "media": {
                        "contentId": a["url"], "contentType": a["type"], "streamType": "BUFFERED",
                        "metadata": {"metadataType": 0, "title": "One All",      # ảnh màn hình đi kèm tiếng
                                     "images": [{"url": "%s/s.png?%d" % (url, frame[1])}]}}})
                elif session and a.get("play", False) != playing:
                    playing, rid = a.get("play", False), rid + 1
                    send(app, "media", {"type": "PLAY" if playing else "PAUSE", "requestId": rid, "mediaSessionId": session})
            if app and not a["id"] and frame[1] != shown and time.time() - loaded > 0.6:
                shown, loaded, rid = frame[1], time.time(), rid + 1
                send(app, "media", {"type": "LOAD", "requestId": rid, "autoplay": True, "media": {
                    "contentId": "%s/s.png?%d" % (url, shown), "contentType": mime(frame[0]), "streamType": "NONE"}})
            if not s.pending() and not select.select([s], [], [], 0.3)[0]:
                continue
            data = s.recv(65536)
            if not data:
                raise OSError("tivi ngắt kết nối")
            buf += data
            while len(buf) >= 4 and len(buf) >= 4 + struct.unpack(">I", buf[:4])[0]:
                n = struct.unpack(">I", buf[:4])[0]
                m, buf = parse(buf[4:4 + n]), buf[4 + n:]
                if m.get("type") == "PING":
                    send("receiver-0", "tp.heartbeat", {"type": "PONG"})
                elif m.get("type") == "MEDIA_STATUS" and m.get("status"):
                    session = m["status"][0].get("mediaSessionId")
                    tvplay = m["status"][0].get("playerState") in ("PLAYING", "BUFFERING")
                elif m.get("type") == "LAUNCH_ERROR":
                    raise OSError("tivi từ chối")
                for a in m.get("status", {}).get("applications", []) if isinstance(m.get("status"), dict) else []:
                    if a.get("appId") == "CC1AD845" and not app:
                        app = a["transportId"]
                        send(app, "tp.connection", {"type": "CONNECT"})
                        status["tv"] = "Đang chiếu lên " + name
        send("receiver-0", "receiver", {"type": "STOP", "requestId": rid + 1})


# ---- DLNA (Samsung, LG, Sony, TCL...) ----
def dlna_discover(wait=3):
    found = {}
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        q = ('M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: "ssdp:discover"\r\nMX: 2\r\n'
             'ST: urn:schemas-upnp-org:service:AVTransport:1\r\n\r\n').encode()
        for st in ("urn:schemas-upnp-org:service:AVTransport:1", "urn:schemas-upnp-org:device:MediaRenderer:1") * 2:
            s.sendto(q.replace(b"urn:schemas-upnp-org:service:AVTransport:1", st.encode()), ("239.255.255.250", 1900))
        end, seen = time.time() + wait, set()
        while time.time() < end:
            if not select.select([s], [], [], 0.3)[0]:
                continue
            m = re.search(r"(?im)^location:\s*(\S+)", s.recvfrom(4000)[0].decode("utf-8", "replace"))
            if not m or m.group(1) in seen:
                continue
            seen.add(m.group(1))
            try:
                x = urllib.request.urlopen(m.group(1), timeout=3).read().decode("utf-8", "replace")
            except Exception:
                continue
            name = re.search(r"<friendlyName>(.*?)</friendlyName>", x)
            ctl = re.search(r"AVTransport:1</serviceType>.*?<controlURL>(.*?)</controlURL>", x, re.S)
            if name and ctl:
                found["DLNA " + name.group(1)] = urllib.parse.urljoin(m.group(1), ctl.group(1))
    except OSError:
        pass
    finally:
        s.close()
    return found


def soap(ctl, action, args=""):
    ns = "urn:schemas-upnp-org:service:AVTransport:1"
    body = ('<?xml version="1.0"?><s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
            's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/"><s:Body><u:%s xmlns:u="%s">'
            '<InstanceID>0</InstanceID>%s</u:%s></s:Body></s:Envelope>') % (action, ns, args, action)
    urllib.request.urlopen(urllib.request.Request(ctl, body.encode(), {
        "Content-Type": 'text/xml; charset="utf-8"', "SOAPACTION": '"%s#%s"' % (ns, action)}), timeout=6).read()


# ---- Luồng video AVI (MJPEG + tiếng PCM): tivi phát liên tục, không phải tải từng ảnh ----
FPS, RATE = 10, 44100        # tiếng 44,1 kHz stereo: nhiều tivi không phát được mono 22 kHz
BPS = RATE * 4               # số byte tiếng mỗi giây
quit = threading.Event()
video = {"at": 0}              # lần cuối tivi còn nhận luồng video


def ck(tag, data):
    return tag + struct.pack("<I", len(data)) + data + b"\0" * (len(data) & 1)


def lst(kind, data):
    return ck(b"LIST", kind + data)


def avi_header(w, h):
    big = 0x7FFFFFF0                               # luồng không có điểm cuối
    avih = struct.pack("<14I", 1000000 // FPS, 0, 0, 0x100, FPS * 36000, 0, 2, 1 << 20, w, h, 0, 0, 0, 0)
    def strh(t, codec, scale, rate, size):
        return ck(b"strh", t + codec + struct.pack("<IHH8I4H", 0, 0, 0, 0, scale, rate, 0, rate * 36000 // scale,
                                                   1 << 20, 0xFFFFFFFF, size, 0, 0, w, h))
    bmp = struct.pack("<IiiHH4sIiiII", 40, w, h, 1, 24, b"MJPG", w * h * 3, 0, 0, 0, 0)
    pcm = struct.pack("<HHIIHH", 1, 2, RATE, BPS, 4, 16)
    hdrl = lst(b"hdrl", ck(b"avih", avih) + lst(b"strl", strh(b"vids", b"MJPG", 1, FPS, 0) + ck(b"strf", bmp)) +
               lst(b"strl", strh(b"auds", b"\0\0\0\0", 1, RATE, 4) + ck(b"strf", pcm)))
    return b"RIFF" + struct.pack("<I", big) + b"AVI " + hdrl + b"LIST" + struct.pack("<I", big - len(hdrl) - 12) + b"movi"


def story_pcm(path):
    """Câu truyện đang đọc (mono) -> PCM 16 bit stereo đúng tần số của luồng."""
    with wave.open(path, "rb") as w:
        rate, x = w.getframerate(), array.array("h", w.readframes(w.getnframes()))
    if rate * 2 != RATE:
        x = array.array("h", (x[i * rate * 2 // RATE] for i in range(len(x) * RATE // 2 // rate)))
    out = array.array("h", bytes(len(x) * 8))
    for c in range(4):       # gấp đôi tần số, chép sang cả hai loa
        out[c::4] = x
    return out.tobytes()


# ---- Tiếng của mpv trên máy (nhạc, phim): giải mã lại đúng bài, đúng đoạn để đưa lên tivi ----
def mpv_procs():
    """Các mpv đang chạy có cổng điều khiển: (lệnh gọi mpv, biến môi trường, thư mục, cổng)."""
    for d in os.listdir("/proc"):
        if not d.isdigit():
            continue
        p = "/proc/%s/" % d
        try:
            read = lambda n: open(p + n, "rb").read().decode("utf-8", "surrogateescape").split("\0")
            argv = read("cmdline")
            k = next((i for i, x in enumerate(argv[:4]) if os.path.basename(x).startswith("mpv")), None)
            sock = next((x.split("=", 1)[1] for x in argv if x.startswith("--input-ipc-server=")), None)
            if k is None or not sock:
                continue
            env = dict(x.split("=", 1) for x in read("environ") if "=" in x)
            cwd = os.readlink(p + "cwd")
        except OSError:
            continue
        yield argv[:k + 1], env, cwd, os.path.join(cwd, sock)


def mpv_send(sock, commands):
    """Gửi lệnh qua cổng điều khiển của mpv, trả về danh sách kết quả theo thứ tự."""
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(0.3)
        s.connect(sock)
        s.sendall("".join(json.dumps({"command": c, "request_id": i + 1}) + "\n" for i, c in enumerate(commands)).encode())
        out, buf, left = [None] * len(commands), b"", len(commands)
        while left:
            data = s.recv(65536)
            if not data:
                break
            *lines, buf = (buf + data).split(b"\n")
            for line in lines:
                r = json.loads(line.decode("utf-8", "surrogateescape"))
                i = r.get("request_id", 0)
                if "event" not in r and 0 < i <= len(out):
                    out[i - 1], left = r.get("data"), left - 1
        return out


def mpv_playing():
    names = ("path", "pause", "time-pos", "speed", "seekable", "mute", "audio-files")
    for m in mpv_procs():
        try:
            st = dict(zip(names, mpv_send(m[3], [["get_property", n] for n in names])))
        except (OSError, ValueError):
            continue
        if st["path"] and st["pause"] is False:
            return m, st
    return None


def audio_source(st):
    """Video tách luồng (YouTube...): tiếng nằm ở audio-files, không nằm trong path."""
    extra = st.get("audio-files")
    return extra[0] if isinstance(extra, list) and extra else st["path"]


class Tap:
    def __init__(self):
        self.proc, self.fd, self.key, self.muted, self.checked = None, None, None, None, 0

    def close(self):
        if self.proc:
            self.proc.kill()
            self.proc.wait()
            os.close(self.fd)
        self.proc, self.fd, self.key = None, None, None

    def mute(self, sock, on):
        try:
            mpv_send(sock, [["set_property", "mute", on]])
            self.muted = sock if on else None
        except (OSError, ValueError):
            self.muted = None

    def release(self):       # ngừng đưa lên tivi: trả tiếng cho loa máy
        if self.muted:
            self.mute(self.muted, False)
        self.close()

    def open(self, m, st):
        argv, env, cwd = m[:3]
        self.seek = bool(st["seekable"])          # đài trực tiếp thì không tua
        self.at = max(0.0, st["time-pos"] or 0) if self.seek else 0.0
        self.speed = st["speed"] or 1
        self.buf, self.sent, self.skip, self.got = b"", 0, 0, False
        self.opened = self.last = time.time()
        r, w = os.pipe()
        src = audio_source(st)
        print("tiếng: mở", "luồng tiếng riêng" if src != st["path"] else "tệp đang phát", "từ giây %d" % self.at, flush=True)
        cmd = argv + ["--no-config", "--no-video", "--msg-level=all=error", "--ao=pcm", "--ao-pcm-waveheader=no",
                      "--ao-pcm-file=/proc/self/fd/%d" % w, "--audio-samplerate=%d" % RATE,
                      "--audio-channels=stereo", "--audio-format=s16", "--speed=%s" % self.speed,
                      "--start=%.2f" % self.at, "--", src]
        if not self.seek:
            cmd.remove("--start=%.2f" % self.at)
        try:
            self.proc = subprocess.Popen(cmd, cwd=cwd, env=env, pass_fds=(w,), stdin=subprocess.DEVNULL)
            self.fd = r
            os.set_blocking(r, False)
        except OSError as e:
            os.close(r)
            print("tiếng: không chạy được mpv", repr(e), flush=True)
        finally:
            os.close(w)

    def check(self):
        found = mpv_playing()
        if not found:
            return self.close()
        m, st = found
        key = (m[3], audio_source(st), st["speed"])
        moved = (self.proc and key == self.key and self.got and self.seek and
                 abs((st["time-pos"] or 0) - self.at - self.sent / BPS * self.speed) > 6)    # người dùng tua (video tải chậm lệch vài giây thì không mở lại)
        if key != self.key or moved:
            self.close()
            self.open(m, st)
            self.key = key
        if self.proc and self.got:
            silent = time.time() - self.last > 5          # giải mã đứt: để loa máy kêu lại
            if st["mute"] is False and not silent:
                self.mute(m[3], True)
            elif silent and self.muted:
                self.mute(self.muted, False)

    def sound(self, step):
        """`step` byte tiếng tiếp theo, hoặc b"" nếu không có gì để phát."""
        if time.time() - self.checked > 0.5:
            self.checked = time.time()
            self.check()
        if not self.proc:
            return b""
        end = False
        while len(self.buf) < step + self.skip:
            try:
                data = os.read(self.fd, 65536)
            except BlockingIOError:
                break
            if not data:
                end = True
                break
            if not self.got:     # bỏ phần trôi qua trong lúc mpv khởi động để khớp hình
                self.got, self.skip = True, int((time.time() - self.opened) * BPS) & ~3 if self.seek else 0
            self.buf += data
        drop = min(self.skip, len(self.buf) & ~3)
        self.buf, self.skip, self.sent = self.buf[drop:], self.skip - drop, self.sent + drop
        if self.skip or len(self.buf) < step and not (end and self.buf):
            return b""
        out, self.buf = self.buf[:step], self.buf[step:]
        self.sent += len(out)
        self.last = time.time()
        return out


def stream_avi(out):
    while not frame[0]:
        time.sleep(0.05)
    out.write(avi_header(*size))
    step, track, buf, start, n = RATE // FPS * 4, None, b"", time.time(), 0
    tap = Tap()
    try:
        while not quit.is_set():
            a = audio()
            story = bool(a and a[0].startswith("s") and a[3])
            if story and a[0] != track:
                try:
                    track, buf = a[0], story_pcm(a[1])
                except (OSError, EOFError, wave.Error):
                    pass
            if story:
                tap.release()
                sound, buf = buf[:step], buf[step:]
            else:
                sound = tap.sound(step)
            if sound or story:      # đang đọc truyện thì loa máy im cả lúc nghỉ giữa câu; chỉ tắt loa máy khi có tiếng thật gửi lên tivi
                heard()
            out.write(ck(b"00dc", frame[0]) + ck(b"01wb", sound.ljust(step, b"\0")))
            video["at"] = time.time()
            n += 1
            time.sleep(max(0, start + n / FPS - time.time()))
    finally:
        tap.release()


# ---- Luồng MPEG (MPEG-2 + AC3): tivi Sony/Samsung/LG không nhận AVI qua DLNA nhưng nhận loại này ----
FFMPEG = os.environ.get("CAST_FFMPEG", P("ffmpeg"))
# đường dẫn -> (định dạng ffmpeg, cỡ hình, số hình/giây, thông tin DLNA)
MPEG = {"v.ts": ("mpegts", 1280, 720, "25", "DLNA.ORG_OP=00;DLNA.ORG_CI=1;DLNA.ORG_FLAGS=01700000000000000000000000000000"),
        "v.mpg": ("vob", 720, 480, "30000/1001", "DLNA.ORG_PN=MPEG_PS_NTSC;DLNA.ORG_OP=00;DLNA.ORG_CI=1;DLNA.ORG_FLAGS=01700000000000000000000000000000")}


def stream_mpeg(out, kind):
    """Đổi luồng AVI (stream_avi) sang MPEG bằng ffmpeg rồi đẩy cho tivi."""
    fmt, w, h, rate = MPEG[kind][:4]
    rate_v, maxrate, buf_v = "4M", "6M", "1835k"
    if fmt == "mpegts" and not os.path.exists(P("720p")):      # mặc định Full HD; tạo tệp cast/720p nếu giật
        w, h, rate_v, maxrate, buf_v = 1920, 1080, "10M", "14M", "4M"
    # khung 4:3 của máy nằm giữa khung hình tivi, hai bên viền đen
    inner = (w * 3 // 4, h) if fmt == "mpegts" else (w, h)
    vf = "scale=%d:%d,pad=%d:%d:%d:0,setsar=%s" % (inner + (w, h, (w - inner[0]) // 2, "1" if fmt == "mpegts" else "8/9"))
    p = subprocess.Popen([FFMPEG, "-loglevel", "error", "-probesize", "32", "-analyzeduration", "0", "-f", "avi", "-i", "pipe:0",
                          "-vf", vf, "-r", rate, "-c:v", "mpeg2video", "-threads", "4", "-b:v", rate_v, "-maxrate", maxrate, "-bufsize", buf_v,
                          "-g", "12", "-bf", "0", "-c:a", "ac3", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                          "-muxdelay", "0.1", "-flush_packets", "1", "-f", fmt, "pipe:1"],
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def feed():
        try:
            stream_avi(p.stdin)
        except (OSError, ValueError):
            pass
        finally:
            try:
                p.stdin.close()
            except (OSError, ValueError):
                pass

    t = threading.Thread(target=feed, daemon=True)
    t.start()
    try:
        while True:
            b = p.stdout.read1(65536)
            if not b:
                break
            out.write(b)
            video["at"] = time.time()
    finally:
        p.kill()
        p.wait()
        t.join(2)          # để Tap trả tiếng cho loa máy


def didl_for(src, kind, cls, info="*"):
    d = ('<DIDL-Lite xmlns="urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/" xmlns:dc="http://purl.org/dc/elements/1.1/" '
         'xmlns:upnp="urn:schemas-upnp-org:metadata-1-0/upnp/"><item id="1" parentID="0" restricted="1"><dc:title>One All</dc:title>'
         '<upnp:class>%s</upnp:class><res protocolInfo="http-get:*:%s:%s">%s</res></item></DIDL-Lite>') % (cls, kind, info, src)
    return "<CurrentURI>%s</CurrentURI><CurrentURIMetaData>%s</CurrentURIMetaData>" % (html.escape(src), html.escape(d))


def dlna_video(ctl, name, url):
    """Thử lần lượt các loại video; trả False nếu tivi không nhận loại nào để quay về cách gửi ảnh."""
    if not Image:
        print("video: thiếu PIL", flush=True)
        return False
    kinds = [("v.ts", "video/mpeg", MPEG["v.ts"][4]), ("v.mpg", "video/mpeg", MPEG["v.mpg"][4])] if os.path.isfile(FFMPEG) else []
    for path, mtype, info in kinds + [("v.avi", "video/avi", "*")]:
        if selected() != name:
            return True
        print("video: thử", path, flush=True)
        if dlna_play(ctl, name, url + "/" + path, mtype, info):
            return True
    return False


def dlna_play(ctl, name, src, mtype, info):
    try:
        try:
            soap(ctl, "Stop")
        except OSError:
            pass
        video["at"] = 0
        soap(ctl, "SetAVTransportURI", didl_for(src, mtype, "object.item.videoItem", info))
        soap(ctl, "Play", "<Speed>1</Speed>")
    except OSError as e:
        print("video", repr(e), flush=True)
        return False
    began = time.time()
    while selected() == name:
        if time.time() - (video["at"] or began) > 12:
            print("video: tivi ngừng nhận", flush=True)
            return False
        if video["at"]:
            status["tv"] = "Đang chiếu video lên " + name
        time.sleep(1)
    try:
        soap(ctl, "Stop")
    except OSError:
        pass
    return True


def dlna_cast(ctl, name, url):
    if dlna_video(ctl, name, url):
        return
    shown = None
    while selected() == name:
        a = audio_info(url)
        mode = bool(a["id"])
        key = a["id"] if mode else frame[1]
        if mode and key == shown:
            heard()
        if key and key != shown and (mode or frame[0]):
            src = a["url"] if mode else "%s/s.png?%d" % (url, key)
            kind = a["type"] if mode else mime(frame[0])
            cls = "object.item.audioItem" if mode else "object.item.imageItem.photo"
            didl = ('<DIDL-Lite xmlns="urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/" xmlns:dc="http://purl.org/dc/elements/1.1/" '
                    'xmlns:upnp="urn:schemas-upnp-org:metadata-1-0/upnp/"><item id="1" parentID="0" restricted="1">'
                    '<dc:title>One All</dc:title><upnp:class>%s</upnp:class><res protocolInfo="http-get:*:%s:*">%s</res>'
                    '</item></DIDL-Lite>') % (cls, kind, src)
            esc = lambda t: t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
            try:
                soap(ctl, "Stop")      # nhiều tivi không đổi ảnh nếu đang "phát" ảnh cũ
            except OSError:
                pass
            soap(ctl, "SetAVTransportURI", "<CurrentURI>%s</CurrentURI><CurrentURIMetaData>%s</CurrentURIMetaData>" % (esc(src), esc(didl)))
            soap(ctl, "Play", "<Speed>1</Speed>")
            shown = key
            status["tv"] = "Đang chiếu lên " + name
        time.sleep(0.6)
    try:
        soap(ctl, "Stop")
    except OSError:
        pass


def heard():
    """Báo cho máy Brick: tivi đang phát tiếng, máy tự tắt loa."""
    try:
        with open(P("heard"), "w"):
            pass
    except OSError:
        pass


def selected():
    try:
        return open(P("tv.sel"), encoding="utf-8").read().strip()
    except OSError:
        return ""


def save(name, text):
    with open(P(name + ".tmp"), "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(P(name + ".tmp"), P(name))


def main():
    try:                     # mã cố định: địa chỉ không đổi giữa các lần bật
        pin = open(P("pin")).read().strip()
    except OSError:
        pin = ""
    if not (len(pin) == 4 and pin.isdigit()):
        pin = "%04d" % random.SystemRandom().randrange(10000)
        save("pin", pin)
    global PORT
    for PORT in range(PORT, PORT + 6):     # cổng bận (app khác chiếm) thì thử cổng kế
        try:
            server = ThreadingHTTPServer(("0.0.0.0", PORT), make_handler(pin))
            break
        except OSError as e:
            print("cổng", PORT, e, flush=True)
    else:
        save("found.txt", "Không bật được chiếu: các cổng mạng đều bận")
        return
    save("cast.pid", str(os.getpid()))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    threading.Thread(target=capture, daemon=True).start()
    tvs = {}

    def find_loop():
        last = 0
        while True:
            again = os.path.exists(P("rescan"))
            if again or time.time() - last > 20:
                status["scan"] = True
                try:
                    if again:
                        os.remove(P("rescan"))
                        tvs.clear()
                    tvs.update(discover())
                    tvs.update(dlna_discover())
                    if again or not last:      # dò cả dải mạng tìm tivi Google Cast
                        have = set(tvs.values())
                        tvs.update({n: ip for n, ip in scan(lan_ip()).items() if ip not in have})
                    save("tvs.txt", "".join(n + "\n" for n in sorted(tvs)))
                    msg = ("Chưa có Wi-Fi" if not lan_ip() else "Dò thành công: thấy %d tivi" % len(tvs) if tvs
                           else "Dò xong: không thấy tivi nào")
                except Exception as e:         # lỗi mạng lạ không được làm chết luồng dò
                    print("scan", repr(e), flush=True)
                    msg = "Dò tivi bị lỗi, xem cast/cast.log"
                if again:
                    save("found.txt", msg)
                    try:
                        os.remove(P("scan.txt"))
                    except OSError:
                        pass
                status["scan"], last = False, time.time()
            time.sleep(1)

    def tv_loop():
        while True:
            name = selected()
            if name in tvs:
                try:
                    (dlna_cast if name.startswith("DLNA ") else cast)(tvs[name], name, "http://%s:%d/%s" % (lan_ip(), PORT, pin))
                except Exception as e:
                    status["tv"] = "Không chiếu được: %s" % e
                    print("cast", name, repr(e), flush=True)
                    time.sleep(5)
            else:
                status["tv"] = "Thấy %d tivi" % len(tvs) if tvs else "Đang dò tivi..." if status.get("scan") else "Chưa thấy tivi (hãy mở địa chỉ trên bằng trình duyệt)"
                time.sleep(2)

    threading.Thread(target=find_loop, daemon=True).start()
    threading.Thread(target=tv_loop, daemon=True).start()
    while not os.path.exists(P("stop")):
        ip = lan_ip()
        save("status.txt", ("http://%s:%d/%s" % (ip, PORT, pin) if ip else "Chưa có Wi-Fi") + "\n" + status["tv"] + "\n")
        time.sleep(1)
    quit.set()
    time.sleep(0.6)
    for n in ("stop", "cast.pid", "status.txt"):
        try:
            os.remove(P(n))
        except OSError:
            pass


if __name__ == "__main__":
    main()
