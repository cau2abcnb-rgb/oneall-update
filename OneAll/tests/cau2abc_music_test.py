# -*- coding: utf-8 -*-
"""Kiem thu muc v2.0.6 trong Nghe nhac: Radio, yt-dlp (YouTube Music + SoundCloud), giao dien Cau2abc.

Khong can mang, khong can yt-dlp that, khong can man hinh: dung mpv gia va lenh gia lap.
"""
import sys, os, json, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "Relax", "Music"))
sys.path.insert(0, os.path.join(ROOT, "Relax", "GiaiTri"))
import importlib.util
import cau2abc_radio, cau2abc_theme, cau2abc_ytdlp
import player as P
import music_core as mc

ok = bad = 0
def check(name, cond, info=""):
    global ok, bad
    if cond: ok += 1; print("PASS", name)
    else: bad += 1; print("FAIL", name, info)

# ---------------------------------------------------------------- radio
cs = cau2abc_radio.countries()
check("radio: doc du 4 quoc gia Cau2abc", len(cs) == 4, [c["code"] for c in cs])
total = sum(len(c["stations"]) for c in cs)
check("radio: 93 dai (dung du lieu Cau2abc)", total == 93, total)
check("radio: ten quoc gia tieng Viet", {c["name"] for c in cs} >= {"Hoa Kỳ", "Nhật Bản", "Malaysia", "Singapore"})
check("radio: moi dai la src=radio co url http(s)",
      all(s["src"] == "radio" and s["url"].startswith(("http://", "https://")) for c in cs for s in c["stations"]))
check("radio: sap xep theo ten quoc gia", [c["name"] for c in cs] == sorted(c["name"] for c in cs))

bad_c = cau2abc_radio.parse_country({"code": "XX", "country": "Test", "stations": [
    {"name": "Good", "url": "https://a.example/s.mp3", "genre": "Pop"},
    {"name": "", "url": "https://a.example/empty"},                 # khong ten
    {"name": "NoScheme", "url": "ftp://a.example/x"},               # sai giao thuc
    {"name": "Space", "url": "https://a.example/a b"},              # co khoang trang
    {"name": "NotDict"},
    "garbage",
    {"name": "Long" * 80, "url": "https://a.example/" + "x" * 3000}, # url qua dai
]})
check("radio: bo dai hong, giu dai tot", [s["title"] for s in bad_c["stations"]] == ["Good"], bad_c["stations"])
check("radio: ten quoc gia la ma neu khong co ten", cau2abc_radio.parse_country({"code": "ZZZ"})["name"] == "ZZZ")
check("radio: thu muc khong ton tai -> rong", cau2abc_radio.countries("/khong/co/thu-muc") == [])
tmpd = tempfile.mkdtemp()
open(os.path.join(tmpd, "bad.json"), "w").write("{not json")
check("radio: file JSON hong bi bo qua", cau2abc_radio.countries(tmpd) == [])

# ---------------------------------------------------------------- yt-dlp wrapper (khong chay binary that)
check("ytdlp: available() khop voi file binary", cau2abc_ytdlp.available() == os.path.isfile(cau2abc_ytdlp.EXE))
check("ytdlp: search ytm dung URL YouTube Music",
      cau2abc_ytdlp.search_url("ytm", "son tung mtp").startswith("https://music.youtube.com/search?q="))
check("ytdlp: search sc dung plugin Cau2abc", cau2abc_ytdlp.search_url("sc", "lofi").startswith("cau2abcsoundcloud:search?"))
check("ytdlp: search sc gioi han 20", "limit=20" in cau2abc_ytdlp.search_url("sc", "x", limit=500))
check("ytdlp: query duoc gom khoang trang va cat ngan",
      cau2abc_ytdlp.clean_query("  a\n\tb   c  ") == "a b c" and len(cau2abc_ytdlp.clean_query("x" * 999)) == cau2abc_ytdlp.MAX_QUERY)
cmd = cau2abc_ytdlp.build_search_cmd("ytm", "a & b; rm -rf /")
check("ytdlp: lenh la danh sach doi so (khong shell)", isinstance(cmd, list) and cmd[0] == cau2abc_ytdlp.EXE)
qenc = cmd[-1].split("?", 1)[1]
check("ytdlp: query ma hoa, khong co & / ; tran ra ngoai tham so",
      qenc.count("&") == 0 and ";" not in qenc and "%3B" in qenc)
check("ytdlp: co --plugin-dirs tro vao goi phu", "--plugin-dirs" in cmd and cau2abc_ytdlp.PLUGIN_DIR in cmd)
check("ytdlp: khong cache/cap nhat tren the nho", "--no-cache-dir" in cmd and "--no-update" in cmd)
rcmd = cau2abc_ytdlp.build_resolve_cmd("sc", "123456")
check("ytdlp: resolve SC dung cau2abcsoundcloud:play", rcmd[-1] == "cau2abcsoundcloud:play?resource=123456")
check("ytdlp: resolve chon bestaudio", "bestaudio/best" in rcmd and "-f" in rcmd)
rcmd2 = cau2abc_ytdlp.build_resolve_cmd("ytm", "dQw4w9WgXcQ")
check("ytdlp: resolve ytm -> watch URL", rcmd2[-1] == "https://www.youtube.com/watch?v=dQw4w9WgXcQ")
for bad_id, kind in [("../../etc", "ytm"), ("abc", "ytm"), ("1" * 33, "sc"), ("12a", "sc"), ("", "sc")]:
    try:
        cau2abc_ytdlp.resolve_url(kind, bad_id)
        check("ytdlp: tu choi id sai %r (%s)" % (bad_id, kind), False)
    except cau2abc_ytdlp.YtdlError:
        check("ytdlp: tu choi id sai %r (%s)" % (bad_id, kind), True)
try:
    cau2abc_ytdlp.search("zz", "x")
    check("ytdlp: nguon la -> loi", False)
except cau2abc_ytdlp.YtdlError:
    check("ytdlp: nguon la -> loi", True)

raw = {"entries": [
    {"id": "dQw4w9WgXcQ", "title": "  Never   gonna  ", "uploader": "Rick"},
    {"id": "dQw4w9WgXcQ", "title": "trung lap"},
    {"id": "bad id!", "title": "sai ma"},
    {"id": "aaaaaaaaaaa", "title": "", "channel": "Kenh"},
    "xx",
]}
got = cau2abc_ytdlp.parse_search("ytm", raw)
check("ytdlp: ket qua ytm loc trung va ma sai",
      [g["id"] for g in got] == ["dQw4w9WgXcQ", "aaaaaaaaaaa"], got)
check("ytdlp: ket qua gon khoang trang + ten mac dinh",
      got[0]["title"] == "Never gonna" and got[1]["title"] == "(không tên)" and got[1]["artist"] == "Kenh")
sc = cau2abc_ytdlp.parse_search("sc", {"entries": [{"id": "987", "title": "T", "uploader": "U"}, {"id": "x1"}]})
check("ytdlp: ket qua sc chi nhan ma so", [g["id"] for g in sc] == ["987"] and sc[0]["src"] == "sc")
check("ytdlp: parse_search khong phai dict -> rong", cau2abc_ytdlp.parse_search("ytm", None) == [])

check("ytdlp: _first_json doc dong JSON dau", cau2abc_ytdlp._first_json('warn\n{"a": 1}\n{"b": 2}') == {"a": 1})
check("ytdlp: _first_json rong -> None", cau2abc_ytdlp._first_json("  ") is None)

info = cau2abc_ytdlp.parse_resolve({"url": "https://cdn.example/a.m3u8", "http_headers": {"User-Agent": "UA/1"}})
check("ytdlp: resolve lay URL + User-Agent", info == {"url": "https://cdn.example/a.m3u8", "ua": "UA/1"}, info)
for bad_val in [{"url": "file:///etc/passwd"}, {"url": "/local"}, {}, None]:
    try:
        cau2abc_ytdlp.parse_resolve(bad_val)
        check("ytdlp: tu choi URL khong http %r" % (bad_val,), False)
    except cau2abc_ytdlp.YtdlError:
        check("ytdlp: tu choi URL khong http %r" % (bad_val,), True)

# ---------------------------------------------------------------- theme
themes = cau2abc_theme.load_themes()
check("theme: co 34 giao dien nen toi", len(themes) == 34, len(themes))
check("theme: moi giao dien co id/ten/mau", all(t["id"] and t["name"] and t["bg"] and t["accent"] for t in themes))
check("theme: khong ton tai file -> danh sach rong", cau2abc_theme.load_themes("/khong/co.json") == [])
t0 = cau2abc_theme.find("cau2abc18-0")
check("theme: tim theo id", t0 is not None and t0["name"] == "Original Cau2abc")
cols = cau2abc_theme.colors_for(t0)
check("theme: day du hang mau, moi mau la bo 3 RGB",
      set(cols) == set(cau2abc_theme.KEYS) and all(len(v) == 3 and all(0 <= x <= 255 for x in v) for v in cols.values()))
check("theme: chu sang tren nen toi", sum(cols["WHITE"]) > sum(cols["BG"]) + 300)
check("theme: CARD la panel cua Cau2abc", cols["CARD"] == (0x1d, 0x41, 0x48), cols["CARD"])

ns = {"ACC": (1, 2, 3), "ACC2": (4, 5, 6), "WHITE": (255, 255, 255), "GREY": (9, 9, 9), "BG": (0, 0, 0),
      "TOP": (0, 0, 0), "BOT": (0, 0, 0), "CARD": (0, 0, 0), "CARD_SEL": (0, 0, 0), "BAR": (0, 0, 0),
      "SRC_COLOR": {"sd": (1, 2, 3)}}
orig = dict(ns)
cau2abc_theme._orig = None
r = cau2abc_theme.apply(ns, "cau2abc18-0", themes)
check("theme: ap dung ghi dung BG cua Cau2abc", r is not None and ns["BG"] == (0x10, 0x2b, 0x31), ns["BG"])
check("theme: SRC_COLOR sd theo ACC moi", ns["SRC_COLOR"]["sd"] == ns["ACC"])
cau2abc_theme.apply(ns, "")
check("theme: mac dinh khoi phuc dung mau goc", ns["BG"] == orig["BG"] and ns["ACC"] == orig["ACC"]
      and ns["SRC_COLOR"]["sd"] == orig["ACC"])
cau2abc_theme.apply(ns, "khong-co-id")
check("theme: id la -> mac dinh (khong loi)", ns["BG"] == orig["BG"])

# ---------------------------------------------------------------- player: dinh tuyen nguon
class FakeMpv:
    def __init__(self): self.calls = []; self.props = {}
    def cmd(self, *a): self.calls.append(("cmd",) + a)
    def set(self, k, v): self.props[k] = v

S = mc.clean_settings({})
calls = []
def fake_ytdl(src, item_id):
    calls.append((src, item_id))
    return {"url": "https://cdn.example/track.m4a", "ua": "UA-X"}
pl = P.Player(FakeMpv(), S, relay_port=8810)
check("player: mac dinh khong co bo giai ma yt-dlp", pl.ytdl_resolver is None)
pl.ytdl_resolver = fake_ytdl
pl.set_queue([{"id": "https://s.example/live", "src": "radio", "url": "https://s.example/live", "title": "R"}])
check("player: radio phat URL truc tiep", pl._source_for(pl.queue[0]) == "https://s.example/live")
ytm_src = pl._source_for({"id": "dQw4w9WgXcQ", "src": "ytm", "title": "T"})
check("player: ytm goi yt-dlp dung src/id", calls == [("ytm", "dQw4w9WgXcQ")], calls)
check("player: ytm qua relay (mpv gui dung User-Agent)", ytm_src.startswith("http://127.0.0.1:8810/r/"), ytm_src)
pl.ytdl_resolver = None
try:
    pl._source_for({"id": "123", "src": "sc"})
    check("player: sc khong co bo giai ma -> loi", False)
except RuntimeError:
    check("player: sc khong co bo giai ma -> loi", True)
try:
    pl._source_for({"id": "", "src": "radio"})
    check("player: radio khong co URL -> loi", False)
except RuntimeError:
    check("player: radio khong co URL -> loi", True)
check("player: nguon yt/ia/sd cu van hoat dong (khong doi)",
      P.relay_url(8810, "https://x/y.mp3").startswith("http://127.0.0.1:8810/r/x.mp3"))

# ---------------------------------------------------------------- menu (App that, mpv gia, thu muc tam)
tmp = tempfile.mkdtemp()
music = os.path.join(tmp, "Music"); os.makedirs(music)
spec = importlib.util.spec_from_file_location("music_ui_v206", os.path.join(ROOT, "Relax", "Music", "ui.py"))
U = importlib.util.module_from_spec(spec); spec.loader.exec_module(U)
U.SETTINGS_PATH = os.path.join(tmp, "settings.json"); U.LISTS_PATH = os.path.join(tmp, "lists.json")
U.LOG = os.path.join(tmp, "music.log"); U.DATA = tmp
U.NOW_PATH = os.path.join(tmp, "now.txt"); U.CONTROL_PATH = os.path.join(tmp, "control.txt")
U.LAST_PATH = os.path.join(tmp, "last.json"); U.PID_PATH = os.path.join(tmp, "player.pid")
U.HANDOVER_PATH = os.path.join(tmp, "handover"); U.ART_DIR = os.path.join(tmp, "art"); U.LYR_DIR = os.path.join(tmp, "lyrics")
import gfx
gfx.init_backend(prefer="pil", probe=False)

def fresh():
    mc.save_settings(U.SETTINGS_PATH, mc.clean_settings({"music_root": music, "online_yt": False, "online_archive": False}))
    app = U.App(None, mpv=FakeMpv(), pad=None, now=lambda: 1000.0)
    return app

def press(app, *names):
    for n in names: app.handle(n)

app = fresh()
labels = [i.label for i in app.screen().items]
check("menu: home co muc 'Radio & nhạc mạng'", "Radio & nhạc mạng" in labels, labels)
app.screen().cursor = labels.index("Radio & nhạc mạng")
press(app, "a")
check("menu: mo man 'Radio & nhạc mạng' co 3 muc", app.screen().title == "Radio & nhạc mạng" and len(app.screen().items) == 3,
      [i.label for i in app.screen().items])
check("menu: YouTube Music / SoundCloud bao can goi yt-dlp khi chua cai",
      "Cần gói yt-dlp" in app.screen().items[1].sub or cau2abc_ytdlp.available())

app.screen().cursor = 0
press(app, "a")
check("radio: mo danh sach 4 quoc gia", app.screen().title == "Radio" and len(app.screen().items) == 4, app.screen().title)
app.screen().cursor = [i.label for i in app.screen().items].index("Malaysia")
press(app, "a")
check("radio: mo dai Malaysia (46 dai)", app.screen().title == "Radio Malaysia" and len(app.screen().items) == 46,
      len(app.screen().items))
press(app, "a")
check("radio: phat dai -> man 'Dang phat' + loadfile URL dai",
      isinstance(app.screen(), U.NowScreen) and app.player.current() and app.player.current()["src"] == "radio"
      and any(c[0] == "cmd" and c[1] == "loadfile" and str(c[2]).startswith("http") for c in app.mpv.calls))

app2 = fresh()
app2.apply_theme("cau2abc18-3")
check("theme: App ap dung mau Walkman", U.ACC == cau2abc_theme.colors_for(cau2abc_theme.find("cau2abc18-3"))["ACC"]
      and U.BG == cau2abc_theme.colors_for(cau2abc_theme.find("cau2abc18-3"))["BG"])
check("theme: luu vao settings", mc.load_settings(U.SETTINGS_PATH)["theme"] == "cau2abc18-3")
label = [i for i in app2.settings_items() if i.label == "Giao diện Cau2abc"]
check("theme: muc cai dat 'Giao diện Cau2abc' hien ten giao dien", label and label[0].sub == "Walkman", label and label[0].sub)
app2.apply_theme("")
check("theme: chon Mac dinh tra lai mau goc", U.BG == (12, 10, 22) and U.ACC == (254, 44, 85))
check("theme: luu lai la rong", mc.load_settings(U.SETTINGS_PATH)["theme"] == "")

mc.save_settings(U.SETTINGS_PATH, mc.clean_settings({"theme": "cau2abc18-0", "music_root": music}))
app4 = U.App(None, mpv=FakeMpv(), pad=None, now=lambda: 1000.0)
check("theme: khoi dong doc theme da luu", U.BG == (0x10, 0x2b, 0x31) and app4.s["theme"] == "cau2abc18-0")
mc.save_settings(U.SETTINGS_PATH, mc.clean_settings({"theme": "khong-co", "music_root": music}))
app5 = U.App(None, mpv=FakeMpv(), pad=None, now=lambda: 1000.0)
check("theme: id la trong settings -> khoi phuc mac dinh", app5.s["theme"] == "" and U.BG == (12, 10, 22))
cau2abc_theme.apply(vars(U), "")

if not cau2abc_ytdlp.available():
    app5.open_ytdl("ytm")
    check("ytdl: thieu goi yt-dlp -> bao loi, khong mo tim", app5.toast_txt.startswith("Chưa") and not isinstance(app5.screen(), U.KeyScreen))

print("\n--- cau2abc_music_test: %d dat, %d loi" % (ok, bad))
sys.exit(1 if bad else 0)
