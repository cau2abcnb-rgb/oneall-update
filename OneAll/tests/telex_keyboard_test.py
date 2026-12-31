#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Kiem thu go Telex tren ban phim ao Python (v1.8.5): Nghe nhac (KeyScreen) va Giai tri (Keyboard).
Chay (tu thu muc OneAll/): python3 tests/telex_keyboard_test.py
Cung kiem tra ba ban telex.py (TikTokLite, GiaiTri, Music) co noi dung giong nhau."""
import os, sys, hashlib, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
GT = os.path.join(ROOT, "Relax", "GiaiTri")
MU = os.path.join(ROOT, "Relax", "Music")
TT = os.path.join(ROOT, "Relax", "TikTokLite")

ok = bad = 0
def check(name, cond, info=""):
    global ok, bad
    if cond: ok += 1; print("PASS", name)
    else: bad += 1; print("FAIL", name, info)

# 1) ba ban telex.py phai giong het nhau
def digest(d):
    return hashlib.sha256(open(os.path.join(d, "telex.py"), "rb").read()).hexdigest()
check("telex.py: ban GiaiTri = ban TikTokLite", digest(GT) == digest(TT))
check("telex.py: ban Music = ban TikTokLite", digest(MU) == digest(TT))

# 2) ban phim Nghe nhac
sys.path.insert(0, MU)
spec = importlib.util.spec_from_file_location("music_ui_kb", os.path.join(MU, "ui.py"))
# ui.py cua Nghe nhac nap nhieu module phu thuoc; chi can lop KeyScreen, nen nap that va bo qua loi khong lien quan
try:
    U = importlib.util.module_from_spec(spec); spec.loader.exec_module(U)
    KS = U.KeyScreen
except Exception as e:
    KS = None; print("khong nap duoc Nghe nhac ui:", e)
if KS:
    def typed(seq, telex=True):
        kb = KS("t", lambda t: None)
        kb.telex_on = telex
        for ch in seq:
            kb.type_char(ch)
        return kb
    check("Music: vieetj -> việt", typed("vieetj").text == "việt", typed("vieetj").text)
    check("Music: tieengs -> tiếng", typed("tieengs").text == "tiếng")
    kb = typed("nhaf"); kb.backspace()
    check("Music: xoa tu dang go (nhaf -> nha)", kb.text == "nha", kb.text)
    kb = typed("vieetj"); kb.backspace()
    check("Music: xoa mot dau -> viêt", kb.text == "viêt", kb.text)
    kb = typed("vieets", telex=False)
    check("Music: Telex tat -> giu nguyen phim", kb.text == "vieets", kb.text)
    kb = typed("viet"); kb.toggle_telex()
    check("Music: tat Telex giua tu khong mat chu", kb.text == "viet" and not kb.telex_on, kb.text)
    kb = typed("tieengs ")
    kb.type_char("v")
    check("Music: dau cach chot tu, tu moi ghep dau", kb.text == "tiếng v", kb.text)
    kb = KS("t", lambda t: None); kb.text = "ban "; kb.type_char("v"); kb.type_char("i"); kb.type_char("e"); kb.type_char("e"); kb.type_char("t")
    check("Music: text gan truc tiep + go tiep", kb.text == "ban viêt", kb.text)
    kb = KS("t", lambda t: None); kb.text = "a" * 40
    kb.type_char("b")
    check("Music: gioi han 40 ky tu", len(kb.text) == 40, len(kb.text))
    # phim OK tra ve chuoi da ghep dau
    kb = typed("dduwowngf"); kb.cur = KS.KEYS.index("OK")
    check("Music: OK tra ve chuoi co dau", kb.press() == ("submit", "đường"), kb.press())

# 3) ban phim Giai tri
sys.path.insert(0, GT)
try:
    import ui as GU
    GK = GU.Keyboard
except Exception as e:
    GK = None; print("khong nap duoc Giai tri ui:", e)
if GK:
    def gtyped(seq, telex=True):
        kb = GK("t", lambda q: None); kb.telex_on = telex
        for ch in seq:
            kb.type_char(ch)
        return kb
    check("GiaiTri: nhan 'Telex' dung 4 nhan chuc nang khong doi", GK.labels()[:3] == ["Xóa", "Dấu cách", "Tìm"], GK.labels())
    check("GiaiTri: hanh phim tim phim: hoaf -> hòa", gtyped("hoaf").text == "hòa", gtyped("hoaf").text)
    check("GiaiTri: Hoạt hình: hoatj hinhf -> hoạt hình", gtyped("hoatj hinhf").text == "hoạt hình", gtyped("hoatj hinhf").text)
    check("GiaiTri: Lật mặt: laatj mawtj", gtyped("laatj mawtj").text == "lật mặt", gtyped("laatj mawtj").text)
    kb = gtyped("dracula")
    check("GiaiTri: tieng Anh van nguyen (dracula)", kb.text == "dracula", kb.text)
    kb.toggle_telex(); kb.type_char("a")
    check("GiaiTri: Telex tat ghi chu nguyen", kb.text == "draculaa" and not kb.telex_on, kb.text)
    kb = gtyped("nhaf"); kb.backspace()
    check("GiaiTri: Xoa lui tu dang go", kb.text == "nha", kb.text)
    kb = gtyped("hoaf")
    kb.type_char(" "); kb.type_char("c"); kb.type_char("h"); kb.type_char("a"); kb.type_char("o"); kb.type_char("f")
    check("GiaiTri: dau cach roi tu moi ghep dau", kb.text == "hòa chào", kb.text)
    kb = GK("t", lambda q: None); kb.text = "x" * 40; kb.type_char("y")
    check("GiaiTri: gioi han 40 ky tu", len(kb.text) == 40, len(kb.text))
    kb = GK("t", lambda q: None); kb.r, kb.c = 4, 2     # phim Tim
    kb.text = "viet"
    check("GiaiTri: phim Tim gui tu khoa", kb.press() == "submit")

# 4) Luu trang thai Telex giua cac lan mo
sys.path.insert(0, MU)
import music_core as _mc
check("Music: Telex mac dinh bat trong cai dat", _mc.clean_settings({})["telex"] is True)
check("Music: Telex tat duoc luu", _mc.clean_settings({"telex": False})["telex"] is False)
if GK:
    import tempfile, lang as _lang
    GU.gfx.init_backend(prefer="pil", probe=False)
    _tmp = tempfile.mkdtemp(); GU.DATA = _tmp; GU.CACHE = os.path.join(_tmp, "cache")
    _lang.set_lang("vi")
    _app = GU.App("/nonexistent", dry=True)
    _app.open_kb("TIM", lambda q: None)
    _kb = _app.stack[-1]
    check("GiaiTri: ban phim mo voi Telex bat", _kb.telex_on is True)
    _app.kb_key(_kb, "l1", False)
    check("GiaiTri: L1 tat Telex va luu vao state", _kb.telex_on is False and _app.state.get("telex") is False)
    _app.open_kb("TIM", lambda q: None)
    check("GiaiTri: lan mo sau nho Telex tat", _app.stack[-1].telex_on is False)

print("\n--- telex_keyboard_test: %d dat, %d loi" % (ok, bad))
sys.exit(1 if bad else 0)
