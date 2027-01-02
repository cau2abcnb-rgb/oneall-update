# -*- coding: utf-8 -*-
"""Giai tri - xem kenh TV va phim tren One All (Trimui Brick / Brick Pro).

mpv phat video, giao dien duoc ve bang Python (gfx.py cua chinh Giai tri) roi day vao mpv qua overlay-add.
Nguon: danh sach kenh cong khai (iptv-org), phim mien phi hop phap (Internet Archive) va danh sach M3U cua ban.
"""
import os, sys, re, io, json, time, queue, select, socket, hashlib, threading, unicodedata, urllib.request, urllib.parse, ssl, collections
import math                     # noqa: E402  (intro)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import widget_status          # noqa: E402  (trang thai widget Dashboard)

HERE = os.path.dirname(os.path.abspath(__file__))
# Logo mo dau cua Giai tri: cung kieu chay nhu intro TikTok (tach mau, thanh equaliser, thanh tien trinh)
INTRO_SECS = 5.0
INTRO_SUB = "By Cau2abc - Trimui Brick Pro"
INTRO_LOGO = os.path.join(HERE, "icon.png")
INTRO_TITLE = "Giải trí"
INTRO_ACC = (254, 44, 85)     # hong
INTRO_ACC2 = (37, 244, 238)   # xanh ngoc
# v1.4.6: Giai tri tu chua du thu (gfx, pad, mpvipc, font, pygame), KHONG dung chung voi TikTokLite
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import gfx                      # noqa: E402
from pad import Pad             # noqa: E402
from mpvipc import Mpv          # noqa: E402

import lang                     # noqa: E402
import telex                    # noqa: E402  (v1.8.5: Telex cho ban phim tim phim)
from lang import T, L           # noqa: E402
import archsearch               # noqa: E402
import ytapi                    # noqa: E402
import kiemhiep
import kh_cache                 # noqa: E402
import ytplay                   # noqa: E402

TITLE = "Giải trí"
PORT = int(os.environ.get("GIAITRI_PORT", "8809"))
DATA = os.path.join(HERE, "data")
CACHE = os.path.join(DATA, "cache")
LOGF = os.environ.get("GIAITRI_LOG", os.path.join(HERE, "giaitri.log"))
UA = "Mozilla/5.0 (Linux; Android 12; Pixel 6) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"
try:
    CTX = ssl._create_unverified_context()
except AttributeError:
    CTX = None
EXT_USER = "/mnt/SDCARD/GiaiTri"
VIDEO_EXT = (".mp4", ".m4v", ".mkv", ".ogv", ".avi", ".webm", ".mov")


def hist_path():
    return os.path.join(DATA, "search_history.json")


def yt_hist_path():
    return os.path.join(DATA, "youtube_history.json")


def log(msg):
    try:
        with open(LOGF, "a", encoding="utf-8") as f:
            f.write("ui: %s\n" % msg)
    except Exception:
        pass


# ------------------------------------------------------------------ du lieu: M3U, Internet Archive
def http_get(url, timeout=25, limit=8 * 1024 * 1024):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*", "Accept-Encoding": "identity"})
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
        return r.read(limit)


PROBE_TTL = 6 * 3600                 # ket qua kiem tra kenh con dung trong 6 gio
PROBE_WORKERS = 3                    # so luong kiem tra song song
PROBE_COL = {"ok": (60, 200, 90, 255), "bad": (235, 70, 70, 255), "wait": (120, 124, 136, 255)}


def probe_url(url, timeout=6):
    """Kiem tra nhanh link kenh co phat duoc khong: chi doc vai KB dau. Tra ve (ok, ly_do)."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*",
                                                   "Range": "bytes=0-2047", "Accept-Encoding": "identity"})
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
            code = getattr(r, "status", None) or r.getcode()
            head = r.read(2048)
    except Exception as e:
        return False, "lỗi mạng: %s" % (type(e).__name__,)
    if code not in (200, 206):
        return False, "HTTP %s" % code
    if not head:
        return False, "không có dữ liệu"
    low = head[:300].lower()
    if b"<html" in low or b"<!doctype" in low or b"just a moment" in low:
        return False, "trang chặn hoặc lỗi (HTML)"
    return True, "ok"


def parse_m3u(text):
    """-> [{title, url, group}]  (doc #EXTINF + group-title / #EXTGRP)"""
    out, title, group, logo = [], "", "", ""
    for raw in (text or "").lstrip("﻿").splitlines():
        s = raw.strip()
        if not s:
            continue
        if s.startswith("#EXTINF"):
            attrs = dict(re.findall(r'([\w-]+)="([^"]*)"', s))
            tail = s[s.rfind('"') + 1:] if '"' in s else s       # dau phay dau tien sau thuoc tinh cuoi
            title = tail.split(",", 1)[1].strip() if "," in tail else ""
            title = title or attrs.get("tvg-name", "")
            group = attrs.get("group-title", "") or group
            logo = attrs.get("tvg-logo", "")
        elif s.startswith("#EXTGRP:"):
            group = s[8:].strip()
        elif s.startswith("#"):
            continue
        elif re.match(r"^(https?|rtmp|rtsp)://", s, re.I) or s.startswith("/"):
            out.append({"title": title or os.path.basename(s) or s, "url": s, "group": group, "logo": logo})
            title, group, logo = "", "", ""
    return out


def read_cached(url):
    """Tai danh sach tu mang, luu ban sao; mat mang thi dung ban sao gan nhat."""
    os.makedirs(CACHE, exist_ok=True)
    cp = os.path.join(CACHE, hashlib.sha1(url.encode()).hexdigest()[:16] + ".m3u")
    try:
        data = http_get(url).decode("utf-8", "ignore")
        if "#EXTM3U" in data[:2000] or "#EXTINF" in data:
            with open(cp, "w", encoding="utf-8") as f:
                f.write(data)
            return data, False
    except Exception as e:
        log("tai that bai %s: %r" % (url[:90], e))
    if os.path.exists(cp):
        with open(cp, encoding="utf-8", errors="ignore") as f:
            return f.read(), True
    return "", False


def archive_search(query, page=1, rows=60):
    """v1.4.6: co ban luu dem. Mang loi (archive.org down) thi dung ket qua tim kiem gan nhat da luu."""
    key = hashlib.sha1(("%s|%s|%s" % (query, page, rows)).encode()).hexdigest()[:16]
    cp = os.path.join(CACHE, "arch_" + key + ".json")
    try:
        out = _archive_search_net(query, page, rows)
        os.makedirs(CACHE, exist_ok=True)
        with open(cp, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False)
        return out
    except Exception as e:
        if os.path.exists(cp):
            log("archive loi, dung ban luu: %r" % (e,))
            with open(cp, encoding="utf-8") as f:
                return json.load(f)
        raise


def load_m3u_source(src):
    if src.get("file"):
        with open(src["file"], encoding="utf-8", errors="ignore") as f:
            return parse_m3u(f.read()), False
    text, stale = read_cached(src["url"])
    return parse_m3u(text), stale


def _archive_search_net(query, page=1, rows=60):
    qs = urllib.parse.urlencode([("q", query), ("fl[]", "identifier"), ("fl[]", "title"), ("fl[]", "year"),
                                 ("sort[]", "downloads desc"), ("rows", rows), ("page", page), ("output", "json")])
    data = json.loads(http_get("https://archive.org/advancedsearch.php?" + qs, timeout=25).decode("utf-8", "ignore"))
    docs = (data.get("response") or {}).get("docs") or []
    out = []
    for d in docs:
        ident = d.get("identifier")
        if not ident:
            continue
        t = d.get("title")
        if isinstance(t, list):
            t = t[0] if t else ""
        y = d.get("year")
        out.append({"title": str(t or ident), "archive": ident, "sub": str(y) if y else "", "group": ""})
    return out


POSTER_ROWS = 48          # so muc moi lan tai tu Internet Archive (chia het cho 8 muc/trang)


def _first(v):
    if isinstance(v, list):
        v = v[0] if v else ""
    return str(v or "")


def _archive_page_net(query, sort, page, rows):
    qs = urllib.parse.urlencode([("q", query), ("fl[]", "identifier"), ("fl[]", "title"), ("fl[]", "year"),
                                 ("fl[]", "creator"), ("sort[]", sort or "downloads desc"), ("rows", rows),
                                 ("page", page), ("output", "json")])
    data = json.loads(http_get("https://archive.org/advancedsearch.php?" + qs, timeout=25).decode("utf-8", "ignore"))
    resp = data.get("response") or {}
    items = []
    for d in resp.get("docs") or []:
        ident = d.get("identifier")
        if not ident:
            continue
        year = _first(d.get("year"))[:4]
        items.append({"title": _first(d.get("title")) or ident, "archive": ident, "year": year,
                      "sub": _first(d.get("creator"))[:40] or "Internet Archive", "group": "",
                      "thumb": "https://archive.org/services/img/" + urllib.parse.quote(ident)})
    return items, int(resp.get("numFound") or 0)


def archive_page(query, sort="downloads desc", page=1, rows=POSTER_ROWS):
    """-> (items, tong_so). Co ban luu dem: mat mang thi dung ket qua gan nhat da luu."""
    key = hashlib.sha1(("p|%s|%s|%s|%s" % (query, sort, page, rows)).encode()).hexdigest()[:16]
    cp = os.path.join(CACHE, "pg_" + key + ".json")
    try:
        items, total = _archive_page_net(query, sort, page, rows)
        os.makedirs(CACHE, exist_ok=True)
        with open(cp, "w", encoding="utf-8") as f:
            json.dump([items, total], f, ensure_ascii=False)
        return items, total
    except Exception as e:
        if os.path.exists(cp):
            log("archive_page loi, dung ban luu: %r" % (e,))
            with open(cp, encoding="utf-8") as f:
                items, total = json.load(f)
            return items, total
        raise


def poster_fetch(src, chunk):
    """Tai 1 'dot' muc cho man hinh poster. chunk bat dau tu 1. -> (items, tong_so)."""
    if src.get("archive"):
        items, total = archive_page(src["archive"], src.get("sort", "downloads desc"), chunk)
        tag = src.get("tag") or "Internet Archive"
        return [dict(it, tag=tag) for it in items], total
    items, _ = load_m3u_source(src)
    rx = src.get("match")
    if rx:
        try:
            pat = re.compile(rx, re.I)
            items = [it for it in items if bool(pat.search(it.get("group", "") + " " + it["title"])) == (not src.get("exclude"))]
        except re.error:
            pass
    out = []
    for it in items:
        m = re.search(r"[(\[](19\d\d|20\d\d)[)\]]", it["title"])
        out.append(dict(it, thumb=it.get("logo") or "", year=m.group(1) if m else "",
                        sub=it.get("group") or "Danh sách của bạn", tag="Của bạn" if src.get("user") else (src.get("tag") or "M3U")))
    return out, len(out)


def pick_archive_file(meta):
    """Chon 1 file video phat duoc tu /metadata/<id>: uu tien mp4 h.264 dung luong vua phai."""
    files = meta.get("files") or []
    cands = []
    for f in files:
        name = f.get("name") or ""
        if not name.lower().endswith(VIDEO_EXT) or f.get("source") == "metadata" or "/" in name:
            continue
        try:
            size = int(f.get("size") or 0)
        except Exception:
            size = 0
        fmt = (f.get("format") or "").lower()
        score = 0
        if name.lower().endswith((".mp4", ".m4v")):
            score += 4
        if "h.264" in fmt or "mpeg4" in fmt:
            score += 3
        if "512kb" in name.lower() or "_sd" in name.lower():
            score += 1
        if size and size > 1600 * 1024 * 1024:
            score -= 5
        cands.append((score, -size if size else 0, name))
    if not cands:
        return None
    cands.sort(reverse=True)
    return cands[0][2]


def archive_url(ident):
    meta = json.loads(http_get("https://archive.org/metadata/" + urllib.parse.quote(ident), timeout=25).decode("utf-8", "ignore"))
    name = pick_archive_file(meta)
    if not name:
        return None
    return "https://archive.org/download/%s/%s" % (urllib.parse.quote(ident), urllib.parse.quote(name))


def load_sources():
    """-> {'tv': [src], 'phim': [src]}; src = {name, url|file|archive, user}"""
    res = {"tv": [], "phim": [], "poster": {}}
    try:
        with open(os.path.join(HERE, "sources.json"), encoding="utf-8") as f:
            base = json.load(f)
    except Exception as e:
        log("sources.json: %r" % (e,)); base = {}
    for k in ("tv", "phim"):
        for s in base.get(k, []):
            res[k].append(dict(s))
    for k, v in (base.get("poster") or {}).items():
        res["poster"][k] = [dict(x) for x in v]
    for k in ("tv", "phim"):
        lf = os.path.join(DATA, k + "_links.txt")
        if os.path.exists(lf):
            for line in open(lf, encoding="utf-8", errors="ignore"):
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                name, _, url = line.partition("|")
                if not url:
                    name, url = "Danh sách của bạn", name
                if url.strip().lower().startswith("http"):
                    res[k].append({"name": name.strip() or "Danh sách của bạn", "url": url.strip(), "user": True})
        for d in (os.path.join(DATA, k), os.path.join(EXT_USER, k)):
            try:
                for fn in sorted(os.listdir(d)):
                    if fn.lower().endswith((".m3u", ".m3u8")):
                        res[k].append({"name": os.path.splitext(fn)[0], "file": os.path.join(d, fn), "user": True})
            except Exception:
                pass
    return res


def norm(text):
    """Bo dau tieng Viet, chu thuong: 'Phim Hay' va 'phim hay' va 'Phim Hãy' deu khop khi tim."""
    t = unicodedata.normalize("NFD", str(text or "").replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in t if not unicodedata.combining(c)).lower()


def words_of(q):
    return [w for w in re.split(r"[^0-9a-zA-Z]+", norm(q)) if w][:6]


ARCHIVE_SCOPE = ("(collection:feature_films OR collection:classic_tv OR collection:animationandcartoons OR "
                 "collection:SciFi_Horror OR collection:silent_films OR subject:documentary) AND mediatype:movies")


GENERIC_WORDS = ("phim", "film", "films", "movie", "movies")


def archive_query(q):
    """Truy van CHINH XAC tren Internet Archive: moi nhom tu phai khop (tieu de, chu de, mo ta)."""
    return archsearch.build_query(q, "and")


def archive_query_broad(q):
    """Truy van GAN DUNG: khop mot nhom bat ky. Dung khi truy van chinh xac khong co ket qua."""
    return archsearch.build_query(q, "or")


def filter_items(items, q):
    """Loc danh sach M3U cua ban theo cau tim (dung cung quy tac nhom tu, co dich tu khoa tieng Viet)."""
    return [it for it in items if archsearch.title_match(it["title"], q)]


def fmt_t(sec):
    sec = int(max(0, sec or 0))
    h, m, s = sec // 3600, sec // 60 % 60, sec % 60
    return "%d:%02d:%02d" % (h, m, s) if h else "%d:%02d" % (m, s)


# ------------------------------------------------------------------ menu
class Row:
    def __init__(self, label, sub="", act=None, kind="row"):
        self.label, self.sub, self.act, self.kind = label, sub, act, kind


class Menu:
    def __init__(self, title, rows=None, hint="", empty="", on_back=None, loader=None):
        self.title, self.rows, self.hint, self.empty = title, rows or [], hint, empty
        self.cur, self.top, self.on_back = 0, 0, on_back
        self.loading = False
        self.note = ""
        self.grid = False          # v1.4.6: danh sach muc (phim/kenh) co the hien dang luoi


class Keyboard:
    ROWS = ["1234567890", "qwertyuiop", "asdfghjkl", "zxcvbnm-."]
    SPECIAL = ["Xóa", "Dấu cách", "Tìm", "Ngôn ngữ"]
    MAXLEN = 40

    @staticmethod
    def labels():
        """Nhan 4 phim chuc nang; phim cuoi ghi ten ngon ngu se chuyen sang."""
        other = "en" if lang.LANG == "vi" else "vi"
        return [T(x) for x in Keyboard.SPECIAL[:3]] + [lang.name_of(other)]

    def __init__(self, title, on_submit, hint="A Nhập    Y Xóa    X Dấu cách    L1 Telex    START Tìm    SELECT Ngôn ngữ    B Hủy"):
        self.title, self.on_submit, self.hint = title, on_submit, hint
        self._base, self._raw = "", ""     # v1.8.5: phan da chot + cac phim chu dang go (Telex)
        self.telex_on = True               # L1/R1 bat tat Telex: go a-z de co dau tieng Viet
        self.r, self.c = 1, 0

    @property
    def text(self):
        return self._base + (telex.compose(self._raw) if self._raw else "")

    @text.setter
    def text(self, v):
        self._base, self._raw = v, ""

    def type_char(self, ch):
        """Them mot ky tu. Telex bat: chu a-z duoc ghep dau; ky tu khac chot tu dang go."""
        if len(self.text) >= self.MAXLEN:
            return
        if self.telex_on and ch.isascii() and ch.isalpha():
            self._raw += ch
        else:
            self._base, self._raw = self.text, ""
            self._base += ch

    def backspace(self):
        if self._raw:
            self._raw = self._raw[:-1]
        else:
            self._base = self._base[:-1]

    def toggle_telex(self):
        self._base, self._raw = self.text, ""
        self.telex_on = not self.telex_on

    def width(self, r):
        return len(self.SPECIAL) if r == len(self.ROWS) else len(self.ROWS[r])

    def move(self, dr, dc):
        n = len(self.ROWS) + 1
        if dr:
            old = self.width(self.r)
            self.r = (self.r + dr) % n
            self.c = min(self.width(self.r) - 1, int(self.c * self.width(self.r) / max(1, old)))
        if dc:
            self.c = (self.c + dc) % self.width(self.r)

    def press(self):
        """-> 'submit' khi bam Tim, nguoc lai None"""
        if self.r == len(self.ROWS):
            if self.c == 0: self.backspace()
            elif self.c == 1: self.type_char(" ")
            elif self.c == 2: return "submit"
            else: return "lang"
        else:
            self.type_char(self.ROWS[self.r][self.c])
        return None


class Browser:
    """v1.5: man hinh poster kieu PHIM FREE: thanh tab, luoi 4x2 poster, trang x/y."""
    TABS = [("fav", "Yêu thích"), ("new", "Mới cập nhật"), ("le", "Phim lẻ"), ("bo", "Phim bộ"),
            ("hh", "Hoạt hình"), ("yt", "YouTube"), ("search", "Tìm kiếm")]
    COLS, ROWS = 4, 2
    PER = COLS * ROWS

    def __init__(self, tab="le", tabs=None):
        self.tab = tab
        self.tabs = tabs or self.TABS
        self.ep = None                 # bo phim dang mo (danh sach tap) trong muc Phim
        self.kh = False                # True: muc Phim thuyet minh (danh sach kieu YouTube, tab rieng)
        self.focus = "grid"            # grid | tabs
        self.sidx = 0                  # nguon dang chon trong tab (L1/R1)
        self.items, self.total, self.chunk = [], 0, 0
        self.cur = 0
        self.loading, self.err, self.note = False, "", ""
        self.failed_more = False
        self.yt = None                 # trạng thái phân trang YouTube: {q, key, via, token}
        self.req, self.load_at = 0, 0
        self.jobs, self.more_busy, self.refreshing = None, False, False   # tai them (muc Phim thuyet minh)
        self.query, self.srcs = "", []
        self.offset = 0                # so muc cua ban (dung dau danh sach tim kiem) khong tinh vao tong Internet Archive

    def shape(self):
        """(so cot, so hang): ket qua YouTube hien dang danh sach 1 cot (anh bia ngang + ten), con lai luoi poster."""
        return (1, 4) if (self.tab == "yt" or self.kh) else (self.COLS, self.ROWS)

    @property
    def tab_i(self):
        return [t for t, _ in self.tabs].index(self.tab)


PC = {   # bang mau man hinh poster
    "bg": (9, 13, 22, 255), "panel": (14, 20, 33, 255), "pill": (26, 35, 54, 255), "cyan": (0, 196, 236, 255),
    "cyan_txt": (4, 24, 32, 255), "fg": (240, 244, 250, 255), "sub": (138, 154, 180, 255), "ph": (22, 30, 46, 255),
    "tag": (120, 205, 235, 255), "heart": (255, 84, 112, 255),
}


COL = {
    "bg": (13, 15, 21, 255), "panel": (24, 28, 38, 255), "sel": (255, 176, 32, 255), "seltxt": (22, 18, 6, 255),
    "fg": (236, 239, 245, 255), "sub": (150, 160, 178, 255), "line": (44, 50, 64, 255), "dim": (0, 0, 0, 170),
    "ok": (90, 200, 140, 255), "bad": (240, 100, 100, 255),
}


class App:
    def __init__(self, sock, dry=False):
        self.sock, self.dry = sock, dry
        self.mpv = Mpv(sock)
        self.pad = Pad()
        self.W = int(os.environ.get("GIAITRI_W", "1024"))
        self.H = int(os.environ.get("GIAITRI_H", "768"))
        self.k = self.H / 768.0
        self.q = queue.Queue()
        self.wake_r, self.wake_w = os.pipe()
        os.set_blocking(self.wake_r, False)
        self.running = True
        self.stack = []
        self.sources = {"tv": [], "phim": []}
        self.state = {"volume": 80}
        self.probe_cache, self._probe_dirty = {}, 0
        self._pq, self._pending, self._pworkers = queue.Queue(), set(), False
        try:
            with open(os.path.join(DATA, "probe.json"), encoding="utf-8") as f:
                self.probe_cache = json.load(f)
        except Exception:
            pass
        for name in ("state.json", "state.json.tmp", "state.json.bak"):   # file chinh hong thi lay ban du phong
            try:
                with open(os.path.join(DATA, name), encoding="utf-8") as f:
                    self.state.update(json.load(f))
                lang.set_lang(self.state.get("lang", "vi"))
                break
            except Exception:
                continue
        # phat
        self.playing = False
        self.mode = "tv"            # tv | vod
        self.plist, self.pidx = [], 0
        self.cur = None
        self.pos = self.dur = 0.0
        self.paused = False
        self.buffering = False
        self.err_streak = 0
        self.hud_until = 0
        self.hud_dirty = True
        self.last_bar = 0
        self.toast_txt, self.toast_until = "", 0
        self.ov_live = set()
        self.token = 0
        self.screen_dirty = False
        self.last_kb = 0
        # v1.5: poster
        self.favs = []
        try:
            with open(os.path.join(DATA, "favs.json"), encoding="utf-8") as f:
                self.favs = [x for x in json.load(f) if isinstance(x, dict) and x.get("title")]
        except Exception:
            pass
        self.thumbs = collections.OrderedDict()
        self._tq, self._tpend, self._tworkers = queue.Queue(), set(), False
        self._thumb_flush, self._thumb_t = False, 0

    # ---- tien ich
    def px(self, n): return max(1, int(n * self.k))
    def fs(self, n): return max(9, int(n * self.k))

    def post(self, fn):
        self.q.put(fn)
        try: os.write(self.wake_w, b"x")
        except Exception: pass

    def bg(self, work, done=None):
        def run():
            try:
                res = work()
            except Exception as e:
                log("bg loi: %r" % (e,)); res = e
            if done:
                self.post(lambda: done(res))
        threading.Thread(target=run, daemon=True).start()

    # ---- v1.4.6: tu kiem tra kenh (xanh = phat duoc, do = khong phat duoc) ----
    def probe_key(self, url):
        return hashlib.sha1(url.encode("utf-8")).hexdigest()[:20]

    def probe_fresh(self, url):
        c = self.probe_cache.get(self.probe_key(url))
        if c and time.time() - c.get("ts", 0) < PROBE_TTL:
            return bool(c.get("ok"))
        return None

    def probe_on(self):
        return bool(self.state.get("probe", True))

    def start_probes(self, items):
        if self.dry or not self.probe_on():
            return
        for it in items:
            u = it.get("url")
            if not u or u in self._pending or self.probe_fresh(u) is not None:
                continue
            self._pending.add(u); self._pq.put(u)
        if not self._pworkers:
            self._pworkers = True
            for _ in range(PROBE_WORKERS):
                threading.Thread(target=self._probe_worker, daemon=True).start()

    def _probe_worker(self):
        while True:
            u = self._pq.get()
            while self.playing:               # dang xem: nhuong het bang thong cho video
                time.sleep(0.5)
            try:
                ok, why = probe_url(u)
            except Exception as e:
                ok, why = False, repr(e)
            self.post(lambda u=u, ok=ok, why=why: self.on_probe(u, ok, why))

    def on_probe(self, url, ok, why):
        self._pending.discard(url)
        self.probe_cache[self.probe_key(url)] = {"ok": bool(ok), "ts": time.time(), "why": why}
        self._probe_dirty += 1
        if self._probe_dirty >= 10 or self._pq.empty():
            self.save_probe()
        for mm in self.stack:
            for r in getattr(mm, "rows", []):
                if getattr(r, "url", None) == url:
                    r.status = bool(ok)
        self.screen_dirty = True

    def save_probe(self):
        try:
            os.makedirs(DATA, exist_ok=True)
            with open(os.path.join(DATA, "probe.json"), "w", encoding="utf-8") as f:
                json.dump(self.probe_cache, f)
            self._probe_dirty = 0
        except Exception:
            pass

    def row_dot(self, r):
        if not getattr(r, "url", None):
            return None
        st = getattr(r, "status", None)
        return PROBE_COL["ok"] if st is True else PROBE_COL["bad"] if st is False else PROBE_COL["wait"]

    def probe_note(self, m):
        rows = [r for r in m.rows if getattr(r, "url", None)]
        if not rows:
            return ""
        ok = sum(1 for r in rows if r.status is True)
        bad = sum(1 for r in rows if r.status is False)
        wait = len(rows) - ok - bad
        return T("Hoạt động %d  ·  Lỗi %d  ·  Đang kiểm tra %d") % (ok, bad, wait)

    def save_state(self):
        try:
            os.makedirs(DATA, exist_ok=True)
            path = os.path.join(DATA, "state.json")
            data = json.dumps(self.state)
            with open(path + ".tmp", "w", encoding="utf-8") as f:     # ghi xong han ra the roi moi doi ten
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            if os.path.exists(path):
                os.replace(path, path + ".bak")
            os.replace(path + ".tmp", path)
        except Exception:
            pass

    def ov(self, oid, x, y, cv):
        if self.dry:
            return
        self.mpv.overlay(oid, x, y, cv.w, cv.h, cv.to_bgra())
        self.ov_live.add(oid)

    def ov_off(self, *ids):
        for i in ids:
            if i in self.ov_live:
                self.mpv.overlay_remove(i); self.ov_live.discard(i)

    # ---- man hinh
    def push(self, menu):
        self.stack.append(menu); self.screen_dirty = True

    def pop(self):
        if len(self.stack) > 1:
            self.stack.pop(); self.screen_dirty = True
            return True
        return False

    # ---- Phim thuyet minh (kenh chinh thuc): MOT man hinh co thanh tab, di chuyen trai/phai
    KH_TABS = [("fav", "Yêu thích")] + [(t[0], t[1]) for t in kiemhiep.TABS] + [("search", "Tìm kiếm")]

    def kh_open(self):
        br = Browser("all", tabs=self.KH_TABS)
        br.kh = True
        self.push(br)
        self.kh_switch(br, "all")

    def kh_spec(self, tab):
        return next((t for t in kiemhiep.TABS if t[0] == tab), None)

    def kh_switch(self, br, tab, keep=False):
        sidx, query = (br.sidx, br.query) if keep else (0, br.query)
        br.ep = None
        br.tab = tab
        self.br_reset(br)
        br.sidx, br.query = sidx, query
        if tab == "fav":
            br.srcs = []
            br.items = list(self.favs); br.total = len(br.items)
        elif tab == "search":
            br.srcs = [{"name": T("Tìm: %s") % query}] if query else []
            if query:
                br.loading = True; self.kh_load(br)
        else:
            br.srcs = [{"name": g[0]} for g in self.kh_spec(tab)[6]]
            key = self.kh_key(tab, br.sidx)
            br.items = self.kh_store().get(key)
            br.total, br.chunk = len(br.items), 1 if br.items else 0
            br.loading = not br.items
            if not br.items or not self.kh_store().fresh(key):
                br.load_at = time.time() + 0.3
        self.screen_dirty = True

    def kh_search(self, br, q):
        if br not in self.stack:
            return
        br.query, br.focus, br.sidx = q, "grid", 0
        self.kh_switch(br, "search", keep=True)

    # ---- ban luu danh sach (hien ngay) + tai ngam
    def kh_store(self):
        st = getattr(self, "_kh_store", None)
        if st is None:
            st = self._kh_store = kh_cache.Store(os.path.join(DATA, "kh_lists.json"), os.path.join(HERE, "kh_seed.json"))
        return st

    def kh_key(self, tab, sidx):
        return "%s:%d" % (tab, sidx % len(self.kh_spec(tab)[6]))

    def kh_fetch(self, tab, sidx=0, query="", on_part=None):
        """Lay mot danh sach tu YouTube (chay o luong nen). on_part(muc) duoc goi moi khi them kenh tra loi."""
        searching = tab == "search"
        if tab == "all":
            return kiemhiep.find_all(on_part=on_part)
        if searching:
            q, mn, mx, by_ep, ch, extra = query, kiemhiep.SEARCH_MIN, 0, True, kiemhiep.ALL, ()
        else:
            spec = self.kh_spec(tab)
            _, q, extra = spec[6][sidx % len(spec[6])]
            mn, mx, by_ep, ch = spec[2], spec[3], spec[4], spec[5]

        def order(items):
            if by_ep and not any(it.get("series") for it in items):
                items.sort(key=lambda it: (it.get("secs", 0) < kiemhiep.MIN_EPISODE, kiemhiep.episode(it["title"]) or 999))
            return items

        def part(head):
            return (lambda got: on_part(order(head + got))) if on_part else None
        series = []
        if by_ep:                       # bo phim: lay danh sach phat chinh thuc (dung so tap, dung thu tu)
            try:
                series = kiemhiep.find_series(q, ch, extra=extra, on_part=part([]))
            except ytplay.PlayError:
                series = []
            if series and not searching:
                return series
        try:
            vids = kiemhiep.find(q, mn, channels=ch, max_secs=mx, extra=extra, verified=searching, on_part=part(series))
        except ytplay.PlayError:
            if series:
                return series
            raise
        return order(series + vids)

    @staticmethod
    def kh_id(it):
        return it.get("plid") or it.get("vid")

    def kh_show(self, br, items):
        """Thay danh sach dang hien, con tro van o dung phim dang chon."""
        keep = self.kh_id(br.items[br.cur]) if 0 <= br.cur < len(br.items) else None
        br.items = list(items)
        br.total, br.chunk = len(br.items), 1
        br.cur = next((i for i, it in enumerate(br.items) if self.kh_id(it) == keep),
                      min(br.cur, max(0, len(br.items) - 1)))

    def kh_load(self, br, force=False):
        if br.tab == "fav":
            return
        had = bool(br.items)                 # da co ban luu: cap nhat ngam, khong che man hinh
        br.loading, br.err = not had, ""
        br.jobs, br.more_busy, br.failed_more, br.note, br.refreshing = None, False, False, "", True
        br.req += 1
        req, tab, sidx, query = br.req, br.tab, br.sidx, br.query
        key = None if tab == "search" else self.kh_key(tab, sidx)

        def alive():
            return req == br.req and br in self.stack

        def part(items):
            def show():
                if alive():
                    self.kh_show(br, items)
                    self.screen_dirty = True
            if not had:
                self.post(show)

        def done(res):
            if not alive():
                return
            br.loading = br.refreshing = False
            if isinstance(res, Exception):
                log("kiemhiep loi: %s" % type(res).__name__)
                if not br.items:
                    br.err = str(res) if isinstance(res, ytplay.PlayError) else "Không tìm được. Kiểm tra WiFi rồi bấm Y thử lại."
                elif force:
                    self.toast(T("Không tải lại được"), 3)
            elif res:
                self.kh_show(br, res)
            elif not br.items:
                br.err = "Không có trên các kênh chính thức."
            self.screen_dirty = True

        def work():
            res = self.kh_fetch(tab, sidx, query, on_part=part)
            if key:
                self.kh_store().put(key, res)    # luu ca khi nguoi dung da chuyen tab
            return res
        self.bg(work, done)

    def kh_more(self, br):
        """Cuon gan cuoi: tai them trang, noi vao danh sach (khong ghi vao ban luu)."""
        if (br.tab == "fav" or br.ep or br.loading or br.refreshing or br.more_busy or br.failed_more
                or br.load_at or not br.items or br.cur < len(br.items) - 5):
            return
        jobs = br.jobs
        if jobs is None:
            if br.tab == "search":
                jobs = kiemhiep.start_jobs(br.query, kiemhiep.ALL, playlists=True)
                mn, mx = kiemhiep.SEARCH_MIN, 0
            elif br.tab == "all":
                jobs = kiemhiep.all_jobs()
            else:
                spec = self.kh_spec(br.tab)
                _, q, extra = spec[6][br.sidx % len(spec[6])]
                jobs = kiemhiep.start_jobs(q, spec[5], videos=not spec[4], playlists=spec[4], extra=extra)
                for _, other, more_q in spec[6]:      # het the loai dang chon thi cuon tiep sang cac the loai con lai
                    if other != q:
                        jobs += kiemhiep.start_jobs(other, spec[5], videos=not spec[4], playlists=spec[4], extra=more_q)
        if not jobs:
            return
        if br.tab == "search":
            mn, mx = kiemhiep.SEARCH_MIN, 0
        else:
            mn, mx = self.kh_spec(br.tab)[2:4]
        br.more_busy, br.note = True, "Đang tải thêm..."
        req, seen = br.req, {self.kh_id(x) for x in br.items}

        def work():
            found, left = [], jobs
            for _ in range(6):              # trang toan phim trung / bi loc thi lay tiep
                found, left = kiemhiep.more(left, seen, mn, mx)
                if found or not left:
                    break
            return found, left

        def done(res):
            if req != br.req or br not in self.stack:
                return
            br.more_busy, br.note = False, ""
            if isinstance(res, Exception):
                log("kiemhiep tai them loi: %s" % type(res).__name__)
                br.failed_more, br.note = True, "Mất kết nối, bấm Y để tải tiếp"
            else:
                found, br.jobs = res
                br.items = br.items + found
                br.total = len(br.items)
                if not br.jobs:
                    br.note = "Đã hết phim"
            self.screen_dirty = True
        self.screen_dirty = True
        self.bg(work, done)

    def kh_yield(self):
        """Viec tai ngam dung cho khi may ranh: khong xem phim, khong vua bam phim, khong dang tai muc dang mo."""
        while (self.playing or time.time() - getattr(self, "last_input", 0) < 3
               or any(getattr(m, "refreshing", False) or getattr(m, "more_busy", False) for m in list(self.stack))):
            time.sleep(0.5)

    def kh_warmup(self, pause=1.0):
        """Luong nen: tai san moi danh sach (kem anh va danh sach tap dau tien) de mo tab la co ngay."""
        st, fails = self.kh_store(), 0
        for tab, _, _, _, _, _, genres in kiemhiep.TABS:
            for i in range(len(genres)):
                # dang xem phim hoac dang tai muc nguoi dung mo: khong tranh mang/CPU
                self.kh_yield()
                key = self.kh_key(tab, i)
                try:
                    if not st.fresh(key):
                        st.put(key, self.kh_fetch(tab, i))
                        time.sleep(pause)
                    items = st.get(key)
                    for it in items[:8]:
                        if it.get("thumb"):
                            self.kh_yield()
                            try:
                                self.thumb_bytes(it["thumb"])
                            except Exception:
                                pass
                    if i == 0:
                        for it in items[:4]:
                            if it.get("plid"):
                                self.kh_yield()
                                self.kh_fetch_eps(it["plid"])
                    fails = 0
                except Exception as e:
                    if "interpreter shutdown" in str(e):
                        return                   # app dang thoat: khong phai loi
                    log("kiemhiep tai san: tam bo qua %s (%s: %s)" % (key, type(e).__name__, str(e)[:120]))
                    fails += 1
                    if fails >= 3:
                        return                   # mat mang: thoi, mo tab se tai sau
                    time.sleep(pause * 5)

    def kh_fetch_eps(self, plid):
        key = "ep:" + plid
        if not self.kh_store().fresh(key, kh_cache.EP_TTL):
            self.kh_store().put(key, kiemhiep.episodes(plid))

    # ---- lay san: dung o phim nao mot chut thi chuan bi truoc de bam A la mo ngay
    def kh_hover(self, br, now):
        if self.dry or not br.items or not 0 <= br.cur < len(br.items):
            return
        hid = self.kh_id(br.items[br.cur])
        if hid != getattr(self, "_hover", None):
            self._hover, self._hover_t, self._hover_done = hid, now, False
            return
        if self._hover_done or now - self._hover_t < 0.7:
            return
        self._hover_done = True
        it = br.items[br.cur]
        if it.get("plid"):
            page = br.cur // 4 * 4
            plids = [it["plid"]] + [x["plid"] for x in br.items[page:page + 4] if x.get("plid") and x is not it]

            def work():
                for p in plids:
                    self.kh_fetch_eps(p)
            if not getattr(self, "_eps_busy", False):
                self._eps_busy = True
                self.bg(work, lambda res: setattr(self, "_eps_busy", False))
            else:
                self._hover_done = False
        elif it.get("yt") and it.get("vid"):
            self.kh_preresolve(it["vid"])

    def kh_preresolve(self, vid):
        cache = self.__dict__.setdefault("_links", {})
        old = cache.get(vid)
        if old and time.time() - old["ts"] < 1800:
            return
        if any(not e["ev"].is_set() for e in cache.values()):
            self._hover_done = False             # moi luc chi lay mot link, thu lai sau
            return
        e = cache[vid] = {"ev": threading.Event(), "res": None, "ts": time.time()}

        def work():
            try:
                e["res"] = ytplay.resolve(vid)
            finally:
                e["ev"].set()
        self.bg(work)

    def kh_link(self, vid):
        """Link phat: dung link da lay san (moi link chi dung 1 lan), khong co thi lay ngay."""
        e = self.__dict__.get("_links", {}).pop(vid, None)
        if e and time.time() - e["ts"] < 1800:
            e["ev"].wait(60)
            if e["res"]:
                return e["res"]
        return ytplay.resolve(vid)

    # ---- bo phim: danh sach tap (dung thu tu danh sach phat), nho tap/phut dang xem
    def kh_pos(self):
        return self.state.setdefault("kh_pos", {})

    def kh_resume_pos(self, vid):
        p = self.kh_pos().get(vid)
        if p and p[0] >= 15 and not self.kh_is_done(p):
            return max(0, p[0] - 3)
        return 0

    @staticmethod
    def kh_is_done(p):
        return bool(p) and p[1] > 0 and (p[0] >= p[1] - 20 or p[0] >= p[1] * 0.95)

    def kh_save(self, force=False):
        vid = getattr(self, "kh_vid", None)
        if not vid or not self.playing or self.pos <= 0 or getattr(self, "resume_to", 0) > 0:
            return
        now = time.time()
        if now - getattr(self, "kh_started_at", 0) < 8:
            return                      # vua bat dau/vua tua den cho cu: chua luu, tranh ghi de bang vi tri 0
        if not force and now - getattr(self, "kh_saved_at", 0) < 10:
            return
        self.kh_saved_at = now
        d = self.kh_pos()
        d.pop(vid, None)
        d[vid] = [int(self.pos), int(self.dur)]
        while len(d) > 400:
            d.pop(next(iter(d)))
        self.save_state()

    def kh_done(self):
        vid = getattr(self, "kh_vid", None)
        if vid and self.dur > 0:
            d = self.kh_pos(); d.pop(vid, None); d[vid] = [int(self.dur), int(self.dur)]
            self.save_state()
            self.kh_vid = None

    def kh_mark(self, items):
        """Ghi 'Đã xem' / 'Đang xem dở' vao dong phu cua tung tap."""
        d = self.kh_pos()
        for it in items:
            base = it.setdefault("base", it.get("sub") or "")
            p = d.get(it["vid"])
            tag = ""
            if self.kh_is_done(p):
                tag = T("Đã xem")
            elif p and p[0] >= 15:
                tag = T("Đang xem dở") + " " + fmt_t(p[0])
            it["sub"] = "  ·  ".join(x for x in (tag, base) if x)

    def kh_start_index(self, items):
        d = self.kh_pos()
        prog = [i for i, it in enumerate(items) if d.get(it["vid"]) and d[it["vid"]][0] >= 15 and not self.kh_is_done(d[it["vid"]])]
        if prog:
            return prog[-1]
        done = [i for i, it in enumerate(items) if self.kh_is_done(d.get(it["vid"]))]
        return min(done[-1] + 1, len(items) - 1) if done else 0

    def kh_series(self, br, series, first=True, force=False):
        if first:
            br.ep = {"series": series, "back": (br.items, br.cur, br.total, br.err, br.srcs, br.sidx), "jobs": br.jobs}
        self.br_reset(br)
        br.srcs = [{"name": series["title"]}]
        br.req += 1
        req, plid = br.req, series["plid"]
        key = "ep:" + plid
        cached = self.kh_store().get(key)
        if cached:
            self.kh_mark(cached)
            br.items, br.total, br.chunk = cached, len(cached), 1
            br.cur = self.kh_start_index(cached)
        br.loading = not cached
        self.screen_dirty = True
        if cached and not force and self.kh_store().fresh(key, kh_cache.EP_TTL):
            return

        def done(res):
            if req != br.req or br.ep is None or br not in self.stack:
                return
            br.loading = False
            if isinstance(res, Exception):
                log("kiemhiep tap loi: %s" % type(res).__name__)
                if not br.items:
                    br.err = str(res) if isinstance(res, ytplay.PlayError) else "Không tải được danh sách tập. Kiểm tra WiFi rồi bấm Y."
                elif force:
                    self.toast(T("Không tải lại được"), 3)
            else:
                self.kh_mark(res)
                if br.items:
                    self.kh_show(br, res)
                else:
                    br.items, br.total, br.chunk = list(res), len(res), 1
                    br.cur = self.kh_start_index(res)
            self.screen_dirty = True

        def work():
            res = kiemhiep.episodes(plid)
            self.kh_store().put(key, res)
            return res
        self.bg(work, done)

    def kh_back(self, br):
        items, cur, total, err, srcs, sidx = br.ep["back"]
        br.jobs = br.ep.get("jobs")          # quay lai: tai tiep tu trang dang do
        br.more_busy, br.failed_more, br.note = False, False, ""
        br.ep = None
        br.req += 1
        br.loading = False
        br.items, br.cur, br.total, br.err, br.srcs, br.sidx = items, cur, total, err, srcs, sidx
        if br.tab not in ("fav", "search"):      # bam vao bo phim khi danh sach dang tai do: lay ban day du
            full = self.kh_store().get(self.kh_key(br.tab, br.sidx))
            if len(full) > len(br.items):
                self.kh_show(br, full)
        self.screen_dirty = True

    def kh_resume(self):
        it = self.state.get("kh_last")
        if it:
            self.play_list([it], 0, "vod")
        else:
            self.toast(T("Chưa xem phim nào"))

    def home(self):
        rows = [
            Row("Kênh TV", "Kênh Việt Nam, tin tức, thể thao, kênh phim...", lambda: self.open_sources("tv")),
            Row("Phim thuyết minh", "Phim bộ, phim lẻ, hoạt hình 3D, phim ngắn, phim Việt Nam", self.kh_open),
            Row("Xem lại tập gần nhất", lambda: (self.state.get("kh_last") or {}).get("title", "Chưa xem phim nào"), self.kh_resume),
            Row("Thêm kênh và phim của bạn", "Cách thêm link M3U hoặc file danh sách", self.help_screen),
            Row("Cài đặt", "Kiểu hiển thị danh sách hoặc lưới", self.settings_screen),
            Row("Thoát", "", self.quit),
        ]
        return Menu("GIẢI TRÍ", rows, hint="A Chọn    B Thoát")

    # ---- v1.4.6: cai dat giao dien (danh sach / luoi) ----
    def grid_on(self, m):
        return bool(getattr(m, "grid", False)) and self.state.get("layout", "list") == "grid"

    def grid_cols(self):
        try:
            return max(2, min(4, int(self.state.get("cols", 3))))
        except Exception:
            return 3

    def _layout_rows(self, m):
        lay = self.state.get("layout", "list")
        return [
            Row("Kiểu hiển thị", "Lưới" if lay == "grid" else "Danh sách", lambda: self._toggle_layout(m)),
            Row("Số cột lưới", str(self.grid_cols()), lambda: self._cycle_cols(m)),
            Row("Tự kiểm tra kênh", "Bật" if self.probe_on() else "Tắt", lambda: self._toggle_probe(m)),
            Row("Ngôn ngữ", lambda: lang.name_of(lang.LANG), self.toggle_lang),
            Row("Quay lại", "", self.pop),
        ]

    def settings_screen(self):
        m = Menu("CÀI ĐẶT", [], hint="A Chọn    B Quay lại")
        m.rows = self._layout_rows(m)
        self.push(m)

    def _toggle_layout(self, m):
        self.state["layout"] = "list" if self.state.get("layout", "list") == "grid" else "grid"
        self.save_state(); m.rows = self._layout_rows(m); self.screen_dirty = True
        self.toast(T("Đã đổi sang ") + T("lưới" if self.state["layout"] == "grid" else "danh sách"))

    def _toggle_probe(self, m):
        self.state["probe"] = not self.probe_on()
        self.save_state(); m.rows = self._layout_rows(m); self.screen_dirty = True
        self.toast(T("Tự kiểm tra kênh: ") + T("bật" if self.probe_on() else "tắt"))
        if self.probe_on():
            self.start_probes([{"url": r.url} for r in self.sources_rows_all() if getattr(r, "url", None)])

    def sources_rows_all(self):
        return [r for mm in self.stack for r in getattr(mm, "rows", [])]

    def _cycle_cols(self, m):
        c = self.grid_cols()
        self.state["cols"] = 2 if c >= 4 else c + 1
        self.save_state(); m.rows = self._layout_rows(m); self.screen_dirty = True
        self.toast(T("Lưới %d cột") % self.state["cols"])

    def open_sources(self, kind):
        rows = []
        if kind == "phim":
            rows.append(Row("Tìm phim", "Gõ tên phim", lambda: self.search_entry("TÌM PHIM", self.search_phim), kind="search"))
        else:
            rows.append(Row("Tìm kênh", "Gõ tên kênh", lambda: self.open_kb("TÌM KÊNH", self.search_tv), kind="search"))
            rows.append(Row("Kênh phim", "Phim lẻ, phim bộ, hoạt hình, kênh phim 24/7", lambda: self.open_sources("phim")))
        for s in self.sources[kind]:
            tag = "của bạn" if s.get("user") else ("Internet Archive" if s.get("archive") else "kênh công khai")
            rows.append(Row(s["name"], tag, (lambda s=s: self.open_source(kind, s))))
        title = "KÊNH TV" if kind == "tv" else "KÊNH PHIM"
        m = Menu(title, rows, hint="A Mở    B Quay lại", empty="Chưa có nguồn nào.")
        self.push(m)

    # ---- tim kiem
    def open_kb(self, title, on_submit):
        kb = Keyboard(title, on_submit)
        kb.telex_on = bool(self.state.get("telex", True))     # nho lua chon Telex giua cac lan mo
        self.push(kb)

    def toggle_lang(self):
        code = "en" if lang.LANG == "vi" else "vi"
        lang.set_lang(code)
        self.state["lang"] = code
        self.save_state(); self.screen_dirty = True
        self.toast(T("Đã chuyển sang %s") % lang.name_of(code))

    def kb_submit(self, kb):
        q = kb.text.strip()
        if not words_of(q):
            self.toast(T("Gõ ít nhất một chữ hoặc số")); return
        self.pop()
        kb.on_submit(q)

    def result_menu(self, title):
        m = Menu(title, [], hint="A Phát    B Quay lại", empty="Không thấy kết quả.")
        m.loading = True
        self.push(m)
        return m

    def search_entry(self, title, on_submit, hist=None):
        """Man hinh bat dau tim phim: go tu khoa moi, hoac chon lai mot cau trong lich su."""
        m = Menu(title, [], hint="A Chọn    B Quay lại", empty="Không có mục nào.")

        def go(q):
            self.remove_from_stack(m)
            on_submit(q)
        m.rows = [Row("Gõ tên phim mới", "Nhập từ khóa", lambda: self.open_kb(title, go), kind="search")]
        for q in archsearch.hist_load(hist or hist_path()):
            m.rows.append(Row(q, "Tìm lại", (lambda q=q: go(q)), kind="search"))
        if len(m.rows) > 1:
            m.rows.append(Row("Xóa lịch sử tìm kiếm", "", lambda: self.clear_history(m, hist)))
        self.push(m)

    def clear_history(self, m, hist=None):
        archsearch.hist_clear(hist or hist_path())
        m.rows = m.rows[:1]; m.cur = 0
        self.screen_dirty = True
        self.toast("Đã xóa lịch sử tìm kiếm", 1.5)

    def remove_from_stack(self, m):
        if m in self.stack:
            self.stack.remove(m); self.screen_dirty = True

    def search_phim(self, q):
        archsearch.hist_add(hist_path(), q)
        m = self.result_menu(L("TÌM PHIM: %s", q))
        self.token += 1
        tok = self.token
        aq = archive_query(q)
        srcs = [s for s in self.sources["phim"] if not s.get("archive")]

        def work():
            mine = []
            for s in srcs:
                try:
                    its, _ = load_m3u_source(s)
                    mine += [dict(it, sub="của bạn") for it in filter_items(its, q)]
                except Exception as e:
                    log("tim trong %s loi: %r" % (s.get("name"), e))
            arch, err, used, broad = [], None, aq, False
            try:
                arch = archive_search(aq, 1)
                if not arch and archsearch.broad_differs(q):
                    used = archive_query_broad(q)
                    arch = archive_search(used, 1)
                    broad = bool(arch)
            except Exception as e:
                err = e; log("tim archive loi: %r" % (e,))
            return mine, arch, err, used, broad

        def done(res):
            if tok != self.token or m not in self.stack:
                return
            m.loading = False
            if isinstance(res, Exception):
                m.empty = "Không tìm được. Kiểm tra WiFi rồi thử lại."
            else:
                mine, arch, err, used, broad = res
                if err and not mine:
                    m.empty = "Không kết nối được kho phim. Kiểm tra WiFi."
                elif err:
                    m.note = "Kho phim không phản hồi"
                elif broad:
                    m.note = "Kết quả gần đúng"
                self.fill_list(m, mine + arch, "phim", {"archive": used, "n": len(arch)})
            self.screen_dirty = True
        self.bg(work, done)

    def search_tv(self, q):
        m = self.result_menu(L("TÌM KÊNH: %s", q))
        self.token += 1
        tok = self.token
        srcs = [s for s in self.sources["tv"] if not s.get("archive")]

        def work():
            out, seen, fails = [], set(), 0
            for s in srcs:
                try:
                    its, _ = load_m3u_source(s)
                except Exception as e:
                    fails += 1; log("tim kenh %s loi: %r" % (s.get("name"), e)); continue
                for it in filter_items(its, q):
                    if it["url"] not in seen:
                        seen.add(it["url"]); out.append(dict(it, sub=s["name"]))
            return out, fails

        def done(res):
            if tok != self.token or m not in self.stack:
                return
            m.loading = False
            if isinstance(res, Exception):
                m.empty = "Không tìm được. Kiểm tra WiFi rồi thử lại."
            else:
                out, fails = res
                if fails and not out:
                    m.empty = "Không tải được danh sách kênh. Kiểm tra WiFi."
                self.fill_list(m, out, "tv", {})
            self.screen_dirty = True
        self.bg(work, done)

    def open_source(self, kind, src):
        m = Menu(src["name"].upper(), [], hint="A Phát    B Quay lại", empty="Không có mục nào.")
        m.loading = True
        self.push(m)
        self.token += 1
        tok = self.token
        if src.get("archive"):
            def work(): return archive_search(src["archive"], 1)
        else:
            def work(): return load_m3u_source(src)

        def done(res):
            if tok != self.token or m not in self.stack:
                return
            m.loading = False
            if isinstance(res, Exception):
                m.empty = "Không tải được danh sách. Kiểm tra WiFi rồi thử lại."
            else:
                if src.get("archive"):
                    items, stale = res, False
                else:
                    items, stale = res
                if stale:
                    m.note = "Đang dùng bản đã lưu (không có mạng)"
                self.fill_items(m, items, kind, src)
            self.screen_dirty = True
        self.bg(work, done)

    def fill_items(self, m, items, kind, src):
        groups = []
        for it in items:
            if it.get("group") and it["group"] not in groups:
                groups.append(it["group"])
        if len(groups) > 1 and not src.get("archive"):
            m.rows = [Row("Tất cả", L("%d mục", len(items)), (lambda: self.show_items(m.title, items, kind, src)))]
            for g in groups:
                sub = [x for x in items if x.get("group") == g]
                m.rows.append(Row(g, L("%d mục", len(sub)), (lambda g=g, sub=sub: self.show_items(g.upper(), sub, kind, src))))
            m.hint = "A Mở    B Quay lại"
            return
        self.fill_list(m, items, kind, src)

    def show_items(self, title, items, kind, src):
        m = Menu(title, [], hint="A Phát    B Quay lại", empty="Không có mục nào.")
        self.fill_list(m, items, kind, src)
        self.push(m)

    def fill_list(self, m, items, kind, src):
        m.grid = True
        mode = "tv" if kind == "tv" else "vod"
        m.rows = []
        for i, it in enumerate(items):
            r = Row(it["title"], it.get("sub", ""), (lambda i=i: self.play_list(items, i, mode)))
            if kind == "tv" and it.get("url"):
                r.url = it["url"]
                r.status = self.probe_fresh(it["url"])
                def act(r=r, i=i):
                    if r.status is False:
                        self.toast(T("Kênh này đang lỗi, vẫn thử phát"))
                    self.play_list(items, i, mode)
                r.act = act
            m.rows.append(r)
        if kind == "tv":
            self.start_probes(items)
        if not src.get("archive") and len(items) > 25 and not getattr(m, "filtered", False):
            def ask():
                def go(q):
                    sub = filter_items(items, q)
                    fm = Menu(T(m.title) + " · " + q, [], hint="A Phát    B Quay lại", empty="Không thấy kết quả.")
                    fm.filtered = True
                    self.fill_list(fm, sub, kind, src)
                    self.push(fm)
                self.open_kb("TÌM TRONG DANH SÁCH", go)
            m.rows.insert(0, Row("Tìm trong danh sách này", L("%d mục", len(items)), ask, kind="search"))
            m.cur = 1
        if src.get("archive") and src.get("n", len(items)) >= 60:
            m.page = getattr(m, "page", 1)

            def more():
                m.page += 1
                self.toast(T("Đang tải thêm..."))

                def work(): return archive_search(src["archive"], m.page)

                def done(res):
                    if isinstance(res, Exception) or not res:
                        self.toast(T("Hết danh sách")); return
                    items.extend(res)
                    base = len(items) - len(res)
                    m.rows = m.rows[:-1] + [Row(it["title"], it.get("sub", ""), (lambda i=base + j: self.play_list(items, i, "vod")))
                                            for j, it in enumerate(res)]
                    m.rows.append(Row("Tải thêm...", "", more, kind="more"))
                    self.screen_dirty = True
                self.bg(work, done)
            m.rows.append(Row("Tải thêm...", "", more, kind="more"))

    # ================================================================ v1.5: poster (Phim le / Phim bo)
    def poster_sources(self, tab):
        srcs = [dict(s) for s in self.sources.get("poster", {}).get(tab, [])]
        if tab in ("le", "bo"):
            for s in self.sources.get("phim", []):
                if s.get("user"):
                    n = dict(s, name="Của bạn: " + s["name"], tag="Của bạn",
                             match=r"phim bộ|series|season|tập|tv show|truyền hình")
                    if tab == "le":
                        n["exclude"] = True
                    srcs.append(n)
        return srcs

    def fav_key(self, it):
        return it.get("archive") or it.get("url") or it.get("vid") or it.get("title")

    def is_fav(self, it):
        k = self.fav_key(it)
        return any(self.fav_key(f) == k for f in self.favs)

    def toggle_fav(self, br):
        if not (0 <= br.cur < len(br.items)):
            return
        it = br.items[br.cur]
        if it.get("plid"):
            self.toast(T("Mở bộ phim rồi thêm từng tập"), 2); return
        k = self.fav_key(it)
        if self.is_fav(it):
            self.favs = [f for f in self.favs if self.fav_key(f) != k]
            self.toast(T("Đã bỏ khỏi Yêu thích"), 1.5)
        else:
            keep = ("title", "archive", "url", "year", "sub", "thumb", "tag", "group", "vid", "yt", "kh", "length", "secs", "channel", "channel_id")
            self.favs.insert(0, {a: it[a] for a in keep if it.get(a)})
            self.toast(T("Đã thêm vào Yêu thích"), 1.5)
        try:
            os.makedirs(DATA, exist_ok=True)
            with open(os.path.join(DATA, "favs.json"), "w", encoding="utf-8") as f:
                json.dump(self.favs, f, ensure_ascii=False)
        except Exception:
            pass
        if br.tab == "fav":
            br.items = list(self.favs); br.total = len(br.items)
            br.cur = max(0, min(br.cur, len(br.items) - 1))
        self.screen_dirty = True

    def open_browser(self, tab="le"):
        br = Browser(tab)
        self.push(br)
        self.br_switch(br, tab, now=True)

    def br_reset(self, br):
        br.items, br.total, br.chunk = [], 0, 0
        br.yt = None
        br.cur, br.err, br.note, br.failed_more = 0, "", "", False
        br.jobs, br.more_busy, br.refreshing = None, False, False
        br.req += 1; br.load_at = 0; br.loading = False

    def br_switch(self, br, tab, now=False):
        if br.kh:
            return self.kh_switch(br, tab)
        br.tab = tab; br.sidx = 0
        self.br_reset(br)
        if tab == "fav":
            br.srcs = []
            br.items = list(self.favs); br.total = len(br.items)
        elif tab == "yt":
            br.srcs = []
            if br.query:
                self.br_yt_search(br, br.query)
        elif tab == "search":
            br.srcs = []
            if br.query:
                self.br_search(br, br.query)
        else:
            br.srcs = self.poster_sources(tab)
            if not br.srcs:
                br.err = "Chưa có nguồn nào."
            else:
                br.loading = True
                if now:
                    self.br_load(br)
                else:
                    br.load_at = time.time() + 0.3
        self.screen_dirty = True

    def br_load(self, br):
        """Tai dot tiep theo cua nguon dang chon (dot dau neu chua co gi)."""
        if br.kh:
            return self.kh_load(br)
        if br.tab == "fav" or not br.srcs:
            return
        if br.tab == "yt" and br.yt:
            return self.br_yt_more(br)
        src = br.srcs[br.sidx % len(br.srcs)]
        br.loading = True
        br.req += 1
        req, chunk = br.req, br.chunk + 1
        first = chunk == 1

        def work():
            return poster_fetch(src, chunk)

        def done(res):
            if req != br.req or br not in self.stack:
                return
            br.loading = False
            if isinstance(res, Exception):
                if first:
                    br.err = "Không tải được. Kiểm tra WiFi rồi bấm Y để thử lại."
                else:
                    br.failed_more = True; br.note = "Mất kết nối, bấm Y để tải tiếp"
            else:
                items, total = res
                if src.get("archive"):
                    br.items += items
                    br.total = max(len(br.items), total + br.offset) if items else len(br.items)
                else:
                    br.items = list(items); br.total = len(items)
                br.chunk = chunk
                if first and not items:
                    br.err = "Nguồn này chưa có phim nào."
                if first and src.get("archive") and not items:
                    br.note = ""
                self.br_more(br)
            self.screen_dirty = True
        self.bg(work, done)

    def br_more(self, br):
        """Con muc de tai va con tro da gan cuoi danh sach -> tai tiep."""
        if br.kh:
            return self.kh_more(br)
        if (br.tab == "fav" or br.loading or br.failed_more or br.load_at
                or not br.srcs or len(br.items) >= br.total):
            return
        if br.cur >= len(br.items) - Browser.PER - 1:
            self.br_load(br)

    def br_source(self, br, d):
        if br.tab == "fav" or len(br.srcs) < 2:
            self.toast(T("Mục này chỉ có một nguồn"), 1.2)
            return
        br.sidx = (br.sidx + d) % len(br.srcs)
        if br.kh and br.tab != "search":
            br.ep = None
            self.kh_switch(br, br.tab, keep=True)
        else:
            self.br_reset(br)
            br.loading = True
            br.load_at = time.time() + 0.3
        self.toast(T("Nguồn: %s") % br.srcs[br.sidx]["name"], 2)
        self.screen_dirty = True

    def br_ask(self, br):
        if br.kh:
            return self.search_entry("TÌM PHIM THUYẾT MINH", lambda q: self.kh_search(br, q))
        if br.tab == "yt":
            self.search_entry("TÌM VIDEO YOUTUBE", lambda q: self.br_yt_search(br, q), hist=yt_hist_path())
        else:
            self.search_entry("TÌM PHIM", lambda q: self.br_search(br, q))

    def br_yt_search(self, br, q):
        """Tim video YouTube (khong can khoa; co youtube_key.txt thi dung API chinh thuc truoc). A tren poster = phat tren may."""
        if br not in self.stack:
            return
        archsearch.hist_add(yt_hist_path(), q)
        br.tab, br.focus, br.sidx, br.query = "yt", "grid", 0, q
        br.srcs = [{"name": "YouTube", "yt": True, "tag": "YouTube"}]
        self.br_reset(br)
        key, kstate = ytapi.read_key_status(extra_paths=(os.path.join(DATA, "youtube_key.txt"),))
        log("youtube: trang thai khoa=%s (khong bat buoc)" % kstate)   # khong ghi noi dung khoa
        br.loading = True
        req = br.req

        def work():
            if key:
                try:
                    items, nxt = ytapi.search_page(key, q)
                    return ("api", key, items, nxt)
                except ytapi.YTError as e:
                    log("youtube API loi: %s [%s] -> tim khong khoa" % (e, e.detail))
            items, nxt = ytplay.search_page(q)
            return ("inn", None, items, nxt)

        def done(res):
            if req != br.req or br not in self.stack:
                return
            br.loading = False
            if isinstance(res, (ytapi.YTError, ytplay.PlayError)):
                br.err = str(res)
                log("youtube tim loi: %s [%s]" % (res, res.detail))   # chi tiet ky thuat, khong co khoa
            elif isinstance(res, Exception):
                br.err = "Không tìm được. Kiểm tra WiFi rồi thử lại."
                log("youtube tim loi: %s" % type(res).__name__)
            else:
                via, k, items, nxt = res
                br.yt = {"q": q, "key": k, "via": via, "token": nxt, "pages": 1}
                br.items = list(items)
                br.chunk = 1
                br.total = len(br.items) + (Browser.PER if nxt else 0)
                br.note = L("Cuộn xuống để tải thêm video")
                self.br_more(br)
            self.screen_dirty = True
        self.bg(work, done)

    def br_yt_more(self, br):
        """Tai trang YouTube tiep theo (khong gioi han so trang; het ket qua thi dung)."""
        y = br.yt
        if not y or not y.get("token") or br.loading:
            return
        br.loading = True
        br.req += 1
        req = br.req

        def work():
            if y["via"] == "api":
                return ytapi.search_page(y["key"], y["q"], y["token"])
            return ytplay.search_page(y["q"], y["token"])

        def done(res):
            if req != br.req or br not in self.stack:
                return
            br.loading = False
            if isinstance(res, Exception):
                br.failed_more = True; br.note = "Mất kết nối, bấm Y để tải tiếp"
                log("youtube tai trang loi: %s" % type(res).__name__)
            else:
                items, nxt = res
                seen = {it.get("vid") for it in br.items}
                new = [it for it in items if it.get("vid") not in seen]
                br.items += new
                y["pages"] = y.get("pages", 1) + 1
                # Trang khong con video moi (hoac lap lai) thi dung, de khong quay vong vo han.
                y["token"] = nxt if (new and y["pages"] < 500) else None
                br.chunk += 1
                br.total = len(br.items) + (Browser.PER if y["token"] else 0)
                self.br_more(br)
            self.screen_dirty = True
        self.bg(work, done)

    def br_search(self, br, q):
        """Tim tren toan bo Internet Archive (co phan trang, tai them khi cuon) + danh sach M3U cua ban."""
        if br not in self.stack:
            return
        archsearch.hist_add(hist_path(), q)
        aq = archive_query(q)
        br.tab, br.focus, br.sidx, br.query = "search", "grid", 0, q
        br.srcs = [{"name": T('Tìm "%s" trên Internet Archive') % q, "archive": aq, "sort": "downloads desc", "tag": "Internet Archive"}]
        self.br_reset(br)
        br.loading = True
        req = br.req
        mine_src = [s for s in self.sources.get("phim", []) if s.get("user")]
        src = br.srcs[0]

        def work():
            mine = []
            for s in mine_src:
                try:
                    its, _ = load_m3u_source(s)
                    mine += [dict(it, thumb=it.get("logo", ""), year="", tag="Của bạn", sub=it.get("group") or "Của bạn")
                             for it in filter_items(its, q)]
                except Exception as e:
                    log("tim trong %s loi: %r" % (s.get("name"), e))
            arch, total, err, broad = [], 0, None, False
            try:
                arch, total = poster_fetch(src, 1)
                if not arch and archsearch.broad_differs(q):
                    src["archive"] = archive_query_broad(q)
                    arch, total = poster_fetch(src, 1)
                    broad = bool(arch)
            except Exception as e:
                err = e; log("tim archive loi: %r" % (e,))
            return mine, arch, total, err, broad

        def done(res):
            if req != br.req or br not in self.stack:
                return
            br.loading = False
            if isinstance(res, Exception):
                br.err = "Không tìm được. Kiểm tra WiFi rồi thử lại."
            else:
                mine, arch, total, err, broad = res
                br.items = mine + arch
                br.offset = len(mine)
                br.total = len(mine) + total if arch else len(br.items)
                br.chunk = 1 if arch else 0
                if not br.items:
                    br.err = (T('Không thấy phim nào cho "%s".') % q) if not err else "Không kết nối được kho phim. Kiểm tra WiFi."
                elif err:
                    br.note = "Kho phim không phản hồi"
                elif broad:
                    br.note = "Kết quả gần đúng"
                self.br_more(br)
            self.screen_dirty = True
        self.bg(work, done)

    def br_tab_move(self, br, d):
        i = (br.tab_i + d) % len(br.tabs)
        self.br_switch(br, br.tabs[i][0])

    def br_exit(self):
        if not self.pop():
            self.quit()

    def br_key(self, br, name, rep):
        dirs = ("up", "down", "left", "right")
        if rep and name not in dirs:
            return
        if name in ("b", "menu"):
            if br.kh and br.ep:
                return self.kh_back(br)
            return self.br_exit()
        if name == "start":
            return self.br_ask(br)
        if name in ("l1", "r1"):
            return self.br_source(br, -1 if name == "l1" else 1)
        if name == "y":
            if br.kh and br.ep:
                self.kh_series(br, br.ep["series"], first=False, force=True)
            elif br.kh and br.failed_more:
                br.failed_more, br.note = False, ""
                self.kh_more(br)
            elif br.kh:
                if br.tab == "fav":
                    self.kh_switch(br, "fav")
                else:
                    br.load_at = 0
                    self.kh_load(br, force=True)
            elif br.failed_more and br.items:
                br.failed_more, br.note = False, ""
                self.br_load(br)
            elif br.tab in ("search", "yt") and br.query:
                self.br_yt_search(br, br.query) if br.tab == "yt" else self.br_search(br, br.query)
            elif br.tab not in ("fav", "search"):
                src_keep = br.sidx
                self.br_reset(br); br.sidx = src_keep; br.loading = True; self.br_load(br)
            self.screen_dirty = True
            return
        n = len(br.items)
        C, R = br.shape()
        P = C * R
        br.focus = "grid"                 # v2.6: khong con phai leo len thanh tab
        if name in ("left", "right"):     # Trai/Phai: doi tab ngay, o bat ky dau
            if not rep:
                self.br_tab_move(br, -1 if name == "left" else 1)
                self.screen_dirty = True
            return
        if name == "a" and not n and br.tab in ("search", "yt"):
            return self.br_ask(br)
        if name == "down":                # Len/Xuong: chon phim lan luot, tu lat trang
            br.cur = min(max(0, n - 1), br.cur + 1)
        elif name == "up":
            br.cur = max(0, br.cur - 1)
        elif name in ("l2", "r2"):
            br.cur = max(0, min(max(0, n - 1), br.cur + (P if name == "r2" else -P)))
        elif name == "x":
            self.toggle_fav(br)
        elif name == "a":
            if 0 <= br.cur < n:
                if br.kh and br.items[br.cur].get("plid"):
                    return self.kh_series(br, br.items[br.cur])
                self.play_list(br.items, br.cur, "vod")     # YouTube cung phat: play_current tu lay link luc bam
            return
        else:
            return
        self.br_more(br)
        self.screen_dirty = True

    # ---- anh poster: tai ngam, luu dia (data/cache/thumbs), giu toi da 60 anh trong RAM
    def thumb_bytes(self, url):
        d = os.path.join(CACHE, "thumbs")
        os.makedirs(d, exist_ok=True)
        name = hashlib.sha1(url.encode()).hexdigest()[:20]
        fp = os.path.join(d, name)
        for p in (fp, os.path.join(HERE, "kh_seed_thumbs", name)):
            if os.path.exists(p) and os.path.getsize(p) > 200:
                with open(p, "rb") as f:
                    return f.read()
        data = http_get(url, timeout=15, limit=3 * 1024 * 1024)
        if len(data) < 200:
            raise ValueError("anh rong")
        tmp = "%s.%d.tmp" % (fp, threading.get_ident())
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, fp)
        try:
            names = os.listdir(d)
            if len(names) > 800:
                old = sorted((os.path.getmtime(os.path.join(d, x)), x) for x in names)[:150]
                for _, x in old:
                    os.remove(os.path.join(d, x))
        except Exception:
            pass
        return data

    def thumb_get(self, it, w, h):
        url = it.get("thumb")
        if not url or self.dry:
            return None
        key = (url, w, h)
        img = self.thumbs.get(key)
        if img is not None:
            self.thumbs.move_to_end(key)
            return img or None
        if key not in self._tpend:
            self._tpend.add(key); self._tq.put(key)
            if not self._tworkers:
                self._tworkers = True
                for _ in range(3):
                    threading.Thread(target=self._thumb_worker, daemon=True).start()
        return None

    def _thumb_worker(self):
        while True:
            key = self._tq.get()
            img = False
            try:
                img = gfx.load_image(self.thumb_bytes(key[0]), key[1], key[2])
            except Exception as e:
                log("anh poster loi %s: %r" % (key[0][:80], e))
            self.post(lambda key=key, img=img: self.on_thumb(key, img))

    def on_thumb(self, key, img):
        self._tpend.discard(key)
        self.thumbs[key] = img
        while len(self.thumbs) > 60:
            self.thumbs.popitem(last=False)
        self._thumb_flush = True

    def br_geom(self, W, H, shape=None):
        C, R = shape or (Browser.COLS, Browser.ROWS)
        side, gap = self.px(14), self.px(10)
        top = self.px(54 + 46 + 6)
        bottom = H - self.px(40) - self.px(6)
        cw = (W - 2 * side - gap * (C - 1)) // C
        ch = (bottom - top - gap * (R - 1)) // R
        return side, top, cw, ch, gap

    def draw_browser(self, cv, br):
        W, H = cv.w, cv.h
        C, R = br.shape()
        P = C * R
        cv.clear(PC["bg"])
        side = self.px(14)
        # --- dau trang: logo, o tim, nguon
        hh = self.px(54)
        cv.rect(0, 0, W, hh, PC["panel"])
        h1, h2 = ("PHIM", "THUYẾT MINH") if br.kh else (("YOU", "TUBE") if br.tab == "yt" else ("PHIM", "FREE"))
        bw = cv.text(side, self.px(12), h1, self.fs(26), PC["fg"], bold=True)
        cv.text(side + bw + self.px(8), self.px(12), h2, self.fs(26), PC["cyan"], bold=True)
        sx, sw = self.px(300), self.px(400)
        cv.rect(sx, self.px(11), sw, self.px(32), PC["pill"], self.px(16))
        cv.icon("search", sx + self.px(12), self.px(17), self.px(20), PC["sub"])
        cv.text(sx + self.px(42), self.px(16), br.query if br.tab in ("search", "yt") and br.query else T("Tìm phim thuyết minh..." if br.kh else ("Tìm video YouTube..." if br.tab == "yt" else "Tìm tên phim...")), self.fs(16), PC["fg"] if br.query and br.tab == "search" else PC["sub"])
        cv.rect(sx + sw - self.px(66), self.px(16), self.px(56), self.px(22), PC["cyan"], self.px(11))
        cv.text(sx + sw - self.px(38), self.px(19), "START", self.fs(12), PC["cyan_txt"], bold=True, anchor="c")
        if br.tab == "search":
            srcname = T("Toàn bộ Internet Archive + danh sách của bạn")
        elif br.tab == "fav":
            srcname = T("Danh sách của bạn")
        elif br.srcs:
            srcname = "%d/%d  %s" % (br.sidx % len(br.srcs) + 1, len(br.srcs), T(br.srcs[br.sidx % len(br.srcs)]["name"]))
        else:
            srcname = ""
        if srcname:
            nx = sx + sw + self.px(12)
            cv.rect(nx, self.px(11), W - nx - side, self.px(32), PC["pill"], self.px(16))
            cv.text(nx + self.px(12), self.px(17), cv.fit(srcname, self.fs(15), W - nx - side - self.px(24)), self.fs(15), PC["tag"])
        # --- thanh tab
        ty, th = hh + self.px(6), self.px(38)
        x = side
        for tid, label in br.tabs:
            if tid == "fav":
                label = T("Yêu thích (%d)") % len(self.favs)
            elif tid == "search" and br.query and br.tab == "search":
                label = T("Tìm: %s") % br.query
            else:
                label = T(label)
            label = cv.fit(label, self.fs(18), self.px(200), bold=True)
            tw = int(cv.measure(label, self.fs(18), True)[0]) + self.px(30)
            on = tid == br.tab
            if on and br.focus == "tabs":
                cv.rect(x - self.px(3), ty - self.px(3), tw + self.px(6), th + self.px(6), COL["sel"], self.px(th // 2 + 3))
            cv.rect(x, ty, tw, th, PC["cyan"] if on else PC["pill"], self.px(th // 2))
            cv.text(x + tw // 2, ty + self.px(8), label, self.fs(18), PC["cyan_txt"] if on else PC["sub"], bold=on, anchor="c")
            x += tw + self.px(8)
        # --- luoi poster
        side, top, cw, ch, gap = self.br_geom(W, H, (C, R))
        tw, th_ = (ch * 16 // 9, ch) if C == 1 else (cw, ch)
        page = br.cur // P if br.items else 0
        first = page * P
        if not br.items:
            for k in range(P):
                cx = side + (k % C) * (cw + gap)
                cy = top + (k // C) * (ch + gap)
                cv.rect(cx, cy, cw, ch, PC["panel"], self.px(10))
            msg = T("Đang tải phim...") if br.loading else (T(br.err) or self.br_empty_msg(br))
            cv.rect(W // 2 - self.px(330), H // 2 - self.px(34), self.px(660), self.px(68), (0, 0, 0, 255), self.px(14))
            cv.text(W // 2, H // 2 - self.px(14), cv.fit(msg, self.fs(22), self.px(630)), self.fs(22), PC["fg"], anchor="c")
        for i in range(first, min(len(br.items), first + P)):
            it, k = br.items[i], i - first
            cx = side + (k % C) * (cw + gap)
            cy = top + (k // C) * (ch + gap)
            if C == 1:
                self.draw_yt_row(cv, it, cx, cy, cw, ch, i == br.cur and br.focus == "grid")
            else:
                self.draw_poster(cv, br, it, cx, cy, cw, ch, i == br.cur and br.focus == "grid")
        if br.items and first + P < len(br.items):          # nap truoc anh trang sau
            for it in br.items[first + P:first + 2 * P]:
                self.thumb_get(it, tw, th_)
        # --- chan trang
        fh = self.px(40)
        cv.rect(0, H - fh, W, fh, PC["panel"])
        hint = T("A Chọn | B Thoát | X Thích | START Tìm | L1/R1 Nguồn | L2/R2 Trang | Y Tải lại")
        if br.kh and br.ep:
            hint = T("A Xem | B Về danh sách phim | X Thích | Y Tải lại")
        elif br.kh:
            hint = T("A Xem | B Thoát | X Thích | START Tìm | L1/R1 Thể loại | Y Tải lại")
        elif br.tab == "yt":
            hint = T("A Xem | B Thoát | START Tìm | L2/R2 Trang | Y Tải lại")
        if not (br.kh and br.ep):
            hint = T("Trái/Phải Tab | Lên/Xuống Phim | A Xem | B Thoát | START Tìm")
        cv.text(side, H - fh + self.px(11), cv.fit(hint, self.fs(15), W - side * 2 - self.px(260)), self.fs(15), PC["sub"])
        if br.items:
            pages = max(1, -(-max(br.total, len(br.items)) // P))
            more = "  ·  " + T(br.note) if br.note else (T("  ·  Đang tải thêm...") if br.loading else "")
            cv.text(W - side, H - fh + self.px(11), T("Trang %d/%d · %d/%d%s") % (page + 1, pages, br.cur + 1, max(br.total, len(br.items)), more),
                    self.fs(15), PC["cyan"], anchor="r")

    def br_empty_msg(self, br):
        if br.tab == "fav":
            return T("Chưa có phim yêu thích. Bấm X ở một phim để thêm.")
        if br.tab == "yt":
            return T("Bấm A hoặc START để tìm video YouTube.")
        if br.tab == "search":
            return T("Bấm A hoặc START để gõ tên phim cần tìm.")
        return T("Không có phim nào.")

    def draw_yt_row(self, cv, it, x, y, w, h, sel):
        """Kieu YouTube: anh bia 16:9 ben trai (co thoi luong), ten phim 2 dong va ten kenh ben phai."""
        if sel:
            cv.rect(x - self.px(4), y - self.px(4), w + self.px(8), h + self.px(8), COL["sel"], self.px(12))
        cv.rect(x, y, w, h, PC["panel"], self.px(8))
        tw = h * 16 // 9
        img = self.thumb_get(it, tw, h)
        if img is not None:
            cv.image(img, x, y)
        else:
            cv.rect(x, y, tw, h, PC["ph"], self.px(8))
        if it.get("length"):
            lw = int(cv.measure(it["length"], self.fs(14), True)[0]) + self.px(12)
            cv.rect(x + tw - lw - self.px(6), y + h - self.px(28), lw, self.px(22), (0, 0, 0, 255), self.px(5))
            cv.text(x + tw - self.px(6) - lw // 2, y + h - self.px(25), it["length"], self.fs(14), PC["fg"], bold=True, anchor="c")
        tx, room = x + tw + self.px(16), w - tw - self.px(28)
        ty = y + self.px(14)
        for ln in cv.wrap(it["title"], self.fs(22), room, 2, True):
            cv.text(tx, ty, ln, self.fs(22), PC["fg"], bold=True); ty += self.px(30)
        sub = "  ·  ".join(s for s in (it.get("sub"), it.get("published")) if s)
        cv.text(tx, y + h - self.px(32), cv.fit(sub, self.fs(16), room), self.fs(16), PC["sub"])

    def draw_poster(self, cv, br, it, x, y, w, h, sel):
        if sel:
            cv.rect(x - self.px(4), y - self.px(4), w + self.px(8), h + self.px(8), COL["sel"], self.px(12))
        img = self.thumb_get(it, w, h)
        if img is not None:
            cv.image(img, x, y)
        else:
            cv.rect(x, y, w, h, PC["ph"], self.px(8))
            lines = cv.wrap(it["title"], self.fs(20), w - self.px(30), 4, True)
            ly = y + h // 2 - len(lines) * self.px(14) - self.px(10)
            for ln in lines:
                cv.text(x + w // 2, ly, ln, self.fs(20), PC["sub"], bold=True, anchor="c"); ly += self.px(28)
        # chu tren anh: lop mo doc o day + ten phim + nguon
        gh = self.px(100)
        cv.gradient(x, y + h - gh, w, gh, 0, 225)
        sub = it.get("sub") or it.get("tag") or ""
        sy = y + h - self.px(26)
        if sub:
            cv.text(x + self.px(10), sy, cv.fit(sub, self.fs(14), w - self.px(20)), self.fs(14), PC["tag"])
        lh = self.px(21)
        lines = cv.wrap(it["title"], self.fs(17), w - self.px(20), 2, True)
        ty = sy - self.px(4) - len(lines) * lh
        for ln in lines:
            cv.text(x + self.px(10), ty, ln, self.fs(17), PC["fg"], bold=True); ty += lh
        # huy hieu: nam (trai tren), MIEN PHI (phai tren), tim neu da thich
        yr = it.get("year")
        if yr:
            tw = int(cv.measure(yr, self.fs(13), True)[0]) + self.px(14)
            cv.rect(x + self.px(6), y + self.px(6), tw, self.px(22), (8, 10, 16, 255), self.px(6))
            cv.text(x + self.px(6) + tw // 2, y + self.px(9), yr, self.fs(13), PC["fg"], bold=True, anchor="c")
        badge = "YT" if it.get("yt") else "FREE"
        bt = int(cv.measure(badge, self.fs(12), True)[0]) + self.px(14)
        cv.rect(x + w - bt - self.px(6), y + self.px(6), bt, self.px(22), PC["cyan"], self.px(6))
        cv.text(x + w - self.px(6) - bt // 2, y + self.px(9), badge, self.fs(12), PC["cyan_txt"], bold=True, anchor="c")
        if self.is_fav(it):
            cv.icon("heart", x + w - self.px(30), y + self.px(34), self.px(24), PC["heart"])

    def help_screen(self):
        lines = [
            "Cách 1: chép file danh sách .m3u hoặc .m3u8 vào một trong các thư mục:",
            "  /mnt/SDCARD/GiaiTri/tv     (kênh TV)",
            "  /mnt/SDCARD/GiaiTri/phim   (phim: hiện trong Kênh TV > Kênh phim, Phim lẻ, Phim bộ)",
            "Cách 2: tạo file văn bản, mỗi dòng một danh sách:  Tên | https://link...",
            "  data/tv_links.txt  và  data/phim_links.txt  (trong thư mục Relax/GiaiTri)",
            "Danh sách M3U có group-title sẽ được chia theo nhóm (ví dụ Phim lẻ, Phim bộ).",
            "Có tvg-logo trong M3U thì Phim lẻ / Phim bộ hiện poster; nhóm tên có 'phim bộ', 'series', 'tập' vào Phim bộ.",
            "Mở lại mục là thấy danh sách mới.",
            "Chỉ thêm nguồn mà bạn có quyền xem.",
        ]
        m = Menu("THÊM KÊNH VÀ PHIM", [Row(l, "", None, kind="text") for l in lines], hint="B Quay lại")
        self.push(m)

    # ---- phat
    def play_list(self, items, idx, mode):
        self.plist, self.pidx, self.mode = items, idx, mode
        self.err_streak = 0
        self.play_current()

    def relay_url(self, url, ua=None):
        ext = ".m3u8" if ".m3u8" in url.lower() else (os.path.splitext(urllib.parse.urlsplit(url).path)[1] or ".mp4")
        if ua:
            if ext != ".m3u8" and "/manifest/" not in url:
                ext = ".mp4"  # googlevideo: duoi trong URL thuong la /videoplayback, ep .mp4 cho mpv
            return "http://127.0.0.1:%d/r/x%s?u=%s&ua=%s" % (PORT, ext, urllib.parse.quote(url, safe=""), urllib.parse.quote(ua, safe=""))
        return "http://127.0.0.1:%d/r/x%s?u=%s" % (PORT, ext, urllib.parse.quote(url, safe=""))

    def yt_fail(self, msg):
        """Loi phat YouTube: bao ly do cu the, dung phat (khong thu video ke tiep)."""
        if not self.playing:
            return
        self.toast(T(msg), 4)
        self.stop_play()

    def play_current(self):
        if not (0 <= self.pidx < len(self.plist)):
            return
        it = self.plist[self.pidx]
        if it.get("kh"):
            self.state["kh_last"] = it
            self.save_state()
        self.cur = it
        self.token += 1
        tok = self.token
        self.kh_vid = it["vid"] if it.get("kh") and it.get("vid") else None
        self.kh_saved_at = self.kh_started_at = time.time()
        self.resume_to = self.kh_resume_pos(self.kh_vid) if self.kh_vid else 0
        self.pos = self.dur = 0.0
        self.paused = False
        self.buffering = True
        self.playing = True
        self.screen_dirty = False
        self.ov_off(1)
        self.show_hud(6)
        self.toast(T("Đang mở: %s") % it["title"][:40], 4)

        def start(url, ua=None, audio=""):
            if tok != self.token:
                return
            if not url:
                self.on_error(T("Không tìm thấy file video")); return
            u = self.relay_url(url, ua) if url.startswith("http") else url
            log("play %s -> %s" % (it["title"][:40], "YouTube " + it.get("vid", "") if ua else url[:100]))   # khong ghi URL luong YouTube
            widget_status.write(HERE, "Giải trí", "Đang xem: " + it["title"][:60], "YouTube" if ua else "Thẻ / Archive")
            self.mpv.cmd("change-list", "audio-files", "clr", "")
            if audio:
                self.mpv.cmd("change-list", "audio-files", "append", self.relay_url(audio, ua))
            self.mpv.cmd("loadfile", u, "replace")
            self.mpv.set("pause", False)
        if it.get("yt") and it.get("vid"):
            def work(): return self.kh_link(it["vid"])

            def got(res):
                if tok != self.token:
                    return
                if isinstance(res, ytplay.PlayError):
                    log("youtube phat loi: %s [%s]" % (res, res.detail))
                    self.yt_fail(str(res)); return
                if isinstance(res, Exception):
                    log("youtube phat loi: %s" % type(res).__name__)
                    self.yt_fail("Không phát được video YouTube. Kiểm tra WiFi."); return
                log("youtube %s: %s %s" % (it["vid"], res.get("client", ""), res.get("quality", "")))
                start(res["url"], res["ua"], res.get("audio", ""))
            self.bg(work, got)
        elif it.get("archive") and not it.get("url"):
            def work(): return archive_url(it["archive"])
            self.bg(work, lambda res: start(None if isinstance(res, Exception) else res))
        else:
            start(it["url"])

    def step(self, d):
        if not self.plist:
            return
        if self.plist[self.pidx].get("kh"):        # phim: khong quay vong ve tap 1
            j = self.pidx + d
            if j < 0:
                return self.toast(T("Đây là tập đầu"), 2)
            if j >= len(self.plist):
                self.toast(T("Hết phim"), 3)
                return self.stop_play()
            self.pidx = j
            self.err_streak = 0
            return self.play_current()
        self.pidx = (self.pidx + d) % len(self.plist)
        self.err_streak = 0
        self.play_current()

    def stop_play(self):
        self.kh_save(force=True)
        self.kh_vid = None
        self.resume_to = 0
        self.playing = False
        self.token += 1
        self.mpv.cmd("stop")
        self.ov_off(2, 4, 3)
        self.toast_until = 0
        for b in self.stack:
            if isinstance(b, Browser) and b.kh and b.ep and b.items:
                self.kh_mark(b.items)
        self.screen_dirty = True

    def on_error(self, why):
        log("loi phat: %s (%s)" % (why, self.cur and self.cur["title"][:40]))
        if not self.playing:
            return
        self.err_streak += 1
        if self.mode == "tv" and self.err_streak <= 3 and len(self.plist) > 1:
            self.toast(T("Kênh lỗi, thử kênh kế tiếp..."), 2)
            self.pidx = (self.pidx + 1) % len(self.plist)
            self.play_current()
        else:
            self.toast(T("Không phát được. Thử mục khác."), 3)
            self.stop_play()

    def volume(self, d):
        v = max(0, min(130, int(self.state.get("volume", 80)) + d))
        self.state["volume"] = v
        self.mpv.set("volume", v)
        self.save_state()
        self.toast(T("Âm lượng %d") % v, 1.2)

    def seek(self, d):
        if self.mode == "vod":
            self.mpv.cmd("seek", d, "relative")
            self.show_hud(3)

    def toggle_pause(self):
        if self.mode == "vod":
            self.paused = not self.paused
            self.mpv.set("pause", self.paused)
            self.show_hud(4)

    def show_hud(self, secs=4):
        self.hud_until = time.time() + secs
        self.hud_dirty = True

    def quit(self):
        self.running = False
        self.mpv.cmd("quit", 0)

    # ---- phim bam
    def on_pad(self, name, st):
        if st == "up":
            return
        rep = st == "rep"
        self.last_input = time.time()
        if self.playing:
            if rep and name not in ("left", "right", "up", "down"):
                return
            return self.play_key(name)
        if not self.stack:
            return
        m = self.stack[-1]
        if isinstance(m, Keyboard):
            return self.kb_key(m, name, rep)
        if isinstance(m, Browser):
            return self.br_key(m, name, rep)
        if getattr(m, "reader", None):
            return self.rd_key(m, name, rep)
        n = len(m.rows)
        if self.grid_on(m) and name in ("up", "down", "left", "right"):
            cols = self.grid_cols()
            if name in ("up", "down"):
                nc = m.cur + (-cols if name == "up" else cols)
                if 0 <= nc < n: m.cur = nc
            elif n:
                m.cur = max(0, min(n - 1, m.cur + (-1 if name == "left" else 1)))
            self.screen_dirty = True
        elif name in ("up", "down"):
            d = -1 if name == "up" else 1
            for _ in range(n):
                m.cur = (m.cur + d) % n if n else 0
                if not n or m.rows[m.cur].kind != "text":
                    break
            self.screen_dirty = True
        elif name in ("left", "right", "l1", "r1", "l2", "r2"):
            m.cur = max(0, min(n - 1, m.cur + (-8 if name in ("left", "l1", "l2") else 8))) if n else 0
            self.screen_dirty = True
        elif name == "a" and not rep:
            if n and m.rows[m.cur].act:
                m.rows[m.cur].act()
        elif name in ("b", "menu") and not rep:
            if not self.pop():
                self.quit()

    def kb_key(self, kb, name, rep):
        if name == "up": kb.move(-1, 0)
        elif name == "down": kb.move(1, 0)
        elif name == "left": kb.move(0, -1)
        elif name == "right": kb.move(0, 1)
        elif name == "a" and not rep:
            act = kb.press()
            if act == "submit":
                self.kb_submit(kb); return
            if act == "lang":
                self.toggle_lang()
        elif name == "y": kb.backspace()
        elif name == "x" and not rep: kb.type_char(" ")
        elif name in ("l1", "r1") and not rep:
            kb.toggle_telex()
            self.state["telex"] = kb.telex_on
            self.save_state()
        elif name == "start" and not rep:
            self.kb_submit(kb); return
        elif name == "select" and not rep:
            self.toggle_lang(); return
        elif name in ("b", "menu") and not rep:
            self.pop(); return
        else:
            return
        self.screen_dirty = True

    def play_key(self, name):
        if name == "b" or name == "menu":
            self.stop_play(); return
        tv = self.mode == "tv"
        if name == "up":
            self.step(-1) if tv else self.volume(5)
        elif name == "down":
            self.step(1) if tv else self.volume(-5)
        elif name == "left":
            self.volume(-5) if tv else self.seek(-10)
        elif name == "right":
            self.volume(5) if tv else self.seek(10)
        elif name == "l1":
            self.step(-1)
        elif name == "r1":
            self.step(1)
        elif name == "l2":
            self.seek(-60)
        elif name == "r2":
            self.seek(60)
        elif name == "a":
            self.toggle_pause() if not tv else self.show_hud(5)
        elif name in ("y", "x", "start"):
            self.show_hud(5)

    def on_mpv(self, ev):
        e = ev.get("event")
        if e == "property-change":
            nm, val = ev.get("name"), ev.get("data")
            if nm == "time-pos" and val is not None:
                self.pos = float(val)
                self.kh_save()
            elif nm == "duration" and val: self.dur = float(val)
            elif nm == "pause": self.paused = bool(val)
            elif nm == "paused-for-cache": self.buffering = bool(val); self.hud_dirty = True
            elif nm == "eof-reached" and val and self.playing and self.mode == "vod":
                self.kh_done()
                self.step(1)
            elif nm in ("osd-width", "osd-height") and val:
                if nm == "osd-width" and int(val) != self.W:
                    self.W = int(val); self.k = self.H / 768.0; self.screen_dirty = True
                if nm == "osd-height" and int(val) != self.H:
                    self.H = int(val); self.k = self.H / 768.0; self.screen_dirty = True
        elif e == "file-loaded":
            if getattr(self, "resume_to", 0) > 0:
                self.mpv.cmd("seek", self.resume_to, "absolute")
                self.toast(T("Phát tiếp từ %s") % fmt_t(self.resume_to), 3)
                self.resume_to = 0
            self.err_streak = 0
            self.buffering = False
            self.hud_dirty = True
        elif e == "end-file":
            if ev.get("reason") == "error" and self.playing:
                self.on_error(ev.get("file_error") or "error")
        elif e == "shutdown":
            self.running = False

    # ---- ve
    def new_cv(self, w, h): return gfx.new_canvas(w, h)

    def draw_grid(self, cv, m):
        W, H = cv.w, cv.h
        pad = self.px(40)
        cv.clear(COL["bg"])
        cv.rect(0, 0, W, self.px(84), COL["panel"])
        cv.text(pad, self.px(24), T(m.title), self.fs(32), COL["sel"], bold=True)
        if m.note:
            cv.text(W - pad, self.px(34), T(m.note), self.fs(17), COL["sub"], anchor="r")
        top, bottom = self.px(100), H - self.px(64)
        cols = self.grid_cols()
        gap, ch = self.px(14), self.px(118)
        cw = (W - 2 * pad - gap * (cols - 1)) // cols
        rows_vis = max(1, (bottom - top) // (ch + gap))
        vis = rows_vis * cols
        if m.cur < m.top: m.top = (m.cur // cols) * cols
        if m.cur >= m.top + vis: m.top = ((m.cur // cols) - rows_vis + 1) * cols
        if m.loading:
            cv.text(W // 2, H // 2 - self.px(14), T("Đang tải danh sách..."), self.fs(26), COL["sub"], anchor="c")
        elif not m.rows:
            cv.text(W // 2, H // 2 - self.px(14), T(m.empty or "Trống"), self.fs(24), COL["sub"], anchor="c")
        for i in range(m.top, min(len(m.rows), m.top + vis)):
            r = m.rows[i]; k = i - m.top
            cx = pad + (k % cols) * (cw + gap)
            cy = top + (k // cols) * (ch + gap)
            sel = i == m.cur
            cv.rect(cx, cy, cw, ch, COL["sel"] if sel else COL["panel"], self.px(12))
            fgc = COL["seltxt"] if sel else COL["fg"]
            sbc = COL["seltxt"] if sel else COL["sub"]
            has_dot = bool(getattr(r, "url", None))
            if has_dot:
                cv.circle(cx + cw - self.px(16), cy + self.px(16), self.px(7), self.row_dot(r))
            tw = cw - self.px(24) - (self.px(24) if has_dot else 0)
            cv.text(cx + self.px(12), cy + self.px(14), cv.fit(T(r.label), self.fs(20), tw), self.fs(20), fgc, bold=sel)
            if r.sub:
                cv.text(cx + self.px(12), cy + self.px(50), cv.fit(T(r.sub), self.fs(15), cw - self.px(24)), self.fs(15), sbc)
        cv.rect(0, H - self.px(52), W, self.px(52), COL["panel"])
        cv.text(pad, H - self.px(38), T(m.hint), self.fs(18), COL["sub"])
        if m.rows and not m.loading:
            cv.text(W - pad, H - self.px(38), "%d/%d" % (m.cur + 1, len(m.rows)), self.fs(18), COL["sub"], anchor="r")

    def draw_menu(self, cv, m):
        if getattr(m, "reader", None):
            return self.draw_reader(cv, m)
        if getattr(m, "rows", None) and any(getattr(r, "url", None) for r in m.rows):
            m.note = self.probe_note(m)
        if self.grid_on(m):
            return self.draw_grid(cv, m)
        W, H = cv.w, cv.h
        pad = self.px(40)
        cv.clear(COL["bg"])
        cv.rect(0, 0, W, self.px(84), COL["panel"])
        cv.text(pad, self.px(24), T(m.title), self.fs(32), COL["sel"], bold=True)
        if m.note:
            cv.text(W - pad, self.px(34), T(m.note), self.fs(17), COL["sub"], anchor="r")
        top, rh = self.px(100), self.px(66)
        vis = max(1, (H - top - self.px(64)) // rh)
        if m.cur < m.top: m.top = m.cur
        if m.cur >= m.top + vis: m.top = m.cur - vis + 1
        if m.loading:
            cv.text(W // 2, H // 2 - self.px(14), T("Đang tải danh sách..."), self.fs(26), COL["sub"], anchor="c")
        elif not m.rows:
            cv.text(W // 2, H // 2 - self.px(14), T(m.empty or "Trống"), self.fs(24), COL["sub"], anchor="c")
        for i in range(m.top, min(len(m.rows), m.top + vis)):
            r = m.rows[i]
            y = top + (i - m.top) * rh
            if r.kind == "text":
                cv.text(pad, y + self.px(18), T(r.label), self.fs(20), COL["fg"]); continue
            sel = i == m.cur
            cv.rect(pad - self.px(10), y, W - 2 * pad + self.px(20), rh - self.px(8), COL["sel"] if sel else COL["panel"], self.px(12))
            fgc = COL["seltxt"] if sel else COL["fg"]
            sbc = COL["seltxt"] if sel else COL["sub"]
            has_dot = bool(getattr(r, "url", None))
            maxw = W - 2 * pad - self.px(40) - (self.px(220) if r.sub else 0) - (self.px(24) if has_dot else 0)
            lx = pad + (self.px(30) if has_dot else self.px(6))
            if has_dot:
                col = self.row_dot(r)
                cv.circle(pad + self.px(14), y + (rh - self.px(8)) // 2, self.px(7), col)
            cv.text(lx, y + self.px(14), cv.fit(T(r.label), self.fs(24), maxw), self.fs(24), fgc, bold=sel)
            if r.sub:
                cv.text(W - pad - self.px(6), y + self.px(19), cv.fit(T(r.sub), self.fs(17), self.px(300)), self.fs(17), sbc, anchor="r")
        if len(m.rows) > vis:
            bh = max(self.px(24), int((H - top - self.px(64)) * vis / len(m.rows)))
            by = top + int((H - top - self.px(64) - bh) * m.top / max(1, len(m.rows) - vis))
            cv.rect(W - self.px(14), by, self.px(6), bh, COL["line"], self.px(3))
        cv.rect(0, H - self.px(52), W, self.px(52), COL["panel"])
        cv.text(pad, H - self.px(38), T(m.hint), self.fs(18), COL["sub"])
        if m.rows and not m.loading:
            cv.text(W - pad, H - self.px(38), "%d/%d" % (m.cur + 1, len(m.rows)), self.fs(18), COL["sub"], anchor="r")

    def draw_kb(self, cv, kb):
        W, H = cv.w, cv.h
        pad = self.px(40)
        cv.clear(COL["bg"])
        cv.rect(0, 0, W, self.px(84), COL["panel"])
        cv.text(pad, self.px(24), T(kb.title), self.fs(32), COL["sel"], bold=True)
        fy = self.px(110)
        cv.rect(pad, fy, W - 2 * pad, self.px(64), COL["panel"], self.px(12))
        shown = kb.text + ("|" if int(time.time() * 2) % 2 == 0 else " ")
        cv.text(pad + self.px(18), fy + self.px(14), cv.fit(shown if kb.text else T("Gõ tên cần tìm..."), self.fs(30), W - 2 * pad - self.px(40) - self.px(170)),
                self.fs(30), COL["fg"] if kb.text else COL["sub"])
        cv.text(W - pad - self.px(18), fy + self.px(22), T("Telex BẬT") if kb.telex_on else T("Telex TẮT"), self.fs(20),
                COL["fg"] if kb.telex_on else COL["sub"], anchor="r")
        cell, gap = self.px(72), self.px(8)
        top = fy + self.px(92)
        for r, row in enumerate(Keyboard.ROWS):
            x0 = (W - len(row) * (cell + gap) + gap) // 2
            for c, ch in enumerate(row):
                sel = (r, c) == (kb.r, kb.c)
                x, y = x0 + c * (cell + gap), top + r * (cell + gap)
                cv.rect(x, y, cell, cell, COL["sel"] if sel else COL["panel"], self.px(12))
                cv.text(x + cell // 2, y + self.px(18), ch.upper(), self.fs(30), COL["seltxt"] if sel else COL["fg"], bold=sel, anchor="c")
        r = len(Keyboard.ROWS)
        widths = [self.px(150), self.px(260), self.px(150), self.px(210)]
        total = sum(widths) + gap * (len(widths) - 1)
        x = (W - total) // 2
        y = top + r * (cell + gap)
        for c, label in enumerate(Keyboard.labels()):
            sel = (r, c) == (kb.r, kb.c)
            cv.rect(x, y, widths[c], cell, COL["sel"] if sel else COL["panel"], self.px(12))
            cv.text(x + widths[c] // 2, y + self.px(21), cv.fit(label, self.fs(24), widths[c] - self.px(16)), self.fs(24),
                    COL["seltxt"] if sel else COL["fg"], bold=sel, anchor="c")
            x += widths[c] + gap
        cv.rect(0, H - self.px(52), W, self.px(52), COL["panel"])
        cv.text(pad, H - self.px(38), T(kb.hint), self.fs(18), COL["sub"])

    def render_screen(self):
        if not self.stack:
            return
        cv = self.new_cv(self.W, self.H)
        top = self.stack[-1]
        if isinstance(top, Keyboard):
            self.draw_kb(cv, top)
        elif isinstance(top, Browser):
            self.draw_browser(cv, top)
        else:
            self.draw_menu(cv, top)
        self.ov(1, 0, 0, cv)

    def render_hud(self):
        if not self.cur:
            return
        W = self.W
        cv = self.new_cv(W, self.px(70))
        cv.clear((0, 0, 0, 0))
        cv.rect(0, 0, W, self.px(70), COL["dim"])
        label = ("%d/%d  " % (self.pidx + 1, len(self.plist)) if self.mode == "tv" else "") + self.cur["title"]
        cv.text(self.px(28), self.px(16), cv.fit(label, self.fs(28), W - self.px(260)), self.fs(28), COL["fg"], bold=True)
        tag = T("TRỰC TIẾP") if self.mode == "tv" else ""
        if self.buffering:
            tag = T("Đang đệm...")
        if tag:
            cv.text(W - self.px(28), self.px(22), tag, self.fs(20), COL["sel"], anchor="r")
        self.ov(2, 0, 0, cv)
        self.render_bar()

    def render_bar(self):
        W = self.W
        h = self.px(78)
        cv = self.new_cv(W, h)
        cv.clear((0, 0, 0, 0))
        cv.rect(0, 0, W, h, COL["dim"])
        if self.mode == "vod":
            x0, x1, y = self.px(28), W - self.px(28), self.px(16)
            cv.rect(x0, y, x1 - x0, self.px(6), COL["line"], self.px(3))
            if self.dur > 0:
                cv.rect(x0, y, int((x1 - x0) * min(1.0, self.pos / self.dur)), self.px(6), COL["sel"], self.px(3))
            cv.text(x0, y + self.px(14), fmt_t(self.pos) + (" / " + fmt_t(self.dur) if self.dur else ""), self.fs(19), COL["fg"])
            hint = T("◀▶ Tua 10s   ▲▼ Âm lượng   A Dừng/Phát   L1 R1 Tập trước sau   B Danh sách").replace("◀▶", "<>").replace("▲▼", "^v")
        else:
            hint = T("Lên/Xuống Đổi kênh    Trái/Phải Âm lượng    L1 R1 Đổi kênh    B Danh sách")
        cv.text(W - self.px(28), self.px(40), cv.fit(hint, self.fs(17), W - self.px(300)), self.fs(17), COL["sub"], anchor="r")
        self.ov(4, 0, H_BAR(self), cv)

    def toast(self, txt, secs=2.2):
        self.toast_txt, self.toast_until = txt, time.time() + secs
        W = self.W
        cv = self.new_cv(W, self.px(60))
        cv.clear((0, 0, 0, 0))
        tw = min(W - self.px(60), int(cv.measure(gfx.clean(txt), self.fs(22))[0]) + self.px(50))
        x = (W - tw) // 2
        cv.rect(x, self.px(6), tw, self.px(46), (0, 0, 0, 210), self.px(23))
        cv.text(W // 2, self.px(15), cv.fit(txt, self.fs(22), tw - self.px(30)), self.fs(22), COL["fg"], anchor="c")
        self.ov(3, 0, self.H - self.px(150), cv)

    # ---- vong lap
    def tick(self):
        now = time.time()
        if self.toast_until and now > self.toast_until:
            self.toast_until = 0; self.ov_off(3)
        if not self.playing and self.stack and isinstance(self.stack[-1], Browser) and self.stack[-1].kh:
            self.kh_hover(self.stack[-1], now)
        if self.playing:
            if self.hud_until and now > self.hud_until:
                self.hud_until = 0; self.ov_off(2, 4)
            elif self.hud_until:
                if self.hud_dirty:
                    self.hud_dirty = False; self.render_hud()
                elif self.mode == "vod" and now - self.last_bar > 0.9:
                    self.last_bar = now; self.render_bar()
        elif self.stack and isinstance(self.stack[-1], Browser) and (
                (self.stack[-1].load_at and now >= self.stack[-1].load_at) or (self._thumb_flush and now - self._thumb_t > 0.3)):
            br = self.stack[-1]
            if br.load_at and now >= br.load_at:
                br.load_at = 0; self.br_load(br)
            if self._thumb_flush and now - self._thumb_t > 0.3:
                self._thumb_flush = False; self._thumb_t = now; self.screen_dirty = True
            if self.screen_dirty:
                self.screen_dirty = False; self.render_screen()
        elif self.screen_dirty or (self.stack and isinstance(self.stack[-1], Keyboard) and now - self.last_kb > 0.5):
            self.screen_dirty = False; self.last_kb = now; self.render_screen()

    def start(self):
        if not self.mpv.connect(20):
            log("khong ket noi duoc mpv"); return 4
        for i, n in enumerate(("time-pos", "duration", "pause", "paused-for-cache", "eof-reached", "osd-width", "osd-height"), 1):
            self.mpv.observe(i, n)
        self.mpv.set("volume", int(self.state.get("volume", 80)))
        time.sleep(0.15)
        for ev in self.mpv.read():
            self.on_mpv(ev)
        self.sources = load_sources()
        if not self.dry:
            self.kh_store()
            threading.Thread(target=self.kh_warmup, daemon=True).start()   # tai san ngay tu luc chay intro
            try:
                self.run_intro()
            except Exception as e:
                import traceback
                log("intro loi: %r\n%s" % (e, traceback.format_exc()))
        self.stack = [self.home()]
        self.screen_dirty = True
        return self.loop()

    # ------------------------------------------------ intro (giong TikTok)
    def run_intro(self):
        log("intro: bat dau (%dx%d)" % (self.W, self.H))
        self.intro_bg()
        self.pad.open()            # mo tay cam truoc, de khong bo lo nut bam trong luc intro
        t0 = time.time()
        while True:
            t = time.time() - t0
            if t >= INTRO_SECS:
                break
            self.intro_frame(t)
            self.pad.read()        # rut het su kien (intro chi chay, khong xu ly nut)
            time.sleep(0.09)
        self.ov_off(41, 40)
        log("intro: xong sau %.1fs" % (time.time() - t0))
        for ev in self.mpv.read():
            self.on_mpv(ev)

    def intro_bg(self):
        W, H = self.W, self.H
        cv = self.new_cv(W, H)
        for y in range(0, H, 4):
            t = y / float(H)
            cv.rect(0, y, W, 4, (int(6 + 14 * (1 - t)), int(6 + 10 * (1 - t)), int(12 + 26 * (1 - t)), 255))
        self.ov(40, 0, 0, cv)

    def _intro_icon(self, w, h):
        cache = getattr(self, "_icon_cache", None)
        if cache is None:
            cache = self._icon_cache = {}
        if (w, h) not in cache:
            try:
                with open(INTRO_LOGO, "rb") as f:
                    cache[(w, h)] = gfx.load_image(f.read(), w, h)
            except Exception as e:
                log("intro: khong doc duoc icon: %r" % (e,))
                cache[(w, h)] = None
        return cache[(w, h)]

    def intro_frame(self, t):
        W, H, px = self.W, self.H, self.px
        ch = px(460)
        cv = self.new_cv(W, ch)
        cv.clear((0, 0, 0, 0))
        f = min(1.0, t / 0.8) * (1.0 if t < INTRO_SECS - 0.5 else max(0.0, (INTRO_SECS - t) / 0.5))
        cx = W // 2
        jit = max(0.0, 1.0 - t / 1.4)
        off = px(3) + int(px(14) * jit)
        def col(c): return (int(c[0] * f), int(c[1] * f), int(c[2] * f), 255)
        iw = px(260); ih = iw * 3 // 4
        iy = px(10)
        img = self._intro_icon(iw, ih)
        if img is not None:
            x0 = cx - iw // 2
            cv.image(cv.tint(img, col(INTRO_ACC2)), x0 - off, iy - off)
            cv.image(cv.tint(img, col(INTRO_ACC)), x0 + off, iy + off)
            cv.image(img if f >= 0.999 else cv.tint(img, col((255, 255, 255))), x0, iy)
        # tieu de la anh PNG render san (tach mau bang cach nhan mau)
        ty = iy + ih + px(12)
        tw, th_ = px(287), px(87)
        tx = cx - tw // 2
        tp = os.path.join(HERE, "assets", "title_giaitri.png")
        cv.image_tinted(tp, tx - off, ty - off, tw, th_, col(INTRO_ACC2))
        cv.image_tinted(tp, tx + off, ty + off, tw, th_, col(INTRO_ACC))
        cv.image_tinted(tp, tx, ty, tw, th_, col((255, 255, 255)))
        # thanh tien trinh (chu nho hien bang OSD cua mpv, khong ve tren overlay)
        pw = px(420); py = ty + th_ + px(50)     # thanh tien trinh ngay duoi tieu de (khong con thanh song)
        cv.rect(cx - pw // 2, py, pw, px(8), (int(60 * f), int(60 * f), int(72 * f), 255), radius=px(4))
        cv.rect(cx - pw // 2, py, int(pw * min(1.0, t / INTRO_SECS)), px(8), col(INTRO_ACC), radius=px(4))
        # phu de la anh PNG render san
        sub_w, sub_h = px(449), px(37)
        cv.image_tinted(os.path.join(HERE, "assets", "subtitle.png"), cx - sub_w // 2, py + px(26), sub_w, sub_h, col((255, 255, 255)))
        self.ov(41, 0, (H - ch) // 2, cv)

    def loop(self):
        while self.running:
            rl = [self.wake_r]
            if self.mpv.alive: rl.append(self.mpv.fileno())
            pf = self.pad.fileno()
            if pf >= 0: rl.append(pf)
            try:
                select.select(rl, [], [], 0.04)
            except Exception:
                pass
            try: os.read(self.wake_r, 4096)
            except Exception: pass
            while True:
                try: fn = self.q.get_nowait()
                except queue.Empty: break
                try: fn()
                except Exception as e: log("task loi: %r" % (e,))
            for ev in self.mpv.read():
                try: self.on_mpv(ev)
                except Exception as e: log("mpv ev loi: %r" % (e,))
            if not self.mpv.alive:
                log("mpv da dong"); return 0 if not self.running else 3
            for n, st in self.pad.read() + self.pad.repeats():
                try: self.on_pad(n, st)
                except Exception:
                    import traceback; log("pad loi: " + traceback.format_exc())
            try: self.tick()
            except Exception:
                import traceback; log("tick loi: " + traceback.format_exc())
        return 0


def H_BAR(app):
    return app.H - app.px(78)


def dry_run(outdir):
    """Ve thu cac man hinh ra PNG (khong can mpv) de kiem tra giao dien tren may tinh."""
    os.makedirs(outdir, exist_ok=True)
    gfx.init_backend(prefer=os.environ.get("GIAITRI_BACKEND"), probe=False)
    app = App("/nonexistent", dry=True)
    app.sources = load_sources()
    h = app.home(); h.cur = 1
    cv = app.new_cv(app.W, app.H); app.draw_menu(cv, h); cv.save_png(os.path.join(outdir, "1_home.png"))
    app.open_sources("tv"); m = app.stack[-1]; m.cur = 2
    cv = app.new_cv(app.W, app.H); app.draw_menu(cv, m); cv.save_png(os.path.join(outdir, "2_nguon_tv.png"))
    items = [{"title": "VTV%d HD - Kênh thời sự quốc gia" % i, "url": "http://x/%d.m3u8" % i, "group": "Tin tức"} for i in range(1, 25)]
    ml = Menu("TẤT CẢ", [], hint="A Phát    B Quay lại"); app.fill_list(ml, items, "tv", {}); ml.cur = 9
    cv = app.new_cv(app.W, app.H); app.draw_menu(cv, ml); cv.save_png(os.path.join(outdir, "3_kenh.png"))
    app.help_screen(); cv = app.new_cv(app.W, app.H); app.draw_menu(cv, app.stack[-1]); cv.save_png(os.path.join(outdir, "4_help.png"))
    app.stack = app.stack[:1]; app.settings_screen(); cv = app.new_cv(app.W, app.H); app.draw_menu(cv, app.stack[-1]); cv.save_png(os.path.join(outdir, "6_cai_dat.png"))
    app.state["layout"] = "grid"; ml.cur = 9
    cv = app.new_cv(app.W, app.H); app.draw_menu(cv, ml); cv.save_png(os.path.join(outdir, "7_kenh_luoi.png"))
    app.stack = app.stack[:1]
    br = Browser("le"); app.stack.append(br)
    br.srcs = app.poster_sources("le")
    br.items = [{"title": "Phim thử số %d" % i, "archive": "x%d" % i, "year": "19%02d" % (30 + i), "sub": "Internet Archive", "tag": "Internet Archive"} for i in range(1, 30)]
    br.total = 1200; br.cur = 2
    cv = app.new_cv(app.W, app.H); app.draw_browser(cv, br); cv.save_png(os.path.join(outdir, "8_poster.png"))
    kb = Keyboard("TÌM PHIM", lambda q: None); kb.text = "nosferatu"; kb.r, kb.c = 2, 3
    cv = app.new_cv(app.W, app.H); app.draw_kb(cv, kb); cv.save_png(os.path.join(outdir, "5_ban_phim.png"))
    return 0


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--dry":
        sys.exit(dry_run(sys.argv[2]))
    sock = sys.argv[1] if len(sys.argv) > 1 else "/tmp/giaitri_mpv.sock"
    lookup = socket.getaddrinfo      # thu IPv4 truoc: mang nha co IPv6 hong lam moi yeu cau cho rat lau
    socket.getaddrinfo = lambda *a, **k: sorted(lookup(*a, **k), key=lambda r: r[0] != socket.AF_INET)
    be = gfx.init_backend()
    log("gfx backend: %s probe_errors=%s" % (gfx.BACKEND_NAME, gfx.PROBE_ERR))
    if be is None:
        log("khong co backend ve (pygame/Pillow)"); sys.exit(3)
    app = App(sock)
    try:
        rc = app.start()
    except KeyboardInterrupt:
        rc = 0
    except Exception:
        import traceback; log("FATAL: " + traceback.format_exc()); rc = 3
    try:
        if rc == 0: app.mpv.cmd("quit", 0)
    except Exception:
        pass
    sys.exit(rc)


if __name__ == "__main__":
    main()
