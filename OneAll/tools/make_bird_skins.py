#!/usr/bin/env python3
# Dựng bộ biểu cảm cho Rồng và Phượng (giống 6 biểu cảm của chim): assets/bird/{rong,phuong}_{happy,blink,sad,bored,think,talk}.png
# Nguồn: chimbay/fly_rong.raw, chimbay/fly_phuong.raw (161x128 BGRA; phượng = chim lông cầu vồng, tạo bằng tools/make_phuong_from_image.py).  Chạy:  python3 tools/make_bird_skins.py  (cần Pillow + numpy)
#   happy : sprite gốc            blink : nháy mắt (nhắm mắt cười ^ ^, vẫn há miệng)
#   sad   : buồn, rơi lệ          bored : chán, lim dim + "zZ"
#   think : nghĩ, nhìn lên + bong bóng       talk : lo lắng há miệng (xen kẽ với sad khi báo lỗi để nhép miệng)
# Rồng và Phượng đều có khuôn mặt rõ nên đổi mắt / miệng / giọt lệ như chim.
import math, os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "bird")
FONT = os.path.join(ROOT, "assets", "DejaVuSans.ttf")
SS = 8                      # siêu lấy mẫu khi vẽ nét nhỏ
W, H = 161, 128
MOODS = ["happy", "blink", "sad", "bored", "think", "talk"]
INK = (62, 30, 22, 255)     # nét mi / miệng của rồng


def load_raw(name):
    d = open(os.path.join(ROOT, "chimbay", name), "rb").read()
    w, h = struct.unpack("<II", d[:8])
    assert (w, h) == (W, H) and len(d) == 8 + w * h * 4, name
    return Image.frombytes("RGBA", (w, h), d[8:], "raw", "BGRA")


# ---------------------------------------------------------------- tiện ích vẽ
class Layer:
    """Lớp vẽ trong suốt phóng SS lần; flush() thu nhỏ rồi chồng lên ảnh."""
    def __init__(self):
        self.im = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0)); self.d = ImageDraw.Draw(self.im)
    def line(self, pts, color, width):
        p = [(x * SS, y * SS) for x, y in pts]; self.d.line(p, fill=color, width=max(1, int(round(width * SS))), joint="curve")
        r = width * SS / 2
        for x, y in (p[0], p[-1]): self.d.ellipse([x - r, y - r, x + r, y + r], fill=color)
    def ellipse(self, cx, cy, rx, ry, fill, outline=None, ow=0.0):
        self.d.ellipse([(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS], fill=fill, outline=outline, width=int(round(ow * SS)))
    def poly(self, pts, fill):
        self.d.polygon([(x * SS, y * SS) for x, y in pts], fill=fill)
    def text(self, x, y, s, size, fill=(255, 255, 255, 255), stroke=(24, 34, 70, 255)):
        f = ImageFont.truetype(FONT, int(size * SS))
        self.d.text((x * SS, y * SS), s, font=f, fill=fill, stroke_width=max(1, int(0.55 * SS)), stroke_fill=stroke)
    def over(self, base):
        small = self.im.resize((W, H), Image.LANCZOS)
        out = base.copy(); out.alpha_composite(small); return out


def ellipse_mask(cx, cy, rx, ry):
    yy, xx = np.mgrid[0:H, 0:W]
    return (((xx + 0.5 - cx) / rx) ** 2 + ((yy + 0.5 - cy) / ry) ** 2) <= 1.0


def inpaint(img, mask, samples, keep=None, sigma=0.7):
    """Tô vùng mask bằng màu nội suy (Shepard) từ các điểm mẫu quanh vùng; viền mềm 0.7px. keep(màu) lọc bớt điểm mẫu không hợp (vd lông kem)."""
    a = np.asarray(img).astype(np.float64)
    sp = [(x, y, a[int(y), int(x)]) for x, y in samples if 0 <= int(x) < W and 0 <= int(y) < H and a[int(y), int(x), 3] > 200]
    if keep:
        good = [t for t in sp if keep(t[2])]
        if len(good) >= 6: sp = good
    ys, xs = np.nonzero(mask)
    out = a.copy()
    for y, x in zip(ys, xs):
        ws = np.array([1.0 / (((x + .5 - sx) ** 2 + (y + .5 - sy) ** 2) ** 1.5 + 1e-6) for sx, sy, _ in sp])
        col = sum(w * c for w, (_, _, c) in zip(ws, sp)) / ws.sum()
        out[y, x] = col
    soft = Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(sigma))
    m = (np.asarray(soft).astype(np.float64) / 255.0)[..., None]
    res = a * (1 - m) + out * m
    res[..., 3] = a[..., 3]
    return Image.fromarray(np.clip(res, 0, 255).astype(np.uint8), "RGBA")


def ring(cx, cy, rx, ry, n=56):
    return [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]


# ---------------------------------------------------------------- RỒNG
EYES = [(67.2, 49.0), (92.8, 49.0)]      # tâm hai mắt (trái, phải)
ERX, ERY = 6.2, 9.8                       # nửa rộng / nửa cao của mắt
MOUTH = (80.0, 64.6)                      # dưới mũi
SLOPE = 0.45                              # độ xiên mi khi buồn


def is_skin(c):
    """Màu da cam của mặt rồng (loại lông kem/trắng, lá xanh, viền tối)."""
    r, g, b = float(c[0]), float(c[1]), float(c[2])
    return r > 205 and 115 < g < 200 and b < 125 and (r - b) > 105


def dragon_cover(img, cx, cy, side, kind):
    """Che một phần mắt bằng màu da quanh mắt. kind: "full" | ("lid", dy) | ("slant", k).  side: -1 mắt trái, +1 mắt phải."""
    yy, xx = np.mgrid[0:H, 0:W]
    core = ellipse_mask(cx, cy, ERX + 1.3, ERY + 1.3)
    if isinstance(kind, str):
        m = core
    elif kind[0] == "lid":                # mi trên ngang: che phía trên đường y = cy + dy
        m = core & ((yy + 0.5) < cy + kind[1])
    else:                                 # mi xiên (buồn): đầu trong cao, đầu ngoài thấp
        inner = -side
        m = core & ((yy + 0.5) < cy + 0.5 - kind[1] * ((xx + 0.5 - cx) * inner))
    pts = ring(cx, cy, ERX + 2.2, ERY + 2.2) + ring(cx, cy, ERX + 3.4, ERY + 3.4) + ring(cx, cy, ERX + 4.6, ERY + 4.6)
    return inpaint(img, m, pts, keep=is_skin)


def dragon(mood, base):
    img = base.copy(); L = Layer()
    if mood == "happy":
        return img
    if mood == "blink":                   # nhắm mắt cười ^ ^
        for cx, cy in EYES:
            img = dragon_cover(img, cx, cy, 0, "full")
            pts = [(cx + 5.6 * math.cos(math.radians(a)), cy + 2.0 - 4.4 * math.sin(math.radians(a))) for a in range(20, 161, 10)]
            L.line(pts, INK, 1.7)
        return L.over(img)
    if mood == "bored":                   # lim dim: che nửa trên, đường mi thẳng, zZ
        for cx, cy in EYES:
            img = dragon_cover(img, cx, cy, 0, ("lid", 1.5))
            L.line([(cx - 6.0, cy + 1.6), (cx + 6.0, cy + 1.6)], INK, 1.6)
        L.text(126.5, 11.0, "z", 8); L.text(133.5, 1.0, "Z", 12)
        return L.over(img)
    if mood in ("sad", "talk"):           # mi xiên buồn + giọt lệ; sad: miệng mếu, talk: miệng há
        for (cx, cy), side in zip(EYES, (-1, 1)):
            img = dragon_cover(img, cx, cy, side, ("slant", SLOPE))
            inner = -side
            L.line([(cx - inner * 6.6, cy + 0.5 + SLOPE * 6.6), (cx + inner * 6.6, cy + 0.5 - SLOPE * 6.6)], INK, 1.5)
        tx, ty = 62.0, 60.0               # giọt lệ dưới mắt trái
        L.poly([(tx, ty - 3.4), (tx - 2.1, ty + 0.4), (tx + 2.1, ty + 0.4)], (125, 205, 255, 255))
        L.ellipse(tx, ty + 1.2, 2.2, 2.2, (125, 205, 255, 255), outline=(40, 110, 190, 255), ow=0.35)
        L.ellipse(tx - 0.7, ty + 0.7, 0.6, 0.6, (255, 255, 255, 255))
        mx, my = MOUTH
        if mood == "sad":                 # miệng mếu
            pts = [(mx + 5.2 * math.cos(math.radians(a)), my + 3.0 + 3.0 * math.sin(math.radians(a))) for a in range(200, 341, 10)]
            L.line(pts, (125, 55, 40, 255), 1.3)
        else:                             # miệng há
            L.ellipse(mx, my, 4.8, 3.4, (95, 24, 32, 255), outline=(60, 18, 20, 255), ow=0.5)
            L.ellipse(mx, my + 1.5, 3.1, 1.5, (238, 112, 124, 255))
        return L.over(img)
    if mood == "think":                   # mắt nhìn lên: dời nhãn cầu lên 3px + bong bóng suy nghĩ
        a_old = np.asarray(base)
        for cx, cy in EYES:
            img = dragon_cover(img, cx, cy, 0, "full")
        a_new = np.asarray(img).copy()
        for cx, cy in EYES:
            ys, xs = np.nonzero(ellipse_mask(cx, cy, ERX, ERY))
            for y, x in zip(ys, xs):
                if y - 3 >= 0:
                    a_new[y - 3, x] = a_old[y, x]
        img = Image.fromarray(a_new, "RGBA")
        for x, y, r in ((116.0, 27.0, 1.7), (123.0, 19.0, 2.6), (132.0, 8.5, 4.0)):
            L.ellipse(x, y, r, r, (255, 255, 255, 255), outline=(150, 175, 215, 255), ow=0.4)
        return L.over(img)
    raise ValueError(mood)


# ---------------------------------------------------------------- PHƯỢNG (chim lông cầu vồng; sprite tạo bằng tools/make_phuong_from_image.py)
LEYE, REYE = (75.5, 56.0), (100.6, 51.2)  # tâm mắt trái / phải (nhìn từ phía người xem)
PRX, PRY = 8.6, 9.3                       # nửa rộng / nửa cao của mắt (gồm viền đen)
PMOUTH = (91.5, 68.0)                     # giữa miệng
PINK = (45, 34, 62, 255)                  # nét mi / miệng


def is_fur(c):
    """Lông mặt sáng, ít màu (xám lavender / kem): loại lông cầu vồng, mỏ cam, viền đen."""
    r, g, b = float(c[0]), float(c[1]), float(c[2])
    return min(r, g, b) > 180 and (max(r, g, b) - min(r, g, b)) < 50


def is_chin(c):
    """Lông cằm/má quanh miệng: sáng vừa, ít màu (xám lavender tới kem); loại mỏ cam, lông cầu vồng, vùng tối."""
    r, g, b = float(c[0]), float(c[1]), float(c[2])
    return min(r, g, b) > 135 and (max(r, g, b) - min(r, g, b)) < 48


def p_cover(img, cx, cy, side, kind, rx=PRX, ry=PRY):
    """Che một phần mắt bằng màu lông mặt. kind: "full" | ("lid", dy) | ("slant", k); side -1 mắt trái, +1 mắt phải."""
    yy, xx = np.mgrid[0:H, 0:W]
    core = ellipse_mask(cx, cy, rx + 1.2, ry + 1.2)
    if isinstance(kind, str):
        m = core
    elif kind[0] == "lid":
        m = core & ((yy + 0.5) < cy + kind[1])
    else:
        inner = -side
        m = core & ((yy + 0.5) < cy + 0.5 - kind[1] * ((xx + 0.5 - cx) * inner))
    pts = ring(cx, cy, rx + 2.4, ry + 2.4) + ring(cx, cy, rx + 3.6, ry + 3.6) + ring(cx, cy, rx + 4.8, ry + 4.8)
    return inpaint(img, m, pts, keep=is_fur)


def p_close_mouth(img, L, style):
    """Khép mỏ: xoá phần miệng há (tô bằng màu lông cằm), vẽ mỏ dưới màu cam + đường khép. style: flat | frown."""
    yy, xx = np.mgrid[0:H, 0:W]
    mx, my = PMOUTH
    m = ellipse_mask(mx - 0.3, my + 1.2, 10.4, 7.6) & ((yy + 0.5) >= 63.2)
    pts = ring(mx, my + 1.0, 12.5, 9.5) + ring(mx, my + 1.0, 14.0, 11.0) + ring(mx, my + 1.0, 15.5, 12.5)
    img = inpaint(img, m, pts, keep=is_chin, sigma=1.3)
    L.ellipse(mx, 66.0, 7.4, 3.5, (244, 143, 52, 255), outline=(176, 84, 30, 255), ow=0.5)
    L.ellipse(mx - 1.2, 65.4, 4.2, 1.5, (255, 178, 96, 255))
    if style == "frown":
        pts = [(mx - 6.8 + 13.6 * i / 14, 64.9 - 1.7 * (1 - ((i - 7) / 7.0) ** 2)) for i in range(15)]
    else:
        pts = [(mx - 6.8, 63.9), (mx + 6.8, 63.9)]
    L.line(pts, (150, 66, 24, 255), 1.0)
    return img


def phuong(mood, base):
    img = base.copy(); L = Layer(); eyes = ((LEYE, -1), (REYE, 1))
    if mood == "happy":
        return img
    if mood == "blink":                   # nhắm mắt cười, vẫn há miệng như chim
        for (cx, cy), side in eyes:
            img = p_cover(img, cx, cy, side, "full")
            L.line([(cx + 6.6 * math.cos(math.radians(a)), cy + 2.4 - 5.0 * math.sin(math.radians(a))) for a in range(20, 161, 10)], PINK, 1.8)
        return L.over(img)
    if mood == "bored":                   # lim dim, miệng khép phẳng, zZ
        for (cx, cy), side in eyes:
            img = p_cover(img, cx, cy, side, ("lid", 1.2))
            L.line([(cx - 7.0, cy + 1.3), (cx + 7.0, cy + 1.3)], PINK, 1.7)
        img = p_close_mouth(img, L, "flat")
        L.text(127.5, 12.0, "z", 8); L.text(134.5, 2.0, "Z", 12)
        return L.over(img)
    if mood in ("sad", "talk"):           # mi xiên buồn + giọt lệ; sad: khép mỏ mếu, talk: há miệng
        for (cx, cy), side in eyes:
            img = p_cover(img, cx, cy, side, ("slant", 0.5))
            inner = -side
            L.line([(cx - inner * 7.4, cy + 0.5 + 0.5 * 7.4), (cx + inner * 7.4, cy + 0.5 - 0.5 * 7.4)], PINK, 1.7)
        if mood == "sad":
            img = p_close_mouth(img, L, "frown")
        tx, ty = 70.5, 68.0               # giọt lệ dưới mắt trái
        L.poly([(tx, ty - 3.4), (tx - 2.1, ty + 0.4), (tx + 2.1, ty + 0.4)], (125, 205, 255, 255))
        L.ellipse(tx, ty + 1.2, 2.2, 2.2, (125, 205, 255, 255), outline=(40, 110, 190, 255), ow=0.35)
        L.ellipse(tx - 0.7, ty + 0.7, 0.6, 0.6, (255, 255, 255, 255))
        return L.over(img)
    if mood == "think":                   # nhìn lên: dời tròng mắt lên 3px trong khung mắt, miệng khép + bong bóng nghĩ
        a_old = np.asarray(base).copy(); cur = img
        inner = [ellipse_mask(cx, cy, PRX - 1.7, PRY - 1.7) for (cx, cy), _ in eyes]
        for ((cx, cy), side), m in zip(eyes, inner):          # xoá tròng mắt cũ, trả lại màu lòng trắng
            pts = ring(cx, cy, PRX - 1.0, PRY - 1.0)
            cur = inpaint(cur, m, pts, keep=lambda c: min(float(c[0]), float(c[1]), float(c[2])) > 200)
        a_new = np.asarray(cur).copy()
        for m in inner:
            ys, xs = np.nonzero(m)
            for y, x in zip(ys, xs):
                if m[y - 3, x] if y - 3 >= 0 else False:
                    a_new[y - 3, x] = a_old[y, x]
        img = p_close_mouth(Image.fromarray(a_new, "RGBA"), L, "flat")
        for x, y, r in ((126.0, 30.0, 1.7), (133.0, 21.0, 2.6), (142.0, 10.5, 4.0)):
            L.ellipse(x, y, r, r, (255, 255, 255, 255), outline=(150, 175, 215, 255), ow=0.4)
        return L.over(img)
    raise ValueError(mood)


def main():
    os.makedirs(OUT, exist_ok=True)
    for skin, fn, raw in (("rong", dragon, "fly_rong.raw"), ("phuong", phuong, "fly_phuong.raw")):
        base = load_raw(raw)
        for mood in MOODS:
            im = fn(mood, base)
            assert im.size == (W, H) and im.mode == "RGBA"
            im.save(os.path.join(OUT, f"{skin}_{mood}.png"), optimize=True)
    print("xong:", ", ".join(sorted(f for f in os.listdir(OUT) if not f.startswith("bird_"))))


if __name__ == "__main__":
    sys.exit(main())
