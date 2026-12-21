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

import ui
ui.gfx.init_backend(probe=False)
import tempfile
ui.DATA = tempfile.mkdtemp(); ui.LOGF = os.path.join(ui.DATA, "log")
app = ui.App.__new__(ui.App)
app.stack, app.state = [], {}
app.br_reset = lambda br: (setattr(br, "items", []), setattr(br, "err", ""), setattr(br, "req", getattr(br, "req", 0)))
app.bg = lambda work, done: done(work())
app.stack = [app.kh_home()]
kiemhiep.find = lambda q, m, **k: got
app.kh_open("Phim bộ", "kiem", 1)
assert app.stack[-1].items == got and not app.stack[-1].err
app.kh_genres(); assert len(app.stack[-1].rows) == 10
print("kiemhiep_test: DAT")

calls = []
def later(q, t):                       # tu khoa dau trong, tu khoa du phong moi co
    calls.append(q)
    return (items if "phim ma" in q else []), None
import importlib; importlib.reload(kiemhiep)
assert [g["vid"] for g in kiemhiep.find("phim lẻ kinh dị", 3600, later)] == ["aaaaaaaaaaa"] and any("phim ma" in c for c in calls)
print("du_phong: DAT")
app.stack = []; app.kh_donghua(); assert len(app.stack[-1].rows) == 5
print("donghua: DAT")
assert not kiemhiep.dubbed("Phim A Vietsub", ok_id) and not kiemhiep.dubbed("Phim A", ok_id) and kiemhiep.dubbed("Phim A Lồng Tiếng", ok_id)
print("thuyet_minh: DAT")
kiemhiep.find = lambda q, m, **k: got
app.stack = [app.kh_home()]; app.screen_dirty = False
app.kh_open("Phim bộ", "kiem", 1); br = app.stack[-1]
app.br_yt_search = lambda *a: (_ for _ in ()).throw(AssertionError("tim khong loc"))
app.br_key(br, "y", False); assert app.stack[-1] is not br and app.stack[-1].kh
app.br_key(app.stack[-1], "up", False); assert app.stack[-1].focus == "grid"
print("phim_nut: DAT")
