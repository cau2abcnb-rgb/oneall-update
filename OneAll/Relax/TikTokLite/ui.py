#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TikTok By Cau2abc - Trimui Brick Pro

Controller process: talks to mpv through its JSON IPC socket, reads the gamepad,
draws the whole interface (intro, HUD, menus, settings, search, comments) with gfx.py
and pushes it to mpv as bitmap overlays.  mpv on the device has no Lua / libass, which is
why everything lives here instead of in mpv scripts.

usage: ui.py <mpv-ipc-socket>      env: TIKTOK_LOG, TIKTOK_PROXY_PORT, TIKTOK_M3U, TIKTOK_CACHE
exit codes: 0 = user quit, 3 = mpv died, 4 = could not talk to mpv
"""
import os, sys, time, json, select, threading, queue, random, math, hashlib, shutil, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
LOG = os.environ.get("TIKTOK_LOG")


def log(msg):
    if LOG:
        try:
            with open(LOG, "a", encoding="utf-8") as f:
                f.write("ui: %s\n" % msg)
        except Exception:
            pass


import gfx, api, store, auth, btcore
sys.path.insert(0, os.path.join(HERE, ".."))
import widget_status
from theme import Theme, ACCENTS, MODES
from mpvipc import Mpv
from pad import Pad
from screens import Screen, Item, ListScreen, SearchScreen, ComposeScreen, AddrScreen, CommentsScreen, QrLoginScreen, NickScreen, hints, badge
from screens import TabScreen

TITLE = "TikTok By Cau2abc - Trimui Brick Pro"
VERSION = "7.3"
INTRO_SECS = 5.0
# Logo mở đầu = icon của Giải trí (thay logo TikTok). Không có thì dùng icon của chính app.
_GT_ICON = os.path.join(HERE, "..", "GiaiTri", "icon.png")
LOGO_PATH = _GT_ICON if os.path.exists(_GT_ICON) else os.path.join(HERE, "icon.png")
INTRO_SUB = "By Cau2abc - Trimui Brick Pro"
PORT = int(os.environ.get("TIKTOK_PROXY_PORT", "8808"))
M3U = os.environ.get("TIKTOK_M3U", "/tmp/tiktok.m3u")
SAVER_FILE = os.environ.get("TIKTOK_SAVER", "/tmp/tiktok_saver")
SAVER_PCT = 30          # tiet kiem pin tu bat khi pin <= 30% (tu tat khi >= 35% hoac dang sac)
CACHE = os.environ.get("TIKTOK_CACHE", os.path.join(HERE, "cache"))
SAVE_DIR = os.environ.get("TIKTOK_SAVE_DIR", "/mnt/SDCARD/Downloads/TikTok")

TOPICS = [("Thịnh hành", "thinhhanh"), ("Xu hướng", "xuhuong"), ("Hài hước", "hài hước"),
          ("Review phim", "review phim"), ("Ẩm thực", "ẩm thực"), ("Nhạc / Cover", "cover"),
          ("Thú cưng", "thú cưng"), ("Du lịch", "du lịch"), ("Bóng đá", "bóng đá"),
          ("Làm đẹp", "làm đẹp"), ("Mẹo vặt", "mẹo vặt"), ("Game", "game"),
          ("Học tiếng Anh", "học tiếng anh"), ("Độ xe", "độ xe"), ("Chữa lành", "chữa lành"),
          ("Khoa học", "khoa học")]

# OV ids
OV_LEFT, OV_RIGHT, OV_PROG, OV_TOAST, OV_ANIM, OV_PAUSE, OV_BACK, OV_SCREEN = 1, 2, 3, 5, 6, 7, 30, 31
OV_INTRO_BG, OV_INTRO = 20, 21
OV_NAV, OV_TOP = 4, 8          # v2.0.3: thanh tab đáy + tab đầu màn hình kiểu điện thoại
OV_CAP, OV_RAIL, OV_PANL, OV_PANR = 11, 12, 13, 14   # v2.0.4: kiểu TikTok - chú thích, cột nút phải, bảng hai bên
TT_OVS = (OV_CAP, OV_RAIL, OV_PANL, OV_PANR)


def _read(path):
    try:
        with open(path) as f:
            return f.read().strip()
    except Exception:
        return ""


def read_battery():
    """(phan tram, trang thai) cua pin may, giong cach One All doc; (None, "") neu khong co"""
    base = "/sys/class/power_supply"
    try:
        names = sorted(os.listdir(base))
    except Exception:
        return None, ""
    for n in names:
        d = os.path.join(base, n)
        if _read(d + "/type").lower() in ("mains", "usb", "wireless"):
            continue
        cap = _read(d + "/capacity")
        if cap.isdigit() and 0 <= int(cap) <= 100:
            return int(cap), _read(d + "/status")
    return None, ""


# ============================================================ feed model
class Feed:
    def __init__(self, kind, title, srcs=None, items=None):
        self.kind, self.title = kind, title
        self.srcs = srcs or []            # [{"t": "trend"|"search"|"user", "arg":..., "cur":0, "more":True}]
        self.items = items or []
        self.idx = 0
        self.loading = False
        self.more = bool(self.srcs)
        self.ids = {v["id"] for v in self.items}
        self.fails = 0


def fetch_more(feed, cfg, lib):
    """one network round for a feed -> list of new videos (runs in a worker thread)"""
    batches = []
    region = cfg.get("region", "vietnam")
    api.NOTICE[0] = ""
    first = not feed.items                 # first page: answer as fast as possible, rest loads in the background
    for s in feed.srcs:
        if not s["more"]:
            continue
        if first and batches:
            break
        if s["t"] == "trend":
            vids = api.trending(region, seen=feed.ids, want=6 if first else 20, tries=2 if first else 4)
            s["more"] = True
            batches.append(vids)
        elif s["t"] == "search":
            vids, nxt, more = api.search(s["arg"], s["cur"], 12, region)
            s["cur"], s["more"] = nxt, bool(more and vids)
            batches.append(vids)
        elif s["t"] == "btuser":          # v2.0.0: video cua nick dang nhap, qua resolver TikTok Brick (cung phien QR)
            try:
                vids = btcore.channel_feed(s["arg"])
            except RuntimeError as e:
                api.NOTICE[0] = "Video của tôi: %s" % e
                vids = []
            s["more"] = False
            batches.append(vids)
        elif s["t"] == "user":
            vids, nxt, more = api.user_posts(s["arg"], s["cur"], 12)
            s["cur"], s["more"] = nxt, bool(more and vids)
            batches.append(vids)
    feed.more = any(s["more"] for s in feed.srcs)
    out, i = [], 0
    while any(i < len(b) for b in batches):         # round-robin merge
        for b in batches:
            if i < len(b):
                out.append(b[i])
        i += 1
    new = [v for v in out if v["id"] not in feed.ids]
    if cfg.get("skip_watched"):
        unseen = [v for v in new if v["id"] not in lib.seen_ids]
        new = unseen or new
    if cfg.get("shuffle"):
        random.shuffle(new)
    for v in new:
        feed.ids.add(v["id"])
    return new


# ============================================================ app
class App:
    def __init__(self, sock):
        self.cfg = store.Settings()
        self.lib = store.Library()
        api.CACHE_MAX[0] = int(self.cfg["cache_n"] or 40)
        api.load_mirrors([self.cfg["mirror"]])
        self.saver_on = False
        self.batt = None
        self.batt_t = 0
        self.th = Theme(self.cfg)
        self.mpv = Mpv(sock)
        self.pad = Pad()
        self.W = int(os.environ.get("TIKTOK_W", "1024"))
        self.H = int(os.environ.get("TIKTOK_H", "768"))
        self.k = self.H / 768.0
        self.running = True
        self.exit_code = 0
        self.q = queue.Queue()
        self.wake_r, self.wake_w = os.pipe()
        os.set_blocking(self.wake_r, False)
        self.cv_ok = gfx.BACKEND is not None
        # playback state
        self.feed = None
        self.cur = None
        self.pos = self.dur = 0.0
        self.paused = False
        self.paused_by_screen = False
        self.vw = self.vh = 0
        self.eof = False
        self.err_streak = 0
        self.retry_done = False
        self.pending_next = False
        self.auto_id = None
        self.buffering = False
        # ui state
        self.stack = []
        self.held = set()
        self.combo = False
        self.exit_arm = 0
        self.toast_txt, self.toast_until = "", 0
        self.anim = None
        self.hud_until = 0
        self.last_prog = 0
        self.hud_dirty = True
        self.mode = "boot"       # boot | intro | run
        self.intro_t0 = 0
        self.intro_ready = False
        self.intro_fail = False
        self.last_frame = 0
        self.ov_live = set()
        self.logged_id = None
        self.watch_t0 = 0
        self.backdrop_key = None
        self.hud_hidden = False
        self.ov_checked = False
        self.intro_ms = []
        self.fz = None            # v7.3: con trỏ chọn thanh (zone, idx); zone = top | rail | nav; None = đang điều khiển video

    # ------------------------------------------------ helpers
    def px(self, n): return max(1, int(n * self.k))
    def uscale(self, nat_h=None):
        """he so phong to giao dien (Cai dat > Giao dien > Co chu); nat_h = chieu cao tu nhien (don vi 768p) de khong tran man hinh"""
        u = max(0.8, min(2.0, self.cfg["font_scale"] / 100.0))
        if nat_h:
            u = min(u, max(0.8, (self.H - 24) / (nat_h * self.k)))
        return u
    def ux(self, n, cap=1.5): return max(1, int(n * self.k * min(self.uscale(), cap)))
    def fs(self, n): return max(9, int(n * self.k * self.cfg["font_scale"] / 100.0))
    def new_cv(self, w, h): return gfx.new_canvas(w, h)

    def post(self, fn):
        self.q.put(fn)
        try: os.write(self.wake_w, b"x")
        except Exception: pass

    def bg(self, work, done=None):
        def run():
            try:
                res = work()
            except Exception as e:
                import traceback
                log("bg error: %r\n%s" % (e, traceback.format_exc())); res = None
            if done:
                self.post(lambda: done(res))
        threading.Thread(target=run, daemon=True).start()

    def toast(self, txt, secs=2.2):
        # Thong bao dung OSD cua mpv (khong ve chu nho len overlay: tranh loi o trang/xam tren mot so may)
        self.toast_txt, self.toast_until = None, 0
        self.ov_off(OV_TOAST)
        self.mpv.cmd("show-text", txt, int(secs * 1000))

    # ------------------------------------------------ overlays
    def ov(self, oid, x, y, cv):
        self.mpv.overlay(oid, x, y, cv.w, cv.h, cv.to_bgra(), cb=None if self.ov_checked else self._ov_reply)
        self.ov_checked = True
        self.ov_live.add(oid)

    def _ov_reply(self, m):
        if m.get("error") not in (None, "success"):
            log("overlay-add FAILED: %s -> basic mode" % m.get("error"))
            self.post(self._basic_mode)

    def _basic_mode(self):
        self.cv_ok = False
        self.stack = []
        self.mpv.cmd("show-text", "Che do co ban: mpv nay khong ve duoc giao dien (xem log)", 5000)

    def ov_off(self, *ids):
        for i in ids:
            if i in self.ov_live:
                self.mpv.overlay_remove(i); self.ov_live.discard(i)

    # ------------------------------------------------ video geometry
    def video_rect(self):
        W, H = self.W, self.H
        vw, vh = self.vw or 576, self.vh or 1024
        if self.cfg["rotate"] in (90, 270):
            vw, vh = vh, vw
        fit, fill = min(W / vw, H / vh), max(W / vw, H / vh)
        sc = fit + (fill - fit) * (self.cfg["zoom"] / 100.0)
        dw, dh = min(W, vw * sc), min(H, vh * sc)
        return (W - dw) / 2, (H - dh) / 2, dw, dh

    # ------------------------------------------------ mpv settings
    def apply_video(self, first=False):
        c, m = self.cfg, self.mpv
        m.set("video-rotate", c["rotate"])
        m.set("panscan", c["zoom"] / 100.0)
        m.set("speed", c["speed"] / 100.0)
        m.set("volume", c["volume"])
        m.set("mute", bool(c["mute"]))
        m.set("loop-file", "no" if c["autoscroll"] else "inf")
        perf = {"quality": ("no", "default", "no"), "balanced": ("vo", "nonref", "yes"),
                "smooth": ("decoder+vo", "all", "yes")}.get("smooth" if self.saver_on else c["perf"], ("vo", "nonref", "yes"))
        m.set("framedrop", perf[0]); m.set("vd-lavc-skiploopfilter", perf[1]); m.set("vd-lavc-fast", perf[2])
        self.apply_eq()

    def apply_eq(self):
        c = self.cfg
        m = self.mpv
        m.cmd("vf", "remove", "@eq")
        if c["brightness"] or c["contrast"] or c["saturation"] or c["gamma"]:
            eq = "eq=brightness=%.3f:contrast=%.3f:saturation=%.3f:gamma=%.3f" % (
                c["brightness"] / 100.0, 1 + c["contrast"] / 50.0, max(0.0, 1 + c["saturation"] / 50.0),
                max(0.1, 1 + c["gamma"] / 50.0))
            m.cmd("vf", "add", "@eq:lavfi=[%s]" % eq, cb=self._eq_reply)

    def _eq_reply(self, m):
        if m.get("error") not in (None, "success"):
            self.post(lambda: self.toast("Máy không hỗ trợ chỉnh màu video"))

    # ------------------------------------------------ battery saver
    def update_saver(self, force=False):
        """pin yeu -> ha chat luong, dung che do muot nhat, tai truoc it video (proxy doc /tmp/tiktok_saver)"""
        now = time.time()
        if not force and now - self.batt_t < 30:
            return
        self.batt_t = now
        pct, st = read_battery()
        self.batt = pct
        mode = self.cfg["saver"]
        charging = st.lower() in ("charging", "full")
        if mode == "on":
            on = True
        elif mode == "auto" and pct is not None and not charging:
            on = pct <= SAVER_PCT or (self.saver_on and pct < SAVER_PCT + 5)
        else:
            on = False
        try:
            if on:
                with open(SAVER_FILE, "w") as f:
                    f.write("2 1")
            elif os.path.exists(SAVER_FILE):
                os.remove(SAVER_FILE)
        except Exception:
            pass
        if on != self.saver_on:
            self.saver_on = on
            log("saver %s (pin=%s status=%s)" % ("ON" if on else "off", pct, st))
            self.apply_video()
            self.hud_dirty = True
            if self.mode == "run":
                self.toast("Tiết kiệm pin: BẬT (pin %s%%)" % pct if on and pct is not None else
                           ("Tiết kiệm pin: BẬT" if on else "Tiết kiệm pin: tắt"), 2.5)
                self.render_progress()

    def on_settings_changed(self, app=None):
        self.cfg.commit()
        api.CACHE_MAX[0] = int(self.cfg["cache_n"] or 40)
        self.update_saver(True)
        self.th = Theme(self.cfg)
        self.apply_video()
        self.hud_dirty = True
        self.redraw_screen()
        self.render_all_hud()

    # ------------------------------------------------ feed control
    def video_url(self, v):
        if v.get("bt_play"):
            return v["bt_play"]
        hd = self.cfg["quality"] == "hd" and not self.saver_on
        base = v.get("hdplay") if (hd and v.get("hdplay")) else v.get("play")
        if not base:
            return None
        return "http://127.0.0.1:%d/p/%s.mp4?u=%s&tiktok_id=%s" % (PORT, v["id"], urllib.parse.quote(base, safe=""), v["id"])

    def write_m3u(self):
        try:
            with open(M3U + ".tmp", "w", encoding="utf-8") as f:
                f.write("#EXTM3U\n")
                for v in self.feed.items:
                    u = self.video_url(v)
                    if u:
                        f.write("#EXTINF:-1,@%s\n%s\n" % (v.get("uid", ""), u))
            os.replace(M3U + ".tmp", M3U)
        except Exception as e:
            log("m3u: %r" % (e,))

    def open_feed(self, feed, announce=True, label=None):
        """load first page of a feed in the background, then start playing it"""
        feed.loading = True
        if announce:
            self.toast(label or ("Đang tải: " + feed.title), 30)

        def done(new):
            feed.loading = False
            if new:
                feed.items += new
                self.feed = feed
                self.close_all()
                self.err_streak = 0
                self.toast_until = 0; self.ov_off(OV_TOAST)
                self.play_index(0)
                note = api.take_notice()
                if note:
                    self.toast(note, 4)
            else:
                self.toast("Không tải được: %s. Thử Menu > Tải lại bằng cách khác" % api.explain(), 5)
                if self.mode == "intro":
                    self.intro_fail = True
        if feed.items:                       # static list (liked / history)
            feed.loading = False
            self.feed = feed
            self.close_all()
            self.play_index(0)
            return
        self.bg(lambda: fetch_more(feed, self.cfg, self.lib), done)

    def feed_more(self):
        f = self.feed
        if not f or f.loading or not f.more:
            return
        f.loading = True

        def done(new):
            f.loading = False
            if new:
                f.items += new; f.fails = 0
                self.write_m3u()
                note = api.take_notice()
                if note:
                    self.toast(note, 3)
                if self.pending_next:
                    self.pending_next = False
                    self.step(1)
            else:
                f.fails += 1
                if f.fails >= 2: f.more = False
                self.pending_next = False
            self.hud_dirty = True
        self.bg(lambda: fetch_more(f, self.cfg, self.lib), done)

    def play_index(self, i):
        f = self.feed
        if not f or not f.items:
            return
        i = max(0, min(len(f.items) - 1, i))
        f.idx = i
        v = f.items[i]
        self.cur = v
        url = self.video_url(v)
        if not url:
            return self.step(1)
        self.retry_done = False
        self.pos, self.dur = 0.0, float(v.get("duration") or 0)
        self.vw = self.vh = 0
        self.eof = False
        self.watch_t0 = time.time(); self.logged_id = None
        log("play %d/%d id=%s url=%s" % (i + 1, len(f.items), v.get("id"), (v.get("play") or "")[:70]))
        widget_status.write(HERE, "TikTok", "Đang xem: video #%d / %d" % (i + 1, len(f.items)), getattr(f, "label", "") or "Dành cho bạn", (i + 1, len(f.items)))
        self.mpv.cmd("loadfile", url, "replace")
        self.mpv.set("pause", False)
        self.paused = False
        self.write_m3u()
        self.hud_dirty = True
        self.show_hud()
        if i >= len(f.items) - 8 or len(f.items) < 12:
            self.feed_more()

    def step(self, d):
        f = self.feed
        if not f:
            return
        n = len(f.items)
        i = f.idx + d
        if i >= n:
            if f.more:
                self.pending_next = True
                self.feed_more()
                self.toast("Đang tải thêm video...", 3)
                return
            self.toast("Hết danh sách - quay lại đầu")
            i = 0
        if i < 0:
            self.toast("Đây là video đầu tiên"); return
        self.play_index(i)

    def on_video_error(self, why):
        self.err_streak += 1
        v = self.cur
        log("video error: %s id=%s" % (why, v and v.get("id")))
        if v and not self.retry_done:
            self.retry_done = True

            def fresh(res):
                if res and res.get("play") and self.cur is v:
                    v.update({k: res[k] for k in ("play", "hdplay") if res.get(k)})
                    self.write_m3u()
                    self.mpv.cmd("loadfile", self.video_url(v), "replace")
                elif self.cur is v:
                    self.skip_bad()
            self.bg(lambda: api.resolve(v), fresh)
            return
        self.skip_bad()

    def skip_bad(self):
        if self.err_streak >= 6:
            self.toast("Không phát được video - kiểm tra WiFi rồi nhấn Select+L2 để tải lại", 5)
            return
        self.toast("Video lỗi, chuyển video khác...", 1.5)
        self.step(1)

    # ------------------------------------------------ feeds from menus
    def feed_trending(self):
        return Feed("trend", "Dành cho bạn", [{"t": "trend", "arg": None, "cur": 0, "more": True}])

    def feed_topics(self):
        tps = [t for t in self.cfg["topics"] if t] or ["thinhhanh"]
        if tps == ["thinhhanh"]:
            return self.feed_trending()
        srcs = []
        for t in tps[:3]:
            srcs.append({"t": "trend", "arg": None, "cur": 0, "more": True} if t == "thinhhanh"
                        else {"t": "search", "arg": t, "cur": 0, "more": True})
        label = ", ".join(next((n for n, k in TOPICS if k == t), t) for t in tps[:3])
        return Feed("topics", label, srcs)

    def feed_search(self, q):
        q = q.strip()
        if q.startswith("@") and len(q) > 1:
            return Feed("user", q, [{"t": "user", "arg": q[1:], "cur": 0, "more": True}])
        if q.startswith("#"):
            q2 = q[1:]
            return Feed("search", "#" + q2, [{"t": "search", "arg": q2, "cur": 0, "more": True}])
        return Feed("search", "Tìm: " + q, [{"t": "search", "arg": q, "cur": 0, "more": True}])

    def feed_user(self, uid, nick=None):
        return Feed("user", "@" + uid, [{"t": "user", "arg": uid, "cur": 0, "more": True}])

    def feed_mine(self):
        nick = btcore.clean_nick(self.cfg["bt_nick"])
        return Feed("btuser", "Video của tôi (@%s)" % nick, [{"t": "btuser", "arg": nick, "cur": 0, "more": True}])

    def open_my_videos(self):
        """v2.0.0: xem VIDEO CUA NICK DANG NHAP ngay trong TikTok Lite (resolver TikTok Brick + phien QR)."""
        if not self.tt_logged():
            return self.toast("Chưa đăng nhập TikTok - vào Tài khoản TikTok để quét QR", 3)
        if not btcore.clean_nick(self.cfg["bt_nick"]):
            return self.open_nick_input(then_open=True)
        self.close_all()
        self.open_feed(self.feed_mine())

    def open_nick_input(self, then_open=False):
        def submit(text):
            n = btcore.clean_nick(text)
            if not n:
                self.toast("Tên kênh chỉ gồm chữ, số, _ và . (phần sau dấu @)", 3); return
            self.cfg["bt_nick"] = n; self.cfg.commit()
            self.close_screen()
            if then_open:
                self.close_all(); self.open_feed(self.feed_mine())
            else:
                self.toast("Đã lưu kênh của bạn: @" + n, 2)
        self.open_screen(NickScreen(submit, self.cfg["bt_nick"]))

    def feed_following(self):
        fol = self.lib.following[:6]
        return Feed("following", "Đang theo dõi",
                    [{"t": "user", "arg": f["uid"], "cur": 0, "more": True} for f in fol])

    def alt_reload(self):
        """doi cach goi tikwm (POST/GET, kieu header, curl) roi tai lai - dung khi tim kiem bi chan"""
        lab = api.cycle_method()
        self.close_all()
        self.reload_current(label="Đang tải lại - cách gọi: " + lab)

    def reload_current(self, label=None):
        f = self.feed
        if not f or f.kind in ("liked", "history"):
            nf = self.feed_topics()
        else:
            nf = Feed(f.kind, f.title, [dict(s, cur=0, more=True) for s in f.srcs])
        self.open_feed(nf, label=label)

    def run_search(self, q):
        h = [x for x in self.cfg["search_history"] if x != q]
        self.cfg["search_history"] = ([q] + h)[:8]
        self.cfg.commit()
        self.open_feed(self.feed_search(q))

    # ------------------------------------------------ screens
    def open_screen(self, s):
        if not self.cv_ok:
            self.toast("Thiếu pygame/Pillow - không mở được menu"); return
        if self.stack and self.stack[-1].backdrop and not s.backdrop:
            pass
        self.stack.append(s)
        if s.pause and not self.paused:
            self.mpv.set("pause", True); self.paused_by_screen = True
        s.on_open(self)
        self.hud_dirty = True
        self.render_hud(); self.render_progress(); self.render_pause()
        self.render_backdrop()
        self.redraw_screen()

    def close_screen(self):
        if not self.stack:
            return
        s = self.stack.pop()
        s.on_close(self)
        if not self.stack:
            self.ov_off(OV_SCREEN, OV_BACK)
            self.backdrop_key = None
            if self.paused_by_screen:
                self.mpv.set("pause", False); self.paused_by_screen = False
            self.render_all_hud()
        else:
            if self.paused_by_screen and not any(x.pause for x in self.stack):
                self.mpv.set("pause", False); self.paused_by_screen = False
            elif any(x.pause for x in self.stack) and not self.paused:
                self.mpv.set("pause", True); self.paused_by_screen = True
            self.render_backdrop(); self.redraw_screen()

    def close_all(self):
        while self.stack:
            self.stack.pop().on_close(self)
        self.ov_off(OV_SCREEN, OV_BACK)
        self.backdrop_key = None
        if self.paused_by_screen:
            self.mpv.set("pause", False); self.paused_by_screen = False
        self.render_all_hud()

    def render_backdrop(self):
        s = self.stack[-1] if self.stack else None
        if not s or not s.backdrop:
            self.ov_off(OV_BACK); self.backdrop_key = None; return
        key = (self.W, self.H, self.th.alpha)
        if key == self.backdrop_key:
            return
        cv = self.new_cv(self.W, self.H)
        cv.clear((0, 0, 0, min(210, 90 + self.th.alpha // 3)))
        self.ov(OV_BACK, 0, 0, cv)
        self.backdrop_key = key

    def redraw_screen(self):
        if not self.stack or not self.cv_ok:
            return
        s = self.stack[-1]
        x, y, w, h = s.rect(self)
        cv = self.new_cv(w, h)
        s.draw(self, cv, w, h)
        self.ov(OV_SCREEN, x, y, cv)

    # ---- menu builders
    def menu_hub(self):
        L = self.lib
        items = [
            Item("Dành cho bạn (Thịnh hành)", act=lambda: self.open_feed(self.feed_topics()), icon="play"),
            Item("Đang theo dõi", sub="%d tác giả" % len(L.following), act=self._open_following, icon="user"),
            Item("Khám phá chủ đề", act=lambda: self.open_screen(self.topics_screen()), icon="star"),
            Item("Tìm kiếm", act=self.open_search, icon="search"),
            Item("Đã thích", sub=str(len(L.liked)), act=self._open_liked, icon="heart"),
            Item("Lịch sử xem", sub=str(len(L.history)), act=self._open_history, icon="arrow"),
            Item("Tác giả đã theo dõi", sub=str(len(L.following)), act=lambda: self.open_screen(self.following_screen()), icon="user"),
            Item("Tải lại nguồn video", act=self._reload, icon="download"),
            Item("Tải lại bằng cách khác", sub=api.method_label(), act=self.alt_reload, icon="download"),
            Item("TikTok Brick của tôi", sub=("@" + btcore.clean_nick(self.cfg["bt_nick"])) if btcore.clean_nick(self.cfg["bt_nick"]) else "nhập tên kênh",
                 act=self.open_my_videos, icon="user") if self.tt_logged() else None,
            Item(self.account_label(), act=self.account_action, icon="user"),
            Item("Cài đặt", act=lambda: self.open_screen(self.settings_root()), icon="gear"),
            Item("Trợ giúp phím", act=lambda: self.open_screen(self.help_screen()), icon="note"),
            Item("Thoát ứng dụng", act=self.quit, icon="pause"),
        ]
        items = [i for i in items if i]
        def tab(title, *names):
            def make():
                got = [i for i in items if i.label.startswith(names)]
                return ListScreen(title, got, footer=[("A", "Chọn"), ("B", "Đóng")])
            return make
        home = ("Dành cho bạn", "Đang theo dõi", "Tải lại")
        explore = ("Khám phá", "Tìm kiếm")
        rest = ("Cài đặt",)
        def me():
            used = home + explore + rest
            return ListScreen("Hồ sơ", [i for i in items if not i.label.startswith(used)], footer=[("A", "Chọn"), ("B", "Đóng")])
        return TabScreen("Menu", [("Trang chủ", tab("Trang chủ", *home)), ("Khám phá", tab("Khám phá", *explore)),
                                  ("Hồ sơ", me), ("Cài đặt", tab("Cài đặt", *rest))], width=600, height=600)

    def _reload(self): self.close_all(); self.reload_current()

    # ---- tai khoan TikTok (dang nhap bang QR)
    # TikTok Cau2abc (TikTok Brick) đi kèm TikTok Lite (thư mục TikTok_Cau2abc/), dữ liệu + đăng nhập nằm trong data/bricktok (giữ tên cũ để không mất phiên).
    # Nếu thư mục đi kèm thiếu thì dùng bản cài riêng Apps/TikTok_Cau2abc (hoặc Apps/NXT_Retro_BrickTok của bản cũ).
    BRICKTOK_DIR = None
    BRICKTOK_DATA = None
    BTK_DIR = "/mnt/SDCARD/Apps/BTK"          # trình duyệt WebKit + thư viện (357 MB) - cài riêng, quá lớn để đi theo OTA
    EXT_BRICKTOK_DIR = "/mnt/SDCARD/Apps/TikTok_Cau2abc"
    EXT_BRICKTOK_DIR_OLD = "/mnt/SDCARD/Apps/NXT_Retro_BrickTok"   # bản cài riêng cũ

    def _here(self):
        import os
        return os.path.dirname(os.path.abspath(auth.__file__))

    def bt_dir(self):
        import os
        if self.BRICKTOK_DIR:
            return self.BRICKTOK_DIR
        bundled = os.path.join(self._here(), "TikTok_Cau2abc")
        if os.path.isfile(os.path.join(bundled, "launch.sh")):
            return bundled
        if not os.path.isfile(os.path.join(self.EXT_BRICKTOK_DIR, "launch.sh")) \
                and os.path.isfile(os.path.join(self.EXT_BRICKTOK_DIR_OLD, "launch.sh")):
            return self.EXT_BRICKTOK_DIR_OLD
        return self.EXT_BRICKTOK_DIR

    def bt_data(self):
        import os
        if self.BRICKTOK_DATA:
            return self.BRICKTOK_DATA
        d = self.bt_dir()
        if d.startswith(self._here() + os.sep):
            return os.path.join(self._here(), "data", "bricktok")
        return os.path.join(d, "userdata")

    def bricktok_ready(self):
        import os
        return (os.path.isfile(os.path.join(self.bt_dir(), "launch.sh"))
                and os.path.isfile(os.path.join(self.BTK_DIR, "bin", "bricktok-web")))

    def tt_logged(self):
        """Đã đăng nhập TikTok qua TikTok Brick (có phiên ở native-core/session.json)"""
        import os
        try:
            return os.path.getsize(os.path.join(self.bt_data(), "native-core", "session.json")) > 2
        except OSError:
            return False

    def account_label(self):
        if self.tt_logged():
            return "TikTok của tôi (đã đăng nhập)"
        if auth.QR_LOGIN_ENABLED and not self.bricktok_ready():
            return "Đăng nhập TikTok (quét QR)"
        return "Đăng nhập TikTok" if self.bricktok_ready() else "Đăng nhập TikTok: thiếu TikTok Brick"

    def account_action(self):
        if self.tt_logged():
            btcore.prewarm()                      # v2.0.1: bat san resolver ngay luc mo menu -> bam "Video cua toi" la co ngay
            self.open_screen(self.page_account())
        elif self.bricktok_ready():
            self.start_bricktok("login")   # v2.0.1: dang nhap xong QUAY VE TikTok Lite va mo "Video cua toi" bang giao dien TikTok Lite
        elif auth.QR_LOGIN_ENABLED:
            self.open_qr_login()
        else:
            self.toast("Cài TikTok Brick (Apps/TikTok_Cau2abc) và BTK (Apps/BTK) trước")

    def start_bricktok(self, action, then_open=False):
        btcore.stop()          # resolver chi cho 1 phien: tat ban cua TikTok Lite truoc khi mo BrickTok
        """Chạy bước đăng nhập/đăng xuất của BrickTok rồi QUAY VỀ TikTok Lite.
        BrickTok (launch.sh đã vá) đọc <dữ liệu>/start-action: dòng 1 = login|logout, dòng 2 = return=<thư mục này>."""
        import os
        here = self._here()
        ud = self.bt_data()
        try:
            os.makedirs(ud, exist_ok=True)
            try: os.remove(os.path.join(ud, "login-result"))
            except OSError: pass
            with open(os.path.join(ud, "start-action"), "w", encoding="utf-8") as f:
                if action == "open":
                    f.write("open\n")                       # v1.9.8: vao giao dien BrickTok, giu phien, khong quay ve
                else:
                    f.write("%s\nreturn=%s\n" % (action, here))
                    if then_open and action == "login":
                        f.write("then=open\n")
            d = os.path.join(here, "data"); os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, "next_app"), "w", encoding="utf-8") as f:
                f.write(self.bt_dir() + "\n")          # launch.sh của TikTok Lite mở BrickTok khi app này thoát
        except OSError:
            self.toast("Không ghi được dữ liệu TikTok Brick"); return
        self.toast({"login": "Đang mở trang đăng nhập TikTok, chờ mã QR...",
                    "open": "Đang mở TikTok của bạn..."}.get(action, "Đang đăng xuất TikTok..."), 2)
        self.quit()

    def check_login_result(self):
        """Lần mở lại sau khi TikTok Brick chạy xong: báo kết quả một lần"""
        import os
        f = os.path.join(self.bt_data(), "login-result")
        try:
            r = open(f, encoding="utf-8").read().strip()
            os.remove(f)
        except OSError:
            return
        if r == "ok":
            self.toast("TikTok: thao tác thành công" + (" - đã đăng nhập" if self.tt_logged() else ""), 4)
            if self.tt_logged():
                # v2.0.1: dang nhap xong thi mo ngay "TikTok Brick cua toi" bang giao dien TikTok Lite (khong nhay sang giao dien goc)
                self.open_my_videos()
        elif r == "fail":
            kept = os.path.join(self.bt_data(), "session-restored")
            if os.path.exists(kept):
                try: os.remove(kept)
                except OSError: pass
                self.toast("Đăng nhập mới không được - ĐÃ GIỮ phiên cũ. Chọn 'Mở TikTok của tôi' để xem tài khoản", 7)
            else:
                self.toast("TikTok: chưa đăng nhập được - xem data/bricktok/tiktok.log", 5)
        elif r.startswith("fail:"):
            # v1.9.3: BrickTok thoát giữa chừng (mã sau dấu :) - TikTok Lite được mở lại thay vì văng về One All
            self.toast("TikTok Brick bị lỗi (mã %s) - chi tiết: bricktok_debug.log trên thẻ nhớ" % r[5:].strip(), 6)

    def open_qr_login(self):
        self.open_screen(QrLoginScreen(on_done=self._login_done))

    def _login_done(self):
        self.hud_dirty = True
        self.render_hud()

    def page_account(self):
        # v1.9.8: muc dau = MO TIKTOK CUA TOI (giao dien TikTok Brick dung phien da dang nhap: video cua toi, dang theo doi, ban be).
        # Dang nhap lai / dang xuat deu xoa phien hien tai nen phai xac nhan.
        items = [Item("TikTok Brick của tôi (video của tôi)", act=self.open_my_videos, icon="play"),
                 Item("Đổi tên kênh của tôi (@%s)" % (btcore.clean_nick(self.cfg["bt_nick"]) or "chưa nhập"),
                      act=self.open_nick_input, icon="user"),
                 Item("Giao diện gốc TikTok Brick (bạn bè, theo dõi, yêu thích; mở chậm hơn)", act=lambda: self.start_bricktok("open"), icon="user"),
                 Item("Đăng nhập lại bằng QR...", act=lambda: self.open_screen(self.page_confirm_account("login")), icon="user"),
                 Item("Đăng xuất...", act=lambda: self.open_screen(self.page_confirm_account("logout")), icon="pause")]
        return ListScreen("Tài khoản TikTok", items, dock="right", pause=False, backdrop=False, width=470,
                          footer=[("A", "Chọn"), ("B", "Quay lại")])

    def page_confirm_account(self, action):
        what = "Xóa phiên hiện tại và quét QR lại?" if action == "login" else "Đăng xuất TikTok (xóa phiên trên máy)?"
        yes = (lambda: self.start_bricktok("login")) if action == "login" else (lambda: self.start_bricktok("logout"))
        items = [Item(what, kind="info"),
                 Item("Không, giữ nguyên", act=self.close_screen, icon="user"),
                 Item("Có", act=yes, icon="pause")]
        return ListScreen("Xác nhận", items, dock="right", pause=False, backdrop=False, width=470,
                          footer=[("A", "Chọn"), ("B", "Quay lại")])

    def _open_following(self):
        if not self.lib.following:
            self.toast("Chưa theo dõi ai - nhấn R1 trên video để theo dõi"); return
        self.open_feed(self.feed_following())

    def _open_liked(self):
        if not self.lib.liked:
            self.toast("Chưa có video nào được thích (nhấn X)"); return
        self.open_feed(Feed("liked", "Đã thích", items=[dict(v) for v in self.lib.liked]))

    def _open_history(self):
        if not self.lib.history:
            self.toast("Lịch sử trống"); return
        self.open_feed(Feed("history", "Lịch sử xem", items=[dict(v) for v in self.lib.history]))

    def topics_screen(self):
        items = [Item(n, act=(lambda kw=k: self.open_feed(self.feed_search(kw) if kw != "thinhhanh" else self.feed_trending())))
                 for n, k in TOPICS]
        return ListScreen("Khám phá chủ đề", items, footer=[("A", "Xem"), ("B", "Quay lại")])

    def following_screen(self):
        fol = self.lib.following
        if not fol:
            return ListScreen("Tác giả đã theo dõi", [Item("Chưa theo dõi ai", kind="info"),
                                                       Item("Nhấn R1 trên video rồi chọn Theo dõi", kind="info")])
        items = [Item("@" + f["uid"], sub=f.get("nick") or "", icon="user",
                      act=(lambda u=f["uid"]: self.open_feed(self.feed_user(u)))) for f in fol]
        return ListScreen("Tác giả đã theo dõi", items, footer=[("A", "Xem video"), ("B", "Quay lại")])

    def suggest_terms(self, n_tags=4, n_auth=2):
        """goi y tu khoa tu video da thich (nang gap 3) va lich su xem: hashtag + tac gia hay xem nhat"""
        tags, auth, disp = {}, {}, {}
        for lst, w in ((self.lib.liked, 3), (self.lib.history, 1)):
            for v in lst[:80]:
                for t in (v.get("title") or "").split():
                    if t.startswith("#") and 1 < len(t) <= 30:
                        k = t.lower(); tags[k] = tags.get(k, 0) + w; disp.setdefault(k, t)
                u = v.get("uid")
                if u:
                    auth["@" + u] = auth.get("@" + u, 0) + w
        top = lambda d, n: [k for k, c in sorted(d.items(), key=lambda kv: (-kv[1], kv[0])) if c >= 2][:n]
        return [disp[k] for k in top(tags, n_tags)], top(auth, n_auth)

    def open_search(self):
        chips, seen = [], set()

        def add(label, q):
            if q and q.lower() not in seen:
                seen.add(q.lower()); chips.append((label, q))
        v = self.cur
        if v:
            if v.get("uid"): add("@" + v["uid"], "@" + v["uid"])
            for w in (v.get("title") or "").split():
                if w.startswith("#") and len(w) > 1:
                    add(w, w)
                    if len(chips) >= 5: break
        try:
            tg, au = self.suggest_terms()
        except Exception as e:
            log("suggest: %r" % (e,)); tg, au = [], []
        for t in tg: add(t, t)
        for a in au: add(a, a)
        for h in self.cfg["search_history"][:4]: add(h, h)
        for n, k in TOPICS[:8]: add(n, k)
        self.open_screen(SearchScreen(chips, self.run_search))

    def open_comments(self):
        v = self.cur
        if not v:
            return

        def loader(scr, cursor):
            def done(r):
                if cursor == 0:                       # my own comments (stored on this device) go on top
                    mine = self.lib.comments_for(v["id"])
                    if mine:
                        items, nxt, more = r if r else ([], 0, False)
                        r = (mine + items, nxt, more)
                scr.got(self, r, append=cursor != 0)
            self.bg(lambda: api.comments(v, cursor), done)

        def write(scr):
            def submit(text):
                text = text.strip()
                if not text:
                    return
                self.close_screen()                   # close the keyboard, back to the comment list
                c = self.lib.add_comment(v, text)
                scr.add_local(self, c)
                self.toast("Đã đăng bình luận (lưu trên máy)", 2.5)
            self.open_screen(ComposeScreen(submit))

        def delete(c):
            self.lib.del_comment(v["id"], c)
            self.toast("Đã xóa bình luận của bạn", 1.8)
        self.open_screen(CommentsScreen(v, loader, write, delete))

    def open_creator(self):
        v = self.cur
        if not v:
            return
        info = {"d": None}

        def header(app, cv, x, y, w):
            th, px, fs = app.th, app.px, app.fs
            r = px(30)
            cv.circle(x + r, y + r, r, th.A)
            cv.circle(x + r, y + r, r - px(3), th.PS)
            cv.text(x + r, y + r - fs(15), (v.get("uid") or "?")[:1].upper(), fs(30), th.A, bold=True, anchor="c")
            tx = x + 2 * r + px(14)
            cv.text(tx, y + px(2), cv.fit("@" + (v.get("uid") or ""), fs(22), w - 2 * r - px(20)), fs(22), th.FG, bold=True)
            cv.text(tx, y + px(32), cv.fit(v.get("nick") or "", fs(16), w - 2 * r - px(20)), fs(16), th.SUB)
            d = info["d"]
            if d:
                s = "%s theo dõi  -  %s thích  -  %s video" % (gfx.fmt_num(d["followers"]), gfx.fmt_num(d["likes"]), gfx.fmt_num(d["videos"]))
            else:
                s = "Đang tải thông tin..."
            cv.text(x, y + px(74), cv.fit(s, fs(16), w), fs(16), th.SUB)
            if d and d.get("bio"):
                for i, ln in enumerate(cv.wrap(d["bio"], fs(15), w, 2)):
                    cv.text(x, y + px(98) + i * fs(15) * 1.2, ln, fs(15), th.SUB)
        items = [
            Item("Theo dõi", icon="plus", act=self.toggle_follow, get=None),
            Item("Xem video của tác giả", icon="user", act=lambda: self.open_feed(self.feed_user(v.get("uid", "")))),
            Item("Thích / Bỏ thích", icon="heart", act=lambda: (self.toggle_like(), self._refresh_creator())),
            Item("Tải video về máy", icon="download", act=self.download_current),
            Item("Chia sẻ liên kết", icon="share", act=self.share_current),
            Item("Bình luận", icon="comment", act=lambda: (self.close_screen(), self.open_comments())),
        ]
        scr = ListScreen("Tác giả", items, dock="right", pause=False, backdrop=False, width=470,
                         header=header, header_h=px_h(self, 126), footer=[("A", "Chọn"), ("B", "Đóng")])
        self._creator_scr, self._creator_items = scr, items
        self._refresh_creator()
        self.open_screen(scr)
        uid = v.get("uid")

        def got(d):
            info["d"] = d; self.redraw_screen()
        if uid:
            self.bg(lambda: api.user_info(uid), got)

    def _refresh_creator(self):
        if getattr(self, "_creator_items", None):
            v = self.cur or {}
            self._creator_items[0].label = "Bỏ theo dõi" if self.lib.is_following(v.get("uid")) else "Theo dõi"
            self._creator_items[0].icon = "check" if self.lib.is_following(v.get("uid")) else "plus"
            self.redraw_screen()

    def help_screen(self):
        L = [("Cần trái/phải", "Tua 5 giây"), ("Cần lên/xuống, L2/R2", "Video trước / sau"),
             ("A", "Tạm dừng / phát"), ("X", "Thích video (tim)"), ("L1", "Bình luận"), ("L1 rồi X", "Viết bình luận"),
             ("R1", "Tác giả: theo dõi, tải, chia sẻ"), ("Y", "Menu chính"), ("Start", "Tìm kiếm tiếng Việt (Telex)"),
             ("Select", "Chọn các thanh (tab đầu, nút phải, tab đáy)"), ("Trong chế độ chọn thanh", "Cần = di chuyển, A = chọn, B / Select = về video"),
             ("Y > Trợ giúp phím", "Mở bảng này"), ("Select + L2", "Tải lại video mới"),
             ("Select + X", "Theo dõi / bỏ theo dõi nhanh"), ("Select + A", "Bật / tắt tiếng"),
             ("Cần phải lên/xuống", "Âm lượng"), ("Cần phải trái/phải", "Tua video"),
             ("Menu hoặc B (2 lần)", "Thoát ứng dụng")]
        items = [Item("%s :  %s" % (a, b), kind="info") for a, b in L]
        return ListScreen("Trợ giúp phím", items, footer=[("B", "Đóng")], height=650)

    # ---- settings pages
    def _cfg_item(self, label, key, kind, **kw):
        return Item(label, kind=kind, get=lambda: self.cfg[key], set=lambda v: self.cfg.__setitem__(key, v), **kw)

    def settings_root(self):
        def other():
            items = [Item(self.account_label(), icon="user", act=self.account_action),
                     Item("Giới thiệu", icon="user", act=lambda: self.open_screen(self.page_about()))]
            return ListScreen("Tài khoản", items, footer=[("A", "Mở"), ("B", "Quay lại")])
        return TabScreen("Cài đặt", [("Hình ảnh", self.page_image), ("Phát", self.page_video), ("Giao diện", self.page_theme),
                                     ("Nguồn", self.page_source), ("Dữ liệu", self.page_data), ("Tài khoản", other)],
                         dock="right", pause=False, backdrop=False, width=660)

    def _page(self, title, items):
        return ListScreen(title, items, dock="right", pause=False, backdrop=False, width=540,
                          on_change=self.on_settings_changed,
                          footer=[("<>", "Đổi"), ("A", "Đặt lại"), ("B", "Lưu")])

    def _video_items(self):
        c = self._cfg_item
        sgn = lambda v: "%+d" % v if v else "0"
        items = [
            Item("Hình ảnh", kind="header"),
            c("Xoay màn hình", "rotate", "choice", opts=[(0, "0°"), (90, "90°"), (180, "180°"), (270, "270°")]),
            c("Khung hình", "zoom", "choice", opts=[(0, "Vừa khung"), (50, "Phóng 50%"), (100, "Lấp đầy")]),
            c("Độ sáng", "brightness", "slider", lo=-50, hi=50, step=5, fmt=sgn, default=0),
            c("Tương phản", "contrast", "slider", lo=-50, hi=50, step=5, fmt=sgn, default=0),
            c("Độ bão hòa", "saturation", "slider", lo=-50, hi=50, step=5, fmt=sgn, default=0),
            c("Gamma", "gamma", "slider", lo=-50, hi=50, step=5, fmt=sgn, default=0),
            Item("Đặt lại màu video", act=self._reset_eq),
            Item("Phát", kind="header"),
            c("Tốc độ phát", "speed", "choice", opts=[(50, "0.5x"), (75, "0.75x"), (100, "1x"), (125, "1.25x"), (150, "1.5x"), (200, "2x")]),
            c("Chất lượng video", "quality", "choice", opts=[("sd", "Thường"), ("hd", "HD (nặng)")]),
            c("Hiệu năng", "perf", "choice", opts=[("quality", "Đẹp nhất"), ("balanced", "Cân bằng"), ("smooth", "Mượt nhất")]),
            c("Tự chuyển video khi hết", "autoscroll", "toggle"),
            c("Tiết kiệm pin", "saver", "choice", opts=[("off", "Tắt"), ("auto", "Tự động ≤30%"), ("on", "Luôn bật")]),
            c("Chuyển nhanh sau", "autoscroll_secs", "choice", opts=[(0, "Hết video"), (4, "4 giây"), (6, "6 giây"), (10, "10 giây"), (15, "15 giây")]),
            Item("Âm thanh", kind="header"),
            c("Âm lượng", "volume", "slider", lo=0, hi=130, step=5, fmt=lambda v: "%d%%" % v, default=80),
            c("Tắt tiếng", "mute", "toggle"),
        ]
        k = next(i for i, it in enumerate(items) if it.label == "Phát")
        return items[:k], items[k:]

    def page_image(self):
        return self._page("Hình ảnh", self._video_items()[0])

    def page_video(self):          # tab "Phát": phát + âm thanh
        return self._page("Phát & âm thanh", self._video_items()[1])

    def _reset_eq(self):
        for k in ("brightness", "contrast", "saturation", "gamma"):
            self.cfg[k] = 0
        self.on_settings_changed()
        self.toast("Đã đặt lại màu video")

    def page_theme(self):
        c = self._cfg_item
        items = [
            Item("Màu sắc", kind="header"),
            c("Màu chủ đề", "accent", "choice", opts=[(k, v[0]) for k, v in ACCENTS.items()]),
            c("Chế độ nền", "mode", "choice", opts=[(k, v[0]) for k, v in MODES.items()]),
            c("Độ đậm của bảng", "panel_alpha", "slider", lo=40, hi=100, step=10, fmt=lambda v: "%d%%" % v, default=80),
            c("Cỡ chữ (toàn app)", "font_scale", "slider", lo=80, hi=200, step=10, fmt=lambda v: "%d%%" % v, default=140),
            Item("Màn hình phát", kind="header"),
            c("Kiểu hiển thị", "hud", "choice", opts=[("tiktok", "Kiểu TikTok"), ("side", "Hai bên video"), ("over", "Đè lên video"), ("off", "Ẩn hết")]),
            c("Tự ẩn thông tin", "hud_hide", "choice", opts=[(0, "Luôn hiện"), (3, "Sau 3 giây"), (6, "Sau 6 giây")]),
            c("Thanh tiến trình", "show_progress", "toggle"),
            c("Hiện số lượt thích/bình luận", "show_stats", "toggle"),
            Item("Khởi động", kind="header"),
            c("Màn hình mở đầu 5 giây", "intro", "toggle"),
        ]
        return self._page("Giao diện", items)

    def page_source(self):
        c = self._cfg_item

        def topics_toggle(kw):
            def get(): return kw in self.cfg["topics"]

            def set_(on):
                t = [x for x in self.cfg["topics"] if x != kw]
                if on: t.append(kw)
                self.cfg["topics"] = t or ["thinhhanh"]
            return get, set_
        items = [
            Item("Bộ lọc", kind="header"),
            c("Khu vực", "region", "choice", opts=[("vietnam", "Việt Nam"), ("all", "Toàn cầu")]),
            c("Xáo trộn video", "shuffle", "toggle"),
            c("Bỏ qua video đã xem", "skip_watched", "toggle"),
            Item("Chủ đề cho \"Dành cho bạn\"", kind="header"),
        ]
        for n, k in TOPICS:
            g, s = topics_toggle(k)
            items.append(Item(n, kind="toggle", get=g, set=s))
        items.append(Item("Khi bị chặn (lỗi 403)", kind="header"))
        items.append(Item("Tải lại bằng cách khác", sub=api.method_label(), act=self.alt_reload, icon="download"))
        items.append(Item("Địa chỉ nguồn dự phòng", sub=(self.cfg["mirror"].replace("https://", "")[:24] or "chưa đặt"),
                          act=self.open_mirror_input, icon="search"))
        if self.cfg["mirror"]:
            items.append(Item("Xóa địa chỉ dự phòng", act=self.clear_mirror, icon="pause"))
        items.append(Item("Áp dụng và tải lại", act=self._reload, icon="download"))
        return self._page("Nguồn video", items)

    def open_mirror_input(self):
        def submit(text):
            t = text.strip().rstrip("/")
            if not t.startswith("http") or len(t) < 12:
                self.toast("Địa chỉ phải bắt đầu bằng http và đầy đủ"); return
            self.close_screen()
            self.cfg["mirror"] = t; self.cfg.commit(); api.load_mirrors([t])
            self.toast("Đã lưu nguồn dự phòng - tự thử khi nguồn chính bị chặn", 3)
        self.open_screen(AddrScreen(submit, self.cfg["mirror"]))

    def clear_mirror(self):
        self.cfg["mirror"] = ""; self.cfg.commit(); api.load_mirrors([])
        self.close_screen()
        self.toast("Đã xóa địa chỉ dự phòng (data/mirror.txt vẫn được dùng nếu có)", 3)

    def page_data(self):
        def clear_hist():
            self.lib.clear_history(); self.toast("Đã xóa lịch sử xem")

        def clear_search():
            self.cfg["search_history"] = []; self.cfg.commit(); self.toast("Đã xóa lịch sử tìm kiếm")

        def clear_cache():
            n = 0
            try:
                for f in os.listdir(CACHE):
                    try: os.remove(os.path.join(CACHE, f)); n += 1
                    except Exception: pass
            except Exception:
                pass
            self.toast("Đã xóa %d tệp bộ nhớ đệm" % n)

        def reset_all():
            for k, v in store.DEFAULTS.items():
                self.cfg[k] = v if not isinstance(v, list) else list(v)
            self.on_settings_changed(); self.toast("Đã khôi phục cài đặt mặc định")
        items = [
            Item("Đã thích", sub="%d video" % len(self.lib.liked), kind="info"),
            Item("Đang theo dõi", sub="%d tác giả" % len(self.lib.following), kind="info"),
            Item("Tải về: " + SAVE_DIR, kind="info"),
            self._cfg_item("Video lưu để xem lại", "cache_n", "choice", opts=[(40, "40 video"), (100, "100 video"), (200, "200 video")]),
            Item("Xóa lịch sử xem", act=clear_hist),
            Item("Xóa lịch sử tìm kiếm", act=clear_search),
            Item("Xóa bộ nhớ đệm video", act=clear_cache),
            Item("Khôi phục cài đặt mặc định", act=reset_all),
        ]
        return ListScreen("Dữ liệu", items, dock="right", pause=False, backdrop=False, width=470,
                          on_change=self.on_settings_changed, footer=[("<>", "Đổi"), ("A", "Chọn"), ("B", "Quay lại")])

    def page_about(self):
        items = [Item(TITLE, kind="info"), Item("Phiên bản " + VERSION, kind="info"),
                 Item("Nguồn video: TikWM (công khai)", kind="info"),
                 Item("Đăng nhập: quét QR bằng app TikTok", kind="info"),
                 Item("Giao diện: " + gfx.BACKEND_NAME + " + font Roboto", kind="info"),
                 Item("Không phải ứng dụng chính thức của TikTok", kind="info")]
        return ListScreen("Giới thiệu", items, dock="right", pause=False, backdrop=False, width=470,
                          footer=[("B", "Quay lại")])

    # ------------------------------------------------ actions
    def toggle_like(self):
        v = self.cur
        if not v:
            return
        on = self.lib.toggle_like(v)
        if on:
            self.anim = {"t0": time.time(), "kind": "heart"}
            self.toast("Đã thích", 1.2)
        else:
            self.toast("Đã bỏ thích", 1.2)
        self.hud_dirty = True; self.render_all_hud()

    def toggle_follow(self):
        v = self.cur
        if not v or not v.get("uid"):
            return
        on = self.lib.toggle_follow(v)
        self.toast(("Đang theo dõi @" if on else "Đã bỏ theo dõi @") + v["uid"], 1.8)
        self.hud_dirty = True; self.render_all_hud(); self._refresh_creator()

    def toggle_pause(self):
        self.paused = not self.paused
        self.mpv.set("pause", self.paused)
        self.render_pause()

    def volume(self, d):
        self.cfg["volume"] = max(0, min(130, self.cfg["volume"] + d))
        self.mpv.set("volume", self.cfg["volume"])
        self.toast("Âm lượng %d%%" % self.cfg["volume"], 1.0)
        self.cfg.commit() if d else None

    def seek(self, d):
        self.mpv.cmd("seek", d, "relative")

    def download_current(self):
        v = self.cur
        if not v:
            return
        self.toast("Đang tải video về máy...", 30)
        base = v.get("hdplay") or v.get("play")

        def work():
            os.makedirs(SAVE_DIR, exist_ok=True)
            name = "%s_%s.mp4" % ((v.get("uid") or "tiktok"), v["id"])
            dest = os.path.join(SAVE_DIR, name)
            if os.path.exists(dest):
                return dest
            cp = os.path.join(CACHE, hashlib.sha1(((v.get("play") or "")).encode()).hexdigest()[:20] + ".mp4")
            tgt = v.get("play") or base
            cp = os.path.join(CACHE, hashlib.sha1(tgt.encode()).hexdigest()[:20] + ".mp4")
            if os.path.exists(cp):
                shutil.copyfile(cp, dest); return dest
            return api.download(base, dest, referer=api.BASE + "/")

        def done(res):
            self.toast(("Đã lưu: " + res) if res else "Tải thất bại", 4)
        self.bg(work, done)

    def share_current(self):
        v = self.cur
        if not v:
            return
        url = v.get("page_url", "")
        try:
            with open(os.path.join(store.DATA, "links.txt"), "a", encoding="utf-8") as f:
                f.write(url + "\n")
        except Exception:
            pass
        items = [Item("Liên kết video:", kind="info")]
        items += [Item(ln, kind="info") for ln in self.new_cv(10, 10).wrap(url, self.fs(18), self.px(520), 4)] if self.cv_ok else []
        items += [Item("", kind="info"), Item("Đã lưu vào data/links.txt trên thẻ nhớ", kind="info")]
        self.open_screen(ListScreen("Chia sẻ", items, footer=[("B", "Đóng")], height=330, pause=False))

    def quit(self):
        self.running = False
        self.mpv.cmd("quit", 0)

    def confirm_exit(self):
        now = time.time()
        if now < self.exit_arm:
            self.quit()
        else:
            self.exit_arm = now + 2.0
            self.toast("Nhấn B hoặc Menu lần nữa để thoát", 2.0)

    # ------------------------------------------------ input
    def show_hud(self):
        h = self.cfg["hud_hide"]
        self.hud_until = time.time() + h if h else 0
        if getattr(self, "hud_hidden", False):
            self.hud_hidden = False
            self.render_all_hud()

    def on_pad(self, name, st):
        if self.mode != "run":
            return
        if st == "down": self.held.add(name)
        elif st == "up": self.held.discard(name)
        self.show_hud()
        if st == "up":
            if name == "select":
                if not self.combo and not self.stack:
                    if self.cfg["hud"] == "tiktok" and self.cv_ok:
                        self.bar_toggle()          # v7.3: Select = chọn các thanh (tab đầu, cột nút phải, thanh tab đáy)
                    else:
                        self.open_screen(self.help_screen())
                self.combo = False
            return
        rep = st == "rep"
        if self.stack:
            self.stack[-1].key(self, name, rep)
            return
        self.feed_key(name, rep)

    # ------------------------------------------------ v7.3: điều khiển các thanh kiểu TikTok bằng tay cầm
    BAR_TOP, BAR_RAIL, BAR_NAV = 3, 6, 5

    def bar_toggle(self):
        if self.fz:
            return self.bar_exit()
        self.fz = ("rail", 1) if self.cur else ("nav", 0)
        self.hud_hidden = False
        self.toast("Chọn thanh: Cần = di chuyển, A = chọn, B / Select = về video", 3.5)
        self.render_zones("top", "rail", "nav")

    def bar_exit(self):
        if not self.fz:
            return
        self.fz = None
        self.render_zones("top", "rail", "nav")

    def bar_set(self, z, i):
        old = self.fz
        if z == "rail" and not self.cur:
            z, i = "nav", 4
        self.fz = (z, i)
        if old != self.fz:
            self.render_zones(*{old[0] if old else z, z})

    def bar_move(self, d):
        z, i = self.fz
        if z == "top":
            if d == "left": i = max(0, i - 1)
            elif d == "right": i = min(self.BAR_TOP - 1, i + 1)
            elif d == "down": return self.bar_set("rail", 0)
        elif z == "rail":
            if d == "up": return self.bar_set("rail", i - 1) if i > 0 else self.bar_set("top", 2)
            if d == "down": return self.bar_set("rail", i + 1) if i < self.BAR_RAIL - 1 else self.bar_set("nav", 4)
            if d == "left": return self.bar_set("nav", 3)
            return
        else:
            if d == "left": i = max(0, i - 1)
            elif d == "right": i = min(self.BAR_NAV - 1, i + 1)
            elif d == "up":
                return self.bar_set("top", i) if i <= 2 else self.bar_set("rail", self.BAR_RAIL - 1)
        self.bar_set(z, i)

    def bar_act(self):
        z, i = self.fz
        v = self.cur
        if z == "top":
            if i == 0: self._open_following()
            elif i == 1: self.open_feed(self.feed_topics())
            else: self.open_search()
        elif z == "nav":
            if i == 0: self.open_feed(self.feed_topics())
            elif i == 1: self.open_screen(self.topics_screen())
            elif i == 2: self.open_search()
            elif i == 3: self._open_liked()
            else: self.open_screen(self.menu_hub())
        elif v:
            if i == 0:
                if self.lib.is_following(v.get("uid")): self.open_creator()
                else: self.toggle_follow()
            elif i == 1: self.toggle_like()
            elif i == 2: self.open_comments()
            elif i == 3: self.download_current()
            elif i == 4: self.share_current()
            else:
                q = (v.get("music") or "").strip()
                if q: self.run_search(q)
                else: self.toast("Video này dùng âm thanh gốc", 1.6)

    def bar_key(self, n, rep):
        if n in ("left", "right", "up", "down"):
            return self.bar_move(n)
        if rep:
            return
        if n == "a": self.bar_act()
        elif n == "x": self.toggle_like()
        elif n in ("b", "menu"): self.bar_exit()
        elif n == "y": self.open_screen(self.menu_hub())
        elif n == "start": self.open_search()
        elif n == "l1": self.open_comments()
        elif n == "r1": self.open_creator()
        elif n == "r2": self.step(1)
        elif n == "l2": self.step(-1)

    def feed_key(self, n, rep):
        if self.fz and "select" not in self.held and n not in ("rleft", "rright", "rup", "rdown"):
            return self.bar_key(n, rep)
        sel = "select" in self.held
        if sel and not rep:
            if n == "l2": self.combo = True; self._reload(); return
            if n == "x": self.combo = True; self.toggle_follow(); return
            if n == "a": self.combo = True; self.cfg["mute"] = not self.cfg["mute"]; self.on_settings_changed(); self.toast("Tắt tiếng" if self.cfg["mute"] else "Bật tiếng", 1.2); return
        if n in ("left", "rleft"): self.seek(-5)
        elif n in ("right", "rright"): self.seek(5)
        elif n == "rup": self.volume(5)
        elif n == "rdown": self.volume(-5)
        elif rep: return
        elif n in ("down", "r2"): self.step(1)
        elif n in ("up", "l2"): self.step(-1)
        elif n == "a": self.toggle_pause()
        elif n == "x": self.toggle_like()
        elif n == "y": self.open_screen(self.menu_hub())
        elif n == "start": self.open_search()
        elif n == "l1": self.open_comments()
        elif n == "r1": self.open_creator()
        elif n in ("b", "menu"): self.confirm_exit()

    # ------------------------------------------------ mpv events
    def on_mpv(self, ev):
        e = ev.get("event")
        if e == "property-change":
            nm, val = ev.get("name"), ev.get("data")
            if nm == "time-pos" and val is not None: self.pos = float(val)
            elif nm == "duration" and val: self.dur = float(val)
            elif nm == "pause": self.paused = bool(val)
            elif nm == "width": self.vw = int(val or 0); self.hud_dirty = True
            elif nm == "height": self.vh = int(val or 0); self.hud_dirty = True
            elif nm == "eof-reached" and val and self.cfg["autoscroll"] and self.mode == "run" and not self.stack:
                self.step(1)
            elif nm == "paused-for-cache":
                self.buffering = bool(val)
                if val: self.toast("Đang đệm...", 6)
                elif self.toast_txt == "Đang đệm...": self.toast_until = 0; self.ov_off(OV_TOAST)
            elif nm in ("osd-width", "osd-height") and val:
                if nm == "osd-width" and int(val) != self.W:
                    self.W = int(val); self.relayout()
                if nm == "osd-height" and int(val) != self.H:
                    self.H = int(val); self.relayout()
        elif e == "file-loaded":
            log("file-loaded")
            self.err_streak = 0
            self.mpv.set("pause", self.paused_by_screen or self.paused)
            self.hud_dirty = True
        elif e == "end-file":
            if ev.get("reason") == "error":
                self.on_video_error(ev.get("file_error") or "error")
        elif e == "shutdown":
            self.running = False

    def relayout(self):
        self.k = self.H / 768.0
        self.backdrop_key = None
        self.hud_dirty = True

    # ------------------------------------------------ drawing: HUD
    def render_all_hud(self):
        self.hud_dirty = True
        self.render_hud()
        self.render_progress()
        self.render_pause()

    def feed_tag(self):
        f = self.feed
        return (f.title if f else "") if f else ""

    def nav_h(self):
        return 0 if self.cfg["hud"] == "off" or getattr(self, "hud_hidden", False) else self.ux(56)

    def render_nav(self, vx, dw):
        if self.cfg["hud"] == "tiktok":
            return self.render_nav_tt(vx, dw)
        th, nh = self.th, self.nav_h()
        cv = self.new_cv(self.W, nh); cv.clear((0, 0, 0, 255))
        tabs = (("play", "Trang chủ"), ("star", "Khám phá"), ("search", "Tìm (Start)"), ("user", "Hồ sơ (Y)"), ("gear", "Cài đặt (Y)"))
        tw = self.W // len(tabs)
        for n, (icon, name) in enumerate(tabs):
            cx, col = n * tw + tw // 2, th.A if n == 0 else (255, 255, 255, 255)
            cv.icon(icon, cx - self.ux(12), self.ux(6), self.ux(24), col)
            cv.text(cx, self.ux(34), name, self.ux(13), col, anchor="c", bold=(n == 0))
        self.ov(OV_NAV, 0, self.H - nh, cv)
        w, h = min(int(dw), self.ux(340)), self.ux(38)
        cv = self.new_cv(w, h); cv.clear((0, 0, 0, 90))
        title = (self.feed.title if self.feed else "").lower()
        follow = "theo dõi" in title
        for n, (name, on) in enumerate((("Theo dõi", follow), ("Dành cho bạn", not follow and ("bạn" in title or "hành" in title)))):
            cx = w // 4 + n * (w // 2)
            cv.text(cx, self.ux(7), name, self.ux(17), (255, 255, 255, 255 if on else 160), anchor="c", bold=on)
            if on: cv.rect(cx - self.ux(16), h - self.ux(6), self.ux(32), self.ux(3), (255, 255, 255, 255))
        self.ov(OV_TOP, int(vx + (dw - w) / 2), self.px(6), cv)

    def draw_info(self, cv, w, h, compact):
        th, px, v = self.th, self.ux, self.cur
        fs = px
        pad = px(16)
        y = px(16)
        f = self.feed
        if f:
            tag = "%s   %d/%d%s" % (f.title, f.idx + 1, len(f.items), "+" if f.more else "")
            cv.rect(pad, y, min(w - 2 * pad, cv.measure(tag, fs(14), True)[0] + px(22)), px(28), th.A, radius=px(14))
            cv.text(pad + px(11), y + px(5), cv.fit(tag, fs(14), w - 2 * pad - px(22)), fs(14), th.on_acc(), bold=True)
        y += px(46)
        uid = v.get("uid") or ""
        if not compact:
            r = px(26)
            cv.circle(pad + r, y + r, r, th.A)
            cv.circle(pad + r, y + r, r - px(3), th.PS if th.alpha else th.PS)
            cv.text(pad + r, y + r - fs(13), uid[:1].upper() or "?", fs(26), th.A, bold=True, anchor="c")
            tx = pad + 2 * r + px(12)
            cv.text(tx, y + px(2), cv.fit("@" + uid, fs(19), w - tx - pad), fs(19), th.FG, bold=True)
            cv.text(tx, y + px(30), cv.fit(v.get("nick") or "", fs(14), w - tx - pad), fs(14), th.SUB)
            y += px(64)
            fol = self.lib.is_following(uid)
            cw = px(138)
            if fol:
                cv.rect(pad, y, cw, px(30), th.LINE, radius=px(15))
                cv.icon("check", pad + px(10), y + px(5), px(20), th.FG)
                cv.text(pad + px(36), y + px(5), "Đang theo dõi", fs(14), th.FG, bold=True)
            else:
                cv.rect(pad, y, cw, px(30), th.A, radius=px(15))
                cv.icon("plus", pad + px(10), y + px(5), px(20), th.on_acc())
                cv.text(pad + px(36), y + px(5), "Theo dõi", fs(15), th.on_acc(), bold=True)
            y += px(46)
        else:
            cv.text(pad, y - px(6), cv.fit("@" + uid, fs(19), w - 2 * pad), fs(19), th.FG, bold=True)
            y += px(30)
        title = v.get("title") or ""
        words = title.split()
        tags = [x for x in words if x.startswith("#") and len(x) > 1]
        cap = " ".join(x for x in words if not (x.startswith("#") and len(x) > 1)) or ("" if tags else "(không có mô tả)")
        for ln in cv.wrap(cap, fs(17), w - 2 * pad, 3 if compact else 6):
            cv.text(pad, y, ln, fs(17), th.FG); y += int(fs(17) * 1.3)
        for ln in cv.wrap(" ".join(tags), fs(16), w - 2 * pad, 2):
            cv.text(pad, y + px(2), ln, fs(16), th.A, bold=True); y += int(fs(16) * 1.3)
        mus = v.get("music") or ""
        by = h - ((px(14) + fs(15)) if compact else px(158))
        if mus:
            cv.icon("note", pad, by - px(2), px(22), th.A2)
            cv.text(pad + px(30), by, cv.fit(mus, fs(15), w - 2 * pad - px(32)), fs(15), th.SUB)
        if not compact:
            if self.cfg["show_stats"] and v.get("views"):
                cv.text(pad, by + px(28), "%s lượt xem" % gfx.fmt_num(v["views"]), fs(14), th.SUB)
            hy = h - px(92)
            hints(cv, th, pad, hy, px(24), [("A", "Dừng"), ("X", "Thích")])
            hints(cv, th, pad, hy + px(30), px(24), [("L1", "Bình luận"), ("R1", "Tác giả")])
            hints(cv, th, pad, hy + px(60), px(24), [("Y", "Menu"), ("Start", "Tìm")])

    def draw_rail(self, cv, w, h, compact):
        th, px, v = self.th, self.ux, self.cur
        fs = px
        cx = w // 2
        liked = self.lib.is_liked(v["id"])
        stats = self.cfg["show_stats"]
        sz = px(46 if compact else 54)
        gap = px(14 if compact else 18)
        n_extra = 0
        items = []
        items.append(("avatar", None, None))
        items.append(("heart", fmt_n(v.get("likes", 0) + (1 if liked else 0)) if stats else "", "X"))
        items.append(("comment", fmt_n(v.get("comments", 0)) if stats else "", "L1"))
        items.append(("share", "Chia sẻ" if not compact else "", "R1"))
        block = (sz + px(28)) + gap
        total = block * len(items)
        y = max(px(10), (h - total) // 2)
        for kind, label, key in items:
            if kind == "avatar":
                r = px(26 if compact else 30)
                cv.circle(cx, y + r, r, th.A)
                cv.circle(cx, y + r, r - px(3), th.PS)
                cv.text(cx, y + r - fs(13), (v.get("uid") or "?")[:1].upper(), fs(26), th.A, bold=True, anchor="c")
                fol = self.lib.is_following(v.get("uid"))
                cv.circle(cx, y + 2 * r, px(11), th.A if not fol else th.LINE)
                cv.icon("check" if fol else "plus", cx - px(8), y + 2 * r - px(8), px(16), th.on_acc() if not fol else th.FG)
                y += 2 * r + px(16) + gap
                continue
            col = th.A if (kind == "heart" and liked) else th.FG
            cv.icon(kind, cx - sz // 2, y, sz, col)
            if label:
                cv.text(cx, y + sz + px(4), label, fs(15), th.FG, bold=True, anchor="c")
            if key and not compact:
                badge(cv, th, max(px(4), cx - px(62)), y + sz // 2 - px(12), key, px(24))
            y += block

    def render_hud(self):
        if not self.cv_ok or self.mode != "run":
            return
        v = self.cur
        mode = self.cfg["hud"]
        hidden = getattr(self, "hud_hidden", False)
        if not v or mode == "off" or hidden or (self.stack and self.stack[-1].backdrop):
            self.ov_off(OV_LEFT, OV_RIGHT, OV_NAV, OV_TOP, *TT_OVS); return
        vx, vy, dw, dh = self.video_rect()
        lm = int(vx)
        if mode == "tiktok":
            self.ov_off(OV_LEFT, OV_RIGHT)
            self.render_tiktok(vx, vy, dw, dh)
            self.hud_dirty = False
            return
        self.ov_off(*TT_OVS)
        side = mode == "side" and lm >= self.px(190)
        th = self.th
        area = self.H - self.nav_h()        # phần còn lại phía trên thanh tab
        bot = min(int(vy + dh), area)
        if side:
            cv = self.new_cv(lm, area); cv.clear(th.PS); self.draw_info(cv, lm, area, False); self.ov(OV_LEFT, 0, 0, cv)
            cv = self.new_cv(lm, area); cv.clear(th.PS); self.draw_rail(cv, lm, area, False); self.ov(OV_RIGHT, self.W - lm, 0, cv)
        else:
            iw = int(min(dw * 0.9, self.ux(330)))
            ih = min(self.ux(210), int(dh * 0.5))
            cv = self.new_cv(iw, ih); cv.clear((0, 0, 0, 150)); self.draw_info(cv, iw, ih, True)
            self.ov(OV_LEFT, int(vx) + self.px(8), bot - ih - self.px(46), cv)
            rw = self.ux(96); rh = min(self.ux(380), int(dh * 0.8))
            cv = self.new_cv(rw, rh); cv.clear((0, 0, 0, 120)); self.draw_rail(cv, rw, rh, True)
            self.ov(OV_RIGHT, int(vx + dw) - rw - self.px(6), bot - rh - self.px(50), cv)
        self.render_nav(vx, dw)
        self.hud_dirty = False

    # ------------------------------------------------ v2.0.4: giao diện kiểu TikTok
    TT_W = (255, 255, 255, 255)

    def _grad(self, cv, y0, y1, a0, a1):
        n = max(2, min(30, int(y1 - y0) // 3))
        hh = (y1 - y0) / float(n)
        for i in range(n):
            a = int(a0 + (a1 - a0) * (i + 0.5) / n)
            cv.rect(0, int(y0 + i * hh), cv.w, int(hh) + 1, (0, 0, 0, a))

    def _sh_icon(self, cv, name, x, y, size, col):
        o = max(1, size // 22)
        cv.icon(name, x + o, y + o, size, (0, 0, 0, 120))
        cv.icon(name, x, y, size, col)

    def _sh_text(self, cv, x, y, txt, size, col=None, bold=False, anchor="l"):
        o = max(1, size // 14)
        cv.text(x + o, y + o, txt, size, (0, 0, 0, 160), bold=bold, anchor=anchor)
        return cv.text(x, y, txt, size, col or self.TT_W, bold=bold, anchor=anchor)

    def _kb(self, cv, x, y, size, label):
        fsz = int(size * 0.56)
        w = max(size, cv.measure(label, fsz, True)[0] + int(size * 0.5))
        cv.rect(x, y, w, size, (62, 62, 72, 255), radius=size // 3)
        cv.text(x + w // 2, y + int(size * 0.2), label, fsz, self.TT_W, bold=True, anchor="c")
        return w

    # ---- khung sáng quanh nút đang được chọn (chế độ chọn thanh, phím Select)
    def _hl(self, cv, x, y, w, h, r=None):
        r = int(min(w, h) // 3) if r is None else int(r)
        b = max(2, self.px(3))
        cv.rect(x - b, y - b, w + 2 * b, h + 2 * b, self.th.A, radius=r + b)
        cv.rect(x, y, w, h, (24, 24, 30, 245), radius=r)

    def rail_w(self): return self.ux(86, 1.3)

    def rail_out(self, vx, dw):
        """video dọc có bảng đen hai bên đủ rộng: cột nút phải nằm NGOÀI video (không đè lên hình)"""
        return (self.W - (int(vx) + int(dw))) >= self.rail_w() + self.px(10)

    def _tt_geo(self):
        vx, vy, dw, dh = self.video_rect()
        nh = self.nav_h()
        top_h = self.ux(58)
        bot = min(int(vy + dh), self.H - nh) - self.ux(22)   # đáy vùng video, chừa chỗ cho thanh tiến trình + giờ phát
        return int(vx), vy, int(dw), dh, nh, top_h, bot

    def render_zones(self, *zs):
        """vẽ lại riêng từng thanh (top | rail | nav) khi con trỏ chọn thanh di chuyển"""
        if not self.cv_ok or self.mode != "run" or self.cfg["hud"] != "tiktok":
            return
        if getattr(self, "hud_hidden", False) or self.cfg["hud"] == "off" or (self.stack and self.stack[-1].backdrop):
            return
        g = self._tt_geo()
        for z in zs:
            if z == "top": self._tt_top(g)
            elif z == "rail": self._tt_rail(g)
            elif z == "nav": self.render_nav_tt(g[0], g[2])

    def _tt_top(self, g):
        vx, vy, dw, dh, nh, top_h, bot = g
        th = self.th
        cv = self.new_cv(dw, top_h); cv.clear((0, 0, 0, 0))
        self._grad(cv, 0, top_h, 150, 0)
        follow = bool(self.feed and getattr(self.feed, "kind", "") == "following")
        f = self.ux(18); y = self.ux(12)
        names = (("Đang theo dõi", follow), ("Dành cho bạn", not follow))
        gap = self.ux(26)
        room = dw - 2 * self.ux(48)               # chừa chỗ cho nút tìm kiếm bên phải
        while True:
            wid = [cv.measure(n, f, True)[0] for n, _ in names]
            if wid[0] + wid[1] + gap <= room or f <= 11:
                break
            f -= 1; gap = max(10, gap - 1)
        x0 = (dw - (wid[0] + wid[1] + gap)) // 2
        xs = (x0, x0 + wid[0] + gap)
        pad = self.ux(10)
        for i, (x, w_) in enumerate(zip(xs, wid)):          # khung chọn nằm dưới chữ
            if self.fz == ("top", i):
                self._hl(cv, x - pad, y - self.ux(6), w_ + 2 * pad, f + self.ux(22))
        if self.fz == ("top", 2):
            self._hl(cv, dw - self.ux(50), y - self.ux(8), self.ux(40), self.ux(38))
        for (n, on), x, w_ in zip(names, xs, wid):
            self._sh_text(cv, x, y, n, f, (255, 255, 255, 255 if on else 165), bold=on)
            if on:
                cv.rect(x + w_ // 2 - self.ux(15), y + f + self.ux(8), self.ux(30), max(2, self.ux(3)), self.TT_W)
        cv.rect(xs[0] + wid[0] + gap // 2, y + self.ux(3), max(1, self.px(1)), f, (255, 255, 255, 90))
        self._sh_icon(cv, "search", dw - self.ux(40), y - self.ux(2), self.ux(24), self.TT_W)
        st = time.strftime("%H:%M") + (("  %d%%" % self.batt) if self.batt is not None else "")
        stw = cv.measure(st, self.ux(13), True)[0]
        if x0 - self.ux(14) - stw > self.ux(8):      # chỉ hiện giờ/pin trên video nếu còn chỗ (bảng bên trái đã có)
            self._sh_text(cv, self.ux(10), y + self.ux(3), st, self.ux(13), (255, 255, 255, 215), bold=True)
        self.ov(OV_TOP, vx, 0, cv)

    def _tt_rail(self, g):
        vx, vy, dw, dh, nh, top_h, bot = g
        if not self.cur:
            self.ov_off(OV_RAIL); return
        rw = self.rail_w()
        rh = max(self.ux(120), bot - top_h - self.px(14))
        cv = self.new_cv(rw, rh); cv.clear((0, 0, 0, 0))
        self.draw_rail_tt(cv, rw, rh)
        rx = vx + dw + self.px(6) if self.rail_out(vx, dw) else vx + dw - rw - self.px(4)
        self.ov(OV_RAIL, rx, bot - rh - self.px(6), cv)

    def render_tiktok(self, vx, vy, dw, dh):
        v = self.cur
        g = self._tt_geo()
        vx, vy, dw, dh, nh, top_h, bot = g
        self._tt_top(g)                      # tab đầu màn hình: Đang theo dõi | Dành cho bạn + tìm kiếm + giờ/pin
        self.render_nav_tt(vx, dw)
        if not v:
            self.ov_off(OV_CAP, OV_RAIL); return
        self._tt_rail(g)                     # cột nút bên phải (đè lên video)
        rw = 0 if self.rail_out(vx, dw) else self.rail_w()      # cột nút nằm ngoài video thì chú thích dùng hết bề rộng
        # --- chú thích góc dưới trái (đè lên video, có lớp mờ đen)
        tw = dw - rw - self.ux(26)
        lines = self.cap_layout(tw)
        ch = lines["h"] + self.ux(70)
        ch = min(ch, int(dh * 0.6))
        cv = self.new_cv(dw, ch); cv.clear((0, 0, 0, 0))
        self._grad(cv, 0, ch, 0, 205)
        self.draw_cap_tt(cv, lines, ch)
        self.ov(OV_CAP, vx, bot - ch, cv)
        # --- bảng hai bên (khi video dọc hẹp hơn màn hình)
        lm = vx
        if lm >= self.ux(130):
            self.render_panels_tt(lm, vx + dw)
        else:
            self.ov_off(OV_PANL, OV_PANR)

    def cap_layout(self, tw):
        v = self.cur
        c0 = self.new_cv(8, 8)
        S = self.k * min(self.uscale(), 1.3)
        f_user, f_cap, f_mus = int(19 * S), int(16 * S), int(14 * S)
        words = (v.get("title") or "").split()
        tags = [x for x in words if x.startswith("#") and len(x) > 1]
        cap = " ".join(x for x in words if not (x.startswith("#") and len(x) > 1))
        L = {"S": S, "f_user": f_user, "f_cap": f_cap, "f_mus": f_mus, "tw": tw}
        L["cap"] = c0.wrap(cap, f_cap, tw, 2) if cap else []
        L["tags"] = c0.wrap(" ".join(tags), f_cap, tw, 2, True) if tags else []
        if not L["cap"] and not L["tags"]:
            L["cap"] = ["(không có mô tả)"]
        lh = int(f_cap * 1.32)
        L["lh"] = lh
        L["h"] = int(f_user * 1.5) + (len(L["cap"]) + len(L["tags"])) * lh + int(f_mus * 2.1) + int(8 * S)
        return L

    def draw_cap_tt(self, cv, L, ch):
        v = self.cur
        S, pad = L["S"], self.ux(14)
        y = ch - L["h"] - self.px(6)
        uid = v.get("uid") or ""
        self._sh_text(cv, pad, y, cv.fit("@" + uid, L["f_user"], L["tw"], True), L["f_user"], bold=True)
        y += int(L["f_user"] * 1.5)
        for ln in L["cap"]:
            self._sh_text(cv, pad, y, ln, L["f_cap"]); y += L["lh"]
        for ln in L["tags"]:
            self._sh_text(cv, pad, y, ln, L["f_cap"], bold=True); y += L["lh"]
        y += int(8 * S)
        mus = v.get("music") or (("Âm thanh gốc - " + uid) if uid else "")
        isz = int(L["f_mus"] * 1.25)
        self._sh_icon(cv, "note", pad, y, isz, self.TT_W)
        txt = mus
        if self.cfg["show_stats"] and v.get("views"):
            txt += "   -   %s lượt xem" % gfx.fmt_num(v["views"])
        self._sh_text(cv, pad + isz + int(8 * S), y + int(L["f_mus"] * 0.05), cv.fit(txt, L["f_mus"], L["tw"] - isz - int(8 * S)), L["f_mus"])

    def draw_rail_tt(self, cv, w, h):
        th, v = self.th, self.cur
        liked = self.lib.is_liked(v["id"])
        stats = self.cfg["show_stats"]
        u = min(self.uscale(), 1.2)
        mg = max(2, self.px(4))
        room = 3 * mg                              # lề cho khung chọn (viền không bị cắt ở mép dưới)
        for _ in range(8):
            S = self.k * u
            ar, sz, lf, gap = int(24 * S), int(40 * S), max(10, int(13 * S)), int(12 * S)
            blk = sz + lf + int(8 * S) + gap
            dr = int(22 * S)
            total = (2 * ar + int(10 * S) + gap) + 4 * blk + 2 * dr
            if total + room <= h or u <= 0.6:
                break
            u *= 0.9
        cx, y = w // 2, max(mg * 2, h - total - room)
        fol = self.lib.is_following(v.get("uid"))
        # nút 0: avatar + dấu +
        br = int(10 * S)
        if self.fz == ("rail", 0):
            self._hl(cv, cx - ar - mg, y - mg, 2 * ar + 2 * mg, 2 * ar + br + 2 * mg, r=ar)
        cv.circle(cx, y + ar, ar, self.TT_W)
        cv.circle(cx, y + ar, ar - max(2, int(2 * S)), (38, 38, 46, 255))
        f = int(ar * 1.0)
        cv.text(cx, y + ar - int(f * 0.62), (v.get("uid") or "?")[:1].upper(), f, self.TT_W, bold=True, anchor="c")
        cv.circle(cx, y + 2 * ar, br, (235, 235, 240, 255) if fol else th.A)
        cv.icon("check" if fol else "plus", cx - int(br * 0.7), y + 2 * ar - int(br * 0.7), int(br * 1.4),
                (30, 30, 36, 255) if fol else self.TT_W)
        y += 2 * ar + int(10 * S) + gap
        items = (("heart", gfx.fmt_num(v.get("likes", 0) + (1 if liked else 0)) if stats else "", th.A if liked else self.TT_W),
                 ("comment", gfx.fmt_num(v.get("comments", 0)) if stats else "", self.TT_W),
                 ("save", "Lưu", self.TT_W),
                 ("share", gfx.fmt_num(v.get("shares", 0)) if (stats and v.get("shares")) else "Chia sẻ", self.TT_W))
        for n, (name, label, col) in enumerate(items, 1):
            if self.fz == ("rail", n):
                self._hl(cv, mg, y - mg, w - 2 * mg, sz + lf + int(8 * S) + mg)
            self._sh_icon(cv, name, cx - sz // 2, y, sz, col)
            self._sh_text(cv, cx, y + sz + int(3 * S), cv.fit(label, lf, w - 4), lf, bold=True, anchor="c")
            y += blk
        cy = y + dr
        if self.fz == ("rail", 5):                  # nút 5: đĩa nhạc -> tìm video cùng nhạc
            self._hl(cv, cx - dr - mg * 2, cy - dr - mg * 2, 2 * dr + mg * 4, 2 * dr + mg * 4, r=dr + mg)
        cv.circle(cx, cy, dr, (20, 20, 24, 255))
        cv.circle(cx, cy, dr - int(4 * S), (54, 54, 62, 255))
        cv.circle(cx, cy, int(dr * 0.58), th.A2)
        cv.icon("note", cx - int(dr * 0.3), cy - int(dr * 0.3), int(dr * 0.6), (20, 20, 24, 255))
        return total

    def render_panels_tt(self, lm, right_x):
        th = self.th
        W, H = self.W, self.H
        u = min(self.uscale(), 1.2)
        S = self.k * u
        pad = int(18 * S)
        # trái: logo + nguồn đang xem
        cv = self.new_cv(lm, H); cv.clear((0, 0, 0, 255))
        f = int(34 * S)
        for dx, dy, col in ((-2, 2, th.A2), (2, -2, th.A), (0, 0, self.TT_W)):
            cv.text(pad + dx, pad + dy, "TikTok", f, col, bold=True)
        cv.text(pad, pad + int(f * 1.25), "Brick  -  Cau2abc", int(14 * S), (150, 150, 162, 255))
        y = pad + int(f * 1.25) + int(46 * S)
        fd = self.feed
        if fd:
            tag = "%s   %d/%d%s" % (fd.title, fd.idx + 1, len(fd.items), "+" if fd.more else "")
            tf = int(15 * S)
            tw_ = min(lm - 2 * pad, cv.measure(tag, tf, True)[0] + int(24 * S))
            cv.rect(pad, y, tw_, int(32 * S), th.A, radius=int(16 * S))
            cv.text(pad + int(12 * S), y + int(6 * S), cv.fit(tag, tf, tw_ - int(20 * S), True), tf, th.on_acc(), bold=True)
        st = time.strftime("%H:%M") + (("   Pin %d%%" % self.batt) if self.batt is not None else "")
        cv.text(pad, H - pad - int(18 * S), st, int(16 * S), (200, 200, 212, 255), bold=True)
        self.ov(OV_PANL, 0, 0, cv)
        # phải: bảng phím
        if self.rail_out(lm, right_x - lm):          # chừa chỗ cho cột nút phải nằm trong vùng đen
            gap = self.rail_w() + self.px(12)
            right_x = int(right_x) + gap
        pw = W - int(right_x)
        cv = self.new_cv(pw, H); cv.clear((0, 0, 0, 255))
        rows = (("A", "Dừng / phát"), ("X", "Thích"), ("L1", "Bình luận"), ("R1", "Tác giả"),
                ("Y", "Menu"), ("Start", "Tìm kiếm"), ("L2/R2", "Trước / sau"),
                ("D-pad", "Tua 5 giây"), ("Select", "Chọn thanh"))
        if pw < self.ux(260):                       # bảng hẹp (cột nút đã chiếm chỗ): thu nhỏ cho vừa chữ
            S = self.k * 0.98; pad = int(12 * self.k)
        kz, rowh = int(28 * S), int(46 * S)
        y = pad
        for k_, t_ in rows:
            if y + rowh > H - int(40 * S): break
            kw = self._kb(cv, pad, y, kz, k_)
            tx = pad + max(kw, int(50 * S)) + int(8 * S)
            cv.text(tx, y + int(3 * S), cv.fit(t_, int(15 * S), pw - tx - pad // 2), int(15 * S), (214, 214, 224, 255))
            y += rowh
        self.ov(OV_PANR, int(right_x), 0, cv)

    def nav_active(self):
        """tab đáy đang ứng với nguồn video hiện tại (0 Trang chủ, 1 Khám phá, 3 Đã thích, 4 Hồ sơ)"""
        k = getattr(self.feed, "kind", "") if self.feed else ""
        if k == "liked": return 3
        if k == "search": return 1
        if k in ("user", "btuser", "history"): return 4
        return 0

    def render_nav_tt(self, vx, dw):
        th, nh = self.th, self.nav_h()
        if not nh:
            self.ov_off(OV_NAV); return
        vx, dw = int(vx), int(dw)
        cv = self.new_cv(dw, nh); cv.clear((0, 0, 0, 255))
        cv.rect(0, 0, dw, max(1, self.px(1)), (255, 255, 255, 38))
        tabs = (("home", "Trang chủ"), ("star", "Khám phá"), (None, ""), ("heart", "Đã thích"), ("user", "Hồ sơ"))
        tw = dw // len(tabs)
        isz, f = self.ux(24), self.ux(12)
        act = self.nav_active()
        for n, (icon, name) in enumerate(tabs):
            cx = n * tw + tw // 2
            if self.fz == ("nav", n):
                m = max(3, self.px(5))
                self._hl(cv, n * tw + m, m, tw - 2 * m, nh - 2 * m, r=self.ux(10))
            if icon is None:        # nút giữa kiểu TikTok (bóng xanh/đỏ) = Tìm kiếm (Start)
                bw, bh = self.ux(50), self.ux(32)
                x, y = cx - bw // 2, (nh - bh) // 2
                o = max(2, self.ux(4))
                cv.rect(x - o, y, bw, bh, th.A2, radius=self.ux(9))
                cv.rect(x + o, y, bw, bh, th.A, radius=self.ux(9))
                cv.rect(x, y, bw, bh, self.TT_W, radius=self.ux(9))
                cv.icon("search", cx - self.ux(10), y + self.ux(6), self.ux(20), (0, 0, 0, 255))
                continue
            on = n == act
            col = self.TT_W if on else (255, 255, 255, 150)
            cv.icon(icon, cx - isz // 2, self.ux(6), isz, col)
            cv.text(cx, self.ux(6) + isz + self.ux(3), name, f, col, bold=on, anchor="c")
        self.ov(OV_NAV, vx, self.H - nh, cv)

    def render_progress_tt(self, vx, dw):
        w, h = int(dw), self.ux(24)
        cv = self.new_cv(w, h); cv.clear((0, 0, 0, 0))
        dur = self.dur or 0
        frac = max(0.0, min(1.0, (self.pos / dur) if dur > 0 else 0))
        bh = max(3, self.px(4))
        cv.rect(0, h - bh, w, bh, (255, 255, 255, 70))
        cv.rect(0, h - bh, int(w * frac), bh, self.TT_W)
        if self.paused or self.saver_on or self.cfg["speed"] != 100 or self.cfg["mute"]:
            t = "%d:%02d / %d:%02d" % (int(self.pos) // 60, int(self.pos) % 60, int(dur) // 60, int(dur) % 60)
            if self.cfg["speed"] != 100: t += "    %.2gx" % (self.cfg["speed"] / 100.0)
            if self.cfg["mute"]: t += "    Tắt tiếng"
            if self.saver_on: t += "    Tiết kiệm pin"
            self._sh_text(cv, self.px(10), h - bh - self.ux(18), t, self.ux(13), bold=True)
        self.ov(OV_PROG, int(vx), self.H - h - self.nav_h(), cv)

    def render_progress(self):
        if not self.cv_ok or self.mode != "run":
            return
        if not self.cfg["show_progress"] or not self.cur or (self.stack and self.stack[-1].backdrop):
            self.ov_off(OV_PROG); return
        vx, vy, dw, dh = self.video_rect()
        if self.cfg["hud"] == "tiktok":
            return self.render_progress_tt(vx, dw)
        w, h = int(dw), self.ux(30)
        th = self.th
        cv = self.new_cv(w, h)
        cv.clear((0, 0, 0, 140))
        dur = self.dur or 0
        frac = (self.pos / dur) if dur > 0 else 0
        frac = max(0.0, min(1.0, frac))
        bh = self.px(5)
        cv.rect(0, h - bh, w, bh, (255, 255, 255, 70))
        cv.rect(0, h - bh, int(w * frac), bh, th.A)
        t = "%d:%02d / %d:%02d" % (int(self.pos) // 60, int(self.pos) % 60, int(dur) // 60, int(dur) % 60)
        cv.text(self.px(8), self.px(3), t, self.ux(13), (255, 255, 255, 255))
        if self.cfg["speed"] != 100:
            cv.text(w - self.px(8), self.px(3), "%.2gx" % (self.cfg["speed"] / 100.0), self.ux(13), th.A2, anchor="r", bold=True)
        if self.cfg["mute"]:
            cv.icon("mute", w // 2 - self.px(8), self.px(4), self.px(16), (255, 255, 255, 255))
        if self.saver_on:
            cv.text(w // 2 + self.px(24), self.px(3), "Tiết kiệm pin" + ((" %d%%" % self.batt) if self.batt is not None else ""),
                    self.ux(13), th.A2, bold=True)
        self.ov(OV_PROG, int(vx), self.H - h - self.nav_h(), cv)

    def render_toast(self):
        # Toast da chuyen sang OSD cua mpv (xem toast()); ham nay chi go overlay cu neu con sot
        self.ov_off(OV_TOAST)
        return
        if not self.cv_ok:
            return
        txt = self.toast_txt
        if not txt:
            self.ov_off(OV_TOAST); return
        fs = self.fs(19)
        c0 = self.new_cv(8, 8)
        tw = c0.measure(txt, fs, True)[0]
        w = min(self.W - 40, tw + self.px(44)); h = self.px(46)
        cv = self.new_cv(w, h)
        cv.clear((0, 0, 0, 0))
        cv.rect(0, 0, w, h, (0, 0, 0, 215), radius=h // 2)
        cv.text(w // 2, self.px(10), cv.fit(txt, fs, w - self.px(30)), fs, (255, 255, 255, 255), bold=True, anchor="c")
        self.ov(OV_TOAST, (self.W - w) // 2, self.H - self.px(110), cv)

    def render_pause(self):
        if not self.cv_ok:
            return
        if self.paused and not self.stack and self.cur and self.mode == "run":
            s = self.px(120)
            cv = self.new_cv(s, s)
            cv.clear((0, 0, 0, 0))
            cv.circle(s // 2, s // 2, s // 2, (0, 0, 0, 150))
            cv.icon("play", s // 2 - self.px(22), s // 2 - self.px(28), self.px(56), (255, 255, 255, 255))
            vx, vy, dw, dh = self.video_rect()
            self.ov(OV_PAUSE, int(vx + dw / 2 - s / 2), int(vy + dh / 2 - s / 2), cv)
        else:
            self.ov_off(OV_PAUSE)

    def render_anim(self):
        a = self.anim
        if not a:
            return
        t = time.time() - a["t0"]
        if t > 0.7:
            self.anim = None; self.ov_off(OV_ANIM); return
        s = self.px(190)
        cv = self.new_cv(s, s)
        cv.clear((0, 0, 0, 0))
        sc = 0.55 + 0.6 * math.sin(min(1.0, t / 0.35) * math.pi / 2) if t < 0.35 else 1.15 - 0.15 * min(1.0, (t - 0.35) / 0.35)
        sz = int(s * sc * 0.8)
        cv.icon("heart", (s - sz) // 2, (s - sz) // 2, sz, self.th.A)
        vx, vy, dw, dh = self.video_rect()
        self.ov(OV_ANIM, int(vx + dw / 2 - s / 2), int(vy + dh / 2 - s / 2), cv)

    # ------------------------------------------------ intro
    def intro_bg(self):
        W, H, th = self.W, self.H, self.th
        cv = self.new_cv(W, H)
        for y in range(0, H, 4):
            t = y / float(H)
            r = int(6 + 14 * (1 - t)); g = int(6 + 10 * (1 - t)); b = int(12 + 26 * (1 - t))
            cv.rect(0, y, W, 4, (r, g, b, 255))
        self.ov(OV_INTRO_BG, 0, 0, cv)

    def intro_frame(self, t):
        # Logo TikTok gốc: nốt nhạc tách màu + chữ "TikTok" tách màu + thanh sóng + thanh tiến trình.
        # Phụ đề nằm ở OSD của mpv (không vẽ chữ nhỏ trên overlay).
        W, H, th, px, fs = self.W, self.H, self.th, self.px, self.fs
        ch = px(460)
        cv = self.new_cv(W, ch)
        cv.clear((0, 0, 0, 0))
        fade_in = min(1.0, t / 0.8)
        fade_out = 1.0 if t < INTRO_SECS - 0.5 else max(0.0, (INTRO_SECS - t) / 0.5)
        f = fade_in * fade_out

        def col(c, a=255):
            return (int(c[0] * f), int(c[1] * f), int(c[2] * f), 255)
        cx = W // 2
        jit = max(0.0, 1.0 - t / 1.4)
        off = px(3) + int(px(14) * jit)
        isz = px(120)
        iy = px(20)
        import random as _r
        sx = int(_r.uniform(-1, 1) * px(10) * jit)
        cv.icon("note", cx - isz // 2 - off + sx, iy - off, isz, col(th.acc2))
        cv.icon("note", cx - isz // 2 + off + sx, iy + off, isz, col(th.acc))
        cv.icon("note", cx - isz // 2 + sx, iy, isz, col((255, 255, 255)))
        ty = iy + isz + px(10)
        # Chu duoc render san thanh anh PNG (khong ve chu bang font luc chay: tranh khoi dac tren thiet bi)
        tw, th_ = px(294), px(81)
        tx = cx - tw // 2
        tp = os.path.join(HERE, "assets", "title_tiktok.png")
        cv.image_tinted(tp, tx - off + sx, ty - off, tw, th_, col(th.acc2))
        cv.image_tinted(tp, tx + off + sx, ty + off, tw, th_, col(th.acc))
        cv.image_tinted(tp, tx + sx, ty, tw, th_, col((255, 255, 255)))
        sub_w, sub_h = px(449), px(37)
        sub_y = ty + th_ + px(14)
        cv.image_tinted(os.path.join(HERE, "assets", "subtitle.png"), cx - sub_w // 2, sub_y, sub_w, sub_h, col((255, 255, 255)))
        # thanh sóng
        bars = 28
        bw = px(10); gap = px(8)
        bx0 = cx - (bars * (bw + gap)) // 2
        by = ch - px(86)
        for i in range(bars):
            hh = px(8) + int((math.sin(t * 6 + i * 0.7) * 0.5 + 0.5) * px(46) * (0.4 + 0.6 * min(1.0, t / 1.5)))
            cv.rect(bx0 + i * (bw + gap), by - hh, bw, hh, col(th.acc if i % 2 == 0 else th.acc2), radius=px(3))
        # thanh tiến trình
        pw = px(420)
        py = ch - px(40)
        cv.rect(cx - pw // 2, py, pw, px(8), (int(60 * f), int(60 * f), int(72 * f), 255), radius=px(4))
        cv.rect(cx - pw // 2, py, int(pw * min(1.0, t / INTRO_SECS)), px(8), col(th.acc), radius=px(4))
        self.ov(OV_INTRO, 0, (H - ch) // 2, cv)

    # ------------------------------------------------ boot
    def start(self):
        if not self.mpv.connect(20):
            log("cannot connect to mpv"); return 4
        for i, n in enumerate(("time-pos", "duration", "pause", "width", "height", "eof-reached",
                               "paused-for-cache", "osd-width", "osd-height"), 1):
            self.mpv.observe(i, n)
        self.update_saver(True)
        self.apply_video(first=True)
        time.sleep(0.15)
        for ev in self.mpv.read():
            self.on_mpv(ev)
        log("start: screen %dx%d backend=%s" % (self.W, self.H, gfx.BACKEND_NAME))
        # first feed starts loading right away, in the background, while the intro plays
        feed = self.feed_topics()
        # Co video luu gan day (con tuoi): hien ngay, tai feed moi o nen roi bo sung
        cached = api.cached_fresh(self.cfg.get("region", "vietnam")) if feed.kind == "trend" else []
        cached = [v for v in cached if v.get("id")]
        if cached:
            feed.items = cached
            feed.ids = {v["id"] for v in cached}
        self.boot_feed = feed
        if cached:
            self.intro_ready = True          # co video ngay: khong cho mang
            self.feed = feed
            self.write_m3u()
        self.mode = "intro"
        self.intro_t0 = time.time()
        feed.loading = True
        t_boot = time.time()

        def done(new):
            feed.loading = False
            log("boot: lô video đầu sau %.2fs (%d video, %s)" % (time.time() - t_boot, len(new or []), "có" if new else "trống"))
            if new:
                feed.items += new; self.intro_ready = True
                self.feed = feed
                self.write_m3u()           # proxy starts caching video #1.. during the intro
            else:
                self.intro_fail = True
        self.bg(lambda: (api.wait_net(45), fetch_more(feed, self.cfg, self.lib))[1], done)
        if self.cv_ok and self.cfg["intro"]:
            self.intro_bg()
        elif not self.cv_ok:
            self.mpv.cmd("show-text", TITLE, int(INTRO_SECS * 1000))
        return self.loop()

    def intro_tick(self):
        t = time.time() - self.intro_t0
        min_t = INTRO_SECS if self.cfg["intro"] else 0.0
        if self.cv_ok and self.cfg["intro"] and t < INTRO_SECS and time.time() - self.last_frame > 0.09:
            self.last_frame = time.time()
            t1 = time.time()
            self.intro_frame(t)
            self.intro_ms.append(int((time.time() - t1) * 1000))
        if t >= min_t and (self.intro_ready or self.intro_fail or t > 75):
            self.ov_off(OV_INTRO, OV_INTRO_BG)
            log("intro done: frames=%d avg_ms=%d ready=%s fail=%s err=%s" % (len(self.intro_ms), sum(self.intro_ms) // max(1, len(self.intro_ms)), self.intro_ready, self.intro_fail, api.LAST_ERROR[0]))
            self.mode = "run"
            if self.intro_ready:
                self.feed = self.boot_feed
                self.play_index(0)
                note = api.take_notice()
                if note:
                    self.toast(note, 4)
            else:
                self.feed = self.boot_feed
                self.render_all_hud()
                self.fail_screen()

    def fail_screen(self):
        items = [Item("Thử lại", act=lambda: (self.close_all(), self.open_feed(self.feed_topics())), icon="download"),
                 Item("Tải lại bằng cách khác", sub=api.method_label(),
                      act=lambda: (api.cycle_method(), self.close_all(), self.open_feed(self.feed_topics())), icon="download"),
                 Item("Cài đặt", act=lambda: self.open_screen(self.settings_root()), icon="gear"),
                 Item("Thoát", act=self.quit, icon="pause")]
        msg = "Không tải được video: " + api.explain()
        self.open_screen(ListScreen("Mất kết nối", [Item(msg, kind="info")] + items, footer=[("A", "Chọn")], height=430))

    # ------------------------------------------------ main loop
    def tick(self):
        now = time.time()
        if self.mode == "intro":
            self.intro_tick(); return
        if not getattr(self, "_login_checked", False) and self.mode == "run":
            self._login_checked = True
            self.check_login_result()
        if now - self.batt_t >= 30:
            self.update_saver()
        if self.toast_until and now > self.toast_until:
            self.toast_until = 0; self.toast_txt = ""; self.ov_off(OV_TOAST)
        if self.anim:
            self.render_anim()
        if self.stack:
            if self.stack[-1].tick(self): self.redraw_screen()
        elif now - self.last_prog > 0.33 and not self.paused:
            self.last_prog = now
            self.render_progress()
        secs = self.cfg["autoscroll_secs"]
        if (secs and self.cfg["autoscroll"] and self.mode == "run" and not self.stack and not self.paused
                and self.cur and self.pos >= secs and self.auto_id != self.cur["id"]):
            self.auto_id = self.cur["id"]          # skim mode: jump to the next video after `secs` seconds
            self.step(1)
        if self.cur and self.logged_id != self.cur["id"] and now - self.watch_t0 > 3 and self.pos > 0.5:
            self.logged_id = self.cur["id"]; self.lib.add_history(self.cur)
        h = self.cfg["hud_hide"]
        if h and self.hud_until and now > self.hud_until and not self.stack and not self.fz and not getattr(self, "hud_hidden", False):
            self.hud_hidden = True; self.render_hud()
        if self.hud_dirty and self.mode == "run" and not (self.stack and self.stack[-1].backdrop):
            self.render_hud()
            self.render_progress()

    def loop(self):
        while self.running:
            rl = [self.wake_r]
            if self.mpv.alive: rl.append(self.mpv.fileno())
            pf = self.pad.fileno()
            if pf >= 0: rl.append(pf)
            try:
                r, _, _ = select.select(rl, [], [], 0.04)
            except Exception:
                r = []
            if self.wake_r in r:
                try: os.read(self.wake_r, 4096)
                except Exception: pass
            while True:
                try: fn = self.q.get_nowait()
                except queue.Empty: break
                try: fn()
                except Exception as e: log("task error: %r" % (e,))
            for ev in self.mpv.read():
                try: self.on_mpv(ev)
                except Exception as e: log("mpv ev error: %r" % (e,))
            if not self.mpv.alive:
                log("mpv gone"); return 0 if not self.running else 3
            if self.pad.fileno() < 0 or pf in r or True:
                for n, st in self.pad.read() + self.pad.repeats():
                    try: self.on_pad(n, st)
                    except Exception as e:
                        import traceback; log("pad error: %s" % traceback.format_exc())
            try: self.tick()
            except Exception:
                import traceback; log("tick error: %s" % traceback.format_exc())
        return self.exit_code


def fmt_n(n): return gfx.fmt_num(n)
def px_h(app, n): return app.px(n)


def main():
    sock = sys.argv[1] if len(sys.argv) > 1 else "/tmp/tiktok_mpv.sock"
    be = gfx.init_backend()
    log("gfx backend: %s probe_errors=%s" % (gfx.BACKEND_NAME, gfx.PROBE_ERR))
    app = App(sock)
    app.cv_ok = be is not None
    try:
        rc = app.start()
    except KeyboardInterrupt:
        rc = 0
    except Exception:
        import traceback; log("FATAL: " + traceback.format_exc()); rc = 3
    try:
        app.mpv.cmd("quit", 0) if rc == 0 else None
    except Exception:
        pass
    sys.exit(rc)


if __name__ == "__main__":
    main()
