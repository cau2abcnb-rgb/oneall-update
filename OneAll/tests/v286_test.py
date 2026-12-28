#!/usr/bin/env python3
"""v2.8.6: phim Cai dat, luu cau hinh an toan, ngat dong, do kenh / tai ngam nhuong mang."""
import os, sys, json, time, tempfile, threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ["TRUYEN_DIR"] = tempfile.mkdtemp()
sys.path[:0] = [os.path.join(ROOT, "Relax", "DocTruyen"), os.path.join(ROOT, "Relax", "GiaiTri")]
import main, truyen, ui

ui.DATA = tempfile.mkdtemp()

# --- man Cai dat ---
app = main.App.__new__(main.App)
app.stack, app.state, app.playing = [], {}, False
app.stack = [app.home()]
app.tr_settings()
m = app.stack[-1]


def press(*keys):
    for k in keys:
        app.on_pad(k, "down")


m.cur = 2
press("right")
assert m.cur == 2 and app.tr_cfg()["size"] == 3, "Phai phai tang co chu, con tro dung yen"
press("left", "left")
assert m.cur == 2 and app.tr_cfg()["size"] == 1
m.cur = len(m.rows) - 1
press("right")
assert m.cur == len(m.rows) - 1
press("a")
assert app.tr_cfg()["size"] == 1 and "xác nhận" in m.rows[-1].sub, "bam mot lan chua duoc khoi phuc"
press("up", "down")
assert m.rows[-1].sub == "", "di chuyen thi huy xac nhan"
press("a", "a")
assert app.tr_cfg() == truyen.DEFAULT

# --- luu cau hinh: hong file chinh van con ---
app.state = {"tr_pos": {"a": [1, 5]}}
app.save_state()
app.state["tr_pos"]["a"] = [2, 9]
app.save_state()
path = os.path.join(ui.DATA, "state.json")
assert ui.App("/nonexistent", dry=True).state["tr_pos"]["a"] == [2, 9]
open(path, "w").write('{"tr_pos": {"a"')                    # tat may giua chung
assert ui.App("/nonexistent", dry=True).state["tr_pos"]["a"] == [1, 5], "phai lay ban du phong"
os.remove(path)
assert ui.App("/nonexistent", dry=True).state["tr_pos"]["a"] == [1, 5]

# --- ngat dong: phep do tung tu bi cat le khong duoc lam tran dong ---
measure = lambda s: int(sum(10.9 if c != " " else 5.9 for c in s))
text = "mot hai ba bon nam sau bay tam chin muoi " * 40
for width in range(300, 1000, 7):
    assert max(measure(line) for _, line in truyen.wrap(text, width, measure)) <= width, width

# --- do kenh va tai ngam nhuong khi dang xem ---
called = []
ui.probe_url = lambda u, timeout=6: (called.append(u), (True, "ok"))[1]
w = ui.App("/nonexistent", dry=True)
w.playing, w.post = True, lambda f: None
w._pq.put("http://x/1")
threading.Thread(target=w._probe_worker, daemon=True).start()
waiter = threading.Thread(target=w.kh_yield, daemon=True)
waiter.start()
time.sleep(1.2)
assert not called and waiter.is_alive(), "dang xem thi khong duoc dung mang"
w.playing = False
waiter.join(3)
time.sleep(0.8)
assert called == ["http://x/1"] and not waiter.is_alive()
print("PASS v286")
