#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""relay.py - cau noi HTTP cuc bo cho mpv (Giai tri).

mpv tren may cam tay thuong khong co TLS (https) va nhieu may chu tu choi yeu cau khong co header trinh duyet.
Relay nay cho mpv mo  http://127.0.0.1:PORT/r/<ten>.<duoi>?u=<url da ma hoa>; Python tai URL that va tra ve
(ho tro Range de tua phim). Danh sach HLS (.m3u8) duoc viet lai de moi doan video / khoa cung di qua relay.
"""
import os, re, socket, ssl, sys, time, threading, urllib.request, urllib.parse, urllib.error
from http.server import BaseHTTPRequestHandler
from socketserver import ThreadingMixIn, TCPServer

UA = ("Mozilla/5.0 (Linux; Android 12; Pixel 6) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/120.0.0.0 Mobile Safari/537.36")
try:
    CTX = ssl._create_unverified_context()
except AttributeError:
    CTX = None
LOG = os.environ.get("GIAITRI_LOG", "")
TIMEOUT = 20
MAX_PLAYLIST = 32 * 1024 * 1024    # phim dai vai gio: danh sach doan HLS co the gan 10 MB


def log(msg):
    if not LOG:
        return
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write("relay: %s\n" % msg)
    except Exception:
        pass


def ext_of(url, default):
    path = urllib.parse.urlsplit(url).path
    m = re.search(r"\.([A-Za-z0-9]{2,5})$", path)
    return ("." + m.group(1).lower()) if m else default


def proxied(port, url, default_ext=".ts", ua=""):
    if url.lower().startswith("data:"):
        return url
    return "http://127.0.0.1:%d/r/x%s?u=%s" % (port, ext_of(url, default_ext), urllib.parse.quote(url, safe="")) + (
        "&ua=" + urllib.parse.quote(ua, safe="") if ua else "")


_URI = re.compile(r'URI="([^"]+)"')


def rewrite_m3u8(text, base, port, ua=""):
    """Viet lai moi dia chi trong danh sach HLS thanh dia chi qua relay (tuyet doi hoa theo `base`)."""
    out = []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            out.append(line); continue
        if s.startswith("#"):
            def sub(m):
                u = urllib.parse.urljoin(base, m.group(1))
                return 'URI="%s"' % proxied(port, u, ".key" if "KEY" in s else ".m3u8" if "MEDIA" in s else ".ts", ua)
            out.append(_URI.sub(sub, line))
        else:
            u = urllib.parse.urljoin(base, s)
            out.append(proxied(port, u, ".ts", ua))
    return "\n".join(out) + "\n"


def clean_ua(ua):
    """User-Agent tuy chon tu ui.py (YouTube can UA cua client Android da lay link). Bo xuong dong, gioi han do dai."""
    ua = re.sub(r"[\r\n\x00-\x1f]", "", str(ua or "")).strip()[:200]
    return ua or UA


def open_upstream(url, rng=None, ua=None):
    req = urllib.request.Request(url, headers={"User-Agent": clean_ua(ua), "Accept": "*/*", "Accept-Encoding": "identity"})
    if rng:
        req.add_header("Range", rng)
    return urllib.request.urlopen(req, timeout=TIMEOUT, context=CTX)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    port = 0

    def log_message(self, *a):
        pass

    def _go(self, head_only):
        q = urllib.parse.urlsplit(self.path)
        qs = urllib.parse.parse_qs(q.query)
        target = qs.get("u", [""])[0]
        ua = qs.get("ua", [""])[0]
        if not target.lower().startswith(("http://", "https://")):
            self.send_error(400, "bad url"); return
        try:
            up = open_upstream(target, self.headers.get("Range"), ua)
        except urllib.error.HTTPError as e:
            log("HTTP %s %s" % (e.code, target[:120]))
            self.send_error(e.code if e.code in (403, 404, 416) else 502, "upstream error"); return
        except Exception as e:
            log("loi %r %s" % (e, target[:120]))
            self.send_error(502, "upstream error"); return
        try:
            first = up.read(16)
            ctype = (up.headers.get("Content-Type") or "").lower()
            is_pl = first.startswith(b"#EXTM3U") or first.lstrip().startswith(b"#EXTM3U")
            if is_pl:
                body = first + up.read(MAX_PLAYLIST)
                text = body.decode("utf-8", "ignore").lstrip("﻿")
                data = rewrite_m3u8(text, up.geturl(), self.port, ua).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/vnd.apple.mpegurl")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                if not head_only:
                    self.wfile.write(data)
                return
            code = up.status if getattr(up, "status", None) in (200, 206) else 200
            self.send_response(code)
            for h in ("Content-Type", "Content-Length", "Content-Range", "Accept-Ranges"):
                v = up.headers.get(h)
                if v:
                    self.send_header(h, v)
            if not up.headers.get("Accept-Ranges") and up.headers.get("Content-Length"):
                self.send_header("Accept-Ranges", "bytes")
            self.end_headers()
            if head_only:
                return
            self.wfile.write(first)
            while True:
                chunk = up.read(64 * 1024)
                if not chunk:
                    break
                self.wfile.write(chunk)
        except (BrokenPipeError, ConnectionResetError, ssl.SSLError, OSError):
            pass
        except Exception as e:
            log("stream %r" % (e,))
        finally:
            try: up.close()
            except Exception: pass

    def do_GET(self): self._go(False)
    def do_HEAD(self): self._go(True)


class Server(ThreadingMixIn, TCPServer):
    allow_reuse_address = True
    daemon_threads = True


_getaddrinfo = socket.getaddrinfo


def ipv4_first(*a, **k):
    """Link YouTube gan voi IP luc lay (lay bang -4), nen uu tien IPv4 de khong bi 403."""
    return sorted(_getaddrinfo(*a, **k), key=lambda r: r[0] != socket.AF_INET)


def main():
    socket.getaddrinfo = ipv4_first
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8809
    Handler.port = port
    srv = Server(("127.0.0.1", port), Handler)
    srv.serve_forever()


if __name__ == "__main__":
    main()
