# -*- coding: utf-8 -*-
"""api.py - TikTok data through the public TikWM API (feed, search, creator, comments).

TikWM allows ~1 request / second, so every call goes through a global throttle
and is retried when the API answers with its rate-limit message.
"""
import os, sys, re, json, time, ssl, random, threading, shutil, subprocess, urllib.request, urllib.parse, urllib.error

BASE = os.environ.get("TIKWM_BASE", "https://www.tikwm.com")
DEFAULT_BASES = ["https://www.tikwm.com", "https://tikwm.com"]
BASES = [BASE] + [b for b in DEFAULT_BASES if b != BASE]      # nguon chinh + nguon du phong, thu lan luot
UA = ("Mozilla/5.0 (Linux; Android 12; Pixel 6) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/120.0.0.0 Mobile Safari/537.36")
UA_DESKTOP = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
              "Chrome/124.0.0.0 Safari/537.36")
try:
    CTX = ssl._create_unverified_context()
except AttributeError:
    CTX = None

_lock = threading.Lock()
_last = [0.0]
LAST_ERROR = [""]
NOTICE = [""]          # thong bao tieng Viet cho nguoi dung (vd. dang dung video da luu), UI doc roi xoa
COOLDOWN = 600         # v2.0.8: gap trang chong bot thi nghi 10 phut, khong goi don dap
BLOCKED = {}           # (base, path) -> thoi diem duoc goi lai
MANUAL = [None]        # None = tu dong; hoac (method, profile) do nguoi dung chon bang "Tai lai bang cach khac"


def _data_dir():
    try:
        import store
        return store.DATA
    except Exception:
        return os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")


def load_mirrors(extra=None):
    """Nguon du phong: dia chi tu Cai dat / data/mirror.txt (moi dong 1 dia chi, vd. https://mirror.example.com)."""
    global BASES, BASE
    out = []
    lst = list(extra or [])
    try:
        with open(os.path.join(_data_dir(), "mirror.txt"), encoding="utf-8") as f:
            lst += [ln.strip() for ln in f]
    except Exception:
        pass
    for u in lst:
        u = (u or "").strip().rstrip("/")
        if u.startswith("http") and u not in out:
            out.append(u)
    base0 = os.environ.get("TIKWM_BASE", "https://www.tikwm.com")
    BASES = out + [b for b in [base0] + DEFAULT_BASES if b not in out]
    BASES = list(dict.fromkeys(BASES))
    BASE = BASES[0]
    return BASES


def explain(err=None):
    """ma loi ky thuat -> cau tieng Viet de hien tren man hinh"""
    e = (LAST_ERROR[0] if err is None else err) or ""
    el = e.lower()
    if e.startswith("offline"):
        return "Đang dùng video đã lưu"
    if "403" in e:
        return "Bị chặn (403) - tikwm từ chối truy cập"
    if "429" in e or "limit" in el or "second" in el:
        return "Gọi quá nhanh (429) - chờ vài giây"
    if e.startswith("HTTP 5"):
        return "Máy chủ tikwm đang lỗi (%s)" % e[5:]
    if e.startswith("HTTP"):
        return "Lỗi máy chủ (%s)" % e[5:]
    if "bad json" in el:
        return "Phản hồi lạ (có thể bị Cloudflare chặn)"
    if "timed out" in el or "timeout" in el:
        return "Quá thời gian chờ - mạng chậm"
    if "name or service" in el or "resolution" in el or "gaierror" in el or "unreachable" in el or "refused" in el:
        return "Không có mạng - kiểm tra WiFi"
    return e[:60] if e else "lỗi mạng"


def wait_minutes(path):
    """so phut con phai nghi neu MOI nguon cua chuc nang nay dang bi chan; 0 = khong bi chan"""
    now = time.time()
    left = [BLOCKED.get((b, path), 0) - now for b in BASES]
    if not left or min(left) <= 0:
        return 0
    return int(min(left) // 60) + 1


def block_message(path):
    m = wait_minutes(path)
    return "Nguồn đang chặn, thử lại sau %d phút" % m if m else ""


def take_notice():
    n = NOTICE[0]
    NOTICE[0] = ""
    return n


METHODS = [None, ("POST", "xhr"), ("POST", "plain"), ("GET", "plain"), ("GET", "xhr"), ("POST", "curl"), ("GET", "curl")]


def method_label(m=None):
    m = MANUAL[0] if m is None else m
    return "Tự động" if not m else "%s · %s" % (m[0], {"xhr": "kiểu web", "plain": "trình duyệt", "curl": "curl"}[m[1]])


def cycle_method():
    """Tu dong -> POST/web -> POST/trinh duyet -> GET/trinh duyet -> GET/web -> POST/curl -> GET/curl -> Tu dong"""
    i = METHODS.index(MANUAL[0]) if MANUAL[0] in METHODS else 0
    MANUAL[0] = METHODS[(i + 1) % len(METHODS)]
    _good.clear()
    BLOCKED.clear()                                      # nguoi dung tu bam thu lai
    return method_label()


def _log(msg):
    """goes to stderr -> launch.sh appends it to tiktok.log (copied to /mnt/SDCARD/tiktok_debug.log)"""
    try:
        sys.stderr.write("api: %s\n" % msg); sys.stderr.flush()
    except Exception:
        pass


def _headers(profile, post, base=None):
    base = base or BASE
    """profile 'xhr' = what the tikwm web page sends (mobile UA + XHR headers); 'plain' = bare desktop browser.
    Some WAF rules answer 403 to one combination and 200 to the other, so call() tries both."""
    if profile == "xhr":
        h = {"User-Agent": UA, "Accept": "application/json, text/plain, */*",
             "Accept-Language": "vi-VN,vi;q=0.9,en;q=0.5", "Referer": base + "/", "Origin": base,
             "X-Requested-With": "XMLHttpRequest"}
    else:
        h = {"User-Agent": UA_DESKTOP, "Accept": "*/*", "Accept-Language": "en-US,en;q=0.9",
             "Referer": base + "/"}
    if post:
        h["Content-Type"] = "application/x-www-form-urlencoded; charset=UTF-8"
    return h


def _http(url, data=None, timeout=30, profile="xhr", base=None):
    body = urllib.parse.urlencode(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, headers=_headers(profile, data is not None, base))
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
            return r.read().decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        try:
            e.body = e.read(300).decode("utf-8", "ignore")      # keep the reason (Cloudflare / WAF text) for the log
        except Exception:
            e.body = ""
        raise


def _curl(url, data=None, timeout=30, base=None):
    base = base or BASE
    """Last resort: the device's own curl has a different TLS fingerprint than Python/OpenSSL 1.1,
    which is often enough to get past a 403 that only hits urllib."""
    exe = shutil.which("curl")
    if not exe:
        raise OSError("no curl")
    cmd = [exe, "-sS", "-k", "-L", "--max-time", str(timeout), "--connect-timeout", "15", "-A", UA_DESKTOP,
           "-H", "Referer: " + base + "/", "-H", "Accept: application/json, text/plain, */*", "-w", "\n%{http_code}"]
    if data is not None:
        cmd += ["--data", urllib.parse.urlencode(data)]
    cmd.append(url)
    out = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout + 5)
    txt = out.stdout.decode("utf-8", "ignore")
    body, _, code = txt.rpartition("\n")
    if code.strip() != "200":
        e = urllib.error.HTTPError(url, int(code) if code.strip().isdigit() else 0, "curl", {}, None)
        e.body = body[:300] or out.stderr.decode("utf-8", "ignore")[:200]
        raise e
    return body


# (method, profile) combinations, in the order they are tried; the one that worked last time goes first
_COMBOS = [("POST", "xhr"), ("POST", "plain"), ("GET", "plain"), ("GET", "xhr"), ("POST", "curl"), ("GET", "curl")]
_good = {}


def _order(path, base):
    if MANUAL[0]:
        return [MANUAL[0]]                               # nguoi dung chon cach goi: chi thu dung cach nay
    combos = list(_COMBOS)
    if path != "feed/search":
        combos.sort(key=lambda c: c[0] != "GET")        # other paths keep GET first (stable sort)
    g = _good.get((base, path))
    if g in combos:
        combos.remove(g); combos.insert(0, g)
    return combos


def _fetch_base(base, path, params, attempt):
    """try every (method, profile) on one base -> (text or None, hard_block)"""
    url = base + "/api/" + path
    blocked = 0
    for combo in _order(path, base):
        method, prof = combo
        if prof == "curl" and blocked == 0 and not MANUAL[0]:
            continue                                     # curl only when the normal ways were refused
        t0 = time.time()
        try:
            if prof == "curl":
                txt = _curl(url + "?" + urllib.parse.urlencode(params) if method == "GET" else url,
                            None if method == "GET" else params, base=base)
            elif method == "GET":
                txt = _http(url + "?" + urllib.parse.urlencode(params), profile=prof, base=base)
            else:
                txt = _http(url, data=params, profile=prof, base=base)
            if txt:
                _good[(base, path)] = combo
                return txt, False
        except urllib.error.HTTPError as e:
            blocked += 1
            LAST_ERROR[0] = "HTTP %s" % e.code
            if "Just a moment" in (getattr(e, "body", "") or ""):
                BLOCKED[(base, path)] = time.time() + COOLDOWN
                _log("%s/api/%s -> trang chong bot (HTTP %s), nghi %ds" % (base, path, e.code, COOLDOWN))
                return None, True
            _log("%s/%s %s/api/%s -> HTTP %s (try %d, %.1fs) %r" % (method, prof, base, path, e.code, attempt + 1,
                                                                   time.time() - t0, (getattr(e, "body", "") or "")[:100]))
        except Exception as e:
            if prof == "curl" and isinstance(e, OSError) and "no curl" in str(e):
                continue
            LAST_ERROR[0] = ("%s: %s" % (type(e).__name__, e))[:80]
            _log("%s/%s %s/api/%s -> %s: %s (try %d, %.1fs)" % (method, prof, base, path, type(e).__name__, e,
                                                               attempt + 1, time.time() - t0))
            if not isinstance(e, subprocess.SubprocessError):
                return None, False                       # timeout / DNS / offline: other combos will not help
        time.sleep(0.4)                                  # stay under the 1 req/s limit between combos
    return None, blocked > 0


def _fetch(path, params, attempt):
    """thu lan luot tung nguon (chinh -> du phong); nguon nao tra ve duoc thi nho lam nguon chinh"""
    global BASE
    hard = False
    for base in list(BASES):
        if time.time() < BLOCKED.get((base, path), 0):
            LAST_ERROR[0] = "HTTP 403"
            hard = True
            continue
        txt, blk = _fetch_base(base, path, params, attempt)
        if txt:
            if base != BASES[0]:
                _log("nguon %s tra loi duoc -> dung lam nguon chinh" % base)
                BASES.remove(base); BASES.insert(0, base)
            BASE = BASES[0]
            return txt
        hard = hard or blk
        if not blk:
            break                                        # loi mang (khong phai bi chan): doi nguon khong giup
        if len(BASES) > 1:
            _log("%s bi chan -> thu nguon du phong" % base)
    return None


def net_up():
    """Co tuyen mac dinh ra mang chua (doc /proc/net/route)."""
    try:
        with open("/proc/net/route") as f:
            for line in f.readlines()[1:]:
                p = line.split()
                if len(p) > 1 and p[1] == "00000000":
                    return True
    except Exception:
        pass
    return False


def wait_net(timeout=45):
    """Cho mang (WiFi bat o nen) toi da timeout giay. Tra True neu co mang."""
    end = time.time() + timeout
    while time.time() < end:
        if net_up():
            return True
        time.sleep(0.5)
    return net_up()


def call(path, params, tries=3):
    """-> data (dict/list) or None.  Throttled; tries POST/GET with two header profiles (and curl) on 403."""
    for attempt in range(tries):
        with _lock:
            wait = 1.15 - (time.time() - _last[0])
            if wait > 0:
                time.sleep(wait)
            txt = _fetch(path, params, attempt)
            _last[0] = time.time()
        if not txt:
            if LAST_ERROR[0].startswith("HTTP 403") and attempt >= 1:
                break                                      # hard block: more retries only make the user wait
            time.sleep(1.5 * (attempt + 1)); continue      # back off: 1.5s, 3s, 4.5s...
        try:
            res = json.loads(txt)
        except Exception:
            LAST_ERROR[0] = "bad json (chan/Cloudflare?)"
            _log("/api/%s -> not JSON: %r" % (path, txt[:80]))
            time.sleep(1.5 * (attempt + 1)); continue
        if res.get("code") == 0:
            LAST_ERROR[0] = ""
            return res.get("data")
        msg = str(res.get("msg", ""))
        LAST_ERROR[0] = msg[:80]
        _log("/api/%s -> code=%s msg=%s" % (path, res.get("code"), msg[:100]))
        if "limit" in msg.lower() or "second" in msg.lower():
            time.sleep(1.3 + attempt); continue
        return None
    return None


# ------------------------------------------------------------------ offline cache of the last good feed
CACHE_MAX = [40]          # so video luu de xem lai khi mat mang (Cai dat > Du lieu), 40/100/200


def _cache_save(region, vids):
    try:
        import store
        old = store.load("feed_cache.json", {})
        cur = old.get(region) or []
        ids = {v["id"] for v in vids}
        merged = vids + [v for v in cur if v.get("id") not in ids]
        old[region] = merged[:CACHE_MAX[0]]
        old[region + "_ts"] = time.time()          # de biet cache con tuoi khong (URL video co han)
        store.save("feed_cache.json", old)
    except Exception as e:
        _log("cache save failed: %r" % (e,))


CACHE_FRESH_SECS = 2 * 3600   # URL video cua TikTok co han: qua 2 gio thi khong dung cache de phat


def cached_fresh(region, want=12):
    """Video da luu gan day (con tuoi) de hien ngay khi mo, truoc khi tai feed moi. [] neu cu/khong co."""
    try:
        import store
        db = store.load("feed_cache.json", {}) or {}
        if time.time() - float(db.get(region + "_ts") or 0) > CACHE_FRESH_SECS:
            return []
        cur = list(db.get(region) or [])
    except Exception:
        return []
    random.shuffle(cur)
    return cur[:want]


def _cache_load(region, seen, want):
    try:
        import store
        cur = list((store.load("feed_cache.json", {}) or {}).get(region) or [])
    except Exception:
        return []
    random.shuffle(cur)
    fresh = [v for v in cur if v.get("id") not in (seen or ())]
    return (fresh or cur)[:want]


# ------------------------------------------------------------------ normalise
def _abs(u):
    if not u:
        return ""
    return BASE + u if u.startswith("/") else u


def _text(x):
    """chuoi tu truong tikwm: co luc la object/so thay vi chuoi"""
    if isinstance(x, dict):
        x = x.get("text") or x.get("title") or x.get("desc") or ""
    return x.strip() if isinstance(x, str) else ""


def norm(it):
    """raw tikwm item -> compact dict used by the UI. None if it is not a playable video."""
    if not isinstance(it, dict):
        return None
    if it.get("images"):          # photo slideshow
        return None
    play = _abs(it.get("play") or it.get("wmplay"))
    if not play:
        return None
    a = it.get("author")
    a = a if isinstance(a, dict) else {}
    m = it.get("music_info")
    m = m if isinstance(m, dict) else {}
    vid = str(it.get("video_id") or it.get("id") or "")
    uid = a.get("unique_id") or a.get("uniqueId") or ""
    title = _text(it.get("title"))
    return {
        "id": vid, "title": title, "uid": uid, "nick": _text(a.get("nickname")) or uid,
        "author_id": str(a.get("id") or ""), "avatar": _abs(a.get("avatar")),
        "cover": _abs(it.get("cover") or it.get("origin_cover")),
        "play": play, "hdplay": _abs(it.get("hdplay")),
        "music": _text(m.get("title")) + ((" - " + _text(m.get("author"))) if _text(m.get("author")) else ""),
        "duration": it.get("duration") or 0,
        "likes": it.get("digg_count") or 0, "comments": it.get("comment_count") or 0,
        "shares": it.get("share_count") or 0, "views": it.get("play_count") or 0,
        "region": it.get("region") or "",
        "page_url": "https://www.tiktok.com/@%s/video/%s" % (uid or "u", vid),
    }


def _list(data):
    if isinstance(data, dict):
        data = data.get("videos") or data.get("list") or []
    out = []
    for it in data or []:
        v = norm(it)
        if v and v["id"]:
            out.append(v)
    return out


# ------------------------------------------------------------------ vietnamese filter
_VI = re.compile(r'[àáảãạâầấẩẫậăằắẳẵặèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]', re.I)
_VIW = set("nhac che hay viet nam vn xuhuong hai cuoi tinh hat khuc nguoi gia dinh ban toi tao minh chuc mung "
           "sinh tet dam huong dan cach lam an uong mon ngon khoe dep gai trai xinh thuong con bo me anh em "
           "di ve cho den mot".split())


def is_vi(v):
    if (v.get("region") or "").upper() == "VN":
        return True
    t = v.get("title") or ""
    if _VI.search(t):
        return True
    ws = re.findall(r"\w+", t.lower())
    return sum(1 for w in ws if w in _VIW) >= 2


# ------------------------------------------------------------------ feeds
def trending(region="vietnam", count=20, want=12, tries=4, seen=None):
    """Random trending batch. Several calls are merged until `want` videos (VN filter applied)."""
    reg = "VN" if region == "vietnam" else "US"
    got, ids = [], set(seen or ())
    raw_all = []
    for _ in range(tries):
        vids = _list(call("feed/list", {"region": reg, "count": count}))
        raw_all += vids
        for v in vids:
            if v["id"] in ids:
                continue
            if region == "vietnam" and not is_vi(v):
                continue
            ids.add(v["id"]); got.append(v)
        if len(got) >= want:
            break
    if not got and raw_all:
        got = [v for v in raw_all if v["id"] not in (seen or ())][:want]
    if got:
        _cache_save(reg, got)
    else:
        got = _cache_load(reg, seen, want)
        if got:
            _log("tikwm unreachable -> using %d cached videos" % len(got))
            why = explain()
            LAST_ERROR[0] = "offline: dung video da luu"
            NOTICE[0] = "%s - đang dùng video đã lưu" % why
    return got


def _norm_txt(t):
    """lower-case, no accents -> loose keyword match"""
    import unicodedata
    t = unicodedata.normalize("NFD", (t or "").lower().replace("đ", "d"))
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def _local_search(kw, want=12):
    """Offline fallback when tikwm refuses search: match the keyword against the saved feed cache."""
    try:
        import store
        pool = []
        for lst in (store.load("feed_cache.json", {}) or {}).values():
            pool += lst or []
    except Exception:
        return []
    words = [w for w in re.findall(r"\w+", _norm_txt(kw)) if len(w) > 1]
    if not words:
        return []
    out, seen = [], set()
    for v in pool:
        if v.get("id") in seen:
            continue
        hay = _norm_txt("%s %s %s" % (v.get("title"), v.get("nick"), v.get("uid")))
        if all(w in hay for w in words):
            seen.add(v.get("id")); out.append(v)
    random.shuffle(out)
    return out[:want]


def search(keyword, cursor=0, count=12, region="all"):
    """-> (videos, next_cursor, has_more)"""
    LAST_ERROR[0] = ""
    kw = keyword.strip()
    if region == "vietnam" and not re.search(r"\b(vn|vietnam|việt nam)\b", kw, re.I):
        kw2 = kw + " Việt Nam"
    else:
        kw2 = kw

    def q(k):
        return call("feed/search", {"keywords": k, "count": count, "cursor": cursor, "web": 1, "hd": 1})
    data = q(kw2)
    if data is None and kw2 != kw and not LAST_ERROR[0].startswith("HTTP 403"):
        data = q(kw)
    vids = _list(data)
    nxt = (data or {}).get("cursor", 0) if isinstance(data, dict) else 0
    more = bool((data or {}).get("hasMore")) if isinstance(data, dict) else False
    if not vids and data is None and cursor == 0:
        vids = _local_search(kw, count)
        if vids:
            _log("search %r refused by tikwm (%s) -> %d videos from local cache" % (kw, LAST_ERROR[0], len(vids)))
            why = explain()
            LAST_ERROR[0] = "offline: ket qua tu video da luu"
            why = block_message("feed/search") or why
            NOTICE[0] = "%s - tìm trong video đã lưu" % why
        more = False
    elif vids:
        _cache_save("search", vids)                  # ket qua tim kiem cung duoc luu de tim lai khi bi chan
    return vids, nxt, more


def user_posts(uid, cursor=0, count=12):
    uid = uid.lstrip("@")
    data = call("user/posts", {"unique_id": "@" + uid, "count": count, "cursor": cursor, "web": 1, "hd": 1})
    vids = _list(data)
    nxt = (data or {}).get("cursor", 0) if isinstance(data, dict) else 0
    more = bool((data or {}).get("hasMore")) if isinstance(data, dict) else False
    return vids, nxt, more


def user_info(uid):
    data = call("user/info", {"unique_id": "@" + uid.lstrip("@")})
    if not isinstance(data, dict):
        return None
    u, s = data.get("user") or {}, data.get("stats") or {}
    return {"uid": u.get("uniqueId") or uid, "nick": u.get("nickname") or uid,
            "bio": u.get("signature") or "", "verified": bool(u.get("verified")),
            "followers": s.get("followerCount", 0), "following": s.get("followingCount", 0),
            "likes": s.get("heartCount", s.get("heart", 0)), "videos": s.get("videoCount", 0)}


def resolve(v):
    """Fresh playable links for a stored video (links of saved videos may expire)."""
    data = call("", {"url": v.get("page_url") or ("https://www.tiktok.com/@%s/video/%s" % (v.get("uid") or "u", v["id"])), "hd": 1})
    if isinstance(data, dict):
        n = norm(data)
        if n:
            return n
    return v


def comments(v, cursor=0, count=20):
    """-> (list of {user, text, likes, replies}, next_cursor, has_more)"""
    data = None
    for params in ({"url": v.get("page_url") or v["id"], "count": count, "cursor": cursor},
                   {"url": str(v["id"]), "count": count, "cursor": cursor},
                   {"id": str(v["id"]), "count": count, "cursor": cursor}):
        data = call("comment/list", params, tries=2)
        if data:
            break
    items = []
    if isinstance(data, dict):
        items = data.get("comments") or data.get("list") or []
    elif isinstance(data, list):
        items = data
    out = []
    for c in items:
        u = c.get("user") or {}
        out.append({"user": u.get("nickname") or u.get("unique_id") or "Ẩn danh",
                    "text": (c.get("text") or "").strip(), "likes": c.get("digg_count") or 0,
                    "replies": c.get("reply_total") or 0})
    nxt = data.get("cursor", 0) if isinstance(data, dict) else 0
    more = bool(data.get("hasMore")) if isinstance(data, dict) else False
    return out, nxt, more


# ------------------------------------------------------------------ download
def download(url, dest, progress=None, referer=None):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": referer or BASE + "/", "Accept": "*/*"})
    part = dest + ".part"
    with urllib.request.urlopen(req, timeout=20, context=CTX) as r, open(part, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        got = 0
        while True:
            c = r.read(65536)
            if not c:
                break
            f.write(c); got += len(c)
            if progress and total:
                progress(got / total)
    if os.path.getsize(part) < 1024:
        os.remove(part); raise IOError("file rong")
    os.replace(part, dest)
    return dest
