# -*- coding: utf-8 -*-
"""Doc truyen tranh trong may (CBZ/ZIP/thu muc anh), ke ca cac tap da tai truoc day."""
import io, json, os, re, zipfile
import truyen
from truyen import norm, order

IMG = (".jpg", ".jpeg", ".png", ".gif")
ARC = (".cbz", ".zip")


def folder():
    d = os.environ.get("TRANH_DIR", "/mnt/SDCARD/TruyenTranh")
    os.makedirs(d, exist_ok=True)
    return d


def images(path):
    return sorted((f for f in os.listdir(path) if f.lower().endswith(IMG)), key=order)


def pages(path):
    """Chuong = file CBZ/ZIP hoac thu muc anh -> [ten trang]."""
    if os.path.isdir(path):
        return images(path)
    with zipfile.ZipFile(path) as z:
        return sorted((n for n in z.namelist() if n.lower().endswith(IMG) and not n.startswith("__MACOSX")), key=order)


def page_data(path, name):
    if os.path.isdir(path):
        with open(os.path.join(path, name), "rb") as f:
            return f.read()
    with zipfile.ZipFile(path) as z:
        if z.getinfo(name).file_size > 20 << 20:
            raise ValueError("anh qua lon")
        return z.read(name)


def info(path, root):
    """The loai: thu muc trong TruyenTranh, info.json {"genres": []} hoac ComicInfo.xml."""
    out = set()
    rel = os.path.relpath(path, root).split(os.sep)
    out |= {norm(x) for x in rel[:-1]}
    try:
        if os.path.isdir(path):
            meta = os.path.join(path, "info.json")
            if os.path.isfile(meta):
                with open(meta, encoding="utf-8") as f:
                    out |= {norm(x) for x in json.load(f).get("genres", [])}
        else:
            with zipfile.ZipFile(path) as z:
                if "ComicInfo.xml" in z.namelist():
                    m = re.search(r"<Genre>([^<]*)</Genre>", z.read("ComicInfo.xml").decode("utf-8", "replace"))
                    out |= {norm(x) for x in m.group(1).split(",")} if m else set()
    except Exception:
        pass
    return out


def library(*roots):
    """-> [{title, genres, path, chapters:[(ten, duong dan)]}]. Thu muc co nhieu chuong = 1 truyen."""
    out, seen = [], set()

    def walk(d, root, depth=0):
        try:
            names = sorted(os.listdir(d), key=order)
            full = [os.path.join(d, n) for n in names if not n.startswith(".")]
            arcs = [p for p in full if os.path.isfile(p) and p.lower().endswith(ARC)]
            chdirs = [p for p in full if os.path.isdir(p) and images(p)]
        except OSError:
            return
        # thu muc con cua the goc co chuong ben trong = mot bo truyen
        if d != root and os.path.basename(d) != "Da tai" and (arcs or chdirs) and norm(os.path.basename(d)) not in GENRE_DIRS:
            chs = [(os.path.splitext(os.path.basename(p))[0], p) for p in sorted(arcs + chdirs, key=order)]
            add(os.path.basename(d), info(d, root) | info(chs[0][1], root), d, chs)
            return
        for p in arcs + chdirs:
            add(os.path.splitext(os.path.basename(p))[0], info(p, root), p, [(os.path.basename(p), p)])
        if depth < 3:
            for p in full:
                if os.path.isdir(p) and p not in chdirs:
                    walk(p, root, depth + 1)

    def add(title, genres, path, chs):
        if path not in seen:
            seen.add(path)
            out.append({"title": title, "genres": genres, "path": path, "chapters": chs})

    for root in roots or (folder(), truyen.folder()):
        walk(root, root)
    return out


GENRE_DIRS = {norm(g) for g in truyen.GENRES} | {norm(g) for g in (
    "Manga", "Manhwa", "Manhua", "Action", "Comedy", "Romance", "Fantasy", "Adventure", "Drama", "Horror")}


def cover(path):
    """Anh bia truyen tranh: cover.jpg trong thu muc, hoac trang dau cua chuong dau."""
    if os.path.isdir(path):
        for n in ("cover.jpg", "cover.png"):
            if os.path.isfile(os.path.join(path, n)):
                return page_data(path, n)
        if not images(path):
            sub = sorted((os.path.join(path, n) for n in os.listdir(path)), key=order)
            path = next(p for p in sub if os.path.isdir(p) or p.lower().endswith(ARC))
    return page_data(path, pages(path)[0])


_text_cover = truyen.cover
truyen.cover = lambda p: cover(p) if os.path.isdir(p) or p.lower().endswith(ARC) else _text_cover(p)


def render(cv, data, fit_width, scroll):
    """Ve 1 trang vao man hinh -> (scroll da gioi han, scroll toi da)."""
    W, H = cv.w, cv.h
    if hasattr(cv, "s"):                                   # pygame
        pg = cv.pg
        src = pg.image.load(io.BytesIO(data))
        sw, sh = src.get_size()
    else:
        from PIL import Image
        src = Image.open(io.BytesIO(data)).convert("RGBA")
        sw, sh = src.size
    k = W / sw if fit_width else min(W / sw, H / sh)
    nw, nh = max(1, int(sw * k)), max(1, int(sh * k))
    top_max = max(0, nh - H)
    scroll = max(0, min(scroll, top_max))
    vh = min(nh, H)
    y0 = int(scroll / k)
    y1 = min(sh, y0 + max(1, int(vh / k)))
    if hasattr(cv, "s"):
        base = pg.Surface((sw, y1 - y0), 0, 32)
        base.blit(src, (0, 0), (0, y0, sw, y1 - y0))
        part = pg.transform.smoothscale(base, (nw, vh))
    else:
        part = src.crop((0, y0, sw, y1)).resize((nw, vh))
    cv.image(part, (W - nw) // 2, (H - vh) // 2)
    return scroll, top_max


class Comics:
    def ct_rows(self, books_):
        out = []
        for b in books_:
            row = truyen.Row(b["title"], "", lambda b=b: self.ct_book(b))
            row.path = b["path"]
            out.append(row)
        return out

    def ct_book(self, book):
        if len(book["chapters"]) == 1:
            return self.ct_open(book, 0)
        m = self.tr_menu(book["title"], [])
        m.rows = [truyen.Row(n, "", lambda i=i: self.ct_open(book, i)) for i, (n, _) in enumerate(book["chapters"])]
        pos = self.state.get("ct_pos", {}).get(book["title"])
        if pos:
            m.cur = max(0, min(pos[0], len(m.rows) - 1))

    def ct_resume(self, last):
        found = [b for b in library() if b["path"] == last["ref"]]
        if not found:
            return self.toast("Truyện đang đọc không còn trên thẻ", 4)
        pos = self.state.get("ct_pos", {}).get(found[0]["title"], [0, 0])
        self.ct_open(found[0], min(pos[0], len(found[0]["chapters"]) - 1))

    def ct_open(self, book, i):
        pos = self.state.get("ct_pos", {}).get(book["title"])
        m = truyen.Menu(book["title"], [])
        m.reader = {"comic": book, "fit": self.state.get("ct_fit", True)}
        self.push(m)
        self.ct_chapter(m, i, pos[1] if pos and pos[0] == i else 0)

    def ct_chapter(self, m, i, page=0, last=False):
        r = m.reader
        book = r["comic"]
        r.update(i=i, page=page, scroll=0, max=0, path=None, pages=None, failed=False)
        self.screen_dirty = True

        def work():
            path = book["chapters"][i][1]
            names = pages(path)
            if not names:
                raise ValueError("khong co anh")
            return path, names

        def done(res):
            if m not in self.stack or r["i"] != i:
                return
            r["failed"] = isinstance(res, Exception)
            if not r["failed"]:
                r["path"], r["pages"] = res
                r["page"] = len(r["pages"]) - 1 if last else min(r["page"], len(r["pages"]) - 1)
                self.ct_mark(m)
            self.screen_dirty = True
        self.bg(work, done)

    def ct_mark(self, m):
        r = m.reader
        title = r["comic"]["title"]
        self.state.setdefault("ct_pos", {})[title] = [r["i"], r["page"]]
        self.state["tr_last"] = {"kind": "comic", "ref": r["comic"]["path"], "title": title}
        self.save_state()
        self.screen_dirty = True

    def rd_key(self, m, name, rep):
        r = m.reader
        if "comic" not in r:
            return super().rd_key(m, name, rep)
        n = len(r["comic"]["chapters"])
        if name in ("b", "menu"):
            if not rep:
                self.pop()
        elif name in ("l1", "r1"):
            j = r["i"] + (1 if name == "r1" else -1)
            if 0 <= j < n and not rep:
                self.ct_chapter(m, j)
        elif r["failed"] and name == "a":
            self.ct_chapter(m, r["i"], r["page"])
        elif not r["pages"]:
            return
        elif name == "x" and not rep:
            r["fit"], r["scroll"] = not r["fit"], 0
            self.state["ct_fit"] = r["fit"]
            self.save_state()
        elif name in ("up", "down"):
            r["scroll"] = max(0, min(r["max"], r["scroll"] + self.px(120) * (1 if name == "down" else -1)))
        elif name in ("left", "right", "a"):
            if name == "a" and r["scroll"] < r["max"]:
                r["scroll"] = min(r["max"], r["scroll"] + self.px(600))
            else:
                p = r["page"] + (-1 if name == "left" else 1)
                if 0 <= p < len(r["pages"]):
                    r["page"], r["scroll"] = p, 0
                    self.ct_mark(m)
                elif p < 0 and r["i"] > 0:
                    self.ct_chapter(m, r["i"] - 1, last=True)
                elif p >= len(r["pages"]) and r["i"] + 1 < n:
                    self.ct_chapter(m, r["i"] + 1)
        self.screen_dirty = True

    def draw_reader(self, cv, m):
        r = m.reader
        if "comic" not in r:
            return super().draw_reader(cv, m)
        cv.clear((0, 0, 0, 255))
        white = (235, 235, 235, 255)
        if r["pages"] is None:
            cv.text(cv.w // 2, cv.h // 2, "Không mở được: file hỏng hoặc không có ảnh. B: thoát" if r["failed"] else "Đang mở...",
                    self.fs(22), white, anchor="c")
            return
        try:
            key = (r["path"], r["pages"][r["page"]])
            if r.get("key") != key:                       # cuon trang khong phai giai nen lai
                r["key"], r["data"] = key, page_data(*key)
            data = r["data"]
            r["scroll"], r["max"] = render(cv, data, r["fit"], r["scroll"])
        except Exception:
            cv.text(cv.w // 2, cv.h // 2, "Ảnh bị lỗi, bấm Phải để qua trang", self.fs(20), white, anchor="c")
        self.ios_bar(cv, "Chương %d/%d · Trang %d/%d   Trái/Phải trang   Lên/Xuống cuộn   X %s   B thoát"
                     % (r["i"] + 1, len(r["comic"]["chapters"]), r["page"] + 1, len(r["pages"]),
                        "vừa trang" if r["fit"] else "vừa ngang"))
