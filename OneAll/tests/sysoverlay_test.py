# -*- coding: utf-8 -*-
"""Kiem thu logic lop he thong (sysoverlay/core.py, daemon.py) - khong can tay cam that hay man hinh."""
import sys, os, tempfile, json, struct
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "sysoverlay"))
import core as C
import daemon as D
import tempfile as _tf
D.LOG = os.path.join(_tf.mkdtemp(), "sysoverlay_test.log")
C.ONE_ALL_HOME = _tf.mkdtemp()   # danh sach an cua test cung nam ngoai cay ma nguon   # log cua test nam ngoai cay ma nguon (CI dong goi cay nay)

ok = bad = 0
def check(name, cond, info=""):
    global ok, bad
    if cond: ok += 1; print("PASS", name)
    else: bad += 1; print("FAIL", name, info)

def js(t, val, typ, num):
    return struct.pack("<IhBB", t, val, typ, num)

# ---- doc su kien joydev
buf = js(1, 1, 0x01, C.BTN_START) + js(2, 0, 0x81, 3) + js(3, 0, 0x01, C.BTN_SELECT)
evs = C.parse_js(buf)
check("joydev: bo su kien init (0x81)", [e[0] for e in evs] == [C.BTN_START, C.BTN_SELECT], evs)
check("joydev: gia tri nut dung", evs[0][1] == 1 and evs[1][1] == 0)
cut = C.parse_js(buf[:-3])            # cat 3 byte cuoi: su kien cuoi chua du 8 byte -> bi bo
check("joydev: buffer cat du -> chi lay su kien day du", [e[0] for e in cut] == [C.BTN_START], cut)

# ---- to hop Select + Start
cd = C.ComboDetector(hold_ms=600)
check("combo: chi Start -> khong mo", not cd.feed(C.BTN_START, 1, 0.0))
check("combo: them Select nhung chua du giu", not cd.feed(C.BTN_SELECT, 1, 0.3))
check("combo: chua du 600ms (0.31s) -> chua mo", cd.feed(C.BTN_START, 1, 0.61) is False)
check("combo: giu du 600ms tu luc ca hai nut -> mo", cd.feed(C.BTN_START, 1, 0.91) is True)
cd2 = C.ComboDetector(hold_ms=600)
cd2.feed(C.BTN_SELECT, 1, 0.0); cd2.feed(C.BTN_START, 1, 0.0)
check("combo: giu du lau -> mo", cd2.feed(C.BTN_START, 1, 0.7) is True)
check("combo: giu tiep khong mo lai", cd2.feed(C.BTN_START, 1, 0.9) is False)
cd2.feed(C.BTN_START, 0, 1.0); cd2.feed(C.BTN_SELECT, 0, 1.0)
cd2.feed(C.BTN_SELECT, 1, 2.0); cd2.feed(C.BTN_START, 1, 2.0)
check("combo: nha ra roi bam lai -> mo lai", cd2.feed(C.BTN_START, 1, 2.7) is True)
cd3 = C.ComboDetector(hold_ms=600)
cd3.feed(C.BTN_SELECT, 1, 0.0); cd3.feed(C.BTN_START, 1, 0.0); cd3.feed(C.BTN_SELECT, 0, 0.2)
check("combo: nha Select som -> khong mo", cd3.feed(C.BTN_START, 1, 1.0) is False)

# ---- an/hien app (quy tac giong C++)
with tempfile.TemporaryDirectory() as tmp:
    apps = os.path.join(tmp, "Apps")
    rh = os.path.join(apps, "RetroHub"); os.makedirs(rh)
    open(os.path.join(rh, "config.json"), "w").write('{"label":"RetroHub"}')
    open(os.path.join(rh, "config.json.oneall_hidden"), "w").write('{"label":"CU"}')   # file an cu con sot
    ok_h, _ = C.hide_app(rh)
    check("an app co file an cu: van an duoc", ok_h is True)
    check("an app: file an cu duoc giu thanh .bak (khong xoa)", os.path.exists(os.path.join(rh, "config.json.oneall_hidden.bak")))
    check("an app: config.json da chuyen sang file an", os.path.exists(os.path.join(rh, "config.json.oneall_hidden")) and not os.path.exists(os.path.join(rh, "config.json")))
    listed = C.list_apps(apps)
    check("danh sach: app da an hien dung", listed == [("RetroHub", rh, True)], listed)
    ok_s, _ = C.show_app(rh)
    check("hien lai: khoi phuc config.json", ok_s and os.path.exists(os.path.join(rh, "config.json")))
    check("hien lai: khong co file an thi tu choi", C.show_app(rh)[0] is False)
    open(os.path.join(rh, "config.json.oneall_hidden"), "w").write("x")
    check("hien lai: co ca hai file -> giu nguyen", C.show_app(rh)[0] is False)
    check("hien lai: khong duoc ghi de config.json", os.path.exists(os.path.join(rh, "config.json")))
    check("an: thu muc khong co config.json -> tu choi", C.hide_app(os.path.join(apps, "khong_co"))[0] is False)
    os.makedirs(os.path.join(apps, ".an")); open(os.path.join(apps, ".an", "config.json"), "w").write("{}")
    check("danh sach: bo thu muc an (dau cham)", all(not n.startswith(".") for n, _, _ in C.list_apps(apps)))

# ---- danh sach an dung chung voi One All (de an lai sau khi app cap nhat)
with tempfile.TemporaryDirectory() as tmp:
    apps = os.path.join(tmp, "Apps"); rh = os.path.join(apps, "RetroHub"); os.makedirs(rh)
    open(os.path.join(rh, "config.json"), "w").write("{}")
    C.hide_app(rh, home=tmp)
    check("registry: an app thi ghi ten vao hidden_apps.txt", "RetroHub" in open(C._registry_path(tmp)).read().split())
    C.show_app(rh, home=tmp)
    check("registry: hien lai thi bo ten khoi hidden_apps.txt", "RetroHub" not in open(C._registry_path(tmp)).read().split())

# ---- menu
with tempfile.TemporaryDirectory() as tmp:
    apps = os.path.join(tmp, "Apps"); a1 = os.path.join(apps, "Game1"); os.makedirs(a1)
    open(os.path.join(a1, "config.json"), "w").write("{}")
    m = C.Menu(apps)
    m.show()
    check("menu: mo o trang chinh", m.open and m.screen == "main" and m.cursor == 0)
    check("menu: xuong 1 muc", m.handle(C.BTN_DOWN) is None and m.cursor == 1)
    check("menu: len lai", m.handle(C.BTN_UP) is None and m.cursor == 0)
    m.handle(C.BTN_A)
    check("menu: vao man hinh app", m.screen == "apps" and len(m.apps) == 1)
    res = m.handle(C.BTN_A)
    check("menu: an app tu man hinh app", res == ("toggle", a1) and not os.path.exists(os.path.join(a1, "config.json")))
    check("menu: sau khi an, danh sach cap nhat (an)", m.apps[0][2] is True)
    m.handle(C.BTN_A)
    check("menu: hien lai app", os.path.exists(os.path.join(a1, "config.json")))
    m.handle(C.BTN_B)
    check("menu: B ve trang chinh", m.screen == "main")
    m.cursor = 1
    check("menu: chon Mo One All", m.handle(C.BTN_A) == ("open_one_all", None) and m.open is False)
    m.show(); m.cursor = 2
    check("menu: Dong menu", m.handle(C.BTN_A) == ("close", None) and not m.open)
    m.show()
    check("menu: B dong menu", m.handle(C.BTN_B) == ("close", None))

# ---- cong tac va chong crash
with tempfile.TemporaryDirectory() as tmp:
    check("cong tac: chua co file enabled -> tat", C.enabled(tmp) is False)
    open(os.path.join(tmp, "enabled"), "w").write("1")
    check("cong tac: co enabled -> bat", C.enabled(tmp) is True)
    open(os.path.join(tmp, "disable"), "w").write("1")
    check("cong tac: co disable -> tat du co enabled", C.enabled(tmp) is False)
    os.remove(os.path.join(tmp, "disable"))
    br = C.CrashBreaker(os.path.join(tmp, "starts.json"))
    res = [br.record_start(1000.0 + i) for i in range(5)]
    check("chong crash: 3 lan dau duoc phep", res[:3] == [True, True, True], res)
    check("chong crash: lan thu 4 trong 10 phut bi chan", res[3] is False and res[4] is False, res)
    check("chong crash: sau 10 phut thi khong bi chan nua", br.tripped(1000.0 + 5000) is False)

# ---- daemon: chay mot vong voi file gia lap thay cho tay cam
with tempfile.TemporaryDirectory() as tmp:
    state = tmp
    open(os.path.join(tmp, "enabled"), "w").write("1")
    dev = os.path.join(tmp, "js0")
    t0 = 100
    # giu Select + Start 1 giay roi mo menu, sau do bam B de dong
    data = (js(t0, 1, 0x01, C.BTN_SELECT) + js(t0, 1, 0x01, C.BTN_START))
    open(dev, "wb").write(data)
    apps = os.path.join(tmp, "Apps"); os.makedirs(apps)
    rc = D.run(dev=dev, state_dir=state, apps_root=apps, once=True)
    check("daemon: tra ve 0 khi chay 1 vong", rc == 0)
    check("daemon: tao file starts.json", os.path.exists(os.path.join(tmp, "starts.json")))
    tripped_state = json.load(open(os.path.join(tmp, "starts.json")))
    check("daemon: ghi moc khoi dong", len(tripped_state) == 1)
    rc2 = D.run(dev=os.path.join(tmp, "khong_co"), state_dir=state, apps_root=apps, once=True)
    check("daemon: khong co thiet bi -> ma loi 2", rc2 == 2)
    os.remove(os.path.join(tmp, "enabled"))
    check("daemon: khong bat -> thoat ma 0, khong ghi moc", D.run(dev=dev, state_dir=state, apps_root=apps, once=True) == 0)

# ---- Overlay.step: mo menu khi giu to hop, nut B dong
ov_apps = tempfile.mkdtemp()
ov = D.Overlay(ov_apps)
ov.step([(C.BTN_SELECT, 1, 0.0), (C.BTN_START, 1, 0.0)], t=0.0)
acts = ov.step([(C.BTN_START, 1, 0.0)], t=0.7)
check("overlay: giu du lau -> mo menu", ov.menu.open is True and ("open", None) in acts, acts)
acts2 = ov.step([(C.BTN_B, 1, 0.0)], t=0.8)
check("overlay: B dong menu", ov.menu.open is False and ("close", None) in acts2, acts2)
ov2 = D.Overlay(ov_apps)
ov2.step([(C.BTN_SELECT, 1, 0.0), (C.BTN_START, 1, 0.0)], t=0.0)
ov2.step([(C.BTN_START, 1, 0.0)], t=0.7)
ran = []
ov2.on_one_all = lambda: ran.append(1)
ov2.step([(C.BTN_DOWN, 1, 0.0), (C.BTN_A, 1, 0.0)], t=0.8)
check("overlay: 'Mo One All' goi ham mo One All", ran == [1] and ov2.menu.open is False)

print("\n--- sysoverlay_test: %d dat, %d loi" % (ok, bad))
sys.exit(1 if bad else 0)
