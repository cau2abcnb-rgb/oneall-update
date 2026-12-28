# -*- coding: utf-8 -*-
"""Giao dien kieu iOS 26: nen chuyen mau, the kinh mo bo tron, tieu de lon, thanh nut noi."""
import re, zlib
import truyen

WHITE = (255, 255, 255)
_bg = {}


def panel(cv, x, y, w, h, r, color, alpha, rim=0):
    """Tam kinh: chu nhat bo tron trong suot, them vien sang mong."""
    x, y, w, h = int(x), int(y), int(w), int(h)
    if w < 2 or h < 2:
        return
    r = int(min(r, w // 2, h // 2))
    fill, edge = tuple(color[:3]) + (alpha,), WHITE + (rim,)
    if hasattr(cv, "s"):                                  # pygame
        pg = cv.pg
        s = pg.Surface((w, h), pg.SRCALPHA, 32)
        pg.draw.rect(s, fill, (0, 0, w, h), 0, r)
        if rim:
            pg.draw.rect(s, edge, (0, 0, w, h), 1, r)
        cv.s.blit(s, (x, y))
    else:
        from PIL import Image, ImageDraw
        s = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(s).rounded_rectangle([0, 0, w - 1, h - 1], r, fill=fill, outline=edge if rim else None)
        if x >= 0 and y >= 0 and hasattr(cv, "im"):
            cv.im.alpha_composite(s, (x, y))


def wallpaper(cv):
    """Nen chuyen mau co vai quang mau; ve nho roi phong to, luu lai de khong ve lai."""
    base, accent = truyen.COL["bg"], truyen.COL["sel"]
    key = (cv.w, cv.h, base, accent, hasattr(cv, "s"))
    if key not in _bg:
        sw, sh = 64, 48
        px = bytearray()
        glows = ((8, 4, 34, accent), (60, 14, 30, (175, 82, 222)), (40, 50, 36, (48, 176, 199)))
        for y in range(sh):
            for x in range(sw):
                c = list(base[:3])
                for gx, gy, rad, col in glows:
                    a = max(0.0, 1 - ((x - gx) ** 2 + (y - gy) ** 2) ** 0.5 / rad) * 0.34
                    c = [c[i] + (col[i] - c[i]) * a for i in range(3)]
                px += bytes(int(v) for v in c) + b"\xff"
        if hasattr(cv, "s"):
            pg = cv.pg
            _bg[key] = pg.transform.smoothscale(pg.image.frombuffer(bytes(px), (sw, sh), "RGBA"), (cv.w, cv.h))
        else:
            from PIL import Image
            _bg[key] = Image.frombytes("RGBA", (sw, sh), bytes(px)).resize((cv.w, cv.h), Image.BICUBIC)
    if hasattr(cv, "s"):
        cv.s.blit(_bg[key], (0, 0))
    else:
        cv.im.paste(_bg[key], (0, 0))


def glass(cv, x, y, w, h, r, strong=False):
    light = sum(truyen.COL["bg"][:3]) > 380
    a = (215 if strong else 165) if light else (46 if strong else 24)
    panel(cv, x, y, w, h, r, WHITE, a, 190 if light else 55)


class Glass:
    def ios_header(self, cv, title):
        wallpaper(cv)
        cv.text(self.px(32), self.px(20), title.capitalize() if title.isupper() else title,
                self.fs(36), truyen.COL["fg"], bold=True)

    def ios_bar(self, cv, text):
        """Thanh goi y noi o day man hinh."""
        text = re.sub(r" {2,}", " | ", text)
        size = self.fs(15)
        w = cv.measure(text, size)[0] + self.px(40)
        x, y = (cv.w - w) // 2, cv.h - self.px(42)
        panel(cv, x, y, w, self.px(34), self.px(17), truyen.COL["panel"], 225, 70)
        cv.text(cv.w // 2, y + self.px(8), text, size, truyen.COL["fg"], anchor="c")

    def draw_menu(self, cv, m):
        if getattr(m, "reader", None):
            return self.draw_reader(cv, m)
        if getattr(m, "tiles", None):
            return self.draw_tiles(cv, m)
        COL, n = truyen.COL, len(m.rows)
        self.ios_header(cv, m.title)
        x, w, top, rh = self.px(28), cv.w - self.px(56), self.px(82), self.px(60)
        vis = max(1, (cv.h - top - self.px(58)) // rh)
        m.top = max(0, min(max(m.top, m.cur - vis + 1), m.cur, n - vis))
        shown = m.rows[m.top:m.top + vis]
        if not shown:
            cv.text(cv.w // 2, cv.h // 2, m.empty, self.fs(20), COL["sub"], anchor="c")
        else:
            glass(cv, x, top, w, rh * len(shown) + self.px(8), self.px(26))
        for k, r in enumerate(shown):
            y, sel = top + self.px(4) + k * rh, m.top + k == m.cur
            if sel:
                panel(cv, x + self.px(6), y + self.px(2), w - self.px(12), rh - self.px(4), rh // 2, COL["sel"], 235, 110)
            elif k and m.top + k - 1 != m.cur:
                cv.shade(x + self.px(24), y, w - self.px(48), 1, 60, COL["sub"][:3])
            ink = COL["seltxt"] if sel else COL["fg"]
            label = r.label() if callable(r.label) else r.label
            value = str(r.sub() if callable(r.sub) else r.sub or "")
            size = self.fs(17)
            while value and cv.measure(value, size)[0] > w // 2:
                value = value[:-4] + "..."
            cv.text(x + self.px(28), y + self.px(18), cv.wrap(label, self.fs(21), w // 2, 2)[0], self.fs(21), ink, bold=sel)
            cv.text(x + w - self.px(46), y + self.px(20), value, size, ink if sel else COL["sub"], anchor="r")
            cv.text(x + w - self.px(28), y + self.px(14), "›", self.fs(26), ink if sel else COL["sub"], anchor="c")
        self.ios_bar(cv, ("Trái/Phải  Đổi      " if getattr(m, "adjust", None) else "") + "A  Chọn      B  %s      %d/%d" % ("Thoát" if len(self.stack) < 2 else "Quay lại",
                                                           min(m.cur + 1, n), n))

    def draw_tiles(self, cv, m):
        COL, n, cols = truyen.COL, len(m.rows), m.tiles()
        self.ios_header(cv, m.title)
        gap, top = self.px(14), self.px(82)
        tw = (cv.w - gap * (cols + 1)) // cols
        ch = (cv.h - top - self.px(58)) // 2 - self.px(40)
        iw = min(tw, int(ch / 1.35))
        th = ch + self.px(30) if m.cover else self.px(46)
        step = th + (gap if m.cover else self.px(10))
        vis = max(1, (cv.h - top - self.px(48)) // step)
        m.top = min(max(m.top, m.cur // cols - vis + 1), m.cur // cols)
        if not n:
            cv.text(cv.w // 2, cv.h // 2, m.empty, self.fs(20), COL["sub"], anchor="c")
        for i in range(m.top * cols, min(n, (m.top + vis) * cols)):
            r, sel = m.rows[i], i == m.cur
            x, y = gap + (i % cols) * (tw + gap), top + (i // cols - m.top) * step
            if not m.cover:                                  # vien thuoc the loai
                if sel:
                    panel(cv, x, y, tw, th, th // 2, COL["sel"], 240, 120)
                else:
                    glass(cv, x, y, tw, th, th // 2)
                cv.text(x + tw // 2, y + self.px(12), r.label, self.fs(18), COL["seltxt" if sel else "fg"], anchor="c")
                continue
            x += (tw - iw) // 2
            if sel:
                panel(cv, x - 6, y - 6, iw + 12, ch + 12, self.px(18), COL["sel"], 255)
            img = self.tr_img(r.path, iw, ch) if r.path else None
            if img is not None:
                cv.image(img, x, y)
            else:
                color = truyen.PALETTE[zlib.crc32(r.label.encode()) % len(truyen.PALETTE)]
                panel(cv, x, y, iw, ch, self.px(14), color, 255, 80)
                for k, line in enumerate(cv.wrap(r.label, self.fs(18), iw - 12, 6)[:5]):
                    cv.text(x + iw // 2, y + ch // 4 + k * self.fs(24), line, self.fs(18), WHITE + (255,), anchor="c")
            badge = getattr(r, "badge", "")
            if badge:                                        # FULL (xanh) / THIẾU n chương (cam)
                size = self.fs(13)
                bw = cv.measure(badge, size)[0] + self.px(18)
                panel(cv, x + self.px(6), y + self.px(6), bw, self.px(26), self.px(13),
                      (30, 135, 70) if badge == "FULL" else (175, 90, 20), 255, 110)
                cv.text(x + self.px(15), y + self.px(11), badge, size, WHITE + (255,))
            lines = cv.wrap(r.label, self.fs(15), iw - 14, 2)
            cv.text(x, y + ch + self.px(9), lines[0] + ("..." if len(lines) > 1 else ""), self.fs(15),
                    COL["sel" if sel else "fg"], bold=sel)
        self.ios_bar(cv, "A  Chọn      B  Quay lại      %d/%d" % (min(m.cur + 1, n), n))
