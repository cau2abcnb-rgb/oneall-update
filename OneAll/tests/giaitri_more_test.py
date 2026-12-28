#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tai them khi cuon (v2.8.1): het trang thi bao, mat mang thi giu danh sach, vao bo phim roi quay lai. Khong can mang."""
import os
import sys
import tempfile
import threading

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Relax", "GiaiTri"))
import kiemhiep
import ytplay
import ui


def page(q, token=None):
    n = int(token or 0)
    cid = next(c for name, c in kiemhiep.ALL if q.startswith(name + " "))
    items = [{"vid": "%s-%d-%d" % (cid, n, i), "title": "Phim thuyết minh", "secs": 7000, "channel_id": cid} for i in range(2)]
    return items, (str(n + 1) if n < 2 else None)


def down(q, token=None):
    raise ytplay.PlayError("mat mang", "timeout")


def bg(work, done=None):
    try:
        res = work()
    except Exception as e:
        res = e
    done(res)


ui.LOGF = os.path.join(tempfile.mkdtemp(), "giaitri.log")   # khong ghi log vao cay ma nguon (se lot vao goi OTA)
ytplay.search_page = page
app = ui.App.__new__(ui.App)
app.post, app.bg = (lambda f: f()), bg
br = ui.Browser("le", tabs=app.KH_TABS)
br.kh = True
app.stack = [br]
app.br_reset(br)
br.items = [{"vid": "x"}]
for _ in range(100):
    br.cur = len(br.items) - 1
    app.kh_more(br)
ids = [x["vid"] for x in br.items]
assert len(ids) == 1 + len(kiemhiep.ALL) * 6, len(ids)
assert len(ids) == len(set(ids)) and br.jobs == [] and br.note == "Đã hết phim"
print("PASS tai them toi het, khong trung")

ytplay.search_page = down
app.br_reset(br)
br.items = [{"vid": "x"}]
app.kh_more(br)
assert br.failed_more and len(br.items) == 1 and not br.more_busy
print("PASS mat mang: giu danh sach, cho bam Y")

br.jobs, br.tab = ["dau-trang"], "fav"
br.ep = {"back": (br.items, 0, 1, "", [], 0), "jobs": br.jobs}
br.jobs = None
app.kh_back(br)
assert br.jobs == ["dau-trang"] and not br.failed_more
print("PASS quay lai tu bo phim: tai tiep tu trang dang do")

# kenh dau tien cham: kenh khac tra loi truoc thi phai hien ngay
gate = threading.Event()
first = kiemhiep.ALL[0]
seen_early = []


def slow(q, token=None):
    if q.startswith(first[0] + " "):
        seen_early.append(gate.wait(5))
    return page(q, token)


kiemhiep.find("phim", 3600, search_page=slow, channels=kiemhiep.ALL, on_part=lambda got: gate.set())
assert seen_early and seen_early[0]
print("PASS kenh cham khong chan man hinh")

ytplay.search_page, asked = page, []
br.tab, br.sidx = "le", 0
app.br_reset(br)
br.items = [{"vid": "x"}]
real = kiemhiep.more
kiemhiep.more = lambda jobs, *a, **k: (asked.extend(jobs) or ([], []))
app.kh_more(br)
kiemhiep.more = real
assert {q for _, q in kiemhiep.GENRES_LE} <= {j[3] for j in asked}
print("PASS cuon tiep sang cac the loai con lai")

# tab Tat ca: doc het video cua kenh, loc ban vietsub, kenh khong doc duoc thi lui ve tim kiem
def uploads(plid, token=None):
    cid = "UC" + plid[2:]
    if cid == first[1]:
        return [], None
    n = int(token or 0)
    mk = lambda tag: {"vid": "%s-%s-%d" % (cid, tag, n), "title": "Tập thuyết minh" if tag == "tm" else "Tập vietsub", "secs": 1500}
    return [mk("tm"), mk("vs")], (str(n + 1) if n < 3 else None)


ytplay.playlist_page, ytplay.search_page = uploads, page
br.tab, br.sidx = "all", 0
app.br_reset(br)
br.items = app.kh_fetch("all")
for _ in range(100):
    br.cur = len(br.items) - 1
    app.kh_more(br)
ids = [x["vid"] for x in br.items]
assert len(ids) == len(set(ids)) and br.jobs == [] and not any("-vs-" in i for i in ids)
assert sum("-tm-" in i for i in ids) == (len(kiemhiep.ALL) - 1) * 4, ids
assert any(i.startswith(first[1]) for i in ids)
print("PASS tab Tat ca: du video, khong lan vietsub, co duong lui")
