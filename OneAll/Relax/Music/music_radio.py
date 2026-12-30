# -*- coding: utf-8 -*-
"""Radio cho app Nghe nhac (One All v2.0.7). Phan phan tich la thuan (co kiem thu); mang chi o fetch_json().

Ba nguon dai:
  1. Dai Viet Nam lay tu thu muc radio-browser.info luc chay (loc dai hong), nho ban sao gan nhat trong data/radio_vn.json
     de van mo duoc khi mat mang.
  2. Dai quoc te (Nhat, Singapore, Malaysia, My) di kem trong stations/*.json (lay tu Cau2abc Music, MIT).
  3. Dai tu them: file data/radio_user.txt, moi dong  Ten dai | https://link-luong  (dong bat dau bang # la ghi chu).
Link luong KHONG duoc ghi cung trong ma nguon: dai doi link thi danh sach tren mang tu cap nhat.
"""
import hashlib
import json
import os
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
STATIONS_DIR = os.path.join(HERE, "stations")
HOSTS = ("de1.api.radio-browser.info", "de2.api.radio-browser.info",
         "fi1.api.radio-browser.info", "at1.api.radio-browser.info")
UA = "OneAll-Music/2.0.7"
MAX_STATIONS = 80


def station_id(url):
    return "radio:" + hashlib.md5(str(url).encode("utf-8")).hexdigest()[:12]


def station_track(name, url, genre="", favicon="", country=""):
    """Dai radio dang bai hat (de dung chung man hinh danh sach, yeu thich, playlist). None neu thieu ten/link http(s)."""
    name = " ".join(str(name or "").split())[:80]
    url = str(url or "").strip()
    if not name or not url.lower().startswith(("http://", "https://")):
        return None
    art = " · ".join(x for x in (str(genre or "").strip()[:40], str(country or "").strip()[:20]) if x)
    t = {"id": station_id(url), "src": "radio", "title": name, "artist": art, "url": url, "live": True}
    if favicon and str(favicon).lower().startswith(("http://", "https://")):
        t["thumb"] = str(favicon)
    return t


def dedupe(tracks):
    seen, out = set(), []
    for t in tracks:
        if t and t["id"] not in seen:
            seen.add(t["id"])
            out.append(t)
    return out


# ---------------------------------------------------------------- radio-browser.info
def browser_path(kind, arg="", limit=60, country="VN"):
    """Duong dan API (khong gom may chu). kind: top | search."""
    limit = max(1, min(MAX_STATIONS, int(limit)))
    common = [("hidebroken", "true"), ("order", "clickcount"), ("reverse", "true"), ("limit", str(limit))]
    if kind == "search":
        q = " ".join(str(arg or "").split())[:60]
        if not q:
            raise ValueError("ten dai trong")
        return "/json/stations/search?" + urllib.parse.urlencode([("name", q), ("countrycode", country)] + common)
    return "/json/stations/bycountrycodeexact/%s?%s" % (urllib.parse.quote(country, safe=""), urllib.parse.urlencode(common))


def parse_browser(text):
    """JSON cua radio-browser.info -> danh sach dai. Bo dai khong co link, dai bi danh dau hong, trung link."""
    try:
        data = json.loads(text)
    except (TypeError, ValueError):
        return []
    if not isinstance(data, list):
        return []
    out = []
    for d in data:
        if not isinstance(d, dict):
            continue
        if str(d.get("lastcheckok", "1")) in ("0", "False", "false"):
            continue
        url = d.get("url_resolved") or d.get("url")
        tags = str(d.get("tags") or "").split(",")[0]
        t = station_track(d.get("name"), url, tags, d.get("favicon"), d.get("countrycode") or "")
        if t:
            out.append(t)
    return dedupe(out)[:MAX_STATIONS]


def fetch_json(path, ctx=None, timeout=10, opener=None):
    """Thu lan luot cac may chu radio-browser; tra ve noi dung text cua may chu dau tien tra loi duoc."""
    last = None
    for host in HOSTS:
        req = urllib.request.Request("https://" + host + path, headers={"User-Agent": UA, "Accept": "application/json"})
        try:
            if opener:
                return opener(req)
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
                return r.read(2 * 1024 * 1024).decode("utf-8", "replace")
        except Exception as e:      # may chu nay loi: thu may chu ke
            last = e
    raise last if last else RuntimeError("khong co may chu radio")


def load_cache(path):
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        return [t for t in d if isinstance(t, dict) and t.get("id") and t.get("url")] if isinstance(d, list) else []
    except (OSError, ValueError):
        return []


def save_cache(path, tracks):
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(tracks, f, ensure_ascii=False)
        os.replace(tmp, path)
    except OSError:
        pass


# ---------------------------------------------------------------- dai di kem (Cau2abc) + dai tu them
def load_country_files(directory=STATIONS_DIR):
    """[(ten nuoc, [dai])] tu stations/*.json (dinh dang Cau2abc: country, code, stations[name,url,genre,slogan])."""
    out = []
    try:
        names = sorted(os.listdir(directory))
    except OSError:
        return out
    for fn in names:
        if not fn.endswith(".json"):
            continue
        try:
            with open(os.path.join(directory, fn), encoding="utf-8") as f:
                d = json.load(f)
        except (OSError, ValueError):
            continue
        if not isinstance(d, dict):
            continue
        tracks = dedupe(station_track(s.get("name"), s.get("url"), s.get("genre"), "", d.get("code") or "")
                        for s in d.get("stations", []) if isinstance(s, dict))
        if tracks:
            out.append((str(d.get("country") or fn[:-5]), tracks))
    return out


def parse_user_file(text):
    out = []
    for line in str(text or "").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        for sep in ("|", "\t", ";"):
            if sep in line:
                name, url = line.split(sep, 1)
                break
        else:
            continue
        t = station_track(name.strip(), url.strip(), "Tự thêm")
        if t:
            out.append(t)
    return dedupe(out)


def load_user_file(path):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return parse_user_file(f.read(256 * 1024))
    except OSError:
        return []


USER_TEMPLATE = ("# Them dai radio cua ban: moi dong  Ten dai | https://link-luong-mp3-hoac-aac\n"
                 "# Dong bat dau bang # la ghi chu. Vi du:\n"
                 "# Dai cua toi | https://example.com/stream.mp3\n")
