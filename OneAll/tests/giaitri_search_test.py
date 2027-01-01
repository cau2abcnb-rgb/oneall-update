#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kiem thu tim phim Internet Archive (cau truy van, dich tu khoa, gan dung) va lich su tim kiem.
Khong can mang that: Internet Archive duoc gia lap. Chay: python3 tests/giaitri_search_test.py"""
import os, sys, json, tempfile, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "Relax", "GiaiTri"))
import ui, archsearch, lang
ui.gfx.init_backend(prefer=os.environ.get("GIAITRI_BACKEND"), probe=False)

ok = bad = 0
def check(name, cond, extra=""):
    global ok, bad
    if cond: ok += 1; print("PASS", name)
    else: bad += 1; print("FAIL", name, extra)

tmp = tempfile.mkdtemp()
ui.DATA = tmp; ui.CACHE = os.path.join(tmp, "cache")
HP = os.path.join(tmp, "search_history.json")

# ---------------- A. archsearch: cau truy van
g = archsearch.groups
check("hoat hinh 3d -> nhom animation/cartoon + nhom 3d", g("hoạt hình 3d") == [["animation", "cartoon", "animated"], ["3d"]], g("hoạt hình 3d"))
check("khong dau: 'hoat hinh' van khop", g("hoat hinh") == [["animation", "cartoon", "animated"]])
check("cum dai uu tien: 'khoa hoc vien tuong'", g("khoa học viễn tưởng") == [["science fiction", "sci-fi"]], g("khoa học viễn tưởng"))
check("'phim le' bi bo khoi nhom tu khoa", g("phim lẻ") == [], g("phim lẻ"))
check("'phim le' -> duyet tat ca phim (mediatype:movies)", archsearch.build_query("phim lẻ") == "mediatype:movies", archsearch.build_query("phim lẻ"))
check("'phim bo tinh cam' -> series + romance", g("phim bộ tình cảm") == [["series", "tv series"], ["romance", "love story"]], g("phim bộ tình cảm"))
check("chi toan tu chung chung (phim) -> duyet tat ca phim", archsearch.build_query("phim") == "mediatype:movies", archsearch.build_query("phim"))
check("ten phim tieng Anh giu nguyen", g("Dracula 1931") == [["dracula"], ["1931"]])
q_and = archsearch.build_query("hoạt hình 3d", "and")
q_or = archsearch.build_query("hoạt hình 3d", "or")
check("AND: ca hai nhom ket hop bang AND", q_and.count(" AND ") >= 2 and q_and.startswith("mediatype:movies AND ("), q_and)
check("OR: nhom ket hop bang OR", " OR " in q_or and "title:(3d)" in q_or and q_or != q_and)
check("tim o ca tieu de, chu de, mo ta", all(f + ":(" in q_and for f in ("title", "subject", "description")))
check("cum co khoang trang duoc dat trong ngoac kep", '"science fiction"' in archsearch.build_query("khoa học viễn tưởng"))
check("truy van rong -> None", archsearch.build_query("   ") is None)
check("broad_differs: 1 nhom thi khong can thu lai", not archsearch.broad_differs("dracula") and archsearch.broad_differs("hoạt hình 3d"))
check("title_match: khop nhom 'hoat hinh' bang tieu de tieng Anh", archsearch.title_match("Toy Story 3D Animation", "hoạt hình 3d"))
check("title_match: thieu nhom thi khong khop", not archsearch.title_match("Toy Story", "hoạt hình 3d"))
check("title_match: khong khop chuoi con (Dracula != Draculas)", not archsearch.title_match("Draculas", "dracula"))
check("title_match: khong dau", archsearch.title_match("Phim Hãy Đẹp", "hay dep"))

# ---------------- B. lich su tim kiem
check("lich su rong ban dau", archsearch.hist_load(HP) == [])
archsearch.hist_add(HP, "Dracula")
archsearch.hist_add(HP, "nosferatu")
archsearch.hist_add(HP, "  DRACULA  ")
items = archsearch.hist_load(HP)
check("khong trung (khong phan biet hoa/thuong, khoang trang)", items == ["  DRACULA  ".strip(), "nosferatu"], items)
check("dua cau moi nhat len dau", items[0].lower() == "dracula", items)
check("luu ra file json", os.path.exists(HP) and json.load(open(HP, encoding="utf-8")) == items)
archsearch.hist_add(HP, "hoạt hình")
archsearch.hist_add(HP, "hoat hinh")          # khong dau trung cau cu -> thay the
check("khong dau cung la mot cau", sum(1 for x in archsearch.hist_load(HP) if archsearch.norm(x) == "hoat hinh") == 1)
for i in range(30):
    archsearch.hist_add(HP, "cau %d" % i)
check("toi da %d cau" % archsearch.HIST_MAX, len(archsearch.hist_load(HP)) == archsearch.HIST_MAX)
check("cau moi nhat van o dau", archsearch.hist_load(HP)[0] == "cau 29")
archsearch.hist_add(HP, "   ")
check("cau rong khong duoc luu", archsearch.hist_load(HP)[0] == "cau 29")
with open(HP, "w", encoding="utf-8") as f: f.write("hong{{")
check("file lich su hong: coi nhu rong, khong loi", archsearch.hist_load(HP) == [])
archsearch.hist_clear(HP)
check("xoa lich su", not os.path.exists(HP) and archsearch.hist_load(HP) == [])

# ---------------- C. giao dien: gia lap Internet Archive
calls = []
def fake_archive_search(query, page=1, rows=60):
    """Gia lap: truy van chinh xac (AND giua cac nhom) khong co phim nao; truy van gan dung (OR) co 1 phim."""
    calls.append(query)
    body = query[len("mediatype:movies AND ("):-1] if query.startswith("mediatype:movies AND (") else ""
    if " AND (" in body and "3d" in body:
        return []
    return [{"title": "Toy Story", "archive": "toy1", "sub": "1995", "group": ""}]
ui.archive_search = fake_archive_search

def sync_bg(app):
    app.bg = lambda work, done=None: done(work()) if done else work()

app = ui.App("/nonexistent", dry=True)
app.state = {"volume": 80}
app.sources.setdefault("phim", [])
sync_bg(app)
lang.set_lang("vi")

app.search_phim("hoạt hình 3d")
m = app.stack[-1]
check("khong co ket qua chinh xac -> tu nhan gan dung", m.note == "Kết quả gần đúng", m.note)
check("truy van dau tien la AND (chinh xac)", " AND " in calls[0] and calls[0].count("title:(") >= 2, calls[:1])
check("truy van thu hai la OR (gan dung)", len(calls) == 2 and " OR (title:(3d)" in calls[1], calls)
check("ket qua hien ra", any(r.label == "Toy Story" for r in m.rows), [r.label for r in m.rows])
check("phan trang dung truy van gan dung", m.rows and "OR" in calls[-1])

app.stack = app.stack[:1]; calls.clear()
app.search_phim("dracula")
m2 = app.stack[-1]
check("tim chinh xac co ket qua: khong bao gan dung", m2.note in ("", None) and len(calls) == 1, (m2.note, calls))
check("tu khoa duoc ghi vao lich su", archsearch.hist_load(hist_path := ui.hist_path())[0] == "dracula", archsearch.hist_load(ui.hist_path()))

# man hinh bat dau tim: lich su va xoa
app.stack = app.stack[:1]
app.search_entry("TÌM PHIM", lambda q: app.search_phim(q))
em = app.stack[-1]
labels = [r.label for r in em.rows]
check("man hinh tim: dong dau 'Go ten phim moi'", labels[0] == "Gõ tên phim mới", labels)
check("man hinh tim: hien lich su (dracula, hoat hinh 3d...)", "dracula" in labels and "hoạt hình 3d" in labels, labels)
check("man hinh tim: co nut xoa lich su", labels[-1] == "Xóa lịch sử tìm kiếm", labels)
app.stack = app.stack[:1]
app.search_entry("TÌM PHIM", lambda q: app.search_phim(q))
em = app.stack[-1]
hist_row = [r for r in em.rows if r.label == "dracula"][0]
hist_row.act()
check("chon cau trong lich su: tu dong tim lai", lang.T(app.stack[-1].title).startswith("TÌM PHIM: dracula"), lang.T(app.stack[-1].title))
check("chon cau trong lich su: man hinh chon bi go khoi ngan xep", em not in app.stack, [s.title for s in app.stack])

# go moi qua ban phim: man hinh chon bi go, ket qua len
app.stack = app.stack[:1]
app.search_entry("TÌM PHIM", lambda q: app.search_phim(q))
em = app.stack[-1]
em.rows[0].act()                                   # Go ten phim moi -> ban phim
kb = app.stack[-1]
check("mo ban phim tu man hinh tim", isinstance(kb, ui.Keyboard) and kb.title == "TÌM PHIM")
kb.text = "nosferatu"
app.kb_submit(kb)
check("go xong: khong con man hinh chon ben duoi", em not in app.stack and lang.T(app.stack[-1].title).startswith("TÌM PHIM: nosferatu"), [lang.T(s.title) for s in app.stack])

# xoa lich su
app.stack = app.stack[:1]
app.search_entry("TÌM PHIM", lambda q: None)
em = app.stack[-1]
em.rows[-1].act()
check("xoa lich su: chi con dong 'Go ten phim moi'", len(em.rows) == 1 and not os.path.exists(ui.hist_path()))

# ---------------- D. Phim Free dung cung quy tac
ui.archive_search = fake_archive_search
calls.clear()
import types
poster_calls = []
def fake_page(query, sort="downloads desc", page=1, rows=48):
    poster_calls.append(query)
    body = query[len("mediatype:movies AND ("):-1] if query.startswith("mediatype:movies AND (") else ""
    if " AND (" in body and "3d" in body:
        return [], 0
    return [{"title": "Toy Story", "archive": "toy1", "year": "1995", "sub": "x", "thumb": ""}], 1
ui.archive_page = fake_page
br = ui.Browser("search")
app.push(br)
app.br_search(br, "hoạt hình 3d")
check("Phim Free: AND truoc, roi OR khi trong", len(poster_calls) == 2 and " AND " in poster_calls[0] and "OR" in poster_calls[1], poster_calls)
check("Phim Free: hien ket qua gan dung", br.note == "Kết quả gần đúng" and len(br.items) == 1, (br.note, len(br.items)))
check("Phim Free: ghi lich su", archsearch.hist_load(ui.hist_path())[0] == "hoạt hình 3d")

print("\n--- giaitri_search_test: %d dat, %d loi" % (ok, bad))
sys.exit(1 if bad else 0)
