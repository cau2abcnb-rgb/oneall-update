# -*- coding: utf-8 -*-
"""YouTube Music + SoundCloud cho Nghe nhac, qua yt-dlp cua Cau2abc Retro Music.

yt-dlp la goi phu, dat o One All/ytdlp/ (KHONG nam trong goi OTA, vi goi rat lon ~29 MB):
  ytdlp/yt-dlp-runtime/yt-dlp          binary dong goi san (aarch64) cua yt-dlp
  ytdlp/plugins/cau2abc/yt_dlp_plugins/... plugin SoundCloud cua Cau2abc (chi dung public, khong cookie)
Khong co goi phu thi cac muc nay bao "Chua co goi yt-dlp", phan con lai van hoat dong.

Moi lenh chay bang danh sach doi so (khong qua shell). Moi tien trinh co gioi han thoi gian.
"""
import json
import os
import re
import subprocess
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = os.path.normpath(os.path.join(HERE, "..", "..", "ytdlp"))
EXE = os.path.join(ADDON, "yt-dlp-runtime", "yt-dlp")
INTERNAL = os.path.join(ADDON, "yt-dlp-runtime", "_internal")
PLUGIN_DIR = os.path.join(ADDON, "plugins")

SEARCH_TIMEOUT = 40
RESOLVE_TIMEOUT = 60
MAX_RESULTS = 30
MAX_QUERY = 120
YT_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
SC_ID = re.compile(r"^[0-9]{1,32}$")


class YtdlError(RuntimeError):
    pass


def available():
    return os.path.isfile(EXE)


def _ensure_exec():
    if os.path.isfile(EXE) and not os.access(EXE, os.X_OK):
        try:
            os.chmod(EXE, 0o755)
        except OSError:
            pass


def clean_query(q):
    q = " ".join(str(q or "").split())
    return q[:MAX_QUERY]


def search_url(kind, q, limit=MAX_RESULTS):
    if kind == "ytm":
        return "https://music.youtube.com/search?" + urllib.parse.urlencode({"q": q})
    if kind == "sc":
        return "cau2abcsoundcloud:search?" + urllib.parse.urlencode({"query": q, "limit": min(limit, 20)})
    raise YtdlError("nguon không hỗ trợ: %s" % kind)


def resolve_url(kind, item_id):
    if kind == "ytm":
        if not YT_ID.match(str(item_id)):
            raise YtdlError("mã bài YouTube không hợp lệ")
        return "https://www.youtube.com/watch?v=" + str(item_id)
    if kind == "sc":
        if not SC_ID.match(str(item_id)):
            raise YtdlError("mã bài SoundCloud không hợp lệ")
        return "cau2abcsoundcloud:play?" + urllib.parse.urlencode({"resource": str(item_id)})
    raise YtdlError("nguồn không hỗ trợ: %s" % kind)


def _base_args():
    return [EXE, "--ignore-config", "--no-cache-dir", "--no-update", "--no-warnings",
            "--skip-download", "--socket-timeout", "15",
            "--plugin-dirs", PLUGIN_DIR]


def build_search_cmd(kind, q):
    return _base_args() + ["-J", "--flat-playlist", "--no-playlist", search_url(kind, q)]


def build_resolve_cmd(kind, item_id):
    return _base_args() + ["-j", "--no-playlist", "-f", "bestaudio/best", resolve_url(kind, item_id)]


def _env():
    env = {k: v for k, v in os.environ.items()
           if k not in ("LD_LIBRARY_PATH", "PYTHONHOME", "PYTHONPATH", "PYTHONSTARTUP", "PYTHONNOUSERSITE")}
    env["LD_LIBRARY_PATH"] = INTERNAL + ":/usr/lib:/lib"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _run(cmd, timeout):
    if not available():
        raise YtdlError("Chưa có gói yt-dlp (thư mục One All/ytdlp)")
    _ensure_exec()
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=timeout, env=_env(), stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        raise YtdlError("yt-dlp chờ quá lâu, thử lại sau")
    except OSError:
        raise YtdlError("không chạy được yt-dlp")
    out = p.stdout.decode("utf-8", "replace")
    if p.returncode != 0 and not out.strip():
        err = [x for x in p.stderr.decode("utf-8", "replace").splitlines() if x.strip()]
        raise YtdlError(("yt-dlp: " + err[-1])[:160] if err else "yt-dlp lỗi")
    return out


def _first_json(text):
    """Lay doi tuong JSON dau tien trong stdout (yt-dlp -j co the in nhieu dong)."""
    text = text.strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except ValueError:
        pass
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                return json.loads(line)
            except ValueError:
                continue
    return None


def parse_search(kind, data):
    """Ket qua tim -> danh sach bai {id, src, title, artist}. Bo muc khong hop le."""
    if not isinstance(data, dict):
        return []
    entries = data.get("entries") or []
    out, seen = [], set()
    for e in entries:
        if not isinstance(e, dict):
            continue
        item_id = str(e.get("id") or "")
        if kind == "ytm" and not YT_ID.match(item_id):
            continue
        if kind == "sc" and not SC_ID.match(item_id):
            continue
        if item_id in seen:
            continue
        seen.add(item_id)
        title = " ".join(str(e.get("title") or "").split())[:200] or "(không tên)"
        artist = str(e.get("artist") or e.get("uploader") or e.get("channel") or "").strip()[:120]
        out.append({"id": item_id, "src": kind, "title": title, "artist": artist})
        if len(out) >= MAX_RESULTS:
            break
    return out


def search(kind, q):
    q = clean_query(q)
    if not q:
        return []
    out = _run(build_search_cmd(kind, q), SEARCH_TIMEOUT)
    data = _first_json(out)
    if data is None:
        raise YtdlError("không đọc được kết quả tìm")
    return parse_search(kind, data)


def parse_resolve(info):
    """Thong tin mot bai (yt-dlp -j) -> {url, ua}. Chi nhan link http(s)."""
    if not isinstance(info, dict):
        raise YtdlError("không lấy được đường phát")
    url = info.get("url")
    if not isinstance(url, str) or not url.startswith(("http://", "https://")):
        raise YtdlError("bài này không phát được")
    headers = info.get("http_headers") or {}
    ua = headers.get("User-Agent") if isinstance(headers, dict) else None
    return {"url": url, "ua": ua if isinstance(ua, str) else None}


def resolve(kind, item_id):
    out = _run(build_resolve_cmd(kind, item_id), RESOLVE_TIMEOUT)
    return parse_resolve(_first_json(out))
