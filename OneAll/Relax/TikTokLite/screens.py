# -*- coding: utf-8 -*-
"""screens.py - menu screens drawn with gfx (settings, lists, search keyboard, comments)."""
import time, math
import gfx, telex
from gfx import fmt_num


# ============================================================ helpers
def badge(cv, th, x, y, label, size):
    """small rounded button hint like [A]"""
    w = max(size, cv.measure(label, int(size * 0.62), True)[0] + int(size * 0.5))
    cv.rect(x, y, w, size, th.LINE if not th.light else th.c((190, 190, 205)), radius=size // 3)
    cv.text(x + w // 2, y + int(size * 0.14), label, int(size * 0.62), th.FG, bold=True, anchor="c")
    return w


def hints(cv, th, x, y, size, pairs):
    for lab, txt in pairs:
        x += badge(cv, th, x, y, lab, size) + int(size * 0.25)
        x += cv.text(x, y + int(size * 0.12), txt, int(size * 0.62), th.SUB) + int(size * 0.7)
    return x


class Screen:
    pause = False        # pause the video while this screen is open
    backdrop = True      # dim the video behind it
    dock = "center"

    def scale(self, app):
        """he so phong to chu + khung cua man hinh nay (lay tu Cai dat > Giao dien > Co chu)"""
        return app.uscale()

    def sizers(self, app):
        """(px, fs): do dai va co chu da nhan he so phong to"""
        u, k = self.scale(app), app.k
        return (lambda n: max(1, int(n * k * u))), (lambda n: max(9, int(n * k * u)))

    def rect(self, app):
        W, H = app.W, app.H
        u = self.scale(app)
        if self.dock == "right":
            w = min(int((self.width or 470) * app.k * u), int(W * 0.74), W - 40)
            return W - w - app.px(14), app.px(14), w, H - app.px(28)
        w = min(int((self.width or 640) * app.k * u), W - 30)
        h = min(int((self.height or 600) * app.k * u), H - 24)
        return (W - w) // 2, (H - h) // 2, w, h

    width = None
    height = None

    def draw(self, app, cv, w, h): pass
    def key(self, app, name, rep): pass
    def tick(self, app): return False
    def on_open(self, app): pass
    def on_close(self, app): pass


# ============================================================ items + list screen
class Item:
    def __init__(self, label, kind="action", act=None, get=None, set=None, opts=None, lo=0, hi=0, step=1,
                 fmt=None, sub="", default=None, icon=None):
        self.label, self.kind, self.act, self.get, self.set = label, kind, act, get, set
        self.opts, self.lo, self.hi, self.step, self.fmt = opts, lo, hi, step, fmt
        self.sub, self.default, self.icon = sub, default, icon

    @property
    def selectable(self): return self.kind not in ("header", "info")

    def value(self):
        if self.get is None:
            return None
        v = self.get()
        if self.kind == "choice":
            for ov, ol in self.opts:
                if ov == v:
                    return ol
            return str(v)
        if self.kind == "toggle":
            return "Bật" if v else "Tắt"
        if self.kind == "slider":
            return self.fmt(v) if self.fmt else str(v)
        return str(v)

    def adjust(self, d):
        if self.kind == "choice" and self.opts:
            vals = [o[0] for o in self.opts]
            cur = self.get()
            i = vals.index(cur) if cur in vals else 0
            self.set(vals[(i + d) % len(vals)])
        elif self.kind == "toggle":
            self.set(not self.get())
        elif self.kind == "slider":
            v = max(self.lo, min(self.hi, self.get() + d * self.step))
            self.set(v)

    def activate(self):
        if self.kind in ("choice", "toggle"):
            self.adjust(1)
        elif self.kind == "slider":
            if self.default is not None:
                self.set(self.default)
        elif self.kind == "action" and self.act:
            self.act()


class ListScreen(Screen):
    def __init__(self, title, items, dock="center", pause=True, width=None, height=None, header=None,
                 header_h=0, footer=None, on_back=None, backdrop=True, on_change=None):
        self.title, self.items, self.dock, self.pause = title, items, dock, pause
        self.width, self.height, self.backdrop = width, height, backdrop
        self.header, self.header_h = header, header_h        # header(app, cv, x, y, w) draws custom block
        self.footer = footer
        self.on_back = on_back
        self.on_change = on_change
        self.cursor = next((i for i, it in enumerate(items) if it.selectable), 0)
        self.top = 0

    # -- navigation
    def _move(self, d):
        n = len(self.items)
        if not n: return
        c = self.cursor
        for _ in range(n):
            c = (c + d) % n
            if self.items[c].selectable:
                self.cursor = c; return

    def key(self, app, name, rep):
        it = self.items[self.cursor] if self.items else None
        if name == "up": self._move(-1)
        elif name == "down": self._move(1)
        elif name in ("l2", "r2"):
            for _ in range(6): self._move(-1 if name == "l2" else 1)
        elif name in ("left", "right") and it and it.kind in ("choice", "toggle", "slider"):
            it.adjust(-1 if name == "left" else 1)
            if self.on_change: self.on_change(app)
        elif name == "a" and it and not rep:
            it.activate()
            if self.on_change and it.kind in ("choice", "toggle", "slider"): self.on_change(app)
        elif name in ("b", "y", "menu") and not rep:
            (self.on_back or app.close_screen)()
        app.redraw_screen()

    def on_close(self, app): pass

    # -- drawing
    def draw(self, app, cv, w, h):
        th = app.th; px, fs = self.sizers(app)
        cv.clear((0, 0, 0, 0))
        cv.rect(0, 0, w, h, th.PS if self.dock == "right" else th.P, radius=px(18))
        pad = px(22)
        y = px(16)
        cv.text(pad, y, self.title, fs(26), th.FG, bold=True)
        cv.rect(pad, y + fs(26) + px(8), px(54), px(4), th.A, radius=px(2))
        y += fs(26) + px(22)
        if self.header:
            self.header(app, cv, pad, y, w - 2 * pad)
            y += self.header_h
        foot_h = px(34)
        rh = px(44)
        avail = h - y - foot_h - px(8)
        vis = max(1, avail // rh)
        if self.cursor < self.top: self.top = self.cursor
        if self.cursor >= self.top + vis: self.top = self.cursor - vis + 1
        self.top = max(0, min(self.top, max(0, len(self.items) - vis)))
        for i in range(self.top, min(len(self.items), self.top + vis)):
            it = self.items[i]
            ry = y + (i - self.top) * rh
            sel = (i == self.cursor) and it.selectable
            if sel:
                cv.rect(pad - px(8), ry, w - 2 * pad + px(16), rh - px(4), th.A, radius=px(10))
            fg = th.on_acc() if sel else th.FG
            sub = th.on_acc() if sel else th.SUB
            if it.kind == "header":
                cv.text(pad, ry + px(12), it.label.upper(), fs(14), th.A, bold=True)
                continue
            if it.kind == "info":
                cv.text(pad, ry + px(8), it.label, fs(17), th.SUB)
                continue
            tx = pad
            if it.icon:
                cv.icon(it.icon, pad, ry + px(7), px(28), fg)
                tx += px(40)
            maxlab = (w - 2 * pad) - (px(230) if it.get else px(60))
            cv.text(tx, ry + px(8), cv.fit(it.label, fs(20), maxlab), fs(20), fg)
            if it.sub and not it.get:
                cv.text(w - pad, ry + px(11), cv.fit(it.sub, fs(16), px(220)), fs(16), sub, anchor="r")
            val = it.value() if it.get else None
            if val is not None:
                if it.kind == "slider":
                    bw = px(110)
                    bx = w - pad - bw - px(88)
                    span = max(1, it.hi - it.lo)
                    cv.rect(bx, ry + px(19), bw, px(6), (0, 0, 0, 90) if sel else th.LINE, radius=px(3))
                    cv.rect(bx, ry + px(19), int(bw * (it.get() - it.lo) / span), px(6), fg, radius=px(3))
                    cv.text(w - pad, ry + px(8), val, fs(18), fg, anchor="r")
                else:
                    txt = ("<  " + val + "  >") if (sel and it.kind != "toggle") else val
                    col = fg if sel else (th.A if it.kind == "toggle" and it.get() else th.SUB)
                    cv.text(w - pad, ry + px(8), cv.fit(txt, fs(19), px(240)), fs(19), col, anchor="r", bold=(it.kind == "toggle"))
        if len(self.items) > vis:
            sh = max(px(20), int(avail * vis / len(self.items)))
            sy = y + int((avail - sh) * self.top / max(1, len(self.items) - vis))
            cv.rect(w - px(8), sy, px(4), sh, th.LINE, radius=px(2))
        fy = h - foot_h
        cv.rect(pad, fy - px(4), w - 2 * pad, 1, th.LINE)
        hs = self.footer or [("A", "Chọn"), ("B", "Quay lại"), ("<>", "Đổi")]
        hints(cv, th, pad, fy + px(4), px(24), hs)


# ============================================================ search keyboard
ROWS = ["1234567890", "qwertyuiop", "asdfghjkl.", "zxcvbnm@#_"]
SPECIAL = [("Telex", 0, 2), ("Dấu cách", 2, 4), ("Xóa", 6, 2), ("Tìm", 8, 2)]


class SearchScreen(Screen):
    pause = True
    width = 800
    height = 600

    def scale(self, app):
        return app.uscale(520)          # ban phim phai vua chieu cao man hinh
    TITLE = "Tìm kiếm"
    HINT = "Nhập từ khóa, @tác giả hoặc #hashtag"
    EMPTY_MSG = "Hãy nhập từ khóa"
    MAXLEN = 60
    rows = ROWS
    special = SPECIAL
    HINTS = [("A", "Gõ"), ("Y", "Xóa"), ("X", "Cách"), ("Start", "Tìm"), ("R1", "Telex"), ("B", "Đóng")]

    def __init__(self, chips, on_submit):
        self.raw = ""
        self.telex_on = True
        self.row, self.col = 1, 0           # row -1 = suggestion chips
        self.chip = 0
        self.chips = chips                  # [(label, query)]
        self.on_submit = on_submit
        self.t0 = time.time()
        self.blink = True

    def text(self):
        return telex.compose(self.raw) if self.telex_on else self.raw

    def tick(self, app):
        b = int((time.time() - self.t0) * 2) % 2 == 0
        if b != self.blink:
            self.blink = b; return True
        return False

    def _type(self, ch):
        if len(self.raw) < self.MAXLEN:
            self.raw += ch

    def _submit(self, app):
        q = self.text().strip()
        if not q:
            app.toast(self.EMPTY_MSG); return
        self.on_submit(q)

    def _press(self, app):
        if self.row == -1:
            if self.chips:
                self.on_submit(self.chips[self.chip][1])
            return
        if self.row == len(self.rows):
            for name, c0, span in self.special:
                if c0 <= self.col < c0 + span:
                    if name == "Telex": self.telex_on = not self.telex_on; app.toast("Gõ Telex: " + ("Bật" if self.telex_on else "Tắt"))
                    elif name == "Dấu cách": self._type(" ")
                    elif name == "Xóa": self.raw = self.raw[:-1]
                    else: self._submit(app)
            return
        self._type(self.rows[self.row][self.col])

    def key(self, app, name, rep):
        nrows = len(self.rows) + 1
        if name == "up":
            self.row = self.row - 1 if self.row > -1 else nrows - 1
            if self.row == -1 and not self.chips: self.row = nrows - 1
        elif name == "down":
            self.row = self.row + 1 if self.row < nrows - 1 else (-1 if self.chips else 0)
        elif name == "left":
            if self.row == -1 and self.chips: self.chip = (self.chip - 1) % len(self.chips)
            elif self.row == len(self.rows):
                i = next((i for i, s in enumerate(self.special) if s[1] <= self.col < s[1] + s[2]), 0)
                self.col = self.special[(i - 1) % len(self.special)][1]
            else: self.col = (self.col - 1) % 10
        elif name == "right":
            if self.row == -1 and self.chips: self.chip = (self.chip + 1) % len(self.chips)
            elif self.row == len(self.rows):
                i = next((i for i, s in enumerate(self.special) if s[1] <= self.col < s[1] + s[2]), 0)
                self.col = self.special[(i + 1) % len(self.special)][1]
            else: self.col = (self.col + 1) % 10
        elif name == "a" and not rep: self._press(app)
        elif name == "y": self.raw = self.raw[:-1]
        elif name == "x" and not rep: self._type(" ")
        elif name == "start" and not rep: self._submit(app)
        elif name == "r1" and not rep: self.telex_on = not self.telex_on
        elif name in ("b", "menu") and not rep: app.close_screen(); return
        app.redraw_screen()

    def draw(self, app, cv, w, h):
        th = app.th; px, fs = self.sizers(app)
        cv.clear((0, 0, 0, 0))
        cv.rect(0, 0, w, h, th.P, radius=px(18))
        pad = px(24)
        cv.text(pad, px(14), self.TITLE, fs(26), th.FG, bold=True)
        cv.rect(pad, px(14) + fs(26) + px(8), px(54), px(4), th.A, radius=px(2))
        y = px(14) + fs(26) + px(24)
        # query box
        qh = px(56)
        cv.rect(pad, y, w - 2 * pad, qh, th.LINE, radius=px(14))
        cv.icon("search", pad + px(12), y + px(12), px(32), th.SUB)
        t = self.text()
        shown = cv.fit(t[-80:], fs(26), w - 2 * pad - px(190)) if t else ""
        if not t:
            cv.text(pad + px(56), y + px(12), self.HINT, fs(20), th.SUB)
        else:
            tw = cv.text(pad + px(56), y + px(11), shown, fs(26), th.FG)
            if self.blink:
                cv.rect(pad + px(58) + tw, y + px(12), px(2), px(32), th.A)
        cv.text(w - pad - px(14), y + px(18), "Telex " + ("BẬT" if self.telex_on else "TẮT"), fs(15),
                th.A if self.telex_on else th.SUB, bold=True, anchor="r")
        y += qh + px(12)
        # suggestion chips
        ch = px(38)
        if self.chips:
            x = pad
            start = max(0, self.chip - 2) if self.row == -1 else 0
            for i in range(start, len(self.chips)):
                lab = self.chips[i][0]
                cw = cv.measure(lab, fs(16))[0] + px(26)
                if x + cw > w - pad:
                    break
                sel = (self.row == -1 and i == self.chip)
                cv.rect(x, y, cw, ch, th.A if sel else th.LINE, radius=ch // 2)
                cv.text(x + cw // 2, y + px(8), lab, fs(16), th.on_acc() if sel else th.FG, anchor="c")
                x += cw + px(8)
        y += ch + px(12)
        # keyboard
        kw = (w - 2 * pad) // 10
        kh = px(54)
        for r, row in enumerate(self.rows):
            for c, chx in enumerate(row):
                sel = (self.row == r and self.col == c)
                x = pad + c * kw
                cv.rect(x + px(3), y + px(3), kw - px(6), kh - px(6), th.A if sel else th.LINE, radius=px(10))
                cv.text(x + kw // 2, y + px(11), chx, fs(26), th.on_acc() if sel else th.FG, anchor="c", bold=sel)
            y += kh
        for name, c0, span in self.special:
            sel = (self.row == len(self.rows) and c0 <= self.col < c0 + span)
            x = pad + c0 * kw
            label = name if name != "Telex" else ("Telex: Bật" if self.telex_on else "Telex: Tắt")
            fill = th.A if sel else (th.A2 if name == "Tìm" and False else th.LINE)
            cv.rect(x + px(3), y + px(3), span * kw - px(6), kh - px(6), fill, radius=px(10))
            cv.text(x + span * kw // 2, y + px(13), label, fs(20), th.on_acc() if sel else th.FG, anchor="c", bold=True)
        fy = h - px(38)
        cv.rect(pad, fy - px(4), w - 2 * pad, 1, th.LINE)
        hints(cv, th, pad, fy + px(4), px(24), self.HINTS)



COMMENT_ROWS = ["1234567890", "qwertyuiop", "asdfghjkl,", "zxcvbnm.!?"]
COMMENT_SPECIAL = [("Telex", 0, 2), ("Dấu cách", 2, 4), ("Xóa", 6, 2), ("Gửi", 8, 2)]


class ComposeScreen(SearchScreen):
    """keyboard for writing a comment (same Telex keyboard as search)"""
    TITLE = "Viết bình luận"
    HINT = "Gõ bình luận của bạn..."
    EMPTY_MSG = "Hãy nhập bình luận"
    MAXLEN = 200
    rows = COMMENT_ROWS
    special = COMMENT_SPECIAL
    HINTS = [("A", "Gõ"), ("Y", "Xóa"), ("X", "Cách"), ("Start", "Gửi"), ("R1", "Telex"), ("B", "Đóng")]

    def __init__(self, on_submit):
        SearchScreen.__init__(self, [], on_submit)


ADDR_ROWS = ["1234567890", "qwertyuiop", "asdfghjkl-", "zxcvbnm./:"]


class AddrScreen(SearchScreen):
    """ban phim go dia chi (https://...) - khong dung Telex"""
    TITLE = "Địa chỉ nguồn dự phòng"
    HINT = "https://..."
    EMPTY_MSG = "Hãy nhập địa chỉ (bắt đầu bằng http)"
    MAXLEN = 120
    rows = ADDR_ROWS
    special = [("Telex", 0, 2), ("Dấu cách", 2, 4), ("Xóa", 6, 2), ("Lưu", 8, 2)]
    HINTS = [("A", "Gõ"), ("Y", "Xóa"), ("X", "Cách"), ("Start", "Lưu"), ("B", "Đóng")]

    def __init__(self, on_submit, text=""):
        SearchScreen.__init__(self, [], on_submit)
        self.telex_on = False
        self.raw = text or "https://"

    def _press(self, app):
        if self.row == len(self.rows):                 # "Telex" key does nothing here: addresses are typed as-is
            for name, c0, span in self.special:
                if c0 <= self.col < c0 + span and name == "Telex":
                    app.toast("Ô địa chỉ luôn gõ nguyên chữ"); return
        SearchScreen._press(self, app)

    def key(self, app, name, rep):
        if name == "r1":
            return
        SearchScreen.key(self, app, name, rep)


class NickScreen(AddrScreen):
    """ban phim go ten kenh TikTok cua minh (@ten_kenh) - chu thuong, so, _ va ."""
    TITLE = "Tên kênh TikTok của bạn"
    HINT = "ten_kenh"
    EMPTY_MSG = "Hãy nhập tên kênh (phần sau dấu @)"
    MAXLEN = 32
    rows = ["1234567890", "qwertyuiop", "asdfghjkl_", "zxcvbnm.__"]

    def __init__(self, on_submit, text=""):
        AddrScreen.__init__(self, on_submit, text)
        self.raw = text or ""


# ============================================================ comments
class CommentsScreen(Screen):
    dock = "right"
    pause = False
    backdrop = False
    width = 500

    def __init__(self, video, loader, on_write=None, on_delete=None):
        self.video = video
        self.on_write = on_write
        self.on_delete = on_delete
        self.items = []
        self.cursor = 0
        self.top = 0
        self.state = "loading"      # loading | ok | error
        self.more = False
        self.next = 0
        self.loader = loader        # loader(screen, cursor)
        self.busy = False

    def on_open(self, app):
        self.loader(self, 0)

    def got(self, app, res, append=False):
        self.busy = False
        if res is None:
            if not self.items: self.state = "error"
        else:
            items, nxt, more = res
            self.items = (self.items + items) if append else items
            self.next, self.more = nxt, more
            self.state = "ok"
        app.redraw_screen()

    def add_local(self, app, c):
        self.items.insert(0, c)
        self.cursor = 0; self.top = 0; self.state = "ok"
        app.redraw_screen()

    def key(self, app, name, rep):
        n = len(self.items)
        if name in ("x", "start") and not rep and self.on_write:
            self.on_write(self); return
        if name == "r1" and not rep and self.on_delete and n and self.items[self.cursor].get("mine"):
            c = self.items.pop(self.cursor)
            self.cursor = max(0, min(self.cursor, len(self.items) - 1))
            self.on_delete(c); app.redraw_screen(); return
        if name == "up": self.cursor = max(0, self.cursor - 1)
        elif name == "down": self.cursor = min(max(0, n - 1), self.cursor + 1)
        elif name == "l2": self.cursor = max(0, self.cursor - 4)
        elif name == "r2": self.cursor = min(max(0, n - 1), self.cursor + 4)
        elif name in ("b", "l1", "y", "menu") and not rep:
            app.close_screen(); return
        if self.more and not self.busy and self.cursor >= n - 3 and n:
            self.busy = True; self.loader(self, self.next)
        app.redraw_screen()

    def draw(self, app, cv, w, h):
        th = app.th; px, fs = self.sizers(app)
        cv.clear((0, 0, 0, 0))
        cv.rect(0, 0, w, h, th.PS, radius=px(18))
        pad = px(20)
        cv.text(pad, px(14), "Bình luận", fs(26), th.FG, bold=True)
        cnt = fmt_num(self.video.get("comments", 0)) if self.video.get("comments") else ""
        if cnt:
            cv.text(w - pad, px(20), cnt, fs(18), th.SUB, anchor="r")
        cv.rect(pad, px(14) + fs(26) + px(8), px(54), px(4), th.A, radius=px(2))
        y0 = px(14) + fs(26) + px(24)
        yb = h - px(40)
        if self.state == "loading":
            cv.text(w // 2, h // 2 - px(10), "Đang tải bình luận...", fs(20), th.SUB, anchor="c")
        elif self.state == "error" or not self.items:
            msg = "Không tải được bình luận" if self.state == "error" else "Chưa có bình luận - nhấn X để viết"
            cv.text(w // 2, h // 2 - px(10), msg, fs(20), th.SUB, anchor="c")
        else:
            # keep cursor visible: walk back from cursor until it fits
            def hgt(c):
                lines = cv.wrap(c["text"] or "(không có nội dung)", fs(18), w - 2 * pad - px(20), 5)
                return px(34) + len(lines) * fs(18) * 1.25 + px(14), lines
            top = min(self.top, self.cursor)
            while True:
                tot, ok = 0, False
                for i in range(top, self.cursor + 1):
                    tot += hgt(self.items[i])[0]
                if tot <= yb - y0 or top >= self.cursor:
                    break
                top += 1
            self.top = top
            y = y0
            for i in range(self.top, len(self.items)):
                c = self.items[i]
                ch, lines = hgt(c)
                if y + ch > yb and i != self.top:
                    break
                sel = i == self.cursor
                if sel:
                    cv.rect(pad - px(6), int(y), w - 2 * pad + px(12), int(ch - px(4)), th.LINE, radius=px(10))
                cv.text(pad, int(y) + px(6), cv.fit(c["user"], fs(16), w - 2 * pad - px(110)), fs(16), th.A, bold=True)
                cv.icon("heart", w - pad - px(78), int(y) + px(7), px(16), th.SUB)
                cv.text(w - pad - px(56), int(y) + px(6), fmt_num(c["likes"]), fs(15), th.SUB)
                ty = y + px(32)
                for ln in lines:
                    cv.text(pad, int(ty), ln, fs(18), th.FG)
                    ty += fs(18) * 1.25
                y += ch
        fy = h - px(36)
        cv.rect(pad, fy - px(4), w - 2 * pad, 1, th.LINE)
        hints(cv, th, pad, fy + px(2), px(24), [("^v", "Cuộn"), ("X", "Viết"), ("R1", "Xóa của bạn"), ("B", "Đóng")])


# ============================================================ dang nhap bang ma QR
class QrLoginScreen(Screen):
    """Hien ma QR; nguoi dung quet bang app TikTok tren dien thoai (giong dang nhap tren web)."""
    pause = True
    backdrop = True
    MAX_AUTO = 4            # so lan tu tao lai ma khi het han

    def __init__(self, on_done=None, session_factory=None):
        self.on_done = on_done
        self.factory = session_factory
        self.sess = None
        self.state = "loading"      # loading | new | scanned | finishing | done | error
        self.msg = ""
        self.matrix = None
        self.url = ""
        self.ttl = 120
        self.t0 = 0.0
        self.last_poll = 0.0
        self.busy = False
        self.dead = False
        self.gen = 0
        self.refreshes = 0
        self.last_left = -1
        self.errs = 0          # so lan loi lien tiep khi hoi trang thai (loi thoang qua thi bo qua)

    def scale(self, app):
        return app.uscale()

    def rect(self, app):
        return app.px(15), app.px(12), app.W - 2 * app.px(15), app.H - 2 * app.px(12)

    # ---- flow
    def on_open(self, app):
        import auth
        self.auth = auth
        self.refreshes = 0
        self._new_code(app)

    def on_close(self, app):
        self.dead = True

    def _new_code(self, app):
        self.gen += 1
        gen = self.gen
        self.state, self.msg, self.matrix, self.busy, self.errs = "loading", "", None, True, 0
        self.sess = self.factory() if self.factory else self.auth.QrSession()
        sess = self.sess

        def work():
            try:
                return sess.new_qr()
            except Exception as e:
                return e

        def done(res):
            if self.dead or gen != self.gen:
                return
            self.busy = False
            if isinstance(res, Exception) or not res:
                self.state, self.msg = "error", self.auth.explain(res if isinstance(res, Exception) else None)
            else:
                self.url, self.ttl, self.t0 = res["url"], res["ttl"], time.time()
                self.matrix = self.auth.matrix_for(self.url)
                self.state, self.last_poll = "new", time.time()
            app.redraw_screen()
        app.bg(work, done)

    def _poll(self, app):
        gen, sess = self.gen, self.sess
        self.busy = True

        def work():
            try:
                st = sess.poll()
                if st == "confirmed":
                    return ("confirmed", sess.save())
                return (st, None)
            except Exception as e:
                return ("err", e)

        def done(res):
            if self.dead or gen != self.gen:
                return
            self.busy = False
            self.last_poll = time.time()
            st, extra = res if res else ("err", None)
            if st == "confirmed":
                self.state = "done"
                app.close_screen()
                app.toast("Đã đăng nhập TikTok: %s" % extra, 3)
                if self.on_done:
                    self.on_done()
                return
            if st == "scanned":
                self.state = "scanned"
            elif st == "expired":
                self._expired(app); return
            elif st == "err":
                self.errs += 1
                if self.errs >= 3:
                    self.state, self.msg = "error", self.auth.explain(extra if isinstance(extra, Exception) else None)
            if st != "err":
                self.errs = 0
            app.redraw_screen()
        app.bg(work, done)

    def _expired(self, app):
        if self.refreshes < self.MAX_AUTO:
            self.refreshes += 1
            self._new_code(app)
        else:
            self.state, self.msg = "error", "Mã đã hết hạn - bấm A để tạo mã mới"
        app.redraw_screen()

    def tick(self, app):
        if self.dead or self.state not in ("new", "scanned"):
            return False
        now = time.time()
        left = int(self.ttl - (now - self.t0))
        if left <= 0 and not self.busy:
            self._expired(app); return False
        if not self.busy and now - self.last_poll >= self.auth.POLL_SECS:
            self._poll(app)
        if left != self.last_left:
            self.last_left = left
            return True
        return False

    def key(self, app, name, rep):
        if name == "a" and not rep and self.state in ("error", "new", "scanned") and not self.busy:
            self.refreshes = 0
            self._new_code(app); app.redraw_screen(); return
        if name in ("b", "y", "menu") and not rep:
            app.close_screen(); return
        app.redraw_screen()

    # ---- drawing
    def _draw_qr(self, cv, x, y, size):
        m = self.matrix
        cv.rect(x, y, size, size, (255, 255, 255, 255), radius=max(4, size // 40))
        if not m:
            return
        n = len(m)
        cell = max(1, size // (n + 6))                 # vien trang 3 o moi ben
        off = (size - cell * n) // 2
        black = (0, 0, 0, 255)
        for r in range(n):
            row, c = m[r], 0
            while c < n:
                if row[c]:
                    c0 = c
                    while c < n and row[c]:
                        c += 1
                    cv.rect(x + off + c0 * cell, y + off + r * cell, (c - c0) * cell, cell, black)
                else:
                    c += 1

    def draw(self, app, cv, w, h):
        th = app.th
        px, fs = self.sizers(app)
        cv.clear((0, 0, 0, 0))
        cv.rect(0, 0, w, h, th.PS, radius=px(18))
        pad = px(26)
        cv.text(pad, px(14), "Đăng nhập TikTok bằng mã QR", fs(28), th.FG, bold=True)
        cv.rect(pad, px(14) + fs(28) + px(8), px(54), px(4), th.A, radius=px(2))
        top = px(14) + fs(28) + px(28)
        foot_h = px(40)
        # QR ben trai
        qs = int(min(h - top - foot_h - px(10), w * 0.47))
        qx, qy = pad, top
        if self.matrix and self.state in ("new", "scanned"):
            self._draw_qr(cv, qx, qy, qs)
            if self.state == "scanned":
                cv.rect(qx, qy, qs, qs, (0, 0, 0, 170), radius=px(10))
                cv.icon("check", qx + qs // 2 - px(44), qy + qs // 2 - px(60), px(88), th.A)
                cv.text(qx + qs // 2, qy + qs // 2 + px(40), "Đã quét", fs(26), (255, 255, 255, 255), bold=True, anchor="c")
        else:
            cv.rect(qx, qy, qs, qs, th.LINE, radius=px(10))
            lab = {"loading": "Đang lấy mã...", "finishing": "Đang đăng nhập...", "error": "Không có mã"}.get(self.state, "")
            cv.text(qx + qs // 2, qy + qs // 2 - fs(12), lab, fs(22), th.SUB, anchor="c")
        # huong dan ben phai
        tx = qx + qs + px(30)
        tw = w - tx - pad
        y = top
        steps = ["Mở app TikTok trên điện thoại",
                 "Vào Hồ sơ, chạm biểu tượng mã QR rồi chọn Quét",
                 "Quét mã bên trái rồi bấm Đăng nhập trên điện thoại"]
        for i, st in enumerate(steps):
            r = fs(15)
            cv.circle(tx + r, y + r + px(2), r, th.A)
            cv.text(tx + r, y + px(2) + r - fs(11), str(i + 1), fs(20), th.on_acc(), bold=True, anchor="c")
            lines = cv.wrap(st, fs(22), tw - 2 * r - px(14), 4)
            ly = y
            for ln in lines:
                cv.text(tx + 2 * r + px(14), ly, ln, fs(22), th.FG); ly += int(fs(22) * 1.25)
            y = max(ly, y + 2 * r) + px(14)
        # trang thai
        y = max(y, top + qs - fs(26) * 3)
        left = max(0, int(self.ttl - (time.time() - self.t0)))
        if self.state == "new":
            txt, col = "Đang chờ quét... (mã hết hạn sau %ds)" % left, th.SUB
        elif self.state == "scanned":
            txt, col = "Đã quét - hãy bấm Đăng nhập trên điện thoại", th.A
        elif self.state == "loading":
            txt, col = "Đang kết nối TikTok...", th.SUB
        elif self.state == "error":
            txt, col = "Lỗi: " + (self.msg or "không rõ"), th.A
        else:
            txt, col = "", th.SUB
        for ln in cv.wrap(txt, fs(21), tw, 3):
            cv.text(tx, y, ln, fs(21), col, bold=(self.state in ("scanned", "error"))); y += int(fs(21) * 1.25)
        fy = h - foot_h
        cv.rect(pad, fy - px(4), w - 2 * pad, 1, th.LINE)
        hints(cv, th, pad, fy + px(4), px(26), [("A", "Tạo mã mới"), ("B", "Hủy")])


# ============================================================ tab kiểu TikTok điện thoại (v2.0.3)
class TabScreen(ListScreen):
    """Thanh tab ở đáy, L1/R1 đổi tab (trái/phải cũng đổi nếu dòng đang chọn không chỉnh được).
    tabs = [(ten, factory)], factory() tra ve mot ListScreen; muc va xu ly cua no giu nguyen."""
    BAR = 52

    def __init__(self, title, tabs, **kw):
        self.tabs, self.i = tabs, 0
        ListScreen.__init__(self, title, [], **kw)
        self._load(0)

    def _load(self, i):
        self.i = i % len(self.tabs)
        p = self.tabs[self.i][1]()
        self.title, self.items, self.on_change = p.title, p.items, p.on_change
        self.header, self.header_h = p.header, p.header_h
        self.cursor, self.top = p.cursor, 0
        self.footer = [("L1/R1", "Tab")] + list(p.footer or [("A", "Chọn"), ("B", "Đóng")])

    def key(self, app, name, rep):
        it = self.items[self.cursor] if self.items else None
        adj = it is not None and it.kind in ("choice", "toggle", "slider")
        if name in ("l1", "r1") or (name in ("left", "right") and not adj):
            if not rep:
                self._load(self.i + (-1 if name in ("l1", "left") else 1))
                app.redraw_screen()
            return
        ListScreen.key(self, app, name, rep)

    def draw(self, app, cv, w, h):
        px, fs = self.sizers(app)
        th, bar = app.th, px(self.BAR)
        ListScreen.draw(self, app, cv, w, h - bar)
        cv.rect(0, h - bar, w, bar, th.P, radius=px(14))
        tw = w // len(self.tabs)
        for n, (name, _) in enumerate(self.tabs):
            on, cx = n == self.i, n * tw + tw // 2
            if on:
                cv.rect(cx - px(18), h - bar + px(5), px(36), px(4), th.A, radius=px(2))
            cv.text(cx, h - bar + px(17), cv.fit(name, fs(17), tw - px(6)), fs(17),
                    th.FG if on else th.SUB, bold=on, anchor="c")
