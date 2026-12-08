# -*- coding: utf-8 -*-
"""Nghe nhac (Thu gian) - giao dien tay cam. Ve bang gfx cua GiaiTri, phat bang mpv, logic trong player/music_core."""
import os, sys, time, json, select, queue, threading, traceback, math, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
GT = os.path.join(HERE, "..", "GiaiTri")
sys.path.insert(0, GT)
sys.path.insert(0, HERE)            # HERE dung truoc: 'ui' la ui.py cua Nghe nhac, khong phai cua GiaiTri
import gfx, ytapi, ytplay                     # noqa: E402  (module cua GiaiTri)
import music_core as mc                       # noqa: E402
import player as P                            # noqa: E402
import music_archive as ia                    # noqa: E402

LOG = os.environ.get("MUSIC_LOG") or os.path.join(HERE, "music.log")
PORT = int(os.environ.get("MUSIC_PORT", "8810"))
DATA = os.path.join(HERE, "data")
SETTINGS_PATH = os.path.join(DATA, "settings.json")
LISTS_PATH = os.path.join(DATA, "lists.json")
ACC = (254, 44, 85)
ACC2 = (37, 244, 238)
WHITE = (255, 255, 255)
GREY = (170, 170, 185)
BG = (12, 10, 22)
TRACK_SRC = {"sd": "Thẻ", "yt": "YouTube", "ia": "Archive"}
EQ_ORDER = list(mc.EQ_PRESETS.keys())          # chi preset: chua co trinh chinh tung dai nen khong cho chon "tu chinh"
SLEEP_ORDER = list(mc.SLEEP_CHOICES)
NOW_PATH = os.path.join(DATA, "now.txt")          # trang thai cho widget Dashboard (C++ doc)
CONTROL_PATH = os.path.join(DATA, "control.txt")  # lenh tu Dashboard (C++ ghi): "toggle" | "next" | "prev"
ART_DIR = os.path.join(DATA, "art")               # anh bia tai ve (IA / YouTube)
LYR_DIR = os.path.join(DATA, "lyrics")            # loi bai hat tai ve
LED_X, LED_Y = 40, 112                            # vi tri o thoi gian/chu tren nen LED
PAD_PRESS = ("down", "rep")                       # rep = giu nut de lap


def log(msg):
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(time.strftime("%H:%M:%S ") + msg + "\n")
    except Exception:
        pass


def fmt_t(sec):
    sec = int(max(0, sec or 0))
    return "%d:%02d" % (sec // 60, sec % 60)


# ---------------------------------------------------------------- ve giao dien (tach rieng, de chinh mau/bo cuc)
TOP = (16, 12, 34)
BOT = (6, 5, 12)
CARD = (26, 23, 44)
CARD_SEL = (42, 37, 68)
BAR = (18, 15, 32)
GOLD = (255, 190, 60)
SRC_COLOR = {"sd": ACC, "yt": (255, 92, 92), "ia": GOLD}
HDR_H = 96
FOOT_H = 56


def _mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def backdrop(cv, W, H):
    """Nen gradient doc (tu tim den)."""
    steps = 48
    for i in range(steps):
        y0 = i * H // steps
        y1 = (i + 1) * H // steps
        cv.rect(0, y0, W, y1 - y0 + 1, _mix(TOP, BOT, i / float(steps)) + (255,))


def header(cv, W, title, sub=""):
    cv.rect(0, 0, W, HDR_H, BAR + (255,))
    cv.rect(36, 24, 7, 48, ACC + (255,), radius=3)
    cv.text(58, 20, cv.fit(title, 30, W - 100, bold=True), 30, WHITE, bold=True)
    if sub:
        cv.text(58, 58, cv.fit(sub, 16, W - 100), 16, GREY)


def pill(cv, x, y, text, color, size=15, pad=14):
    w = cv.measure(text, size, True)[0] + 2 * pad
    cv.rect(x, y, w, size + 14, color + (255,), radius=(size + 14) // 2)
    cv.text(x + pad, y + 6, text, size, (12, 10, 22), bold=True)
    return w


def avatar(cv, cx, cy, r, letter, color):
    cv.circle(cx, cy, r, color + (255,))
    cv.text(cx, cy - r // 2 - 1, (letter or "?")[:1].upper(), r, (12, 10, 22), bold=True, anchor="c")


def draw_list(scr, app, cv):
    W, H = app.W, app.H
    backdrop(cv, W, H)
    header(cv, W, scr.title, scr.hint)
    if not scr.items:
        cv.rect(40, HDR_H + 60, W - 80, 120, CARD + (255,), radius=16)
        cv.text(W // 2, HDR_H + 92, getattr(scr, "empty", "Trống"), 22, GREY, anchor="c")
    row_h, gap = 66, 9
    top_y = HDR_H + 16
    visible = max(1, (H - FOOT_H - top_y) // (row_h + gap))
    first = max(0, min(scr.cursor - visible // 2, len(scr.items) - visible))
    for row, idx in enumerate(range(first, min(len(scr.items), first + visible))):
        it = scr.items[idx]
        y = top_y + row * (row_h + gap)
        sel = idx == scr.cursor
        cv.rect(30, y, W - 60, row_h, (CARD_SEL if sel else CARD) + (255,), radius=14)
        if sel:
            cv.rect(30, y + 8, 5, row_h - 16, ACC + (255,), radius=3)
        tr = it.track or {}
        color = SRC_COLOR.get(tr.get("src"), ACC2)
        if it.track:
            avatar(cv, 74, y + row_h // 2, 22, it.label, color)
        elif it.adjust:
            cv.circle(74, y + row_h // 2, 22, ACC2 + (255,))
        elif it.icon:
            cv.circle(74, y + row_h // 2, 22, (ACC[0], ACC[1], ACC[2], 255) if sel else (60, 56, 88, 255))
            cv.icon(it.icon, 74 - 13, y + row_h // 2 - 13, 26, WHITE)
        else:
            cv.circle(74, y + row_h // 2, 22, (60, 56, 88, 255))
        tx = 110
        label = cv.fit(it.label, 22, W - tx - 220, bold=True)
        cv.text(tx, y + 12, label, 22, WHITE if sel else (205, 205, 220), bold=True)
        if it.sub:
            cv.text(tx, y + 40, cv.fit(it.sub, 16, W - tx - 220), 16, GREY)
        if it.adjust:
            cv.text(W - 48, y + row_h // 2 - 12, "‹   ›", 22, ACC2, anchor="r")
            cv.text(W - 60, y + row_h // 2 - 12, it.sub, 18, ACC2, bold=True, anchor="r")
        elif it.track:
            pill(cv, W - 170, y + row_h // 2 - 14, TRACK_SRC.get(tr.get("src"), ""), color, size=15)
    draw_bar(app, cv)


def _toggle(cv, x, y, on):
    cv.rect(x, y, 60, 32, (ACC if on else (60, 56, 88)) + (255,), radius=16)
    kx = x + 34 if on else x + 4
    cv.circle(kx + 12, y + 16, 12, WHITE + (255,))


def _slider(cv, x, y, w, frac, label):
    cv.rect(x, y + 12, w, 6, (60, 56, 88, 255), radius=3)
    fw = max(0, min(w, int(w * frac)))
    if fw > 0:
        cv.rect(x, y + 12, fw, 6, ACC2 + (255,), radius=3)
    cv.circle(x + fw, y + 15, 11, WHITE + (255,))
    cv.text(x + w + 20, y + 4, label, 20, ACC2, bold=True)


def _chips(cv, x, y, options, idx):
    cx = x
    for i, label in enumerate(options):
        tw = cv.measure(label, 16, True)[0] + 26
        on = i == idx
        cv.rect(cx, y, tw, 32, (ACC if on else (44, 40, 66)) + (255,), radius=16)
        cv.text(cx + tw // 2, y + 7, label, 16, WHITE if on else GREY, bold=on, anchor="c")
        cx += tw + 8
    return cx


def draw_settings(scr, app, cv):
    W, H = app.W, app.H
    backdrop(cv, W, H)
    row_h, gh = 66, 40
    # tinh vi tri moi dong (ke ca tieu de nhom) roi cuon de dong dang chon luon hien
    pos, y, last_group = [], HDR_H + 14, None
    for it in scr.items:
        if it.group and it.group != last_group:
            y += gh
            last_group = it.group
        pos.append(y)
        y += row_h
    content_bottom = H - FOOT_H - 8
    off = 0
    if scr.items:
        cur_top = pos[scr.cursor]
        cur_bot = cur_top + row_h
        if cur_bot > content_bottom:
            off = cur_bot - content_bottom
    last_group = None
    for idx, it in enumerate(scr.items):
        y = pos[idx] - off
        if it.group and it.group != last_group:
            gy = y - gh + 6
            if gy >= HDR_H:
                cv.text(44, gy, it.group.upper(), 14, ACC2, bold=True)
                cv.rect(44, gy + 22, W - 88, 1, (50, 46, 72, 255))
            last_group = it.group
        if y + row_h < HDR_H or y > content_bottom:
            continue                     # ngoai vung hien thi
        sel = idx == scr.cursor
        cv.rect(30, y, W - 60, row_h - 8, (CARD_SEL if sel else CARD) + (255,), radius=14)
        if sel:
            cv.rect(30, y + 8, 5, row_h - 24, ACC + (255,), radius=3)
        cv.text(60, y + 9, cv.fit(it.label, 21, 420, bold=True), 21, WHITE if sel else (205, 205, 220), bold=True)
        if it.sub:
            cv.text(60, y + 34, cv.fit(it.sub, 15, 420), 15, GREY)
        rx = W - 60
        if it.kind == "toggle":
            _toggle(cv, rx - 60, y + 12, bool(it.on))
        elif it.kind == "slider":
            _slider(cv, rx - 300, y + 12, 220, it.value or 0.0, it.vlabel or "")
        elif it.kind == "choice":
            total = sum(cv.measure(o, 16, True)[0] + 34 for o in it.options) + 8 * len(it.options)
            _chips(cv, rx - total, y + 12, it.options, it.value if isinstance(it.value, int) else 0)
        elif it.kind == "info":
            cv.text(rx, y + 22, cv.fit(it.sub or "", 16, 360), 16, GREY, anchor="r")
    header(cv, W, scr.title, scr.hint)     # ve sau cung de che phan dong dang cuon qua
    draw_bar(app, cv)


def draw_keys(scr, app, cv):
    W, H = app.W, app.H
    backdrop(cv, W, H)
    header(cv, W, scr.title, "Dùng phím hướng để chọn, A để nhập")
    cv.rect(40, HDR_H + 16, W - 80, 62, CARD + (255,), radius=14)
    shown = (scr.text or "")
    cv.text(62, HDR_H + 30, cv.fit(shown or "Nhập nội dung…", 26, W - 140, bold=True), 26,
            WHITE if shown else GREY, bold=bool(shown))
    cv.rect(62 + min(cv.measure(shown or "", 26, True)[0], W - 160), HDR_H + 30, 3, 30, ACC2 + (255,))
    cols, cw, ch, gap = 10, 84, 58, 8
    x0 = (W - (cols * cw + (cols - 1) * gap)) // 2
    y0 = HDR_H + 110
    for i, k in enumerate(scr.KEYS):
        r, c = divmod(i, cols)
        x, y = x0 + c * (cw + gap), y0 + r * (ch + gap)
        sel = i == scr.cur
        cv.rect(x, y, cw, ch, (ACC if sel else CARD) + (255,), radius=12)
        cv.text(x + cw // 2, y + 17, k, 20 if len(k) == 1 else 17, WHITE, bold=True, anchor="c")
    cv.text(W // 2, H - FOOT_H - 34, "A nhập · Y xóa · START tìm · B hủy", 16, GREY, anchor="c")
    draw_bar(app, cv)


def draw_disc(cv, cx, cy, R):
    # quang sang hong quanh dia nhac (cac vong tron mo dan ra nen)
    for k in range(6, 0, -1):
        t = 0.05 + 0.035 * (6 - k)
        cv.circle(cx, cy, R + k * 9, _mix(BOT, ACC, t) + (255,))
    cv.circle(cx, cy, R, (24, 20, 40, 255))
    for k in range(1, 6):                       # rang dia (vong tron long nhau)
        cv.circle(cx, cy, R - k * 18, (34, 30, 56, 255))
    cv.circle(cx, cy, 46, (ACC[0], ACC[1], ACC[2], 255))
    cv.circle(cx, cy, 8, (12, 10, 22, 255))


def current_lyric(app, tr):
    """Dong loi dang hat (de hien duoi luoi LED). None neu khong co loi hoac dang tat."""
    if not tr or not app.s.get("lyrics", True):
        return None
    lyr = app.lyrics_for(tr)
    if not lyr or lyr.get("state") != "done":
        return None
    if lyr.get("synced"):
        idx = mc.lyric_index(lyr["synced"], app.pos)
        return lyr["synced"][idx][1] if idx >= 0 else None
    pl = lyr.get("plain") or []
    return pl[0] if pl else None


def draw_lyrics(app, cv, tr):
    """Loi bai hat ben phai (4 dong). Loi dong bo thi dong dang hat sang hon."""
    if not tr or not app.s.get("lyrics", True):
        return
    lyr = app.lyrics_for(tr)
    if not lyr:
        return
    x, y0, w = 540, 368, app.W - 540 - 40
    st = lyr.get("state")
    if st == "loading":
        cv.text(x, y0, "Đang tìm lời bài hát...", 18, GREY)
        return
    if st != "done":
        cv.text(x, y0, "Không có lời bài hát", 18, GREY)
        return
    if lyr.get("synced"):
        idx = mc.lyric_index(lyr["synced"], app.pos)
        lines = [txt for _, txt in lyr["synced"]]
        start = max(0, idx - 1) if idx >= 0 else 0
        for k in range(4):
            j = start + k
            if j >= len(lines):
                break
            hi = (j == idx)
            size = 22 if hi else 18
            cv.text(x, y0 + k * 40, cv.fit(lines[j] or "...", size, w, bold=hi), size,
                    WHITE if hi else GREY, bold=hi)
    else:
        for k, line in enumerate(lyr.get("plain", [])[:4]):
            cv.text(x, y0 + k * 40, cv.fit(line, 18, w), 18, (205, 205, 220))


def draw_now(scr, app, cv):
    W, H = app.W, app.H
    tr = app.player.current()
    view = app.s.get("view", "disc")
    title = tr.get("title", "") if tr else "Chưa phát bài nào"
    artist = (tr.get("artist", "") if tr else "") or ""
    if view in ("led", "wave"):
        # mpv da ve phổ LED lam nen (khung trong suot tu ben duoi); ta chi ve chu va dieu khien
        header(cv, W, "Đang phát", "")                       # dau trang dac; giua man trong suot (nen LED)
        cv.rect(LED_X, LED_Y, 150, 46, (14, 12, 28, 200), radius=10)
        cv.text(LED_X + 12, LED_Y + 7, fmt_t(app.pos), 30, (255, 70, 200), bold=True)
        cv.shade(0, 468, W, H - 468 - FOOT_H, 150)              # lop mo duoi, de doc chu va nut
        line = current_lyric(app, tr)
        if line:
            cv.text(LED_X, 484, cv.fit(line, 24, W - 2 * LED_X, bold=True), 24, WHITE, bold=True)
        cv.text(LED_X, 520, cv.fit((title + ("  ·  " + artist if artist else "")) or " ", 18, W - 2 * LED_X), 18, GREY)
    else:
        backdrop(cv, W, H)
        header(cv, W, "Đang phát", "")
        img = app.art_image(tr, 340) if (view == "cover" and tr) else None
        if img is not None:
            cv.image(img, 130, 160)
        else:
            draw_disc(cv, 300, 330, 170)
        tx = 540
        cv.text(tx, 170, cv.fit(title, 36, W - tx - 40, bold=True), 36, WHITE, bold=True)
        cv.text(tx, 222, cv.fit(artist or " ", 22, W - tx - 40), 22, GREY)
        if tr:
            pill(cv, tx, 262, TRACK_SRC.get(tr.get("src"), ""), SRC_COLOR.get(tr.get("src"), ACC2), size=15)
        state = "Tạm dừng" if app.paused else ("Đang phát" if tr else "")
        cv.text(tx, 310, state, 20, ACC2, bold=True)
        left = app.player.sleep_left()
        if left:
            cv.text(tx, 344, "Tắt sau %s" % fmt_t(left), 18, ACC)
        draw_lyrics(app, cv, tr)
    # thanh tien trinh
    bx, bw, by = 80, W - 160, 560
    frac = max(0.0, min(1.0, (app.pos / app.dur))) if app.dur else 0.0
    cv.rect(bx, by, bw, 8, (50, 46, 72, 255), radius=4)
    cv.rect(bx, by, int(bw * frac), 8, ACC + (255,), radius=4)
    cv.circle(bx + int(bw * frac), by + 4, 9, WHITE + (255,))
    cv.text(bx, by + 18, fmt_t(app.pos), 18, GREY)
    cv.text(bx + bw, by + 18, fmt_t(app.dur), 18, GREY, anchor="r")
    # dieu khien: truoc - phat/dung - sau (ve bang hinh)
    mx, my = W // 2, 640
    cv.text(mx - 70, my - 16, "<<", 30, WHITE, bold=True, anchor="c")
    cv.text(mx + 115, my - 16, ">>", 30, WHITE, bold=True, anchor="c")
    cv.circle(mx + 30, my, 36, ACC + (255,))
    cv.icon("pause" if not app.paused else "play", mx + 30 - 19, my - 19, 38, (12, 10, 22, 255))
    cv.text(W // 2, H - FOOT_H - 34, "A tạm dừng · ←/→ bài trước/sau · X yêu thích · Y playlist · B quay lại", 16, GREY, anchor="c")
    draw_bar(app, cv)


def draw_bar(app, cv):
    """Thanh duoi: bai dang phat (khi co) va thong bao ngan."""
    W, H = app.W, app.H
    cur = app.player.current()
    if cur:
        cv.rect(0, H - FOOT_H, W, FOOT_H, BAR + (255,))
        cv.text(28, H - FOOT_H + 16, cv.fit(cur.get("title", ""), 20, W - 320, bold=True), 20, WHITE, bold=True)
        st = "Tạm dừng" if app.paused else "Đang phát"
        cv.text(W - 28, H - FOOT_H + 18, st + "  " + fmt_t(app.pos), 18, ACC2, bold=True, anchor="r")
    if app.now() < app.toast_until and app.toast_txt:
        cv.rect(W // 2 - 300, H - 110, 600, 44, (0, 0, 0, 220), radius=22)
        cv.text(W // 2, H - 100, cv.fit(app.toast_txt, 18, 570), 18, WHITE, anchor="c")


# ---------------------------------------------------------------- man hinh
class Item:
    def __init__(self, label, sub="", act=None, adjust=None, track=None, icon=None,
                 kind=None, group=None, value=None, options=None, on=None, vlabel=None):
        self.label, self.sub, self.act, self.adjust, self.track = label, sub, act, adjust, track
        self.icon = icon
        self.kind = kind          # None | "toggle" | "slider" | "choice" | "info" (cai dat)
        self.group = group        # tieu de nhom (cai dat)
        self.value = value        # gia tri 0..1 cho thanh truot
        self.options = options    # nhan cac lua chon (kieu chip)
        self.on = on              # trang thai bat/tat
        self.vlabel = vlabel      # nhan gia tri ben canh thanh truot


class ListScreen:
    """Danh sach co con tro. A = chon, B = quay lai, X/Y = hanh dong phu cua muc (neu co).
    refresh (neu co) duoc goi khi du lieu thay doi, de man hinh hien gia tri moi."""
    def __init__(self, title, items, hint="A chọn · B quay lại", on_x=None, on_y=None):
        self.title, self.items, self.cursor, self.hint = title, items, 0, hint
        self.on_x, self.on_y = on_x, on_y
        self.refresh = None

    def set_items(self, items):
        self.items = items
        self.cursor = min(self.cursor, max(0, len(items) - 1))

    def move(self, d):
        if self.items:
            self.cursor = max(0, min(len(self.items) - 1, self.cursor + d))

    def current(self):
        return self.items[self.cursor] if 0 <= self.cursor < len(self.items) else None

    def draw(self, app, cv):
        draw_list(self, app, cv)


class SettingsScreen(ListScreen):
    """Cai dat: nhom ro rang, cong tac bat/tat, thanh truot, nut chon kieu chip."""
    def draw(self, app, cv):
        draw_settings(self, app, cv)


class KeyScreen:
    """Ban phim tim kiem tren man hinh (chi dung tay cam). Nut 'OK' gui cau tim."""
    KEYS = list("abcdefghijklmnopqrstuvwxyz0123456789") + ["_", "XÓA", "OK"]

    def __init__(self, title, on_submit, text=""):
        self.title, self.on_submit = title, on_submit
        self.text = text or ""
        self.cur = 0

    def move(self, dx, dy=0):
        cols = 10
        n = len(self.KEYS)
        r, c = divmod(self.cur, cols)
        r = max(0, min((n - 1) // cols, r + dy))
        c = max(0, min(cols - 1, c + dx))
        self.cur = min(n - 1, r * cols + c)

    def press(self):
        k = self.KEYS[self.cur]
        if k == "OK":
            return ("submit", self.text)
        if k == "XÓA":
            self.text = self.text[:-1]
        elif len(self.text) < 200:
            self.text += (" " if k == "_" else k)
        return None

    def draw(self, app, cv):
        draw_keys(self, app, cv)


class NowScreen:
    def __init__(self):
        self.title = "Đang phát"
        self.refresh = None

    def move(self, d):
        pass

    def current(self):
        return None

    def draw(self, app, cv):
        draw_now(self, app, cv)


class App:
    def __init__(self, sock=None, mpv=None, pad=None, W=1024, H=768, now=time.time, resolver=None):
        self.W, self.H = W, H
        self.mpv = mpv
        self.pad = pad
        self.sock = sock
        self.now = now
        self.s = mc.load_settings(SETTINGS_PATH)
        self.s["sleep_min"] = 0               # hen gio chi ap dung cho lan nghe nay, khong khoi phuc khi mo lai app
        self.lists = mc.load_lists(LISTS_PATH)
        self.pos, self.dur, self.paused = 0.0, 0.0, False
        self.loaded = False
        self.bgq = queue.Queue()
        self.running = True
        self.dirty = True
        self.toast_txt, self.toast_until = "", 0.0
        self.art_mem = {}                     # (ma_bai, co, che_do, anh_rieng) -> anh da giai ma | False = khong co anh
        self.art_pending, self.art_fail = set(), set()
        self.lyr_mem = {}                     # ma_bai -> {"state", "synced", "plain"}
        self.player = P.Player(self.mpv, self.s, relay_port=PORT,
                               resolver=resolver or self._resolve_yt, now=now,
                               ia_resolver=self._resolve_ia)
        self.last_flush = 0.0
        self.last_now = 0.0
        self.stack = [self.home()]

    # --------------------------------------------------- tien ich
    @staticmethod
    def tkey(tr):
        tr = tr or {}
        return str(tr.get("id") or tr.get("path") or "")

    def _resolve_yt(self, vid):
        return ytplay.resolve(vid)

    def _resolve_ia(self, ident):
        return ia.pick_audio_file(ia.fetch(ia.build_meta_url(ident)), ident)

    def toast(self, msg, secs=2.5):
        self.toast_txt, self.toast_until = msg, self.now() + secs
        self.dirty = True

    def bg(self, work, done):
        def run():
            try:
                res = work()
            except Exception as e:                      # bao loi cho man hinh, khong lam sap app
                if isinstance(e, OSError):              # loi mang / khong co Internet: 1 dong, khong can traceback
                    log("bg: khong tai duoc (%s)" % (e,))
                else:
                    log("bg loi: %r\n%s" % (e, traceback.format_exc()))
                res = e
            self.bgq.put((done, res))
        threading.Thread(target=run, daemon=True).start()

    def draw_bar(self, cv):
        draw_bar(self, cv)

    def screen(self):
        return self.stack[-1]

    def push(self, scr):
        self.stack.append(scr)
        self.dirty = True

    def pop(self):
        if len(self.stack) > 1:
            self.stack.pop()
        self.dirty = True

    def save(self):
        try:
            os.makedirs(DATA, exist_ok=True)
            mc.save_settings(SETTINGS_PATH, self.s)
            mc.save_lists(LISTS_PATH, self.lists)
        except Exception as e:
            log("luu that bai: %r" % (e,))
        self._refresh_screens()

    def _refresh_screens(self):
        """Sau moi thay doi du lieu, lam moi cac man dang mo (trang chu, yeu thich, playlist, cai dat)."""
        for scr in list(self.stack):
            fn = getattr(scr, "refresh", None)
            if fn:
                try:
                    fn()
                except Exception as e:
                    log("lam moi man loi: %r" % (e,))
        self.dirty = True

    # --------------------------------------------------- anh bia & loi bai hat
    def _art_cache(self, tr):
        return os.path.join(ART_DIR, hashlib.md5(self.tkey(tr).encode("utf-8")).hexdigest() + ".img")

    def _remote_art_url(self, tr):
        if tr.get("src") == "ia":
            return ia.cover_url(tr.get("id", ""))
        if tr.get("src") == "yt":
            return tr.get("thumb") or ("https://i.ytimg.com/vi/%s/mqdefault.jpg" % tr.get("id", ""))
        return ""

    def _art_bytes(self, tr):
        custom = self.s.get("cover_custom") or ""
        if self.s.get("cover_mode") == "custom" and custom:
            try:
                with open(custom, "rb") as f:
                    return f.read(4 * 1024 * 1024)
            except OSError:
                return None
        if tr.get("src") == "sd" and tr.get("path"):
            return mc.local_cover_bytes(tr["path"])
        try:
            with open(self._art_cache(tr), "rb") as f:
                return f.read()
        except OSError:
            return None

    def art_image(self, tr, size):
        """Anh bia da cat vuong size x size, hoac None. Ket qua duoc nho lai de khong doc the SD moi khung hinh."""
        if not tr:
            return None
        key = (self.tkey(tr), size, self.s.get("cover_mode"), self.s.get("cover_custom") or "")
        if key in self.art_mem:
            v = self.art_mem[key]
            return None if v is False else v
        data = self._art_bytes(tr)
        if data is None:
            if tr.get("src") in ("yt", "ia"):
                self.ensure_art(tr)               # chua co: tai ve roi moi nho; chua nho "khong co"
                return None
            self.art_mem[key] = False
            return None
        try:
            img = gfx.load_image(data, size, size)
        except Exception as e:
            log("giai ma anh loi: %r" % (e,))
            img = None
        self.art_mem[key] = img if img is not None else False
        return None if img is None else img

    def ensure_art(self, tr):
        tk = self.tkey(tr)
        url = self._remote_art_url(tr)
        if not url or tk in self.art_pending or tk in self.art_fail:
            return
        path = self._art_cache(tr)
        if os.path.isfile(path):
            return
        self.art_pending.add(tk)

        def work():
            data = ia.fetch_bytes(url)
            if len(data) < 64:
                raise ValueError("anh qua nho")
            os.makedirs(ART_DIR, exist_ok=True)
            tmp = path + ".tmp"
            with open(tmp, "wb") as f:
                f.write(data)
            os.replace(tmp, path)
            return tk

        def done(res):
            self.art_pending.discard(tk)
            if isinstance(res, Exception):
                self.art_fail.add(tk)
            else:
                self._forget_art(tk)
            self.dirty = True
        self.bg(work, done)

    def _forget_art(self, tk):
        for k in [k for k in self.art_mem if k[0] == tk]:
            del self.art_mem[k]

    def _lyr_cache(self, tk):
        return os.path.join(LYR_DIR, hashlib.md5(tk.encode("utf-8")).hexdigest() + ".json")

    def lyrics_for(self, tr):
        """Loi cua bai: file .lrc/.txt cung thu muc -> ban da luu -> tai tu lrclib. None neu tat hien loi."""
        if not tr or not self.s.get("lyrics", True):
            return None
        tk = self.tkey(tr)
        if tk in self.lyr_mem:
            return self.lyr_mem[tk]
        lyr = mc.local_lyrics(tr["path"]) if (tr.get("src") == "sd" and tr.get("path")) else None
        if lyr is None:
            try:
                with open(self._lyr_cache(tk), encoding="utf-8") as f:
                    lyr = json.load(f)
            except (OSError, ValueError):
                lyr = None
        if lyr is None:
            artist, title = (tr.get("artist") or "").strip(), (tr.get("title") or "").strip()
            if not artist or not title:
                lyr = {"state": "none", "synced": [], "plain": []}
            else:
                lyr = {"state": "loading", "synced": [], "plain": []}
                self._fetch_lyrics(tk, artist, title)
        self.lyr_mem[tk] = lyr
        return lyr

    def _fetch_lyrics(self, tk, artist, title):
        cur = self.player.current()
        dur = int(self.dur) if (cur and self.tkey(cur) == tk) else 0

        def work():
            return ia.fetch_lyrics(artist, title, dur)

        def done(res):
            if isinstance(res, Exception) or not res:
                self.lyr_mem[tk] = {"state": "none", "synced": [], "plain": []}
            else:
                self.lyr_mem[tk] = res
                try:
                    os.makedirs(LYR_DIR, exist_ok=True)
                    with open(self._lyr_cache(tk), "w", encoding="utf-8") as f:
                        json.dump(res, f, ensure_ascii=False)
                except OSError as e:
                    log("luu loi that bai: %r" % (e,))
            self.dirty = True
        self.bg(work, done)

    # --------------------------------------------------- phat
    def play_list(self, tracks, start=0):
        if not tracks:
            self.toast("Không có bài nào")
            return
        self.player.set_queue(tracks, start)
        self._play_current(start)

    def _started(self):
        self.loaded = True
        self.pos, self.dur = 0.0, 0.0
        self.push_now()

    def _play_current(self, i):
        self.loaded = False
        try:
            self.player.play_index(i)
        except Exception as e:
            log("phat loi: %r" % (e,))
            self.toast("Không phát được bài này")
            return
        self._started()

    def _step(self, fwd):
        """Sang bai truoc/sau. Bai loi thi bo qua, thu bai ke tiep (toi da mot vong hang doi)."""
        n = max(1, len(self.player.queue))
        self.loaded = False
        for _ in range(n):
            try:
                ok = self.player.play_next() if fwd else self.player.play_prev()
            except Exception as e:
                log("bo qua bai loi: %r" % (e,))
                self.toast("Bài này không phát được, chuyển bài khác")
                continue
            if ok:
                self._started()
                return True
            return False
        self.toast("Không phát được bài nào")
        return False

    def push_now(self):
        if not any(isinstance(s, NowScreen) for s in self.stack):
            self.push(NowScreen())
        self.dirty = True

    def on_eof(self):
        if not self.loaded:
            return
        if not self._step(True):
            self.toast("Hết danh sách")

    def toggle_pause(self):
        if self.mpv and self.player.current():
            self.paused = not self.paused
            self.mpv.set("pause", self.paused)
            self.write_now()

    # --------------------------------------------------- widget Dashboard (ghi/doc file nho)
    def write_now(self):
        tr = self.player.current()
        state = "none" if not tr else ("pause" if self.paused else "play")
        # 5 dong: ten bai, ca si, trang thai, vi tri (giay), tong thoi luong (giay). Widget Dashboard doc file nay.
        lines = [(tr.get("title", "") if tr else "").replace("\n", " "),
                 (tr.get("artist", "") if tr else "").replace("\n", " "), state,
                 "%d" % int(self.pos or 0), "%d" % int(self.dur or 0)]
        content = "\n".join(lines) + "\n"
        if content == getattr(self, "_now_written", None):
            return                       # khong doi thi khong ghi the SD
        try:
            os.makedirs(DATA, exist_ok=True)
            tmp = NOW_PATH + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(content)
            os.replace(tmp, NOW_PATH)
            self._now_written = content
        except OSError as e:
            log("ghi now.txt loi: %r" % (e,))

    def poll_control(self):
        try:
            with open(CONTROL_PATH, encoding="utf-8") as f:
                cmd = f.read().strip()
        except OSError:
            return
        try:
            os.remove(CONTROL_PATH)
        except OSError:
            pass
        if cmd == "toggle":
            self.toggle_pause()
        elif cmd in ("next", "prev"):
            if self.mpv and self.player.current():
                self._step(cmd == "next")      # Dashboard: Phai = bai sau, Trai = bai truoc
                self.write_now()

    def dispatch_pad(self, events):
        """events: [(ten_nut, 'down'|'up'|'rep')]. Chi nut nhan va nut giu moi lap (xem PAD_PRESS)."""
        for n, st in events:
            if st in PAD_PRESS:
                self.handle(n)

    def on_mpv(self, ev):
        if ev.get("event") != "property-change":
            return
        nm, val = ev.get("name"), ev.get("data")
        if nm == "time-pos" and val is not None:
            self.pos = float(val); self.dirty = True
        elif nm == "duration" and val:
            self.dur = float(val)
        elif nm == "pause":
            self.paused = bool(val); self.dirty = True
        elif nm == "eof-reached" and val:
            self.on_eof()

    # --------------------------------------------------- man hinh chinh
    def home_items(self):
        return [
            Item("Thư viện trong thẻ", "Nhạc trong thư mục Music", act=self.open_library, icon="note"),
            Item("Tìm bài hát", "Tìm trong thẻ, YouTube, Internet Archive", act=self.open_search, icon="search"),
            Item("Nhạc Việt mới nhất", "Chọn thể loại", act=self.open_genres, icon="star"),
            Item("Yêu thích", "%d bài" % len(self.lists["favorites"]), act=self.open_favorites, icon="heart"),
            Item("Playlist", "%d danh sách" % len(self.lists["playlists"]), act=self.open_playlists, icon="save"),
            Item("Đang phát", "", act=lambda: self.push_now() if self.player.current() else self.toast("Chưa phát bài nào"), icon="play"),
            Item("Cài đặt", "Hiển thị, lặp lại, hẹn giờ, EQ, âm lượng", act=self.open_settings, icon="gear"),
        ]

    def home(self):
        scr = ListScreen("Nghe nhạc", self.home_items(), hint="A chọn · B thoát")
        scr.refresh = lambda: scr.set_items(self.home_items())
        return scr

    def open_library(self):
        root = self.s["music_root"]
        self.toast("Đang quét thư viện...", 1.5)

        def done(res):
            tracks = [] if isinstance(res, Exception) else res
            self.push(self.track_screen("Thư viện trong thẻ", tracks, empty="Không thấy nhạc trong " + root))
        self.bg(lambda: mc.scan_library(root), done)

    def open_favorites(self):
        self.push(self.track_screen("Yêu thích", self.lists["favorites"], empty="Chưa có bài yêu thích",
                                    source=lambda: self.lists["favorites"]))

    def playlist_items(self):
        items = [Item("+ Tạo playlist mới", "", act=self.new_playlist)]
        for name, tracks in self.lists["playlists"].items():
            def open_pl(n=name):
                self.push(self.track_screen(
                    n, self.lists["playlists"].get(n, []), empty="Playlist trống",
                    source=(lambda n=n: self.lists["playlists"].get(n, [])),
                    on_x=(lambda it, n=n: self.del_from_playlist(n, it.track)),
                    hint="A phát · X gỡ khỏi playlist (nhấn 2 lần) · Y thêm playlist · B quay lại"))
            it = Item(name, "%d bài" % len(tracks), act=open_pl)
            it.pl_name = name
            items.append(it)
        return items

    def confirm_twice(self, key, action, msg):
        """Thao tac xoa: lan 1 chi bao, lan 2 cung mot muc moi thuc hien."""
        if getattr(self, "_confirm", None) == key:
            self._confirm = None
            action()
        else:
            self._confirm = key
            self.toast(msg, 3.0)

    def del_playlist(self, name):
        def go():
            try:
                mc.remove_playlist(self.lists, name)
                self.save()
                self.toast("Đã xóa playlist " + name)
            except ValueError as e:
                self.toast(str(e))
        self.confirm_twice(("pl", name), go, "Nhấn X lần nữa để xóa playlist \"%s\"" % name)

    def del_from_playlist(self, name, track):
        if not track:
            return
        def go():
            mc.remove_from_playlist(self.lists, name, track.get("id"))
            self.save()
            self.toast("Đã gỡ bài khỏi " + name)
        self.confirm_twice(("tr", name, track.get("id")), go, "Nhấn X lần nữa để gỡ bài khỏi playlist")

    def open_playlists(self):
        scr = ListScreen("Playlist", self.playlist_items(), hint="A mở · X xóa (nhấn 2 lần) · B quay lại")
        scr.refresh = lambda: scr.set_items(self.playlist_items())
        scr.on_x = lambda it: self.del_playlist(it.pl_name) if getattr(it, "pl_name", None) else None
        self.push(scr)

    def new_playlist(self):
        def submit(text):
            try:
                mc.create_playlist(self.lists, text)
                self.save()
                self.toast("Đã tạo playlist")
            except ValueError as e:
                self.toast(str(e))
            self.pop()
        self.push(KeyScreen("Tên playlist", submit))

    def genres_items(self):
        return [Item(label, "mới nhất " + str(self.year()), act=(lambda k=key: self.search_genre(k)))
                for key, label in mc.GENRES.items()]

    def year(self):
        return time.gmtime(self.now()).tm_year

    def open_genres(self):
        self.push(ListScreen("Nhạc Việt mới nhất", self.genres_items(), hint="A tìm · B quay lại"))

    def search_genre(self, key):
        q = mc.latest_queries(key, self.year())[0]
        self.online_search(q, title="Nhạc Việt mới nhất")

    def open_search(self):
        def submit(text):
            if text.strip():
                self.pop()
                self.online_search(text, title="Kết quả: " + text)
        self.push(KeyScreen("Tìm bài hát", submit))

    # --------------------------------------------------- tim tren 3 nguon
    def online_search(self, q, title):
        self.toast("Đang tìm...", 1.5)
        root = self.s["music_root"]

        def work():
            out = {"local": [], "yt": [], "ia": []}
            if q:
                out["local"] = mc.search_tracks(mc.scan_library(root), q)
            key = None
            try:
                key = ytapi.read_key()
            except Exception:
                key = None
            if self.s["online_yt"]:
                try:
                    if key:
                        items, _ = ytapi.search_page(key, q, None, order="date")
                    else:
                        items, _ = ytplay.search_page(q)
                    out["yt"] = [{"id": it["vid"], "src": "yt", "title": it.get("title", ""),
                                  "artist": it.get("channel", ""), "thumb": it.get("thumb", "")}
                                 for it in items if it.get("vid")]
                except Exception as e:
                    log("yt tim loi: %r" % (e,))
            if self.s["online_archive"]:
                try:
                    txt = ia.fetch(ia.build_search_url(q, 12))
                    out["ia"] = [{"id": d["id"], "src": "ia", "title": d["title"], "artist": d["artist"]}
                                 for d in ia.parse_search(txt)]
                except Exception as e:
                    log("ia tim loi: %r" % (e,))
            return out

        def done(res):
            if isinstance(res, Exception):
                self.toast("Không tìm được. Kiểm tra WiFi.")
                return
            tracks = res["local"] + res["yt"] + res["ia"]
            if not tracks:
                self.toast("Không có kết quả")
                return
            self.push(self.track_screen(title, tracks))
        self.bg(work, done)

    # --------------------------------------------------- danh sach bai
    def track_screen(self, title, tracks, empty="Trống", source=None, on_x=None, hint=None):
        """Man danh sach bai. source (neu co) la ham tra ve danh sach moi nhat, de man lam moi duoc."""
        src = source or (lambda: tracks)

        def build():
            cur = list(src())
            out = []
            for i, t in enumerate(cur):
                sub = (t.get("artist") or "") + "  ·  " + TRACK_SRC.get(t.get("src"), "")
                out.append(Item(t.get("title", ""), sub.strip(" ·"), track=t,
                                act=(lambda ts=cur, k=i: self.play_list(ts, k))))
            return out

        scr = ListScreen(title, build(), hint=hint or "A phát · X yêu thích · Y thêm playlist · B quay lại")
        scr.empty = empty
        scr.tracks = tracks
        scr.on_x = on_x or (lambda it: self.toggle_fav(it.track))
        scr.on_y = lambda it: self.pick_playlist(it.track)
        scr.refresh = lambda: scr.set_items(build())
        return scr

    def toggle_fav(self, track):
        if not track:
            return
        on = mc.toggle_favorite(self.lists, track)
        self.save()
        self.toast("Đã thêm vào yêu thích" if on else "Đã bỏ yêu thích")

    def pick_playlist(self, track):
        if not track:
            return
        names = list(self.lists["playlists"].keys())
        if not names:
            self.toast("Chưa có playlist. Tạo ở mục Playlist.")
            return
        items = [Item(n, "", act=(lambda n=n: self._add_pl(n, track))) for n in names]
        self.push(ListScreen("Thêm vào playlist", items))

    def _add_pl(self, name, track):
        try:
            mc.add_to_playlist(self.lists, name, track)
            self.save()
            self.toast("Đã thêm vào " + name)
        except ValueError as e:
            self.toast(str(e))
        self.pop()

    # --------------------------------------------------- cai dat
    def open_settings(self):
        scr = SettingsScreen("Cài đặt", self.settings_items(), hint="A đổi · ←/→ chỉnh · B quay lại")
        scr.refresh = lambda: scr.set_items(self.settings_items())
        self.push(scr)

    def _setv(self, key, val):
        s = self.s
        s[key] = val
        s.update(mc.clean_settings(s))            # ap gioi han hop le (ban cu bi bo qua -> gia tri sai)
        self.player.apply_settings()
        self.save()                               # lam moi man cai dat -> hien dung gia tri moi
        self.dirty = True

    def _cyc(self, lst, cur, d):
        i = lst.index(cur) if cur in lst else 0
        return lst[(i + d) % len(lst)]

    def settings_items(self):
        s = self.s
        cyc = self._cyc
        setv = self._setv
        rep_idx = list(mc.REPEAT_CHOICES).index(s["repeat"])
        sleep_idx = SLEEP_ORDER.index(s["sleep_min"]) if s["sleep_min"] in SLEEP_ORDER else 0
        eq_idx = EQ_ORDER.index(s["eq"]) if s["eq"] in EQ_ORDER else 0
        view_idx = list(mc.VIEW_CHOICES).index(s["view"])
        mode_idx = list(mc.COVER_MODES).index(s["cover_mode"])
        cover_path = s.get("cover_custom") or ""
        return [
            Item("Kiểu hiển thị", "Đĩa · Cột LED · Sóng LED nhảy theo nhạc · Ảnh bìa", kind="choice", group="Hiển thị",
                 options=["Đĩa", "Cột LED", "Sóng LED", "Ảnh bìa"], value=view_idx,
                 adjust=lambda d: setv("view", cyc(list(mc.VIEW_CHOICES), s["view"], d)),
                 act=lambda: setv("view", cyc(list(mc.VIEW_CHOICES), s["view"], 1))),
            Item("Màu LED", "Bảng màu cho cột và sóng LED", kind="choice", group="Hiển thị",
                 options=["Xanh", "Lửa", "Tím", "Trắng"],
                 value=list(mc.LED_PALETTES).index(s["led_palette"]) if s["led_palette"] in mc.LED_PALETTES else 0,
                 adjust=lambda d: setv("led_palette", cyc(list(mc.LED_PALETTES), s["led_palette"], d)),
                 act=lambda: setv("led_palette", cyc(list(mc.LED_PALETTES), s["led_palette"], 1))),
            Item("Mật độ LED", "Số chấm: thưa (nhẹ máy) → dày (nặng hơn)", kind="choice", group="Hiển thị",
                 options=["Thưa", "Vừa", "Dày"],
                 value=list(mc.LED_DENSITY).index(s["led_density"]) if s["led_density"] in mc.LED_DENSITY else 1,
                 adjust=lambda d: setv("led_density", cyc(list(mc.LED_DENSITY), s["led_density"], d)),
                 act=lambda: setv("led_density", cyc(list(mc.LED_DENSITY), s["led_density"], 1))),
            Item("Lời bài hát", "Tự hiện lời khi đang phát (lời đi kèm hoặc tải về)", kind="toggle", group="Hiển thị",
                 on=s["lyrics"], adjust=lambda d: setv("lyrics", not s["lyrics"]),
                 act=lambda: setv("lyrics", not s["lyrics"])),
            Item("Ảnh bìa", "Ảnh của bài hoặc ảnh riêng bạn chọn", kind="choice", group="Hiển thị",
                 options=["Của bài", "Ảnh riêng"], value=mode_idx,
                 adjust=lambda d: setv("cover_mode", cyc(list(mc.COVER_MODES), s["cover_mode"], d)),
                 act=lambda: setv("cover_mode", cyc(list(mc.COVER_MODES), s["cover_mode"], 1))),
            Item("Ảnh riêng", cover_path or "Chưa chọn — A để nhập đường dẫn .jpg/.png", group="Hiển thị",
                 act=self.open_cover_input),
            Item("Lặp lại", "Cách chuyển bài khi hết danh sách", kind="choice", group="Phát",
                 options=["Tắt", "Tất cả", "Một bài"], value=rep_idx,
                 adjust=lambda d: setv("repeat", cyc(list(mc.REPEAT_CHOICES), s["repeat"], d)),
                 act=lambda: setv("repeat", cyc(list(mc.REPEAT_CHOICES), s["repeat"], 1))),
            Item("Phát ngẫu nhiên", "Xáo bài trong danh sách", kind="toggle", group="Phát", on=s["shuffle"],
                 adjust=lambda d: setv("shuffle", not s["shuffle"]),
                 act=lambda: setv("shuffle", not s["shuffle"])),
            Item("Hẹn giờ tắt", "Tự dừng nhạc sau thời gian đã chọn", kind="choice", group="Phát",
                 options=["Tắt", "15'", "30'", "45'", "60'", "90'"], value=sleep_idx,
                 adjust=lambda d: self._sleep(cyc(SLEEP_ORDER, s["sleep_min"], d)),
                 act=lambda: self._sleep(cyc(SLEEP_ORDER, s["sleep_min"], 1))),
            Item("Âm lượng", "Mức âm lượng đầu ra", kind="slider", group="Âm thanh",
                 value=s["volume"] / 100.0, vlabel="%d%%" % s["volume"],
                 adjust=lambda d: setv("volume", max(0, min(100, s["volume"] + 5 * d)))),
            Item("Tốc độ phát", "0.5x đến 2.0x", kind="slider", group="Âm thanh",
                 value=(s["speed"] - 0.5) / 1.5, vlabel="%.2fx" % s["speed"],
                 adjust=lambda d: setv("speed", max(0.5, min(2.0, round(s["speed"] + 0.25 * d, 2))))),
            Item("Cân bằng âm", "Preset EQ 5 dải", kind="choice", group="Âm thanh",
                 options=["Phẳng", "Bass", "Giọng hát", "Rock", "Pop"], value=eq_idx,
                 adjust=lambda d: setv("eq", cyc(EQ_ORDER, s["eq"], d))),
            Item("YouTube", "Tìm và phát nhạc Việt mới nhất", kind="toggle", group="Nguồn nhạc",
                 on=s["online_yt"], adjust=lambda d: setv("online_yt", not s["online_yt"]),
                 act=lambda: setv("online_yt", not s["online_yt"])),
            Item("Internet Archive", "Nhạc miễn phí, ít bài tiếng Việt", kind="toggle", group="Nguồn nhạc",
                 on=s["online_archive"], adjust=lambda d: setv("online_archive", not s["online_archive"]),
                 act=lambda: setv("online_archive", not s["online_archive"])),
            Item("Thư mục nhạc", s["music_root"], kind="info", group="Thư viện"),
        ]

    def open_cover_input(self):
        def submit(text):
            p = (text or "").strip()
            if p and not os.path.isfile(p):
                self.toast("Không thấy file ảnh này")
                return                            # giu man nhap de sua
            self.s["cover_custom"] = p
            self.s["cover_mode"] = "custom" if p else "auto"
            self._setv("cover_mode", self.s["cover_mode"])
            self.pop()
            self.toast("Đã đặt ảnh riêng" if p else "Đã bỏ ảnh riêng")
        self.push(KeyScreen("Đường dẫn ảnh (.jpg / .png)", submit, text=self.s.get("cover_custom") or ""))

    def _sleep(self, minutes):
        self.s["sleep_min"] = minutes
        self.s.update(mc.clean_settings(self.s))
        self.player.start_sleep(minutes) if minutes else setattr(self.player, "sleep_end", None)
        self.save()
        self.dirty = True

    # --------------------------------------------------- dieu khien
    def handle(self, name):
        scr = self.screen()
        if name == "b":
            if isinstance(scr, KeyScreen) or len(self.stack) > 1:
                self.pop()
            else:
                self.running = False
            return
        if isinstance(scr, KeyScreen):
            if name in ("left", "right", "up", "down"):
                scr.move({"left": -1, "right": 1}.get(name, 0), {"up": -1, "down": 1}.get(name, 0))
            elif name == "a":
                r = scr.press()
                if r and r[0] == "submit":
                    scr.on_submit(r[1])
            elif name == "y":
                scr.text = scr.text[:-1]
            elif name == "start":
                scr.on_submit(scr.text)
            self.dirty = True
            return
        if isinstance(scr, NowScreen):
            if name == "a":
                self.toggle_pause()
            elif name == "left":
                self._step(False)
            elif name == "right":
                self._step(True)
            elif name == "x":
                self.toggle_fav(self.player.current())
            elif name == "y":
                self.pick_playlist(self.player.current())
            self.dirty = True
            return
        if isinstance(scr, ListScreen):
            if name in ("up", "down"):
                scr.move(-1 if name == "up" else 1)
            elif name in ("left", "right") and scr.current() and scr.current().adjust:
                scr.current().adjust(-1 if name == "left" else 1)
            elif name == "a":
                it = scr.current()
                if it and it.act:
                    it.act()
            elif name == "x" and getattr(scr, "on_x", None) and scr.current():
                scr.on_x(scr.current())
            elif name == "y" and getattr(scr, "on_y", None) and scr.current():
                scr.on_y(scr.current())
            elif name == "start":
                if self.player.current():
                    self.push_now()
            self.dirty = True

    # --------------------------------------------------- ve
    def render(self):
        cv = gfx.new_canvas(self.W, self.H)
        self.screen().draw(self, cv)
        return cv

    def flush(self):
        if self.mpv and self.dirty:
            cv = self.render()
            self.mpv.overlay(1, 0, 0, cv.w, cv.h, cv.to_bgra())
        self.dirty = False

    # --------------------------------------------------- vong lap
    def clear_now(self):
        """Khi thoat: Dashboard khong duoc tiep tuc hien bai cu."""
        self.player.queue, self.player.idx = [], -1
        self._now_written = None
        self.write_now()

    def run(self):
        try:
            return self._run()
        finally:
            self.clear_now()

    def _run(self):
        if not self.mpv.connect(20):
            log("khong ket noi duoc mpv")
            return 3
        for i, n in enumerate(("time-pos", "duration", "pause", "eof-reached"), 1):
            self.mpv.observe(i, n)
        self.player.apply_settings()
        while self.running:
            rl = [self.mpv.fileno()] if self.mpv.alive else []
            pf = self.pad.fileno() if self.pad else -1
            if pf >= 0:
                rl.append(pf)
            try:
                select.select(rl, [], [], 0.05)
            except Exception:
                pass
            for ev in self.mpv.read():
                try:
                    self.on_mpv(ev)
                except Exception as e:
                    log("su kien mpv loi: %r" % (e,))
            if not self.mpv.alive:
                log("mpv da dong")
                return 3
            while True:
                try:
                    done, res = self.bgq.get_nowait()
                except queue.Empty:
                    break
                try:
                    done(res)
                except Exception as e:
                    log("done loi: %r" % (e,))
            if self.pad:
                self.dispatch_pad(self.pad.read() + self.pad.repeats())
            if self.player.tick():
                self.toast("Đã tắt theo hẹn giờ")
            now = self.now()
            if now - self.last_now >= 0.5:
                self.last_now = now
                self.poll_control()
                self.write_now()
            gap = 0.2
            if self.dirty and now - self.last_flush >= gap:
                self.last_flush = now
                self.flush()
        self.save()
        return 0


def main():
    sock = sys.argv[1] if len(sys.argv) > 1 else "/tmp/music_mpv.sock"
    gfx.init_backend()
    from mpvipc import Mpv
    from pad import Pad
    mpv = Mpv(sock)
    app = App(sock, mpv=mpv, pad=Pad())
    try:
        rc = app.run()
    except KeyboardInterrupt:
        rc = 0
    except Exception:
        log("FATAL: " + traceback.format_exc())
        rc = 3
    sys.exit(rc)


if __name__ == "__main__":
    main()
