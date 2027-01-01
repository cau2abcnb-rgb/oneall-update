"""Chiếu màn hình máy lên tivi: trang xem qua trình duyệt (MJPEG kiểu PNG) và Google Cast (ảnh)."""
import io, re, urllib.request, urllib.parse, fcntl, json, os, select, socket, ssl, struct, sys, threading, time, zlib, random
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
P = lambda n: os.path.join(HERE, n)
PORT = int(os.environ.get("CAST_PORT", "8080"))
FB = os.environ.get("CAST_FB", "/dev/fb0")
frame = [b"", 0]            # PNG mới nhất, số thứ tự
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
            if st.get("audio"):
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
<script>var on=false,cur="",B="/PIN/";function n(){s.src=B+"s.png?"+Date.now()}s.onload=s.onerror=function(){setTimeout(n,120)};n();
b.onclick=function(){on=true;b.style.display="none";cur="";a.play().catch(function(){})};b.focus();
setInterval(function(){if(!on)return;var x=new XMLHttpRequest();x.open("GET",B+"a.json?"+Date.now());x.onload=function(){var j=JSON.parse(x.responseText);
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
        Image.frombuffer("RGB", (w, h), raw, "raw", "BGRX", line, 1).save(out, "JPEG", quality=80)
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
                last, frame[0] = crc, encode(*g)
                frame[1] += 1
        except Exception as e:
            status["tv"] = "Lỗi đọc màn hình: %s" % e
        time.sleep(0.12 if Image else 0.5)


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
                self.send("application/json", json.dumps(audio_info("/" + pin)).encode())
            elif path == "/%s/a" % pin:
                self.send_audio()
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
        track, session, playing, mode = None, None, True, sound_mode()
        while selected() == name and sound_mode() == mode:
            if time.time() - ping > 5:
                ping = time.time()
                send("receiver-0", "tp.heartbeat", {"type": "PING"})
            if app and mode and time.time() - loaded > 0.7:
                a = audio_info(url)
                if a["id"] and a["id"] != track:
                    track, loaded, rid, playing, session = a["id"], time.time(), rid + 1, True, None
                    send(app, "media", {"type": "LOAD", "requestId": rid, "autoplay": True, "media": {
                        "contentId": a["url"], "contentType": a["type"], "streamType": "BUFFERED"}})
                elif session and a.get("play", False) != playing:
                    playing, rid = a.get("play", False), rid + 1
                    send(app, "media", {"type": "PLAY" if playing else "PAUSE", "requestId": rid, "mediaSessionId": session})
            if app and not mode and frame[1] != shown and time.time() - loaded > 1.5:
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
        s.sendto(q, ("239.255.255.250", 1900))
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
            except (OSError, ValueError):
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


def dlna_cast(ctl, name, url):
    shown, mode = None, sound_mode()
    while selected() == name and sound_mode() == mode:
        a = audio_info(url) if mode else None
        key = a["id"] if mode else frame[1]
        if key and key != shown and (mode or frame[0]):
            src = a["url"] if mode else "%s/s.png?%d" % (url, key)
            kind = a["type"] if mode else mime(frame[0])
            cls = "object.item.audioItem" if mode else "object.item.imageItem.photo"
            didl = ('<DIDL-Lite xmlns="urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/" xmlns:dc="http://purl.org/dc/elements/1.1/" '
                    'xmlns:upnp="urn:schemas-upnp-org:metadata-1-0/upnp/"><item id="1" parentID="0" restricted="1">'
                    '<dc:title>One All</dc:title><upnp:class>%s</upnp:class><res protocolInfo="http-get:*:%s:*">%s</res>'
                    '</item></DIDL-Lite>') % (cls, kind, src)
            esc = lambda t: t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
            soap(ctl, "SetAVTransportURI", "<CurrentURI>%s</CurrentURI><CurrentURIMetaData>%s</CurrentURIMetaData>" % (esc(src), esc(didl)))
            soap(ctl, "Play", "<Speed>1</Speed>")
            shown = key
            status["tv"] = "Đang chiếu lên " + name
        time.sleep(1.5)
    try:
        soap(ctl, "Stop")
    except OSError:
        pass


def sound_mode():
    return os.path.exists(P("sound"))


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
    server = ThreadingHTTPServer(("0.0.0.0", PORT), make_handler(pin))
    save("cast.pid", str(os.getpid()))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    threading.Thread(target=capture, daemon=True).start()
    tvs = {}

    def tv_loop():
        while True:
            tvs.update(discover())
            tvs.update(dlna_discover())
            if not any(not n.startswith("DLNA ") for n in tvs):
                tvs.update(scan(lan_ip()))
            save("tvs.txt", "".join(n + "\n" for n in sorted(tvs)))
            name = selected()
            if name in tvs:
                try:
                    (dlna_cast if name.startswith("DLNA ") else cast)(tvs[name], name, "http://%s:%d/%s" % (lan_ip(), PORT, pin))
                except Exception as e:
                    status["tv"] = "Không chiếu được: %s" % e
                    print("cast", name, repr(e), flush=True)
                    time.sleep(5)
            else:
                status["tv"] = "Thấy %d tivi" % len(tvs) if tvs else "Chưa thấy tivi (hãy mở địa chỉ trên bằng trình duyệt)"
                time.sleep(2)

    threading.Thread(target=tv_loop, daemon=True).start()
    while not os.path.exists(P("stop")):
        ip = lan_ip()
        save("status.txt", ("http://%s:%d/%s" % (ip, PORT, pin) if ip else "Chưa có Wi-Fi") + "\n" + status["tv"] + "\n")
        time.sleep(1)
    for n in ("stop", "cast.pid", "status.txt"):
        try:
            os.remove(P(n))
        except OSError:
            pass


if __name__ == "__main__":
    main()
