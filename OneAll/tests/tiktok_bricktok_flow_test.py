#!/usr/bin/env python3
"""Kiem thu luong dang nhap TikTok Lite <-> BrickTok (khong can may that) + ve anh cac trang thai."""
import os, sys, shutil, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "Relax", "TikTokLite")
tmp = tempfile.mkdtemp(); dst = os.path.join(tmp, "Relax", "TikTokLite")
os.makedirs(os.path.join(tmp, "Relax"), exist_ok=True)
shutil.copy(os.path.join(SRC, "..", "widget_status.py"), os.path.join(tmp, "Relax", "widget_status.py"))
shutil.copytree(SRC, dst, ignore=shutil.ignore_patterns("data", "__pycache__", "*.log"))
os.makedirs(os.path.join(dst, "data"), exist_ok=True)
sys.path.insert(0, dst); os.chdir(dst)
import gfx; gfx.init_backend(prefer="pil", probe=False)
import ui
bad = 0
def check(n, c):
    global bad; print(("PASS " if c else "FAIL ") + n); bad += 0 if c else 1
app = ui.App("/nonexistent"); app.W, app.H = 1024, 768; app.cfg["font_scale"] = 140
bt = os.path.join(tmp, "Apps", "NXT_Retro_BrickTok"); btk = os.path.join(tmp, "Apps", "BTK")
app.BRICKTOK_DIR, app.BTK_DIR = bt, btk   # che do cai rieng (ngoai TikTok Lite)
toasts = []; app.toast = lambda t, s=0: toasts.append(t); quits = []; app.quit = lambda: quits.append(1)

check("chua cai -> 'Dang nhap TikTok: thieu BrickTok'", app.account_label() == "Đăng nhập TikTok: thiếu BrickTok")
app.account_action(); check("chua cai: bao phai cai, khong thoat", quits == [] and "Cài BrickTok" in toasts[-1])
os.makedirs(os.path.join(bt, "userdata", "native-core")); os.makedirs(os.path.join(btk, "bin"))
open(os.path.join(bt, "launch.sh"), "w").write("#"); open(os.path.join(btk, "bin", "bricktok-web"), "w").write("x")
check("da cai -> 'Dang nhap TikTok'", app.account_label() == "Đăng nhập TikTok")
app.account_action()
sa = open(os.path.join(bt, "userdata", "start-action"), encoding="utf-8").read().split("\n")
check("ghi start-action: login + return=<TikTokLite>", sa[0] == "login" and sa[1] == "return=" + dst)
check("ghi next_app + thoat TikTok Lite", open(os.path.join(dst, "data", "next_app")).read().strip() == bt and quits == [1])
check("chua co phien -> chua dang nhap", not app.tt_logged())
open(os.path.join(bt, "userdata", "login-result"), "w").write("ok")
open(os.path.join(bt, "userdata", "native-core", "session.json"), "w").write('{"cookies":{"sessionid":"x"}}')
check("co session.json -> da dang nhap", app.tt_logged() and app.account_label() == "Tài khoản TikTok: đã đăng nhập")
app.check_login_result(); check("bao ket qua ok mot lan", "thành công" in toasts[-1] and not os.path.exists(os.path.join(bt, "userdata", "login-result")))
n = len(toasts); app.check_login_result(); check("khong bao lai lan 2", len(toasts) == n)
open(os.path.join(bt, "userdata", "login-result"), "w").write("fail"); app.check_login_result()
check("bao that bai", "chưa đăng nhập được" in toasts[-1])
quits.clear(); app.page_account().items[2].act()
check("Dang xuat -> start-action logout", open(os.path.join(bt, "userdata", "start-action")).read().split("\n")[0] == "logout" and quits == [1])

# --- che do goi chung: NXT nam trong TikTok Lite, du lieu o data/bricktok
app2 = ui.App("/nonexistent"); app2.toast = lambda *a: None; app2.BTK_DIR = btk
bundled = os.path.join(dst, "NXT_Retro_BrickTok")
check("goi kem co san trong nguon (launch.sh + bricktok.elf)", os.path.isfile(os.path.join(bundled, "launch.sh")) and os.path.isfile(os.path.join(bundled, "bricktok.elf")))
shutil.move(bundled, bundled + ".off")
check("khong co goi kem -> dung ban cai rieng", app2.bt_dir() == app2.EXT_BRICKTOK_DIR)
shutil.move(bundled + ".off", bundled)
check("co goi kem -> dung thu muc trong TikTok Lite", app2.bt_dir() == os.path.join(dst, "NXT_Retro_BrickTok"))
check("du lieu BrickTok o data/bricktok cua TikTok Lite (OTA giu)", app2.bt_data() == os.path.join(dst, "data", "bricktok"))
app2.quit = lambda: None; app2.account_action()
check("goi chung: start-action ghi vao data/bricktok", open(os.path.join(dst, "data", "bricktok", "start-action")).read().startswith("login\nreturn=" + dst))
check("goi chung: next_app tro vao NXT trong TikTok Lite", open(os.path.join(dst, "data", "next_app")).read().strip() == os.path.join(dst, "NXT_Retro_BrickTok"))

def shot(name, scr):
    _, _, w, h = scr.rect(app); c = gfx.new_canvas(w, h); scr.draw(app, c, w, h)
    out = os.path.join(tmp, name + ".png"); c.save_png(out); return out
os.remove(os.path.join(bt, "userdata", "native-core", "session.json"))
shot("1_chua_dang_nhap", app.settings_root())
open(os.path.join(bt, "userdata", "native-core", "session.json"), "w").write('{"a":1,"b":2}')
shot("2_da_dang_nhap", app.settings_root()); shot("3_trang_tai_khoan", app.page_account())
print("anh:", tmp); sys.exit(1 if bad else 0)
