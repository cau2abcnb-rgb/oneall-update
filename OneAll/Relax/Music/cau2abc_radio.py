# -*- coding: utf-8 -*-
"""Radio cho Nghe nhac: doc danh sach dai tu cau2abc/stations/*.json (du lieu cua Cau2abc Retro Music).

Moi dai la mot "bai" co src="radio" va url truc tiep (mpv phat luong http/https, khong can giai ma).
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
STATIONS_DIR = os.path.join(HERE, "cau2abc", "stations")

COUNTRY_VI = {
    "USA": "Hoa Kỳ",
    "JPN": "Nhật Bản",
    "MLA": "Malaysia",
    "SNG": "Singapore",
}
MAX_NAME = 120
MAX_URL = 2000


def _clean(text, limit):
    if not isinstance(text, str):
        return ""
    return " ".join(text.split())[:limit]


def _ok_url(url):
    return (isinstance(url, str) and 0 < len(url) <= MAX_URL
            and url.startswith(("http://", "https://")) and not any(c.isspace() for c in url))


def parse_country(data):
    """Tu dict JSON cua mot quoc gia -> {code, name, stations}. Bo dai hong (khong ten / url sai)."""
    code = _clean(data.get("code"), 8) or "?"
    name = COUNTRY_VI.get(code) or _clean(data.get("country"), MAX_NAME) or code
    stations = []
    for s in data.get("stations") or []:
        if not isinstance(s, dict):
            continue
        url = s.get("url")
        title = _clean(s.get("name"), MAX_NAME)
        if not title or not _ok_url(url):
            continue
        stations.append({
            "id": url, "src": "radio", "url": url, "title": title,
            "artist": _clean(s.get("genre"), 60) or "Radio",
            "slogan": _clean(s.get("slogan"), 120),
        })
    return {"code": code, "name": name, "stations": stations}


def load_country(path):
    with open(path, encoding="utf-8") as f:
        return parse_country(json.load(f))


def countries(directory=STATIONS_DIR):
    """Tat ca quoc gia co it nhat 1 dai, sap xep theo ten hien thi."""
    out = []
    try:
        names = sorted(os.listdir(directory))
    except OSError:
        return out
    for fn in names:
        if not fn.endswith(".json"):
            continue
        try:
            c = load_country(os.path.join(directory, fn))
        except (OSError, ValueError):
            continue
        if c["stations"]:
            out.append(c)
    out.sort(key=lambda c: c["name"])
    return out
