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

print("\n--- music_core_test: %d dat, %d loi" % (ok, bad))
sys.exit(1 if bad else 0)
