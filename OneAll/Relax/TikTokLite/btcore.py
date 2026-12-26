# -*- coding: utf-8 -*-
"""btcore.py - (One All v2.0.0) dung resolver cua TikTok Brick (cung phien dang nhap QR) de lay VIDEO CUA NICK DANG NHAP.

Resolver (TikTok_Cau2abc/bricktok-resolver) chay nhu may chu HTTP cuc bo; giao dien TikTok Brick goi
  GET <endpoint>/feed?channel=<ten_kenh>&lang=vi   -> {"items":[{id,title,author,author_name,cover,thumb,duration,views,...}],...}
  GET <endpoint>/video/<id>                         -> luong mp4
TikTok Lite goi y het nhu vay, giu nguyen phien dang nhap. Moi buoc ghi vao data/bricktok/btcore_debug.log
(kem 3000 ky tu dau cua phan hoi) de neu resolver tra dinh dang khac thi chinh lai dung cho.
"""
import os, json, time, subprocess, atexit, threading, signal, urllib.request, urllib.parse, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
PAK = os.path.join(HERE, "TikTok_Cau2abc")
DATA = os.path.join(HERE, "data", "bricktok")

_proc = None
_ep = None
_lock = threading.Lock()


def configure(pak=None, data=None):
    global PAK, DATA
    if pak: PAK = pak
    if data: DATA = data


def _p(name):
    return os.path.join(DATA, name)


def dbg(msg):
    try:
        os.makedirs(DATA, exist_ok=True)
        f = _p("btcore_debug.log")
        if os.path.exists(f) and os.path.getsize(f) > 200000:
            os.replace(f, f + ".old")
        with open(f, "a", encoding="utf-8") as fh:
            fh.write("%s %s\n" % (time.strftime("%m-%d %H:%M:%S"), msg))
    except Exception:
        pass


def logged_in():
    try:
        return os.path.getsize(os.path.join(DATA, "native-core", "session.json")) > 2
    except OSError:
        return False


def clean_nick(t):
    t = (t or "").strip().lstrip("@").strip().lower()
    t = t.split("?")[0].rstrip("/")
    if "tiktok.com/@" in t:
        t = t.split("tiktok.com/@", 1)[1].split("/")[0]
    ok = t and len(t) <= 32 and all(c.isalnum() or c in "._" for c in t)
    return t if ok else ""


def _kill_stale():
    try:
        pid = int(open(_p("btcore.pid")).read().strip())
        os.kill(pid, signal.SIGTERM)
    except Exception:
        pass
    try:
        os.remove(_p("btcore.pid"))
    except OSError:
        pass


def stop():
    """tat resolver cua TikTok Lite (bat buoc truoc khi mo giao dien BrickTok: resolver chi cho 1 phien)."""
    global _proc, _ep
    with _lock:
        if _proc is not None:
            try:
                _proc.terminate()
                try: _proc.wait(timeout=3)
                except Exception: _proc.kill()
            except Exception:
                pass
        _proc = None
        _ep = None
    _kill_stale()


def _ca():
    for c in ("/mnt/SDCARD/.system/shared/ssl/ca-certificates.crt", os.path.join(PAK, "cacert.pem"),
              "/etc/ssl/certs/ca-certificates.crt"):
        if os.path.isfile(c):
            return c
    return ""


def start(timeout=12.0):
    """bat resolver (neu chua chay) -> tra endpoint dang http://127.0.0.1:PORT, hoac nem loi co nghia."""
    global _proc, _ep
    with _lock:
        if _proc is not None and _proc.poll() is None and _ep:
            return _ep
        exe = os.path.join(PAK, "bricktok-resolver")
        if not os.path.isfile(exe):
            raise RuntimeError("thiếu bricktok-resolver trong TikTok_Cau2abc")
        if not logged_in():
            raise RuntimeError("chưa đăng nhập TikTok (Menu > Tài khoản TikTok)")
        _kill_stale()
        os.makedirs(os.path.join(DATA, "web-session"), exist_ok=True)
        try: os.chmod(exe, 0o755)
        except OSError: pass
        ep_file = _p("btcore.endpoint")
        try: os.remove(ep_file)
        except OSError: pass
        env = dict(os.environ)
        env.update({"BT_APP_DIR": PAK, "BT_DATA": DATA, "BT_WEB_SESSION_DIR": os.path.join(DATA, "web-session"),
                    "BT_RES": os.path.join(PAK, "res"), "BT_WEB_MANAGED": "1", "BT_AUTH_FAILED": "0", "BT_ROM": "stock",
                    "GOMAXPROCS": "2", "GOMEMLIMIT": "64MiB", "GOGC": "80"})
        ca = _ca()
        if ca: env["SSL_CERT_FILE"] = ca
        logf = open(_p("btcore.log"), "ab")
        _proc = subprocess.Popen([exe, "--endpoint-file", ep_file, "--cache-dir", os.path.join(DATA, "tiktok-cache")],
                                 cwd=PAK, env=env, stdout=logf, stderr=subprocess.STDOUT)
        try:
            with open(_p("btcore.pid"), "w") as f: f.write(str(_proc.pid))
        except OSError:
            pass
        t0 = time.time()
        while time.time() - t0 < timeout:
            if _proc.poll() is not None:
                dbg("resolver thoat som rc=%s" % _proc.returncode)
                _proc = None
                raise RuntimeError("bộ lấy dữ liệu TikTok không chạy được (xem data/bricktok/btcore.log)")
            try:
                ep = open(ep_file).read().strip()
            except OSError:
                ep = ""
            if ep:
                _ep = ep.rstrip("/")
                if not _ep.startswith("http"): _ep = "http://" + _ep
                dbg("resolver ok pid=%s endpoint=%s" % (_proc.pid, _ep))
                atexit.register(stop)
                return _ep
            time.sleep(0.04)
        stop()
        raise RuntimeError("bộ lấy dữ liệu TikTok khởi động quá lâu")


def prewarm():
    """v2.0.1: bat resolver o luong nen (neu da dang nhap) de luc bam 'Video cua toi' khong phai cho khoi dong."""
    if not logged_in():
        return
    def _w():
        try: start()
        except Exception as e: dbg("prewarm loi: %r" % (e,))
    threading.Thread(target=_w, daemon=True).start()


def _get(url, timeout=60, rng=None):
    req = urllib.request.Request(url)
    if rng: req.add_header("Range", rng)
    return urllib.request.urlopen(req, timeout=timeout)


def _find_items(o, depth=0):
    """tim danh sach dict co 'id' dau tien trong JSON (chiu duoc viec resolver boc them lop)."""
    if depth > 4:
        return None
    if isinstance(o, list):
        if o and all(isinstance(x, dict) for x in o) and any("id" in x or "video_id" in x for x in o):
            return o
        for x in o:
            r = _find_items(x, depth + 1)
            if r: return r
    elif isinstance(o, dict):
        for k in ("items", "videos", "list", "itemList", "payload", "data", "results"):
            if k in o:
                r = _find_items(o[k], depth + 1)
                if r: return r
        for v in o.values():
            if isinstance(v, (list, dict)):
                r = _find_items(v, depth + 1)
                if r: return r
    return None


def _abs(ep, u):
    if not u or not isinstance(u, str): return ""
    return ep + u if u.startswith("/") else u


def _dur(x):
    try:
        x = float(x)
    except (TypeError, ValueError):
        return 0
    return x / 1000.0 if x > 6000 else x


def norm(it, ep, nick):
    vid = str(it.get("id") or it.get("video_id") or "")
    if not vid:
        return None
    if it.get("photos") or (it.get("media_kind") in ("photo", "image")):
        return None
    uid = it.get("author") if isinstance(it.get("author"), str) else ""
    uid = uid or nick
    title = it.get("title") or ""
    if isinstance(title, dict): title = title.get("text") or ""
    return {
        "id": vid, "title": str(title), "uid": uid, "nick": str(it.get("author_name") or uid), "author_id": "",
        "avatar": _abs(ep, it.get("avatar")), "cover": _abs(ep, it.get("cover") or it.get("thumb")),
        "play": "", "hdplay": "", "bt_play": "%s/video/%s" % (ep, urllib.parse.quote(vid, safe="")),
        "music": str((it.get("sound") or "") if not isinstance(it.get("sound"), dict) else it["sound"].get("title", "")),
        "duration": _dur(it.get("duration")), "likes": 0, "comments": 0, "shares": 0,
        "views": it.get("views") or 0, "region": it.get("region") or "",
        "page_url": "https://www.tiktok.com/@%s/video/%s" % (uid or "u", vid),
    }


def channel_feed(nick):
    """-> list video (dang dict cua UI) cua kenh @nick, bang phien dang nhap. Nem RuntimeError co thong bao tieng Viet."""
    nick = clean_nick(nick)
    if not nick:
        raise RuntimeError("tên kênh không hợp lệ (chỉ chữ, số, _ và .)")
    ep = start()
    url = "%s/feed?channel=%s&lang=vi" % (ep, urllib.parse.quote(nick))
    dbg("GET %s" % url)
    try:
        raw = _get(url, 60).read()
    except urllib.error.HTTPError as e:
        body = e.read()[:600].decode("utf-8", "replace")
        dbg("feed HTTP %s: %s" % (e.code, body))
        raise RuntimeError("TikTok trả lỗi %s cho kênh @%s" % (e.code, nick))
    except Exception as e:
        dbg("feed loi: %r" % (e,))
        raise RuntimeError("không lấy được video của @%s (%s)" % (nick, type(e).__name__))
    dbg("feed %d byte: %s" % (len(raw), raw[:3000].decode("utf-8", "replace")))
    try:
        data = json.loads(raw.decode("utf-8", "replace"))
    except ValueError:
        raise RuntimeError("resolver trả dữ liệu lạ (xem btcore_debug.log)")
    items = _find_items(data) or []
    out = [v for v in (norm(i, ep, nick) for i in items if isinstance(i, dict)) if v]
    dbg("feed -> %d video (tu %d muc)" % (len(out), len(items)))
    if not out:
        msg = ""
        if isinstance(data, dict):
            msg = str(data.get("error") or data.get("message") or "")[:120]
        raise RuntimeError(msg or "kênh @%s chưa có video công khai" % nick)
    return out


def probe(video):
    """kiem tra link phat cua video dau tien co tra du lieu khong (ghi log chan doan)."""
    try:
        r = _get(video["bt_play"], 20, "bytes=0-1")
        dbg("probe %s -> HTTP %s %s" % (video["bt_play"], r.status, r.headers.get("Content-Type")))
        return True
    except Exception as e:
        dbg("probe %s -> loi %r" % (video["bt_play"], e))
        return False


COLL_NAMES = {"following": "Đang theo dõi", "friends": "Bạn bè"}


def collection_feed(kind, refresh=0, wait=45.0):
    """(One All v2.0.7b) Danh sach video 'Dang theo doi' / 'Ban be' CUA TAI KHOAN dang nhap, giong giao dien goc TikTok Brick:
      GET <endpoint>/feed?collection=<following|friends>&refresh=<n>
    Resolver thu thap o nen: chua xong thi tra rong kem retry_next / retry_after_ms -> hoi lai bang &cache_only=1 (giong bricktok.elf).
    Tra (danh_sach_video, thong_bao). Nem RuntimeError co thong bao tieng Viet. Moi buoc ghi btcore_debug.log."""
    if kind not in COLL_NAMES:
        raise RuntimeError("loại danh sách không hợp lệ")
    name = COLL_NAMES[kind]
    ep = start()
    base = "%s/feed?collection=%s&refresh=%d" % (ep, kind, int(refresh))
    t_end = time.time() + wait
    url, note, polls = base, "", 0
    while True:
        dbg("GET %s" % url)
        try:
            raw = _get(url, 60).read()
        except urllib.error.HTTPError as e:
            body = e.read()[:600].decode("utf-8", "replace")
            dbg("collection HTTP %s: %s" % (e.code, body))
            if "not_exposed" in body or "refus" in body.lower():
                raise RuntimeError("TikTok chưa cung cấp mục %s cho phiên web của bạn" % name)
            raise RuntimeError("TikTok trả lỗi %s cho mục %s" % (e.code, name))
        except Exception as e:
            dbg("collection loi: %r" % (e,))
            raise RuntimeError("không lấy được mục %s (%s)" % (name, type(e).__name__))
        dbg("collection %d byte: %s" % (len(raw), raw[:3000].decode("utf-8", "replace")))
        try:
            data = json.loads(raw.decode("utf-8", "replace"))
        except ValueError:
            raise RuntimeError("resolver trả dữ liệu lạ (xem btcore_debug.log)")
        items = _find_items(data) or []
        out = [v for v in (norm(i, ep, "") for i in items if isinstance(i, dict)) if v]
        if isinstance(data, dict):
            note = str(data.get("notice") or data.get("message") or data.get("error") or note or "")[:160]
        if out:
            dbg("collection %s -> %d video" % (kind, len(out)))
            return out, note
        retry = isinstance(data, dict) and (data.get("retry_next") or data.get("retry_after_ms"))
        if retry and time.time() < t_end:
            try: ms = float(data.get("retry_after_ms") or 800)
            except (TypeError, ValueError): ms = 800
            time.sleep(min(max(ms, 300.0), 3000.0) / 1000.0)
            polls += 1
            url = base + "&cache_only=1"
            continue
        low = note.lower()
        if "not_exposed" in low or "friends_not" in low:
            raise RuntimeError("TikTok chưa cung cấp mục %s cho phiên web của bạn" % name)
        raise RuntimeError(note or ("mục %s đang trống" % name if not retry else "mục %s tải quá lâu, thử lại sau" % name))


def cancel_collection():
    """huy viec thu thap dang chay (giong bricktok.elf goi /collection/cancel khi thoat man hinh)."""
    try:
        if _ep:
            _get(_ep + "/collection/cancel", 5).read()
    except Exception:
        pass
