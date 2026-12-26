# -*- coding: utf-8 -*-
"""SoundCloud + YouTube Music qua yt-dlp cho app Nghe nhac (One All v2.0.7).

yt-dlp o day la ban Python thuan (mot file ~3 MB, chay bang python3 cua runtime), KHONG phai ban dong goi 55 MB.
Tim file theo thu tu: data/bin/yt-dlp (ban tu cap nhat) -> bin/yt-dlp (ban di kem) -> runtime One All.
Phan phan tich/dung lenh la thuan (co kiem thu); chay yt-dlp that nam trong run().
Khong ghi URL luong ra log. YouTube hay doi giao thuc: neu loi thi dung muc "Cap nhat yt-dlp" trong Cai dat.
"""
import os
import re
import subprocess
import urllib.parse
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_BIN = os.path.join(HERE, "data", "bin", "yt-dlp")
SHIPPED = os.path.join(HERE, "bin", "yt-dlp")
CANDIDATES = (DATA_BIN, SHIPPED,
              os.path.join(HERE, "..", "..", "runtime", "giaitri", "bin", "yt-dlp"))
UPDATE_URL = "https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp"
SEARCH_TIMEOUT = 45
RESOLVE_TIMEOUT = 45
FIELDS = "%(webpage_url,url)s\t%(id)s\t%(title)s\t%(channel,uploader)s\t%(duration)s\t%(thumbnail)s"


class YtdlpError(Exception):
    """Loi co thong bao tieng Viet, hien truc tiep cho nguoi dung."""


def find_ytdlp(paths=None):
    for p in (paths or CANDIDATES):
        p = os.path.abspath(p)
        if os.path.isfile(p) and os.path.getsize(p) > 100000:      # file gia/hong (rong) khong tinh
            return p
    return None


def available(paths=None):
    return find_ytdlp(paths) is not None


def base_cmd(exe, python=None):
    """Lenh chay yt-dlp bang python3 (khong can quyen chay cua file, OTA giai nen co the lam mat quyen)."""
    return [python or sys.executable or "python3", exe,
            "--no-check-certificates", "--socket-timeout", "12", "-4", "--no-warnings", "--ignore-config",
            "--cache-dir", "/tmp/music_ytdlp"]


def search_cmd(exe, kind, query, n=15, python=None):
    """kind: sc (SoundCloud) | ytm (YouTube Music). Tra ve list lenh."""
    q = " ".join(str(query or "").replace("\n", " ").split())[:100]
    if not q:
        raise YtdlpError("Câu tìm trống")
    n = max(1, min(30, int(n)))
    if kind == "sc":
        target = "scsearch%d:%s" % (n, q)
    elif kind == "ytm":
        target = "https://music.youtube.com/search?q=%s#songs" % urllib_quote(q)
    else:
        raise YtdlpError("Nguồn không hỗ trợ")
    return base_cmd(exe, python) + ["--flat-playlist", "--playlist-end", str(n), "--print", FIELDS, target]


def urllib_quote(q):
    return urllib.parse.quote(q, safe="")


def _num(s):
    try:
        return int(float(s))
    except (TypeError, ValueError):
        return 0


def parse_results(out, kind):
    """Dong in cua yt-dlp (tab-phan-cach) -> danh sach bai. Dong hong/thieu tieu de bi bo."""
    tracks, seen = [], set()
    for line in str(out or "").splitlines():
        parts = line.rstrip("\n").split("\t")
        if len(parts) < 3:
            continue
        parts += [""] * (6 - len(parts))
        url, vid, title, artist, dur, thumb = [("" if p in ("NA", "None") else p.strip()) for p in parts[:6]]
        if not title:
            continue
        if kind == "ytm":
            if not re.match(r"^[A-Za-z0-9_-]{11}$", vid):
                continue
            tid = vid
            t = {"id": tid, "src": "yt", "title": title, "artist": artist, "dur": _num(dur)}
        else:
            if not url.lower().startswith("http"):
                continue
            tid = "sc:" + url
            t = {"id": tid, "src": "sc", "title": title, "artist": artist, "url": url, "dur": _num(dur)}
        if thumb.lower().startswith("http"):
            t["thumb"] = thumb
        if tid in seen:
            continue
        seen.add(tid)
        tracks.append(t)
    return tracks


def resolve_cmd(exe, url, python=None):
    return base_cmd(exe, python) + ["-f", "bestaudio[ext=m4a]/bestaudio/best", "--no-playlist", "--get-url", url]


def first_url(out):
    for ln in str(out or "").splitlines():
        ln = ln.strip()
        if ln.lower().startswith(("http://", "https://")):
            return ln
    return None


def clean_error(text):
    """Rut gon loi yt-dlp thanh thong bao tieng Viet (khong chua URL)."""
    t = str(text or "").lower()
    if any(k in t for k in ("unable to download", "urlopen error", "timed out", "network is unreachable", "failed to resolve", "name or service not known")):
        return "Không kết nối được mạng. Kiểm tra WiFi."
    if "sign in" in t or "confirm you" in t or "bot" in t:
        return "YouTube đòi đăng nhập. Thử bài khác hoặc cập nhật yt-dlp."
    if "unsupported url" in t or "no video formats" in t or "requested format" in t:
        return "yt-dlp chưa đọc được nguồn này. Thử cập nhật yt-dlp."
    if "geo" in t or "not available in your country" in t:
        return "Bài này bị chặn ở khu vực của bạn."
    if "private" in t or "removed" in t or "not exist" in t:
        return "Bài đã bị xóa hoặc riêng tư."
    return "yt-dlp báo lỗi. Thử cập nhật yt-dlp."


def run(cmd, timeout, runner=None):
    """Chay lenh, tra ve stdout. Het gio/loi -> YtdlpError (thong bao tieng Viet)."""
    runner = runner or (lambda c, t: subprocess.run(c, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                                     universal_newlines=True, timeout=t))
    try:
        r = runner(cmd, timeout)
    except subprocess.TimeoutExpired:
        raise YtdlpError("Hết thời gian chờ. Mạng chậm hoặc nguồn không trả lời.")
    except OSError:
        raise YtdlpError("Không chạy được yt-dlp (thiếu python3).")
    out = str(getattr(r, "stdout", "") or "")
    if getattr(r, "returncode", 1) != 0 and not out.strip():
        raise YtdlpError(clean_error(getattr(r, "stderr", "")))
    return out


def search(kind, query, n=15, paths=None, runner=None, python=None):
    exe = find_ytdlp(paths)
    if not exe:
        raise YtdlpError("Chưa có yt-dlp. Vào Cài đặt > Cập nhật yt-dlp.")
    return parse_results(run(search_cmd(exe, kind, query, n, python), SEARCH_TIMEOUT, runner), kind)


def resolve(url, paths=None, runner=None, python=None):
    """Link phat truc tiep (am thanh) cua mot bai SoundCloud/YouTube."""
    exe = find_ytdlp(paths)
    if not exe:
        raise YtdlpError("Chưa có yt-dlp. Vào Cài đặt > Cập nhật yt-dlp.")
    u = first_url(run(resolve_cmd(exe, url, python), RESOLVE_TIMEOUT, runner))
    if not u:
        raise YtdlpError("Không lấy được link phát.")
    return {"url": u, "ua": None}


# ---------------------------------------------------------------- cap nhat
def valid_zipapp(data):
    """Tep tai ve co dung la yt-dlp (zip co __main__.py, bat dau bang shebang python) khong."""
    import io
    import zipfile
    if not data or len(data) < 500000 or not data.startswith(b"#!"):
        return False
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            return "__main__.py" in z.namelist()
    except (zipfile.BadZipFile, OSError):
        return False


def update(dest=DATA_BIN, ctx=None, opener=None, url=UPDATE_URL):
    """Tai ban yt-dlp moi nhat ve dest. Kiem tra hop le truoc khi thay ban cu. Tra ve so byte."""
    req = urllib.request.Request(url, headers={"User-Agent": "OneAll-Music/2.0.7"})
    try:
        if opener:
            data = opener(req)
        else:
            with urllib.request.urlopen(req, timeout=60, context=ctx) as r:
                data = r.read(8 * 1024 * 1024)
    except Exception:
        raise YtdlpError("Không tải được yt-dlp. Kiểm tra WiFi.")
    if not valid_zipapp(data):
        raise YtdlpError("File tải về không phải yt-dlp.")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, dest)
    return len(data)
