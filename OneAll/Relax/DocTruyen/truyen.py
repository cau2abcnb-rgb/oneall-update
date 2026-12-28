# -*- coding: utf-8 -*-
"""Doc truyen chu: offline (.txt/.epub tren the) va online (Wikisource tieng Viet, tac pham tu do)."""
import bisect, collections, html, json, os, posixpath, re, ssl, threading, time
import unicodedata, urllib.error, urllib.parse, urllib.request, zipfile, zlib
import gfx

API = "https://vi.wikisource.org/w/api.php?"
OFFLINE = "Không kết nối được mạng. Kiểm tra WiFi rồi thử lại."
HERE = os.path.dirname(os.path.abspath(__file__))
CA = os.path.join(HERE, "..", "..", "assets", "cacert.pem")


def contact():
    """Wikimedia cho 200 yeu cau/phut neu User-Agent co dia chi lien he, khong co thi chi 10."""
    for name, pat in (("contact.txt", r"(?m)^(https://[^\s()]+|[\w.+-]+@[\w.-]+)"),
                      ("../../ota.conf", r"(?m)^OTA_URL=[\"']?(https://github\.com/[\w.-]+/[\w.-]+)")):
        try:
            with open(os.path.join(HERE, name), encoding="utf-8") as f:
                m = re.search(pat, f.read())
        except (OSError, UnicodeError):
            continue
        if m:
            return m.group(1)
    return ""


CONTACT = contact()
AGENT = "OneAll-GiaiTri/2.8" + (" (%s)" % CONTACT if CONTACT else "")
LIMIT = 150 if CONTACT else 9                   # yeu cau moi 60 giay, chua san khoang du
sent, gate = collections.deque(), threading.Lock()


def used():
    """So yeu cau da gui trong 60 giay qua."""
    with gate:
        while sent and time.monotonic() - sent[0] >= 60:
            sent.popleft()
        return len(sent)


def slot():
    """Cho toi luot gui tiep theo (goi tu luong nen)."""
    while True:
        with gate:
            now = time.monotonic()
            while sent and now - sent[0] >= 60:
                sent.popleft()
            if len(sent) < LIMIT:
                sent.append(now)
                return
            wait = 60.1 - (now - sent[0])               # du ra mot chut, tranh ngu vun vat mai
        time.sleep(wait)


def urlopen(req, timeout):
    """Dung bo chung chi di kem OneAll, vi may cam tay thuong thieu chung chi he thong."""
    ctx = ssl.create_default_context(cafile=CA) if os.path.isfile(CA) else None
    return urllib.request.urlopen(req, timeout=timeout, context=ctx)


def rgb(*c):
    return c + (255,)


# ten, nen, khung, chu, chu phu, mau nhan, chu tren mau nhan
THEMES = tuple((n,) + tuple(rgb(*c) for c in cs) for n, *cs in (   # mau he thong kieu iOS
    ("Tối", (10, 10, 14), (44, 44, 48), (245, 245, 247), (164, 164, 172), (10, 132, 255), (255, 255, 255)),
    ("Sáng", (238, 238, 244), (255, 255, 255), (28, 28, 30), (108, 108, 114), (0, 112, 235), (255, 255, 255)),
    ("Giấy", (242, 232, 208), (250, 242, 222), (58, 44, 30), (122, 102, 78), (168, 90, 28), (255, 250, 240)),
    ("Xanh đêm", (10, 28, 48), (26, 58, 88), (236, 242, 248), (160, 188, 212), (100, 210, 255), (6, 28, 46))))
SIZES, GAPS = (18, 22, 26, 30, 36, 42), (1.35, 1.55, 1.8)
MARGINS, COLS = (("Hẹp", 16), ("Vừa", 32), ("Rộng", 72)), ("4", "5", "6")
DEFAULT = {"size": 2, "theme": 0, "gap": 1, "font": 0, "margin": 1, "cols": 1}
PALETTE = [rgb(*c) for c in ((132, 52, 60), (40, 92, 120), (58, 100, 70), (110, 70, 130), (150, 96, 40), (50, 60, 110))]
GENRES = ("Tiên Hiệp", "Kiếm Hiệp", "Ngôn Tình", "Đam Mỹ", "Quan Trường", "Võng Du", "Khoa Huyễn", "Hệ Thống",
          "Huyền Huyễn", "Dị Giới", "Dị Năng", "Sắc", "Quân Sự", "Lịch Sử", "Xuyên Không", "Xuyên Nhanh", "Trọng Sinh",
          "Trinh Thám", "Thám Hiểm", "Linh Dị", "Ngược", "Sủng", "Cung Đấu", "Nữ Cường", "Gia Đấu", "Đông Phương",
          "Đô Thị", "Bách Hợp", "Hài Hước", "Điền Văn", "Cổ Đại", "Mạt Thế", "Truyện Teen", "Phương Tây", "Nữ Phụ",
          "Light Novel", "Việt Nam", "Đoản Văn", "Khác")
ROBOTO = gfx.FONT_PATH
COL = {}                                 # main.py gan bang mau cua ui
Row = Menu = Keyboard = None            # main.py gan vao


def folder():
    d = os.environ.get("TRUYEN_DIR", "/mnt/SDCARD/Truyen")
    os.makedirs(d, exist_ok=True)
    return d


def strip(h):
    h = re.sub(r"(?s)<(script|style|sup)\b.*?</\1>|<head\b.*?</head>", "", h)
    h = re.sub(r"(?i)<br\s*/?>|</(p|div|h\d|li|tr)>", "\n", h)
    t = unicodedata.normalize("NFC", html.unescape(re.sub(r"<[^>]+>", "", h)))
    return re.sub(r"\n\s*\n+", "\n\n", t).strip()


def books():
    return sorted(os.path.join(r, f) for r, _, fs in os.walk(folder()) for f in fs if f.lower().endswith((".txt", ".epub")))


def split_txt(text):
    text = unicodedata.normalize("NFC", text.replace("\r", ""))
    parts_ = re.split(r"(?im)^(?=[ \t]*(?:chương|hồi)[ \t]+(?:\d+|[ivxlc]+)\b)", text)
    return [(p.strip().split("\n", 1)[0][:60], p.strip()) for p in parts_ if p.strip()]


def chapters(path):
    """-> [(ten chuong, noi dung)]"""
    if not path.lower().endswith(".epub"):
        with open(path, "rb") as f:
            data = f.read()
        return split_txt(data.decode("utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", "replace"))
    out = []
    with zipfile.ZipFile(path) as z:
        opf = re.search(r'full-path="([^"]+)"', z.read("META-INF/container.xml").decode()).group(1)
        x = z.read(opf).decode("utf-8", "replace")
        ids = {}
        for tag in re.findall(r"<(?:opf:)?item\b[^>]*>", x):
            a = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
            ids[a.get("id")] = a.get("href", "")
        for ref in re.findall(r'<(?:opf:)?itemref\b[^>]*idref="([^"]+)"', x):
            name = posixpath.normpath(posixpath.join(posixpath.dirname(opf), urllib.parse.unquote(ids[ref])))
            t = strip(z.read(name).decode("utf-8", "replace"))
            if t:
                out.append((t.split("\n", 1)[0][:60], t))
    return out


def api(**q):
    q.update(format="json", formatversion="2")
    req = urllib.request.Request(API + urllib.parse.urlencode(q), headers={"User-Agent": AGENT})
    for left in (2, 1, 0):
        slot()
        try:
            with urlopen(req, 15) as r:
                return json.loads(r.read(8 << 20).decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code != 429 or not left:        # 429 = may chu bao gui nhanh qua: cho roi gui lai
                raise
            wait = str(e.headers.get("Retry-After", ""))
            time.sleep(min(int(wait), 120) if wait.isdigit() else 60)


def search(q):
    d = api(action="query", list="search", srsearch=q, srlimit=50, srnamespace=0)
    return list(dict.fromkeys(x["title"].split("/")[0] for x in d["query"]["search"]))


def by_genre(g):
    d = api(action="query", list="categorymembers", cmtitle="Category:" + g.capitalize(), cmnamespace=0, cmlimit=200)
    return list(dict.fromkeys(x["title"].split("/")[0] for x in d["query"]["categorymembers"]))


def norm(x):
    return " ".join(unicodedata.normalize("NFC", x).lower().split())


def opf(z):
    name = re.search(r'full-path="([^"]+)"', z.read("META-INF/container.xml").decode()).group(1)
    return name, z.read(name).decode("utf-8", "replace")


def book_genres(path):
    """The loai = ten thu muc con trong Truyen/, hoac <dc:subject> cua EPUB."""
    rel = os.path.relpath(os.path.dirname(path), folder())
    out = set() if rel == "." else {norm(rel.split(os.sep)[0])}
    if path.lower().endswith(".epub"):
        try:
            with zipfile.ZipFile(path) as z:
                out |= {norm(html.unescape(x)) for x in re.findall(r"<dc:subject[^>]*>([^<]+)<", opf(z)[1])}
        except Exception:
            pass
    return out


def cover(path):
    """Anh bia: file .jpg/.png cung ten, hoac bia nhung trong EPUB."""
    base = os.path.splitext(path)[0]
    for ext in (".jpg", ".jpeg", ".png"):
        if os.path.isfile(base + ext):
            with open(base + ext, "rb") as f:
                return f.read()
    if path.lower().endswith(".epub"):
        with zipfile.ZipFile(path) as z:
            name, x = opf(z)
            m = re.search(r'<meta[^>]*name="cover"[^>]*content="([^"]+)"', x)
            for tag in re.findall(r"<(?:opf:)?item\b[^>]*>", x):
                a = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
                if "cover-image" in a.get("properties", "") or (m and a.get("id") == m.group(1)):
                    return z.read(posixpath.normpath(posixpath.join(posixpath.dirname(name), urllib.parse.unquote(a["href"]))))
    return None


def fonts():
    out = [("Roboto", ROBOTO)]
    for d in (os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts"), os.path.join(folder(), "fonts")):
        if os.path.isdir(d):
            out += [(f[:-4], os.path.join(d, f)) for f in sorted(os.listdir(d)) if f.lower().endswith((".ttf", ".otf"))]
    return out


def order(title):
    s = title.rsplit("/", 1)[-1]
    m = re.fullmatch(r"(?:Chương |Hồi )?([IVXL]+)", s)
    if m:
        v = [{"I": 1, "V": 5, "X": 10, "L": 50}[c] for c in m.group(1)]
        return ["", sum(-a if a < b else a for a, b in zip(v, v[1:] + [0]))]
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", s)]


def parts(title):
    q, names = {"action": "query", "list": "allpages", "apprefix": title + "/", "aplimit": 500}, []
    while True:                                     # truyen dai hon 500 chuong: lay het cac trang
        d = api(**q)
        names += [p["title"] for p in d["query"]["allpages"]]
        if "continue" not in d:
            return sorted(names, key=order) or [title]
        q.update(d["continue"])


CHAP = r"^(?i:chương|hồi)[ \t]+(\d+|[IVXL]+)\b"
END = r"(?i)(?:^|\n)[\W_]*(?:hết|toàn (?:văn|truyện) (?:hoàn|hết)|hoàn)[\W_]*$"


def gaps(names):
    """So chuong thieu: nhay coc trong tung quyen, va truyen khong bat dau tu chuong 1."""
    groups = {}
    for n in names:
        head, _, last = n.rpartition("/")
        m = re.match(CHAP, last)
        if m:
            k = order(m.group(1))
            groups.setdefault(head, set()).add(k[1])
    if not groups:
        return 0
    return max(min(map(min, groups.values())) - 1, 0) + sum(max(v) - min(v) + 1 - len(v) for v in groups.values())


def web_status(title, chs):
    """FULL chi khi muc luc tren Wikisource dan du moi chuong va khong chuong nao chua co."""
    names = [t for _, t in chs]
    links = api(action="parse", page=title, prop="links", redirects=1)["parse"]["links"]
    toc = {x["title"]: x.get("exists", False) for x in links if x["title"].startswith(title + "/")}
    missing = {t for t, ok in toc.items() if not ok}
    n = max(len(missing), gaps(names + list(toc)))
    if n:
        return "THIẾU %d chương" % n
    if toc and set(names) <= set(toc) and names != [title]:
        return "FULL"
    return ""


def file_status(chs):
    """Truyen trong may: FULL khi cuoi truyen ghi (Hết) va so chuong lien tuc tu 1."""
    heads = [t.replace(".", " ") for t, _ in chs]
    heads = [h for h in heads if re.match(CHAP, h)]
    n = gaps(heads)
    if n > 0:
        return "THIẾU %d chương" % n
    return "FULL" if chs and re.search(END, unicodedata.normalize("NFC", chs[-1][1][-200:])) else ""


def tagged(status, name):
    return status + " · " + name if status else name


def page(title):
    return strip(api(action="parse", page=title, prop="text", redirects=1)["parse"]["text"])


def wrap(text, width, measure):
    """Xuong dong theo be rong that cua font -> [(vi tri ky tu, dong)], dong khong rong qua `width`."""
    seen, out, pos = {}, [], 0
    space = measure("a a") - measure("aa")

    def wide(w):
        if w not in seen:
            seen[w] = measure(w)
        return seen[w]

    for para in text.split("\n"):
        line, w, used = [], 0, 0

        def flush():
            nonlocal line, w, used
            s = " ".join(line)
            out.append((pos + used, s))
            used += len(s) + 1
            line, w = [], 0

        for word in para.split():
            while wide(word) > width and len(word) > 1:      # mot tu dai hon ca dong
                k = len(word) - 1
                while k > 1 and measure(word[:k]) > width:
                    k -= 1
                if line:
                    flush()
                line = [word[:k]]
                flush()
                word = word[k:]
            if line:
                over = w + space + wide(word)
                if width * 0.85 < over <= width:          # sat le: cong tung tu co the hut vai chuc px, do ca dong
                    over = measure(" ".join(line + [word]))
                if over > width:
                    flush()
            w += (space if line else 0) + wide(word)
            line.append(word)
        flush()
        pos += max(used, len(para) + 1)
    return out


class Screens:
    def tr_menu(self, title, rows, empty=""):
        m = Menu(title, rows, hint="A Chọn    B Quay lại", empty=empty)
        self.push(m)
        return m

    def draw_menu(self, cv, m):
        if getattr(m, "tiles", None):
            return self.draw_tiles(cv, m)
        return super().draw_menu(cv, m)

    def on_pad(self, name, st):
        m = self.stack[-1] if self.stack else None
        if st != "up" and getattr(m, "adjust", None) and m.adjust(name):
            self.screen_dirty = True
            return
        if st != "up" and getattr(m, "tiles", None) and name in ("up", "down", "left", "right"):
            step = {"left": -1, "right": 1, "up": -m.tiles(), "down": m.tiles()}[name]
            m.cur = max(0, min(len(m.rows) - 1, m.cur + step))
            self.screen_dirty = True
            return
        return super().on_pad(name, st)

    def tr_grid(self, title, rows, cover=True, empty="Chép truyện vào thư mục Truyen hoặc TruyenTranh trên thẻ."):
        m = self.tr_menu(title, rows, empty=empty)
        m.cover = cover
        m.tiles = (lambda: int(COLS[self.tr_cfg()["cols"]])) if cover else (lambda: 4)
        return m

    def tr_comic_rows(self, match=lambda b: True):
        import comics
        return self.ct_rows([b for b in comics.library() if match(b)])

    def tr_file_rows(self, paths):
        out = []
        for p in paths:
            r = Row(os.path.splitext(os.path.basename(p))[0], "", lambda p=p: self.tr_book("file", p))
            r.path = p
            out.append(r)
        return out

    def tr_web_rows(self, names, genre=""):
        out = []
        for n in names:
            r = Row(n, "", lambda n=n: (setattr(self, "tr_dir", genre), self.tr_book("web", n)))
            r.path = None
            out.append(r)
        return out

    def tr_img(self, path, w, h):
        cache, key = self.__dict__.setdefault("_imgs", {}), (path, w, h)
        if key not in cache:
            try:
                data = cover(path)
                cache[key] = gfx.load_image(data, w, h) if data else None
            except Exception:
                cache[key] = None
        return cache[key]

    def draw_tiles(self, cv, m):
        W, H, n, cols = cv.w, cv.h, len(m.rows), m.tiles()
        gap, top = self.px(12), self.px(82)
        tw = (W - gap * (cols + 1)) // cols
        ch = (H - top - self.px(40)) // 2 - self.px(42)
        iw = min(tw, int(ch / 1.35))
        th = ch + self.px(30) if m.cover else self.px(48)
        vis = max(1, (H - top - self.px(36)) // (th + gap))
        m.top = min(max(m.top, m.cur // cols - vis + 1), m.cur // cols)
        cv.clear(COL["bg"])
        cv.rect(0, 0, W, self.px(70), COL["panel"])
        cv.text(self.px(16), self.px(18), m.title, self.fs(28), COL["sel"], bold=True)
        if not n:
            cv.text(W // 2, H // 2, m.empty, self.fs(20), COL["sub"], anchor="c")
        for i in range(m.top * cols, min(n, (m.top + vis) * cols)):
            r, sel = m.rows[i], i == m.cur
            x, y = gap + (i % cols) * (tw + gap), top + (i // cols - m.top) * (th + gap)
            if not m.cover:
                cv.rect(x, y, tw, th, COL["sel" if sel else "panel"], self.px(8))
                cv.text(x + tw // 2, y + self.px(13), r.label, self.fs(18), COL["seltxt" if sel else "fg"], anchor="c")
                continue
            x += (tw - iw) // 2
            if sel:
                cv.rect(x - 5, y - 5, iw + 10, ch + 10, COL["sel"], 6)
            img = self.tr_img(r.path, iw, ch) if r.path else None
            if img is not None:
                cv.image(img, x, y)
            else:
                cv.rect(x, y, iw, ch, PALETTE[zlib.crc32(r.label.encode()) % len(PALETTE)])
                for k, line in enumerate(cv.wrap(r.label, self.fs(18), iw - 12, 6)[:5]):
                    cv.text(x + iw // 2, y + ch // 4 + k * self.fs(24), line, self.fs(18), rgb(255, 255, 255), anchor="c")
            lines = cv.wrap(r.label, self.fs(15), iw - 14, 2)
            for line in lines[:1]:
                cv.text(x, y + ch + self.px(8), line + ("..." if len(lines) > 1 else ""), self.fs(15), COL["sel" if sel else "fg"])
        cv.text(self.px(16), H - self.px(28), "A Chọn · B Quay lại · %d/%d" % (min(m.cur + 1, n), n), self.fs(16), COL["sub"])

    def tr_apply(self):
        c, fs_ = self.tr_cfg(), fonts()
        _, bg, panel, fg, sub, sel, seltxt = THEMES[c["theme"] % len(THEMES)]
        COL.update(bg=bg, panel=panel, fg=fg, sub=sub, sel=sel, seltxt=seltxt)
        path = fs_[c["font"] % len(fs_)][1]
        if gfx.FONT_PATH != path:
            gfx.FONT_PATH = path
            gfx.PygameCanvas.fonts.clear()
            gfx.PilCanvas.fonts.clear()
        self.screen_dirty = True

    def home(self):
        self.tr_apply()
        return Menu("ĐỌC TRUYỆN", [
            Row("Đọc tiếp", lambda: (self.state.get("tr_last") or {}).get("title", "Chưa đọc truyện nào"), self.tr_resume),
            Row("Thể loại", "Tiên hiệp, ngôn tình, kiếm hiệp...", self.tr_genres),
            Row("Tìm truyện online", "Wikisource tiếng Việt", lambda: self.push(Keyboard("TÌM TRUYỆN", self.tr_search))),
            Row("Truyện đã tải (offline)", "Chữ: txt, epub · Tranh: cbz, zip, ảnh", self.tr_local),
            Row("Cài đặt", "Giao diện, font chữ, cỡ chữ, ảnh bìa", self.tr_settings),
            Row("Thoát", "", self.quit)], hint="A Chọn    B Thoát")

    def tr_genres(self):
        self.tr_grid("THỂ LOẠI", [Row(g, "", lambda g=g: self.tr_genre(g)) for g in ("Tất cả", "Mới thêm") + GENRES], cover=False)

    def tr_genre(self, g):
        if g == "Tất cả":
            return self.tr_local()
        if g == "Mới thêm":
            rows = self.tr_file_rows(books()) + self.tr_comic_rows()
            return self.tr_grid("MỚI THÊM", sorted(rows, key=lambda r: os.path.getmtime(r.path), reverse=True))
        mine = [p for p in books() if norm(g) in book_genres(p)]
        pics = self.tr_comic_rows(lambda b: norm(g) in b["genres"])

        def work():
            try:
                return by_genre(g), False
            except Exception:
                return [], True

        def show(m, res):
            names, err = res
            m.rows = self.tr_file_rows(mine) + pics + self.tr_web_rows(names, g)
            m.empty = OFFLINE if err else "Chưa có truyện. Chép vào thư mục Truyen/%s/" % g
            if err and m.rows:
                self.toast(OFFLINE, 4)
        self.tr_load(g.upper(), work, show, grid=True)

    def tr_cfg(self):
        c = self.state.setdefault("tr_cfg", {})
        for k, v in DEFAULT.items():
            c.setdefault(k, v)
        return c

    def tr_set(self, key, value):
        self.tr_cfg()[key] = value
        self.save_state()
        self.tr_apply()

    def tr_settings(self):
        m = self.tr_menu("CÀI ĐẶT", [])
        armed = [False]                                   # "Khoi phuc mac dinh" dang cho bam lan hai
        opts = []

        def step(k, v, d):
            self.tr_set(k, (self.tr_cfg()[k] + d) % len(v))
            fill()

        def reset():
            if armed[0]:
                self.state.pop("tr_cfg", None)
                self.tr_set("theme", 0)
            armed[0] = not armed[0]
            fill()

        def fill():
            c = self.tr_cfg()
            opts[:] = (("Giao diện (sáng / tối)", "theme", [x[0] for x in THEMES]), ("Font chữ", "font", [x[0] for x in fonts()]),
                       ("Cỡ chữ đọc", "size", [str(x) for x in SIZES]), ("Giãn dòng", "gap", [str(x) for x in GAPS]),
                       ("Lề trang", "margin", [x[0] for x in MARGINS]), ("Số cột ảnh bìa", "cols", COLS))
            m.rows = [Row(n, v[c[k] % len(v)], lambda k=k, v=v: step(k, v, 1)) for n, k, v in opts]
            m.rows.append(Row("Khôi phục mặc định", "Bấm A lần nữa để xác nhận" if armed[0] else "", reset))

        def adjust(name):
            if armed[0] and name != "a":                 # bam phim khac = thoi khong khoi phuc
                armed[0] = False
                fill()
            if name not in ("left", "right"):
                return False
            if m.cur < len(opts):
                step(*opts[m.cur][1:], -1 if name == "left" else 1)
            return True

        m.adjust = adjust
        fill()

    def tr_load(self, title, work, show, grid=False):
        m = (self.tr_grid if grid else self.tr_menu)(title, [], empty="Đang tải...")

        def done(res):
            if m not in self.stack:
                return
            if isinstance(res, Exception):
                m.empty = "Không tải được. Kiểm tra WiFi hoặc file rồi thử lại."
            else:
                show(m, res)
            self.screen_dirty = True
        self.bg(work, done)

    def tr_local(self):
        self.tr_grid("TRUYỆN TRONG MÁY", self.tr_file_rows(books()) + self.tr_comic_rows())

    def tr_search(self, q):
        mine = [p for p in books() if norm(q) in norm(os.path.basename(p))]
        pics = self.tr_comic_rows(lambda b: norm(q) in norm(b["title"]))

        def work():
            try:
                return search(q), False
            except Exception:
                return [], True

        def show(m, res):
            names, err = res
            local, web = self.tr_file_rows(mine), self.tr_web_rows(names)
            m.rows = local + pics + web
            m.empty = OFFLINE if err else "Không tìm thấy."
            if err and m.rows:
                self.toast(OFFLINE, 4)
            self.tr_check(m, local + web[:16])
        self.tr_load("TÌM: " + q, work, show, grid=True)

    def tr_check(self, m, rows, i=0):
        """Kiem tra tung ket qua o nen; bo du chuong thi gan huy hieu FULL len bia.
        Truyen tren mang chi dung toi nua han muc, chua lai cho nguoi dung mo truyen."""
        if i >= len(rows) or m not in self.stack or (rows[i].path is None and used() >= LIMIT // 2):
            return
        r = rows[i]

        def work():
            if r.path:
                return file_status(chapters(r.path))
            return web_status(r.label, [(t, t) for t in parts(r.label)])

        def done(res):
            if isinstance(res, OSError) and r.path is None:
                return                                  # mat mang / may chu tu choi: dung kiem tra
            if isinstance(res, str) and res:
                r.badge = res
                self.screen_dirty = True
            self.tr_check(m, rows, i + 1)
        self.bg(work, done)

    def tr_resume(self):
        last = self.state.get("tr_last")
        if last and last["kind"] == "comic":
            self.ct_resume(last)
        elif last:
            self.tr_book(last["kind"], last["ref"], resume=True)

    def tr_book(self, kind, ref, resume=False):
        title = os.path.splitext(os.path.basename(ref))[0] if kind == "file" else ref

        def work():
            if kind == "file":
                chs = chapters(ref)
                return chs, file_status(chs)
            chs = [(t.rsplit("/", 1)[-1], t) for t in parts(ref)]
            try:
                return chs, web_status(ref, chs)
            except Exception:                           # khong kiem tra duoc thi van cho doc
                return chs, ""

        def show(m, res):
            chs, status = res
            m.title = tagged(status, title)
            book = {"kind": kind, "ref": ref, "title": title, "chs": chs, "full": status == "FULL"}
            m.rows = [Row(c[0], "", lambda i=i: self.tr_read(book, i)) for i, c in enumerate(chs)]
            if kind == "web":
                m.rows.insert(0, Row("Tải về đọc offline (FULL)" if book["full"] else "Tải về đọc offline", "", lambda: self.tr_save(book)))
            pos = self.state.get("tr_pos", {}).get(ref)
            if pos:
                m.cur = min(pos[0] + (kind == "web"), len(m.rows) - 1)
            if resume and chs:
                self.tr_read(book, min(pos[0] if pos else 0, len(chs) - 1))
        self.tr_load(title, work, show)

    def tr_save(self, book):
        if self.__dict__.get("tr_saving"):
            return self.toast("Đang tải một truyện, chờ chút", 3)
        self.tr_saving, n = True, len(book["chs"])
        self.toast("Đang tải truyện về máy...", 70)

        def work():
            out = []
            for i, (t, r) in enumerate(book["chs"]):
                if i and not i % 5:                       # truyen dai phai gui cham: cho thay tien do
                    self.post(lambda i=i: self.toast("Đang tải %d/%d chương..." % (i, n), 70))
                out.append("Chương %d. %s\n\n%s" % (i + 1, t, page(r)))
            body = "\n\n".join(out)
            if book.get("full"):
                body += "\n\n(Hết)"                     # ban tai ve van nhan ra la FULL
            path = os.path.join(folder(), getattr(self, "tr_dir", ""), re.sub(r'[\\/:*?"<>|]', "_", book["title"]) + ".txt")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path + ".tmp", "w", encoding="utf-8") as f:
                f.write(body)
            os.replace(path + ".tmp", path)
        def done(res):
            self.tr_saving = False
            self.toast("Tải lỗi, thử lại" if isinstance(res, Exception) else "Đã lưu vào thư mục Truyen", 4)
        self.bg(work, done)

    def tr_read(self, book, i):
        pos = self.state.get("tr_pos", {}).get(book["ref"])
        m = Menu(book["title"], [])
        m.reader = {"book": book}
        self.push(m)
        self.tr_chapter(m, i, pos[1] if pos and pos[0] == i else 0)

    def tr_chapter(self, m, i, off=0):
        r = m.reader
        r.update(i=i, off=off, text=None, lines=None, key=None, failed=False)
        book = r["book"]
        self.screen_dirty = True
        if book["kind"] == "file":
            r["text"] = book["chs"][i][1]
            return self.tr_mark(m)

        def done(res):
            if m not in self.stack or r["i"] != i:
                return
            r["failed"] = isinstance(res, Exception)
            r["text"] = "Không tải được chương. Bấm A để thử lại." if r["failed"] else res
            if not r["failed"]:
                self.tr_mark(m)
            self.screen_dirty = True
        self.bg(lambda: page(book["chs"][i][1]), done)

    def tr_mark(self, m):
        r, b = m.reader, m.reader["book"]
        self.state.setdefault("tr_pos", {})[b["ref"]] = [r["i"], r["off"]]
        self.state["tr_last"] = {"kind": b["kind"], "ref": b["ref"], "title": b["title"]}
        self.save_state()
        self.screen_dirty = True

    def rd_key(self, m, name, rep):
        r, c, n = m.reader, self.tr_cfg(), len(m.reader["book"]["chs"])
        if name in ("b", "menu"):
            if not rep:
                self.pop()
        elif name == "x" and not rep:
            self.tr_set("theme", (c["theme"] + 1) % len(THEMES))
        elif name == "y" and not rep:
            self.tr_set("gap", (c["gap"] + 1) % len(GAPS))
        elif name in ("up", "down"):
            self.tr_set("size", max(0, min(len(SIZES) - 1, c["size"] + (1 if name == "up" else -1))))
        elif name in ("l1", "r1"):
            j = r["i"] + (1 if name == "r1" else -1)
            if 0 <= j < n:
                self.tr_chapter(m, j)
        elif name == "a" and r["failed"]:
            self.tr_chapter(m, r["i"], r["off"])
        elif name in ("left", "right", "a") and r["lines"]:
            offs = [o for o, _ in r["lines"]]
            now = max(0, bisect.bisect_right(offs, r["off"]) - 1)
            top = now + (-r["per"] if name == "left" else r["per"])
            if top >= len(offs):
                if r["i"] + 1 < n:
                    self.tr_chapter(m, r["i"] + 1)
            elif now == 0 and name == "left":
                if r["i"] > 0:
                    self.tr_chapter(m, r["i"] - 1)
            else:
                r["off"] = offs[max(0, top)]
                self.tr_mark(m)

    def draw_reader(self, cv, m):
        r, c = m.reader, self.tr_cfg()
        back, ink = COL["bg"], COL["fg"]
        size, pad = self.fs(SIZES[c["size"]]), self.px(MARGINS[c["margin"]][1])
        lh = int(size * GAPS[c["gap"]])
        cv.clear(back)
        if r["text"] is None:
            cv.text(pad, pad, "Đang tải...", size, ink)
            return
        key = (size, pad, c["font"], r["i"], r["failed"])
        if r["key"] != key:
            r["key"], r["lines"] = key, wrap(r["text"], cv.w - 2 * pad, lambda s: cv.measure(s, size)[0])
        r["per"] = max(1, (cv.h - pad - self.px(52)) // lh)
        top = max(0, bisect.bisect_right([o for o, _ in r["lines"]], r["off"]) - 1)
        for k, (_, s) in enumerate(r["lines"][top:top + r["per"]]):
            cv.text(pad, pad // 2 + k * lh, s, size, ink)
        self.ios_bar(cv, "%d/%d · %d%%   Trái/Phải trang   L1/R1 chương   Lên/Xuống cỡ chữ   X nền   Y dòng   B thoát" % (
            r["i"] + 1, len(r["book"]["chs"]), 100 * min(len(r["lines"]), top + r["per"]) // max(1, len(r["lines"]))))
