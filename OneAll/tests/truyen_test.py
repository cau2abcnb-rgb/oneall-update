#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Doc truyen: chia chuong, lat trang, nho vi tri, tai ve doc offline. Khong can mang."""
import os, sys, tempfile
os.environ["TRUYEN_DIR"] = tempfile.mkdtemp()
os.environ["TRANH_DIR"] = tempfile.mkdtemp()          # runner GitHub khong tao duoc /mnt/SDCARD
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Relax", "DocTruyen"))
import main, truyen, ui


class CV:
    w, h = 1024, 768
    def clear(self, *a): pass
    def text(self, *a, **k): return 0
    def measure(self, s, size): return (len(s) * 10, size)


app = main.App.__new__(main.App)
app.stack, app.state, app.k, app.playing = [], {}, 1.0, None
app.save_state = app.toast = lambda *a: None
def bg(work, done=None):
    try: res = work()
    except Exception as e: res = e
    done(res)
app.bg = bg
truyen.search = lambda q: ["Truyện thử"]
truyen.parts = lambda t: [t + "/I", t + "/II"]
truyen.api = lambda **q: {"parse": {"links": [{"title": "Truyện thử/" + x, "exists": True} for x in ("I", "II")]}}
truyen.page = lambda t: "một hai ba bốn năm sáu\n" * 80
app.stack = [app.home()]
truyen.by_genre = lambda g: ["Truyện thử"]
app.tr_genres()
assert len(app.stack[-1].rows) == 2 + len(truyen.GENRES)
app.tr_genre("Ngôn Tình")
assert app.stack[-1].rows[0].label == "Truyện thử"
app.tr_search("thử")
app.stack[-1].rows[0].act()
app.stack[-1].rows[0].act()                      # tai ve
assert len(truyen.chapters(truyen.books()[0])) == 2
app.tr_local()
app.stack[-1].rows[0].act()
app.stack[-1].rows[0].act()
m = app.stack[-1]
app.draw_menu(CV(), m)
app.on_pad("right", "down")
assert m.reader["off"] > 0
saved = m.reader["off"]
app.on_pad("b", "down")
app.tr_resume()
assert app.stack[-1].reader["off"] == saved
app.on_pad("r1", "down")
assert app.stack[-1].reader["i"] == 1 and app.stack[-1].reader["off"] == 0
assert truyen.order("A/IX") < truyen.order("A/X")
lines = truyen.wrap("MỘT HAI BA " * 30 + "x" * 250, 500, lambda s: len(s) * 10)
assert all(len(s) * 10 <= 500 for _, s in lines)
assert [o for o, _ in lines] == sorted(o for o, _ in lines)
os.makedirs(os.path.join(truyen.folder(), "Tiên Hiệp"))
p = os.path.join(truyen.folder(), "Tiên Hiệp", "a.txt")
open(p, "w").write("x")
assert "tiên hiệp" in truyen.book_genres(p) and truyen.cover(p) is None
app.tr_set("theme", 1)
assert ui.COL["bg"] == truyen.THEMES[1][1]
# --- FULL / THIEU ---
def toc(*items):
    truyen.api = lambda **q: {"parse": {"links": [{"title": "T/" + n, "exists": ok} for n, ok in items]}}


chs = [(n, "T/" + n) for n in ("Hồi 1", "Hồi 2")]
toc(("Hồi 1", True), ("Hồi 2", True))
assert truyen.web_status("T", chs) == "FULL"
toc(("Hồi 1", True), ("Hồi 2", True), ("Hồi 3", False))
assert truyen.web_status("T", chs) == "THIẾU 1 chương"
toc(("Hồi 1", True), ("Hồi 4", True))
assert truyen.web_status("T", [("Hồi 1", "T/Hồi 1"), ("Hồi 4", "T/Hồi 4")]) == "THIẾU 2 chương"
toc(("Hồi 1", True))                                 # muc luc khong dan du: khong dam ghi FULL
assert truyen.web_status("T", chs) == ""
toc()
assert truyen.web_status("T", [("T", "T")]) == ""
assert truyen.file_status([("Chương 1", "a"), ("Chương 2", "b\n(Hết)")]) == "FULL"
assert truyen.file_status([("Chương 1", "a"), ("Chương 2", "b")]) == ""
assert truyen.file_status([("Chương 1", "a"), ("Chương 3", "b\n- Hết -")]) == "THIẾU 1 chương"
assert truyen.file_status([("Chương 5", "b\nHẾT")]) == "THIẾU 4 chương"
assert truyen.file_status([("Chương 1", "anh ấy đã ngủ hết")]) == ""
assert truyen.gaps(["T/Q1/Hồi 1", "T/Q1/Hồi 2", "T/Q2/Hồi 3"]) == 0      # danh so noi tiep qua quyen
assert truyen.gaps(["T/Q1/Hồi 1", "T/Q2/Hồi 1", "T/Q2/Hồi 3"]) == 1
pages = [{"query": {"allpages": [{"title": "T/Hồi 2"}]}, "continue": {"apcontinue": "x"}},
         {"query": {"allpages": [{"title": "T/Hồi 1"}]}}]
truyen.api = lambda **q: pages.pop(0)
import importlib
real = importlib.util.spec_from_file_location("t2", truyen.__file__)
t2 = importlib.util.module_from_spec(real)
real.loader.exec_module(t2)
t2.api = truyen.api
assert t2.parts("T") == ["T/Hồi 1", "T/Hồi 2"]
# ket qua tim va man muc luc phai hien FULL
truyen.search = lambda q: ["Truyện thử"]
truyen.parts = lambda t: [t + "/I", t + "/II"]
truyen.api = lambda **q: {"parse": {"links": [{"title": "Truyện thử/" + x, "exists": True} for x in ("I", "II")]}}
app.stack = [app.home()]
app.tr_search("thử")
row = [r for r in app.stack[-1].rows if r.path is None][0]
assert row.label == "Truyện thử" and row.badge == "FULL"     # ten giu nguyen, FULL la huy hieu
row.act()
assert app.stack[-1].title == "FULL · Truyện thử" and app.stack[-1].rows[0].label.endswith("(FULL)")

# tai truyen FULL ve roi mo lai tu trong may van la FULL
truyen.page = lambda t: "Hồi 1\nnội dung " + t
app.stack[-1].rows[0].act()
saved_path = [b for b in truyen.books() if b.endswith("Truyện thử.txt")][-1]
app.tr_book("file", saved_path)
assert app.stack[-1].title.startswith("FULL · "), app.stack[-1].title

# truyen dai: co bao tien do khi tai
msgs = []
app.toast, app.post = lambda t, *a: msgs.append(t), lambda f: f()
app.tr_save({"kind": "web", "ref": "D", "title": "Dài", "full": False, "chs": [(str(i), "D/%d" % i) for i in range(12)]})
assert "Đang tải 10/12 chương..." in msgs and msgs[-1].startswith("Đã lưu") and not app.tr_saving
app.toast = lambda *a: None

# het phan han muc danh cho kiem tra thi dung, khong gui them
truyen.used = lambda: 10 ** 6
app.stack = [app.home()]
app.tr_search("thử")
assert not any(getattr(r, "badge", "") for r in app.stack[-1].rows if r.path is None)

# --- nhip gui yeu cau, gui lai khi bi 429, dia chi lien he ---
import io, types, urllib.error
t3 = importlib.util.module_from_spec(real)
real.loader.exec_module(t3)
clock, stamps = [0.0], []
t3.time = types.SimpleNamespace(monotonic=lambda: clock[0], sleep=lambda s: clock.__setitem__(0, clock[0] + s))
t3.LIMIT = 9
t3.urlopen = lambda req, timeout: (stamps.append(clock[0]), io.BytesIO(b"{}"))[1]
for _ in range(25):
    t3.api(action="query")
assert len(stamps) == 25 and all(sum(a <= x < a + 60 for x in stamps) <= 9 for a in stamps)
fails = [1]


def flaky(req, timeout):
    if fails:
        fails.pop()
        raise urllib.error.HTTPError("u", 429, "x", {"Retry-After": "7"}, None)
    return io.BytesIO(b'{"ok": 1}')


t3.urlopen, t3.LIMIT, before = flaky, 100, clock[0]
assert t3.api(action="query") == {"ok": 1} and clock[0] - before >= 7
root = tempfile.mkdtemp()
t3.HERE = os.path.join(root, "Relax", "DocTruyen")
os.makedirs(t3.HERE)
assert t3.contact() == ""
open(os.path.join(root, "ota.conf"), "w").write("OTA_URL=https://github.com/ai-do/kho/releases/latest/download/latest.txt\n")
assert t3.contact() == "https://github.com/ai-do/kho"
open(os.path.join(t3.HERE, "contact.txt"), "w").write("https://github.com/khac/repo\n")
assert t3.contact() == "https://github.com/khac/repo"
# so La Ma viet thuong khong duoc lam sap
assert truyen.file_status([("Chương vi", "a")]) == ""
assert truyen.file_status([("CHƯƠNG 1", "a"), ("Chương II", "b\n(Hết)")]) == "FULL"
assert truyen.gaps(["T/Hồi 0", "T/Hồi 2"]) == 1
print("PASS truyen")
