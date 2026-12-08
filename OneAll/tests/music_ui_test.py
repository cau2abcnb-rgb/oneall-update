# -*- coding: utf-8 -*-
"""Kiem thu giao dien Nghe nhac (Relax/Music/ui.py) bang mpv gia, khong can man hinh/tay cam that."""
import sys, os, tempfile, queue
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "Relax", "Music"))
sys.path.insert(0, os.path.join(ROOT, "Relax", "GiaiTri"))
import importlib.util
_spec = importlib.util.spec_from_file_location("music_ui", os.path.join(ROOT, "Relax", "Music", "ui.py"))
U = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(U)
import music_core as mc
import gfx

ok = bad = 0
def check(name, cond, info=""):
    global ok, bad
    if cond: ok += 1; print("PASS", name)
    else: bad += 1; print("FAIL", name, info)

class FakeMpv:
    alive = True
    def __init__(self): self.calls = []; self.props = {}
    def cmd(self, *a): self.calls.append(("cmd",) + a)
    def set(self, k, v): self.props[k] = v
    def overlay(self, *a): self.calls.append(("overlay",))
    def observe(self, *a): pass

tmp = tempfile.mkdtemp()
music = os.path.join(tmp, "Music"); os.makedirs(music)
for n in ["Son Tung - Chac ai do.mp3", "Den Vau - Mua.mp3", "Rap Viet - Beat.flac"]:
    open(os.path.join(music, n), "w").close()
U.SETTINGS_PATH = os.path.join(tmp, "settings.json")
U.LISTS_PATH = os.path.join(tmp, "lists.json")
U.LOG = os.path.join(tmp, "music.log")
# quan trong: khong ghi de file widget cua san pham (Relax/Music/data/now.txt)
U.NOW_PATH = os.path.join(tmp, "now.txt"); U.CONTROL_PATH = os.path.join(tmp, "control.txt")
U.DATA = tmp; U.ART_DIR = os.path.join(tmp, "art"); U.LYR_DIR = os.path.join(tmp, "lyrics")
gfx.init_backend(prefer="pil", probe=False)

def fresh_app(clock=None):
    s = mc.clean_settings({"music_root": music, "online_yt": False, "online_archive": False, "volume": 60})
    mc.save_settings(U.SETTINGS_PATH, s)
    mpv = FakeMpv()
    app = U.App(None, mpv=mpv, pad=None, now=(lambda: clock["t"]) if clock else (lambda: 1000.0))
    return app, mpv

def press(app, *names):
    for n in names:
        app.handle(n)

def settle(app, secs=3.0):
    """Cho ket qua tac vu nen (quet thu vien/tai anh) va xu ly no nhu vong lap chinh."""
    import time as _t, queue as _q
    end = _t.time() + secs
    while _t.time() < end:
        try:
            done, res = app.bgq.get(timeout=0.05)
        except _q.Empty:
            continue
        done(res)
        return

app, mpv = fresh_app()
check("home: co 7 muc", len(app.screen().items) == 7)
check("home: tieu de Nghe nhac", app.screen().title == "Nghe nhạc")

# thu vien trong the
press(app, "a")
settle(app)
check("thu vien: mo man hinh danh sach", app.screen().title == "Thư viện trong thẻ")
check("thu vien: co 3 bai tu thu muc Music", len(app.screen().items) == 3, len(app.screen().items))

# phat bai dau tien
press(app, "a")
check("phat: chuyen sang man 'Đang phát'", isinstance(app.screen(), U.NowScreen))
check("phat: loadfile da goi", any(c[0] == "cmd" and c[1] == "loadfile" for c in mpv.calls))
check("phat: co bai hien tai", app.player.current() is not None)

# dieu khien: tam dung, sang bai
press(app, "a")
check("tam dung: pause bat", mpv.props.get("pause") is True and app.paused is True)
press(app, "a")
check("tiep tuc: pause tat", mpv.props.get("pause") is False)
first = app.player.current()["title"]
press(app, "right")
check("bai sau: doi bai", app.player.current()["title"] != first)
press(app, "left")
check("bai truoc: quay lai bai dau", app.player.current()["title"] == first)

# yeu thich bang X
press(app, "x")
check("yeu thich: luu vao lists", len(app.lists["favorites"]) == 1)
check("yeu thich: ghi ra file", os.path.exists(U.LISTS_PATH))

# quay lai va yeu thich o man khac
press(app, "b")
check("quay lai: ve danh sach thu vien", app.screen().title == "Thư viện trong thẻ")
press(app, "b")
press(app, "down", "down", "down")  # chon 'Yeu thich'
check("home: chon Yêu thích", app.screen().current().label == "Yêu thích")
press(app, "a")
check("yeu thich: co 1 bai", len(app.screen().items) == 1)
press(app, "b", "b")

# cai dat: doi che do lap lai, luu ra file
press(app, "down", "down", "down", "down", "down", "down")
check("home: chon Cài đặt", app.screen().current().label == "Cài đặt")
press(app, "a")
check("cai dat: mo man hinh", app.screen().title == "Cài đặt")
before = app.s["repeat"]
labels = [it.label for it in app.screen().items]
for _ in range(labels.index("Lặp lại")):          # tim muc 'Lap lai' theo ten (co the doi thu tu)
    press(app, "down")
press(app, "right")
check("cai dat: doi lap lai", app.s["repeat"] != before, (before, app.s["repeat"]))
check("cai dat: da luu file", mc.load_settings(U.SETTINGS_PATH)["repeat"] == app.s["repeat"])
press(app, "b", "b")

# hen gio tat qua clock gia
clock = {"t": 1000.0}
app2, mpv2 = fresh_app(clock)
app2._sleep(30)
check("hen gio: dat 30 phut", app2.player.sleep_left() == 1800)
clock["t"] += 1801
check("hen gio: den gio thi tat", app2.player.tick() is True and mpv2.props.get("pause") is True)

# tim kiem: go chu, submit -> tim trong the (online tat)
app3, mpv3 = fresh_app()
press(app3, "down")  # "Tim bai hat" la muc thu 2
press(app3, "a")
check("tim: mo ban phim", isinstance(app3.screen(), U.KeyScreen))
for ch in "mua":
    idx = U.KeyScreen.KEYS.index(ch)
    app3.screen().cur = idx
    press(app3, "a")
check("tim: da nhap 'mua'", app3.screen().text == "mua")
app3.screen().cur = U.KeyScreen.KEYS.index("OK")
press(app3, "a")
done, res = app3.bgq.get(timeout=5)
done(res)
check("tim: ket qua co 'Den Vau - Mua'", isinstance(app3.screen(), U.ListScreen)
      and any("Mua" in it.label for it in app3.screen().items), [i.label for i in app3.screen().items])

# nhap xoa va ten playlist
kb = U.KeyScreen("x", lambda t: None)
kb.text = "abc"; kb.cur = U.KeyScreen.KEYS.index("XÓA"); kb.press()
check("ban phim: XOA bo ky tu cuoi", kb.text == "ab")

# ket thuc bai, lap lai 'all' -> phat tiep
app4, mpv4 = fresh_app()
press(app4, "a"); settle(app4)  # vao thu vien (quet nen), roi phat bai 1
press(app4, "a")
app4.loaded = True
app4.on_mpv({"event": "property-change", "name": "eof-reached", "data": True})
check("het bai: tu sang bai ke tiep", app4.player.idx == 1, app4.player.idx)

# ve man hinh ra anh, khong loi
for label, scr in [("home", None), ("now", "now")]:
    a, m = fresh_app()
    if scr == "now":
        press(a, "a", "a")
    cv = a.render()
    cv.im.save(os.path.join(tmp, "man_%s.png" % label))
    check("ve %s: anh dung kich thuoc" % label, cv.w == a.W and cv.h == a.H)

# tay cam: khong nem loi khi nhan nut la
a5, _ = fresh_app()
try:
    press(a5, "foo", "start", "y", "l1")
    check("nut la: khong nem loi", True)
except Exception as e:
    check("nut la: khong nem loi", False, repr(e))

# ---- tim online (gia lap mang), phat bai Internet Archive, nut giu lap, widget
import json as _json
U.NOW_PATH = os.path.join(tmp, "now.txt"); U.CONTROL_PATH = os.path.join(tmp, "control.txt")
U.DATA = tmp
U.ytapi.read_key = lambda *a, **k: None
U.ytplay.search_page = lambda q, *a, **k: ([{"vid": "dQw4w9WgXcQ", "title": "Mua Online", "channel": "Ca si X"}], None)
ia_json = _json.dumps({"response": {"docs": [{"identifier": "ia-mua", "title": "Mua Archive", "creator": "Nghe si Y"}]}})
U.ia.fetch = lambda url, timeout=12: ia_json
U.App._resolve_ia = lambda self, ident: "https://archive.org/download/%s/mua.mp3" % ident
ap, mp = fresh_app()
ap.s["online_yt"] = True; ap.s["online_archive"] = True
ap.online_search("mua", title="Kết quả: mua")
done, res = ap.bgq.get(timeout=5); done(res)
labels = [i.label for i in ap.screen().items]
check("online: co ket qua tu 3 nguon", "Mua Online" in labels and "Mua Archive" in labels and any("Mua" in x for x in labels), labels)
ia_item = [i for i in ap.screen().items if i.label == "Mua Archive"][0]
ia_item.act()
check("online: phat bai Internet Archive khong bi loi", any(c[0] == "cmd" and c[1] == "loadfile" and "archive.org" in c[2] for c in mp.calls))

# giu nut: 'rep' cung duoc tinh la nhan
ap2, _ = fresh_app()
ap2.dispatch_pad([("down", "down"), ("down", "rep"), ("up", "up")])
check("nut giu: 'rep' di chuyen con tro them 1", ap2.screen().cursor == 2, ap2.screen().cursor)

# widget: trang thai ghi ra file, lenh toggle tu Dashboard
ap3, mp3 = fresh_app()
ap3.write_now()
check("widget: chua phat -> state none", open(U.NOW_PATH, encoding="utf-8").read().splitlines()[2] == "none")
ap3.s["volume"] = 60
press(ap3, "a"); settle(ap3)  # vao thu vien (quet nen), roi phat bai dau
press(ap3, "a")
ap3.write_now()
lines = open(U.NOW_PATH, encoding="utf-8").read().splitlines()
check("widget: ghi ten bai dang phat", lines[0] and lines[2] == "play", lines)
check("widget: now.txt co 5 dong (them vi tri/thoi luong)", len(lines) == 5 and lines[3].isdigit() and lines[4].isdigit(), lines)
open(U.CONTROL_PATH, "w").write("toggle\n")
ap3.poll_control()
check("widget: lenh toggle tam dung", ap3.paused is True and not os.path.exists(U.CONTROL_PATH))
ap3.write_now()
check("widget: trang thai cap nhat sang pause", open(U.NOW_PATH, encoding="utf-8").read().splitlines()[2] == "pause")
open(U.CONTROL_PATH, "w").write("khong_biet\n")
ap3.poll_control()
check("widget: lenh la bi bo qua", ap3.paused is True)

# thoat app: Dashboard khong con hien bai cu
ap3.clear_now()
check("thoat: now.txt ve trang thai none", open(U.NOW_PATH, encoding="utf-8").read().splitlines()[2] == "none")

# EQ: khong con muc 'tu chinh' khong sua duoc
check("cai dat: EQ chi con preset", "custom" not in U.EQ_ORDER)

print("\n--- music_ui_test: %d dat, %d loi" % (ok, bad))
print("anh man hinh:", tmp)
sys.exit(1 if bad else 0)
