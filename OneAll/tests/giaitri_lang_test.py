#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kiem thu ngon ngu giao dien Giai tri (Tieng Viet / English), khong can thiet bi ARM.
Chay (tu thu muc OneAll/):  python3 tests/giaitri_lang_test.py
Anh man hinh xuat ra thu muc tam de xem bang mat."""
import os, re, sys, json, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
GT = os.path.join(HERE, "..", "Relax", "GiaiTri")
sys.path.insert(0, GT)
import ui, lang
ui.gfx.init_backend(prefer=os.environ.get("GIAITRI_BACKEND"), probe=False)

ok = bad = 0
def check(name, cond, extra=""):
    global ok, bad
    if cond: ok += 1; print("PASS", name)
    else: bad += 1; print("FAIL", name, extra)

tmp = tempfile.mkdtemp()
ui.DATA = tmp; ui.CACHE = os.path.join(tmp, "cache")
OUT = os.path.join(tmp, "anh"); os.makedirs(OUT, exist_ok=True)

def fresh():
    lang.set_lang("vi")
    app = ui.App("/nonexistent", dry=True)
    app.state = {"volume": 80}
    return app

# 1. Mac dinh tieng Viet
app = fresh()
check("mac dinh tieng Viet", lang.LANG == "vi" and lang.T("Cài đặt") == "Cài đặt")
home = app.home()
check("man hinh chinh co 6 muc", len(home.rows) == 6)

# 2. Doi sang English tu Cai dat
app.settings_screen(); sm = app.stack[-1]
lang_row = [r for r in sm.rows if lang.T(r.label) == "Ngôn ngữ"][0]
check("Cai dat co dong Ngon ngu", lang_row is not None)
check("dong Ngon ngu hien ten ngon ngu hien tai", lang.T(lang_row.sub) == "Tiếng Việt")
lang_row.act()
check("A tren dong Ngon ngu -> English", lang.LANG == "en")
check("nho lua chon vao state", app.state.get("lang") == "en")
check("ghi state.json", json.load(open(os.path.join(tmp, "state.json"), encoding="utf-8")).get("lang") == "en")
check("tieu de Cai dat doi sang SETTINGS", lang.T(sm.title) == "SETTINGS", lang.T(sm.title))
labels = [lang.T(r.label) for r in sm.rows]
check("nhan dong doi sang tieng Anh", labels == ["Display style", "Grid columns", "Auto-check channels", "Language", "Back"], labels)
check("dong Ngon ngu van hien dung ten (English)", lang.T(lang_row.sub) == "English")
check("goi y phim o dong duoi", lang.T(sm.hint) == "A Select    B Back", lang.T(sm.hint))
check("thong bao khi doi sang English", app.toast_txt == "Switched to English", app.toast_txt)

# 3. Trang chu tieng Anh
hm = app.home()
hl = [lang.T(r.label) for r in hm.rows]
check("trang chu tieng Anh", hl == ["TV channels", "Dubbed movies", "Resume last episode", "Add your own channels and movies", "Settings", "Exit"], hl)
check("tieu de trang chu", lang.T(hm.title) == "ENTERTAINMENT")

# 4. Ban phim ao: phim cuoi doi ngon ngu
kb = ui.Keyboard("TÌM PHIM", lambda q: None)
check("ban phim: tieu de tieng Anh", lang.T(kb.title) == "SEARCH MOVIES")
check("ban phim: 4 phim chuc nang (phim cuoi = Tiếng Việt)", ui.Keyboard.labels() == ["Delete", "Space", "Search", "Tiếng Việt"], ui.Keyboard.labels())
check("ban phim: goi y co SELECT", "SELECT Language" in lang.T(kb.hint), lang.T(kb.hint))
app.push(kb)
kb.r, kb.c = len(ui.Keyboard.ROWS), 3          # phim Ngon ngu
app.on_pad("a", "press")
check("A tren phim Ngon ngu -> tieng Viet", lang.LANG == "vi")
check("ban phim: nhan doi sang tieng Viet", ui.Keyboard.labels()[:3] == ["Xóa", "Dấu cách", "Tìm"], ui.Keyboard.labels())
check("ban phim van mo (khong bi dong)", app.stack[-1] is kb)
kb.text = "dracula"
app.on_pad("select", "press")
check("SELECT tren ban phim -> English", lang.LANG == "en")
check("SELECT khong lam mat chu da go", kb.text == "dracula", kb.text)
check("SELECT khong dong ban phim", app.stack[-1] is kb)

# 5. Luu va nap lai ngon ngu
json.dump({"volume": 80, "lang": "en"}, open(os.path.join(tmp, "state.json"), "w", encoding="utf-8"))
lang.set_lang("vi")
app2 = ui.App("/nonexistent", dry=True)
check("nap lai state -> English", lang.LANG == "en")
json.dump({"volume": 80}, open(os.path.join(tmp, "state.json"), "w", encoding="utf-8"))
lang.set_lang("en")
app3 = ui.App("/nonexistent", dry=True)
check("state khong co lang -> tieng Viet (mac dinh)", lang.LANG == "vi")

# 6. Tat ca chuoi tieng Viet dung trong code deu co ban dich
src = open(os.path.join(GT, "ui.py"), encoding="utf-8").read()
keys = set()
for m in re.finditer(r'\bT\("((?:[^"\\\n]|\\.)*)"', src):
    keys.add(m.group(1).replace('\\"', '"'))
missing = sorted(k for k in keys if k not in lang.EN and not re.fullmatch(r"[\s\d%+·./:,()\-]*", k))
check("moi chuoi T(...) trong ui.py co ban dich", not missing, missing[:8])

# 7. Man hinh tieng Anh khong con dau tieng Viet o nhan chinh
lang.set_lang("en")
VI_CHARS = set("ăâđêôơưàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ")
def vi_in(txts):
    return [t for t in txts if any(ch in VI_CHARS for ch in t.lower())]
texts = []
app = fresh(); lang.set_lang("en")
hm = app.home(); texts += [lang.T(r.label) for r in hm.rows] + [lang.T(r.sub) for r in hm.rows if r.sub] + [lang.T(hm.title)]
app.settings_screen(); sm = app.stack[-1]
texts += [lang.T(r.label) for r in sm.rows] + [lang.T(r.sub) for r in sm.rows if r.sub] + [lang.T(sm.hint)]
texts += [lang.T(t) for t, _ in ui.Browser.TABS]
# Nhan phim doi ngon ngu la TEN ngon ngu dich (Tiếng Việt) nen duoc loai khoi kiem tra nay
texts += ui.Keyboard.labels()[:3] + [lang.T(ui.Keyboard("TÌM PHIM", None).hint)]
texts += [lang.T(x) for x in ["Đang tải danh sách...", "Trống", "Tìm tên phim...", "Gõ tên cần tìm..."]]
leak = vi_in(texts)
check("man hinh tieng Anh: khong con chu tieng Viet o nhan chinh", not leak, leak[:6])
check("tab Phim Free co tieng Anh", lang.T("Phim lẻ") == "Movies" and lang.T("Phim bộ") == "Series")

# 8. Ve anh man hinh tieng Anh va tieng Viet de xem bang mat
for code in ("en", "vi"):
    lang.set_lang(code)
    a = fresh(); lang.set_lang(code)
    a.settings_screen(); cv = a.new_cv(a.W, a.H); a.draw_menu(cv, a.stack[-1]); cv.save_png(os.path.join(OUT, "cai_dat_%s.png" % code))
    kbd = ui.Keyboard("TÌM PHIM", lambda q: None); kbd.text = "dracula"; kbd.r, kbd.c = len(ui.Keyboard.ROWS), 3
    cv = a.new_cv(a.W, a.H); a.draw_kb(cv, kbd); cv.save_png(os.path.join(OUT, "ban_phim_%s.png" % code))
check("ve anh man hinh 2 ngon ngu", all(os.path.exists(os.path.join(OUT, f)) for f in ["cai_dat_en.png", "ban_phim_en.png", "cai_dat_vi.png", "ban_phim_vi.png"]))
print("anh:", OUT)
lang.set_lang("vi")

print("\n--- giaitri_lang_test: %d dat, %d loi" % (ok, bad))
sys.exit(1 if bad else 0)
