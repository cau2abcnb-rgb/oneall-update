# -*- coding: utf-8 -*-
"""Man hinh doc: menu duoi, bang cai dat, muc luc va che do NGHE TRUYEN (giong Google, can mang)."""
import bisect, os, re, tempfile, urllib.parse, urllib.request, zipfile
import truyen, skin

MENU = ("Mục lục", "Chương sau", "Đổi nền", "Nghe truyện", "Cài đặt")
SPEEDS = (0.8, 1.0, 1.2, 1.4, 1.6, 1.8)
truyen.THEMES += (("Dịu mắt",) + tuple(c + (255,) for c in (
    (51, 51, 51), (40, 40, 40), (204, 232, 207), (140, 160, 144), (204, 232, 207), (30, 40, 30))),)


def pieces(text, start):
    """Cat van ban tu `start` thanh cac doan <= 180 ky tu: (dau, cuoi), uu tien ngat o dau cau."""
    for m in re.finditer(r"[^.!?…\n]+[.!?…\"”]*", text):
        a, end = max(m.start(), start), m.end()
        while a < end:
            b = end
            if b - a > 180:
                cut = max(text.rfind(c, a + 40, a + 180) for c in ",; ")
                b = cut + 1 if cut > 0 else a + 180
            if re.search(r"\w", text[a:b]):
                yield a, b
            a = b


def fetch(s):
    url = "https://translate.google.com/translate_tts?" + urllib.parse.urlencode(
        {"ie": "UTF-8", "client": "tw-ob", "tl": "vi", "q": s.strip()})
    with truyen.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), 15) as r:
        data = r.read(2 << 20)
    fd, path = tempfile.mkstemp(prefix="nghe_", suffix=".mp3")
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    return path


def author(book):
    if book["kind"] == "file" and book["ref"].lower().endswith(".epub"):
        try:
            with zipfile.ZipFile(book["ref"]) as z:
                m = re.search(r"<dc:creator[^>]*>([^<]+)<", truyen.opf(z)[1])
                return m.group(1) if m else ""
        except Exception:
            pass
    return ""


class Listen:
    tts = None

    # ---- giong doc
    def nghe_start(self, m):
        r = m.reader
        self.tts = {"m": m, "q": pieces(r["text"], r["off"]), "cur": None, "done": [], "paused": False,
                    "n": 0, "sent": False, "busy": False}
        self.mpv.set("gapless-audio", "no")             # chi bao EOF khi da phat het tieng, khong cut duoi cau
        self.mpv.set("speed", SPEEDS[self.tr_cfg().get("speed", 1) % len(SPEEDS)])
        self.nghe_next()

    def nghe_stop(self):
        if self.tts:
            self.nghe_clean()
            self.tts = None
            self.mpv.cmd("stop")
            self.mpv.set("speed", 1.0)
            self.screen_dirty = True

    def nghe_next(self, again=None):
        t = self.tts
        r = t["m"].reader
        seg = again or next(t["q"], None)
        if not seg:                                   # het chuong: sang chuong sau
            if r["i"] + 1 >= len(r["book"]["chs"]):
                self.nghe_stop()
                return self.toast("Đã nghe hết truyện", 4)
            t.update(q=None, cur=None)
            return self.tr_chapter(t["m"], r["i"] + 1)
        t["cur"], t["busy"], t["sent"], t["n"] = seg, False, False, t["n"] + 1
        self.nghe_follow(r, seg[0])

        def done(res, t=t, n=t["n"]):
            if self.tts is not t or t["n"] != n:
                if isinstance(res, str):
                    os.remove(res)
                return
            if isinstance(res, Exception):
                self.nghe_stop()
                return self.toast("Không lấy được giọng đọc. Kiểm tra WiFi.", 4)
            self.nghe_clean()
            t["done"], t["sent"] = [res], True
            self.mpv.cmd("loadfile", res, "replace")
            self.mpv.set("pause", t["paused"])
        self.bg(lambda: fetch(r["text"][seg[0]:seg[1]]), done)
        self.screen_dirty = True

    def nghe_clean(self):
        for p in self.tts["done"]:
            if os.path.exists(p):
                os.remove(p)

    def nghe_follow(self, r, off):
        if r.get("lines"):
            offs = [o for o, _ in r["lines"]]
            line = bisect.bisect_right(offs, off) - 1
            top = bisect.bisect_right(offs, r["off"]) - 1
            if not top <= line < top + r["per"]:
                r["off"] = offs[max(0, line)]
                self.tr_mark(self.tts["m"])

    def on_mpv(self, ev):
        t, e = self.tts, ev.get("event")
        if t:
            if e == "file-loaded" and t["sent"]:        # tu day EOF moi la cua cau hien tai
                t["sent"], t["busy"] = False, True
            elif e == "end-file" and ev.get("reason") == "error":
                self.nghe_stop()
                self.toast("Không phát được âm thanh", 4)
            elif t["busy"] and ((e == "end-file" and ev.get("reason") == "eof") or (
                    e == "property-change" and ev.get("name") == "eof-reached" and ev.get("data"))):
                t["busy"] = False
                self.nghe_next()
        return super().on_mpv(ev)

    def tick(self):                                     # doc tiep khi chuong moi da tai xong
        t = self.tts
        if t and t["q"] is None:
            r = t["m"].reader
            if r["failed"]:
                self.nghe_stop()
            elif r["text"] is not None:
                t["q"] = pieces(r["text"], 0)
                self.nghe_next()
        super().tick()

    # ---- phim
    def rd_key(self, m, name, rep):
        if "comic" in m.reader:                         # truyen tranh: de comics.py xu ly
            return super().rd_key(m, name, rep)
        r, t, ui = m.reader, self.tts, m.reader.get("ui")
        if t:
            if name in ("b", "menu"):
                self.nghe_stop()
            elif name == "a" and not rep:
                t["paused"] = not t["paused"]
                self.mpv.set("pause", t["paused"])
            elif name in ("up", "down"):
                c = self.tr_cfg()
                c["speed"] = max(0, min(len(SPEEDS) - 1, c.get("speed", 1) + (1 if name == "up" else -1)))
                self.mpv.set("speed", SPEEDS[c["speed"]])
                self.save_state()
            elif name in ("left", "right") and t["cur"]:
                t["busy"] = t["sent"] = False
                self.mpv.cmd("stop")
                a = t["cur"][0]
                if name == "right":
                    self.nghe_next()
                else:
                    prev = [s for s in pieces(r["text"], 0) if s[0] < a]
                    t["q"] = pieces(r["text"], prev[-1][0] if prev else 0)
                    self.nghe_next()
            self.screen_dirty = True
            return
        if not ui:
            if name == "a" and not r["failed"] and r["lines"]:
                r["ui"], r["sel"] = "menu", 3
                self.screen_dirty = True
                return
            return super().rd_key(m, name, rep)
        self.screen_dirty = True
        n, step = len(r["book"]["chs"]), {"up": -1, "down": 1, "left": -1, "right": 1}.get(name, 0)
        if name in ("b", "menu"):
            r["ui"], r["sel"] = (None, 3) if ui == "menu" else ("menu", 0 if ui == "toc" else 4)
        elif ui == "menu":
            if name in ("left", "right"):
                r["sel"] = (r["sel"] + step) % len(MENU)
            elif name == "a":
                k = r["sel"]
                if k == 0:
                    r["ui"], r["sel"] = "toc", r["i"]
                elif k == 1:
                    r["ui"] = None
                    self.tr_chapter(m, (r["i"] + 1) % n)
                elif k == 2:
                    self.tr_set("theme", (self.tr_cfg()["theme"] + 1) % len(truyen.THEMES))
                elif k == 3 and r["text"]:
                    r["ui"] = None
                    self.nghe_start(m)
                elif k == 4:
                    r["ui"], r["sel"] = "set", 0
        elif ui == "toc":
            if step:
                r["sel"] = (r["sel"] + step * (8 if name in ("left", "right") else 1)) % n
            elif name == "a":
                r["ui"] = None
                self.tr_chapter(m, r["sel"])
        else:
            opts = self.nghe_opts()
            if name in ("up", "down"):
                r["sel"] = (r["sel"] + step) % len(opts)
            elif name in ("left", "right", "a"):
                _, key, vals = opts[r["sel"]]
                self.tr_set(key, (self.tr_cfg().get(key, 0) + (step or 1)) % len(vals))

    def nghe_opts(self):
        self.tr_cfg().setdefault("indent", 1)
        return (("Nền", "theme", [x[0] for x in truyen.THEMES]),
                ("Cỡ chữ", "size", ["%d%%" % (s * 100 // 26) for s in truyen.SIZES]),
                ("Dãn dòng", "gap", ["%d%%" % (g * 100 // 1.35) for g in truyen.GAPS]),
                ("Thụt lề", "indent", ["Tắt", "Bật"]),
                ("Font chữ", "font", [x[0] for x in truyen.fonts()]),
                ("Lề trang", "margin", [x[0] for x in truyen.MARGINS]))

    # ---- ve
    def draw_reader(self, cv, m):
        if "comic" in m.reader:
            return super().draw_reader(cv, m)
        r, c, COL, px = m.reader, self.tr_cfg(), truyen.COL, self.px
        ink, size, pad = COL["fg"], self.fs(truyen.SIZES[c["size"]]), px(truyen.MARGINS[c["margin"]][1])
        lh, ind = int(size * truyen.GAPS[c["gap"]]), 2 * size if c.setdefault("indent", 1) else 0
        cv.clear(COL["bg"])
        if r["text"] is None:
            return cv.text(pad, pad, "Đang tải...", size, ink)
        key = (size, pad, ind, c["font"], r["i"], r["failed"])
        if r["key"] != key:
            r["key"] = key
            r["lines"] = truyen.wrap(r["text"], cv.w - 2 * pad, lambda s: cv.measure(s, size)[0], ind)
        r["per"] = per = max(1, (cv.h - px(84)) // lh)
        t = self.tts
        offs = [o for o, _ in r["lines"]]
        top = max(0, bisect.bisect_right(offs, r["off"]) - 1)
        for k, (o, s) in enumerate(r["lines"][top:top + per]):
            x, y = pad + (ind if s and (o == 0 or r["text"][o - 1] == "\n") else 0), px(16) + k * lh
            if t and t["cur"] and s and o < t["cur"][1] and o + len(s) > t["cur"][0]:
                skin.panel(cv, x - px(6), y - px(2), cv.measure(s, size)[0] + px(12), lh, px(8), COL["sel"], 55)
            cv.text(x, y, s, size, ink)
        total, n = len(r["lines"]), len(r["book"]["chs"])
        small, fy = self.fs(16), cv.h - px(30)
        cv.text(pad, fy, "Chương %d/%d" % (r["i"] + 1, n), small, COL["sub"])
        cv.text(cv.w - pad, fy, "Trang %d/%d" % (top // per + 1, (total - 1) // per + 1), small, COL["sub"], anchor="r")
        if t:
            self.ios_bar(cv, "%s %.1fx   A dừng/tiếp   Trái/Phải câu   Lên/Xuống tốc độ   B tắt" % (
                "Tạm dừng" if t["paused"] else "Đang đọc", SPEEDS[c.get("speed", 1)]))
        elif not r.get("ui"):
            cv.text(cv.w // 2, fy, "A: menu / nghe truyện", small, COL["sub"], anchor="c")
        elif r["ui"] == "menu":
            y, w = cv.h - px(150), cv.w // len(MENU)
            cv.rect(0, y, cv.w, px(150), COL["panel"])
            done = min(total, top + per) / max(1, total)
            cv.rect(px(40), y + px(34), cv.w - px(80), px(4), COL["sub"])
            cv.circle(px(40) + int((cv.w - px(80)) * done), y + px(36), px(12), COL["sel"])
            cv.text(px(40), y + px(6), "%.1f%%" % (100 * done), small, ink)
            for k, name in enumerate(MENU):
                if k == r["sel"]:
                    skin.panel(cv, k * w + px(8), y + px(70), w - px(16), px(50), px(25), COL["sel"], 255)
                cv.text(k * w + w // 2, y + px(84), name, self.fs(19), COL["seltxt" if k == r["sel"] else "fg"], anchor="c")
        elif r["ui"] == "toc":
            w = int(cv.w * .72)
            cv.rect(0, 0, w, cv.h, COL["panel"])
            img = self.tr_img(r["book"]["ref"], px(56), px(80)) if r["book"]["kind"] == "file" else None
            tx = px(28) if img is None else px(100)
            if img is not None:
                cv.image(img, px(28), px(12))
            cv.text(tx, px(20), cv.wrap(r["book"]["title"], self.fs(28), w - tx - px(20), 2)[0], self.fs(28), ink, bold=True)
            cv.text(tx, px(60), author(r["book"]) or "Mục lục", small, COL["sub"])
            rows, rh = max(1, (cv.h - px(110)) // px(48)), px(48)
            first = max(0, min(r["sel"] - rows // 2, n - rows))
            for k, (name, _) in enumerate(r["book"]["chs"][first:first + rows]):
                y, on = px(100) + k * rh, first + k == r["sel"]
                if on:
                    skin.panel(cv, px(14), y, w - px(28), rh - px(4), px(20), COL["sel"], 255)
                label = name.strip() or "Chương %d" % (first + k + 1)
                cv.text(px(32), y + px(10), cv.wrap(label, self.fs(19), w - px(70), 2)[0], self.fs(19),
                        COL["seltxt" if on else "fg"])
        else:
            opts, rh = self.nghe_opts(), px(54)
            y0 = cv.h - rh * len(opts) - px(20)
            cv.rect(0, y0, cv.w, cv.h - y0, COL["panel"])
            for k, (label, key, vals) in enumerate(opts):
                y, on = y0 + px(10) + k * rh, k == r["sel"]
                if on:
                    skin.panel(cv, px(14), y, cv.w - px(28), rh - px(4), px(22), COL["sel"], 255)
                col = COL["seltxt" if on else "fg"]
                cv.text(px(40), y + px(12), label, self.fs(20), col)
                cv.text(cv.w - px(40), y + px(12), "‹  %s  ›" % vals[c.get(key, 0) % len(vals)], self.fs(20), col, anchor="r")
