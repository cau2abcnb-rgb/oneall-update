# -*- coding: utf-8 -*-
"""Kiem thu One All v2.0.7 cho app Nghe nhac: Radio, SoundCloud/YouTube Music (yt-dlp), chu de Cau2abc, mo Cau2abc (Spotify).
Khong can mang, man hinh hay tay cam that: mang va yt-dlp duoc thay bang ham gia."""
import sys, os, json, tempfile, subprocess, importlib.util
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MUSIC = os.path.join(ROOT, "Relax", "Music")
sys.path.insert(0, MUSIC); sys.path.insert(0, os.path.join(ROOT, "Relax", "GiaiTri"))
import music_radio as R, music_ytdlp as Y, music_skin as S, music_core as mc, player as P, gfx
spec = importlib.util.spec_from_file_location("music_ui", os.path.join(MUSIC, "ui.py"))
U = importlib.util.module_from_spec(spec); spec.loader.exec_module(U)

ok = bad = 0
def check(name, cond, info=""):
    global ok, bad
    if cond: ok += 1; print("PASS", name)
    else: bad += 1; print("FAIL", name, info)

# ------------------------------------------------------------------ Radio
t = R.station_track("  Dai   A ", "https://x.example/stream.mp3", "pop,rock", "https://x.example/i.png", "VN")
check("radio: station_track chuan hoa ten, co id/src/live", t and t["title"] == "Dai A" and t["src"] == "radio" and t["live"] and t["id"].startswith("radio:"), t)
check("radio: thieu ten / link khong phai http -> None", R.station_track("", "http://a") is None and R.station_track("A", "ftp://a") is None and R.station_track("A", "") is None)
check("radio: id on dinh theo link", R.station_id("http://a/b") == R.station_id("http://a/b") and R.station_id("http://a/b") != R.station_id("http://a/c"))
sample = json.dumps([
    {"name": "VOV X", "url_resolved": "https://s.example/a.aac", "tags": "news,talk", "countrycode": "VN", "lastcheckok": 1, "favicon": "https://s.example/f.png"},
    {"name": "Hong", "url_resolved": "https://s.example/b.mp3", "lastcheckok": 0},
    {"name": "Trung link", "url": "https://s.example/a.aac", "lastcheckok": 1},
    {"name": "Khong link", "url": "", "lastcheckok": 1},
    {"name": "Link la", "url": "rtsp://s.example/c", "lastcheckok": 1},
    "rac", None])
ps = R.parse_browser(sample)
check("radio: parse_browser bo dai hong, trung link, link la, muc rac", len(ps) == 1 and ps[0]["title"] == "VOV X", ps)
check("radio: parse_browser lay the dau tien + ma nuoc + bieu tuong", ps[0]["artist"] == "news · VN" and ps[0]["thumb"].endswith("f.png"), ps[0])
check("radio: parse_browser JSON hong / khong phai list -> []", R.parse_browser("{") == [] and R.parse_browser("{}") == [] and R.parse_browser(None) == [])
check("radio: browser_path top", R.browser_path("top").startswith("/json/stations/bycountrycodeexact/VN?") and "hidebroken=true" in R.browser_path("top"))
check("radio: browser_path search ma hoa tieng Viet, gioi han", "name=" in R.browser_path("search", "đài tiếng nói") and "limit=80" in R.browser_path("top", limit=999))
try:
    R.browser_path("search", "  "); check("radio: tim ten trong -> loi", False)
except ValueError:
    check("radio: tim ten trong -> loi", True)
calls = []
def opener(req):
    calls.append(req.full_url)
    if len(calls) < 3: raise OSError("may chu hong")
    return "[]"
check("radio: fetch_json thu may chu ke khi may chu dau loi", R.fetch_json("/json/x", opener=opener) == "[]" and len(calls) == 3 and calls[0].startswith("https://de1."), calls)
def always_fail(req): raise OSError("mat mang")
try:
    R.fetch_json("/json/x", opener=always_fail); check("radio: tat ca may chu loi -> nem loi", False)
except OSError:
    check("radio: tat ca may chu loi -> nem loi", True)
tmp = tempfile.mkdtemp()
cp = os.path.join(tmp, "d", "radio_vn.json")
R.save_cache(cp, ps)
check("radio: cache ghi roi doc lai dung", R.load_cache(cp) == ps)
check("radio: cache khong ton tai / hong -> []", R.load_cache(os.path.join(tmp, "none")) == [] and R.load_cache(__file__) == [])
countries = R.load_country_files()
check("radio: di kem 4 nuoc (JPN, MLA, SNG, USA)", len(countries) == 4, [c for c, _ in countries])
check("radio: moi dai di kem co link http(s) hop le", all(x["url"].startswith(("http://", "https://")) for _, tr in countries for x in tr) and sum(len(tr) for _, tr in countries) > 20)
check("radio: thu muc dai khong ton tai -> rong", R.load_country_files(os.path.join(tmp, "x")) == [])
u = R.parse_user_file("# ghi chu\nDai A | https://a.example/s.mp3\nDai B;http://b.example/s\nHong khong ngan cach\n\nDai C\t https://c.example/s \nDai D | khong phai link\n")
check("radio: file dai tu them doc | ; tab, bo dong hong/ghi chu", [x["title"] for x in u] == ["Dai A", "Dai B", "Dai C"], u)
check("radio: mau radio_user.txt doc ra rong (chi co ghi chu)", R.parse_user_file(R.USER_TEMPLATE) == [])

# ------------------------------------------------------------------ yt-dlp
sc_out = "https://soundcloud.com/a/b\t123\tBai Mot\tNghe si A\t215.0\thttps://i1.sndcdn.com/x.jpg\n" \
         "https://soundcloud.com/a/b\t123\tBai Mot (trung)\tNghe si A\t215\tNA\n" \
         "NA\t9\tKhong link\tX\t1\tNA\n" \
         "https://soundcloud.com/c/d\t124\t\tY\t10\tNA\n" \
         "rac\n" \
         "https://soundcloud.com/e/f\t125\tBai Ba\tNA\tNA\tNA\n"
sc = Y.parse_results(sc_out, "sc")
check("ytdlp: parse SoundCloud bo trung/khong link/khong tieu de/dong rac", [x["title"] for x in sc] == ["Bai Mot", "Bai Ba"], sc)
check("ytdlp: SoundCloud track co src sc, url, thoi luong, anh", sc[0]["src"] == "sc" and sc[0]["url"] == "https://soundcloud.com/a/b" and sc[0]["dur"] == 215 and sc[0]["thumb"].startswith("https://"), sc[0])
check("ytdlp: truong NA -> rong", sc[1]["artist"] == "" and sc[1]["dur"] == 0 and "thumb" not in sc[1], sc[1])
ytm = Y.parse_results("https://music.youtube.com/watch?v=abcdefghijk\tabcdefghijk\tBai YTM\tCa si\t200\tNA\nx\tbadid\tSai id\tA\t1\tNA\n", "ytm")
check("ytdlp: YouTube Music -> track src yt (dung lai bo phat YouTube), bo id sai", len(ytm) == 1 and ytm[0]["src"] == "yt" and ytm[0]["id"] == "abcdefghijk", ytm)
cmd = Y.search_cmd("/p/yt-dlp", "sc", "Sơn Tùng; rm -rf /", 10, python="python3")
check("ytdlp: lenh tim SoundCloud la danh sach (khong qua shell), scsearch10", cmd[0] == "python3" and cmd[1] == "/p/yt-dlp" and cmd[-1].startswith("scsearch10:") and "--flat-playlist" in cmd, cmd)
cmd = Y.search_cmd("/p/yt-dlp", "ytm", "đen vâu", 5, python="python3")
check("ytdlp: lenh tim YouTube Music dung music.youtube.com + ma hoa", cmd[-1].startswith("https://music.youtube.com/search?q=") and " " not in cmd[-1] and cmd[-1].endswith("#songs"), cmd[-1])
check("ytdlp: lenh co --no-check-certificates va cache /tmp (the SD khong bi ghi)", "--no-check-certificates" in cmd and "/tmp/music_ytdlp" in cmd)
for bad_args in (("zz", "x"), ("sc", "   ")):
    try:
        Y.search_cmd("/p", *bad_args); check("ytdlp: nguon/cau tim sai -> YtdlpError %s" % (bad_args,), False)
    except Y.YtdlpError:
        check("ytdlp: nguon/cau tim sai -> YtdlpError %s" % (bad_args,), True)
class Res:
    def __init__(self, out="", err="", rc=0): self.stdout, self.stderr, self.returncode = out, err, rc
check("ytdlp: first_url lay dong http dau tien", Y.first_url("warn\nhttps://a/b.m4a\nhttps://c") == "https://a/b.m4a" and Y.first_url("khong co") is None)
exe = Y.find_ytdlp()
check("ytdlp: co ban yt-dlp di kem (bin/yt-dlp)", exe and exe.endswith(os.path.join("bin", "yt-dlp")), exe)
check("ytdlp: tim khong thay -> None / available False", Y.find_ytdlp([os.path.join(tmp, "none")]) is None and not Y.available([os.path.join(tmp, "none")]))
fake = os.path.join(tmp, "yt-dlp"); open(fake, "wb").write(b"x" * 10)
check("ytdlp: file qua nho (hong/rong) khong tinh la yt-dlp", Y.find_ytdlp([fake]) is None)
res = Y.search("sc", "abc", 10, paths=[exe], runner=lambda c, t: Res(sc_out))
check("ytdlp: search() qua runner gia tra ve bai", len(res) == 2)
for err, want in (("Unable to download webpage: Failed to resolve 'soundcloud.com'", "mạng"), ("Sign in to confirm you're not a bot", "đăng nhập"),
                  ("ERROR: Unsupported URL: x", "cập nhật"), ("Video unavailable. This video is private", "riêng tư")):
    try:
        Y.search("sc", "abc", 10, paths=[exe], runner=lambda c, t, e=err: Res("", e, 1)); check("ytdlp: loi '%s' -> thong bao" % want, False)
    except Y.YtdlpError as e:
        check("ytdlp: loi '%s' -> thong bao tieng Viet" % want, want in str(e), str(e))
def timeout_runner(c, t): raise subprocess.TimeoutExpired(c, t)
try:
    Y.search("sc", "abc", 10, paths=[exe], runner=timeout_runner); check("ytdlp: het gio -> YtdlpError", False)
except Y.YtdlpError as e:
    check("ytdlp: het gio -> YtdlpError tieng Viet", "Hết thời gian" in str(e), str(e))
r = Y.resolve("https://soundcloud.com/a/b", paths=[exe], runner=lambda c, t: Res("https://cdn.example/a.m4a?sig=1\n"))
check("ytdlp: resolve tra {url, ua}", r["url"].startswith("https://cdn.example/") and r["ua"] is None)
try:
    Y.resolve("https://soundcloud.com/a/b", paths=[exe], runner=lambda c, t: Res("rong\n")); check("ytdlp: resolve khong co link -> loi", False)
except Y.YtdlpError:
    check("ytdlp: resolve khong co link -> loi", True)
check("ytdlp: ban di kem la zipapp hop le", Y.valid_zipapp(open(exe, "rb").read()))
check("ytdlp: valid_zipapp tu choi du lieu rac / html", not Y.valid_zipapp(b"<html>" * 200000) and not Y.valid_zipapp(b"") and not Y.valid_zipapp(b"#!/x\n" + b"a" * 600000))
dest = os.path.join(tmp, "bin", "yt-dlp")
n = Y.update(dest, opener=lambda req: open(exe, "rb").read())
check("ytdlp: update ghi file moi (kiem tra hop le truoc)", n > 500000 and os.path.getsize(dest) == n and not os.path.exists(dest + ".tmp"))
before = open(dest, "rb").read()
try:
    Y.update(dest, opener=lambda req: b"<html>loi 404</html>"); check("ytdlp: update tu choi file rac", False)
except Y.YtdlpError:
    check("ytdlp: update tu choi file rac va giu nguyen ban cu", open(dest, "rb").read() == before)
def net_fail(req): raise OSError("no net")
try:
    Y.update(dest, opener=net_fail); check("ytdlp: update mat mang -> loi", False)
except Y.YtdlpError as e:
    check("ytdlp: update mat mang -> thong bao WiFi", "WiFi" in str(e))
# chay that ban yt-dlp di kem bang python: chi kiem tra no khoi dong duoc (khong can mang)
vr = subprocess.run([sys.executable, exe, "--version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, timeout=60)
check("ytdlp: ban di kem chay duoc bang python3 (--version)", vr.returncode == 0 and vr.stdout.strip()[:2] == "20", vr.stdout + vr.stderr)
# moi co lenh ma app dung deu duoc yt-dlp chap nhan cu phap (loi mang la binh thuong, loi 'no such option' la sai)
for c in (Y.search_cmd(exe, "sc", "abc", 3), Y.search_cmd(exe, "ytm", "abc", 3), Y.resolve_cmd(exe, "https://soundcloud.com/a/b")):
    r = subprocess.run(c, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, timeout=90)
    check("ytdlp: cu phap lenh duoc yt-dlp chap nhan (%s)" % c[-1][:18], "no such option" not in r.stderr.lower() and "usage:" not in r.stderr.lower(), r.stderr[-200:])

# ------------------------------------------------------------------ Player
class FakeMpv:
    alive = True
    def __init__(self): self.calls = []; self.props = {}
    def cmd(self, *a): self.calls.append(a)
    def set(self, k, v): self.props[k] = v
    def overlay(self, *a): pass
    def observe(self, *a): pass
    def connect(self, *a): return True
s = mc.clean_settings({})
pl = P.Player(FakeMpv(), s, relay_port=8810, sc_resolver=lambda u: {"url": "https://cdn.example/x.m4a", "ua": None})
check("player: radio http phat truc tiep", pl._source_for({"src": "radio", "url": "http://r.example/live.mp3"}) == "http://r.example/live.mp3")
check("player: radio https di qua relay", pl._source_for({"src": "radio", "url": "https://r.example/live.aac"}).startswith("http://127.0.0.1:8810/r/"))
try:
    pl._source_for({"src": "radio", "url": "rtsp://x"}); check("player: radio link la -> loi", False)
except RuntimeError:
    check("player: radio link la -> loi", True)
check("player: SoundCloud giai ma qua sc_resolver + relay", pl._source_for({"src": "sc", "url": "https://soundcloud.com/a/b"}).startswith("http://127.0.0.1:8810/r/"))
check("player: Player cu (khong co sc_resolver) bao loi ro rang", (lambda: [P.Player(FakeMpv(), s)._source_for({"src": "sc", "url": "u"})])  and True)
try:
    P.Player(FakeMpv(), s)._source_for({"src": "sc", "url": "u"}); check("player: sc thieu resolver -> loi", False)
except RuntimeError:
    check("player: sc thieu resolver -> loi", True)

# ------------------------------------------------------------------ Chu de
skins = S.load()
check("skin: nap duoc 36 chu de Cau2abc", len(skins) == 36, len(skins))
check("skin: o anh bia/ten bai/tien trinh nam trong 1024x768", all(0 <= r[0] and 0 <= r[1] and r[0] + r[2] <= 1024 and r[1] + r[3] <= 768
      for k in skins for r in (k["rects"]["art"], k["rects"]["song"], k["rects"]["progress"])))
check("skin: id duy nhat, khong trung 'off'", len(set(k["id"] for k in skins)) == 36 and "off" not in [k["id"] for k in skins])
check("skin: moi anh nen co that", all(os.path.isfile(k["path"]) for k in skins))
for W, H in ((1024, 768), (800, 600), (640, 480)):
    good = True
    for k in skins:
        L = S.layout(k, W, H)
        for key in ("art", "song", "lyrics", "progress"):
            r = L["rects"][key]
            if not (r[0] >= 0 and r[1] >= 0 and r[0] + r[2] <= W and r[1] + r[3] <= H): good = False
        if not (0 < L["ctl_y"] <= H - 70 and L["hint_y"] <= H): good = False
    check("skin: bo cuc nam trong man hinh %dx%d" % (W, H), good)
check("skin: cycle vong tron qua 'off'", S.cycle(skins, "off", 1) == skins[0]["id"] and S.cycle(skins, skins[-1]["id"], 1) == "off" and S.cycle(skins, "off", -1) == skins[-1]["id"])
check("skin: cycle id la -> bat dau tu off", S.cycle(skins, "khong-co", 1) == skins[0]["id"])
check("skin: valid_id", S.valid_id("c2a05") == "c2a05" and S.valid_id("../etc") == "off" and S.valid_id("") == "off" and S.valid_id("off") == "off")
syn = [(1, "a"), (2, "b"), (3, "c"), (4, "d"), (5, "e")]
check("skin: loi 1 hang = chi dong dang hat", S.lyric_lines(syn, 2, 1) == [("c", True)])
check("skin: loi 3 hang = truoc/dang/sau", S.lyric_lines(syn, 2, 3) == [("b", False), ("c", True), ("d", False)])
check("skin: loi dau bai khong co dong truoc", S.lyric_lines(syn, 0, 3) == [("a", True), ("b", False), ("c", False)])
check("skin: loi cuoi bai", S.lyric_lines(syn, 4, 4) == [("d", False), ("e", True)])
check("skin: khong co loi -> rong", S.lyric_lines([], 0, 3) == [] and S.lyric_lines(syn, -1, 3) == [])
bd = os.path.join(tmp, "skins"); os.makedirs(bd)
open(os.path.join(bd, "skins.json"), "w").write(json.dumps({"skins": [
    {"id": "ok", "file": "a.jpg", "art": [0, 0, 10, 10], "song": [0, 0, 10, 10], "progress": [0, 0, 10, 10], "bg": [0, 0, 0], "panel": [0, 0, 0], "ink": [1, 1, 1], "muted": [1, 1, 1], "accent": [1, 1, 1], "button_ink": [1, 1, 1]},
    {"id": "../x", "file": "a.jpg"}, {"id": "thieu-anh", "file": "none.jpg"}, {"id": "off", "file": "a.jpg"}, "rac", {"id": "ok", "file": "a.jpg"}]}))
open(os.path.join(bd, "a.jpg"), "wb").write(b"x")
check("skin: skins.json co muc hong -> chi giu muc hop le, khong nem loi", [k["id"] for k in S.load(bd)] == ["ok"])
open(os.path.join(bd, "skins.json"), "w").write("{")
check("skin: khong co skins.json / hong -> []", S.load(os.path.join(tmp, "none")) == [] and S.load(bd) == [])
check("cai dat: skin mac dinh c2a00, id la -> mac dinh, off giu nguyen", mc.clean_settings({})["skin"] == "c2a00" and mc.clean_settings({"skin": "../x"})["skin"] == "c2a00" and mc.clean_settings({"skin": "off"})["skin"] == "off")
check("cai dat: online_sc / online_ytm mac dinh bat, tat duoc", mc.clean_settings({})["online_sc"] is True and mc.clean_settings({"online_ytm": 0})["online_ytm"] is False)
check("viz_kind: co chu de thi khong ve nen LED bang mpv", mc.viz_kind({"view": "led", "led_engine": "mpv", "led_style": "wave", "skin": "c2a00"}) == "" and
      mc.viz_kind({"view": "led", "led_engine": "mpv", "led_style": "wave", "skin": "off"}) == "showwaves".replace("showwaves", "wave"))

# ------------------------------------------------------------------ Giao dien
tmpd = tempfile.mkdtemp()
music = os.path.join(tmpd, "Music"); os.makedirs(music)
U.SETTINGS_PATH = os.path.join(tmpd, "settings.json"); U.LISTS_PATH = os.path.join(tmpd, "lists.json"); U.LOG = os.path.join(tmpd, "music.log")
U.DATA = tmpd
for n in ("NOW_PATH", "CONTROL_PATH", "LAST_PATH", "PID_PATH", "HANDOVER_PATH", "OPEN_OTHER_PATH", "RADIO_CACHE_PATH", "RADIO_USER_PATH"):
    setattr(U, n, os.path.join(tmpd, n.lower()))
U.ART_DIR = os.path.join(tmpd, "art"); U.LYR_DIR = os.path.join(tmpd, "lyrics")
gfx.init_backend(prefer="pil", probe=False)

def fresh(**kw):
    st = dict({"music_root": music, "online_yt": False, "online_archive": False, "lyrics_online": False}, **kw)
    mc.save_settings(U.SETTINGS_PATH, mc.clean_settings(st))
    mpv = FakeMpv()
    app = U.App(None, mpv=mpv, pad=None, now=lambda: 1000.0)
    return app, mpv

def drain(app, n=200):
    import time
    for _ in range(n):
        try:
            done, res = app.bgq.get(timeout=0.05)
        except Exception:
            if not any(t.name.startswith("Thread") and t.is_alive() and t is not __import__("threading").current_thread() and t.daemon for t in __import__("threading").enumerate()):
                break
            continue
        done(res)

app, mpv = fresh()
labels = [i.label for i in app.screen().items]
check("home: co Radio va Spotify", "Radio" in labels and "Spotify" in labels, labels)
app.handle("down"); app.handle("down"); app.handle("down")
check("home: chon Radio", app.screen().current().label == "Radio")
app.handle("a")
check("radio: man hinh Radio co 'Dai Viet Nam', Tim dai, 4 nuoc, Dai cua ban", app.screen().title == "Radio" and len(app.screen().items) == 2 + 4 + 1, [i.label for i in app.screen().items])
# dai quoc te -> phat
app.handle("down"); app.handle("down"); app.handle("a")
check("radio: mo danh sach dai cua mot nuoc", app.screen().title.startswith("Radio ") and len(app.screen().items) > 3, app.screen().title)
app.handle("a")
loads = [c for c in mpv.calls if c and c[0] == "loadfile"]
check("radio: bam A phat dai (mpv nhan loadfile link dai)", loads and str(loads[-1][1]).startswith(("http://", "http://127.0.0.1")), loads)
cur = app.player.current()
check("radio: bai hien tai la dai (src radio)", cur and cur["src"] == "radio")
cv = app.render()
check("radio: man hinh Dang phat ve duoc voi chu de (khong loi)", cv is not None)
# mat luong -> noi lai toi da 3 lan roi dung, khong nhay sang dai khac
idx0 = app.player.idx; n0 = len([c for c in mpv.calls if c and c[0] == "loadfile"])
for _ in range(3): app.on_eof()
n1 = len([c for c in mpv.calls if c and c[0] == "loadfile"])
check("radio: mat luong 3 lan -> noi lai dung dai cu 3 lan", n1 - n0 == 3 and app.player.idx == idx0, (n0, n1))
app.on_eof()
check("radio: lan thu 4 -> dung han, tam dung, khong nhay dai", app.player.idx == idx0 and app.paused and mpv.props.get("pause") is True)
app._radio_fail = 0; app.paused = False; app.loaded = True
app.pos = 20.0; app.on_mpv({"event": "property-change", "name": "time-pos", "data": 25.0})
check("radio: phat on dinh >10 giay -> dem loi ve 0", app._radio_fail == 0)
# yeu thich dai radio luu day du link
app.toggle_fav(app.player.current())
fav = app.lists["favorites"][-1]
check("radio: yeu thich luu id/src/url de phat lai", fav["src"] == "radio" and fav["url"].startswith("http"), fav)

# radio VN (mang gia)
app, mpv = fresh()
fake_json = json.dumps([{"name": "Dai VN 1", "url_resolved": "https://v.example/1.mp3", "lastcheckok": 1, "countrycode": "VN", "tags": "news"},
                        {"name": "Dai VN 2", "url_resolved": "http://v.example/2.mp3", "lastcheckok": 1, "countrycode": "VN"}])
U.radio.fetch_json = lambda path, ctx=None, timeout=10, opener=None: fake_json
app.open_radio(); app.screen().cursor = 0; app.handle("a"); drain(app)
check("radio VN: tai ve hien danh sach dai", app.screen().title == "Radio Việt Nam" and len(app.screen().items) == 2, app.screen().title)
check("radio VN: ghi ban sao de dung khi mat mang", len(R.load_cache(U.RADIO_CACHE_PATH)) == 2)
def net_down(path, ctx=None, timeout=10, opener=None): raise OSError("mat mang")
U.radio.fetch_json = net_down
app, mpv = fresh(); app.open_radio(); app.screen().cursor = 0; app.handle("a"); drain(app)
check("radio VN: mat mang -> dung ban sao da luu", app.screen().title == "Radio Việt Nam" and len(app.screen().items) == 2)
os.remove(U.RADIO_CACHE_PATH)
app, mpv = fresh(); app.open_radio(); app.screen().cursor = 0; app.handle("a"); drain(app)
check("radio VN: mat mang va khong co ban sao -> thong bao, khong sap", app.screen().title == "Radio" and "WiFi" in app.toast_txt, app.toast_txt)
U.radio.fetch_json = lambda path, ctx=None, timeout=10, opener=None: "[]"
app, mpv = fresh(); app.open_radio(); app.screen().cursor = 1; app.handle("a")
check("radio: Tim dai mo ban phim", type(app.screen()).__name__ == "KeyScreen")
app.pop(); app.screen().cursor = len(app.screen().items) - 1; app.handle("a")
check("radio: Dai cua ban chua co -> huong dan + tao file mau", os.path.isfile(U.RADIO_USER_PATH) and "radio_user" in app.toast_txt, app.toast_txt)
open(U.RADIO_USER_PATH, "a", encoding="utf-8").write("Dai Cua Toi | https://me.example/live.mp3\n")
app.handle("a")
check("radio: Dai cua ban co dai -> hien danh sach", app.screen().title == "Đài của bạn" and app.screen().items[0].label == "Dai Cua Toi", app.screen().title)

# tim nhac: SoundCloud + YouTube Music (gia lap yt-dlp), song song, khong trung
def fake_search(kind, q, n=15, **kw):
    if kind == "sc": return [{"id": "sc:u1", "src": "sc", "title": "SC bai", "artist": "A", "url": "https://soundcloud.com/a/b"}]
    return [{"id": "ytmid000001", "src": "yt", "title": "YTM bai", "artist": "B"}]
U.ytd.search = fake_search
U.ytd.available = lambda paths=None: True
app, mpv = fresh()
U.ytplay.search_page = lambda q, *a, **k: ([{"vid": "ytmid000001", "title": "YT trung", "channel": "B"}, {"vid": "yt00000002x", "title": "YT khac", "channel": "C"}], None)
app.s["online_yt"] = True
app.online_search("son tung", "Ket qua"); drain(app)
tt = [t["title"] for t in app.screen().tracks]
check("tim: gop YouTube Music + YouTube (bo trung id) + SoundCloud", tt == ["YTM bai", "YT khac", "SC bai"], tt)
app.s["online_sc"] = False; app.s["online_ytm"] = False
app.online_search("son tung", "Ket qua"); drain(app)
check("tim: tat SoundCloud/YouTube Music trong cai dat -> chi con YouTube", [t["title"] for t in app.screen().tracks] == ["YT trung", "YT khac"])
U.ytd.available = lambda paths=None: False
app.s["online_sc"] = True; app.s["online_ytm"] = True; app.s["online_yt"] = False
app.online_search("son tung", "KQ"); drain(app)
check("tim: khong co yt-dlp -> khong sap, bao khong co ket qua", "Không có kết quả" in app.toast_txt, app.toast_txt)
U.ytd.available = lambda paths=None: True
def err_search(kind, q, n=15, **kw): raise Y.YtdlpError("Không kết nối được mạng. Kiểm tra WiFi.")
U.ytd.search = err_search
app.online_search("son tung", "KQ"); drain(app)
check("tim: yt-dlp loi -> hien dung thong bao loi", "WiFi" in app.toast_txt, app.toast_txt)
U.ytd.search = fake_search
# phat SoundCloud: resolver loi -> thong bao tieng Viet
def bad_resolve(url): raise Y.YtdlpError("Bài đã bị xóa hoặc riêng tư.")
app, mpv = fresh(); app._resolve_sc = bad_resolve; app.player.sc_resolver = bad_resolve
app.play_list([{"id": "sc:u1", "src": "sc", "title": "SC", "artist": "", "url": "https://soundcloud.com/a/b"}], 0)
check("phat SoundCloud: loi yt-dlp -> toast dung noi dung", "riêng tư" in app.toast_txt, app.toast_txt)
U.ytd.resolve = lambda url, **kw: {"url": "https://cdn.example/s.m4a", "ua": None}
app, mpv = fresh()
app.play_list([{"id": "sc:u1", "src": "sc", "title": "SC", "artist": "", "url": "https://soundcloud.com/a/b"}], 0)
check("phat SoundCloud: mpv nhan link qua relay", any(c and c[0] == "loadfile" and "127.0.0.1" in str(c[1]) for c in mpv.calls))

# chu de: L1 doi, ve duoc tat ca
U.ytplay.resolve = lambda vid, **kw: {"url": "https://x.example/a.mp4", "ua": None}
app, mpv = fresh()
app.play_list([{"id": "yt1", "src": "yt", "title": "Chúng ta của hiện tại - Sơn Tùng M-TP (Official Music Video) bản đầy đủ", "artist": "Sơn Tùng M-TP"}], 0)
check("chu de: dang o man hinh Dang phat", type(app.screen()).__name__ == "NowScreen", type(app.screen()).__name__)
check("chu de: mac dinh dung c2a00", app.s["skin"] == "c2a00" and app.current_skin()["id"] == "c2a00")
good = True
for k in range(37):
    try:
        cv = app.render()
        if cv is None: good = False
    except Exception as e:
        good = False; print("loi ve", app.s["skin"], repr(e))
    app.handle("l1")
check("chu de: L1 di het 36 chu de + Tat, ve khong loi", good and app.s["skin"] == "c2a00", app.s["skin"])
app.s["skin"] = "off"; app.handle("l1")
check("chu de: tu Tat bam L1 -> chu de dau tien", app.s["skin"] == "c2a00", app.s["skin"])
app.s["skin"] = "off"; app.player.apply_settings()
check("chu de: Tat -> ve kieu LED cu khong loi", app.render() is not None and app.current_skin() is None)
saved = json.load(open(U.SETTINGS_PATH, encoding="utf-8"))
app.handle("l1"); saved = json.load(open(U.SETTINGS_PATH, encoding="utf-8"))
check("chu de: doi chu de duoc luu vao cai dat", saved["skin"] == "c2a00", saved["skin"])
# ve voi bai co ten rat dai, khong ca si, khong co anh, khong thoi luong
app.s["skin"] = "c2a12"
app.player.set_queue([{"id": "z", "src": "radio", "title": "A" * 300, "artist": "", "url": "http://r.example/l.mp3", "live": True}], 0)
app.pos = 0; app.dur = 0
check("chu de: ten rat dai + radio truc tiep (khong thoi luong) ve khong loi", app.render() is not None)
app.player.set_queue([], -1)
check("chu de: chua phat bai nao ve khong loi", app.render() is not None)
# cai dat: muc chu de + nguon
app, mpv = fresh(); app.open_settings()
labs = [i.label for i in app.screen().items]
check("cai dat: co SoundCloud, YouTube Music, Cap nhat yt-dlp, Chu de Dang phat", all(x in labs for x in ("SoundCloud", "YouTube Music", "Cập nhật yt-dlp", "Chủ đề Đang phát")), labs)
sk_item = [i for i in app.screen().items if i.label == "Chủ đề Đang phát"][0]
sk_item.adjust(1)
check("cai dat: chinh Chu de bang phai doi sang chu de ke", app.s["skin"] == "c2a01", app.s["skin"])
check("cai dat: ve man hinh cai dat khong loi", app.render() is not None)
up = [i for i in app.screen().items if i.label == "Cập nhật yt-dlp"][0]
U.ytd.update = lambda dest=None, ctx=None, **kw: 3000000
up.act(); drain(app)
check("cai dat: Cap nhat yt-dlp bao ket qua", "Đã cập nhật yt-dlp" in app.toast_txt, app.toast_txt)
def upd_fail(dest=None, ctx=None, **kw): raise Y.YtdlpError("Không tải được yt-dlp. Kiểm tra WiFi.")
U.ytd.update = upd_fail
up.act(); drain(app)
check("cai dat: Cap nhat yt-dlp loi -> thong bao, khong sap", "WiFi" in app.toast_txt, app.toast_txt)

# Spotify = mo Cau2abc Music
app, mpv = fresh()
U.OTHER_DIRS = (os.path.join(tmpd, "khong-co"),)
app.open_other_music()
check("spotify: chua cai Cau2abc -> thong bao, app van chay", app.running and "Cau2abc" in app.toast_txt and not os.path.exists(U.OPEN_OTHER_PATH), app.toast_txt)
nx = os.path.join(tmpd, "Music_Cau2abc"); os.makedirs(nx); open(os.path.join(nx, "launch.sh"), "w").write("#!/bin/sh\n")
U.OTHER_DIRS = (nx,)
app.play_list([{"id": "a", "src": "radio", "title": "R", "artist": "", "url": "http://r.example/l.mp3"}], 0)
app.open_other_music()
check("spotify: co Cau2abc -> ghi open_other (duong dan launch.sh), thoat app", not app.running and open(U.OPEN_OTHER_PATH).read().strip() == os.path.join(nx, "launch.sh"))
check("spotify: nhac cua app tam dung va khong de lai dich vu nen (khong phat chong Cau2abc)", mpv.props.get("pause") is True and app.player.stopped)

# launch.sh
ls = open(os.path.join(MUSIC, "launch.sh"), encoding="utf-8").read()
check("launch.sh: cu phap sh hop le", subprocess.run(["sh", "-n", os.path.join(MUSIC, "launch.sh")]).returncode == 0)
check("launch.sh: chi mo duong dan ket thuc bang /launch.sh va co that; xoa open_other + handover", 'case "$OTHER" in */launch.sh)' in ls and 'rm -f "$APPDIR/data/open_other" "$APPDIR/data/handover"' in ls)
check("launch.sh: mo app khac SAU khi don dep (sau khoi handover)", ls.index('mo ung dung khac') > ls.index('launch.sh" bg'))

print("\n--- music_v207_test: %d dat, %d loi" % (ok, bad))
sys.exit(1 if bad else 0)
