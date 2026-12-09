# -*- coding: utf-8 -*-
"""Kiem thu loi app Nghe nhac (Relax/Music/music_core.py)."""
import sys, os, tempfile, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "Relax", "Music"))
import music_core as mc

ok = bad = 0
def check(name, cond, info=""):
    global ok, bad
    if cond: ok += 1; print("PASS", name)
    else: bad += 1; print("FAIL", name, info)

# tim khong dau
check("norm bo dau + đ", mc.norm("Đen Vâu") == "den vau")
check("tim khong dau khop", mc.match("Chắc ai đó sẽ về", "chac ai do"))
check("tim thieu tu khong khop", not mc.match("Chắc ai đó sẽ về", "son tung"))
check("cau tim rong khong khop", not mc.match("abc", "   "))
tracks = [{"id": "1", "title": "Mưa", "artist": "Đen Vâu"}, {"id": "2", "title": "Hãy trao cho anh", "artist": "Sơn Tùng"}]
check("search_tracks theo nghe si", [t["id"] for t in mc.search_tracks(tracks, "den vau")] == ["1"])

# ten file -> ca si / ten bai
check("parse_name co ' - '", mc.parse_name("/a/b/Sơn Tùng - Chắc ai.mp3") == ("Sơn Tùng", "Chắc ai"))
check("parse_name khong co ' - '", mc.parse_name("/a/bai_hat.flac") == ("", "bai_hat"))

# quet thu vien: loc duoi, thu muc an, do sau
with tempfile.TemporaryDirectory() as tmp:
    os.makedirs(os.path.join(tmp, "Pop"))
    os.makedirs(os.path.join(tmp, ".an"))
    os.makedirs(os.path.join(tmp, "a", "b", "c", "d", "e"))
    for p in ["Pop/Bai1.mp3", "Pop/Bai2.txt", ".an/An.mp3", "a/b/c/d/e/sau.mp3", "goc.flac", "._rac.mp3"]:
        open(os.path.join(tmp, p), "w").close()
    got = sorted(os.path.basename(t["path"]) for t in mc.scan_library(tmp))
    check("quet: lay mp3/flac, bo txt, bo thu muc an, bo file an", got == ["Bai1.mp3", "goc.flac"], got)
    check("quet: bo qua do sau qua 4", "sau.mp3" not in got)
    check("quet: thu muc khong ton tai -> rong", mc.scan_library("/khong/co/day") == [])
    check("quet: co src=sd", all(t["src"] == "sd" for t in mc.scan_library(tmp)))

# cai dat: nhan du lieu hong, gioi han gia tri
s = mc.clean_settings({"repeat": "xxx", "sleep_min": 7, "volume": 500, "speed": 9, "eq": "lạ", "eq_custom": "hong"})
check("settings: repeat sai -> mac dinh", s["repeat"] == mc.DEFAULTS["repeat"])
check("settings: hen gio khong hop le -> 0", s["sleep_min"] == 0)
check("settings: am luong bi kep 100", s["volume"] == 100)
check("settings: toc do bi kep 2.0", s["speed"] == 2.0)
check("settings: eq sai -> mac dinh", s["eq"] == mc.DEFAULTS["eq"])
check("settings: eq_custom hong -> 5 so 0", s["eq_custom"] == [0, 0, 0, 0, 0])
check("settings: the loai la bi bo", mc.clean_settings({"genres": ["pop", "khong_co"]})["genres"] == ["pop"])
check("settings: raw khong phai dict", mc.clean_settings(None)["repeat"] == mc.DEFAULTS["repeat"])
with tempfile.TemporaryDirectory() as tmp:
    p = os.path.join(tmp, "set.json")
    mc.save_settings(p, {"repeat": "one", "sleep_min": 30, "eq": "bass"})
    back = mc.load_settings(p)
    check("settings: luu roi doc lai", back["repeat"] == "one" and back["sleep_min"] == 30 and back["eq"] == "bass")
    open(p, "w").write("{hong json")
    check("settings: file hong -> mac dinh", mc.load_settings(p)["repeat"] == mc.DEFAULTS["repeat"])
check("settings: file khong co -> mac dinh", mc.load_settings("/khong/co/set.json")["volume"] == mc.DEFAULTS["volume"])

# yeu thich va playlist
d = mc.load_lists("/khong/co/lists.json")
t1 = {"id": "/m/a.mp3", "path": "/m/a.mp3", "title": "A", "artist": "X", "src": "sd"}
check("yeu thich: bat", mc.toggle_favorite(d, t1) is True and len(d["favorites"]) == 1)
check("yeu thich: tat (bam lai)", mc.toggle_favorite(d, t1) is False and d["favorites"] == [])
mc.create_playlist(d, "Buoi sang")
mc.add_to_playlist(d, "Buoi sang", t1); mc.add_to_playlist(d, "Buoi sang", t1)
check("playlist: khong them trung", len(d["playlists"]["Buoi sang"]) == 1)
for bad_name, label in [("", "ten rong"), ("Buoi sang", "trung ten")]:
    try:
        mc.create_playlist(d, bad_name); check("playlist: " + label + " bi tu choi", False)
    except ValueError:
        check("playlist: " + label + " bi tu choi", True)
try:
    mc.add_to_playlist(d, "khong co", t1); check("playlist: thieu danh sach bi tu choi", False)
except ValueError:
    check("playlist: thieu danh sach bi tu choi", True)
with tempfile.TemporaryDirectory() as tmp:
    p = os.path.join(tmp, "lists.json"); mc.save_lists(p, d)
    check("playlist: luu roi doc lai", mc.load_lists(p)["playlists"]["Buoi sang"][0]["id"] == "/m/a.mp3")

# hen gio tat
check("hen gio: 0 phut -> chua hen", mc.sleep_end(100, 0) is None)
e = mc.sleep_end(1000, 30)
check("hen gio: 30 phut = 1800 giay", e == 2800)
check("hen gio: con lai dung", mc.sleep_remaining(1500, e) == 1300)
check("hen gio: qua gio -> 0", mc.sleep_remaining(3000, e) == 0)
check("hen gio: khong hen -> 0", mc.sleep_remaining(1500, None) == 0)

# EQ
check("eq: phang -> chuoi rong (khong dung bo loc)", mc.eq_af([0, 0, 0, 0, 0]) == "")
af = mc.eq_af([6, 4, 0, 0, 0])
check("eq: bass tao chuoi lavfi", af.startswith("lavfi=[equalizer=f=60") and af.count("equalizer=") == 5, af)
check("eq: tuy chinh dung gia tri", mc.eq_gains({"eq": "custom", "eq_custom": [1, 2, 3, 4, 5]}) == [1, 2, 3, 4, 5])

# truy van nhac Viet moi nhat
qs = mc.latest_queries("pop", 2026)
check("truy van: co nam va the loai", qs and "2026" in qs[0] and "pop" in qs[0])
try:
    mc.latest_queries("khong_co", 2026); check("truy van: the loai la bi tu choi", False)
except ValueError:
    check("truy van: the loai la bi tu choi", True)

# ---- anh bia bai hat
import tempfile as _tf2
with _tf2.TemporaryDirectory() as _d:
    _mus = os.path.join(_d, "Music"); _cov = os.path.join(_mus, "covers"); os.makedirs(_cov)
    _t1 = os.path.join(_mus, "Son Tung - Chac ai do.mp3"); open(_t1, "w").close()
    _t2 = os.path.join(_mus, "Den Vau - Mua.flac"); open(_t2, "w").close()
    _t3 = os.path.join(_mus, "Rap - Beat.mp3"); open(_t3, "w").close()
    check("bia: khong co anh -> None", mc.find_cover(_t1, _cov) is None)
    open(os.path.join(_mus, "Son Tung - Chac ai do.jpg"), "w").close()
    check("bia: cung ten bai, cung thu muc", mc.find_cover(_t1, _cov) == os.path.join(_mus, "Son Tung - Chac ai do.jpg"))
    open(os.path.join(_mus, "cover.png"), "w").close()
    check("bia: cover.png chung thu muc dung cho bai khong co anh rieng", mc.find_cover(_t2, _cov) == os.path.join(_mus, "cover.png"))
    open(os.path.join(_cov, "Rap - Beat.png"), "w").close()
    check("bia: thu muc covers dung khi khong co anh cung ten", mc.find_cover(_t3, _cov) == os.path.join(_cov, "Rap - Beat.png"))
    with _tf2.TemporaryDirectory() as _e:
        open(os.path.join(_e, "x.gif"), "w").close()
        check("bia: file khac duoi (.gif) bi bo qua", mc.find_cover(os.path.join(_e, "x.mp3"), None) is None)
    st = mc.cover_status([{"path": _t1}, {"path": _t3}], _cov)
    check("bia: trang thai tung bai", st[0][1] is not None and st[1][1] is not None)
    check("cai dat: co cover_dir va mac dinh rong", mc.clean_settings({"cover_dir": "/x"})["cover_dir"] == "/x" and mc.DEFAULTS["cover_dir"] == "")

# ---- (gop tu 1.6.6) anh bia nhung trong file + cover_bytes + loi bai hat + xoa playlist
import struct as _st, tempfile as _tf3
_img = b"\xff\xd8\xff\xe0" + b"IMGDATA" * 5
_pic = _st.pack(">I", 3) + _st.pack(">I", 10) + b"image/jpeg" + _st.pack(">I", 0) + b"" + _st.pack(">IIII", 1, 1, 24, 0) + _st.pack(">I", len(_img)) + _img
_flac = b"fLaC" + bytes([0x00]) + (34).to_bytes(3, "big") + b"\x00" * 34 + bytes([0x80 | 6]) + len(_pic).to_bytes(3, "big") + _pic + b"audio"
_d3 = _tf3.mkdtemp()
_fp = os.path.join(_d3, "a.flac"); open(_fp, "wb").write(_flac)
check("flac: doc duoc anh PICTURE", mc.flac_cover(_fp) == _img)
check("cover_bytes: flac khong co file anh -> lay anh nhung", mc.cover_bytes(_fp) == _img)
def _atom(t, body): return _st.pack(">I", 8 + len(body)) + t + body
_data = _atom(b"data", _st.pack(">II", 13, 0) + _img)
_m4 = _atom(b"ftyp", b"M4A \x00\x00\x00\x00") + _atom(b"moov", _atom(b"udta", _atom(b"meta", b"\x00\x00\x00\x00" + _atom(b"ilst", _atom(b"covr", _data))))) + _atom(b"mdat", b"x" * 50)
_mp = os.path.join(_d3, "a.m4a"); open(_mp, "wb").write(_m4)
check("m4a: doc duoc anh covr", mc.m4a_cover(_mp) == _img)
check("cover_bytes: m4a lay anh nhung", mc.cover_bytes(_mp) == _img)
open(os.path.join(_d3, "b.flac"), "wb").write(b"fLaC" + bytes([0x80]) + (0).to_bytes(3, "big"))
check("flac: khong co anh -> None", mc.flac_cover(os.path.join(_d3, "b.flac")) is None)
check("m4a: file hong -> None", mc.m4a_cover(os.path.join(_d3, "b.flac")) is None)
# file anh rieng THANG anh nhung
open(os.path.join(_d3, "a.jpg"), "wb").write(b"RIENG")
check("cover_bytes: anh rieng cung ten thang anh nhung", mc.cover_bytes(_fp) == b"RIENG")
# loi bai hat LRC
_lrc = "[00:03.50]cau hai\n[00:01]cau mot\n[01:02.5]cau ba"
_ps = mc.parse_lrc(_lrc)
check("LRC: sap xep theo thoi gian", [round(t, 2) for t, _ in _ps] == [1.0, 3.5, 62.5], _ps)
check("LRC: giu noi dung cau", _ps[0][1] == "cau mot")
check("parse_lyrics: co dong bo thi tra synced", mc.parse_lyrics(_lrc)["synced"] and mc.parse_lyrics(_lrc)["plain"] == [])
check("parse_lyrics: chu thuong -> plain", mc.parse_lyrics("dong 1\n\n dong 2 ")["plain"] == ["dong 1", "dong 2"])
# xoa playlist
_dl = {"favorites": [], "playlists": {}}
mc.create_playlist(_dl, "A")
mc.add_to_playlist(_dl, "A", {"id": "1", "title": "x"}); mc.add_to_playlist(_dl, "A", {"id": "2", "title": "y"})
mc.remove_from_playlist(_dl, "A", "1")
check("xoa bai khoi playlist", [t["id"] for t in _dl["playlists"]["A"]] == ["2"])
mc.remove_playlist(_dl, "A")
check("xoa playlist", "A" not in _dl["playlists"])
try:
    mc.remove_playlist(_dl, "A"); check("xoa playlist khong ton tai bi bao loi", False)
except ValueError:
    check("xoa playlist khong ton tai bi bao loi", True)

# ---- an toan voi file hong / qua lon (gop tu 1.6.6)
_bad = os.path.join(_d3, "hong.mp3"); open(_bad, "wb").write(b"ID3\x03\x00\x00\x7f\xff\xff\xff" + b"\x00" * 64)
check("ID3 kich thuoc qua lon: khong doc, tra None", mc.id3_cover(_bad) is None)
_zero = os.path.join(_d3, "zero.m4a"); open(_zero, "wb").write(b"\x00\x00\x00\x00" + b"ftyp" + b"\x00" * 20)
check("MP4 atom kich thuoc 0: khong treo", mc.m4a_cover(_zero) is None)
check("MP4 atom nho hon 8: khong treo", mc.m4a_cover(os.path.join(_d3, "b.flac")) is None)
check("cover_bytes file khong ton tai: None", mc.cover_bytes(os.path.join(_d3, "khong_co.mp3")) is None)

# ---- (gop 1.7.0) chi so dong loi bai hat, cai dat view / lyrics
_syn = [(1.0, "a"), (3.5, "b"), (62.5, "c")]
check("lyric_index: chua toi dong dau -> -1", mc.lyric_index(_syn, 0.5) == -1)
check("lyric_index: dung dong dang hat", mc.lyric_index(_syn, 3.5) == 1 and mc.lyric_index(_syn, 100) == 2)
check("lyric_index: khong co loi -> -1", mc.lyric_index([], 5) == -1 and mc.lyric_index(None, 5) == -1)
check("cai dat: view mac dinh led", mc.DEFAULTS["view"] == "led" and mc.clean_settings({})["view"] == "led")
check("cai dat: view sai -> led", mc.clean_settings({"view": "wave"})["view"] == "led")
check("cai dat: view hop le giu nguyen", mc.clean_settings({"view": "disc"})["view"] == "disc")
check("cai dat: lyrics mac dinh bat", mc.clean_settings({})["lyrics"] is True and mc.clean_settings({"lyrics": 0})["lyrics"] is False)

# ---- (1.7.1) nen LED: kieu, bang mau, mat do
check("LED: mac dinh wave/xanh/vua", mc.clean_settings({})["led_style"] == "wave" and mc.clean_settings({})["led_palette"] == "xanh" and mc.clean_settings({})["led_density"] == "vua")
check("LED: kieu sai -> wave", mc.clean_settings({"led_style": "lua"})["led_style"] == "wave")
check("LED: bang mau sai -> xanh", mc.clean_settings({"led_palette": "x"})["led_palette"] == "xanh")
check("LED: mat do sai -> vua", mc.clean_settings({"led_density": "rat day"})["led_density"] == "vua")
check("LED: gia tri hop le giu nguyen", mc.clean_settings({"led_style": "rain", "led_palette": "tim", "led_density": "day"})
      == dict(mc.clean_settings({}), led_style="rain", led_palette="tim", led_density="day"))
check("LED: co du 4 kieu, 4 bang mau, 3 mat do", len(mc.LED_STYLES) == 4 and len(mc.LED_PALETTES) == 4 and len(mc.LED_DENSITY) == 3)
check("LED: moi bang mau co 2 mau RGB", all(len(c) == 2 and all(len(x) == 3 for x in c) for c in mc.LED_PALETTES.values()))

# ---- (1.7.3) loi tu lrclib (gop tu 1.6.6): phan tich JSON, dia chi tra cuu
import music_archive as _ia2
check("lrclib: uu tien syncedLyrics", mc.lyrics_from_lrclib({"syncedLyrics": "[00:01]a\n[00:02]b", "plainLyrics": "x"})["synced"][0][1] == "a")
check("lrclib: chi co plain -> plain", mc.lyrics_from_lrclib({"plainLyrics": "dong 1\ndong 2"})["plain"] == ["dong 1", "dong 2"])
check("lrclib: khong co loi -> None", mc.lyrics_from_lrclib({"syncedLyrics": None}) is None and mc.lyrics_from_lrclib(None) is None)
check("lrclib: dia chi co ten bai va ca si da ma hoa", "track_name=Mua" in _ia2.build_lrclib_url("Mua", "Den Vau") and "artist_name=" in _ia2.build_lrclib_url("Mua", "Den Vau"))
try:
    _ia2.build_lrclib_url("  "); check("lrclib: thieu ten bai bi tu choi", False)
except ValueError:
    check("lrclib: thieu ten bai bi tu choi", True)
check("lrclib: mac dinh tat tai mang", mc.DEFAULTS["lyrics_online"] is False and mc.clean_settings({})["lyrics_online"] is False)

print("\n--- music_core_test: %d dat, %d loi" % (ok, bad))
sys.exit(1 if bad else 0)
