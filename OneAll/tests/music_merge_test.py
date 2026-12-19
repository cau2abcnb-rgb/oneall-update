# -*- coding: utf-8 -*-
"""Kiem thu phan gop tu 1.6.6 (v1.7.2): anh bia cho widget Dashboard, lenh next/prev, loi tu lrclib, LED mpv.
Chay: python3 tests/music_merge_test.py   (khong can man hinh, khong can mang; ffmpeg co thi kiem them bo loc lavfi)."""
import sys, os, tempfile, importlib.util, queue, json, shutil, struct, subprocess, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "Relax", "Music"))
sys.path.insert(0, os.path.join(ROOT, "Relax", "GiaiTri"))
_spec = importlib.util.spec_from_file_location("music_ui", os.path.join(ROOT, "Relax", "Music", "ui.py"))
U = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(U)
import music_core as mc
import music_archive as ia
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
U.LAST_PATH = os.path.join(U.DATA, "last.json"); U.PID_PATH = os.path.join(U.DATA, "player.pid"); U.HANDOVER_PATH = os.path.join(U.DATA, "handover")
U.ART_DIR = os.path.join(U.DATA, "art"); U.LYR_DIR = os.path.join(U.DATA, "lyrics")
U.LOG = os.path.join(TMP, "music.log")


class FakeMpv:
    alive = True
    def __init__(self): self.calls = []; self.props = {}
    def cmd(self, *a): self.calls.append(("cmd",) + a)
    def set(self, k, v): self.props[k] = v
    def overlay(self, *a): pass
    def observe(self, *a): pass


def fresh(settings=None, now=1000.0):
    os.makedirs(U.DATA, exist_ok=True)
    if os.path.exists(U.LISTS_PATH):
        os.remove(U.LISTS_PATH)
    s = dict({"music_root": MUSIC, "online_yt": False, "online_archive": False, "lyrics_online": False, "skin": "off"}, **(settings or {}))
    mc.save_settings(U.SETTINGS_PATH, mc.clean_settings(s))
    return U.App(None, mpv=FakeMpv(), pad=None, now=lambda: now)


def settle(app, secs=3.0):
    end = time.time() + secs
    while time.time() < end:
        try:
            done, res = app.bgq.get(timeout=0.05)
        except queue.Empty:
            continue
        done(res); return True
    return False


def mk_track(name, artist="", title=None):
    p = os.path.join(MUSIC, name)
    if not os.path.exists(p): open(p, "wb").close()
    return {"id": p, "path": p, "src": "sd", "title": title or os.path.splitext(name)[0], "artist": artist}


def jpeg_bytes():
    from PIL import Image
    import io
    b = io.BytesIO(); Image.new("RGB", (64, 64), (200, 30, 80)).save(b, "JPEG", quality=90)
    return b.getvalue()


def id3_with_cover(img):
    body = b"\x00" + b"image/jpeg\x00" + b"\x03" + b"\x00" + img
    sz = bytes([(len(body) >> 21) & 127, (len(body) >> 14) & 127, (len(body) >> 7) & 127, len(body) & 127])
    frame = b"APIC" + sz + b"\x00\x00" + body
    tsz = [(len(frame) >> 21) & 127, (len(frame) >> 14) & 127, (len(frame) >> 7) & 127, len(frame) & 127]
    return b"ID3" + bytes([4, 0, 0]) + bytes(tsz) + frame + b"\xff\xfb\x90\x00" * 4


# ============================================================ cai dat moi
d = mc.clean_settings({})
check("cai dat: led_engine mac dinh py, lyrics_online mac dinh bat", d["led_engine"] == "py" and d["lyrics_online"] is True)
check("cai dat: led_engine sai -> py", mc.clean_settings({"led_engine": "gpu"})["led_engine"] == "py")
check("cai dat: led_engine mpv giu nguyen", mc.clean_settings({"led_engine": "mpv"})["led_engine"] == "mpv")
check("cai dat: lyrics_online tat duoc", mc.clean_settings({"lyrics_online": 0})["lyrics_online"] is False)
check("cai dat cu (khong co khoa moi) van hop le", mc.clean_settings({"view": "disc", "led_style": "rain"})["led_engine"] == "py")

# ============================================================ viz_kind: khi nao mpv ve LED
vk = lambda **k: mc.viz_kind(dict({"view": "led", "led_engine": "mpv", "led_style": "wave"}, **k))
check("viz_kind: mpv + Song -> wave", vk() == "wave")
check("viz_kind: mpv + Cot -> led", vk(led_style="bars") == "led")
check("viz_kind: mpv + Vong/Mua -> '' (Python ve)", vk(led_style="rings") == "" and vk(led_style="rain") == "")
check("viz_kind: engine py -> ''", vk(led_engine="py") == "")
check("viz_kind: view dia/anh bia -> ''", vk(view="disc") == "" and vk(view="cover") == "")

# ============================================================ lavfi cua mpv + mat na/gradient
v_led, v_wave = mc.viz_lavfi("led"), mc.viz_lavfi("wave")
check("lavfi: cot dung showfreqs, song dung showwaves",
      "showfreqs" in v_led and "showwaves" not in v_led and "showwaves" in v_wave and "showfreqs" not in v_wave)
check("lavfi: vao [aid1], ra [vo]", v_led.startswith("[aid1]") and v_led.endswith("[vo]"))
check("lavfi: kieu la -> rong", mc.viz_lavfi("disc") == "")
check("lavfi: mat do vua = 64x48 o", "scale=64:48:flags=area" in v_led and "scale=1024:768:flags=neighbor" in v_led)
check("lavfi: mat do day = 128x96 o", "scale=128:96:flags=area" in mc.viz_lavfi("led", "xanh", "day"))
check("lavfi: bang mau sai -> xanh", mc.viz_lavfi("led", "khong_co") == mc.viz_lavfi("led", "xanh"))
check("mat do mpv: moi muc hop le", all(c > 0 and r > 0 for c, r in mc.VIZ_DENSITY.values()) and set(mc.VIZ_DENSITY) == set(mc.LED_DENSITY))
check("bang mau mpv: cung ten voi LED Python", set(mc.VIZ_PALETTES) == set(mc.LED_PALETTES))
import zlib
def png_ok(path, w, h):
    raw = open(path, "rb").read()
    ww, hh, bd, ct = struct.unpack(">IIBB", raw[16:26])
    return raw[:8] == b"\x89PNG\r\n\x1a\n" and (ww, hh, bd, ct) == (w, h, 8, 2)
mask = os.path.join(TMP, "mask.png"); grad = os.path.join(TMP, "grad.png")
mc.write_dot_mask(mask, w=120, h=60, pitch=20, dot=15)
mc.write_gradient(grad, mc.VIZ_PALETTES["lua"], w=40, h=30)
check("mat na cham: PNG RGB dung kich thuoc", png_ok(mask, 120, 60))
check("gradient: PNG RGB dung kich thuoc", png_ok(grad, 40, 30))
mc.VIZ_DIR = os.path.join(TMP, "viz")
check("ensure_viz_mask: tao du mat na + gradient", mc.ensure_viz_mask("thua", "tim") and os.path.isfile(mc.viz_mask_path("thua")) and os.path.isfile(mc.viz_grad_path("tim")))

# chay bo loc that bang ffmpeg (mpv dung chung libavfilter): do thi phai dung cu phap va ra duoc khung hinh
ff = shutil.which("ffmpeg")
if ff:
    for kind in ("led", "wave"):
        mc.ensure_viz_mask("vua", "xanh")
        graph = mc.viz_lavfi(kind).replace("[aid1]", "[0:a]")
        out = os.path.join(TMP, "frame_%s.png" % kind)
        r = subprocess.run([ff, "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=2", "-filter_complex", graph,
                            "-map", "[vo]", "-frames:v", "1", out], capture_output=True, text=True, timeout=120)
        ok_png = r.returncode == 0 and os.path.isfile(out)
        check("ffmpeg: bo loc '%s' chay duoc, ra khung hinh 1024x768" % kind, ok_png, (r.stderr or "")[-300:])
        if ok_png:
            from PIL import Image
            im = Image.open(out)
            check("ffmpeg: khung hinh '%s' kich thuoc dung" % kind, im.size == (1024, 768), im.size)
else:
    print("BO QUA: khong co ffmpeg, khong kiem duoc cu phap lavfi")

# ============================================================ player.apply_settings dat lavfi-complex
app = fresh({"view": "led", "led_engine": "mpv", "led_style": "wave"})
app.player.apply_settings()
check("player: LED mpv + Song -> lavfi-complex showwaves", "showwaves" in app.mpv.props.get("lavfi-complex", ""), app.mpv.props)
app.s.update(led_style="bars"); app.player.apply_settings()
check("player: LED mpv + Cot -> showfreqs", "showfreqs" in app.mpv.props["lavfi-complex"])
app.s.update(led_style="rings"); app.player.apply_settings()
check("player: Vong -> tat lavfi-complex", app.mpv.props["lavfi-complex"] == "")
app.s.update(led_style="wave", led_engine="py"); app.player.apply_settings()
check("player: engine Python -> tat lavfi-complex", app.mpv.props["lavfi-complex"] == "")
app.s.update(led_engine="mpv", view="disc"); app.player.apply_settings()
check("player: doi sang kieu Dia -> tat lavfi-complex", app.mpv.props["lavfi-complex"] == "")

# doi cai dat qua giao dien
app = fresh({"view": "led"}); app.open_settings()
eng = [i for i in app.screen().items if i.label == "Công cụ vẽ LED"][0]
eng.act()
check("cai dat: bam 'Cong cu ve LED' doi sang mpv va ap dung ngay",
      app.s["led_engine"] == "mpv" and "showwaves" in app.mpv.props.get("lavfi-complex", ""))
onl = [i for i in app.screen().items if i.label == "Tải lời từ mạng"][0]
onl.act()
check("cai dat: bam 'Tai loi tu mang' doi trang thai", app.s["lyrics_online"] is True)

# ============================================================ man Dang phat khi mpv ve LED: nen trong suot
app = fresh({"view": "led", "led_engine": "mpv", "led_style": "wave"})
app.play_list([mk_track("A.mp3", "Ca si", "Bai A")], 0); app.push(U.NowScreen())
cv = app.render()
px = cv.im.getpixel((512, 300))
check("LED mpv: giua man hinh trong suot (de lo nen mpv)", px[3] == 0, px)
check("LED mpv: tieu de van dac", cv.im.getpixel((10, 10))[3] == 255)
check("LED mpv: chan trang van dac", cv.im.getpixel((10, app.H - 10))[3] == 255)
app2 = fresh({"view": "led", "led_engine": "py"})
app2.play_list([mk_track("A.mp3", "Ca si", "Bai A")], 0); app2.push(U.NowScreen())
check("LED Python: giua man hinh dac (khong doi so voi truoc)", app2.render().im.getpixel((512, 300))[3] == 255)

# ============================================================ widget: anh bia + now.txt 6 dong
img = jpeg_bytes()
t_emb = mk_track("Co anh nhung.mp3", "Ca si", "Co anh nhung")
open(t_emb["path"], "wb").write(id3_with_cover(img))
app = fresh()
app.play_list([t_emb], 0); app.write_now()
lines = open(U.NOW_PATH, encoding="utf-8").read().split("\n")
check("now.txt: 6 dong + xuong dong cuoi", len(lines) == 7 and lines[6] == "", lines)
check("now.txt: dong 6 la dau hieu anh bia (khong rong)", lines[5] != "", lines)
cp = os.path.join(U.DATA, "cover.img")
check("cover.img: ghi dung anh nhung trong file mp3", os.path.isfile(cp) and open(cp, "rb").read() == img)
sig = lines[5]
app.write_now()
check("cover.img: khong ghi lai khi cung bai (dau hieu on dinh)", open(U.NOW_PATH, encoding="utf-8").read().split("\n")[5] == sig)
t_plain = mk_track("Khong anh.mp3", "Ca si", "Khong anh")
app.play_list([t_plain], 0); app.write_now()
check("now.txt: bai khong co anh -> dong 6 rong", open(U.NOW_PATH, encoding="utf-8").read().split("\n")[5] == "")
# anh roi canh bai
t_side = mk_track("Anh roi.mp3", "Ca si", "Anh roi")
open(os.path.join(MUSIC, "Anh roi.jpg"), "wb").write(img)
app.play_list([t_side], 0); app.write_now()
check("now.txt: anh roi cung ten -> dong 6 co gia tri", open(U.NOW_PATH, encoding="utf-8").read().split("\n")[5] != "")
# anh la (khong phai JPEG/PNG) bi bo
t_bad = mk_track("Anh la.mp3", "Ca si", "Anh la")
open(os.path.join(MUSIC, "Anh la.jpg"), "wb").write(b"GIF89a....")
app.play_list([t_bad], 0); app.write_now()
check("now.txt: anh khong phai JPEG/PNG bi bo qua", open(U.NOW_PATH, encoding="utf-8").read().split("\n")[5] == "")
# bai YouTube: tai anh bia ngam (gia lap mang)
fetched = []
def fake_bytes(url, timeout=12, limit=0):
    fetched.append(url); return img
ia.fetch_bytes = fake_bytes
t_yt = {"id": "abc123", "src": "yt", "title": "Bai YT", "artist": "Kenh"}
app.play_list([t_yt], 0); app.write_now()
check("YouTube: chua co anh -> dong 6 rong, bat dau tai", open(U.NOW_PATH, encoding="utf-8").read().split("\n")[5] == "")
settle(app)
check("YouTube: tai anh bia tu i.ytimg.com", fetched and "i.ytimg.com/vi/abc123" in fetched[0], fetched)
app.write_now()
check("YouTube: sau khi tai xong -> dong 6 co gia tri", open(U.NOW_PATH, encoding="utf-8").read().split("\n")[5] != "")
check("Archive: URL anh bia dung", ia.cover_url("ten id") == "https://archive.org/services/img/ten%20id")

# ============================================================ lenh next / prev tu Dashboard
app = fresh()
tracks = [mk_track("N1.mp3", title="N1"), mk_track("N2.mp3", title="N2"), mk_track("N3.mp3", title="N3")]
app.play_list(tracks, 0)
def send(cmd):
    open(U.CONTROL_PATH, "w", encoding="utf-8").write(cmd + "\n"); app.poll_control()
send("next")
check("control: next -> bai ke tiep", app.player.current()["title"] == "N2")
send("next"); send("prev")
check("control: prev -> bai truoc", app.player.current()["title"] == "N2")
check("control: file lenh bi xoa sau khi doc", not os.path.exists(U.CONTROL_PATH))
send("toggle")
check("control: toggle van hoat dong", app.paused is True)
send("lung tung")
check("control: lenh la bi bo qua, khong loi", app.player.current()["title"] == "N2")
check("control: next cap nhat now.txt", open(U.NOW_PATH, encoding="utf-8").read().split("\n")[0] == "N2")
app0 = fresh()
open(U.CONTROL_PATH, "w", encoding="utf-8").write("next\n"); app0.poll_control()
check("control: next khi chua phat bai nao -> khong loi", app0.player.current() is None)

# ============================================================ loi tu lrclib
LRC = "[00:01.00]Dong mot\n[00:05.00]Dong hai\n"
calls = []
def fake_lyrics(artist, title, duration=0, timeout=12):
    calls.append((artist, title)); return mc.lyrics_from_lrclib({"syncedLyrics": LRC})
ia.fetch_lyrics = fake_lyrics
app = fresh({"lyrics_online": True})
t_l = mk_track("Khong lrc.mp3", "Ca Si X", "Bai Y")
app.play_list([t_l], 0)
check("loi mang: lan dau chua co (dang tai ngam), khong chan giao dien", app.current_lyrics() is None)
settle(app)
lyr = app.current_lyrics()
check("loi mang: tai xong co loi dong bo", lyr and len(lyr["synced"]) == 2 and calls == [("Ca Si X", "Bai Y")], (lyr, calls))
check("loi mang: luu ban sao vao thu muc lyrics", os.path.isdir(U.LYR_DIR) and len(os.listdir(U.LYR_DIR)) == 1)
app.current_lyrics(); app.current_lyrics()
check("loi mang: khong tai lai nhieu lan", len(calls) == 1)
# mo lai app: doc tu ban da luu, khong goi mang
calls.clear()
app_b = fresh({"lyrics_online": True}); app_b.play_list([t_l], 0)
lyr_b = app_b.current_lyrics()
check("loi mang: lan sau doc tu ban da luu, khong goi mang", lyr_b and lyr_b["synced"][1][1] == "Dong hai" and not calls, (lyr_b, calls))
check("loi mang: ban luu co kieu du lieu dung (giay, cau)", isinstance(lyr_b["synced"][0][0], float) and isinstance(lyr_b["synced"][0][1], str))
# tat 'Tai loi tu mang' -> khong goi mang
calls.clear(); shutil.rmtree(U.LYR_DIR, ignore_errors=True)
app_c = fresh({"lyrics_online": False}); app_c.play_list([t_l], 0)
check("loi mang: tat cai dat -> khong goi mang, khong loi", app_c.current_lyrics() is None and not settle(app_c, 0.4) and not calls)
# file .lrc canh bai thang loi mang
calls.clear()
open(os.path.join(MUSIC, "Co lrc.lrc"), "w", encoding="utf-8").write("[00:02.00]Tu file\n")
app_d = fresh({"lyrics_online": True}); app_d.play_list([mk_track("Co lrc.mp3", "A", "B")], 0)
check("loi mang: file .lrc canh bai duoc uu tien, khong goi mang", app_d.current_lyrics()["synced"][0][1] == "Tu file" and not calls)
# thieu ten bai hoac ca si -> khong goi
app_e = fresh({"lyrics_online": True}); app_e.play_list([mk_track("Khong ca si.mp3", "", "Chi co ten")], 0)
check("loi mang: thieu ca si -> khong goi mang", app_e.current_lyrics() is None and not settle(app_e, 0.4) and not calls)
# loi mang that bai: khong sap, khong lap vo tan
def boom(*a, **k): calls.append("boom"); raise OSError("mat mang")
ia.fetch_lyrics = boom; calls.clear()
app_f = fresh({"lyrics_online": True}); app_f.play_list([mk_track("Mat mang.mp3", "A", "B")], 0)
app_f.current_lyrics(); settle(app_f)
app_f.current_lyrics(); app_f.current_lyrics()
check("loi mang: that bai (mat mang) khong sap va chi thu mot lan", calls == ["boom"] and app_f.current_lyrics() is None, calls)
# bai YouTube (khong co path) cung lay duoc loi
ia.fetch_lyrics = fake_lyrics; calls.clear(); shutil.rmtree(U.LYR_DIR, ignore_errors=True)
app_g = fresh({"lyrics_online": True}); app_g.play_list([{"id": "yt1", "src": "yt", "title": "T", "artist": "A"}], 0)
app_g.current_lyrics(); settle(app_g)
check("loi mang: bai YouTube (khong co duong dan file) cung co loi", (app_g.current_lyrics() or {}).get("synced"))

# archive: URL lrclib + parse
u = ia.build_lrclib_url("Son Tung M-TP", "Chac ai do se ve", 210)
check("lrclib: URL ma hoa dung va co thoi luong", "track_name=Chac+ai+do+se+ve" in u and "duration=210" in u and "artist_name=" in u, u)
check("lrclib: uu tien ban dong bo", mc.lyrics_from_lrclib({"syncedLyrics": LRC, "plainLyrics": "x"})["synced"])
check("lrclib: chi co ban thuong -> plain", mc.lyrics_from_lrclib({"plainLyrics": "a\nb"})["plain"] == ["a", "b"])
check("lrclib: rong / sai kieu -> None", mc.lyrics_from_lrclib({"syncedLyrics": None, "plainLyrics": ""}) is None and mc.lyrics_from_lrclib([]) is None)

print("\n--- music_merge_test: %d dat, %d loi" % (ok, bad))
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(1 if bad else 0)
