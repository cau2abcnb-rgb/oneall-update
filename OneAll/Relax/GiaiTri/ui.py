# -*- coding: utf-8 -*-
"""Giai tri - xem kenh TV va phim tren One All (Trimui Brick / Brick Pro).

mpv phat video, giao dien duoc ve bang Python (gfx.py cua chinh Giai tri) roi day vao mpv qua overlay-add.
Nguon: danh sach kenh cong khai (iptv-org), phim mien phi hop phap (Internet Archive) va danh sach M3U cua ban.
"""
import os, sys, re, io, json, time, queue, select, hashlib, threading, unicodedata, urllib.request, urllib.parse, ssl

HERE = os.path.dirname(os.path.abspath(__file__))
# v1.4.6: Giai tri tu chua du thu (gfx, pad, mpvipc, font, pygame), KHONG dung chung voi TikTokLite
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import gfx                      # noqa: E402
from pad import Pad             # noqa: E402
from mpvipc import Mpv          # noqa: E402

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
PROBE_WORKERS = 6                    # so luong kiem tra song song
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
    out, title, group = [], "", ""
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
        elif s.startswith("#EXTGRP:"):
            group = s[8:].strip()
        elif s.startswith("#"):
            continue
        elif re.match(r"^(https?|rtmp|rtsp)://", s, re.I) or s.startswith("/"):
            out.append({"title": title or os.path.basename(s) or s, "url": s, "group": group})
            title, group = "", ""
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
    res = {"tv": [], "phim": []}
    try:
        with open(os.path.join(HERE, "sources.json"), encoding="utf-8") as f:
            base = json.load(f)
    except Exception as e:
        log("sources.json: %r" % (e,)); base = {}
    for k in res:
        for s in base.get(k, []):
            res[k].append(dict(s))
    for k in res:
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


def archive_query(q):
    ws = words_of(q)
    if not ws:
        return None
    return ARCHIVE_SCOPE + " AND title:(" + " AND ".join(ws) + ")"


def filter_items(items, q):
    ws = words_of(q)
    return [it for it in items if all(w in norm(it["title"]) for w in ws)] if ws else []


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
    SPECIAL = ["Xóa", "Dấu cách", "Tìm"]

    def __init__(self, title, on_submit, hint="A Nhập    Y Xóa    X Dấu cách    START Tìm    B Hủy"):
        self.title, self.on_submit, self.hint = title, on_submit, hint
        self.text = ""
        self.r, self.c = 1, 0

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
            if self.c == 0: self.text = self.text[:-1]
            elif self.c == 1: self.text = (self.text + " ")[:40]
            else: return "submit"
        else:
            self.text = (self.text + self.ROWS[self.r][self.c])[:40]
        return None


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
        try:
            with open(os.path.join(DATA, "state.json"), encoding="utf-8") as f:
                self.state.update(json.load(f))
        except Exception:
            pass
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
        return "Hoạt động %d  ·  Lỗi %d  ·  Đang kiểm tra %d" % (ok, bad, wait)

    def save_state(self):
        try:
            os.makedirs(DATA, exist_ok=True)
            with open(os.path.join(DATA, "state.json"), "w", encoding="utf-8") as f:
                json.dump(self.state, f)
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

    def home(self):
        rows = [
            Row("Kênh TV", "Kênh Việt Nam, tin tức, thể thao, thiếu nhi, phim...", lambda: self.open_sources("tv")),
            Row("Phim", "Phim lẻ, phim bộ, hoạt hình, tài liệu", lambda: self.open_sources("phim")),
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
            Row("Quay lại", "", self.pop),
        ]

    def settings_screen(self):
        m = Menu("CÀI ĐẶT", [], hint="A Chọn    B Quay lại")
        m.rows = self._layout_rows(m)
        self.push(m)

    def _toggle_layout(self, m):
        self.state["layout"] = "list" if self.state.get("layout", "list") == "grid" else "grid"
        self.save_state(); m.rows = self._layout_rows(m); self.screen_dirty = True
        self.toast("Đã đổi sang " + ("lưới" if self.state["layout"] == "grid" else "danh sách"))

    def _toggle_probe(self, m):
        self.state["probe"] = not self.probe_on()
        self.save_state(); m.rows = self._layout_rows(m); self.screen_dirty = True
        self.toast("Tự kiểm tra kênh: " + ("bật" if self.probe_on() else "tắt"))
        if self.probe_on():
            self.start_probes([{"url": r.url} for r in self.sources_rows_all() if getattr(r, "url", None)])

    def sources_rows_all(self):
        return [r for mm in self.stack for r in getattr(mm, "rows", [])]

    def _cycle_cols(self, m):
        c = self.grid_cols()
        self.state["cols"] = 2 if c >= 4 else c + 1
        self.save_state(); m.rows = self._layout_rows(m); self.screen_dirty = True
        self.toast("Lưới %d cột" % self.state["cols"])

    def open_sources(self, kind):
        rows = []
        if kind == "phim":
            rows.append(Row("Tìm phim", "Gõ tên phim", lambda: self.open_kb("TÌM PHIM", self.search_phim), kind="search"))
        else:
            rows.append(Row("Tìm kênh", "Gõ tên kênh", lambda: self.open_kb("TÌM KÊNH", self.search_tv), kind="search"))
        for s in self.sources[kind]:
            tag = "của bạn" if s.get("user") else ("Internet Archive" if s.get("archive") else "kênh công khai")
            rows.append(Row(s["name"], tag, (lambda s=s: self.open_source(kind, s))))
        title = "KÊNH TV" if kind == "tv" else "PHIM"
        m = Menu(title, rows, hint="A Mở    B Quay lại", empty="Chưa có nguồn nào.")
        self.push(m)

    # ---- tim kiem
    def open_kb(self, title, on_submit):
        self.push(Keyboard(title, on_submit))

    def kb_submit(self, kb):
        q = kb.text.strip()
        if not words_of(q):
            self.toast("Gõ ít nhất một chữ hoặc số"); return
        self.pop()
        kb.on_submit(q)

    def result_menu(self, title):
        m = Menu(title, [], hint="A Phát    B Quay lại", empty="Không thấy kết quả.")
        m.loading = True
        self.push(m)
        return m

    def search_phim(self, q):
        m = self.result_menu("TÌM PHIM: " + q)
        self.token += 1
        tok = self.token
        aq = archive_query(q)
        srcs = [s for s in self.sources["phim"] if not s.get("archive")]

        def work():
            mine, note = [], ""
            for s in srcs:
                try:
                    its, _ = load_m3u_source(s)
                    mine += [dict(it, sub="của bạn") for it in filter_items(its, q)]
                except Exception as e:
                    log("tim trong %s loi: %r" % (s.get("name"), e))
            arch, err = [], None
            try:
                arch = archive_search(aq, 1)
            except Exception as e:
                err = e; log("tim archive loi: %r" % (e,))
            return mine, arch, err

        def done(res):
            if tok != self.token or m not in self.stack:
                return
            m.loading = False
            if isinstance(res, Exception):
                m.empty = "Không tìm được. Kiểm tra WiFi rồi thử lại."
            else:
                mine, arch, err = res
                if err and not mine:
                    m.empty = "Không kết nối được kho phim. Kiểm tra WiFi."
                elif err:
                    m.note = "Kho phim không phản hồi"
                self.fill_list(m, mine + arch, "phim", {"archive": aq, "n": len(arch)})
            self.screen_dirty = True
        self.bg(work, done)

    def search_tv(self, q):
        m = self.result_menu("TÌM KÊNH: " + q)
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
            m.rows = [Row("Tất cả", "%d mục" % len(items), (lambda: self.show_items(m.title, items, kind, src)))]
            for g in groups:
                sub = [x for x in items if x.get("group") == g]
                m.rows.append(Row(g, "%d mục" % len(sub), (lambda g=g, sub=sub: self.show_items(g.upper(), sub, kind, src))))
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
                        self.toast("Kênh này đang lỗi, vẫn thử phát")
                    self.play_list(items, i, mode)
                r.act = act
            m.rows.append(r)
        if kind == "tv":
            self.start_probes(items)
        if not src.get("archive") and len(items) > 25 and not getattr(m, "filtered", False):
            def ask():
                def go(q):
                    sub = filter_items(items, q)
                    fm = Menu(m.title + " · " + q, [], hint="A Phát    B Quay lại", empty="Không thấy kết quả.")
                    fm.filtered = True
                    self.fill_list(fm, sub, kind, src)
                    self.push(fm)
                self.open_kb("TÌM TRONG DANH SÁCH", go)
            m.rows.insert(0, Row("Tìm trong danh sách này", "%d mục" % len(items), ask, kind="search"))
            m.cur = 1
        if src.get("archive") and src.get("n", len(items)) >= 60:
            m.page = getattr(m, "page", 1)

            def more():
                m.page += 1
                self.toast("Đang tải thêm...")

                def work(): return archive_search(src["archive"], m.page)

                def done(res):
                    if isinstance(res, Exception) or not res:
                        self.toast("Hết danh sách"); return
                    items.extend(res)
                    base = len(items) - len(res)
                    m.rows = m.rows[:-1] + [Row(it["title"], it.get("sub", ""), (lambda i=base + j: self.play_list(items, i, "vod")))
                                            for j, it in enumerate(res)]
                    m.rows.append(Row("Tải thêm...", "", more, kind="more"))
                    self.screen_dirty = True
                self.bg(work, done)
            m.rows.append(Row("Tải thêm...", "", more, kind="more"))

    def help_screen(self):
        lines = [
            "Cách 1: chép file danh sách .m3u hoặc .m3u8 vào một trong các thư mục:",
            "  /mnt/SDCARD/GiaiTri/tv     (kênh TV)",
            "  /mnt/SDCARD/GiaiTri/phim   (phim)",
            "Cách 2: tạo file văn bản, mỗi dòng một danh sách:  Tên | https://link...",
            "  data/tv_links.txt  và  data/phim_links.txt  (trong thư mục Relax/GiaiTri)",
            "Danh sách M3U có group-title sẽ được chia theo nhóm (ví dụ Phim lẻ, Phim bộ).",
            "Mở lại mục Kênh TV hoặc Phim là thấy danh sách mới.",
            "Chỉ thêm nguồn mà bạn có quyền xem.",
        ]
        m = Menu("THÊM KÊNH VÀ PHIM", [Row(l, "", None, kind="text") for l in lines], hint="B Quay lại")
        self.push(m)

    # ---- phat
    def play_list(self, items, idx, mode):
        self.plist, self.pidx, self.mode = items, idx, mode
        self.err_streak = 0
        self.play_current()

    def relay_url(self, url):
        ext = ".m3u8" if ".m3u8" in url.lower() else (os.path.splitext(urllib.parse.urlsplit(url).path)[1] or ".mp4")
        return "http://127.0.0.1:%d/r/x%s?u=%s" % (PORT, ext, urllib.parse.quote(url, safe=""))

    def play_current(self):
        if not (0 <= self.pidx < len(self.plist)):
            return
        it = self.plist[self.pidx]
        self.cur = it
        self.token += 1
        tok = self.token
        self.pos = self.dur = 0.0
        self.paused = False
        self.buffering = True
        self.playing = True
        self.screen_dirty = False
        self.ov_off(1)
        self.show_hud(6)
        self.toast("Đang mở: " + it["title"][:40], 4)

        def start(url):
            if tok != self.token:
                return
            if not url:
                self.on_error("Không tìm thấy file video"); return
            u = self.relay_url(url) if url.startswith("http") else url
            log("play %s -> %s" % (it["title"][:40], url[:100]))
            self.mpv.cmd("loadfile", u, "replace")
            self.mpv.set("pause", False)
        if it.get("archive") and not it.get("url"):
            def work(): return archive_url(it["archive"])
            self.bg(work, lambda res: start(None if isinstance(res, Exception) else res))
        else:
            start(it["url"])

    def step(self, d):
        if not self.plist:
            return
        self.pidx = (self.pidx + d) % len(self.plist)
        self.err_streak = 0
        self.play_current()

    def stop_play(self):
        self.playing = False
        self.token += 1
        self.mpv.cmd("stop")
        self.ov_off(2, 4, 3)
        self.toast_until = 0
        self.screen_dirty = True

    def on_error(self, why):
        log("loi phat: %s (%s)" % (why, self.cur and self.cur["title"][:40]))
        if not self.playing:
            return
        self.err_streak += 1
        if self.mode == "tv" and self.err_streak <= 3 and len(self.plist) > 1:
            self.toast("Kênh lỗi, thử kênh kế tiếp...", 2)
            self.pidx = (self.pidx + 1) % len(self.plist)
            self.play_current()
        else:
            self.toast("Không phát được. Thử mục khác.", 3)
            self.stop_play()

    def volume(self, d):
        v = max(0, min(130, int(self.state.get("volume", 80)) + d))
        self.state["volume"] = v
        self.mpv.set("volume", v)
        self.save_state()
        self.toast("Âm lượng %d" % v, 1.2)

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
        if self.playing:
            if rep and name not in ("left", "right", "up", "down"):
                return
            return self.play_key(name)
        if not self.stack:
            return
        m = self.stack[-1]
        if isinstance(m, Keyboard):
            return self.kb_key(m, name, rep)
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
            if kb.press() == "submit":
                self.kb_submit(kb); return
        elif name == "y": kb.text = kb.text[:-1]
        elif name == "x" and not rep: kb.text = (kb.text + " ")[:40]
        elif name == "start" and not rep:
            self.kb_submit(kb); return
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
            if nm == "time-pos" and val is not None: self.pos = float(val)
            elif nm == "duration" and val: self.dur = float(val)
            elif nm == "pause": self.paused = bool(val)
            elif nm == "paused-for-cache": self.buffering = bool(val); self.hud_dirty = True
            elif nm == "eof-reached" and val and self.playing and self.mode == "vod":
                self.step(1)
            elif nm in ("osd-width", "osd-height") and val:
                if nm == "osd-width" and int(val) != self.W:
                    self.W = int(val); self.k = self.H / 768.0; self.screen_dirty = True
                if nm == "osd-height" and int(val) != self.H:
                    self.H = int(val); self.k = self.H / 768.0; self.screen_dirty = True
        elif e == "file-loaded":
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
        cv.text(pad, self.px(24), m.title, self.fs(32), COL["sel"], bold=True)
        if m.note:
            cv.text(W - pad, self.px(34), m.note, self.fs(17), COL["sub"], anchor="r")
        top, bottom = self.px(100), H - self.px(64)
        cols = self.grid_cols()
        gap, ch = self.px(14), self.px(118)
        cw = (W - 2 * pad - gap * (cols - 1)) // cols
        rows_vis = max(1, (bottom - top) // (ch + gap))
        vis = rows_vis * cols
        if m.cur < m.top: m.top = (m.cur // cols) * cols
        if m.cur >= m.top + vis: m.top = ((m.cur // cols) - rows_vis + 1) * cols
        if m.loading:
            cv.text(W // 2, H // 2 - self.px(14), "Đang tải danh sách...", self.fs(26), COL["sub"], anchor="c")
        elif not m.rows:
            cv.text(W // 2, H // 2 - self.px(14), m.empty or "Trống", self.fs(24), COL["sub"], anchor="c")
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
            cv.text(cx + self.px(12), cy + self.px(14), cv.fit(r.label, self.fs(20), tw), self.fs(20), fgc, bold=sel)
            if r.sub:
                cv.text(cx + self.px(12), cy + self.px(50), cv.fit(r.sub, self.fs(15), cw - self.px(24)), self.fs(15), sbc)
        cv.rect(0, H - self.px(52), W, self.px(52), COL["panel"])
        cv.text(pad, H - self.px(38), m.hint, self.fs(18), COL["sub"])
        if m.rows and not m.loading:
            cv.text(W - pad, H - self.px(38), "%d/%d" % (m.cur + 1, len(m.rows)), self.fs(18), COL["sub"], anchor="r")

    def draw_menu(self, cv, m):
        if getattr(m, "rows", None) and any(getattr(r, "url", None) for r in m.rows):
            m.note = self.probe_note(m)
        if self.grid_on(m):
            return self.draw_grid(cv, m)
        W, H = cv.w, cv.h
        pad = self.px(40)
        cv.clear(COL["bg"])
        cv.rect(0, 0, W, self.px(84), COL["panel"])
        cv.text(pad, self.px(24), m.title, self.fs(32), COL["sel"], bold=True)
        if m.note:
            cv.text(W - pad, self.px(34), m.note, self.fs(17), COL["sub"], anchor="r")
        top, rh = self.px(100), self.px(66)
        vis = max(1, (H - top - self.px(64)) // rh)
        if m.cur < m.top: m.top = m.cur
        if m.cur >= m.top + vis: m.top = m.cur - vis + 1
        if m.loading:
            cv.text(W // 2, H // 2 - self.px(14), "Đang tải danh sách...", self.fs(26), COL["sub"], anchor="c")
        elif not m.rows:
            cv.text(W // 2, H // 2 - self.px(14), m.empty or "Trống", self.fs(24), COL["sub"], anchor="c")
        for i in range(m.top, min(len(m.rows), m.top + vis)):
            r = m.rows[i]
            y = top + (i - m.top) * rh
            if r.kind == "text":
                cv.text(pad, y + self.px(18), r.label, self.fs(20), COL["fg"]); continue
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
            cv.text(lx, y + self.px(14), cv.fit(r.label, self.fs(24), maxw), self.fs(24), fgc, bold=sel)
            if r.sub:
                cv.text(W - pad - self.px(6), y + self.px(19), cv.fit(r.sub, self.fs(17), self.px(300)), self.fs(17), sbc, anchor="r")
        if len(m.rows) > vis:
            bh = max(self.px(24), int((H - top - self.px(64)) * vis / len(m.rows)))
            by = top + int((H - top - self.px(64) - bh) * m.top / max(1, len(m.rows) - vis))
            cv.rect(W - self.px(14), by, self.px(6), bh, COL["line"], self.px(3))
        cv.rect(0, H - self.px(52), W, self.px(52), COL["panel"])
        cv.text(pad, H - self.px(38), m.hint, self.fs(18), COL["sub"])
        if m.rows and not m.loading:
            cv.text(W - pad, H - self.px(38), "%d/%d" % (m.cur + 1, len(m.rows)), self.fs(18), COL["sub"], anchor="r")

    def draw_kb(self, cv, kb):
        W, H = cv.w, cv.h
        pad = self.px(40)
        cv.clear(COL["bg"])
        cv.rect(0, 0, W, self.px(84), COL["panel"])
        cv.text(pad, self.px(24), kb.title, self.fs(32), COL["sel"], bold=True)
        fy = self.px(110)
        cv.rect(pad, fy, W - 2 * pad, self.px(64), COL["panel"], self.px(12))
        shown = kb.text + ("|" if int(time.time() * 2) % 2 == 0 else " ")
        cv.text(pad + self.px(18), fy + self.px(14), cv.fit(shown if kb.text else "Gõ tên cần tìm...", self.fs(30), W - 2 * pad - self.px(40)),
                self.fs(30), COL["fg"] if kb.text else COL["sub"])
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
        widths = [self.px(170), self.px(300), self.px(170)]
        total = sum(widths) + gap * 2
        x = (W - total) // 2
        y = top + r * (cell + gap)
        for c, label in enumerate(Keyboard.SPECIAL):
            sel = (r, c) == (kb.r, kb.c)
            cv.rect(x, y, widths[c], cell, COL["sel"] if sel else COL["panel"], self.px(12))
            cv.text(x + widths[c] // 2, y + self.px(21), label, self.fs(24), COL["seltxt"] if sel else COL["fg"], bold=sel, anchor="c")
            x += widths[c] + gap
        cv.rect(0, H - self.px(52), W, self.px(52), COL["panel"])
        cv.text(pad, H - self.px(38), kb.hint, self.fs(18), COL["sub"])

    def render_screen(self):
        if not self.stack:
            return
        cv = self.new_cv(self.W, self.H)
        top = self.stack[-1]
        if isinstance(top, Keyboard):
            self.draw_kb(cv, top)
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
        tag = "TRỰC TIẾP" if self.mode == "tv" else ""
        if self.buffering:
            tag = "Đang đệm..."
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
            hint = "◀▶ Tua 10s   ▲▼ Âm lượng   A Dừng/Phát   L1 R1 Tập trước sau   B Danh sách".replace("◀▶", "<>").replace("▲▼", "^v")
        else:
            hint = "Lên/Xuống Đổi kênh    Trái/Phải Âm lượng    L1 R1 Đổi kênh    B Danh sách"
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
        if self.playing:
            if self.hud_until and now > self.hud_until:
                self.hud_until = 0; self.ov_off(2, 4)
            elif self.hud_until:
                if self.hud_dirty:
                    self.hud_dirty = False; self.render_hud()
                elif self.mode == "vod" and now - self.last_bar > 0.9:
                    self.last_bar = now; self.render_bar()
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
        self.stack = [self.home()]
        self.screen_dirty = True
        return self.loop()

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
    kb = Keyboard("TÌM PHIM", lambda q: None); kb.text = "nosferatu"; kb.r, kb.c = 2, 3
    cv = app.new_cv(app.W, app.H); app.draw_kb(cv, kb); cv.save_png(os.path.join(outdir, "5_ban_phim.png"))
    return 0


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--dry":
        sys.exit(dry_run(sys.argv[2]))
    sock = sys.argv[1] if len(sys.argv) > 1 else "/tmp/giaitri_mpv.sock"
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
