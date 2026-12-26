#!/usr/bin/env python3
"""Nghe truyen: doc het chuong roi sang chuong sau, bo qua EOF cu, don file tam; truyen tranh khong bi anh huong."""
import os, sys, tempfile
os.environ["TRUYEN_DIR"], os.environ["TRANH_DIR"] = tempfile.mkdtemp(), tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Relax", "DocTruyen"))
import main, ui, nghe

app = main.App.__new__(main.App)
app.stack, app.state, app.k, app.playing, app.tts = [], {}, 1.0, None, None
app.save_state = app.toast = lambda *a: None
app.bg = lambda work, done=None: done(work())
made = []
def fake(s):
    fd, p = tempfile.mkstemp(); os.close(fd); made.append(p); return p
nghe.fetch = fake
class Mpv:
    def cmd(self, *a): pass
    def set(self, *a): pass
app.mpv = Mpv()
ui.App.on_mpv = ui.App.tick = lambda *a: None
m = ui.Menu("T", [])
m.reader = {"book": {"kind": "file", "ref": "x.txt", "title": "T", "chs": [("1", "Một. Hai."), ("2", "Ba.")]}}
app.stack = [m]
app.tr_chapter(m, 0)
app.nghe_start(m)
eof = {"event": "property-change", "name": "eof-reached", "data": True}
app.on_mpv(eof)                                  # EOF cu, file moi chua nap: bo qua
assert len(made) == 1
for _ in range(3):
    app.on_mpv({"event": "file-loaded"}); app.on_mpv(eof); app.tick()
assert len(made) == 3 and m.reader["i"] == 1 and app.tts is None
assert not any(os.path.exists(p) for p in made)

c = ui.Menu("C", [])                             # truyen tranh
c.reader = {"comic": {"title": "C", "chapters": [1]}, "i": 0, "page": 0, "pages": None, "failed": False}
class CV:
    w, h = 1024, 768
    def clear(self, *a): pass
    def text(self, *a, **k): return 0
app.stack = [ui.Menu("home", []), c]
app.draw_menu(CV(), c)
app.on_pad("a", "down")
app.on_pad("b", "down")
assert len(app.stack) == 1
print("PASS nghe")
