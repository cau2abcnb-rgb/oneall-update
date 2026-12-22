#!/usr/bin/env python3
"""Muc Phim kiem hiep: chi nhan kenh chinh thuc, bo clip ngan. Chay: python3 tests/kiemhiep_test.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Relax", "GiaiTri"))
import kiemhiep, ytplay

def node(vid, cid, length, title):
    return {"videoRenderer": {"videoId": vid, "title": {"simpleText": title}, "lengthText": {"simpleText": length},
            "ownerText": {"runs": [{"text": "YOUKU Vietnam", "navigationEndpoint": {"browseEndpoint": {"browseId": cid}}}]}}}

ok_id = kiemhiep.CHANNELS[0][1]
items = ytplay.parse_search({"c": [node("aaaaaaaaaaa", ok_id, "45:00", "Kiếm - Tập 2 Thuyết Minh"),
                                   node("bbbbbbbbbbb", "UCfake", "45:00", "Kiếm - Tập 1"),
                                   node("ccccccccccc", ok_id, "3:00", "Trailer")]})
got = kiemhiep.find("kiem", kiemhiep.MIN_EPISODE, lambda q, t: (items, None))
assert [g["vid"] for g in got] == ["aaaaaaaaaaa"] and got[0]["kh"], got
assert kiemhiep.episode("Kiếm - Tập 12") == 12

def boom(q, t):
    raise ytplay.PlayError("x", "y")
try:
    kiemhiep.find("kiem", 0, boom); raise SystemExit("phai bao loi")
except ytplay.PlayError:
    pass

import ui, tempfile
ui.gfx.init_backend(probe=False)
ui.DATA = tempfile.mkdtemp(); ui.LOGF = os.path.join(ui.DATA, "log")
app = ui.App.__new__(ui.App)
app.stack, app.state, app.favs = [], {}, []
app.br_reset = lambda br: (setattr(br, "items", []), setattr(br, "err", ""), setattr(br, "req", getattr(br, "req", 0)), setattr(br, "cur", 0))
app.bg = lambda work, done: done(work())
app.screen_dirty = False
app.toast = lambda *a, **k: None
seen = []
kiemhiep.find = lambda q, m, **k: (seen.append((q, k.get("channels"))), got)[1]
app.kh_open(); br = app.stack[-1]
tabs = [t for t, _ in br.tabs]
assert tabs == ["fav", "bo", "le", "dh", "ng", "vn", "search"] and len(set(tabs)) == 7, tabs
for t in tabs:                                   # di het cac tab, khong tab nao nem loi
    app.br_tab_move(br, 1); br.load_at = 0
    if br.srcs and not br.items and t != "search":
        app.br_load(br)
assert br.tab == "bo"                            # vong lai dung tab dau
app.kh_switch(br, "le"); app.br_load(br); n = len(br.srcs); assert n == 11
app.br_source(br, 1); br.load_at = 0; app.br_load(br); assert br.srcs[br.sidx]["name"] == "Hành động" and seen[-1][0] == "phim lẻ hành động"
app.br_key(br, "y", False); assert br.tab == "le" and br.sidx == 1          # Y tai lai dung the loai dang xem
app.kh_search(br, "tiên nghịch"); br.load_at = 0
assert br.tab == "search" and seen[-1][0] == "tiên nghịch" and seen[-1][1] == kiemhiep.ALL and br.items == got
app.br_key(br, "x", False); assert app.favs and app.favs[0].get("vid") == "aaaaaaaaaaa"
app.kh_switch(br, "fav"); assert br.items and br.items[0]["vid"] == "aaaaaaaaaaa"
print("kiemhiep_tab: DAT")

calls = []
def later(q, t):                       # tu khoa dau trong, tu khoa du phong moi co
    calls.append(q)
    return (items if "phim ma" in q else []), None
import importlib; importlib.reload(kiemhiep)
assert [g["vid"] for g in kiemhiep.find("phim lẻ kinh dị", 3600, later)] == ["aaaaaaaaaaa"] and any("phim ma" in c for c in calls)
assert not kiemhiep.dubbed("Phim A Vietsub", ok_id) and not kiemhiep.dubbed("Phim A", ok_id) and kiemhiep.dubbed("Phim A Lồng Tiếng", ok_id)
print("du_phong + thuyet_minh: DAT")

# that su: YouTube bao "Khong thay video nao" (PlayError empty) khi 0 ket qua -> van phai thu tu khoa du phong
calls2 = []
def empty_then_ok(q, t):
    calls2.append(q)
    if "phim ma" in q:
        return items, None
    raise ytplay.PlayError("Không thấy video nào.", "empty")
assert [g["vid"] for g in kiemhiep.find("phim lẻ kinh dị", 3600, empty_then_ok)] == ["aaaaaaaaaaa"] and any("phim ma" in c for c in calls2)
def all_empty(q, t):
    raise ytplay.PlayError("Không thấy video nào.", "empty")
assert kiemhiep.find("phim lẻ kinh dị", 3600, all_empty) == []        # rong that su: tra danh sach rong, khong bao loi mang
def offline(q, t):
    raise ytplay.PlayError("Không kết nối được YouTube. Kiểm tra WiFi.", "URLError")
try:
    kiemhiep.find("phim lẻ kinh dị", 3600, offline); raise SystemExit("phai bao loi mang")
except ytplay.PlayError as e:
    assert "WiFi" in str(e)
print("empty_vs_mang: DAT")

# phim bam that: tu danh sach len thanh tab, trai/phai doi tab, xuong ve danh sach (khong tab nao nem loi)
kiemhiep.find = lambda q, m, **k: got
app.stack = []; app.kh_open(); br = app.stack[-1]; br.load_at = 0; app.br_load(br)
app.br_key(br, "up", False); assert br.focus == "tabs"
order = []
for _ in range(7):
    app.br_key(br, "right", False); order.append(br.tab)
assert order == ["le", "dh", "ng", "vn", "search", "fav", "bo"], order
for _ in range(7):
    app.br_key(br, "left", False)
assert br.tab == "bo"
app.br_key(br, "down", False); assert br.focus == "grid"
print("phim_phim_bam: DAT")

# tim du phong tren YouTube: chi nhan kenh da xac minh + co thuyet minh
importlib.reload(kiemhiep)
def wide(q, t):
    mk = lambda vid, ver, title: dict(ytplay.parse_search({"c": [node(vid, "UCother", "50:00", title)]})[0], verified=ver)
    return [mk("vvvvvvvvvv1", True, "Phim X (Thuyết Minh)"), mk("vvvvvvvvvv2", False, "Phim X (Thuyết Minh)"),
            mk("vvvvvvvvvv3", True, "Phim X Vietsub")], None
r = kiemhiep.find("phim x", 180, wide, channels=kiemhiep.ALL, verified=True)
assert [g["vid"] for g in r] == ["vvvvvvvvvv1"], r
assert kiemhiep.find("phim x", 180, wide, channels=kiemhiep.ALL) == []     # khong bat co -> khong tim rong
b = {"videoRenderer": {"videoId": "ddddddddddd", "title": {"simpleText": "t"}, "lengthText": {"simpleText": "9:00"},
     "ownerBadges": [{"metadataBadgeRenderer": {"style": "BADGE_STYLE_TYPE_VERIFIED"}}]}}
assert ytplay.parse_search({"c": [b]})[0]["verified"] is True
print("xac_minh: DAT")
