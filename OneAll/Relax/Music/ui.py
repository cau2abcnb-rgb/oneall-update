# -*- coding: utf-8 -*-
"""Nghe nhac (Thu gian) - giao dien tay cam. Ve bang gfx cua GiaiTri, phat bang mpv, logic trong player/music_core."""
import os, sys, time, json, math, select, queue, threading, traceback, hashlib, signal

HERE = os.path.dirname(os.path.abspath(__file__))
GT = os.path.join(HERE, "..", "GiaiTri")
sys.path.insert(0, GT)
sys.path.insert(0, HERE)            # HERE dung truoc: 'ui' la ui.py cua Nghe nhac, khong phai cua GiaiTri
import gfx, ytapi, ytplay                     # noqa: E402  (module cua GiaiTri)
import music_core as mc                       # noqa: E402
import player as P                            # noqa: E402
import telex                                   # noqa: E402  (v1.8.5: Telex cho ban phim tim bai)
import music_archive as ia                    # noqa: E402
import music_radio as radio                   # noqa: E402  (v2.0.6: Radio)
import music_ytdlp as ytd                     # noqa: E402  (v2.0.6: SoundCloud / YouTube Music qua yt-dlp)
import music_skin as skin                     # noqa: E402  (v2.0.6: chu de man hinh Dang phat)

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
TRACK_SRC = {"sd": "Thẻ", "yt": "YouTube", "ia": "Archive", "sc": "SoundCloud", "radio": "Radio"}
VIEW_CHOICES = mc.VIEW_CHOICES
EQ_ORDER = list(mc.EQ_PRESETS.keys())          # chi preset: chua co trinh chinh tung dai nen khong cho chon "tu chinh"
SLEEP_ORDER = list(mc.SLEEP_CHOICES)
NOW_PATH = os.path.join(DATA, "now.txt")          # trang thai cho widget Dashboard (C++ doc)
CONTROL_PATH = os.path.join(DATA, "control.txt")  # lenh tu Dashboard (C++ ghi): "toggle" | "next" | "prev" | "play"
LAST_PATH = os.path.join(DATA, "last.json")         # bai + hang doi + vi tri gan nhat (de phat tiep tu Dashboard / khi thoat app)
PID_PATH = os.path.join(DATA, "player.pid")         # pid tien trinh dang giu mpv (app hoac dich vu nen); C++ kiem tra con song khong
HANDOVER_PATH = os.path.join(DATA, "handover")      # app ghi khi thoat ma nhac dang phat: launch.sh se bat dich vu nen phat tiep
ART_DIR = os.path.join(DATA, "art")               # anh bia tai ve (IA / YouTube), cho widget Dashboard
LYR_DIR = os.path.join(DATA, "lyrics")            # loi bai hat tai tu lrclib.net
RADIO_CACHE_PATH = os.path.join(DATA, "radio_vn.json")      # ban sao danh sach dai VN lan tai gan nhat (dung khi mat mang)
RADIO_USER_PATH = os.path.join(DATA, "radio_user.txt")      # dai nguoi dung tu them: Ten | link
OPEN_OTHER_PATH = os.path.join(DATA, "open_other")          # app ghi duong dan launch.sh cua app khac (Cau2abc) -> launch.sh mo sau khi thoat
OTHER_DIRS = (os.path.join(HERE, "..", "Music_Cau2abc"), "/mnt/SDCARD/Apps/Music_Cau2abc")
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


def _tail_fit(cv, text, size, maxw, bold=False):
    """Chuoi dai thi hien PHAN CUOI (vi tri con tro), them '…' o dau neu bi cat."""
    if cv.measure(text, size, bold)[0] <= maxw:
        return text
    t = text
    while t and cv.measure("…" + t, size, bold)[0] > maxw:
        t = t[1:]
    return "…" + t


def draw_keys(scr, app, cv):
    W, H = app.W, app.H
    backdrop(cv, W, H)
    header(cv, W, scr.title, "Chọn phím bằng hướng · A nhập · Y xóa · L1 Telex %s · START tìm · B hủy" % ("BẬT" if scr.telex_on else "TẮT"))
    # o nhap
    cv.rect(40, HDR_H + 16, W - 80, 62, CARD + (255,), radius=14)
    shown = scr.text or ""
    field_w = W - 160
    if shown:
        vis = _tail_fit(cv, shown, 26, field_w, bold=True)
        cv.text(62, HDR_H + 30, vis, 26, WHITE, bold=True)
        caret_x = 62 + cv.measure(vis, 26, True)[0] + 4
    else:
        cv.text(62, HDR_H + 30, "Nhập tên bài hát hoặc ca sĩ…", 24, GREY)
        caret_x = 62
    cv.rect(min(caret_x, W - 90), HDR_H + 28, 3, 30, ACC2 + (255,))
    # ban phim theo hang
    cw, ch, gap = 84, 58, 8
    y = HDR_H + 100
    sel_r, sel_c = scr.rc()
    for r, row in enumerate(scr.ROWS):
        row_w = len(row) * cw + (len(row) - 1) * gap
        x = (W - row_w) // 2
        for c, k in enumerate(row):
            sel = (r == sel_r and c == sel_c)
            fill = ACC if sel else (CARD if k not in ("OK", "XÓA", " ") else (34, 30, 58))
            if k == "OK" and not sel:
                fill = ACC2
            cv.rect(x, y, cw, ch, fill + (255,), radius=12)
            label = scr.LABELS.get(k, k.upper())
            size = 22 if len(label) == 1 else 16
            fc = (12, 10, 22) if (k == "OK" and not sel) else WHITE
            cv.text(x + cw // 2, y + (ch - size) // 2 - 2, label, size, fc, bold=True, anchor="c")
            x += cw + gap
        y += ch + gap
    cv.text(W // 2, H - FOOT_H - 34, "%d ký tự · START để tìm ngay" % len(shown), 16, GREY, anchor="c")
    draw_bar(app, cv)


def draw_led(cv, app, W, y0, y1):
    """Nen LED theo kieu, bang mau va mat do da chon (cai dat). Tam dung thi nhip thap."""
    st = app.s.get("led_style", "wave")
    pal = mc.LED_PALETTES.get(app.s.get("led_palette", "xanh"), mc.LED_PALETTES["xanh"])
    cols, rows = mc.LED_DENSITY.get(app.s.get("led_density", "vua"), mc.LED_DENSITY["vua"])
    t = app.now() if not app.paused else 0.0
    pulse = 0.25 if app.paused else 1.0
    cv.rect(0, y0, W, y1 - y0, (0, 0, 0, 255))
    cw = W / float(cols)
    rh = (y1 - y0) / float(rows)
    mid = (rows - 1) / 2.0
    if st == "bars":
        # cot mau tu day len, cao theo nhip tung cot
        for c in range(cols):
            a = 0.5 + 0.5 * math.sin(c * 0.6 + t * 4.0) * (0.55 + 0.45 * math.sin(c * 0.21 - t * 2.3))
            h = int(max(0.0, min(1.0, a * pulse)) * (y1 - y0))
            col = _mix(pal[0], pal[1], 0.6 * abs(math.sin(c * 0.4)))
            cv.rect(int(c * cw) + 2, int(y1 - h), max(2, int(cw) - 4), max(0, h), col + (255,))
        return
    if st == "rings":
        # vong tron lan ra theo nhip, mau tu tam ra mep
        cx, cy = W // 2, (y0 + y1) // 2
        for k in range(8):
            ph = (t * 0.9 + k / 8.0) % 1.0
            r = int(ph * (W // 2)) * pulse
            col = _mix(pal[0], pal[1], ph)
            n = max(12, int(r * 0.5))
            for m in range(n):
                ang = 2 * math.pi * m / n
                x = cx + r * math.cos(ang) * 0.9
                y = cy + r * math.sin(ang) * 0.5
                if y0 <= y <= y1 and 0 <= x <= W:
                    cv.circle(int(x), int(y), 3, col + (255,))
        return
    if st == "rain":
        # cac chu mua roi: moi cot co hat chay xuong theo thoi gian
        for c in range(cols):
            speed = 0.6 + 0.8 * (((c * 37) % 11) / 10.0)
            head = (t * speed * rows + c * 7.0) % (rows + 6)
            x = int((c + 0.5) * cw)
            for r in range(rows):
                d = head - r
                if 0 <= d < 6:
                    col = _mix(pal[0], pal[1], d / 6.0)
                else:
                    col = (24, 30, 36)
                cv.circle(x, int(y0 + (r + 0.5) * rh), 4, col + (255,))
        return
    # wave (mac dinh): cot cham doi xung quanh duong giua theo nhip
    for c in range(cols):
        a = 0.5 + 0.5 * math.sin(c * 0.45 + t * 3.1) * (0.6 + 0.4 * math.sin(c * 0.13 - t * 1.7))
        level = int(round(max(0.0, min(1.0, a * pulse)) * mid))
        x = int((c + 0.5) * cw)
        for r in range(rows):
            y = int(y0 + (r + 0.5) * rh)
            d = abs(r - mid)
            if d <= level:
                col = _mix(pal[0], pal[1], d / max(1.0, mid))
            else:
                col = (28, 34, 40)
            cv.circle(x, y, 5, col + (255,))


def _cover_surface(app, track, size):
    """Anh bia da giai ma (cache theo duong dan). Loi/khong co -> None."""
    path = mc.find_cover(track.get("path") or "", app.covers_dir())
    if not path:
        return None
    key = (path, size)
    if key not in app._cover_cache:
        try:
            with open(path, "rb") as f:
                app._cover_cache[key] = gfx.load_image(f.read(), size, size)
        except Exception as e:
            log("anh bia loi: %r" % (e,))
            app._cover_cache[key] = None
    return app._cover_cache[key]


def _skin_surface(app, skn):
    key = ("skin", skn["id"], app.W, app.H)
    if key not in app._cover_cache:
        try:
            with open(skn["path"], "rb") as f:
                app._cover_cache[key] = gfx.load_image(f.read(), app.W, app.H)
        except Exception as e:
            log("chu de loi: %r" % (e,))
            app._cover_cache[key] = None
    return app._cover_cache[key]


def _art_surface(app, tr, size):
    """Anh bia vuong cho chu de: bai trong the = anh roi/nhung; YouTube/Archive/SoundCloud/Radio = anh da tai ve."""
    if not tr:
        return None
    if tr.get("src") == "sd":
        return _cover_surface(app, tr, size)
    app.ensure_art(tr)
    key = ("art", app.tkey(tr), size)
    if key not in app._cover_cache:
        data = app._art_bytes(tr)
        if not data:
            return None                                  # chua tai xong: lan ve sau thu lai
        try:
            app._cover_cache[key] = gfx.load_image(data, size, size)
        except Exception as e:
            log("anh bia loi: %r" % (e,))
            app._cover_cache[key] = None
    return app._cover_cache[key]


def draw_now_skin(scr, app, cv, skn):
    """Man hinh Dang phat theo chu de Cau2abc: anh nen + o anh bia / ten bai / loi / tien trinh + nut dieu khien."""
    W, H = app.W, app.H
    L = skin.layout(skn, W, H)
    R, C = L["rects"], skn["colors"]
    ink, muted, acc, bink = C["ink"] + (255,), C["muted"] + (255,), C["accent"] + (255,), C["button_ink"] + (255,)
    bgs = _skin_surface(app, skn)
    if bgs is not None:
        cv.image(bgs, 0, 0)
    else:
        cv.rect(0, 0, W, H, C["bg"] + (255,))
    tr = app.player.current()
    live = bool(tr and (tr.get("live") or tr.get("src") == "radio"))
    ax, ay, aw, ah = R["art"]
    side = min(aw, ah)
    img = _art_surface(app, tr, side)
    if img is not None:
        cv.image(img, ax + (aw - side) // 2, ay + (ah - side) // 2)
    else:
        cv.icon("note", ax + aw // 2 - side // 6, ay + ah // 2 - side // 6, side // 3, muted)
    # ten bai + ca si
    sx, sy, sw, sh = R["song"]
    title = tr.get("title", "") if tr else "Chưa phát bài nào"
    artist = (tr.get("artist", "") if tr else "") or ""
    tsize = 28 if sh >= 80 else 24
    y = sy
    for ln in cv.wrap(title, tsize, sw, 2 if sh >= 84 else 1, bold=True):
        cv.text(sx, y, ln, tsize, ink, bold=True)
        y += tsize + 7
    if artist:
        cv.text(sx, y + 3, cv.fit(artist, 19, sw), 19, muted)
    # loi bai hat
    lx, ly, lw, lh = R["lyrics"]
    if lh >= 24 and tr:
        lyr = app.current_lyrics()
        if lyr and lyr.get("synced"):
            idx = mc.lyric_index(lyr["synced"], app.pos)
            rows = max(1, min(4, lh // 30))
            for k, (txt, cur) in enumerate(skin.lyric_lines(lyr["synced"], idx, rows)):
                cv.text(lx, ly + k * 30, cv.fit(txt, 21 if cur else 19, lw, bold=cur), 21 if cur else 19,
                        acc if cur else muted, bold=cur)
    # tien trinh
    px, py, pw, ph = R["progress"]
    by = py + ph // 2 - 4
    track = tuple(int(C["bg"][i] + (C["ink"][i] - C["bg"][i]) * 0.28) for i in range(3)) + (255,)
    cv.rect(px, by, pw, 8, track, radius=4)
    if live:
        cv.text(px, by + 16, "● TRỰC TIẾP", 16, acc, bold=True)
    else:
        frac = max(0.0, min(1.0, (app.pos / app.dur))) if app.dur else 0.0
        cv.rect(px, by, int(pw * frac), 8, acc, radius=4)
        cv.circle(px + int(pw * frac), by + 4, 9, ink)
        cv.text(px, by + 16, fmt_t(app.pos), 16, muted)
        cv.text(px + pw, by + 16, fmt_t(app.dur), 16, muted, anchor="r")
    # dieu khien
    mx, my = W // 2, L["ctl_y"]
    cv.text(mx - 90, my - 16, "<<", 28, ink, bold=True, anchor="c")
    cv.text(mx + 90, my - 16, ">>", 28, ink, bold=True, anchor="c")
    cv.circle(mx, my, 28, acc)
    cv.icon("pause" if not app.paused else "play", mx - 15, my - 15, 30, bink)
    cv.text(W // 2, L["hint_y"] - 6, "A tạm dừng · ←/→ bài · L1 chủ đề · R1 kiểu · START lời · X yêu thích · Y playlist · B quay lại",
            13, muted, anchor="c")
    if app.now() < app.toast_until and app.toast_txt:
        cv.rect(W // 2 - 300, H - 130, 600, 44, (0, 0, 0, 220), radius=22)
        cv.text(W // 2, H - 120, cv.fit(app.toast_txt, 18, 570), 18, WHITE, anchor="c")


def draw_now(scr, app, cv):
    W, H = app.W, app.H
    skn = app.current_skin()
    if skn:
        return draw_now_skin(scr, app, cv, skn)
    viz = bool(mc.viz_kind(app.s))                  # LED do mpv ve (khung trong suot de lo nen), khong phai Python
    if not viz:
        backdrop(cv, W, H)
    header(cv, W, "Đang phát", "")
    tr = app.player.current()
    view = app.s.get("view", "led")
    if viz:
        cv.shade(0, 468, W, H - 468 - FOOT_H, 150)  # lop mo duoi, de doc chu va nut tren nen LED
    elif view == "disc":
        draw_disc(cv, app, W, HDR_H + 14, 470, tr)
    elif view == "cover":
        draw_cover_big(cv, app, W, HDR_H + 14, 470, tr)
    else:
        draw_led(cv, app, W, HDR_H + 14, 470)
        # bia (neu co) o goc trai tren khu LED
        if tr:
            img = _cover_surface(app, tr, 150)
            if img is not None:                  # chi ve khung khi co anh bia
                cv.rect(36, HDR_H + 22, 158, 158, (20, 18, 34, 255), radius=14)
                cv.image(img, 40, HDR_H + 26)
    # thoi gian: o thanh tieu de (khong de len nen LED)
    cv.text(W - 40, 36, fmt_t(app.pos) + " / " + fmt_t(app.dur), 22, ACC, bold=True, anchor="r")
    # ten bai, ca si
    title = tr.get("title", "") if tr else "Chưa phát bài nào"
    artist = (tr.get("artist", "") if tr else "") or ""
    cv.text(40, 482, cv.fit(title, 32, W - 80, bold=True), 32, WHITE, bold=True)
    line = None
    lyr = app.current_lyrics()
    if lyr and lyr.get("synced"):
        idx = mc.lyric_index(lyr["synced"], app.pos)
        if idx >= 0:
            line = lyr["synced"][idx][1]
    if line:                                     # loi dong bo: hien cau dang hat thay cho ca si
        cv.text(40, 522, cv.fit(line, 22, W - 80, bold=True), 22, ACC2, bold=True)
    else:
        cv.text(40, 522, cv.fit(artist or " ", 20, W - 80), 20, GREY)
    # tien trinh
    bx, bw, by = 80, W - 160, 556
    frac = max(0.0, min(1.0, (app.pos / app.dur))) if app.dur else 0.0
    cv.rect(bx, by, bw, 8, (50, 46, 72, 255), radius=4)
    cv.rect(bx, by, int(bw * frac), 8, ACC + (255,), radius=4)
    cv.circle(bx + int(bw * frac), by + 4, 9, WHITE + (255,))
    cv.text(bx, by + 18, fmt_t(app.pos), 18, GREY)
    cv.text(bx + bw, by + 18, fmt_t(app.dur), 18, GREY, anchor="r")
    # dieu khien
    mx, my = W // 2, 630
    cv.text(mx - 70, my - 16, "<<", 30, WHITE, bold=True, anchor="c")
    cv.text(mx + 115, my - 16, ">>", 30, WHITE, bold=True, anchor="c")
    cv.circle(mx + 30, my, 36, ACC + (255,))
    cv.icon("pause" if not app.paused else "play", mx + 30 - 19, my - 19, 38, (12, 10, 22, 255))
    cv.text(W // 2, H - FOOT_H - 34, "A tạm dừng · ←/→ bài · START lời · R1 hiển thị · X yêu thích · Y playlist · B quay lại", 15, GREY, anchor="c")
    draw_bar(app, cv)


def draw_disc(cv, app, W, y0, y1, tr):
    """Dia than (vong tron long nhau), nhan giua la anh bia neu co."""
    cx, cy, R = W // 2, (y0 + y1) // 2, min(170, (y1 - y0) // 2 - 6)
    cv.circle(cx, cy, R, (20, 20, 24, 255))
    for k in range(1, 6):
        cv.circle(cx, cy, R - k * 14, (34, 34, 40, 255) if k % 2 else (20, 20, 24, 255))
    img = _cover_surface(app, tr, 150) if tr else None
    if img is not None:
        cv.image(img, cx - 75, cy - 75)
    else:
        cv.circle(cx, cy, 70, (ACC[0], ACC[1], ACC[2], 255))
    cv.circle(cx, cy, 6, (12, 10, 22, 255))


def draw_cover_big(cv, app, W, y0, y1, tr):
    """Anh bia lon o giua; khong co anh thi dung dia than."""
    img = _cover_surface(app, tr, 330) if tr else None
    if img is None:
        draw_disc(cv, app, W, y0, y1, tr)
        return
    cv.rect(W // 2 - 178, y0 + 2, 356, 356, (20, 18, 34, 255), radius=18)
    cv.image(img, W // 2 - 165, y0 + 15)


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
    """Danh sach co con tro. A = chon, B = quay lai, X/Y = hanh dong phu cua muc (neu co)."""
    def __init__(self, title, items, hint="A chọn · B quay lại", on_x=None, on_y=None):
        self.title, self.items, self.cursor, self.hint = title, items, 0, hint
        self.on_x, self.on_y = on_x, on_y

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
    """Ban phim tim kiem bang tay cam. Bo cuc theo hang: chu cai, so, dieu khien.
    Nut 'OK' gui cau tim; 'XÓA' xoa ky tu cuoi; ' ' (Cách) them dau cach."""
    ROWS = [
        list("abcdefghij"),
        list("klmnopqrst"),
        list("uvwxyz"),
        list("0123456789"),
        [" ", "XÓA", "OK"],
    ]
    LABELS = {" ": "CÁCH", "XÓA": "XÓA", "OK": "OK"}
    KEYS = [k for row in ROWS for k in row]     # thu tu phang (de kiem thu va tim vi tri)
    MAXLEN = 40

    def __init__(self, title, on_submit):
        self.title, self.on_submit = title, on_submit
        self._base, self._raw = "", ""     # v1.8.5: phan da chot + cac phim chu dang go (Telex)
        self.telex_on = True               # L1/R1 bat tat Telex
        self.cur = 0

    @property
    def text(self):
        return self._base + (telex.compose(self._raw) if self._raw else "")

    @text.setter
    def text(self, v):
        self._base, self._raw = v, ""

    def type_char(self, ch):
        """Them mot ky tu; Telex bat thi chu a-z duoc ghep dau, ky tu khac chot tu dang go."""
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

    def rc(self):
        """(hang, cot) cua phim dang chon."""
        idx = self.cur
        for r, row in enumerate(self.ROWS):
            if idx < len(row):
                return r, idx
            idx -= len(row)
        return len(self.ROWS) - 1, len(self.ROWS[-1]) - 1

    def move(self, dx, dy=0):
        r, c = self.rc()
        if dy:
            r = max(0, min(len(self.ROWS) - 1, r + dy))
            c = min(c, len(self.ROWS[r]) - 1)        # hang moi: giu cot, neu thieu thi lay o cuoi hang
        if dx:
            c = max(0, min(len(self.ROWS[r]) - 1, c + dx))
        self.cur = sum(len(self.ROWS[k]) for k in range(r)) + c

    def press(self):
        k = self.KEYS[self.cur]
        if k == "OK":
            return ("submit", self.text)
        if k == "XÓA":
            self.backspace()
        else:
            self.type_char(k)
        return None

    def draw(self, app, cv):
        draw_keys(self, app, cv)


class NowScreen:
    def __init__(self):
        self.title = "Đang phát"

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
        self.lists = mc.load_lists(LISTS_PATH)
        self.pos, self.dur, self.paused = 0.0, 0.0, False
        self.loaded = False
        self.bgq = queue.Queue()
        self.running = True
        self.dirty = True
        self.toast_txt, self.toast_until = "", 0.0
        self.player = P.Player(self.mpv, self.s, relay_port=PORT,
                               resolver=resolver or self._resolve_yt, now=now,
                               ia_resolver=self._resolve_ia, sc_resolver=self._resolve_sc)
        self.skins = skin.load()
        self._radio_fail = 0
        self.last_flush = 0.0
        self._cover_cache = {}
        self._lyr_cache = {}
        self._lyr_net_tried = set()                 # bai da thu tai loi tu mang (thanh cong hay khong) - khong thu lai
        self._art_pending, self._art_fail = set(), set()
        self._wcover_key, self._wcover_val = None, ""
        self.last_now = 0.0
        self.headless = False                       # True = dich vu nen (khong ve giao dien, khong tay cam)
        self.resume_mode = None                     # None | "keep" (giu trang thai tam dung) | "play" (luon phat)
        self._seek_on_load = 0.0
        self._last_key = None
        self.stack = [self.home()]

    # --------------------------------------------------- tien ich
    @staticmethod
    def tkey(tr):
        tr = tr or {}
        return str(tr.get("id") or tr.get("path") or "")

    def _lyr_path(self, tk):
        return os.path.join(LYR_DIR, hashlib.md5(tk.encode("utf-8")).hexdigest() + ".json")

    def current_lyrics(self):
        """Loi cua bai dang phat (dict synced/plain) hoac None. Thu tu: file .lrc/.txt canh bai -> ban da luu
        (tai tu lrclib truoc do) -> tai tu lrclib.net ngam (neu bat 'Tai loi tu mang'). Nho cache."""
        tr = self.player.current()
        if not tr or not self.s.get("lyrics"):
            return None
        key = tr.get("path") or self.tkey(tr)
        if not key:
            return None
        if key not in self._lyr_cache:
            if len(self._lyr_cache) > 64:
                self._lyr_cache.clear()
            lyr = None
            try:
                if tr.get("path"):
                    lyr = mc.local_lyrics(tr["path"])
                if lyr is None:
                    lyr = self._saved_lyrics(self.tkey(tr))
            except Exception as e:
                log("loi bai hat: %r" % (e,))
            self._lyr_cache[key] = lyr
            if lyr is None:
                self._fetch_lyrics(tr, key)
        return self._lyr_cache[key]

    def _saved_lyrics(self, tk):
        try:
            with open(self._lyr_path(tk), encoding="utf-8") as f:
                lyr = json.load(f)
        except (OSError, ValueError):
            return None
        if not isinstance(lyr, dict) or not (lyr.get("synced") or lyr.get("plain")):
            return None
        lyr["synced"] = [(float(t), str(w)) for t, w in lyr.get("synced") or []]
        lyr["plain"] = [str(x) for x in lyr.get("plain") or []]
        return lyr

    def _fetch_lyrics(self, tr, key):
        """Tai loi tu lrclib.net o luong nen, mot lan cho moi bai. Can ten bai + ca si; tat duoc o Cai dat."""
        tk = self.tkey(tr)
        artist, title = (tr.get("artist") or "").strip(), (tr.get("title") or "").strip()
        if not self.s.get("lyrics_online") or not tk or not artist or not title or tk in self._lyr_net_tried:
            return
        self._lyr_net_tried.add(tk)
        dur = int(self.dur) if self.dur else 0

        def work():
            return ia.fetch_lyrics(artist, title, dur)

        def done(res):
            if isinstance(res, Exception) or not res:
                return                                  # khong co loi / loi mang: giu None
            self._lyr_cache[key] = res
            try:
                os.makedirs(LYR_DIR, exist_ok=True)
                with open(self._lyr_path(tk), "w", encoding="utf-8") as f:
                    json.dump(res, f, ensure_ascii=False)
            except OSError as ex:
                log("luu loi that bai: %r" % (ex,))
            self.dirty = True
        self.bg(work, done)

    def covers_dir(self):
        """Thu muc anh bia: cai dat, neu rong thi <thu muc nhac>/covers."""
        return self.s.get("cover_dir") or os.path.join(self.s["music_root"], "covers")

    def open_covers(self):
        tracks = mc.scan_library(self.s["music_root"])
        cdir = self.covers_dir()
        items = []
        for t, cover in mc.cover_status(tracks, cdir):
            if cover:
                sub = "Có ảnh bìa: " + os.path.basename(cover)
            else:
                short = os.path.join(os.path.basename(os.path.dirname(cdir)), os.path.basename(cdir))
                sub = "Chưa có ảnh · đặt tên " + os.path.splitext(os.path.basename(t["path"]))[0] + ".jpg vào " + short
            items.append(Item(t["title"], sub, track=t))
        if not items:
            items = [Item("Không thấy nhạc trong " + self.s["music_root"], "", act=None)]
        scr = ListScreen("Ảnh bìa bài hát", items,
                         hint="Đặt ảnh .jpg/.png cùng tên bài vào thư mục ảnh bìa, rồi mở lại mục này")
        scr.empty = "Chưa có bài nào"
        self.push(scr)

    def _resolve_yt(self, vid):
        return ytplay.resolve(vid)

    def _resolve_sc(self, url):
        return ytd.resolve(url)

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

    def push_keys(self, title, submit):
        scr = KeyScreen(title, submit)
        scr.telex_on = bool(self.s.get("telex", True))      # nho lua chon Telex giua cac lan mo
        self.push(scr)

    def save(self):
        try:
            os.makedirs(DATA, exist_ok=True)
            mc.save_settings(SETTINGS_PATH, self.s)
            mc.save_lists(LISTS_PATH, self.lists)
        except Exception as e:
            log("luu that bai: %r" % (e,))

    # --------------------------------------------------- phat
    def play_list(self, tracks, start=0):
        if not tracks:
            self.toast("Không có bài nào")
            return
        self.player.set_queue(tracks, start)
        self._play_current(start)

    def _play_current(self, i):
        try:
            self.loaded = False
            self._radio_fail = 0
            self.player.play_index(i)
            self.loaded = True
            self.pos = 0.0
            self.dur = 0.0
            self.push_now()
        except Exception as e:
            log("phat loi: %r" % (e,))
            self.toast(str(e) if isinstance(e, ytd.YtdlpError) else "Không phát được bài này")

    def push_now(self):
        if not any(isinstance(s, NowScreen) for s in self.stack):
            self.push(NowScreen())
        self.dirty = True

    def on_eof(self):
        if not self.loaded:
            return
        cur = self.player.current()
        if cur and cur.get("src") == "radio":           # dai radio khong co "het bai": mat luong thi noi lai, khong nhay sang dai khac
            self._radio_fail += 1
            if self._radio_fail <= 3:
                self.toast("Đài mất kết nối, đang nối lại...")
                try:
                    self.player.play_index(self.player.idx)
                    return
                except Exception as e:
                    log("noi lai dai loi: %r" % (e,))
            self.loaded = False
            self.paused = True
            self.mpv.set("pause", True)
            self.toast("Đài đã ngừng phát. Thử lại hoặc chọn đài khác.")
            return
        self.loaded = False
        if not self.player.on_eof():
            self.toast("Hết danh sách")
        else:
            self.loaded = True

    def toggle_pause(self):
        if self.mpv and self.player.current():
            self.paused = not self.paused
            self.mpv.set("pause", self.paused)
            self.write_now()

    # --------------------------------------------------- widget Dashboard (ghi/doc file nho)
    def _art_cache(self, tr):
        return os.path.join(ART_DIR, hashlib.md5(self.tkey(tr).encode("utf-8")).hexdigest() + ".img")

    @staticmethod
    def _remote_art_url(tr):
        if tr.get("src") == "ia":
            return ia.cover_url(tr.get("id", ""))
        if tr.get("src") in ("sc", "radio"):
            return tr.get("thumb") or ""
        if tr.get("src") == "yt":
            return tr.get("thumb") or ("https://i.ytimg.com/vi/%s/mqdefault.jpg" % tr.get("id", ""))
        return ""

    def _art_bytes(self, tr):
        """Anh bia cua bai (bytes): bai trong the = anh roi / anh nhung (ID3, FLAC, M4A); YouTube/Archive = anh da tai ve."""
        if tr.get("src") == "sd" and tr.get("path"):
            return mc.cover_bytes(tr["path"], self.covers_dir())
        try:
            with open(self._art_cache(tr), "rb") as f:
                return f.read()
        except OSError:
            return None

    def ensure_art(self, tr):
        """Tai anh bia cua bai YouTube/Archive o luong nen (mot lan, loi thi bo)."""
        tk = self.tkey(tr)
        url = self._remote_art_url(tr)
        if not url or tk in self._art_pending or tk in self._art_fail:
            return
        path = self._art_cache(tr)
        if os.path.isfile(path):
            return
        self._art_pending.add(tk)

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
            self._art_pending.discard(tk)
            if isinstance(res, Exception):
                self._art_fail.add(tk)
            else:
                self._wcover_key = None                 # co anh roi: ghi lai cover.img o lan write_now ke tiep
            self.dirty = True
        self.bg(work, done)

    def _widget_cover(self, tr):
        """Ghi anh bia bai dang phat ra data/cover.img cho widget Dashboard (C++ doc). Tra ve dau hieu doi anh, '' neu khong co.
        Chi nhan JPEG (khong progressive) / PNG toi da 4 MB."""
        if not tr:
            return ""
        key = (self.tkey(tr), self.covers_dir())
        if self._wcover_key == key:
            return self._wcover_val
        try:
            data = self._art_bytes(tr)
        except Exception as e:
            log("doc anh bia loi: %r" % (e,))
            data = None
        if data is None and tr.get("src") in ("yt", "ia"):
            self.ensure_art(tr)                          # chua tai xong: lan ghi sau thu lai
            return ""
        val = ""
        if data and len(data) <= 4 * 1024 * 1024 and (data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n"):
            try:
                os.makedirs(DATA, exist_ok=True)
                path = os.path.join(DATA, "cover.img")
                with open(path + ".tmp", "wb") as f:
                    f.write(data)
                os.replace(path + ".tmp", path)
                val = hashlib.md5(repr(key).encode("utf-8")).hexdigest()[:10]
            except OSError as e:
                log("ghi cover.img loi: %r" % (e,))
        self._wcover_key, self._wcover_val = key, val
        return val

    # --------------------------------------------------- phat nen: luu / phuc hoi bai gan nhat
    def save_last(self, final=False):
        """Ghi data/last.json (hang doi, bai hien tai, vi tri, tam dung). Chi ghi khi doi bai, hoac final=True."""
        q, i = self.player.queue, self.player.idx
        if not (0 <= i < len(q)):
            return
        key = (i, len(q), self.tkey(q[i]))
        if not final and key == self._last_key:
            return
        self._last_key = key
        if len(q) > 300:                                 # gioi han de file nho (the SD)
            q, i = q[i:i + 300], 0
        data = {"queue": q, "idx": i, "pos": float(self.pos or 0), "paused": bool(self.paused)}
        try:
            os.makedirs(DATA, exist_ok=True)
            tmp = LAST_PATH + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, default=str)
            os.replace(tmp, LAST_PATH)
        except (OSError, TypeError, ValueError) as e:
            log("ghi last.json loi: %r" % (e,))

    def resume_last(self, autoplay=True):
        """Nap last.json va phat tiep bai gan nhat tu vi tri da luu. Chua co last.json thi phat theo thu tu tu thu muc Music.
        Tra True neu bat dau phat/nap duoc."""
        try:
            with open(LAST_PATH, encoding="utf-8") as f:
                d = json.load(f)
            q, i = d["queue"], int(d["idx"])
            if not (isinstance(q, list) and 0 <= i < len(q) and isinstance(q[i], dict)):
                raise ValueError("last.json khong hop le")
        except (OSError, ValueError, KeyError, TypeError):
            if not autoplay:
                return False
            # Chua tung phat (hoac last.json hong): phat tu dau thu muc nhac, theo thu tu.
            q = mc.scan_library(self.s.get("music_root", "/mnt/SDCARD/Music"))
            if not q:
                log("khong co bai nao trong thu muc nhac")
                return False
            self.player.set_queue(q, 0)
            self._seek_on_load = 0.0
            try:
                self.player.play_index(0)
            except Exception as e:
                log("phat bai dau thu muc loi: %r" % (e,))
                self.player.idx = 0
                if not self.player.play_next():                # bai dau khong phat duoc: sang bai ke tiep
                    return False
            self.write_now()
            return True
        pos = float(d.get("pos") or 0)
        if q[i].get("src") == "radio":
            pos = 0.0                                   # luong truc tiep khong tua duoc
        self.player.set_queue(q, i)
        self._seek_on_load = pos if pos > 3 else 0.0
        try:
            self.player.play_index(i)
        except Exception as e:
            # Bai da luu khong phat duoc (link het han / mat mang): bo qua sang bai ke tiep, khong de dich vu chet.
            log("phat tiep loi bai %d: %r" % (i, e))
            self._seek_on_load = 0.0
            self.player.idx = i
            if not self.player.play_next():
                return False
            self.write_now()
            return True
        if not autoplay and d.get("paused"):
            self.mpv.set("pause", True)
            self.paused = True
        self.write_now()
        return True

    def _write_pid(self):
        try:
            os.makedirs(DATA, exist_ok=True)
            with open(PID_PATH, "w") as f:
                f.write(str(os.getpid()))
        except OSError:
            pass

    def _rm(self, path):
        try:
            os.remove(path)
        except OSError:
            pass

    def write_now(self):
        tr = self.player.current()
        state = "none" if not tr else ("pause" if self.paused else "play")
        # 6 dong: ten bai, ca si, trang thai, vi tri (giay), tong thoi luong (giay), dau hieu anh bia (data/cover.img, rong = khong co).
        lines = [(tr.get("title", "") if tr else "").replace("\n", " "),
                 (tr.get("artist", "") if tr else "").replace("\n", " "), state,
                 "%d" % int(self.pos or 0), "%d" % int(self.dur or 0), self._widget_cover(tr)]
        self.save_last()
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
        elif cmd == "play":                                  # Dashboard: A tren the nhac
            if not self.player.current():
                self.resume_last(True)
            elif self.paused:
                self.toggle_pause()
        elif cmd in ("next", "prev"):
            if self.mpv and self.player.current():
                if cmd == "next":                      # Dashboard: Phai = bai sau, Trai = bai truoc (giong phim o man Dang phat)
                    self.player.play_next()
                elif self.player.play_prev():
                    self.pos = 0.0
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
            if self.pos > 10:
                self._radio_fail = 0
        elif nm == "duration" and val:
            self.dur = float(val)
            if self._seek_on_load:                     # phat tiep: nhay toi vi tri da luu khi mpv biet thoi luong
                try:
                    self.mpv.cmd("seek", self._seek_on_load, "absolute")
                except Exception as e:
                    log("seek loi: %r" % (e,))
                self._seek_on_load = 0.0
        elif nm == "pause":
            self.paused = bool(val); self.dirty = True
        elif nm == "eof-reached" and val:
            self.on_eof()

    # --------------------------------------------------- man hinh chinh
    def home(self):
        items = [
            Item("Thư viện trong thẻ", "Nhạc trong thư mục Music", act=self.open_library, icon="note"),
            Item("Tìm bài hát", "Tìm trong thẻ, YouTube, YouTube Music, SoundCloud, Archive", act=self.open_search, icon="search"),
            Item("Nhạc Việt mới nhất", "Chọn thể loại", act=self.open_genres, icon="star"),
            Item("Radio", "Đài Việt Nam, Nhật, Singapore, Malaysia, Mỹ và đài của bạn", act=self.open_radio, icon="note"),
            Item("Yêu thích", "%d bài" % len(self.lists["favorites"]), act=self.open_favorites, icon="heart"),
            Item("Playlist", "%d danh sách" % len(self.lists["playlists"]), act=self.open_playlists, icon="save"),
            Item("Đang phát", "", act=lambda: self.push_now() if self.player.current() else self.toast("Chưa phát bài nào"), icon="play"),
            Item("Ảnh bìa bài hát", "Xem bài nào đã có ảnh bìa trong thẻ nhớ", act=self.open_covers, icon="plus"),
            Item("Spotify", "Mở Cau2abc Music (cần tài khoản Spotify Premium)", act=self.open_other_music, icon="play"),
            Item("Cài đặt", "Lặp lại, hẹn giờ, EQ, âm lượng", act=self.open_settings, icon="gear"),
        ]
        return ListScreen("Nghe nhạc", items, hint="A chọn · B thoát")

    def open_library(self):
        tracks = mc.scan_library(self.s["music_root"])
        self.push(self.track_screen("Thư viện trong thẻ", tracks, empty="Không thấy nhạc trong " + self.s["music_root"]))

    def open_favorites(self):
        self.push(self.track_screen("Yêu thích", self.lists["favorites"], empty="Chưa có bài yêu thích"))

    def open_playlists(self):
        items = [Item("+ Tạo playlist mới", "", act=self.new_playlist)]
        for name, tracks in self.lists["playlists"].items():
            items.append(Item(name, "%d bài" % len(tracks),
                              act=(lambda n=name: self.push(self.track_screen(n, self.lists["playlists"][n], empty="Playlist trống", playlist=n)))))
        scr = ListScreen("Playlist", items, hint="A mở · R1 xóa playlist · B quay lại")
        scr.on_r1 = lambda it: self.delete_playlist(it.label)
        self.push(scr)

    def delete_playlist(self, name):
        if name not in self.lists["playlists"]:
            return                                   # dong "+ Tao playlist" hoac muc khong phai playlist
        try:
            mc.remove_playlist(self.lists, name)
            self.save()
            self.toast("Đã xóa playlist " + name)
        except ValueError as e:
            self.toast(str(e))
        self.dirty = True
        # lam moi danh sach playlist
        if self.screen() is not None and isinstance(self.screen(), ListScreen) and self.screen().title == "Playlist":
            self.pop()
            self.open_playlists()

    def remove_from_playlist_ui(self, name, track):
        try:
            mc.remove_from_playlist(self.lists, name, track["id"])
            self.save()
            self.toast("Đã bỏ khỏi " + name)
        except ValueError as e:
            self.toast(str(e))
        self.dirty = True
        if isinstance(self.screen(), ListScreen) and self.screen().title == name:
            self.pop()
            self.push(self.track_screen(name, self.lists["playlists"].get(name, []), empty="Playlist trống", playlist=name))

    def new_playlist(self):
        def submit(text):
            try:
                mc.create_playlist(self.lists, text)
                self.save()
                self.toast("Đã tạo playlist")
            except ValueError as e:
                self.toast(str(e))
            self.pop()
        self.push_keys("Tên playlist", submit)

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
        self.push_keys("Tìm bài hát", submit)

    # --------------------------------------------------- radio (v2.0.6)
    def open_radio(self):
        items = [Item("Đài Việt Nam", "Danh sách cập nhật từ mạng (radio-browser.info)", act=self.radio_vn, icon="note"),
                 Item("Tìm đài theo tên", "Tìm trong các đài Việt Nam", act=self.radio_search, icon="search")]
        for country, tracks in radio.load_country_files():
            items.append(Item("Đài " + country, "%d đài" % len(tracks), icon="note",
                              act=(lambda c=country, t=tracks: self.push(self.track_screen("Radio " + c, t)))))
        items.append(Item("Đài của bạn", "Tự thêm trong data/radio_user.txt", act=self.radio_user, icon="plus"))
        self.push(ListScreen("Radio", items, hint="A chọn · B quay lại"))

    def radio_vn(self):
        self.toast("Đang tải danh sách đài...", 2)

        def work():
            try:
                tracks = radio.parse_browser(radio.fetch_json(radio.browser_path("top"), ctx=ia.make_ssl_context()))
                if tracks:
                    radio.save_cache(RADIO_CACHE_PATH, tracks)
                    return tracks, False
            except Exception as e:
                log("radio vn loi: %r" % (e,))
            cached = radio.load_cache(RADIO_CACHE_PATH)
            if cached:
                return cached, True
            raise RuntimeError("khong co danh sach dai")

        def done(res):
            if isinstance(res, Exception):
                self.toast("Không tải được danh sách đài. Kiểm tra WiFi.")
                return
            tracks, stale = res
            if stale:
                self.toast("Mất mạng: dùng danh sách đài đã lưu")
            self.push(self.track_screen("Radio Việt Nam", tracks, empty="Không có đài"))
        self.bg(work, done)

    def radio_search(self):
        def submit(text):
            if not text.strip():
                return
            self.pop()
            self.toast("Đang tìm đài...", 2)

            def work():
                return radio.parse_browser(radio.fetch_json(radio.browser_path("search", text), ctx=ia.make_ssl_context()))

            def done(res):
                if isinstance(res, Exception):
                    self.toast("Không tìm được đài. Kiểm tra WiFi.")
                elif not res:
                    self.toast("Không có đài nào tên đó")
                else:
                    self.push(self.track_screen("Đài: " + text, res))
            self.bg(work, done)
        self.push_keys("Tìm đài", submit)

    def radio_user(self):
        tracks = radio.load_user_file(RADIO_USER_PATH)
        if not tracks:
            if not os.path.exists(RADIO_USER_PATH):
                try:
                    os.makedirs(DATA, exist_ok=True)
                    with open(RADIO_USER_PATH, "w", encoding="utf-8") as f:
                        f.write(radio.USER_TEMPLATE)
                except OSError as e:
                    log("tao radio_user.txt loi: %r" % (e,))
            self.toast("Thêm đài vào Relax/Music/data/radio_user.txt (Tên | link)", 4)
            return
        self.push(self.track_screen("Đài của bạn", tracks))

    # --------------------------------------------------- Spotify: mo Cau2abc Music (khong nhung duoc: Cau2abc dung chuong trinh rieng, can Premium)
    @staticmethod
    def other_launcher():
        import glob
        cands = [os.path.join(d, "launch.sh") for d in OTHER_DIRS] + sorted(glob.glob("/mnt/SDCARD/Apps/*Retro_Music*/launch.sh"))
        for p in cands:
            p = os.path.abspath(p)
            if os.path.isfile(p):
                return p
        return None

    def open_other_music(self):
        p = self.other_launcher()
        if not p:
            self.toast("Chưa cài Cau2abc Music (thư mục Apps/Music_Cau2abc)", 4)
            return
        try:
            os.makedirs(DATA, exist_ok=True)
            with open(OPEN_OTHER_PATH, "w", encoding="utf-8") as f:
                f.write(p + "\n")
        except OSError as e:
            log("ghi open_other loi: %r" % (e,))
            self.toast("Không mở được Cau2abc Music")
            return
        if self.player.current():                       # nhac cua app nay tam dung, khong de lai dich vu nen phat chong Cau2abc
            try:
                self.mpv.set("pause", True)
            except Exception:
                pass
            self.player.stopped = True
        self.running = False

    # --------------------------------------------------- chu de man hinh Dang phat
    def current_skin(self):
        sid = self.s.get("skin", "off")
        if sid == skin.OFF:
            return None
        return skin.by_id(self.skins, sid) or (self.skins[0] if self.skins else None)     # id cu/khong con -> chu de dau tien

    def cycle_skin(self, d=1):
        new = skin.cycle(self.skins, self.s.get("skin", skin.OFF), d)
        self.s["skin"] = new
        self.player.apply_settings()
        self.save()
        sk = skin.by_id(self.skins, new)
        self.toast("Chủ đề: " + (sk["name"] if sk else "Tắt (kiểu LED/Đĩa/Ảnh bìa)"))

    # --------------------------------------------------- tim tren 3 nguon
    def online_search(self, q, title):
        self.toast("Đang tìm...", 1.5)
        local = mc.search_tracks(mc.scan_library(self.s["music_root"]), q) if q else []

        def work():
            out = {"local": local, "yt": [], "ia": [], "sc": [], "ytm": [], "err": ""}

            def job_yt():
                key = None
                try:
                    key = ytapi.read_key()
                except Exception:
                    key = None
                try:
                    if key:
                        items, _ = ytapi.search_page(key, q, None, order="date")
                    else:
                        items, _ = ytplay.search_page(q)
                    out["yt"] = [{"id": it["vid"], "src": "yt", "title": it.get("title", ""),
                                  "artist": it.get("channel", "")} for it in items if it.get("vid")]
                except Exception as e:
                    log("yt tim loi: %r" % (e,))

            def job_ia():
                try:
                    txt = ia.fetch(ia.build_search_url(q, 12))
                    out["ia"] = [{"id": d["id"], "src": "ia", "title": d["title"], "artist": d["artist"]}
                                 for d in ia.parse_search(txt)]
                except Exception as e:
                    log("ia tim loi: %r" % (e,))

            def job_ytdlp(kind):
                try:
                    out[kind] = ytd.search(kind, q, 10)
                except Exception as e:
                    log("%s tim loi: %s" % (kind, e))
                    out["err"] = str(e) if isinstance(e, ytd.YtdlpError) else out["err"]

            jobs = []
            if self.s["online_yt"]:
                jobs.append(job_yt)
            if self.s["online_archive"]:
                jobs.append(job_ia)
            if ytd.available():
                if self.s.get("online_sc", True):
                    jobs.append(lambda: job_ytdlp("sc"))
                if self.s.get("online_ytm", True):
                    jobs.append(lambda: job_ytdlp("ytm"))
            ths = [threading.Thread(target=j, daemon=True) for j in jobs]      # tim song song: cham nhat quyet dinh thoi gian cho
            for t in ths:
                t.start()
            for t in ths:
                t.join(50)
            return out

        def done(res):
            if isinstance(res, Exception):
                self.toast("Không tìm được. Kiểm tra WiFi.")
                return
            ytm_ids = set(t["id"] for t in res["ytm"])
            tracks = res["local"] + res["ytm"] + [t for t in res["yt"] if t["id"] not in ytm_ids] + res["sc"] + res["ia"]
            if not tracks:
                self.toast(res.get("err") or "Không có kết quả")
                return
            self.push(self.track_screen(title, tracks))
        self.bg(work, done)

    # --------------------------------------------------- danh sach bai
    def track_screen(self, title, tracks, empty="Trống", playlist=None):
        items = []
        for i, t in enumerate(tracks):
            sub = (t.get("artist") or "") + "  ·  " + TRACK_SRC.get(t.get("src"), "")
            items.append(Item(t.get("title", ""), sub.strip(" ·"), track=t,
                              act=(lambda ts=tracks, k=i: self.play_list(ts, k))))
        scr = ListScreen(title, items, hint="A phát · X yêu thích · Y thêm playlist · B quay lại")
        scr.empty = empty
        scr.tracks = tracks
        scr.on_x = lambda it: self.toggle_fav(it.track)
        scr.on_y = lambda it: self.pick_playlist(it.track)
        if playlist:
            scr.hint = "A phát · L1 bỏ khỏi playlist · B quay lại"
            scr.on_l1 = lambda it: self.remove_from_playlist_ui(playlist, it.track)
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
    def settings_items(self):
        """Dung lai danh sach cai dat tu trang thai hien tai (hien thi luon dung sau moi lan doi)."""
        s = self.s

        def cyc(lst, cur, d):
            i = lst.index(cur) if cur in lst else 0
            return lst[(i + d) % len(lst)]

        def idx_of(lst, cur):
            return lst.index(cur) if cur in lst else 0

        rep_opts = list(mc.REPEAT_CHOICES)
        return [
            Item("Lặp lại", "Cách chuyển bài khi hết danh sách", kind="choice", group="Phát",
                 options=["Tắt", "Tất cả", "Một bài"], value=idx_of(rep_opts, s["repeat"]),
                 adjust=lambda d: self._set("repeat", cyc(rep_opts, s["repeat"], d)),
                 act=lambda: self._set("repeat", cyc(rep_opts, s["repeat"], 1))),
            Item("Phát ngẫu nhiên", "Xáo bài trong danh sách", kind="toggle", group="Phát", on=s["shuffle"],
                 adjust=lambda d: self._set("shuffle", not s["shuffle"]),
                 act=lambda: self._set("shuffle", not s["shuffle"])),
            Item("Hẹn giờ tắt", "Tự dừng nhạc sau thời gian đã chọn", kind="choice", group="Phát",
                 options=["Tắt", "15'", "30'", "45'", "60'", "90'"], value=idx_of(SLEEP_ORDER, s["sleep_min"]),
                 adjust=lambda d: self._sleep(cyc(SLEEP_ORDER, s["sleep_min"], d)),
                 act=lambda: self._sleep(cyc(SLEEP_ORDER, s["sleep_min"], 1))),
            Item("Âm lượng", "Mức âm lượng đầu ra", kind="slider", group="Âm thanh",
                 value=s["volume"] / 100.0, vlabel="%d%%" % s["volume"],
                 adjust=lambda d: self._set("volume", max(0, min(100, s["volume"] + 5 * d))),
                 act=lambda: self._set("volume", max(0, min(100, s["volume"] + 5)))),
            Item("Tốc độ phát", "0.5x đến 2.0x", kind="slider", group="Âm thanh",
                 value=(s["speed"] - 0.5) / 1.5, vlabel="%.2fx" % s["speed"],
                 adjust=lambda d: self._set("speed", max(0.5, min(2.0, round(s["speed"] + 0.25 * d, 2)))),
                 act=lambda: self._set("speed", max(0.5, min(2.0, round(s["speed"] + 0.25, 2))))),
            Item("Cân bằng âm", "Preset EQ 5 dải", kind="choice", group="Âm thanh",
                 options=["Phẳng", "Bass", "Giọng hát", "Rock", "Pop"], value=idx_of(EQ_ORDER, s["eq"]),
                 adjust=lambda d: self._set("eq", cyc(EQ_ORDER, s["eq"], d)),
                 act=lambda: self._set("eq", cyc(EQ_ORDER, s["eq"], 1))),
            Item("YouTube", "Tìm và phát nhạc Việt mới nhất", kind="toggle", group="Nguồn nhạc",
                 on=s["online_yt"], adjust=lambda d: self._set("online_yt", not s["online_yt"]),
                 act=lambda: self._set("online_yt", not s["online_yt"])),
            Item("Internet Archive", "Nhạc miễn phí, ít bài tiếng Việt", kind="toggle", group="Nguồn nhạc",
                 on=s["online_archive"], adjust=lambda d: self._set("online_archive", not s["online_archive"]),
                 act=lambda: self._set("online_archive", not s["online_archive"])),
            Item("SoundCloud", "Tìm nhạc SoundCloud qua yt-dlp", kind="toggle", group="Nguồn nhạc",
                 on=s["online_sc"], adjust=lambda d: self._set("online_sc", not s["online_sc"]),
                 act=lambda: self._set("online_sc", not s["online_sc"])),
            Item("YouTube Music", "Tìm bài hát trên YouTube Music qua yt-dlp", kind="toggle", group="Nguồn nhạc",
                 on=s["online_ytm"], adjust=lambda d: self._set("online_ytm", not s["online_ytm"]),
                 act=lambda: self._set("online_ytm", not s["online_ytm"])),
            Item("Cập nhật yt-dlp", "Chạm A để tải bản mới nhất khi SoundCloud/YouTube Music bị lỗi" if ytd.available()
                 else "Chưa có yt-dlp: chạm A để tải về", group="Nguồn nhạc", act=self.update_ytdlp),
            Item("Thư mục nhạc", s["music_root"], kind="info", group="Thư viện"),
            Item("Chủ đề Đang phát", "←/→ đổi chủ đề kiểu máy nghe nhạc cổ (hoặc L1 khi đang phát)", kind="choice", group="Hiển thị",
                 options=[(skin.by_id(self.skins, s["skin"]) or {"name": "Tắt"})["name"]], value=0,
                 adjust=lambda d: self._set("skin", skin.cycle(self.skins, s["skin"], d)),
                 act=lambda: self._set("skin", skin.cycle(self.skins, s["skin"], 1))),
            Item("Kiểu hiển thị", "Đang phát: LED, đĩa hoặc ảnh bìa", kind="choice", group="Hiển thị",
                 options=["LED", "Đĩa", "Ảnh bìa"], value=VIEW_CHOICES.index(s["view"]) if s["view"] in VIEW_CHOICES else 0,
                 adjust=lambda d: self._set("view", cyc(list(VIEW_CHOICES), s["view"], d)),
                 act=lambda: self._set("view", cyc(list(VIEW_CHOICES), s["view"], 1))),
            Item("Lời bài hát", "Hiện lời theo file .lrc cạnh bài", kind="toggle", group="Hiển thị",
                 on=s["lyrics"], adjust=lambda d: self._set("lyrics", not s["lyrics"]),
                 act=lambda: self._set("lyrics", not s["lyrics"])),
            Item("Kiểu LED", "Hình dạng nền LED khi đang phát", kind="choice", group="Hiển thị",
                 options=["Sóng", "Cột", "Vòng", "Mưa"], value=mc.LED_STYLES.index(s["led_style"]),
                 adjust=lambda d: self._set("led_style", cyc(list(mc.LED_STYLES), s["led_style"], d)),
                 act=lambda: self._set("led_style", cyc(list(mc.LED_STYLES), s["led_style"], 1))),
            Item("Màu LED", "Bảng màu của nền LED", kind="choice", group="Hiển thị",
                 options=["Xanh", "Lửa", "Tím", "Trắng"], value=list(mc.LED_PALETTES).index(s["led_palette"]),
                 adjust=lambda d: self._set("led_palette", cyc(list(mc.LED_PALETTES), s["led_palette"], d)),
                 act=lambda: self._set("led_palette", cyc(list(mc.LED_PALETTES), s["led_palette"], 1))),
            Item("Mật độ LED", "Số chấm trên màn hình", kind="choice", group="Hiển thị",
                 options=["Thưa", "Vừa", "Dày"], value=list(mc.LED_DENSITY).index(s["led_density"]),
                 adjust=lambda d: self._set("led_density", cyc(list(mc.LED_DENSITY), s["led_density"], d)),
                 act=lambda: self._set("led_density", cyc(list(mc.LED_DENSITY), s["led_density"], 1))),
            Item("Công cụ vẽ LED", "Python nhẹ hơn; mpv nhảy theo âm thanh thật (kiểu Sóng, Cột)", kind="choice", group="Hiển thị",
                 options=["Python", "mpv"], value=mc.LED_ENGINES.index(s["led_engine"]),
                 adjust=lambda d: self._set("led_engine", cyc(list(mc.LED_ENGINES), s["led_engine"], d)),
                 act=lambda: self._set("led_engine", cyc(list(mc.LED_ENGINES), s["led_engine"], 1))),
            Item("Tải lời từ mạng", "Không có file .lrc thì tìm lời trên lrclib.net", kind="toggle", group="Hiển thị",
                 on=s["lyrics_online"], adjust=lambda d: self._set("lyrics_online", not s["lyrics_online"]),
                 act=lambda: self._set("lyrics_online", not s["lyrics_online"])),
        ]

    def update_ytdlp(self):
        self.toast("Đang tải yt-dlp...", 3)

        def work():
            return ytd.update(ctx=ia.make_ssl_context())

        def done(res):
            if isinstance(res, Exception):
                self.toast(str(res) if isinstance(res, ytd.YtdlpError) else "Không cập nhật được yt-dlp")
            else:
                self.toast("Đã cập nhật yt-dlp (%d KB)" % (res // 1024))
            self._refresh_settings()
        self.bg(work, done)

    def _refresh_settings(self):
        scr = self.screen()
        if isinstance(scr, SettingsScreen):
            scr.items = self.settings_items()
            if scr.cursor >= len(scr.items):
                scr.cursor = max(0, len(scr.items) - 1)
        self.dirty = True

    def _set(self, key, val):
        """Doi mot cai dat: ap dung ngay, luu file, dung lai man hinh cai dat."""
        self.s[key] = val
        clean = mc.clean_settings(self.s)
        self.s.update(clean)                 # giu dung gioi han (am luong, toc do...)
        self.player.apply_settings()
        self.save()
        self._refresh_settings()

    def open_settings(self):
        scr = SettingsScreen("Cài đặt", self.settings_items(), hint="A đổi · ←/→ chỉnh · B quay lại")
        self.push(scr)

    def _sleep(self, minutes):
        self.s["sleep_min"] = minutes
        self.s.update(mc.clean_settings(self.s))
        self.player.start_sleep(minutes) if minutes else setattr(self.player, "sleep_end", None)
        self.save()
        self._refresh_settings()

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
                scr.backspace()
            elif name in ("l1", "r1"):
                scr.toggle_telex()
                self.s["telex"] = scr.telex_on
                self.save()
            elif name == "start":
                scr.on_submit(scr.text)
            self.dirty = True
            return
        if isinstance(scr, NowScreen):
            if name == "a":
                self.toggle_pause()
            elif name == "left":
                if self.player.play_prev():
                    self.pos = 0.0
            elif name == "right":
                self.player.play_next()
            elif name == "x":
                self.toggle_fav(self.player.current())
            elif name == "y":
                self.pick_playlist(self.player.current())
            elif name == "start":                       # START: bat/tat loi bai hat
                self.s["lyrics"] = not self.s.get("lyrics", True)
                self.save()
                self.toast("Lời bài hát: " + ("bật" if self.s["lyrics"] else "tắt"))
            elif name == "l1":                          # L1: doi chu de Cau2abc
                self.cycle_skin(1)
            elif name == "r1":                          # R1: doi kieu hien thi
                self.s["view"] = VIEW_CHOICES[(VIEW_CHOICES.index(self.s["view"]) + 1) % len(VIEW_CHOICES)] \
                    if self.s.get("view") in VIEW_CHOICES else VIEW_CHOICES[0]
                self.save()
                self.toast("Hiển thị: " + {"led": "LED", "disc": "Đĩa", "cover": "Ảnh bìa"}[self.s["view"]])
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
            elif name == "l1" and getattr(scr, "on_l1", None) and scr.current():
                scr.on_l1(scr.current())
            elif name == "r1" and getattr(scr, "on_r1", None) and scr.current():
                scr.on_r1(scr.current())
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
            self.save_last(final=True)
            keep = (not self.headless and self.player.current() is not None and self.mpv.alive
                    and not self.player.stopped and os.environ.get("MUSIC_HANDOVER", "1") != "0")
            self._rm(PID_PATH)
            if keep:                                   # thoat app nhung nhac dang phat: de launch.sh phat tiep o nen
                try:
                    with open(HANDOVER_PATH, "w") as f:
                        f.write("1")
                except OSError:
                    pass
            else:
                self.clear_now()

    def _run(self):
        if not self.mpv.connect(20):
            log("khong ket noi duoc mpv")
            return 3
        for i, n in enumerate(("time-pos", "duration", "pause", "eof-reached"), 1):
            self.mpv.observe(i, n)
        self.player.apply_settings()
        self._write_pid()
        if self.resume_mode:
            self.resume_last(autoplay=(self.resume_mode == "play"))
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
                self.on_mpv(ev)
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
            if self.dirty and now - self.last_flush >= 0.2 and not self.headless:
                self.last_flush = now
                self.flush()
        self.save()
        return 0


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    daemon = "--daemon" in sys.argv[1:]                # dich vu nen: khong ve giao dien, khong tay cam
    sock = args[0] if args else "/tmp/music_mpv.sock"
    from mpvipc import Mpv
    mpv = Mpv(sock)
    if daemon:
        app = App(sock, mpv=mpv, pad=None)
        app.headless = True
        app.player.viz = False                          # mpv chay vo=null: khong dung bo loc ve LED
        app.resume_mode = "play" if os.environ.get("MUSIC_AUTOPLAY") == "1" else "keep"
    else:
        gfx.init_backend()
        from pad import Pad
        app = App(sock, mpv=mpv, pad=Pad())
        if os.environ.get("MUSIC_RESUME") == "1":     # vua tiep quan tu dich vu nen: phat tiep bai dang nghe
            app.resume_mode = "keep"

    def _term(*_):
        app.running = False
    signal.signal(signal.SIGTERM, _term)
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
