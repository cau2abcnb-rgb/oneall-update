# -*- coding: utf-8 -*-
"""Tim video YouTube bang YouTube Data API v3 (chinh thuc). KHONG phat, KHONG lay luong video.

Khoa API doc tu file (mot dong): /mnt/SDCARD/GiaiTri/youtube_key.txt, hoac data/youtube_key.txt.
Khoa khong bao gio nam trong ma nguon. Video chi duoc mo bang dien thoai (link youtu.be).
Chi phí hạn mức: search.list ~100 don vi moi lan tim (mac dinh ~10.000 don vi/ngay).
"""
import html
import json
import os
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request

API = "https://www.googleapis.com/youtube/v3/search"
KEY_RE = re.compile(r"^[A-Za-z0-9_\-]{20,}$")
MAX_RESULTS = 50          # kích thước trang (API cho tối đa 50); không còn giới hạn tổng
TIMEOUT = 12

KEY_PATHS = ("/mnt/SDCARD/GiaiTri/youtube_key.txt",)   # them duong dan data/ cua app o ui.py


class YTError(Exception):
    """Loi co thong bao tieng Viet, hien truc tiep cho nguoi dung.
    detail: loai loi ky thuat de ghi log (KHONG chua khoa API)."""

    def __init__(self, msg, detail=""):
        super().__init__(msg)
        self.detail = detail


HERE = os.path.dirname(os.path.abspath(__file__))
CA_CANDIDATES = (os.path.join(HERE, "..", "..", "assets", "cacert.pem"),   # OneAll/assets (tren may)
                 os.path.join(HERE, "..", "assets", "cacert.pem"))


def make_ssl_context():
    """HTTPS CO kiem tra chung chi (khoa API di qua day, khong duoc tat kiem tra).
    May TrimUI thieu chung chi goc nen dung assets/cacert.pem di kem, nhu ota.sh."""
    for ca in CA_CANDIDATES:
        if os.path.isfile(ca):
            return ssl.create_default_context(cafile=ca)
    return ssl.create_default_context()


def _decode_key_file(raw):
    """Doc noi dung file khoa: chap nhan UTF-8 (co/khong BOM), UTF-16 (Notepad 'Unicode'), xuong dong Windows."""
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        text = raw.decode("utf-16", "replace")
    else:
        text = raw.decode("utf-8-sig", "replace")
    text = text.replace("\ufeff", "").strip()
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return lines[0] if lines else ""


def key_paths(extra_paths=()):
    """Cac duong dan se duoc kiem tra (de ghi log khi chan doan)."""
    return list(extra_paths) + list(KEY_PATHS)


def read_key_status(extra_paths=()):
    """-> (khoa_hoac_None, trang_thai). trang_thai: 'ok' | 'missing' | 'invalid'. Khong bao gio tra khoa ra log."""
    seen_file = False
    for p in list(extra_paths) + list(KEY_PATHS):
        try:
            with open(p, "rb") as f:
                raw = f.read(4096)
        except OSError:
            continue
        seen_file = True
        key = _decode_key_file(raw)
        if KEY_RE.match(key):
            return key, "ok"
    return None, ("invalid" if seen_file else "missing")


def read_key(extra_paths=()):
    """Tra ve khoa API (chuoi) hoac None neu chua co / khong hop le."""
    return read_key_status(extra_paths)[0]


def search_url(key, q, page_token=None, order=None):
    params = {"part": "snippet", "type": "video", "maxResults": str(MAX_RESULTS),
              "safeSearch": "moderate", "q": " ".join(str(q).split()), "key": key}
    if order:
        params["order"] = order          # "date" = moi nhat truoc; mac dinh = do lien quan
    if page_token:
        params["pageToken"] = str(page_token)
    return API + "?" + urllib.parse.urlencode(params)


def _thumb(snippet):
    th = snippet.get("thumbnails") or {}
    for k in ("medium", "high", "default"):
        if th.get(k, {}).get("url"):
            return th[k]["url"]
    return ""


def parse_search(data):
    """JSON search.list -> danh sach muc giong poster cua Giai tri."""
    out = []
    for it in data.get("items") or []:
        vid = (it.get("id") or {}).get("videoId")
        sn = it.get("snippet") or {}
        if not vid:
            continue
        pub = sn.get("publishedAt") or ""
        out.append({
            "title": html.unescape(sn.get("title") or "(không tên)"),
            "yt": True,
            "archive": None,
            "vid": vid,
            "url": "https://youtu.be/" + vid,
            "sub": html.unescape(sn.get("channelTitle") or ""),
            "channel": html.unescape(sn.get("channelTitle") or ""),
            "year": pub[:4] if pub[:4].isdigit() else "",
            "published": pub[:10],
            "thumb": _thumb(sn) or ("https://i.ytimg.com/vi/%s/mqdefault.jpg" % vid),
            "tag": "YouTube",
        })
    return out


def _reason(body):
    try:
        err = json.loads(body).get("error") or {}
    except Exception:
        return "", ""
    reasons = [e.get("reason", "") for e in err.get("errors") or []]
    return (reasons[0] if reasons else ""), str(err.get("message") or "")


def error_message(status, body):
    """Ma HTTP + noi dung loi -> thong bao tieng Viet cho nguoi dung."""
    reason, _ = _reason(body)
    if reason in ("quotaExceeded", "dailyLimitExceeded", "rateLimitExceeded", "userRateLimitExceeded"):
        return "Hết hạn mức YouTube trong ngày. Thử lại sau."
    if reason in ("keyInvalid", "badRequest") or status == 400:
        return "Khóa YouTube API không hợp lệ. Kiểm tra youtube_key.txt."
    if reason in ("accessNotConfigured", "forbidden", "ipRefererBlocked") or status == 403:
        return "Khóa chưa được bật cho YouTube Data API v3 hoặc bị chặn."
    return "YouTube lỗi. Thử lại sau."


def search(key, q, timeout=TIMEOUT):
    """Trang dau cua ket qua tim. Tra ve list muc. Nem YTError neu loi (co thong bao tieng Viet)."""
    return search_page(key, q, None, timeout)[0]


def search_page(key, q, page_token=None, timeout=TIMEOUT, order=None):
    """Mot trang ket qua -> (list muc, token trang sau hoac None). Nem YTError neu loi."""
    url = search_url(key, q, page_token, order)
    req = urllib.request.Request(url, headers={"Accept": "application/json",
                                               "User-Agent": "OneAll-GiaiTri/1.5"})
    try:
        ctx = make_ssl_context()
    except Exception as e:
        raise YTError("Không mở được kết nối bảo mật (thiếu chứng chỉ).", "ssl-context: %s" % type(e).__name__)
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
            body = r.read(2 * 1024 * 1024).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        body = e.read(65536).decode("utf-8", "replace") if e.fp else ""
        raise YTError(error_message(e.code, body), "HTTP %s" % e.code)
    except Exception as e:
        reason = getattr(e, "reason", e)
        raise YTError("Không kết nối được YouTube. Kiểm tra WiFi.",
                      "%s: %s" % (type(e).__name__, str(reason)[:160]))
    try:
        data = json.loads(body)
    except Exception:
        raise YTError("YouTube trả dữ liệu không đọc được.", "json")
    items = parse_search(data)
    nxt = data.get("nextPageToken") or None
    if not items and not page_token:
        raise YTError("Không thấy video nào.")
    return items, nxt
