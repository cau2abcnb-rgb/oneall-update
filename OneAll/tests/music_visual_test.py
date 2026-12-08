# -*- coding: utf-8 -*-
"""Kiem thu: hieu ung LED theo nhac, anh bia, loi bai hat + cac loi da sua (hoi quy).
Chay: python3 tests/music_visual_test.py   (khong can man hinh, khong can mang)."""
import sys, os, tempfile, importlib.util, queue, json, shutil, struct
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "Relax", "Music"))
sys.path.insert(0, os.path.join(ROOT, "Relax", "GiaiTri"))
import importlib.util
_spec = importlib.util.spec_from_file_location("music_ui", os.path.join(ROOT, "Relax", "Music", "ui.py"))
U = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(U)
import music_core as mc
import player as P
import gfx

ok = bad = 0
def check(name, cond, info=""):
    global ok, bad
    if cond: ok += 1; print("PASS", name)
    else: bad += 1; print("FAIL", name, info)

gfx.init_backend(prefer="pil", probe=False)
TMP = tempfile.mkdtemp()
MUSIC = os.path.join(TMP, "Music"); os.makedirs(MUSIC)
U.DATA = os.path.join(TMP, "data")
U.SETTINGS_PATH = os.path.join(U.DATA, "settings.json")
U.LISTS_PATH = os.path.join(U.DATA, "lists.json")
U.NOW_PATH = os.path.join(U.DATA, "now.txt")
U.CONTROL_PATH = os.path.join(U.DATA, "control.txt")
U.ART_DIR = os.path.join(U.DATA, "art"); U.LYR_DIR = os.path.join(U.DATA, "lyrics")
U.LOG = os.path.join(TMP, "music.log")

class FakeMpv:
    alive = True
    def __init__(self): self.calls = []; self.props = {}
    def cmd(self, *a): self.calls.append(("cmd",) + a)
    def set(self, k, v): self.props[k] = v
    def overlay(self, *a): pass
    def observe(self, *a): pass

def fresh(resolver=None, now=1000.0, settings=None, music=MUSIC):
    os.makedirs(U.DATA, exist_ok=True)
    if os.path.exists(U.LISTS_PATH):          # moi test bat dau voi yeu thich/playlist rong
        os.remove(U.LISTS_PATH)
    s = dict({"music_root": music, "online_yt": False, "online_archive": False}, **(settings or {}))
    mc.save_settings(U.SETTINGS_PATH, mc.clean_settings(s))
    return U.App(None, mpv=FakeMpv(), pad=None, now=lambda: now, resolver=resolver)

def settle(app, secs=3.0):
    import time as _t
    end = _t.time() + secs
    while _t.time() < end:
        try:
            done, res = app.bgq.get(timeout=0.05)
        except queue.Empty:
            continue
        done(res); return

def mk_track(name, artist="", src="sd", title=None):
    p = os.path.join(MUSIC, name)
    if not os.path.exists(p): open(p, "wb").close()
    return {"id": p, "path": p, "src": "sd", "title": title or os.path.splitext(name)[0], "artist": artist}

def _png_idat(raw):
    """Gom du lieu IDAT cua PNG va giai nen."""
    i, data = 8, b""
    while i < len(raw):
        ln = _st.unpack(">I", raw[i:i + 4])[0]; tag = raw[i + 4:i + 8]
        if tag == b"IDAT": data += raw[i + 8:i + 8 + ln]
        i += 12 + ln
    return _z.decompress(data)
# ============================================================ LED: mpv tu ve (lavfi-complex)
viz_led = mc.viz_lavfi("led"); viz_wave = mc.viz_lavfi("wave")
check("viz: LED cột dùng showfreqs + lưới chấm (blend)", "showfreqs" in viz_led and "blend=all_mode=multiply" in viz_led
      and viz_led.startswith("[aid1]") and viz_led.endswith("[vo]"))
check("viz: LED sóng dùng showwaves", "showwaves" in viz_wave and "showfreqs" not in viz_wave)
check("viz: kiểu khác -> chuỗi rỗng (tắt)", mc.viz_lavfi("disc") == "" and mc.viz_lavfi("cover") == "")
check("viz: mật độ mặc định 64x48 ô, phóng lại 1024x768", "scale=64:48:flags=area" in viz_led and "scale=1024:768:flags=neighbor" in viz_led)
mask_path = os.path.join(TMP, "mask.png")
mc.write_dot_mask(mask_path, w=120, h=60, pitch=20, dot=15)
import struct as _st, zlib as _z
raw = open(mask_path, "rb").read()
okpng = raw[:8] == b"\x89PNG\r\n\x1a\n"
ww, hh, bd, ct = _st.unpack(">IIBB", raw[16:26])
check("mặt nạ: PNG đúng kích thước và kiểu RGB", okpng and ww == 120 and hh == 60 and bd == 8 and ct == 2, (ww, hh, bd, ct))
pix = _png_idat(raw)
check("mặt nạ: có cả điểm sáng (255) và điểm tối (0)", 255 in pix and 0 in pix)
check("mặt nạ: đủ dữ liệu (h * (1 + 3w) byte)", len(pix) == 60 * (1 + 3 * 120), len(pix))

# ============================================================ loi bai hat
LRC = "[ar:Ca si]\n[00:01.50]Dong mot\n[00:05.00][00:20.00]Dong lap lai\n[00:09.25]Dong ba\n"
lyr = mc.parse_lyrics(LRC)
check("LRC: doc dong dong bo", [t for t, _ in lyr["synced"]] == [1.5, 5.0, 9.25, 20.0], lyr["synced"])
check("LRC: bo tag [ar:] va dung noi dung", lyr["synced"][0][1] == "Dong mot")
check("LRC: mot dong nhieu moc thoi gian", sum(1 for _, t in lyr["synced"] if t == "Dong lap lai") == 2)
plain = mc.parse_lyrics("Dong A\n\n  Dong B  \n")
check("loi thuong: bo dong trong, giu thu tu", plain["plain"] == ["Dong A", "Dong B"] and not plain["synced"])
check("chi so dong dang hat", mc.lyric_index(lyr["synced"], 0.5) == -1 and mc.lyric_index(lyr["synced"], 6.0) == 1
      and mc.lyric_index(lyr["synced"], 99) == 3)
lr = mc.lyrics_from_lrclib({"syncedLyrics": LRC, "plainLyrics": "x"})
check("lrclib: uu tien ban dong bo", lr and lr["state"] == "done" and len(lr["synced"]) == 4)
check("lrclib: khong co loi -> None", mc.lyrics_from_lrclib({"syncedLyrics": None, "plainLyrics": ""}) is None)
import music_archive as ia
u = ia.build_lrclib_url("Son Tung M-TP", "Chac ai do se ve", 210)
check("lrclib: URL dung tham so va ma hoa", "track_name=Chac+ai+do+se+ve" in u and "duration=210" in u and "artist_name=" in u, u)

# ============================================================ anh bia
from PIL import Image
buf_jpg = os.path.join(TMP, "cover.jpg")
Image.new("RGB", (300, 300), (200, 30, 80)).save(buf_jpg, quality=90)
orig_bytes = open(buf_jpg, "rb").read()
side = os.path.join(MUSIC, "Side - Bai co anh.mp3"); open(side, "wb").close()
shutil.copy(buf_jpg, os.path.join(MUSIC, "Side - Bai co anh.jpg"))
check("anh bia: anh cung ten file (.jpg)", mc.local_cover_bytes(side) == orig_bytes)
mp3_emb = os.path.join(ROOT, "tests", "_none.mp3")
check("anh bia: file khong co anh -> None", mc.local_cover_bytes(mk_track("Khong anh.mp3")["path"]) is None)
check("ID3: file khong phai ID3 -> None", mc.id3_cover(mk_track("Khong anh.mp3")["path"]) is None)
# ID3 v2.4 gia lap: tag co 1 frame APIC
def make_id3(img, ver=4):
    body = b"\x00" + b"image/jpeg\x00" + b"\x03" + b"\x00" + img   # enc=ISO, mime, loai, mo ta rong, anh
    if ver == 4:
        sz = bytes([(len(body) >> 21) & 127, (len(body) >> 14) & 127, (len(body) >> 7) & 127, len(body) & 127])
    else:
        sz = struct.pack(">I", len(body))
    frame = b"APIC" + sz + b"\x00\x00" + body
    t = frame
    tsz = [(len(t) >> 21) & 127, (len(t) >> 14) & 127, (len(t) >> 7) & 127, len(t) & 127]
    return b"ID3" + bytes([ver, 0, 0]) + bytes(tsz) + t
for v in (3, 4):
    p = os.path.join(TMP, "id3_v%d.mp3" % v)
    open(p, "wb").write(make_id3(orig_bytes, v) + b"\xff\xfb\x90\x00" * 4)
    check("ID3 v2.%d: doc anh APIC gia lap" % (v - 1), mc.id3_cover(p) == orig_bytes)

# ============================================================ loi hoi quy da sua
# 1) Nut NEXT khi bai ke tiep loi (mang) -> khong duoc lam sap app, tu bo qua bai loi
def flaky(vid):
    if vid == "b":
        raise RuntimeError("het mang")
    return {"url": "https://x/y.mp3", "ua": None}
app = fresh(resolver=flaky)
ytq = [{"id": "a", "src": "yt", "title": "A", "artist": ""}, {"id": "b", "src": "yt", "title": "B", "artist": ""},
       {"id": "c", "src": "yt", "title": "C", "artist": ""}]
app.play_list(ytq, 0)
app.push(U.NowScreen())
try:
    app.handle("right")
    check("hoi quy: NEXT co bai loi khong sap app", app.player.current()["title"] == "C", app.player.current())
except Exception as e:
    check("hoi quy: NEXT co bai loi khong sap app", False, repr(e))
# 2) Het bai (eof) ma bai ke tiep loi -> khong nem ngoai le
app = fresh(resolver=flaky)
app.play_list(ytq[:2] + [{"id": "c", "src": "yt", "title": "C", "artist": ""}], 0)
app.loaded = True
try:
    app.on_eof()
    check("hoi quy: EOF bo qua bai loi khong sap", app.player.current()["title"] == "C")
except Exception as e:
    check("hoi quy: EOF bo qua bai loi khong sap", False, repr(e))
# 3) Shuffle + lap 'tat' phai dung sau khi phat het (truoc day lap vo tan)
q = [mk_track("S%d.mp3" % i) for i in range(4)]
import random
pl = set(); idx = -1; seen = []
for _ in range(10):
    nxt = P.next_index(4, idx, repeat="off", shuffle=True, rng=random.Random(1), played=pl)
    if nxt is None: break
    pl.add(nxt); idx = nxt; seen.append(nxt)
check("hoi quy: shuffle+tat lap dung sau 4 bai, khong lap lai", len(seen) == 4 and len(set(seen)) == 4 and nxt is None, seen)
# 4) Vi tri/ thoi luong reset khi sang bai moi
app = fresh(); app.play_list([mk_track("P1.mp3"), mk_track("P2.mp3")], 0)
app.pos, app.dur, app.loaded = 200.0, 210.0, True
app.on_eof()
check("hoi quy: sang bai moi reset pos/dur", app.pos == 0.0 and app.dur == 0.0, (app.pos, app.dur))
# 5) Trang chu: so luong yeu thich cap nhat ngay (truoc day giu so cu)
app = fresh()
app.toggle_fav(mk_track("F1.mp3", title="F1"))
home_sub = [it.sub for it in app.stack[0].items if it.label == "Yêu thích"][0]
check("hoi quy: trang chu cap nhat so yeu thich", home_sub == "1 bài", home_sub)
# 6) Man yeu thich: bo thich xong thi item biến mất khoi danh sach
app = fresh()
t1 = mk_track("F1.mp3", title="F1")
app.toggle_fav(t1)
app.open_favorites()
scr = app.screen()
check("yeu thich: co 1 muc truoc khi bo", len(scr.items) == 1)
app.toggle_fav(scr.items[0].track)
check("hoi quy: bo yeu thich xong danh sach cap nhat", len(app.screen().items) == 0, len(app.screen().items))
# 7) Cai dat: bam A doi trang thai -> dong hien thi doi theo ngay
app = fresh(); app.open_settings()
shuf = [i for i in app.screen().items if i.label == "Phát ngẫu nhiên"][0]
shuf.act()
shuf2 = [i for i in app.screen().items if i.label == "Phát ngẫu nhiên"][0]
check("hoi quy: cong tac hien thi doi ngay sau khi bam", shuf2.on is True and app.s["shuffle"] is True)
app.screen().cursor = [i.label for i in app.screen().items].index("Âm lượng")
app.screen().items[app.screen().cursor].adjust(1)
vol = [i for i in app.screen().items if i.label == "Âm lượng"][0]
check("hoi quy: thanh am luong hien dung gia tri moi", vol.vlabel == "75%" and vol.value == 0.75, (vol.vlabel, vol.value))
# 8) Hen gio khong tu chay sau khi mo lai app
app = fresh(); app._sleep(30)
app2 = fresh()
check("hoi quy: hen gio khong khoi phuc khi mo lai", app2.s["sleep_min"] == 0 and app2.player.sleep_end is None)
# 9) clean_settings phai thuc su ap gioi han (truoc day ket qua bi bo)
app = fresh(); app.s["volume"] = 999; app._setv("volume", 999)
check("hoi quy: am luong bi keo ve 100 toi da", app.s["volume"] == 100, app.s["volume"])
# 10) now.txt dong goi san phai la 'none' (truoc day la bai ma 'Mua' dang phat)
shipped = open(os.path.join(ROOT, "Relax", "Music", "data", "now.txt"), encoding="utf-8").read().splitlines()
check("hoi quy: now.txt dong goi khong con bai ma", len(shipped) >= 5 and shipped[2] == "none", shipped)
# 11) Mo thu vien: quet nen, khong dong bang man hinh
app = fresh(); app.open_library(); settle(app)
check("thu vien: quet nen roi hien danh sach", app.screen().title == "Thư viện trong thẻ" and len(app.screen().items) >= 1)

# ============================================================ tinh nang: kieu hien thi & anh/loi
app = fresh(settings={"view": "led"}); app.play_list([mk_track("L1.mp3")], 0)
check("LED: bat che do LED -> mpv nhan chuoi lavfi-complex", app.mpv.props.get("lavfi-complex", "").startswith("[aid1]"))
app._setv("view", "disc")
check("LED: tat LED -> xoa lavfi-complex", app.mpv.props.get("lavfi-complex") == "")
check("LED: vong lap luu 'view' hop le", mc.clean_settings({"view": "lung_tung"})["view"] == "disc"
      and mc.clean_settings({"view": "led"})["view"] == "led")
check("cai dat: anh bia & loi co gia tri mac dinh dung", mc.clean_settings({})["lyrics"] is True
      and mc.clean_settings({})["cover_mode"] == "auto")

# loi dong bo tu file .lrc cung thu muc
mk = mk_track("Lyr Song - Co loi.mp3", artist="Lyr Song", title="Co loi")
open(os.path.join(MUSIC, "Lyr Song - Co loi.lrc"), "w", encoding="utf-8").write(LRC)
app = fresh(); app.play_list([mk], 0)
lyr_now = app.lyrics_for(mk)
check("loi: doc .lrc cung thu muc (state done)", lyr_now["state"] == "done" and len(lyr_now["synced"]) == 4)
check("loi: tat hien loi -> None", (lambda a: (a.s.__setitem__("lyrics", False), a.lyrics_for(mk))[1])(fresh()) is None)

# ve cac kieu hien thi khong loi (khoi tao that voi backend PIL)
for view in ("disc", "led", "cover"):
    app = fresh(settings={"view": view, "lyrics": True})
    app.play_list([mk], 0); app.pos = 6.0; app.dur = 200.0
    try:
        cv = app.render()
        check("ve man 'Dang phat' kieu %s khong loi" % view, cv.w == 1024 and cv.h == 768)
    except Exception as e:
        check("ve man 'Dang phat' kieu %s khong loi" % view, False, repr(e))

# anh bia: lay anh cung ten file, cat vuong dung kich thuoc
app = fresh(settings={"view": "cover"})
img = app.art_image(mk_track("Side - Bai co anh.mp3", artist="Side", title="Bai co anh"), 340)
check("anh bia: tao anh 340x340 tu file .jpg cung ten", img is not None and img.size == (340, 340),
      None if img is None else img.size)
# anh rieng: duong dan ngoai
ext_img = os.path.join(TMP, "anh_ngoai.png"); Image.new("RGB", (50, 80), (0, 200, 0)).save(ext_img)
app = fresh(settings={"view": "cover", "cover_mode": "custom", "cover_custom": ext_img})
img2 = app.art_image(mk_track("Khong anh.mp3"), 340)
check("anh rieng: dung anh ngoai du bai khong co anh", img2 is not None and img2.size == (340, 340))
# nhap duong dan anh sai -> khong doi cai dat
app = fresh(); app.open_settings()
app.screen().cursor = [i.label for i in app.screen().items].index("Ảnh riêng")
app.handle("a")                              # mo 'Anh rieng' tu man Cai dat, nhu nguoi dung
ks = app.screen()
ks.text = "/khong/co/file.jpg"; app.on_submit = None
ks.on_submit(ks.text)
check("anh rieng: duong dan sai thi giu man nhap, khong luu", app.s["cover_custom"] == "" and isinstance(app.screen(), U.KeyScreen))
ks.on_submit(ext_img)
check("anh rieng: duong dan dung thi luu va quay lai cai dat", app.s["cover_custom"] == ext_img
      and app.s["cover_mode"] == "custom" and isinstance(app.screen(), U.SettingsScreen))

# ============================================================ mpv that: lavfi-complex ve khung hinh
import shutil, subprocess, socket, time, struct as _st2, math as _m
if shutil.which("mpv"):
    wav = os.path.join(TMP, "tone.wav")
    import wave
    with wave.open(wav, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100)
        w.writeframes(b"".join(_st2.pack("<h", int(12000 * _m.sin(2 * _m.pi * 220 * i / 44100))) for i in range(44100 * 3)))
    outdir = os.path.join(TMP, "vizframes"); os.makedirs(outdir)
    mc.ensure_viz_mask("thua", "lua")
    sock_path = os.path.join(TMP, "m2.sock")
    proc = subprocess.Popen(["mpv", "--no-config", "--idle=yes", "--vo=image", "--vo-image-outdir=" + outdir,
                             "--ao=null", "--input-ipc-server=" + sock_path, "--msg-level=all=error"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    sk = socket.socket(socket.AF_UNIX); sk.connect(sock_path); sk.settimeout(0.3)
    buf = b""
    def _send(*a): sk.sendall((json.dumps({"command": list(a)}) + "\n").encode())
    def _drain(t):
        global buf
        end = time.time() + t
        while time.time() < end:
            try: buf += sk.recv(65536)
            except socket.timeout: pass
    _send("set_property", "lavfi-complex", mc.viz_lavfi("led", "lua", "thua"))   # doi luc dang chay (nhu app)
    _send("loadfile", wav, "replace")
    _drain(2.5)
    _send("quit")
    try: proc.wait(timeout=5)
    except Exception: proc.kill()
    frames = len(os.listdir(outdir))
    errs = [l for l in buf.split(b"\n") if b'"error":"' in l and b'"success"' not in l]
    check("mpv thật: chuỗi LED chạy không lỗi", not errs, errs[:1])
    check("mpv thật: mpv ra khung hình LED (>= 20 khung/2.5s)", frames >= 20, frames)
else:
    print("SKIP mpv thật (không có mpv)")


# ============================================================ tuy chon moi: mau va mat do
check("tùy chọn: màu LED lấy đúng ảnh gradient của bảng", mc.viz_grad_path("lua") in mc.viz_lavfi("led", "lua", "vua") and mc.viz_grad_path("xanh") not in mc.viz_lavfi("led", "lua", "vua"))
check("tùy chọn: mật độ thưa = lưới 32x24", "scale=32:24:flags=area" in mc.viz_lavfi("led", "xanh", "thua"))
check("tùy chọn: mật độ dày = lưới 128x96", "scale=128:96:flags=area" in mc.viz_lavfi("wave", "xanh", "day"))
gp = mc.write_gradient(os.path.join(TMP, "grad.png"), ["0xff0000", "0x0000ff"], w=8, h=5)
graw = open(gp, "rb").read()
gw, gh = _st.unpack(">II", graw[16:24])
gpix = _png_idat(graw)
check("gradient: PNG đúng kích thước", gw == 8 and gh == 5, (gw, gh))
check("gradient: hàng đầu là màu đầu (đỏ), hàng cuối là màu cuối (xanh dương)",
      gpix[1:4] == b"\xff\x00\x00" and gpix[len(gpix) - 25 + 1:len(gpix) - 25 + 4] == b"\x00\x00\xff", (gpix[1:4], gpix[len(gpix) - 24:len(gpix) - 21]))
check("tùy chọn: mặt nạ theo mật độ là file khác nhau", mc.viz_mask_path("thua") != mc.viz_mask_path("day"))
check("tùy chọn: giá trị lạ -> về mặc định", mc.clean_settings({"led_palette": "x", "led_density": "y"})["led_palette"] == "xanh"
      and mc.clean_settings({"led_palette": "x", "led_density": "y"})["led_density"] == "vua")
check("tùy chọn: lưu và đọc lại đúng", mc.clean_settings({"led_palette": "tim", "led_density": "day"})["led_density"] == "day")
import time as _tm
t0 = _tm.time(); mc.write_dot_mask(os.path.join(TMP, "dense.png"), density="day"); dt = _tm.time() - t0
check("tùy chọn: tạo mặt nạ mật độ dày dưới 5 giây", dt < 5.0, round(dt, 2))
dens = open(os.path.join(TMP, "dense.png"), "rb").read()
check("tùy chọn: mặt nạ dày là PNG hợp lệ", dens[:8] == b"\x89PNG\r\n\x1a\n")
app = fresh(settings={"view": "led", "led_palette": "tim", "led_density": "thua"})
app.play_list([mk_track("Opt.mp3")], 0)
af_now = app.mpv.props.get("lavfi-complex", "")
check("tùy chọn: áp dụng màu + mật độ vào mpv", mc.viz_grad_path("tim") in af_now and "scale=32:24" in af_now, af_now[:60])
app._setv("led_density", "day")
check("tùy chọn: đổi mật độ khi đang chạy cập nhật mpv", "scale=128:96" in app.mpv.props.get("lavfi-complex", ""))


# ============================================================ sua them: log mang gon, LED fallback, xoa playlist
import urllib.error
def _run_bg(app, work):
    res = {}
    app.bg(work, lambda r: res.setdefault("r", r))
    end = time.time() + 3
    while "r" not in res and time.time() < end:
        try:
            d, r = app.bgq.get(timeout=0.05)
            d(r)
        except queue.Empty:
            pass
    return res.get("r")
import time
app = fresh()
logp = U.LOG
if os.path.exists(logp): os.remove(logp)
def _net_fail(): raise urllib.error.URLError("khong co Internet")
_run_bg(app, _net_fail)
logtxt = open(logp, encoding="utf-8").read() if os.path.exists(logp) else ""
check("log: lỗi mạng ghi đúng 1 dòng, không có traceback", logtxt.count("\n") == 1 and "Traceback" not in logtxt, repr(logtxt[:120]))
def _bug(): raise ValueError("loi lap trinh")
_run_bg(app, _bug)
logtxt = open(logp, encoding="utf-8").read()
check("log: lỗi lập trình vẫn có traceback", "Traceback" in logtxt)

app = fresh()
app.lists["playlists"]["Chill"] = []
app.save()
app.del_playlist("Chill")
check("xóa playlist: lần 1 chỉ xác nhận, chưa xóa", "Chill" in app.lists["playlists"])
app.del_playlist("Chill")
check("xóa playlist: lần 2 mới xóa", "Chill" not in app.lists["playlists"])
app = fresh()
app.lists["playlists"]["Chill"] = [{"id": "/a.mp3", "path": "/a.mp3", "title": "A", "artist": "", "src": "sd"},
                                   {"id": "/b.mp3", "path": "/b.mp3", "title": "B", "artist": "", "src": "sd"}]
app.save()
tr = app.lists["playlists"]["Chill"][0]
app.del_from_playlist("Chill", tr); app.del_from_playlist("Chill", tr)
check("gỡ bài: nhấn 2 lần thì bài bị gỡ, bài khác còn", [t["id"] for t in app.lists["playlists"]["Chill"]] == ["/b.mp3"])
check("gỡ bài: có bài trong playlist thì không gỡ nhầm", len(app.lists["playlists"]["Chill"]) == 1)
try:
    mc.remove_playlist({"playlists": {}}, "khong co"); check("core: xóa playlist không có -> báo lỗi", False)
except ValueError:
    check("core: xóa playlist không có -> báo lỗi", True)


print()
print("--- music_visual_test: %d dat, %d loi" % (ok, bad))
sys.exit(1 if bad else 0)
