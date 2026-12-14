# -*- coding: utf-8 -*-
"""Kiem thu bo dieu khien phat nhac (Relax/Music/player.py) bang mpv gia."""
import sys, os, random
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "Relax", "Music"))
sys.path.insert(0, os.path.join(ROOT, "Relax", "GiaiTri"))
import player as P
import music_core as mc
import ytapi

ok = bad = 0
def check(name, cond, info=""):
    global ok, bad
    if cond: ok += 1; print("PASS", name)
    else: bad += 1; print("FAIL", name, info)

class FakeMpv:
    def __init__(self): self.calls = []; self.props = {}
    def cmd(self, *a): self.calls.append(("cmd",) + a)
    def set(self, k, v): self.props[k] = v; self.calls.append(("set", k, v))

# ---- thu tu bai
check("next: danh sach rong -> None", P.next_index(0, -1) is None)
check("next: di tuan tu", P.next_index(3, 0, "off") == 1)
check("next: het danh sach, lap 'off' -> dung", P.next_index(3, 2, "off") is None)
check("next: het danh sach, lap 'all' -> quay ve dau", P.next_index(3, 2, "all") == 0)
check("next: lap 'one' -> giu bai", P.next_index(3, 1, "one") == 1)
check("prev: dau danh sach -> van o 0", P.prev_index(3, 0) == 0)
check("prev: bai 2 -> bai 1", P.prev_index(3, 2) == 1)
rng = random.Random(1)
picks = {P.next_index(4, 1, "all", True, rng) for _ in range(40)}
check("shuffle: khong chon lai bai hien tai", 1 not in picks and picks <= {0, 2, 3}, picks)
check("shuffle: 1 bai -> bai do (khong xao)", P.next_index(1, 0, "all", True) == 0)

# ---- relay URL
u = P.relay_url(8810, "https://rr.googlevideo.com/videoplayback?x=1", "Mozilla/5.0 Test")
check("relay: co port va duoi .mp4 khi co UA", u.startswith("http://127.0.0.1:8810/r/x.mp4?u=") and "&ua=" in u, u)
check("relay: URL duoc ma hoa", "%3A%2F%2F" in u)
check("relay: m3u8 giu duoi", ".m3u8" in P.relay_url(8810, "https://a.b/live.m3u8"))

# ---- phat va ap dung cai dat
mpv = FakeMpv()
s = mc.clean_settings({"volume": 55, "speed": 1.5, "eq": "bass", "repeat": "all"})
tracks = [{"id": "/m/a.mp3", "path": "/m/a.mp3", "title": "A", "src": "sd"},
          {"id": "/m/b.mp3", "path": "/m/b.mp3", "title": "B", "src": "sd"}]
pl = P.Player(mpv, s)
pl.set_queue(tracks)
pl.play_index(0)
check("phat: loadfile bai dau", ("cmd", "loadfile", "/m/a.mp3", "replace") in mpv.calls)
check("phat: am luong ap dung", mpv.props.get("volume") == 55)
check("phat: toc do ap dung", mpv.props.get("speed") == 1.5)
check("phat: EQ bass tao bo loc", mpv.props.get("af", "").startswith("lavfi=[equalizer=f=60"))
pl.play_next()
check("tiep: sang bai 2", pl.idx == 1 and ("cmd", "loadfile", "/m/b.mp3", "replace") in mpv.calls)
pl.play_next()
check("tiep: het hang doi, lap 'all' -> ve bai 1", pl.idx == 0)
s2 = dict(s, eq="phang", repeat="off")
pl2 = P.Player(FakeMpv(), s2); pl2.set_queue(tracks, 1)
check("eof: lap off o bai cuoi -> dung", pl2.on_eof() is False and pl2.stopped is True)
check("eof: dung -> pause", pl2.mpv.props.get("pause") is True)
pl2.mpv.props.clear(); pl2.apply_settings()
check("EQ phang: khong gan bo loc", pl2.mpv.props.get("af") == "")

# ---- YouTube qua bo giai ma + relay
resolved = []
def fake_resolver(vid):
    resolved.append(vid)
    return {"url": "https://rr.googlevideo.com/videoplayback?id=" + vid, "ua": "Mozilla/5.0"}
mpv3 = FakeMpv()
pl3 = P.Player(mpv3, s, relay_port=8810, resolver=fake_resolver)
pl3.set_queue([{"id": "dQw4w9WgXcQ", "title": "YT", "src": "yt"}])
pl3.play_index(0)
loads = [c for c in mpv3.calls if c[0] == "cmd" and c[1] == "loadfile"]
check("YT: giai ma dung video id", resolved == ["dQw4w9WgXcQ"])
check("YT: phat qua relay 127.0.0.1", loads and loads[0][2].startswith("http://127.0.0.1:8810/r/"))
pl4 = P.Player(FakeMpv(), s)
pl4.set_queue([{"id": "x", "title": "YT", "src": "yt"}])
try:
    pl4.play_index(0); check("YT: thieu bo giai ma bi bao loi", False)
except RuntimeError:
    check("YT: thieu bo giai ma bi bao loi", True)

# ---- nguon Internet Archive: URL da co san, phat thang
mpv6 = FakeMpv(); pl6 = P.Player(mpv6, s)
pl6.set_queue([{"id": "ia1", "src": "ia", "url": "https://archive.org/download/ia1/a.mp3", "title": "IA"}])
pl6.play_index(0)
check("IA: phat thang URL archive", ("cmd", "loadfile", "https://archive.org/download/ia1/a.mp3", "replace") in mpv6.calls)
pl7 = P.Player(FakeMpv(), s); pl7.set_queue([{"id": "ia2", "src": "ia", "title": "IA"}])
try:
    pl7.play_index(0); check("IA: thieu URL bi bao loi", False)
except RuntimeError:
    check("IA: thieu URL bi bao loi", True)

# ---- Internet Archive khong co URL: bo giai ma ia duoc goi
ia_calls = []
def fake_ia(ident):
    ia_calls.append(ident)
    return "https://archive.org/download/%s/song.mp3" % ident
mpv7 = FakeMpv(); pl8 = P.Player(mpv7, s, ia_resolver=fake_ia)
pl8.set_queue([{"id": "abc", "src": "ia", "title": "IA"}]); pl8.play_index(0)
check("IA khong URL: goi bo giai ma voi identifier", ia_calls == ["abc"])
check("IA khong URL: phat URL do giai ma tra ve", ("cmd", "loadfile", "https://archive.org/download/abc/song.mp3", "replace") in mpv7.calls)
pl9 = P.Player(FakeMpv(), s, ia_resolver=lambda i: None); pl9.set_queue([{"id": "x", "src": "ia", "title": "IA"}])
try:
    pl9.play_index(0); check("IA: giai ma khong ra file bi bao loi", False)
except RuntimeError:
    check("IA: giai ma khong ra file bi bao loi", True)

# ---- hen gio tat
clock = {"t": 1000.0}
mpv5 = FakeMpv()
pl5 = P.Player(mpv5, s, now=lambda: clock["t"])
pl5.start_sleep(30)
check("hen gio: con 1800 giay", pl5.sleep_left() == 1800)
clock["t"] += 1799
check("hen gio: chua den gio", pl5.tick() is False)
clock["t"] += 2
check("hen gio: den gio -> tat", pl5.tick() is True and mpv5.props.get("pause") is True)
check("hen gio: tat xong khong tat lai", pl5.tick() is False)

# ---- ytapi: sap xep theo ngay
url_def = ytapi.search_url("K", "nhac moi")
url_date = ytapi.search_url("K", "nhac moi", order="date")
check("ytapi: mac dinh khong co order", "order=" not in url_def)
check("ytapi: order=date khi yeu cau", "order=date" in url_date)

import inspect
check("ytapi.search_page nhan tham so order", "order" in inspect.signature(ytapi.search_page).parameters)
check("ytapi.search_page: timeout khong bi nham voi order", inspect.signature(ytapi.search_page).parameters["timeout"].default == ytapi.TIMEOUT)

# ---- Internet Archive: dung chung chung chi di kem (mang co proxy HTTPS tu chen chung chi)
import music_archive as _ia
_ctx = _ia.make_ssl_context()
check("IA: co chung chi di kem (khong con loi CERTIFICATE_VERIFY_FAILED tren may)",
      os.path.isfile(os.path.join(ROOT, "assets", "cacert.pem")) and len(_ctx.get_ca_certs()) > 0,
      len(_ctx.get_ca_certs()))
check("IA: van kiem tra chung chi (khong tat xac thuc)", _ctx.verify_mode == __import__("ssl").CERT_REQUIRED)

print("\n--- music_player_test: %d dat, %d loi" % (ok, bad))
sys.exit(1 if bad else 0)
