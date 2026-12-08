#!/usr/bin/env python3
"""Kiem tra cai dat giao dien Giai tri: kieu danh sach/luoi, so cot, dieu huong luoi.
Chay: GIAITRI_BACKEND=pil python3 tests/giaitri_layout_test.py  (can Pillow tren may test)"""
import os, sys, json, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "Relax", "GiaiTri"))
import ui
ui.gfx.init_backend(prefer=os.environ.get("GIAITRI_BACKEND"), probe=False)

ok = bad = 0
def check(name, cond):
    global ok, bad
    if cond: ok += 1; print("PASS", name)
    else: bad += 1; print("FAIL", name)

tmp = tempfile.mkdtemp()
ui.DATA = tmp                      # khong ghi vao data/ cua goi
ui.CACHE = os.path.join(tmp, "cache")
app = ui.App("/nonexistent", dry=True)
app.state = {"volume": 80}          # mac dinh: danh sach, 3 cot

# 1. Mac dinh la danh sach
check("mac dinh = danh sach", not app.grid_on(ui.Menu("x")) and app.state.get("layout", "list") == "list")

# 2. Mo Cai dat, doi kieu hien thi
app.settings_screen()
m = app.stack[-1]
check("man hinh Cai dat co 4 dong + Ngon ngu", len(m.rows) == 5 and m.title == "CÀI ĐẶT")
m.rows[0].act()                     # Kieu hien thi -> luoi
check("doi sang luoi", app.state.get("layout") == "grid")
check("nhan dong doi sang 'Lưới'", m.rows[0].sub == "Lưới")
check("luu state.json", os.path.exists(os.path.join(tmp, "state.json")))

# 3. Doi so cot 3 -> 4 -> 2 -> 3
m.rows[1].act(); check("so cot 3->4", app.grid_cols() == 4)
m.rows[1].act(); check("so cot 4->2 (vong lai)", app.grid_cols() == 2)
m.rows[1].act(); check("so cot 2->3", app.grid_cols() == 3)

# 4. Danh sach muc o che do luoi, dieu huong
items = [{"title": "Kênh %d" % i, "url": "http://x/%d" % i} for i in range(20)]
lm = ui.Menu("KÊNH", [], hint="")
app.fill_list(lm, items, "tv", {})
check("fill_list danh dau luoi", lm.grid is True)
app.push(lm); lm.cur = 0
check("luoi bat khi o che do luoi", app.grid_on(lm))
app.on_pad("down", "down"); check("xuong = +3 (3 cot)", lm.cur == 3)
app.on_pad("right", "down"); check("phai = +1", lm.cur == 4)
app.on_pad("up", "down"); check("len = -3", lm.cur == 1)
app.on_pad("up", "down"); check("len o hang dau khong vuot", lm.cur == 1)

# 5. Quay ve danh sach: dieu huong cu (+-1)
app.state["layout"] = "list"
app.on_pad("down", "down"); check("danh sach: xuong = +1", lm.cur == 2)

# 6. Menu khong phai danh sach muc (Cai dat) khong bi anh huong
app.state["layout"] = "grid"
check("Cai dat khong dung luoi", not app.grid_on(ui.Menu("CÀI ĐẶT")))

# 7. Ve luoi khong loi
try:
    out = tempfile.mkdtemp()
    cv = app.new_cv(app.W, app.H); app.draw_menu(cv, lm)
    cv.save_png(os.path.join(out, "grid.png"))
    check("ve luoi xuat PNG", os.path.getsize(os.path.join(out, "grid.png")) > 1000)
except Exception as e:
    check("ve luoi khong loi (%s)" % e, False)

print("\n--- giaitri_layout_test: %d dat, %d loi" % (ok, bad))
sys.exit(1 if bad else 0)
