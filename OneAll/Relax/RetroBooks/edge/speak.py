"""Giọng Microsoft (Edge đọc to): gửi một câu qua WebSocket, nhận MP3. Dịch vụ không chính thức."""
import base64, html, os, socket, ssl, struct, uuid
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit
from .constants import SEC_MS_GEC_VERSION, WSS_HEADERS, WSS_URL
from .drm import DRM


def _send(sock, data, opcode=1):
    mask, n = os.urandom(4), len(data)
    size = bytes([0x80 | n]) if n < 126 else bytes([0xFE]) + struct.pack(">H", n)
    sock.sendall(bytes([0x80 | opcode]) + size + mask + bytes(b ^ mask[i & 3] for i, b in enumerate(data)))


def _read(f, n):
    data = f.read(n)
    if len(data) != n:
        raise OSError("Microsoft ngắt kết nối")
    return data


def _recv(f, sock):
    """Một thông điệp đầy đủ -> (loại, dữ liệu)."""
    kind, whole = 0, b""
    while True:
        a, b = _read(f, 2)
        n = b & 127
        if n > 125:
            n = int.from_bytes(_read(f, 2 if n == 126 else 8), "big")
        data, op = _read(f, n), a & 15
        if op == 8:
            raise OSError("Microsoft từ chối: %s" % data[2:].decode("utf-8", "replace"))
        if op == 9:
            _send(sock, data, 10)
        elif op != 10:
            kind, whole = kind or op, whole + data
            if a & 0x80:
                return kind, whole


def _connect(ctx):
    u = urlsplit("%s&ConnectionId=%s&Sec-MS-GEC=%s&Sec-MS-GEC-Version=%s"
                 % (WSS_URL, uuid.uuid4().hex, DRM.generate_sec_ms_gec(), SEC_MS_GEC_VERSION))
    sock = ctx.wrap_socket(socket.create_connection((u.hostname, 443), timeout=10), server_hostname=u.hostname)
    head = DRM.headers_with_muid(WSS_HEADERS)
    head.pop("Accept-Encoding", None)
    head.update({"Host": u.hostname, "Upgrade": "websocket", "Connection": "Upgrade",
                 "Sec-WebSocket-Key": base64.b64encode(os.urandom(16)).decode()})
    sock.sendall(("GET %s?%s HTTP/1.1\r\n%s\r\n" % (u.path, u.query,
                  "".join("%s: %s\r\n" % kv for kv in head.items()))).encode())
    f = sock.makefile("rb")
    status, reply = f.readline().decode(), {}
    for line in iter(f.readline, b"\r\n"):
        if not line:
            break
        k, _, v = line.decode("latin-1").partition(":")
        reply[k.strip().lower()] = v.strip()
    return sock, f, status, reply


def speak(text, voice, speed, ctx):
    sock, f, status, reply = _connect(ctx)
    if " 403" in status and "date" in reply:      # đồng hồ máy sai: chỉnh theo giờ máy chủ rồi thử lại
        sock.close()
        DRM.adj_clock_skew_seconds(parsedate_to_datetime(reply["date"]).timestamp() - DRM.get_unix_timestamp())
        sock, f, status, reply = _connect(ctx)
    try:
        if " 101" not in status:
            raise OSError("Microsoft trả lời: " + status.strip())
        _send(sock, b"Content-Type:application/json; charset=utf-8\r\nPath:speech.config\r\n\r\n"
                    b'{"context":{"synthesis":{"audio":{"outputFormat":"audio-24khz-48kbitrate-mono-mp3"}}}}')
        ssml = ("<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='vi-VN'>"
                "<voice name='%s'><prosody rate='%+d%%'>%s</prosody></voice></speak>"
                % (voice, round((speed - 1) * 100), html.escape(text)))
        _send(sock, ("X-RequestId:%s\r\nContent-Type:application/ssml+xml\r\nPath:ssml\r\n\r\n%s"
                     % (uuid.uuid4().hex, ssml)).encode())
        mp3 = b""
        while True:
            kind, data = _recv(f, sock)
            if kind == 2:
                n = int.from_bytes(data[:2], "big")
                if b"Path:audio" in data[2:2 + n]:
                    mp3 += data[2 + n:]
            elif b"Path:turn.end" in data:
                if not mp3:
                    raise OSError("Microsoft không trả tiếng")
                return mp3
    finally:
        f.close()
        sock.close()
