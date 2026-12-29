#!/usr/bin/env python3
"""v2.8.6: phim Cai dat, luu cau hinh an toan, ngat dong, do kenh / tai ngam nhuong mang."""
import os, sys, json, time, tempfile, threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "Relax", "GiaiTri")]
import ui

ui.DATA = tempfile.mkdtemp()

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
