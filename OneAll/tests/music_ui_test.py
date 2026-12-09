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

app, mpv = fresh_app()
check("home: co 8 muc (them Anh bia bai hat)", len(app.screen().items) == 8)
check("home: tieu de Nghe nhac", app.screen().title == "Nghe nhạc")

# thu vien trong the
press(app, "a")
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
press(app4, "a", "a")  # vao thu vien, phat bai 1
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
press(ap3, "a", "a")  # vao thu vien, phat bai dau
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

# ---- cai dat: moi dong phai doi gia tri hien thi khi bam A / trai / phai (hoi quy loi "nut khong nhan")
def _shown(app):
    it = app.screen().items[app.screen().cursor]
    if it.kind in ("choice", "slider"): return it.value
    if it.kind == "toggle": return it.on
    return None
for n_row, row_name in enumerate(["Lặp lại", "Phát ngẫu nhiên", "Hẹn giờ tắt", "Âm lượng", "Tốc độ phát",
                                  "Cân bằng âm", "YouTube", "Internet Archive"]):
    for act in ["a", "right", "left"]:
        ap_s, _ = fresh_app()
        for _ in range(n_row): ap_s.handle("down")
        ap_s.open_settings()                      # mo man hinh cai dat that
        ap_s.screen().cursor = n_row
        b = _shown(ap_s); ap_s.handle(act); a = _shown(ap_s)
        check("cai dat %s / %s: gia tri hien thi doi" % (row_name, act), a != b, (b, a))

# ---- ban phim tim kiem: bo cuc theo hang, di chuyen dung, go dung
def _key_at(kb):
    return kb.KEYS[kb.cur]
kb = U.KeyScreen("t", lambda t: None)
reach = set()
for start in range(len(kb.KEYS)):
    k2 = U.KeyScreen("t", lambda t: None); k2.cur = start
    seen = {start}
    frontier = [start]
    while frontier:
        cur = frontier.pop()
        for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            k3 = U.KeyScreen("t", lambda t: None); k3.cur = cur; k3.move(dx, dy)
            if k3.cur not in seen:
                seen.add(k3.cur); frontier.append(k3.cur)
    reach |= seen
check("ban phim: moi phim deu toi duoc bang phim huong", reach == set(range(len(kb.KEYS))), len(reach))
check("ban phim: hang chu cai tach hang so (khong tron lan)", all(not (set(row) & set("0123456789") and set(row) & set("abcdefghijklmnopqrstuvwxyz")) for row in kb.ROWS))
check("ban phim: hang dieu khien chua CACH, XOA, OK", kb.ROWS[-1] == [" ", "XÓA", "OK"])
k4 = U.KeyScreen("t", lambda t: None)
k4.cur = 9                                   # 'j' o hang 1, cot 9
k4.move(0, 1)
check("ban phim: xuong hang moi giu cot", k4.rc() == (1, 9))
k4.cur = 0; k4.move(0, 4)                    # tu 'a' xuong hang dieu khien
check("ban phim: xuong hang dieu khien ra o dung cot", _key_at(k4) == " ")
k5 = U.KeyScreen("t", lambda t: None)
for ch in "anh 2":
    k5.cur = U.KeyScreen.KEYS.index(ch if ch != " " else " "); k5.press()
check("ban phim: go 'anh 2' ra dung chuoi", k5.text == "anh 2", repr(k5.text))
k5.cur = U.KeyScreen.KEYS.index("XÓA"); k5.press()
check("ban phim: XOA bo ky tu cuoi", k5.text == "anh ", repr(k5.text))
got = []
k6 = U.KeyScreen("t", lambda t: got.append(t)); k6.text = "mua"
k6.cur = U.KeyScreen.KEYS.index("OK"); r6 = k6.press()
check("ban phim: OK tra ve yeu cau tim", r6 == ("submit", "mua"))

# ---- man hinh dang phat co nen LED va man hinh anh bia
ap_l, _ = fresh_app()
_tracks = mc.scan_library(ap_l.s["music_root"])
ap_l.play_list(_tracks, 0)
ap_l.pos, ap_l.dur = 6.0, 12.0
_cv = ap_l.render()
check("dang phat: ve duoc nen LED va thanh tien trinh (khong loi)", _cv.w == ap_l.W and _cv.h == ap_l.H)
ap_l.paused = True
check("dang phat: ve luc tam dung (khong loi)", ap_l.render().w == ap_l.W)
ap_c, _ = fresh_app()
ap_c.open_covers()
_items = ap_c.screen().items
check("anh bia: moi bai co dong trang thai", len(_items) == len(mc.scan_library(ap_c.s["music_root"])) and all(i.sub for i in _items))
check("anh bia: noi dat anh co trong mo ta", all("covers" in i.sub or "Có ảnh" in i.sub for i in _items), [i.sub for i in _items][:1])
check("anh bia: man hinh co tieu de dung", ap_c.screen().title == "Ảnh bìa bài hát")

# ---- (gop 1.7.0) R1 doi kieu hien thi, START bat/tat loi, loi theo thoi gian, L1/R1 playlist
import tempfile as _tf4
_dl = _tf4.mkdtemp(); _mus = os.path.join(_dl, "Music"); os.makedirs(_mus)
_t = os.path.join(_mus, "Ca Si - Bai Hat.mp3"); open(_t, "w").close()
open(os.path.join(_mus, "Ca Si - Bai Hat.lrc"), "w", encoding="utf-8").write("[00:01]cau mot\n[00:04]cau hai\n")
U.SETTINGS_PATH = os.path.join(_dl, "s.json"); U.LISTS_PATH = os.path.join(_dl, "l.json"); U.DATA = _dl
U.NOW_PATH = os.path.join(_dl, "now.txt"); U.CONTROL_PATH = os.path.join(_dl, "c.txt")
mc.save_settings(U.SETTINGS_PATH, mc.clean_settings({"music_root": _mus}))
ap_v, mp_v = fresh_app()
ap_v.s["music_root"] = _mus
ap_v.play_list(mc.scan_library(_mus), 0)
check("view: mac dinh led", ap_v.s["view"] == "led")
ap_v.handle("r1")
check("view: R1 chuyen sang disc", ap_v.s["view"] == "disc")
ap_v.handle("r1"); ap_v.handle("r1")
check("view: R1 quay vong ve led", ap_v.s["view"] == "led")
for _v in ("led", "disc", "cover"):
    ap_v.s["view"] = _v
    ap_v.pos, ap_v.dur = 2.0, 60.0
    check("view %s: ve duoc man hinh (khong loi)" % _v, ap_v.render().w == ap_v.W)
ap_v.s["view"] = "led"
check("loi: tim duoc file .lrc cung ten bai", ap_v.current_lyrics() is not None and ap_v.current_lyrics().get("synced"))
ap_v.pos = 2.0
_idx = mc.lyric_index(ap_v.current_lyrics()["synced"], ap_v.pos)
check("loi: tai 2s dang hat cau 1", _idx == 0)
ap_v.pos = 5.0
check("loi: tai 5s dang hat cau 2", mc.lyric_index(ap_v.current_lyrics()["synced"], ap_v.pos) == 1)
ap_v.handle("start")
check("loi: START tat loi bai hat", ap_v.s["lyrics"] is False and ap_v.current_lyrics() is None)
ap_v.handle("start")
check("loi: START bat lai", ap_v.s["lyrics"] is True)
# playlist: tao, them, bo (L1), xoa (R1)
ap_p, _ = fresh_app()
ap_p.s["music_root"] = _mus
ap_p.lists = mc.load_lists(U.LISTS_PATH)
mc.create_playlist(ap_p.lists, "Test PL")
_trk = mc.scan_library(_mus)[0]
mc.add_to_playlist(ap_p.lists, "Test PL", _trk)
ap_p.open_playlists()
ap_p.screen().cursor = 1
ap_p.handle("a")
check("playlist: mo danh sach bai", ap_p.screen().title == "Test PL" and len(ap_p.screen().items) == 1)
ap_p.handle("l1")
check("playlist: L1 bo bai khoi playlist", ap_p.lists["playlists"]["Test PL"] == [])
ap_p.handle("b")
ap_p.open_playlists() if not any(getattr(x, "title", "") == "Playlist" for x in ap_p.stack) else None
ap_p.screen().cursor = 1
ap_p.handle("r1")
check("playlist: R1 xoa playlist", "Test PL" not in ap_p.lists["playlists"])
check("cai dat: co Kieu hien thi va Loi bai hat", {"Kiểu hiển thị", "Lời bài hát"} <= {i.label for i in ap_p.settings_items()})

# ---- (1.7.1) ve tung kieu LED voi tung bang mau va mat do
_ok_led = True
_led_app, _ = fresh_app()
_led_app.pos, _led_app.dur = 3.0, 60.0
for _st in mc.LED_STYLES:
    for _pal in mc.LED_PALETTES:
        for _den in mc.LED_DENSITY:
            _led_app.s.update(led_style=_st, led_palette=_pal, led_density=_den)
            try:
                _led_app.render()
            except Exception as _e:
                _ok_led = False; print("LOI LED", _st, _pal, _den, repr(_e))
check("LED: ve duoc ca 4 kieu x 4 mau x 3 mat do (khong loi)", _ok_led)
_led_app.s.update(led_style="bars", led_palette="lua", led_density="thua"); _led_app.paused = True
check("LED: ve luc tam dung (kieu cot)", _led_app.render().w == _led_app.W)
check("cai dat: co Kieu LED, Mau LED, Mat do LED", [i.label for i in _led_app.settings_items()][-3:] == ["Kiểu LED", "Màu LED", "Mật độ LED"])

# ---- (1.7.3) loi tu mang: chi khi bat tuy chon, gom cache, khong goi mang khi tat
_net_calls = []
_orig_fetch = U.ia.fetch_lrclib
U.ia.fetch_lrclib = lambda t, a="", timeout=8: (_net_calls.append((t, a)), {"syncedLyrics": "[00:01]loi tu mang"})[1]
_nd = _tf4.mkdtemp(); _m2 = os.path.join(_nd, "Music"); os.makedirs(_m2)
open(os.path.join(_m2, "X - Khong Lrc.mp3"), "w").close()
mc.save_settings(U.SETTINGS_PATH, mc.clean_settings({"music_root": _m2}))
ap_n, _ = fresh_app(); ap_n.s["music_root"] = _m2; ap_n.s["lyrics_online"] = False
ap_n.play_list(mc.scan_library(_m2), 0)
check("loi mang: tat -> khong goi mang", ap_n.current_lyrics() is None and _net_calls == [])
ap_n.s["lyrics_online"] = True; ap_n._lyr_cache.clear()
ap_n.current_lyrics()
while not ap_n.bgq.empty():
    _d, _r = ap_n.bgq.get(); _d(_r)
check("loi mang: bat -> tai dung 1 lan va luu cache", len(_net_calls) == 1 and ap_n.current_lyrics() is not None and ap_n.current_lyrics().get("synced"))
ap_n.current_lyrics(); check("loi mang: goi lai khong tai lai", len(_net_calls) == 1)
U.ia.fetch_lrclib = _orig_fetch
check("cai dat: co 'Loi bai hat tu mang'", "Lời bài hát từ mạng" in {i.label for i in ap_n.settings_items()})

print("\n--- music_ui_test: %d dat, %d loi" % (ok, bad))
print("anh man hinh:", tmp)
sys.exit(1 if bad else 0)
