#!/usr/bin/env python3
"""Proxy mẫu cho chim tổng quản One All (chạy trên PC/Raspberry/NAS trong cùng mạng Wi-Fi).

Máy Brick gửi POST /chat với JSON: {"system": "...", "messages": [{"role": "user"|"assistant", "content": "..."}], "max_tokens": 700}
Proxy trả JSON: {"reply": "..."} hoặc {"error": "..."}.

Chạy:  ANTHROPIC_API_KEY=sk-... python3 proxy_example.py 8787
Đặt  PROXY_URL=http://<IP-máy-chạy-proxy>:8787/chat  trong ai.conf.
"""
import json
import os
import sys
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

API_URL = os.environ.get("UPSTREAM_URL", "https://api.anthropic.com/v1/messages")
MODEL = os.environ.get("CHIM_MODEL", "claude-haiku-5-5")
API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")


def ask_claude(payload):
    body = {
        "model": MODEL,
        "max_tokens": min(int(payload.get("max_tokens", 700)), 1000),
        "system": str(payload.get("system", "")),
        "messages": [
            {"role": m["role"], "content": str(m["content"])}
            for m in payload.get("messages", [])
            if m.get("role") in ("user", "assistant")
        ],
    }
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "content-type": "application/json",
            "x-api-key": API_KEY,
            "anthropic-version": "2023-06-01",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=80) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    parts = [b.get("text", "") for b in data.get("content", []) if b.get("type") == "text"]
    return "".join(parts).strip()


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self):
        if self.path.rstrip("/") != "/chat":
            return self._send(404, {"error": "không có đường dẫn này"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            if not payload.get("messages"):
                return self._send(400, {"error": "thiếu messages"})
            if not API_KEY and "UPSTREAM_URL" not in os.environ:
                return self._send(500, {"error": "proxy chưa có ANTHROPIC_API_KEY"})
            reply = ask_claude(payload)
            return self._send(200, {"reply": reply})
        except urllib.error.URLError as e:
            return self._send(502, {"error": "không gọi được API: %s" % e.reason})
        except Exception as e:  # noqa: BLE001 - trả lỗi gọn cho máy Brick
            return self._send(500, {"error": str(e)[:200]})

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8787
    print("Chim proxy lắng nghe cổng", port, flush=True)
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
