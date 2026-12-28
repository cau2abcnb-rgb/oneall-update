# -*- coding: utf-8 -*-
"""Nguon nhac Internet Archive (mien phi). Phan phan tich la thuan (co kiem thu); mang chi o fetch()."""
import json, os, urllib.parse, urllib.request, ssl

HERE = os.path.dirname(os.path.abspath(__file__))
# Mang co chung chi trung gian tu chen (proxy HTTPS): may thieu chung chi goc thi dung assets/cacert.pem di kem
# (cung cach GiaiTri/ytapi.py va ota.sh). Chung chi van duoc kiem tra day du, khong tat xac thuc.
CA_CANDIDATES = (os.path.join(HERE, "..", "..", "assets", "cacert.pem"),
                 os.path.join(HERE, "..", "assets", "cacert.pem"))


def make_ssl_context():
    for ca in CA_CANDIDATES:
        if os.path.isfile(ca):
            return ssl.create_default_context(cafile=ca)
    return ssl.create_default_context()

ADV = "https://archive.org/advancedsearch.php"
META = "https://archive.org/metadata/%s"
DOWN = "https://archive.org/download/%s/%s"


def build_search_url(q, rows=30):
    words = [w for w in str(q or "").replace('"', " ").split() if w][:6]
    if not words:
        raise ValueError("cau tim trong")
    qq = " AND ".join(words) + " AND mediatype:audio"
    params = [("q", qq), ("fl[]", "identifier"), ("fl[]", "title"), ("fl[]", "creator"),
              ("sort[]", "publicdate desc"), ("rows", str(int(rows))), ("output", "json")]
    return ADV + "?" + urllib.parse.urlencode(params)


def parse_search(text):
    """-> [{id,title,artist}] ; JSON hong -> []."""
    try:
        docs = json.loads(text)["response"]["docs"]
    except Exception:
        return []
    out = []
    for d in docs:
        ident = d.get("identifier")
        if not ident:
            continue
        creator = d.get("creator")
        if isinstance(creator, list):
            creator = creator[0] if creator else ""
        out.append({"id": str(ident), "title": str(d.get("title") or ident), "artist": str(creator or "")})
    return out


def build_meta_url(ident):
    return META % urllib.parse.quote(str(ident), safe="")


def pick_audio_file(meta_text, ident):
    """Chon file mp3 dau tien trong danh sach file cua muc (bo qua file thumbnail). -> URL hoac None."""
    try:
        files = json.loads(meta_text).get("files") or []
    except Exception:
        return None
    for f in files:
        name = str(f.get("name") or "")
        if name.lower().endswith(".mp3") and "_thumb" not in name.lower():
            return DOWN % (urllib.parse.quote(str(ident), safe=""), urllib.parse.quote(name))
    return None


def fetch(url, timeout=12):
    ctx = make_ssl_context()
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
        return r.read().decode("utf-8", "replace")


# ---------------------------------------------------------------- anh bia & loi bai hat (mang) - gop tu 1.6.6
COVER = "https://archive.org/services/img/%s"
LRCLIB = "https://lrclib.net/api/get?%s"


def cover_url(ident):
    return COVER % urllib.parse.quote(str(ident), safe="")


def build_lrclib_url(artist, title, duration=0):
    params = [("track_name", str(title or "")), ("artist_name", str(artist or ""))]
    if duration and int(duration) > 0:
        params.append(("duration", str(int(duration))))
    return LRCLIB % urllib.parse.urlencode(params)


def fetch_bytes(url, timeout=12, limit=4 * 1024 * 1024):
    """Tai du lieu nhi phan (anh). Gioi han kich thuoc de khong nuot ca the nho."""
    ctx = make_ssl_context()
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
        return r.read(limit)


def fetch_lyrics(artist, title, duration=0, timeout=12):
    """Tai loi tu lrclib.net (khong can khoa). -> dict loi hoac None; 404 (khong co) -> nem loi HTTPError."""
    import music_core
    text = fetch(build_lrclib_url(artist, title, duration), timeout=timeout)
    try:
        data = json.loads(text)
    except ValueError:
        return None
    return music_core.lyrics_from_lrclib(data)
