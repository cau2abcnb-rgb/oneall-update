# -*- coding: utf-8 -*-
"""Bo dieu khien phat nhac (khong ve giao dien). Nhan 'mpv' gia de kiem thu duoc tren may tinh.

- Hang doi + lap lai + ngau nhien (next_index thuan, co kiem thu).
- Nhac trong the: phat thang duong dan file.
- Nhac YouTube: ytplay.resolve(vid) -> URL that -> di qua relay (cong 127.0.0.1) de mpv phat dung User-Agent.
- Ap dung cai dat: am luong, toc do, EQ (bo loc lavfi), hen gio tat.
"""
import os, random, sys, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import music_core as mc


def next_index(n, idx, repeat="all", shuffle=False, rng=None, played=None):
    """Chi so bai ke tiep; None = dung. n: so bai trong hang doi, idx: bai hien tai (-1 neu chua phat).
    Ngau nhien: played (set) la cac bai da phat. Het bai chua phat thi lap lai neu repeat=all, con khong thi dung."""
    if n <= 0:
        return None
    if repeat == "one" and idx >= 0:
        return idx
    if shuffle and n > 1:
        r = rng or random
        if played is None:
            return r.choice([i for i in range(n) if i != idx])
        rest = [i for i in range(n) if i not in played]
        if not rest:
            if repeat != "all":
                return None
            played.clear()
            rest = [i for i in range(n) if i != idx]
        return r.choice(rest)
    nxt = idx + 1
    if nxt < n:
        return nxt
    return 0 if repeat == "all" else None


def prev_index(n, idx):
    if n <= 0:
        return None
    return max(0, idx - 1) if idx > 0 else 0


def relay_url(port, url, ua=None):
    """URL cho mpv di qua relay (xem GiaiTri/ui.py relay_url). Khong dung cho URL khong phai http."""
    ext = ".m3u8" if ".m3u8" in url.lower() else (os.path.splitext(urllib.parse.urlsplit(url).path)[1] or ".mp4")
    if ua:
        return "http://127.0.0.1:%d/r/x.mp4?u=%s&ua=%s" % (port, urllib.parse.quote(url, safe=""),
                                                          urllib.parse.quote(ua, safe=""))
    return "http://127.0.0.1:%d/r/x%s?u=%s" % (port, ext, urllib.parse.quote(url, safe=""))


class Player:
    def __init__(self, mpv, settings, relay_port=8810, resolver=None, now=None, ia_resolver=None):
        self.mpv = mpv
        self.s = settings
        self.port = relay_port
        self.resolver = resolver          # ham(vid) -> {"url", "ua"} hoac nem Exception
        self.ia_resolver = ia_resolver    # ham(identifier) -> URL mp3 cua Internet Archive
        self.now = now or (lambda: 0.0)
        self.queue = []
        self.idx = -1
        self.played = set()               # bai da phat trong lan xao (de khong lap lai khi tat lap lai)
        self.sleep_end = None
        self.stopped = False

    # ---------------------------------------------------------- cai dat & hang doi
    def apply_settings(self):
        self.mpv.set("volume", int(self.s["volume"]))
        self.mpv.set("speed", float(self.s["speed"]))
        self.mpv.set("af", mc.eq_af(mc.eq_gains(self.s)))   # chuoi rong = tat bo loc
        view = self.s.get("view")
        if view in ("led", "wave"):
            # hieu ung LED: mpv tu ve bang bo loc video (khong doc du lieu ve Python)
            den = self.s.get("led_density", "vua")
            pal = self.s.get("led_palette", "xanh")
            ok = mc.ensure_viz_mask(den, pal)
            self.mpv.set("lavfi-complex", mc.viz_lavfi(view, pal, den) if ok else "")
        else:
            self.mpv.set("lavfi-complex", "")

    def set_queue(self, tracks, start=0):
        self.queue = list(tracks)
        self.idx = start if self.queue else -1
        self.played = set()

    def current(self):
        return self.queue[self.idx] if 0 <= self.idx < len(self.queue) else None

    # ---------------------------------------------------------- phat
    def _source_for(self, track):
        if track.get("src") == "ia":
            if track.get("url"):
                return track["url"]
            if not self.ia_resolver:
                raise RuntimeError("chua co bo giai ma Internet Archive")
            url = self.ia_resolver(track["id"])
            if not url:
                raise RuntimeError("Internet Archive khong co file mp3")
            return url
        if track.get("src") == "yt":
            if not self.resolver:
                raise RuntimeError("chua co bo giai ma YouTube")
            info = self.resolver(track["id"])
            url, ua = info.get("url"), info.get("ua")
            if not url:
                raise RuntimeError("khong co URL phat")
            return relay_url(self.port, url, ua) if url.startswith("http") else url
        return track["path"]

    def play_index(self, i):
        if not (0 <= i < len(self.queue)):
            return False
        track = self.queue[i]
        self.idx = i                      # dat truoc: neu bai nay loi, lan sau chuyen tiep tu day (khong ket lai)
        self.played.add(i)
        src = self._source_for(track)
        self.stopped = False
        self.apply_settings()
        self.mpv.cmd("loadfile", src, "replace")
        self.mpv.set("pause", False)
        return True

    def play_next(self):
        nxt = next_index(len(self.queue), self.idx, self.s["repeat"], self.s["shuffle"], played=self.played)
        if nxt is None:
            self.stopped = True
            self.mpv.set("pause", True)
            return False
        return self.play_index(nxt)

    def play_prev(self):
        p = prev_index(len(self.queue), self.idx)
        return self.play_index(p) if p is not None else False

    def on_eof(self):
        """mpv bao het bai: sang bai ke theo cai dat lap lai."""
        return self.play_next()

    # ---------------------------------------------------------- hen gio tat
    def start_sleep(self, minutes):
        self.sleep_end = mc.sleep_end(self.now(), minutes)

    def tick(self):
        """Goi dinh ky. Tra True neu vua tat theo hen gio."""
        if self.sleep_end and self.now() >= self.sleep_end:
            self.sleep_end = None
            self.mpv.set("pause", True)
            self.stopped = True
            return True
        return False

    def sleep_left(self):
        return mc.sleep_remaining(self.now(), self.sleep_end)
