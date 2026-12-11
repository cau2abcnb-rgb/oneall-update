# -*- coding: utf-8 -*-
"""native.py - lay feed "Danh cho ban" ca nhan hoa tu bricktok-resolver (core Native cua NXT Retro BrickTok).

launch.sh chay resolver (da dang nhap that qua WebKit) va dat TIKTOK_NATIVE_ENDPOINT = URL goc cua no.
Resolver tu bat phan hoi API do trang TikTok that ky san, nen o day KHONG tinh chu ky nao.
Moi loi -> tra [] de ui quay ve tikwm (khong bao gio lam hong app). Schema phan hoi chua duoc xac nhan
tren may that nen parse linh hoat va ghi 'native: schema ...' (chi ten khoa, khong gia tri) vao log.
"""
import os, sys, json, time, urllib.request, urllib.parse

TIMEOUT = 25
_fail = [0]
_probed = set()


def _log(msg):
    try:
        sys.stderr.write("native: %s\n" % msg); sys.stderr.flush()
    except Exception:
        pass


def endpoint():
    return (os.environ.get("TIKTOK_NATIVE_ENDPOINT") or "").strip().rstrip("/")


def available():
    return bool(endpoint()) and _fail[0] < 3          # 3 lan loi lien tiep -> tam bo, dung tikwm


def _get(path, params=None):
    url = endpoint() + path
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "TikTokLite", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return json.loads(r.read().decode("utf-8", "ignore"))


def _first(d, *keys, default=""):
    for k in keys:
        v = d.get(k) if isinstance(d, dict) else None
        if v not in (None, "", [], {}):
            return v
    return default


def _find_list(j):
    if isinstance(j, list):
        return j
    if isinstance(j, dict):
        for k in ("items", "videos", "item_list", "itemList", "list", "results", "data", "feed"):
            v = j.get(k)
            if isinstance(v, list):
                return v
            if isinstance(v, dict):
                r = _find_list(v)
                if r:
                    return r
    return []


def _abs(u):
    u = str(u or "")
    if u.startswith("//"):
        return "https:" + u
    if u.startswith("/"):
        return endpoint() + u
    return u


def _schema(j, items):
    """ghi cau truc (chi ten khoa) 1 lan de lan sau chinh parse cho khop"""
    key = "list" if isinstance(j, list) else ",".join(sorted(j)[:12]) if isinstance(j, dict) else type(j).__name__
    if key in _probed:
        return
    _probed.add(key)
    first = items[0] if items and isinstance(items[0], dict) else {}
    _log("schema top=%s n=%d item_keys=%s" % (key, len(items), ",".join(sorted(first)[:30])))


def norm(it):
    """item cua resolver -> dict nhu api.norm. None neu khong co link phat"""
    if not isinstance(it, dict):
        return None
    if it.get("images") or it.get("imagePost") or it.get("photo"):
        return None
    au = it.get("author") if isinstance(it.get("author"), dict) else {}
    play = _abs(_first(it, "play", "playUrl", "play_url", "videoUrl", "video_url", "url", "src", "stream"))
    vid = str(_first(it, "id", "video_id", "videoId", "aweme_id"))
    uid = str(_first(au, "unique_id", "uniqueId", "id") or _first(it, "authorUniqueId", "author_id", "uid", "user"))
    if not play and vid:
        play = endpoint() + "/video?" + urllib.parse.urlencode({"id": vid})
    if not play or not vid:
        return None
    st = it.get("stats") if isinstance(it.get("stats"), dict) else {}
    return {
        "id": vid, "title": str(_first(it, "title", "desc", "description")).strip(), "uid": uid,
        "nick": str(_first(au, "nickname", "name") or _first(it, "nickname", "author", "authorName") or uid)
        if not isinstance(_first(it, "author"), dict) else str(_first(au, "nickname", "name") or uid),
        "author_id": str(_first(au, "id", "uid")), "avatar": _abs(_first(au, "avatar", "avatarThumb")),
        "cover": _abs(_first(it, "cover", "poster", "thumbnail", "originCover", "dynamicCover")),
        "play": play, "hdplay": "", "music": str(_first(it, "music", "musicTitle")) if not isinstance(_first(it, "music"), dict)
        else str(_first(it["music"], "title")),
        "duration": int(_first(it, "duration", default=0) or 0),
        "likes": int(_first(st, "diggCount", "likes", default=_first(it, "likes", "digg_count", default=0)) or 0),
        "comments": int(_first(st, "commentCount", "comments", default=_first(it, "comments", "comment_count", default=0)) or 0),
        "shares": int(_first(st, "shareCount", "shares", default=_first(it, "shares", "share_count", default=0)) or 0),
        "views": int(_first(st, "playCount", "views", default=_first(it, "views", "play_count", default=0)) or 0),
        "region": "", "page_url": "https://www.tiktok.com/@%s/video/%s" % (uid or "u", vid),
    }


def feed(channel="foryou", refresh=False, want=12):
    """-> list video (co the rong). Khong bao gio nem loi."""
    if not available():
        return []
    try:
        j = _get("/feed", {"channel": channel, "lang": "vi", "refresh": 1 if refresh else 0})
        items = _find_list(j)
        _schema(j, items)
        out, seen = [], set()
        for it in items:
            v = norm(it)
            if v and v["id"] not in seen:
                seen.add(v["id"]); out.append(v)
            if len(out) >= want * 3:
                break
        _fail[0] = 0 if out else _fail[0] + 1
        _log("feed %s -> %d/%d video" % (channel, len(out), len(items)))
        return out
    except Exception as e:
        _fail[0] += 1
        _log("feed loi (%d): %r" % (_fail[0], e))
        return []
