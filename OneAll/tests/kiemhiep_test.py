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
kiemhiep.find_all = lambda **k: list(got)
kiemhiep.more = lambda jobs, *a, **k: ([], [])
kiemhiep.find_series = lambda *a, **k: []
app.kh_open(); br = app.stack[-1]
tabs = [t for t, _ in br.tabs]
assert tabs == ["fav", "all", "bo", "le", "dh", "ng", "vn", "search"] and len(set(tabs)) == 8, tabs
for t in tabs:                                   # di het cac tab, khong tab nao nem loi
    app.br_tab_move(br, 1); br.load_at = 0
    if br.srcs and not br.items and t != "search":
        app.br_load(br)
assert br.tab == "all"                           # vong lai dung tab dau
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
kiemhiep.find_all = lambda **k: list(got)
kiemhiep.more = lambda jobs, *a, **k: ([], [])
app.stack = []; app.kh_open(); br = app.stack[-1]; br.load_at = 0; app.br_load(br)
app.br_key(br, "up", False); assert br.focus == "grid"
order = []
for _ in range(8):
    app.br_key(br, "right", False); order.append(br.tab)
assert order == ["bo", "le", "dh", "ng", "vn", "search", "fav", "all"], order
for _ in range(8):
    app.br_key(br, "left", False)
assert br.tab == "all"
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

# ===================== v2.4.0: bo phim = danh sach phat, tap dung thu tu, nho phut xem
import json
importlib.reload(kiemhiep)
pl = {"x": [{"playlistRenderer": {"playlistId": "PL1", "title": {"simpleText": "[Thuyết Minh] Phim A"}, "videoCount": "24",
      "shortBylineText": {"runs": [{"text": "YOUKU Vietnam", "navigationEndpoint": {"browseEndpoint": {"browseId": ok_id}}}]},
      "navigationEndpoint": {"watchEndpoint": {"videoId": "aaaaaaaaaaa"}}}},
     {"playlistRenderer": {"playlistId": "PL2", "title": {"simpleText": "Phim B Vietsub"}, "videoCount": "30",
      "shortBylineText": {"runs": [{"text": "YOUKU Vietnam", "navigationEndpoint": {"browseEndpoint": {"browseId": ok_id}}}]}}},
     {"playlistRenderer": {"playlistId": "PL3", "title": {"simpleText": "Phim C Thuyết Minh"}, "videoCount": "30",
      "shortBylineText": {"runs": [{"text": "Kenh La", "navigationEndpoint": {"browseEndpoint": {"browseId": "UCfake"}}}]}}},
     {"playlistRenderer": {"playlistId": "PL4", "title": {"simpleText": "Clip Thuyết Minh"}, "videoCount": "2",
      "shortBylineText": {"runs": [{"text": "YOUKU Vietnam", "navigationEndpoint": {"browseEndpoint": {"browseId": ok_id}}}]}}}]}
ps = ytplay.parse_playlists(pl)
assert [p["plid"] for p in ps] == ["PL1", "PL2", "PL3", "PL4"] and ps[0]["count"] == 24 and "aaaaaaaaaaa" in ps[0]["thumb"]
ser = kiemhiep.find_series("phim a", kiemhiep.CHANNELS, lambda q: ps)
assert [s["plid"] for s in ser] == ["PL1"] and ser[0]["length"] == "24 tập" and ser[0]["series"], ser

def pv(vid, title, secs, playable=True):
    r = {"videoId": vid, "title": {"runs": [{"text": title}]}, "lengthSeconds": str(secs) if secs else None,
         "shortBylineText": {"runs": [{"text": "YOUKU Vietnam"}]}}
    if not playable: r["isPlayable"] = False
    return {"playlistVideoRenderer": {k: v for k, v in r.items() if v is not None}}
page1 = {"c": [pv("e00000000%02d" % i, "Phim A Tập %d" % i, 2400) for i in (1, 2, 3)] + [pv("del00000001", "Đã xóa", 0), pv("pri00000001", "Riêng tư", 100, False),
         {"continuationItemRenderer": {"continuationEndpoint": {"continuationCommand": {"token": "TOK2"}}}}]}
page2 = {"c": [pv("e00000000%02d" % i, "Phim A Tập %d" % i, 2400) for i in (4, 5)] + [pv("trl00000001", "Trailer", 90)]}
posts = []
def fakepost(url, body, h, t):
    posts.append(body); return page2 if body.get("continuation") == "TOK2" else page1
eps = kiemhiep.episodes("PL1", lambda plid: ytplay.playlist_videos(plid, post=fakepost))
assert [e["title"] for e in eps] == ["Phim A Tập %d" % i for i in range(1, 6)], eps          # dung thu tu, du 5 tap, bo xoa/rieng tu/trailer
assert [e["ep"] for e in eps] == [1, 2, 3, 4, 5] and posts[0]["browseId"] == "VLPL1" and len(posts) == 2
print("danh_sach_phat: DAT")

# ---- giao dien: vao bo phim, con tro nhay den tap dang xem, nho phut, tu sang tap ke, het bo thi dung
import time as _t
app.save_state = lambda: None; app.playing = True; app.pos = app.dur = 0.0; app.resume_to = 0; app.kh_vid = None; app.mpv = type("M", (), {"cmd": lambda *a, **k: None, "set": lambda *a, **k: None})()
app.ov_off = lambda *a: None; app.toast_until = 0; app.token = 0; app.plist = []; app.pidx = 0
kiemhiep.find_series = lambda q, ch, **k: ser
kiemhiep.episodes = lambda plid: [dict(e) for e in eps]
kiemhiep.more = lambda jobs, *a, **k: ([], [])
import kh_cache; app._kh_store = kh_cache.Store(os.path.join(tempfile.mkdtemp(), "l.json")); app.stack = []; app.state = {}; app.kh_open(); br = app.stack[-1]; app.kh_switch(br, "bo"); br.load_at = 0; app.br_load(br)
assert br.items and br.items[0]["plid"] == "PL1" and br.items[0]["length"] == "24 tập"
app.br_key(br, "x", False); assert not app.favs or not app.favs[0].get("plid")             # bo phim khong them yeu thich
app.br_key(br, "a", False); assert br.ep and [i["title"] for i in br.items] == [e["title"] for e in eps] and br.cur == 0
app.br_key(br, "b", False); assert br.ep is None and br.items[0]["plid"] == "PL1" and app.stack[-1] is br    # B ve danh sach bo, khong thoat muc Phim
# da xem tap 1-2, dang xem do tap 3 -> con tro tai tap 3
app.state["kh_pos"] = {eps[0]["vid"]: [2390, 2400], eps[1]["vid"]: [2400, 2400], eps[2]["vid"]: [900, 2400]}
app.br_key(br, "a", False); assert br.cur == 2, br.cur
assert br.items[0]["sub"].startswith("Đã xem") and "Đang xem dở" in br.items[2]["sub"] and br.items[3]["sub"] == "YOUKU Vietnam"
# phat tap 3: tiep tuc tu phut da luu (900 -> 897)
app.plist, app.pidx = br.items, 2
assert app.kh_resume_pos(eps[2]["vid"]) == 897 and app.kh_resume_pos(eps[0]["vid"]) == 0 and app.kh_resume_pos(eps[3]["vid"]) == 0
# luu vi tri: khong ghi trong 8 giay dau, sau do 10 giay mot lan
app.kh_vid, app.pos, app.dur, app.resume_to = eps[2]["vid"], 1200.0, 2400.0, 0
app.kh_started_at = app.kh_saved_at = _t.time(); app.kh_save(); assert app.state["kh_pos"][eps[2]["vid"]] == [900, 2400]
app.kh_started_at = app.kh_saved_at = _t.time() - 20; app.kh_save(); assert app.state["kh_pos"][eps[2]["vid"]] == [1200, 2400]
# het tap -> danh dau da xem, sang tap ke; het bo -> dung, khong quay ve tap 1
played = []
app.play_current = lambda: played.append(app.pidx); app.stop_play = lambda: played.append("stop")
app.kh_done(); assert app.kh_is_done(app.state["kh_pos"][eps[2]["vid"]])
app.step(1); assert played == [3]
app.pidx = len(eps) - 1; app.step(1); assert played[-1] == "stop"
app.pidx = 0; app.step(-1); assert played[-1] == "stop" and len(played) == 2                       # o tap dau bam lui: khong lam gi
print("bo_phim_ui: DAT")
