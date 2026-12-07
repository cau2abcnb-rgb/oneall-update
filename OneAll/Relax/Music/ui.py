# -*- coding: utf-8 -*-
"""Nghe nhac (Thu gian) - giao dien tay cam. Ve bang gfx cua GiaiTri, phat bang mpv, logic trong player/music_core."""
import os, sys, time, json, select, queue, threading, traceback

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
CONTROL_PATH = os.path.join(DATA, "control.txt")  # lenh tu Dashboard (C++ ghi): "toggle"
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


# ---------------------------------------------------------------- man hinh
class Item:
    def __init__(self, label, sub="", act=None, adjust=None, track=None):
        self.label, self.sub, self.act, self.adjust, self.track = label, sub, act, adjust, track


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
        W, H = app.W, app.H
        cv.rect(0, 0, W, H, BG + (255,))
        cv.text(36, 24, self.title, 30, WHITE, bold=True)
        cv.text(36, 66, self.hint, 16, GREY)
        if not self.items:
            cv.text(36, 130, getattr(self, "empty", "Trống"), 22, GREY)
        top = max(0, self.cursor - 6)
        for row, idx in enumerate(range(top, min(len(self.items), top + 9))):
            it = self.items[idx]
            y = 110 + row * 62
            if idx == self.cursor:
                cv.rect(24, y - 6, W - 48, 56, (40, 36, 62, 255), radius=10)
            label = cv.fit(it.label, 22, W - 120, bold=True)
            cv.text(44, y, label, 22, WHITE if idx == self.cursor else GREY, bold=True)
            if it.sub:
                cv.text(44, y + 28, cv.fit(it.sub, 15, W - 120), 15, GREY)
            if it.adjust:
                cv.text(W - 40, y + 8, "< > " + it.sub, 18, ACC2, anchor="r")
        app.draw_bar(cv)


class KeyScreen:
    """Ban phim tim kiem tren man hinh (chi dung tay cam). Nut 'OK' gui cau tim."""
    KEYS = list("abcdefghijklmnopqrstuvwxyz0123456789") + ["_", "XÓA", "OK"]

    def __init__(self, title, on_submit):
        self.title, self.on_submit = title, on_submit
        self.text = ""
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
        elif len(self.text) < 40:
            self.text += (" " if k == "_" else k)
        return None

    def draw(self, app, cv):
        W = app.W
        cv.rect(0, 0, W, app.H, BG + (255,))
        cv.text(36, 24, self.title, 30, WHITE, bold=True)
        cv.rect(36, 90, W - 72, 56, (30, 28, 48, 255), radius=10)
        cv.text(52, 104, (self.text or "…") + "|", 24, WHITE)
        cols, cw, ch = 10, 88, 56
        for i, k in enumerate(self.KEYS):
            r, c = divmod(i, cols)
            x, y = 36 + c * (cw + 6), 170 + r * (ch + 8)
            col = ACC if i == self.cur else (40, 36, 62)
            cv.rect(x, y, cw, ch, col + (255,), radius=8)
            cv.text(x + cw // 2, y + 14, k, 18 if len(k) > 1 else 22, WHITE, bold=True, anchor="c")
        cv.text(36, 430, "A nhập · Y xóa · START tìm · B hủy", 16, GREY)
        app.draw_bar(cv)


class NowScreen:
    def __init__(self):
        self.title = "Đang phát"

    def move(self, d):
        pass

    def current(self):
        return None

    def draw(self, app, cv):
        W, H = app.W, app.H
        cv.rect(0, 0, W, H, BG + (255,))
        cv.text(36, 24, "Đang phát", 30, WHITE, bold=True)
        tr = app.player.current()
        if tr:
            cv.text(W // 2, 150, cv.fit(tr.get("title", ""), 34, W - 80, bold=True), 34, WHITE, bold=True, anchor="c")
            cv.text(W // 2, 200, cv.fit(tr.get("artist", "") or TRACK_SRC.get(tr.get("src"), ""), 22, W - 80), 22, GREY, anchor="c")
        else:
            cv.text(W // 2, 180, "Chưa phát bài nào", 26, GREY, anchor="c")
        bar_w = W - 160
        frac = (app.pos / app.dur) if app.dur else 0
        cv.rect(80, 300, bar_w, 8, (60, 60, 72, 255), radius=4)
        cv.rect(80, 300, int(bar_w * max(0.0, min(1.0, frac))), 8, ACC + (255,), radius=4)
        cv.text(80, 320, fmt_t(app.pos), 18, GREY)
        cv.text(W - 80, 320, fmt_t(app.dur), 18, GREY, anchor="r")
        state = "Tạm dừng" if app.paused else "Đang phát"
        cv.text(W // 2, 380, state, 22, ACC2, anchor="c")
        left = app.player.sleep_left()
        if left:
            cv.text(W // 2, 415, "Tắt sau %s" % fmt_t(left), 18, ACC, anchor="c")
        cv.text(36, 470, "A tạm dừng · ←/→ bài trước/sau · X yêu thích · Y thêm playlist · B quay lại", 16, GREY)
        app.draw_bar(cv)


# ---------------------------------------------------------------- ung dung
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
                               ia_resolver=self._resolve_ia)
        self.last_flush = 0.0
        self.last_now = 0.0
        self.stack = [self.home()]

    # --------------------------------------------------- tien ich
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
                log("bg loi: %r\n%s" % (e, traceback.format_exc()))
                res = e
            self.bgq.put((done, res))
        threading.Thread(target=run, daemon=True).start()

    def draw_bar(self, cv):
        cur = self.player.current()
        if cur:
            cv.rect(0, self.H - 56, self.W, 56, (24, 22, 40, 255))
            cv.text(28, self.H - 44, cv.fit(cur.get("title", ""), 20, self.W - 260, bold=True), 20, WHITE, bold=True)
            st = "Tạm dừng" if self.paused else "Đang phát"
            cv.text(self.W - 28, self.H - 44, st + "  " + fmt_t(self.pos), 18, ACC2, anchor="r")
        if self.now() < self.toast_until and self.toast_txt:
            cv.rect(self.W // 2 - 300, self.H - 110, 600, 40, (0, 0, 0, 210), radius=20)
            cv.text(self.W // 2, self.H - 100, cv.fit(self.toast_txt, 18, 570), 18, WHITE, anchor="c")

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
            self.player.play_index(i)
            self.loaded = True
            self.pos = 0.0
            self.push_now()
        except Exception as e:
            log("phat loi: %r" % (e,))
            self.toast("Không phát được bài này")

    def push_now(self):
        if not any(isinstance(s, NowScreen) for s in self.stack):
            self.push(NowScreen())
        self.dirty = True

    def on_eof(self):
        if not self.loaded:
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
    def write_now(self):
        tr = self.player.current()
        state = "none" if not tr else ("pause" if self.paused else "play")
        lines = [(tr.get("title", "") if tr else "").replace("\n", " "),
                 (tr.get("artist", "") if tr else "").replace("\n", " "), state]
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
    def home(self):
        items = [
            Item("Thư viện trong thẻ", "Nhạc trong thư mục Music", act=self.open_library),
            Item("Tìm bài hát", "Tìm trong thẻ, YouTube, Internet Archive", act=self.open_search),
            Item("Nhạc Việt mới nhất", "Chọn thể loại", act=self.open_genres),
            Item("Yêu thích", "%d bài" % len(self.lists["favorites"]), act=self.open_favorites),
            Item("Playlist", "%d danh sách" % len(self.lists["playlists"]), act=self.open_playlists),
            Item("Đang phát", "", act=lambda: self.push_now() if self.player.current() else self.toast("Chưa phát bài nào")),
            Item("Cài đặt", "Lặp lại, hẹn giờ, EQ, âm lượng", act=self.open_settings),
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
                              act=(lambda n=name: self.push(self.track_screen(n, self.lists["playlists"][n], empty="Playlist trống")))))
        self.push(ListScreen("Playlist", items))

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
        local = mc.search_tracks(mc.scan_library(self.s["music_root"]), q) if q else []

        def work():
            out = {"local": local, "yt": [], "ia": []}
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
                                  "artist": it.get("channel", "")} for it in items if it.get("vid")]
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
    def track_screen(self, title, tracks, empty="Trống"):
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
        s = self.s
        def cyc(lst, cur, d):
            i = lst.index(cur) if cur in lst else 0
            return lst[(i + d) % len(lst)]

        def setv(key, val):
            s[key] = val
            mc.clean_settings(s)                      # giu dung gioi han
            self.player.apply_settings()
            self.save()
            self.dirty = True

        items = [
            Item("Lặp lại", s["repeat"], adjust=lambda d: setv("repeat", cyc(list(mc.REPEAT_CHOICES), s["repeat"], d)),
                 act=lambda: setv("repeat", cyc(list(mc.REPEAT_CHOICES), s["repeat"], 1))),
            Item("Phát ngẫu nhiên", "Bật" if s["shuffle"] else "Tắt", adjust=lambda d: setv("shuffle", not s["shuffle"]),
                 act=lambda: setv("shuffle", not s["shuffle"])),
            Item("Hẹn giờ tắt", ("%d phút" % s["sleep_min"]) if s["sleep_min"] else "Tắt",
                 adjust=lambda d: self._sleep(cyc(SLEEP_ORDER, s["sleep_min"], d))),
            Item("Âm lượng", "%d" % s["volume"], adjust=lambda d: setv("volume", max(0, min(100, s["volume"] + 5 * d)))),
            Item("Tốc độ", "%.2fx" % s["speed"], adjust=lambda d: setv("speed", max(0.5, min(2.0, round(s["speed"] + 0.25 * d, 2))))),
            Item("Cân bằng âm (EQ)", s["eq"], adjust=lambda d: setv("eq", cyc(EQ_ORDER, s["eq"], d))),
            Item("Nguồn YouTube", "Bật" if s["online_yt"] else "Tắt", adjust=lambda d: setv("online_yt", not s["online_yt"]),
                 act=lambda: setv("online_yt", not s["online_yt"])),
            Item("Nguồn Internet Archive", "Bật" if s["online_archive"] else "Tắt",
                 adjust=lambda d: setv("online_archive", not s["online_archive"]),
                 act=lambda: setv("online_archive", not s["online_archive"])),
            Item("Thư mục nhạc", s["music_root"]),
        ]
        self.push(ListScreen("Cài đặt", items, hint="A đổi · ←/→ chỉnh · B quay lại"))

    def _sleep(self, minutes):
        self.s["sleep_min"] = minutes
        mc.clean_settings(self.s)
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
                if self.player.play_prev():
                    self.pos = 0.0
            elif name == "right":
                self.player.play_next()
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
            if self.dirty and now - self.last_flush >= 0.2:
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
