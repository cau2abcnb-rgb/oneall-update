# -*- coding: utf-8 -*-
"""Bo dieu khien phat nhac (khong ve giao dien). Nhan 'mpv' gia de kiem thu duoc tren may tinh.

- Hang doi + lap lai + ngau nhien (next_index thuan, co kiem thu).
- Nhac trong the: phat thang duong dan file.
- Nhac YouTube: ytplay.resolve(vid) -> URL that -> di qua relay (cong 127.0.0.1) de mpv phat dung User-Agent.
- v2.0.6: Radio (src "radio": link luong truc tiep, https di qua relay) va SoundCloud (src "sc": sc_resolver(url) -> link phat qua yt-dlp).
- Ap dung cai dat: am luong, toc do, EQ (bo loc lavfi), hen gio tat.
"""
import time
import os, random, sys, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import music_core as mc


def next_index(n, idx, repeat="all", shuffle=False, rng=None):
    """Chi so bai ke tiep; None = dung. n: so bai trong hang doi, idx: bai hien tai (-1 neu chua phat)."""
    if n <= 0:
        return None
    if repeat == "one" and idx >= 0:
        return idx
    if shuffle and n > 1:
        r = rng or random
        choices = [i for i in range(n) if i != idx]
        return r.choice(choices)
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
    def __init__(self, mpv, settings, relay_port=8810, resolver=None, now=None, ia_resolver=None, sc_resolver=None):
        self.mpv = mpv
        self.s = settings
        self.port = relay_port
        self.resolver = resolver          # ham(vid) -> {"url", "ua"} hoac nem Exception
        self.ia_resolver = ia_resolver    # ham(identifier) -> URL mp3 cua Internet Archive
        self.sc_resolver = sc_resolver    # ham(url bai SoundCloud) -> {"url", "ua"} (yt-dlp)
        self.now = now or (lambda: 0.0)
        self.queue = []
        self.idx = -1
        self.sleep_end = None
        self.stopped = False
        self.skipped = []                 # [(chi so bai, ly do)] cac bai khong phat duoc gan nhat

    # ---------------------------------------------------------- cai dat & hang doi
    def apply_settings(self):
        self.mpv.set("volume", int(self.s["volume"]))
        self.mpv.set("speed", float(self.s["speed"]))
        self.mpv.set("af", mc.eq_af(mc.eq_gains(self.s)))   # chuoi rong = tat bo loc
        kind = mc.viz_kind(self.s) if getattr(self, "viz", True) else ""
        if kind:
            # LED mpv: mpv tu ve pho/song bang bo loc video (khong doc du lieu ve Python, nhay theo am thanh that)
            den = self.s.get("led_density", "vua")
            pal = self.s.get("led_palette", "xanh")
            ok = mc.ensure_viz_mask(den, pal)
            self.mpv.set("lavfi-complex", mc.viz_lavfi(kind, pal, den) if ok else "")
        else:
            self.mpv.set("lavfi-complex", "")

    def set_queue(self, tracks, start=0):
        self.queue = list(tracks)
        self.idx = start if self.queue else -1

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
        if track.get("src") == "radio":
            url = str(track.get("url") or "")
            if not url.lower().startswith(("http://", "https://")):
                raise RuntimeError("dai radio khong co link")
            return relay_url(self.port, url) if url.lower().startswith("https://") else url
        if track.get("src") == "sc":
            if not self.sc_resolver:
                raise RuntimeError("chua co bo giai ma SoundCloud")
            info = self.sc_resolver(track.get("url") or "")
            url = (info or {}).get("url")
            if not url:
                raise RuntimeError("khong co URL phat")
            return relay_url(self.port, url, (info or {}).get("ua")) if url.startswith("https://") else url
        return track["path"]

    def play_index(self, i):
        if not (0 <= i < len(self.queue)):
            return False
        track = self.queue[i]
        src = self._source_for(track)
        self.idx = i
        self.stopped = False
        self.apply_settings()
        self.mpv.cmd("loadfile", src, "replace")
        self.mpv.set("pause", False)
        return True

    def _play_seq(self, step):
        """Phat bai do step() chon; bai nao khong phat duoc (link het han, mat mang) thi bo qua sang bai ke.
        Khong bao gio nem loi ra ngoai (neu nem, vong lap chinh cua dich vu nen se thoat)."""
        n = len(self.queue)
        cur = self.idx
        tried = set()
        for _ in range(3 * n + 3):
            nxt = step(cur)
            if nxt is None:
                break
            if nxt in tried:
                cur = nxt
                continue
            tried.add(nxt)
            try:
                return self.play_index(nxt)
            except Exception as e:
                self.skipped.append((nxt, str(e)))
                cur = nxt
        self.stopped = True
        try:
            self.mpv.set("pause", True)
        except Exception:
            pass
        return False

    def play_next(self):
        return self._play_seq(lambda c: next_index(len(self.queue), c, self.s["repeat"], self.s["shuffle"]))

    def play_prev(self):
        return self._play_seq(lambda c: prev_index(len(self.queue), c))

    def on_eof(self):
        """mpv bao het bai: sang bai ke theo cai dat lap lai."""
        return self.play_next()

    # ---------------------------------------------------------- hen gio tat
    def start_sleep(self, minutes):
        self.sleep_end = mc.sleep_end(self.now(), minutes)

    def tick(self):
        try:                      # tivi đang phát tiếng thì tắt loa máy
            f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "cast", "heard")
            mute = os.path.exists(f) and time.time() - os.path.getmtime(f) < 4
            if mute != getattr(self, "_tvmute", False):
                self.mpv.set("mute", mute)
                self._tvmute = mute
        except Exception:
            pass
        """Goi dinh ky. Tra True neu vua tat theo hen gio."""
        if self.sleep_end and self.now() >= self.sleep_end:
            self.sleep_end = None
            self.mpv.set("pause", True)
            self.stopped = True
            return True
        return False

    def sleep_left(self):
        return mc.sleep_remaining(self.now(), self.sleep_end)
